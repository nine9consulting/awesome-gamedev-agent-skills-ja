/* Japanese adaptation of the awesome-gamedev-agent-skills site script.
   See LICENSE and NOTICE. Progressive enhancement only:
   every page is complete static HTML without it. */
(function () {
  "use strict";
  var d = document;
  var root = d.documentElement;
  var ROOT = root.getAttribute("data-root") || "";
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  var narrow = window.matchMedia("(max-width: 620px)");

  function $(sel, ctx) { return (ctx || d).querySelector(sel); }
  function $$(sel, ctx) { return Array.prototype.slice.call((ctx || d).querySelectorAll(sel)); }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function debounce(fn, ms) {
    var t;
    return function () { clearTimeout(t); t = setTimeout(fn, ms); };
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function announce(msg) {
    var live = $("[data-announce]");
    if (!live) return;
    live.textContent = "";
    setTimeout(function () { live.textContent = msg; }, 30);
  }

  /* ---------- copy buttons ---------- */
  function flash(btn, text, ok) {
    var label = btn.querySelector("span:not(.nw)");
    if (btn._label === undefined) btn._label = label ? label.textContent : "";
    btn.setAttribute("data-state", ok ? "done" : "fail");
    if (label && !btn.classList.contains("bundle")) label.textContent = text;
    clearTimeout(btn._t);
    btn._t = setTimeout(function () {
      btn.removeAttribute("data-state");
      if (label && !btn.classList.contains("bundle")) label.textContent = btn._label;
    }, 1600);
  }
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (resolve, reject) {
      var ta = d.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      d.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = d.execCommand("copy"); } catch (e) { ok = false; }
      d.body.removeChild(ta);
      if (ok) resolve(); else reject(new Error("copy failed"));
    });
  }
  d.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-copy],[data-copy-code]");
    if (!btn) return;
    var text = btn.getAttribute("data-copy");
    var source = null;
    if (btn.hasAttribute("data-copy-code")) {
      source = btn.closest("figure").querySelector("pre code");
      text = source ? source.textContent : "";
    } else {
      source = btn.parentNode.querySelector(".install-cmd");
    }
    copyText(text).then(
      function () {
        flash(btn, "コピー済み", true);
        announce("クリップボードにコピーしました");
        d.dispatchEvent(new CustomEvent("gq:copied", { detail: { el: btn } }));
      },
      function () {
        if (source) window.getSelection().selectAllChildren(source);
        flash(btn, "選択済み", false);
        announce("コピーする内容を選択しました。端末のコピー操作を使ってください。");
      }
    );
  });

  /* ---------- spotlight on cards (fine pointers only) ---------- */
  if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    var pending = null;
    d.addEventListener("pointermove", function (e) {
      var card = e.target.closest && e.target.closest(".card");
      if (!card) return;
      if (pending) return;
      pending = requestAnimationFrame(function () {
        pending = null;
        var r = card.getBoundingClientRect();
        card.style.setProperty("--mx", (e.clientX - r.left) + "px");
        card.style.setProperty("--my", (e.clientY - r.top) + "px");
      });
    }, { passive: true });
  }

  /* ---------- search palette ---------- */
  var index = null;
  var indexPromise = null;
  function loadIndex() {
    if (index) return Promise.resolve(index);
    if (!indexPromise) {
      indexPromise = fetch(ROOT + "search.json").then(function (r) {
        if (!r.ok) throw new Error("Search index: " + r.status);
        return r.json();
      }).then(function (data) {
        index = data;
        return data;
      }).catch(function (error) {
        indexPromise = null;
        throw error;
      });
    }
    return indexPromise;
  }
  function normalize(text) {
    return text.normalize("NFKC").toLowerCase();
  }
  function scoreItem(item, terms) {
    var name = normalize(item.n);
    var head = normalize(item.h || "");
    var cat = normalize(item.c || "");
    var body = normalize((item.d || "") + " " + (item.s || ""));
    var detail;
    var total = 0;
    for (var i = 0; i < terms.length; i++) {
      var t = terms[i];
      var s = 0;
      if (name === t || head === t) s = 12;
      else if (name.indexOf(t) === 0 || head.indexOf(t) === 0) s = 9;
      else if (name.indexOf(t) > -1 || head.indexOf(t) > -1) s = 7;
      else if (cat.indexOf(t) > -1) s = 4;
      else if (body.indexOf(t) > -1) s = 2;
      else {
        if (detail === undefined) detail = normalize(item.t || "");
        if (detail.indexOf(t) > -1) s = 1;
      }
      if (!s) return 0;
      total += s;
    }
    return total;
  }
  function initPalette() {
    var dlg = $("[data-palette]");
    if (!dlg || typeof dlg.showModal !== "function") return;
    var input = $("[data-palette-input]", dlg);
    var list = $("[data-palette-results]", dlg);
    var status = $("[data-palette-status]", dlg);
    var active = 0;
    var results = [];

    function setStatus(msg) {
      status.hidden = !msg;
      status.textContent = msg || "";
    }
    function select(i) {
      var items = $$("li[role=option]", list);
      if (!items.length) return;
      if (items[active]) items[active].setAttribute("aria-selected", "false");
      active = (i + items.length) % items.length;
      items[active].setAttribute("aria-selected", "true");
      items[active].scrollIntoView({ block: "nearest" });
      input.setAttribute("aria-activedescendant", "pr-" + active);
    }
    function render() {
      var q = normalize(input.value).trim();
      if (!index) { list.innerHTML = ""; input.removeAttribute("aria-activedescendant"); setStatus("読み込み中…"); return; }
      if (!q) {
        results = index.pages.slice(0, 10);
      } else {
        var terms = q.split(/\s+/).filter(Boolean);
        var scored = [];
        index.skills.concat(index.pages).forEach(function (item) {
          var s = scoreItem(item, terms);
          if (s) scored.push([s, item]);
        });
        scored.sort(function (a, b) { return b[0] - a[0] || a[1].h.localeCompare(b[1].h); });
        results = scored.slice(0, 12).map(function (x) { return x[1]; });
      }
      active = 0;
      if (!results.length) {
        list.innerHTML = "";
        input.removeAttribute("aria-activedescendant");
        setStatus("「" + input.value + "」に一致する項目がありません。");
        return;
      }
      setStatus("");
      list.innerHTML = results.map(function (item, i) {
        return '<li role="option" id="pr-' + i + '" aria-selected="' + (i === 0) + '" style="--k:var(--k-' + item.k + ')">' +
          '<a href="' + ROOT + item.u + '" tabindex="-1"><span class="pr-name">' + escapeHtml(item.h) + '</span>' +
          '<span class="pr-cat"><i></i>' + escapeHtml(item.c) + '</span>' +
          '<span class="pr-sum">' + escapeHtml(item.s || "") + '</span></a></li>';
      }).join("");
      input.setAttribute("aria-activedescendant", "pr-0");
    }
    function open() {
      if (dlg.open) return;
      dlg.showModal();
      input.value = "";
      render();
      loadIndex().then(render, function () {
        setStatus("検索を読み込めませんでした。トップの Skills 一覧から参照できます。");
      });
      input.focus();
    }
    input.addEventListener("input", render);
    input.addEventListener("keydown", function (e) {
      if (e.isComposing) return;
      // A search input swallows the first Esc to clear itself; close in one press.
      if (e.key === "Escape") { e.preventDefault(); dlg.close(); }
      else if (e.key === "ArrowDown") { e.preventDefault(); select(active + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); select(active - 1); }
      else if (e.key === "Enter") {
        e.preventDefault();
        var a = $$("li[role=option] a", list)[active];
        if (a) window.location.href = a.href;
      }
    });
    list.addEventListener("mousemove", function (e) {
      var li = e.target.closest("li[role=option]");
      if (!li) return;
      var i = $$("li[role=option]", list).indexOf(li);
      if (i > -1 && i !== active) select(i);
    });
    dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
    $$("[data-search-open]").forEach(function (b) { b.addEventListener("click", open); });
    d.addEventListener("keydown", function (e) {
      var tag = (e.target.tagName || "").toLowerCase();
      var typing = tag === "input" || tag === "textarea" || e.target.isContentEditable;
      if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey)) { e.preventDefault(); open(); }
      else if (e.key === "/" && !typing && !dlg.open) { e.preventDefault(); open(); }
    });
  }

  function worldOn() { return d.documentElement.classList.contains("has-world") && !reduceMotion.matches; }

  /* ---------- the drone perches on the engine card you rest on ---------- */
  function initPerch() {
    if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    var timer = 0;
    function send(el) { if (worldOn()) d.dispatchEvent(new CustomEvent("gq:hover", { detail: { el: el } })); }
    $$(".engine, .group").forEach(function (card) {
      card.addEventListener("pointerenter", function () { clearTimeout(timer); timer = setTimeout(function () { send(card); }, 160); });
      card.addEventListener("pointerleave", function () { clearTimeout(timer); timer = setTimeout(function () { send(null); }, 220); });
    });
  }

  /* ---------- demo: example requests and the skills the agent loads for them ---------- */
  function initDemo() {
    var demo = $("[data-demo]");
    if (!demo) return;
    var data;
    try { data = JSON.parse($("[data-demo-data]", demo).textContent || "[]"); } catch (e) { return; }
    if (!data.length) return;
    var tabs = $$(".ask-tab", demo);
    var promptEl = $("[data-demo-prompt]", demo);
    var statusEl = $("[data-demo-status]", demo);
    var cardsEl = $("[data-demo-cards]", demo);
    var footEl = $("[data-demo-foot]", demo);
    var current = 0, run = 0, visible = false, auto = !reduceMotion.matches, timer = 0, played = 1;
    function paused() { return !visible || d.hidden || demo.matches(":hover") || demo.matches(":focus-within"); }
    function card(c) {
      var a = d.createElement("a");
      a.className = "ask-card";
      a.href = ROOT + c.u;
      a.style.setProperty("--k", "var(--k-" + c.k + ")");
      a.innerHTML = '<span class="ask-kind"><i></i>' + escapeHtml(c.tag) + '</span><span class="ask-title">' +
        escapeHtml(c.title) + '</span><span class="ask-desc">' + escapeHtml(c.desc) + "</span>";
      return a;
    }
    function show(i, instant) {
      var ex = data[i], token = ++run;
      current = i;
      tabs.forEach(function (t, k) { t.setAttribute("aria-selected", k === i ? "true" : "false"); t.tabIndex = k === i ? 0 : -1; });
      $$(".ask-card", cardsEl).forEach(function (c) { c.classList.remove("in"); });
      statusEl.classList.add("out");
      footEl.classList.add("out");
      if (instant || reduceMotion.matches) {
        promptEl.textContent = ex.prompt;
        statusEl.innerHTML = ex.status;
        cardsEl.innerHTML = "";
        ex.skills.forEach(function (c) { var a = card(c); a.classList.add("in"); cardsEl.appendChild(a); });
        footEl.textContent = "残りの" + ex.rest + "件は、必要になったときに読み込みます。";
        statusEl.classList.remove("out"); footEl.classList.remove("out");
        return Promise.resolve();
      }
      var alive = function () { return token === run; };
      return wait(200).then(function () {
        if (!alive()) return;
        cardsEl.innerHTML = "";
        promptEl.textContent = "";
        var p = Promise.resolve();
        ex.prompt.split("").forEach(function (ch) {
          p = p.then(function () { if (alive()) { promptEl.textContent += ch; return wait(18); } });
        });
        return p;
      }).then(function () { return wait(220); }).then(function () {
        if (!alive()) return;
        statusEl.innerHTML = ex.status;
        statusEl.classList.remove("out");
        d.dispatchEvent(new CustomEvent("gq:pick"));
        return wait(380);
      }).then(function () {
        if (!alive()) return;
        ex.skills.forEach(function (c, k) {
          var a = card(c);
          cardsEl.appendChild(a);
          setTimeout(function () { if (alive()) a.classList.add("in"); }, 30 + k * 110);
        });
        footEl.textContent = "残りの" + ex.rest + "件は、必要になったときに読み込みます。";
        setTimeout(function () { if (alive()) footEl.classList.remove("out"); }, 30 + ex.skills.length * 110);
      });
    }
    function schedule() {
      clearTimeout(timer);
      if (!auto) return;
      timer = setTimeout(function () {
        if (!auto) return;
        if (paused()) { schedule(); return; }
        if (played >= data.length) { auto = false; show(0); return; } // one pass, then rest on the first
        played += 1;
        show((current + 1) % data.length).then(schedule);
      }, 4200);
    }
    tabs.forEach(function (t, k) {
      t.addEventListener("click", function () { auto = false; clearTimeout(timer); show(k); });
      t.addEventListener("keydown", function (e) {
        var dir = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (!dir) return;
        e.preventDefault();
        var n = (k + dir + tabs.length) % tabs.length;
        tabs[n].focus();
        auto = false; clearTimeout(timer); show(n);
      });
    });
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        var was = visible;
        visible = entries[0].isIntersecting;
        if (visible && !was && auto) schedule();
      }, { threshold: 0.5 }).observe(demo);
    }
  }

  /* ---------- hero: the text lifts and fades as you leave it ---------- */
  function initHeroExit() {
    var hero = $(".hero-in");
    if (!hero || reduceMotion.matches) return;
    var pending = 0;
    function update() {
      pending = 0;
      var p = Math.min(1, Math.max(0, window.scrollY / (window.innerHeight * 0.75)));
      hero.style.setProperty("--exit", p.toFixed(3));
    }
    window.addEventListener("scroll", function () { if (!pending) pending = requestAnimationFrame(update); }, { passive: true });
    update();
  }

  /* ---------- skills index: collapsed groups on phones ---------- */
  function initIndex() {
    if (!narrow.matches) return;
    $$("[data-idx]").forEach(function (g) { g.open = false; });
  }

  function initCatalog() {
    var form = $("[data-catalog-filter]");
    if (!form) return;
    var q = form.elements.q;
    var engine = form.elements.engine;
    var genre = form.elements.genre;
    var status = $(".filter-feedback", form);
    var groups = $$("[data-idx]");
    var rows = $$("[data-skill]");
    var results = $("#skill-results");
    var expanded = null;
    form.hidden = false;

    function render(data) {
      var terms = normalize(q.value).trim().split(/\s+/).filter(Boolean);
      var filtering = Boolean(terms.length || engine.value || genre.value);
      if (filtering && !expanded) expanded = groups.map(function (g) { return g.open; });
      var names = new Set(data.skills.filter(function (skill) {
        return (!engine.value || engine.value === skill.e) &&
          (!genre.value || skill.g.includes(genre.value)) &&
          (!terms.length || scoreItem(skill, terms));
      }).map(function (skill) { return skill.n; }));
      rows.forEach(function (row) { row.hidden = !names.has(row.dataset.skill); });
      groups.forEach(function (group, i) {
        var count = $$("[data-skill]:not([hidden])", group).length;
        group.hidden = !count;
        $("summary b", group).textContent = count;
        if (filtering) group.open = count > 0;
        else if (expanded) group.open = expanded[i];
      });
      if (!filtering) expanded = null;
      results.hidden = names.size === 0;
      status.textContent = names.size
        ? names.size + "件の Skills" + (genre.value ? " · ジャンルの関連付けは日本語版独自" : "")
        : "条件に一致する Skills がありません。";
    }

    function update() {
      loadIndex().then(render, function () {
        status.textContent = "絞り込みを読み込めませんでした。一覧は引き続き参照できます。";
      });
    }
    form.addEventListener("submit", function (e) { e.preventDefault(); update(); });
    form.addEventListener("input", update);
    form.addEventListener("change", update);
    form.addEventListener("reset", function () { setTimeout(update, 0); });
    update();
  }

  function initTheme() {
    var button = $("[data-theme-switch]");
    if (!button) return;
    function sync() {
      var light = root.dataset.theme === "light";
      button.setAttribute("aria-pressed", String(light));
      button.textContent = light ? "☾" : "☀";
      button.title = light ? "ダークモードに切り替える" : "ライトモードに切り替える";
    }
    button.addEventListener("click", function () {
      var theme = root.dataset.theme === "light" ? "dark" : "light";
      root.dataset.theme = theme;
      try { localStorage.setItem("gamedev-ja-theme", theme); } catch (_) {}
      sync();
    });
    sync();
  }

  /* ---------- code blocks: fade the edge when a line runs past the box ---------- */
  function initCode() {
    function check(pre) {
      var more = pre.scrollWidth - pre.clientWidth - pre.scrollLeft > 4;
      pre.classList.toggle("overflows", more);
    }
    var pres = $$(".playbook .code pre");
    pres.forEach(function (pre) {
      check(pre);
      pre.addEventListener("scroll", function () { check(pre); }, { passive: true });
    });
    window.addEventListener("resize", debounce(function () { pres.forEach(check); }, 150));
  }

  /* ---------- reveal on scroll ---------- */
  function initReveal() {
    if (reduceMotion.matches || !("IntersectionObserver" in window)) return;
    var els = $$(".sec-head, .sec-sub, .ask, .engine-grid, .group-grid, .index, .cta-in");
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("seen"); obs.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    els.forEach(function (el) {
      if (el.getBoundingClientRect().top < window.innerHeight) return;
      el.classList.add("reveal");
      obs.observe(el);
    });
  }

  /* ---------- table of contents ---------- */
  function initToc() {
    var toc = $("[data-toc]");
    if (!toc) return;
    var links = {};
    $$("a", toc).forEach(function (a) { links[a.getAttribute("href").slice(1)] = a; });
    var heads = $$(".playbook h2[id]").filter(function (h) { return links[h.id]; });
    var current = null;
    function update() {
      var best = heads.length ? heads[0].id : null;
      for (var i = 0; i < heads.length; i++) {
        if (heads[i].getBoundingClientRect().top < 140) best = heads[i].id;
        else break;
      }
      if (best === current) return;
      if (current && links[current]) links[current].removeAttribute("aria-current");
      current = best;
      if (best && links[best]) links[best].setAttribute("aria-current", "true");
    }
    window.addEventListener("scroll", debounce(update, 40), { passive: true });
    update();
  }

  /* ---------- side nav ---------- */
  function initSide() {
    var side = $("[data-side]");
    if (!side) return;
    if (window.matchMedia("(max-width: 820px)").matches) { side.open = false; return; }
    var scroller = $(".side-scroll", side);
    var cur = $("[aria-current='page']", side);
    if (scroller && cur) {
      var top = cur.offsetTop - scroller.clientHeight / 2;
      if (top > 0) scroller.scrollTop = top;
    }
  }

  /* ---------- live GitHub star count ---------- */
  function initNav() {
    if (!d.body.classList.contains("home")) return;
    var on = false;
    function update() {
      var next = window.scrollY > 40;
      if (next !== on) { on = next; d.body.classList.toggle("scrolled", on); }
    }
    window.addEventListener("scroll", update, { passive: true });
    update();
  }

  function init() {
    initTheme();
    initNav();
    initPalette();
    initDemo();
    initHeroExit();
    initPerch();
    initIndex();
    initCatalog();
    initCode();
    initReveal();
    initToc();
    initSide();
  }
  if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", init); else init();
})();
