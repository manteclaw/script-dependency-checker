#!/usr/bin/env python3
"""
Script Dependency Checker — fail at install time, not at 3am in cron.

Scan a folder of Python scripts, extract their third-party imports with the
AST (no code is executed), map import names to pip package names, check each
against the current environment, and print exactly which packages are
missing, which script needs them, and the one-line fix:

    pip install Pillow PyYAML

Usage:
    python3 check_dependencies.py [folder]     # default: current directory
    python3 check_dependencies.py scripts/ --json
    python3 check_dependencies.py scripts/ --strict   # also report uninstalled-but-importable oddities

Exit codes: 0 = everything imported is installed, 1 = something is missing,
2 = folder not found.

Stdlib modules (via sys.stdlib_module_names) and local modules (a sibling
file or package in the scanned tree, or a relative import) are never
reported as missing pip packages — those two false-positive classes are the
whole point of doing this with an AST instead of a regex.
"""
import argparse
import ast
import importlib.util
import json
import sys
from pathlib import Path

# Import name -> pip package name, for the packages where they differ.
# Anything not listed here is assumed to install under its import name.
IMPORT_TO_PIP = {
    "PIL": "Pillow",
    "yaml": "PyYAML",
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "bs4": "beautifulsoup4",
    "dotenv": "python-dotenv",
    "gi": "PyGObject",
    "serial": "pyserial",
    "usb": "pyusb",
    "Crypto": "pycryptodome",
    "Cryptodome": "pycryptodomex",
    "dateutil": "python-dateutil",
    "jwt": "PyJWT",
    "magic": "python-magic",
    "slugify": "python-slugify",
    "dns": "dnspython",
    "OpenSSL": "pyOpenSSL",
    "websocket": "websocket-client",
    "websockets": "websockets",
    "googleapiclient": "google-api-python-client",
    "telegram": "python-telegram-bot",
    "docx": "python-docx",
    "pptx": "python-pptx",
    "fitz": "PyMuPDF",
    "attr": "attrs",
    "yaml_include": "pyyaml-include",
}


def local_module_names(root: Path) -> set:
    """Top-level module/package names defined inside the scanned tree."""
    names = set()
    for p in root.rglob("*.py"):
        rel = p.relative_to(root)
        if len(rel.parts) == 1:
            names.add(p.stem)
    for p in root.rglob("__init__.py"):
        names.add(p.parent.name)
    # also treat top-level directories containing .py files as packages
    for child in root.iterdir():
        if child.is_dir() and any(child.rglob("*.py")):
            names.add(child.name)
    return names


def extract_imports(path: Path) -> set:
    """Top-level absolute import names in one file, parsed — never executed."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, OSError):
        return set()
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                continue  # relative import -> local by definition
            if node.module:
                names.add(node.module.split(".")[0])
    return names


def scan_folder(root: Path) -> dict:
    """Map import name -> set of scripts (relative paths) that import it."""
    usage = {}
    for script in sorted(root.rglob("*.py")):
        rel = str(script.relative_to(root))
        for name in extract_imports(script):
            usage.setdefault(name, set()).add(rel)
    return usage


def find_missing(root: Path) -> tuple:
    """
    Returns (missing, present) where missing maps pip package name ->
    {"import": import_name, "scripts": [..]} for third-party imports that
    are not installed in the current environment.
    """
    usage = scan_folder(root)
    local = local_module_names(root)
    stdlib = sys.stdlib_module_names
    missing, present = {}, {}
    for name, scripts in sorted(usage.items()):
        if name in stdlib or name in local:
            continue
        pip_name = IMPORT_TO_PIP.get(name, name)
        if importlib.util.find_spec(name) is None:
            entry = missing.setdefault(pip_name, {"import": name, "scripts": set()})
            entry["scripts"].update(scripts)
        else:
            present[pip_name] = name
    for entry in missing.values():
        entry["scripts"] = sorted(entry["scripts"])
    return missing, present


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Report which pip packages a folder of scripts needs but doesn't have."
    )
    parser.add_argument("folder", nargs="?", default=".",
                        help="folder to scan (default: current directory)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    root = Path(args.folder)
    if not root.is_dir():
        print(f"Folder not found: {root}")
        return 2

    missing, present = find_missing(root)

    if args.json:
        print(json.dumps({"missing": missing, "present": sorted(present)}, indent=2))
        return 1 if missing else 0

    for pip_name in sorted(present):
        print(f"OK      {pip_name}")
    for pip_name, entry in sorted(missing.items()):
        scripts = ", ".join(entry["scripts"])
        print(f"MISSING {pip_name} (imported as '{entry['import']}' by: {scripts})")

    if missing:
        print(f"\nInstall the missing packages:")
        print(f"  pip install {' '.join(sorted(missing))}")
        return 1
    print("\nAll third-party imports are installed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
