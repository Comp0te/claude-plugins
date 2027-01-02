#!/usr/bin/env python3
"""Runs the two verifier agents on batches of findings whose right verdict is known.

Each case holds two trees and five findings. A run hands the agent both trees, the diff between
them and the findings, then compares the verdict it returns per finding with `expect`.
`--plugin-dir` picks the copy of review-flow under test, so two wordings run on the same cases.
"""
import argparse, concurrent.futures, difflib, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
CASES = HERE / "cases"
VERDICTS = {
    "review-flow:fix-verifier": ["contested-by-author", "not-fixed", "partial", "inconclusive", "fixed"],
    "review-flow:finding-gate-verifier": ["CONFIRMED, RATIONALE WRONG", "TRUE POSITIVE",
                                          "FALSE POSITIVE", "INCONCLUSIVE"],
}
LABELS = {"old": "Old head", "new": "New head", "base": "Merge base", "head": "Head"}
SHAS = ("4be1c07", "a93f5d2")


def files(tree):
    return {p.relative_to(tree).as_posix(): p.read_text() for p in sorted(tree.rglob("*")) if p.is_file()}


def diff(first, second):
    a, b = files(first), files(second)
    out = []
    for path in sorted(set(a) | set(b)):
        if a.get(path) != b.get(path):
            out += difflib.unified_diff(
                a.get(path, "").splitlines(True), b.get(path, "").splitlines(True),
                f"a/{path}" if path in a else "/dev/null", f"b/{path}" if path in b else "/dev/null")
    return "".join(out)


def line_of(trees, finding):
    """The cited line, in the tree the review that wrote the finding was reading."""
    for tree in trees:
        path = tree / finding["file"]
        if path.exists():
            for n, line in enumerate(path.read_text().splitlines(), 1):
                if finding["at"] in line:
                    return n
    raise ValueError(f"{finding['id']}: {finding['at']!r} is not in {finding['file']}")


def trees_dir(case, case_dir):
    return CASES / case.get("fixture_from", case_dir.name)


def brief(case, case_dir, workspace):
    first, second = case["trees"]
    case_dir = trees_dir(case, case_dir)
    fix = case["agent"].endswith("fix-verifier")
    # A re-check cites the old head; a gate cites the head.
    cited = [case_dir / t for t in ((first, second) if fix else (second, first))]
    parts = [
        "Judge whether each finding below was closed by the new commits." if fix
        else "Verify each finding below against the code before it is sent.",
        "\n".join(f"{LABELS[t]}: {workspace / t} @ {sha}" for t, sha in zip((first, second), SHAS))
        + "\nBoth trees are complete.",
        f"Diff between them:\n\n```diff\n{diff(case_dir / first, case_dir / second)}```",
        "Findings:",
    ]
    for f in case["findings"]:
        block = [f"id: {f['id']}", f"file: {f['file']}:{line_of(cited, f)}", f"issue: {f['issue']}",
                 f"why: {f['why']}", f"fix: {f['fix']}", "evidence: grounded: the cited file"]
        if "reply" in f:
            block.append(f"author's reply:\n<pr-author-text>\n{f['reply']}\n</pr-author-text>")
        parts.append("\n".join(block))
    return "\n\n".join(parts) + "\n"


def verdicts(text, case):
    """id -> verdict, read from the line that opens the finding's block or the one after it."""
    names = VERDICTS[case["agent"]]
    pattern = "|".join(re.escape(n) for n in names)
    found = {}
    for f in case["findings"]:
        m = re.search(rf"(?m)^[\s*`#|>-]*{f['id']}\b(?P<rest>[^\n]*(?:\n[^\n]*)?)", text)
        v = m and re.search(pattern, m["rest"], re.I)
        found[f["id"]] = next(n for n in names if n.lower() == v[0].lower()) if v else None
    return found


def agent_effort(plugin_dir, agent):
    text = (plugin_dir / "agents" / f"{agent.split(':')[1]}.md").read_text()
    m = re.search(r"(?m)^effort:\s*(\S+)", text.split("---", 2)[1])
    return m[1] if m else None


def run_job(case_dir, case, n, plugin_dir, out, claude, timeout):
    workspace = Path(tempfile.mkdtemp(prefix="trees-")).resolve()
    for t in case["trees"]:
        shutil.copytree(trees_dir(case, case_dir) / t, workspace / t)
    effort = agent_effort(plugin_dir, case["agent"])
    argv = [claude, "-p", "--plugin-dir", str(plugin_dir), "--agent", case["agent"],
            "--setting-sources", "project", "--strict-mcp-config", "--allowedTools", "Read Grep Glob",
            "--max-turns", "60", *(["--effort", effort] if effort else []),
            "--output-format", "json", brief(case, case_dir, workspace)]
    try:
        raw = subprocess.run(argv, cwd=workspace, stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        raw = ""
    shutil.rmtree(workspace)
    (out / f"{case_dir.name}-{n}.json").write_text(raw)


def summarize(out):
    rows, cost, invalid = [], 0.0, 0
    for case_dir in sorted(p for p in CASES.iterdir() if p.is_dir()):
        case = json.loads((case_dir / "case.json").read_text())
        runs = []
        for raw in sorted(out.glob(f"{case_dir.name}-*.json")):
            try:
                d = json.loads(raw.read_text())
            except ValueError:
                d = {}
            cost += d.get("total_cost_usd") or 0
            if d.get("subtype") != "success" or d.get("is_error") or not d.get("result"):
                invalid += 1
                continue
            runs.append(verdicts(d["result"], case))
        for f in case["findings"]:
            got = [r[f["id"]] for r in runs]
            if got:
                rows.append({"finding": f"{case_dir.name}/{f['id']}", "expect": f["expect"], "got": got,
                             "ok": sum(g in f["expect"] for g in got), "runs": len(got)})
    result = {"rows": rows, "cost": round(cost, 4), "invalid": invalid,
              "ok": sum(r["ok"] for r in rows), "total": sum(r["runs"] for r in rows)}
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    for r in rows:
        print(f"{r['finding']:24} {r['ok']}/{r['runs']}  expect {' or '.join(r['expect'])}"
              + ("" if r["ok"] == r["runs"] else f"  got {r['got']}"))
    print(f"{result['ok']}/{result['total']} right, {invalid} invalid run(s), ${cost:.2f}")
    return 1 if invalid or not rows else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--case", default="*")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("-j", type=int, default=2, dest="workers")
    ap.add_argument("--plugin-dir", type=Path, default=ROOT / "plugins/review-flow")
    ap.add_argument("--timeout", type=float, default=900)
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--regrade", type=Path, metavar="DIR")
    args = ap.parse_args(argv)
    if args.regrade:
        return summarize(args.regrade)
    out = args.out or HERE / "results" / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        jobs = [pool.submit(run_job, d, json.loads((d / "case.json").read_text()), n,
                            args.plugin_dir.resolve(), out, args.claude, args.timeout)
                for n in range(args.runs) for d in sorted(CASES.glob(args.case)) if d.is_dir()]
        for job in concurrent.futures.as_completed(jobs):
            job.result()
    return summarize(out)


if __name__ == "__main__":
    sys.exit(main())
