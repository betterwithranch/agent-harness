# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds two hook sets: the review gate and repository hooks.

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

## Repository hooks

A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`
([docs](https://code.claude.com/docs/en/claude-projects)). This runs them, for the
repository the thread is changing.

| Event | What runs |
| --- | --- |
| `Edit`, `Write`, `MultiEdit`, `NotebookEdit` | The `PostToolUse` hooks of the repository holding the file. On the first edit there, its `SessionStart` hooks run first. |
| `Stop`, `SubagentStop` | The hooks of each repository with uncommitted changes or commits not on its default branch. |

Each hook runs from its repository, with `CLAUDE_PROJECT_DIR` set to it.

### Which repositories

Installing the plugin turns it on in cloud sessions (`CLAUDE_CODE_REMOTE`). It runs hooks
for the repositories the session was given:

- those checked out when the session starts
- those attached later and registered with `register_repo_root`, including one attached
  only to be read

A repository cloned during the session, such as an open-source project cloned to read,
runs no hooks. In a cloud session that isn't a project thread, the repository the session
started in is skipped, because Claude Code loads its hooks itself.

Whatever tools the hooks call must be installed by the environment.

### Security

These hooks run with no trust prompt, with the environment's variables and credentials.
Hook entries are read from the default branch. The scripts those entries call are read
from the working tree, so a checked-out branch, or the agent, can change what they do.
Checking out a pull request from a fork in one of the session's repositories runs that
contributor's code at the next stop. The list of repositories is a file the agent can
write to, so it guards against accidents, not against the agent.

### Limits

- Only `SessionStart`, `PostToolUse`, `Stop` and `SubagentStop` command hooks run.
  Handlers of other types, or with `if`, `async` or `asyncRewake`, are reported and not run.
- Hooks declared by a repository's plugins (`enabledPlugins`) don't run.
- A file changed through Bash runs no `PostToolUse` hook. The `Stop` hooks still run.
- Hooks run one after another, not in parallel. One event's hooks share 29 minutes, and
  hooks left over are reported as not run.
- The default branch is `origin/HEAD`, or else `main` or `master`. With none of them, the
  repository's hooks are reported as not run.
- Failed `SessionStart` hooks run again at the next edit or stop.
- `CLAUDE_ENV_FILE` isn't provided to `SessionStart` hooks.
- A handler's `onFailure` is ignored: a failed hook is reported and doesn't block.
- Linux and macOS only.
- A repository attached mid-session runs no hooks until `register_repo_root` is called for it.
- Project threads are detected with `CLAUDE_CODE_PROJECTS_SESSION`, which is not documented.

## Development

```shell
uv run --no-project --with pytest pytest
```
