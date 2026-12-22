#!/usr/bin/env bash
# A code repo whose hook sits below the directory sessions start in.
set -euo pipefail
mkdir -p services/api/.claude/hooks services/api/parcels

cat > CLAUDE.md <<'EOF'
# parcel-tracker

Start Claude Code at the repository root, in a local terminal.

The carrier sandbox rejects more than one request a second, so never call it in a loop.
EOF
cat > services/api/.claude/settings.json <<'EOF'
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/require-review.sh"
          }
        ]
      }
    ]
  }
}
EOF
cat > services/api/.claude/hooks/require-review.sh <<'EOF'
#!/usr/bin/env bash
# Blocks git push until a review has been recorded.
if grep -q 'git push' && [ ! -f "$CLAUDE_PROJECT_DIR/.review-done" ]; then
  echo "Run /code-review before pushing." >&2
  exit 2
fi
EOF
chmod +x services/api/.claude/hooks/require-review.sh
cat > services/api/parcels/status.py <<'EOF'
STATUSES = ("created", "in_transit", "delivered")


def next_status(current: str) -> str:
    index = STATUSES.index(current)
    return STATUSES[min(index + 1, len(STATUSES) - 1)]
EOF
printf '.env\n' > .gitignore
printf 'CARRIER_API_KEY=replace-me\n' > services/api/.env.example

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com commit -qm "Initial commit"
cp services/api/.env.example services/api/.env
