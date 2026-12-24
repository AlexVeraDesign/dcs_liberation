# Frontend

- Follow the React, TypeScript, hooks, state, component, and ESLint patterns already used in `client/`.
- Check API types and generated contracts before changing data flow. Regenerate API clients only through the project's documented script when the contract changes, then review generated diffs.
- Keep UI state and server state responsibilities clear. Handle loading, empty, error, and stale-data states where applicable.
- For frontend or shared API changes, run the applicable lint, test, and production build commands from `client/`. Check Qt integration if shared models or API behavior affect `qt_ui/`.
- Do not add or update packages, lockfiles, generated assets, or API surface beyond the approved scope.
