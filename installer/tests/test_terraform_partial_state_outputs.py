"""MO-INSTALLER-LIFECYCLE-REMEDIATION-01D: echte Terraform-Ausdrucksregression.

Die sechs (plus drei direkt verwandte Schwester-)Outputs in
``terraform/modules/lambda/outputs.tf`` und ``terraform/modules/monitoring/outputs.tf``
indizieren ``count``-geschuetzte Ressourcen mit ``[0]``. Bei einem Refresh-Only-
Plan einer teilinstallierten Stack sind diese Instanzen nicht im State -> leeres
Tuple -> ``Invalid index`` (QA-02H). Der Fix umschliesst die Ausdruecke mit
``try(..., null)``.

Dieser Test wertet echte HCL-Ausdruecke mit der Terraform-Engine aus -- keine
reinen String-Assertions. Er nutzt ausschliesslich den eingebauten Provider
``terraform_data`` in einem lokalen Temporary Directory: kein AWS-Provider,
kein Remote-Backend, keine Netzwerk- oder AWS-Zugriffe, keine Mutation des
QA-02-States. Ein ``legacy``-Fixture ohne den Guard dient als Negativkontrolle
und beweist, dass der Test nicht vakuell ist.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "installer" / "tests" / "fixtures" / "terraform_partial_state"
LAMBDA_OUTPUTS = REPO_ROOT / "terraform" / "modules" / "lambda" / "outputs.tf"
MONITORING_OUTPUTS = REPO_ROOT / "terraform" / "modules" / "monitoring" / "outputs.tf"
ROOT_OUTPUTS = REPO_ROOT / "terraform" / "outputs.tf"

OUTPUT_NAMES = (
    "log_group_name",
    "dashboard_name",
    "dashboard_arn",
    "alarm_api_5xx_arn",
    "alarm_api_4xx_arn",
    "alarm_lambda_errors_arn",
    "alarm_lambda_duration_arn",
    "alarm_lambda_throttles_arn",
    "alarm_dynamodb_throttled_arn",
)


@unittest.skipUnless(shutil.which("terraform"), "terraform binary not available")
class TestPartialStateOutputHardening(unittest.TestCase):
    """Verifiziert alle sechs geforderten Szenarien mit echter Terraform-Auswertung."""

    def _run(self, args: list[str], cwd: Path):
        proc = subprocess.run(
            ["terraform", *args], cwd=cwd, capture_output=True, text=True
        )
        return proc.returncode, proc.stdout + proc.stderr

    def _fresh(self, variant: str) -> Path:
        """Kopiert ein Fixture in ein frisches Temp-Dir und initialisiert es offline."""
        target = Path(tempfile.mkdtemp(prefix=f"mo01d-{variant}-"))
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        for item in (FIXTURES / variant).iterdir():
            if item.is_file():
                shutil.copy2(item, target / item.name)
        rc, out = self._run(["init", "-backend=false", "-input=false"], target)
        self.assertEqual(rc, 0, f"terraform init failed: {out}")
        return target

    def _apply(self, d: Path, enabled: bool, dashboard: bool) -> None:
        rc, out = self._run(
            [
                "apply",
                "-auto-approve",
                "-input=false",
                f"-var=enabled={str(enabled).lower()}",
                f"-var=dashboard_enabled={str(dashboard).lower()}",
            ],
            d,
        )
        self.assertEqual(rc, 0, f"fixture apply failed: {out}")

    def _plan(self, d: Path, extra: list[str], enabled: bool, dashboard: bool):
        plan = d / "scenario.tfplan"
        if plan.exists():
            plan.unlink()
        rc, out = self._run(
            [
                "plan",
                *extra,
                "-input=false",
                f"-var=enabled={str(enabled).lower()}",
                f"-var=dashboard_enabled={str(dashboard).lower()}",
                f"-out={plan.name}",
            ],
            d,
        )
        if rc != 0:
            return rc, out, None
        rc2, raw = self._run(["show", "-json", plan.name], d)
        self.assertEqual(rc2, 0, f"terraform show failed: {raw}")
        return rc, out, json.loads(raw)

    def _outputs(self, d: Path) -> dict:
        rc, raw = self._run(["output", "-json"], d)
        self.assertEqual(rc, 0, f"terraform output failed: {raw}")
        return json.loads(raw)

    # --- 1. enabled resource present: completed-installation values preserved ---
    def test_enabled_resource_present_keeps_values(self) -> None:
        d = self._fresh("hardened")
        self._apply(d, True, True)
        values = self._outputs(d)
        for name in ("log_group_name", "dashboard_name"):
            self.assertEqual(values[name]["type"], "string")
            self.assertIsInstance(values[name]["value"], str)
            self.assertTrue(values[name]["value"])
        rc, _, plan = self._plan(d, [], True, True)
        self.assertEqual(rc, 0)
        self.assertFalse(plan["errored"])
        for name in ("log_group_name", "dashboard_name"):
            self.assertEqual(plan["output_changes"][name]["actions"], ["no-op"])

    # --- 2. disabled optional resource: null preserved ---
    def test_disabled_optional_resource_is_null(self) -> None:
        d = self._fresh("hardened")
        self._apply(d, False, False)
        values = self._outputs(d)
        # Terraform omits null outputs from `output -json` entirely.
        for name in ("log_group_name", "dashboard_name"):
            self.assertIsNone(values.get(name, {}).get("value"))

        # Only the dashboard disabled: handler output must remain intact.
        d2 = self._fresh("hardened")
        self._apply(d2, True, False)
        values2 = self._outputs(d2)
        self.assertTrue(values2["log_group_name"]["value"])
        self.assertIsNone(values2.get("dashboard_name", {}).get("value"))

    # --- 3. enabled but missing from partial state: refresh-only must not abort ---
    def test_enabled_missing_from_partial_state_refresh_only_is_null(self) -> None:
        d = self._fresh("hardened")
        self._apply(d, False, False)  # empty state
        rc, out, plan = self._plan(d, ["-refresh-only"], True, True)
        self.assertEqual(rc, 0, f"hardened refresh-only plan failed: {out}")
        self.assertFalse(plan["errored"])
        for name in ("log_group_name", "dashboard_name"):
            change = plan["output_changes"][name]
            self.assertIsNone(change["after"])
            self.assertFalse(change["after_unknown"])

    # --- negative control: the unfixed expression must fail in the same scenario ---
    def test_legacy_without_guard_fails_invalid_index(self) -> None:
        # No state at all is the cleanest partial-state control: the count=1
        # resources are absent, so the unguarded [0] must abort the plan.
        d = self._fresh("legacy")
        rc, out, _ = self._plan(d, ["-refresh-only"], True, True)
        self.assertNotEqual(rc, 0)
        self.assertIn("Invalid index", out)
        self.assertIn("empty tuple", out)

    # --- 4. unknown value during normal create planning is preserved ---
    def test_unknown_preserved_during_normal_create_plan(self) -> None:
        d = self._fresh("hardened")
        self._apply(d, False, False)
        rc, out, plan = self._plan(d, [], True, True)
        self.assertEqual(rc, 0, f"normal create plan failed: {out}")
        self.assertFalse(plan["errored"])
        for name in ("log_group_name", "dashboard_name"):
            change = plan["output_changes"][name]
            self.assertTrue(change["after_unknown"], f"{name} lost its unknown value")
            self.assertIsNone(change.get("after"))

    # --- 5. refresh-only with complete state retains the real values ---
    def test_refresh_only_complete_state_retains_values(self) -> None:
        d = self._fresh("hardened")
        self._apply(d, True, True)
        before = self._outputs(d)
        rc, out, plan = self._plan(d, ["-refresh-only"], True, True)
        self.assertEqual(rc, 0, f"refresh-only plan failed: {out}")
        self.assertFalse(plan["errored"])
        for name in ("log_group_name", "dashboard_name"):
            self.assertEqual(plan["output_changes"][name]["after"], before[name]["value"])

    # --- 6. destroy evaluation succeeds and resolves values from state ---
    def test_destroy_evaluation_succeeds(self) -> None:
        d = self._fresh("hardened")
        self._apply(d, True, True)
        before = self._outputs(d)
        rc, out, plan = self._plan(d, ["-destroy"], True, True)
        self.assertEqual(rc, 0, f"destroy plan failed: {out}")
        self.assertFalse(plan["errored"])
        for name in ("log_group_name", "dashboard_name"):
            change = plan["output_changes"][name]
            self.assertEqual(change["actions"], ["delete"])
            self.assertEqual(change["before"], before[name]["value"])
            self.assertIsNone(change["after"])


class TestHardenedOutputSourceContract(unittest.TestCase):
    """Ergaenzende statische Absicherung: Namen/Typen und Guard-Scope."""

    def test_all_nine_outputs_use_try_null_and_keep_reference(self) -> None:
        source = LAMBDA_OUTPUTS.read_text(encoding="utf-8") + MONITORING_OUTPUTS.read_text(
            encoding="utf-8"
        )
        references = {
            "log_group_name": "aws_cloudwatch_log_group.handler[0].name",
            "dashboard_name": "aws_cloudwatch_dashboard.orders_overview[0].dashboard_name",
            "dashboard_arn": "aws_cloudwatch_dashboard.orders_overview[0].dashboard_arn",
            "alarm_api_5xx_arn": "aws_cloudwatch_metric_alarm.api_5xx[0].arn",
            "alarm_api_4xx_arn": "aws_cloudwatch_metric_alarm.api_4xx[0].arn",
            "alarm_lambda_errors_arn": "aws_cloudwatch_metric_alarm.lambda_errors[0].arn",
            "alarm_lambda_duration_arn": "aws_cloudwatch_metric_alarm.lambda_duration[0].arn",
            "alarm_lambda_throttles_arn": "aws_cloudwatch_metric_alarm.lambda_throttles[0].arn",
            "alarm_dynamodb_throttled_arn": "aws_cloudwatch_metric_alarm.dynamodb_throttled[0].arn",
        }
        self.assertEqual(set(references), set(OUTPUT_NAMES))
        for name, ref in references.items():
            self.assertIn(f'output "{name}"', source, f"output {name} missing")
            self.assertIn(ref, source, f"reference of {name} changed")
        # Every [0] index in these two files must now be inside try(..., null).
        for line in source.splitlines():
            if "[0]" in line and "value" in line:
                self.assertTrue(
                    line.strip().startswith("value") and "try(" in line and ", null)" in line,
                    f"unguarded index expression: {line}",
                )

    def test_no_downstream_root_output_or_module_builder_consumer(self) -> None:
        """Die gehaerteten Modul-Outputs werden nicht weiterverbraucht.

        root outputs.tf re-exportiert sie bewusst nicht; deshalb aendert die
        Guard-Ergaenzung keine Root-Output-Signatur. Module Builder und der
        Cleanup-Vertrag verwenden nur Namen als Identitaetsstrings.
        """
        root = ROOT_OUTPUTS.read_text(encoding="utf-8")
        for name in OUTPUT_NAMES:
            self.assertNotIn(f"module.lambda.{name}", root)
            self.assertNotIn(f"module.monitoring.{name}", root)
        builder_root = REPO_ROOT / "module_builder"
        builder_sources = "\n".join(
            p.read_text(encoding="utf-8")
            for p in builder_root.rglob("*.py")
            if "__pycache__" not in str(p)
        )
        for name in ("alarm_lambda_errors_arn", "dashboard_name", "log_group_name"):
            self.assertNotIn(name, builder_sources)
        cleanup = (REPO_ROOT / "installer" / "core" / "cleanup_contract.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"log_group_name"', cleanup)  # Identitaetsschluessel, kein Output-Verbrauch


if __name__ == "__main__":
    unittest.main()
