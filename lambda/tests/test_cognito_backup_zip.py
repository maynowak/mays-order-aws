"""Cross-platform packaging contract for the Cognito backup ZIP."""

import sys
import tempfile
import unittest
import unittest.mock
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_cognito_backup_zip  # noqa: E402

LAMBDA_DIR = Path(__file__).resolve().parents[1]


class TestCognitoBackupZip(unittest.TestCase):
    @staticmethod
    def _stage(root: Path, *, crlf: bool = False) -> dict:
        lambda_dir = root / "lambda"
        package = root / "cognito_backup"
        (lambda_dir / "dist").mkdir(parents=True)
        (package / "sub").mkdir(parents=True)
        (package / "tests").mkdir()
        (package / "__pycache__").mkdir()

        sep = b"\r\n" if crlf else b"\n"
        handler = lambda_dir / "cognito_backup_handler.py"
        handler.write_bytes(b"def handler(event, context):" + sep + b"    return None" + sep)
        (package / "__init__.py").write_bytes(b"first" + sep + b"second" + sep)
        (package / "sub" / "mod.py").write_bytes(b"VALUE = 1" + sep)
        # Excluded from the canonical package.
        (package / "tests" / "test_ignored.py").write_bytes(b"raise AssertionError\n")
        (package / "__pycache__" / "ignored.py").write_bytes(b"raise AssertionError\n")
        return {
            "PACKAGE_DIR": package,
            "PACKAGE_ROOT": package,
            "HANDLER": handler,
            "ZIP_PATH": lambda_dir / "dist" / "cognito_backup.zip",
            "DIST_DIR": lambda_dir / "dist",
        }

    def test_normalizes_crlf_and_lone_cr_to_lf(self):
        self.assertEqual(
            b"first\nsecond\nthird\n",
            build_cognito_backup_zip._normalize_newlines(
                b"first\r\nsecond\rthird\n"
            ),
        )
        source = b"first\nsecond\n"
        self.assertEqual(source, build_cognito_backup_zip._normalize_newlines(source))

    def test_metadata_order_and_content_are_canonical(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            globals_ = self._stage(root)
            target = root / "out.zip"
            with unittest.mock.patch.multiple(build_cognito_backup_zip, **globals_):
                build_cognito_backup_zip.build(target)
                second = root / "out2.zip"
                build_cognito_backup_zip.build(second)
            self.assertEqual(target.read_bytes(), second.read_bytes())
            with zipfile.ZipFile(target) as archive:
                self.assertIsNone(archive.testzip())
                names = archive.namelist()
                self.assertEqual(
                    names,
                    [
                        "cognito_backup_handler.py",
                        "cognito_backup/__init__.py",
                        "cognito_backup/sub/mod.py",
                    ],
                )
                for info in archive.infolist():
                    self.assertEqual(info.date_time, build_cognito_backup_zip.ZIP_DATE_TIME)
                    self.assertEqual(info.external_attr, 0o644 << 16)
                    self.assertEqual(info.create_system, 0)
                    self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(
                    archive.read("cognito_backup/__init__.py"), b"first\nsecond\n"
                )

    def test_lf_and_crlf_checkouts_produce_identical_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lf_root = root / "lf"
            crlf_root = root / "crlf"
            lf_root.mkdir()
            crlf_root.mkdir()
            lf = self._stage(lf_root)
            crlf = self._stage(crlf_root, crlf=True)
            lf_zip = root / "lf.zip"
            crlf_zip = root / "crlf.zip"
            with unittest.mock.patch.multiple(build_cognito_backup_zip, **lf):
                build_cognito_backup_zip.build(lf_zip)
            with unittest.mock.patch.multiple(build_cognito_backup_zip, **crlf):
                build_cognito_backup_zip.build(crlf_zip)
            self.assertEqual(lf_zip.read_bytes(), crlf_zip.read_bytes())
            with zipfile.ZipFile(crlf_zip) as archive:
                self.assertEqual(
                    archive.read("cognito_backup_handler.py"),
                    b"def handler(event, context):\n    return None\n",
                )

    def test_checked_in_artifact_matches_canonical_rebuild(self):
        checked_in = LAMBDA_DIR / "dist" / "cognito_backup.zip"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "cognito_backup.zip"
            build_cognito_backup_zip.build(target)
            self.assertEqual(target.read_bytes(), checked_in.read_bytes())


if __name__ == "__main__":
    unittest.main()
