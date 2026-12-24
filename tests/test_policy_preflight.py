from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.policy_preflight import (
    PreflightError,
    check_sync,
    check_remote_sync,
    git,
    preflight,
    remote_heads,
)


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
        run_git(self.repo, "revert", "--no-edit", leaked)
        head = run_git(self.repo, "rev-parse", "HEAD")
        self.assertNotEqual(leaked, head)
        self.assertEqual(run_git(self.repo, "diff", "--name-only", self.base, head), "")
        with self.assertRaisesRegex(PreflightError, "agent-guides"):
            preflight(self.repo, self.base, head)

    def test_functional_policy_subject_passes(self) -> None:
        head = self.commit(
            "game/example.py", "value = 2\n", "Fix parking policy for aircraft"
        )
        self.assertEqual(preflight(self.repo, self.base, head), [head])

    def test_explicit_policy_trailer_fails(self) -> None:
        head = self.commit(
            "game/example.py",
            "value = 2\n",
            "Adjust review behavior\n\nAgent-Policy: true",
        )
        with self.assertRaisesRegex(PreflightError, "Agent-Policy: true trailer"):
            preflight(self.repo, self.base, head)

    def test_policy_rename_and_revert_fail(self) -> None:
        base = self.commit("AGENTS.md", "policy\n", "Add instructions")
        run_git(self.repo, "mv", "AGENTS.md", "renamed.md")
        run_git(self.repo, "commit", "-qm", "Rename instructions")
        run_git(self.repo, "revert", "--no-edit", "HEAD")
        head = run_git(self.repo, "rev-parse", "HEAD")
        with self.assertRaisesRegex(PreflightError, "AGENTS.md"):
            preflight(self.repo, base, head)

    def setup_remote(self) -> None:
        head = self.commit("AGENTS.md", "shared\n", "Add instructions")
        run_git(self.repo, "branch", "policy/agents", head)
        run_git(self.repo, "branch", "alex-liberation", head)

        # Model only the remote transport; branch and blob objects are real Git data.
        # The Actions job separately exercises the live remote transport.
        def transport(repo: Path, *args: str) -> str:
            if args[0] == "ls-remote":
                lines = run_git(repo, "show-ref").splitlines()
                return "\n".join(
                    line.replace(" ", "\t", 1)
                    for line in lines
                    if line.split(" ", 1)[1] in args[3:]
                )
            if args[0] == "fetch":
                return ""
            return git(repo, *args)

        mock = patch("scripts.policy_preflight.git", side_effect=transport)
        mock.start()
        self.addCleanup(mock.stop)

    def test_remote_matching_blobs_pass(self) -> None:
        self.setup_remote()
        expected = run_git(self.repo, "rev-parse", "HEAD:AGENTS.md")
        self.assertEqual(check_remote_sync(self.repo, "policy-test"), expected)

    def test_remote_mismatches_on_either_branch_fail(self) -> None:
        self.setup_remote()
        shared = run_git(self.repo, "rev-parse", "HEAD")
        changed = self.commit("AGENTS.md", "different\n", "Change instructions")
        for branch in ("policy/agents", "alex-liberation"):
            with self.subTest(branch=branch):
                run_git(self.repo, "update-ref", f"refs/heads/{branch}", changed)
                with self.assertRaisesRegex(PreflightError, "blobs differ"):
                    check_remote_sync(self.repo, "policy-test")
                run_git(self.repo, "update-ref", f"refs/heads/{branch}", shared)

    def test_remote_access_failure_fails_closed(self) -> None:
        with self.assertRaisesRegex(PreflightError, "Git check failed"):
            check_remote_sync(self.repo, str(self.root / "missing.git"))

    def test_remote_missing_branch_fails_closed(self) -> None:
        self.setup_remote()
        run_git(self.repo, "update-ref", "-d", "refs/heads/alex-liberation")
        with self.assertRaisesRegex(PreflightError, "branches are missing"):
            check_remote_sync(self.repo, "policy-test")

    def test_remote_refs_moving_fail(self) -> None:
        self.setup_remote()
        changed = self.commit("AGENTS.md", "different\n", "Change instructions")
        calls = 0

        def moving(repo: Path, name: str) -> dict[str, str]:
            nonlocal calls
            calls += 1
            if calls == 2:
                run_git(repo, "update-ref", "refs/heads/policy/agents", changed)
            return remote_heads(repo, name)

        with self.assertRaisesRegex(PreflightError, "Remote policy refs changed"):
            check_remote_sync(self.repo, "policy-test", resolver=moving)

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
