# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds one hook set, the review gate, and one skill, `pr-review`.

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
- The `code-review` skill available in the session. `pr-review` ships with this plugin.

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
- When the gate's own hook fails, for example because `python3` is missing or the run
  counts file is corrupt, pushes are denied. So are other git commands that contain
  `push`, such as `git log --grep push`.
- Only `git push` through the Bash tool is gated. A push made another way, such as
  through `bash -c`, a full path to git, an alias or a script, is not caught.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until both reviews are run.

## PR review

`/pr-review [pr-number]` reviews a pull request, or the current branch's, against its base
branch for framework misuse, reinvented functionality, speculative code, poorly structured
code and tests, and comments that narrate code.

It needs `git` and a signed-in GitHub CLI (`gh`). Remotes must name the repository's GitHub
host: SSH host aliases and `ssh.github.com` aren't recognised. `gh` picks the repository
from the `upstream`, `github` or `origin` remote, in that order, so a fork clone needs
`upstream` to find PRs on the parent. For GitHub Enterprise, set `GH_HOST`.

## Development

```shell
# The tests need git and jq.
uv run --no-project --with pytest pytest
```

`evals/` holds the `pr-review` cases. They are billed model runs, and on Linux need
`bubblewrap` and `socat`:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet
```
