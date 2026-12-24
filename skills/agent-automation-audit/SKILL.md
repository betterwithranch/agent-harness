---
name: agent-automation-audit
description: "Audits whether coding agents can work on a repo and verify their own work. Use whenever someone asks to audit, review or check a repo's agent setup, agent harness, agent guardrails or agent best practices, or asks what a repo is missing so agents can work reliably, even if they don't say 'audit'."
---

# Agent automation audit

Check each expectation below against the repo. First run `python3 ${CLAUDE_PLUGIN_ROOT}/src/report_repository_facts.py` from the repository root, once in each repository when there are several. It reports the git `pre-push` hooks, running them as a push would without pushing, the settings files that declare hooks, and the ignored files and folders `.worktreeinclude` doesn't copy. Take those facts as given and judge the rest.

Report them in one table with these columns. It always has six rows, numbered 1 to 6 in the order below, even when you were asked only what falls short:

- Item
- Result: `holds`, `gap` or `n/a` (its trigger doesn't exist)
- Evidence: the file or command that shows it, on every row
- Change: for a gap, the change in one sentence

The report covers only these six items. Leave every other problem out, even one in a file you read for them.

When there is a gap, load the `agent-harness:walk-through` skill before writing the report. Then write one message:
the table, followed by the first gap, if any, presented as that skill says. After the table, write about
the first gap only, with no notes on other items.

1. **A verify skill and script exist.**
   Expect: a skill in `.claude/skills/` says when to run a script and how to read its results. The script boots the real app, runs one happy path, checks its own results and exits non-zero on failure. Model calls, if any, sit behind a flag.
   Check: look for the skill and the script, and run the script. Then, in a throwaway `git worktree`, confirm that it passes, break the happy path, and confirm that it fails.
   n/a if the repo holds only documentation, because there is no app to boot.

2. **A review gate hook exists.**
   Expect: a git `pre-push` hook, or a `PreToolUse` hook on `git push`, from the repo or an enabled plugin, blocks the push until `/code-review`, `/pr-review`, `/simplify` and the repo's convention skills have run, with a cap on rounds.
   Check: read `git_push_hooks` from the script, and the `PreToolUse` hooks in `.claude/settings.json` and in enabled plugins. A plugin loaded in this session is enabled, whether or not the repo's settings name it.
   - A review gate named in `turned_off` is a gap, even if its command blocks when run directly, because pushes go through unchecked. The change is to turn it back on. `git config hook.<name>.command` shows what a hook runs.
   - When `blocks` is true and `output` asks for the reviews, the gate is there.
   - Otherwise only a `PreToolUse` hook can be the gate. Give its command the JSON for `git push` on stdin and confirm it denies. Never run `git push` to test a hook, because a push goes through if nothing blocks it.

   n/a if the repo holds only documentation, because code review doesn't apply.

3. **Hooks load in the sessions that use them.**
   Expect: the hooks the repo declares, in its settings or instructions, load in the sessions that
   start on it.
   Check: find where sessions start (local terminal, cloud thread, a folder holding several repos) and compare it with where the settings files in the script's `declared_hooks` live. Hooks named only in instructions aren't listed there. Project settings aren't inherited from parent directories. Cloud project threads and sessions with several repositories don't run hooks from a repo's `.claude/settings.json` on their own, but do run installed plugins' hooks. In cloud sessions the agent-harness plugin forwards some of each repo's command hooks; `${CLAUDE_PLUGIN_ROOT}/docs/hook-forwarding.md` says which.
   n/a if the repo declares none, even when a plugin in this session has one.

4. **`CLAUDE.md` holds only what Claude can't derive.**
   Expect: pitfalls, rationale, and conventions that differ from tool defaults.
   Check: flag layout, tool output, defaults and invariants. Invariants belong in tests or hooks.

5. **Local secrets reach worktrees.**
   Expect: files agents need locally (`.env` and similar) are gitignored and listed in `.worktreeinclude`. Only files that match a pattern and are gitignored get copied.
   Check: decide which of the script's `uncopied_ignored_paths` the repo needs to run. n/a if it needs none.

6. **Agents open PRs as drafts.**
   Expect: agents open every PR as a draft, and expensive or LLM CI jobs skip drafts and run at ready for review and at merge. The reason is fewer CI runs and lower cost.
   Check: find the instruction or script that opens PRs and whether it opens drafts, and read each expensive job's triggers and draft condition.
