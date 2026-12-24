# Walk-through

The `agent-harness:walk-through` skill takes a list of findings, recommendations or tasks
one item at a time. For each it shows the details and a recommendation, and offers to fix it,
skip it or stop. A plain reply such as `fix` or `skip` is enough. Stopping, or finishing the
last item, ends with a summary.

## Behavior and limits

- With no list to take, it asks for one.
- Acting only after you decide is an instruction to Claude, so nothing enforces it.
- The choices are buttons when the session has a tool for them, and text otherwise.
- Items are tracked as tasks when `TaskCreate` is available. Stopping marks the unreviewed
  ones `deleted`.

## Evals

The cases are in `evals/walk-through/`. Running them makes billed model calls, and on Linux
needs `bubblewrap` and `socat`:

```shell
claude plugin eval . --scaffold --allow-tools Edit Write Bash -j 4
```

Cases that start partway through a walk-through hold a copy of `SKILL.md` in their
`history.jsonl`. `tests/test_eval_histories.py` fails when a copy differs from the skill.
