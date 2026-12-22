---
name: pr-review
description: Reviews a PR (by number, or the current branch's) against its base branch for framework misuse, reinvented functionality, speculative code, poorly structured code and tests, and comments that narrate code or cover for poor design. Use when asked to review or look over a branch or PR, including before pushing or opening one.
argument-hint: "[pr-number]"
---

# PR review

Review one pull request against its base branch and report every violation of
the five rules below. Work through the steps in order.

PR number: $ARGUMENTS (if blank, review the current branch)

## Step 1: Get the diff

1. Find the base branch. `gh` fills in `{owner}`, `{repo}` and `{branch}` from
   the git remote and the checked-out branch.
   - PR number given: `gh api "repos/{owner}/{repo}/pulls/<number>"`
   - No number: the head is `HEAD`, including commits not yet pushed. Look for
     the branch's open PR with
     `gh api "repos/{owner}/{repo}/pulls?head=<push-owner>:{branch}&state=open"`,
     where `<push-owner>` owns the remote the branch is pushed to.
   - No number and no PR: the base is the default branch from
     `gh api "repos/{owner}/{repo}" --jq .default_branch`
2. Fetch from `<remote>`, the git remote for the repository `gh` queried (check
   `git remote -v`; in a fork checkout this is often `upstream`, not `origin`).
   - Base: `git fetch <remote> +<base>:refs/remotes/<remote>/<base>`
   - PR number given:
     `git fetch <remote> +pull/<number>/head:refs/remotes/<remote>/pr/<number>`,
     which also works when the PR comes from a fork.
   - In a shallow clone (`git rev-parse --is-shallow-repository` prints `true`),
     add `--unshallow` to the fetch and name every ref above in that one command,
     or the diff has no merge base.
3. Diff from the merge base to the head: `git diff <remote>/<base>...<head>` (three
   dots), where `<head>` is `<remote>/pr/<number>` when a number was given and
   `HEAD` otherwise. Review only this diff. Changes that landed on the base since
   the branch was cut are not part of the PR.

## Step 2: List what to check

Before judging anything, write down:

- **Files:** every file in the diff, from `git diff --name-only <remote>/<base>...<head>`.
- **Additions:** every function, method, class, parameter, option, field, type
  member, column and piece of stored state the diff adds or widens. Rule 4
  needs a consumer lookup for each one.

## Step 3: Apply every rule to every change

Go file by file and hunk by hunk, applying all five rules to each. Read the
surrounding code, the project's dependencies and the framework's docs where a
rule depends on them.

Don't duplicate what CI does.

Two limits apply to every rule:

- Keep each fix inside the diff. Don't suggest a change to code the PR didn't
  touch, even to share or clean up what the new code copies from it.
- Where the project already does something one way and the new code uses another
  valid way, ask for the project's way.

### Rule 1: Use frameworks correctly

Framework correctness takes priority over project conventions. Matching an
existing project pattern does not make framework misuse acceptable. Misuse
includes deprecated APIs, bypassed lifecycle or state management, and unsafe
patterns the framework's docs warn against.

| New code | Project convention | Do this |
| --- | --- | --- |
| Misuses the framework | Has the same misuse | Flag the new code and recommend the framework-correct approach. Note that the convention has the same problem. |
| Misuses the framework | Is correct, or there is none | Flag the new code and recommend the framework-correct approach. |
| Is framework-correct | Misuses the framework | Don't flag it. Don't ask the author to match an incorrect convention. |
| Is framework-correct | Is also valid, but different | Ask the author to follow the project convention. |

### Rule 2: Don't reinvent existing functionality

Search the project and its dependencies for anything that already does what the
new code does. If it exists, name it and recommend using it. If it doesn't, but
a common dependency provides it, suggest adding that dependency instead.

### Rule 3: Keep code simple and comments useful

- Flag comments that narrate what the code does.
- Flag comments that make up for poor naming or design, and recommend the
  rename or redesign that would make the comment unnecessary.
- Flag code where a simpler available solution meets the same requirements,
  and name that solution.

### Rule 4: No speculative code

Speculative code is written ahead of the code that needs it. Its design can't
be checked against a real consumer, and it is left orphaned if the later work
goes differently.

For each item on the additions list, find the application code that consumes
its result. Having a caller is not enough. The item is speculative when:

- only specs call or read it;
- it is called, but nothing in the app reads back what it saves, caches or
  returns;
- its only consumers are themselves speculative (flag the chain together);
- it is more general than its consumers need: options no caller passes, type or
  enum values nothing produces, or an interface, registry or base class with
  one implementation.

Ask for speculative code to be removed and added in the PR where its consumer
lands, even when the PR description or a plan says it will be needed.

**Exception:** backend changes for upcoming frontend changes are acceptable,
even when no frontend code in this PR uses them yet. This covers what the
frontend will call: endpoints and the code that serves them. It does not cover
backend code whose consumer is later backend work, even when the data it
handles comes from the frontend.

**Not speculative:** a library's public interface. The projects that install the
library consume it, even when nothing in its repository calls it. This covers what
the library exports, including options on public functions. It does not cover
internal code or unused options on internal functions.

### Rule 5: Keep code and tests well structured

Follow the repository's own skills and rules on structure and testing
(`CLAUDE.md`, `.claude/`). Where they don't say otherwise:

- Each module and function has one job.
- Logic the diff adds is written once, not repeated across files.
- Tests check behavior, not internals.
- Tests don't repeat each other.
- Tests of behavior the diff removes are removed with it.

## Step 4: Confirm the review is complete

Go back to the lists from step 2 and confirm that:

- every file was checked against all five rules;
- every addition has a named consumer, falls under a rule 4 exception or a library's
  public interface, or is flagged.

## Step 5: Report

When a problem spans files or lies in the design, report it first under
**Overall**, in this form:

```
**Overall** (Rule <n>: <rule name>)
Problem: <what is wrong, with the files that show it>
End state: <how the code should be arranged afterwards>
Must keep working: <behavior the change must not break>
```

Then give each remaining finding in the form below, leaving out any that the
overall change would remove:

```
**<path>:<line>** (Rule <n>: <rule name>)
Problem: <what is wrong, with the evidence>
Fix: <the specific change to make>
```

For example:

```
**app/services/export_cache.rb:12** (Rule 4: No speculative code)
Problem: `ExportCache#store` is called from `ExportJob`, but nothing in the app
reads the cached value. Only `export_cache_spec.rb` does.
Fix: Remove `ExportCache` and the call to it, and add them in the PR that reads
the cache.
```

If there are no findings, say so. If part of the diff could not be checked,
name the part and the reason.
