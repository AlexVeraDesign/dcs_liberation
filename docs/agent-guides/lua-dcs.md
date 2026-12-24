# Lua and DCS

- Check the supported DCS and Lua versions, the pydcs task/interface contract, and the Python consumer of any telemetry before editing a script.
- Preserve mission event ordering and handle absent groups, units, objects, and late mission events. Avoid duplicate events or accounting when callbacks repeat.
- Keep identifiers and serialized field names compatible with existing Python parsers and older mission data.
- Test the real script with representative simulated DCS APIs where feasible. State clearly which runtime behavior was simulated; a mock does not prove a live DCS mission works.
- Do not edit installed DCS files, `MissionScripting.lua`, security settings, or user missions without explicit authorization. Validate mission archives and saves only on isolated copies.
