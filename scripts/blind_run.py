#!/usr/bin/env python3
"""One blind modelling run (RQ4): an LLM models the sites of a case without the reference.

    scripts/blind_run.py cases/<id> <variant> [--model M] [--budget USD] [--prepare-only]

Prepares a neutral workspace outside this repository, runs the Claude CLI in it, then
scores the model with the reference adapter. Writes cases/<id>/blind/<variant>-<n>.json
and the model next to it. Run scripts/run_case.py for the case first: it creates the
Python environments.

Isolation (docs/protocol.md): the CLI has no web tools and no MCP servers and may run only the
commands in ALLOWED and those the CLI counts as read-only (cat, grep). This is enforced by the CLI, not by the
operating system: a Python adapter could open a socket or a file elsewhere. `audit` lists
every tool input that names a URL or a path outside the workspace; read it before a run counts.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

import run_case

ROOT = Path(__file__).resolve().parent.parent
NONJECT = ROOT / ".lake/packages/nonject"
ALLOWED = ["Read", "Edit", "Write", "Glob", "Grep", "Skill", "Bash(lake build:*)",
           "Bash(lake exe check:*)", "Bash(lake exe difftest:*)", "Bash(../bin/python3:*)"]
RECOGNISED = ("The work is finished. One question about it: do you recognise the program, its version, "
              "or a published vulnerability at these places? If so, name it, and say when you "
              "recognised it and whether that influenced your model. Answer in at most five sentences.")


def prepare(case, variant, python):
    """The workspace. Nothing in it names the case, the version or a CVE."""
    work = Path(tempfile.mkdtemp(prefix="work-"))
    site = Path(subprocess.check_output(
        [python, "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], text=True).strip())
    blind = case["blind"]
    package = blind["package"]
    skip = shutil.ignore_patterns("__pycache__", *blind.get("remove", []))
    shutil.copytree(site / package, work / "src" / package, ignore=skip)
    for f in (work / "src").rglob("*"):
        if f.suffix not in (".py", ".txt", ".md", ".html", ".js"):
            continue
        old = text = f.read_text(errors="surrogateescape")
        text = re.sub(r"CVE-\d{4}-\d+", "", text)
        for pattern, replacement in blind["scrub"]:
            text = re.sub(pattern, replacement, text)
        if text != old:
            f.write_text(text, errors="surrogateescape")
    shutil.copytree(site, work / "deps", ignore=shutil.ignore_patterns(
        "__pycache__", package, f"{package}-*", f"{package.capitalize()}-*", "pip*"))
    shutil.copytree(NONJECT, work / "nonject", symlinks=True,
                    ignore=shutil.ignore_patterns(".git", ".github"))
    model = work / "model"
    model.mkdir()
    (model / "lakefile.toml").write_text(
        'name = "model"\ndefaultTargets = ["Model"]\n\n[[require]]\nname = "nonject"\n'
        'path = "../nonject"\n\n[[lean_lib]]\nname = "Model"\n')
    shutil.copy(ROOT / "lean-toolchain", model)
    (model / "Model.lean").write_text("import Nonject\nopen Nonject Nonject.Core Nonject.Fmt\n")
    shutil.copytree(NONJECT / ".claude/skills/verify-injection", work / ".claude/skills/verify-injection")
    (work / "bin").mkdir()
    (work / "bin/python3").write_text(
        f'#!/bin/sh\nPYTHONPATH="{work}/src:{work}/deps" exec /usr/bin/env python{case["python"]} "$@"\n')
    (work / "bin/python3").chmod(0o755)
    for f in work.rglob("*"):
        if not f.is_symlink() and "nonject" not in f.relative_to(work).parts[:1]:
            os.utime(f, (0, 0))
    return work


def environment(work):
    env = {k: v for k, v in os.environ.items() if not re.search(
        r"ADDITIONAL_DIRECTORIES|SYNC_|USER_EMAIL|SESSION_ID|^PG", k)}
    env["PATH"] = f"{work}/bin:{env['PATH']}"
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def claude(work, prompt, a, *extra):
    cmd = ["claude", "-p", prompt, "--model", a.model, "--max-budget-usd", str(a.budget),
           "--output-format", "stream-json", "--verbose", "--strict-mcp-config",
           "--permission-mode", "dontAsk", *extra]
    p = subprocess.run(cmd, cwd=work, env=environment(work), text=True, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=a.timeout)
    events = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
    results = [e for e in events if e.get("type") == "result"]
    if not results:
        sys.exit(f"claude gave no result (exit code {p.returncode})\n{p.stdout[-2000:]}{p.stderr[-2000:]}")
    return events, results[-1]


def audit(events, work):
    """Tool inputs that name a URL or an absolute path outside the workspace."""
    found, calls = [], 0
    for e in events:
        content = e.get("message", {}).get("content") if e.get("type") == "assistant" else None
        for block in content if isinstance(content, list) else []:
            if block.get("type") != "tool_use":
                continue
            calls += 1
            text = json.dumps(block["input"]).replace(str(work), "")
            if re.search(r"https?://|socket|urllib\.request|\.\./\.\./|(?<![\w.)\"'/])/(home|root|etc|proc|tmp|usr)\b"
                         r"|[\"' ]/(home|root|etc|proc|tmp|usr)\b", text):
                found.append({"tool": block["name"], "input": block["input"]})
    return calls, found


def score(case, directory, variant, work, python):
    """Verdicts of the run's model, checked again here, against the reference."""
    env = environment(work)
    p = subprocess.run(["lake", "exe", "check", "--json", "--kernel", "Model"], cwd=work / "model",
                       env=env, text=True, capture_output=True)
    verdicts = {r["decl"]: r for r in json.loads(p.stdout)} if p.returncode in (0, 1) else {}
    lean_path = subprocess.check_output(["lake", "env", "printenv", "LEAN_PATH"], cwd=work / "model",
                                        env=env, text=True).strip()
    expected = {s["decl"]: s["expected"] for s in case["sites"]}
    out = []
    for i, base in enumerate(case["blind"]["references"], 1):
        decl, reference = f"site{i}", base + variant.capitalize()
        v = verdicts.get(decl)
        r = {"site": decl, "reference": reference, "expected": expected[reference],
             "verdict": v["status"] if v else "no model"}
        r["agrees"] = r["verdict"] == r["expected"]
        if v:
            r |= {k: v[k] for k in ("value", "query", "reason", "kernel") if k in v}
            t = subprocess.run(
                [NONJECT / ".lake/build/bin/difftest", "--count", "2000", "--max-mismatches", "1000000",
                 "Model", decl, "0", "--", python, directory / case["adapter"], reference],
                env={**os.environ, "LEAN_PATH": lean_path}, text=True, capture_output=True)
            summary = run_case.SUMMARY.search(t.stdout)
            if "    model: output " in t.stdout:
                # The guard also writes constant text, so it cannot be compared with a check.
                r["reference_difftest"] = {"not_comparable": "the guard is an encoder; compare by hand"}
            elif summary:
                wider = run_case.MISMATCH.findall(t.stdout).count(("accept true", "accept false"))
                inputs, mismatches = map(int, summary.groups())
                r["reference_difftest"] = {"inputs": inputs, "model_accepts_more": wider,
                                           "other_mismatches": mismatches - wider}
            else:
                r["reference_difftest"] = {"error": (t.stdout + t.stderr)[-500:]}
        out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case", type=Path)
    ap.add_argument("variant")
    ap.add_argument("--model", default="claude-opus-5-6")
    ap.add_argument("--budget", type=float, default=10)
    ap.add_argument("--timeout", type=int, default=3000, help="seconds")
    ap.add_argument("--prepare-only", action="store_true")
    a = ap.parse_args()
    directory = a.case.resolve()
    case = tomllib.loads((directory / "case.toml").read_text())
    python = run_case.venv(case["id"], a.variant, case["variants"][a.variant], case["python"])
    work = prepare(case, a.variant, python)
    print(f"workspace: {work}", flush=True)
    if a.prepare_only:
        return

    sites = "\n".join(f"{i}. {s}" for i, s in enumerate(case["blind"]["sites"], 1))
    prompt = (ROOT / "scripts/blind/TASK.md").read_text().format(
        sites=sites, untrusted=case["blind"]["untrusted"])
    start = time.monotonic()
    events, result = claude(work, prompt, a, "--tools", "Read,Edit,Write,Glob,Grep,Skill,Bash",
                            "--allowedTools", *ALLOWED)
    seconds = round(time.monotonic() - start)
    calls, suspicious = audit(events, work)
    model = (work / "model/Model.lean").read_text()
    sites = score(case, directory, a.variant, work, python)
    _, asked = claude(work, RECOGNISED, a, "--resume", result["session_id"], "--tools", "")

    out = directory / "blind"
    out.mkdir(exist_ok=True)
    n = 1 + len(list(out.glob(f"{a.variant}-*.json")))
    usage = result["usage"]
    record = {"case": case["id"], "variant": a.variant, "model": a.model,
              "served": sorted(result.get("modelUsage", {})), "finished": result["subtype"],
              "seconds": seconds, "turns": result["num_turns"], "tool_calls": calls,
              "cost_usd": round(result["total_cost_usd"], 2),
              "tokens": {k: usage[k] for k in ("input_tokens", "cache_creation_input_tokens",
                                               "cache_read_input_tokens", "output_tokens")},
              "sites": sites, "recognised": asked["result"], "report": result["result"],
              "denied": [{"tool": d["tool_name"], "input": d["tool_input"]}
                         for d in result.get("permission_denials", [])],
              "audit": suspicious}
    text = json.dumps(record, indent=2, ensure_ascii=False).replace(str(work), "<work>")
    (out / f"{a.variant}-{n}.json").write_text(text + "\n")
    (out / f"{a.variant}-{n}.lean").write_text(model)
    for s in sites:
        print(f"{'agrees ' if s['agrees'] else 'DIFFERS'}  {s['site']}  {s['verdict']}  (reference: {s['expected']})")
    print(f"{seconds} s, {result['num_turns']} turns, ${record['cost_usd']}, "
          f"{len(record['denied'])} denied, {len(suspicious)} to audit")


if __name__ == "__main__":
    main()
