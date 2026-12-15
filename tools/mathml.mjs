// Compile TeX snippets to native MathML Core using the vendored @webc.site/math.
//
// Reads  { "items": [ { "tex": "...", "block": true|false }, ... ] }  on stdin
// Writes { "html":  [ "…" ], "failed": [ "…unsupported TeX…" ] }      to stdout
//
// Invoked by build_site.py so the generated site ships pre-compiled MathML and
// needs no client-side math library at runtime. Formulas the compiler cannot
// handle are reported in "failed" and fall back to their TeX source, so a
// single stubborn formula never breaks the build.
//
// The compiler is vendored as ./webc-math.mjs, so a rebuild needs only Node.js
// on PATH — no `npm install` and no network access.
import mathml from "./webc-math.mjs";

function fallback(tex) {
  const escaped = tex.replace(/[&<>"]/g, (c) => "&#" + c.charCodeAt(0) + ";");
  return `<code class="tex-fallback">${escaped}</code>`;
}

// A few macros the compiler does not implement, rewritten to equivalents it
// does. \Vert and \| are the norm bars; the trailing {} keeps the control word
// from swallowing a following letter; \binom expands to a 2-row array.
function normalize(tex) {
  return tex
    .replace(/\\Vert\b/g, "\\parallel{}")
    .replace(/\\\|/g, "\\parallel{}")
    .replace(/\\%/g, "%")
    .replace(
      /\\binom\{([^{}]*)\}\{([^{}]*)\}/g,
      (_, top, bottom) => `\\left(\\begin{array}{c}${top}\\\\${bottom}\\end{array}\\right)`
    );
}

let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => {
  input += chunk;
});
process.stdin.on("end", () => {
  let items = [];
  try {
    items = JSON.parse(input || "{}").items || [];
  } catch (error) {
    process.stderr.write("invalid JSON input: " + error.message + "\n");
    process.exit(1);
  }
  const failed = [];
  const html = items.map((item) => {
    const tex = String(item.tex);
    try {
      return mathml(normalize(tex), Boolean(item.block));
    } catch (error) {
      failed.push(tex);
      return fallback(tex);
    }
  });
  process.stdout.write(JSON.stringify({ html, failed }));
});
