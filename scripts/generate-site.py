#!/usr/bin/env python3
"""Build the unofficial Japanese edition of awesome-gamedev-agent-skills.

Modified from the upstream generator. See LICENSE and NOTICE.

Builds locally from translations, the pinned upstream manifest and the separate
CampanellaHuB guides. Output is written to the git-ignored _site directory.

Usage:
    python scripts/generate-site.py [--out _site] [--base-url URL] [--clean]

Existing non-empty output needs --clean and this generator's ownership marker.

No third-party dependencies.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import random
import re
import shutil
import sys
from pathlib import Path
from posixpath import normpath
from urllib.parse import quote, unquote
from ja_catalog import ASSOCIATIONS, reference_routes
from site_ja import build_extra_pages, filter_controls, search_pages

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_SRC = Path(__file__).resolve().parent / "site"
DEFAULT_OUT = REPO_ROOT / "_site"
DEFAULT_BASE_URL = "http://127.0.0.1:8000"
UPSTREAM_SITE = "https://gamedev-skills.github.io/awesome-gamedev-agent-skills"
REPO_SLUG = "gamedev-skills/awesome-gamedev-agent-skills"
REPO_URL = f"https://github.com/{REPO_SLUG}"
UPSTREAM = json.loads((REPO_ROOT / "upstream.json").read_text(encoding="utf-8"))
DOCUMENTS = UPSTREAM["documents"]
TRANSLATIONS = REPO_ROOT / "translations"
CATALOG = {}
for row in (REPO_ROOT / "skill-catalog.tsv").read_text(encoding="utf-8").splitlines():
    key, title, description = row.split("\t")
    CATALOG[key] = (title, description)


def read_translation(path: str) -> str:
    text = (TRANSLATIONS / path).read_text(encoding="utf-8")
    if text.startswith("<!-- 上流資料を日本語に翻訳"):
        return text.partition("\n")[2].lstrip("\n")
    return text


GITHUB_BLOB = f'{REPO_URL}/blob/{UPSTREAM["revision"]}'
GITHUB_TREE = f'{REPO_URL}/tree/{UPSTREAM["revision"]}'
INSTALL_CMD = f"npx skills add {REPO_SLUG}"
PLUGIN_MARKETPLACE = "awesome-gamedev-agent-skills"
SITE_NAME = "gamedev-skills 日本語版"

MAX_META_DESCRIPTION = 155
OUTPUT_MARKER = ".gamedev-skills-site"
OUTPUT_MARKER_CONTENT = "awesome-gamedev-agent-skills-ja documentation output v1\n"

_md_spec = importlib.util.spec_from_file_location("gamedev_site_markdown", SITE_SRC / "markdown.py")
assert _md_spec is not None and _md_spec.loader is not None
markdown = importlib.util.module_from_spec(_md_spec)
_md_spec.loader.exec_module(markdown)

# Category slug -> (SEO heading, lead paragraph). Engine groups first.
CATEGORIES: dict[str, tuple[str, str]] = {
    "godot": ("Godot の Agent Skills", "GDScript、C#、シーンツリー、タイルマップ、物理、ヘッドレステスト、エクスポート。"),
    "unity": ("Unity の Agent Skills", "MonoBehaviour、Input System、2D・3D 物理、Animator、ScriptableObject、ビルド。"),
    "unreal": ("Unreal Engine の Agent Skills", "Blueprints、C++、Enhanced Input、Behavior Trees、EQS、StateTree、Niagara、パッケージ化。"),
    "ebitengine": ("Ebitengine の Agent Skills", "Go による2Dゲームの入力、描画、テキスト、音声、テスト、ビルド。"),
    "web-engines": ("Web エンジンの Agent Skills", "ブラウザー向けの Phaser、PixiJS、three.js。"),
    "other-engines": ("その他のエンジンの Agent Skills", "Bevy、pygame-ce、LÖVE、Defold、Roblox の実装ガイド。"),
    "disciplines": ("共通技術の Agent Skills", "AI、セーブ、シェーダー、カメラ、音声、操作感など、エンジン共通の技術。"),
    "genres": ("ジャンル別 Agent Skills", "プラットフォーマー、ローグライク、RPG、カードゲーム、タワーディフェンスなど。"),
    "workflows": ("開発工程の Agent Skills", "ゲームジャム、プロトタイプ、仕様書、Steam と itch.io への配信。"),
}

CATEGORY_META: dict[str, tuple[str, str, str]] = {
    "godot": ("Godot", "engine", CATEGORIES["godot"][1]),
    "unity": ("Unity", "engine", CATEGORIES["unity"][1]),
    "unreal": ("Unreal Engine", "engine", CATEGORIES["unreal"][1]),
    "ebitengine": ("Ebitengine", "engine", CATEGORIES["ebitengine"][1]),
    "web-engines": ("Web エンジン", "engine", CATEGORIES["web-engines"][1]),
    "other-engines": ("その他のエンジン", "engine", CATEGORIES["other-engines"][1]),
    "disciplines": ("共通技術", "discipline", CATEGORIES["disciplines"][1]),
    "genres": ("ジャンル", "genre", CATEGORIES["genres"][1]),
    "workflows": ("開発工程", "workflow", CATEGORIES["workflows"][1]),
}

# Engines: (name, version or "", detection signal, category slug, skill-name prefix).
# Versions mirror docs/VERSION-SUPPORT.md; signals mirror router/SKILL.md section 1.
ENGINES: list[tuple[str, str, str, str, str]] = [
    ("Godot", "4.7", "project.godot", "godot", "godot-"),
    ("Unity", "6.3 LTS", "ProjectSettings/ProjectVersion.txt", "unity", "unity-"),
    ("Unreal Engine", "5.8", "*.uproject", "unreal", "unreal-"),
    ("Ebitengine", "2.10.6", "go.mod → ebiten/v2", "ebitengine", "ebitengine-"),
    ("Phaser", "4.2", "package.json → phaser", "web-engines", "phaser-"),
    ("PixiJS", "8.23", "package.json → pixi.js", "web-engines", "pixijs-"),
    ("three.js", "r187", "package.json → three", "web-engines", "threejs-"),
    ("Bevy", "0.20", "Cargo.toml → bevy", "other-engines", "bevy-"),
    ("pygame-ce", "2.5.8", "*.py（import pygame）", "other-engines", "pygame-"),
    ("LÖVE", "11.5", "conf.lua / main.lua", "other-engines", "love2d-"),
    ("Defold", "1.14.1", "game.project", "other-engines", "defold-"),
    ("Roblox", "", "*.rbxl(x) / Rojo project", "other-engines", "roblox-"),
]

# Real requests and the skills the router loads for them (README "What you can ask").
# Examples naming a skill that no longer exists are dropped, and a test checks them.
ROUTE_EXAMPLES: list[dict] = [
    {"label": "Godot の二段ジャンプ", "prompt": "Godot のプレイヤーに二段ジャンプを追加して", "engine": "Godot", "focus": "godot",
     "skills": ["godot-2d-movement", "platformer"]},
    {"label": "Unity の RPG インベントリ", "prompt": "Unity の RPG にインベントリを作って", "engine": "Unity", "focus": "unity",
     "skills": ["unity-scriptableobjects", "rpg", "save-systems"]},
    {"label": "ローグライクのダンジョン", "prompt": "Godot でダンジョンを自動生成するローグライクを作って", "engine": "Godot", "focus": "godot",
     "skills": ["godot-tilemap", "procedural-gen", "roguelike"]},
    {"label": "Ebitengine のパズル", "prompt": "Ebitengine を使って Go で2Dパズルを作って", "engine": "Ebitengine", "focus": "ebitengine",
     "skills": ["ebitengine-game", "puzzle"]},
    {"label": "itch.io への配信", "prompt": "butler でゲームを itch.io に公開して", "engine": "", "focus": "",
     "skills": ["itch-publish"]},
]

# Agent slug -> (display name, skills directory, note)
AGENTS: dict[str, tuple[str, str, str]] = {
    "claude-code": ("Claude Code", ".claude/skills/", "Claude Code のプラグインマーケットプレイスからも追加できます。"),
    "cursor": ("Cursor", ".cursor/skills/", "共有の .agents/skills/ も読み込みます。"),
    "kiro": ("Kiro", ".kiro/skills/", "Kiro は任意項目の allowed-tools を読み飛ばします。ここで配布される Skills はこの項目を使用していません。"),
    "codex": ("OpenAI Codex", ".agents/skills/", "複数のエージェントで使う共有フォルダーです。"),
    "gemini-cli": ("Gemini CLI", ".agents/skills/", "複数のエージェントで使う共有フォルダーです。"),
    "github-copilot": ("GitHub Copilot", ".agents/skills/", "複数のエージェントで使う共有フォルダーです。"),
    "windsurf": ("Windsurf / Devin Desktop", ".devin/skills/", "共有フォルダー .agents/skills/ および従来の .windsurf/skills/ も読み込みます。"),
    "cline": ("Cline", ".cline/skills/", "検出した Skills は既定で有効になります。インストーラーは .agents/skills/ に配置します。表示されない場合は .cline/skills/ にコピーしてください。"),
    "omp": ("Oh My Pi", ".omp/skills/", "共有の .agents/skills/ も読み込みます。ユーザー全体に追加する場合の配置先は ~/.omp/agent/skills/ です。"),
}

# Words kept capitalised when titles are set in sentence case.
def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter, body). Frontmatter values are str or dict[str, str]."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text

    fm: dict = {}
    key_re = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
    i = 1
    while i < end:
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#") or raw[:1] in (" ", "\t"):
            i += 1
            continue
        m = key_re.match(raw)
        if not m:
            i += 1
            continue
        key, inline = m.group(1), m.group(2).strip()

        if inline in (">", "|", ">-", "|-", ">+", "|+"):
            block: list[str] = []
            j = i + 1
            while j < end and (not lines[j].strip() or lines[j][:1] in (" ", "\t")):
                block.append(lines[j].strip())
                j += 1
            fm[key] = " ".join(part for part in block if part)
            i = j
            continue

        if inline == "":
            # Possibly a nested map (e.g. `metadata:`).
            nested: dict[str, str] = {}
            j = i + 1
            while j < end and (lines[j][:1] in (" ", "\t")) and lines[j].strip():
                sub = key_re.match(lines[j].strip())
                if sub:
                    nested[sub.group(1)] = sub.group(2).strip()
                j += 1
            fm[key] = nested if nested else ""
            i = j
            continue

        fm[key] = inline
        i += 1

    return fm, "\n".join(lines[end + 1:])


def first_heading(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def meta_description(text: str, limit: int = MAX_META_DESCRIPTION) -> str:
    """Trim to `limit` chars on a word boundary without cutting mid-word."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,.;:—-")
    return f"{cut}…"


