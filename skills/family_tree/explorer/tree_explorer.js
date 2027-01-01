/* Isolated Family Tree Explorer component (reusable by web_atlas or standalone pages). */
window.RodovidTreeExplorer = (function () {
  const STATUS_RANK = { supported: 3, accepted_working: 2, candidate: 1, unresolved: 0 };

  function el(tag, cls, txt) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt !== undefined && txt !== null) n.textContent = String(txt);
    return n;
  }

  function activate(container, selector, active) {
    container.querySelectorAll(selector).forEach((x) => x.classList.toggle("active", x === active));
  }

  function ordinalEn(n) {
    const mod100 = n % 100;
    if (mod100 >= 10 && mod100 <= 20) return n + "th";
    return n + ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th");
  }

  function capFirst(s) {
    return s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
  }

  function fmt(tpl, vars) {
    return String(tpl || "").replace(/\{(\w+)\}/g, (_, k) => (vars[k] !== undefined ? String(vars[k]) : ""));
  }

  function greatPrefixes(count, terms) {
    const rep = terms.great_repeat_token || "";
    if (rep) {
      const raw = rep.repeat(Math.max(1, count));
      return { prefix: capFirst(raw), prefix_lower: raw };
    }
    const p = count === 1 ? (terms.great_one || "Great-") : fmt(terms.great_nth_tpl || "{ord} great-", { ord: ordinalEn(count) });
    return { prefix: p, prefix_lower: p.toLowerCase() };
  }

  function describeKinship(steps, nodes, terms) {
    const T = terms || {};
    if (!steps.length) return T.same_person || "Same person";
    const target = nodes[steps[steps.length - 1].to] || {};
    const sex = (target.sex || "").toUpperCase();
    const effSteps = steps.filter((s) => s.dir !== "identity");
    if (!effSteps.length) return T.same_person || "Same person";
    const dirs = effSteps.map((s) => s.dir);

    if (dirs.length === 1 && dirs[0] === "spouse") {
      return sex === "M" ? (T.husband || "Husband") : sex === "F" ? (T.wife || "Wife") : (T.spouse || "Spouse");
    }
    if (dirs.length === 1 && dirs[0] === "sibling") {
      return sex === "M" ? (T.brother || "Brother") : sex === "F" ? (T.sister || "Sister") : (T.sibling || "Sibling");
    }

    if (dirs.every((d) => d === "up" || d === "down" || d === "sibling")) {
      let seenDown = false;
      let validBlood = true;
      for (const d of dirs) {
        if (d === "down") seenDown = true;
        else if (d === "up" && seenDown) { validBlood = false; break; }
      }
      if (validBlood) {
        const hasSib = dirs.includes("sibling");
        const up = dirs.filter((d) => d === "up").length + (hasSib ? 1 : 0);
        const down = dirs.filter((d) => d === "down").length + (hasSib ? 1 : 0);

        if (down === 0 && up > 0) {
          if (up === 1) return sex === "M" ? T.father : sex === "F" ? T.mother : T.parent;
          if (up === 2) return sex === "M" ? T.grandfather : sex === "F" ? T.grandmother : T.grandparent;
          const gp = greatPrefixes(up - 2, T);
          const k = sex === "M" ? "great_grandfather_tpl" : sex === "F" ? "great_grandmother_tpl" : "great_grandparent_tpl";
          return fmt(T[k], gp);
        }
        if (up === 0 && down > 0) {
          if (down === 1) return sex === "M" ? T.son : sex === "F" ? T.daughter : T.child;
          if (down === 2) return sex === "M" ? T.grandson : sex === "F" ? T.granddaughter : T.grandchild;
          const gp = greatPrefixes(down - 2, T);
          const k = sex === "M" ? "great_grandson_tpl" : sex === "F" ? "great_granddaughter_tpl" : "great_grandchild_tpl";
          return fmt(T[k], gp);
        }
        if (up === 1 && down === 1) {
          return sex === "M" ? T.brother : sex === "F" ? T.sister : T.sibling;
        }
        const firstPar = effSteps[0].dir === "up" ? (nodes[effSteps[0].to] || {}) : {};
        const side = (firstPar.sex || "").toUpperCase();

        if (up === 2 && down === 1) {
          if (sex === "M") return side === "F" ? T.maternal_uncle : side === "M" ? T.paternal_uncle : T.uncle;
          if (sex === "F") return side === "F" ? T.maternal_aunt : side === "M" ? T.paternal_aunt : T.aunt;
          return T.aunt_uncle;
        }
        if (up >= 3 && down === 1) {
          if (up === 3) {
            if (sex === "M") return T.great_uncle_1;
            if (sex === "F") return T.great_aunt_1;
          }
          const cnt = T.great_repeat_token ? (up - 3) : (up - 2);
          const gp = greatPrefixes(Math.max(1, cnt), T);
          const k = sex === "M" ? "great_uncle_tpl" : sex === "F" ? "great_aunt_tpl" : "great_aunt_uncle_tpl";
          return fmt(T[k], gp);
        }
        if (up === 1 && down === 2) {
          return sex === "M" ? T.nephew : sex === "F" ? T.niece : T.nephew_niece;
        }
        if (up === 1 && down >= 3) {
          return sex === "M" ? T.grand_nephew : sex === "F" ? T.grand_niece : T.grand_nephew_niece;
        }
        if (up >= 2 && down >= 2) {
          const deg = Math.min(up, down) - 1;
          const rem = Math.abs(up - down);
          if (deg === 1 && rem === 0) {
            if (sex === "M") return side === "M" ? T.paternal_cousin_m : side === "F" ? T.maternal_cousin_m : T.first_cousin_m;
            if (sex === "F") return side === "M" ? T.paternal_cousin_f : side === "F" ? T.maternal_cousin_f : T.first_cousin_f;
            return T.first_cousin;
          }
          const base = fmt(T.cousin_deg_tpl || "{ord} cousin", { ord: ordinalEn(deg), deg, deg_plus1: deg + 1 });
          return rem ? fmt(T.cousin_removed_tpl || "{base} ({rem})", { base, rem }) : base;
        }
      }
    }

    const key = dirs.join(",");
    if (key === "spouse,up") {
      const spSex = ((nodes[effSteps[0].to] || {}).sex || "").toUpperCase();
      if (sex === "M") return spSex === "M" ? T.father_in_law_h : spSex === "F" ? T.father_in_law_w : T.father_in_law;
      if (sex === "F") return spSex === "M" ? T.mother_in_law_h : spSex === "F" ? T.mother_in_law_w : T.mother_in_law;
      return T.parent_in_law;
    }
    if (key === "down,spouse") {
      return sex === "M" ? T.son_in_law : sex === "F" ? T.daughter_in_law : T.child_in_law;
    }
    if (["spouse,sibling", "sibling,spouse", "spouse,up,down", "up,down,spouse"].includes(key)) {
      return sex === "M" ? T.brother_in_law : sex === "F" ? T.sister_in_law : T.sibling_in_law;
    }
    return fmt(T.related_steps_tpl || "Related ({steps} steps)", { steps: steps.length });
  }

  function findPath(kinship, fromId, toId) {
    const nodes = kinship.nodes || {};
    if (!nodes[fromId] || !nodes[toId]) return null;
    const adj = {};
    Object.keys(nodes).forEach((id) => { adj[id] = []; });
    (kinship.edges || []).forEach((e) => {
      if (!adj[e.a] || !adj[e.b]) return;
      if (e.dir === "up") {
        adj[e.a].push({ to: e.b, dir: "up", id: e.id, status: e.status });
        adj[e.b].push({ to: e.a, dir: "down", id: e.id, status: e.status });
      } else {
        adj[e.a].push({ to: e.b, dir: e.dir, id: e.id, status: e.status });
        adj[e.b].push({ to: e.a, dir: e.dir, id: e.id, status: e.status });
      }
    });
    const visited = new Set([fromId]);
    const prev = {};
    const q = [fromId];
    let found = false;
    while (q.length) {
      const cur = q.shift();
      if (cur === toId) { found = true; break; }
      const edges = (adj[cur] || []).slice().sort((x, y) => (STATUS_RANK[y.status] || 0) - (STATUS_RANK[x.status] || 0));
      for (const edge of edges) {
        if (!visited.has(edge.to)) {
          visited.add(edge.to);
          prev[edge.to] = { from: cur, edge };
          q.push(edge.to);
        }
      }
    }
    if (!found) return null;
    const steps = [];
    let cur = toId;
    while (cur !== fromId) {
      const p = prev[cur];
      steps.push({ from: p.from, to: cur, dir: p.edge.dir, id: p.edge.id, status: p.edge.status });
      cur = p.from;
    }
    steps.reverse();
    let weakest = steps[0];
    for (const s of steps) {
      if ((STATUS_RANK[s.status] ?? 0) < (STATUS_RANK[weakest.status] ?? 0)) weakest = s;
    }
    return { steps, weakest };
  }

  function mount(opts) {
    const treeData = opts.tree || {};
    const kinship = opts.kinship || {};
    const lang = opts.lang || "en";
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
    let compareNodeId = "";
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

      const kinNodes = kinship.nodes || {};
      const kinId = node.person_id || node.id;
      const otherIds = Object.keys(kinNodes).filter((id) => id !== kinId);
      if (kinNodes[kinId] && otherIds.length) {
        if (compareNodeId === kinId || (compareNodeId && !kinNodes[compareNodeId])) compareNodeId = "";
        const kinWrap = el("div", "inspector-kinship");
        const lbl = el("label", "inspector-rel-label", t("tree_kinship_label"));
        lbl.setAttribute("for", "tree-kinship-select");
        kinWrap.appendChild(lbl);

        const sel = el("select", "kinship-select");
        sel.id = "tree-kinship-select";
        const opt0 = document.createElement("option");
        opt0.value = "";
        opt0.textContent = t("tree_kinship_choose");
        sel.appendChild(opt0);
        otherIds
          .sort((a, b) => (kinNodes[a].name || a).localeCompare(kinNodes[b].name || b))
          .forEach((oid) => {
            const opt = document.createElement("option");
            opt.value = oid;
            opt.textContent = kinNodes[oid].name || oid;
            if (oid === compareNodeId) opt.selected = true;
            sel.appendChild(opt);
          });
        const outBox = el("div", "kinship-result");

        function updateKinshipOut() {
          outBox.innerHTML = "";
          if (!compareNodeId) { outBox.hidden = true; return; }
          outBox.hidden = false;
          const res = findPath(kinship, kinId, compareNodeId);
          if (!res) {
            outBox.appendChild(el("div", "kinship-meta", t("tree_kinship_none")));
            return;
          }
          const title = describeKinship(res.steps, kinNodes, kinship.terms);
          outBox.appendChild(el("div", "kinship-title", title));
          if (res.weakest) {
            const stKey = "tree_kinship_status_" + res.weakest.status;
            const stLabel = t(stKey) !== stKey ? t(stKey) : res.weakest.status;
            const aNm = (kinNodes[res.weakest.from] || {}).name || res.weakest.from;
            const bNm = (kinNodes[res.weakest.to] || {}).name || res.weakest.to;
            const weakCls = (STATUS_RANK[res.weakest.status] ?? 0) <= 1 ? "kinship-meta hyp" : "kinship-meta";
            outBox.appendChild(el("div", weakCls, `${t("tree_kinship_weakest")}: ${stLabel} (${aNm} — ${bNm})`));
          }
        }

        sel.addEventListener("change", () => {
          compareNodeId = sel.value;
          updateKinshipOut();
        });
        kinWrap.appendChild(sel);
        kinWrap.appendChild(outBox);
        updateKinshipOut();
        inspectorEl.appendChild(kinWrap);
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
