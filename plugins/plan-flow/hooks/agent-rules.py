#!/usr/bin/env python3
"""PreToolUse hook: keeps plan-executor from changing git state, and holds bug-video-reader to its one
script and the images it makes. Other agents and the main conversation pass untouched."""
import os
import re
import shlex
import sys

sys.dont_write_bytecode = True
import agent_guard as guard

RECORDING = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../skills/watch-bug/scripts/recording.py")
# A word the shell takes literally: no expansion, substitution, glob or redirect can appear in it.
WORD = r"""(?:[\w./@%+:,-]|'[^']*'|"[^"$`\\!]*"|\\[^\r\n])+"""
CALL = re.compile(rf"[ \t]*python3[ \t]+({WORD})[ \t]+(?:overview|zoom|frame)(?:[ \t]+{WORD})*[ \t]*")
JOIN = re.compile(r"(?:&&|;|\n)\n*")
IMAGE = re.compile(r"(?:overview|zoom|frame)-[\d.-]+\.png")


def only_the_recording_script(tool_input):
    command, at = tool_input["command"].strip(" \t\n"), 0
    while "\0" not in command and not tool_input.get("dangerouslyDisableSandbox"):
        call = CALL.match(command, at)
        script = shlex.split(call[1]) if call else [""]
        if not os.path.isabs(script[0]) or os.path.realpath(script[0]) != os.path.realpath(RECORDING):
            break
        if call.end() == len(command):
            return None
        join = JOIN.match(command, call.end())
        if not join:
            break
        at = join.end()
    return ("this agent may only run `python3 <recording.py> overview|zoom|frame ...`, sandboxed. Write every "
            "call out in full with single-quoted paths (an apostrophe is '\\''): no variables, loops, pipes or "
            "redirects. Join several calls with `&&`.")


def only_its_images(tool_input):
    if not IMAGE.fullmatch(os.path.basename(os.path.realpath(tool_input["file_path"]))):
        return "this agent may only read the overview, zoom and frame images that recording.py wrote."


def check(agent, tool, tool_input, cwd):
    if agent == "plan-flow:plan-executor" and tool == "Bash":
        return guard.first_reason(tool_input["command"], cwd, guard.no_git_changes)
    if agent == "plan-flow:bug-video-reader" and tool in ("Bash", "Read"):
        try:
            return (only_the_recording_script if tool == "Bash" else only_its_images)(tool_input)
        except Exception as error:  # refuse: the content this agent watches is untrusted
            return f"this call could not be checked ({type(error).__name__})."


if __name__ == "__main__":
    guard.run(check)
