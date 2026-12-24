# Verification

1. Establish a baseline for relevant tests when feasible and record existing failures.
2. Reproduce the reported issue or define a direct test of the requested behavior.
3. Cover normal paths, boundary values, missing data, repeated calls, persistence, and cross-subsystem effects that apply to the change.
4. Run checks with the branch's existing environment and versions. Do not install dependencies or change global tools silently.
5. Review the full diff and run `git diff --check`.

Typical commands from the repository root:

```powershell
python -m pytest -q tests/path_to_relevant_test.py
python -m pytest -q
python -m black --check .
python -m mypy game
python -m mypy tests
```

For `client/` changes, use the branch's supported `npm` scripts for lint, tests, and build. Do not run irrelevant full suites merely to create activity; explain why a check is omitted. Never change tests or suppress diagnostics just to obtain a pass.

For save or mission behavior, use isolated copies and synthetic inputs where possible. Report whether validation was static, simulated, archive-level, or performed in live DCS. A simulation is not live-DCS confirmation.

For documentation-only changes, review links, paths, claims, and the complete diff; code suites are not applicable. For policy tooling, run its complete dedicated test suite, including negative cases and reverted policy changes.

After initial implementation, record each complete review, correction and retest cycle (maximum two). If there are no findings, proceed to closure; after two cycles perform read-only verification and report any remaining problems. Do not reset the count when changing chats, tools or models. Extra cycles require explicit owner approval.
