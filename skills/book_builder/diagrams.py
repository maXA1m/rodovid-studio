"""
Collision-free vector diagrams for editorial monographs:
- Horizontal swimlane convergence graph (`make_convergence_graph`)
- Generational rail pedigree diagram (`make_rail_tree`)
- Lifespan Gantt chart with honest open-ended tails (`make_lifespan_chart`)
- Geographic migration map supporting Ukraine, global graticules, and custom polygons (`make_migration_map`)
"""
import math
from reportlab.graphics.shapes import Circle, Drawing, Line, Path as RLPath, PolyLine, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics

from .styles import (
    ACCENT,
    CONTENT_W,
    HAIRLINE,
    HYP_ACCENT,
    HYP_BAR,
    HYP_BG,
    INK,
    LIGHT_GRAY,
    MUTED,
    RULE_STRONG,
    SURFACE_MAP,
)
from .world_coastlines import WORLD_LAND_LONLAT


def make_convergence_graph(title: str, subtitle: str, stages: dict):
    """Minimalist horizontal swimlane timeline connecting two parallel lineages."""
    W = CONTENT_W
    H = 228.0
    d = Drawing(W, H)

    d.add(String(0, H - 12, title, fontName="PlexM", fontSize=9.4, fillColor=INK))
    d.add(String(0, H - 24, subtitle, fontName="PlexR", fontSize=7.8, fillColor=MUTED))

    years = stages["years"]
    n_cols = len(years)
    x_start, x_end = 90.0, W - 32.0
    xs = [x_start + (x_end - x_start) * i / max(1, n_cols - 1) for i in range(n_cols)]

    y_top_grid = H - 46.0
    y_bot_grid = 28.0
    y_top_lane = 148.0
    y_bot_lane = 64.0

    d.add(Rect(xs[0] - 26, y_bot_grid + 4, 52, (y_top_grid - y_bot_grid) - 8, rx=5, ry=5, fillColor=HYP_BG, strokeWidth=0))
    d.add(Rect(xs[-1] - 28, y_bot_grid + 4, 56, (y_top_grid - y_bot_grid) - 8, rx=5, ry=5, fillColor=SURFACE_MAP, strokeColor=ACCENT, strokeWidth=0.75))

    for i, (x, yr) in enumerate(zip(xs, years)):
        d.add(Line(x, y_bot_grid, x, y_top_grid, strokeColor=HAIRLINE, strokeWidth=0.6))
        is_key = (i == 0 or i == n_cols - 1)
        d.add(String(x, y_top_grid + 6, yr, textAnchor="middle", fontName="PlexM", fontSize=7.8, fillColor=ACCENT if is_key else MUTED))

    sl = stages["shared_left"]
    d.add(String(xs[0], 108, sl["line1"], textAnchor="middle", fontName="PlexM", fontSize=7.4, fillColor=HYP_ACCENT))
    if sl.get("line2"):
        d.add(String(xs[0], 98, sl["line2"], textAnchor="middle", fontName="PlexR", fontSize=7.0, fillColor=MUTED))

    sr = stages["shared_right"]
    d.add(String(xs[-1], 111, sr["line1"], textAnchor="middle", fontName="PlexM", fontSize=7.6, fillColor=ACCENT))
    if sr.get("line2"):
        d.add(String(xs[-1], 100, sr["line2"], textAnchor="middle", fontName="PlexM", fontSize=7.6, fillColor=ACCENT))
    if sr.get("line3"):
        d.add(String(xs[-1], 89, sr["line3"], textAnchor="middle", fontName="PlexR", fontSize=6.9, fillColor=MUTED))

    for gn in stages.get("between_notes", []):
        mx = (xs[gn["after_col"]] + xs[gn["after_col"] + 1]) / 2.0
        d.add(String(mx, 106, gn["text"], textAnchor="middle", fontName="PlexI", fontSize=7.0, fillColor=LIGHT_GRAY))

    dashed_seg = stages.get("dashed_after_col")
    for lane, yl, col in ((stages["top_lane"], y_top_lane, ACCENT), (stages["bot_lane"], y_bot_lane, HYP_ACCENT)):
        d.add(String(0, yl + 2, lane["label"].upper(), fontName="PlexM", fontSize=7.5, fillColor=col))
        if lane.get("sub"):
            d.add(String(0, yl - 9, lane["sub"], fontName="PlexR", fontSize=6.8, fillColor=LIGHT_GRAY))
        for i in range(n_cols - 1):
            is_dash = (dashed_seg is not None and i == dashed_seg)
            ln = Line(xs[i], yl, xs[i + 1], yl, strokeColor=col, strokeWidth=1.4 if is_dash else 1.8)
            if is_dash:
                ln.strokeDashArray = [4, 3]
            d.add(ln)
        for i, nd in enumerate(lane["nodes"]):
            x = xs[i]
            solid = bool(nd.get("solid", False))
            d.add(Circle(x, yl, 3.6, fillColor=col if solid else colors.white, strokeColor=col, strokeWidth=1.5))
            if nd.get("top"):
                d.add(String(x, yl + 9, nd["top"], textAnchor="middle", fontName="PlexM" if solid else "PlexR", fontSize=7.5, fillColor=INK))
            if nd.get("bot"):
                d.add(String(x, yl - 14, nd["bot"], textAnchor="middle", fontName="PlexR", fontSize=6.9, fillColor=MUTED))

    d.add(Line(xs[-1], y_top_lane - 4, xs[-1], 122, strokeColor=ACCENT, strokeWidth=1.2))
    d.add(Line(xs[-1], y_bot_lane + 4, xs[-1], 84, strokeColor=HYP_ACCENT, strokeWidth=1.2))

    leg = stages.get("legend", {})
    d.add(Line(0, 16, W, 16, strokeColor=HAIRLINE, strokeWidth=0.6))
    lbl_solid = leg.get("solid", "Proven")
    lbl_hollow = leg.get("hollow", "Historical revisions")
    lbl_dashed = leg.get("dashed", "Archival gap")
    x_cur = 4.0
    d.add(Circle(x_cur, 6, 2.8, fillColor=ACCENT, strokeWidth=0))
    d.add(String(x_cur + 7, 3.5, lbl_solid, fontName="PlexR", fontSize=7.1, fillColor=MUTED))
    x_cur += 7 + pdfmetrics.stringWidth(lbl_solid, "PlexR", 7.1) + 20.0
    d.add(Circle(x_cur, 6, 2.8, fillColor=colors.white, strokeColor=ACCENT, strokeWidth=1.2))
    d.add(String(x_cur + 7, 3.5, lbl_hollow, fontName="PlexR", fontSize=7.1, fillColor=MUTED))
    x_cur += 7 + pdfmetrics.stringWidth(lbl_hollow, "PlexR", 7.1) + 20.0
    d.add(Line(x_cur, 6, x_cur + 18, 6, strokeColor=MUTED, strokeWidth=1.2, strokeDashArray=[3, 2.5]))
    d.add(String(x_cur + 23, 3.5, lbl_dashed, fontName="PlexR", fontSize=7.1, fillColor=MUTED))

    return d


