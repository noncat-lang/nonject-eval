# nonject-eval

Evaluation of [nonject](https://github.com/noncat-lang/nonject) on real injection
vulnerabilities, for the LangSec Workshop SPW27.

| Path | Content |
|---|---|
| `docs/evaluation-plan.md` | the plan: claims, research questions, metrics, schedule |
| `docs/protocol.md` | the rules for running it (draft, to be frozen) |
| `docs/handoff.md` | how to start the evaluation, step by step |
| `corpus/` | the 30 candidate projects. **Not for blind modelling agents.** |
| `cases/<id>/` | one case: model, adapter, replay, results |
| `scripts/` | the tools that run a case |

So far there is one case, the pilot [`cve-2022-34265`](cases/cve-2022-34265/README.md).
It tested the procedure and is not part of the corpus.

## Run a case

Needs Lean (elan or `scripts/install_lean.sh`), the Python version named in the case's
`case.toml`, and PostgreSQL, installed or reachable through `PGHOST`.

```sh
scripts/with_postgres.sh scripts/run_case.py cases/cve-2022-34265
```

The exit code is 0 only if every verdict, differential test, template test and replay
is as `case.toml` expects.
