#!/usr/bin/env python3
"""知识图谱生成脚本 - 扫描 [[双向链接]] 生成 Mermaid 图/HTML"""

import argparse
import html as html_mod
import json
import re
from collections import defaultdict
from pathlib import Path

TYPE_LABELS = {
    "entity": "实体",
    "topic": "主题",
    "source": "素材",
    "synthesis": "综合",
    "other": "页面",
}

TYPE_COLORS = {
    "entity": "#4A90D9",
    "topic": "#7B68EE",
    "source": "#50C878",
    "synthesis": "#FF6B6B",
    "other": "#888888",
}


def extract_wikilinks(content: str) -> list[str]:
    """提取 [[双向链接]]"""
    return re.findall(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', content)


def safe_id(name: str) -> str:
    return re.sub(r'[^\w\u4e00-\u9fff]', '_', name).replace('__', '_').strip('_') or "n"


def collect_graph_data(wiki_root: str, max_nodes: int = 30) -> dict | None:
    """收集图谱数据（节点 + 边），返回 None 表示 wiki 目录不存在。"""
    root = Path(wiki_root).resolve()
    wiki_dir = root / "wiki"

    if not wiki_dir.exists():
        return None

    nodes: dict[str, dict] = {}
    edges: dict[tuple[str, str], set] = defaultdict(set)

    for md_file in wiki_dir.rglob("*.md"):
        rel = md_file.relative_to(wiki_dir)
        content = md_file.read_text(encoding="utf-8")

        if "entities" in str(rel):
            node_type = "entity"
        elif "topics" in str(rel):
            node_type = "topic"
        elif "sources" in str(rel):
            node_type = "source"
        elif "synthesis" in str(rel):
            node_type = "synthesis"
        else:
            node_type = "other"

        name = md_file.stem
        if name in ("knowledge-graph", "overview"):
            continue

        nodes[name] = {"type": node_type, "path": str(rel)}

        for link in extract_wikilinks(content):
            if link != name:
                edges[(name, link)]

    total_wiki_pages = len(list(wiki_dir.rglob("*.md")))

    # 限制节点数
    if len(nodes) > max_nodes:
        connection_count = defaultdict(int)
        for (src, dst) in edges:
            if src in nodes:
                connection_count[src] += 1
            if dst in nodes:
                connection_count[dst] += 1

        top_nodes = set(
            sorted(connection_count.keys(), key=lambda x: connection_count[x], reverse=True)[:max_nodes]
        )
        for (src, dst) in edges:
            if src in top_nodes:
                top_nodes.add(dst)

        nodes = {k: v for k, v in nodes.items() if k in top_nodes}
        edges = {(s, d): v for (s, d), v in edges.items() if s in nodes and d in nodes}

    edges = {(s, d): v for (s, d), v in edges.items() if d in nodes}
    seen_edges = set(edges.keys())

    return {
        "root": root,
        "wiki_dir": wiki_dir,
        "nodes": nodes,
        "edges": list(seen_edges),
        "total_wiki_pages": total_wiki_pages,
        "truncated": len(nodes) != total_wiki_pages,
    }


def build_mermaid(data: dict) -> str:
    """从图谱数据生成 Mermaid 代码。"""
    nodes = data["nodes"]
    edges = data["edges"]

    lines = ["graph LR"]
    node_ids: dict[str, str] = {}
    for i, (name, info) in enumerate(nodes.items()):
        node_id = safe_id(name) or f"n{i}"
        node_ids[name] = node_id
        label = f"{name}\\n({TYPE_LABELS.get(info['type'], '')})"
        lines.append(f'    {node_id}["{label}"]')

    seen = set()
    for (src, dst) in edges:
        if (src, dst) not in seen:
            src_id = node_ids.get(src, safe_id(src))
            dst_id = node_ids.get(dst, safe_id(dst))
            lines.append(f"    {src_id} --> {dst_id}")
            seen.add((src, dst))

    return "\n".join(lines)


def build_html(data: dict, mermaid_code: str) -> str:
    """从图谱数据生成交互式 HTML。"""
    nodes = data["nodes"]
    edges = data["edges"]

    # 节点列表（用于搜索面板）
    node_items = ""
    for name, info in nodes.items():
        color = TYPE_COLORS.get(info["type"], "#888")
        label = TYPE_LABELS.get(info["type"], "页面")
        node_items += f'<li style="color:{color}" data-name="{html_mod.escape(name)}">'
        node_items += f'<span class="badge" style="background:{color}">{label}</span> '
        node_items += f'{html_mod.escape(name)}</li>\n'

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>知识图谱</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; display: flex; height: 100vh; }}
  .sidebar {{
    width: 260px; background: #1e1e2e; color: #cdd6f4; padding: 16px;
    overflow-y: auto; flex-shrink: 0; border-right: 1px solid #313244;
  }}
  .sidebar h2 {{ font-size: 14px; margin-bottom: 12px; color: #89b4fa; }}
  .stats {{ font-size: 12px; color: #a6adc8; margin-bottom: 16px; line-height: 1.8; }}
  .search-box {{
    width: 100%; padding: 8px 10px; border: 1px solid #45475a; border-radius: 6px;
    background: #313244; color: #cdd6f4; font-size: 13px; margin-bottom: 12px; outline: none;
  }}
  .search-box:focus {{ border-color: #89b4fa; }}
  .node-list {{ list-style: none; font-size: 13px; }}
  .node-list li {{ padding: 4px 0; cursor: default; }}
  .node-list li.hidden {{ display: none; }}
  .badge {{
    display: inline-block; font-size: 10px; padding: 1px 6px;
    border-radius: 3px; color: #1e1e2e; margin-right: 6px;
  }}
  .graph-area {{ flex: 1; display: flex; align-items: center; justify-content: center; background: #11111b; overflow: auto; padding: 24px; }}
  .mermaid {{ width: 100%; }}
  .legend {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 12px; }}
  .legend-item {{ display: flex; align-items: center; gap: 4px; font-size: 12px; color: #a6adc8; }}
  .legend-dot {{ width: 10px; height: 10px; border-radius: 50%; }}
</style>
</head>
<body>
<div class="sidebar">
  <h2>知识图谱</h2>
  <div class="stats">
    节点: {len(nodes)} | 关系: {len(edges)}<br>
    {"(已截断，仅显示最核心节点)" if data["truncated"] else ""}
  </div>
  <input class="search-box" type="text" placeholder="搜索节点..." id="searchInput">
  <ul class="node-list" id="nodeList">
    {node_items}
  </ul>
  <div class="legend">
    {" ".join(f'<div class="legend-item"><div class="legend-dot" style="background:{c}"></div>{l}</div>' for l, c in TYPE_LABELS.items() if any(n["type"] == k for n in nodes.values() for k, _ in [(k2, TYPE_LABELS[k2]) for k2 in TYPE_LABELS]))}
  </div>
</div>
<div class="graph-area">
  <pre class="mermaid">
{html_mod.escape(mermaid_code)}
  </pre>
</div>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
<script>
  mermaid.initialize({{ startOnLoad: true, theme: "dark", flowchart: {{ useMaxWidth: true, htmlLabels: true }} }});
  document.getElementById("searchInput").addEventListener("input", function() {{
    const q = this.value.toLowerCase();
    document.querySelectorAll("#nodeList li").forEach(li => {{
      li.classList.toggle("hidden", q !== "" && !li.dataset.name.toLowerCase().includes(q));
    }});
  }});
</script>
</body>
</html>'''


def generate_graph(wiki_root: str, max_nodes: int = 30, fmt: str = "md") -> dict:
    data = collect_graph_data(wiki_root, max_nodes)
    if data is None:
        return {"error": "wiki/ 目录不存在"}

    nodes = data["nodes"]
    edges = data["edges"]
    mermaid_code = build_mermaid(data)
    root = data["root"]

    result = {
        "status": "ok",
        "nodes": len(nodes),
        "edges": len(edges),
        "truncated": data["truncated"],
        "mermaid": mermaid_code,
    }

    if fmt == "md":
        graph_path = root / "wiki" / "knowledge-graph.md"
        graph_content = f"""# 知识图谱

> 自动生成于知识库结构化检查。展示页面间的 [[双向链接]] 关系。

```mermaid
{mermaid_code}
```

## 统计

- 节点数: {len(nodes)}
- 关系数: {len(edges)}
- 节点类型分布: {dict(TYPE_LABELS.values())}
"""
        graph_path.write_text(graph_content, encoding="utf-8")
        result["output_path"] = str(graph_path.relative_to(root))
    elif fmt == "html":
        html_content = build_html(data, mermaid_code)
        html_path = root / "wiki" / "knowledge-graph.html"
        html_path.write_text(html_content, encoding="utf-8")
        result["output_path"] = str(html_path.relative_to(root))

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成知识图谱")
    parser.add_argument("--wiki-root", required=True, help="知识库根目录路径")
    parser.add_argument("--max-nodes", type=int, default=30, help="最大节点数（默认 30）")
    parser.add_argument("--format", choices=["md", "html"], default="md", help="输出格式（默认 md）")
    args = parser.parse_args()
    result = generate_graph(args.wiki_root, args.max_nodes, args.format)
    print(json.dumps(result, ensure_ascii=False))