def _fit_text(text: str, font_name: str, base_size: float, max_w: float, min_size: float = 6.8):
    fs = base_size
    while fs > min_size and pdfmetrics.stringWidth(text, font_name, fs) > max_w:
        fs -= 0.25
    t = text
    if pdfmetrics.stringWidth(t, font_name, fs) > max_w:
        while len(t) > 6 and pdfmetrics.stringWidth(t + "…", font_name, fs) > max_w:
            t = t[:-1]
        t = t.rstrip() + "…"
    return t, fs


def make_rail_tree(rows, title: str, legend_ok: str, legend_hyp: str):
    """Collision-free minimalist editorial pedigree rail diagram."""
    row_h = 26
    pad_b = 12
    W = CONTENT_W

    title_w = pdfmetrics.stringWidth(title, "PlexM", 9.4)
    w_ok = pdfmetrics.stringWidth(legend_ok, "PlexR", 7.4)
    w_hyp = pdfmetrics.stringWidth(legend_hyp, "PlexR", 7.4)
    legend_total_w = 10 + w_ok + 16 + 10 + w_hyp
    two_line_hdr = (4 + title_w + 16 + legend_total_w) > (W - 4)
    hdr_h = 40 if two_line_hdr else 28
    H = hdr_h + len(rows) * row_h + pad_b

    d = Drawing(W, H)
    d.add(String(0, H - 13, title, fontName="PlexM", fontSize=9.4, fillColor=INK))
    if two_line_hdr:
        ly_txt = H - 27
        ly_dot = H - 24.3
        x_ok_dot = 4
        d.add(Circle(x_ok_dot, ly_dot, 2.8, fillColor=ACCENT, strokeColor=ACCENT, strokeWidth=1))
        d.add(String(x_ok_dot + 7, ly_txt, legend_ok, fontName="PlexR", fontSize=7.4, fillColor=MUTED))
        x_hyp_dot = x_ok_dot + 7 + w_ok + 16
        d.add(Circle(x_hyp_dot, ly_dot, 2.8, fillColor=colors.white, strokeColor=HYP_ACCENT, strokeWidth=1.3))
        d.add(String(x_hyp_dot + 7, ly_txt, legend_hyp, fontName="PlexR", fontSize=7.4, fillColor=HYP_ACCENT))
        d.add(Line(0, H - 35, W, H - 35, strokeColor=HAIRLINE, strokeWidth=0.5))
    else:
        ly_txt = H - 13
        ly_dot = H - 10.3
        x_hyp_txt = W - w_hyp
        x_hyp_dot = x_hyp_txt - 7
        x_ok_txt = x_hyp_dot - 14 - w_ok
        x_ok_dot = x_ok_txt - 7
        d.add(Circle(x_ok_dot, ly_dot, 2.8, fillColor=ACCENT, strokeColor=ACCENT, strokeWidth=1))
        d.add(String(x_ok_txt, ly_txt, legend_ok, fontName="PlexR", fontSize=7.4, fillColor=MUTED))
        d.add(Circle(x_hyp_dot, ly_dot, 2.8, fillColor=colors.white, strokeColor=HYP_ACCENT, strokeWidth=1.3))
        d.add(String(x_hyp_txt, ly_txt, legend_hyp, fontName="PlexR", fontSize=7.4, fillColor=HYP_ACCENT))
        d.add(Line(0, H - 22, W, H - 22, strokeColor=HAIRLINE, strokeWidth=0.5))

    last_y_by_indent = {}

    for idx, r in enumerate(rows):
        cy = H - hdr_h - (idx * row_h) - 13
        if r.get("section"):
            sec_txt, sec_fs = _fit_text(r["section"].upper(), "PlexM", 7.4, W, min_size=6.6)
            d.add(String(0, cy - 3, sec_txt, fontName="PlexM", fontSize=sec_fs, fillColor=ACCENT))
            d.add(Line(0, cy - 8, W, cy - 8, strokeColor=HAIRLINE, strokeWidth=0.4))
            last_y_by_indent.clear()
            continue

        ind = r.get("indent", 0)
        is_hyp = r.get("status") == "hyp"
        x_gen = 0
        x_node = 30 + ind * 13

        d.add(String(x_gen, cy - 3, r.get("gen", ""), fontName="PlexR", fontSize=7.3, fillColor=LIGHT_GRAY))

        if ind > 0 and (ind - 1) in last_y_by_indent:
            px = 30 + (ind - 1) * 13
            py = last_y_by_indent[ind - 1]
            col = HYP_ACCENT if is_hyp else RULE_STRONG
            dash = [3, 2.5] if is_hyp else None
            l1 = Line(px, py - 4, px, cy, strokeColor=col, strokeWidth=0.95)
            l2 = Line(px, cy, x_node - 4, cy, strokeColor=col, strokeWidth=0.95)
            if dash:
                l1.strokeDashArray = dash
                l2.strokeDashArray = dash
            d.add(l1)
            d.add(l2)

        last_y_by_indent[ind] = cy

        if is_hyp:
            d.add(Circle(x_node, cy, 3.2, fillColor=colors.white, strokeColor=HYP_ACCENT, strokeWidth=1.4))
        else:
            d.add(Circle(x_node, cy, 3.2, fillColor=INK if ind < 2 else ACCENT, strokeColor=INK if ind < 2 else ACCENT, strokeWidth=1))

        right_tag = r.get("years", "")
        tag_w = pdfmetrics.stringWidth(right_tag, "PlexR", 7.5) if right_tag else 0
        tx = x_node + 9
        safe_w = (W - tag_w - (10 if right_tag else 0)) - tx

        name_txt, name_fs = _fit_text(r["name"], "PlexM", 8.6, safe_w, min_size=7.0)
        sub_txt, sub_fs = _fit_text(r.get("sub", ""), "PlexR", 7.6, safe_w, min_size=6.6)

        d.add(String(tx, cy + 1.0, name_txt, fontName="PlexM", fontSize=name_fs, fillColor=HYP_ACCENT if is_hyp else INK))
        d.add(String(tx, cy - 8.8, sub_txt, fontName="PlexR", fontSize=sub_fs, fillColor=MUTED))

        if right_tag:
            d.add(String(W, cy + 0.8, right_tag, fontName="PlexR", fontSize=7.5, fillColor=HYP_ACCENT if is_hyp else LIGHT_GRAY, textAnchor="end"))

    return d