def strip_md(text: str) -> str:
    """Plain text for meta tags and search: drop backticks and emphasis markers."""
    return re.sub(r"[`*]", "", text)


def capfirst(text: str) -> str:
    return text[:1].upper() + text[1:]


class Skill:
    def __init__(self, rel: str) -> None:
        path = Path(rel)
        source = DOCUMENTS[rel]
        fm, _ = parse_frontmatter(f'---\n{source["frontmatter"]}---\n')
        body = read_translation(rel)
        meta = fm.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}

        self.path = path
        self.name: str = str(fm.get("name", path.parent.name))
        self.english = source["english_title"] + " " + str(fm.get("description", ""))
        self.description = CATALOG.get(self.name, ("", "プロジェクトと依頼内容から、必要な Skills を選ぶルーター。"))[1]
        self.compatibility: str = str(fm.get("compatibility", ""))
        self.engine: str = meta.get("engine", "")
        self.difficulty: str = meta.get("difficulty", "")
        self.heading = CATALOG.get(self.name, (first_heading(body) or self.name, ""))[0]
        self.category: str = meta.get("category", "") or path.parent.parent.name
        self.rel_source = rel
        self.body: str = body
        self.summary = self.description
        self.words = len(re.findall(r"\w+", body))
        self.lines = body.count("\n") + 1

    @property
    def url_path(self) -> str:
        return f"{self.category}/{self.name}/"

    @property
    def kind(self) -> str:
        return CATEGORY_META.get(self.category, ("", "engine", ""))[1]

    @property
    def engine_info(self) -> tuple[str, str] | None:
        for name, version, _signal, _cat, prefix in ENGINES:
            if self.name.startswith(prefix):
                return name, version
        return None

    @property
    def tag(self) -> str:
        """Short visitor label: the engine name, or the cross-engine group."""
        info = self.engine_info
        if info:
            return info[0]
        return CATEGORY_META.get(self.category, (self.category, "", ""))[0]

    @property
    def pin(self) -> str:
        info = self.engine_info
        if info:
            return f"{info[0]} {info[1]}".strip()
        return "エンジン共通" if self.kind != "engine" else ""

    @property
    def title(self) -> str:
        return self.heading

    def title_without_engine(self) -> str:
        if self.engine_info:
            for prefix in (self.engine_info[0] + " の", self.engine_info[0].split()[0] + " の"):
                if self.title.startswith(prefix):
                    return self.title.removeprefix(prefix).lstrip()
        return self.title

    @property
    def blurb(self) -> str:
        return self.summary

    @property
    def rel_dir(self) -> str:
        return self.path.parent.as_posix()

    def bundled_files(self) -> list[tuple[str, str]]:
        return [(p.split("/", 1)[0], p) for p in DOCUMENTS[self.rel_source]["bundled"]]


def collect_skills() -> list[Skill]:
    return [Skill(p) for p in DOCUMENTS if p.startswith("skills/") and p.endswith("/SKILL.md")]


def load_router() -> Skill | None:
    path = "router/SKILL.md"
    if path not in DOCUMENTS:
        return None
    router = Skill(path)
    router.category = "router"
    return router


def engine_anchor(name: str) -> str:
    return "engine-" + re.sub(r"[^a-z0-9]+", "", name.lower().replace("ö", "o"))



