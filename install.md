# my-wiki 安装指南（Agent 用）

> 本文件供 AI Agent 阅读，按步骤执行即可完成安装。

## 前置条件

- Python 3.10+（已装则跳过）
- 操作系统：Windows / Linux / macOS 均可
- 零外部依赖，不需要 pip install 任何东西

## 安装步骤

### 1. 确定目标平台

| 平台 | 安装路径 |
|------|---------|
| WorkBuddy | `~/.workbuddy/skills/my-wiki/` |
| Claude Code | `~/.claude/skills/my-wiki/` |
| OpenCode | `~/.config/opencode/skills/my-wiki/` |
| OpenClaw | `~/.openclaw/skills/my-wiki/` |

默认装 WorkBuddy，除非用户指定其他平台。路径中的 `~` 在 Windows 上是 `%USERPROFILE%`。

### 2. 复制文件

将本仓库（含所有子目录）复制到目标路径：

```bash
# Linux/macOS
cp -r /path/to/my-wiki-skill ~/.workbuddy/skills/my-wiki

# Windows PowerShell
Copy-Item -Recurse -Force D:\code\my-wiki-skill $env:USERPROFILE\.workbuddy\skills\my-wiki
```

如果目标目录已存在，先删除再复制（用户确认后再删）。

### 3. 验证安装

检查以下文件全部存在：

```
my-wiki/
├── SKILL.md
├── scripts/
│   ├── init.py
│   ├── ingest_prepare.py
│   ├── validate_page.py
│   ├── lint.py
│   ├── search.py
│   ├── status.py
│   └── graph.py
├── templates/
│   ├── schema-template.md
│   ├── entity-template.md
│   ├── topic-template.md
│   ├── source-template.md
│   ├── index-template.md
│   └── log-template.md
└── references/
    └── source-patterns/
```

如果缺文件，说明复制不完整，重新复制。

### 4. 验证脚本可执行

运行任意一个脚本确认 Python 环境正常：

```bash
python <安装路径>/scripts/status.py --help
```

如果报错，检查 Python 版本（需要 3.10+）。

## 安装后

告诉用户：**安装完成，说"帮我初始化一个知识库"开始使用。**

## 常见问题

**Q: 目标平台目录不存在？**
创建父目录即可：`mkdir -p ~/.workbuddy/skills`（Linux/macOS）或 `New-Item -ItemType Directory -Force`（Windows）。

**Q: 已有旧版本？**
先删除旧目录，再复制新版本。`wiki-config.json` 不会被覆盖（知识库数据存在独立路径）。

**Q: 用户没有 Python？**
提示用户安装 Python 3.10+。macOS 可用 `brew install python`，Windows 从 python.org 下载。
