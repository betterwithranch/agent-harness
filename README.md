# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds two hook sets: the review gate and hook forwarding.

## Review gate

Denies `git push` in Bash until `/code-review` and `/pr-review` have each been run in the
session.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- The `code-review` and `pr-review` skills available in the session.

### Configuration

The required skills, `code-review` and `pr-review`, and the cap of 3 runs are constants in
`src/review_policy/`. The push check still reads the plugin's `required_skills` and `max_runs`
settings, but the run tracker doesn't, so leave them at their defaults.

### Behavior and limits

- A skill counts as run when it is invoked. The gate doesn't check whether its findings
  were fixed.
- The run cap is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.
- When the gate's own hook fails, for example because `python3` is missing or the run
  counts file is corrupt, pushes are denied. So are other git commands that contain
  `push`, such as `git log --grep push`.
- Only `git push` through the Bash tool is gated. A push made another way, such as
  through `bash -c`, a full path to git, an alias or a script, is not caught.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until both reviews are run.

## Hook forwarding

A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`
([docs](https://code.claude.com/docs/en/claude-projects)). In a cloud session, this forwards
the `Stop` event to each repository's `Stop` command hooks. A hook that exits 2 or returns
`"decision": "block"` sends the agent back to work, and so does a crash while forwarding. A
hook's `systemMessage` is passed back.

The hooks and their settings come from the checked-out branch and run with no trust prompt.
They run at every stop, whether or not anything changed. Matchers and every other hook field
are ignored, and nothing else a hook prints is passed back.

## Development

```shell
uv run --no-project --with pytest pytest
```
