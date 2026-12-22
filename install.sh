#!/usr/bin/env bash
# AI班底 一键安装（可在仓库里运行，也可 curl | bash）
#   bash install.sh [--copy] [--target DIR] [--list] [--uninstall] [--dry-run]
# 在仓库外运行时，会先把仓库克隆到 ~/.crew（可用 CREW_HOME 改位置），再调用 crew-hub/scripts/install.sh
set -euo pipefail
REPO="https://github.com/jxzzlfh/crew.git"
DIR="${CREW_HOME:-$HOME/.crew}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [[ -n "$HERE" && -f "$HERE/crew-hub/SKILL.md" ]]; then
  SRC="$HERE"
else
  command -v git >/dev/null || { echo "需要先安装 git"; exit 1; }
  if [[ -d "$DIR/.git" ]]; then git -C "$DIR" pull --ff-only; else git clone --depth 1 "$REPO" "$DIR"; fi
  SRC="$DIR"
fi
exec bash "$SRC/crew-hub/scripts/install.sh" "$@"
