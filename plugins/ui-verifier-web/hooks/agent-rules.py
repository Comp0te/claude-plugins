#!/usr/bin/env python3
"""PreToolUse hook: keeps ui-verifier-web from installing tools, from closing other agents'
browsers, and from lifting the sandbox for a chained agent-browser command. Other agents and the
main conversation pass untouched."""
import os
import sys

sys.dont_write_bytecode = True
import agent_guard as guard


def no_browser_install(program, args, where):
    if program == "agent-browser" and args[:1] in (["install"], ["upgrade"]):
        return guard.INSTALL_REASON


def no_close_all(program, args, where):
    if program == "agent-browser" and "close" in args and "--all" in args:
        return ("`close --all` ends every other agent's browser. Close your own session with "
                "`agent-browser --session <name> close`.")


def lifts_sandbox_for_chain(tool_input, cwd):
    """Lifting the sandbox for a script frees every step in it, not only the browser driver."""
    command = tool_input["command"]
    if not tool_input.get("dangerouslyDisableSandbox"):
        return None
    programs = [program for program, _, _ in guard.calls(command, cwd)]
    # A program still holding `$` was looked up at run time; one set in backticks leaves no trace.
    unknown = "`" in command or any("$" in program for program in programs)
    if "agent-browser" not in programs and not (unknown and "agent-browser" in command):
        return None
    commands = guard.split(command)
    if len(commands) > 1 or len(programs) > 1 or "<<" in command or "$'" in command \
            or os.path.basename(commands[0][0]) != "agent-browser":
        return ("do not lift the sandbox for a script that contains `agent-browser`. Run "
                "`agent-browser` as a plain command of its own: no `;`, `&&`, `|`, variable, "
                "function, heredoc or `$(...)`. For several steps use `agent-browser --session "
                "<name> batch \"<step>\" \"<step>\"`, and run everything else in separate, "
                "sandboxed calls.")


def check(agent, tool, tool_input, cwd):
    if agent == "ui-verifier-web:ui-verifier-web" and tool == "Bash":
        return (guard.first_reason(tool_input["command"], cwd, guard.no_tool_install,
                                   no_browser_install, no_close_all)
                or lifts_sandbox_for_chain(tool_input, cwd))


if __name__ == "__main__":
    guard.run(check)
