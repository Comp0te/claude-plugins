**The local gate** needs a runnable checkout: use the environment ladder of section 3. Capture the real exit status:

```bash
set -o pipefail
<the repo's own check/test gate command> 2>&1 | tee <scratch>/gate.log | tail -40
echo "GATE EXIT=$?"
```

Use `$?` with `pipefail`, never `PIPESTATUS`, which is empty in zsh. If you split the gate into sub-steps, each needs its own `pipefail` and its own `$?` read immediately. Empty output is "no diagnostics printed", never "exit 0"; an empty status is "status not captured", never green. An environment artifact (a runner that needs a flag, missing dependencies or native modules) may be named and re-run past; any other red is the result.
