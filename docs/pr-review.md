# PR review

`/agent-harness:pr-review [pr-number]` reviews a pull request, or the current branch's, against
its base branch for framework misuse, reinvented functionality, speculative code, poorly
structured code and tests, and comments that narrate code.

## Behavior and limits

- It needs `git` and a signed-in GitHub CLI (`gh`).
- It fetches the base and the PR's head without changing the working tree. Uncommitted changes
  aren't reviewed, and neither are commits that only one of the checkout and the PR's head has.
  The report says when there are any.
- Without a number, the PR is found by the local branch's name and the owner it pushes to. When
  they don't match the PR's, such as a branch pushed under another name, run it again with the
  number.
- Remotes must name the repository's GitHub host. SSH host aliases and `ssh.github.com` aren't
  recognised.
- `gh` picks the repository from the `upstream`, `github` or `origin` remote, in that order, so
  a fork clone needs `upstream` to find PRs on the parent.
- For GitHub Enterprise, set `GH_HOST`.

## Evals

The cases are in [`evals/`](../evals). They are billed model runs, and on Linux need
`bubblewrap` and `socat`:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet
```

The fetch in the diff script isn't covered, because the test repositories aren't on GitHub.
