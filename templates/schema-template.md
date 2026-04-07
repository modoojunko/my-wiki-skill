# Wiki Schema（知识库配置规范）

> 这个文件告诉 AI 如何维护你的知识库。你可以和 AI 一起调整它。

## 知识库信息

- 主题：{{TOPIC}}
- 创建日期：{{DATE}}
- 版本：1.0

## 目录结构

```
{{WIKI_ROOT}}/
├── raw/                    # 原始素材（AI 只读，不会修改）
│   ├── articles/           # 网页文章
│   ├── tweets/             # X/Twitter 内容
│   ├── wechat/             # 微信公众号文章
│   ├── xiaohongshu/        # 小红书内容
│   ├── zhihu/              # 知乎内容
│   ├── pdfs/               # PDF 文件
│   ├── notes/              # 手写笔记/粘贴文本
│   └── assets/             # 图片等附件
├── wiki/                   # 知识库主体（AI 写，你看）
│   ├── entities/           # 实体页（人物、组织、概念）
│   ├── topics/             # 主题页（研究主题、知识领域）
│   ├── sources/            # 素材摘要页（每个素材一篇摘要）
│   ├── comparisons/        # 对比分析页
│   └── synthesis/          # 综合分析页
├── index.md                # 内容索引（目录）
├── log.md                  # 操作日志（时间线）
├── .wiki-schema.md         # 本文件（配置规范）
└── .wiki-registry.json     # 素材注册表（去重 + 统计）
```

## 页面命名规范

- 实体页：`wiki/entities/{名称}.md`
- 主题页：`wiki/topics/{主题名}.md`
- 素材摘要：`wiki/sources/{日期}-{短标题}.md`
- 对比分析：`wiki/comparisons/{对比主题}.md`
- 综合分析：`wiki/synthesis/{分析主题}.md`

## 交叉引用规范

- 页面间使用 `[[页面名]]` 语法（Obsidian 兼容的双向链接）
- 素材引用格式：`[来源: 素材标题](../sources/xxx.md)`
- 每个页面底部维护"相关页面"列表

## 页面格式规范

每个 wiki 页面应包含：

```markdown
---
tags: [标签1, 标签2]
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: [关联素材列表]
---

# 页面标题

> 一句话摘要

## 正文内容

...

## 相关页面

- [[另一个页面]]
- [[又一个页面]]
```

## Ingest（消化素材）规则

### 分级处理

根据素材长度自动分级：

**完整处理**（素材 > 1000 字）：
1. 每个新素材生成摘要页（`wiki/sources/` 下）
2. 提取 3-5 个关键概念
3. 检查是否需要创建新的实体页（`wiki/entities/`）
4. 检查是否需要创建或更新主题页（`wiki/topics/`）
5. 更新 `index.md`（添加新条目）
6. 更新 `log.md`（记录操作）

**简化处理**（素材 ≤ 1000 字）：
1. 生成摘要页（`wiki/sources/` 下）
2. 提取 1-3 个关键概念
3. 如果关键概念已有实体页，追加信息；如果没有，在摘要页中标记 `[待创建: [[概念名]]]`
4. 更新 `index.md` 和 `log.md`
5. 跳过主题页更新
