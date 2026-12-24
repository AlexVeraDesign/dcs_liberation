from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.policy_preflight import PreflightError, check_sync, preflight


def run_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


class PolicyPreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        run_git(self.repo, "init", "-q")
        run_git(self.repo, "config", "user.name", "Policy Test")
        run_git(self.repo, "config", "user.email", "policy-test@example.invalid")
        (self.repo / "README.md").write_text("base\n", encoding="utf-8")
        run_git(self.repo, "add", "README.md")
        run_git(self.repo, "commit", "-qm", "Initial project")
        self.base = run_git(self.repo, "rev-parse", "HEAD")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def commit(self, path: str, content: str, subject: str) -> str:
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        run_git(self.repo, "add", path)
        run_git(self.repo, "commit", "-qm", subject)
        return run_git(self.repo, "rev-parse", "HEAD")

    def test_matching_agents_copies_pass(self) -> None:
        canonical = self.root / "canonical.md"
        copy = self.root / "copy.md"
        canonical.write_bytes(b"policy\r\n")
        copy.write_bytes(b"policy\r\n")
        check_sync(canonical, copy)

    def test_mismatching_agents_copies_fail(self) -> None:
        canonical = self.root / "canonical.md"
        copy = self.root / "copy.md"
        canonical.write_text("canonical\n", encoding="utf-8")
        copy.write_text("different\n", encoding="utf-8")
        with self.assertRaisesRegex(PreflightError, "differs"):
            check_sync(canonical, copy)

    def test_unreadable_or_missing_copy_fails_closed(self) -> None:
        canonical = self.root / "canonical.md"
        canonical.write_text("policy\n", encoding="utf-8")
        with self.assertRaisesRegex(PreflightError, "Cannot read"):
            check_sync(canonical, self.root / "missing.md")

    def test_normal_change_passes(self) -> None:
        head = self.commit("game/example.py", "value = 1\n", "Fix example behavior")
        self.assertEqual(preflight(self.repo, self.base, head), [head])

    def test_policy_file_leak_fails(self) -> None:
        head = self.commit("AGENTS.md", "policy\n", "Add project instructions")
        with self.assertRaisesRegex(PreflightError, "AGENTS.md"):
            preflight(self.repo, self.base, head)

    def test_policy_workflow_leak_fails(self) -> None:
        head = self.commit(
            ".github/workflows/agent-policy.yml", "name: Policy\n", "Add policy check"
        )
        with self.assertRaisesRegex(PreflightError, "agent-policy.yml"):
            preflight(self.repo, self.base, head)

    def test_policy_leak_is_found_even_if_later_reverted(self) -> None:
        leaked = self.commit(
            "docs/agent-guides/hidden.md", "policy\n", "Add agent guide"
        )
        head = self.commit("docs/agent-guides/hidden.md", "", "Revert agent guide")
        self.assertNotEqual(leaked, head)
        with self.assertRaisesRegex(PreflightError, "agent-guides"):
            preflight(self.repo, self.base, head)

    def test_policy_commit_subject_fails(self) -> None:
        head = self.commit(
            "game/example.py", "value = 2\n", "Policy: adjust review behavior"
        )
        with self.assertRaisesRegex(PreflightError, "commit subject"):
            preflight(self.repo, self.base, head)

    def test_refs_changing_during_check_fail(self) -> None:
        head = self.commit("game/example.py", "value = 1\n", "Fix example behavior")
        calls = 0

        def changing_resolver(repo: Path, ref: str) -> str:
            nonlocal calls
            calls += 1
            value = self.base if ref == "base" else head
            if calls == 3:
                self.commit("game/other.py", "value = 3\n", "Concurrent update")
            if calls >= 4 and ref == "head":
                return run_git(repo, "rev-parse", "HEAD")
            return value

        with self.assertRaisesRegex(PreflightError, "refs changed"):
            preflight(self.repo, "base", "head", resolver=changing_resolver)

    def test_git_access_failure_fails_closed(self) -> None:
        with self.assertRaisesRegex(PreflightError, "Git check failed"):
            preflight(self.root / "missing-repo", self.base, self.base)


if __name__ == "__main__":
    unittest.main()
