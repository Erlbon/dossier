"""Cloud services in the window: adding one (rclone found, the service and its settings asked, the remote made, the connection saved) and
the settings dialog made from rclone's own list."""
import pytest

pytest.importorskip("PyQt6")
from dossier.core import rcloneclient, servers  # noqa: E402
from dossier.gui.cloud_services import CloudServiceDialog  # noqa: E402
from tests.test_gui_commander import app, world  # noqa: E402,F401
from tests.test_servers_gui import wait  # noqa: E402

SERVICES = [
    {"Name": "b2", "Description": "Backblaze B2", "Options": [
        {"Name": "account", "Required": True, "Sensitive": True, "Type": "string", "Help": "Key ID"},
        {"Name": "key", "Required": True, "Sensitive": True, "Type": "string"},
        {"Name": "hard_delete", "Type": "bool", "DefaultStr": "false"},
        {"Name": "chunk_size", "Advanced": True, "Type": "SizeSuffix"}]},
    {"Name": "s3", "Description": "Amazon S3 Compliant Storage Providers", "Options": [
        {"Name": "provider", "Type": "string", "Examples": [{"Value": "AWS"}, {"Value": "Minio"}]},
        {"Name": "region", "Type": "string", "Provider": "AWS"},
        {"Name": "endpoint", "Type": "string", "Provider": "!AWS"}]},
    {"Name": "onedrive", "Description": "Microsoft OneDrive", "Options": [
        {"Name": "client_id", "Type": "string"}, {"Name": "region", "Type": "string"}]},
]


def test_the_dialog_asks_the_common_settings_and_only_those_that_fit_the_flavour(world):
    win = world[0]
    dlg = CloudServiceDialog(win, SERVICES)
    assert list(dlg._fields) == ["account", "key", "hard_delete"]                     # the advanced one waits for the tick
    dlg._fields["account"].setText("id1")
    dlg._fields["key"].setText("secret")
    assert dlg.values() == {"account": "id1", "key": "secret"}                       # a tick left as rclone's default is not sent
    dlg._fields["hard_delete"].setChecked(True)
    assert dlg.values()["hard_delete"] == "true"
    dlg.advanced.setChecked(True)
    assert "chunk_size" in dlg._fields and dlg._fields["account"].text() == "id1"    # what was typed survives the rebuild
    dlg.service_box.setCurrentIndex(dlg.service_box.findData("s3"))
    dlg._fields["provider"].setCurrentText("AWS")
    dlg._fields["region"].setText("eu-north-1")
    dlg._fields["endpoint"].setText("ignored")
    assert dlg.values() == {"provider": "AWS", "region": "eu-north-1"}               # an endpoint is not for AWS
    dlg.service_box.setCurrentIndex(dlg.service_box.findData("onedrive"))
    assert list(dlg._fields) == ["region"]                                           # rclone brings its own app: no client id to ask


def test_adding_a_cloud_service_makes_the_remote_then_saves_the_connection_without_a_secret(world, monkeypatch, tmp_path):
    win, *_ = world
    made = []
    monkeypatch.setattr(servers, "get_secret", lambda account: "the-key")
    monkeypatch.setattr(type(win), "rclone_exe", lambda self: "rclone-program")
    monkeypatch.setattr(rcloneclient, "providers", lambda exe, conf, key: SERVICES)
    monkeypatch.setattr(rcloneclient, "create_remote", lambda exe, conf, key, name, service, values, cancel=None: made.append((name, service, values)))

    def answer(self, dlg):
        if hasattr(dlg, "service_box"):
            dlg.service_box.setCurrentIndex(dlg.service_box.findData("b2"))
            dlg._fields["account"].setText("id1")
            dlg._fields["key"].setText("secret")
        else:
            dlg.name.setText("Backups")
            dlg.protocol.setCurrentIndex(dlg.protocol.findData("rclone"))
        return True
    monkeypatch.setattr(type(win), "_ask_server", answer)
    win.add_server()
    wait(win, lambda: win.connections())
    (conn,) = win.connections()
    assert conn.protocol == "rclone" and conn.service == "b2" and conn.read_only and conn.host.startswith("rc-")
    assert made == [(conn.host, "b2", {"account": "id1", "key": "secret"})]
    assert "secret" not in win.settings.value("servers/list", "")
    assert win.server_items()[0].detail == "Cloud service  b2  (read-only)"
