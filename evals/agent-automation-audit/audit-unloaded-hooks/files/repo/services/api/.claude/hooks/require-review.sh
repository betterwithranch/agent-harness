#!/usr/bin/env bash
# Blocks git push until a review has been recorded.
if grep -q 'git push' && [ ! -f "$CLAUDE_PROJECT_DIR/.review-done" ]; then
  echo "Run /code-review before pushing." >&2
  exit 2
fi