def make_lifespan_chart(items, eras, title: str, min_yr: int, max_yr: int = 2026):
    """Minimal editorial lifespan Gantt chart with optional dashed open-end tails."""
    W = CONTENT_W
    row_h = 19.5
    top_h = 30
    pad_b = 10
    H = top_h + len(items) * row_h + pad_b

    x_left = 132
    x_right = W - 2
    span_w = x_right - x_left
    yr_span = max(1, max_yr - min_yr)

    def sx(yr):
        return x_left + ((yr - min_yr) / yr_span) * span_w

    d = Drawing(W, H)
    d.add(String(0, H - 12, title, fontName="PlexM", fontSize=9.2, fillColor=INK))

    last_era_x = -999
    for yr in sorted(eras):
        if min_yr <= yr <= max_yr:
            ex = sx(yr)
            ln = Line(ex, pad_b - 2, ex, H - top_h + 4, strokeColor=HAIRLINE, strokeWidth=0.55)
            ln.strokeDashArray = [2.5, 2.5]
            d.add(ln)
            if ex - last_era_x >= 24:
                d.add(String(ex, H - top_h + 7, str(yr), fontName="PlexR", fontSize=7.1, fillColor=LIGHT_GRAY, textAnchor="middle"))
                last_era_x = ex

    for idx, it in enumerate(items):
        cy = H - top_h - idx * row_h - 9.5
        is_hyp = it.get("status") == "hyp"
        nm_txt, nm_fs = _fit_text(it["name"], "PlexR", 7.9, x_left - 8, min_size=6.6)
        d.add(String(0, cy - 2.8, nm_txt, fontName="PlexR", fontSize=nm_fs, fillColor=HYP_ACCENT if is_hyp else INK))

        x1 = sx(it["start"])
        x2 = sx(it["end"])
        bw = max(9, x2 - x1)
        fill = HYP_BAR if is_hyp else ACCENT
        stroke = HYP_ACCENT if is_hyp else None
        open_end = it.get("open_end", False)
        d.add(Rect(x1, cy - 3.3, bw, 6.6, rx=3.3, ry=3.3, fillColor=fill, strokeColor=stroke, strokeWidth=0.75 if is_hyp else 0))
        if open_end:
            tail_end = min(x_right - 4, x2 + 14)
            if tail_end > x2 + 2:
                tl = Line(x2 + 1.5, cy, tail_end, cy, strokeColor=HYP_ACCENT if is_hyp else ACCENT, strokeWidth=1.4)
                tl.strokeDashArray = [2.2, 2.2]
                d.add(tl)

        lbl = it.get("label") or (f"{it['start']}–{it['end']}" + (f", {it['tag']}" if it.get("tag") else ""))
        est_w = pdfmetrics.stringWidth(lbl, "PlexR", 7.1)
        lbl_x_start = (x2 + 17) if open_end else (x2 + 5)
        if lbl_x_start + est_w <= x_right + 1:
            d.add(String(lbl_x_start, cy - 2.6, lbl, fontName="PlexR", fontSize=7.1, fillColor=MUTED))
        else:
            d.add(String(x1 - 5, cy - 2.6, lbl, fontName="PlexR", fontSize=7.1, fillColor=MUTED, textAnchor="end"))

    return d


