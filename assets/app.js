(function () {
  "use strict";

  var root = document.documentElement;
  var isId = root.lang === "id";

  // 1. Light / Dark theme toggle
  var THEME_KEY = "chant-docs-theme";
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

  // 2. Mobile sidebar toggle & collapsible nav groups
  var toggleBtn = document.getElementById("menu-toggle");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      var open = document.body.classList.toggle("sidebar-open");
      toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  var groupTitles = document.querySelectorAll(".nav-group-title");
  for (var g = 0; g < groupTitles.length; g++) {
    groupTitles[g].addEventListener("click", function () {
      if (this.parentElement) {
        this.parentElement.classList.toggle("collapsed");
      }
    });
  }

  // 3. Instant full-text search via search-index.json ('/' or Ctrl+K)
  var filterInput = document.getElementById("nav-filter");
  var searchBox = filterInput ? filterInput.parentElement : null;
  var resultsEl = null;
  var searchIndex = null;
  var activeIdx = -1;

  function getRootPrefix() {
    var path = window.location.pathname;
    if (path.indexOf("/en/") !== -1 || path.indexOf("/id/") !== -1) {
      var parts = path.split("/");
      var langIdx = Math.max(parts.indexOf("en"), parts.indexOf("id"));
      var depth = parts.length - langIdx - 1;
      if (depth >= 2) return "../../";
      return "../";
    }
    return "./";
  }

  if (searchBox) {
    resultsEl = document.createElement("div");
    resultsEl.className = "search-results";
    resultsEl.setAttribute("role", "listbox");
    searchBox.appendChild(resultsEl);
  }

  function loadIndex(cb) {
    if (searchIndex) { cb(searchIndex); return; }
    var prefix = getRootPrefix();
    fetch(prefix + "search-index.json")
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (data) { searchIndex = data || []; cb(searchIndex); })
      .catch(function () { searchIndex = []; cb([]); });
  }

  function renderSearch(q) {
    if (!resultsEl) return;
    if (!q) {
      resultsEl.classList.remove("open");
      resultsEl.innerHTML = "";
      activeIdx = -1;
      return;
    }
    loadIndex(function (items) {
      var prefix = getRootPrefix();
      var langPrefix = isId ? "id/" : "en/";
      var matches = [];
      for (var i = 0; i < items.length; i++) {
        var it = items[i];
        if (it.url.indexOf(langPrefix) !== 0) continue;
        var hay = (it.title + " " + it.headings + " " + it.snippet).toLowerCase();
        if (hay.indexOf(q) !== -1) matches.push(it);
        if (matches.length >= 10) break;
      }
      if (matches.length === 0) {
        resultsEl.innerHTML = "<div class=\"search-item\"><div class=\"search-item-snippet\">" +
          (isId ? "Tidak ada hasil." : "No matching pages.") + "</div></div>";
      } else {
        var html = "";
        for (var j = 0; j < matches.length; j++) {
          var m = matches[j];
          html += "<a class=\"search-item\" href=\"" + prefix + m.url + "\">" +
            "<div class=\"search-item-title\">" + m.title + "</div>" +
            "<div class=\"search-item-snippet\">" + m.snippet + "</div></a>";
        }
        resultsEl.innerHTML = html;
      }
      activeIdx = -1;
      resultsEl.classList.add("open");
    });
  }

  if (filterInput) {
    filterInput.addEventListener("input", function () {
      var q = filterInput.value.trim().toLowerCase();
      renderSearch(q);
    });
    filterInput.addEventListener("keydown", function (e) {
      if (!resultsEl || !resultsEl.classList.contains("open")) return;
      var items = resultsEl.querySelectorAll("a.search-item");
      if (items.length === 0) return;
      if (e.key === "ArrowDown") {
        e.preventDefault();
        activeIdx = (activeIdx + 1) % items.length;
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        activeIdx = (activeIdx - 1 + items.length) % items.length;
      } else if (e.key === "Enter" && activeIdx >= 0) {
        e.preventDefault();
        items[activeIdx].click();
        return;
      } else {
        return;
      }
      for (var i = 0; i < items.length; i++) {
        items[i].classList.toggle("active", i === activeIdx);
      }
    });
  }

  document.addEventListener("keydown", function (e) {
    var tag = e.target && e.target.tagName ? e.target.tagName.toLowerCase() : "";
    if (((e.key === "/" && tag !== "input" && tag !== "textarea") || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) && filterInput) {
      e.preventDefault();
      filterInput.focus();
      return;
    }
    if (e.key === "Escape") {
      if (resultsEl) resultsEl.classList.remove("open");
      if (document.body.classList.contains("sidebar-open")) {
        document.body.classList.remove("sidebar-open");
        if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "false");
      }
      if (filterInput && document.activeElement === filterInput) {
        filterInput.blur();
      }
      return;
    }
    if ((e.key === "[" || e.key === "]") && tag !== "input" && tag !== "textarea") {
      var navLinks = document.querySelectorAll(".page-nav a");
      if (e.key === "[" && navLinks.length >= 1) {
        navLinks[0].click();
      } else if (e.key === "]" && navLinks.length >= 2) {
        navLinks[navLinks.length - 1].click();
      } else if (e.key === "]" && navLinks.length === 1 && navLinks[0].textContent.indexOf("Next") !== -1) {
        navLinks[0].click();
      }
    }
  });

  document.addEventListener("click", function (e) {
    if (resultsEl && searchBox && !searchBox.contains(e.target)) {
      resultsEl.classList.remove("open");
    }
  });

  // 4. Lightweight Chant (.chs) Syntax Highlighter
  function escHtml(s) {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function highlightChant(raw) {
    var tokens = [];
    function stash(html) {
      var id = "\u0000TOK" + tokens.length + "\u0000";
      tokens.push(html);
      return id;
    }

    // 1. Stash triple-quoted raw strings, double-quoted strings, and comments first
    var src = raw.replace(/"""[\s\S]*?"""|"(?:[^"\\]|\\.)*"|#.*/g, function (m) {
      if (m.charAt(0) === "#") {
        return stash("<span class=\"tok-com\">" + escHtml(m) + "</span>");
      }
      return stash("<span class=\"tok-str\">" + escHtml(m) + "</span>");
    });

    // 2. Escape remaining code text
    src = escHtml(src);

    // 3. Highlight keywords, types, and numeric literals
    var kwRe = /\b(task|enum|contract|match|if|else|each|in|repeat|while|forever|times|return|defer|errdefer|const|static_assert|import|test|bench|call|show|stop|exit|sleep|assert|assert_eq|mut|skip|break|and|or|not|is|empty|starts|ends|with|contains|matches|does|exist|exists|split|by|join|get|set|add|remove|from|to|into|env|arg|run|exec|capture|read|write|ask|extract|replace|count|of|let|stdin|file|default)\b/g;
    var tyRe = /\b(NUMBER|TEXT|FLAG|SLICE|LIST|MAP|UNIT|Result|Option|Ok|Err|Some|None)\b/g;
    var numRe = /\b(\d+(?:\.\d+)?)\b/g;

    src = src.replace(kwRe, "<span class=\"tok-kw\">$1</span>");
    src = src.replace(tyRe, "<span class=\"tok-ty\">$1</span>");
    src = src.replace(numRe, "<span class=\"tok-num\">$1</span>");

    // 4. Restore stashed string/comment spans
    src = src.replace(/\u0000TOK(\d+)\u0000/g, function (_, idx) {
      return tokens[Number(idx)] || "";
    });
    return src;
  }

  var codeEls = document.querySelectorAll(".code-block pre code");
  for (var c = 0; c < codeEls.length; c++) {
    var cls = codeEls[c].className || "";
    if (cls.indexOf("language-chant") !== -1 || cls.indexOf("language-chs") !== -1) {
      var txt = codeEls[c].textContent || "";
      codeEls[c].innerHTML = highlightChant(txt);
    }
  }

  // 5. Copy / Copied button on code blocks
  var copyLabel = isId ? "Salin" : "Copy";
  var copiedLabel = isId ? "Tersalin" : "Copied";
  var blocks = document.querySelectorAll(".code-block");
  for (var b = 0; b < blocks.length; b++) {
    (function (blk) {
      if (blk.querySelector(".copy-btn")) return;
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "copy-btn";
      btn.textContent = copyLabel;
      btn.addEventListener("click", function () {
        var code = blk.querySelector("code");
        var text = code ? code.textContent : "";
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).catch(function () {});
        }
        btn.textContent = copiedLabel;
        setTimeout(function () { btn.textContent = copyLabel; }, 1500);
      });
      blk.appendChild(btn);
    })(blocks[b]);
  }

  // 6. Heading Anchors (#) + Right "On This Page" TOC & Scroll-Spy
  var mainEl = document.querySelector(".content");
  var tocList = document.getElementById("toc-list");
  if (mainEl) {
    var headings = mainEl.querySelectorAll("h2, h3");
    var tocLinks = [];
    for (var h = 0; h < headings.length; h++) {
      var hd = headings[h];
      if (!hd.id) {
        hd.id = hd.textContent.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      }
      if (!hd.querySelector(".heading-anchor")) {
        var anc = document.createElement("a");
        anc.className = "heading-anchor";
        anc.href = "#" + hd.id;
        anc.textContent = "#";
        anc.setAttribute("aria-label", "Link to section");
        hd.appendChild(anc);
      }
      if (tocList) {
        var li = document.createElement("li");
        li.className = hd.tagName.toLowerCase() === "h3" ? "toc-h3" : "toc-h2";
        var a = document.createElement("a");
        a.href = "#" + hd.id;
        a.textContent = hd.textContent.replace(/#$/, "").trim();
        li.appendChild(a);
        tocList.appendChild(li);
        tocLinks.push({ el: hd, link: a });
      }
    }
    if (tocLinks.length > 0) {
      window.addEventListener("scroll", function () {
        var pos = window.scrollY + 90;
        var current = tocLinks[0];
        for (var i = 0; i < tocLinks.length; i++) {
          if (tocLinks[i].el.offsetTop <= pos) current = tocLinks[i];
        }
        for (var j = 0; j < tocLinks.length; j++) {
          tocLinks[j].link.classList.toggle("active", tocLinks[j] === current);
        }
      }, { passive: true });
    }
  }
})();
