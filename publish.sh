#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 verify.py
gh auth status --hostname github.com
owner=$(gh api user --jq .login)
[ "$owner" = "AyalMoran" ] || { echo "Expected GitHub account AyalMoran"; exit 1; }
stage=$(mktemp -d)
mkdir "$stage/market"
cp -R .agents plugins README.md verify.py publish.sh "$stage/market/"
cd "$stage/market"
git init -q -b main
git add -f -- .agents plugins README.md verify.py publish.sh
git -c user.name="$owner" -c user.email="77284947+$owner@users.noreply.github.com" commit -qm "Package Move to Master 0.4.0 with pinned upstream skills"
gh repo create "$owner/move-to-master" --public --source=. --remote=origin --push
gh repo view "$owner/move-to-master" --json url,visibility
