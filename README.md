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
| `Edit`, `Write`, `NotebookEdit` | The `PostToolUse` hooks of the repository holding the file. On the first edit there, its `SessionStart` hooks run first. |
| `Stop`, `SubagentStop` | The hooks of each repository with uncommitted changes or commits not on its default branch. |

Each hook runs from its repository, with `CLAUDE_PROJECT_DIR` set to it.

### When it runs

Installing the plugin turns it on in cloud sessions (`CLAUDE_CODE_REMOTE`). Hooks run from
the repository the thread started in, or the repositories directly inside its start directory,
and their worktrees, with no trust prompt. A submodule or a clone nested deeper runs none.
In a cloud session that isn't a project thread, the repository the session started in is
skipped, because Claude Code loads its hooks itself. For its linked worktrees, this plugin runs
only the `Stop` and `SubagentStop` hooks, plus `SessionStart` hooks before the first of those. In a worktree
Claude entered with `EnterWorktree`, Claude Code runs the `Stop` and
`SubagentStop` hooks there too, so they run twice.

Hook entries are read from the default branch, and the scripts they call from the checked-out
branch. Whatever tools the hooks call must be installed by the environment.

### Limits

- Only `SessionStart`, `PostToolUse`, `Stop` and `SubagentStop` command hooks run.
  Handlers of other types, or with `if`, `async` or `asyncRewake`, are reported and not run.
- Hooks declared by a repository's plugins (`enabledPlugins`) don't run.
- A file changed through Bash runs no `PostToolUse` hook. The `Stop` hooks still run.
- Hooks run one after another, not in parallel. One event's hooks share 29 minutes, and
  hooks left over are reported as not run.
- The default branch is `origin/HEAD`, or else `main` or `master`. With none of them, the
  repository's hooks are reported as not run.
- A subagent's edit doesn't receive `SessionStart` context. It waits for the main agent's next edit.
- `SessionStart` hooks run as for a `startup` source, so those that match only `resume`, `clear`
  or `compact` never run.
- A failed `SessionStart` hook runs again at the next edit or stop.
- When `SessionStart` hooks first run at a stop, their context is passed on at the next edit
  in that repository.
- A background process a hook starts should redirect its output, which otherwise uses disk
  space until the process ends.
- `CLAUDE_ENV_FILE` isn't provided to `SessionStart` hooks.
- A handler's `onFailure` is ignored: a failed hook is reported and doesn't block.
- Linux and macOS only.
- Project threads are detected with `CLAUDE_CODE_PROJECTS_SESSION`, which is not documented.

## Development

```shell
uv run --no-project --with pytest pytest
```
