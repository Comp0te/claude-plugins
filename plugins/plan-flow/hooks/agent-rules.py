#!/usr/bin/env python3
"""PreToolUse hook: keeps plan-executor from changing git state. Other agents and the main conversation pass untouched."""
import sys

sys.dont_write_bytecode = True
import agent_guard as guard


def check(agent, tool, tool_input, cwd):
    if agent == "plan-flow:plan-executor" and tool == "Bash":
        return guard.first_reason(tool_input["command"], cwd, guard.no_git_changes)


if __name__ == "__main__":
    guard.run(check)
