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


def _destroy_plan(*addresses, include_prior_state=True, before_map=None, prior_map=None):
    before_map = before_map or {}
    prior_map = prior_map or {}
    changes = []
    prior_resources = []
    for a in addresses:
        rtype = "aws_s3_bucket" if "bucket" in a or "s3" in a else "aws_dynamodb_table"
        if "lambda" in a:
            rtype = "aws_lambda_function"
        before = before_map.get(a, {"id": a, "name": a.rsplit(".", 1)[-1]})
        changes.append(
            {
                "address": a,
                "type": rtype,
                "mode": "managed",
                "change": {"actions": ["delete"], "before": before},
            }
        )
        pvals = prior_map.get(a, before)
        prior_resources.append(
            {
                "address": a,
                "type": rtype,
                "mode": "managed",
                "provider_name": "registry.terraform.io/hashicorp/aws",
                "values": pvals,
            }
        )
    plan = {"resource_changes": changes}
    if include_prior_state:
        plan["prior_state"] = {
            "format_version": "1.0",
            "terraform_version": "1.6.0",
            "lineage": "lineage-1",
            "serial": 1,
            "values": {"root_module": {"resources": prior_resources}},
        }
    return plan


def _manifest_for_plan(plan, **kwargs):
    from installer.core.cleanup_contract import build_managed_resource_inventory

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
        state_lineage="lineage-1",
        state_serial=1,
        managed_resource_inventory=build_managed_resource_inventory(plan),
    )
    data.update(kwargs)
    return PlanManifest(**data)


