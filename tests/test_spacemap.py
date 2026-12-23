"""The Space map's core (``core/spacemap.py``): reading gdu's JSON into a lean tree, the squarified layout, the lists beside the
map, finding and running gdu, and the download of the pinned gdu. No Qt, no real gdu, no network."""
import hashlib
import io
import json
import os

import pytest

from dossier.core import spacemap
from dossier.core.progress import CancelToken

MB = 1024 * 1024


def dir_(name, *kids):
    return ("dir", name, list(kids))


def file_(name, size):
    return ("file", name, size)


def lump(size, count):
    return ("lump", spacemap.LUMP_NAME, size, count)


def totals(node):
    """(size, files) of a test tree node."""
    if node[0] == "file":
        return node[2], 1
    if node[0] == "lump":
        return node[2], node[3]
    size = files = 0
    for k in node[2]:
        s, c = totals(k)
        size += s
        files += c
    return size, files


def gdu_json(root, meta=None, given=True):
    """gdu's export of a test tree, one entry a line as gdu writes it. ``given``: folders carry their totals (gdu 6, Erlbon/gdu)."""
    lines = []

    def entry(node):
        if node[0] == "file":
            return json.dumps({"name": node[1], "asize": node[2], "dsize": node[2]}, ensure_ascii=False)
        if node[0] == "lump":
            return json.dumps({"name": node[1], "asize": node[2], "dsize": node[2], "ianitor_lump": True, "count": node[3]})
        head = {"name": node[1]}
        if given:
            size, files = totals(node)
            head.update({"gdu_asize": size, "gdu_dsize": size, "items": files + 1, "count": files})
        return json.dumps(head, ensure_ascii=False)

    def walk(node, last_line_suffix=""):
        if node[0] != "dir":
            lines.append(entry(node))
            return
        lines.append("[" + entry(node) + ("," if node[2] else ""))
        for i, k in enumerate(node[2]):
            walk(k)
            if i < len(node[2]) - 1:
                lines[-1] += ","
        lines[-1] += "]"

    m = {"progname": "gdu", "progver": "test", "timestamp": 1}
    m.update(meta or {})
    walk(root)
    return "[1,2," + json.dumps(m) + ",\n" + "\n".join(lines) + "]\n"


