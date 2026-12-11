"""Render supplementary pages and data using the upstream site templates."""
from pathlib import PurePosixPath
from html import escape as esc

from ja_catalog import ENGINE_INTRO, GENRES, GUIDES, SUPPORT, split_resource


def filter_controls(engines):
    engine_opts = "".join(f'<option value="{esc(name)}">{esc(name)}</option>' for name, *_ in engines)
    genre_opts = "".join(f'<option value="{slug}">{esc(name)}</option>' for slug, name in GENRES.items())
    return f"""
<form class="catalog-filters glass" data-catalog-filter hidden>
<label>キーワード <input type="search" name="q" placeholder="例：物理、physics"></label>
<label>エンジン <select name="engine"><option value="">すべて</option>{engine_opts}</select></label>
<label>ジャンル <select name="genre"><option value="">すべて</option>{genre_opts}</select></label>
<button class="btn-ghost" type="reset">クリア</button>
<p class="filter-feedback" role="status"></p>
</form>
"""


def search_pages(engines):
    pages = [
        {
            "n": name, "h": name + " の Skills", "s": ENGINE_INTRO[name],
            "c": "エンジン", "k": "engine", "u": f"engines/{prefix.rstrip('-')}/",
        }
        for name, _, _, _, prefix in engines
    ]
    pages.extend(
        {
            "n": slug, "h": title, "s": lead, "d": f"CampanellaHuB {slug}",
            "c": "CampanellaHuB", "k": "workflow", "u": f"campanellahub/{slug}/",
        }
        for slug, (title, lead, _) in GUIDES.items()
    )
    return pages


def build_extra_pages(out, site, engines, common):
    markdown, write, breadcrumb, icon, original, blob, docs, repo, read_translation = common
    base = site.base_url
    urls = []

    def add(route, heading, lead, body, links, source, nav="skills"):
        root = "../" * route.count("/")
        crumbs = breadcrumb([("Skills", root + "#skills"), *links, (heading, "")])
        html = f"""
<section class="page-hero"><div class="wrap page-hero-in">
{crumbs}
<h1>{esc(heading)}</h1>
<p class="lead">{esc(lead)}</p>
</div></section>
{body}
"""
        canonical = f"{base}/{route}"
        write(out, route + "index.html", site.page(
            title=f"{heading} | gamedev-skills 日本語版",
            description=lead,
            canonical=canonical,
            body=html,
            depth=route.count("/"),
            nav=nav,
            original=source,
        ))
        urls.append(canonical)

    for name, version, signal, cat, prefix in engines:
        group = [s for s in site.skills if s.name.startswith(prefix)]
        if not group:
            continue
        cards = "".join(site.skill_card(sk, "../../", show_tag=False, short=True) for sk in group)
        version = f"<p>上流での確認対象 <code>{esc(version)}</code></p>" if version else ""
        body = f"""
<section class="section cat-body"><div class="wrap">
<div class="glass engine-details">{version}<p>プロジェクトの判別に使うファイルや依存関係 <code>{esc(signal)}</code></p>
<p><a href="../../docs/version-support/">対応バージョンの詳細</a></p></div>
<div class="skill-grid">{cards}</div>
</div></section>"""
        route = f"engines/{prefix.rstrip('-')}/"
        add(route, f"{name} の Skills", ENGINE_INTRO[name], body,
            [("ゲームエンジン", "../../#engines")], f"{original}/{cat}/")

    for file, route in site.ref_routes.items():
        root = "../" * route.count("/")
        contents = read_translation(file)
        lines = contents.lstrip("\n").splitlines()
        first = lines[0] if lines else ""
        name = PurePosixPath(file).stem
        heading = first.removeprefix("# ") if first.startswith("# ") else name
        lines = lines[1:] if first.startswith("# ") else lines
        folder, _, _ = split_resource(file)
        parent = site.routes.get(f"{folder}/SKILL.md")
        owner = site.by_name.get(folder.rsplit("/", 1)[-1])
        lead = f"{owner.title} の付属資料（{name}.md）。" if owner else f"上流の参考資料 {name}.md の日本語訳。"
        if file in SUPPORT:
            heading, lead = SUPPORT[file]
        renderer = markdown.Renderer(
            resolve_link=site.link_resolver(file, root),
            code_link=lambda code: site.inline_target(code, file, root),
            heading_ids=docs[file]["anchors"],
        )
        article = renderer.render("\n".join(lines))
        source = f"{blob}/{file}"
        link = [(owner.title if owner else "Skills の選び方", root + parent)] if parent else []
        toc = "".join(f'<li><a href="#{anchor}">{esc(title)}</a></li>' for level, anchor, title in article.toc if level == 2)
        toc_html = f'<details class="reference-toc"><summary>このページの目次</summary><ul>{toc}</ul></details>' if toc else ""
        body = (
            f'<section class="section cat-body"><article class="wrap narrow playbook">'
            f'<p class="edition-note">上流資料の日本語訳 · <a href="{source}">対応する原文</a></p>{toc_html}'
            f'{article.html}</article></section>'
        )
        # The parent skill and file name make translations with common titles distinguishable.
        title = f"{heading} · {name}.md" if file in SUPPORT else f"{heading} · {folder.rsplit('/', 1)[-1]}/{name}.md"
        add(route, title, lead, body, link, source)

    guide_root = "campanellahub/"
    guide_cards = "".join(
        f'<a class="card skill-card" href="{slug}/" style="--k:var(--k-workflow)">'
        f'<h3>{esc(heading)}</h3><p>{esc(lead)}</p><span class="card-go">{icon("arrow")}</span></a>'
        for slug, (heading, lead, _) in GUIDES.items()
    )
    add(guide_root, "CampanellaHuB 活用ガイド", "7つのゲーム企画に合わせた Skills の選び方、実装例、Codex への依頼文。",
        f'<section class="section cat-body"><div class="wrap"><p class="edition-note">日本語版の独自ガイド</p>'
        f'<div class="skill-grid">{guide_cards}</div></div></section>', [], f"{original}/#skills", "guides")

    for slug, (heading, lead, upstream) in GUIDES.items():
        contents = (repo / "guides" / f"{slug}.md").read_text(encoding="utf-8")
        renderer = markdown.Renderer(code_link=lambda code: site.skill_link(code, "../../"))
        article = renderer.render(contents)
        source = f"{original}/{upstream}"
        body = (
            '<section class="section cat-body"><article class="wrap narrow playbook">'
            f'<p class="edition-note">日本語版の独自ガイド · <a href="{source}">関連する公式リファレンス</a></p>'
            f'{article.html}</article></section>'
        )
        add(guide_root + slug + "/", heading, lead, body,
            [("CampanellaHuB 活用ガイド", "../")], source, "guides")

    return urls
