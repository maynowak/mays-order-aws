"""Phase 1/2 regression matrix for MO-INSTALLER-LIFECYCLE-REMEDIATION-01A.

Offline only; no AWS/Terraform remote operations.
"""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from installer.cli.main import InstallerCLI
from installer.core.deployment_identity import DeploymentId, PlanOperation
from installer.core.plan_manifest import PlanManifest, manifest_path_for


DEPLOYMENT_ID = DeploymentId("240571105849", "mays-orders-rc4", "development")


class _Backend:
    def comparison_dict(self):
        return {"type": "s3", "bucket": "b", "key": "terraform.tfstate", "region": "eu-central-1"}

    def state_key(self, workspace):
        return f"env:/{workspace}/terraform.tfstate"


def _context(tmpdir: str):
    from installer.core.context import InstallationContext

    ctx = InstallationContext(
        aws_profile="test",
        project_name="mays-orders-rc4",
        terraform_workspace="mays-orders-rc4",
        terraform_dir=tmpdir,
        dry_run=True,
        allow_aws_operations=True,
    )
    ctx.aws_execution_context = SimpleNamespace(account_id="240571105849")
    return ctx


def _write_manifest(plan: Path, **overrides):
    data = dict(
        deployment_id=DEPLOYMENT_ID,
        operation=PlanOperation.DEPLOY,
        region="eu-central-1",
        workspace="mays-orders-rc4",
        backend=_Backend().comparison_dict(),
        state_key=_Backend().state_key("mays-orders-rc4"),
        plan_file=plan.name,
        plan_sha256=hashlib.sha256(plan.read_bytes()).hexdigest(),
        plan_size=plan.stat().st_size,
        drift_status="NO_DRIFT",
    )
    data.update(overrides)
    PlanManifest(**data).write(plan)
    return manifest_path_for(plan)


class TestPhase1ManifestBinding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.plan = Path(self.tmp.name) / "deploy.tfplan"
        self.plan.write_bytes(b"plan-bytes")
        _write_manifest(self.plan)

    def tearDown(self):
        self.tmp.cleanup()

    def _verify(self, operation=PlanOperation.DEPLOY, **kwargs):
        cli = InstallerCLI()
        with patch("installer.core.plan_contract.load_backend_contract", return_value=_Backend()):
            return cli._verify_plan_manifest(_context(self.tmp.name), self.plan, operation, **kwargs)

    def test_missing_manifest_blocked_for_deploy(self):
        manifest_path_for(self.plan).unlink()
        self.assertFalse(self._verify())

    def test_modified_plan_checksum_blocked(self):
        self.plan.write_bytes(b"tampered")
        self.assertFalse(self._verify())

    def test_incorrect_account_binding_blocked(self):
        _write_manifest(self.plan, deployment_id=DeploymentId("999999999999", "mays-orders-rc4", "development"))
        self.assertFalse(self._verify())

    def test_incorrect_workspace_blocked(self):
        _write_manifest(self.plan, workspace="other-workspace", state_key="env:/other-workspace/terraform.tfstate")
        self.assertFalse(self._verify())

    def test_incorrect_region_blocked(self):
        _write_manifest(self.plan, region="us-east-1")
        self.assertFalse(self._verify())

    def test_operation_mismatch_apply_destroy_blocked(self):
        _write_manifest(self.plan, operation=PlanOperation.DESTROY)
        self.assertFalse(self._verify(operation=PlanOperation.DEPLOY))
        # deploy manifest used for destroy should also block
        _write_manifest(self.plan, operation=PlanOperation.DEPLOY)
        self.assertFalse(self._verify(operation=PlanOperation.DESTROY, require_manifest=False, allow_legacy_manifest=True, allow_missing_manifest=True))

    def test_legacy_v1_manifest_allowed_for_destroy_not_deploy(self):
        _write_manifest(self.plan, operation=PlanOperation.DESTROY)
        # force v1
        import json
        mp = manifest_path_for(self.plan)
        data = json.loads(mp.read_text(encoding="utf-8"))
        data["manifest_version"] = 1
        data.pop("deployment_source_fingerprint", None)
        data.pop("source_git_dirty", None)
        data.pop("source_fingerprint", None)
        mp.write_text(json.dumps(data), encoding="utf-8")
        self.assertFalse(self._verify(operation=PlanOperation.DEPLOY))
        self.assertTrue(self._verify(operation=PlanOperation.DESTROY, require_manifest=False, allow_legacy_manifest=True, allow_missing_manifest=False))


class TestPhase2WorkspaceInit(unittest.TestCase):
    """Static/behavioral checks for init-before-apply/destroy; no remote backend."""

    def test_deploy_runs_init_before_apply(self):
        import inspect
        src = inspect.getsource(InstallerCLI._cmd_deploy)
        init_idx = src.index("runner.init(backend=True")
        apply_idx = src.index("runner.apply(")
        self.assertLess(init_idx, apply_idx)

    def test_destroy_runs_init_before_destroy(self):
        import inspect
        src = inspect.getsource(InstallerCLI._cmd_destroy)
        init_idx = src.index("runner.init(backend=True")
        destroy_idx = src.index("runner.destroy(")
        self.assertLess(init_idx, destroy_idx)

    def test_deploy_and_destroy_use_context_runner(self):
        import inspect
        for name in ("_cmd_deploy", "_cmd_destroy"):
            src = inspect.getsource(getattr(InstallerCLI, name))
            self.assertIn("_make_runner(context)", src)

    def test_runner_init_supports_backend_and_reconfigure(self):
        import inspect
        from installer.terraform.runner import TerraformRunner
        src = inspect.getsource(TerraformRunner.init)
        self.assertIn("backend", src)
        self.assertIn("-backend=false", src)
        self.assertIn("reconfigure", src)
        self.assertIn("-input=false", src)


if __name__ == "__main__":
    unittest.main()
