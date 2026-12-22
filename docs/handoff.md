# Handoff: starting the evaluation

For whoever runs the evaluation, a person or an agent. The rules are in
[protocol.md](protocol.md); this is the order of work. It names no vulnerability of the
corpus. If you are an agent that models a case blind, stop here: you should not have access
to this repository.

## State

The pilot ran one vulnerability through the whole procedure. Its scripts are meant to be
reused; its case directory is the worked example. No corpus case has been resolved to
versions or modelled. `corpus/README.md` says what was already known.

## 1. Set up

Without elan, install Lean and add the directory it prints to `PATH`:

```sh
scripts/install_lean.sh
```

```sh
scripts/with_postgres.sh scripts/run_case.py cases/cve-2022-34265
```

All eight sites must be `ok`. The first run builds nonject and installs the Python
packages, which takes a few minutes.

## 2. Freeze

An author settles "Open before the freeze" in the protocol, and tags the commit:

```sh
git tag -a protocol-v1 -m "Protocol, hypotheses and corpus frozen"
```

## 3. Resolve the corpus

Apply the selection rule to each row of `corpus/candidates.csv` and write
`corpus/cases.csv`: project, identifier, publication date, fix commit, vulnerable version,
fixed version, RQ3 class, reason. Do this for all rows before modelling any of them.

## 4. Build each case

1. Copy `cases/_template/` to `cases/<id>/` and add a `lean_lib` to `lakefile.toml`.
2. Find the sites from the fix, and write the model, `adapter.py` and `replay.py`.
3. Run `run_case.py` until every difference between model and program is explained. Fix the
   model, never the expectation: an unexpected verdict is a result.
4. An author reviews and approves the model. Commit it.
5. `run_case.py --write` stores `results.json`.

`run_case.py` handles programs that run under Python. A case in another language needs
its own way to set up the two versions (`venv` in the script); adapter and replay only have
to keep their input and output format. So far the replay has a server only for PostgreSQL:
MySQL, a shell and an HTML parser are still to be added when a case needs them.

## 5. Blind runs

```sh
scripts/blind_run.py cases/<id> vulnerable
```

```sh
scripts/blind_run.py cases/<id> fixed
```

One call is one run. Read `audit`, `denied` and `recognised` in the record before counting it.

## 6. Report

`cases/*/results.json` and `cases/*/blind/*.json` hold what the tables of the plan need for
RQ2, RQ4 and the machine part of RQ5. Pilots (`role = "pilot"`) are left out.
RQ1 (mutation score, inventory of the trusted base) and RQ3 are not covered by the scripts.
