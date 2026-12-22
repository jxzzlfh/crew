# AI班底（Crew）

> **先打底座，再招员工，最后成班。**
> 一套带零基础用户一步步搭出「真正认识你的个人 AI 员工」的 skill 套装：15 个 skill（1 个总控 + 14 个分工），工具无关（Codex、Claude Code、Cursor、Grok Build 等能读 skill 的工具都能用）。

## 安装

### 方式 1：一行命令（推荐）

```bash
curl -fsSL https://raw.githubusercontent.com/jxzzlfh/crew/main/install.sh | bash
```

会把仓库克隆到 `~/.crew`，再把 15 个 `crew-*` skill 软链接到 `~/.agents/skills`（以及已存在的 `~/.claude/skills`、`~/.codex/skills`）。已有同名目录不会被覆盖。后续更新：再运行一次同样的命令。

### 方式 2：先 clone，再安装

```bash
git clone https://github.com/jxzzlfh/crew.git ~/.crew
bash ~/.crew/install.sh                      # 软链接
bash ~/.crew/install.sh --copy               # 或复制
bash ~/.crew/install.sh --target 某个skills目录  # 指定目录
bash ~/.crew/install.sh --list               # 查看安装情况
bash ~/.crew/install.sh --uninstall          # 卸载（只删软链接）
```

### 方式 3：手动

把仓库里的 15 个 `crew-*` 文件夹复制到你的 AI 工具的 skills 目录即可。

### 更新

```bash
git -C ~/.crew pull --ff-only
```
软链接安装的会自动生效；复制安装的需重新运行 `install.sh --copy`（已存在的目录不会被覆盖，需先删除旧目录）。

## 开始使用

新开一个会话，对 AI 说：

> 加载 crew-hub，带我搭个人 AI 员工。

之后只说「继续」。完整用法见 [`crew-hub/README.md`](crew-hub/README.md)、[使用说明书](crew-hub/docs/使用说明书.md)、[场景与示例](crew-hub/docs/场景与示例.md)、[多员工协作指南](crew-hub/docs/多员工协作指南.md)、[速查卡](crew-hub/docs/速查卡.md)。

## 15 个 skill

| 阶段 | skill | 作用 |
|---|---|---|
| 总控 | `crew-hub` | 判断阶段、路由、维护进度 |
| 0 起航 | `crew-onboarding` | 选工具、建文件夹、定红线 |
| 1 打底座 | `crew-kb-scaffold` | 知识库骨架 + AGENTS.md |
| 2 认识我 | `crew-life-interview` / `crew-principles` | 人生自传访谈 / 人生原则文件 |
| 3 接资料 | `crew-intake` | 盘点→小样本→批量入库 |
| 4 养习惯 | `crew-daily-archive` | 实时沉淀 / 今日归档 / 周复盘 |
| 5 招员工 | `crew-role-builder` / `crew-skill-forge` / `crew-task-desk` | 定岗 / 造技能 / 交活验收 |
| 6 成班底 | `crew-team-setup` / `crew-team-ops` / `crew-board` | 搭团队 / 运转 / 七席私董会 |
| 维护 | `crew-checkup` / `crew-rescue` | 体检 / 救场 |

## 脚本（只用 Python 标准库）

- `crew-kb-scaffold/scripts/crew_kb.py`：生成知识库骨架（已有文件不覆盖）
- `crew-checkup/scripts/kb_check.py`：只读体检
- `crew-intake/scripts/inventory.py`：资料盘点（不读内容）

## 来源

方法来自生财有术《个人 AI 助理·大航海实战手册》、破局俱乐部个人 AI 员工锻造营与社区帖子、易洋「人生自传访谈」skill。本仓库是转述与重新组织，详见 [素材来源](crew-hub/docs/素材来源.md)。
