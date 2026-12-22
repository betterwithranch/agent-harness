# shop-api
Directory layout: src/ has handlers, models, utils. tests/ mirrors src/.
Invariant: order IDs are `ord_` + 12 base32 chars, and the TypeScript client in web/ must generate them the same way.
Invariant: the /v1/orders route shape must never change.
Run tests with `pytest`.
