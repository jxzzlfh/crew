#!/usr/bin/env python3
"""AI班底 · 资料盘点（只读；只用标准库；默认不读文件内容）

  python3 inventory.py --path 目录 [--path 目录2 ...] [--hash] [--top 15] [--write 工作区路径]

做什么：数每个目录有多少文件、什么类型、多大、新旧；找大文件、疑似重复、疑似敏感文件名。
不做什么：不读正文、不上传、不修改任何文件。--hash 会在本机计算文件指纹用来找真正重复的文件（仍不外传）。
--write 会把结果存成「<工作区>/助理系统/资料盘点-日期.md」。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".Trash", "Library", ".cache", ".idea", ".vscode", "$RECYCLE.BIN"}
SENSITIVE = ["密码", "口令", "身份证", "护照", "银行", "银行卡", "账单", "工资", "病历", "体检", "合同", "passwd", "password", "secret", "token", "id_rsa", "credential", ".env", "私钥", "密钥", "key"]
KINDS = {
    "文档": {".md", ".txt", ".doc", ".docx", ".pdf", ".pages", ".rtf", ".epub"},
    "表格": {".xls", ".xlsx", ".csv", ".numbers"},
    "演示": {".ppt", ".pptx", ".key"},
    "图片": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".bmp"},
    "音频": {".mp3", ".m4a", ".wav", ".aac", ".flac"},
    "视频": {".mp4", ".mov", ".mkv", ".avi"},
    "代码/数据": {".py", ".js", ".ts", ".json", ".html", ".xml", ".yaml", ".yml", ".sql"},
    "压缩包": {".zip", ".rar", ".7z", ".tar", ".gz"},
}


def kind_of(ext: str) -> str:
    for k, exts in KINDS.items():
        if ext in exts:
            return k
    return "其他"


def human(n: int) -> str:
    for u in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.0f}{u}" if u == "B" else f"{n:.1f}{u}"
        n /= 1024
    return f"{n:.1f}TB"


def sha(p: Path) -> str:
    h = hashlib.sha1()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(base: Path, do_hash: bool, top: int) -> list[str]:
    files: list[Path] = []
    for p in base.rglob("*"):
        try:
            rel = p.relative_to(base)
        except ValueError:
            continue
        if any(part in SKIP_DIRS or part.startswith(".") for part in rel.parts):
            continue
        if p.is_file():
            files.append(p)
    out = [f"## 📂 {base}", ""]
    if not files:
        return out + ["（没有文件）", ""]

    total = sum(f.stat().st_size for f in files)
    mt = [dt.date.fromtimestamp(f.stat().st_mtime) for f in files]
    out.append(f"- 文件数：**{len(files)}**　总大小：**{human(total)}**　最旧：{min(mt)}　最新：{max(mt)}")
    out.append("")

    kinds = Counter(); ksize = Counter(); exts = Counter()
    for f in files:
        k = kind_of(f.suffix.lower())
        kinds[k] += 1; ksize[k] += f.stat().st_size; exts[f.suffix.lower() or "(无扩展名)"] += 1
    out += ["| 类型 | 数量 | 大小 |", "|---|---|---|"]
    for k, n in kinds.most_common():
        out.append(f"| {k} | {n} | {human(ksize[k])} |")
    out += ["", "常见扩展名：" + "、".join(f"{e}×{n}" for e, n in exts.most_common(8)), ""]

    # 一级子目录
    sub = defaultdict(lambda: [0, 0])
    for f in files:
        parts = f.relative_to(base).parts
        key = parts[0] if len(parts) > 1 else "(根目录直属)"
        sub[key][0] += 1; sub[key][1] += f.stat().st_size
    out += ["| 一级子目录 | 文件数 | 大小 |", "|---|---|---|"]
    for k, (n, s) in sorted(sub.items(), key=lambda x: -x[1][0])[:top]:
        out.append(f"| {k} | {n} | {human(s)} |")
    out.append("")

    big = sorted(files, key=lambda f: -f.stat().st_size)[:5]
    out += ["最大的 5 个文件：", *[f"- {human(f.stat().st_size)}　{f.relative_to(base)}" for f in big], ""]

    sens = [f for f in files if any(s in f.name.lower() for s in SENSITIVE)]
    if sens:
        out += [f"⚠️ 文件名疑似敏感（{len(sens)} 个，**默认不要交给云端模型**，先问主人）：", *[f"- {f.relative_to(base)}" for f in sens[:15]], ""]

    # 疑似重复
    if do_hash:
        by = defaultdict(list)
        for f in files:
            if f.stat().st_size > 0:
                try:
                    by[(f.stat().st_size, sha(f))].append(f)
                except Exception:
                    pass
        dups = [v for v in by.values() if len(v) > 1]
        out.append(f"完全重复（内容指纹一致）：{len(dups)} 组")
        for g in dups[:8]:
            out.append("- " + " ＝ ".join(str(x.relative_to(base)) for x in g[:3]))
    else:
        by = defaultdict(list)
        for f in files:
            by[(f.name, f.stat().st_size)].append(f)
        dups = [v for v in by.values() if len(v) > 1]
        out.append(f"疑似重复（同名同大小）：{len(dups)} 组（加 --hash 可精确判断）")
        for g in dups[:8]:
            out.append("- " + " ＝ ".join(str(x.relative_to(base)) for x in g[:3]))
    out.append("")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", action="append", required=True)
    ap.add_argument("--hash", action="store_true")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--write", help="工作区根目录；给了就把报告存到 助理系统/资料盘点-日期.md")
    a = ap.parse_args()

    out = [f"# 资料盘点 {dt.date.today()}", "", "> 只统计文件名、类型、大小、时间；没有读取任何文件内容。", ""]
    for p in a.path:
        base = Path(p).expanduser().resolve()
        if not base.is_dir():
            out += [f"## ❌ {p} 不是目录或不存在", ""]
            continue
        out += scan(base, a.hash, a.top)
    out += ["## 下一步", "1. 对每个目录判断：价值（高/中/低）、敏感度、是否值得入库。", "2. 先选一个小样本（3–5 份）走通整条入库流程，再批量。"]
    text = "\n".join(out)
    print(text)
    if a.write:
        dest = Path(a.write).expanduser().resolve() / "助理系统" / f"资料盘点-{dt.date.today()}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text + "\n", encoding="utf-8")
        print(f"\n已写入 {dest}", file=sys.stderr)


if __name__ == "__main__":
    main()
