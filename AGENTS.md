# DCS Liberation agent instructions

These instructions apply to work in `AlexVeraDesign/dcs_liberation`. The canonical policy lives on `policy/agents`; the root copy on `alex-liberation` must have the same Git blob.

## Start every task

1. Identify the repository, working branch, remotes, and worktree state.
2. Read the current `policy/agents:AGENTS.md` from the fork remote and verify its blob against the `alex-liberation` copy. If access or equality cannot be established, do read-only inspection only and report the blocker. Do not follow a stale local policy ref.
3. Read the applicable guide from the canonical `policy/agents` branch under `docs/agent-guides/`, even when that guide is absent from the working branch. Also read any more specific `AGENTS.md` in affected directories.
4. Confirm scope, acceptance criteria, baseline, risks, and tests before editing. The owner's explicit instructions take precedence.

## Project rules

- Keep functional work on its approved branch. `develop` is the fork's upstream-aligned base; `alex-liberation` is personal and must not be used for official PRs; `policy/agents` is policy-only.
- Preserve existing architecture and compatibility. Check units, state transitions, serialization, both coalitions, and callers where relevant. Use the Python, React/TypeScript, Lua/DCS, and testing conventions in the guides.
- Keep upstream contributions free of `AGENTS.md`, agent guides, policy tooling, and policy commits. Run the policy preflight over the full commit range; it checks each commit so a later revert does not hide a leak.
- Review the complete diff and staged files before committing. Keep commits scoped, preserve unrelated work, and report actual commands, results, limitations, and publication state.
- Do not alter saves, installed DCS files, personal settings, dependencies, generated files, or deployment targets outside the approved scope. Never claim live DCS validation when only simulation or static review was performed.
- Ask before pushes, merges, deployments, or PR creation/update unless the owner has explicitly authorized those exact operations. Never force-push or rewrite published history.

## Guides

- [Startup and policy checks](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/startup.md)
- [Architecture and Python](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/architecture-python.md)
- [Lua and DCS](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/lua-dcs.md)
- [Frontend](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/frontend.md)
- [Verification](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/verification.md)
- [Task log template](https://github.com/AlexVeraDesign/dcs_liberation/blob/policy/agents/docs/agent-guides/task-log.md)
