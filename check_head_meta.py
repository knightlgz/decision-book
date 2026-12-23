#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""页头元数据闸门：canonical / hreflang / JSON-LD / sitemap 一一对应。

建因：未济篇从辞职篇复制页头时，canonical、hreflang、og、JSON-LD 全部沿用了旧文，
      导致 sitemap 里的 URL 与页面 canonical 不一致（GSC 的 sitemap 临时错误）。
用法：python3 check_head_meta.py
退出码：0=全过；1=有错误（列出全部）
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = "https://kysonsbook.com"
ROOT = Path(__file__).parent
PUBLIC = ROOT / "public"


def page_url(rel: Path) -> str:
    if rel.name == "index.html":
        d = rel.parent
        return f"{BASE}/" if str(d) == "." else f"{BASE}/{d.as_posix()}/"
    return f"{BASE}/{rel.as_posix()}"


def swap_lang(url: str) -> str:
    if url.startswith(f"{BASE}/cn/"):
        return url.replace(f"{BASE}/cn/", f"{BASE}/", 1)
    return url.replace(f"{BASE}/", f"{BASE}/cn/", 1)


def check_page(rel: Path):
    html = (PUBLIC / rel).read_text(encoding="utf-8")
    url = page_url(rel)
    errors = []
    m = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    canonical = m.group(1) if m else ""
    if canonical != url:
        errors.append(f"canonical 应为 {url}，实际 {canonical or '缺失'}")
    links = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', html))
    if not links:
        errors.append("hreflang 三向链接缺失")
    else:
        is_cn = "/cn/" in url
        expected = {
            "zh-Hans": url if is_cn else swap_lang(url),
            "zh-Hant": swap_lang(url) if is_cn else url,
            "x-default": swap_lang(url) if is_cn else url,
        }
        for k, v in expected.items():
            if links.get(k) != v:
                errors.append(f"hreflang {k} 应为 {v}，实际 {links.get(k) or '缺失'}")
    m = re.search(r'<meta property="og:url" content="([^"]+)"', html)
    if m and canonical and m.group(1) != canonical:
        errors.append(f"og:url 应为 {canonical}，实际 {m.group(1)}")
    m = re.search(r'"mainEntityOfPage":\s*"([^"]+)"', html)
    if m and canonical and m.group(1) != canonical:
        errors.append(f"JSON-LD mainEntityOfPage 应为 {canonical}，实际 {m.group(1)}")
    return errors


def check_sitemap():
    errors = []
    p = PUBLIC / "sitemap.xml"
    if not p.exists():
        return ["public/sitemap.xml 不存在"]
    try:
        root = ET.fromstring(p.read_bytes())
    except ET.ParseError as e:
        return [f"sitemap XML 解析失败: {e}"]
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    seen = set()
    for u in root.findall("s:url", ns):
        loc = u.findtext("s:loc", namespaces=ns) or ""
        if not loc:
            errors.append("sitemap 有空 loc")
            continue
        if loc in seen:
            errors.append(f"sitemap 重复: {loc}")
        seen.add(loc)
        if not loc.startswith(BASE + "/"):
            errors.append(f"sitemap 非本站: {loc}")
            continue
        rel = loc[len(BASE) + 1:].rstrip("/")
        f = PUBLIC / rel / "index.html" if rel else PUBLIC / "index.html"
        if not f.exists():
            g = ROOT / "dist" / rel / "index.html" if rel else ROOT / "dist" / "index.html"
            if g.exists():
                f = g
        if not f.exists():
            errors.append(f"sitemap URL 无对应文件: {loc}")
    return errors


def main():
    errors = []
    for rel in sorted(PUBLIC.rglob("*.html")):
        for e in check_page(rel.relative_to(PUBLIC)):
            errors.append(f"{rel.relative_to(PUBLIC)}: {e}")
    errors += check_sitemap()
    if errors:
        print(f"❌ 页头/sitemap 闸门失败：{len(errors)} 条")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("✅ 页头/sitemap 闸门 PASS —— canonical、hreflang、JSON-LD、sitemap 全一致")


if __name__ == "__main__":
    main()
