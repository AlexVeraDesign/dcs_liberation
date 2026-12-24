# DCS Liberation agent instructions

These instructions apply to work in `AlexVeraDesign/dcs_liberation`. The canonical policy lives on `policy/agents`; the root copy on `alex-liberation` must have the same Git blob.

## Start every task

1. Identify the repository, working branch, remotes, and worktree state.
2. Read the current `policy/agents:AGENTS.md` from the fork remote and verify its blob against the `alex-liberation` copy. If access or equality cannot be established, do read-only inspection only and report the blocker. Do not follow a stale local policy ref.
3. Read the applicable guide from the canonical `policy/agents` branch under `docs/agent-guides/`, even when that guide is absent from the working branch. Also read any more specific `AGENTS.md` in affected directories.
4. Confirm scope, acceptance criteria, baseline, risks, and tests before editing. For non-trivial work, present the plan and obtain the owner's approval before editing; do not ask again for an already approved plan. The owner's explicit instructions take precedence.

## Project rules

- Keep functional work on its approved branch. `develop` is the fork's upstream-aligned base; `alex-liberation` is personal and must not be used for official PRs; `policy/agents` is policy-only.
- Preserve existing architecture and compatibility. Check units, state transitions, serialization, both coalitions, and callers where relevant. Use the Python, React/TypeScript, Lua/DCS, and testing conventions in the guides.
- Keep upstream contributions free of `AGENTS.md`, agent guides, policy tooling, and policy commits. Before creating or updating any official PR (including a draft or a push to its existing head), run the canonical policy preflight on the exact intended upstream base and head SHAs; block publication if it fails or cannot run, and repeat if either SHA changes. See the startup guide. A fork workflow does not enforce this on upstream.
- Review the complete diff and staged files before committing. Keep commits scoped, preserve unrelated work, and report actual commands, results, limitations, and publication state.
- After implementation, allow at most two complete review, correction, and retest cycles. After the second, verify without editing; report remaining issues and wait for approval of extra cycles. Record the count across sessions.
- Do not alter saves, installed DCS files, personal settings, dependencies, generated files, or deployment targets outside the approved scope. Never claim live DCS validation when only simulation or static review was performed.
- Ask before pushes (including API writes), merges, rebases, cross-branch integrations, deployments, or PR creation/update unless the owner has explicitly authorized those exact operations. Never force-push or rewrite published history.
- Never run destructive commands such as `git reset --hard` or `git clean -fd`, delete branches, tags, directories, backups or data, or change remote protections, releases or DCS security settings without specific authorization. Preserve recoverable copies; never expose credentials or private data.
- Communicate with the owner in Spanish. Use English for code, identifiers, comments, docstrings, commits and upstream PRs, following repository conventions. Honor explicit read-only or stop requests.

## Guides

- [Startup and policy checks](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/startup.md)
- [Architecture and Python](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/architecture-python.md)
- [Lua and DCS](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/lua-dcs.md)
- [Frontend](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/frontend.md)
- [Verification](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/verification.md)
- [Task log template](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/task-log.md)
