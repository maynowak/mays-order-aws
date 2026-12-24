"""
Lambda Artifact Integrity — Staleness-Erkennung für die Deployment-ZIPs.

Stellt sicher, dass dist/lambda.zip und dist/cognito_backup.zip exakt dem
freigegebenen Quellcode entsprechen, bevor ein Deployment geplant/gestartet
wird (Vorfall: stale ZIP vom 18.09. ohne Fix 50efac4 wurde deployed).

Kanone Quelle der Wahrheit ist der Quelltext mit kanonischer LF-Normalisierung
(CRLF und lone CR werden zu LF), passend zu lambda/build_zip.py und
lambda/build_cognito_backup_zip.py. Die Prüfung ist eine reine Lese-Prüfung,
eingebunden in ValidationLayer und Module Builder.
"""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path
from typing import Dict, Optional, Tuple

# Entry points that must exist in BOTH source and archive (MO-RC4-P02I-C1).
REQUIRED_MODULES = ("index.py", "sqs_handler.py")
COGNITO_HANDLER = "cognito_backup_handler.py"
COGNITO_PACKAGE_DIR = "cognito_backup"
COGNITO_EXCLUDED_DIRS = {"__pycache__", "tests"}


def _normalize_source_bytes(data: bytes) -> bytes:
    """Return canonical LF bytes for Python source files."""
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _verify_archive_against_expected(
    zip_path: Path,
    expected: Dict[str, str],
    *,
    label: str,
    rebuild_hint: str,
    missing_label: str = "modules",
) -> Tuple[bool, str]:
    """Compare every source digest against an archive, fail-closed."""
    try:
        with zipfile.ZipFile(zip_path) as archive:
            archived: Dict[str, str] = {}
            duplicates = []
            for info in archive.infolist():
                name = info.filename
                if name in archived:
                    duplicates.append(name)
                    continue
                if info.is_dir():
                    # Kein Verzeichniseintrag im kanonischen Flat-/Paket-ZIP.
                    archived[name] = "<directory>"
                    continue
                archived[name] = _sha256(archive.read(info.filename))
    except zipfile.BadZipFile:
        return False, f"{label} artifact is not a valid ZIP: {zip_path}"

    if duplicates:
        return False, f"{label} artifact contains duplicate entries: {sorted(duplicates)}"

    missing = sorted(set(expected) - set(archived))
    if missing:
        return False, f"{label} artifact stale, missing {missing_label}: {missing}"

    extra = sorted(set(archived) - set(expected))
    if extra:
        return False, f"{label} artifact contains unexpected files: {extra}"

    stale = sorted(name for name in expected if expected[name] != archived[name])
    if stale:
        return False, (
            f"{label} artifact stale, rebuild required ({rebuild_hint}): {stale}"
        )

    return True, f"{label} artifact current ({len(expected)} modules)"


def verify_lambda_zip(lambda_dir: str | Path) -> Tuple[bool, str]:
    """Prüft dist/lambda.zip gegen src/.

    Returns:
        (True, message) wenn das ZIP jedes src/*.py nach LF-Normalisierung
        byte-identisch enthält (False, Grund) bei fehlendem ZIP,
        fehlenden/abweichenden/doppelten Modulen oder zusätzlichem Inhalt.
    """
    lambda_dir = Path(lambda_dir)
    src_dir = lambda_dir / "src"
    zip_path = lambda_dir / "dist" / "lambda.zip"

    if not src_dir.is_dir():
        return False, f"Lambda source directory missing: {src_dir}"
    if not zip_path.is_file():
        return False, (
            f"Lambda artifact missing: {zip_path} — "
            f"build with: cd {lambda_dir} && python3 build_zip.py"
        )

    expected = {
        p.name: _sha256(_normalize_source_bytes(p.read_bytes()))
        for p in sorted(src_dir.glob("*.py"))
    }
    if not expected:
        return False, f"No Python modules found in {src_dir}"

    missing_handlers = [name for name in REQUIRED_MODULES if name not in expected]
    if missing_handlers:
        return False, f"Missing handler module(s) in source: {missing_handlers}"

    return _verify_archive_against_expected(
        zip_path,
        expected,
        label="Lambda",
        rebuild_hint=f"cd {lambda_dir} && python3 build_zip.py",
    )


def verify_cognito_backup_zip(lambda_dir: str | Path) -> Tuple[bool, str]:
    """Prüft dist/cognito_backup.zip gegen Handler und cognito_backup/.

    Spiegelt lambda/build_cognito_backup_zip.py: Handler am ZIP-Root plus
    `cognito_backup/**.py` (ohne `__pycache__` und `tests`), kanonisch
    LF-normalisiert. Fehlende, zusätzliche, doppelte oder abweichende
    Einträge werden fail-closed abgelehnt.
    """
    lambda_dir = Path(lambda_dir)
    repo_root = lambda_dir.parent
    handler = lambda_dir / COGNITO_HANDLER
    package_dir = repo_root / COGNITO_PACKAGE_DIR
    zip_path = lambda_dir / "dist" / "cognito_backup.zip"

    if not package_dir.is_dir():
        return False, f"Cognito backup source package missing: {package_dir}"
    if not handler.is_file():
        return False, f"Cognito backup source handler missing: {handler}"
    if not zip_path.is_file():
        return False, (
            f"Cognito backup artifact missing: {zip_path} — "
            f"build with: cd {lambda_dir} && python3 build_cognito_backup_zip.py"
        )

    expected = {
        COGNITO_HANDLER: _sha256(_normalize_source_bytes(handler.read_bytes()))
    }
    for path in sorted(package_dir.rglob("*.py")):
        rel = path.relative_to(package_dir)
        if any(part in COGNITO_EXCLUDED_DIRS for part in rel.parts):
            continue
        expected[f"{COGNITO_PACKAGE_DIR}/{rel.as_posix()}"] = _sha256(
            _normalize_source_bytes(path.read_bytes())
        )

    return _verify_archive_against_expected(
        zip_path,
        expected,
        label="Cognito backup",
        rebuild_hint=(
            f"cd {lambda_dir} && python3 build_cognito_backup_zip.py"
        ),
        missing_label="files",
    )


def lambda_dir_for_context(terraform_dir: str | Path) -> Optional[Path]:
    """Leitet das Lambda-Verzeichnis aus dem Terraform-Verzeichnis ab."""
    candidate = Path(terraform_dir).parent / "lambda"
    if (candidate / "src").is_dir():
        return candidate
    candidate = Path(terraform_dir) / ".." / "lambda"
    resolved = candidate.resolve()
    if (resolved / "src").is_dir():
        return resolved
    return None
