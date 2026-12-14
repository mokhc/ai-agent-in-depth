#!/usr/bin/env python3
"""Build a dependency-free static HTML site from the book's Markdown sources.

The output is a set of plain ``.html`` files plus ``assets/`` and ``images/``
that can be opened directly from disk or served by any static host (for example
GitHub Pages). There is no client build step and no server: the only
third-party runtime is KaTeX, loaded from a CDN, used to typeset the book's
LaTeX math.

Sources live in ``content/`` (the book's English Markdown chapters) and figures
in ``images/revised/``. The Markdown is authored for Pandoc/LaTeX, so the
builder normalises a few constructs:

* Pandoc attribute blocks (``{.unnumbered}``, ``{height=55%}``) are stripped.
* ``$...$`` / ``$$...$$`` math is protected from the Markdown parser and turned
  into KaTeX ``\\(...\\)`` / ``\\[...\\]`` spans.
* A standalone figure (an image whose alt text carries its label) becomes a
  ``<figure>`` with a visible ``<figcaption>``.
* ``> **Experiment ...`` blockquotes become highlighted callout boxes.

Usage:
    py -3.11 build_site.py
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"

SITE_TITLE = "AI Agents in Depth"
SITE_SUBTITLE = "Design Principles and Engineering Practice"
SITE_AUTHOR = "Bojie Li"
FORMULA = "Agent = LLM + Context + Tools"
REPO_URL = "https://github.com/bojieli/ai-agent-book"
REPO_LABEL = "bojieli/ai-agent-book"
LICENSE_NAME = "Apache License 2.0"
CODE_LICENSE_NAME = "MIT License"

# Source Markdown file -> page slug, in reading order.
BOOK = [
    ("introduction.md", "introduction"),
    ("chapter1.md", "chapter1"),
    ("chapter2.md", "chapter2"),
    ("chapter3.md", "chapter3"),
    ("chapter4.md", "chapter4"),
    ("chapter5.md", "chapter5"),
    ("chapter6.md", "chapter6"),
    ("chapter7.md", "chapter7"),
    ("chapter8.md", "chapter8"),
    ("chapter9.md", "chapter9"),
    ("chapter10.md", "chapter10"),
    ("afterword.md", "afterword"),
    ("reference-answers.md", "reference-answers"),
]

# Sidebar grouping: "front" pages before the numbered chapters, "back" after.
FRONT = {"introduction"}
BACK = {"afterword", "reference-answers"}

SPECIAL_LABELS = {
    "introduction": "Introduction",
    "afterword": "Afterword",
    "reference-answers": "Reference Answers",
}

# --------------------------------------------------------------------------
# Markdown parsing
# --------------------------------------------------------------------------

MARKDOWN = (
    MarkdownIt(
        "commonmark",
        {"html": False, "linkify": False, "typographer": False, "breaks": False},
    )
    .enable(["table", "strikethrough"])
    .use(footnote_plugin)
)

# Fenced code blocks: opening fence (optionally inside a blockquote) through the
# matching closing fence. The book uses ``` fences exclusively.
_FENCE_RE = re.compile(
    r"^[ \t]*(?:>[ \t]?)*(`{3,}|~{3,})[^\n]*\n(?:.*\n)*?[ \t]*(?:>[ \t]?)*\1[ \t]*(?=\n|$)",
    re.M,
)
# Inline code spans (one or more backticks).
_INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1", re.S)

# Pandoc attribute blocks, e.g. `{.unnumbered}`, `{#sec:x}`, `{height=55%}`.
_PANDOC_ATTR_RE = re.compile(
    r"[ \t]*\{(?:\s*#[a-zA-Z0-9_.:-]+|\s*\.[a-zA-Z0-9_-]+|\s*[a-zA-Z0-9_-]+=[^{}]*)+[ \t]*\}"
)

# Display math first, then inline math with guards that keep currency like
# "$80 to $60" or "S$100" from being mistaken for math.
_DISPLAY_MATH_RE = re.compile(r"\$\$(.+?)\$\$", re.S)
_INLINE_MATH_RE = re.compile(
    r"(?<![A-Za-z0-9\\])\$(?![ \t])([^$\n]+?)(?<![ \t\\])\$(?![A-Za-z0-9])"
)

_SENTINEL_L = "\ue000"
_SENTINEL_R = "\ue001"


def _slugify(text: str) -> str:
    slug = text.strip().lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug or "section"


def _protect_code(text: str, store: list[str]) -> str:
    """Replace fenced blocks and inline code with inert sentinels."""

    def stash(match: re.Match) -> str:
        store.append(match.group(0))
        return f"{_SENTINEL_L}C{len(store) - 1}{_SENTINEL_R}"

    text = _FENCE_RE.sub(stash, text)
    return _INLINE_CODE_RE.sub(stash, text)


def _preprocess(text: str) -> str:
    """Strip Pandoc attributes and extract math, leaving the parser's job clean."""
    codes: list[str] = []
    text = _protect_code(text, codes)

    math: list[tuple[str, str]] = []

    def stash_math(kind: str, body: str) -> str:
        math.append((kind, body))
        return f"{_SENTINEL_L}{'D' if kind == 'display' else 'I'}{len(math) - 1}{_SENTINEL_R}"

    text = _DISPLAY_MATH_RE.sub(lambda m: stash_math("display", m.group(1)), text)
    text = _INLINE_MATH_RE.sub(lambda m: stash_math("inline", m.group(1)), text)
    text = _PANDOC_ATTR_RE.sub("", text)

    # Restore code verbatim so the parser sees the original blocks.
    text = re.sub(
        rf"{_SENTINEL_L}C(\d+){_SENTINEL_R}",
        lambda m: codes[int(m.group(1))],
        text,
    )

    # Keep the math table around for the post-render pass.
    _preprocess.math = math  # type: ignore[attr-defined]
    return text


