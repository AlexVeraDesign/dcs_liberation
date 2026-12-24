#!/usr/bin/env python3
"""Check shared agent instructions and screen contribution commit ranges."""

from __future__ import annotations

import argparse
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
POLICY_REFS = ("refs/heads/policy/agents", "refs/heads/alex-liberation")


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


def remote_heads(repo: Path, remote: str) -> dict[str, str]:
    output = git(repo, "ls-remote", "--refs", remote, *POLICY_REFS)
    heads = {}
    for line in output.splitlines():
        sha, ref = line.split("\t", 1)
        heads[ref] = sha
    if set(heads) != set(POLICY_REFS):
        raise PreflightError("One or both policy branches are missing from the remote.")
    return heads


def check_remote_sync(
    repo: Path,
    remote: str,
    *,
    resolver: Callable[[Path, str], dict[str, str]] = remote_heads,
) -> str:
    """Compare committed blobs on both current remote branch heads."""
    before = resolver(repo, remote)
    git(repo, "fetch", "--no-tags", remote, *POLICY_REFS)
    blobs = []
    for ref in POLICY_REFS:
        obj = f"{before[ref]}:AGENTS.md"
        blob = git(repo, "rev-parse", "--verify", obj)
        if git(repo, "cat-file", "-t", blob) != "blob":
            raise PreflightError(f"AGENTS.md is not a blob on {ref}.")
        blobs.append(blob)
    if before != resolver(repo, remote):
        raise PreflightError("Remote policy refs changed during check; rerun.")
    if blobs[0] != blobs[1]:
        raise PreflightError(f"AGENTS.md blobs differ: {blobs[0]} != {blobs[1]}")
    return blobs[0]


def policy_paths_for_commit(repo: Path, commit: str) -> list[str]:
    output = git(
        repo,
        "diff-tree",
        "--root",
        "-m",
        "--no-commit-id",
        "--name-only",
        "--no-renames",
        "-z",
        "-r",
        commit,
    )
    return [path for path in output.split("\0") if path]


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
        trailers = git(
            repo,
            "show",
            "-s",
            "--format=%(trailers:key=Agent-Policy,valueonly)",
            commit,
        )
        paths = policy_paths_for_commit(repo, commit)
        matching = [path for path in paths if is_policy_path(path)]
        marked = any(value.strip().lower() == "true" for value in trailers.splitlines())
        if matching or marked:
            reason = ", ".join(matching) if matching else "Agent-Policy: true trailer"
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
    remote_sync = commands.add_parser(
        "check-remote-sync", help="compare current remote policy blobs"
    )
    remote_sync.add_argument("--repo", required=True, type=Path)
    remote_sync.add_argument("--remote", required=True)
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
        elif args.command == "check-remote-sync":
            blob = check_remote_sync(args.repo, args.remote)
            print(f"Remote AGENTS.md blobs match: {blob}")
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
