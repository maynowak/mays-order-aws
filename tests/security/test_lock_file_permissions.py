import os
import stat
import tempfile
import unittest
from pathlib import Path

from installer.core.atomic_ops import FileLock
from installer.core.lock_manager import RunLock


class TestLockFilePermissions(unittest.TestCase):
    def test_atomic_ops_existing_lock_file_permissions_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            lock_path = Path(td) / "lock"
            lock_path.write_text("", encoding="utf-8")
            os.chmod(lock_path, 0o644)
            lock = FileLock(lock_path)
            self.assertTrue(lock.acquire())
            try:
                mode = stat.S_IMODE(os.stat(lock_path).st_mode)
                self.assertEqual(mode, 0o600)
            finally:
                lock.release()

    def test_run_lock_existing_lock_file_permissions_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            lock_dir = Path(td)
            lock = RunLock("acct:proj:dev", "deploy", "run-1", lock_dir=lock_dir)
            lock.lock_file.write_text("", encoding="utf-8")
            os.chmod(lock.lock_file, 0o644)
            self.assertTrue(lock.acquire(blocking=False))
            try:
                mode = stat.S_IMODE(os.stat(lock.lock_file).st_mode)
                self.assertEqual(mode, 0o600)
            finally:
                lock.release()


if __name__ == "__main__":
    unittest.main()