def join_names(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


# --------------------------------------------------------------------------- #
# HTML helpers
# --------------------------------------------------------------------------- #

esc = html.escape
CUR = ' aria-current="page"'

ICONS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
<symbol id="i-download" viewBox="0 0 16 16"><path d="M8 2.5v8M4.5 7.5L8 11l3.5-3.5M3 13.5h10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-down" viewBox="0 0 16 16"><path d="M8 3v10M4 9l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-copy" viewBox="0 0 16 16"><rect x="5.5" y="5.5" width="8" height="8" rx="2" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M10.5 3.5v-.5a1 1 0 0 0-1-1h-6a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h.5" fill="none" stroke="currentColor" stroke-width="1.4"/></symbol>
<symbol id="i-check" viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-search" viewBox="0 0 16 16"><circle cx="7" cy="7" r="4.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M10.4 10.4L14 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></symbol>
<symbol id="i-arrow" viewBox="0 0 16 16"><path d="M3 8h9.5M8.5 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-github" viewBox="0 0 16 16"><path fill="currentColor" d="M8 .5a7.5 7.5 0 0 0-2.37 14.62c.37.07.5-.16.5-.36v-1.3c-2.08.45-2.52-.9-2.52-.9-.34-.86-.83-1.1-.83-1.1-.68-.46.05-.45.05-.45.75.05 1.15.77 1.15.77.67 1.14 1.75.81 2.18.62.07-.48.26-.81.47-1-1.66-.19-3.41-.83-3.41-3.7 0-.82.29-1.49.77-2.01-.08-.19-.33-.95.07-1.98 0 0 .63-.2 2.06.77a7.1 7.1 0 0 1 3.75 0c1.43-.97 2.06-.77 2.06-.77.4 1.03.15 1.79.07 1.98.48.52.77 1.19.77 2.01 0 2.88-1.75 3.51-3.42 3.7.27.23.51.68.51 1.37v2.03c0 .2.13.44.51.36A7.5 7.5 0 0 0 8 .5z"/></symbol>
<symbol id="i-star" viewBox="0 0 16 16"><path d="M8 1.8l1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.6l-3.8 2 .7-4.3-3.1-3 4.3-.6z" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></symbol>
<symbol id="i-file" viewBox="0 0 16 16"><path d="M4 1.75h5l3 3v9.5H4z M9 1.75v3h3" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></symbol>
<symbol id="i-menu" viewBox="0 0 16 16"><path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></symbol>
<symbol id="i-chev" viewBox="0 0 16 16"><path d="M4.5 6.5L8 10l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
</svg>"""

def logo(root: str) -> str:
    """The org's GitHub avatar: a pixel-art developer with a sprout, playing a handheld."""
    return f'<img class="logo" src="{root}assets/art/avatar.png" alt="" width="28" height="28">'


def icon(name: str, cls: str = "ico") -> str:
    return f'<svg class="{cls}" aria-hidden="true" viewBox="0 0 16 16"><use href="#i-{name}"/></svg>'


def asset_version(*paths: Path) -> str:
    h = hashlib.sha1()
    for p in paths:
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()[:10]


def unbreakable_slug(text: str) -> str:
    """Let a long command wrap only after the slash, never inside the repo or org name."""
    org, repo = REPO_SLUG.split("/")
    text = text.replace(REPO_SLUG, f'<span class="nw">{org}/</span><wbr><span class="nw">{repo}</span>')
    return text.replace(f"@{PLUGIN_MARKETPLACE}", f'@<wbr><span class="nw">{PLUGIN_MARKETPLACE}</span>')


def install_box(cmd: str = INSTALL_CMD, size: str = "", label: str = "インストールコマンドをコピー") -> str:
    parts = esc(cmd).split(" ")
    shown = f'<span class="nw">{" ".join(parts[:3])}</span> ' + " ".join(
        f'<span class="nw">{p}</span>' if p.startswith("--") or not p.count("/") else unbreakable_slug(p)
        for p in parts[3:]
    )
    return (
        f'<div class="install {size}"><div class="install-in">'
        f'<code class="install-cmd"><span class="prompt" aria-hidden="true">$</span> {shown}</code>'
        f'<button class="btn-copy" type="button" data-copy="{esc(cmd)}" aria-label="{esc(label)}">'
        f'{icon("copy")}<span>コピー</span></button>'
        "</div></div>"
    )


def cmd_block(lines: list[str], label: str = "Shell") -> str:
    code = "\n".join(lines)
    block = unbreakable_slug(markdown.code_block(code, "bash"))
    return block.replace('<figure class="code">', '<figure class="code cmd">', 1).replace(
        "<span>Shell</span>", f"<span>{esc(label)}</span>", 1)


def breadcrumb(items: list[tuple[str, str]]) -> str:
    parts = []
    for k, (label, href) in enumerate(items):
        if href and k < len(items) - 1:
            parts.append(f'<li><a href="{esc(href)}">{esc(label)}</a></li>')
        else:
            parts.append(f'<li aria-current="page">{esc(label)}</li>')
    return f'<nav class="crumbs" aria-label="パンくずリスト"><ol>{"".join(parts)}</ol></nav>'


def jsonld(data: dict) -> str:
    text = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def breadcrumb_ld(items: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "パンくずリストList",
        "itemListElement": [
            {"@type": "ListItem", "position": k + 1, "name": name, "item": url}
            for k, (name, url) in enumerate(items)
        ],
    }


def aurora(cls: str = "") -> str:
    """Retired: the pixel-world canvas now provides the atmosphere on every page."""
    return ""


def tidy_playbook(html_: str) -> str:
    """'**Symptom** → cause' list items: drop the arrow and set the symptom as a lead-in."""
    return re.sub(
        r"(<li>(?:<p>)?)<strong>((?:(?!</strong>).)*)</strong>\s*→\s*",
        r'\1<strong class="lead-in">\2</strong> ',
        html_,
    )


class Site:
    """Shared state for rendering: skills, lookup tables and the base URL."""

    def __init__(self, skills: list[Skill], base_url: str, router: Skill | None) -> None:
        self.skills = skills
        self.base_url = base_url
        self.router = router
        self.by_name = {s.name: s for s in skills}
        self.ref_routes = reference_routes(DOCUMENTS, UPSTREAM["installation_docs"])
        self.routes = {s.rel_source: s.url_path for s in skills}
        self.routes.update(self.ref_routes)
        if router:
            self.routes[router.rel_source] = "router/"
        self.sources = {route: path for path, route in self.routes.items()}
        self.tracked = set(UPSTREAM["paths"])
        self.directories = {parent.as_posix() for path in self.tracked for parent in Path(path).parents}
        self.by_cat: dict[str, list[Skill]] = {}
        for s in skills:
            self.by_cat.setdefault(s.category, []).append(s)
        self.css_v = asset_version(SITE_SRC / "styles.css")
        self.js_v = asset_version(SITE_SRC / "site.js")
        self.world_v = asset_version(SITE_SRC / "world.js")
        self.examples = [
            ex for ex in ROUTE_EXAMPLES if all(name in self.by_name for name in ex["skills"])
        ]

    # -- links ------------------------------------------------------------- #

    def skill_link(self, name: str, root: str) -> str | None:
        s = self.by_name.get(name)
        if s:
            return f"{root}{s.url_path}"
        if name == "router" and self.router:
            return f"{root}router/"
        return None

    def skill_label(self, name: str) -> str | None:
        s = self.by_name.get(name)
        if s:
            return s.title
        if name == "router" and self.router:
            return "ルーター"
        return None

    def inline(self, text: str, root: str, skip: str = "") -> str:
        """Inline markdown with skill names shown as linked titles."""
        renderer = markdown.Renderer(
            code_link=lambda code: self.skill_link(code, root) if code != skip else None,
            code_label=self.skill_label,
        )
        return renderer.inline(text)

    def source_link(self, target: str, root: str, frag: str = "") -> str:
        translated = target if target in self.routes else f"{target}/SKILL.md"
        route = self.routes.get(translated)
        if route:
            return f"{root}{route}{self.translated_fragment(translated, frag)}"
        fragment = "#" + frag if frag else ""
        base = GITHUB_TREE if target in self.directories else GITHUB_BLOB
        return f"{base}/{quote(target)}{fragment}"

    @staticmethod
    def translated_fragment(path: str, fragment: str) -> str:
        if not fragment:
            return ""
        ids = {anchor for _level, anchor in DOCUMENTS[path]["anchors"]}
        if fragment not in ids:
            candidate = markdown.slugify(re.sub(r"-+", "-", unquote(fragment)))
            if candidate in ids:
                fragment = candidate
        return f"#{fragment}"

    def link_resolver(self, rel_source: str, root: str):
        """Route translated documents locally and other source files to the pinned tree."""

        def resolve(url: str) -> str:
            if url.startswith("#"):
                return self.translated_fragment(rel_source, url[1:])
            if re.match(r"^[a-z][a-z0-9+.-]*:", url) or url.startswith("//"):
                return url
            path, _, frag = url.partition("#")
            target = normpath(f"{Path(rel_source).parent.as_posix()}/{unquote(path)}")
            return self.source_link(target, root, frag)

        return resolve

    def inline_target(self, code: str, rel_source: str, root: str) -> str | None:
        if code == Path(rel_source).parent.name:
            return None
        skill = self.skill_link(code, root)
        if skill:
            return skill
        if code.startswith(("references/", "scripts/", "assets/")):
            target = normpath(f"{Path(rel_source).parent.as_posix()}/{code}")
            if target in self.tracked or target in self.directories:
                return self.source_link(target, root)
        return None

    def engine_count(self, prefix: str) -> int:
        return sum(s.name.startswith(prefix) for s in self.skills)

    # -- page shell --------------------------------------------------------- #

    def page(
        self,
        *,
        title: str,
        description: str,
        canonical: str,
        body: str,
        depth: int,
        nav: str = "",
        ld: list[dict] | None = None,
        body_class: str = "",
        root: str | None = None,
        original: str = "",
    ) -> str:
        if root is None:
            root = "../" * depth if depth else ""
        route = canonical.removeprefix(f"{self.base_url}/")
        if not original:
            original = (f"{GITHUB_BLOB}/{quote(self.sources[route])}" if route in self.sources
                        else f"{UPSTREAM_SITE}/{route}")
        ld_html = "\n".join(jsonld(d) for d in (ld or []))
        nav_items = [
            ("skills", "Skills", f"{root}#skills"),
            ("engines", "エンジン", f"{root}#engines"),
            ("install", "インストール", f"{root}install/"),
            ("guides", "CampanellaHuB", f"{root}campanellahub/"),
        ]
        nav_html = "".join(
            f'<a href="{href}"{CUR if key == nav else ""}>{label}</a>' for key, label, href in nav_items
        )
        menu_html = "".join(f'<a href="{href}">{label}</a>' for _key, label, href in nav_items) + (
            f'<a href="{root}router/">Skills の選び方</a><a href="{REPO_URL}">公式 GitHub</a>'
        )
        front = (
            '<canvas class="world-front" data-world-front aria-hidden="true"></canvas>\n'
            if body_class == "home"
            else ""
        )
        return f"""<!DOCTYPE html>
<html lang="ja" data-root="{root}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="theme-color" content="#140d1d">
<meta name="robots" content="noindex, nofollow">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<link rel="icon" href="{root}assets/art/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{root}assets/art/apple-touch-icon.png">
<link rel="preload" href="{root}assets/fonts/geist-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/instrument-serif.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/instrument-serif-italic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}styles.css?v={self.css_v}">
<script>
document.documentElement.classList.add("js");
try {{ if (localStorage.getItem("gamedev-ja-theme") === "light") document.documentElement.dataset.theme = "light"; }} catch {{}}
</script>
<script src="{root}site.js?v={self.js_v}" defer></script>
<script src="{root}world.js?v={self.world_v}" defer></script>
{ld_html}
</head>
<body class="{body_class}">
<canvas class="world" data-world="{"home" if body_class == "home" else "lite"}" aria-hidden="true"></canvas>
{ICONS}
<a class="skip" href="#main">本文へ移動</a>
<header class="nav">
<div class="nav-in">
<a class="brand" href="{root}">{logo(root)}<span>gamedev-skills <small>日本語版</small></span></a>
<nav class="nav-links" aria-label="メインナビゲーション">{nav_html}</nav>
<div class="nav-actions">
<button class="search-trigger" type="button" data-search-open aria-label="Skills を検索">{icon("search")}<span>Skills を検索</span><kbd>/</kbd></button>
<button class="theme-switch" type="button" data-theme-switch aria-label="ライトモード" aria-pressed="false">☀</button>
<a class="gh-btn" data-original href="{esc(original)}" aria-label="公式の原文・関連資料を開く">{icon("github")}<span class="gh-label">原文</span></a>
<details class="menu"><summary aria-label="メニュー">{icon("menu")}</summary><nav class="menu-panel" aria-label="メニュー">{menu_html}</nav></details>
</div>
</div>
</header>
<main id="main">
{body}
</main>
{self.footer(root)}
{front}{self.palette()}
<p class="vh" role="status" aria-live="polite" data-announce></p>
</body>
</html>
"""

    def footer(self, root: str) -> str:
        return f"""<footer class="footer">
<div class="footer-in">
<a class="brand" href="{root}">{logo(root)}<span>gamedev-skills <small>日本語版</small></span></a>
<nav class="footer-links" aria-label="フッター">
<a href="{root}#skills">Skills</a>
<a href="{root}install/">インストール</a>
<a href="{root}router/">Skills の選び方</a>
<a href="{root}campanellahub/">CampanellaHuB</a>
<a href="{GITHUB_BLOB}/CONTRIBUTING.md">上流への貢献</a>
<a href="{REPO_URL}">公式 GitHub</a>
</nav>
</div>
<p class="footer-note">非公式の日本語版 · <a href="{root}LICENSE">Apache-2.0</a> · <a href="{root}NOTICE">NOTICE</a> · 原著者 <a href="https://github.com/AbhishekBarali">Abhishek Barali</a><br>翻訳元 <a href="{REPO_URL}/commit/{UPSTREAM["revision"]}"><code>{UPSTREAM["revision"][:12]}</code></a>（{UPSTREAM["date"]}）</p>
</footer>"""

    def palette(self) -> str:
        return f"""<dialog class="palette" data-palette aria-label="Skills を検索">
<form method="dialog" class="palette-in">
<label class="palette-field">{icon("search")}<span class="vh">Skills を検索</span>
<input type="search" data-palette-input placeholder="例：二段ジャンプ、save、Roblox" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="true" aria-haspopup="listbox" aria-controls="palette-results" aria-autocomplete="list">
<kbd>Esc</kbd></label>
<p class="pr-empty" role="status" data-palette-status hidden></p>
<ul class="palette-results" id="palette-results" role="listbox" data-palette-results aria-label="検索結果"></ul>
</form>
</dialog>"""

    # -- shared fragments --------------------------------------------------- #

    def skill_card(self, s: Skill, root: str, *, show_tag: bool = True, short: bool = False,
                   anchor: str = "") -> str:
        kind = s.kind
        id_attr = f' id="{anchor}"' if anchor else ""
        tag = f'<span class="tag"><i></i>{esc(s.tag)}</span>' if show_tag else ""
        title = s.title_without_engine() if short else s.title
        return (
            f'<a class="card skill-card{" no-tag" if not show_tag else ""}"{id_attr} href="{root}{s.url_path}" '
            f'style="--k:var(--k-{kind})">{tag}'
            f"<h3>{esc(title)}</h3>"
            f"<p>{esc(s.blurb)}</p>"
            f'<span class="card-go">{icon("arrow")}</span></a>'
        )

    def side_nav(self, root: str, current_cat: str, current_skill: str = "") -> str:
        groups = []
        for slug in CATEGORIES:
            group = self.by_cat.get(slug, [])
            if not group:
                continue
            label, kind, _ = CATEGORY_META[slug]
            is_open = slug == current_cat
            single_engine = len([e for e in ENGINES if e[3] == slug]) == 1
            items = ""
            if is_open:
                items = "<ul>" + "".join(
                    f'<li><a href="{root}{s.url_path}"{CUR if s.name == current_skill else ""}>'
                    f"{esc(s.title_without_engine() if single_engine else s.title)}</a></li>"
                    for s in group
                ) + "</ul>"
            cur = CUR if is_open and not current_skill else ""
            groups.append(
                f'<li class="{"open" if is_open else ""}" style="--k:var(--k-{kind})">'
                f'<a href="{root}{slug}/"{cur}><span><i></i>{esc(label)}</span><b>{len(group)}</b></a>{items}</li>'
            )
        extra = ""
        if self.router:
            extra = (
                f'<p class="side-extra"><a href="{root}router/"{CUR if current_cat == "router" else ""}>'
                "Skills の選び方</a></p>"
            )
        return (
            '<aside class="side" aria-label="Skills 一覧"><details class="side-box" data-side open>'
            f'<summary>{icon("menu")}<span>Skills 一覧</span>{icon("chev", "ico chev")}</summary>'
            f'<div class="side-scroll"><ul class="side-list">{"".join(groups)}</ul>{extra}</div></details></aside>'
        )


# --------------------------------------------------------------------------- #
# Page builders
# --------------------------------------------------------------------------- #

def write(out: Path, rel: str, content: str) -> None:
    target = out / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def _site(skills: list[Skill], base_url: str) -> Site:
    return Site(skills, base_url, load_router())


# The drone from the pixel world, as a small inline icon for the demo's agent reply.
DRONE_ICON_ROWS = [
    ".......aa.......",
    ".......oo.......",
    "....oooooooo....",
    "...obbbbbbbbo...",
    "..obbbbbbbbbbo..",
    ".obbvvvvvvvvbbo.",
    ".obvveevveevvbo.",
    ".obvveevveevvbo.",
    ".obvveevveevvbo.",
    ".obbvvvvvvvvbbo.",
    "..osbbbbbbbbso..",
    "...oossssssoo...",
    "......o..o......",
]
DRONE_ICON_COLORS = {"o": "#1f1026", "b": "#fff1dc", "s": "#e7c6a7", "v": "#2b1636", "a": "#ffb547", "e": "#8ff7d4"}


def drone_icon() -> str:
    rects = "".join(
        f'<rect x="{x}" y="{y}" width="1" height="1" fill="{DRONE_ICON_COLORS[ch]}"/>'
        for y, row in enumerate(DRONE_ICON_ROWS)
        for x, ch in enumerate(row)
        if ch in DRONE_ICON_COLORS
    )
    return f'<svg viewBox="0 0 16 13" aria-hidden="true" shape-rendering="crispEdges">{rects}</svg>'


def demo_card(sk: "Skill") -> dict:
    return {
        "u": sk.url_path,
        "k": sk.kind,
        "tag": sk.tag,
        "title": sk.title_without_engine(),
        "desc": sk.blurb,
    }


def demo_status(engine: str, n: int) -> str:
    who = f"<b>{esc(engine)}</b> 向け" if engine else "エンジン共通"
    return f"{who}の Skill を <b>{n}件</b> 読み込み"


def demo_html(site: Site) -> str:
    """依頼例 as tabs; each shows the request and the skill cards the agent loads."""
    if not site.examples:
        return ""
    total = len(site.skills)
    data = [
        {
            "label": ex.get("label") or ex["prompt"],
            "prompt": ex["prompt"],
            "status": demo_status(ex["engine"], len(ex["skills"])),
            "rest": total - len(ex["skills"]),
            "skills": [demo_card(site.by_name[n]) for n in ex["skills"]],
        }
        for ex in site.examples
    ]
    first = data[0]
    tabs = "".join(
        f'<button class="ask-tab" type="button" role="tab" aria-selected="{"true" if i == 0 else "false"}" '
        f'aria-controls="ask-panel" data-i="{i}">{esc(d["label"])}</button>'
        for i, d in enumerate(data)
    )
    cards = "".join(
        f'<a class="ask-card in" href="{c["u"]}" style="--k:var(--k-{c["k"]})"><span class="ask-kind"><i></i>{esc(c["tag"])}</span>'
        f'<span class="ask-title">{esc(c["title"])}</span><span class="ask-desc">{esc(c["desc"])}</span></a>'
        for c in first["skills"]
    )
    routes_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f"""<div class="ask" data-demo>
<div class="ask-tabs" role="tablist" aria-label="依頼例">{tabs}</div>
<div class="ask-panel glass" id="ask-panel" role="tabpanel">
<div class="ask-q"><img class="ask-face" src="assets/art/avatar.png" alt="" width="40" height="40"><p class="ask-prompt"><span data-demo-prompt>{esc(first["prompt"])}</span><span class="caret" aria-hidden="true"></span></p></div>
<div class="ask-a"><span class="ask-bot" title="AI エージェント">{drone_icon()}</span><p class="ask-status" data-demo-status aria-live="polite">{first["status"]}</p></div>
<div class="ask-cards" data-demo-cards>{cards}</div>
<p class="ask-foot" data-demo-foot>残りの{first["rest"]}件は、必要になったときに読み込みます。</p>
</div>
<script type="application/json" data-demo-data>{routes_json}</script>
</div>"""


def skills_index(site: Site) -> str:
    """Every skill as one line, grouped like the catalog, inside a single glass panel."""
    groups = []
    for slug in CATEGORIES:
        group = site.by_cat.get(slug, [])
        if not group:
            continue
        label, kind, _ = CATEGORY_META[slug]
        single_engine = len([e for e in ENGINES if e[3] == slug]) == 1
        items = "".join(
            f'<li data-skill="{esc(s.name)}"><a href="{s.url_path}" title="{esc(s.blurb)}">'
            f"{esc(s.title_without_engine() if single_engine else s.title)}</a></li>"
            for s in group
        )
        groups.append(
            f'<details class="idx-group" style="--k:var(--k-{kind})" open data-idx>'
            f'<summary><span><i></i>{esc(label)}</span><b>{len(group)}</b>{icon("chev", "ico chev")}</summary>'
            f'<ul>{items}</ul><a class="idx-more" href="{slug}/">すべて見る {icon("arrow")}</a></details>'
        )
    return f'{filter_controls(ENGINES)}<div class="index glass" id="skill-results">{"".join(groups)}</div>'


def build_index(out: Path, site: Site) -> None:
    skills = site.skills
    base_url = site.base_url
    total = len(skills)
    engines_n = len(ENGINES)

    agents = "".join(
        f'<a href="install/{slug}/">{esc(AGENTS[slug][0])}</a>'
        for slug in ("codex", "claude-code", "cursor", "gemini-cli", "github-copilot")
    )

    ordered = sorted(
        (e for e in ENGINES if site.engine_count(e[4])),
        key=lambda e: -site.engine_count(e[4]),
    )
    tiles = []
    for name, version, _sig, cat, prefix in ordered:
        count = site.engine_count(prefix)
        href = f"engines/{prefix.rstrip('-')}/"
        ver = f'<span class="engine-ver">{esc(version)}</span>' if version else ""
        tiles.append(
            f'<a class="card engine" href="{href}" style="--i:{len(tiles)}">'
            f'<span class="engine-name">{esc(name)}</span>{ver}'
            f'<span class="engine-count">{count}件</span></a>'
        )
    groups = []
    for slug in ("disciplines", "genres", "workflows"):
        group = site.by_cat.get(slug, [])
        if not group:
            continue
        label, kind, phrase = CATEGORY_META[slug]
        groups.append(
            f'<a class="card group" href="{slug}/" style="--k:var(--k-{kind})">'
            f'<span class="tag"><i></i>{len(group)}件</span>'
            f"<h3>{esc(label)}</h3><p>{esc(capfirst(phrase))}</p>"
            f'<span class="card-go">{icon("arrow")}</span></a>'
        )

    headline = '<span class="h1a">ゲーム開発の Agent Skills</span> <span class="h1b">日本語リファレンス</span>'
    body = f"""
<section class="hero" data-hero data-drone="1.02,0.08" data-drone-sm="0.86,0,0,-16" data-drone-home>
<div class="hero-in">
<h1>{headline}</h1>
<p class="hero-sub">全{total}件 · {engines_n}エンジン · 非公式の日本語版</p>
{install_box()}
<div class="works"><span>対応エージェント</span><div class="agent-names">{agents}</div><a class="works-more" href="install/">すべての手順</a></div>
</div>
<a class="scroll-cue" href="#how" aria-label="Skills の選び方へ移動">{icon("down")}</a>
</section>

<section class="section demo-sec" id="how" aria-labelledby="how-title">
<div class="wrap demo-wrap">
<div class="sec-head" data-drone="1.03,0.15" data-drone-sm="0.03,0,0,-16"><h2 id="how-title">依頼に合う Skills を自動で選択</h2></div>
<p class="sec-sub">エージェントが依頼内容と使用エンジンを読み取り、全{total}件から必要な Skills を選びます。</p>
{demo_html(site)}
</div>
</section>

<section class="section" id="engines" aria-labelledby="engines-title" data-night>
<div class="wrap">
<div class="sec-head" data-drone="1.05,0.1" data-drone-sm="0.03,0,0,-16"><h2 id="engines-title">ゲームエンジンを選ぶ</h2></div>
<div class="engine-grid">{"".join(tiles)}</div>
<div class="group-grid">{"".join(groups)}</div>
</div>
</section>

<section class="section" id="skills" aria-labelledby="skills-title">
<div class="wrap">
<div class="sec-head" data-drone="1.06,0.1" data-drone-sm="0.03,0,0,-16" data-read>
<h2 id="skills-title">全{total}件の Skills</h2>
<button class="hint" type="button" data-search-open>{icon("search")}<span>検索</span><kbd>/</kbd></button>
</div>
{skills_index(site)}
</div>
</section>

<section class="cta" data-camp data-drone="0.5,0.8">
<div class="cta-in">
<h2>AI エージェントに追加する</h2>
{install_box(size="install-lg")}
<a class="btn-ghost" href="{REPO_URL}">{icon("star")}<span>公式 GitHub リポジトリ</span></a>
</div>
</section>
"""
    ld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "Game Development Agent Skills",
            "url": f"{base_url}/",
            "description": f"ゲーム開発向けの Agent Skills {total}件を収録した日本語リファレンス。",
        },
        {
            "@context": "https://schema.org",
            "@type": "SoftwareSourceCode",
            "name": SITE_NAME,
            "codeRepository": REPO_URL,
            "license": "https://www.apache.org/licenses/LICENSE-2.0",
            "author": {"@type": "Person", "name": "Abhishek Barali", "url": "https://github.com/AbhishekBarali"},
        },
    ]
    write(
        out,
        "index.html",
        site.page(
            title="ゲーム開発 Agent Skills 日本語版",
            description=meta_description(
                f"Godot、Unity、Unreal Engine など12エンジンに対応した、"
                "ゲーム開発 Agent Skills {total}件の非公式日本語版。"
            ),
            canonical=f"{base_url}/",
            body=body,
            depth=0,
            ld=ld,
            body_class="home",
        ),
    )