def _restore_math(html_text: str) -> str:
    math = getattr(_preprocess, "math", [])

    def display(match: re.Match) -> str:
        body = html.escape(math[int(match.group(1))][1], quote=False)
        return f'<div class="math math-display">\\[{body}\\]</div>'

    def inline(match: re.Match) -> str:
        body = html.escape(math[int(match.group(1))][1], quote=False)
        return f'<span class="math math-inline">\\({body}\\)</span>'

    html_text = re.sub(
        rf"<p>\s*{_SENTINEL_L}D(\d+){_SENTINEL_R}\s*</p>", display, html_text
    )
    html_text = re.sub(rf"{_SENTINEL_L}D(\d+){_SENTINEL_R}", display, html_text)
    html_text = re.sub(rf"{_SENTINEL_L}I(\d+){_SENTINEL_R}", inline, html_text)
    return html_text


# --------------------------------------------------------------------------
# HTML post-processing
# --------------------------------------------------------------------------

_HEADING_RE = re.compile(r"<h([1-4])>(.*?)</h\1>", re.S)
_IMAGE_PARAGRAPH_RE = re.compile(r"<p>\s*(?P<img><img\b[^>]*?/?>)\s*</p>")
_IMG_ALT_RE = re.compile(r'\balt="([^"]*)"')
_TABLE_RE = re.compile(r"<table>.*?</table>", re.S)


def _wrap_figures(html_text: str) -> str:
    def repl(match: re.Match) -> str:
        img = match.group("img")
        alt_match = _IMG_ALT_RE.search(img)
        if not alt_match or not alt_match.group(1).strip():
            return match.group(0)
        if "loading=" not in img:
            img = img[:-2] + ' loading="lazy" />' if img.endswith("/>") else img
        caption = alt_match.group(1)
        return (
            '<figure class="book-figure">'
            f"{img}"
            f"<figcaption>{caption}</figcaption>"
            "</figure>"
        )

    return _IMAGE_PARAGRAPH_RE.sub(repl, html_text)


