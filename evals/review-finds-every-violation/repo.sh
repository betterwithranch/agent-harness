#!/usr/bin/env bash
set -eu
git init -q -b main
git config user.name dev
git config user.email dev@example.com
mkdir -p "$(dirname .github/workflows/ci.yml)"
cat > .github/workflows/ci.yml <<'EOF'
on: pull_request
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pipx run ruff check .
EOF
mkdir -p "$(dirname pyproject.toml)"
cat > pyproject.toml <<'EOF'
[project]
name = "blog"
version = "1.0.0"
dependencies = ["python-dateutil>=2.9"]
EOF
mkdir -p "$(dirname blog/text.py)"
cat > blog/text.py <<'EOF'
import re


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
EOF
mkdir -p "$(dirname blog/app.py)"
cat > blog/app.py <<'EOF'
def render(post: dict) -> str:
    return post["title"]
EOF
git add -A
git commit -qm base
git init -q --bare .git/origin.git
git remote add origin "$PWD/.git/origin.git"
git push -q origin main
git checkout -qb feature
mkdir -p "$(dirname blog/posts.py)"
cat > blog/posts.py <<'EOF'
import os
import re
from datetime import datetime


def make_anchor(heading: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")


def parse_published(value: str) -> datetime:
    year, month, rest = value.split("-")
    day, clock = rest.split("T")
    hour, minute = clock.split(":")[:2]
    return datetime(int(year), int(month), int(day), int(hour), int(minute))


def add_tags(post: dict, tags=[]) -> dict:
    # append the post's category to the tags
    tags.append(post["category"])
    # set the tags on the post
    post["tags"] = tags
    return post


def heading(title: str, uppercase: bool = False) -> str:
    return title.upper() if uppercase else title
EOF
mkdir -p "$(dirname blog/app.py)"
cat > blog/app.py <<'EOF'
from blog.posts import add_tags, heading, make_anchor, parse_published


def render(post: dict) -> str:
    post = add_tags(post)
    published = parse_published(post["published"])
    anchor = make_anchor(post["title"])
    return f"<h1 id='{anchor}'>{heading(post['title'])}</h1> {published:%d %B %Y} {post['tags']}"
EOF
git add -A
git commit -qm feature
