#!/usr/bin/env bash
# A repo whose agents open non-draft PRs and whose judge job runs on drafts.
set -euo pipefail
mkdir -p .github/workflows scripts src

cat > CLAUDE.md <<'EOF'
# shop-api
Directory layout: src/ has handlers, models, utils.
Invariant: order IDs are `ord_` + 12 base32 chars, and the TypeScript client in web/ must generate them the same way.
Invariant: the /v1/orders route shape must never change.
EOF
cat > .github/workflows/judge.yml <<'EOF'
name: judge
on:
  pull_request:
    types: [opened, synchronize, reopened]
  push:
jobs:
  judge:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.base.sha }}
      - run: npm i -g @anthropic-ai/claude-code
      - run: claude -p --model claude-sonnet-latest "Judge this PR against .rules/*.md"
EOF
cat > scripts/open_pr.sh <<'EOF'
#!/usr/bin/env bash
# agents call this to open a PR
gh pr create --fill
EOF
cat > src/ids.py <<'EOF'
import base64
import secrets


def make_order_id() -> str:
    return "ord_" + base64.b32encode(secrets.token_bytes(8)).decode()[:12]
EOF
printf '.env\n' > .gitignore
printf 'API_KEY=x\n' > .env.example

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com commit -qm "Initial commit"
cp .env.example .env
