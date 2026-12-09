#!/usr/bin/env python3
"""Tests for check_dependencies.py, run against the fixtures/ tree.

Run: python3 test_check_dependencies.py  (or pytest)

The fixtures cover the two false-positive classes this tool exists to
avoid: stdlib imports and local imports must never be reported as missing
pip packages.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "check_dependencies", HERE / "check_dependencies.py"
)
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)

FIXTURES = HERE / "fixtures"


def test_missing_package_is_found_and_attributed():
    missing, _ = cd.find_missing(FIXTURES)
    assert "definitely_not_installed_pkg_xyz" in missing
    assert missing["definitely_not_installed_pkg_xyz"]["scripts"] == ["uses_missing.py"]


def test_stdlib_is_never_missing():
    missing, _ = cd.find_missing(FIXTURES)
    for name in ("os", "json", "sys", "collections"):
        assert name not in missing


def test_local_sibling_is_never_missing():
    missing, _ = cd.find_missing(FIXTURES)
    assert "helper_local" not in missing
    assert "pkgfixture" not in missing


def test_relative_import_is_ignored():
    imports = cd.extract_imports(FIXTURES / "pkgfixture" / "inner.py")
    assert imports == set()


def test_import_to_pip_mapping():
    assert cd.IMPORT_TO_PIP["PIL"] == "Pillow"
    assert cd.IMPORT_TO_PIP["yaml"] == "PyYAML"
    assert cd.IMPORT_TO_PIP["cv2"] == "opencv-python"
    assert cd.IMPORT_TO_PIP["dotenv"] == "python-dotenv"


def test_scan_attributes_imports_to_scripts():
    usage = cd.scan_folder(FIXTURES)
    assert usage["definitely_not_installed_pkg_xyz"] == {"uses_missing.py"}
    assert usage["helper_local"] == {"uses_local.py"}


def test_main_exit_codes():
    assert cd.main([str(FIXTURES)]) == 1          # something missing
    assert cd.main([str(FIXTURES / "pkgfixture")]) == 0  # nothing third-party
    assert cd.main(["/nonexistent-folder-xyz"]) == 2


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    sys.exit(1 if failed else 0)
