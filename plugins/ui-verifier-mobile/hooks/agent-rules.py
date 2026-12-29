#!/usr/bin/env python3
"""PreToolUse hook: keeps ui-verifier-mobile from installing tools and from lifting
the sandbox for a chained agent-device command. Other agents and the main conversation pass untouched."""
import os
import sys

sys.dont_write_bytecode = True
import agent_guard as guard


def lifts_sandbox_for_chain(tool_input, cwd):
    """Sandbox exclusions match a command by its name, so a chained call misses them and fails."""
    command = tool_input["command"]
    programs = [program for program, _, _ in guard.calls(command, cwd)]
    if not tool_input.get("dangerouslyDisableSandbox") or "agent-device" not in programs:
        return None
    commands = guard.split(guard.lift_heredocs(command)[0])
    if len(commands) > 1 or len(programs) > 1 or os.path.basename(commands[0][0]) != "agent-device":
        return ("do not lift the sandbox for a chained `agent-device` command. Run `agent-device` "
                "as a plain command of its own, without `dangerouslyDisableSandbox`: no `;`, `&&`, "
                "`|`, variable or `$(...)`.")


def check(agent, tool, tool_input, cwd):
    if agent == "ui-verifier-mobile:ui-verifier-mobile" and tool == "Bash":
        return (guard.first_reason(tool_input["command"], cwd, guard.no_tool_install)
                or lifts_sandbox_for_chain(tool_input, cwd))


if __name__ == "__main__":
    guard.run(check)
