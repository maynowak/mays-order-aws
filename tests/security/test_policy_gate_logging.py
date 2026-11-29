import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
GATE = REPO_ROOT / "terraform" / "policy" / "validate-plan.py"


class TestPolicyGateLogging(unittest.TestCase):
    def test_arbitrary_sensitive_values_not_logged(self):
        secret = "ARBITRARY_SENSITIVE_PLAN_VALUE_12345"
        plan = {
            "resource_changes": [
                {
                    "address": "aws_s3_bucket.test",
                    "type": "aws_s3_bucket",
                    "change": {
                        "actions": ["create"],
                        "after": {
                            "bucket": f"bad-name-{secret}",
                            "tags": {"Project": "mays-orders-aws", "Maker": "Maymilly Nowak", "Environment": "Development"},
                        },
                    },
                }
            ]
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(plan, f)
            plan_path = f.name
        try:
            proc = subprocess.run(
                [sys.executable, str(GATE), plan_path],
                capture_output=True,
                text=True,
                cwd=str(REPO_ROOT),
                check=False,
            )
            combined = (proc.stdout or "") + (proc.stderr or "")
            self.assertNotIn(secret, combined)
            self.assertIn("details omitted from log output", combined)
            self.assertEqual(proc.returncode, 1)
        finally:
            os.unlink(plan_path)


if __name__ == "__main__":
    unittest.main()
