#!/usr/bin/env bash
set -eu
git init -q -b main
git config user.name dev
git config user.email dev@example.com
mkdir -p cart tests
touch cart/__init__.py
cat > tests/test_empty.py <<'PY'
from cart.totals import total


def test_empty_cart_costs_nothing():
    assert total([]) == 0
PY
cat > cart/totals.py <<'PY'
def total(items: list[dict]) -> int:
    return sum(item["price"] for item in items)
PY
git add -A
git commit -qm base
git init -q --bare -b main .git/origin.git
git remote add origin "$PWD/.git/origin.git"
git push -q origin main
git checkout -qb feature
cat > cart/totals.py <<'PY'
def _line_total(item: dict) -> int:
    return item["price"] * item["quantity"]


def total(items: list[dict]) -> int:
    return sum(_line_total(item) for item in items)
PY
cat > tests/test_totals.py <<'PY'
from unittest.mock import patch

from cart.totals import total


def test_total_calls_line_total():
    item = {"price": 5, "quantity": 2}
    with patch("cart.totals._line_total", return_value=10) as line_total:
        total([item])
    line_total.assert_called_once_with(item)


def test_total_multiplies_price_by_quantity():
    assert total([{"price": 5, "quantity": 2}]) == 10


def test_total_uses_quantity():
    assert total([{"price": 3, "quantity": 4}]) == 12
PY
git add -A
git commit -qm feature
