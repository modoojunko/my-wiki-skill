#!/usr/bin/env python3
"""知识库结构化 Lint 脚本 - 孤立页面/断链/index 一致性"""

import argparse
import json
import re
from pathlib import Path


def extract_wikilinks(content: str) -> list[str]:
    """提取 [[双向链接]]"""
    return re.findall(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', content)


def scan_wiki_pages(wiki_root: Path) -> dict[str, dict]:
    """扫描 wiki/ 下所有 .md 文件，返回 {相对路径: {content, links}}"""
    pages = {}
    wiki_dir = wiki_root / "wiki"
    if not wiki_dir.exists():
        return pages

    for md_file in wiki_dir.rglob("*.md"):
        rel = md_file.relative_to(wiki_root)
        content = md_file.read_text(encoding="utf-8")
        links = extract_wikilinks(content)
        pages[str(rel)] = {"content": content, "links": links, "abs_path": md_file}

    return pages


def get_page_name_from_path(rel_path: str) -> str:
    """从路径提取页面名（去后缀）"""
    # wiki/entities/AI Agent.md -> AI Agent
    # wiki/sources/2026-04-07-xxx.md -> 2026-04-07-xxx
    name = Path(rel_path).stem
    return name


def get_all_page_names(pages: dict[str, dict]) -> set[str]:
    """获取所有页面名集合"""
    names = set()
    for rel_path in pages:
        names.add(get_page_name_from_path(rel_path))
    return names


def lint(wiki_root: str) -> dict:
    root = Path(wiki_root).resolve()
    report = {
        "wiki_root": str(root),
        "orphan_pages": [],
        "broken_links": [],
        "index_mismatches": {"in_index_but_missing": [], "exists_but_not_in_index": []},
        "registry_mismatches": [],
        "stats": {"total_pages": 0, "total_links": 0, "orphan_count": 0, "broken_link_count": 0},
    }

    # 扫描 wiki 页面
    pages = scan_wiki_pages(root)
    report["stats"]["total_pages"] = len(pages)

    # 收集所有被链接的目标
    all_linked_targets = set()
    link_sources = {}  # {target_name: [source_rel_paths]}
    for rel_path, info in pages.items():
        for link in info["links"]:
            all_linked_targets.add(link)
            link_sources.setdefault(link, []).append(rel_path)

    total_links = sum(len(info["links"]) for info in pages.values())
    report["stats"]["total_links"] = total_links

    # 构建页面名到路径的映射
    name_to_paths = {}
    for rel_path in pages:
        name = get_page_name_from_path(rel_path)
        name_to_paths.setdefault(name, []).append(rel_path)

    all_page_names = get_all_page_names(pages)

    # 1. 孤立页面检查（除了 knowledge-graph.md 和 overview.md，因为它们是特殊的）
    system_pages = {"knowledge-graph", "overview"}
    for rel_path, info in pages.items():
        page_name = get_page_name_from_path(rel_path)
        if page_name in system_pages:
            continue
        # 如果没有任何其他页面链接到这个页面
        is_linked = False
        for linked_target in all_linked_targets:
            if linked_target in rel_path or linked_target == page_name:
                is_linked = True
                break
        if not is_linked:
            report["orphan_pages"].append(rel_path)

    report["stats"]["orphan_count"] = len(report["orphan_pages"])

    # 2. 断链检查（[[链接]] 指向不存在的页面）
    for rel_path, info in pages.items():
        for link in info["links"]:
            # 检查是否有任何页面名包含这个链接目标
            found = False
            for page_name in all_page_names:
                if link == page_name or link in page_name or page_name in link:
                    found = True
                    break
            if not found:
                report["broken_links"].append({
                    "page": rel_path,
                    "link": link,
                })

    report["stats"]["broken_link_count"] = len(report["broken_links"])

    # 3. index.md 一致性检查
    index_path = root / "index.md"
    if index_path.exists():
        index_content = index_path.read_text(encoding="utf-8")
        index_links = extract_wikilinks(index_content)

        # index 中链接但文件不存在的
        for link in index_links:
            found = False
            for page_name in all_page_names:
                if link == page_name or link in page_name:
                    found = True
                    break
            if not found:
                report["index_mismatches"]["in_index_but_missing"].append(link)

        # wiki 中存在但 index 中未列出的（排除系统页面）
        for page_name in all_page_names:
            if page_name in system_pages:
                continue
            found = False
            for link in index_links:
                if link == page_name or page_name in link:
                    found = True
                    break
            if not found:
                # 检查 index 内容中是否提到过这个页面名
                if page_name not in index_content:
                    report["index_mismatches"]["exists_but_not_in_index"].append(page_name)

    # 4. registry 与 raw 文件一致性检查
    registry_path = root / ".wiki-registry.json"
    if registry_path.exists():
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        for source in registry.get("sources", []):
            raw_path = root / source.get("raw_path", "")
            if not raw_path.exists():
                report["registry_mismatches"].append({
                    "type": "raw_missing",
                    "raw_path": source.get("raw_path"),
                    "url": source.get("url"),
                })

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="知识库结构化检查")
    parser.add_argument("--wiki-root", required=True, help="知识库根目录路径")
    args = parser.parse_args()
    result = lint(args.wiki_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