class TestDestroyPlanInspection(unittest.TestCase):
    def test_authorized_isolated_destroy_resources_pass(self):
        plan = _destroy_plan(
            "module.dynamodb.aws_dynamodb_table.orders",
            "aws_cognito_user_pool.main",
        )
        m = _manifest_for_plan(plan)
        self.assertEqual(
            inspect_destroy_plan_resources(
                plan,
                project_name="mays-orders-rc4",
                manifest=m,
                expected_account="240571105849",
                expected_region="eu-central-1",
                expected_workspace="mays-orders-rc4",
                expected_state_key="env:/mays-orders-rc4/terraform.tfstate",
                expected_backend={"type": "s3"},
            ),
            [],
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
        self.assertTrue(any("Nicht-destruktive" in e and "Aktion" in e for e in errors))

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
            patch.object(InstallerCLI, "_verify_execution_boundary", return_value=True),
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

    def _manifest(self, inventory=None, **kwargs):
        if inventory is None:
            inventory = [
                {
                    "address": "aws_s3_bucket.test",
                    "type": "aws_s3_bucket",
                    "mode": "managed",
                    "provider_name": "registry.terraform.io/hashicorp/aws",
                    "action": ["delete"],
                    "identity_fingerprint": "missing",
                }
            ]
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
            state_lineage="lineage-1",
            state_serial=1,
            managed_resource_inventory=inventory,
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


class TestDestroyOwnershipProof(unittest.TestCase):
    """MO-INSTALLER-LIFECYCLE-REMEDIATION-01B Task 1."""

    def _manifest(self, inventory=None, **kwargs):
        if inventory is None:
            inventory = [{
                "address": "aws_s3_bucket.test", "type": "aws_s3_bucket", "mode": "managed",
                "provider_name": "registry.terraform.io/hashicorp/aws", "action": ["delete"],
                "identity_fingerprint": "missing",
            }]
        data = dict(
            deployment_id=DEPLOYMENT_ID, operation=PlanOperation.DESTROY, region="eu-central-1",
            workspace="mays-orders-rc4", backend={"type": "s3"}, state_key="env:/mays-orders-rc4/terraform.tfstate",
            plan_file="plan.tfplan", plan_sha256="x", plan_size=1, drift_status="NO_DRIFT",
            state_lineage="lineage-1", state_serial=1, managed_resource_inventory=inventory,
        )
        data.update(kwargs)
        return PlanManifest(**data)

    def _plan(self, addr="aws_s3_bucket.test", rtype="aws_s3_bucket", before=None):
        return {"resource_changes": [{"address": addr, "type": rtype, "mode": "managed", "change": {"actions": ["delete"], "before": before}}]}

    def test_positive_ownership_with_matching_inventory(self):
        plan = self._plan(before={"id": "bucket-1", "bucket": "bucket-1"})
        plan["prior_state"] = {
            "format_version": "1.0", "terraform_version": "1.6.0", "lineage": "lineage-1", "serial": 1,
            "values": {"root_module": {"resources": [{"address": "aws_s3_bucket.test", "type": "aws_s3_bucket", "mode": "managed", "provider_name": "registry.terraform.io/hashicorp/aws", "values": {"id": "bucket-1", "bucket": "bucket-1"}}]}},
        }
        inv = [{"address": "aws_s3_bucket.test", "type": "aws_s3_bucket", "mode": "managed", "provider_name": "registry.terraform.io/hashicorp/aws", "identity_fingerprint": inspect_destroy_plan_resources.__globals__["_resource_identity_fingerprint"]({"id": "bucket-1", "bucket": "bucket-1"})}]
        m = self._manifest(inventory=inv)
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=m, expected_account="240571105849", expected_region="eu-central-1", expected_workspace="mays-orders-rc4", expected_state_key="env:/mays-orders-rc4/terraform.tfstate", expected_backend={"type": "s3"})
        self.assertEqual(errs, [])

    def test_unknown_ownership_not_in_inventory_fails(self):
        plan = self._plan()
        m = self._manifest(inventory=[{"address": "aws_s3_bucket.other", "type": "aws_s3_bucket", "mode": "managed", "provider_name": "x", "action": ["delete"], "identity_fingerprint": "missing"}])
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=m)
        self.assertTrue(any("nicht in der manifestgebundenen Managed-Inventory" in e for e in errs))

    def test_identity_mismatch_fails(self):
        plan = self._plan(before={"id": "real-bucket"})
        inv = [{"address": "aws_s3_bucket.test", "type": "aws_s3_bucket", "mode": "managed", "provider_name": "x", "action": ["delete"], "identity_fingerprint": "deadbeef"}]
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=self._manifest(inventory=inv))
        self.assertTrue(any("Identitaetsfingerabdruck-Mismatch" in e for e in errs))

    def test_data_source_rejected(self):
        plan = {"resource_changes": [{"address": "data.aws_caller_identity.current", "type": "aws_caller_identity", "mode": "data", "change": {"actions": ["delete"], "before": {}}}]}
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=self._manifest(inventory=[]))
        self.assertTrue(any("Data source" in e for e in errs))

    def test_malformed_action_combination_rejected(self):
        plan = {"resource_changes": [{"address": "aws_s3_bucket.test", "type": "aws_s3_bucket", "mode": "managed", "change": {"actions": ["delete", "create"], "before": {}}}]}
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=self._manifest())
        self.assertTrue(any("Nicht-destruktive oder ungueltige Aktion" in e for e in errs))

    def test_missing_lineage_serial_fails(self):
        m = self._manifest(state_lineage=None, state_serial=None)
        errs = inspect_destroy_plan_resources(self._plan(), project_name="mays-orders-rc4", manifest=m)
        self.assertTrue(any("Lineage/Serial fehlt" in e for e in errs))

    def test_backend_workspace_region_account_mismatch_fail(self):
        m = self._manifest()
        errs = inspect_destroy_plan_resources(self._plan(), project_name="mays-orders-rc4", manifest=m, expected_account="000000000000", expected_region="us-east-1", expected_workspace="other", expected_state_key="env:/other/terraform.tfstate", expected_backend={"type": "local"})
        joined = "\n".join(errs)
        self.assertIn("Account", joined)
        self.assertIn("Region", joined)
        self.assertIn("Workspace", joined)
        self.assertIn("State-Key", joined)
        self.assertIn("Backend", joined)

    def test_inventory_completeness_missing_plan_resource_fails(self):
        m = self._manifest(inventory=[
            {"address": "aws_s3_bucket.test", "type": "aws_s3_bucket", "mode": "managed", "provider_name": "x", "action": ["delete"], "identity_fingerprint": "missing"},
            {"address": "aws_s3_bucket.extra", "type": "aws_s3_bucket", "mode": "managed", "provider_name": "x", "action": ["delete"], "identity_fingerprint": "missing"},
        ])
        errs = inspect_destroy_plan_resources(self._plan(), project_name="mays-orders-rc4", manifest=m)
        self.assertTrue(any("nicht vollstaendig" in e for e in errs))



