#!/bin/bash
# Refresh the copies, check, commit and push.   publish.sh "what is new"
set -euo pipefail
cd "$(cd "$(dirname "$0")" && pwd -P)"; [ $# = 1 ] || { sed -n 2p "$0"; exit 1; }
L=$(git rev-parse --git-path publish.lock)
n=0; until mkdir "$L" 2>/dev/null; do n=$((n+1)); [ $n -lt 60 ] || { echo "another publish is stuck: $L"; exit 1; }; sleep 1; done
trap 'rmdir "$L" 2>/dev/null || true' EXIT
case "$(git config user.email)" in *@users.noreply.github.com) ;; *) echo "this repo is public: set a noreply address with git config user.email"; exit 1;; esac
if printf "%s" "$1" | grep -qwiFf "$(git rev-parse --git-path info/private-words)"; then echo "private word in the message"; exit 1; fi
python3 refresh.py; python3 check.py; git add -A
git diff --cached --quiet || git commit -q -m "$1"
git pull -q --rebase origin main; git push -q origin main; git log -1 --format='on GitHub: %h %s'
