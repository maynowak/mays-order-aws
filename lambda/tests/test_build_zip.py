"""MO-RC4-P02I-C1 — Lambda-Artefakt: Vollständigkeit, Determinismus, Imports."""

import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

# Test discovery may run from the repository root (`discover -s lambda/tests`)
# or from `lambda/`; `build_zip` lives in `lambda/`, so resolve it relative to
# this file instead of relying on the current working directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_zip  # noqa: E402  (path bootstrap must precede the import)

SRC_DIR = Path(__file__).resolve().parents[1] / "src"


class TestBuildZip(unittest.TestCase):
    def test_archive_contains_every_runtime_module(self):
        expected = sorted(path.name for path in SRC_DIR.glob("*.py"))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "lambda.zip"
            build_zip.build(target)
            with zipfile.ZipFile(target) as archive:
                names = sorted(archive.namelist())
        self.assertEqual(names, expected)
        # Die vier Module, die im Audit fehlten, sind enthalten:
        for required in ("identity.py", "order_handlers.py",
                         "processing_result.py", "recovery.py"):
            self.assertIn(required, names)
        self.assertIn("index.py", names)
        self.assertIn("sqs_handler.py", names)

    def test_archive_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.zip"
            second = Path(tmp) / "b.zip"
            build_zip.build(first)
            build_zip.build(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_entries_use_fixed_timestamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "lambda.zip"
            build_zip.build(target)
            with zipfile.ZipFile(target) as archive:
                for info in archive.infolist():
                    self.assertEqual(info.date_time, build_zip.ZIP_DATE_TIME)

    def test_archive_metadata_is_canonical(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "lambda.zip"
            build_zip.build(target)
            with zipfile.ZipFile(target) as archive:
                self.assertIsNone(archive.testzip())
                for info in archive.infolist():
                    self.assertEqual(info.date_time, build_zip.ZIP_DATE_TIME)
                    self.assertEqual(info.external_attr, 0o644 << 16)
                    self.assertEqual(info.create_system, 0)
                    self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                    self.assertNotIn("/", info.filename)
                    self.assertNotIn("\\", info.filename)

    def test_lf_and_crlf_checkouts_produce_identical_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lf_src = root / "lf"
            crlf_src = root / "crlf"
            lf_src.mkdir()
            crlf_src.mkdir()
            payloads = {
                "index.py": b"def handler(event, context):\n    return {}\n",
                "sqs_handler.py": b"def handler(event, context):\n    return None\n",
            }
            for name, payload in payloads.items():
                (lf_src / name).write_bytes(payload)
            (crlf_src / "index.py").write_bytes(
                payloads["index.py"].replace(b"\n", b"\r\n")
            )
            # Include lone CR as well; canonicalization converts both to LF.
            (crlf_src / "sqs_handler.py").write_bytes(
                b"def handler(event, context):\r    return None\r"
            )
            lf_zip = root / "lf.zip"
            crlf_zip = root / "crlf.zip"
            with mock.patch.object(build_zip, "SRC_DIR", lf_src):
                build_zip.build(lf_zip)
            with mock.patch.object(build_zip, "SRC_DIR", crlf_src):
                build_zip.build(crlf_zip)
            self.assertEqual(lf_zip.read_bytes(), crlf_zip.read_bytes())
            with zipfile.ZipFile(crlf_zip) as archive:
                self.assertEqual(archive.read("index.py"), payloads["index.py"])
                self.assertEqual(archive.read("sqs_handler.py"), payloads["sqs_handler.py"])

    def test_checked_in_artifact_matches_canonical_rebuild(self):
        checked_in = SRC_DIR.parent / "dist" / "lambda.zip"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "lambda.zip"
            build_zip.build(target)
            self.assertEqual(target.read_bytes(), checked_in.read_bytes())

    def test_archive_contains_no_unexpected_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "lambda.zip"
            build_zip.build(target)
            with zipfile.ZipFile(target) as archive:
                for name in archive.namelist():
                    self.assertTrue(name.endswith(".py"), name)
                    self.assertNotIn("/", name)
                    self.assertNotIn("__pycache__", name)

    def test_handler_modules_import_from_extracted_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "lambda.zip"
            build_zip.build(target)
            extract_dir = Path(tmp) / "unpacked"
            extract_dir.mkdir()
            with zipfile.ZipFile(target) as archive:
                archive.extractall(extract_dir)

            script = (
                "import index, sqs_handler, recovery, order_service, identity, "
                "order_handlers, processing_result; "
                "assert callable(index.handler); "
                "assert callable(sqs_handler.handler); "
                "assert callable(recovery.run_recovery); "
                "assert callable(recovery.run_processing_recovery); "
                "print('OK')"
            )
            env = dict(os.environ, PYTHONPATH=str(extract_dir))
            result = subprocess.run(
                [sys.executable, "-c", script],
                cwd=str(extract_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
