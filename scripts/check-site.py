"""Verify generated metadata, links, anchors and translated document coverage.

Japanese adaptation of awesome-gamedev-agent-skills. See LICENSE and NOTICE.
"""
from __future__ import annotations

import re
import sys
import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import upstream_inventory as inventory

ROOT = Path(__file__).resolve().parents[1]

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
BASE = (
    sys.argv[2]
    if len(sys.argv) > 2
    else "http://127.0.0.1:8000"
).rstrip("/")

title_re = re.compile(r"<title>(.*?)</title>", re.S)
desc_re = re.compile(r'<meta name="description" content="(.*?)">', re.S)
canon_re = re.compile(r'<link rel="canonical" href="(.*?)">')

pages = sorted(OUT.rglob("index.html"))
titles, descs, problems = [], [], []

for p in pages:
    t = title_re.search(html := p.read_text(encoding="utf-8"))
    d = desc_re.search(html)
    c = canon_re.search(html)
    rel = p.relative_to(OUT).parent.as_posix()
    expect = f"{BASE}/" if rel == "." else f"{BASE}/{rel}/"

    if not t or not t.group(1).strip():
        problems.append(f"{rel}: missing title")
    else:
        titles.append(t.group(1).strip())
    if not d or not d.group(1).strip():
        problems.append(f"{rel}: missing description")
    else:
        descs.append(d.group(1).strip())
        if len(d.group(1)) > 165:
            problems.append(f"{rel}: description {len(d.group(1))} chars (>165)")
    if not c:
        problems.append(f"{rel}: missing canonical")
    elif c.group(1) != expect:
        problems.append(f"{rel}: canonical {c.group(1)!r} != {expect!r}")
    if 'lang="ja"' not in html:
        problems.append(f"{rel}: missing lang attribute")
    if 'class="skip"' not in html:
        problems.append(f"{rel}: missing skip link")
    if not re.search(r'data-original href="https://(?:github.com/gamedev-skills|gamedev-skills.github.io)/', html):
        problems.append(f"{rel}: missing upstream link")
    if not re.search("[ぁ-んァ-ヶ一-龯]", html):
        problems.append(f"{rel}: missing Japanese text")

print(f"pages checked: {len(pages)}")
print(f"unique titles: {len(set(titles))}/{len(titles)}")
print(f"unique descriptions: {len(set(descs))}/{len(descs)}")

for label, values in (("title", titles), ("description", descs)):
    dupes = [v for v, n in Counter(values).items() if n > 1]
    for v in dupes:
        problems.append(f"duplicate {label}: {v[:80]!r}")

sitemap = (OUT / "sitemap.xml").read_text(encoding="utf-8")
locs = re.findall(r"<loc>(.*?)</loc>", sitemap)
print(f"sitemap urls: {len(locs)} (unique {len(set(locs))})")
canons = {canon_re.search(p.read_text(encoding='utf-8')).group(1) for p in pages}
missing = canons - set(locs)
if missing:
    problems.append(f"{len(missing)} canonical URLs absent from sitemap")
if not (OUT / "robots.txt").is_file():
    problems.append("robots.txt missing")
for asset in ("styles.css", "site.js", "world.js", "search.json", "assets/art/favicon-32.png", "assets/art/far.png", "assets/art/near.png"):
    if not (OUT / asset).is_file():
        problems.append(f"{asset} missing")

# Every relative link and asset in every generated page must resolve to a file.
class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.links.extend(value for name, value in attrs if name in ("href", "src") and value)


broken: set[str] = set()
anchors = {}
linked_upstream = set()
manifest = json.loads((ROOT / "upstream.json").read_text(encoding="utf-8"))
files = set(manifest["paths"])
folders = {parent.as_posix() for file in files for parent in Path(file).parents}
blob = f'{manifest["repository"]}/blob/{manifest["revision"]}/'
tree = f'{manifest["repository"]}/tree/{manifest["revision"]}/'
for p in sorted(OUT.rglob("*.html")):
    for target in Links(p.read_text(encoding="utf-8")).links:
        parts = urlsplit(target)
        if target.startswith((blob, tree)):
            prefix = blob if target.startswith(blob) else tree
            upstream_file = unquote(target.removeprefix(prefix).split("#", 1)[0])
            linked_upstream.add(upstream_file)
            if upstream_file not in (files if prefix == blob else folders):
                broken.add(f"{p.relative_to(OUT).as_posix()} -> upstream {upstream_file}")
        if parts.scheme and not target.startswith(f"{BASE}/") or target.startswith("//"):
            continue
        local = unquote(parts.path)
        if not local:
            dest = p
        elif target.startswith(f"{BASE}/"):
            dest = (OUT / urlsplit(target.removeprefix(f"{BASE}/")).path).resolve()
        else:
            dest = (p.parent / local).resolve()
        if dest.is_dir():
            dest = dest / "index.html"
        if not dest.is_file():
            broken.add(f"{p.relative_to(OUT).as_posix()} -> {target}")
        elif parts.fragment and dest.suffix == ".html":
            if dest not in anchors:
                anchors[dest] = set(re.findall(r'\bid="([^"]+)"', dest.read_text(encoding="utf-8")))
            if unquote(parts.fragment) not in anchors[dest]:
                broken.add(f"{p.relative_to(OUT).as_posix()} -> {target} (missing anchor)")
print(f"internal and pinned upstream links checked: {len(broken)} broken")
problems.extend(f"broken link: {b}" for b in sorted(broken))

translations = ROOT / "translations"
localized = {p.relative_to(translations).as_posix() for p in translations.rglob("*.md")}
missing = manifest["documents"].keys() - localized
extra = localized - manifest["documents"].keys()
problems.extend(f"missing translated document: {p}" for p in sorted(missing))
problems.extend(f"translation not recorded: {p}" for p in sorted(extra))
for path in sorted(localized & manifest["documents"].keys()):
    doc = (translations / path).read_text(encoding="utf-8")
    source = manifest["documents"][path]
    fences, spans = inventory.code_signatures(doc)
    if fences != source["code_blocks"]:
        problems.append(f"code blocks differ: {path}")
    absent = set(source["inline_literals"]) - set(spans)
    if absent:
        problems.append(f"inline code missing: {path}: {sorted(absent)}")
    if not re.search("[ぁ-んァ-ヶ一-龯]", inventory.FENCED.sub("", doc)):
        problems.append(f"missing Japanese body: {path}")
    headings = [level for level, _, _ in inventory.Renderer().render(doc).toc]
    if headings != [level for level, _ in source["anchors"]]:
        problems.append(f"heading structure differs: {path}")
print(f"translation inventory checked: {len(localized)} documents")

index = json.loads((OUT / "search.json").read_text(encoding="utf-8"))
expected = {path.split("/")[-2] for path in localized if path.startswith("skills/") and path.endswith("/SKILL.md")}
skills = index["skills"]
if {s["n"] for s in skills} != expected or len(skills) != len(expected):
    problems.append("search index skill inventory differs")
for name in ["skills", "pages"]:
    for item in index[name]:
        if not (OUT / item["u"] / "index.html").is_file():
            problems.append(f'missing indexed route: {item["u"]}')

if problems:
    print(f"\nFAILED — {len(problems)} problem(s):")
    for pr in problems[:80]:
        print(f"  - {pr}")
    sys.exit(1)
print("\nAll checks passed.")
