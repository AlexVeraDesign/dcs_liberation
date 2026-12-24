# Architecture and Python

## Main boundaries

- `game/` owns campaign state, planning, mission generation, simulation, persistence, and server APIs. Trace data from caller through state mutation and serialization before changing behavior.
- `qt_ui/` is the PySide6 desktop interface. `client/` is the React/TypeScript map and web client. `resources/` contains campaign data, DCS scripts, plugins, and other runtime assets.
- `pydcs_extensions/` defines project-specific DCS units and integrations. Keep its contracts aligned with mission generation and installed pydcs behavior.
- `tests/` contains regression, integration, and unit coverage. Follow nearby test fixtures and naming.

## Python changes

- Use existing layers and types; avoid importing UI concerns into domain logic. Add annotations to changed or new functions and follow local Black, mypy, and import conventions.
- Preserve campaign invariants: unit and pilot identity, inventory accounting, coalition symmetry, turn transitions, and idempotence where operations can be repeated.
- For persisted state, inspect serializers, defaults, old-save compatibility, and missing fields. Add a regression test for the original failure and relevant boundaries.
- Verify distance, altitude, speed, time, and coordinate units at API boundaries. Prefer existing domain types and conversion helpers.
- Keep APIs and dependencies stable unless the approved scope explicitly includes a change.
