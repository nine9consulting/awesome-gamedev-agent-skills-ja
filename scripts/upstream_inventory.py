#!/usr/bin/env python3
"""Record the upstream source revision and inventory used by the Japanese site.

Japanese adaptation of awesome-gamedev-agent-skills. See LICENSE and NOTICE.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "site"))
from markdown import Renderer

SOURCE_REPO = "https://github.com/gamedev-skills/awesome-gamedev-agent-skills"
INSTALL_DOCS = {
    "docs/INSTALLATION.md": "install/manual/",
    "docs/COMPATIBILITY.md": "docs/compatibility/",
    "docs/SKILL-FORMAT.md": "docs/skill-format/",
    "docs/VERSION-SUPPORT.md": "docs/version-support/",
}
FENCED = re.compile(r"^([ \t]*)(\x60{3,}|~{3,})[^\n]*\n.*?^\1\2[ \t]*$", re.M | re.S)
INLINE = re.compile(r"(\x60+)(?!\x60)(.*?)\1(?!\x60)", re.S)


def separate(raw):
    if raw.startswith("---\n"):
        _, fm, body = raw.split("---\n", 2)
        return fm, body
    return "", raw


def digest(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def code_signatures(body):
    fences = [digest(m.group()) for m in FENCED.finditer(body)]
    spans = sorted({m.group(2).replace("\n", " ") for m in INLINE.finditer(FENCED.sub("", body))})
    return fences, spans


def read_source(path, raw, all_paths):
    fm, body = separate(raw)
    code_blocks, inline_literals = code_signatures(body)
    headings = Renderer().render(body).toc
    source = {
        "sha256": digest(raw),
        "anchors": [[level, anchor] for level, anchor, _ in headings],
        "code_blocks": code_blocks,
        "inline_literals": inline_literals,
    }
    if path.endswith("/SKILL.md"):
        source["frontmatter"] = fm
        source["english_title"] = next((line[2:] for line in body.splitlines() if line.startswith("# ")), "")
        folder = path.rsplit("/", 1)[0]
        source["bundled"] = [
            p[len(folder) + 1:] for p in all_paths
            if p.startswith(tuple(f"{folder}/{kind}/" for kind in ("references", "scripts", "assets")))
        ]
    return source


def inventory(upstream):
    def git(*args):
        return subprocess.run(
            ["git", "-C", str(upstream), *args], check=True, capture_output=True, encoding="utf-8"
        ).stdout

    revision = git("rev-parse", "HEAD").strip()
    upstream_author_date = git("show", "-s", "--format=%cs", revision).strip()
    tracked = sorted(git("ls-tree", "-r", "-z", "--name-only", revision).split("\0"))
    tracked.remove("")
    source_paths = [
        p for p in tracked if p in INSTALL_DOCS or (
            p.endswith(".md") and (
                p.startswith("router/") or
                (p.startswith("skills/") and (p.endswith("/SKILL.md") or "/references/" in p or "/assets/" in p))
            )
        )
    ]
    docs = {p: read_source(p, git("show", f"{revision}:{p}"), tracked) for p in source_paths}
    return {
        "repository": SOURCE_REPO, "revision": revision, "date": upstream_author_date,
        "documents": docs, "paths": tracked, "installation_docs": INSTALL_DOCS,
        "marketplace": json.loads(git("show", f"{revision}:.claude-plugin/marketplace.json")).get("plugins", []),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--write", action="store_true", help="update upstream.json")
    args = parser.parse_args()
    result = inventory(args.upstream)
    path = ROOT / "upstream.json"
    if not args.write:
        original = json.loads(path.read_text(encoding="utf-8"))["documents"]
        updated = result["documents"]
        for item in sorted(original.keys() | updated.keys()):
            if item not in original:
                print("追加", item)
            elif item not in updated:
                print("削除", item)
            elif original[item]["sha256"] != updated[item]["sha256"]:
                print("更新", item)
        print("比較先", result["revision"])
        return
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(result["revision"], len(result["documents"]), "documents")


if __name__ == "__main__":
    main()
