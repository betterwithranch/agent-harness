# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds a check that git runs before a push from a Claude session: the review gate.

## Push checks

At the start of a session the plugin adds a `pre-push` hook to the git configuration of the
session's shell commands, through `GIT_CONFIG_*` variables. No repository or git config file
is changed, a repository's own hooks still run, and a push from your own terminal isn't
checked. Git runs the hook however the push is written.

A push to a local directory or a `file://` URL publishes nothing and isn't checked.

### Review gate

Stops a push until `/code-review` and `/pr-review` have each been run in the session.

### Setup

In a session where the check wasn't set up, git would push unchecked, so a `PreToolUse` hook
denies every command that mentions `push` or `send-pack`, or runs `gh` with `create` or `new`,
and says how to fix it. That includes harmless ones such as `grep push`. If the hook itself fails
to run, every Bash command is denied.

With git older than 2.54, the session is set up to refuse every push instead. That setting,
`core.hooksPath`, also stops repositories' own git hooks from running until git is upgraded.
You are told what is missing and how to fix it, when the session starts and when a push is
refused: the plugin sends a `systemMessage` and asks Claude to pass it on. Whether the
`systemMessage` itself shows in claude.ai cloud sessions hasn't been confirmed.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- git 2.54 or later.
- The `code-review` and `pr-review` skills available in the session.

For a claude.ai cloud environment (Ubuntu 24.04), paste the commands from
[`scripts/install-prerequisites.sh`](scripts/install-prerequisites.sh) into its setup script.

### Configuration

Set these with `/plugin configure agent-harness@betterwithranch`:

- `required_skills`: the skills that must run before a push. Defaults to `code-review` and
  `pr-review`.
- `max_runs`: the number of runs after which Claude is told to stop running a skill.
  Defaults to 3.

### Behavior and limits

- A skill counts as run when it is invoked. The gate doesn't check whether its findings
  were fixed.
- `max_runs` is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.

The check is not a security boundary:

- A command can skip a git hook, for example with `git push --no-verify`.
- A push that doesn't go through this git configuration isn't checked: one made through an
  API, by a tool that isn't run from Bash, or by another git library.
- If an older git comes before 2.54 on a command's `PATH` after the session starts, that push
  isn't checked.
- A repository's own `pre-push` hook still runs when the check refuses a push. With Git LFS,
  that hook uploads the large files anyway.
- A push that only deletes a branch or tag needs no review.
- Git older than 2.9 has no `core.hooksPath`, so pushes aren't refused there.
- Settings changed during a session reach the push check at the next command that mentions a
  push.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also stops pushes again until both reviews are run.

## Development

The tests need git 2.54 or later.

```shell
uv run --no-project --with pytest pytest
```
