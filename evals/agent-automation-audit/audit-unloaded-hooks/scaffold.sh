#!/usr/bin/env bash
# Stages the fixture repo as a git repo in the run's empty workspace.
set -euo pipefail
cp -R "$(dirname "$0")/files/repo/." .
git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com commit -qm "Initial commit"
cp services/api/.env.example services/api/.env
