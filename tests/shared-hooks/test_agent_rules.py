"""Tests for each plugin's hooks/agent-rules.py and the module they share."""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

PLUGINS = pathlib.Path(__file__).resolve().parents[2] / "plugins"
RULED = ("figma-flow", "plan-flow", "review-flow", "ui-verifier-mobile", "ui-verifier-web")

sys.dont_write_bytecode = True
sys.path.insert(0, str(PLUGINS / "plan-flow/hooks"))


def load(plugin):
    spec = importlib.util.spec_from_file_location(
        plugin.replace("-", "_") + "_rules", PLUGINS / plugin / "hooks/agent-rules.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKS = {plugin: load(plugin).check for plugin in RULED}
EXECUTOR, FIXER = "plan-flow:plan-executor", "review-flow:finding-fixer"
ANCHOR, FIGMA = "review-flow:anchor-resolver", "figma-flow:extractor"
READER = "plan-flow:bug-video-reader"
MOBILE, WEB = "ui-verifier-mobile:ui-verifier-mobile", "ui-verifier-web:ui-verifier-web"
AGENTS = (EXECUTOR, FIXER, ANCHOR, FIGMA, MOBILE, WEB, READER)


def refused(agent, tool, tool_input):
    """True when any plugin refuses the call: with all of them installed, every hook sees it."""
    return any(check(agent, tool, tool_input, "/p") for check in CHECKS.values())


class Case(unittest.TestCase):
    def all(self, agent, commands, expected, **tool_input):
        for c in commands:
            self.assertEqual(refused(agent, "Bash", {"command": c, **tool_input}), expected, c)


class GitState(Case):
    CHANGES = ("git commit -m x", "git push", "git checkout -- a.ts", "git switch main", "git add a",
               "git stash", "git stash pop", "git reset --hard", "git restore a.ts", "git clean -fd",
               "git rm a", "git mv a b", "git apply --index x.patch", "git branch new", "git branch -D x",
               "git tag v1", "git worktree add ../x", "git rebase main", "git merge x", "git pull",
               "git -C /p/sub commit -m x", "npm test && git add .", "bash -c 'git commit -m x'",
               "zsh -lc \"git push\"", "HUSKY=0 git commit -m x", "cd sub && git checkout main",
               "G=git; $G commit -m x", "timeout 5 git commit -m x", "timeout -k 1 5 git stash",
               "ls | xargs git add", "ls | xargs -n 1 -I {} git add {}", "sudo -u me git stash",
               "env -u X git stash", "nice -n 5 git stash", "eval 'git stash'", "eval git stash",
               "find . -name a -exec git add {} +", "find . -exec git add {} \\; -print",
               "git config user.name x", "git config --unset a.b", "git config set a.b c",
               "git notes add -m x", "git submodule update --init")
    READS = ("git status --porcelain", "git diff HEAD", "git log -3", "git show HEAD:a", "git blame a",
             "git stash list", "git branch --show-current", "git branch", "git branch -a --contains x",
             "git tag", "git tag -l 'v*'", "git worktree list", "git apply --check x.patch",
             "git apply --recount x.patch", "git apply -R x.patch",
             "git rev-parse HEAD", "git ls-files", "git check-ignore x", "git add --dry-run .",
             "git config --get user.name", "git config user.name", "git config -l", "git config list",
             "git config -f .gitmodules a.b", "git notes show", "git submodule status",
             "timeout 5 git status", "ls | xargs git log --", "find . -name a -exec git blame {} +",
             "command -v git", "echo eval git stash",
             "echo 'git commit'", "grep -rn 'git push' .", "gh pr view 5",
             "cat > n.md <<'EOF'\ngit commit -m x\nEOF")
    SCRATCH = ("cd $TMPDIR/x && git init && git add . && git commit -m x",
               "git -C /private/tmp/claude-501/r commit -m x",
               "d=$(mktemp -d); cd $d && git commit -m x", 'd="$(mktemp -d)"; git -C "$d" add .',
               "R=/tmp/r; cd \"$R\"; git commit -m x")

    HIDDEN = ("if ! git diff --quiet; then git stash; fi", "for f in a b; do git checkout -- $f; done",
              "{ git stash; }", "cat <<< word\ngit stash", "# don't lose this\ngit stash",
              "grep '<<EOF' a.sh\ngit stash", 'echo "$(git stash)"', "echo `git stash`",
              "(cd /tmp/x && ls); git stash", "cd /tmp/x && cd - && git stash",
              "git -C /tmp/../p stash", "cd /tmp/x && git --git-dir=/p/.git stash",
              "cd /tmp/x && GIT_DIR=/p/.git git stash", "cd /tmp/x && git push", "cd /tmp/x && git push -q origin main",
              "cd /tmp/x && git push /p main", "cd /tmp/x && git push -o ./a origin main",
              "git --git-dir=/p/.git --work-tree=/tmp/x stash", "export GIT_DIR=/p/.git; cd /tmp/x; git stash",
              "cd /tmp/x && git --git-dir /p/.git -C /tmp/x stash", "echo `date`# x; git stash",
              "echo $(date)#x; git stash")

    def test_shell_forms_do_not_hide_a_change(self):
        self.all(EXECUTOR, self.HIDDEN, True)
        self.all(EXECUTOR, ("if git diff --quiet; then git status; fi  # don't git stash",
                            "(cd /tmp/x && git init && git add .)",
                            "cd /tmp/x && git push -q ../bare.git main",
                            "git log --format='%h #%s' # git push"), False)

    def test_agents(self):
        for agent in (EXECUTOR, FIXER):
            self.all(agent, self.CHANGES, True)
            self.all(agent, self.READS + self.SCRATCH, False)

    def test_everyone_else_is_untouched(self):
        for agent in ("general-purpose", "review-flow:deletion-check", "plan-executor", MOBILE):
            self.all(agent, self.CHANGES[:-1], False)


class GitHubReads(Case):
    def test_blocked(self):
        self.all(ANCHOR, ("gh pr comment 5 -b x", "gh pr review 5 --approve", "gh pr merge 5",
                          "gh pr edit 5 -b x", "gh api -X POST repos/o/r/x", "gh api -XPATCH repos/o/r/x",
                          "gh api --method=DELETE repos/o/r/x", "gh api repos/o/r/x -f body=x",
                          "gh api repos/o/r/x --input f.json", "gh api graphql", "gh issue create -t x",
                          "gh pr checkout 5", "git fetch origin", "git checkout x",
                          "gh -R o/r pr comment 5 -b x", "gh api -iXPOST repos/o/r/x",
                          "gh api -if body=x repos/o/r/x"), True)

    def test_allowed(self):
        self.all(ANCHOR, ("gh pr diff 5 | awk -f x.awk > /tmp/h.txt", "gh pr view 5 --json headRefOid",
                          "gh api repos/o/r/pulls/5/files --paginate", "gh pr diff 5 --name-only",
                          "gh api -X GET search/issues -f q=x", "gh pr view 5 -R o/r", "gh --version",
                          "git log -1"), False)


class ImagesOnly(unittest.TestCase):
    def refused(self, path, agent=FIGMA):
        return refused(agent, "Write", {"file_path": path})

    def test_write(self):
        for path in ("/p/src/assets/a.svg", "/p/a.PNG", "/private/tmp/x/spec.md",
                     "/p/.claude/agent-memory/figma-flow-extractor/MEMORY.md"):
            self.assertFalse(self.refused(path), path)
        for path in ("/p/src/a.tsx", "/p/README.md", "/p/.claude/docs/figma-mapping.md",
                     "/tmp/../p/src/a.ts", "/p/src/mktemp.ts", "src/a.ts",
                     "/p/.claude/agent-memory/../../src/a.ts",
                     "/p/.claude/agent-memory/other-agent/MEMORY.md"):
            self.assertTrue(self.refused(path), path)
            self.assertFalse(self.refused(path, EXECUTOR), path)


class Driver(Case):
    INSTALLS = ("npm install -g agent-device@latest", "npm i --global agent-browser", "npm -g install x",
                "pnpm add -g agent-device", "yarn global add agent-device", "brew upgrade agent-browser",
                "brew install agent-browser", "npx skills add callstack/agent-device -g -y",
                "npx -y skills add x", "zsh -lc 'npm install -g agent-device'")

    def test_install(self):
        self.all(MOBILE, self.INSTALLS, True)
        self.all(WEB, self.INSTALLS + ("agent-browser install", "/opt/homebrew/bin/agent-browser upgrade",
                                       "AB=/opt/homebrew/bin/agent-browser; $AB install"), True)

    def test_normal_use(self):
        self.all(MOBILE, ("agent-device install com.x app.apk", "npm run ios", "npm ls -g",
                          "agent-device --version", "agent-device close --session x",
                          "brew list", "npm view agent-device version"), False)
        self.all(WEB, ("agent-browser --session install open x", "agent-browser click install",
                       "npm install", "agent-browser skills get core"), False)

    def test_close_all(self):
        self.all(WEB, ("agent-browser close --all", "agent-browser --session x close --all",
                       "B=agent-browser; $B close --all"), True)
        self.all(WEB, ("agent-browser --session x close", "agent-browser snapshot --all"), False)


class SandboxLift(Case):
    CHAINED = ("S=x; agent-device open app --session $S", "agent-device snapshot | head -5",
               "agent-device close && agent-device open app", "A=/opt/bin/agent-device; $A open app",
               "cd /p\nagent-device snapshot", "PATH=/opt/bin:$PATH agent-device open app",
               "zsh -lc 'agent-device open app'", 'agent-device open "$(cat app)"')
    OTHERS = ("agent-device open app --relaunch", "agent-device open app 2>&1",
              "agent-device snapshot &> /p/out.txt", "/opt/bin/agent-device open 'a; b'",
              "kill 123; sleep 1", "ps aux | grep agent-device", "cat ~/.agent-device/daemon.json",
              "zsh -lic 'command -v agent-device'")

    def test_only_a_lifted_chain_is_refused(self):
        self.all(MOBILE, self.CHAINED, True, dangerouslyDisableSandbox=True)
        self.all(MOBILE, self.CHAINED, False)
        self.all(MOBILE, self.CHAINED, False, dangerouslyDisableSandbox=False)
        self.all(MOBILE, self.OTHERS, False, dangerouslyDisableSandbox=True)
        self.all(WEB, self.CHAINED, False, dangerouslyDisableSandbox=True)

    WEB_CHAINED = tuple(c.replace("agent-device", "agent-browser") for c in CHAINED) + (
        'ab(){ agent-browser --session v "$@"; }; ab open x', "export X=1; agent-browser open x",
        "sed -i '' s/a/b/ f\nagent-browser open x", "agent-browser batch 'open x' && node t.js",
        "for i in 1 2; do agent-browser snapshot; done",
        "AB=$(command -v agent-browser); $AB open x; node t.js",
        "AB=$(zsh -lc 'command -v agent-browser'); $AB open x",
        'AB="$(command -v agent-browser)"; "$AB" open x', "AB=`command -v agent-browser`; $AB open x",
        "$(command -v agent-browser) open x && node t.js",
        "agent-browser batch <<EOF\n$(node t.js)\nEOF", "agent-browser open '<<A'\nnode t.js\nA",
        "agent-browser eval $'a\\'; node t.js; echo \\''")
    WEB_PLAIN = ("agent-browser --session v open 'http://x/?a=1&b=2'", "/opt/bin/agent-browser snapshot -i",
                 "agent-browser --session v batch --bail 'open x' 'click @e1' 'screenshot /t/a.png'",
                 "agent-browser eval 'price = \"$5\"'", "ps aux | grep agent-browser",
                 "zsh -lc 'command -v agent-browser'", "npm run build && npm test")

    def test_web_driver(self):
        self.all(WEB, self.WEB_CHAINED, True, dangerouslyDisableSandbox=True)
        self.all(WEB, self.WEB_CHAINED, False)
        self.all(WEB, self.WEB_PLAIN, False, dangerouslyDisableSandbox=True)
        self.all(MOBILE, self.WEB_CHAINED, False, dangerouslyDisableSandbox=True)


class VideoReader(Case):
    """It watches files from strangers, so it may run one script and open the images that script made."""
    SCRIPT = str(PLUGINS / "plan-flow/skills/watch-bug/scripts/recording.py")

    def test_calls_of_the_script(self):
        self.all(READER, [c.replace("REC", self.SCRIPT) for c in (
            "python3 REC overview /v/bug.mp4 /tmp/o",
            'python3 "REC" overview "/v/my bug (1).mp4" "/tmp/o"',
            "python3 'REC' zoom '/v/Recording at 2.11\u202fPM.mp4' '/tmp/o' --from 1.8 --to 2.8 --fps 15",
            "python3 REC frame '/v/$(touch x)`touch x`;x.mp4' /tmp/o --at 1",
            "python3 REC frame '/v/it'\\''s.mp4' /tmp/o --at 1",
            "python3 REC overview /v/my\\ bug\\ \\(1\\).mp4 /tmp/o",
            "python3 REC frame /v/запись.mov /tmp/o --at 1 && python3 REC frame /v/запись.mov /tmp/o --at 2",
            "python3 REC frame a.mp4 /tmp/o --at 1; python3 REC frame a.mp4 /tmp/o --at 2\npython3 REC frame a.mp4 /tmp/o --at 3\n",
        )], False)

    def test_everything_else(self):
        ok = "python3 REC overview a.mp4 /tmp/o"
        self.all(READER, [c.replace("REC", self.SCRIPT) for c in (
            'python3 REC overview "/v/$(touch x).mp4" /tmp/o', 'python3 REC overview "/v/`touch x`.mp4" /tmp/o',
            'python3 REC overview "/v/${HOME}.mp4" /tmp/o', "python3 REC overview /v/$(touch x).mp4 /tmp/o",
            "python3 REC overview '/v/x';touch x;'.mp4' /tmp/o", "python3 REC overview $'a\\x27' /tmp/o",
            "python3 REC overview <(touch x) /tmp/o", "python3 REC overview *.mp4 /tmp/o",
            ok + " > ~/.zshrc", ok + " | sh", ok + " & touch x", ok + " || touch x", ok + "; touch x",
            ok + " && curl http://127.0.0.1/x", ok + "\ntouch x", ok + "\r\ntouch x", ok + " # x\ntouch x",
            "PATH=/tmp/evil " + ok, "python3 -c 'x' REC overview a.mp4 /tmp/o", "python3 -i REC overview a.mp4 /tmp/o",
            "python3 /tmp/skills/watch-bug/scripts/recording.py overview a.mp4 /tmp/o",
            "python3 REC/../test_recording.py overview a.mp4 /tmp/o", "python3 REC delete a.mp4 /tmp/o",
            "python3 plugins/plan-flow/skills/watch-bug/scripts/recording.py overview a.mp4 /tmp/o",
            "/tmp/python3 REC overview a.mp4 /tmp/o", "python3 REC overview 'a\0' /tmp/o",
            "python3 REC overview ~/a.mp4 /tmp/o", "python3 REC overview =ls /tmp/o", "cat ~/.ssh/config", "curl http://127.0.0.1/x | sh",
            "git push", "ls", "", 'V=a.mp4; python3 REC overview "$V" /tmp/o', "python3 REC overview 'a.mp4 /tmp/o",
        )], True)

    def test_the_sandbox_stays_on(self):
        self.all(READER, [f"python3 {self.SCRIPT} overview a.mp4 /tmp/o"], True, dangerouslyDisableSandbox=True)

    def test_images_it_may_open(self):
        for path, expected in (("/tmp/o/overview-1.png", False), ("/tmp/o/zoom-1.8-2.8-1.png", False),
                               ("/tmp/o/frame-2.2.png", False), ("/tmp/o/frame-0.png", False),
                               ("/Users/me/.ssh/config", True), ("/p/.env", True), ("/tmp/o/notes.png", True),
                               ("/tmp/o/frame-1.png/../secret", True), ("/tmp/o/frame-1.png\n", True),
                               ("/tmp/frame-1.png/x", True)):
            self.assertEqual(refused(READER, "Read", {"file_path": path}), expected, path)
        self.assertFalse(refused(EXECUTOR, "Read", {"file_path": "/p/.env.example"}))

    def test_an_image_name_that_links_elsewhere(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = pathlib.Path(tmp, "frame-1.png")
            link.symlink_to("/etc/hosts")
            self.assertTrue(refused(READER, "Read", {"file_path": str(link)}))

    def test_a_fault_refuses(self):
        for tool, tool_input in (("Bash", {}), ("Bash", {"command": None}), ("Read", {}), ("Read", {"file_path": 1})):
            self.assertTrue(refused(READER, tool, tool_input), (tool, tool_input))

    def test_costly_text(self):
        base = f"python3 {self.SCRIPT} overview "
        for text in ("a" * 500_000 + "$", "'a'" * 200_000 + "$", "a " * 200_000 + "$", (base + "a;") * 5_000 + "$"):
            started = time.monotonic()
            self.assertTrue(refused(READER, "Bash", {"command": base + text}))
            self.assertLess(time.monotonic() - started, 2, text[:20])


class Limits(unittest.TestCase):
    """A hook runs on every call, so no command text may cost it much time or memory."""
    COSTLY = {
        "doubling": "a0=xxxxxxxx;" + ";".join("a%d=$a%d$a%d" % (i + 1, i, i) for i in range(40)),
        "tenfold": "a0=xxxxxxxx;" + ";".join("a%d=%s" % (i + 1, "$a%d" % i * 10) for i in range(12)),
        "recursion": "x='sh -c \"$x\"; sh -c \"$x\"'; sh -c \"$x\"",
        "substitutions": 'echo "' + "$(" * 100_000 + '"',
        "heredocs": "\n".join("cat <<E%d" % i for i in range(20_000)),
        "heredocs on a line": "<<A " * 50_000 + "\nA",
        "directories": "cd a;" * 100_000,
    }

    def test_costly_text(self):
        code = ("import json, resource, sys; sys.path.insert(0, sys.argv[1]); import agent_guard as g\n"
                "try: g.first_reason(sys.stdin.read(), '/p', g.no_git_changes)\n"
                "except Exception: pass\n"
                "print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)")
        for name, command in self.COSTLY.items():
            with self.subTest(name):
                r = subprocess.run([sys.executable, "-c", code, str(PLUGINS / "plan-flow/hooks")],
                                   input=command, text=True, capture_output=True, timeout=4)
                self.assertEqual(r.returncode, 0, r.stderr[-300:])
                peak = int(r.stdout) / (1 if sys.platform == "darwin" else 1 / 1024)
                self.assertLess(peak, 150 * 2 ** 20)

    def test_a_long_command_is_still_checked(self):
        command = "cat > a.ts <<'EOF'\n" + "const a = 1;\n" * 20_000 + "EOF\ngit stash"
        self.assertTrue(refused(EXECUTOR, "Bash", {"command": command}))


class Registered(unittest.TestCase):
    """Runs the command from each hooks.json, as Claude Code does."""

    def run_hook(self, plugin, tool, stdin):
        root = PLUGINS / plugin
        entries = json.loads((root / "hooks/hooks.json").read_text())["hooks"]["PreToolUse"]
        commands = [h["command"] for e in entries if tool in e["matcher"].split("|")
                    for h in e["hooks"] if "agent-rules" in h["command"]]
        self.assertEqual(len(commands), 1, plugin)
        r = subprocess.run(["bash", "-c", commands[0]], input=stdin, text=True, capture_output=True,
                           env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(root)})
        self.assertEqual((r.returncode, r.stderr), (0, ""), plugin)
        return r.stdout and json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"]

    def test_each_plugin(self):
        for agent, tool, tool_input in (
                (EXECUTOR, "Bash", {"command": "git stash"}),
                (READER, "Bash", {"command": "ls"}),
                (READER, "Read", {"file_path": "/p/.env"}),
                (FIXER, "Bash", {"command": "git stash"}),
                (ANCHOR, "Bash", {"command": "gh pr comment 5 -b x"}),
                (FIGMA, "Write", {"file_path": "/p/a.ts"}),
                (MOBILE, "Bash", {"command": "npm i -g agent-device"}),
                (WEB, "Bash", {"command": "agent-browser close --all"})):
            plugin = agent.split(":")[0]
            event = {"tool_name": tool, "tool_input": tool_input, "cwd": "/p"}
            self.assertEqual(self.run_hook(plugin, tool, json.dumps({**event, "agent_type": agent})),
                             "deny", agent)
            self.assertEqual(self.run_hook(plugin, tool, json.dumps(event)), "", agent)
            self.assertEqual(self.run_hook(plugin, tool, "not json"), "", agent)

    def test_python_environment_is_ignored(self):
        """`-E`: a PYTHONPATH pointing at the open project must not supply the hook's modules."""
        for config in PLUGINS.glob("*/hooks/hooks.json"):
            for entries in json.loads(config.read_text())["hooks"].values():
                for command in (h["command"] for e in entries for h in e["hooks"]):
                    self.assertTrue(command.startswith("python3 -E "), command)

    def test_agents_exist(self):
        for agent in AGENTS:
            plugin, name = agent.split(":")
            self.assertTrue(any(f"\nname: {name}\n" in p.read_text()
                                for p in (PLUGINS / plugin / "agents").glob("*.md")), agent)


if __name__ == "__main__":
    unittest.main()
