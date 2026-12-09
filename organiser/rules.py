"""Category rules: which file extension goes to which folder.

The rules are a dictionary like {"Images": [".jpg", ".png"], ...}.
They can be loaded from a JSON file so the user can change them
without touching the code.
"""

import json
from pathlib import Path

# Used when no rules file is given, or when the rules file is broken.
DEFAULT_RULES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".md", ".odt", ".rtf"],
    "Spreadsheets": [".xls", ".xlsx", ".csv", ".ods"],
    "Presentations": [".ppt", ".pptx", ".odp", ".key"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"],
    "Video": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code": [".py", ".ipynb", ".js", ".html", ".css", ".java", ".c", ".cpp", ".json"],
}

# Files whose extension is not in any category go here.
OTHER_FOLDER = "Others"


def normalise_rules(rules):
    """Return a clean copy of the rules: lower-case extensions that start with a dot.

    Raises ValueError if the structure is wrong, so a bad JSON file
    is reported clearly instead of crashing later.
    """
    if not isinstance(rules, dict):
        raise ValueError("Rules must be a dictionary of {category: [extensions]}.")

    clean = {}
    for category, extensions in rules.items():
        if not isinstance(category, str) or not category.strip():
            raise ValueError(f"Invalid category name: {category!r}")
        if not isinstance(extensions, list):
            raise ValueError(f"Extensions of '{category}' must be a list.")
        clean_list = []
        for ext in extensions:
            if not isinstance(ext, str) or not ext.strip():
                raise ValueError(f"Invalid extension in '{category}': {ext!r}")
            ext = ext.strip().lower()
            if not ext.startswith("."):
                ext = "." + ext
            clean_list.append(ext)
        clean[category.strip()] = clean_list
    return clean


def load_rules(path):
    """Load rules from a JSON file.

    If the file is missing or invalid, print a warning and use DEFAULT_RULES.
    """
    path = Path(path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return normalise_rules(data)
    except FileNotFoundError:
        print(f"[warning] Rules file not found: {path}. Using default rules.")
    except json.JSONDecodeError as error:
        print(f"[warning] Rules file is not valid JSON ({error}). Using default rules.")
    except ValueError as error:
        print(f"[warning] {error} Using default rules.")
    return normalise_rules(DEFAULT_RULES)


def save_rules(rules, path):
    """Write rules to a JSON file (used to create the default config file)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rules, f, indent=4)


def build_lookup(rules):
    """Turn {category: [exts]} into {ext: category} for fast lookup.

    If an extension appears in two categories, the first one wins.
    """
    lookup = {}
    for category, extensions in rules.items():
        for ext in extensions:
            lookup.setdefault(ext, category)
    return lookup


def get_category(filename, lookup):
    """Return the category folder name for a file name."""
    extension = Path(filename).suffix.lower()
    return lookup.get(extension, OTHER_FOLDER)
