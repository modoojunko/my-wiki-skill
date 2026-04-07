#!/usr/bin/env python3
"""页面格式校验脚本 - 检查 frontmatter 完整性和必填 section"""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """解析 YAML frontmatter，返回 (metadata, body)"""
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    metadata = {}
    for line in parts[1].strip().split("\n"):
        if ":" in line:
            key, _, value = line.partition(":")
            metadata[key.strip()] = value.strip().strip("[]")
    return metadata, parts[2].strip()


def extract_wikilinks(content: str) -> list[str]:
    """提取 [[双向链接]]"""
    return re.findall(r'\[\[([^\]]+)\]\]', content)


def validate_page(page_path: str, page_type: str = None) -> dict:
    """校验单个 wiki 页面格式"""
    path = Path(page_path).resolve()
    if not path.exists():
        return {"valid": False, "errors": [f"文件不存在: {path}"]}

    content = path.read_text(encoding="utf-8")
    errors = []
    warnings = []

    # 1. frontmatter 检查
    metadata, body = parse_frontmatter(content)
    if not metadata:
        errors.append("缺少 frontmatter（--- 包裹的 YAML 头部）")
    else:
        required_fields = ["tags", "created", "updated"]
        for field in required_fields:
            if field not in metadata:
                errors.append(f"frontmatter 缺少必填字段: {field}")

        # sources 字段检查（实体页和主题页建议有，素材页必须有）
        if page_type == "source" and "sources" not in metadata:
            warnings.append("素材摘要页建议在 frontmatter 标注来源")

    # 2. 必填 section 检查（根据页面类型）
    required_sections = {
        "entity": ["简介", "详细内容", "相关页面"],
        "topic": ["核心观点", "相关页面"],
        "source": ["核心观点", "关键概念"],
    }

    if page_type and page_type in required_sections:
        for section in required_sections[page_type]:
            if f"## {section}" not in body:
                errors.append(f"缺少必填 section: ## {section}")

    # 3. 一句话摘要检查
    if not body.startswith("#"):
        warnings.append("缺少一级标题（# 页面标题）")

    # 4. [[双向链接]] 格式检查
    wikilinks = extract_wikilinks(content)
    for link in wikilinks:
        if "|" in link:
            parts = link.split("|")
            if not parts[0].strip() or not parts[1].strip():
                warnings.append(f"双向链接格式可疑: [[{link}]]")

    # 5. body 长度检查
    if len(body) < 50:
        warnings.append("页面内容过短（< 50 字），可能需要补充")

    return {
        "valid": len(errors) == 0,
        "page": str(path),
        "page_type": page_type,
        "errors": errors,
        "warnings": warnings,
        "wikilinks": wikilinks,
        "frontmatter_fields": list(metadata.keys()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="校验 wiki 页面格式")
    parser.add_argument("--wiki-root", help="知识库根目录（用于批量校验）")
    parser.add_argument("--page-path", help="单个页面路径")
    parser.add_argument("--page-type", choices=["entity", "topic", "source"], help="页面类型")
    args = parser.parse_args()

    if args.page_path:
        result = validate_page(args.page_path, args.page_type)
    else:
        print("错误: 必须指定 --page-path")
        sys.exit(1)

    print(json.dumps(result, ensure_ascii=False, indent=2))
