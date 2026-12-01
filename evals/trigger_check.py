#!/usr/bin/env python3
"""Check whether an INSTALLED skill triggers on a set of prompts.

Why this exists: skill-creator's run_loop.py tests a temporary copy of the skill,
but a dotfiles sync that re-links the installed skill at every `claude -p` start
makes the installed copy win, so the loop reports 0% recall. This script instead
counts calls to the installed skill by name.

Usage:
  trigger_check.py <skill-name> <eval-set.json> [--cwd DIR] [--runs 2] [--workers 6] [--model claude-opus-5-5]

eval-set.json: [{"query": "...", "should_trigger": true}, ...]
--cwd: run from a neutral folder (default: a temp dir) so repo context doesn't skew results.
A query counts as triggered when >= half its runs call the Skill tool with <skill-name>.
"""
import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import tempfile


def triggered(skill: str, query: str, cwd: str, model: str) -> bool:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    cmd = ["claude", "-p", query, "--output-format", "stream-json", "--verbose",
           "--model", model, "--max-turns", "1"]
    try:
        out = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=120).stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    for line in out.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") != "assistant":
            continue
        for c in event["message"]["content"]:
            if c.get("type") == "tool_use" and c["name"] == "Skill" and c["input"].get("skill") == skill:
                return True
    return False


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("skill")
    p.add_argument("eval_set")
    p.add_argument("--cwd", default=None)
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--model", default="claude-opus-5-5")
    a = p.parse_args()

    evals = json.load(open(a.eval_set))
    cwd = a.cwd or tempfile.mkdtemp(prefix="trigger-check-")
    jobs = [ev for ev in evals for _ in range(a.runs)]
    with cf.ThreadPoolExecutor(a.workers) as ex:
        hits = list(ex.map(lambda ev: triggered(a.skill, ev["query"], cwd, a.model), jobs))

    agg: dict[str, list] = {}
    for ev, hit in zip(jobs, hits):
        row = agg.setdefault(ev["query"], [ev["should_trigger"], 0, 0])
        row[1] += hit
        row[2] += 1

    correct = 0
    for query, (should, n, total) in agg.items():
        ok = (n / total >= 0.5) == should
        correct += ok
        print(f"{'PASS' if ok else 'FAIL'} {n}/{total} {'should' if should else 'shouldnt'} | {query[:80]}")
    print(f"{correct}/{len(agg)} correct")


if __name__ == "__main__":
    main()