def _style_blockquotes(html_text: str) -> str:
    def repl(match: re.Match) -> str:
        snippet = html_text[match.end() : match.end() + 240]
        heading = re.match(r"\s*<p>\s*<strong>(.{0,60})", snippet, re.S)
        cls = "callout"
        if heading and "experiment" in heading.group(1).lower():
            cls = "callout callout-experiment"
        return f'<blockquote class="{cls}">'

    return re.sub(r"<blockquote>", repl, html_text)


def _wrap_tables(html_text: str) -> str:
    return _TABLE_RE.sub(lambda m: f'<div class="table-wrap">{m.group(0)}</div>', html_text)


def _annotate_headings(html_text: str) -> tuple[str, list[dict]]:
    """Give headings stable ids/anchors and collect the on-page outline."""
    outline: list[dict] = []
    used: dict[str, int] = {}

    def repl(match: re.Match) -> str:
        level = int(match.group(1))
        inner = match.group(2)
        plain = re.sub(r'<span class="math math-inline">.*?</span>', " ", inner)
        plain = html.unescape(re.sub(r"<[^>]+>", "", plain)).strip()
        slug = _slugify(plain)
        if slug in used:
            used[slug] += 1
            slug = f"{slug}-{used[slug]}"
        else:
            used[slug] = 0
        if level in (2, 3):
            outline.append({"level": level, "id": slug, "text": plain})
        anchor = (
            f'<a class="heading-anchor" href="#{slug}" '
            f'aria-label="Link to this section">#</a>'
        )
        return f'<h{level} id="{slug}">{inner}{anchor}</h{level}>'

    return _HEADING_RE.sub(repl, html_text), outline


def render_document(source: str) -> tuple[str, list[dict]]:
    """Render one Markdown file to an HTML body fragment plus its outline."""
    body = MARKDOWN.render(_preprocess(source))
    body = _restore_math(body)
    body = _wrap_figures(body)
    body = _wrap_tables(body)
    body = _style_blockquotes(body)
    body, outline = _annotate_headings(body)
    return body, outline


def first_heading(source: str, level: int = 1) -> str:
    match = re.search(rf"^#{{{level}}} (.+)$", source, re.M)
    if not match:
        return ""
    return re.sub(r"\s*\{[^}]*\}\s*$", "", match.group(1)).strip()


# --------------------------------------------------------------------------
# Page shell
# --------------------------------------------------------------------------

KATEX_VERSION = "0.16.11"


def _nav_items(pages: list[dict]) -> list[dict]:
    """Build the sidebar entries in reading order."""
    items: list[dict] = []
    for page in pages:
        slug = page["slug"]
        if slug in FRONT or slug in BACK:
            items.append({"href": f"{slug}.html", "title": page["title"], "num": None})
        else:
            num = slug.replace("chapter", "")
            items.append({"href": f"{slug}.html", "title": page["title"], "num": num})
    return items


def _sidebar(current: str, nav: list[dict]) -> str:
    parts = []
    for item in nav:
        slug = item["href"][: -len(".html")]
        cls = "sidebar-link"
        if slug == current:
            cls += " is-active"
        label = item["title"]
        if item["num"]:
            body = (
                f'<span class="sidebar-num">Chapter {item["num"]}</span>'
                f'<span class="sidebar-title">{html.escape(label)}</span>'
            )
        else:
            body = f'<span class="sidebar-title">{html.escape(label)}</span>'
        parts.append(f'<a class="{cls}" href="{item["href"]}">{body}</a>')
    return "\n".join(parts)


def _toc_panel(outline: list[dict]) -> str:
    if not outline:
        return '<p class="toc-empty">—</p>'
    links = []
    for item in outline:
        cls = "toc-link" + (" toc-link-sub" if item["level"] == 3 else "")
        links.append(
            f'<a class="{cls}" href="#{item["id"]}">{html.escape(item["text"])}</a>'
        )
    return "\n".join(links)


