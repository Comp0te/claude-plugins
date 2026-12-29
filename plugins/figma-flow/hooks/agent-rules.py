#!/usr/bin/env python3
"""PreToolUse hook: lets the extractor write only images, temporary files
and its own memory. Other agents and the main conversation pass untouched."""
import os
import re
import sys

sys.dont_write_bytecode = True
import agent_guard as guard

IMAGE = re.compile(r"\.(png|jpe?g|webp|gif|svg|avif|heic|pdf|ico)$", re.I)
TEMP = re.compile(r"^(/private)?/(tmp|var/folders)/")
AGENT_MEMORY = re.compile(r"/\.claude/agent-memory(-local)?/figma-flow-extractor/")


def check(agent, tool, tool_input, cwd):
    if agent != "figma-flow:extractor" or tool != "Write":
        return None
    path = os.path.normpath(os.path.join(cwd, tool_input["file_path"]))
    if not any(p.search(path) for p in (IMAGE, AGENT_MEMORY, TEMP)):
        return ("this agent writes image files only. Put the text in the report, or in a temporary "
                "directory.")


if __name__ == "__main__":
    guard.run(check)