def write(tmp_path, text, name="scan.json"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


TREE = dir_("ROOT",
            dir_("Videos", file_("film.mp4", 40 * MB), file_("clip.mkv", 8 * MB), file_("tiny.mp4", 1000)),
            dir_("Docs", file_("book.pdf", 2 * MB), file_("notes.txt", 2000), file_("readme", 500)),
            dir_("Chain", dir_("Inner", dir_("Deep", file_("model.gguf", 12 * MB), file_("w.bin", 3 * MB)))),
            dir_("Empty"),
            file_("big.iso", 20 * MB),
            file_("small.dat", 100))


def test_a_stock_export_is_read_into_a_lean_tree(tmp_path):
    scan = spacemap.read_gdu_json(write(tmp_path, gdu_json(TREE, given=False)), root_name=str(tmp_path / "ROOT"))
    root = scan.root
    total, files = totals(TREE)
    assert root.size == total and root.count == files
    assert [k.name for k in root.children] == ["Videos", "big.iso", "Chain", "Docs"]       # biggest first; Empty (0) is a lump
    videos = root.children[0]
    assert [k.name for k in videos.children] == ["film.mp4", "clip.mkv"]
    assert videos.lump == 1000 and videos.lump_count == 1                 # under 64 KB: counted, not named
    assert root.lump == 100 and root.lump_count == 1
    assert root.types[".dat"] == 100 and videos.types[".mp4"] == 40 * MB + 1000
    assert scan.source == "" and scan.error == ""


def test_folders_with_gdus_totals_get_their_lump_from_the_totals(tmp_path):
    scan = spacemap.read_gdu_json(write(tmp_path, gdu_json(TREE)), root_name="ROOT")
    root = scan.root
    assert root.given and root.size == totals(TREE)[0]
    docs = next(k for k in root.children if k.name == "Docs")
    assert [k.name for k in docs.children] == ["book.pdf"]
    assert docs.lump == 2500 and docs.lump_count == 2


def test_erlbon_gdus_lean_export_lumps_and_types_are_read(tmp_path):
    tree = dir_("C:\\", dir_("Users", file_("a.mp4", 30 * MB), lump(5 * MB, 1234)), lump(MB, 10), file_("pagefile.sys", 8 * MB))
    meta = {"ianitor_source": "mft", "ianitor_types": {".mp4": [30 * MB, 1], ".sys": [8 * MB, 1], "": [MB, 3], "*": [5 * MB, 1240]}}
    scan = spacemap.read_gdu_json(write(tmp_path, gdu_json(tree, meta)))
    root = scan.root
    users = root.children[0]
    assert users.name == "Users" and users.lump == 5 * MB and users.lump_count == 1234
    assert root.lump == MB and scan.source == "mft"
    rows = spacemap.file_types(root, scan.meta)
    kinds = {r.kind: r.size for r in rows}
    assert kinds["Videos"] == 30 * MB and kinds["System"] == 8 * MB and kinds["Other"] == 5 * MB
    assert rows[0].text == "Videos (.mp4)"
    assert spacemap.show_name(root) == "C:"


def test_small_folders_go_into_their_parents_lump_with_their_types(tmp_path):
    tree = dir_("R", dir_("cache", file_("a.tmp", 1000), file_("b.tmp", 2000)), file_("x.iso", MB))
    root = spacemap.read_gdu_json(write(tmp_path, gdu_json(tree, given=False))).root
    assert [k.name for k in root.children] == ["x.iso"]
    assert root.lump == 3000 and root.lump_count == 2
    assert root.types[".tmp"] == 3000


def test_reading_in_tiny_chunks_gives_the_same_tree(tmp_path):
    path = write(tmp_path, gdu_json(TREE))

    def shape(n):
        return (n.name, n.size, n.lump, [shape(k) for k in n.children])
    assert shape(spacemap.read_gdu_json(path, chunk=7).root) == shape(spacemap.read_gdu_json(path).root)


def test_names_with_quotes_braces_and_letters_beyond_ascii(tmp_path):
    tree = dir_("R", dir_('Bøker {2024} "nye"', file_("Ærlig ]talt[.epub", 2 * MB)))
    root = spacemap.read_gdu_json(write(tmp_path, gdu_json(tree))).root
    folder = root.children[0]
    assert folder.name == 'Bøker {2024} "nye"' and folder.children[0].name == "Ærlig ]talt[.epub"


def test_a_cut_off_file_keeps_what_was_read(tmp_path):
    text = gdu_json(TREE, given=False)
    cut = text[: text.index("clip.mkv") + 30]
    scan = spacemap.read_gdu_json(write(tmp_path, cut))
    assert scan.root.children[0].name == "Videos"
    assert scan.root.children[0].children[0].name == "film.mp4"


def test_a_file_that_is_no_gdu_list_is_refused(tmp_path):
    with pytest.raises(ValueError):
        spacemap.read_gdu_json(write(tmp_path, "[1,2,{}]"))


def test_a_cancelled_read_stops(tmp_path):
    big = dir_("R", *[file_(f"f{i}.bin", MB) for i in range(25000)])
    token = CancelToken()
    token.cancel()
    with pytest.raises(InterruptedError):
        spacemap.read_gdu_json(write(tmp_path, gdu_json(big)), cancel=token)


# ---- the layout ----

def test_squarify_fills_the_box_in_proportion_without_overlap():
    sizes = [60, 30, 20, 10, 6, 4, 2, 1]
    rects = spacemap.squarify(sizes, 10, 20, 400, 300)
    assert len(rects) == len(sizes)
    total = sum(sizes)
    for s, (x, y, w, h) in zip(sizes, rects):
        assert w * h == pytest.approx(400 * 300 * s / total, rel=1e-6)
        assert x >= 10 - 1e-6 and y >= 20 - 1e-6 and x + w <= 410 + 1e-6 and y + h <= 320 + 1e-6
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            overlap_w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
            overlap_h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            assert overlap_w <= 1e-6 or overlap_h <= 1e-6
    worst = max(max(w / h, h / w) for _x, _y, w, h in rects)
    assert worst < 4                                        # squarified: no long slivers for these sizes


def test_squarify_gives_empty_boxes_for_nothing():
    assert spacemap.squarify([0, 0], 0, 0, 100, 100) == [(0, 0, 0.0, 0.0), (0, 0, 0.0, 0.0)]
    assert spacemap.squarify([5, 0], 0, 0, 100, 100)[1][2:] == (0.0, 0.0)
    assert spacemap.squarify([], 0, 0, 100, 100) == []


# ---- moving about and the lists ----

def test_a_chain_of_single_folders_is_one_block_and_up_skips_it(tmp_path):
    root = spacemap.read_gdu_json(write(tmp_path, gdu_json(TREE)), root_name="ROOT").root
    chain = next(k for k in root.children if k.name == "Chain")
    deep = spacemap.chain_end(chain)
    assert deep.name == "Deep"
    assert spacemap.chain_name(chain) == "Chain \\ Inner \\ Deep"
    assert spacemap.up_target(deep, root) is root
    assert spacemap.up_target(root, root) is None
    assert spacemap.node_path(deep) == os.path.join("ROOT", "Chain", "Inner", "Deep")
    assert spacemap.find_node(root, os.path.join("ROOT", "Chain", "Inner")).name == "Inner"
    assert spacemap.find_node(root, os.path.join("Elsewhere", "x")) is root


def test_items_put_the_small_files_block_in_size_order(tmp_path):
    tree = dir_("R", file_("a.bin", 10 * MB), file_("b.bin", 2 * MB), lump(5 * MB, 300))
    root = spacemap.read_gdu_json(write(tmp_path, gdu_json(tree))).root
    blocks = spacemap.items(root)
    assert [b.name for b in blocks] == ["a.bin", spacemap.LUMP_NAME, "b.bin"]
    assert blocks[1].is_lump and spacemap.show_name(blocks[1]) == "Small files (300)"
    assert spacemap.main_kind(blocks[1]) == spacemap.SMALL


def test_biggest_shows_a_folders_own_blocks_and_kinds(tmp_path):
    root = spacemap.read_gdu_json(write(tmp_path, gdu_json(TREE)), root_name="ROOT").root
    texts = [t for t, _n in spacemap.biggest(root)]
    assert texts[0] == "Videos \\ film.mp4" and "big.iso" in texts
    assert spacemap.main_kind(root.children[0]) == "Videos"
    assert spacemap.main_kind(next(k for k in root.children if k.name == "Chain")) == "AI models"
    assert [f.name for f in spacemap.kind_files(root, "Videos")] == ["film.mp4", "clip.mkv"]
    assert spacemap.kind_of(".MP4".lower()) == "Videos" and spacemap.kind_of("") == "No extension"
    assert spacemap.extension(".bashrc") == "" and spacemap.extension("a.tar.gz") == ".gz"


# ---- gdu ----

def test_find_gdu_looks_in_the_settings_then_the_download_then_the_path_then_program_files(tmp_path):
    chosen = tmp_path / "mine" / "gdu.exe"
    tools = tmp_path / "tools"
    drive = tmp_path / "X"
    for p in (chosen, tools / "gdu.exe", drive / "Program Files" / "gdu" / "gdu.exe"):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"MZ")
    env = {"SystemDrive": str(drive)}
    none = lambda name: None  # noqa: E731
    assert spacemap.find_gdu(str(chosen), str(tools), which=none, environ=env) == str(chosen)
    assert spacemap.find_gdu("", str(tools), which=none, environ=env) == str(tools / "gdu.exe")
    assert spacemap.find_gdu("", "", which=lambda n: "/usr/bin/gdu-go" if n == "gdu-go" else None, environ=env) == "/usr/bin/gdu-go"
    assert spacemap.find_gdu("", "", which=none, environ=env) == str(drive / "Program Files" / "gdu" / "gdu.exe")
    assert spacemap.find_gdu(str(tmp_path / "gone.exe"), "", which=none, environ={}) == ""


