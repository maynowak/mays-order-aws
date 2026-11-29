import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from installer.core.atomic_ops import FileLock
from installer.core.lock_manager import RunLock


class TestLockFilePermissions(unittest.TestCase):
    def test_atomic_ops_existing_lock_file_permissions_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            lock_path = Path(td) / "lock"
            lock_path.write_text("", encoding="utf-8")
            os.chmod(lock_path, 0o200)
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
            os.chmod(lock.lock_file, 0o200)
            self.assertTrue(lock.acquire(blocking=False))
            try:
                mode = stat.S_IMODE(os.stat(lock.lock_file).st_mode)
                self.assertEqual(mode, 0o600)
            finally:
                lock.release()

    def test_atomic_ops_fchmod_failure_is_non_fatal(self):
        with tempfile.TemporaryDirectory() as td:
            lock_path = Path(td) / "lock"
            with patch("installer.core.atomic_ops.os.fchmod", side_effect=OSError("denied")):
                lock = FileLock(lock_path)
                self.assertTrue(lock.acquire())
                lock.release()

    def test_run_lock_fchmod_failure_is_non_fatal(self):
        with tempfile.TemporaryDirectory() as td:
            lock_dir = Path(td)
            lock = RunLock("acct:proj:dev", "deploy", "run-1", lock_dir=lock_dir)
            with patch("installer.core.lock_manager.os.fchmod", side_effect=OSError("denied")):
                self.assertTrue(lock.acquire(blocking=False))
                lock.release()

    def test_atomic_ops_fchmod_failure_rejects_insecure_existing_perms(self):
        with tempfile.TemporaryDirectory() as td:
            lock_path = Path(td) / "lock"
            fake_stat = os.stat_result((stat.S_IFREG | 0o644, 0, 0, 0, 0, 0, 0, 0, 0, 0))
            with patch("installer.core.atomic_ops.os.fchmod", side_effect=OSError("denied")),                  patch("installer.core.atomic_ops.os.fstat", return_value=fake_stat):
                lock = FileLock(lock_path)
                with self.assertRaises(PermissionError):
                    lock.acquire()

    def test_run_lock_fchmod_failure_rejects_insecure_existing_perms(self):
        from installer.core.lock_manager import LockError
        with tempfile.TemporaryDirectory() as td:
            lock_dir = Path(td)
            lock = RunLock("acct:proj:dev", "deploy", "run-1", lock_dir=lock_dir)
            fake_stat = os.stat_result((stat.S_IFREG | 0o644, 0, 0, 0, 0, 0, 0, 0, 0, 0))
            with patch("installer.core.lock_manager.os.fchmod", side_effect=OSError("denied")), \
                 patch("installer.core.lock_manager.os.fstat", return_value=fake_stat):
                with self.assertRaises(LockError):
                    lock.acquire(blocking=False)

if __name__ == "__main__":
    unittest.main()
