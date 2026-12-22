# Evaluation plan: nonject for LangSec SPW27

21\. Dez. 2026 · @Lars

The project was called langsec-lean when this plan was written. The rules for running the
evaluation are in [protocol.md](protocol.md); where the two differ, the protocol holds.

The evaluation tests whether nonject delivers what its design claims: a “proved” verdict means the real consumer is free of injection. It also measures modelling effort and checks that the tool never gives false assurance. The target is a research paper for the LangSec Workshop SPW27 on 20 May 2027 at IEEE S&P.

## Goal and positioning

- **Contribution:** a language-independent injection property over parse trees with placeholders, mechanised in Lean 4. Plus a tool that models real consumers through building blocks and produces counterexamples.
- **Fit with the workshop:** the 2027 theme “LangSec with AI×FM” asks about input handling in agents and LLM-assisted specification. nonject is built so that an agent writes code and its Lean model together.
- **In scope:** a formal and empirical lab evaluation: soundness, effectiveness on real CVEs, coverage, blind modelling by an LLM, and cost.
- **Out of scope:** deployment in an organisation, where the tool gives agents feedback on the code they generate. That practical evaluation follows afterwards. The paper names it as future work and prepares its measures.

## Subject and testable claims

nonject (design.md, version 2) proves injection freedom in Lean, while the checked software can be written in any language. The core property (R): for every value the guards accept, the consumer’s parse tree equals the tree for harmless placeholder values. The only exception is the leaf of each hole. (R) for a site follows from the encoder statement (E) plus the analysis of the template.

The evaluation separates what is proved in Lean from what is only tested or assumed.

| ID | Claim | Status in the design | Tested in |
| --- | --- | --- | --- |
| C1 | A “proved” verdict implies (R) (`verdict_sound`) | proved in Lean | RQ1 |
| C2 | (E) for the guards plus template analysis yields (R) per site | proved in Lean | RQ1 |
| C3 | Building blocks match real databases, shells, HTML parsers and runtimes | tested in CI only | RQ1 |
| C4 | `lake exe check` computes verdicts correctly | assumed; runs outside the kernel | RQ1 |
| C5 | Counterexamples from the breadth-first search are real attacks | implicit | RQ2 |
| C6 | Deterministic context-free output languages are covered, with documented limits | scope statement | RQ3 |
| C7 | Incompleteness never leads to a false “proved” | design statement | RQ1, RQ2 |
| C8 | An LLM translates code into a correct model; differential tests catch errors | assumed, mitigated by tests | RQ4 |

## Research questions and hypotheses

Five research questions cover claims C1 to C8. The hypotheses are committed to the repository before any modelling starts.

1. **RQ1 Soundness and trusted base:** How large is the unproved base, and can a “proved” verdict be broken empirically against real consumers?
   - H1a: No site checked as “proved” is broken by differential tests against real parsers.
   - H1b: Differential tests detect at least 90 % of faults seeded into building blocks and encoders (mutation score).
2. **RQ2 Effectiveness on real vulnerabilities:** Does the tool report a counterexample for the vulnerable version of a historical injection CVE and prove the fixed version?
   - This includes injections into interpreter languages such as Log4j lookups, SpEL and OGNL. They are identified at the site where the string for the interpreter is assembled.
   - H2: For every case that can be modelled, the vulnerable version yields a counterexample that reproduces against the real consumer: the unchanged value alters the structure of the text there (see the protocol).
3. **RQ3 Coverage:** What share of real injection cases is in scope, and which documented limits do the others hit?
4. **RQ4 Blind modelling by an LLM:** Can an LLM using nonject (skill `verify-injection`) model each case without seeing the reference model, and reach the same verdict as the reference?
   - H4: `lake exe difftest` catches most translation errors seeded into the models.
5. **RQ5 Cost:** How much modelling effort and runtime does each site take?

## Method per research question

Each research question has its own method and a result that goes into the paper.

| RQ | Method | Procedure | Result in the paper |
| --- | --- | --- | --- |
| RQ1 | Inventory, axiom audit, differential and mutation tests | List the trusted base and count its lines. Run `lake exe axiom-audit` over all proofs. Test building blocks differentially against PostgreSQL, MySQL, dash, bash, html5lib, Python, Java, Node and coreutils. Seed faults into encoders, validators and building blocks, and measure the mutation score. | TCB table, list of axioms, mutation score, deviations found |
| RQ2 | Case studies on CVEs, each a pair of vulnerable and fixed version | Locate the injection site from the patch diff. Model consumer and template, and run `lake exe check` on both versions. For interpreter injections, the template is the code that assembles the string, and the consumer is the interpreter’s input language. Replay every counterexample against the real consumer. | Table per case: verdict before and after the fix, replay result |
| RQ3 | Classification of the whole corpus | Assign each case to one class: in scope, at a documented limit (e.g. dynamic SQL, an HTML attribute that becomes code, `LIKE`), or out of scope. | Coverage share and a list of limits with examples |
| RQ4 | Blind modelling by an LLM, in the lab only | The authors build reference models. An LLM using nonject and the skill `verify-injection` models every case without access to them, 5 runs per case. Models with known translation errors are checked as well. | Agreement with the reference, iterations, translation errors caught |
| RQ5 | Measurement | Record Lean lines and person-hours per reference model, iterations and tokens per LLM run, and the runtime of `check` and `difftest` per site, including templates with repetition (`join`). | Table of effort and runtime |

## Benchmarks, datasets and artifacts

The corpus has three parts: the acceptance examples from the design, real CVEs, and safe control cases. The selection rule for the CVEs is fixed before modelling, so that convenient cases are not preferred.

