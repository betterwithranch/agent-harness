# Walk-through

Ask Claude to walk through a list, such as review findings, recommendations or tasks, and it
takes one item at a time. You can also run `/agent-harness:walk-through`. If there's no list
to work from, Claude asks for one.

For each item, Claude shows where you are in the list, the details and what it recommends.
Then you choose:

- **fix**: Claude makes the change and moves to the next item.
- **skip**: Claude moves on without changing anything.
- **stop**: the walk-through ends.

Pick a button if Claude shows them, or type the word. You can also ask a question about the
item first. When you stop, or finish the last item, Claude summarizes what was reviewed and
changed.

Waiting for your choice is an instruction to Claude, so nothing enforces it.

When Claude Code's task list is available, each item appears on it as a task. Stopping removes
the ones you didn't review.

## Testing the skill

This section is for people changing the plugin. The eval cases are in `evals/walk-through/`.
Running them makes billed model calls, and on Linux needs `bubblewrap` and `socat`:

```shell
claude plugin eval . --scaffold --allow-tools Edit Write Bash -j 4
```

Cases that start partway through a walk-through hold a copy of `SKILL.md` in their
`history.jsonl`. `tests/test_eval_histories.py` fails when a copy differs from the skill.