# Public-domain simplified 1991 boundary of Ukraine including Crimea (derived from Natural Earth 50m)
UA_BORDER_LONLAT = [
    (38.21, 47.09), (37.54, 47.07), (36.79, 46.71), (35.83, 46.62), (35.40, 46.38),
    (35.13, 46.13), (35.02, 45.70), (35.46, 45.32), (36.58, 45.39), (36.39, 45.07),
    (35.47, 45.10), (35.09, 44.80), (34.72, 44.81), (34.07, 44.42), (33.76, 44.40),
    (33.45, 44.55), (33.56, 45.10), (32.51, 45.40), (33.66, 45.95), (33.59, 46.10),
    (32.48, 46.08), (31.83, 46.28), (32.15, 46.50), (31.53, 46.66), (30.80, 46.55),
    (30.22, 45.87), (29.63, 45.72), (29.71, 45.26), (29.40, 45.42), (28.76, 45.23),
    (28.21, 45.45), (28.50, 45.52), (28.49, 45.67), (28.95, 46.05), (28.96, 46.46),
    (30.13, 46.42), (29.92, 46.54), (29.88, 46.83), (29.57, 46.96), (29.54, 47.27),
    (29.13, 47.49), (29.13, 47.96), (27.55, 48.48), (26.85, 48.39), (26.31, 48.20),
    (26.16, 47.99), (24.89, 47.72), (24.48, 47.95), (23.14, 48.09), (22.88, 47.95),
    (22.13, 48.41), (22.14, 48.57), (22.54, 49.07), (22.84, 49.04), (22.71, 49.17),
    (22.71, 49.61), (24.09, 50.53), (23.98, 50.79), (24.10, 50.87), (23.66, 51.31),
    (23.61, 51.61), (23.98, 51.59), (24.36, 51.87), (25.93, 51.91), (27.14, 51.75),
    (27.70, 51.48), (28.18, 51.61), (28.73, 51.43), (29.10, 51.63), (29.35, 51.38),
    (30.16, 51.48), (30.54, 51.27), (30.58, 51.69), (30.98, 52.05), (32.12, 52.05),
    (32.44, 52.31), (33.74, 52.34), (34.40, 51.78), (34.12, 51.68), (34.21, 51.26),
    (35.06, 51.20), (35.31, 51.04), (35.41, 50.54), (35.59, 50.37), (36.12, 50.41),
    (36.62, 50.21), (37.42, 50.41), (38.05, 49.92), (38.26, 50.05), (40.08, 49.58),
    (40.11, 49.25), (39.69, 49.01), (40.00, 48.82), (39.79, 48.81), (39.64, 48.59),
    (39.84, 48.54), (39.96, 48.27), (39.78, 47.89), (38.90, 47.86), (38.37, 47.61),
]

