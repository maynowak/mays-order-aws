import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from installer.core.artifact_integrity import (
    verify_cognito_backup_zip,
    verify_lambda_zip,
)


# Handler-Module sind in jedem gueltigen Artefakt Pflicht (MO-RC4-P02I-C1).
DEFAULT_MODULES = {
    "index.py": "def handler(event, context):\n    return {}\n",
    "sqs_handler.py": "def handler(event, context):\n    return {}\n",
}


def _stage(modules=None, *, omit=(), archive_modules=None):
    merged = dict(DEFAULT_MODULES)
    merged.update(modules or {})
    for name in omit:
        merged.pop(name, None)
    tmp = TemporaryDirectory()
    root = Path(tmp.name)
    (root / "src").mkdir()
    (root / "dist").mkdir()
    for name, content in merged.items():
        (root / "src" / name).write_text(content)
    entries = merged if archive_modules is None else archive_modules
    with zipfile.ZipFile(root / "dist" / "lambda.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in entries.items():
            z.writestr(name, content)
    return tmp, root


def _stage_cognito(*, package_extra=None, archive_entries=None, omit_handler=False):
    tmp = TemporaryDirectory()
    root = Path(tmp.name)
    lambda_dir = root / "lambda"
    (lambda_dir / "dist").mkdir(parents=True)
    package = root / "cognito_backup"
    (package / "tests").mkdir(parents=True)
    (package / "__pycache__").mkdir()
    handler_name = "cognito_backup_handler.py"
    if not omit_handler:
        (lambda_dir / handler_name).write_text("def handler(event, context):\n    return None\n")
    (package / "__init__.py").write_text("x = 1\n")
    (package / "tests" / "test_ignored.py").write_text("ignored\n")
    (package / "__pycache__" / "ignored.py").write_text("ignored\n")
    for rel, content in (package_extra or {}).items():
        path = package / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    entries = archive_entries if archive_entries is not None else {
        handler_name: "def handler(event, context):\n    return None\n",
        "cognito_backup/__init__.py": "x = 1\n",
    }
    with zipfile.ZipFile(lambda_dir / "dist" / "cognito_backup.zip", "w", zipfile.ZIP_STORED) as z:
        for name, content in entries.items():
            z.writestr(name, content)
    return tmp, root


class TestArtifactIntegrity(unittest.TestCase):
    def test_fresh_artifact_passes(self):
        tmp, root = _stage({"index.py": "x = 1\n", "errors.py": "y = 2\n"})
        try:
            ok, msg = verify_lambda_zip(root)
            self.assertTrue(ok, msg)
        finally:
            tmp.cleanup()

    def test_crlf_and_lone_cr_checkout_matches_lf_archive(self):
        tmp, root = _stage({"index.py": "x = 1\nprint(x)\n"})
        try:
            (root / "src" / "index.py").write_bytes(b"x = 1\r\nprint(x)\r\n")
            (root / "src" / "sqs_handler.py").write_bytes(
                b"def handler(event, context):\r    return {}\r"
            )
            ok, msg = verify_lambda_zip(root)
            self.assertTrue(ok, msg)
        finally:
            tmp.cleanup()

    def test_extra_archive_file_rejected(self):
        tmp, root = _stage(archive_modules={
            **DEFAULT_MODULES, "unexpected.py": "x = 1\n",
        })
        try:
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("unexpected files", msg)
            self.assertIn("unexpected.py", msg)
        finally:
            tmp.cleanup()

    def test_nested_archive_path_rejected(self):
        tmp, root = _stage(archive_modules={
            "nested/index.py": DEFAULT_MODULES["index.py"],
            "sqs_handler.py": DEFAULT_MODULES["sqs_handler.py"],
        })
        try:
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("index.py", msg)
        finally:
            tmp.cleanup()

    def test_duplicate_archive_entry_rejected(self):
        tmp, root = _stage()
        try:
            with zipfile.ZipFile(root / "dist" / "lambda.zip", "a", zipfile.ZIP_STORED) as z:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    z.writestr("index.py", DEFAULT_MODULES["index.py"])
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("duplicate", msg)
        finally:
            tmp.cleanup()

    def test_cognito_fresh_artifact_passes(self):
        tmp, root = _stage_cognito()
        try:
            ok, msg = verify_cognito_backup_zip(root / "lambda")
            self.assertTrue(ok, msg)
        finally:
            tmp.cleanup()

    def test_cognito_crlf_checkout_matches_lf_archive(self):
        tmp, root = _stage_cognito()
        try:
            (root / "lambda" / "cognito_backup_handler.py").write_bytes(
                b"def handler(event, context):\r\n    return None\r\n"
            )
            (root / "cognito_backup" / "__init__.py").write_bytes(b"x = 1\r")
            ok, msg = verify_cognito_backup_zip(root / "lambda")
            self.assertTrue(ok, msg)
        finally:
            tmp.cleanup()

    def test_cognito_stale_and_extra_entries_rejected(self):
        tmp, root = _stage_cognito()
        try:
            (root / "cognito_backup" / "__init__.py").write_text("x = 2\n")
            ok, msg = verify_cognito_backup_zip(root / "lambda")
            self.assertFalse(ok)
            self.assertIn("rebuild required", msg)
        finally:
            tmp.cleanup()
        tmp, root = _stage_cognito(archive_entries={
            "cognito_backup_handler.py": "def handler(event, context):\n    return None\n",
            "cognito_backup/__init__.py": "x = 1\n",
            "cognito_backup/extra.py": "y = 1\n",
        })
        try:
            ok, msg = verify_cognito_backup_zip(root / "lambda")
            self.assertFalse(ok)
            self.assertIn("unexpected files", msg)
        finally:
            tmp.cleanup()

    def test_cognito_missing_handler_detected(self):
        tmp, root = _stage_cognito(omit_handler=True)
        try:
            ok, msg = verify_cognito_backup_zip(root / "lambda")
            self.assertFalse(ok)
            self.assertIn("source handler missing", msg)
        finally:
            tmp.cleanup()

    def test_cognito_corrupt_zip_detected(self):
        tmp, root = _stage_cognito()
        try:
            (root / "lambda" / "dist" / "cognito_backup.zip").write_bytes(b"not a zip")
            ok, msg = verify_cognito_backup_zip(root / "lambda")
            self.assertFalse(ok)
            self.assertIn("not a valid ZIP", msg)
        finally:
            tmp.cleanup()

    def test_real_repo_cognito_artifact_current(self):
        repo_lambda = Path(__file__).resolve().parents[2] / "lambda"
        ok, msg = verify_cognito_backup_zip(repo_lambda)
        self.assertTrue(ok, msg)

    def test_modified_source_detected(self):
        tmp, root = _stage({"index.py": "x = 1\n"})
        try:
            (root / "src" / "index.py").write_text("x = 2\n")
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("stale", msg)
            self.assertIn("index.py", msg)
        finally:
            tmp.cleanup()

    def test_missing_module_detected(self):
        tmp, root = _stage({"index.py": "x = 1\n"})
        try:
            (root / "src" / "new_mod.py").write_text("z = 3\n")
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("new_mod.py", msg)
        finally:
            tmp.cleanup()

    def test_missing_zip_detected(self):
        tmp, root = _stage({"index.py": "x = 1\n"})
        try:
            (root / "dist" / "lambda.zip").unlink()
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("build_zip.py", msg)
        finally:
            tmp.cleanup()

    def test_empty_zip_detected(self):
        tmp, root = _stage(archive_modules={})
        try:
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("missing modules", msg)
        finally:
            tmp.cleanup()

    def test_missing_handler_module_detected(self):
        tmp, root = _stage(omit=("sqs_handler.py",))
        try:
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("Missing handler module", msg)
            self.assertIn("sqs_handler.py", msg)
        finally:
            tmp.cleanup()

    def test_corrupt_zip_detected(self):
        tmp, root = _stage()
        try:
            (root / "dist" / "lambda.zip").write_bytes(b"not a zip")
            ok, msg = verify_lambda_zip(root)
            self.assertFalse(ok)
            self.assertIn("not a valid ZIP", msg)
        finally:
            tmp.cleanup()

    def test_real_repo_artifact_current(self):
        repo_lambda = Path(__file__).resolve().parents[2] / "lambda"
        ok, msg = verify_lambda_zip(repo_lambda)
        self.assertTrue(ok, msg)


if __name__ == "__main__":
    unittest.main()
