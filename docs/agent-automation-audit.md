# Agent automation audit

The audit tells you whether coding agents can work on a repository without someone watching:
whether they can prove their work, whether it is reviewed before it is pushed, and whether they
start with what they need. It comes with the agent-harness plugin as the
`agent-harness:agent-automation-audit` skill.

To run it, ask Claude to "audit this repo's agent setup".

## What it checks

| Check | It passes when |
| --- | --- |
| Verify skill and script | A skill tells the agent to run a script that starts the app, tries it and fails if it is broken |
| Review gate on push | Something blocks `git push` until the code has been reviewed |
| Hooks load | The repository's [hooks](https://code.claude.com/docs/en/hooks) run in the sessions that work on it |
| Lean `CLAUDE.md` | The file holds only what Claude can't work out from the repository |
| Local secrets reach worktrees | Files such as `.env` are copied into new [git worktrees](https://git-scm.com/docs/git-worktree) |
| Draft pull requests | Agents open them as drafts, and costly CI jobs skip drafts |

The exact expectations are in the [skill](../skills/agent-automation-audit/SKILL.md).

## What you get back

A table with all six checks. Each one is marked:

- `holds`: it passes.
- `gap`: it falls short.
- `n/a`: there is nothing to check, such as no app in a documentation repository.

Each row also names the file or command that shows the result. Claude then takes you through the
gaps one at a time, and you choose whether to fix each one.

## What it runs on your machine

- **Your push hooks run for real.** These are the scripts git runs before a push. The audit runs
  them as if you were pushing a new branch. Git pushes nothing, but a hook that runs tests runs
  them, and a hook that uploads files, such as Git LFS, uploads them.
- **Your verify script runs** in a temporary copy of the repository (a git worktree). There
  Claude also breaks the app on purpose, to see the script fail. Your own files are not changed.

## Who decides each result

A [script](../src/report_repository_facts.py) first collects the facts that have only one right
answer:

- which push hooks are turned on or off, and what the ones that are on do to a push
- which settings files set up Claude Code hooks
- which ignored files and folders a new worktree would be missing

Claude reads those facts and judges everything else, so two audits of the same repository can
word or weigh a judgment differently.

## Testing a change to the audit

- `pytest` tests the script.
- Eval cases test what Claude does with the skill. Each case builds a small made-up repository,
  asks Claude to audit it and grades the answer.

To run the eval cases, from the root of agent-harness:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet --ablation none --runs 3 --case 'audit-*'
```

This costs a few dollars. You need the plugin's [requirements](../README.md#requirements), and on
Linux also `bubblewrap` and `socat`.

The eval runner turns git hooks off. In an eval, the audit therefore reports agent-harness's own
push hooks as turned off.