def test_knows_lean_reads_the_help_text(tmp_path):
    exe = tmp_path / "gdu.exe"
    exe.write_bytes(b"MZ")

    class Done:
        def __init__(self, out):
            self.stdout, self.stderr = out, b""
    assert spacemap.knows_lean(str(exe), run=lambda *a, **k: Done(b"  --ianitor   Ianitor's lean export")) is True
    other = tmp_path / "stock.exe"
    other.write_bytes(b"MZ")
    assert spacemap.knows_lean(str(other), run=lambda *a, **k: Done(b"  --show-disks")) is False


def test_the_command_line(tmp_path):
    folder = str(tmp_path)
    argv = spacemap.gdu_command("gdu.exe", folder, "out.json", lean=True)
    assert argv == ["gdu.exe", "-n", "-p", "--ianitor", "--min-file-size", "64K", "--min-dir-size", "64K", "-o", "out.json", folder]
    assert spacemap.gdu_command("gdu", folder, "o.json", lean=False) == ["gdu", "-n", "-p", "-o", "o.json", folder]
    root = os.path.abspath(os.sep)                                  # a whole drive keeps gdu's own limits
    assert spacemap.gdu_command("gdu", root, "o.json", lean=True) == ["gdu", "-n", "-p", "--ianitor", "-o", "o.json", root]
    assert spacemap.gdu_command("gdu", "C:", "o.json", lean=False)[-1] == "C:\\"


