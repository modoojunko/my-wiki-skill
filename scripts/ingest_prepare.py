#!/usr/bin/env python3
"""Ingest 前置脚本 - URL 去重 + raw 保存 + 返回素材元数据"""

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


def load_registry(wiki_root: Path) -> dict:
    registry_path = wiki_root / ".wiki-registry.json"
    if not registry_path.exists():
        return {"schema_version": 1, "sources": [], "stats": {"total_sources": 0, "total_entities": 0, "total_topics": 0}}
    return json.loads(registry_path.read_text(encoding="utf-8"))


def save_registry(wiki_root: Path, registry: dict) -> None:
    registry_path = wiki_root / ".wiki-registry.json"
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2), encoding="utf-8")


def content_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def classify_url(url: str) -> str:
    """根据 URL 域名分类到 raw 子目录"""
    if not url:
        return "notes"
    parsed = urlparse(url)
    domain = parsed.hostname or ""
    if "twitter.com" in domain or "x.com" in domain:
        return "tweets"
    elif "weixin.qq.com" in domain or "mp.weixin.qq.com" in domain:
        return "wechat"
    elif "xiaohongshu.com" in domain or "xhslink.com" in domain:
        return "xiaohongshu"
    elif "zhihu.com" in domain:
        return "zhihu"
    elif "youtube.com" in domain or "youtu.be" in domain:
        return "articles"
    else:
        return "articles"


def classify_file(filepath: str) -> str:
    """根据文件扩展名分类到 raw 子目录"""
    ext = Path(filepath).suffix.lower()
    mapping = {
        ".pdf": "pdfs",
        ".md": "notes",
        ".txt": "notes",
        ".html": "articles",
        ".htm": "articles",
    }
    return mapping.get(ext, "notes")


def slugify(text: str, max_len: int = 50) -> str:
    """生成安全的文件名"""
    # 去除特殊字符，保留中文、字母、数字
    text = re.sub(r'[^\w\u4e00-\u9fff\-]', '', text)
    text = text.strip('-_')
    if len(text) > max_len:
        text = text[:max_len]
    return text or "untitled"


def check_duplicate(wiki_root: Path, url: str = None, file_hash: str = None) -> dict | None:
    """检查是否已 ingest 过该素材，返回已存在的记录或 None"""
    registry = load_registry(wiki_root)
    for source in registry.get("sources", []):
        if url and source.get("url") == url:
            return source
        if file_hash and source.get("content_hash") == file_hash:
            return source
    return None


def prepare_ingest(wiki_root: str, url: str = None, file: str = None, text: str = None,
                   title: str = None, force: bool = False) -> None:
    root = Path(wiki_root).resolve()

    # 验证知识库存在
    if not (root / ".wiki-schema.md").exists():
        print("错误: 不是一个有效的知识库目录，缺少 .wiki-schema.md")
        sys.exit(1)

    today = date.today().isoformat()

    # 确定输入来源
    if url:
        # URL 去重检查
        dup = check_duplicate(root, url=url)
        if dup and not force:
            print(f"重复素材检测:")
            print(f"  URL: {url}")
            print(f"  已于 {dup.get('digest_date', '未知日期')} 消化过")
            print(f"  原始文件: {dup.get('raw_path', '未知')}")
            print(f"如需强制重新消化，请使用 --force 参数。")
            sys.exit(0)
        category = classify_url(url)
        source_text = f"来源: {url}\n\n(请 AI 提取网页内容后，将正文粘贴在下方)\n\n---\n正文待填充"
        source_type = "url"
        display_title = title or slugify(urlparse(url).path)
    elif file:
        file_path = Path(file).resolve()
        if not file_path.exists():
            print(f"错误: 文件不存在: {file}")
            sys.exit(1)
        file_content = file_path.read_text(encoding="utf-8")
        file_hash = content_hash(file_content)
        # 文件内容去重检查
        dup = check_duplicate(root, file_hash=file_hash)
        if dup and not force:
            print(f"重复素材检测:")
            print(f"  文件: {file}")
            print(f"  内容哈希与 {dup.get('raw_path', '未知')} 相同")
            print(f"  已于 {dup.get('digest_date', '未知日期')} 消化过")
            print(f"如需强制重新消化，请使用 --force 参数。")
            sys.exit(0)
        category = classify_file(str(file_path))
        source_text = file_content
        source_type = "file"
        display_title = title or file_path.stem
    elif text:
        file_hash = content_hash(text)
        dup = check_duplicate(root, file_hash=file_hash)
        if dup and not force:
            print(f"重复素材检测:")
            print(f"  内容哈希与 {dup.get('raw_path', '未知')} 相同")
            print(f"  已于 {dup.get('digest_date', '未知日期')} 消化过")
            print(f"如需强制重新消化，请使用 --force 参数。")
            sys.exit(0)
        category = "notes"
        source_text = text
        source_type = "text"
        display_title = title or slugify(text[:100])
    else:
        print("错误: 必须提供 --url、--file 或 --text 中的一个")
        sys.exit(1)

    # 保存原始素材到 raw/
    raw_dir = root / "raw" / category
    raw_dir.mkdir(parents=True, exist_ok=True)
    safe_title = slugify(display_title)
    raw_filename = f"{today}-{safe_title}.md"
    raw_path = raw_dir / raw_filename

    # 避免文件名冲突
    counter = 1
    while raw_path.exists():
        raw_filename = f"{today}-{safe_title}-{counter}.md"
        raw_path = raw_dir / raw_filename
        counter += 1

    # 写入原始素材
    header_parts = [f"日期: {today}", f"分类: {category}"]
    if url:
        header_parts.append(f"URL: {url}")
    if file:
        header_parts.append(f"原文件: {file}")
    header = "\n".join(header_parts)
    raw_path.write_text(f"{header}\n\n---\n\n{source_text}", encoding="utf-8")

    # 更新 registry
    registry = load_registry(root)
    registry["sources"].append({
        "url": url,
        "raw_path": str(raw_path.relative_to(root)),
        "digest_date": today,
        "content_hash": file_hash or content_hash(source_text),
        "title": display_title,
        "source_type": source_type,
        "category": category,
    })
    registry["stats"]["total_sources"] = len(registry["sources"])
    save_registry(root, registry)

    # 输出 JSON 元数据给 AI
    result = {
        "status": "ok",
        "raw_path": str(raw_path.relative_to(root)),
        "category": category,
        "title": display_title,
        "content_length": len(source_text),
        "is_long": len(source_text) > 1000,
        "source_type": source_type,
        "digest_date": today,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest 前置处理")
    parser.add_argument("--wiki-root", required=True, help="知识库根目录路径")
    parser.add_argument("--url", help="素材 URL")
    parser.add_argument("--file", help="本地文件路径")
    parser.add_argument("--text", help="直接粘贴的文本内容")
    parser.add_argument("--title", help="素材标题（可选）")
    parser.add_argument("--force", action="store_true", help="强制覆盖已有素材")
    args = parser.parse_args()
    prepare_ingest(args.wiki_root, args.url, args.file, args.text, args.title, args.force)
