# <id>: <project>, <one line on the vulnerability>

Copy this directory to `cases/<id>/`, rename `Model.lean` to the module name in `case.toml`,
and add a `lean_lib` for it to `lakefile.toml`. `cases/cve-2022-34265/` is a complete example.

- **Published:** <date>
- **Fix:** <commit>, <vulnerable version> to <fixed version>
- **RQ3 class:** <in scope, or the documented limit>

## Sites

<Where the text is built, who reads it, and what the fix checks.>

## Result

<Table: site, vulnerable, fixed, replay.>

## Limits of the model

<What it leaves out. Superset guards and why. Links to nonject issues.>
