"""Regression tests for MO-INSTALLER-LIFECYCLE-REMEDIATION-01 Step 3.

Focus: destroy planning permission != execution permission; mandatory controls.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from installer.core.cleanup_contract import inspect_destroy_plan_resources
from installer.core.deployment_identity import DeploymentId, PlanOperation
from installer.core.plan_manifest import PlanManifest


DEPLOYMENT_ID = DeploymentId("240571105849", "mays-orders-rc4", "development")


def _destroy_plan(*addresses):
    return {
        "resource_changes": [
            {
                "address": a,
                "type": "aws_s3_bucket" if "bucket" in a else "aws_dynamodb_table",
                "change": {"actions": ["delete"]},
            }
            for a in addresses
        ]
    }


class TestDestroyPlanInspection(unittest.TestCase):
    def test_authorized_isolated_destroy_resources_pass(self):
        plan = _destroy_plan(
            "module.dynamodb.aws_dynamodb_table.orders",
            "aws_cognito_user_pool.main",
        )
        self.assertEqual(
            inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4"), []
        )

    def test_shared_protected_resource_rejected(self):
        plan = _destroy_plan("aws_s3_bucket.mays-orders-tfstate-central-240571105849")
        errors = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4")
        self.assertTrue(any("Geschuetzte/gemeinsame Ressource" in e for e in errors))

    def test_ris_resource_rejected(self):
        plan = _destroy_plan("aws_lambda_function.ris-dev-mays-orders-handler")
        errors = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4")
        self.assertTrue(any("ris-dev-mays-orders" in e for e in errors))

    def test_mixed_shared_and_test_owned_rejected(self):
        plan = _destroy_plan(
            "module.dynamodb.aws_dynamodb_table.orders",
            "aws_dynamodb_table.mays-orders-terraform-locks",
        )
        errors = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4")
        self.assertTrue(errors)
        self.assertTrue(any("terraform-locks" in e for e in errors))

    def test_non_delete_action_rejected(self):
        plan = {
            "resource_changes": [
                {
                    "address": "aws_s3_bucket.test",
                    "type": "aws_s3_bucket",
                    "change": {"actions": ["create"]},
                }
            ]
        }
        errors = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4")
        self.assertTrue(any("Nicht-destruktive Aktion" in e for e in errors))

    def test_empty_plan_rejected_fail_closed(self):
        errors = inspect_destroy_plan_resources({"resource_changes": []}, project_name="p")
        self.assertTrue(errors)

    def test_invalid_plan_rejected_fail_closed(self):
        self.assertTrue(inspect_destroy_plan_resources(None, project_name="p"))
        self.assertTrue(inspect_destroy_plan_resources({}, project_name="p"))


class TestDestroyExecutionControls(unittest.TestCase):
    def _context(self, tmpdir):
        from installer.core.context import InstallationContext

        ctx = InstallationContext(
            aws_profile="test-profile",
            project_name="mays-orders-rc4",
            terraform_workspace="mays-orders-rc4",
            terraform_dir=tmpdir,
            dry_run=True,
            allow_aws_operations=True,
        )
        ctx.aws_execution_context = SimpleNamespace(account_id="240571105849")
        ctx.validate_aws_context = MagicMock(return_value=True)
        ctx.get_deployment_context = MagicMock(
            return_value=SimpleNamespace(
                deployment_id=str(DEPLOYMENT_ID),
                version="0.1.0",
                development_state=SimpleNamespace(phase="H2"),
            )
        )
        return ctx

    def _backend(self):
        backend = MagicMock()
        backend.state_key.return_value = "env:/mays-orders-rc4/terraform.tfstate"
        backend.comparison_dict.return_value = {"type": "s3"}
        return backend

    def _destroy_patches(self, backend, manifest=None):
        from installer.cli.main import InstallerCLI

        return [
            patch.object(InstallerCLI, "_verify_plan_manifest", return_value=True),
            patch.object(InstallerCLI, "_verify_destroy_plan", return_value=(True, "")),
            patch("installer.cli.main.PlanDiscovery.validate_plan_context", return_value=(True, "")),
            patch("installer.cli.main.PlanMetadata.parse_filename", return_value=None),
            patch("installer.core.plan_contract.load_backend_contract", return_value=backend),
            patch("installer.core.cleanup_contract.validate_cleanup_target", return_value=[]),
            patch("installer.core.plan_manifest.PlanManifest.load", return_value=manifest),
        ]

    def _runner(self, plan):
        runner = MagicMock()
        runner.show_plan.return_value = SimpleNamespace(success=True, stdout=json.dumps(plan), stderr="")
        runner.verify_plan_integrity.return_value = (True, "")
        runner.verify_plan_context_match.return_value = (True, "")
        runner.destroy.return_value = SimpleNamespace(success=True, stderr="")
        runner.state_list.return_value = SimpleNamespace(success=True, stdout="")
        return runner

    def _manifest(self, **kwargs):
        data = dict(
            deployment_id=DEPLOYMENT_ID,
            operation=PlanOperation.DESTROY,
            region="eu-central-1",
            workspace="mays-orders-rc4",
            backend={"type": "s3"},
            state_key="env:/mays-orders-rc4/terraform.tfstate",
            plan_file="plan.tfplan",
            plan_sha256="x",
            plan_size=1,
            drift_status="NO_DRIFT",
        )
        data.update(kwargs)
        return PlanManifest(**data)

    def test_unresolved_drift_blocks_destroy(self):
        from installer.cli.main import InstallerCLI

        with tempfile.TemporaryDirectory() as tmpdir:
            plan = Path(tmpdir) / "destroy.tfplan"
            plan.write_bytes(b"plan")
            ctx = self._context(tmpdir)
            parsed = SimpleNamespace(plan=str(plan), yes=True, allow_legacy_manifest=False)
            runner = self._runner(_destroy_plan("aws_s3_bucket.test"))
            stdout = io.StringIO()
            with ExitStack() as stack:
                for p in self._destroy_patches(self._backend(), manifest=self._manifest(drift_status="DRIFT_UNKNOWN")):
                    stack.enter_context(p)
                stack.enter_context(patch.object(InstallerCLI, "_make_runner", return_value=runner))
                stack.enter_context(redirect_stdout(stdout))
                result = InstallerCLI()._cmd_destroy(ctx, parsed, Path(tmpdir))
        self.assertEqual(result, 1)
        self.assertIn("drift/ownership status unresolved", stdout.getvalue())
        runner.destroy.assert_not_called()

    def test_missing_manifest_without_explicit_flag_blocks(self):
        from installer.cli.main import InstallerCLI

        with tempfile.TemporaryDirectory() as tmpdir:
            plan = Path(tmpdir) / "destroy.tfplan"
            plan.write_bytes(b"plan")
            ctx = self._context(tmpdir)
            parsed = SimpleNamespace(plan=str(plan), yes=True, allow_legacy_manifest=False)
            runner = self._runner(_destroy_plan("aws_s3_bucket.test"))
            stdout = io.StringIO()
            with ExitStack() as stack:
                for p in self._destroy_patches(self._backend(), manifest=None):
                    stack.enter_context(p)
                stack.enter_context(patch.object(InstallerCLI, "_make_runner", return_value=runner))
                stack.enter_context(redirect_stdout(stdout))
                result = InstallerCLI()._cmd_destroy(ctx, parsed, Path(tmpdir))
        self.assertEqual(result, 1)
        runner.destroy.assert_not_called()

    def test_shared_resource_in_plan_blocks_even_with_yes(self):
        from installer.cli.main import InstallerCLI

        with tempfile.TemporaryDirectory() as tmpdir:
            plan = Path(tmpdir) / "destroy.tfplan"
            plan.write_bytes(b"plan")
            ctx = self._context(tmpdir)
            parsed = SimpleNamespace(plan=str(plan), yes=True, allow_legacy_manifest=False)
            runner = self._runner(_destroy_plan("aws_dynamodb_table.mays-orders-terraform-locks"))
            stdout = io.StringIO()
            with ExitStack() as stack:
                for p in self._destroy_patches(self._backend(), manifest=self._manifest()):
                    stack.enter_context(p)
                stack.enter_context(patch.object(InstallerCLI, "_make_runner", return_value=runner))
                stack.enter_context(redirect_stdout(stdout))
                result = InstallerCLI()._cmd_destroy(ctx, parsed, Path(tmpdir))
        self.assertEqual(result, 1)
        self.assertIn("mandatory resource-scope/ownership checks failed", stdout.getvalue())
        runner.destroy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
