/* rodovid-studio: offline family atlas client (zero external dependencies). UI text comes from window.ATLAS_DATA.ui. */
(function () {
  const D = window.ATLAS_DATA;
  if (!D) return;
  const UI = D.ui || {};
  const t = (k) => (UI[k] !== undefined ? UI[k] : k);
  const SLAVIC_PLURAL = new Set(["uk", "pl", "be", "ru", "sr", "hr", "bs"]);
  const tPlural = (n, baseKey) => {
    const abs = Math.abs(Number(n) || 0);
    const mod10 = abs % 10;
    const mod100 = abs % 100;
    if (SLAVIC_PLURAL.has(UI.lang)) {
      if (mod10 === 1 && mod100 !== 11 && UI[baseKey + "_one"]) return UI[baseKey + "_one"];
      if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14) && UI[baseKey + "_few"]) return UI[baseKey + "_few"];
      return t(baseKey);
    }
    if (abs === 1 && UI[baseKey + "_one"]) return UI[baseKey + "_one"];
    return t(baseKey);
  };
  const safeExternalUrl = (raw) => {
    if (typeof raw !== "string") return "";
    const u = raw.trim();
    return /^https?:\/\//i.test(u) ? u : "";
  };
  const $ = (s) => document.querySelector(s);
  const el = (tag, cls, txt) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt !== undefined && txt !== null) n.textContent = String(txt);
    return n;
  };
  const activate = (container, selector, active) =>
    container.querySelectorAll(selector).forEach((x) => x.classList.toggle("active", x === active));
  const bookLabel = (bid) => (D.book_labels && D.book_labels[bid]) || bid.replace(/_/g, " ").toUpperCase();

  /* ---------- Reading progress fallback ---------- */
  const prog = $("#read-progress");
  if (
    prog &&
    !(window.CSS && CSS.supports && CSS.supports("animation-timeline", "scroll()")) &&
    !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches)
  ) {
    const updateProg = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      prog.style.transform = `scaleX(${ratio.toFixed(4)})`;
    };
    window.addEventListener("scroll", updateProg, { passive: true });
    updateProg();
  }

  /* ---------- Hero: PDF links and Bento metrics ---------- */
  const bl = $("#book-links");
  (D.books_pdf || []).forEach((bk, i) => {
    const a = el("a", "btn " + (i === 0 ? "primary" : "secondary"), bk.label);
    a.href = bk.href;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    bl.appendChild(a);
  });
  const metrics = $("#hero-metrics");
  [
    [D.people_count ?? 0, "metric_people"],
    [(D.history_blocks || []).length, "metric_prologues"],
    [(D.sources || []).length, "metric_sources"],
    [(D.gallery || []).length, "metric_gallery"],
  ].forEach(([num, key]) => {
    const m = el("div", "bento-card");
    m.appendChild(el("span", "metric-num", num));
    m.appendChild(el("span", "metric-label", tPlural(num, key)));
    metrics.appendChild(m);
  });

  /* ---------- Native <dialog> Lightbox ---------- */
  const lb = $("#lightbox");
  const lbImg = $("#lightbox-img");
  const lbCap = $("#lightbox-cap");
  const lbCounter = $("#lightbox-counter");
  const lbPrev = $("#lightbox-prev");
  const lbNext = $("#lightbox-next");
  let lbItems = [];
  let lbIdx = 0;

  function renderLightboxItem() {
    const it = lbItems[lbIdx];
    if (!it) return;
    lbImg.src = it.src;
    lbImg.alt = it.cap || "";
    lbCap.textContent = it.cap || "";
    const multi = lbItems.length > 1;
    lbPrev.hidden = !multi;
    lbNext.hidden = !multi;
    lbCounter.textContent = multi ? `${lbIdx + 1} / ${lbItems.length}` : "";
  }
  function openLightbox(src, cap, list, startIndex) {
    lbItems = Array.isArray(list) && list.length ? list : [{ src, cap }];
    lbIdx = typeof startIndex === "number" ? startIndex : 0;
    renderLightboxItem();
    if (!lb.open) lb.showModal();
  }
  function closeLightbox() {
    if (lb.open) lb.close();
    lbImg.src = "";
  }
  function stepLightbox(delta) {
    if (lbItems.length <= 1) return;
    lbIdx = (lbIdx + delta + lbItems.length) % lbItems.length;
    renderLightboxItem();
  }
  $("#lightbox-close").addEventListener("click", closeLightbox);
  lbPrev.addEventListener("click", () => stepLightbox(-1));
  lbNext.addEventListener("click", () => stepLightbox(1));
  lb.addEventListener("close", () => { lbImg.src = ""; });
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    lb.addEventListener("click", (e) => { if (e.target === lb) closeLightbox(); });
  }

  /* ---------- 1. Isolated Family Tree Explorer ---------- */
  const treeApi = window.RodovidTreeExplorer
    ? window.RodovidTreeExplorer.mount({
        tree: D.tree,
        kinship: D.kinship,
        lang: UI.lang || "en",
        t,
        section: $("#tree"),
        tabsEl: $("#tree-tabs"),
        canvasEl: $("#tree-canvas"),
        inspectorEl: $("#tree-inspector"),
      })
    : { selectNode: null };
  const selectTreeNode = treeApi.selectNode;

  /* ---------- 2. Historical prologue carousel ---------- */
  let openPrologueById = null;
  if (!(D.history_blocks || []).length) {
    $("#chapters").style.display = "none";
  } else {
    let activeBook = "all";
    let slideIdx = 0;
    const bookIds = [...new Set(D.history_blocks.map((b) => b.book).filter(Boolean))];
    const cbTabs = $("#carousel-book-tabs");
    if (bookIds.length > 1) {
      bookIds.forEach((bid) => {
        const btn = el("button", "seg-btn", bookLabel(bid));
        btn.type = "button";
        btn.addEventListener("click", () => { activeBook = bid; slideIdx = 0; activate(cbTabs, ".seg-btn", btn); renderCarousel(); });
        cbTabs.appendChild(btn);
      });
      cbTabs.querySelector("[data-book='all']").addEventListener("click", (e) => {
        activeBook = "all"; slideIdx = 0; activate(cbTabs, ".seg-btn", e.currentTarget); renderCarousel();
      });
    } else {
      cbTabs.style.display = "none";
    }
    const getSlides = () => (activeBook === "all" ? D.history_blocks : D.history_blocks.filter((b) => b.book === activeBook));

    function renderCarousel() {
      const slides = getSlides();
      if (!slides.length) return;
      slideIdx = (slideIdx + slides.length) % slides.length;
      const b = slides[slideIdx];
      const multiSlides = slides.length > 1;
      $("#carousel-counter").textContent = multiSlides
        ? `${slideIdx + 1} / ${slides.length} · ${b.kicker || ""}`
        : (b.kicker || "");
      const arrowsEl = document.querySelector(".carousel-arrows");
      if (arrowsEl) arrowsEl.style.display = multiSlides ? "" : "none";

      const stage = $("#bleed-stage");
      stage.className = "bleed-stage" + (b.layout === "side_by_side" ? " portrait" : "");
      stage.innerHTML = "";
      if (b.image?.src) {
        const img = document.createElement("img");
        img.src = b.image.src;
        img.alt = b.title || "";
        img.tabIndex = 0;
        img.setAttribute("role", "button");
        img.addEventListener("click", () => openLightbox(b.image.src, b.image.caption));
        img.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openLightbox(b.image.src, b.image.caption); }
        });
        stage.appendChild(img);
        (b.image.callouts || []).forEach((co) => {
          const pin = el("span", "map-pin" + (co.primary ? "" : " secondary"), co.label);
          pin.style.left = `${(co.rx * 100).toFixed(1)}%`;
          pin.style.top = `${(co.ry * 100).toFixed(1)}%`;
          const ox = (co.dx || 0) * 3.2;
          const oy = -(co.dy || 0) * 2.4;
          pin.style.transform = `translate(calc(-50% + ${ox.toFixed(0)}px), calc(-50% + ${oy.toFixed(0)}px))`;
          stage.appendChild(pin);
        });
      }
      $("#bleed-caption").textContent = b.image?.caption || "";

      const art = $("#prologue-article");
      art.innerHTML = "";
      art.appendChild(el("h3", "", b.title || ""));
      if (b.subtitle) art.appendChild(el("p", "prologue-sub", b.subtitle));
      const prose = el("div", "prologue-prose");
      (b.paragraphs || []).forEach((p) => prose.appendChild(el("p", "", p)));
      art.appendChild(prose);

      if (b.myth_fact || b.meanwhile) {
        const dual = el("div", "dual-cards");
        [["myth_fact", "info-card myth"], ["meanwhile", "info-card world"]].forEach(([key, cls]) => {
          if (!b[key]) return;
          const c = el("div", cls);
          c.appendChild(el("div", "card-kicker", b[key].title));
          c.appendChild(el("div", "", b[key].text));
          dual.appendChild(c);
        });
        art.appendChild(dual);
      }
      if (b.sources?.length) {
        const sw = el("div", "prologue-sources");
        b.sources.forEach((s) => {
          const href = safeExternalUrl(s.url);
          if (!href) return;
          const a = document.createElement("a");
          a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer";
          a.textContent = `${s.publisher}: ${s.title}`;
          sw.appendChild(a);
        });
        if (sw.childNodes.length) art.appendChild(sw);
      }
      const pills = $("#chapter-pills");
      pills.innerHTML = "";
      pills.style.display = multiSlides ? "" : "none";
      if (multiSlides) {
        slides.forEach((s, i) => {
          const btn = el("button", "pill-btn" + (i === slideIdx ? " active" : ""), s.short_title || s.title);
          btn.type = "button";
          btn.addEventListener("click", () => { slideIdx = i; renderCarousel(); });
          pills.appendChild(btn);
        });
      }
    }

    openPrologueById = (blockId) => {
      activeBook = "all";
      const allBtn = cbTabs.querySelector("[data-book='all']");
      if (allBtn) activate(cbTabs, ".seg-btn", allBtn);
      const idx = D.history_blocks.findIndex((b) => b.id === blockId);
      if (idx >= 0) slideIdx = idx;
      renderCarousel();
      $("#chapters").scrollIntoView({ behavior: "smooth", block: "start" });
    };

    $("#prev-slide").addEventListener("click", () => { slideIdx--; renderCarousel(); });
    $("#next-slide").addEventListener("click", () => { slideIdx++; renderCarousel(); });
    renderCarousel();
  }

  /* ---------- 3. Rounded Archival Vitrine Gallery ---------- */
  let openGalleryById = null;
  if (!(D.gallery || []).length) {
    $("#archive").style.display = "none";
    $("#nav-archive").style.display = "none";
  } else {
    let galFilter = "all";
    const galBooks = [...new Set(D.gallery.map((g) => g.book).filter(Boolean))];
    const gTabs = $("#gallery-tabs");
    if (galBooks.length > 1) {
      galBooks.forEach((bid) => {
        const b = el("button", "seg-btn", bookLabel(bid));
        b.type = "button";
        b.addEventListener("click", () => { galFilter = bid; activate(gTabs, ".seg-btn", b); renderGallery(); });
        gTabs.appendChild(b);
      });
      gTabs.querySelector("[data-gal='all']").addEventListener("click", (e) => {
        galFilter = "all"; activate(gTabs, ".seg-btn", e.currentTarget); renderGallery();
      });
    } else {
      gTabs.style.display = "none";
    }
    function renderGallery() {
      const grid = $("#gallery-grid");
      grid.innerHTML = "";
      const items = galFilter === "all" ? D.gallery : D.gallery.filter((g) => g.book === galFilter);
      const lbList = items.map((g) => ({ src: g.src, cap: [g.title, g.subtitle].filter(Boolean).join(" — ") }));
      items.forEach((g, idx) => {
        const fig = el("figure", "plate" + (g.hypothesis ? " hyp" : ""));
        fig.tabIndex = 0;
        fig.setAttribute("role", "button");
        fig.setAttribute("aria-label", [g.title, g.year].filter(Boolean).join(" · "));
        const wrap = el("div", "plate-img-wrap");
        const img = document.createElement("img");
        img.src = g.src; img.alt = g.title; img.loading = "lazy";
        wrap.appendChild(img);
        fig.appendChild(wrap);
        const meta = el("div", "plate-meta");
        meta.appendChild(el("p", "plate-title", [g.title, g.year].filter(Boolean).join(" · ")));
        if (g.subtitle) meta.appendChild(el("p", "plate-sub", g.subtitle));
        fig.appendChild(meta);
        fig.addEventListener("click", () => openLightbox(g.src, lbList[idx].cap, lbList, idx));
        fig.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openLightbox(g.src, lbList[idx].cap, lbList, idx); }
        });
        grid.appendChild(fig);
      });
    }
    openGalleryById = (gid) => {
      const idx = D.gallery.findIndex((g) => g.id === gid);
      if (idx >= 0) {
        const lbList = D.gallery.map((g) => ({ src: g.src, cap: [g.title, g.subtitle].filter(Boolean).join(" — ") }));
        openLightbox(D.gallery[idx].src, lbList[idx].cap, lbList, idx);
      }
    };
    renderGallery();
  }

  /* ---------- 4. Awards ---------- */
  if (!(D.medals || []).length) {
    $("#medals").style.display = "none";
    $("#nav-medals").style.display = "none";
  } else {
    const mg = $("#medals-grid");
    D.medals.forEach((m) => {
      const card = el("div", "medal-card");
      const wrap = el("div", "medal-img-wrap");
      const img = document.createElement("img");
      img.src = m.src; img.alt = m.name;
      wrap.appendChild(img);
      card.appendChild(wrap);
      card.appendChild(el("p", "medal-name", m.name));
      if (m.recipients) card.appendChild(el("p", "medal-rec", m.recipients));
      mg.appendChild(card);
    });
  }

  /* ---------- 5. Source browser ---------- */
  let srcFilter = "all";
  const SOURCE_PAGE_SIZE = 80;
  let srcLimit = SOURCE_PAGE_SIZE;
  function renderSources() {
    const q = ($("#source-search").value || "").trim().toLowerCase();
    const list = $("#source-list");
    list.innerHTML = "";
    const filtered = (D.sources || []).filter((s) => {
      if (srcFilter === "original_record" && s.kind !== "original_record") return false;
      if (srcFilter === "history_web" && s.kind !== "history_web") return false;
      if (srcFilter === "with_url" && !s.url) return false;
      return !q || `${s.title} ${s.locator} ${s.id}`.toLowerCase().includes(q);
    });
    $("#source-count").textContent = `${filtered.length} ${tPlural(filtered.length, "src_count")}`;
    filtered.slice(0, srcLimit).forEach((s) => {
      const row = el("div", "source-row");
      row.appendChild(el("div", "source-kind", UI["kind_" + s.kind] || t("kind_default")));
      const mid = el("div");
      mid.appendChild(el("div", "source-title", s.title || s.id));
      if (s.locator) mid.appendChild(el("div", "source-loc", s.locator));
      row.appendChild(mid);
      const href = safeExternalUrl(s.url);
      const crops = Array.isArray(s.crops) ? s.crops : [];
      if (crops.length || href) {
        const actions = el("div", "source-actions");
        if (crops.length) {
          const cropList = crops.map((c) => ({
            src: c.src,
            cap: [s.title, c.locator, c.text].filter(Boolean).join(" — "),
          }));
          const cb = el("button", "source-crop-btn", t("src_view_crop"));
          cb.type = "button";
          cb.setAttribute("aria-label", `${t("src_view_crop")}: ${s.title || s.id}`);
          cb.addEventListener("click", () => openLightbox(cropList[0].src, cropList[0].cap, cropList, 0));
          actions.appendChild(cb);
        }
        if (href) {
          const a = el("a", "source-open", t("src_open"));
          a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer";
          actions.appendChild(a);
        }
        row.appendChild(actions);
      } else {
        row.appendChild(el("span", "source-loc", s.id));
      }
      list.appendChild(row);
    });
    if (filtered.length > srcLimit) {
      const rem = filtered.length - srcLimit;
      const more = el("button", "btn secondary load-more-btn", `${t("src_show_more")} (${rem})`);
      more.type = "button";
      more.addEventListener("click", () => { srcLimit += SOURCE_PAGE_SIZE; renderSources(); });
      list.appendChild(more);
    }
  }
  $("#source-search").addEventListener("input", () => { srcLimit = SOURCE_PAGE_SIZE; renderSources(); });
  document.querySelectorAll("#source-tabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      srcFilter = btn.dataset.src;
      srcLimit = SOURCE_PAGE_SIZE;
      activate($("#source-tabs"), ".seg-btn", btn);
      renderSources();
    });
  });
  renderSources();

  /* ---------- 6. Unified Command / Instant Search Modal (Ctrl+K / Cmd+K) ---------- */
  const cmdDialog = $("#cmd-dialog");
  const cmdInput = $("#cmd-input");
  const cmdResults = $("#cmd-results");
  let cmdIndex = [];
  let cmdActive = 0;

  Object.entries(D.tree || {}).forEach(([bk, branch]) => {
    (branch.generations || []).forEach((gen) => {
      (gen.nodes || []).forEach((n) => {
        cmdIndex.push({
          group: "search_group_people",
          title: n.name || "",
          sub: [n.years, n.place].filter(Boolean).join(" · "),
          hay: `${n.name || ""} ${n.role || ""} ${n.years || ""} ${n.place || ""} ${n.note || ""}`.toLowerCase(),
          go: () => selectTreeNode && selectTreeNode(bk, n.id),
        });
      });
    });
  });
  (D.history_blocks || []).forEach((b) => {
    cmdIndex.push({
      group: "search_group_prologues",
      title: b.title || "",
      sub: b.subtitle || b.kicker || "",
      hay: `${b.title || ""} ${b.subtitle || ""} ${b.kicker || ""} ${(b.paragraphs || []).join(" ")}`.toLowerCase(),
      go: () => openPrologueById && openPrologueById(b.id),
    });
  });
  (D.gallery || []).forEach((g) => {
    cmdIndex.push({
      group: "search_group_gallery",
      title: [g.title, g.year].filter(Boolean).join(" · "),
      sub: g.subtitle || "",
      hay: `${g.title || ""} ${g.year || ""} ${g.subtitle || ""}`.toLowerCase(),
      go: () => openGalleryById && openGalleryById(g.id),
    });
  });
  (D.sources || []).forEach((s) => {
    cmdIndex.push({
      group: "search_group_sources",
      title: s.title || s.id || "",
      sub: s.locator || "",
      hay: `${s.title || ""} ${s.locator || ""} ${s.id || ""}`.toLowerCase(),
      go: () => {
        $("#source-search").value = s.title || s.id || "";
        srcFilter = "all";
        srcLimit = SOURCE_PAGE_SIZE;
        activate($("#source-tabs"), ".seg-btn", $("#source-tabs [data-src='all']"));
        renderSources();
        $("#sources").scrollIntoView({ behavior: "smooth", block: "start" });
      },
    });
  });

  let currentCmdMatches = [];
  function renderCmd() {
    const q = (cmdInput.value || "").trim().toLowerCase();
    const groups = ["search_group_people", "search_group_prologues", "search_group_gallery", "search_group_sources"];
    cmdResults.innerHTML = "";
    currentCmdMatches = [];
    groups.forEach((gk) => {
      const hits = cmdIndex.filter((it) => it.group === gk && (!q || it.hay.includes(q))).slice(0, q ? 6 : 3);
      if (!hits.length) return;
      cmdResults.appendChild(el("div", "cmd-group", t(gk)));
      hits.forEach((hit) => {
        const idx = currentCmdMatches.length;
        currentCmdMatches.push(hit);
        const btn = el("button", "cmd-item" + (idx === cmdActive ? " active" : ""));
        btn.type = "button";
        btn.role = "option";
        btn.appendChild(el("span", "cmd-item-title", hit.title));
        if (hit.sub) btn.appendChild(el("span", "cmd-item-sub", hit.sub));
        btn.addEventListener("click", () => { cmdDialog.close(); hit.go(); });
        cmdResults.appendChild(btn);
      });
    });
    if (!currentCmdMatches.length) {
      cmdResults.appendChild(el("div", "cmd-empty", t("search_empty")));
    }
  }
  function openCmd() {
    cmdActive = 0;
    cmdInput.value = "";
    renderCmd();
    if (!cmdDialog.open) cmdDialog.showModal();
    cmdInput.focus();
  }
  $("#cmd-trigger").addEventListener("click", openCmd);
  $("#hero-search-btn").addEventListener("click", openCmd);
  $("#cmd-close").addEventListener("click", () => cmdDialog.close());
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    cmdDialog.addEventListener("click", (e) => {
      if (e.target !== cmdDialog) return;
      const rect = cmdDialog.getBoundingClientRect();
      const inside =
        rect.top <= e.clientY && e.clientY <= rect.top + rect.height &&
        rect.left <= e.clientX && e.clientX <= rect.left + rect.width;
      if (!inside) cmdDialog.close();
    });
  }
  cmdInput.addEventListener("input", () => { cmdActive = 0; renderCmd(); });
  cmdInput.addEventListener("keydown", (e) => {
    if (!currentCmdMatches.length) return;
    if (e.key === "ArrowDown") { e.preventDefault(); cmdActive = (cmdActive + 1) % currentCmdMatches.length; renderCmd(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); cmdActive = (cmdActive - 1 + currentCmdMatches.length) % currentCmdMatches.length; renderCmd(); }
    else if (e.key === "Enter") {
      e.preventDefault();
      if (e.isComposing || e.keyCode === 229) return;
      const m = currentCmdMatches[cmdActive];
      if (m) { cmdDialog.close(); m.go(); }
    }
  });

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (cmdDialog.open) cmdDialog.close();
      else openCmd();
      return;
    }
    if (lb.open) {
      if (e.key === "ArrowLeft") { e.preventDefault(); stepLightbox(-1); }
      else if (e.key === "ArrowRight") { e.preventDefault(); stepLightbox(1); }
      return;
    }
    const tag = (e.target && e.target.tagName) || "";
    if (cmdDialog.open || e.target?.isContentEditable || ["INPUT", "TEXTAREA", "SELECT", "BUTTON", "A"].includes(tag)) return;
    if ((D.history_blocks || []).length > 1) {
      if (e.key === "ArrowLeft") $("#prev-slide").click();
      else if (e.key === "ArrowRight") $("#next-slide").click();
    }
  });
})();