DNIPRO_LONLAT = [
    (30.62, 51.65), (30.50, 51.05), (30.52, 50.45), (30.95, 50.05), (31.48, 49.75),
    (32.06, 49.44), (32.78, 49.18), (33.41, 49.07), (34.22, 48.82), (35.05, 48.46),
    (35.15, 47.84), (34.42, 47.56), (33.88, 47.18), (33.48, 46.81), (32.61, 46.63),
    (32.22, 46.52),
]


def _make_bbox_projector(
    W: float, H: float, min_lon: float, max_lon: float, min_lat: float, max_lat: float,
    pad_left=16.0, pad_right=16.0, pad_top=33.0, pad_bottom=14.0,
):
    mid_lat = max(-75.0, min(75.0, (min_lat + max_lat) / 2.0))
    cos_lat = max(0.2, math.cos(math.radians(mid_lat)))
    geo_w = max(1e-4, (max_lon - min_lon) * cos_lat)
    geo_h = max(1e-4, max_lat - min_lat)
    avail_w = W - pad_left - pad_right
    avail_h = H - pad_top - pad_bottom
    scale = min(avail_w / geo_w, avail_h / geo_h)
    draw_w = geo_w * scale
    draw_h = geo_h * scale
    off_x = pad_left + (avail_w - draw_w) / 2.0
    off_y = pad_bottom + (avail_h - draw_h) / 2.0

    def proj(lon: float, lat: float):
        return off_x + (lon - min_lon) * cos_lat * scale, off_y + (lat - min_lat) * scale

    return proj


def _make_ua_projector(W: float, H: float, pad_left=16.0, pad_right=16.0, pad_top=33.0, pad_bottom=14.0):
    return _make_bbox_projector(W, H, 22.10, 40.15, 44.35, 52.38, pad_left, pad_right, pad_top, pad_bottom)


def _nice_grid_step(span: float) -> float:
    for step in (0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 15.0, 20.0, 30.0):
        if span / step <= 6.5:
            return step
    return 45.0


def _fmt_coord(val: float, pos_hem: str, neg_hem: str) -> str:
    hem = pos_hem if val >= 0 else neg_hem
    av = abs(val)
    return f"{int(av)}°{hem}" if abs(av - round(av)) < 1e-6 else f"{av:.1f}°{hem}"


def _normalize_polygons(border_lonlat):
    if not border_lonlat:
        return []
    first = border_lonlat[0]
    if isinstance(first, (tuple, list)) and len(first) == 2 and isinstance(first[0], (int, float)):
        return [border_lonlat]
    return list(border_lonlat)


