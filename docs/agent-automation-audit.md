# Agent automation audit

The `agent-harness:agent-automation-audit` skill audits whether coding agents can work on a
repo and verify their own work. It reports all six items, then hands the gaps to the
`agent-harness:walk-through` skill.

## What a script decides

`src/audit_repository.py` reports these, and the model judges the rest:

- The git `pre-push` hooks: `blocks`, `passes`, `turned_off` or `missing`, with the hooks turned
  on and off. It runs them as a first push to `origin`, in a session with no reviews, and pushes
  nothing. A hook that runs a test suite runs it.
- The `.claude/settings.json` files that declare hooks, and their events.
- The ignored files that `.worktreeinclude` doesn't copy.

## Limits

- A gate made with a `PreToolUse` hook is judged by the model, because which hooks run for a
  push depends on enabled plugins, matchers and `if` conditions.
- The verify skill, `CLAUDE.md` contents and draft PRs are judged by the model.

## Evals

The evals grade only what the model judges. `pytest` covers the script. Each eval case's
`scaffold.sh` writes a small invented repo:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet --ablation none
```

The plugin's [requirements](../README.md#requirements) apply to eval runs. On Linux, the `Bash`
grant also needs `bubblewrap` and `socat`.
