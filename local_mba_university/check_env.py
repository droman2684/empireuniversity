"""Environment and dependency verification script for Local MBA University."""

import importlib
import sys
from pathlib import Path

REQUIRED_PACKAGES = [
    "fastapi",
    "uvicorn",
    "jinja2",
    "multipart",
    "pydantic",
]

REQUIRED_DIRS = [
    "engines",
    "data",
    "static/css",
    "static/textbooks",
    "templates",
]


def main() -> int:
    root = Path(__file__).resolve().parent
    print(f"Python version: {sys.version.split()[0]}")
    print(f"Executable:     {sys.executable}")
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    print(f"In virtualenv:  {in_venv}")

    missing_dirs = [d for d in REQUIRED_DIRS if not (root / d).is_dir()]
    if missing_dirs:
        print(f"MISSING DIRECTORIES: {missing_dirs}")
        return 1
    print("Directory structure: OK")

    missing_pkgs = []
    for pkg in REQUIRED_PACKAGES:
        try:
            importlib.import_module(pkg)
        except ImportError:
            missing_pkgs.append(pkg)

    if missing_pkgs:
        print(f"MISSING PACKAGES: {missing_pkgs}")
        print("Install with: pip install -r requirements.txt")
        return 1

    print("All required dependencies: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
