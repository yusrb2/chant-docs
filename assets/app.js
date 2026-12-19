(function () {
  "use strict";

  // 1. Light / Dark theme toggle
  var THEME_KEY = "chant-docs-theme";
  var root = document.documentElement;
  var themeBtn = document.getElementById("theme-toggle");

  function applyTheme(theme) {
    if (theme === "dark") {
      root.setAttribute("data-theme", "dark");
      if (themeBtn) themeBtn.textContent = "Light";
    } else {
      root.removeAttribute("data-theme");
      if (themeBtn) themeBtn.textContent = "Dark";
    }
  }

  var savedTheme = null;
  try { savedTheme = localStorage.getItem(THEME_KEY); } catch (_) {}
  if (savedTheme === "dark" || savedTheme === "light") {
    applyTheme(savedTheme);
  } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    applyTheme("dark");
  } else {
    applyTheme("light");
  }

  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (_) {}
    });
  }

  // 2. Mobile sidebar toggle
  var toggleBtn = document.getElementById("menu-toggle");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      var open = document.body.classList.toggle("sidebar-open");
      toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // 3. Sidebar quick filter + keyboard shortcuts ('/' to focus, 'Esc' to clear/close)
  var filterInput = document.getElementById("nav-filter");
  if (filterInput) {
    filterInput.addEventListener("input", function () {
      var q = filterInput.value.trim().toLowerCase();
      var groups = document.querySelectorAll(".nav-group");
      for (var i = 0; i < groups.length; i++) {
        var items = groups[i].querySelectorAll(".nav-list li");
        var visibleCount = 0;
        for (var j = 0; j < items.length; j++) {
          var text = items[j].textContent.toLowerCase();
          var match = q === "" || text.indexOf(q) !== -1;
          items[j].style.display = match ? "" : "none";
          if (match) visibleCount++;
        }
        groups[i].style.display = visibleCount > 0 ? "" : "none";
      }
    });
  }

  document.addEventListener("keydown", function (e) {
    var tag = e.target && e.target.tagName ? e.target.tagName.toLowerCase() : "";
    if (e.key === "/" && tag !== "input" && tag !== "textarea" && filterInput) {
      e.preventDefault();
      filterInput.focus();
      return;
    }
    if (e.key === "Escape") {
      if (document.body.classList.contains("sidebar-open")) {
        document.body.classList.remove("sidebar-open");
        if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "false");
      }
      if (filterInput && document.activeElement === filterInput) {
        filterInput.value = "";
        filterInput.dispatchEvent(new Event("input"));
        filterInput.blur();
      }
    }
  });

  // 4. Subtle Copy / Salin button on code blocks
  var isId = document.documentElement.lang === "id";
  var copyLabel = isId ? "salin" : "copy";
  var copiedLabel = isId ? "tersalin" : "copied";
  var blocks = document.querySelectorAll(".code-block");
  for (var b = 0; b < blocks.length; b++) {
    (function (block) {
      var codeEl = block.querySelector("pre code");
      if (!codeEl) return;
      if (!block.querySelector(".copy-btn")) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "copy-btn";
        btn.textContent = copyLabel;
        btn.addEventListener("click", function () {
          var text = codeEl.textContent || "";
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(text).then(function () {
              btn.textContent = copiedLabel;
              setTimeout(function () { btn.textContent = copyLabel; }, 1500);
            });
          } else {
            var ta = document.createElement("textarea");
            ta.value = text;
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand("copy"); } catch (_) {}
            document.body.removeChild(ta);
            btn.textContent = copiedLabel;
            setTimeout(function () { btn.textContent = copyLabel; }, 1500);
          }
        });
        block.appendChild(btn);
      }
    })(blocks[b]);
  }

  // 5. Wrap tables for horizontal scroll on narrow screens
  var tables = document.querySelectorAll(".doc-content table");
  for (var t = 0; t < tables.length; t++) {
    var tbl = tables[t];
    if (tbl.parentElement && !tbl.parentElement.classList.contains("table-wrap")) {
      var wrap = document.createElement("div");
      wrap.className = "table-wrap";
      tbl.parentNode.insertBefore(wrap, tbl);
      wrap.appendChild(tbl);
    }
  }

  // 6. Compact inline "Contents: ..." bar at top of long pages (>= 3 h2 headings)
  var content = document.querySelector(".doc-content");
  if (content) {
    var h2s = content.querySelectorAll("h2");
    if (h2s.length >= 3 && !content.querySelector(".inline-toc")) {
      var bar = document.createElement("nav");
      bar.className = "inline-toc";
      bar.setAttribute("aria-label", isId ? "Daftar isi" : "Contents");
      var strong = document.createElement("strong");
      strong.textContent = isId ? "Daftar isi:" : "Contents:";
      bar.appendChild(strong);
      for (var i2 = 0; i2 < h2s.length; i2++) {
        var hel = h2s[i2];
        if (!hel.id) {
          hel.id = "sec-" + i2 + "-" + hel.textContent.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
        }
        var a = document.createElement("a");
        a.href = "#" + hel.id;
        a.textContent = hel.textContent;
        bar.appendChild(a);
      }
      var firstH2 = h2s[0];
      firstH2.parentNode.insertBefore(bar, firstH2);
    }
  }
})();
