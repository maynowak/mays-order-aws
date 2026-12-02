"""MAYS-AWS-QA-COST-AND-LIFECYCLE-POLICY-01: documentation anchors.

The ephemeral QA rule must stay anchored in the authoritative installer contract and be
referenced (not re-defined) by AGENTS.md and the lifecycle page. Docs-only guard; no AWS.
"""

import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "docs" / "contracts" / "INSTALLER-PLAN-AND-METADATA-CONTRACT.md"
AGENTS = ROOT / "AGENTS.md"
LIFECYCLE = ROOT / "docs" / "INSTALLER-LIFECYCLE.md"

POLICY_HEADING = "## 14. Ephemeral QA infrastructure policy"


class TestEphemeralQaPolicyDocs(unittest.TestCase):
    def test_contract_defines_the_policy_section(self):
        text = CONTRACT.read_text(encoding="utf-8")
        self.assertIn(POLICY_HEADING, text)
        self.assertIn(
            "`deploy → verify → functional E2E → destroy plan → owner approval → destroy → residual audit`",
            text,
        )
        self.assertIn("No unused QA installation between development phases.", text)
        self.assertIn("establish the actual resource and state status first", text)
        self.assertIn("state empty (`0` resources)", text)
        self.assertIn("shared backend and lock table", text)

    def test_policy_excludes_automation_and_approval_bypass(self):
        text = CONTRACT.read_text(encoding="utf-8")
        section = text.split(POLICY_HEADING, 1)[1]
        self.assertIn("automatic deletion routines", section)
        self.assertIn("scheduled stack expiry", section)
        self.assertIn("Deploy and destroy keep separate explicit human", section)
        self.assertIn("Policy Gate and the manifest/boundary gates stay in force", section)

    def test_agents_and_lifecycle_reference_the_contract(self):
        agents = AGENTS.read_text(encoding="utf-8")
        self.assertIn("Ephemeral QA infrastructure", agents)
        self.assertIn("INSTALLER-PLAN-AND-METADATA-CONTRACT.md` §14", agents)

        lifecycle = LIFECYCLE.read_text(encoding="utf-8")
        self.assertIn("### Ephemeral QA infrastructure", lifecycle)
        self.assertIn("§14", lifecycle)
        # The lifecycle page must point to the contract, not duplicate the rule text.
        self.assertNotIn("automatic deletion routines", lifecycle)

    def test_contract_binds_the_ris_target_state(self):
        text = CONTRACT.read_text(encoding="utf-8")
        section = text.split(POLICY_HEADING, 1)[1]
        self.assertIn("### 14.1 Binding target state for RIS installations", section)
        self.assertIn("`ris-dev` | **persistent and protected**", section)
        self.assertIn("`ris-dev2` | **ephemeral**", section)
        self.assertIn("single policy (no second definition)", section)
        self.assertIn("Production (`mays-orders`, dedicated Jobsearch pool)", section)

    def test_reports_carry_a_phase_index(self):
        agents = AGENTS.read_text(encoding="utf-8")
        self.assertIn("Report-Struktur", agents)
        self.assertIn("Phasen-Index", agents)


if __name__ == "__main__":
    unittest.main()
