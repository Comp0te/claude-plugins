"""Rules for one subagent: the parts every plugin's `hooks/agent-rules.py` needs.
Edit shared/hooks/agent_guard.py, never a copy, then run scripts/sync-shared.py.
Best effort: a command run from inside another program is not seen."""
import json, os, re, shlex, sys

HEREDOC = re.compile(r"(?<!<)<<(?!<)(-?)\s*(['\"]?)([A-Za-z_][\w.-]*)\2")
ASSIGN = re.compile(r"[A-Za-z_]\w*=")
KEYWORDS = {"if", "then", "elif", "else", "while", "until", "do", "!", "{"}
# program -> (options that take a value, words that stand before the wrapped command)
WRAPPERS = {"env": ({"-u", "-C", "-S", "-P"}, 0), "nice": ({"-n"}, 0), "exec": ({"-a"}, 0),
            "sudo": ({"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U"}, 0),
            "timeout": ({"-s", "-k"}, 1), "gtimeout": ({"-s", "-k"}, 1),
            "xargs": ({"-I", "-J", "-L", "-n", "-P", "-R", "-S", "-E", "-d", "-s", "-a"}, 0)}
MAX_TEXT = 1_000_000  # characters one check may parse, with variables expanded
VARIABLE = re.compile(r"\$(?:(\w+)|\{(\w+)\})")
TEMP = re.compile(r"^(/private)?/(tmp|var/folders)(/|$)|\$\{?TMPDIR\b|mktemp")

GIT_GLOBAL_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
GIT_CHANGES = {"commit", "push", "pull", "merge", "rebase", "cherry-pick", "revert", "reset",
               "checkout", "switch", "restore", "stash", "clean", "add", "rm", "mv", "am", "apply",
               "tag", "branch", "worktree", "update-ref", "update-index", "symbolic-ref", "read-tree",
               "filter-branch", "bisect", "config", "notes", "submodule"}
GIT_READS = {"stash": {"list", "show"}, "worktree": {"list", "show"},
             "notes": {"", "list", "show", "get-ref"}, "submodule": {"", "status", "summary"}}
CONFIG_READS = {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "-l", "--list"}
CONFIG_CHANGES = {"--unset", "--unset-all", "--add", "--replace-all", "--rename-section",
                  "--remove-section", "-e", "--edit"}
BRANCH_LISTS = {"-a", "--all", "-r", "--remotes", "-l", "--list", "--contains", "--no-contains",
                "--merged", "--no-merged", "--points-at"}
BRANCH_CHANGES = {"-d", "-D", "-m", "-M", "-c", "-C", "-f", "-u", "--delete", "--move", "--copy",
                  "--force", "--set-upstream-to", "--unset-upstream", "--edit-description"}


def lift_heredocs(command):
    """Replace each heredoc body with a marker, so quotes in the text cannot end a shell word."""
    bodies, out, lines = [], [], command.split("\n")
    last = {line: n for n, line in enumerate(lines)}
    last_dashed = {line.lstrip("\t"): n for n, line in enumerate(lines)}
    i = 0
    while i < len(lines):
        line, pending = lines[i], []

        def mark(m):
            if (last_dashed if m.group(1) else last).get(m.group(3), -1) <= i:
                return m.group(0)  # quoted text or a comment, not a heredoc
            pending.append((bool(m.group(1)), m.group(3), len(bodies) + len(pending)))
            return " __HEREDOC%d__" % pending[-1][2]

        out.append(HEREDOC.sub(mark, line))
        i += 1
        for dash, end, _ in pending:
            body = []
            while i < len(lines) and (lines[i].lstrip("\t") if dash else lines[i]) != end:
                body.append(lines[i])
                i += 1
            i += 1
            bodies.append("\n".join(body))
    return "\n".join(out), bodies


