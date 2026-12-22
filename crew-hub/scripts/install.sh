#!/usr/bin/env bash
# AI班底 · 安装脚本：把 crew-* 这套 skill 链接（或复制）到其他 AI 工具的 skills 目录
#
# 用法：
#   bash install.sh                      # 默认：软链接到 ~/.agents/skills、~/.claude/skills、~/.codex/skills（目录存在才装；都不存在则新建 ~/.agents/skills）
#   bash install.sh --copy               # 复制而不是软链接（想脱离源目录时用）
#   bash install.sh --target DIR [...]   # 指定一个或多个目标目录（可重复）
#   bash install.sh --list               # 只看有哪些 skill、装在了哪里
#   bash install.sh --uninstall          # 删除目标目录里指向本套的软链接（不会动真实目录）
#   bash install.sh --dry-run            # 只打印会做什么
#
# 原则：绝不覆盖已有的真实目录/文件；只处理名字以 crew- 开头的 skill。

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd "$HERE/../.." && pwd)"   # crew-hub/scripts -> skills 根目录

MODE="link"
DRY=0
ACTION="install"
TARGETS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --copy) MODE="copy" ;;
    --target) shift; TARGETS+=("$1") ;;
    --list) ACTION="list" ;;
    --uninstall) ACTION="uninstall" ;;
    --dry-run) DRY=1 ;;
    -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
    *) echo "未知参数：$1"; exit 2 ;;
  esac
  shift
done

if [[ ${#TARGETS[@]} -eq 0 ]]; then
  for d in "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codex/skills"; do
    [[ -d "$d" ]] && TARGETS+=("$d")
  done
  # 一个都没有：新装用户，默认建 ~/.agents/skills
  if [[ ${#TARGETS[@]} -eq 0 && "$ACTION" == "install" ]]; then
    TARGETS+=("$HOME/.agents/skills")
  fi
fi

SKILLS=()
for d in "$SRC"/crew-*/; do
  [[ -f "$d/SKILL.md" ]] && SKILLS+=("$(basename "$d")")
done

if [[ ${#SKILLS[@]} -eq 0 ]]; then
  echo "没有在 $SRC 找到 crew-* skill"; exit 1
fi

run() { if [[ $DRY -eq 1 ]]; then echo "[dry-run] $*"; else "$@"; fi; }

echo "源目录：$SRC"
echo "共 ${#SKILLS[@]} 个 skill：${SKILLS[*]}"

if [[ "$ACTION" == "list" ]]; then
  for t in "${TARGETS[@]:-}"; do
    [[ -z "$t" ]] && continue
    echo "--- $t"
    for s in "${SKILLS[@]}"; do
      p="$t/$s"
      if [[ -L "$p" ]]; then echo "  $s -> $(readlink "$p")"
      elif [[ -d "$p" ]]; then echo "  $s （已复制）"
      else echo "  $s （未安装）"; fi
    done
  done
  exit 0
fi

if [[ ${#TARGETS[@]} -eq 0 ]]; then
  echo "没找到任何已安装的 skills 目录。请用 --target 指定目录。"; exit 1
fi

for t in "${TARGETS[@]}"; do
  echo "=== 目标：$t"
  [[ "$t" -ef "$SRC" ]] && { echo "  跳过：目标就是源目录"; continue; }
  run mkdir -p "$t"
  for s in "${SKILLS[@]}"; do
    p="$t/$s"
    if [[ "$ACTION" == "uninstall" ]]; then
      if [[ -L "$p" ]]; then run rm "$p"; echo "  已移除软链接 $s"
      else echo "  跳过 $s（不是软链接，不动）"; fi
      continue
    fi
    if [[ -e "$p" || -L "$p" ]]; then
      if [[ -L "$p" && "$(readlink "$p")" == "$SRC/$s" ]]; then echo "  已存在 $s（指向本套）"
      else echo "  跳过 $s（目标已存在，未覆盖）"; fi
      continue
    fi
    if [[ "$MODE" == "copy" ]]; then run cp -R "$SRC/$s" "$p"; echo "  已复制 $s"
    else run ln -s "$SRC/$s" "$p"; echo "  已链接 $s"; fi
  done
done

echo "完成。新开一个会话，对 AI 说：加载 crew-hub"
