#!/usr/bin/env python3
"""Say whether a pull request's code may be executed on this machine.

Reads `gh pr view --json isCrossRepository,headRepositoryOwner` on stdin. The first word
printed is the verdict: trusted, untrusted or unknown. Callers must treat unknown as untrusted.
"""
import argparse
import json
import sys


def decide(pr, viewer):
    if not isinstance(pr, dict) or not isinstance(pr.get("isCrossRepository"), bool):
        return "unknown", "GitHub did not say whether this is a fork"
    if not pr["isCrossRepository"]:
        return "trusted", "branch is in the base repository"
    owner = (pr.get("headRepositoryOwner") or {}).get("login") or ""
    if not owner:
        return "unknown", "GitHub did not say who owns the fork"
    if not viewer:
        return "unknown", f"fork owned by {owner}, and the current user is not known"
    if owner.lower() == viewer.lower():
        return "trusted", "your own fork"
    return "untrusted", f"fork owned by {owner}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--viewer", default="")
    args = parser.parse_args(argv)
    try:
        pr = json.load(sys.stdin)
    except ValueError:
        pr = None
    verdict, reason = decide(pr, args.viewer.strip())
    print(f"{verdict} — {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
