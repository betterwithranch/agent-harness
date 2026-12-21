# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds one hook set today: the review gate.

## Review gate

Denies `git push` in Bash until `/code-review` and `/pr-review` have each been run in the
session.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- `python3` 3.10 or later on `PATH`.
- The `code-review` and `pr-review` skills available in the session.

### Configuration

`review_gate/config.json` holds:

- `required_skills`: the skills that must run before a push.
- `max_runs`: the number of runs after which Claude is told to stop running a skill.

### Behavior and limits

- A skill counts as run when it is invoked. The gate doesn't check whether its findings
  were fixed.
- `max_runs` is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.
- Only `git push` through the Bash tool is gated. A push made another way, such as
  through `bash -c`, a full path to git, an alias or a script, is not caught.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until both reviews are run.

## Development

```shell
uv run --no-project --with pytest pytest
```
