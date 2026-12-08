"""Cross-platform source-byte normalization for the Cognito backup ZIP."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_cognito_backup_zip  # noqa: E402


class TestCognitoBackupZip(unittest.TestCase):
    def test_normalizes_crlf_and_lone_cr_to_lf(self):
        self.assertEqual(
            b"first\nsecond\nthird\n",
            build_cognito_backup_zip._normalize_newlines(
                b"first\r\nsecond\rthird\n"
            ),
        )

    def test_lf_source_is_unchanged(self):
        source = b"first\nsecond\n"
        self.assertEqual(source, build_cognito_backup_zip._normalize_newlines(source))


if __name__ == "__main__":
    unittest.main()
