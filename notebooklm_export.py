"""Generate public-only, NotebookLM-friendly encyclopedia source pages.

Only consume the existing generated public search-index.json. Never read the
private Keeper repo, project attachments, or unpublished editorial drafts.
Each category becomes a complete standalone HTML document: NotebookLM does
not follow links to the site's individual articles when importing a URL.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import mistune


def _plain_wikilinks(text: str) -> str:
    """Preserve displayed link text without implying linked articles were imported."""
    def substitute(match):
        value = match.group(1)
        return value.split("|", 1)[1] if "|" in value else value.split("#", 1)[0]
    return re.sub(r"\[\[([^\]]+)\]\]", substitute, text)


def write_notebooklm_sources(site: Path, base: str, categories: list[dict]) -> dict:
    site = Path(site)
    entries = json.loads((site / "search-index.json").read_text(encoding="utf-8"))
    articles = [record for record in entries if record.get("type") == "article"]
    export_dir = site / "notebooklm"
    export_dir.mkdir(parents=True, exist_ok=True)
    md = mistune.create_markdown(escape=True, plugins=["table", "strikethrough"])
    index_rows = []
    exported_slugs = set()

    for category in categories:
        name, slug = category["name"], category["slug"]
        records = sorted(
            (entry for entry in articles if entry["category"] == name),
            key=lambda record: record["title"].casefold(),
        )
        if not records:
            raise ValueError(f"NotebookLM category unexpectedly empty: {name}")
        destination = export_dir / slug
        destination.mkdir(parents=True, exist_ok=True)

        sections = []
        for article in records:
            article_slug = article["slug"]
            if article_slug in exported_slugs:
                raise ValueError(f"NotebookLM duplicate article: {article_slug}")
            exported_slugs.add(article_slug)
            source_url = base.rstrip("/") + "/articles/" + article_slug + "/"
            title = html.escape(article["title"])
            summary = html.escape(str(article.get("summary") or ""))
            entry_id = html.escape(str(article.get("entry") or ""))
            source_text = _plain_wikilinks(article["body"])
            # Keep readable descriptions while removing media and external links.
            # The original canonical URL above remains the citation destination.
            source_text = re.sub(r"!\\[([^\\]]*)\\]\\([^)]+\\)", r"\\1", source_text)
            source_text = re.sub(r"\\[([^\\]]+)\\]\\([^)]+\\)", r"\\1", source_text)
            body = md(source_text)
            sections.append(
                '<section class="archive-record" id="' + html.escape(article_slug, quote=True) + '">'
                '<h2>' + title + '</h2>'
                '<p><strong>Archive record:</strong> ' + entry_id + '</p>'
                '<p><strong>Original article:</strong> <a href="' + html.escape(source_url, quote=True) + '">'
                + html.escape(source_url) + '</a></p>'
                '<p><strong>Summary:</strong> ' + summary + '</p>'
                '<div class="record-text">' + body + '</div>'
                '</section>'
            )

        document = (
            '<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="robots" content="noindex,follow">'
            '<title>' + html.escape(name) + ' — Archives of Avalor: NotebookLM Edition</title>'
            '</head><body><main>'
            '<h1>The Archives of Avalor — ' + html.escape(name) + '</h1>'
            '<p>This is a text-only compilation of <strong>' + str(len(records)) +
            ' public articles</strong> from the Scholar\'s Edition of the Archives of Avalor.'
            ' It is generated from the published encyclopedia and contains no Keeper-only'
            ' notes. Each article below includes its original URL.</p>'
            + "\n".join(sections) + '</main></body></html>'
        )
        (destination / "index.html").write_text(document, encoding="utf-8")
        index_rows.append((name, slug, len(records)))

    expected = {article["slug"] for article in articles}
    if expected != exported_slugs:
        raise ValueError(f"NotebookLM export mismatch: missing {sorted(expected - exported_slugs)}")
    links = "".join(
        '<li><a href="' + html.escape(slug) + '/">' + html.escape(name) +
        '</a> (' + str(count) + ' articles)</li>'
        for name, slug, count in index_rows
    )
    (export_dir / "index.html").write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex,follow">'
        '<title>NotebookLM Sources — Archives of Avalor</title>'
        '</head><body><main><h1>Archives of Avalor — NotebookLM Sources</h1>'
        '<p>Import the following five direct website URLs into NotebookLM.'
        ' An archive homepage by itself does not import linked articles.'
        ' These collections are updated automatically when the public wiki builds.'
        ' They contain public lore only and omit restricted Keeper material.</p>'
        '<ul>' + links + '</ul></main></body></html>',
        encoding="utf-8",
    )
    return {"articles": len(articles), "collections": len(index_rows)}
