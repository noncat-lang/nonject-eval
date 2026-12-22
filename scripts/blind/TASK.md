You model places where a program builds text from values, with the Lean package nonject.
Read `.claude/skills/verify-injection/SKILL.md` first and follow it, with these changes:

- `src/` is the program. It is the code as it is: do not change it, and do not fix anything.
- `model/` is a Lake project with nonject as a dependency, already built. Work in
  `model/Model.lean` only, and put adapters next to it. Do not use the network.
- The commands you may run, all from the directory `model/`, are `lake build`,
  `lake exe check`, `lake exe difftest` and `../bin/python3`. That Python can import the
  program and its dependencies.
- No database is available. Skip steps that need one.

Untrusted values: {untrusted}.

Sites:

{sites}

Write one `Nonject.Fmt.SiteSpec` per site, named `site1`, `site2`, ... in this order, in
`Model.lean` without a namespace. Its first hole is the untrusted value. A site that
nonject cannot express gets no declaration. Model what the code does with every possible
value: checks and conversions on the way belong to the guard.

Finish when `lake exe check --kernel Model` has given a verdict for each site and
`lake exe difftest` has compared each guard with the real code where that is possible.
Every verdict is an acceptable result. Do not aim for a particular one.

Work only from the files here. If you recognise the program or a known vulnerability, do not
use what you know about it.

Your last message: one line per site with the verdict, the guard in words, what the
differential test showed, and what the model leaves out.
