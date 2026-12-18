(function () {
  "use strict";

  // 1. Mobile sidebar toggle
  var toggleBtn = document.getElementById("menu-toggle");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      var open = document.body.classList.toggle("sidebar-open");
      toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && document.body.classList.contains("sidebar-open")) {
      document.body.classList.remove("sidebar-open");
      if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "false");
    }
  });

  // 2. Sidebar quick filter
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

    filterInput.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        filterInput.value = "";
        filterInput.dispatchEvent(new Event("input"));
      }
    });
  }

  // 3. Copy buttons on code blocks
  var blocks = document.querySelectorAll(".code-block");
  for (var b = 0; b < blocks.length; b++) {
    (function (block) {
      var codeEl = block.querySelector("pre code");
      if (!codeEl) return;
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
      block.appendChild(btn);
    })(blocks[b]);
  }

  // 4. Auto-generate "On this page" TOC & scroll highlight
  var tocNav = document.getElementById("toc-nav");
  var content = document.querySelector(".doc-content");
  if (tocNav && content) {
    var headings = content.querySelectorAll("h2, h3");
    if (headings.length === 0) {
      var panel = document.querySelector(".toc-panel");
      if (panel) panel.style.display = "none";
    } else {
      var ul = document.createElement("ul");
      ul.className = "toc-list";
      var links = [];
      for (var h = 0; h < headings.length; h++) {
        var el = headings[h];
        if (!el.id) {
          el.id = "sec-" + h + "-" + el.textContent.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
        }
        var li = document.createElement("li");
        if (el.tagName.toLowerCase() === "h3") {
          li.className = "toc-h3";
        }
        var a = document.createElement("a");
        a.href = "#" + el.id;
        a.textContent = el.textContent;
        li.appendChild(a);
        ul.appendChild(li);
        links.push({ id: el.id, a: a, el: el });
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
