import tempfile
import unittest
from pathlib import Path

from security.dependency_detector import (
    RegistryVersions,
    _constraints_semantically_equal,
    check_terraform_providers,
)


class DependencyDetectorConstraintTests(unittest.TestCase):
    def test_equivalent_constraints_gte_padding(self):
        self.assertTrue(_constraints_semantically_equal(">= 6.0", ">= 6.0.0"))

    def test_genuine_constraint_difference_is_drift(self):
        self.assertFalse(_constraints_semantically_equal(">= 6.0", ">= 7.0"))

    def test_pessimistic_constraints_different_semantic_bounds(self):
        # ~> 0.11 allows 0.x < 1.0, ~> 0.11.0 allows 0.11.x < 0.12.0
        self.assertFalse(_constraints_semantically_equal("~> 0.11", "~> 0.11.0"))

    def test_combined_constraints_semantic_equivalence_order_insensitive(self):
        self.assertTrue(_constraints_semantically_equal(">= 6.0, < 7.0", "< 7.0.0, >= 6.0.0"))
        self.assertFalse(_constraints_semantically_equal(">= 6.0, < 7.0", ">= 6.0, < 8.0"))

    def test_invalid_constraints_not_equivalent(self):
        self.assertFalse(_constraints_semantically_equal(">= 6.0", "bogus"))
        self.assertFalse(_constraints_semantically_equal("???", ">= 6.0"))

    def test_check_terraform_providers_equivalent_lock_constraints_no_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tf = root / "main.tf"
            lock = root / ".terraform.lock.hcl"
            tf.write_text(
                'terraform {\n'
                '  required_providers {\n'
                '    aws = {\n'
                '      source  = "hashicorp/aws"\n'
                '      version = ">= 6.0"\n'
                '    }\n'
                '  }\n'
                '}\n',
                encoding="utf-8",
            )
            lock.write_text(
                'provider "registry.terraform.io/hashicorp/aws" {\n'
                '  version     = "6.65.0"\n'
                '  constraints = ">= 6.0.0"\n'
                '}\n',
                encoding="utf-8",
            )

            def fake_fetcher(_source):
                return RegistryVersions(stable=["6.65.0"], prerelease=[], details="registry ok"), "registry ok"

            deps = check_terraform_providers(tf, lock_file=lock, version_fetcher=fake_fetcher)
            self.assertEqual(len(deps), 1)
            dep = deps[0]
            self.assertEqual(dep.status, "CURRENT")
            self.assertNotEqual(dep.status, "LOCK_CONSTRAINT_DRIFT")
            self.assertIn("locked version is current", dep.details)

    def test_check_terraform_providers_genuine_drift_still_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tf = root / "main.tf"
            lock = root / ".terraform.lock.hcl"
            tf.write_text(
                'terraform {\n  required_providers {\n    aws = {\n      source = "hashicorp/aws"\n      version = ">= 6.0"\n    }\n  }\n}\n',
                encoding="utf-8",
            )
            lock.write_text(
                'provider "registry.terraform.io/hashicorp/aws" {\n  version = "6.65.0"\n  constraints = ">= 6.0.0, < 7.0.0"\n}\n',
                encoding="utf-8",
            )

            def fake_fetcher(_source):
                return RegistryVersions(stable=["6.65.0"], prerelease=[], details="registry ok"), "registry ok"

            deps = check_terraform_providers(tf, lock_file=lock, version_fetcher=fake_fetcher)
            self.assertEqual(deps[0].status, "LOCK_CONSTRAINT_DRIFT")


if __name__ == "__main__":
    unittest.main()