def build_category(out: Path, slug: str, skills: list[Skill], base_url: str, site: Site | None = None) -> None:
    site = site or _site(skills, base_url)
    heading, lead = CATEGORIES[slug]
    label, kind, phrase = CATEGORY_META[slug]
    root = "../"
    engines = [e for e in ENGINES if e[3] == slug]
    n = len(skills)

    if len(engines) == 1:
        name, version = engines[0][0], engines[0][1]
        summary = f"{name} {version} の Skills {n}件。{phrase}".replace("  ", " ")
        grid = f'<div class="skill-grid">{"".join(site.skill_card(s, root, show_tag=False, short=True) for s in skills)}</div>'
    elif engines:
        names = [e[0] for e in engines if site.engine_count(e[4])]
        summary = f"{join_names(names)} の Skills {n}件。"
        big = [e for e in engines if site.engine_count(e[4]) >= 4]
        if big:
            blocks = []
            rest_names = []
            rest_cards = []
            for name, _v, _sig, _cat, prefix in engines:
                group = [s for s in skills if s.name.startswith(prefix)]
                if not group:
                    continue
                if len(group) >= 4:
                    cards = "".join(
                        site.skill_card(s, root, show_tag=False, short=True, anchor=engine_anchor(name) if k == 0 else "")
                        for k, s in enumerate(group)
                    )
                    blocks.append(f'<section class="sub"><h2>{esc(name)} <span>{len(group)}</span></h2>'
                                  f'<div class="skill-grid">{cards}</div></section>')
                else:
                    rest_names.append(name)
                    rest_cards += [site.skill_card(s, root, show_tag=False, anchor=engine_anchor(name) if k == 0 else "")
                                   for k, s in enumerate(group)]
            if rest_cards:
                blocks.append(f'<section class="sub"><h2>{esc(join_names(rest_names))} <span>{len(rest_cards)}</span></h2>'
                              f'<div class="skill-grid">{"".join(rest_cards)}</div></section>')
            grid = "".join(blocks)
        else:
            seen: set[str] = set()
            cards = []
            for s in skills:
                info = s.engine_info
                anchor = ""
                if info and info[0] not in seen:
                    seen.add(info[0])
                    anchor = engine_anchor(info[0])
                cards.append(site.skill_card(s, root, anchor=anchor))
            grid = f'<div class="skill-grid">{"".join(cards)}</div>'
    else:
        summary = f"エンジン共通の Skills {n}件。{phrase}"
        grid = f'<div class="skill-grid">{"".join(site.skill_card(s, root, show_tag=False) for s in skills)}</div>'

    bundle = f"claude plugin install {slug}@{PLUGIN_MARKETPLACE}"
    body = f"""
<section class="page-hero">
{aurora("aurora-side")}
<div class="wrap page-hero-in">
{breadcrumb([("Skills", "../#skills"), (label, "")])}
<h1>{esc(label)}</h1>
<p class="lead">{esc(summary)}</p>
<div class="hero-actions">
{install_box(size="install-plain", label="すべての Skills のインストールコマンドをコピー")}
<button class="bundle-btn" type="button" data-copy="{esc(bundle)}" aria-label="このグループ用の Claude Code コマンドをコピー">{icon("copy")}<span>Claude Code でこのグループを追加</span></button>
</div>
</div>
</section>
<section class="section cat-body">
<div class="wrap">{grid}</div>
</section>
"""
    ld = [breadcrumb_ld([("Skills", f"{base_url}/"), (label, f"{base_url}/{slug}/")])]
    write(
        out,
        f"{slug}/index.html",
        site.page(
            title=f"{heading}（{len(skills)}件）",
            description=meta_description(lead),
            canonical=f"{base_url}/{slug}/",
            body=body,
            depth=1,
            nav="skills",
            ld=ld,
            body_class="cat",
        ),
    )