def split(command):
    """Split into simple commands, each a list of unquoted words. A parenthesis is a command of
    its own, so a caller can tell where a subshell ends."""
    commands, words, word, quote, i = [], [], None, "", 0
    while i < len(command):
        c = command[i]
        if quote:
            if c == quote:
                quote = ""
            elif c == "\\" and quote == '"' and command[i + 1:i + 2] in ('"', "\\", "$", "`"):
                i += 1
                word += command[i]
            else:
                word += c
        elif c == "\\":
            i += 1
            if command[i:i + 1] != "\n":
                word = (word or "") + command[i:i + 1]
        elif c == "#" and word is None and (command[i - 1:i] or " ") in " \t\n;&|(":
            while command[i + 1:i + 2] not in ("", "\n"):
                i += 1
        elif c in "'\"":
            quote, word = c, word or ""
        elif c == "&" and (command[i - 1:i] == ">" or command[i + 1:i + 2] == ">"):
            word = (word or "") + c  # `2>&1` and `&>` redirect; they do not end the command
        elif c in " \t\n;&|()`":
            if word is not None:
                words.append(word)
                word = None
            if c not in " \t" and words:
                commands.append(words)
                words = []
            if c in "()":
                commands.append([c])
        else:
            word = (word or "") + c
        i += 1
    if word is not None:
        words.append(word)
    return commands + [words] if words else commands


def strip_prefix(words):
    """Return (assignments, words) without leading assignments and transparent wrappers."""
    assigns = []
    while words:
        if ASSIGN.match(words[0]):
            assigns.append(words[0])
        elif os.path.basename(words[0]) in WRAPPERS:
            values, before = WRAPPERS[os.path.basename(words[0])]
            at = 1
            while at < len(words) and words[at].startswith("-"):
                at += 2 if words[at] in values else 1
            words = words[at + before - 1:]
        elif words[0] not in KEYWORDS | {"command", "nohup", "time", "export"}:
            break
        words = words[1:]
    return assigns, words


def substitutions(word):
    """The commands inside `$(...)` and backticks that are left in a quoted word."""
    start, end = word.find("$("), word.rfind(")")
    if -1 < start < end:
        yield word[start + 2:end]
        word = word[:start] + word[end + 1:]
    yield from word.split("`")[1:-1:2]


def wrapped(program, args):
    """The commands this one runs from its own arguments, as text."""
    if program in ("sh", "bash", "zsh"):
        at = next((i for i, a in enumerate(args[:-1]) if re.fullmatch(r"-\w*c", a)), None)
        if at is not None:
            yield args[at + 1]
    elif program == "eval":
        yield " ".join(args)
    elif program == "find":
        for i, a in enumerate(args):
            if a in ("-exec", "-execdir", "-ok", "-okdir"):
                end = next((n for n in range(i, len(args)) if args[n] in (";", "+")), len(args))
                yield shlex.join(args[i + 1:end])


class Budget:
    """Stops a check whose text multiplies: `run` then lets the call through."""

    def __init__(self, left):
        self.left = left

    def spend(self, size):
        self.left -= size
        if self.left < 0:
            raise ValueError("too much text to check")


def git_call(args, cwd):
    """Resolve git's global options: (directory, subcommand and its arguments). The directory is
    empty when the command names its repository, since it then says nothing about it."""
    named = False
    while args and args[0].startswith("-"):
        name, eq, value = args[0].partition("=")
        if name in GIT_GLOBAL_VALUE:
            if not eq:
                value, args = "".join(args[1:2]), args[1:]
            if name == "-C":
                cwd = os.path.join(cwd, value)
            elif name in ("--git-dir", "--work-tree"):
                named = True
        args = args[1:]
    return "" if named else cwd, args


def calls(command, cwd, known=None, budget=None):
    """Yield (program, args, directory) for each simple command, following variables set in the
    same command and the commands that others run, such as the script given to `sh -c`."""
    known, budget = dict(known or {}), budget or Budget(MAX_TEXT)
    budget.spend(len(command) + len(known))
    if "mktemp" in command:
        known[""] = "mktemp"

    def expand(word):
        budget.spend(sum(len(known.get(m.group(1) or m.group(2), ""))
                         for m in VARIABLE.finditer(word)))
        return VARIABLE.sub(lambda m: known.get(m.group(1) or m.group(2), m.group(0)), word)

    start, outer = cwd, []
    for words in split(lift_heredocs(command)[0]):
        if words == ["("]:
            outer.append(cwd)
        elif words == [")"] and outer:
            cwd = outer.pop()
        for word in words:
            for script in substitutions(word):
                yield from calls(script, cwd, known, budget)
        assigns, words = strip_prefix(words)
        for a in assigns:
            name, _, value = a.partition("=")
            # An unquoted `x=$(mktemp -d)` is split at the parenthesis and leaves a bare `$`.
            known[name] = known.get("", "$") if value == "$" else expand(value)
        if not words:
            continue
        words = expand(words[0]).split() + [expand(w) for w in words[1:]]
        if not words:
            continue
        program, args = os.path.basename(words[0]), words[1:]
        if program == "cd" and args[:1] == ["-"]:
            cwd = start
        elif program == "cd" and args:
            cwd = args[0] if TEMP.search(args[0]) else os.path.join(cwd, os.path.expanduser(args[0]))
            budget.spend(len(cwd))
        elif program == "git":
            where, args = git_call(args, cwd)
            if any(name.startswith(("GIT_DIR", "GIT_WORK_TREE")) for name in known):
                where = ""
            yield program, args, where
        else:
            for script in wrapped(program, args):
                yield from calls(script, cwd, known, budget)
            yield program, args, cwd


