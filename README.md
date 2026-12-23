# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds two hook sets: the review gate and repository stop hooks.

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

## Repository stop hooks

A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`
([docs](https://code.claude.com/docs/en/claude-projects)). When Claude stops in a cloud
session, this runs the `Stop` hooks of each repository that has uncommitted changes or
commits not on its default branch. A hook that exits 2 or returns `"decision": "block"`
sends the agent back to work.

- Each `SessionStart` hook that matches `startup` runs first, until it has succeeded once in
  the session.
- Hooks are read from the default branch. The scripts they call are the checked-out ones,
  and they run with no trust prompt.
- Repositories are those directly inside the session's start directory, or the start
  directory itself in a project thread. Project threads are detected with
  `CLAUDE_CODE_PROJECTS_SESSION`, which is not documented.

### Limits

- Not run: other events, hook types other than `command`, hooks with `args`, `async` or
  a shell other than `bash`, hooks declared by a repository's plugins, and linked worktrees.
- A linked worktree inside a checkout counts as a change to it.
- A `SessionStart` hook's output is not given to Claude, and `continue: false` is ignored.
- Hooks get no `CLAUDE_ENV_FILE` and not the settings' `env`.
- Hooks run one after another and share 29 minutes. Hooks left over are reported as not run.
- A repository cloned again in the same session is not set up again.
- A background process a hook starts should redirect its output, which otherwise uses disk
  space until the process ends.
- In a project thread that starts inside a repository, other repositories are not checked.

## Development

```shell
uv run --no-project --with pytest pytest
```
