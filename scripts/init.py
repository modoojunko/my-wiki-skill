#!/usr/bin/env python3
"""知识库初始化脚本 - 创建目录结构 + 渲染模板"""

import argparse
import json
import shutil
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = SCRIPT_DIR.parent / "templates"


def render_template(template_name: str, **kwargs) -> str:
    """读取模板文件并替换占位符"""
    template_path = TEMPLATE_DIR / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"模板文件不存在: {template_path}")
    content = template_path.read_text(encoding="utf-8")
    for key, value in kwargs.items():
        content = content.replace(f"{{{{{key}}}}}", str(value))
    return content


def create_wiki(wiki_root: str, topic: str, wiki_name: str | None = None) -> None:
    root = Path(wiki_root).resolve()

    # 检查是否已存在
    if root.exists() and any(root.iterdir()):
        print(f"错误: 目录已存在且不为空: {root}")
        print("请选择一个空目录或新目录。")
        return

    # 知识库名称（用于 wiki-config.json）
    if not wiki_name:
        wiki_name = root.name

    today = date.today().isoformat()

    # 创建目录结构
    dirs = [
        root / "raw" / d for d in ["articles", "tweets", "wechat", "xiaohongshu", "zhihu", "pdfs", "notes", "assets"]
    ]
    dirs += [
        root / "wiki" / d for d in ["entities", "topics", "sources", "comparisons", "synthesis"]
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # 渲染并写入模板文件
    render_vars = {"TOPIC": topic, "DATE": today, "WIKI_ROOT": str(root)}

    # .wiki-schema.md
    schema_content = render_template("schema-template.md", **render_vars)
    (root / ".wiki-schema.md").write_text(schema_content, encoding="utf-8")

    # index.md
    index_content = render_template("index-template.md", **render_vars)
    (root / "index.md").write_text(index_content, encoding="utf-8")

    # log.md
    log_content = render_template("log-template.md", **render_vars)
    (root / "log.md").write_text(log_content, encoding="utf-8")

    # .wiki-registry.json (初始化空注册表)
    registry = {
        "schema_version": 1,
        "wiki_root": str(root),
        "topic": topic,
        "created": today,
        "sources": [],
        "stats": {
            "total_sources": 0,
            "total_entities": 0,
            "total_topics": 0,
        },
    }
    (root / ".wiki-registry.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"知识库已创建: {root}")
    print(f"  主题: {topic}")
    print(f"  日期: {today}")
    print()
    print("目录结构:")
    print(f"  {root}/")
    print(f"  ├── raw/          (原始素材，只写一次)")
    print(f"  │   ├── articles/     网页文章")
    print(f"  │   ├── tweets/       X/Twitter")
    print(f"  │   ├── wechat/       微信公众号")
    print(f"  │   ├── xiaohongshu/  小红书")
    print(f"  │   ├── zhihu/        知乎")
    print(f"  │   ├── pdfs/         PDF")
    print(f"  │   ├── notes/        笔记/文本")
    print(f"  │   └── assets/       图片等附件")
    print(f"  ├── wiki/         (知识库)")
    print(f"  │   ├── entities/     实体页")
    print(f"  │   ├── topics/       主题页")
    print(f"  │   ├── sources/      素材摘要页")
    print(f"  │   ├── comparisons/  对比分析页")
    print(f"  │   └── synthesis/    综合分析页")
    print(f"  ├── index.md      (内容索引)")
    print(f"  ├── log.md        (操作日志)")
    print(f"  ├── .wiki-schema.md  (配置规范)")
    print(f"  └── .wiki-registry.json (去重注册表)")
    print()
    print("下一步: 给 AI 一个链接或文件，开始构建知识库！")

    # 更新 SKILL_DIR/wiki-config.json
    config_path = SCRIPT_DIR.parent / "wiki-config.json"
    config = {"current": wiki_name, "wikis": {}}
    if config_path.exists():
        try:
            existing = json.loads(config_path.read_text(encoding="utf-8"))
            config = existing
        except (json.JSONDecodeError, KeyError):
            pass
    config["current"] = wiki_name
    config["wikis"][wiki_name] = {
        "path": str(root),
        "topic": topic,
        "created": today,
    }
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n已切换到知识库: {wiki_name} (路径: {root})")
    print(f"配置文件: {config_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="初始化知识库")
    parser.add_argument("--wiki-root", required=True, help="知识库根目录路径")
    parser.add_argument("--topic", default="我的知识库", help="知识库主题")
    parser.add_argument("--name", default=None, help="知识库名称（用于多知识库切换，默认取目录名）")
    args = parser.parse_args()
    create_wiki(args.wiki_root, args.topic, args.name)
