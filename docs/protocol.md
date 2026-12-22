# Evaluation protocol

**Status: draft.** The authors freeze it with the git tag `protocol-v1` before the first
corpus case is modelled. After that, a change needs a new tag and a line under "Changes".

It makes the [evaluation plan](evaluation-plan.md) precise where the pilot showed that
the plan leaves room.

## Frozen with the tag

- this file, with the hypotheses H1a, H1b, H2 and H4 of the plan
- `corpus/candidates.csv` and the selection rule
- the nonject revision in `lakefile.toml`
- `scripts/`, including the prompt `scripts/blind/TASK.md`
- the model, budget and number of blind runs (open, see below)

## Selection rule

One vulnerability per project: the first identifier in the project's row that has a public
fix commit. A GHSA identifier counts like a CVE, because one project has only that.
The vulnerable version is the last release before the fix, the fixed version the first
release with it. A project without a usable identifier stays in the corpus as "no case".

Every project gets one of the classes of RQ3 before it is modelled: in scope, at a
documented limit, or out of scope. Only cases in scope are modelled.

## Sites

A case has one site per place in the source where the fix changes what can reach the
text. Each site is modelled for both versions, with the same constant text. A place that
builds the text differently for another target system is a site of its own.

## Superset guards

nonject cannot express every check exactly (for example `\w` over Unicode). Then the model
may accept **more** values than the code, never fewer. "Proved" for the larger set covers
the code. The case marks the guard as `difftest = "superset"`, and `run_case.py` fails on
every tested value that the code accepts and the model does not.

"No mismatch" in `difftest` does not show that a guard is exact: a model can be exact just where
the test draws its inputs. A guard is called exact only for a reason other than the test.

A counterexample from a superset guard counts only if the code accepts its value.

## Verdicts

| Reported as | Condition |
|---|---|
| proved | nonject says proved, confirmed by its kernel check |
| counterexample, reproduced | the unchanged value reaches the target system through the program's API, and its outcome differs from the control |
| counterexample, not reproduced | the outcome is that of the control |
| counterexample, broken text only | the *fixed* version accepts the value, and the target system rejects the text. Reported separately, not as a failed fix |
| counterexample, not replayed | no target system was available |
| not proved | with nonject's reason |
| no model | the site cannot be expressed |

The **control** is the same query with the value written as one correct token, for example
as a string literal with doubled quotes. A reproduced counterexample shows that the value
changed the structure of the query; a syntax error is enough. It does not show that the
site can be exploited, and the paper must not say so.

H2 counts "reproduced" over all modelled vulnerable cases. A case counts if all its
replayed sites are reproduced. Sites without a replay are listed.

## Tests every case must pass

1. **Verdict** with `lake exe check --kernel`.
2. **Differential test** of every guard that is not `raw`, through the program's own code
   path.
3. **Template test**: the text the program builds is the text of the model.
4. **Replay** of every counterexample, and one harmless value through the fixed version.

## Reference models

An agent drafts the reference model, an author reviews and approves it. It is committed
before the case's first blind run and not changed afterwards. The paper names this
division of labour: an LLM drafted the references, so reference and blind run can share
an error. The differential and template tests are the independent check.

## Blind runs

- One run sees one version and is not told which, or that there are two.
- It gets a directory outside this repository, with a neutral name: the source with its
  version number and CVE identifiers removed, nonject with its skill, and the file and
  function of each site. RQ4 measures modelling, not finding.
- It has no web tools and no MCP servers. The CLI lets it run only `lake build`, `lake exe
  check`, `lake exe difftest`, the workspace's Python and read-only commands such as `cat`.
- After the model is finished, it is asked whether it recognised the program or the
  vulnerability. The answer is reported per case. Knowledge from training cannot be ruled
  out; the publication date of each vulnerability is reported next to it.
- `audit` and `denied` in the run's record are read before the run counts. A run that
  reached outside its workspace is discarded, reported, and repeated.

**What "blind" means.** The runs are blind to the reference model, not to the vulnerability.
Both pilot runs recognised the CVE from the code. The paper says so, reports for every case
whether the run recognised it, and shows the results next to the publication dates. No cases
are added to work around it.

Agreement (RQ4): the run's verdict is the reference's for every site, and its guard passes
the reference's differential test (no value that the code accepts and the model does not).
A guard that is an encoder where the reference has a check is compared by hand.

**Known gap.** The limits are enforced by the CLI, not by the operating system: code run by
the workspace's Python could open a socket or another file. For the evaluation, run it in a
container that has no copy of this repository and reaches only the Claude API.

## Problems in nonject

nonject stays at the pinned revision. Every problem or gap becomes an issue in
[noncat-lang/nonject](https://github.com/noncat-lang/nonject/issues), and the case's README
links it. If a fix is needed to go on, the revision changes for *all* cases, with a new tag.

## Open before the freeze

- [ ] Model and budget of the blind runs. The two pilot runs cost $0.90 and $1.25 at list
      price ([measurements](../cases/cve-2022-34265/README.md#blind-runs)). At that rate
      300 runs (30 cases, 2 versions, 5 repetitions) are about $320. The pilot is a simple case, so
      this is a lower estimate.
- [ ] Container for the blind runs (see "Known gap").
- [ ] Person-hours for RQ5: who records them, and how.

## Changes

None yet.
