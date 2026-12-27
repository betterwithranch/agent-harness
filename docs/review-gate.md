# Review gate

The review gate stops Claude from pushing code until `/code-review`, `/pr-review` and
`/simplify` have each run in the session. A push that comes too early is blocked with a message
naming the skills still to run.

Each time one of them runs, Claude is told to either fix every finding, or tell you which ones
it skipped and why.

The gate applies to pushes made from inside the session, not to pushes from your own terminal.

## If every prompt is blocked

The gate is set up when a session starts. If you install the plugin during a
session, every prompt is blocked until you run `/clear` or start a new session.

## What it doesn't enforce

- A skill counts as run as soon as it starts. Nothing checks that its findings were fixed or
  reported.
- From a skill's third run on, Claude is told not to run it again, but nothing stops it.
- A command that removes or overwrites the `GIT_CONFIG_*` environment variables, which is how
  the gate reaches git, pushes unchecked.
- A command that runs a git older than 2.54, for example one found first on a changed `PATH`,
  pushes unchecked.
- Claude is stopped from skipping the gate with `--no-verify`, but
  [not in every command form](no-verify-block.md#what-gets-through).

Pushes to a local directory and pushes made by a test suite are checked like any other.

## Turning it off

Disable the plugin, then start a new session.

## Resetting the run limit

After a skill's third run, Claude is told not to run it again. To start the counts over, delete
`review-gate/<session_id>.json` in the plugin's data folder, which is normally
`~/.claude/plugins/data/agent-harness-betterwithranch/`. Pushes are then blocked until all
three skills have run again.

## How it works

At session start, the plugin adds a git `pre-push` hook to the session's shell commands
through `GIT_CONFIG_*` environment variables, so no git config file is changed. The list of
required skills and the limit of three runs are constants in `src/review_policy/`.
