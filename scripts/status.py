#!/usr/bin/env python3
"""知识库状态统计脚本"""

import argparse
import json
from datetime import datetime
from pathlib import Path


def get_status(wiki_root: str) -> dict:
    root = Path(wiki_root).resolve()
    report = {
        "wiki_root": str(root),
        "valid": False,
        "exists": root.exists(),
    }

    if not root.exists():
        return report

    schema_path = root / ".wiki-schema.md"
    if not schema_path.exists():
        report["error"] = "缺少 .wiki-schema.md，不是有效的知识库"
        return report

    report["valid"] = True

    # 统计各类型文件数
    stats = {}
    wiki_dir = root / "wiki"
    if wiki_dir.exists():
        for subdir in ["entities", "topics", "sources", "comparisons", "synthesis"]:
            dir_path = wiki_dir / subdir
            if dir_path.exists():
                count = len(list(dir_path.glob("*.md")))
                stats[subdir] = count
            else:
                stats[subdir] = 0

    # raw 素材统计
    raw_dir = root / "raw"
    if raw_dir.exists():
        raw_count = 0
        raw_by_category = {}
        for subdir in raw_dir.iterdir():
            if subdir.is_dir():
                count = len(list(subdir.glob("*")))
                raw_by_category[subdir.name] = count
                raw_count += count
        stats["raw_total"] = raw_count
        stats["raw_by_category"] = raw_by_category

    report["stats"] = stats

    # 读取 registry
    registry_path = root / ".wiki-registry.json"
    if registry_path.exists():
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        report["registry_stats"] = registry.get("stats", {})
        report["created"] = registry.get("created", "未知")
        report["topic"] = registry.get("topic", "未知")
    else:
        report["registry_stats"] = {}
        report["created"] = "未知"
        report["topic"] = "未知"

    # 读取最近 5 条日志
    log_path = root / "log.md"
    if log_path.exists():
        log_content = log_path.read_text(encoding="utf-8")
        # 日志格式: 每条以 ## 开头，按日期倒序
        entries = []
        for line in log_content.split("\n"):
            if line.startswith("## "):
                entries.append(line[3:].strip())
        report["recent_logs"] = entries[:5]
    else:
        report["recent_logs"] = []

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="知识库状态统计")
    parser.add_argument("--wiki-root", required=True, help="知识库根目录路径")
    args = parser.parse_args()
    result = get_status(args.wiki_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
