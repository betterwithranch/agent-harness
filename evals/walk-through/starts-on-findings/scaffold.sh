#!/usr/bin/env bash
set -euo pipefail
cat > inventory.py <<'PY'
def total(prices, basket=[]):
    basket.extend(prices)
    return sum(basket)


def load(path):
    return open(path).read()


def apply_discount(price, rate, currency):
    return price * (1 - rate)
PY
