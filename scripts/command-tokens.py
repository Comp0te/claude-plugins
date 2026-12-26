"""Token use of a plugin's commands and of the agents they dispatch, from saved transcripts.

Usage: python3 scripts/command-tokens.py [--plugin NAME] [--since YYYY-MM-DD] [--runs OUT.jsonl]
           [TRANSCRIPTS_DIR]
A run lasts from the command to the next human message, so work done after a reply is not
counted. Costs are list-price equivalents. Nothing is written except OUT.jsonl.
"""
import argparse
import collections
import json
import pathlib
import re
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMMAND_RE = re.compile(r"<command-name>/?([^<\s]+)</command-name>")

# $/MTok: input, 5m cache write, 1h cache write, cache read, output.
# https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-26.
PRICES = {
    "claude-fable-5-2": (8, 10, 16, .2, 40),
    "claude-fable-5-1": (10, 12.5, 20, .25, 50),
    "claude-fable-5": (10, 12.5, 20, 1, 50),
    "claude-opus-5-6": (4, 5, 8, .2, 20),
    "claude-opus-5-5": (4, 5, 8, .2, 20),
    "claude-opus-5": (5, 6.25, 10, .5, 25),
    "claude-opus-4-8": (5, 6.25, 10, .5, 25),
    "claude-sonnet-5-6": (2, 2.5, 4, .1, 10),
    "claude-sonnet-5-5": (2, 2.5, 4, .1, 10),
    "claude-sonnet-5": (2, 2.5, 4, .2, 10),
    "claude-sonnet-4-6": (3, 3.75, 6, .3, 15),
    "claude-haiku-5-5": (.1, .125, .2, .01, .5),
    "claude-haiku-4-5": (1, 1.25, 2, .1, 5),
}
HAIKU_LONG = (.5, .625, 1, .05, 2.5)


def prices(model, context):
    if model == "claude-haiku-5-5" and context > 100_000:
        return HAIKU_LONG
    return PRICES.get(re.sub(r"-\d{8}$", "", model))


def read_jsonl(path):
    records = []
    with path.open(errors="replace") as f:
        for line in f:
            try:
                records.append(json.loads(line))
            except ValueError:
                continue
    return records


def _text(record):
    content = (record.get("message") or {}).get("content") or ""
    if isinstance(content, str):
        return content
    return " ".join(b.get("text", "") for b in content if b.get("type") == "text")


def is_human(record):
    if record.get("type") != "user" or record.get("isMeta") or record.get("isCompactSummary"):
        return False
    text = _text(record)
    if COMMAND_RE.search(text):
        return True
    origin = (record.get("origin") or {}).get("kind")
    return origin == "human" or (origin is None and bool(text) and not text.startswith("<"))


def requests(records):
    """One row per API request. A request spans several records that repeat its usage."""
    rows = {}
    for r in records:
        m = r.get("message") or {}
        u = m.get("usage")
        if r.get("type") != "assistant" or not u or m.get("model") == "<synthetic>":
            continue
        write = u.get("cache_creation_input_tokens") or 0
        long_write = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
        row = {"model": m.get("model", ""), "input": u.get("input_tokens") or 0,
               "write_5m": write - long_write, "write_1h": long_write,
               "read": u.get("cache_read_input_tokens") or 0, "output": u.get("output_tokens") or 0}
        if m["id"] in rows:
            row["output"] = max(row["output"], rows[m["id"]]["output"])
        rows[m["id"]] = row
    return list(rows.values())


def context(row):
    return row["input"] + row["write_5m"] + row["write_1h"] + row["read"]


def cost(row):
    p = prices(row["model"], context(row))
    if p is None:
        return None
    kinds = ("input", "write_5m", "write_1h", "read", "output")
    return sum(row[k] * price for k, price in zip(kinds, p)) / 1e6


def summarise(rows):
    costs = [cost(r) for r in rows]
    return {
        "models": sorted({r["model"] for r in rows}),
        "requests": len(rows),
        "start": context(rows[0]),
        "peak": max(context(r) for r in rows),
        "fresh": sum(context(r) - r["read"] for r in rows),
        "read": sum(r["read"] for r in rows),
        "output": sum(r["output"] for r in rows),
        "cost": None if None in costs else sum(costs),
    }


