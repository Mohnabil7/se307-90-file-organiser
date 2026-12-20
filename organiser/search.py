"""Searching files by name and by what is written inside them.

Supported contents:
    - plain text and code files (.txt, .md, .py, .csv, .json, ...)
    - Word (.docx), Excel (.xlsx) and PowerPoint (.pptx) files
    - PDF files, only if the optional 'pypdf' package is installed

Office files (.docx/.xlsx/.pptx) are ZIP archives that contain XML files,
so they can be read with the standard library (zipfile + xml.etree).
Images, audio and video are only matched by their file name.
"""

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

TEXT_EXTENSIONS = {".txt", ".md", ".py", ".ipynb", ".csv", ".json", ".html", ".css", ".js",
                   ".java", ".c", ".cpp", ".log", ".ini", ".xml"}
OFFICE_EXTENSIONS = {".docx", ".xlsx", ".pptx"}
PDF_EXTENSION = ".pdf"

MAX_FILE_SIZE = 20 * 1024 * 1024  # skip very large files (20 MB)
MAX_HITS_PER_FILE = 3
SNIPPET_WIDTH = 40  # characters shown before and after the match

try:
    import logging

    from pypdf import PdfReader  # optional
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # no warnings for damaged PDFs
except ImportError:
    PdfReader = None


# ---------- reading text out of different file types ----------
# Every reader returns a list of (place, text) pairs,
# e.g. ("line 4", "..."), ("slide 2", "..."), ("sheet 1", "...").

def read_text_file(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return [(f"line {number}", line.rstrip("\n")) for number, line in enumerate(f, start=1)]


def _xml_texts(xml_bytes, tag_name):
    """Return the text of every element called `tag_name` (namespace ignored)."""
    root = ET.fromstring(xml_bytes)
    return [element.text or "" for element in root.iter() if element.tag.split("}")[-1] == tag_name]


def _number_in_name(name):
    """'ppt/slides/slide12.xml' -> 12 (used to sort slides and sheets)."""
    found = re.search(r"(\d+)\.xml$", name)
    return int(found.group(1)) if found else 0


def read_docx(path):
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    pairs = []
    paragraph_number = 0
    for element in root.iter():
        if element.tag.split("}")[-1] == "p":  # one paragraph
            paragraph_number += 1
            text = "".join(t.text or "" for t in element.iter() if t.tag.split("}")[-1] == "t")
            if text.strip():
                pairs.append((f"paragraph {paragraph_number}", text))
    return pairs


def read_pptx(path):
    pairs = []
    with zipfile.ZipFile(path) as archive:
        slides = [n for n in archive.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)]
        for name in sorted(slides, key=_number_in_name):
            text = " ".join(t for t in _xml_texts(archive.read(name), "t") if t.strip())
            if text:
                pairs.append((f"slide {_number_in_name(name)}", text))
    return pairs


def read_xlsx(path):
    pairs = []
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in root:  # each <si> is one shared string
                shared.append("".join(t.text or "" for t in item.iter() if t.tag.split("}")[-1] == "t"))
        sheets = [n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
        for name in sorted(sheets, key=_number_in_name):
            root = ET.fromstring(archive.read(name))
            values = []
            for cell in root.iter():
                if cell.tag.split("}")[-1] != "c":
                    continue
                kind = cell.get("t")
                for child in cell.iter():
                    tag = child.tag.split("}")[-1]
                    if tag == "v" and child.text is not None:
                        if kind == "s" and child.text.isdigit() and int(child.text) < len(shared):
                            values.append(shared[int(child.text)])
                        else:
                            values.append(child.text)
                    elif tag == "t" and kind == "inlineStr":
                        values.append(child.text or "")
            text = " | ".join(v for v in values if v.strip())
            if text:
                pairs.append((f"sheet {_number_in_name(name)}", text))
    return pairs


def read_pdf(path):
    reader = PdfReader(str(path))
    return [(f"page {number}", page.extract_text() or "")
            for number, page in enumerate(reader.pages, start=1)]


def read_contents(path):
    """Return the (place, text) pairs of a file, or [] if its contents are not searchable."""
    extension = path.suffix.lower()
    if extension in TEXT_EXTENSIONS or extension == "":  # README, LICENSE, ... are usually text
        return read_text_file(path)
    if extension == ".docx":
        return read_docx(path)
    if extension == ".pptx":
        return read_pptx(path)
    if extension == ".xlsx":
        return read_xlsx(path)
    if extension == PDF_EXTENSION and PdfReader is not None:
        return read_pdf(path)
    return []


def can_read_contents(path):
    extension = path.suffix.lower()
    if extension == PDF_EXTENSION:
        return PdfReader is not None
    return extension in TEXT_EXTENSIONS or extension in OFFICE_EXTENSIONS or extension == ""


# ---------- searching ----------

def make_snippet(text, start, length):
    """Cut a short piece of text around a match, with '...' where it was cut."""
    left = max(0, start - SNIPPET_WIDTH)
    right = min(len(text), start + length + SNIPPET_WIDTH)
    snippet = " ".join(text[left:right].split())  # also removes line breaks / double spaces
    if left > 0:
        snippet = "..." + snippet
    if right < len(text):
        snippet = snippet + "..."
    return snippet


def list_all_files(folder):
    """All files in the folder and its sub-folders, skipping hidden files and folders."""
    folder = Path(folder)
    files = []
    for path in folder.rglob("*"):
        relative_parts = path.relative_to(folder).parts
        if any(part.startswith(".") for part in relative_parts):
            continue
        if path.is_file():
            files.append(path)
    return sorted(files, key=lambda p: str(p).lower())


def search_file(path, query):
    """Search one file and return a result dict (check is_match() to see if it matched).

    {"path": Path, "name_match": bool, "hits": [(place, snippet), ...], "error": str}
    """
    query_lower = query.lower()
    result = {"path": path, "name_match": query_lower in path.name.lower(), "hits": [], "error": ""}

    if can_read_contents(path):
        try:
            if path.stat().st_size <= MAX_FILE_SIZE:
                for place, text in read_contents(path):
                    position = text.lower().find(query_lower)
                    if position != -1:
                        result["hits"].append((place, make_snippet(text, position, len(query))))
                        if len(result["hits"]) >= MAX_HITS_PER_FILE:
                            break
        except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError, ValueError) as error:
            # Damaged or unusual file: report it, but keep searching the others.
            result["error"] = f"could not read contents ({type(error).__name__})"
        except Exception as error:  # pypdf can raise its own error types
            result["error"] = f"could not read contents ({type(error).__name__})"

    return result


def is_match(result):
    return result["name_match"] or bool(result["hits"])


def search_folder(folder, query):
    """Search every file in the folder (and sub-folders) for `query`.

    Returns (results, skipped): matching results, and the number of files
    whose contents could not be read.
    """
    query = query.strip()
    if not query:
        raise ValueError("The search text is empty.")
    results = []
    skipped = 0
    for path in list_all_files(folder):
        result = search_file(path, query)
        if result["error"]:
            skipped += 1
        if is_match(result):
            results.append(result)
    return results, skipped
