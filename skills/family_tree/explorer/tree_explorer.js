/* Isolated Family Tree Explorer component (reusable by web_atlas or standalone pages). */
window.RodovidTreeExplorer = (function () {
  function el(tag, cls, txt) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt !== undefined && txt !== null) n.textContent = String(txt);
    return n;
  }

  function activate(container, selector, active) {
    container.querySelectorAll(selector).forEach((x) => x.classList.toggle("active", x === active));
  }

  function mount(opts) {
    const treeData = opts.tree || {};
    const t = opts.t || ((k) => k);
    const section = opts.section;
    const tabsEl = opts.tabsEl;
    const canvasEl = opts.canvasEl;
    const inspectorEl = opts.inspectorEl;

    const treeKeys = Object.keys(treeData);
    if (!treeKeys.length) {
      if (section) section.style.display = "none";
      return { selectNode: null };
    }

    let activeTree = treeKeys[0];
    let selectedNodeId = treeData[activeTree]?.generations?.[0]?.nodes?.[0]?.id || null;
    const tabBtns = {};

    if (tabsEl) {
      tabsEl.innerHTML = "";
      if (treeKeys.length > 1) {
        treeKeys.forEach((k, idx) => {
          const b = el("button", "seg-btn" + (idx === 0 ? " active" : ""), treeData[k].title || k);
          b.type = "button";
          tabBtns[k] = b;
          b.addEventListener("click", () => {
            activeTree = k;
            selectedNodeId = treeData[activeTree]?.generations?.[0]?.nodes?.[0]?.id || null;
            activate(tabsEl, ".seg-btn", b);
            render();
          });
          tabsEl.appendChild(b);
        });
      } else {
        tabsEl.style.display = "none";
      }
    }

    function renderInspector(node) {
      if (!inspectorEl || !node) return;
      inspectorEl.className = "inspector" + (node.hyp ? " hyp" : "");
      inspectorEl.innerHTML = "";
      inspectorEl.appendChild(el("div", "kicker" + (node.hyp ? " ice" : ""), node.role || ""));
      inspectorEl.appendChild(el("h3", "", node.name || ""));
      inspectorEl.appendChild(el("div", "inspector-meta", [node.years, node.place].filter(Boolean).join(" · ")));
      inspectorEl.appendChild(el("p", "inspector-note", node.note || ""));
      const rel = node.relations;
      if (rel) {
        const groups = [
          ["parents", t("tree_rel_parents")],
          ["spouses", t("tree_rel_spouses")],
          ["children", t("tree_rel_children")],
        ].filter(([k]) => Array.isArray(rel[k]) && rel[k].length);
        if (groups.length) {
          const wrap = el("div", "inspector-rels");
          groups.forEach(([k, label]) => {
            const row = el("div", "inspector-rel-row");
            row.appendChild(el("span", "inspector-rel-label", label + ":"));
            rel[k].forEach((ref) => {
              const btn = el("button", "inspector-rel-link", ref.name || ref.id);
              btn.type = "button";
              btn.addEventListener("click", () => {
                selectedNodeId = ref.id;
                render();
              });
              row.appendChild(btn);
            });
            wrap.appendChild(row);
          });
          inspectorEl.appendChild(wrap);
        }
      }
      inspectorEl.appendChild(el("span", "inspector-tag", node.hyp ? t("tree_badge_hyp") : t("tree_badge_proven")));
    }

    function render() {
      const data = treeData[activeTree];
      if (!canvasEl || !data) return;
      canvasEl.innerHTML = "";
      let activeNode = null;
      (data.generations || []).forEach((gen) => {
        const row = el("div", "gen-row");
        row.appendChild(el("div", "gen-label", gen.label));
        const wrap = el("div", "gen-nodes");
        (gen.nodes || []).forEach((n) => {
          if (n.id === selectedNodeId) activeNode = n;
          const card = el("button", "node-card" + (n.hyp ? " hyp" : "") + (n.id === selectedNodeId ? " selected" : ""));
          card.type = "button";
          card.appendChild(el("div", "node-name", n.name));
          if (n.years) card.appendChild(el("div", "node-years", n.years));
          if (n.place) card.appendChild(el("div", "node-place", n.place));
          card.addEventListener("click", () => {
            selectedNodeId = n.id;
            render();
          });
          wrap.appendChild(card);
        });
        row.appendChild(wrap);
        canvasEl.appendChild(row);
      });
      if (!activeNode) activeNode = data.generations?.[0]?.nodes?.[0];
      renderInspector(activeNode);
    }

    render();

    return {
      selectNode(branchKey, nodeId) {
        activeTree = branchKey;
        selectedNodeId = nodeId;
        if (tabsEl && tabBtns[branchKey]) activate(tabsEl, ".seg-btn", tabBtns[branchKey]);
        render();
        if (section) section.scrollIntoView({ behavior: "smooth", block: "start" });
      },
    };
  }

  return { mount };
})();
