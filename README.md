# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds one hook set today: the review gate.

## Review gate

Denies `git push` in Bash until `/code-review`, `/simplify` and `/pr-review` have reviewed
the changes being pushed.

A push is allowed when both are true:

- Each required skill has run on the repository's changes, in the configured order.
- Every changed file has content that one of those runs saw when it started. A file edited
  after the last review, including by that review, needs another run.

"Changes" are what differs from where the branch left the remote's default branch, both as
committed and in the working tree, including untracked files that aren't ignored, so a file
left out of the commit still needs a review. Reviewed changes can be committed afterwards
without running a review again.

When the gate asks for `/code-review`, it asks for `--max-findings all`, so that the list of
findings isn't cut short. `/code-review` keeps that choice for later runs until it is passed
`--max-findings default`.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- `git` on `PATH`.
- The `code-review`, `simplify` and `pr-review` skills available in the session.

### Configuration

Set these with `/plugin configure agent-harness@betterwithranch`:

- `required_skills`: the skills that must review the changes before a push, in order.
  Defaults to `code-review`, `simplify` and `pr-review`. If you have set this option
  before, add `simplify` to it.
- `max_runs`: the number of runs on the same changed files after which Claude is told to
  stop running a skill. Defaults to 3.

### Behavior and limits

- The gate records the changes present when a skill starts. It doesn't check what the
  skill read, or whether its findings were fixed.
- A run with no changes, or from outside a git repository, doesn't count.
- A run counts once the skill is requested, even if it is then rejected or fails to load.
- A run counts toward a later push that changes any file the run saw.
- `max_runs` is advisory. Further runs aren't blocked. When every required skill has reached
  it and changes are still unreviewed, the push stays denied and Claude is told to tell you.
- The gate checks the checked-out branch of the repository that `cd` and `git -C` in the
  command point to, without regard to subshells. Pushing another branch still checks the
  checked-out one.
- When the gate's own hook fails, for example because `python3` is missing or the review
  log is corrupt, pushes are denied. So are other git commands that contain `push`, such
  as `git log --grep push`.
- Only `git push` through the Bash tool is gated. A push made another way, such as
  through `bash -c`, a here-document, a full path to git, an alias or a script, is not
  caught.

### Resetting the reviews

Reviews are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets the run
counts, and blocks pushes again until the reviews are run.

## Development

```shell
uv run --no-project --with pytest pytest
```
