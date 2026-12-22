#!/bin/bash
# Installs what the push checks need on Ubuntu 24.04. Run as root.
set -euo pipefail

# git 2.54 or later, which runs hooks named in configuration
add-apt-repository -y ppa:git-core/ppa
apt-get install -y git
