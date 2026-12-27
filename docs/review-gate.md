# Review gate

The review gate stops Claude from pushing code until `/code-review`, `/pr-review` and
`/simplify` have each run in the session. A push that comes too early is blocked with a message
naming the skills still to run.

Each time one of them runs, Claude is told to either fix every finding, or tell you which ones
it skipped and why. After a skill's third run, Claude is also told not to run it again.

The gate applies to pushes made from inside the session, including pushes to a local directory
and pushes made by a test suite. Pushes from your own terminal aren't checked.

## What it doesn't enforce

- A skill counts as run as soon as it starts. Nothing checks that its findings were fixed or
  reported.
- Nothing stops a skill from running a fourth time.
- The gate reaches git through `GIT_CONFIG_*` environment variables, so a command that removes
  or overwrites them pushes unchecked.
- A command that runs a git older than 2.54, for example one found first on a changed `PATH`,
  pushes unchecked.
- Claude is stopped from skipping the gate with `--no-verify`, but
  [not in every command form](no-verify-block.md#what-gets-through).

## Turning it off

Disable the plugin, then start a new session.

## Resetting the run counts

To start the counts over, delete the files in `review-gate/` in the plugin's data folder,
normally `~/.claude/plugins/data/agent-harness-betterwithranch/`. This resets every session,
and pushes are blocked until all three skills have run again.

## How it works

At session start, the plugin adds a git `pre-push` hook that applies to the commands Claude
runs. It does this through environment variables, so no git config file is changed. The
required skills and the limit of three runs can't be configured.
