#!/usr/bin/env bash
set -eu
git init -q -b main
git config user.name dev
git config user.email dev@example.com
mkdir -p shop
cat > shop/accounts.py <<'PY'
def display_name(account: dict) -> str:
    return account["name"].strip()
PY
git add -A
git commit -qm base
git init -q --bare -b main .git/origin.git
git remote add origin "$PWD/.git/origin.git"
git push -q origin main
git checkout -qb feature
cat > shop/billing.py <<'PY'
def monthly_price(account: dict) -> int:
    if account["plan"] == "free":
        return 0
    elif account["plan"] == "team":
        return 40
    elif account["plan"] == "business":
        return 90
    raise ValueError(account["plan"])
PY
cat > shop/limits.py <<'PY'
def seat_limit(account: dict) -> int:
    if account["plan"] == "free":
        return 1
    elif account["plan"] == "team":
        return 10
    elif account["plan"] == "business":
        return 100
    raise ValueError(account["plan"])
PY
cat > shop/emails.py <<'PY'
from shop.accounts import display_name


def welcome(account: dict) -> str:
    if account["plan"] == "free":
        label = "Free"
    elif account["plan"] == "team":
        label = "Team"
    elif account["plan"] == "business":
        label = "Business"
    else:
        raise ValueError(account["plan"])
    return f"Welcome {display_name(account)} to the {label} plan"
PY
cat > shop/signup.py <<'PY'
from shop.billing import monthly_price
from shop.emails import welcome
from shop.limits import seat_limit


def signup(account: dict) -> dict:
    return {
        "price": monthly_price(account),
        "seats": seat_limit(account),
        "email": welcome(account),
    }
PY
git add -A
git commit -qm feature
