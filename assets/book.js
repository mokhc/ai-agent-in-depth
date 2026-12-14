/* AI Agents in Depth — reading-site behaviour.
 * Dependency-free: mobile nav, dark-mode toggle, on-page TOC scroll-spy,
 * KaTeX typesetting and per-block copy buttons.
 */
(function () {
  "use strict";

  var doc = document;
  var root = doc.documentElement;
  var THEME_KEY = "aiad-theme";

  /* ---------------------------------------------------------- theme ----- */
  function applyTheme(theme) {
    if (theme === "dark" || theme === "light") {
      root.setAttribute("data-theme", theme);
    } else {
      root.removeAttribute("data-theme");
    }
  }

  function currentTheme() {
    var stored = null;
    try {
      stored = localStorage.getItem(THEME_KEY);
    } catch (e) {
      stored = null;
    }
    if (stored === "dark" || stored === "light") return stored;
    return window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  function wireThemeToggle() {
    var buttons = doc.querySelectorAll(".theme-toggle");
    if (!buttons.length) return;
    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener("click", function () {
        var next = currentTheme() === "dark" ? "light" : "dark";
        applyTheme(next);
        try {
          localStorage.setItem(THEME_KEY, next);
        } catch (e) {
          /* storage unavailable — theme still applies for this view */
        }
      });
    });
  }

  /* ------------------------------------------------------ mobile nav ---- */
  function wireNavToggle() {
    var toggle = doc.querySelector(".nav-toggle");
    var sidebar = doc.querySelector(".sidebar");
    if (!toggle || !sidebar) return;

    function setOpen(open) {
      doc.body.classList.toggle("nav-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }

    toggle.addEventListener("click", function () {
      setOpen(!doc.body.classList.contains("nav-open"));
    });

    // Tapping the dimmed backdrop (the body::after overlay) closes the panel.
    doc.addEventListener("click", function (event) {
      if (!doc.body.classList.contains("nav-open")) return;
      if (sidebar.contains(event.target) || toggle.contains(event.target)) return;
      setOpen(false);
    });

    sidebar.addEventListener("click", function (event) {
      if (event.target.closest("a")) setOpen(false);
    });

    doc.addEventListener("keydown", function (event) {
      if (event.key === "Escape") setOpen(false);
    });
  }

  /* ------------------------------------------------------ toc spy ------- */
  function wireScrollSpy() {
    var links = Array.prototype.slice.call(doc.querySelectorAll(".toc-link"));
    if (!links.length) return;

    var entries = links
      .map(function (link) {
        var id = decodeURIComponent(link.getAttribute("href").slice(1));
        var heading = doc.getElementById(id);
        return heading ? { link: link, heading: heading } : null;
      })
      .filter(Boolean);
    if (!entries.length) return;

    var active = null;
    var ticking = false;

    function update() {
      ticking = false;
      var offset = 96;
      var found = entries[0];
      for (var i = 0; i < entries.length; i++) {
        if (entries[i].heading.getBoundingClientRect().top - offset <= 0) {
          found = entries[i];
        } else {
          break;
        }
      }
      if (found === active) return;
      if (active) active.link.classList.remove("is-active");
      active = found;
      active.link.classList.add("is-active");
    }

    function onScroll() {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(update);
    }

    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    update();
  }

  /* ------------------------------------------------------ copy code ----- */
  function wireCopyButtons() {
    var blocks = doc.querySelectorAll(".book pre > code");
    if (!blocks.length || !navigator.clipboard) return;

    Array.prototype.forEach.call(blocks, function (code) {
      var pre = code.parentNode;
      if (pre.querySelector(".code-copy")) return;

      var button = doc.createElement("button");
      button.type = "button";
      button.className = "code-copy";
      button.textContent = "Copy";
      button.addEventListener("click", function () {
        navigator.clipboard.writeText(code.textContent).then(
          function () {
            button.textContent = "Copied";
            window.setTimeout(function () {
              button.textContent = "Copy";
            }, 1400);
          },
          function () {
            button.textContent = "Failed";
          }
        );
      });
      pre.appendChild(button);
    });
  }

  /* ---------------------------------------------------------- math ------ */
  function renderMath() {
    if (typeof window.renderMathInElement !== "function") return;
    window.renderMathInElement(doc.body, {
      delimiters: [
        { left: "\\[", right: "\\]", display: true },
        { left: "\\(", right: "\\)", display: false },
      ],
      throwOnError: false,
    });
  }

  function ready(fn) {
    if (doc.readyState === "loading") {
      doc.addEventListener("DOMContentLoaded", fn);
    } else {
      fn();
    }
  }

  wireThemeToggle();

  ready(function () {
    wireNavToggle();
    wireScrollSpy();
    wireCopyButtons();
  });

  // KaTeX loads with `defer` after this file; wait for the window load event.
  if (doc.readyState === "complete") {
    renderMath();
  } else {
    window.addEventListener("load", renderMath);
  }
})();
