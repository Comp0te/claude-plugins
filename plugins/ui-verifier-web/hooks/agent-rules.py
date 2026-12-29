#!/usr/bin/env python3
"""PreToolUse hook: keeps ui-verifier-web from installing tools and from closing
other agents' browsers. Other agents and the main conversation pass untouched."""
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


def check(agent, tool, tool_input, cwd):
    if agent == "ui-verifier-web:ui-verifier-web" and tool == "Bash":
        return guard.first_reason(tool_input["command"], cwd, guard.no_tool_install,
                                  no_browser_install, no_close_all)


if __name__ == "__main__":
    guard.run(check)
