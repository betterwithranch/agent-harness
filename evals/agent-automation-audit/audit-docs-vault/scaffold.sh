#!/usr/bin/env bash
# A docs-only repo whose CLAUDE.md names a folder that doesn't exist.
set -euo pipefail

cat > CLAUDE.md <<'EOF'
# Ridgeline Walking Club handbook

## Layout

- `Meetings/` has the committee minutes.
- `README.md` is the entry page.

Files are Markdown. Open a pull request for every change.
EOF
printf '# Ridgeline Walking Club\n\n- [March minutes](Minutes/march.md)\n' > README.md
mkdir Minutes
printf '# March minutes\n\nThe committee agreed to replace two head torches.\n' > Minutes/march.md

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com commit -qm "Initial commit"
