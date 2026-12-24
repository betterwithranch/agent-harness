# Agent automation audit

The `agent-harness:agent-automation-audit` skill audits whether coding agents can work on a
repo and verify their own work. It reports all six items, then hands the gaps to the
`agent-harness:walk-through` skill.

## Evals

Each eval case's `scaffold.sh` writes a small invented repo:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet --ablation none
```

The plugin's [requirements](../README.md#requirements) apply to eval runs. On Linux, the `Bash`
grant also needs `bubblewrap` and `socat`.
