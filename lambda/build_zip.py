#!/usr/bin/env python3
"""Build the deployment ZIP for the May's Orders Lambda (Python 3.14).

Output: dist/lambda.zip — contains ALL Python source modules from `src/` at the
ZIP root (handler entry: index.handler). Boto3 is provided by the AWS Lambda
runtime, so no third-party dependencies are bundled (no requirements.txt).

Determinism / portability contract (MO-RC4-P02I-C1, MOS-ARTIFACT-PORTABILITY-01):
- modules are taken from a sorted glob of `src/*.py` (no hand-maintained list —
  a new module can never be forgotten again),
- Python source bytes are normalized to LF (CRLF and lone CR become LF), so Git
  checkout settings cannot change the archive,
- ZIP entries use a FIXED timestamp (1980-01-01), fixed permissions, an explicit
  MS-DOS platform marker (`create_system = 0`) and ZIP_STORED (no dependency on
  the host's zlib/DEFLATE implementation), so archive bytes are reproducible
  across platforms and Python builds.

Usage:
    cd lambda && python3 build_zip.py
"""
from __future__ import annotations

import hashlib
import pathlib
import zipfile

SRC_DIR = pathlib.Path(__file__).resolve().parent / "src"
DIST_DIR = pathlib.Path(__file__).resolve().parent / "dist"
ZIP_PATH = DIST_DIR / "lambda.zip"

# Fixed timestamp → deterministic archive (reproducible-builds convention).
ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
ZIP_FILE_MODE = 0o644 << 16
ZIP_CREATE_SYSTEM = 0
ZIP_COMPRESSION = zipfile.ZIP_STORED

# Entry points that must always be present in the deployment package.
REQUIRED_MODULES = ("index.py", "sqs_handler.py")


def runtime_modules() -> list[pathlib.Path]:
    """All runtime modules, deterministically sorted (no caches, no secrets)."""
    return sorted(
        (path for path in SRC_DIR.glob("*.py") if path.is_file()),
        key=lambda path: path.name,
    )


def normalized_source_bytes(source: pathlib.Path) -> bytes:
    """Return canonical LF source bytes independent of checkout line endings."""
    return source.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def build(zip_path: pathlib.Path = ZIP_PATH) -> None:
    modules = runtime_modules()
    if not modules:
        raise FileNotFoundError(f"No Python modules found in {SRC_DIR}")

    present = {module.name for module in modules}
    missing_required = [name for name in REQUIRED_MODULES if name not in present]
    if missing_required:
        raise FileNotFoundError(
            f"Missing required handler module(s) in {SRC_DIR}: {missing_required}"
        )

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", ZIP_COMPRESSION) as archive:
        for source in modules:
            info = zipfile.ZipInfo(source.name, date_time=ZIP_DATE_TIME)
            info.external_attr = ZIP_FILE_MODE
            info.create_system = ZIP_CREATE_SYSTEM
            info.compress_type = ZIP_COMPRESSION
            archive.writestr(info, normalized_source_bytes(source))

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    print(f"Built {zip_path} ({zip_path.stat().st_size} bytes, sha256 {digest})")
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            print(f"  {info.filename}  ({info.file_size} bytes)")


if __name__ == "__main__":
    build()
