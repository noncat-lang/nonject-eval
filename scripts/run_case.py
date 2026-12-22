#!/usr/bin/env python3
"""Runs one case: verdicts, differential tests, template tests and replay.

    scripts/with_postgres.sh scripts/run_case.py cases/<id> [--write]

Compares every result with cases/<id>/case.toml; exit code 0 only if all are as expected.
--write stores the results in cases/<id>/results.json.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import tomllib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MISMATCH = re.compile(r"^    model: (.*)\n    real:  (.*)$", re.M)
SUMMARY = re.compile(r"(\d+) inputs, (\d+) mismatches")


def run(cmd, **kw):
    start = time.monotonic()
    p = subprocess.run([str(c) for c in cmd], cwd=ROOT, text=True, capture_output=True, **kw)
    return p, round(time.monotonic() - start, 2)


def fail(what, p):
    sys.exit(f"{what} failed (exit code {p.returncode})\n{p.stdout}{p.stderr}")


def venv(case, name, variant, version):
    """The Python environment of a variant, created on the first run."""
    directory = ROOT / ".work" / "venv" / f"{case}-{name}"
    python = directory / "bin" / "python"
    wanted = "\n".join([version, *variant["requirements"]])
    stamp = directory / "requirements"
    if not (stamp.exists() and stamp.read_text() == wanted):
        for cmd in ([f"python{version}", "-m", "venv", "--clear", directory],
                    [python, "-m", "pip", "install", "--quiet", *variant["requirements"]]):
            p, _ = run(cmd)
            if p.returncode:
                fail(" ".join(map(str, cmd)), p)
        stamp.write_text(wanted)
    return python


def difftest(module, decl, mode, command, count):
    """exact: no mismatch. superset: only values the model accepts and the code rejects."""
    p, seconds = run([ROOT / ".lake/packages/nonject/.lake/build/bin/difftest", "--count", count,
                      "--max-mismatches", 10**6, module, f"{module}.{decl}", 0, "--", *command],
                     env=LEAN_ENV, timeout=300)
    summary = SUMMARY.search(p.stdout)
    if p.returncode not in (0, 1) or not summary:
        fail(f"difftest {decl}", p)
    inputs, mismatches = map(int, summary.groups())
    pairs = MISMATCH.findall(p.stdout)
    if len(pairs) != mismatches:
        sys.exit(f"difftest {decl}: {mismatches} mismatches reported, {len(pairs)} read")
    wider = pairs.count(("accept true", "accept false"))
    ok = mismatches == (wider if mode == "superset" else 0)
    return {"mode": mode, "ok": ok, "inputs": inputs, "model_accepts_more": wider,
            "other_mismatches": mismatches - wider, "seconds": seconds}


def main():
    global LEAN_ENV
    ap = argparse.ArgumentParser()
    ap.add_argument("case", type=Path)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--count", type=int, default=2000, help="random inputs per difftest")
    a = ap.parse_args()
    directory = a.case.resolve()
    case = tomllib.loads((directory / "case.toml").read_text())
    module, sites = case["module"], case["sites"]

    for target in (module, "nonject/check", "nonject/difftest"):
        p, _ = run(["lake", "build", target])
        if p.returncode:
            fail(f"lake build {target}", p)
    p, _ = run(["lake", "env", "printenv", "LEAN_PATH"])
    LEAN_ENV = {**os.environ, "LEAN_PATH": p.stdout.strip()}

    p, check_seconds = run(["lake", "exe", "check", "--json", "--kernel", module])
    if p.returncode not in (0, 1):
        fail("check", p)
    check = json.loads(p.stdout)
    for r in check:
        r["decl"] = r["decl"].removeprefix(module + ".")
    verdicts = {r["decl"]: r for r in check}
    if set(verdicts) != {s["decl"] for s in sites}:
        sys.exit(f"case.toml and {module} list different sites: {sorted(verdicts)}")

    python = {n: venv(case["id"], n, v, case["python"]) for n, v in case["variants"].items()}

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        tests = {s["decl"]: pool.submit(
            difftest, module, s["decl"], s["difftest"],
            [python[s["variant"]], directory / case["adapter"], s["decl"]], a.count)
            for s in sites if "difftest" in s}
        tests = {d: t.result() for d, t in tests.items()}

    # One process per variant and target system: a process has one Django setup.
    groups = defaultdict(list)
    for s in sites:
        groups[s["variant"], verdicts[s["decl"]]["dialect"]].append(s["decl"])
    replays = {}
    for (variant, _), decls in groups.items():
        p, _ = run([python[variant], directory / case["replay"], variant, *decls], input=json.dumps(check))
        if p.returncode:
            fail(f"replay {variant}", p)
        replays |= {r.pop("decl"): r for r in map(json.loads, p.stdout.splitlines())}

    good_replay = {"vulnerable": {"reproduced", "not run"}, "fixed": {"rejected"}}
    results, failed = [], 0
    for s in sites:
        d = s["decl"]
        v, r, t = verdicts[d], replays[d], tests.get(d)
        problems = []
        if v["status"] != s["expected"]:
            problems.append(f"verdict {v['status']}, expected {s['expected']}")
        if v["status"] == "proved" and v.get("kernel") != "checked":
            problems.append("not confirmed by the kernel")
        if r["template"] != "same":
            problems.append("the model's text is not the program's text")
        if r["replay"] not in good_replay[s["variant"]]:
            problems.append(f"replay: {r['replay']}")
        if t and not t["ok"]:
            problems.append(f"difftest: {t['other_mismatches']} mismatches")
        failed += bool(problems)
        results.append({"decl": d, "variant": s["variant"], "verdict": v["status"],
                        **{k: v[k] for k in ("value", "kernelMs") if k in v},
                        "template": r["template"], "replay": r, "difftest": t,
                        "problems": problems})
        del r["template"]
        print(f"{'FAIL' if problems else 'ok  '}  {d:24} {v['status']:15} replay: {r['replay']:12} "
              f"difftest: {t['mode'] + ' ' + str(t['inputs']) if t else '-'}")
        for x in problems:
            print(f"      {x}")

    if a.write:
        server = run([python["vulnerable"], "-c",
                      "import psycopg2; print(psycopg2.connect('').server_version)"])[0].stdout.strip()
        lines = [l for l in (directory / f"{module}.lean").read_text().splitlines() if l.strip()]
        out = {"case": case["id"], "role": case["role"],
               "nonject": json.loads((ROOT / "lake-manifest.json").read_text())["packages"][0]["rev"],
               "postgres_server_version": server, "lean_lines_nonblank": len(lines),
               "check_seconds": check_seconds, "sites": results}
        (directory / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
