# Corpus

`candidates.csv` lists the 30 projects of the evaluation (in German, as collected).
The rule that picks one vulnerability per project is in `docs/protocol.md`.

An agent that models a case blind must not see this directory.

## Known before the freeze

While the pilot was being chosen (2026-12-22), throwaway models of two corpus cases were
checked. Their verdicts were therefore known before corpus and hypotheses were frozen,
and the paper must say so:

| Case | Vulnerable version | Fixed version |
|---|---|---|
| CVE-2022-21661 (WordPress, `WP_Tax_Query`, list of ids) | counterexample | proved |
| CVE-2025-57833 (Django, `FilteredRelation` alias) | counterexample | not proved: an unquoted identifier counts as code |

The models were simplified, had no adapter and no replay, and were not kept.
