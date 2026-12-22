#!/usr/bin/env python3
"""AI班底 · 知识库骨架工具（只用标准库，不联网，不覆盖已有文件）

用法：
  crew_kb.py init        --root 路径 --name 名称 [--one-line ..] [--tool ..] [--user-name ..] [--first-thing ..] [--extra-ask ..] [--claude] [--dry-run]
  crew_kb.py add-domain  --root 路径 --name 领域名 [--dry-run]
  crew_kb.py add-project --root 路径 --domain 领域名 --name 事项名 [--dry-run]
  crew_kb.py new-day     --root 路径 [--date YYYY-MM-DD] [--dry-run]
  crew_kb.py tree        --root 路径 [--depth 2]

约定：
  - 已存在的文件一律跳过（打印 skip），绝不覆盖。
  - 目录里没有内容就不建（领域/事项按需建）。
  - 所有模板在 ../assets/templates/，可以直接改模板再运行。
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "assets" / "templates"

# 顶层目录及其说明（每个目录放一份 README.md，避免空目录，也让新人知道往哪放）
FOLDERS: dict[str, str] = {
    "我的资料": "关于“我”的原始素材：人生自传、个人介绍、写过的文章、简历、作品。\n`crew-life-interview` 默认把「人生自传.md」存在这里。\n命名建议：`类型_主题.md`，如 `自传_成长.md`。",
    "收件箱": "每天新增的东西先扔这里：灵感、聊天片段、会议纪要、文章链接、录音转写……\n不用整理，收工时让 AI「今日归档」。\n归档完的原件会移到 `原始资料/`（或留在原处并记录位置）。",
    "原始资料": "已入库的原件：聊天、转写、导出包、PDF 等。按 `年月/来源/` 放。\n命名建议：`YYYY-MM-DD_来源_主题.扩展名`。\n原件不改；摘要和提炼放在事项或 `知识与研究/`。",
    "知识与研究": "可跨事项复用的观点、研究、读书笔记。\n一篇研究只维护一份，事项里用链接引用，不要各存一个版本。",
    "每日归档": "每日归档日志（`YYYY-MM-DD.md`）和周复盘（`周复盘_YYYY-Www.md`）。\n日志要如实记录：拿到了什么、处理了什么、写回了什么、还缺什么。",
    "员工": "每个 AI 员工一个文件夹（用岗位名，不带编号）：\n- `岗位原则文件.md`  我负责什么、怎么干、什么样算好/不行\n- `工作笔记.md`  踩过的坑和老板的喜好\n- `工作日志.md`  干到哪了\n- `启动指令.md`  让它进入这个岗位的开场白",
    "协作": "多个 AI 员工协作用：`派活手册.md`、`组织架构图.md`、`任务单/`、`交接单/`、`会议纪要/`、`接力成果/`、`真实任务记录.md`、`运行日志.md`。",
    "规范": "AI 怎么记、怎么归类、怎么取数据，以及我确认的工作标准（`工作标准/`）。\n这里的文件由我确认；AI 推测的候选放 `全局/待确认.md`。",
    "归档": "已结束的事项、被替代的旧版本。归档不等于删除，但不再被当作“当前”。",
    "助理系统": "班底进度、资料盘点、体检报告、改进记录、备份与迁移记录。\n这是“管理助理本身”的地方，别把业务内容放这里。",
    "全局": "提炼后的浓缩上下文，AI 每次开工都会读：人生原则文件、关于我、目标和责任、当前事项、待确认。",
}

# 根目录文件 / 子文件 -> 模板
FILES: list[tuple[str, str]] = [
    ("AGENTS.md", "AGENTS.md"),
    ("README.md", "README.md"),
    ("全局/关于我.md", "全局/关于我.md"),
    ("全局/人生原则文件.md", "全局/人生原则文件.md"),
    ("全局/目标和责任.md", "全局/目标和责任.md"),
    ("全局/当前事项.md", "全局/当前事项.md"),
    ("全局/待确认.md", "全局/待确认.md"),
    ("规范/上下文使用规则.md", "规范/上下文使用规则.md"),
    ("规范/事项归类规则.md", "规范/事项归类规则.md"),
    ("规范/信息通道.md", "规范/信息通道.md"),
    ("助理系统/班底进度.md", "助理系统/班底进度.md"),
]


def render(text: str, ctx: dict[str, str]) -> str:
    for k, v in ctx.items():
        text = text.replace("{{" + k + "}}", v)
    return text


def write_file(path: Path, content: str, dry: bool) -> str:
    if path.exists():
        return f"skip   {path}（已存在，不覆盖）"
    if dry:
        return f"would  {path}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"create {path}"


def tpl(name: str) -> str:
    p = TPL / name
    if not p.exists():
        sys.exit(f"找不到模板：{p}")
    return p.read_text(encoding="utf-8")


def cmd_init(a: argparse.Namespace) -> None:
    root = Path(a.root).expanduser().resolve()
    today = dt.date.today().isoformat()
    ctx = {
        "NAME": a.name,
        "DATE": today,
        "ONE_LINE": a.one_line or "（用一句话写：我是谁、在做什么。由我确认后再填，AI 不要替我编。）",
        "TOOL": a.tool or "（待填）",
        "USER_NAME": a.user_name or "（待填）",
        "FIRST_THING": a.first_thing or "（待填）",
        "EXTRA_ASK_FIRST": a.extra_ask or "（我补充的其他必须先问的事：暂无）",
    }
    out = []
    if not a.dry_run:
        root.mkdir(parents=True, exist_ok=True)
    for rel, t in FILES:
        out.append(write_file(root / rel, render(tpl(t), ctx), a.dry_run))
    if a.claude:
        out.append(write_file(root / "CLAUDE.md", render(tpl("CLAUDE.md"), ctx), a.dry_run))
    for folder, desc in FOLDERS.items():
        readme = root / folder / "README.md"
        # 「全局」「助理系统」「规范」里已经有实际文件，不再额外放目录说明
        if folder in ("全局", "助理系统", "规范"):
            if not a.dry_run:
                (root / folder).mkdir(parents=True, exist_ok=True)
            continue
        out.append(write_file(readme, f"# {folder}\n\n{desc}\n", a.dry_run))
    out.append(write_file(root / "规范/工作标准/README.md",
                          "# 工作标准\n\n我确认过的、适用于某类工作的质量要求（写作标准、客户沟通标准……）。\n"
                          "一类工作一个文件；本次专用要求写在事项里，不要升级成通用标准。\n", a.dry_run))
    print("\n".join(out))
    print(f"\n工作区：{root}")
    print("下一步：让 AI 逐个回读这些文件，并把 AGENTS.md 里的一句话介绍改成我确认过的版本。")


def cmd_add_domain(a: argparse.Namespace) -> None:
    root = Path(a.root).expanduser().resolve()
    ctx = {"NAME": a.name, "DATE": dt.date.today().isoformat()}
    print(write_file(root / a.name / "README.md", render(tpl("领域/README.md"), ctx), a.dry_run))
    print("提醒：别忘了在根 README.md 的「领域与事项」里加入口（只加已经存在的）。")


def cmd_add_project(a: argparse.Namespace) -> None:
    root = Path(a.root).expanduser().resolve()
    ctx = {"NAME": a.name, "DATE": dt.date.today().isoformat()}
    base = root / a.domain / a.name
    print(write_file(base / "README.md", render(tpl("事项/README.md"), ctx), a.dry_run))
    print(write_file(base / "动态.md", render(tpl("事项/动态.md"), ctx), a.dry_run))
    print("提醒：把这个事项登记到 全局/当前事项.md 和领域 README 的事项入口（先确认我真的需要持续关注它）。")


def cmd_new_day(a: argparse.Namespace) -> None:
    root = Path(a.root).expanduser().resolve()
    day = a.date or dt.date.today().isoformat()
    ctx = {"DATE": day}
    print(write_file(root / "每日归档" / f"{day}.md", render(tpl("助理系统/每日归档日志.md"), ctx), a.dry_run))


def cmd_tree(a: argparse.Namespace) -> None:
    root = Path(a.root).expanduser().resolve()
    if not root.exists():
        sys.exit(f"不存在：{root}")

    def walk(p: Path, depth: int, prefix: str = "") -> None:
        if depth < 0:
            return
        items = sorted([x for x in p.iterdir() if not x.name.startswith(".")], key=lambda x: (x.is_file(), x.name))
        for i, x in enumerate(items):
            last = i == len(items) - 1
            print(f"{prefix}{'└── ' if last else '├── '}{x.name}{'/' if x.is_dir() else ''}")
            if x.is_dir():
                walk(x, depth - 1, prefix + ("    " if last else "│   "))

    print(f"{root}/")
    walk(root, a.depth - 1)


def main() -> None:
    ap = argparse.ArgumentParser(description="AI班底 知识库骨架工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--root", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--one-line")
    p.add_argument("--tool")
    p.add_argument("--user-name")
    p.add_argument("--first-thing")
    p.add_argument("--extra-ask")
    p.add_argument("--claude", action="store_true", help="同时创建 CLAUDE.md（仅 Claude Code 需要）")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("add-domain")
    p.add_argument("--root", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_add_domain)

    p = sub.add_parser("add-project")
    p.add_argument("--root", required=True)
    p.add_argument("--domain", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_add_project)

    p = sub.add_parser("new-day")
    p.add_argument("--root", required=True)
    p.add_argument("--date")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_new_day)

    p = sub.add_parser("tree")
    p.add_argument("--root", required=True)
    p.add_argument("--depth", type=int, default=2)
    p.set_defaults(fn=cmd_tree)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
