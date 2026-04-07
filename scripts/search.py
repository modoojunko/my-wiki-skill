#!/usr/bin/env python3
"""知识库全文搜索脚本 - 替代 Grep，纯 Python stdlib 实现"""

import argparse
import json
import re
import sys
from pathlib import Path


def classify_page_type(rel_path: str) -> str:
    """根据相对路径判断页面类型"""
    parts = Path(rel_path).parts
    if len(parts) >= 2:
        sub = parts[1].lower() if len(parts) > 1 else ""
        if sub == "entities":
            return "entity"
        elif sub == "topics":
            return "topic"
        elif sub == "sources":
            return "source"
        elif sub == "synthesis":
            return "synthesis"
        elif sub == "comparisons":
            return "comparison"
    return "other"


def search_file(filepath: Path, patterns: list[re.Pattern], context_lines: int = 2) -> dict:
    """搜索单个文件，返回匹配信息"""
    try:
        content = filepath.read_text(encoding="utf-8")
    except (UnicodeDecodeError, PermissionError):
        return {"match_count": 0, "context_lines": []}

    lines = content.splitlines()
    matched_indices = []

    for i, line in enumerate(lines):
        if all(p.search(line) for p in patterns):
            matched_indices.append(i)

    if not matched_indices:
        return {"match_count": 0, "context_lines": []}

    # 提取上下文行（去重，相邻区间合并）
    context = []
    seen = set()
    for idx in matched_indices:
        start = max(0, idx - context_lines)
        end = min(len(lines), idx + context_lines + 1)
        for j in range(start, end):
            if j not in seen:
                seen.add(j)
                context.append(f"{j + 1}: {lines[j]}")

    return {"match_count": len(matched_indices), "context_lines": context}


def search(wiki_root: str, query: str, page_type: str = "all",
           max_results: int = 20, include_raw: bool = False,
           include_context: bool = True, context_lines: int = 2) -> dict:
    root = Path(wiki_root).resolve()

    if not root.exists():
        return {"error": f"知识库路径不存在: {root}", "results": [], "total_matches": 0}

    # 解析搜索词：多词空格分隔，AND 逻辑
    terms = query.strip().split()
    if not terms:
        return {"error": "搜索词不能为空", "results": [], "total_matches": 0}

    patterns = [re.compile(re.escape(term), re.IGNORECASE) for term in terms]

    # 收集搜索目标文件
    targets = []

    # 1. index.md（根目录）
    index_path = root / "index.md"
    if index_path.exists():
        targets.append((index_path, "index"))

    # 2. wiki/ 下所有 .md
    wiki_dir = root / "wiki"
    if wiki_dir.exists():
        for md_file in sorted(wiki_dir.rglob("*.md")):
            rel = md_file.relative_to(root)
            pt = classify_page_type(str(rel))
            targets.append((md_file, pt))

    # 3. raw/ 下所有文件（可选）
    if include_raw:
        raw_dir = root / "raw"
        if raw_dir.exists():
            for md_file in sorted(raw_dir.rglob("*.md")):
                targets.append((md_file, "raw"))

    # 按类型过滤
    if page_type != "all":
        type_map = {
            "entity": {"entity"},
            "topic": {"topic"},
            "source": {"source", "raw"},
            "synthesis": {"synthesis"},
            "comparison": {"comparison"},
        }
        allowed = type_map.get(page_type, {page_type})
        targets = [(fp, pt) for fp, pt in targets if pt in allowed]

    # 搜索
    results = []
    for filepath, pt in targets:
        result = search_file(filepath, patterns, context_lines if include_context else 0)
        if result["match_count"] > 0:
            rel_path = filepath.relative_to(root)
            results.append({
                "file": str(rel_path),
                "type": pt,
                "match_count": result["match_count"],
                "context_lines": result["context_lines"] if include_context else [],
            })

    # 按匹配数降序排列
    results.sort(key=lambda r: r["match_count"], reverse=True)

    total_matches = sum(r["match_count"] for r in results)

    return {
        "query": query,
        "total_files_searched": len(targets),
        "total_matching_files": len(results),
        "total_matches": total_matches,
        "results": results[:max_results],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="知识库全文搜索")
    parser.add_argument("--wiki-root", required=True, help="知识库根目录路径")
    parser.add_argument("--query", required=True, help="搜索关键词（多词空格分隔，AND 逻辑）")
    parser.add_argument("--type", default="all",
                        choices=["all", "entity", "topic", "source", "synthesis", "comparison"],
                        help="限定搜索范围（默认 all）")
    parser.add_argument("--max-results", type=int, default=20, help="最大返回数量（默认 20）")
    parser.add_argument("--include-raw", action="store_true", help="同时搜索 raw/ 目录")
    parser.add_argument("--no-context", action="store_true", help="不包含匹配行上下文")
    parser.add_argument("--context-lines", type=int, default=2, help="上下文行数（默认 2）")
    args = parser.parse_args()

    result = search(
        wiki_root=args.wiki_root,
        query=args.query,
        page_type=args.type,
        max_results=args.max_results,
        include_raw=args.include_raw,
        include_context=not args.no_context,
        context_lines=args.context_lines,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