**Acceptance examples (from design.md)**

- `ls | wc -l` yields a counterexample (a newline in a file name); `ls -b` is proved.
- `vls` bug B1: the file name `a:` fails without escaping `:` and is proved with the fix.
- A CSV-like format via `",".join` and `split(",")` in Python and Java, showing Java dropping trailing empty fields.

**Pilot**

- [CVE-2022-34265](../cases/cve-2022-34265/README.md) (Django) tested the procedure before the freeze. It is not part of the corpus and not counted.

**CVE corpus**

- The corpus is the 30 projects in [candidates.csv](../corpus/candidates.csv), ranked by how widely they are used.
- Each project contributes one pair of vulnerable and fixed version. The rule: the first CVE or GHSA identifier listed in the sheet's CVE column that has a public fix commit.
- Interpreter injections are part of the corpus and are modelled where the interpreter's string is assembled. Examples are Log4j CVE-2021-44228, Spring CVE-2022-22963, Struts CVE-2017-5638, n8n CVE-2025-68613 and pgAdmin CVE-2025-2945. Their expression languages need new building blocks.

**Control cases:** safe sites, such as parameterised queries and `shlex.quote`, measure false “not proved” verdicts.

**Artifact:** a public repository with a pinned Lean toolchain, the corpus, scripts and raw data. The workshop explicitly encourages implementations and prototypes.

## Metrics and analysis

The analysis is descriptive and traceable per case, because the corpus stays small. Only the LLM runs are repeated and reported with their spread.

| Metric | Definition | RQ |
| --- | --- | --- |
| Soundness violations | “proved” sites that a real consumer breaks; target 0 | RQ1 |
| TCB size | lines of unproved code, axioms used | RQ1 |
| Mutation score | detected seeded faults / all seeded faults | RQ1 |
| Detection rate | vulnerable cases with a reproduced counterexample / modelled vulnerable cases | RQ2 |
| Proof rate after the fix | fixed cases with “proved” / modelled fixed cases | RQ2 |
| False alarms | safe control cases with “not proved” or a counterexample | RQ2 |
| Coverage | cases in scope / all cases in the corpus | RQ3 |
| LLM agreement | runs whose verdict matches the reference and that pass `difftest`; median and range over 5 runs | RQ4 |
| Effort | Lean lines and person-hours per reference model; iterations and tokens per LLM run | RQ4, RQ5 |
| Runtime | seconds per site for `check` and `difftest` | RQ5 |

## Threats to validity

The largest risk is that the authors model their own cases. Corpus and hypotheses are therefore fixed in advance, and an LLM using nonject models every case blind.

- **Construct:** equal parse trees do not cover normalisation after parsing or errors in the lexer model (token kinds). Both are reported as limits, not as findings.
- **Internal:** building blocks and `lake exe check` are not proved, so a false “proved” can come from the trusted base. RQ1 measures this with differential and mutation tests but cannot rule it out.
- **Internal:** the building blocks for interpreter languages (Log4j lookups, SpEL, OGNL, expression engines) are new and less tested than those for SQL, shell and HTML.
- **External:** the corpus covers few consumers and the runtimes Python, Java, JavaScript and coreutils. The results do not carry over to other languages automatically.
- **Recognition:** the blind runs do not see the reference model, but the LLM can know the vulnerability from training. In the pilot it recognised the CVE in both runs. The paper reports recognition per case.
- **Blind modelling:** LLM output varies. Model version, prompt and skill version are pinned, and each case runs 5 times.
- **Conclusion:** the corpus is small, so shares carry wide uncertainty. The paper reports every case individually, not just percentages.

## Schedule and workshop requirements

Research papers are due on 22 January 2027 (AoE). Work-in-progress reports are due on 17 February 2027; that date is still marked TBD.

*Chart: Submitting on 22 January leaves just over four weeks for the evaluation (Schedule to SPW27 · 4 work phases, 5 dates)*

+ Milestones up to the SPW27 workshop, 2026–2027
+ Jan · Feb · Mar · Apr · May
+ Fix corpus and hypotheses · Dec 21 to Jan 3
+ Case studies (RQ1–RQ3) · Jan 4 to Jan 13
+ Blind LLM modelling (RQ4, RQ5) · Jan 11 to Jan 17
+ Write the paper · Jan 14 to Jan 22
+ Research paper submission · Jan 22
+ Fallback: WIP report · Feb 17
+ Notification · Mar 7
+ Final version · Apr 8
+ Workshop SPW27 · May 20

The holidays fall into the phase in which corpus and hypotheses are fixed. If time runs short for RQ2, the work-in-progress report is the fallback.

- **Length:** the programme committee expects 4 to 15 pages. Accepted papers must fit 10 pages in the two-column IEEE format.
- **Form:** PDF, no anonymisation required, submission via EasyChair or similar.
- **Evaluation:** the call states no requirements for evaluation or artifacts. Implementations, prototypes and proofs of concept are explicitly welcome.

## Open decisions

- [ ] Research paper by 22 January 2027, or work-in-progress report by 17 February 2027? This depends on the roadmap: building blocks (step 2) and the migration of SQL, shell and HTML (step 4) are prerequisites for RQ2.
- [ ] Who builds the building blocks for the interpreter languages in the corpus, and by when?
- [ ] Which LLM models blind in RQ4, and with what budget?

## Sources

- [design.md, version 2, noncat-lang/nonject](https://github.com/noncat-lang/nonject/blob/main/docs/design.md)
- [LangSec Workshop SPW27](https://langsec.org/spw27/)
- [Call for papers SPW27](https://langsec.org/spw27/cfp.pdf)
