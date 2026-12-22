#!/bin/bash
# Installs what the push checks need on Ubuntu 24.04. Run as root.
set -euo pipefail

# git 2.54 or later, which runs hooks named in configuration
add-apt-repository -y ppa:git-core/ppa
apt-get install -y git

curl -sSfLo /tmp/betterleaks.tar.gz https://github.com/betterleaks/betterleaks/releases/download/v2.0.3/betterleaks_2.0.3_linux_x64.tar.gz
echo "08300905d9c526a19712779ba05084a734ed9fdcc633da72a8ec4a708a6ba2ac  /tmp/betterleaks.tar.gz" | sha256sum -c -
tar -xzf /tmp/betterleaks.tar.gz -C /usr/local/bin betterleaks
