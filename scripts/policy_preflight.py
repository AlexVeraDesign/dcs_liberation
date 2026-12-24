#!/usr/bin/env python3
"""Check shared agent instructions and screen contribution commit ranges."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable


class PreflightError(RuntimeError):
    """Raised when policy checks cannot be completed safely."""


POLICY_PATHS = (
    "AGENTS.md",
    "policy/",
    "docs/agent-guides/",
    "scripts/policy_preflight.py",
    "tests/test_policy_preflight.py",
    ".github/workflows/agent-policy.yml",
)
POLICY_SUBJECT = re.compile(
    r"\b(policy|agent instructions|agents\.md)\b", re.IGNORECASE
)


def git(repo: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise PreflightError(f"Git check failed: {detail.strip()}") from exc
    return result.stdout.strip()


def check_sync(canonical: Path, copy: Path) -> None:
    """Require both policy files to exist and contain identical bytes."""
    try:
        canonical_bytes = canonical.read_bytes()
        copy_bytes = copy.read_bytes()
    except OSError as exc:
        raise PreflightError(f"Cannot read policy file: {exc}") from exc
    if canonical_bytes != copy_bytes:
        raise PreflightError(f"AGENTS.md differs: {canonical} != {copy}")


def resolve_ref(repo: Path, ref: str) -> str:
    return git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")


def policy_paths_for_commit(repo: Path, commit: str) -> list[str]:
    output = git(
        repo,
        "diff-tree",
        "--root",
        "-m",
        "--no-commit-id",
        "--name-only",
        "-r",
        commit,
    )
    return [line for line in output.splitlines() if line]


def is_policy_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return any(
        normalized == item or (item.endswith("/") and normalized.startswith(item))
        for item in POLICY_PATHS
    ) or normalized.endswith("/AGENTS.md")


def preflight(
    repo: Path,
    base_ref: str,
    head_ref: str,
    *,
    resolver: Callable[[Path, str], str] = resolve_ref,
) -> list[str]:
    """Reject policy files/commits in a range and detect moving input refs."""
    base_before = resolver(repo, base_ref)
    head_before = resolver(repo, head_ref)
    commit_list = git(repo, "rev-list", "--reverse", f"{base_before}..{head_before}")
    leaked: list[str] = []
    for commit in commit_list.splitlines():
        subject = git(repo, "show", "-s", "--format=%s", commit)
        paths = policy_paths_for_commit(repo, commit)
        matching = [path for path in paths if is_policy_path(path)]
        if matching or POLICY_SUBJECT.search(subject):
            reason = ", ".join(matching) if matching else f"commit subject: {subject}"
            leaked.append(f"{commit[:12]} ({reason})")
    base_after = resolver(repo, base_ref)
    head_after = resolver(repo, head_ref)
    if (base_before, head_before) != (base_after, head_after):
        raise PreflightError(
            "Input refs changed during preflight; rerun against stable commit SHAs."
        )
    if leaked:
        raise PreflightError(
            "Policy content found in contribution range:\n- " + "\n- ".join(leaked)
        )
    return commit_list.splitlines()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sync = commands.add_parser(
        "check-sync", help="compare canonical and copied AGENTS.md files"
    )
    sync.add_argument("--canonical", required=True, type=Path)
    sync.add_argument("--copy", required=True, type=Path)
    check = commands.add_parser(
        "preflight", help="screen all commits in a contribution range"
    )
    check.add_argument("--repo", required=True, type=Path)
    check.add_argument("--base-ref", required=True)
    check.add_argument("--head-ref", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "check-sync":
            check_sync(args.canonical, args.copy)
            print("AGENTS.md copies match byte for byte.")
        else:
            commits = preflight(args.repo, args.base_ref, args.head_ref)
            print(
                f"Preflight passed: {len(commits)} contribution commit(s), no policy content."
            )
    except PreflightError as exc:
        print(f"Preflight failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
