"""Build a reproducible source or web archive in target/dist without overwriting files."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WEB_FILES = (
    "html/index.html", "html/manifest.webmanifest", "html/sw.js",
    "html/icon-192.png", "html/icon-512.png",
)
ROOT_FILES = (
    ".gitignore", "AGENTS.md", "CLAUDE.md", "LICENSE", "README.md", "VERSION",
    "depreciation.py", "requirements.txt", *WEB_FILES,
)
SOURCE_DIRS = ("lib", "docs", "examples", "tests", "util")
EXCLUDED_NAMES = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".venv", "venv", "bin", "target", "tmp", "secrets", "node_modules"}


def source_files(*, web: bool = False) -> list[Path]:
    """Use an explicit source allowlist and reject linked files or directories."""
    files = []
    for name in (WEB_FILES if web else ROOT_FILES):
        path = ROOT / name
        if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or unsafe required source: {name}")
        files.append(path)

    def collect(directory: Path) -> None:
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"Missing or unsafe source directory: {directory.relative_to(ROOT)}")
        for path in sorted(directory.iterdir()):
            if path.name in EXCLUDED_NAMES or path.name.startswith(".env") or path.suffix in {".pyc", ".pyo", ".key", ".p12", ".pfx"}:
                continue
            if path.is_symlink():
                raise ValueError(f"Refusing symbolic link: {path.relative_to(ROOT)}")
            if path.is_dir():
                collect(path)
            elif path.is_file():
                files.append(path)
            else:
                raise ValueError(f"Refusing non-regular source: {path.relative_to(ROOT)}")

    if not web:
        for name in SOURCE_DIRS:
            collect(ROOT / name)
    return sorted(files, key=lambda p: p.relative_to(ROOT).as_posix())


def create_archive(*, web: bool = False) -> Path:
    """Create a deterministic archive; an existing distributable is never overwritten."""
    files = source_files(web=web)
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\+m(?:0|[1-9][0-9]*)", version):
        raise ValueError("VERSION must use a.b.c+mN")
    for path in (ROOT / "target", ROOT / "target" / "dist"):
        if path.is_symlink():
            raise ValueError(f"Refusing linked distribution directory: {path.relative_to(ROOT)}")
        path.mkdir(exist_ok=True)
    name = "stabila-pwa" if web else "depreciation"
    prefix = "" if web else "depreciation/"
    dest = ROOT / "target" / "dist" / f"{name}-{version}.zip"
    with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            info = zipfile.ZipInfo(prefix + path.relative_to(ROOT).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compresslevel=9)
    with zipfile.ZipFile(dest) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archive integrity check failed; incomplete output preserved for review.")
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web", action="store_true", help="Package the html/ directory with its five static assets, excluding data.")
    args = parser.parse_args(argv)
    try:
        dest = create_archive(web=args.web)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(dest.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
