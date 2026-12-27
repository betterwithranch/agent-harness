# Review gate

Claude can't push code until `/code-review`, `/pr-review` and `/simplify` have each run in the
session. A push that comes too early is blocked with a message naming the skills still to run.

Each time one of them runs, Claude is told to either fix every finding, or tell you which ones
it skipped and why.

The gate applies to pushes made by the session's shell commands, not to pushes from your own
terminal.

## If every prompt is blocked

The gate is set up when a session starts. If you install the plugin during a session, every prompt is blocked until you run `/clear` or start a new session.

## What it doesn't enforce

- A skill counts as run as soon as it starts. Nothing checks that its findings were fixed or
  reported.
- From a skill's third run on, Claude is told not to run it again, but nothing stops it.
- A command that removes or overwrites the `GIT_CONFIG_*` environment variables pushes
  unchecked.
- A shell that finds a git older than 2.54 pushes unchecked.

Pushes to a local directory and pushes made by a test suite are checked like any other.

Claude is also stopped from skipping git hooks with a flag, but
[not in every command form](no-verify-block.md#what-gets-through).

## Turning it off

Disable the plugin, then start a new session.

## Resetting the run limit

The session's run counts are in `${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`.
Deleting that file starts the counts again, so pushes are blocked until all three skills have
run again.

## How it works

At session start, the plugin adds a git `pre-push` hook to the session's shell commands
through `GIT_CONFIG_*` environment variables, so no git config file is changed. The list of
required skills and the limit of three runs are constants in `src/review_policy/`.