def changes_git(args):
    sub, rest = args[0], args[1:]
    flags = {a.partition("=")[0] for a in rest if a.startswith("-")}
    names = [a for a in rest if not a.startswith("-")]
    if sub not in GIT_CHANGES:
        return False
    if sub in GIT_READS:
        return "".join(names[:1]) not in GIT_READS[sub]
    if sub == "config":
        if flags & CONFIG_READS or names[:1] in (["get"], ["list"]):
            return False
        files = sum(a in ("-f", "--file", "--type", "--default") for a in rest)
        return bool(flags & CONFIG_CHANGES) or len(names) - files > 1
    if sub == "tag":
        return bool(names) and not flags & {"-l", "--list", "--contains", "--points-at", "--merged"}
    if sub == "branch":
        return bool(flags & BRANCH_CHANGES or (names and not flags & BRANCH_LISTS))
    if sub == "apply":
        # Without these flags it only edits files, which the agent may do anyway.
        return bool(flags & {"--index", "--cached", "-3", "--3way"})
    if sub in ("add", "rm", "mv", "clean"):
        return not flags & {"-n", "--dry-run"}
    return True


def is_scratch(args, where):
    """True for a temporary repository. A push must also go to a temporary path, named first."""
    def temporary(path):
        return bool(TEMP.search(os.path.normpath(path)))

    if args[0] == "push":
        words = [a for a in args[1:] if a not in ("-q", "-u", "-f", "--force", "--quiet")]
        if not words or not words[0].startswith((".", "/")) \
                or not temporary(os.path.join(where, words[0])):
            return False
    return temporary(where)


def no_git_changes(program, args, where, also=()):
    if program == "git" and args and not is_scratch(args, where) \
            and (args[0] in also or changes_git(args)):
        return ("this agent must not change git state (`git %s`). Leave the changes in the working "
                "tree and report what should be committed. To compare with the committed version, "
                "use `git show HEAD:<path>` or extract `git archive HEAD` into $TMPDIR." % args[0])


INSTALL_REASON = ("this agent must not install or upgrade tools. Stop and report what is missing and "
                  "the exact command the user would run.")


def no_tool_install(program, args, where):
    words = [a for a in args if not a.startswith("-")]
    everywhere = {"-g", "--global"} & set(args) or words[:1] == ["global"]
    installs = {"install", "i", "add", "update", "upgrade", "up"}
    if (program in ("npm", "pnpm", "yarn", "bun") and everywhere and installs & set(words[:2])) \
            or (program == "brew" and words[:1] in (["install"], ["upgrade"], ["reinstall"])) \
            or (program in ("npx", "bunx") and words[:2] == ["skills", "add"]):
        return INSTALL_REASON


def first_reason(command, cwd, *rules):
    """Return the first reason a rule gives for a simple command in `command`, or None."""
    for call in calls(command, cwd):
        for rule in rules:
            reason = rule(*call)
            if reason:
                return reason
    return None


def run(check):
    """Hook entry point. `check(agent, tool, tool_input, cwd)` returns a reason to refuse, or None."""
    try:
        event = json.load(sys.stdin)
        reason = event.get("agent_type") and check(
            event["agent_type"], event["tool_name"], event["tool_input"],
            event.get("cwd") or os.getcwd())
    except Exception:
        return  # a fault in the hook must not block the call
    if reason:
        json.dump({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": reason}}, sys.stdout)
