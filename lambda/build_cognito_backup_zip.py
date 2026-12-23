#!/usr/bin/env python3
"""Build the deployment ZIP for the Cognito User Data Backup Lambda.

Output: dist/cognito_backup.zip — handler at the ZIP root
(entry: cognito_backup_handler.handler) plus the `cognito_backup` package.
Boto3 is provided by the AWS Lambda runtime (stdlib-only packaging).

Reproducibility / portability contract (MAYS-ORDERS-MODULE-BUILDER-HARDENING-01,
F1; MOS-ARTIFACT-PORTABILITY-01):
- All runtime sources live in this repository: this script, the handler at
  `lambda/cognito_backup_handler.py` and the package at `<repo-root>/cognito_backup/`.
- Python source bytes are normalized to LF (CRLF and lone CR become LF), so Git
  checkout settings cannot change the archive.
- Entries are written in deterministic handler-then-sorted-package order with a
  FIXED timestamp (1980-01-01), fixed permissions, explicit MS-DOS platform
  marker (`create_system = 0`) and ZIP_STORED (host/zlib independent).
- `__pycache__/` and `tests/` are deliberately NOT packaged (the historical
  artifact 492b0c54… accidentally contained .pyc files; runtime content is
  byte-identical, see HARDENING-01 report).

Usage:
    cd lambda && python3 build_cognito_backup_zip.py
"""
from __future__ import annotations

import hashlib
import pathlib
import zipfile

LAMBDA_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = LAMBDA_DIR.parent
DIST_DIR = LAMBDA_DIR / "dist"
ZIP_PATH = DIST_DIR / "cognito_backup.zip"
PACKAGE_DIR = REPO_ROOT / "cognito_backup"
PACKAGE_ROOT = PACKAGE_DIR
HANDLER = LAMBDA_DIR / "cognito_backup_handler.py"

# Fixed timestamp → deterministic archive (reproducible-builds convention).
ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
ZIP_FILE_MODE = 0o644 << 16
ZIP_CREATE_SYSTEM = 0
ZIP_COMPRESSION = zipfile.ZIP_STORED

EXCLUDED_DIRS = {"__pycache__", "tests"}


def _normalize_newlines(source: bytes) -> bytes:
    """Use canonical LF bytes so Git checkout settings cannot change ZIPs."""
    return source.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def _package_files() -> list:
    if not PACKAGE_DIR.is_dir():
        raise FileNotFoundError(f"Missing package directory: {PACKAGE_DIR}")
    files = []
    for path in PACKAGE_DIR.rglob("*.py"):
        rel = path.relative_to(PACKAGE_ROOT)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        files.append((path, f"cognito_backup/{rel.as_posix()}"))
    return sorted(files, key=lambda item: item[1])


def build(zip_path: pathlib.Path | None = None) -> None:
    if not HANDLER.is_file():
        raise FileNotFoundError(f"Missing handler: {HANDLER}")
    target = pathlib.Path(zip_path) if zip_path is not None else ZIP_PATH

    target.parent.mkdir(parents=True, exist_ok=True)
    entries = [(HANDLER, "cognito_backup_handler.py")] + _package_files()

    with zipfile.ZipFile(target, "w", ZIP_COMPRESSION) as archive:
        for source, arcname in entries:
            info = zipfile.ZipInfo(arcname, date_time=ZIP_DATE_TIME)
            info.external_attr = ZIP_FILE_MODE
            info.create_system = ZIP_CREATE_SYSTEM
            info.compress_type = ZIP_COMPRESSION
            archive.writestr(info, _normalize_newlines(source.read_bytes()))

    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    print(f"Built {target} ({target.stat().st_size} bytes, sha256 {digest})")
    with zipfile.ZipFile(target) as archive:
        for info in archive.infolist():
            print(f"  {info.filename}  ({info.file_size} bytes)")


if __name__ == "__main__":
    build()
