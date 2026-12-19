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

  // 2. Reading progress bar
  var progressEl = document.getElementById("reading-progress");
  if (progressEl) {
    var updateProgress = function () {
      var doc = document.documentElement;
      var scrollTop = window.scrollY || doc.scrollTop || 0;
      var maxScroll = (doc.scrollHeight || 0) - window.innerHeight;
      var pct = maxScroll > 0 ? Math.min(100, Math.max(0, (scrollTop / maxScroll) * 100)) : 0;
      progressEl.style.width = pct.toFixed(1) + "%";
    };
    window.addEventListener("scroll", updateProgress, { passive: true });
    updateProgress();
  }

  // 3. Mobile sidebar toggle
  var toggleBtn = document.getElementById("menu-toggle");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      var open = document.body.classList.toggle("sidebar-open");
      toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // 4. Sidebar quick filter + keyboard shortcuts ('/' to focus, 'Esc' to clear/close)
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

  // 5. Code block header bar + Copy buttons
  var blocks = document.querySelectorAll(".code-block");
  for (var b = 0; b < blocks.length; b++) {
    (function (block) {
      var codeEl = block.querySelector("pre code");
      if (!codeEl) return;

      var headerEl = block.querySelector(".code-header");
      var langEl = block.querySelector(".code-lang");
      if (!headerEl) {
        headerEl = document.createElement("div");
        headerEl.className = "code-header";
        if (langEl && langEl.parentNode === block) {
          headerEl.appendChild(langEl);
        } else {
          var fallbackLang = document.createElement("span");
          fallbackLang.className = "code-lang";
          fallbackLang.textContent = "code";
          headerEl.appendChild(fallbackLang);
        }
        block.insertBefore(headerEl, block.firstChild);
      }

      if (!headerEl.querySelector(".copy-btn")) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "copy-btn";
        btn.textContent = "Copy";
        btn.addEventListener("click", function () {
          var text = codeEl.textContent || "";
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(text).then(function () {
              btn.textContent = "Copied";
              setTimeout(function () { btn.textContent = "Copy"; }, 1500);
            });
          } else {
            var ta = document.createElement("textarea");
            ta.value = text;
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand("copy"); } catch (_) {}
            document.body.removeChild(ta);
            btn.textContent = "Copied";
            setTimeout(function () { btn.textContent = "Copy"; }, 1500);
          }
        });
        headerEl.appendChild(btn);
      }
    })(blocks[b]);
  }

  // 6. Wrap tables for responsive horizontal scrolling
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

  // 7. Auto-generate "On this page" TOC & scroll highlight
  var tocNav = document.getElementById("toc-nav");
  var content = document.querySelector(".doc-content");
  if (tocNav && content) {
    var headings = content.querySelectorAll("h2, h3");
    var tocTargets = [];
    for (var h = 0; h < headings.length; h++) {
      tocTargets.push(headings[h]);
    }
    if (tocTargets.length === 0) {
      var panel = document.querySelector(".toc-panel");
      if (panel) panel.style.display = "none";
    } else {
      var ul = document.createElement("ul");
      ul.className = "toc-list";
      var links = [];
      for (var i2 = 0; i2 < tocTargets.length; i2++) {
        var hel = tocTargets[i2];
        if (!hel.id) {
          hel.id = "sec-" + i2 + "-" + hel.textContent.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
        }
        var li = document.createElement("li");
        if (hel.tagName.toLowerCase() === "h3") {
          li.className = "toc-h3";
        }
        var a = document.createElement("a");
        a.href = "#" + hel.id;
        a.textContent = hel.textContent;
        li.appendChild(a);
        ul.appendChild(li);
        links.push({ id: hel.id, a: a, el: hel });
      }
      tocNav.appendChild(ul);

      if ("IntersectionObserver" in window) {
        var observer = new IntersectionObserver(function (entries) {
          for (var e = 0; e < entries.length; e++) {
            if (entries[e].isIntersecting) {
              var id = entries[e].target.id;
              for (var k = 0; k < links.length; k++) {
                if (links[k].id === id) {
                  links[k].a.classList.add("active");
                } else {
                  links[k].a.classList.remove("active");
                }
              }
              break;
            }
          }
        }, { rootMargin: "-60px 0px -70% 0px", threshold: 0 });

        for (var m = 0; m < links.length; m++) {
          observer.observe(links[m].el);
        }
      }
    }
  }
})();
