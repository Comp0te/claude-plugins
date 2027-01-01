**Waiting.** Reports arrive on their own; never poll the task list or output files, and never sleep in short steps or in the background.

- In the session the user started: say in one line which agents are still out and end the turn.
- Where ending the turn would end the run (you are a subagent, or the run is non-interactive): dispatch with `run_in_background: false`, all in one message, and the same for every later agent this command sends to the background. Only if a result says the agent went to the background anyway, block with one long `perl -e 'sleep <n>'`, sized to the slowest agent and with a matching tool timeout, as the only call of its turn. When a report cuts it short, stop the leftover timer with `TaskStop` before waiting again or finishing.
