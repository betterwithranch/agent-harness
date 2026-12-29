# Review gate

A git `pre-push` hook blocks a push until every required skill has been run in the session
on the tip of each branch or tag being pushed. A tip needs no run of its own when the
remote-tracking branches already have it or another pushed tip contains it.
At session start the plugin adds the hook to the git configuration of the session's shell
commands, through `GIT_CONFIG_*` variables, so no git config file is changed. In a session
where that did not happen, such as when the plugin was installed after the session started,
every prompt is blocked until `/clear` or a new session.

Each time a required skill runs, Claude is told that every finding is either fixed, or
reported to you as skipped with the reason.

## Configuration

The [required skills](../README.md#requirements) and the cap of 3 runs are constants in
`src/review_policy/`.

## Behavior and limits

- A run counts for the commit checked out in the session's working directory when the skill
  is tracked. A new commit, including a fix or a merge, needs the skills run again. Changes
  that were uncommitted during a run count as unreviewed once committed.
- A run made where no commit is checked out, such as in a directory that holds several
  repositories, counts for none. `cd` into the checkout being pushed first.
- A run given a branch, PR or path to review still counts for the checked-out commit.
- A skill that has run 3 times is no longer required to have seen the pushed commit.
- A skill counts as run when it is invoked. Nothing checks that its findings were fixed or
  reported.
- The run cap is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.
- A push to a local directory, or one made by a test suite, is checked like any other.
- A command that drops or overwrites the `GIT_CONFIG_*` variables pushes unchecked.
- The git version is read with the hook's `PATH`. A shell that finds an older git pushes
  unchecked.
- Disabling the plugin needs a new session.

## Resetting the count

Runs and their commits are stored per session in
`${CLAUDE_PLUGIN_DATA}/skill-runs/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until every required skill is run again.
