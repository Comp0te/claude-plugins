#!/usr/bin/env python3
"""PreToolUse hook: keeps finding-fixer from changing git state and
anchor-resolver from writing to GitHub. Other agents and the main conversation pass untouched."""
import re
import sys

sys.dont_write_bytecode = True
import agent_guard as guard


def github_reads_only(program, args, where):
    if program == "git":
        return guard.no_git_changes(program, args, where, also=("fetch",))
    if program != "gh":
        return None
    reason = "this agent only reads GitHub. Report the result instead of sending anything."
    while args and args[0].startswith("-"):
        args = args[2:] if args[0] in ("-R", "--repo") else args[1:]
    if not args:
        return None
    if args[0] != "api":
        return None if {"view", "diff", "list", "status", "checks"} & set(args[1:2]) else reason
    method, sends = None, False
    for i, a in enumerate(args):
        m = re.match(r"(?:-i?X|--method=?)(.*)", a)
        if m:
            method = (m.group(1).lstrip("=") or "".join(args[i + 1:i + 2])).upper()
        sends |= bool(re.match(r"-i?[fF]|--(raw-)?field\b|--input\b", a))
    if "graphql" in args or (method or "GET") != "GET" or (sends and not method):
        return reason


RULES = {"review-flow:finding-fixer": guard.no_git_changes,
         "review-flow:anchor-resolver": github_reads_only}


def check(agent, tool, tool_input, cwd):
    if agent in RULES and tool == "Bash":
        return guard.first_reason(tool_input["command"], cwd, RULES[agent])


if __name__ == "__main__":
    guard.run(check)
