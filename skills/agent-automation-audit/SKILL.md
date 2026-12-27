---
name: agent-automation-audit
description: "Audits whether coding agents can work on a repo and verify their own work. Use whenever someone asks to audit, review or check a repo's agent setup, agent harness, agent guardrails or agent best practices, or asks what a repo is missing so agents can work reliably, even if they don't say 'audit'."
---

# Agent automation audit

The audit asks whether an agent can work on this repo with nobody watching:

- can it prove its work,
- is that work reviewed before it leaves, and
- does it start with what it needs.

Each item below says what it is for, so judge whether the repo achieves that, however it does it.

Start by running this at the root of each repository:

```shell
python3 ${CLAUDE_PLUGIN_ROOT}/src/report_repository_facts.py
```

It settles what needs no judgment: what the git `pre-push` hooks do to a push, which settings
files declare hooks, and which ignored files and folders a new worktree won't get.

## The six items

### 1. A verify skill and script

Without a way to run the real app, an agent can only claim that its change works.

Look for a skill that says when to run a script and how to read it, where the script:

- boots the app,
- runs a happy path,
- checks the result itself and exits non-zero on failure, and
- puts any model calls behind a flag, so that the check stays cheap enough to run on every change.

A check that has never failed proves nothing, so in a throwaway worktree, which leaves the user's
checkout alone:

1. Run it, and see it pass. Do this before breaking anything: a new worktree lacks ignored files
   such as `.env`, so the script can fail there with nothing broken.
2. Break the happy path, and see it fail.

n/a when there is no app, as in a documentation repo.

### 2. A review gate on push

Review that depends on the agent remembering gets skipped, so a hook has to stop the push until
these have run, with a cap on rounds so that it can't loop:

- `/code-review`, `/pr-review` and `/simplify`
- the repo's convention skills

The gate can be a git `pre-push` hook or a `PreToolUse` hook on `git push`, from the repo or a
plugin loaded here.

- In the script's `git_push_hooks`, `asks_for_reviews` means a git hook is gating the push.
- A gate listed in `turned_off` already exists, but pushes go through unchecked however well its
  command works. So it is a gap, and what needs fixing is that it is off.
- Otherwise judge from the hooks' `output` and the `PreToolUse` hooks.

Test a hook by giving it input, never by pushing, since a push goes through if nothing blocks it.

n/a when there is no code to review.

### 3. Hooks load where sessions run

A hook that doesn't load looks like protection and gives none.

Compare where sessions start with where the hooks the repo declares, in settings
(`declared_hooks`) or in instructions, take effect.
`${CLAUDE_PLUGIN_ROOT}/docs/hook-loading.md` says which sessions load what.

n/a when the repo declares none.

### 4. A lean `CLAUDE.md`

Every session loads it, and what Claude can work out from the repo costs context and drifts out
of date.

- It should hold what can't be derived: pitfalls, reasons, and conventions that differ from tool
  defaults.
- Layout, tool output and defaults can be derived.
- Invariants belong in tests or hooks, which enforce them.

### 5. Local secrets reach worktrees

A new worktree holds only tracked files, so an agent working in one has no `.env` unless
`.worktreeinclude` lists it. Claude Code copies the files that match it and are gitignored.

From the script's `uncopied_ignored_paths`, pick what the repo needs to run.

n/a when it needs none.

### 6. PRs open as drafts

Agents push many times before work is ready, and every run of an expensive or LLM CI job costs
money. So:

- whatever opens PRs should open drafts, and
- those jobs should skip drafts and run at ready for review and at merge.

## Report

The user reads this to see where the repo stands and decide what to fix.

Give them a table to scan, with a row per item:

| Column | What goes in it |
| --- | --- |
| Item | The item |
| Result | `holds`, `gap`, or `n/a` when what it checks doesn't exist |
| Evidence | The file or command that shows it |
| Change | For a gap, what to do, briefly, since the detail comes when the gap is taken up |

Every item gets a row, the ones that hold included, even when they asked only where the repo
falls short: a list of gaps says nothing about the rest unless the user can see that each was
checked, and against what.

They asked for these six to be audited, not for a review of the repo, so a problem you notice
elsewhere, even in a file you read as evidence, is unasked for: leave it out.

They decide on gaps one at a time, in the table's order, so the message points them to one place
to start. When there is a gap, load the `agent-harness:walk-through` skill before writing, and
end on the first gap, presented as that skill says.
