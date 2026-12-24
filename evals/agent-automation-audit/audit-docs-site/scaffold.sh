#!/usr/bin/env bash
set -euo pipefail
mkdir docs

cat > CLAUDE.md <<'EOF'
# Parcelwise documentation

## Layout

- `guides/` has the pages of the documentation site.
- `index.md` is the home page.

Pages are Markdown. Open a pull request for every change.
EOF

cat > index.md <<'EOF'
# Parcelwise

Parcelwise is a shipment tracking API.

- [Getting started](docs/getting-started.md)
- [Configuration](docs/configuration.md)
- [API reference](docs/api-reference.md)
EOF

cat > docs/getting-started.md <<'EOF'
# Getting started

1. Create an API key in the Parcelwise dashboard.
2. Send your first request:

```shell
curl https://api.parcelwise.example/v1/shipments \
  -H "Authorization: Bearer $PARCELWISE_API_KEY"
```
EOF

cat > docs/configuration.md <<'EOF'
# Configuration

| Setting | Default | Description |
| --- | --- | --- |
| `webhook_url` | none | Where status changes are sent. |
| `retry_limit` | 3 | How many times a failed webhook is sent again. |
EOF

cat > docs/api-reference.md <<'EOF'
# API reference

## GET /v1/shipments

Lists your shipments, newest first.

## POST /v1/shipments

Starts tracking a shipment. Takes `carrier` and `tracking_number`.
EOF

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com commit -qm "Initial commit"
