# Ideas (not planned yet)

## PDF as plain text (Erlend, 4 Dec 2026)

Erlend: "a pdftotext option for dossier seems nice." Raised in the Ianitor secondary backup tools thread, where every
backup tool was turned down but this one was kept as an idea for Dossier itself.

What it would be: an action on a PDF ("Show as text" or "Save as text") that gives the PDF's text as plain text, opened
in Dossier's own notepad or saved beside the file. Useful for copying text out, for searching, and as a fallback when
the PDF view fails.

Engines checked on 4 Dec 2026:
- Xpdf's `pdftotext` 4.06 (xpdfreader.com, `xpdf-tools-win-4.06.zip`): GPL-2/3, 1.4 MB, 64-bit, imports only
  kernel32, ole32 and shell32. Its source is about 6 MB with FreeType, libpng and zlib. Dossier is GPL-3-or-later, so
  the licence fits; for Ianitor its source would go on the stick (Ianitor rule 1310A).
- Qt's QtPdf, which Dossier already uses: `QPdfDocument.getAllText(page)` gives each page's text with nothing new to
  ship. Probably the cheapest way, and worth checking first.

Not decided: which engine, the action's name, and where the text goes.