def _tool_uses(records):
    for r in records:
        content = (r.get("message") or {}).get("content")
        if r.get("type") == "assistant" and isinstance(content, list):
            yield from (b for b in content if b.get("type") == "tool_use")


def split_runs(records, plugin, commands):
    """Yield (command, records before the run, records of the run)."""
    def command_of(name):
        prefix, _, bare = name.rpartition(":")
        return bare if bare in commands and prefix in ("", plugin) else None

    current, start = None, 0
    for i, r in enumerate(records):
        begins = None
        if is_human(r):
            m = COMMAND_RE.search(_text(r))
            begins = command_of(m.group(1)) if m else None
            ends = True
        else:
            for b in _tool_uses([r]):
                if b["name"] == "Skill":
                    begins = command_of(b["input"].get("skill", "")) or begins
            ends = begins is not None
        if ends:
            if current:
                yield current, records[:start], records[start:i]
            current, start = begins, i + 1
    if current:
        yield current, records[:start], records[start:]


def dispatches(records, agent_files):
    found = []
    for b in _tool_uses(records):
        if b["name"] not in ("Agent", "Task") or b["id"] not in agent_files:
            continue
        meta, path = agent_files[b["id"]]
        inner = read_jsonl(path)
        rows = requests(inner)
        if rows:
            found.append({"agent": meta.get("agentType", "?").split(":")[-1],
                          "brief_chars": len(b["input"].get("prompt", "")), **summarise(rows)})
        found.extend(dispatches(inner, agent_files))
    return found


def collect(base, plugin, commands, since=""):
    agent_files = {}
    for meta_path in base.glob("*/*/subagents/*.meta.json"):
        try:
            meta = json.loads(meta_path.read_text())
        except ValueError:
            continue
        path = meta_path.with_name(meta_path.name.replace(".meta.json", ".jsonl"))
        if meta.get("toolUseId") and path.is_file():
            agent_files[meta["toolUseId"]] = (meta, path)

    needles = [c.encode() for c in commands]
    runs = {}
    for path in sorted(base.glob("*/*.jsonl")):
        raw = path.read_bytes()
        if not any(n in raw for n in needles):
            continue
        for command, before, records in split_runs(read_jsonl(path), plugin, commands):
            rows = requests(records)
            stamps = [r["timestamp"] for r in records if r.get("timestamp")]
            if not rows or not stamps or stamps[0][:10] < since:
                continue
            first_id = next(r["message"]["id"] for r in records
                            if r.get("type") == "assistant" and (r["message"].get("usage"))
                            and r["message"].get("model") != "<synthetic>")
            # A resumed or forked session repeats earlier records: keep the fullest copy.
            if first_id in runs and runs[first_id]["requests"] >= len(rows):
                continue
            prompt = max((len(_text(r)) for r in records[:8] if r.get("isMeta")), default=0)
            earlier = requests(before)
            grown = context(rows[0]) - context(earlier[-1]) - earlier[-1]["output"] if earlier else 0
            runs[first_id] = {
                "command": command, "date": stamps[0][:10], "session": path.stem,
                "prompt_chars": prompt, "prompt_tokens": grown if grown > 0 and prompt else None,
                **summarise(rows), "dispatches": dispatches(records, agent_files)}
    return sorted(runs.values(), key=lambda r: (r["command"], r["date"]))


def chars_per_token(runs):
    ratios = [r["prompt_chars"] / r["prompt_tokens"] for r in runs if r["prompt_tokens"]]
    plausible = [x for x in ratios if 2 <= x <= 6]
    return (statistics.median(plausible), len(plausible)) if plausible else (None, 0)


def carry_cost(run, ratio):
    """Cost of the command's own text: one cache write, then a read on every later request."""
    p = prices(run["models"][0], run["start"]) if len(run["models"]) == 1 else None
    if not ratio or p is None:
        return None
    return run["prompt_chars"] / ratio * (p[2] + p[3] * (run["requests"] - 1)) / 1e6