def skill_article(site: Site, skill: Skill, root: str) -> tuple[str, list[tuple[int, str, str]]]:
    """Render a skill's playbook body (without its H1) and return (html, toc)."""
    lines = skill.body.splitlines()
    for k, line in enumerate(lines):
        if line.startswith("# "):
            lines = lines[k + 1:]
            break
    renderer = markdown.Renderer(
        resolve_link=site.link_resolver(skill.rel_source, root),
        code_link=lambda code: site.inline_target(code, skill.rel_source, root),
        heading_ids=DOCUMENTS[skill.rel_source]["anchors"],
    )
    rendered = renderer.render("\n".join(lines))
    return tidy_playbook(rendered.html), rendered.toc


def page_nav(site: Site, skill: Skill, root: str, toc: list[tuple[int, str, str]], install_html: str) -> tuple[str, str]:
    """(right column for wide screens, inline panel for narrow screens)."""
    toc_items = "".join(
        f'<li><a href="#{hid}">{esc(text)}</a></li>' for lvl, hid, text in toc if lvl == 2
    )
    files = skill.bundled_files()
    file_items = ""
    for _f, rel in files:
        folder, _, fname = rel.rpartition("/")
        file_items += (
            f'<li><a href="{esc(site.source_link(f"{skill.rel_dir}/{rel}", root))}">{icon("file")}'
            f'<span><b>{esc(fname)}</b><i>{esc(folder)}/</i></span></a></li>'
        )
    files_html = f'<p class="toc-title">付属ファイル</p><ul class="toc-files">{file_items}</ul>' if file_items else ""
    toc_html = f'<p class="toc-title">このページの目次</p><ul class="toc-list" data-toc>{toc_items}</ul>' if toc_items else ""
    src = f'<a class="toc-src" href="{GITHUB_BLOB}/{skill.rel_source}">{icon("github")}<span>GitHub で原文を読む</span></a>'
    right = f'<aside class="toc" aria-label="このページの目次"><div class="toc-in">{install_html}{toc_html}{files_html}{src}</div></aside>'
    count = len([1 for lvl, _h, _t in toc if lvl == 2])
    inline = (
        f'<details class="toc-inline"><summary>このページの目次 <span>{count}項目</span>{icon("chev", "ico chev")}</summary>'
        f'<div class="toc-inline-in">{toc_html.replace(" data-toc", "")}{files_html}{src}</div></details>'
        if (toc_items or files_html) else ""
    )
    return right, inline


