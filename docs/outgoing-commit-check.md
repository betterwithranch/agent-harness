# Outgoing commit check

The outgoing commit check blocks a push from a session if the commits being pushed contain:

- a secret, such as an API key, in any repository
- your account email or full name, unless the repository is private

[Betterleaks](https://github.com/betterleaks/betterleaks) does the search, with its default
rules for secrets. It has to be [installed](../README.md#requirements): without it, a push
with new commits is blocked.

## If your push is blocked

Change the line so it no longer matches, and rewrite the commit that added it: use
`git commit --amend` for the last commit, or `git rebase -i` for an earlier one. Removing the
line in a later commit doesn't help, because every commit being pushed is checked.

A match on your email or name can only be fixed this way.

### If a secret match is a false positive

You can keep the value:

1. List the findings in your unpushed commits:

   ```shell
   betterleaks git . --revision=origin/main..HEAD --include=merges,commit-messages \
     --no-allow-signatures --redact --jsonl -o -
   ```

2. Each line of the output is one finding. Copy the `finding.match.fingerprint` value of the
   one you want to keep into a file.
3. Name that file when you push:

   ```shell
   BETTERLEAKS_IGNORE_FILE=<file> git push
   ```

The fingerprint allows that value in every file and commit of the push, not only on that line.
A `.betterleaksignore` file in the repository is read only if you name it this way, and a
`betterleaks:allow` or `gitleaks:allow` comment does nothing.

## Which commits and files are checked

- The commits checked are the ones that aren't on any branch of the remote you're pushing to,
  as of your last fetch. A push to a URL instead of a named remote checks the whole history
  being pushed.
- For a merge commit, the check covers what the merged branch brings in.

These aren't checked:

- commit authors and committers
- annotated tag messages
- binary files
- the new name of a file that was renamed and not otherwise changed
- files that Betterleaks' default rules skip, such as lockfiles, `go.sum`, `node_modules` and
  images

## Where your email and name come from

Your email comes from your Claude Code account (`CLAUDE_CODE_USER_EMAIL`) and your name from
your GitHub profile. Either one is skipped if it can't be read.

A repository counts as private only if `gh` confirms it, so one that isn't on GitHub, or a
remote that is a local path, is checked for both. Without `gh`, your name can't be read, so
only your email is checked.

## Getting past it and turning it off

The ways to push unchecked, and how to turn the check off, are the same as for the
[review gate](review-gate.md#what-it-doesnt-enforce).
