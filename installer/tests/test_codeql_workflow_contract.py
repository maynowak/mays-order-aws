"""MOS-CODEQL-CONSOLIDATION-01 — CodeQL action pin and workflow contract tests.

Pure local/offline regression tests (no network, no GitHub API, no AWS).
They protect the consolidated CodeQL action version, SHA pinning, stable
workflow triggers/categories and the Dependabot CodeQL grouping.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
CODEQL_YML = WORKFLOWS / "codeql.yml"
DEPENDENCY_YML = WORKFLOWS / "dependency-check.yml"
SECURITY_YML = WORKFLOWS / "security.yml"
DEPENDABOT_YML = ROOT / ".github" / "dependabot.yml"

TARGET_CODEQL_SHA = "536ab0cf61cdc964bbc218ac93b5274e7c297b2c"
TARGET_CODEQL_VERSION = "v4.39.7"
CODEQL_ACTION_RE = re.compile(
    r"^\s*uses:\s+github/codeql-action/([a-z-]+)@([0-9a-f]{40})\s+#\s+(v\S+)\s*$",
    re.MULTILINE,
)
ANY_USES_RE = re.compile(r"^\s*uses:\s+(\S+)(?:\s+#\s+(.+))?\s*$", re.MULTILINE)


class TestCodeQLActionPins(unittest.TestCase):
    def _codeql_uses(self):
        entries = []
        for path in sorted(WORKFLOWS.glob("*.yml")):
            text = path.read_text(encoding="utf-8")
            for match in CODEQL_ACTION_RE.finditer(text):
                entries.append((path.name, match.group(1), match.group(2), match.group(3)))
        return entries

    def test_all_codeql_actions_use_one_consolidated_pin(self):
        entries = self._codeql_uses()
        self.assertEqual(
            {name for _, name, _, _ in entries},
            {"init", "analyze", "upload-sarif"},
        )
        for filename, action, sha, version in entries:
            with self.subTest(file=filename, action=action):
                self.assertEqual(sha, TARGET_CODEQL_SHA)
                self.assertEqual(version, TARGET_CODEQL_VERSION)

    def test_init_and_analyze_share_the_same_version(self):
        codeql_text = CODEQL_YML.read_text(encoding="utf-8")
        found = {
            action: (sha, version)
            for action, sha, version in CODEQL_ACTION_RE.findall(codeql_text)
        }
        self.assertIn("init", found)
        self.assertIn("analyze", found)
        self.assertEqual(found["init"], found["analyze"])
        self.assertEqual(found["init"], (TARGET_CODEQL_SHA, TARGET_CODEQL_VERSION))

    def test_upload_sarif_uses_same_version(self):
        found = {
            action: (sha, version)
            for action, sha, version in CODEQL_ACTION_RE.findall(
                DEPENDENCY_YML.read_text(encoding="utf-8")
            )
        }
        self.assertIn("upload-sarif", found)
        self.assertEqual(found["upload-sarif"], (TARGET_CODEQL_SHA, TARGET_CODEQL_VERSION))

    def test_external_actions_are_sha_pinned(self):
        sha_re = re.compile(r"^[0-9a-f]{40}$")
        for path in sorted(WORKFLOWS.glob("*.yml")):
            for uses, comment in ANY_USES_RE.findall(path.read_text(encoding="utf-8")):
                if uses.startswith("./"):
                    continue
                if "@" not in uses:
                    self.fail(f"{path.name}: unpinned action reference: {uses}")
                ref = uses.rsplit("@", 1)[1]
                with self.subTest(file=path.name, uses=uses):
                    self.assertRegex(ref, sha_re)
                    self.assertIsNotNone(comment, "SHA-pinned action needs version comment")


class TestWorkflowContracts(unittest.TestCase):
    def test_reusable_workflows_are_workflow_call_only(self):
        for path in (CODEQL_YML, DEPENDENCY_YML):
            text = path.read_text(encoding="utf-8")
            self.assertIn("workflow_call:", text)
            self.assertNotRegex(text, r"(?m)^\s+push:")
            self.assertNotRegex(text, r"(?m)^\s+pull_request:")
            self.assertNotRegex(text, r"(?m)^\s+schedule:")
            self.assertNotRegex(text, r"(?m)^\s+workflow_dispatch:")

    def test_security_workflow_remains_central_trigger(self):
        text = SECURITY_YML.read_text(encoding="utf-8")
        self.assertIn("push:", text)
        self.assertIn("pull_request:", text)
        self.assertIn("schedule:", text)
        self.assertIn("0 3 * * 1", text)
        self.assertIn("0 6 * * *", text)
        self.assertIn("uses: ./.github/workflows/codeql.yml", text)
        self.assertIn("uses: ./.github/workflows/dependency-check.yml", text)

    def test_sarif_categories_and_findings_gate_remain_stable(self):
        codeql_text = CODEQL_YML.read_text(encoding="utf-8")
        dependency_text = DEPENDENCY_YML.read_text(encoding="utf-8")
        security_text = SECURITY_YML.read_text(encoding="utf-8")
        self.assertIn('category: "/language:${{ matrix.language }}"', codeql_text)
        self.assertIn("category: dependency-check", dependency_text)
        for marker in (
            "Block on failed mandatory scanners",
            "Block on unexpected skips",
            "Enforce Findings Gate outcomes",
            "Run Findings Gate (CodeQL)",
            "Run Findings Gate (Dependency)",
        ):
            self.assertIn(marker, security_text)

    def test_workflow_permissions_remain_least_privilege(self):
        codeql_text = CODEQL_YML.read_text(encoding="utf-8")
        dependency_text = DEPENDENCY_YML.read_text(encoding="utf-8")
        security_text = SECURITY_YML.read_text(encoding="utf-8")
        self.assertIn("security-events: write", codeql_text)
        self.assertIn("security-events: write", dependency_text)
        self.assertNotIn("write-all", codeql_text)
        self.assertNotIn("write-all", dependency_text)
        self.assertNotIn("write-all", security_text)
        self.assertIn("contents: read", security_text)


class TestDependabotCodeQLGrouping(unittest.TestCase):
    def test_codeql_actions_are_grouped_for_github_actions(self):
        text = DEPENDABOT_YML.read_text(encoding="utf-8")
        # The github-actions update entry must contain a group matching all
        # github/codeql-action/* dependencies so init/analyze/upload-sarif
        # cannot be upgraded in separate PRs again.
        match = re.search(
            r'package-ecosystem:\s*"github-actions".*?(?=\n\s*-\s*package-ecosystem:|\Z)',
            text,
            re.DOTALL,
        )
        self.assertIsNotNone(match, "github-actions Dependabot entry missing")
        block = match.group(0)
        self.assertRegex(block, r"groups:\s*\n\s+[A-Za-z0-9_-]+:")
        self.assertIn('"github/codeql-action*"', block)

    def test_terraform_updates_remain_ungrouped(self):
        text = DEPENDABOT_YML.read_text(encoding="utf-8")
        for block in re.findall(
            r'package-ecosystem:\s*"terraform".*?(?=\n\s*-\s*package-ecosystem:|\Z)',
            text,
            re.DOTALL,
        ):
            self.assertNotIn("groups:", block)


if __name__ == "__main__":
    unittest.main()
