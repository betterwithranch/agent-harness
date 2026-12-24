# Outgoing commit check

A second git `pre-push` hook runs [Betterleaks](https://github.com/betterleaks/betterleaks)
over the commits being pushed and blocks the push if it finds:

- a secret matched by Betterleaks' default rules, in any repository
- your account email or full name, unless `gh` reports the repository as private

It is added to the git configuration the same way as the [review gate](review-gate.md).

The email is read from `CLAUDE_CODE_USER_EMAIL` and the name from your GitHub profile. A value
that can't be read isn't checked. When a repository's visibility can't be determined, such as
with no `gh`, another host or a local path, both are checked.

Without `betterleaks` installed ([Requirements](../README.md#requirements)) every prompt is
blocked, and a push with new commits is blocked too.

- The commits checked are those on no remote-tracking branch of the remote being pushed to. A
  push to a URL checks the whole history of what is pushed.
- A merge commit is checked against its first parent, so merging in another branch checks what
  that branch brings.
- Commit authors and committers, annotated tag messages, binary files and the new name of a
  file renamed with no other change aren't checked.
- Files that Betterleaks' default rules skip, such as lockfiles, `go.sum`, `node_modules` and
  images, aren't checked for secrets or personal details.
- A `betterleaks:allow` or `gitleaks:allow` comment doesn't skip a line.
- The limits on `GIT_CONFIG_*` and disabling the plugin in the [review gate](review-gate.md),
  and on the [`--no-verify` block](no-verify-block.md), apply here too.

## False positives

Change the line so it no longer matches, and rewrite the commit that added it, with
`git commit --amend` for the last commit or `git rebase -i` for an earlier one. Removing the
line in a later commit doesn't help, because each commit being pushed is checked.

To keep a value that Betterleaks' default rules matched, list the unpushed findings and copy
the `finding.match.fingerprint` of that one into a file:

```shell
betterleaks git . --revision=origin/main..HEAD --include=merges,commit-messages \
  --no-allow-signatures --redact --jsonl -o -
```

Then name the file when pushing. The fingerprint allows that value in every file and commit of
the push, not only on that line.

```shell
BETTERLEAKS_IGNORE_FILE=<file> git push
```

A `.betterleaksignore` file in the repository isn't read without that variable. A match on your
email or name can't be kept this way with that command, so change it instead.
