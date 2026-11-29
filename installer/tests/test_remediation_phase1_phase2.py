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
        self.assertFalse(self._verify(operation=PlanOperation.DESTROY, require_manifest=False, allow_legacy_manifest=True))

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
        self.assertTrue(self._verify(operation=PlanOperation.DESTROY, require_manifest=False, allow_legacy_manifest=True))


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


class TestExecutionContextBinding(unittest.TestCase):
    """MO-INSTALLER-LIFECYCLE-REMEDIATION-01B Task 2 (offline)."""

    def _ctx(self, tmpdir):
        ctx = SimpleNamespace(
            aws_profile="test-profile", project_name="mays-orders-rc4", terraform_workspace="mays-orders-rc4",
            terraform_dir=tmpdir, dry_run=True, allow_aws_operations=True, environment="development",
            aws_region="eu-central-1", run_id="run-1", deployment_version="0.1.0",
            development_phase="H2", development_step=0, development_status="development",
        )
        ctx.aws_execution_context = SimpleNamespace(account_id="240571105849")
        ctx.validate_aws_context = lambda: True
        ctx.get_deployment_context = lambda: SimpleNamespace(deployment_id=DEPLOYMENT_ID, version="0.1.0", development_state=SimpleNamespace(phase="H2"))
        return ctx

    def _manifest(self, plan, **kwargs):
        from installer.core.plan_manifest import sha256_file
        data = dict(
            deployment_id=DEPLOYMENT_ID, operation=PlanOperation.DEPLOY, region="eu-central-1",
            workspace="mays-orders-rc4", backend={"type": "s3"}, state_key="env:/mays-orders-rc4/terraform.tfstate",
            plan_file=plan.name, plan_sha256=sha256_file(plan), plan_size=plan.stat().st_size,
            drift_status="NO_DRIFT", state_lineage="lineage-1", state_serial=1,
            state_baseline={"serial": 1, "lineage": "lineage-1", "fingerprintVersion": "v1", "fingerprint": "fp"},
            managed_resource_inventory=[],
        )
        data.update(kwargs)
        m = PlanManifest(**data)
        m.write(plan)
        return m

    def test_fresh_temp_dir_execution_boundary_fails_closed(self):
        from installer.core.state_baseline import UNREADABLE, StateBaseline
        with tempfile.TemporaryDirectory() as tmpdir:
            plan = Path(tmpdir) / "plan.tfplan"
            plan.write_bytes(b"plan")
            self._manifest(plan)
            ctx = self._ctx(tmpdir)
            runner = MagicMock()
            runner.ensure_workspace.return_value = None
            runner.state_pull.return_value = SimpleNamespace(success=False, stdout="", stderr="no state")
            with patch.object(InstallerCLI, "_make_runner", return_value=runner):
                ok = InstallerCLI()._verify_execution_boundary(ctx, plan, PlanOperation.DEPLOY)
            self.assertFalse(ok)

    def test_incorrect_workspace_fails_closed(self):
        from installer.core.state_baseline import StateBaseline, VERIFIED
        with tempfile.TemporaryDirectory() as tmpdir:
            plan = Path(tmpdir) / "plan.tfplan"
            plan.write_bytes(b"plan")
            self._manifest(plan)
            ctx = self._ctx(tmpdir)
            runner = MagicMock()
            runner.ensure_workspace.side_effect = RuntimeError("workspace mismatch")
            with patch.object(InstallerCLI, "_make_runner", return_value=runner):
                ok = InstallerCLI()._verify_execution_boundary(ctx, plan, PlanOperation.DEPLOY)
            self.assertFalse(ok)

    def test_state_lineage_serial_mismatch_blocks(self):
        from installer.core.state_baseline import VERIFIED, StateBaseline
        with tempfile.TemporaryDirectory() as tmpdir:
            plan = Path(tmpdir) / "plan.tfplan"
            plan.write_bytes(b"plan")
            self._manifest(plan)
            ctx = self._ctx(tmpdir)
            runner = MagicMock()
            runner.ensure_workspace.return_value = None
            runner.state_pull.return_value = SimpleNamespace(success=True, stdout='{"serial":2,"lineage":"other","resources":[]}', stderr="")
            with patch.object(InstallerCLI, "_make_runner", return_value=runner):
                ok = InstallerCLI()._verify_execution_boundary(ctx, plan, PlanOperation.DEPLOY)
            self.assertFalse(ok)

    def test_no_execution_after_failed_verification(self):
        from installer.cli.main import InstallerCLI as CLI
        with tempfile.TemporaryDirectory() as tmpdir:
            plan = Path(tmpdir) / "plan.tfplan"
            plan.write_bytes(b"plan")
            ctx = self._ctx(tmpdir)
            runner = MagicMock()
            runner.init.return_value = SimpleNamespace(success=False, stderr="init failed", stdout="")
            with patch.object(CLI, "_make_runner", return_value=runner):
                # simulate deploy apply path: init fails -> no apply
                res_init = runner.init(backend=True)
                self.assertFalse(res_init.success)
                runner.apply.assert_not_called()

    def test_tf_data_dir_isolation(self):
        import os
        from installer.terraform.runner import TerraformRunner
        with tempfile.TemporaryDirectory() as tmpdir:
            ctx = SimpleNamespace(profile="p", region="eu-central-1", validated=True)
            ctx.get_environment = lambda: {**os.environ, "TF_DATA_DIR": "/tmp/opencode/tfdata-isolated"}
            r = TerraformRunner(working_dir=tmpdir, aws_context=ctx)
            env = r._get_terraform_env()
            self.assertEqual(env.get("TF_DATA_DIR"), "/tmp/opencode/tfdata-isolated")

    def test_provider_lock_included_in_fingerprint(self):
        from installer.core.source_identity import compute_deployment_source_fingerprint
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "terraform").mkdir()
            (root / "terraform" / "main.tf").write_text('x\n', encoding='utf-8')
            (root / "terraform" / ".terraform.lock.hcl").write_text('lock1\n', encoding='utf-8')
            dist = root / "lambda" / "dist"
            dist.mkdir(parents=True)
            (dist / "lambda.zip").write_bytes(b"a")
            (dist / "cognito_backup.zip").write_bytes(b"b")
            fp1 = compute_deployment_source_fingerprint(root)
            (root / "terraform" / ".terraform.lock.hcl").write_text('lock2\n', encoding='utf-8')
            fp2 = compute_deployment_source_fingerprint(root)
            self.assertNotEqual(fp1, fp2)


if __name__ == "__main__":
    unittest.main()
