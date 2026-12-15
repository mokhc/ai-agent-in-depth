# AI Agents in Depth — Reading Site

A static HTML website rendering the book **_AI Agents in Depth: Design Principles and Engineering Practice_** by **Bojie Li** (Agent = LLM + Context + Tools).

**Read online:** https://mokhc.github.io/ai-agent-in-depth/

![Static site](https://img.shields.io/badge/site-static-informational) ![Math](https://img.shields.io/badge/math-native%20MathML-success)

## Overview

The book's official Markdown sources and vector figures are converted into a set of plain `.html` files with a three-column reading layout (spine navigation, content, on-page table of contents), light/dark themes, footnotes, styled code blocks and callouts, and math compiled to native MathML. There is no client framework and no client-side math library — the output is plain HTML, CSS, JavaScript, and SVG that any static host can serve, and formulas render even offline using the browser's own MathML engine.

## Contents

- `index.html` — home page with the full table of contents
- `introduction.html`, `chapter1.html` … `chapter10.html`, `afterword.html`, `reference-answers.html` — the book
- `assets/` — `book.css`, `book.js`, `logo.svg`
- `content/` — the Markdown sources (13 files)
- `images/revised/` — 115 figures (114 SVG + 1 PNG)
- `build_site.py` — the site generator
- `tools/` — the build-time TeX → MathML toolchain: `mathml.mjs` (wrapper) + `webc-math.mjs` (the vendored `@webc.site/math` compiler)

## Local preview

The site is fully static and uses relative paths, so it opens directly from disk — just open `index.html`. To serve it over HTTP:

```
py -3.11 -m http.server
```

Then visit http://localhost:8000/.

Math is compiled to native MathML at build time, so the pages ship no client-side math library and formulas render offline.

## Rebuilding

The generator reads `content/*.md` and writes the HTML pages. Formulas are compiled to MathML by `tools/mathml.mjs`, backed by the compiler vendored in `tools/webc-math.mjs`, so a rebuild needs only **Python** and **Node.js on `PATH`** — no `npm install` and no network access.

```
py -3.11 -m pip install markdown-it-py mdit-py-plugins
py -3.11 build_site.py
```

This regenerates `index.html` and all chapter pages in place. Any TeX the compiler cannot handle is kept as a visible fallback and reported at the end of the build.

## Deploying

The site is published with GitHub Pages from the `main` branch (repository root): **https://mokhc.github.io/ai-agent-in-depth/**. `index.html` lives at the repository root, so the branch serves the site as-is.

## Credits

- **Book text & figures** — Bojie Li, from [bojieli/ai-agent-book](https://github.com/bojieli/ai-agent-book) (`book-en` Markdown sources).
- **Math rendering** — [@webc.site/math](https://github.com/webc-site/math) (`webc-site/math`), a zero-dependency TeX → MathML Core compiler, [MulanPSL-2.0](https://license.coscl.org.cn/MulanPSL2) licensed.
- **Site design & generator** — this repository.

## License

This project is licensed in three parts:

- **Book content** (`content/`, `images/`) — [Apache License 2.0](LICENSE), © Bojie Li.
- **Site code** (`build_site.py`, `assets/`, `tools/mathml.mjs`, generated HTML) — [MIT License](LICENSE-MIT).
- **Vendored math compiler** (`tools/webc-math.mjs`) — [MulanPSL-2.0](https://license.coscl.org.cn/MulanPSL2), © the `@webc.site/math` authors.

See [LICENSE](LICENSE) and [LICENSE-MIT](LICENSE-MIT) for the full texts.
