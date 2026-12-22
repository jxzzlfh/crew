#!/usr/bin/env python3
"""AI班底 · 知识库体检（只读；只用标准库）

  python3 kb_check.py --root 工作区路径 [--write]

检查：必备文件、占位符残留、AGENTS.md 是否太长、死链接、孤立文件、事项缺动态、
员工三件套、收件箱积压、每日归档断档、待确认堆积、过大文件、重名文件。
--write 会把报告存到「助理系统/体检报告-日期.md」（唯一会写入的地方）。
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path
from urllib.parse import unquote

REQUIRED = [
    "AGENTS.md", "README.md", "全局/关于我.md", "全局/人生原则文件.md", "全局/待确认.md",
    "规范/上下文使用规则.md", "助理系统/班底进度.md",
]
SPECIAL = {"我的资料", "全局", "知识与研究", "收件箱", "原始资料", "每日归档", "员工", "协作", "规范", "归档", "助理系统"}
LOGLIKE = {"员工", "每日归档", "原始资料", "归档", "我的资料", "收件箱", "助理系统", "协作"}
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"```.*?```", re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
INLINE_RE = re.compile(r"`[^`\n]*`")


def strip(t: str) -> str:
    return INLINE_RE.sub("", COMMENT_RE.sub("", FENCE_RE.sub("", t)))


def md_files(root: Path):
    for p in root.rglob("*.md"):
        if any(part.startswith(".") for part in p.relative_to(root).parts):
            continue
        yield p


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except Exception:
        return ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).expanduser().resolve()
    if not root.is_dir():
        sys.exit(f"不存在：{root}")
    today = dt.date.today()

    red: list[str] = []
    yellow: list[str] = []
    green: list[str] = []

    # 1 必备文件
    missing = [f for f in REQUIRED if not (root / f).exists()]
    if missing:
        red.append("缺少必备文件：" + "、".join(missing))
    else:
        green.append("必备文件齐全")

    # 2 AGENTS.md 体量
    ag = root / "AGENTS.md"
    if ag.exists():
        t = read(ag)
        n = t.count("\n") + 1
        if n > 150:
            yellow.append(f"AGENTS.md 有 {n} 行，偏长（建议 ≤150）。每次开工都要读，越长越冲淡重点——把细则移到 规范/ 再引用。")
        else:
            green.append(f"AGENTS.md {n} 行，体量合适")
        if "{{" in t:
            red.append("AGENTS.md 还有未替换的 {{占位符}}")
        if "（用一句话写" in t:
            yellow.append("AGENTS.md 里的“我是谁”一句话还没填")

    # 3 人生原则文件
    pr = root / "全局/人生原则文件.md"
    if pr.exists():
        t = read(pr)
        if "【草稿】" in t:
            yellow.append("人生原则文件仍标着【草稿】——你读过并改成像你说的话了吗？")
        if len(t) < 300:
            yellow.append("人生原则文件几乎是空的：AI 还不认识你（运行 crew-principles）")
        elif len(t) > 6000:
            yellow.append(f"人生原则文件 {len(t)} 字，偏长。要“准、短”，详细经历放自传，这里留提炼。")
        else:
            green.append(f"人生原则文件 {len(t)} 字")
    zi = root / "我的资料/人生自传.md"
    if not zi.exists():
        yellow.append("还没有 我的资料/人生自传.md（可选，但它是人生原则文件最好的原料：运行 crew-life-interview）")
    else:
        chapters = len(re.findall(r"^## 第.+章", read(zi), re.M))
        green.append(f"人生自传已有 {chapters} 章（共 11 条线）")

    # 4 死链接
    broken = []
    for p in md_files(root):
        t = strip(read(p))
        for m in LINK_RE.finditer(t):
            href = m.group(1)
            if re.match(r"^(https?:|mailto:|#|tel:|obsidian:|feishu:)", href):
                continue
            target = unquote(href.split("#")[0])
            if not target:
                continue
            tp = (p.parent / target).resolve()
            if not tp.exists():
                broken.append(f"{p.relative_to(root)} → {href}")
    if broken:
        red.append(f"死链接 {len(broken)} 个：\n    - " + "\n    - ".join(broken[:15]) + ("\n    - …" if len(broken) > 15 else ""))
    else:
        green.append("没有死链接")

    # 5 孤立文件（没有被任何 README/AGENTS 链接到，且不在日志类目录）
    linked: set[Path] = set()
    for p in md_files(root):
        t = strip(read(p))
        for m in LINK_RE.finditer(t):
            href = m.group(1)
            if re.match(r"^(https?:|mailto:|#)", href):
                continue
            tp = (p.parent / unquote(href.split("#")[0])).resolve()
            linked.add(tp)
    orphans = []
    for p in md_files(root):
        rel = p.relative_to(root)
        if rel.parts[0] in LOGLIKE or p.name in ("README.md", "AGENTS.md", "CLAUDE.md", "动态.md"):
            continue
        if p.resolve() not in linked:
            orphans.append(str(rel))
    if orphans:
        yellow.append(f"孤立文件 {len(orphans)} 个（没有任何入口链接到它，AI 很可能找不到）：\n    - " + "\n    - ".join(orphans[:12]))
    else:
        green.append("没有孤立文件")

    # 6 事项缺动态
    for d in root.iterdir():
        if not d.is_dir() or d.name.startswith(".") or d.name in SPECIAL:
            continue
        for proj in d.iterdir():
            if proj.is_dir() and (proj / "README.md").exists() and not (proj / "动态.md").exists():
                yellow.append(f"事项「{d.name}/{proj.name}」有 README 但没有 动态.md")
            if proj.is_dir() and (proj / "README.md").exists():
                if "（我确认的" in read(proj / "README.md") or "（解决什么问题" in read(proj / "README.md"):
                    yellow.append(f"事项「{d.name}/{proj.name}」README 还是空模板，没填真实内容")

    # 7 员工三件套
    emp = root / "员工"
    if emp.is_dir():
        for e in sorted(x for x in emp.iterdir() if x.is_dir()):
            lack = [f for f in ("岗位原则文件.md", "工作笔记.md", "工作日志.md") if not (e / f).exists()]
            if lack:
                red.append(f"员工「{e.name}」缺：{'、'.join(lack)}")
            else:
                t = read(e / "岗位原则文件.md")
                tbd = t.split("## 待补充")[-1] if "## 待补充" in t else ""
                pending = len([l for l in tbd.splitlines() if l.strip().startswith(("-", "1", "2", "3", "4", "5", "6", "7", "8"))])
                notes = len(read(e / "工作笔记.md").splitlines())
                green.append(f"员工「{e.name}」三件套齐全；待补充 {pending} 项；笔记 {notes} 行")

    # 8 收件箱积压
    inbox = root / "收件箱"
    if inbox.is_dir():
        items = [p for p in inbox.rglob("*") if p.is_file() and p.name != "README.md" and not p.name.startswith(".")]
        if items:
            oldest = min(dt.date.fromtimestamp(p.stat().st_mtime) for p in items)
            age = (today - oldest).days
            msg = f"收件箱积压 {len(items)} 项，最早 {age} 天前"
            (red if age > 14 else yellow if age > 3 else green).append(msg + ("（该归档了）" if age > 3 else ""))
        else:
            green.append("收件箱是空的")

    # 9 每日归档断档
    logs = sorted(p for p in (root / "每日归档").glob("20??-??-??.md")) if (root / "每日归档").is_dir() else []
    if logs:
        last = dt.date.fromisoformat(logs[-1].stem)
        gap = (today - last).days
        (red if gap > 14 else yellow if gap > 3 else green).append(f"最近一次每日归档：{last}（{gap} 天前），共 {len(logs)} 份日志")
    else:
        yellow.append("还没有任何每日归档日志（运行 crew-daily-archive 跑通第一次）")

    # 10 待确认堆积
    pend = root / "全局/待确认.md"
    if pend.exists():
        t = read(pend).split("## 已处理")[0]
        n = len(re.findall(r"^### (?!\[需要确认)", t, re.M))
        if n > 10:
            red.append(f"待确认堆了 {n} 条，AI 在拿“没确认的东西”工作，请集中清一次")
        elif n > 5:
            yellow.append(f"待确认有 {n} 条，找个时间过一遍")
        else:
            green.append(f"待确认 {n} 条")

    # 11 过大文件（对 AI 开工要读的文件）
    for rel in ["全局", "规范"]:
        d = root / rel
        if d.is_dir():
            for p in d.rglob("*.md"):
                if p.stat().st_size > 30_000:
                    yellow.append(f"{p.relative_to(root)} 有 {p.stat().st_size//1000}KB，太大，AI 每次读会很吃力——拆分或提炼")
    for p in md_files(root):
        if p.name == "README.md" and p.stat().st_size > 20_000:
            yellow.append(f"{p.relative_to(root)} 的 README 有 {p.stat().st_size//1000}KB，入口应该短")

    # 12 重名文件（可能出现多个“当前版本”）
    names: dict[str, list[str]] = {}
    for p in md_files(root):
        rel = p.relative_to(root)
        if p.name in ("README.md", "动态.md", "工作笔记.md", "工作日志.md", "岗位原则文件.md", "启动指令.md") or rel.parts[0] in LOGLIKE:
            continue
        names.setdefault(p.name, []).append(str(rel))
    for n, ps in names.items():
        if len(ps) > 1:
            yellow.append(f"同名文件「{n}」出现在多处，确认谁是“当前版本”：{'; '.join(ps)}")

    # 13 占位符残留
    for rel in REQUIRED:
        p = root / rel
        if p.exists() and re.search(r"\{\{[A-Z_]+\}\}", read(p)):
            red.append(f"{rel} 有未替换的 {{{{占位符}}}}")

    out = [f"# 知识库体检 {today}", "", f"工作区：`{root}`", ""]
    out += [f"## 🔴 要处理（{len(red)}）"] + ([f"- {x}" for x in red] or ["- 无"]) + [""]
    out += [f"## 🟡 建议（{len(yellow)}）"] + ([f"- {x}" for x in yellow] or ["- 无"]) + [""]
    out += [f"## 🟢 正常（{len(green)}）"] + ([f"- {x}" for x in green] or ["- 无"]) + [""]
    out += ["> 这只是“结构体检”。内容对不对、AI 是不是真的读对了，要用 crew-checkup 的四问 + 新人测试 + 跨会话恢复测试。"]
    report = "\n".join(out)
    print(report)
    if a.write:
        dest = root / "助理系统" / f"体检报告-{today}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(report + "\n", encoding="utf-8")
        print(f"\n已写入 {dest}")


if __name__ == "__main__":
    main()