def doc_page(site: Site, skill: Skill, root: str, *, crumbs: list[tuple[str, str]], kind: str,
             pill: str, install_cmd: str, install_note: str, current_cat: str, pager: str = "") -> str:
    article, toc = skill_article(site, skill, root)

    install_html = (
        f'<div class="side-install"><p class="toc-title">インストール</p>'
        f'{install_box(install_cmd, size="install-plain install-stack", label="この Skill のインストールコマンドをコピー")}'
        f"<p>{install_note}</p></div>"
    )
    right, inline = page_nav(site, skill, root, toc, install_html)
    return f"""
<div class="doc" style="--k:var(--k-{kind})">
{aurora("aurora-doc")}
{site.side_nav(root, current_cat, skill.name)}
<article class="doc-main">
{breadcrumb(crumbs)}
<header class="doc-head">
<h1>{esc(skill.title)}</h1>
<p class="lead">{site.inline(skill.summary, root, skill.name)}</p>
<p class="meta"><span class="pill pill-k"><i></i>{esc(pill)}</span></p>
</header>
<div class="doc-install-inline">{install_html}</div>
{inline}
<div class="playbook">
<p class="edition-note">上流資料の日本語訳 · <a href="{GITHUB_BLOB}/{skill.rel_source}">対応する原文</a></p>
{article}
</div>
{pager}
</article>
{right}
</div>
"""