class TestDestroyOwnership01C(unittest.TestCase):
    """MO-INSTALLER-LIFECYCLE-REMEDIATION-01C: independent ownership proof gaps."""

    def _manifest(self, plan, **kwargs):
        from installer.core.cleanup_contract import build_managed_resource_inventory
        data = dict(
            deployment_id=DEPLOYMENT_ID, operation=PlanOperation.DESTROY, region="eu-central-1",
            workspace="mays-orders-rc4", backend={"type": "s3"}, state_key="env:/mays-orders-rc4/terraform.tfstate",
            plan_file="plan.tfplan", plan_sha256="x", plan_size=1, drift_status="NO_DRIFT",
            state_lineage="lineage-1", state_serial=1,
            managed_resource_inventory=build_managed_resource_inventory(plan),
        )
        data.update(kwargs)
        return PlanManifest(**data)

    def test_genuine_isolated_deployment_ownership_succeeds(self):
        plan = _destroy_plan(
            "aws_lambda_function.app",
            "aws_dynamodb_table.orders",
            before_map={
                "aws_lambda_function.app": {"id": "mays-orders-rc4-handler", "arn": "arn:aws:lambda:eu-central-1:240571105849:function:mays-orders-rc4-handler", "function_name": "mays-orders-rc4-handler"},
                "aws_dynamodb_table.orders": {"id": "mays-orders-rc4-orders", "arn": "arn:aws:dynamodb:eu-central-1:240571105849:table/mays-orders-rc4-orders", "name": "mays-orders-rc4-orders"},
            },
        )
        errs = inspect_destroy_plan_resources(
            plan, project_name="mays-orders-rc4", manifest=self._manifest(plan),
            expected_account="240571105849", expected_region="eu-central-1",
            expected_workspace="mays-orders-rc4", expected_state_key="env:/mays-orders-rc4/terraform.tfstate",
            expected_backend={"type": "s3"},
        )
        self.assertEqual(errs, [])

    def test_inventory_derived_from_prior_state_not_delete_targets(self):
        # Plan proposes deleting only one resource, but prior_state has two managed resources.
        # Inventory must reflect prior_state (independent evidence), not only delete targets.
        from installer.core.cleanup_contract import build_managed_resource_inventory
        plan = _destroy_plan("aws_s3_bucket.app", before_map={"aws_s3_bucket.app": {"id": "bucket-a", "bucket": "bucket-a"}})
        plan["prior_state"]["values"]["root_module"]["resources"].append(
            {"address": "aws_s3_bucket.other", "type": "aws_s3_bucket", "mode": "managed", "provider_name": "registry.terraform.io/hashicorp/aws", "values": {"id": "bucket-b", "bucket": "bucket-b"}}
        )
        inv = build_managed_resource_inventory(plan)
        addrs = {e["address"] for e in inv}
        self.assertIn("aws_s3_bucket.app", addrs)
        self.assertIn("aws_s3_bucket.other", addrs)

    def test_shared_resources_in_plan_and_manifest_rejected(self):
        # Even if manifest inventory contains it, protected actual identity must reject.
        plan = _destroy_plan(
            "aws_s3_bucket.shared",
            before_map={"aws_s3_bucket.shared": {"id": "mays-orders-tfstate-central-240571105849", "bucket": "mays-orders-tfstate-central-240571105849"}},
        )
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=self._manifest(plan))
        self.assertTrue(any("Geschuetzte/gemeinsame Ressource" in e for e in errs))

    def test_empty_or_missing_resource_identity_rejected(self):
        plan = _destroy_plan("aws_s3_bucket.test", before_map={"aws_s3_bucket.test": {}}, prior_map={"aws_s3_bucket.test": {}})
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=self._manifest(plan))
        self.assertTrue(any("Identitaetsevidenz fehlt oder ist leer" in e for e in errs))
        # Missing before dict
        plan2 = _destroy_plan("aws_s3_bucket.test")
        plan2["resource_changes"][0]["change"]["before"] = None
        plan2["prior_state"]["values"]["root_module"]["resources"][0]["values"] = None
        errs2 = inspect_destroy_plan_resources(plan2, project_name="mays-orders-rc4", manifest=self._manifest(plan2))
        self.assertTrue(any("Identitaetsevidenz fehlt oder ist leer" in e or "prior_state-Identitaetsevidenz fehlt" in e for e in errs2))

    def test_protected_aws_identities_rejected_regardless_of_terraform_address(self):
        # Address looks benign, but actual AWS identity is protected/shared.
        plan = _destroy_plan(
            "aws_s3_bucket.looks_safe",
            before_map={"aws_s3_bucket.looks_safe": {"id": "mays-orders-terraform-locks", "bucket": "mays-orders-terraform-locks", "arn": "arn:aws:s3:::mays-orders-terraform-locks"}},
        )
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=self._manifest(plan))
        self.assertTrue(any("Geschuetzte/gemeinsame Ressource" in e for e in errs))
        self.assertTrue(any("terraform-locks" in e.lower() for e in errs))

    def test_legitimate_read_only_data_source_entries_handled(self):
        plan = _destroy_plan("aws_s3_bucket.app", before_map={"aws_s3_bucket.app": {"id": "app-bucket", "bucket": "app-bucket"}})
        plan["resource_changes"].append({
            "address": "data.aws_caller_identity.current",
            "mode": "data",
            "type": "aws_caller_identity",
            "change": {"actions": ["read"], "before": None, "after": {"id": "240571105849"}},
        })
        errs = inspect_destroy_plan_resources(
            plan, project_name="mays-orders-rc4", manifest=self._manifest(plan),
            expected_account="240571105849", expected_region="eu-central-1",
            expected_workspace="mays-orders-rc4", expected_state_key="env:/mays-orders-rc4/terraform.tfstate",
            expected_backend={"type": "s3"},
        )
        self.assertEqual(errs, [])

    def test_missing_independent_ownership_evidence_fails_closed(self):
        plan = _destroy_plan("aws_s3_bucket.app", include_prior_state=False)
        # no prior_state in plan
        errs = inspect_destroy_plan_resources(plan, project_name="mays-orders-rc4", manifest=None)
        self.assertTrue(any("prior_state" in e for e in errs))
        self.assertTrue(any("Manifest fehlt" in e or "Ownership-Nachweis unmoeglich" in e for e in errs))

    def test_unauthorized_deletion_never_reaches_execution(self):
        # CLI-level: protected identity in plan blocks before destroy.
        from installer.cli.main import InstallerCLI
        import io, json, tempfile
        from contextlib import ExitStack, redirect_stdout
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch

        with tempfile.TemporaryDirectory() as tmpdir:
            plan_file = Path(tmpdir) / "destroy.tfplan"
            plan_file.write_bytes(b"plan")
            bad_plan = _destroy_plan(
                "aws_s3_bucket.looks_safe",
                before_map={"aws_s3_bucket.looks_safe": {"id": "mays-orders-tfstate-central-240571105849", "bucket": "mays-orders-tfstate-central-240571105849"}},
            )
            manifest = self._manifest(bad_plan)
            ctx = SimpleNamespace(
                project_name="mays-orders-rc4", terraform_workspace="mays-orders-rc4", terraform_dir=tmpdir,
                aws_region="eu-central-1", environment="development", run_id="r1", deployment_version="0.1.0",
                aws_profile="test", dry_run=True, allow_aws_operations=True,
                development_phase="H2", development_step=0, development_status="development",
            )
            ctx.aws_execution_context = SimpleNamespace(account_id="240571105849")
            ctx.validate_aws_context = lambda: True
            ctx.get_deployment_context = lambda: SimpleNamespace(deployment_id=DEPLOYMENT_ID, version="0.1.0", development_state=SimpleNamespace(phase="H2"))
            runner = MagicMock()
            runner.show_plan.return_value = SimpleNamespace(success=True, stdout=json.dumps(bad_plan), stderr="")
            runner.verify_plan_integrity.return_value = (True, "")
            runner.verify_plan_context_match.return_value = (True, "")
            runner.init.return_value = SimpleNamespace(success=True, stderr="", stdout="")
            runner.destroy.return_value = SimpleNamespace(success=True, stderr="")
            runner.state_list.return_value = SimpleNamespace(success=True, stdout="")
            parsed = SimpleNamespace(plan=str(plan_file), yes=True, allow_legacy_manifest=False)
            backend = MagicMock()
            backend.state_key.return_value = "env:/mays-orders-rc4/terraform.tfstate"
            backend.comparison_dict.return_value = {"type": "s3"}
            stdout = io.StringIO()
            with ExitStack() as stack:
                stack.enter_context(patch.object(InstallerCLI, "_verify_plan_manifest", return_value=True))
                stack.enter_context(patch.object(InstallerCLI, "_verify_destroy_plan", return_value=(True, "")))
                stack.enter_context(patch.object(InstallerCLI, "_verify_execution_boundary", return_value=True))
                stack.enter_context(patch("installer.cli.main.PlanDiscovery.validate_plan_context", return_value=(True, "")))
                stack.enter_context(patch("installer.cli.main.PlanMetadata.parse_filename", return_value=None))
                stack.enter_context(patch("installer.core.plan_contract.load_backend_contract", return_value=backend))
                stack.enter_context(patch("installer.core.cleanup_contract.validate_cleanup_target", return_value=[]))
                stack.enter_context(patch("installer.core.plan_manifest.PlanManifest.load", return_value=manifest))
                stack.enter_context(patch.object(InstallerCLI, "_make_runner", return_value=runner))
                stack.enter_context(redirect_stdout(stdout))
                result = InstallerCLI()._cmd_destroy(ctx, parsed, Path(tmpdir))
            self.assertEqual(result, 1)
            runner.destroy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
