# Agent automation audit

The audit tells you whether coding agents can work on a repository without someone watching:
whether they can prove their work, whether it is reviewed before it is pushed, and whether they
start with what they need. It comes with the agent-harness plugin as the
`agent-harness:agent-automation-audit` skill.

To run it, ask Claude to "audit this repo's agent setup".

## What it checks

| Check | It holds when |
| --- | --- |
| Verify skill and script | A skill tells the agent to run a script that starts the app, tries it and fails if it is broken |
| Review gate on push | A hook blocks `git push` until the code has been reviewed |
| Hooks load | The repository's hooks run in the sessions that start on it |
| Lean `CLAUDE.md` | The file holds only what Claude can't work out from the repository |
| Local secrets reach worktrees | Files such as `.env` are copied into new worktrees |
| Draft pull requests | Agents open them as drafts, and costly CI jobs skip drafts |

The exact expectations are in the [skill](../skills/agent-automation-audit/SKILL.md).

## What you get back

A table with all six checks. Each is marked `holds`, `gap` (it falls short) or `n/a` (there is
nothing to check, such as no app in a documentation repository), with the file or command that
shows it. Claude then takes you through the gaps one at a time, and you choose whether to fix
each one.

## What it runs on your machine

- **Your git `pre-push` hooks run for real**, as they would on the first push of a new branch.
  Nothing is pushed by git, but a hook that runs tests runs them, and a hook that uploads files,
  such as Git LFS, uploads them.
- **Your verify script runs** in a temporary git worktree, where Claude also breaks the app on
  purpose to see the script fail. Your own checkout is not changed.

## How it works

A script, [`src/report_repository_facts.py`](../src/report_repository_facts.py), collects the
facts that have one right answer. Claude reads them and judges everything else. You can run the
script from the root of any repository to see what Claude is given:

```shell
python3 <path to agent-harness>/src/report_repository_facts.py
```

It prints JSON with these fields:

| Field | What it holds |
| --- | --- |
| `git_push_hooks.turned_on` | The `pre-push` hooks git would run |
| `git_push_hooks.turned_off` | The `pre-push` hooks that are set up but disabled. These are not run |
| `git_push_hooks.blocks` | Whether the hooks stopped the trial push |
| `git_push_hooks.output` | What the hooks printed |
| `git_push_hooks.asks_for_reviews` | Whether they stopped the push and named `/code-review`, `/pr-review` and `/simplify` |
| `declared_hooks` | Each `.claude/settings.json` file that sets up hooks, and the events they run on |
| `uncopied_ignored_paths` | Ignored files and folders that `.worktreeinclude` doesn't copy |

`asks_for_reviews` looks only for those three names, so Claude still judges whether a
repository's own convention skills are required and whether the number of review rounds is
capped. A gate built as a Claude Code `PreToolUse` hook is left to Claude too, because which of
those run depends on the session.

## Testing a change

`pytest` tests the script. Eval cases test what Claude does with the skill: each one builds a
small made-up repository, asks for an audit and grades the answer. Run them from the root of
agent-harness:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet --ablation none --runs 3 --case 'audit-*'
```

This costs a few dollars. The plugin's [requirements](../README.md#requirements) apply, and on
Linux you also need `bubblewrap` and `socat`.

The eval runner turns git hooks off, so in an eval the audit sees agent-harness's own push hooks
as disabled.