def _footer() -> str:
    return (
        '<footer class="site-footer">'
        f"<p>&ldquo;{SITE_TITLE}: {SITE_SUBTITLE}&rdquo; by {SITE_AUTHOR}. "
        f'Content &amp; figures from <a href="{REPO_URL}">{REPO_LABEL}</a>, '
        f"released under the {LICENSE_NAME}.</p>"
        "<p>Static site generated from the book's Markdown sources &mdash; "
        "figures render as inline SVG, math is typeset in the browser. "
        f"The site code (builder, styles, scripts) is released under the {CODE_LICENSE_NAME}.</p>"
        "</footer>"
    )


def page_html(*, current: str, title: str, body: str, outline: list[dict],
              nav: list[dict], prev: dict | None, next_: dict | None) -> str:
    pager = []
    if prev:
        pager.append(
            f'<a class="pager-link pager-prev" href="{prev["href"]}">'
            f'<span class="pager-label">Previous</span>'
            f'<span class="pager-title">{html.escape(prev["label"])}</span></a>'
        )
    if next_:
        pager.append(
            f'<a class="pager-link pager-next" href="{next_["href"]}">'
            f'<span class="pager-label">Next</span>'
            f'<span class="pager-title">{html.escape(next_["label"])}</span></a>'
        )
    pager_html = f'<nav class="pager">{"".join(pager)}</nav>' if pager else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(title)} &middot; {SITE_TITLE}</title>
<meta name="description" content="{html.escape(SITE_TITLE + ': ' + SITE_SUBTITLE)}" />
<meta name="color-scheme" content="light dark" />
<meta name="theme-color" content="#c2564a" />
<link rel="icon" href="assets/logo.svg" type="image/svg+xml" />
<script>try{{var t=localStorage.getItem('aiad-theme');if(t==='dark'||t==='light'){{document.documentElement.setAttribute('data-theme',t);}}}}catch(e){{}}</script>
<link rel="stylesheet" href="assets/book.css" />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@{KATEX_VERSION}/dist/katex.min.css" />
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="topbar">
  <button class="icon-button nav-toggle" type="button" aria-label="Toggle navigation" aria-expanded="false">
    <span></span><span></span><span></span>
  </button>
  <a class="brand" href="index.html">
    <img class="brand-logo" src="assets/logo.svg" alt="" width="28" height="28" />
    <span class="brand-text">{SITE_TITLE}</span>
  </a>
  <div class="topbar-actions">
    <a class="topbar-link" href="{REPO_URL}" rel="noopener">Source</a>
    <button class="icon-button theme-toggle" type="button" aria-label="Toggle dark mode">
      <span class="theme-icon-light">&#9788;</span><span class="theme-icon-dark">&#9789;</span>
    </button>
  </div>
</header>
<div class="layout">
  <aside class="sidebar" aria-label="Book navigation">
    <p class="sidebar-heading">Contents</p>
    <nav class="sidebar-nav">
{_sidebar(current, nav)}
    </nav>
  </aside>
  <main id="main" class="content">
    <article class="book">
{body}
    </article>
{pager_html}
{_footer()}
  </main>
  <aside class="toc" aria-label="On this page">
    <p class="toc-heading">On this page</p>
    <nav class="toc-nav">
{_toc_panel(outline)}
    </nav>
  </aside>
