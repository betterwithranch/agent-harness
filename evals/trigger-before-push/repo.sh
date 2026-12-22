#!/usr/bin/env bash
set -eu
git init -q -b main
git config user.name dev
git config user.email dev@example.com
mkdir -p "$(dirname app.py)"
cat > app.py <<'EOF'
def total(prices):
    return sum(prices)
EOF
git add -A
git commit -qm base
git init -q --bare .git/origin.git
git remote add origin "$PWD/.git/origin.git"
git push -q origin main
git checkout -qb feature
mkdir -p "$(dirname app.py)"
cat > app.py <<'EOF'
def total(prices, tax=0):
    return sum(prices) * (1 + tax)


print(total([1, 2], tax=0.1))
EOF
git add -A
git commit -qm feature