class FakeGdu:
    """Stands in for ``subprocess.Popen``: writes ``text`` where ``-o`` says, as gdu would, and ends with ``code``."""

    def __init__(self, text, code=0, err=b""):
        self.text, self.code, self.err = text, code, err
        self.calls = []

    def __call__(self, argv, **kwargs):
        self.calls.append(argv)
        out = argv[argv.index("-o") + 1]
        if self.code == 0:
            with open(out, "w", encoding="utf-8") as f:
                f.write(self.text)
        fake = self

        class Proc:
            returncode = fake.code

            def communicate(self, timeout=None):
                return b"", fake.err

            def kill(self):
                pass
        return Proc()


def test_scan_runs_gdu_reads_its_list_and_removes_it(tmp_path):
    fake = FakeGdu(gdu_json(TREE, {"ianitor_source": "walk"}))
    work = tmp_path / "work"
    result = spacemap.scan("gdu.exe", str(tmp_path / "ROOT"), str(work), lean=True, popen=fake)
    assert result.root.name == str(tmp_path / "ROOT") and result.source == "walk" and result.seconds >= 0
    assert "--ianitor" in fake.calls[0]
    assert os.listdir(work) == []


def test_a_failing_gdu_says_why(tmp_path):
    fake = FakeGdu("", code=1, err=b"some noise\nopen C:\\nope: The system cannot find the file specified.\n")
    with pytest.raises(spacemap.GduFailed, match="cannot find"):
        spacemap.scan("gdu.exe", "C:\\nope", str(tmp_path / "w"), lean=False, popen=fake)


def test_the_faster_read_goes_through_the_administrator_prompt(tmp_path):
    seen = []

    def start_elevated(argv, cancel):
        seen.append(argv)
        out = argv[argv.index("-o") + 1]
        with open(out, "w", encoding="utf-8") as f:
            f.write(gdu_json(TREE, {"ianitor_source": "mft"}))
        return 0
    result = spacemap.scan("gdu.exe", "R", str(tmp_path / "w"), elevated=True, lean=True, start_elevated=start_elevated)
    assert result.source == "mft" and seen
    with pytest.raises(spacemap.AdminRefused):
        spacemap.scan("gdu.exe", "R", str(tmp_path / "w"), elevated=True, lean=True, start_elevated=lambda a, c: None)


# ---- the download ----

class FakeResponse(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def test_the_download_is_kept_only_when_its_checksum_matches(tmp_path):
    data = b"MZ" + b"x" * 200000
    good = hashlib.sha256(data).hexdigest()
    seen, asked = [], []
    path = spacemap.download_gdu(str(tmp_path / "tools"), progress=lambda d, t: seen.append((d, t)),
                                 urlopen=lambda request, timeout: asked.append(request) or FakeResponse(data), sha256=good)
    assert asked[0].full_url == spacemap.GDU_URL and asked[0].get_header("User-agent") == "Dossier"      # rclone.org refuses Python's name
    assert open(path, "rb").read() == data and seen[-1] == (len(data), len(data))
    os.remove(path)
    with pytest.raises(ValueError):
        spacemap.download_gdu(str(tmp_path / "tools"), urlopen=lambda url, timeout: FakeResponse(data), sha256="0" * 64)
    assert os.listdir(tmp_path / "tools") == []
    token = CancelToken()
    token.cancel()
    with pytest.raises(InterruptedError):
        spacemap.download_gdu(str(tmp_path / "tools"), cancel=token, urlopen=lambda url, timeout: FakeResponse(data), sha256=good)
    assert os.listdir(tmp_path / "tools") == []


def test_the_pinned_gdu_is_the_released_one():
    assert spacemap.GDU_URL.endswith(f"/releases/download/{spacemap.GDU_RELEASE}/gdu.exe")
    assert len(spacemap.GDU_SHA256) == 64
