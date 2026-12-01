"""MO-INSTALLER-UPGRADE-VERSIONING-P0B-01: Quellcode-Identitaet.

Ermittelt den Git-Commit des tatsaechlich verwendeten MO-Quellcodes sowie den
Dirty-Zustand des Working Trees. Es wird nie eine Commit-SHA erfunden:

- fehlende Git-Metadaten (kein .git, kein git-Binary) => ``available=False``
- detached HEAD wird unterstuetzt (``rev-parse HEAD``)
- Dirty-Erkennung bezieht sich auf **getrackte** Aenderungen
  (``--untracked-files=no``); neue, noch nicht getrackte Dateien aendern den
  ausgefuehrten Code nicht und werden daher nicht als dirty gewertet.

Kein AWS-, Terraform- oder Netzwerkzugriff.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


@dataclass(frozen=True)
class SourceIdentity:
    """Identitaet des ausgefuehrten Quellcodes."""

    available: bool
    commit: Optional[str] = None
    dirty: Optional[bool] = None
    detached: Optional[bool] = None
    reason: str = ""

    def to_dict(self) -> dict:
        return {
            "available": self.available,
            "commit": self.commit,
            "dirty": self.dirty,
            "detached": self.detached,
            "reason": self.reason,
        }


def default_repo_root() -> Path:
    """Repository-Wurzel relativ zum Installer-Paket (nicht CWD)."""
    return Path(__file__).resolve().parents[2]


def _git(repo_root: Path, args, timeout: int = 10) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def resolve_source_identity(repo_root: Optional[Path] = None) -> SourceIdentity:
    """Lies Commit/Dirty-Status aus dem lokalen Repository (fail-closed)."""
    root = Path(repo_root) if repo_root is not None else default_repo_root()
    if not root.exists():
        return SourceIdentity(available=False, reason=f"Repository nicht gefunden: {root}")

    try:
        head = _git(root, ["rev-parse", "HEAD"])
    except (OSError, subprocess.SubprocessError) as exc:
        return SourceIdentity(available=False, reason=f"git nicht verfuegbar: {exc}")

    if head.returncode != 0:
        return SourceIdentity(
            available=False,
            reason=f"git rev-parse HEAD fehlgeschlagen: {head.stderr.strip()[:200]}",
        )

    commit = head.stdout.strip()
    if not _COMMIT_RE.match(commit):
        return SourceIdentity(
            available=False,
            reason=f"Unerwartete Commit-SHA: {commit!r}",
        )

    try:
        status = _git(root, ["status", "--porcelain", "--untracked-files=no"])
        symbolic = _git(root, ["symbolic-ref", "-q", "HEAD"])
    except (OSError, subprocess.SubprocessError) as exc:
        return SourceIdentity(available=False, reason=f"git status fehlgeschlagen: {exc}")

    if status.returncode != 0:
        return SourceIdentity(
            available=False,
            reason=f"git status fehlgeschlagen: {status.stderr.strip()[:200]}",
        )

    return SourceIdentity(
        available=True,
        commit=commit,
        dirty=bool(status.stdout.strip()),
        detached=symbolic.returncode != 0,
    )


# Deployment-relevant paths: changes outside these paths must not invalidate a
# previously approved plan when the deployment source fingerprint is unchanged.
# Documentation-only commits are the primary case; tests are excluded because
# they do not affect deployed infrastructure or installer runtime behavior.
DEPLOYMENT_SOURCE_PATHS = (
    "terraform",
    "lambda",
    "installer",
    "module_builder",
    "scripts",
    "Mays-Order-AWS-installer",
)

_DEPLOYMENT_EXCLUDE_DIRS = {
    ".git",
    ".terraform",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    "node_modules",
    "dist",
    "build",
    ".mays-installer",
}
_DEPLOYMENT_EXCLUDE_SUFFIXES = (".pyc", ".pyo", ".tfplan", ".tfstate", ".tfstate.backup")
# Deployment artifacts that must be bound even when their parent dirs are excluded.
_DEPLOYMENT_ARTIFACT_ALLOWLIST = (
    "lambda/dist/lambda.zip",
    "lambda/dist/cognito_backup.zip",
)


def _is_allowed_deployment_artifact(root: Path, path: Path) -> bool:
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix()
    except Exception:
        return False
    return rel in _DEPLOYMENT_ARTIFACT_ALLOWLIST


def compute_deployment_source_fingerprint(repo_root: Optional[Path] = None) -> Optional[str]:
    """Hash deployment-relevant source content.

    Returns a sha256 hex digest over relative path + file bytes for the
    deployment-relevant paths, or None if no relevant files are found/readable.
    The fingerprint is used to distinguish documentation-only commits from
    commits that change deployment behavior.

    Deployment ZIPs and provider lock files are deployment inputs and must be
    bound; unreadable required inputs fail closed (None).
    """
    root = Path(repo_root) if repo_root is not None else default_repo_root()
    if not root.exists():
        return None

    files: list[Path] = []
    for rel in DEPLOYMENT_SOURCE_PATHS:
        target = (root / rel).resolve()
        if not target.exists():
            continue
        if target.is_file():
            files.append(target)
            continue
        for path in sorted(target.rglob("*")):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(root).parts
            if any(part in _DEPLOYMENT_EXCLUDE_DIRS for part in rel_parts):
                if not _is_allowed_deployment_artifact(root, path):
                    continue
            if path.name.endswith(_DEPLOYMENT_EXCLUDE_SUFFIXES):
                continue
            files.append(path)

    # Ensure required deployment artifacts are present and readable.
    for rel_artifact in _DEPLOYMENT_ARTIFACT_ALLOWLIST:
        artifact = (root / rel_artifact).resolve()
        if not artifact.exists() or not artifact.is_file():
            return None
        files.append(artifact)

    if not files:
        return None

    digest = hashlib.sha256()
    for path in sorted(set(files)):
        try:
            rel = path.resolve().relative_to(root.resolve()).as_posix()
        except Exception:
            rel = path.name
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        try:
            digest.update(path.read_bytes())
        except OSError:
            return None
        digest.update(b"\0")
    return digest.hexdigest()