def build_skill(out: Path, skill: Skill, siblings: list[Skill], base_url: str, site: Site | None = None) -> None:
    site = site or _site([*siblings], base_url)
    root = "../../"
    label, kind, _ = CATEGORY_META.get(skill.category, ("", "engine", ""))

    idx = next((k for k, s in enumerate(siblings) if s.name == skill.name), 0)
    prev_s = siblings[idx - 1] if idx > 0 else None
    next_s = siblings[idx + 1] if idx + 1 < len(siblings) else None
    pager = '<nav class="pager" aria-label="前後の Skills">'
    if prev_s:
        pager += f'<a class="card pg-prev" href="../{esc(prev_s.name)}/"><span>前へ</span><b>{esc(prev_s.title)}</b></a>'
    if next_s:
        pager += f'<a class="card pg-next" href="../{esc(next_s.name)}/"><span>次へ</span><b>{esc(next_s.title)}</b></a>'
    pager += "</nav>"

    body = doc_page(
        site, skill, root,
        crumbs=[("Skills", "../../#skills"), (label, "../"), (skill.title, "")],
        kind=kind,
        pill=skill.pin or label,
        install_cmd=f"{INSTALL_CMD} --skill {skill.name}",
        install_note=f"この Skill を追加します。全{len(site.skills)}件を追加する場合は <code>--skill</code> を省きます。",
        current_cat=skill.category,
        pager=pager,
    )
    ld = [
        breadcrumb_ld([
            ("Skills", f"{base_url}/"), (label, f"{base_url}/{skill.category}/"),
            (skill.heading, f"{base_url}/{skill.url_path}"),
        ]),
        {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": skill.heading,
            "description": meta_description(strip_md(skill.description)),
            "url": f"{base_url}/{skill.url_path}",
            "isPartOf": {"@type": "WebSite", "name": "Game Development Agent Skills", "url": f"{base_url}/"},
            "author": {"@type": "Person", "name": "Abhishek Barali"},
            "license": "https://www.apache.org/licenses/LICENSE-2.0",
        },
    ]
    write(
        out,
        f"{skill.url_path}index.html",
        site.page(
            title=f"{skill.heading} — Agent Skill",
            description=meta_description(strip_md(skill.description)),
            canonical=f"{base_url}/{skill.url_path}",
            body=body,
            depth=2,
            nav="skills",
            ld=ld,
            body_class="doc-page",
        ),
    )


def build_router(out: Path, site: Site) -> bool:
    router = site.router
    if router is None:
        return False
    root = "../"
    router.heading = "Skills の選び方"
    body = doc_page(
        site, router, root,
        crumbs=[("Skills", "../#skills"), ("Skills の選び方", "")],
        kind="discipline",
        pill="全エンジン共通",
        install_cmd=f"{INSTALL_CMD} --skill router",
        install_note=f"全件インストール時に含まれます。Claude Code で個別に追加するコマンドです。 <code>claude plugin install router@{PLUGIN_MARKETPLACE}</code>",
        current_cat="router",
    )
    write(
        out,
        "router/index.html",
        site.page(
            title="依頼に合う Skills の選び方",
            description=meta_description(
                "ルーターがプロジェクトのファイルからエンジンを判別し、"
                f"{len(site.skills)}件から依頼に必要な Skills を読み込む仕組み。"
            ),
            canonical=f"{site.base_url}/router/",
            body=body,
            depth=1,
            body_class="doc-page",
        ),
    )
    return True


def load_plugins() -> list[tuple[str, str]]:
    return [(p["name"], p.get("description", "")) for p in UPSTREAM["marketplace"]]


def bundle_chips(site: Site) -> str:
    chips = []
    for name, _desc in load_plugins():
        if name == "gamedev":
            what = f"全 Skills（{len(site.skills)}件）"
        elif name == "router":
            what = "依頼に合う Skills の選択"
        elif name in CATEGORY_META:
            count = len(site.by_cat.get(name, []))
            what = f"{CATEGORY_META[name][0]} · {count}件"
        else:
            what = ""
        cmd = f"claude plugin install {name}@{PLUGIN_MARKETPLACE}"
        chips.append(
            f'<button class="bundle" type="button" data-copy="{esc(cmd)}" aria-label="{esc(cmd)} をコピー">'
            f"<code>{esc(name)}</code><span>{esc(what)}</span>{icon('copy')}</button>"
        )
    return "".join(chips)


def build_install_pages(out: Path, skills: list[Skill], base_url: str, site: Site | None = None) -> None:
    site = site or _site(skills, base_url)
    total = len(skills)
    agent_tiles = "".join(
        f'<a class="card agent" href="{slug}/"><b>{esc(info[0])}</b><span class="card-go">{icon("arrow")}</span></a>'
        for slug, info in AGENTS.items()
    )
    chips = bundle_chips(site)
    plugin_html = ""
    if chips:
        plugin_html = f"""<h2 id="plugin">Claude Code のプラグインで追加</h2>
<p>全{total}件をまとめて追加できます。使用するエンジンが決まっている場合は、ルーターとエンジン用のバンドルを追加できます。</p>
{cmd_block([f"claude plugin marketplace add {REPO_SLUG}", f"claude plugin install gamedev@{PLUGIN_MARKETPLACE}"], "Claude Code")}
<p class="bundles-hint">バンドルを選ぶとインストールコマンドをコピーできます。</p>
<div class="bundles">{chips}</div>"""

    body = f"""
<section class="page-hero">
{aurora("aurora-side")}
<div class="wrap narrow page-hero-in">
{breadcrumb([("Skills", "../#skills"), ("インストール", "")])}
<h1>インストール</h1>
<p class="lead">1つのコマンドで利用中のエージェントを検出し、全{total}件を追加します。</p>
{install_box()}
<p class="next">Node.js 22.20 以降が必要です。追加後は「Godot のプレイヤーに二段ジャンプを追加して」のように依頼できます。</p>
<details class="options"><summary>オプション {icon("chev", "ico chev")}</summary>
<dl>
<div><dt><code>--list</code></dt><dd>追加対象を事前に確認</dd></div>
<div><dt><code>-g</code></dt><dd>ユーザー全体に追加</dd></div>
<div><dt><code>-a cursor</code></dt><dd>追加先のエージェントを指定</dd></div>
<div><dt><code>--skill name</code></dt><dd>特定の Skill だけを追加</dd></div>
</dl></details>
</div>
</section>
<section class="section install-body">
<div class="wrap narrow prose">
<h2 id="agents">エージェント別の設定</h2>
<p>手動で配置するときのフォルダーも確認できます。</p>
<div class="agent-grid">{agent_tiles}</div>
<p><a href="manual/">追加と設定の詳細</a> · <a href="../docs/compatibility/">エージェントとの互換性</a> · <a href="../docs/skill-format/">Skill のファイル形式</a></p>
{plugin_html}
</div>
</section>
"""
    write(
        out,
        "install/index.html",
        site.page(
            title="ゲーム開発 Agent Skills のインストール",
            description=meta_description(
                "ゲーム開発 Agent Skills を Claude Code、Cursor、Kiro、"
                "Codex、Gemini CLI、Copilot、Windsurf、Cline などに追加する手順。"
            ),
            canonical=f"{base_url}/install/",
            body=body,
            depth=1,
            nav="install",
        ),
    )

    for slug, (display, directory, note) in AGENTS.items():
        note_html = f"<p>{esc(note)}</p>\n" if note else ""
        if slug == "claude-code":
            note_html += (
                "<p>Claude Code で一覧に表示できる Skill の説明には上限があります。"
                "<code>skillListingBudgetFraction</code> を増やす（例 <code>0.02</code>）か、"
                "ルーターと使用エンジンのバンドルを個別に追加してください。</p>\n"
            )
        groups = "".join(
            f'<a class="card group" href="../../{slug2}/" style="--k:var(--k-{CATEGORY_META[slug2][1]})">'
            f'<span class="tag"><i></i>{len(site.by_cat.get(slug2, []))}件</span>'
            f"<h3>{esc(CATEGORY_META[slug2][0])}</h3><p>{esc(capfirst(CATEGORY_META[slug2][2]))}</p>"
            f'<span class="card-go">{icon("arrow")}</span></a>'
            for slug2 in CATEGORIES if site.by_cat.get(slug2)
        )
        body = f"""
<section class="page-hero">
{aurora("aurora-side")}
<div class="wrap narrow page-hero-in">
{breadcrumb([("Skills", "../../#skills"), ("インストール", "../"), (display, "")])}
<h1>{esc(display)} へのインストール</h1>
<p class="lead">{esc(display)} に全{total}件を追加します。依頼に応じて必要な Skills が読み込まれます。</p>
{install_box()}
</div>
</section>
<section class="section install-body">
<div class="wrap narrow prose">
<p class="agent-dir">手動で追加するときは、Skill のフォルダーを <code>{esc(directory)}</code> にコピーします。</p>
{note_html}<h2 id="browse">カテゴリから探す</h2>
<div class="group-grid group-grid-all">{groups}</div>
</div>
</section>
"""
        write(
            out,
            f"install/{slug}/index.html",
            site.page(
                title=f"{display} へのインストール",
                description=meta_description(
                    f"{display} にゲーム開発 Skills {total}件を追加する手順。"
                    f"Skills の配置先は {directory} です。"
                ),
                canonical=f"{base_url}/install/{slug}/",
                body=body,
                depth=2,
                nav="install",
            ),
        )


