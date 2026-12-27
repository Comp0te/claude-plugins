
When you run out of grounding work and the agents are still going, wait for them. Their completions arrive on their own, so never poll: not the task list, not the tasks directory, not the output files, and not with a series of short sleeps. Every such check is a turn that re-reads a 150–250k context.

- **In the session the user started:** say in one line which agents you are still waiting for, and end the turn. The next report wakes you. If others are still out when it arrives, take what it gives you and end the turn again.
- **Where ending the turn would end the run** — you are yourself a subagent, or this is a non-interactive run: block in the foreground with one long wait, `perl -e 'sleep <n>'` with a matching tool timeout, as the only tool call of its turn. An arriving report cuts the wait short, so size it to the slowest agent and do not step it down. The interrupted call moves to the background and its timer keeps running: stop it with `TaskStop`, by the ID its result gives, before you wait again or finish, or it wakes you later for nothing. Then wait again if others are still out.

Do **not** background a sleep. It returns the turn at once, so it waits zero seconds and costs a full turn.
