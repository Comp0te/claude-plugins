#!/usr/bin/env python3
"""PostToolUse hook: warn when a comment block just written busts the working-agreements
budget. Set PLAN_FLOW_COMMENT_BUDGET=off to silence it without disabling the plugin's hooks."""
import json, os, re, sys
from collections import Counter

INLINE, DOC = 2, 4
HASH = {".py", ".rb", ".sh", ".bash", ".zsh", ".pl", ".r", ".tf"}
DASH = {".sql", ".lua", ".hs", ".elm"}
SLASH = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt", ".kts",
         ".swift", ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".php", ".scala", ".dart",
         ".m", ".mm", ".css", ".scss", ".less"}
# Machine-read directives: a run of them is not a paragraph.
PRAGMA = re.compile(r"(eslint|prettier|biome|oxlint|deno-lint|@ts-|ts-ignore|noqa|pylint|mypy|"
                    r"type:|istanbul|c8 |v8 |region|coding[:=]|@flow|@jsx|codegen|!|shellcheck)")
GO_DECL = re.compile(r"(func|type|var|const|package)\b")


def marker(ext):
    return "#" if ext in HASH else "--" if ext in DASH else "//" if ext in SLASH else None


def written(tool, inp):
    """The text this call put in the file, context lines included."""
    if tool == "Write":
        return inp.get("content", "")
    if tool == "Edit":
        return inp.get("new_string", "")
    if tool == "MultiEdit":
        return "\n".join(e.get("new_string", "") for e in inp.get("edits", []))
    return ""


def replaced(tool, inp, response):
    """The text that stood there before. Only the tool response carries it for a Write."""
    if tool == "Write":
        original = response.get("originalFile") if isinstance(response, dict) else None
        return original if isinstance(original, str) else ""
    if tool == "Edit":
        return inp.get("old_string", "")
    if tool == "MultiEdit":
        return "\n".join(e.get("old_string", "") for e in inp.get("edits", []))
    return ""


def prose(line, mark):
    body = line.strip()[len(mark):].lstrip("/").strip()
    return bool(body) and not PRAGMA.match(body)


def block_prose(line, opening=False, closing=False):
    body = line.strip()
    if closing and "*/" in body:
        body = body[:body.rindex("*/")]
    if opening:
        body = body.lstrip("/")
    return bool(body.lstrip("*").strip())


def line_docstring(ext, opening, following):
    """A run of line comments documents a symbol when it opens with `///`, or in Go when it
    sits unindented on a top-level declaration."""
    if opening.lstrip().startswith("///"):
        return True
    return ext == ".go" and not opening[:1].isspace() and bool(GO_DECL.match(following))


def runs(text, ext):
    """(budget, prose lines, opening line) for every own-line comment run in `text`."""
    return [run[:3] for run in runs_with_text(text, ext)]


def runs_with_text(text, ext):
    """`runs`, each with the run's own lines as a fourth item."""
    mark, lines, i, out = marker(ext), text.splitlines(), 0, []
    while i < len(lines):
        stripped, start = lines[i].strip(), i
        if ext in SLASH and stripped.startswith("/*"):
            budget, first, n = (DOC if stripped.startswith("/**") else INLINE), stripped, 0
            closed = "*/" in stripped[2:]
            n += 1 if block_prose(stripped, opening=True, closing=closed) else 0
            if not closed:
                i += 1
                while i < len(lines) and "*/" not in lines[i]:
                    n += 1 if block_prose(lines[i]) else 0
                    i += 1
                if i < len(lines):
                    n += 1 if block_prose(lines[i], closing=True) else 0
            out.append((budget, n, first, "\n".join(lines[start:i + 1])))
        elif mark and stripped.startswith(mark):
            opening, n = lines[i], 0
            while i < len(lines) and lines[i].strip().startswith(mark):
                n += 1 if prose(lines[i], mark) else 0
                i += 1
            doc = line_docstring(ext, opening, lines[i] if i < len(lines) else "")
            out.append((DOC if doc else INLINE, n, stripped, "\n".join(lines[start:i])))
            continue
        i += 1
    return out


def main():
    if os.environ.get("PLAN_FLOW_COMMENT_BUDGET", "").lower() in ("0", "off", "false", "no"):
        return 0
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0
    inp = event.get("tool_input") or {}
    path = inp.get("file_path") or ""
    ext = os.path.splitext(path)[1].lower()
    if marker(ext) is None:
        return 0
    tool = event.get("tool_name", "")
    before = Counter(run[3] for run in
                     runs_with_text(replaced(tool, inp, event.get("tool_response")), ext))
    over = []
    for budget, n, first, body in runs_with_text(written(tool, inp), ext):
        if before[body]:
            before[body] -= 1
        elif n > budget:
            over.append((budget, n, first))
    if not over:
        return 0
    report = ["Comment budget exceeded in %s (working agreements: %d lines inline, %d in a "
              "docstring — a ceiling, and it outranks the style of the file you are editing):"
              % (os.path.basename(path), INLINE, DOC)]
    for budget, n, first in over:
        report.append('- %d prose lines against a budget of %d, starting "%s"'
                      % (n, budget, first[:72]))
    report.append("Cut to the constraint or move the context to the ticket. Never split one "
                  "block into two. If this one is a listed exception, say so and move on.")
    json.dump({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                      "additionalContext": "\n".join(report)}}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
