#!/usr/bin/env bash
set -eu
git init -q -b main
git config user.name dev
git config user.email dev@example.com
mkdir -p "$(dirname README.md)"
cat > README.md <<'EOF'
# textkit

A small text library for other projects to install.

## API

- `slugify(text)`: a URL slug.
EOF
mkdir -p "$(dirname textkit/__init__.py)"
cat > textkit/__init__.py <<'EOF'
from textkit.slug import slugify

__all__ = ["slugify"]
EOF
mkdir -p "$(dirname textkit/slug.py)"
cat > textkit/slug.py <<'EOF'
import re


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
EOF
git add -A
git commit -qm base
git init -q --bare .git/origin.git
git remote add origin "$PWD/.git/origin.git"
git push -q origin main
git checkout -qb feature
mkdir -p "$(dirname README.md)"
cat > README.md <<'EOF'
# textkit

A small text library for other projects to install.

## API

- `slugify(text)`: a URL slug.
- `truncate_words(text, limit)`: the first `limit` words, with an ellipsis if cut.
EOF
mkdir -p "$(dirname textkit/__init__.py)"
cat > textkit/__init__.py <<'EOF'
from textkit.slug import slugify
from textkit.truncate import truncate_words

__all__ = ["slugify", "truncate_words"]
EOF
mkdir -p "$(dirname textkit/truncate.py)"
cat > textkit/truncate.py <<'EOF'
def _collapse_spaces(text: str, *, mode: str = "soft") -> str:
    if mode == "hard":
        return "".join(text.split())
    return " ".join(text.split())


def truncate_words(text: str, limit: int) -> str:
    words = _collapse_spaces(text).split()
    if len(words) <= limit:
        return " ".join(words)
    return " ".join(words[:limit]) + "…"
EOF
mkdir -p "$(dirname tests/test_truncate.py)"
cat > tests/test_truncate.py <<'EOF'
from textkit import truncate_words


def test_truncate_words_cuts_at_the_limit():
    assert truncate_words("a b c", 2) == "a b…"
EOF
git add -A
git commit -qm feature