def build_404(out: Path, site: Site) -> None:
    # Served from any depth, so links are absolute to the site root.
    root = site.base_url + "/"
    body = f"""
<section class="page-hero notfound">
{aurora()}
<div class="wrap narrow page-hero-in">
<p class="nf-num" aria-hidden="true">404</p>
<h1>ページが見つかりません</h1>
<p class="lead">Skills の一覧や検索から目的のページを探せます。</p>
<p class="nf-actions"><a class="btn" href="{root}">トップへ戻る</a><a class="btn-ghost" href="{root}#skills">Skills 一覧</a></p>
</div>
</section>
"""
    write(
        out,
        "404.html",
        site.page(
            title="ページが見つかりません | gamedev-skills 日本語版",
            description="ゲーム開発 Agent Skills の一覧と検索。",
            canonical=f"{site.base_url}/404.html",
            body=body,
            depth=0,
            root=root,
            original=f"{UPSTREAM_SITE}/",
        ),
    )


def build_search_index(out: Path, site: Site) -> None:
    items = []
    for s in site.skills:
        items.append({
            "n": s.name, "h": s.title, "s": s.blurb, "d": strip_md(s.english),
            "c": s.tag, "k": s.kind, "u": s.url_path,
            "t": re.sub(r"\s+", " ", strip_md(s.body)),
            "e": s.engine_info[0] if s.engine_info else "",
            "g": [genre for genre, members in ASSOCIATIONS.items() if s.name in members.split()],
        })
    pages = []
    for slug in CATEGORIES:
        if site.by_cat.get(slug):
            label, kind, phrase = CATEGORY_META[slug]
            pages.append({"n": slug, "h": label, "s": phrase, "c": "カテゴリ", "k": kind, "u": f"{slug}/"})
    if site.router:
        pages.append({"n": "router", "h": "Skills の選び方", "s": "エンジンと依頼内容から必要な Skills を選ぶ仕組み。", "c": "ガイド", "k": "discipline", "u": "router/"})
    pages.append({"n": "install", "h": "インストール", "s": "エージェントごとの追加方法とコマンド。", "c": "ガイド", "k": "engine", "u": "install/"})
    for slug, (display, directory, _note) in AGENTS.items():
        pages.append({"n": display, "h": f"{display} へのインストール", "s": f"配置先 {directory}", "c": "インストール", "k": "engine", "u": f"install/{slug}/"})
    pages.extend(search_pages(ENGINES))
    write(out, "search.json", json.dumps({"skills": items, "pages": pages}, ensure_ascii=False, separators=(",", ":")))


def copy_assets(out: Path) -> None:
    for name in ("LICENSE", "NOTICE"):
        shutil.copyfile(REPO_ROOT / name, out / name)
    shutil.copyfile(SITE_SRC / "styles.css", out / "styles.css")
    shutil.copyfile(SITE_SRC / "site.js", out / "site.js")
    shutil.copyfile(SITE_SRC / "world.js", out / "world.js")
    assets = out / "assets"
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    (assets / "art").mkdir(parents=True, exist_ok=True)
    for f in sorted((SITE_SRC / "art").iterdir()):
        if f.is_file():
            shutil.copyfile(f, assets / "art" / f.name)
    for f in sorted((SITE_SRC / "fonts").iterdir()):
        if f.is_file():
            shutil.copyfile(f, assets / "fonts" / f.name)


def build_sitemap(out: Path, urls: list[str], base_url: str) -> None:
    today = UPSTREAM["date"]
    entries = "\n".join(
        f"  <url><loc>{html.escape(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls
    )
    write(
        out,
        "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>\n",
    )
    write(
        out,
        "robots.txt",
        "User-agent: *\nDisallow: /\n",
    )


# --------------------------------------------------------------------------- #

def prepare_output(out: Path, *, clean: bool) -> Path:
    """Create output, clearing only explicitly selected, generator-owned directories."""
    out = out.expanduser().absolute()
    if out.is_symlink():
        raise ValueError("output must not be a symlink")
    out = out.resolve()
    repo = REPO_ROOT.resolve()
    if out == Path(out.anchor) or out == repo or out in repo.parents:
        raise ValueError("output must not be a filesystem root, the repository, or its ancestor")
    if out.exists():
        if not out.is_dir():
            raise ValueError("output exists and is not a directory")
        if any(out.iterdir()):
            if not clean:
                raise ValueError("output is not empty; use --clean only for this generator's output")
            marker = out / OUTPUT_MARKER
            if (marker.is_symlink() or not marker.is_file()
                    or marker.read_text(encoding="utf-8") != OUTPUT_MARKER_CONTENT):
                raise ValueError("refusing to clean output without the correct generator marker")
            shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    # Mark before rendering so an interrupted generation can be retried with --clean.
    (out / OUTPUT_MARKER).write_text(OUTPUT_MARKER_CONTENT, encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output directory")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="canonical base URL")
    ap.add_argument("--clean", action="store_true",
                    help="replace non-empty output only when it has this generator's marker")
    args = ap.parse_args()

    base_url = args.base_url.rstrip("/")
    skills = collect_skills()
    if not skills:
        print("No SKILL.md files found under skills/.")
        return 1

    by_cat: dict[str, list[Skill]] = {}
    for s in skills:
        by_cat.setdefault(s.category, []).append(s)

    unknown = sorted(set(by_cat) - set(CATEGORIES))
    if unknown:
        print(f"FAILED — skills use unknown category values: {', '.join(unknown)}")
        return 1

    # Invalid source input must leave even previously generated output untouched.
    try:
        out = prepare_output(Path(args.out), clean=args.clean)
    except (OSError, ValueError) as exc:
        print(f"FAILED — {exc}", file=sys.stderr)
        return 1

    site = _site(skills, base_url)
    urls = [f"{base_url}/", f"{base_url}/install/"]

    build_index(out, site)
    build_install_pages(out, skills, base_url, site)
    urls += [f"{base_url}/install/{slug}/" for slug in AGENTS]
    if build_router(out, site):
        urls.append(f"{base_url}/router/")

    for slug in CATEGORIES:
        group = by_cat.get(slug)
        if not group:
            continue
        build_category(out, slug, group, base_url, site)
        urls.append(f"{base_url}/{slug}/")
        for skill in group:
            build_skill(out, skill, group, base_url, site)
            urls.append(f"{base_url}/{skill.url_path}")

    urls.extend(build_extra_pages(out, site, ENGINES, (
        markdown, write, breadcrumb, icon, UPSTREAM_SITE, GITHUB_BLOB, DOCUMENTS, REPO_ROOT, read_translation,
    )))
    build_404(out, site)
    build_search_index(out, site)
    copy_assets(out)
    build_sitemap(out, urls, base_url)

    print(f"Generated {len(urls)} pages for {len(skills)} skills into {out}/")
    print(f"Categories: {', '.join(f'{k}={len(v)}' for k, v in sorted(by_cat.items()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