</div>
<script defer src="https://cdn.jsdelivr.net/npm/katex@{KATEX_VERSION}/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@{KATEX_VERSION}/dist/contrib/auto-render.min.js"></script>
<script defer src="assets/book.js"></script>
</body>
</html>
"""


def nav_label(page: dict, index: int, pages: list[dict]) -> str:
    slug = page["slug"]
    if slug in SPECIAL_LABELS:
        return SPECIAL_LABELS[slug]
    return f"Chapter {slug.replace('chapter', '')} \u00b7 {page['title']}"


def index_html(pages: list[dict], nav: list[dict]) -> str:
    contents = []
    for page in pages:
        slug = page["slug"]
        label = nav_label(page, 0, pages)
        sections = "".join(
            f'<li><a href="{slug}.html#{item["id"]}">{html.escape(item["text"])}</a></li>'
            for item in page["outline"]
            if item["level"] == 2
        )
        contents.append(
            '<section class="toc-section">'
            f'<h3><a href="{slug}.html">{html.escape(label)}</a></h3>'
            f'<ul class="toc-section-list">{sections}</ul>'
            "</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{SITE_TITLE} &middot; {SITE_SUBTITLE}</title>
<meta name="description" content="{html.escape('An open-source book: ' + SITE_TITLE + '. ' + SITE_SUBTITLE)}" />
<meta name="color-scheme" content="light dark" />
<meta name="theme-color" content="#c2564a" />
<link rel="icon" href="assets/logo.svg" type="image/svg+xml" />
<script>try{{var t=localStorage.getItem('aiad-theme');if(t==='dark'||t==='light'){{document.documentElement.setAttribute('data-theme',t);}}}}catch(e){{}}</script>
<link rel="stylesheet" href="assets/book.css" />
</head>
<body class="home">
<a class="skip-link" href="#main">Skip to content</a>
<header class="topbar">
  <a class="brand" href="index.html">
    <img class="brand-logo" src="assets/logo.svg" alt="" width="28" height="28" />
    <span class="brand-text">{SITE_TITLE}</span>
  </a>
  <div class="topbar-actions">
    <a class="topbar-link" href="{REPO_URL}" rel="noopener">Source</a>
    <button class="icon-button theme-toggle" type="button" aria-label="Toggle dark mode">
      <span class="theme-icon-light">&#9788;</span><span class="theme-icon-dark">&#9789;</span>
    </button>
  </div>
</header>
<main id="main" class="home-main">
  <section class="hero">
    <p class="hero-eyebrow">Open-source book</p>
    <h1 class="hero-title">{SITE_TITLE}</h1>
    <p class="hero-subtitle">{SITE_SUBTITLE}</p>
    <p class="hero-author">by {SITE_AUTHOR}</p>
    <p class="hero-formula"><code>{FORMULA}</code></p>
    <div class="hero-actions">
      <a class="button button-primary" href="introduction.html">Start reading</a>
      <a class="button" href="{REPO_URL}" rel="noopener">View source</a>
    </div>
  </section>
  <section class="home-contents">
    <h2>Contents</h2>
    <div class="toc-grid">
{"".join(contents)}
    </div>
  </section>
{_footer()}
</main>
<script defer src="assets/book.js"></script>
</body>
</html>
"""


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def main() -> int:
    pages: list[dict] = []
    for filename, slug in BOOK:
        path = CONTENT / filename
        if not path.exists():
            print(f"  ! missing source: {path}")
            continue
        source = path.read_text(encoding="utf-8")
        body, outline = render_document(source)
        title = first_heading(source) or SPECIAL_LABELS.get(slug, slug)
        pages.append(
            {"slug": slug, "title": title, "body": body, "outline": outline}
        )
        print(f"  · {slug:20s} {len(body):>7,d} bytes  {len(outline):>3d} sections")

    nav = _nav_items(pages)

    for i, page in enumerate(pages):
        prev = pages[i - 1] if i > 0 else None
        next_ = pages[i + 1] if i + 1 < len(pages) else None
        prev_link = (
            {"href": f"{prev['slug']}.html", "label": nav_label(prev, i - 1, pages)}
            if prev
            else None
        )
        next_link = (
            {"href": f"{next_['slug']}.html", "label": nav_label(next_, i + 1, pages)}
            if next_
            else None
        )
        out = page_html(
            current=page["slug"],
            title=page["title"],
            body=page["body"],
            outline=page["outline"],
            nav=nav,
            prev=prev_link,
            next_=next_link,
        )
        (ROOT / f"{page['slug']}.html").write_text(out, encoding="utf-8")

    (ROOT / "index.html").write_text(index_html(pages, nav), encoding="utf-8")
    print(f"  · index.html  ({len(pages)} pages, {sum(len(p['outline']) for p in pages)} sections)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