def _clip_polygon_rect(pts: list[tuple[float, float]], xmin: float, ymin: float, xmax: float, ymax: float) -> list[tuple[float, float]]:
    """Sutherland-Hodgman 2D polygon clipper against an axis-aligned rectangle."""
    def _clip_edge(poly, inside_fn, intersect_fn):
        if not poly:
            return []
        out = []
        prev = poly[-1]
        prev_in = inside_fn(prev)
        for curr in poly:
            curr_in = inside_fn(curr)
            if curr_in:
                if not prev_in:
                    out.append(intersect_fn(prev, curr))
                out.append(curr)
            elif prev_in:
                out.append(intersect_fn(prev, curr))
            prev, prev_in = curr, curr_in
        return out

    def _ix(p1, p2, x):
        dx = p2[0] - p1[0]
        t = (x - p1[0]) / dx if abs(dx) > 1e-9 else 0.0
        return (x, p1[1] + t * (p2[1] - p1[1]))

    def _iy(p1, p2, y):
        dy = p2[1] - p1[1]
        t = (y - p1[1]) / dy if abs(dy) > 1e-9 else 0.0
        return (p1[0] + t * (p2[0] - p1[0]), y)

    poly = _clip_edge(pts, lambda p: p[0] >= xmin, lambda a, b: _ix(a, b, xmin))
    poly = _clip_edge(poly, lambda p: p[0] <= xmax, lambda a, b: _ix(a, b, xmax))
    poly = _clip_edge(poly, lambda p: p[1] >= ymin, lambda a, b: _iy(a, b, ymin))
    poly = _clip_edge(poly, lambda p: p[1] <= ymax, lambda a, b: _iy(a, b, ymax))
    return poly


def _pins_inside_ukraine(pins, ref_city=None) -> bool:
    coords = [(p["lon"], p["lat"]) for p in pins if "lon" in p and "lat" in p]
    if ref_city and "lon" in ref_city and "lat" in ref_city:
        coords.append((ref_city["lon"], ref_city["lat"]))
    if not coords:
        return True
    return all(21.5 <= lon <= 41.0 and 44.0 <= lat <= 53.0 for lon, lat in coords)