def _num(values, money=False):
    values = [v for v in values if v is not None]
    if not values:
        return "-"
    fmt = (lambda v: f"${v:.2f}") if money else (
        lambda v: f"{v / 1e6:.1f}M" if v >= 1e6 else f"{v / 1e3:.0f}k" if v >= 1e4 else f"{v:.0f}")
    mid = fmt(statistics.median(values))
    return mid if len(values) == 1 else f"{mid} ({fmt(min(values))}–{fmt(max(values))})"


def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)] + [
        "| " + " | ".join(str(c) for c in row) + " |" for row in rows] + [""]


def render(runs):
    ratio, samples = chars_per_token(runs)
    lines = ["Median (min–max) per run.", "", "## Commands: the orchestrating conversation", ""]
    groups = collections.defaultdict(list)
    for r in runs:
        groups[r["command"]].append(r)
    fields = ("requests", "start", "peak", "fresh", "read", "output")
    lines += _table(["command", "runs", *fields, "cost"], [
        [c, len(g), *(_num([r[f] for r in g]) for f in fields), _num([r["cost"] for r in g], True)]
        for c, g in groups.items()])

    lines += ["## Commands: where a run's cost goes", ""]
    rows = []
    for c, g in groups.items():
        whole = [(r, r["cost"] + sum(d["cost"] for d in r["dispatches"])) for r in g
                 if r["cost"] is not None and all(d["cost"] is not None for d in r["dispatches"])]
        carried = [(carry_cost(r, ratio), t) for r, t in whole]
        carried = [(x, t) for x, t in carried if x is not None]
        rows.append([
            c, _num([len(r["dispatches"]) for r in g]), _num([t for _, t in whole], True),
            f"{sum(r['cost'] for r, _ in whole) / sum(t for _, t in whole):.0%}" if whole else "-",
            _num([r["prompt_chars"] / ratio for r in g if r["prompt_chars"]]) if ratio else "-",
            _num([x for x, _ in carried], True),
            f"{sum(x for x, _ in carried) / sum(t for _, t in carried):.0%}" if carried else "-"])
    lines += _table(["command", "dispatches", "cost with agents", "orchestrator share",
                     "command text, tokens", "command text, cost", "command text share"], rows)
    if ratio:
        lines += [f"Command text converted at {ratio:.2f} characters per token, "
                  f"measured on {samples} runs.", ""]

    lines += ["## Dispatches", ""]
    agents = collections.defaultdict(list)
    for r in runs:
        for d in r["dispatches"]:
            agents[(d["agent"], ", ".join(m.removeprefix("claude-") for m in d["models"]))].append(d)
    lines += _table(["agent", "model", "n", "brief, chars", *fields, "cost"], [
        [a, m, len(g), _num([d["brief_chars"] for d in g]),
         *(_num([d[f] for d in g]) for f in fields), _num([d["cost"] for d in g], True)]
        for (a, m), g in sorted(agents.items(), key=lambda kv: (kv[0][0], -len(kv[1])))])
    if runs:
        lines.append(f"runs: {len(runs)}, {min(r['date'] for r in runs)} to {max(r['date'] for r in runs)}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("base", nargs="?", type=pathlib.Path,
                        default=pathlib.Path.home() / ".claude/projects")
    parser.add_argument("--plugin", default="review-flow")
    parser.add_argument("--since", default="")
    parser.add_argument("--runs", type=pathlib.Path)
    args = parser.parse_args(argv)

    commands = {p.stem for p in (ROOT / "plugins" / args.plugin / "commands").glob("*.md")}
    runs = collect(args.base, args.plugin, commands, args.since) if commands else []
    if not runs:
        print(f"no runs of {args.plugin} commands found under {args.base}", file=sys.stderr)
        return 1
    if args.runs:
        args.runs.write_text("".join(json.dumps(r) + "\n" for r in runs))
    print(render(runs), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
