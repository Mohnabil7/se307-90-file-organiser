"""Create a folder full of made-up files to try the organiser safely.

Run:  python tools/make_demo_folder.py            (creates ./demo_folder)
      python tools/make_demo_folder.py my_test     (creates ./my_test)

All files are small dummy files with made-up text; no real data is used.
Text, Word, Excel and PowerPoint files get real (made-up) contents, so the
search option (8) has something to find, e.g. try searching for "python".
"""

import os
import sys
import time
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

# ---------- tiny Office file writers (standard library only) ----------

def write_docx(path, paragraphs):
    """Write a minimal Word document with one paragraph per string."""
    body = "".join(f"<w:p><w:r><w:t xml:space=\"preserve\">{escape(p)}</w:t></w:r></w:p>" for p in paragraphs)
    files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>'),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>'),
        "word/document.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:body>{body}</w:body></w:document>'),
    }
    _write_zip(path, files)


def write_xlsx(path, rows):
    """Write a minimal Excel workbook with one sheet; rows is a list of lists of strings."""
    xml_rows = []
    for r, row in enumerate(rows, start=1):
        cells = "".join(
            f'<c r="{chr(65 + c)}{r}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>'
            for c, value in enumerate(row))
        xml_rows.append(f'<row r="{r}">{cells}</row>')
    files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>'),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>'),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>'),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>'),
        "xl/worksheets/sheet1.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData>{"".join(xml_rows)}</sheetData></worksheet>'),
    }
    _write_zip(path, files)


def write_pptx(path, slides):
    """Write the slide text of a presentation (one string per slide).

    Note: this is a simplified file made only for the search demo. It contains
    the slide XML that the search reads, but not the theme and layouts that
    PowerPoint needs to open it.
    """
    files = {"[Content_Types].xml": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="xml" ContentType="application/xml"/></Types>')}
    for number, text in enumerate(slides, start=1):
        files[f"ppt/slides/slide{number}.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            f'<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>{escape(text)}</a:t></a:r></a:p>'
            '</p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
    _write_zip(path, files)


def write_pdf(path, lines):
    """Write a minimal one-page PDF that shows the given lines of (ASCII) text."""
    def pdf_text(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    text_ops = " ".join(f"({pdf_text(line)}) Tj 0 -20 Td" for line in lines)
    stream = f"BT /F1 14 Tf 72 720 Td {text_ops} ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    data = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(data))
        data += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_start = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    data += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    data += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref_start)
    Path(path).write_bytes(data)


def _write_zip(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)


# ---------- demo folder ----------

TEXT_CONTENTS = {
    "todo.txt": "Finish the Python project\nBuy groceries\nCall the bank about the card",
    "script.py": "# Small Python script\nfor i in range(3):\n    print('hello', i)\n",
    "notebook.ipynb": '{"cells": [{"cell_type": "markdown", "source": ["Week 7: files in Python"]}]}',
    "grades.csv": "name,course,grade\nAli,SE307 Python,85\nSara,Statistics,90\n",
    "README": "Notes for the house renovation: new roof and garden.",
    "unknown_file.xyz": "random bytes",
}
OFFICE_CONTENTS = {
    "cv_draft.docx": ("docx", ["Curriculum Vitae", "Skills: Python, Excel, teamwork",
                               "Experience: summer internship at a design office"]),
    "budget.xlsx": ("xlsx", [["Item", "Cost"], ["Rent", "5000"], ["Python course", "300"],
                             ["Internet", "250"]]),
    "slides_week7.pptx": ("pptx", ["Week 7: Files and Errors", "Reading CSV files in Python",
                                   "try / except examples"]),
    "lecture_notes.pdf": ("pdf", ["Lecture notes - Week 9", "Python modules and packages",
                                  "Virtual environments with venv"]),
}
OTHER_FILES = ["holiday_photo.jpg", "screenshot.png", "logo.svg",
               "song.mp3", "voice_note.m4a", "clip.mp4", "backup.zip",
               "Photo.JPG"]  # upper-case extension -> must still go to Images

# Spread modification dates over a few months to test "organise by date".
MONTHS_AGO = [0, 1, 2, 5]


def make_demo_folder(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    for name, text in TEXT_CONTENTS.items():
        (folder / name).write_text(text, encoding="utf-8")
    writers = {"docx": write_docx, "xlsx": write_xlsx, "pptx": write_pptx, "pdf": write_pdf}
    for name, (kind, content) in OFFICE_CONTENTS.items():
        writers[kind](folder / name, content)
    for name in OTHER_FILES:
        (folder / name).write_text(f"Demo file: {name}\n", encoding="utf-8")

    names = sorted(list(TEXT_CONTENTS) + list(OFFICE_CONTENTS) + OTHER_FILES)
    now = time.time()
    for index, name in enumerate(names):
        age_days = MONTHS_AGO[index % len(MONTHS_AGO)] * 30
        timestamp = now - age_days * 24 * 3600
        os.utime(folder / name, (timestamp, timestamp))
    return folder, len(names)


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "demo_folder"
    created, count = make_demo_folder(target)
    print(f"Created {count} demo files in: {created.resolve()}")
