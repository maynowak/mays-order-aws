"""MO-INSTALLER-PLAN-METADATA-CONSOLIDATION-01 regression tests.

Offline only. No Terraform binary, no AWS. Terraform show is replaced by
patching ``TerraformRunner.show_plan``.

Covers: run membership (fail-closed), context-match fail-closed on unreadable
plans, --run-dir honoured for run creation, single authoritative artifact
(no copy into the Terraform working directory).
"""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from installer.run.manager import RunDirectoryManager
from installer.terraform.runner import TerraformRunner


def _runner(working_dir: Path) -> TerraformRunner:
    aws = SimpleNamespace(validated=True, region="eu-central-1", account_id="240571105849")
    return TerraformRunner(working_dir=str(working_dir), aws_context=aws)


def _show(success=True, stdout="{}"):
    return SimpleNamespace(success=success, stdout=stdout, stderr="")


class TestRunMembership(unittest.TestCase):
    """verify_plan_integrity: only <run_base>/<run-id>/plans/ is authoritative."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.tf_dir = root / "terraform"
        self.tf_dir.mkdir()
        self.run_base = root / "runs"
        self.plan_dir = self.run_base / "20261130-000000" / "plans"
        self.plan_dir.mkdir(parents=True)
        self.runner = _runner(self.tf_dir)

    def tearDown(self):
        self._tmp.cleanup()

    def _plan(self, directory: Path, name="p.tfplan") -> Path:
        path = directory / name
        path.write_bytes(b"x")
        return path

    def test_run_plan_is_authoritative(self):
        plan = self._plan(self.plan_dir)
        with mock.patch.object(self.runner, "show_plan", return_value=_show()):
            ok, msg = self.runner.verify_plan_integrity(str(plan), "rid", run_base=self.run_base)
        self.assertTrue(ok, msg)

    def test_terraform_working_dir_copy_is_rejected(self):
        plan = self._plan(self.tf_dir)
        with mock.patch.object(self.runner, "show_plan", return_value=_show()):
            ok, msg = self.runner.verify_plan_integrity(str(plan), "rid", run_base=self.run_base)
        self.assertFalse(ok)
        self.assertIn("known run directory", msg)

    def test_plan_outside_any_run_is_rejected(self):
        outside = Path(self._tmp.name) / "elsewhere"
        outside.mkdir()
        plan = self._plan(outside)
        with mock.patch.object(self.runner, "show_plan", return_value=_show()):
            ok, _ = self.runner.verify_plan_integrity(str(plan), "rid", run_base=self.run_base)
        self.assertFalse(ok)

    def test_plan_in_run_but_not_plans_subdir_is_rejected(self):
        plan = self._plan(self.run_base / "20261130-000000")
        with mock.patch.object(self.runner, "show_plan", return_value=_show()):
            ok, _ = self.runner.verify_plan_integrity(str(plan), "rid", run_base=self.run_base)
        self.assertFalse(ok)

    def test_string_path_no_longer_fails_open(self):
        # Regression: the old code called is_relative_to on a str, the
        # AttributeError was swallowed and the check returned True.
        outside = Path(self._tmp.name) / "elsewhere"
        outside.mkdir()
        plan = self._plan(outside)
        with mock.patch.object(self.runner, "show_plan", return_value=_show()):
            ok, _ = self.runner.verify_plan_integrity(str(plan), "rid", run_base=self.run_base)
        self.assertFalse(ok)

    def test_invalid_plan_is_rejected(self):
        plan = self._plan(self.plan_dir)
        with mock.patch.object(self.runner, "show_plan", return_value=_show(success=False)):
            ok, _ = self.runner.verify_plan_integrity(str(plan), "rid", run_base=self.run_base)
        self.assertFalse(ok)

    def test_missing_plan_is_rejected(self):
        ok, _ = self.runner.verify_plan_integrity(
            str(self.plan_dir / "missing.tfplan"), "rid", run_base=self.run_base
        )
        self.assertFalse(ok)


class TestContextMatchFailClosed(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tf_dir = Path(self._tmp.name)
        self.plan = self.tf_dir / "p.tfplan"
        self.plan.write_bytes(b"x")
        self.runner = _runner(self.tf_dir)
        self.ctx = SimpleNamespace(region="eu-central-1")

    def tearDown(self):
        self._tmp.cleanup()

    def test_unparseable_plan_fails_closed(self):
        with mock.patch.object(self.runner, "show_plan", return_value=_show(stdout="not json")):
            ok, msg = self.runner.verify_plan_context_match(str(self.plan), self.ctx)
        self.assertFalse(ok)
        self.assertIn("fail-closed", msg)

    def test_matching_region_passes(self):
        doc = {"configuration": {"provider_config": {"aws": {"expressions": {
            "region": {"constant_value": "eu-central-1"}}}}}}
        with mock.patch.object(self.runner, "show_plan", return_value=_show(stdout=json.dumps(doc))):
            ok, _ = self.runner.verify_plan_context_match(str(self.plan), self.ctx)
        self.assertTrue(ok)

    def test_foreign_region_fails(self):
        doc = {"configuration": {"provider_config": {"aws": {"expressions": {
            "region": {"constant_value": "us-east-1"}}}}}}
        with mock.patch.object(self.runner, "show_plan", return_value=_show(stdout=json.dumps(doc))):
            ok, _ = self.runner.verify_plan_context_match(str(self.plan), self.ctx)
        self.assertFalse(ok)


class TestRunDirectoryHonoured(unittest.TestCase):
    def test_create_run_dir_uses_base_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "custom-runs"
            manager = RunDirectoryManager(str(base))
            run_dir = manager.create_run_dir("20261130-120000")
            self.assertEqual(run_dir, base.resolve() / "20261130-120000")
            for sub in ("logs", "plans", "artifacts"):
                self.assertTrue((run_dir / sub).is_dir())
            self.assertTrue(str(run_dir).startswith(str(base.resolve())))


class TestSingleArtifactIdentity(unittest.TestCase):
    """The deploy/destroy path must not copy the plan into the Terraform dir."""

    def test_no_copy_into_terraform_dir_in_cli(self):
        source = Path("installer/cli/main.py").read_text(encoding="utf-8")
        self.assertNotIn("shutil.copy2(plan_file, terraform_plan)", source)
        self.assertNotIn("Plan copied to", source)
        self.assertNotIn("Destroy plan copied", source)

    def test_apply_and_destroy_use_verified_path(self):
        source = Path("installer/cli/main.py").read_text(encoding="utf-8")
        # MO-INSTALLER-FINAL-CONSOLIDATION-02: the verified, resolved run-dir
        # artifact is the applied artifact; the execution boundary runs first.
        self.assertIn("apply_result = runner.apply(str(plan_file.resolve()))", source)
        self.assertIn("destroy_result = runner.destroy(str(plan_file.resolve()))", source)
        self.assertNotIn('runner.apply(str(Path.cwd() / parsed.plan))', source)
        self.assertNotIn('runner.destroy(str(Path.cwd() / parsed.plan))', source)
        self.assertIn(
            "self._verify_execution_boundary(context, plan_file, PlanOperation.DEPLOY)", source)
        self.assertIn(
            "self._verify_execution_boundary(context, plan_file, PlanOperation.DESTROY)", source)

    def test_plan_flow_writes_no_timestamp_duplicate(self):
        source = Path("installer/cli/main.py").read_text(encoding="utf-8")
        self.assertNotIn("save_plan_safely(", source)


if __name__ == "__main__":
    unittest.main()