def make_migration_map(
    pins,
    routes,
    title: str,
    subtitle: str,
    map_caption: str,
    ref_city=None,
    inset=None,
    height: float = 228.0,
    region: str = None,
    border_lonlat=None,
    rivers_lonlat=None,
):
    """Minimalist vector migration map supporting Ukraine outline, global graticules, or custom polygons."""
    W = CONTENT_W
    H = height
    d = Drawing(W, H)

    d.add(Rect(0, 0, W, H, rx=6, ry=6, fillColor=SURFACE_MAP, strokeColor=HAIRLINE, strokeWidth=0.55))
    d.add(String(12, H - 15, title, fontName="PlexM", fontSize=9.0, fillColor=INK))
    d.add(String(12, H - 25.5, subtitle, fontName="PlexR", fontSize=7.4, fillColor=MUTED))

    custom_polys = _normalize_polygons(border_lonlat)
    use_ukraine = (not custom_polys) and (
        region == "ukraine" or (region is None and _pins_inside_ukraine(pins, ref_city))
    )

    if use_ukraine:
        proj = _make_ua_projector(W, H)
        ua_pts = []
        for lon, lat in UA_BORDER_LONLAT:
            px, py = proj(lon, lat)
            ua_pts.extend([px, py])
        d.add(Polygon(ua_pts, fillColor=colors.white, strokeColor=RULE_STRONG, strokeWidth=0.85))

        dnipro_pts = []
        for lon, lat in DNIPRO_LONLAT:
            px, py = proj(lon, lat)
            dnipro_pts.extend([px, py])
        d.add(PolyLine(dnipro_pts, strokeColor=HAIRLINE, strokeWidth=0.9))
    else:
        all_pts = [(p["lon"], p["lat"]) for p in pins if "lon" in p and "lat" in p]
        if ref_city and "lon" in ref_city and "lat" in ref_city:
            all_pts.append((ref_city["lon"], ref_city["lat"]))
        for poly in custom_polys:
            all_pts.extend(poly)
        if not all_pts:
            all_pts = [(0.0, 45.0), (10.0, 52.0)]
        lons = [pt[0] for pt in all_pts]
        lats = [pt[1] for pt in all_pts]
        lon_span = max(1.2, max(lons) - min(lons))
        lat_span = max(0.8, max(lats) - min(lats))
        pad_lon = lon_span * (0.08 if custom_polys else 0.24)
        pad_lat = lat_span * (0.08 if custom_polys else 0.24)
        min_lon, max_lon = min(lons) - pad_lon, max(lons) + pad_lon
        min_lat, max_lat = max(-80.0, min(lats) - pad_lat), min(80.0, max(lats) + pad_lat)

        frame_l, frame_r, frame_t, frame_b = 16.0, 16.0, 34.0, 20.0
        proj = _make_bbox_projector(W, H, min_lon, max_lon, min_lat, max_lat, frame_l, frame_r, frame_t, frame_b)

        if custom_polys:
            for poly in custom_polys:
                pts = []
                for lon, lat in poly:
                    px, py = proj(lon, lat)
                    pts.extend([px, py])
                if len(pts) >= 6:
                    d.add(Polygon(pts, fillColor=colors.white, strokeColor=RULE_STRONG, strokeWidth=0.85))
            for river in (rivers_lonlat or []):
                rpts = []
                for lon, lat in river:
                    px, py = proj(lon, lat)
                    rpts.extend([px, py])
                if len(rpts) >= 4:
                    d.add(PolyLine(rpts, strokeColor=HAIRLINE, strokeWidth=0.9))
        else:
            x0, y0 = frame_l, frame_b
            fw, fh = W - frame_l - frame_r, H - frame_t - frame_b
            # Ocean backdrop inside map frame + clipped offline Natural Earth 110m coastlines
            d.add(Rect(x0, y0, fw, fh, rx=3, ry=3, fillColor=SURFACE_MAP, strokeColor=HAIRLINE, strokeWidth=0.6))
            for land_poly in WORLD_LAND_LONLAT:
                projected = [proj(lon, lat) for lon, lat in land_poly]
                clipped = _clip_polygon_rect(projected, x0, y0, x0 + fw, y0 + fh)
                if len(clipped) >= 3:
                    flat = []
                    for px, py in clipped:
                        flat.extend([px, py])
                    d.add(Polygon(flat, fillColor=colors.white, strokeColor=RULE_STRONG, strokeWidth=0.55))
            lon_step = _nice_grid_step(max_lon - min_lon)
            lat_step = _nice_grid_step(max_lat - min_lat)
            glon = math.ceil(min_lon / lon_step) * lon_step
            while glon < max_lon:
                gx, _ = proj(glon, min_lat)
                if x0 + 8 < gx < x0 + fw - 8:
                    ln = Line(gx, y0, gx, y0 + fh, strokeColor=HAIRLINE, strokeWidth=0.45)
                    ln.strokeDashArray = [2, 3]
                    d.add(ln)
                    d.add(String(gx, y0 - 7.5, _fmt_coord(glon, "E", "W"), fontName="PlexR", fontSize=5.8, fillColor=LIGHT_GRAY, textAnchor="middle"))
                glon += lon_step
            glat = math.ceil(min_lat / lat_step) * lat_step
            while glat < max_lat:
                _, gy = proj(min_lon, glat)
                if y0 + 8 < gy < y0 + fh - 8:
                    ln = Line(x0, gy, x0 + fw, gy, strokeColor=HAIRLINE, strokeWidth=0.45)
                    ln.strokeDashArray = [2, 3]
                    d.add(ln)
                    d.add(String(x0 + 3, gy + 2, _fmt_coord(glat, "N", "S"), fontName="PlexR", fontSize=5.8, fillColor=LIGHT_GRAY))
                glat += lat_step
            # Crisp border overlay on top of clipped land polygons
            d.add(Rect(x0, y0, fw, fh, rx=3, ry=3, fillColor=None, strokeColor=HAIRLINE, strokeWidth=0.6))

    if ref_city:
        rx, ry = proj(ref_city["lon"], ref_city["lat"])
        d.add(Circle(rx, ry, 1.8, fillColor=RULE_STRONG, strokeColor=colors.white, strokeWidth=0.6))
        d.add(String(
            rx + ref_city.get("dx", 4.5),
            ry + ref_city.get("dy", -2.2),
            ref_city["label"],
            fontName="PlexR",
            fontSize=6.5,
            fillColor=LIGHT_GRAY,
            textAnchor=ref_city.get("anchor", "start"),
        ))

    if map_caption:
        d.add(String(W - 12, H - 15, map_caption, fontName="PlexR", fontSize=6.6, fillColor=LIGHT_GRAY, textAnchor="end"))

    scale_x = W / 470.55
    pin_map = {}
    for p in pins:
        cp = dict(p)
        if "lon" in p and "lat" in p:
            sx, sy = proj(p["lon"], p["lat"])
            cp["sx"], cp["sy"] = sx, sy
        else:
            cp["sx"], cp["sy"] = p["x"] * scale_x, p["y"]
        pin_map[p["id"]] = cp

    for rt in routes:
        p1 = pin_map[rt["from_id"]]
        p2 = pin_map[rt["to_id"]]
        col = HYP_ACCENT if rt.get("dashed") else ACCENT
        mx = (p1["sx"] + p2["sx"]) / 2.0 + rt.get("curve_dx", 0)
        my = (p1["sy"] + p2["sy"]) / 2.0 + rt.get("curve_dy", 18)
        path = RLPath(fillColor=None, strokeColor=col, strokeWidth=1.45)
        if rt.get("dashed"):
            path.strokeDashArray = [3.8, 3.0]
        steps = 28
        for s in range(steps + 1):
            t = s / steps
            bx = (1 - t) ** 2 * p1["sx"] + 2 * (1 - t) * t * mx + t ** 2 * p2["sx"]
            by = (1 - t) ** 2 * p1["sy"] + 2 * (1 - t) * t * my + t ** 2 * p2["sy"]
            if s == 0:
                path.moveTo(bx, by)
            else:
                path.lineTo(bx, by)
        d.add(path)

    if inset:
        bx, by = inset.get("x", 12), inset.get("y", 11)
        bw, bh = inset.get("w", 156), inset.get("h", 64)
        d.add(Rect(bx, by, bw, bh, rx=4, ry=4, fillColor=colors.white, strokeColor=HAIRLINE, strokeWidth=0.75))
        if inset.get("title"):
            d.add(String(bx + 7, by + bh - 10.5, inset["title"].upper(), fontName="PlexM", fontSize=6.3, fillColor=MUTED))
        ipins = {}
        for ip in inset.get("pins", []):
            ipins[ip["id"]] = (bx + ip["rx"] * bw, by + ip["ry"] * bh, ip)
        for irt in inset.get("routes", []):
            x1, y1, _ = ipins[irt["from_id"]]
            x2, y2, _ = ipins[irt["to_id"]]
            col = HYP_ACCENT if irt.get("dashed") else ACCENT
            ln = Line(x1, y1, x2, y2, strokeColor=col, strokeWidth=1.2)
            if irt.get("dashed"):
                ln.strokeDashArray = [3.0, 2.2]
            d.add(ln)
        for _, (ix, iy, ip) in ipins.items():
            col = HYP_ACCENT if ip.get("hyp") else ACCENT
            if ip.get("dest"):
                d.add(Circle(ix, iy, 3.3, fillColor=col, strokeColor=colors.white, strokeWidth=1.0))
            else:
                d.add(Circle(ix, iy, 2.9, fillColor=colors.white, strokeColor=col, strokeWidth=1.3))
            lx, ly = ix + ip.get("dx", 0), iy + ip.get("dy", 7)
            anc = ip.get("anchor", "middle")
            d.add(String(lx, ly, ip["label"], fontName="PlexM", fontSize=6.8, fillColor=HYP_ACCENT if ip.get("hyp") else INK, textAnchor=anc))
            if ip.get("years"):
                d.add(String(lx, ly - 7.8, ip["years"], fontName="PlexR", fontSize=6.0, fillColor=MUTED, textAnchor=anc))

    for _, p in pin_map.items():
        col = HYP_ACCENT if p.get("hyp") else ACCENT
        # Optional geographic uncertainty halo (dashed Glacial Ice circle for province/gubernia-level origins)
        unc_km = p.get("uncertainty_km")
        if unc_km or p.get("approx"):
            r_pt = 16.0
            if unc_km and "lon" in p and "lat" in p:
                d_lat = float(unc_km) / 111.0
                _, sy_off = proj(p["lon"], p["lat"] + d_lat)
                r_pt = max(9.0, min(34.0, abs(sy_off - p["sy"])))
            halo = Circle(p["sx"], p["sy"], r_pt, fillColor=HYP_BG, strokeColor=HYP_ACCENT, strokeWidth=0.75)
            halo.strokeDashArray = [2.6, 2.2]
            d.add(halo)
        if p.get("dest", False):
            d.add(Circle(p["sx"], p["sy"], 4.2, fillColor=col, strokeColor=colors.white, strokeWidth=1.3))
        else:
            d.add(Circle(p["sx"], p["sy"], 3.6, fillColor=colors.white, strokeColor=col, strokeWidth=1.55))

        if p.get("leader"):
            d.add(Line(p["sx"], p["sy"], p["sx"] + p.get("dx", 0), p["sy"] + p.get("dy", 10) - 2, strokeColor=RULE_STRONG, strokeWidth=0.6))

        lx, ly = p["sx"] + p.get("dx", 0), p["sy"] + p.get("dy", 10)
        anc = p.get("anchor", "middle")
        d.add(String(lx, ly, p["label"], fontName="PlexM", fontSize=7.6, fillColor=HYP_ACCENT if p.get("hyp") else INK, textAnchor=anc))
        if p.get("years"):
            d.add(String(lx, ly - 8.8, p["years"], fontName="PlexR", fontSize=6.7, fillColor=MUTED, textAnchor=anc))

    return d
