# AI Agents in Depth — Reading Site

A static, zero-build HTML website rendering the book **_AI Agents in Depth: Design Principles and Engineering Practice_** by **Bojie Li** (Agent = LLM + Context + Tools).

**Read online:** https://mokhc.github.io/ai-agent-in-depth/

![Static site](https://img.shields.io/badge/site-static-informational) ![No build step](https://img.shields.io/badge/build-none-success)

## Overview

The book's official Markdown sources and vector figures are converted into a set of plain `.html` files with a three-column reading layout (spine navigation, content, on-page table of contents), light/dark themes, footnotes, styled code blocks and callouts, and browser-typeset math. There is no client framework and no build toolchain — the output is plain HTML, CSS, JavaScript, and SVG that any static host can serve.

## Contents

- `index.html` — home page with the full table of contents
- `introduction.html`, `chapter1.html` … `chapter10.html`, `afterword.html`, `reference-answers.html` — the book
- `assets/` — `book.css`, `book.js`, `logo.svg`
- `content/` — the Markdown sources (13 files)
- `images/revised/` — 115 figures (114 SVG + 1 PNG)
- `build_site.py` — the site generator

## Local preview

The site is fully static and uses relative paths, so it opens directly from disk — just open `index.html`. To serve it over HTTP:

```
py -3.11 -m http.server
```

Then visit http://localhost:8000/.

Math is typeset in the browser with [KaTeX](https://katex.org/) loaded from a CDN, so an internet connection is needed for formulas to render.

## Rebuilding

The generator reads `content/*.md` and writes the HTML pages.

```
py -3.11 -m pip install markdown-it-py mdit-py-plugins
py -3.11 build_site.py
```

This regenerates `index.html` and all chapter pages in place.

## Deploying

The site is published with GitHub Pages from the `main` branch (repository root): **https://mokhc.github.io/ai-agent-in-depth/**. `index.html` lives at the repository root, so the branch serves the site as-is.

## Credits

- **Book text & figures** — Bojie Li, from [bojieli/ai-agent-book](https://github.com/bojieli/ai-agent-book) (`book-en` Markdown sources).
- **Site design & generator** — this repository.

## License

This project is licensed in two parts:

- **Book content** (`content/`, `images/`) — [Apache License 2.0](LICENSE), © Bojie Li.
- **Site code** (`build_site.py`, `assets/`, generated HTML) — [MIT License](LICENSE-MIT).

See [LICENSE](LICENSE) and [LICENSE-MIT](LICENSE-MIT) for the full texts.
