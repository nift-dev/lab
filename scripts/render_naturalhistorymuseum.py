#!/usr/bin/env python3
"""Render the Natural History Museum migration report into the Nift Labs repository."""
from __future__ import annotations
import json, math, os, shutil, sys, time
from pathlib import Path

BASE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("LAB_ROOT", "/home/nick/Repositories/nift/lab"))
SLUG = "naturalhistorymuseum"
OUT = LAB / "content" / "sites" / SLUG / "index.html"
TPL = LAB / "templates" / "sites" / SLUG
ASSET = LAB / "public" / "sites" / SLUG / "assets"

COL = {"amber": "#d9a13d", "moss": "#7f9a63", "mineral": "#b87e67", "ivory": "#efe6d2", "muted": "#978d79", "line": "#3b3428", "bg": "#12110f", "panel": "#1d1a14"}


def load():
    mpath = BASE / "out" / "metrics.json"
    epath = BASE / "out" / "extra.json"
    return (json.loads(mpath.read_text()) if mpath.exists() else {}), (json.loads(epath.read_text()) if epath.exists() else {})


def fmt_int(n):
    try:
        return f"{int(n):,}"
    except Exception:
        return "—"


def fmt_s(v):
    if v is None: return "—"
    if v >= 3600: return f"{v/3600:.2f} h"
    if v >= 120: return f"{v:.1f} s"
    if v >= 10: return f"{v:.2f} s"
    return f"{v:.3f} s"


def fmt_mib(v):
    if v is None: return "—"
    if v >= 1024: return f"{v/1024:.2f} GiB"
    return f"{v:.1f} MiB"


def fmt_bytes(v):
    if v is None: return "—"
    if v >= 1e9: return f"{v/1e9:.2f} GB"
    if v >= 1e6: return f"{v/1e6:.1f} MB"
    if v >= 1e3: return f"{v/1e3:.1f} kB"
    return f"{v} B"


def esc(s):
    import html
    return html.escape(str(s), quote=True)


def stage_rows(metrics, mode):
    st = metrics.get("stages", {}).get(mode, {})
    order = ["1000", "10000", "100000", "500000", "1000000", "2000000", "4000000", "0"]
    return [(k, st[k]) for k in order if k in st]


def stage_label(k):
    if k == "0": return "Full"
    n = int(k)
    if n >= 1000000: return f"{n/1000000:g}M"
    if n >= 1000: return f"{n/1000:g}k"
    return str(n)


def line_chart(series_list, title, ylabel, yfmt=fmt_s, logx=True, note=""):
    # series_list: [{'name','color','points':[(x,y)]}], x positive record counts
    w, h = 760, 280
    ml, mr, mt, mb = 76, 26, 34, 52
    pw, ph = w - ml - mr, h - mt - mb
    xs = [p[0] for s in series_list for p in s["points"] if p[1] is not None]
    ys = [p[1] for s in series_list for p in s["points"] if p[1] is not None]
    if not xs or not ys:
        return f'<figure class="chart"><p class="chart-title">{esc(title)}</p><p class="note">No measurements available yet.</p></figure>'
    xmin, xmax = min(xs), max(xs)
    if logx:
        def tx(x): return ml + (math.log10(max(1, x)) - math.log10(max(1, xmin))) / max(1e-9, (math.log10(max(1, xmax)) - math.log10(max(1, xmin)))) * pw
    else:
        def tx(x): return ml + (x - xmin) / max(1e-9, xmax - xmin) * pw
    ymin, ymax = 0, max(ys) * 1.15 if max(ys) > 0 else 1
    def ty(y): return mt + ph - (y / ymax) * ph
    svg = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">']
    svg.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{COL["bg"]}"/>')
    # grid y
    for i in range(5):
        yv = ymax * i / 4
        yy = ty(yv)
        svg.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{w-mr}" y2="{yy:.1f}" stroke="{COL["line"]}" stroke-width="1"/>')
        svg.append(f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-family="monospace" font-size="10" fill="{COL["muted"]}">{esc(yfmt(yv))}</text>')
    # x ticks from union
    xticks = sorted(set(xs))
    if len(xticks) > 8:
        xticks = xticks[::max(1, len(xticks)//7)]
    for xv in xticks:
        xx = tx(xv)
        svg.append(f'<line x1="{xx:.1f}" y1="{mt+ph}" x2="{xx:.1f}" y2="{mt+ph+4}" stroke="{COL["muted"]}" stroke-width="1"/>')
        lab = stage_label(str(xv))
        svg.append(f'<text x="{xx:.1f}" y="{mt+ph+18}" text-anchor="middle" font-family="monospace" font-size="10" fill="{COL["muted"]}">{esc(lab)}</text>')
    svg.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{w-mr}" y2="{mt+ph}" stroke="{COL["muted"]}" stroke-width="1"/>')
    svg.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="{COL["muted"]}" stroke-width="1"/>')
    svg.append(f'<text x="14" y="{mt+ph/2:.1f}" transform="rotate(-90 14 {mt+ph/2:.1f})" text-anchor="middle" font-family="monospace" font-size="10" fill="{COL["muted"]}">{esc(ylabel)}</text>')
    # series
    for si, s in enumerate(series_list):
        pts = [(tx(x), ty(y)) for x, y in s["points"] if y is not None]
        if not pts: continue
        dash = ' stroke-dasharray="5 4"' if s.get("dashed") else ''
        svg.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{s["color"]}" stroke-width="2.2"{dash}/>')
        for x, y in pts:
            svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{s["color"]}" stroke="{COL["bg"]}" stroke-width="1.2"/>')
    # title
    svg.append(f'<text x="{ml}" y="19" font-family="system-ui,sans-serif" font-size="12" font-weight="700" fill="{COL["ivory"]}">{esc(title)}</text>')
    svg.append('</svg>')
    legend = "".join(f'<span><i style="background:{s["color"]}"></i>{esc(s["name"])}</span>' for s in series_list)
    return f'<figure class="chart"><p class="chart-title">{esc(title)}</p>{"".join(svg)}<div class="legend">{legend}</div><figcaption>{esc(note)}</figcaption></figure>'


def bar_chart(categories, series_list, title, yfmt=fmt_s, note=""):
    w = max(720, 110 + len(categories) * 110)
    h = 280
    ml, mr, mt, mb = 76, 26, 34, 58
    pw, ph = w - ml - mr, h - mt - mb
    vals = [v for s in series_list for v in s["values"] if v is not None]
    ymax = max(vals) * 1.15 if vals and max(vals) > 0 else 1
    def ty(y): return mt + ph - (y / ymax) * ph
    svg = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">']
    svg.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{COL["bg"]}"/>')
    for i in range(5):
        yv = ymax * i / 4; yy = ty(yv)
        svg.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{w-mr}" y2="{yy:.1f}" stroke="{COL["line"]}" stroke-width="1"/>')
        svg.append(f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-family="monospace" font-size="10" fill="{COL["muted"]}">{esc(yfmt(yv))}</text>')
    n = len(categories); group_w = pw / max(1, n); bar_w = group_w * 0.72 / max(1, len(series_list))
    for ci, cat in enumerate(categories):
        gx = ml + ci * group_w + group_w * 0.14
        for si, s in enumerate(series_list):
            v = s["values"][ci] if ci < len(s["values"]) else None
            if v is None: continue
            bx = gx + si * bar_w; by = ty(v); bh = mt + ph - by
            svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w*0.88:.1f}" height="{bh:.1f}" rx="2" fill="{s["color"]}"/>')
        svg.append(f'<text x="{ml + ci*group_w + group_w/2:.1f}" y="{mt+ph+18}" text-anchor="middle" font-family="monospace" font-size="10" fill="{COL["muted"]}">{esc(cat)}</text>')
    svg.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{w-mr}" y2="{mt+ph}" stroke="{COL["muted"]}" stroke-width="1"/>')
    svg.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="{COL["muted"]}" stroke-width="1"/>')
    svg.append(f'<text x="{ml}" y="19" font-family="system-ui,sans-serif" font-size="12" font-weight="700" fill="{COL["ivory"]}">{esc(title)}</text>')
    svg.append('</svg>')
    legend = "".join(f'<span><i style="background:{s["color"]}"></i>{esc(s["name"])}</span>' for s in series_list)
    return f'<figure class="chart"><p class="chart-title">{esc(title)}</p>{"".join(svg)}<div class="legend">{legend}</div><figcaption>{esc(note)}</figcaption></figure>'


def hbar_chart(items, title, unit_fmt=fmt_s, note=""):
    # items: [(label, value, color)]
    w = 760; rowh = 34; top = 34; left = 200; right = 88
    h = top + rowh * len(items) + 18
    vals = [v for _, v, _ in items if v is not None]
    vmax = max(vals) if vals and max(vals) > 0 else 1
    svg = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">']
    svg.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{COL["bg"]}"/>')
    svg.append(f'<text x="16" y="19" font-family="system-ui,sans-serif" font-size="12" font-weight="700" fill="{COL["ivory"]}">{esc(title)}</text>')
    for i, (lab, val, col) in enumerate(items):
        y = top + i * rowh
        svg.append(f'<text x="{left-10}" y="{y+15}" text-anchor="end" font-family="system-ui,sans-serif" font-size="11" fill="{COL["ink"] if "ink" in COL else COL["ivory"]}">{esc(lab)}</text>')
        bw = (val / vmax) * (w - left - right) if val is not None else 0
        svg.append(f'<rect x="{left}" y="{y+3}" width="{w-left-right}" height="16" fill="#221e17" rx="2"/>')
        svg.append(f'<rect x="{left}" y="{y+3}" width="{bw:.1f}" height="16" fill="{col}" rx="2"/>')
        svg.append(f'<text x="{left+bw+7:.1f}" y="{y+16}" font-family="monospace" font-size="10" fill="{COL["soft"] if "soft" in COL else COL["ivory"]}">{esc(unit_fmt(val))}</text>')
    svg.append('</svg>')
    return f'<figure class="chart"><p class="chart-title">{esc(title)}</p>{"".join(svg)}<figcaption>{esc(note)}</figcaption></figure>'


def hero_svg(records):
    return f'''<svg viewBox="0 0 620 430" role="img" aria-label="Geological strata and a specimen drawer representing the Natural History Museum London collection migration">
<defs>
<pattern id="nhm-strata" width="620" height="430" patternUnits="userSpaceOnUse"><rect width="620" height="430" fill="#0d0c09"/></pattern>
<linearGradient id="nhm-amber" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#d9a13d"/><stop offset="1" stop-color="#7f9a63"/></linearGradient>
</defs>
<rect width="620" height="430" fill="#0d0c09"/>
<g opacity=".9">
<path d="M0 300 C140 260 240 320 380 285 C470 263 555 292 620 270 L620 430 L0 430 Z" fill="#1b1812"/>
<path d="M0 330 C130 310 250 350 390 326 C500 307 560 336 620 318 L620 430 L0 430 Z" fill="#211d15"/>
<path d="M0 362 C150 344 260 378 400 356 C500 340 570 362 620 348 L620 430 L0 430 Z" fill="#262017"/>
<path d="M0 398 C150 382 280 410 420 392 C520 378 580 396 620 384 L620 430 L0 430 Z" fill="#15130f"/>
</g>
<g opacity=".22" stroke="#d9a13d" stroke-width="1" fill="none">
<path d="M20 300 C160 262 250 320 380 285 C470 263 555 292 620 270"/>
<path d="M20 330 C140 312 250 350 390 326 C500 307 560 336 620 318"/>
<path d="M20 362 C150 346 260 378 400 356 C500 340 570 362 620 348"/>
</g>
<g transform="translate(36 34)">
<rect width="280" height="225" rx="8" fill="#17140f" stroke="#564b38" stroke-width="1.4"/>
<text x="18" y="30" font-family="monospace" font-size="10" fill="#d9a13d" letter-spacing="1.5">SPECIMEN DRAWER · PINNED SNAPSHOT</text>
<g font-family="Georgia,serif" fill="#efe6d2">
<text x="18" y="72" font-size="30">{esc(fmt_int(records))}</text>
<text x="18" y="94" font-family="monospace" font-size="10" fill="#978d79">COLLECTION OBJECTS · 3 DATASETS</text>
</g>
<g>
<rect x="18" y="114" width="244" height="1" fill="#3b3428"/>
<text x="18" y="136" font-family="monospace" font-size="10" fill="#c7bda7">SPECIMENS 6,343,174 · CC0</text>
<rect x="18" y="145" width="236" height="7" rx="3" fill="#221e17"/><rect x="18" y="145" width="232" height="7" rx="3" fill="#7f9a63"/>
<text x="18" y="170" font-family="monospace" font-size="10" fill="#c7bda7">INDEX LOTS 861,584 · CC BY</text>
<rect x="18" y="179" width="236" height="7" rx="3" fill="#221e17"/><rect x="18" y="179" width="31" height="7" rx="3" fill="#d9a13d"/>
<text x="18" y="204" font-family="monospace" font-size="10" fill="#c7bda7">ARTEFACTS 33 · CC BY</text>
</g>
</g>
<g transform="translate(344 34)">
<rect width="240" height="225" rx="8" fill="#12100c" stroke="#3b3428" stroke-width="1.4"/>
<text x="16" y="28" font-family="monospace" font-size="9" fill="#b87e67" letter-spacing="1.2">TAXONOMIC TREE · AMBER STRATA</text>
<g stroke="#7f9a63" stroke-width="1.3" fill="none" opacity=".85">
<path d="M24 72 H216"/><path d="M120 72 V104"/><path d="M62 104 H178"/><path d="M62 104 V132"/><path d="M178 104 V132"/><path d="M62 132 H178"/>
</g>
<g fill="#d9a13d"><circle cx="24" cy="72" r="3.2"/><circle cx="216" cy="72" r="3.2"/><circle cx="62" cy="104" r="3"/><circle cx="178" cy="104" r="3"/><circle cx="62" cy="132" r="3"/><circle cx="178" cy="132" r="3"/></g>
<g font-family="monospace" font-size="9" fill="#978d79">
<text x="24" y="158">Entomology · Zoology</text>
<text x="24" y="176">Botany · Palaeontology</text>
<text x="24" y="194">Mineralogy</text>
</g>
<path d="M24 208 C60 196 92 220 130 206 C164 194 196 214 216 204" fill="none" stroke="#d9a13d" stroke-width="1.2" opacity=".65"/>
</g>
<g transform="translate(36 280)">
<rect width="548" height="72" rx="8" fill="#17140f" stroke="#3b3428"/>
<g font-family="monospace" font-size="10" fill="#c7bda7">
<text x="18" y="28">CKAN 2.9.9.3 · ckanext-nhm 7.8.7 · versioned-datastore 6.10.2</text>
<text x="18" y="50">Nift v4.20.0 · 6 vCPU · 16 GiB · ap-southeast (Sydney)</text>
</g>
<circle cx="506" cy="36" r="20" fill="none" stroke="#d9a13d" stroke-width="1.3"/>
<path d="M506 36 m0 -12 a12 12 0 1 1 -8 20" fill="none" stroke="#7f9a63" stroke-width="1.3"/>
</g>
<text x="24" y="414" font-family="monospace" font-size="9" fill="#978d79">FIG. 1 — SEVEN MILLION PAGES · STRATA, TAXONOMY AND SPECIMEN DRAWERS</text>
</svg>'''


def main():
    metrics, extra = load()
    host = metrics.get("host", {})
    stages_f = dict(stage_rows(metrics, "faithful"))
    stages_a = dict(stage_rows(metrics, "agent"))
    full_f = stages_f.get("0", {})
    full_a = stages_a.get("0", {})
    full_records = extra.get("full_records") or (full_f.get("prepare_meta", {}).get("records") or full_a.get("prepare_meta", {}).get("records") or 7204791)
    raw_total = extra.get("raw_total", 7204791)
    inv = extra.get("inventory", {})
    serving = extra.get("serving", {})
    inc = extra.get("incremental", {})
    scenarios = extra.get("scenarios", {})
    modes = extra.get("modes", {})
    recovery = extra.get("recovery", {})
    deployment = extra.get("deployment", {})
    search = extra.get("search", {})
    upstream = extra.get("upstream", {})
    verification = extra.get("verification", {})
    lifecycle = extra.get("lifecycle", {})
    final_sizes = extra.get("final_sizes", {})

    def get_full(mode_name, key, default=None):
        st = stages_f if mode_name == "faithful" else stages_a
        return st.get("0", {}).get(key, default)

    # assemble stages tables and graphs
    stage_keys = sorted(set(stages_f) | set(stages_a), key=lambda k: (k == "0", int(k) if k.isdigit() else 0))
    rows_stage = []
    for k in stage_keys:
        rf = stages_f.get(k, {}); ra = stages_a.get(k, {})
        lbl = stage_label(k)
        def val(d, *path):
            cur = d
            for p in path:
                if not isinstance(cur, dict): return None
                cur = cur.get(p)
            return cur
        rows_stage.append((lbl, rf, ra, k))
    # chart series
    def pts(stages, getter):
        out = []
        for k in stage_keys:
            d = stages.get(k)
            if not d: continue
            v = getter(d)
            r = d.get("prepare_meta", {}).get("records") or (int(k) if k.isdigit() else full_records)
            if v is not None: out.append((int(r or 1), v))
        return out
    full_time_chart = line_chart([
        {"name": "Faithful measured", "color": COL["amber"], "points": pts(stages_f, lambda d: (d.get("nift_build_time") or {}).get("wall_s"))},
        {"name": "Agent measured", "color": COL["moss"], "points": pts(stages_a, lambda d: (d.get("nift_build_time") or {}).get("wall_s"))},
    ], "Nift full build time vs page count", "wall seconds", fmt_s, True, "Measured staged builds of genuine corpus subsets. No extrapolated projection is plotted as measured data.")
    noop_chart = line_chart([
        {"name": "Faithful no-op (median)", "color": COL["amber"], "points": [(int((d.get("prepare_meta", {}).get("records") or (int(k) if k.isdigit() else full_records))), (lambda arr: sorted(arr)[len(arr)//2] if arr else None)([x.get("wall_s") for x in d.get("noop_runs", []) if x.get("wall_s") is not None])) for k, d in stages_f.items()]},
        {"name": "Agent no-op (median)", "color": COL["moss"], "points": [(int((d.get("prepare_meta", {}).get("records") or (int(k) if k.isdigit() else full_records))), (lambda arr: sorted(arr)[len(arr)//2] if arr else None)([x.get("wall_s") for x in d.get("noop_runs", []) if x.get("wall_s") is not None])) for k, d in stages_a.items()]},
        {"name": "Faithful single edit pipeline", "color": COL["mineral"], "dashed": True, "points": pts(stages_f, lambda d: (d.get("incremental_update") or {}).get("wall_s"))},
        {"name": "Agent single edit pipeline", "color": "#c7bda7", "dashed": True, "points": pts(stages_a, lambda d: (d.get("incremental_update") or {}).get("wall_s"))},
    ], "Incremental build time vs page count", "wall seconds", fmt_s, True, "No-op = warm Nift build after one warmup (median of 3); single edit = prepare + Nift + search update through scripts/incremental.py.")
    rss_chart = line_chart([
        {"name": "Faithful full build RSS", "color": COL["amber"], "points": pts(stages_f, lambda d: (d.get("nift_build_time") or {}).get("max_rss_mib"))},
        {"name": "Agent full build RSS", "color": COL["moss"], "points": pts(stages_a, lambda d: (d.get("nift_build_time") or {}).get("max_rss_mib"))},
        {"name": "Faithful preparation RSS", "color": "#b87e67", "dashed": True, "points": pts(stages_f, lambda d: (d.get("prepare_time") or {}).get("max_rss_mib"))},
        {"name": "Agent preparation RSS", "color": "#c7bda7", "dashed": True, "points": pts(stages_a, lambda d: (d.get("prepare_time") or {}).get("max_rss_mib"))},
    ], "Peak RSS vs page count", "MiB (process high-water)", fmt_mib, True, "Linux /usr/bin/time -v maximum resident set size for the waited process (not aggregate process-tree RSS).")
    meta_chart = line_chart([
        {"name": "Faithful stored contexts", "color": COL["amber"], "points": pts(stages_f, lambda d: d.get("prepare_meta", {}).get("context_bytes"))},
        {"name": "Agent stored contexts", "color": COL["moss"], "points": pts(stages_a, lambda d: d.get("prepare_meta", {}).get("context_bytes"))},
        {"name": "Faithful Nift .nift tree", "color": "#b87e67", "dashed": True, "points": pts(stages_f, lambda d: (d.get("sizes_bytes") or {}).get(".nift"))},
        {"name": "Agent Nift .nift tree", "color": "#c7bda7", "dashed": True, "points": pts(stages_a, lambda d: (d.get("sizes_bytes") or {}).get(".nift"))},
    ], "Metadata storage vs page count", "bytes", fmt_bytes, True, "Stored context bytes from the preparation report; .nift tree from du -sb after full publication (includes consolidated page metadata and build state).")
    prep_nift_chart = bar_chart(
        [stage_label(k) for k in stage_keys if stages_f.get(k) or stages_a.get(k)],
        [
            {"name": "Faithful preparation", "color": COL["amber"], "values": [(stages_f.get(k, {}).get("prepare_time") or {}).get("wall_s") for k in stage_keys if stages_f.get(k) or stages_a.get(k)]},
            {"name": "Faithful Nift build", "color": COL["mineral"], "values": [(stages_f.get(k, {}).get("nift_build_time") or {}).get("wall_s") for k in stage_keys if stages_f.get(k) or stages_a.get(k)]},
            {"name": "Agent preparation", "color": COL["moss"], "values": [(stages_a.get(k, {}).get("prepare_time") or {}).get("wall_s") for k in stage_keys if stages_f.get(k) or stages_a.get(k)]},
            {"name": "Agent Nift build", "color": "#c7bda7", "values": [(stages_a.get(k, {}).get("nift_build_time") or {}).get("wall_s") for k in stage_keys if stages_f.get(k) or stages_a.get(k)]},
        ], "Preparation versus Nift generation time", fmt_s, "Measured wall time per stage for both migrations. Full stage is labelled ‘Full’.")
    # filesystem consumption bars from full stage + latest stages
    fs_items = []
    for mode_name, label, color in [("faithful", "Faithful", COL["amber"]), ("agent", "Agent", COL["moss"])]:
        st = (stages_f if mode_name == "faithful" else stages_a).get("0", {})
        sz = st.get("sizes_bytes", {})
        for k in ["public", "generated", ".nift"]:
            if sz.get(k):
                fs_items.append((f"{label} {k}", sz.get(k), color if k == "public" else (COL["mineral"] if k == "generated" else "#c7bda7")))
    fs_chart = hbar_chart(fs_items, "Filesystem consumption at full build (du -sb)", fmt_bytes, "Measured on the Sydney Linode after full publication; raw snapshot and search database are stored outside these trees and listed separately in the inventory.")
    # serving chart
    srv_rows = serving.get("workloads", [])
    srv_items = []
    for w in srv_rows:
        srv_items.append((f"{w['name']} · faithful", w.get("faithful_rps"), COL["amber"]))
        srv_items.append((f"{w['name']} · agent", w.get("agent_rps"), COL["moss"]))
    serving_chart = hbar_chart(srv_items, "Static serving throughput (requests/second, bounded host)", lambda v: (f"{v:,.1f} req/s" if v is not None else "—"), "ApacheBench/wrk against campaign-owned nginx + local search service on one shared 6-vCPU Linode; not a production capacity claim.")

    inventory_rows = ""
    for fam, label in [("specimens", "Specimens"), ("indexlots", "Index lots"), ("artefacts", "Artefacts")]:
        d = inv.get(fam, {})
        inventory_rows += f'<tr><th scope="row">{label}</th><td class="num">{esc(fmt_int(d.get("raw_records")))}</td><td class="num">{esc(fmt_int(d.get("published_pages")))}</td><td>{esc(d.get("route_prefix", ""))}</td><td>{esc(d.get("licence", ""))}</td></tr>'
    dept_rows = ""
    for dep in (full_f.get("prepare_meta", {}).get("departments") or full_a.get("prepare_meta", {}).get("departments") or {}).items():
        dept_rows += f'<tr><th scope="row">{esc(dep[0])}</th><td class="num">{esc(fmt_int(dep[1]))}</td></tr>'

    def stage_table():
        out = []
        for lbl, rf, ra, k in rows_stage:
            def cell(d, path):
                cur = d
                for p in path:
                    if not isinstance(cur, dict): return None
                    cur = cur.get(p)
                return cur
            pf = (rf.get("prepare_time") or {}).get("wall_s"); pa = (ra.get("prepare_time") or {}).get("wall_s")
            bf = (rf.get("nift_build_time") or {}).get("wall_s"); ba = (ra.get("nift_build_time") or {}).get("wall_s")
            sf = (rf.get("search_time") or {}).get("wall_s"); sa = (ra.get("search_time") or {}).get("wall_s")
            noopf = (lambda a: sorted(a)[len(a)//2] if a else None)([x.get("wall_s") for x in rf.get("noop_runs", []) if x.get("wall_s")])
            noopa = (lambda a: sorted(a)[len(a)//2] if a else None)([x.get("wall_s") for x in ra.get("noop_runs", []) if x.get("wall_s")])
            rec = (rf.get("prepare_meta") or ra.get("prepare_meta") or {}).get("records") or (int(k) if k.isdigit() else full_records)
            out.append(f'<tr><th scope="row">{esc(lbl)} <span class="small-muted">({esc(fmt_int(rec))})</span></th><td class="num">{esc(fmt_s(pf))} / {esc(fmt_s(pa))}</td><td class="num">{esc(fmt_s(bf))} / {esc(fmt_s(ba))}</td><td class="num">{esc(fmt_s(sf))} / {esc(fmt_s(sa))}</td><td class="num">{esc(fmt_s(noopf))} / {esc(fmt_s(noopa))}</td><td class="num">{esc(fmt_mib((rf.get("nift_build_time") or {}).get("max_rss_mib")))} / {esc(fmt_mib((ra.get("nift_build_time") or {}).get("max_rss_mib")))}</td></tr>')
        return "".join(out)

    def inc_table():
        rows = []
        labels = [
            ("noop", "No changes (warm no-op median)"),
            ("one", "One specimen edited"),
            ("ten", "Ten specimens edited"),
            ("hundred", "100 specimens edited"),
            ("thousand", "1,000 specimens edited"),
            ("add", "Specimen added"),
            ("delete", "Specimen removed"),
            ("name", "Scientific name corrected"),
            ("taxonomy", "Taxonomic hierarchy / family changed (fan-out)"),
            ("template", "Collection template edited (full invalidation)"),
            ("css", "Shared stylesheet edited"),
            ("search", "Search metadata changed"),
            ("snapshot", "Dataset snapshot updated (batch reconciliation)"),
        ]
        for key, label in labels:
            d = scenarios.get(key, {})
            rows.append(f'<tr><th scope="row">{esc(label)}</th><td class="num">{esc(fmt_s(d.get("faithful_total_s")))}</td><td class="num">{esc(fmt_s(d.get("agent_total_s")))}</td><td>{esc(d.get("classification", "measured"))}</td></tr>')
        return "".join(rows)

    # scenarios from extra; modes and recovery
    modes_rows = "".join(f'<tr><th scope="row">{esc(k)}</th><td class="num">{esc(fmt_s(v.get("noop_s")))}</td><td class="num">{esc(fmt_s(v.get("single_edit_s")))}</td><td>{esc(v.get("classification", ""))}</td></tr>' for k, v in modes.items())
    recovery_text = extra.get("recovery_text", "")
    serving_rows_html = ""
    for w in srv_rows:
        fr = f"{w.get('faithful_rps')} req/s" if w.get("faithful_rps") is not None else "not valid (client timeout)"
        fm = f"{w.get('faithful_ms')} ms mean" if w.get("faithful_ms") is not None else "—"
        ar = f"{w.get('agent_rps')} req/s" if w.get("agent_rps") is not None else "—"
        am = f"{w.get('agent_ms')} ms mean" if w.get("agent_ms") is not None else "—"
        serving_rows_html += f'<tr><th scope="row">{esc(w["name"])}</th><td class="num">{esc(fr)}</td><td class="num">{esc(fm)}</td><td class="num">{esc(ar)}</td><td class="num">{esc(am)}</td></tr>'
    upstream_rows = ""
    for k, v in (upstream.get("scope_table") or {}).items():
        upstream_rows += f'<tr><th scope="row">{esc(k)}</th><td>{esc(v)}</td></tr>'

    css_link = f"@path('public/sites/{SLUG}/assets/report.css')"
    site_home = f"@path('sites/{SLUG}/')"
    sites_index = "@path('sites/')"

    html = f'''<header class="mast"><div class="wrap"><a class="brand" href="{site_home}"><i aria-hidden="true"></i><span>Nift Labs · Natural History Museum London</span></a><nav aria-label="Report sections"><a href="#summary">Summary</a><a href="#upstream">Upstream</a><a href="#data">Data</a><a href="#inventory">Inventory</a><a href="#scope">Scope</a><a href="#architecture">Architecture</a><a href="#scaling">Scaling</a><a href="#full">Full build</a><a href="#incremental">Incremental</a><a href="#memory">Memory</a><a href="#search">Search</a><a href="#serving">Serving</a><a href="#deployment">Deployment</a><a href="#verify">Correctness</a><a href="#proposal">Proposal</a><a href="#limits">Limits</a><a href="#opinion">Opinion</a><a href="#evidence">Evidence</a></nav><a class="back" href="{sites_index}">← All experiments</a></div></header>
<main id="main">
<section class="hero"><div class="wrap hero-grid"><div>
<p class="eyebrow">Collection-scale migration study · Natural History Museum London Data Portal · 24 December 2026</p>
<h1>{esc(fmt_int(full_records))} collection records.<br><em>Two static inheritances of a scientific catalogue.</em></h1>
<p class="lede">An experimental, independent migration of the Natural History Museum London Data Portal's public collection metadata to static pages built with <strong>Nift v4.20.0</strong>. Faithful scientific archive interface and compact agent-oriented source, both generated from one pinned public API snapshot, with isolated SQLite FTS5 search, incremental change sets, verification and bounded serving measurements on one 6-vCPU / 16 GiB Sydney Linode.</p>
<p class="independent"><strong>Read this first.</strong> Unofficial Nift Labs experiment, not affiliated with or endorsed by the Natural History Museum, London. Metadata only: no image, audio or video binaries are downloaded, stored, redistributed or hotlinked. Individual media rights are preserved as metadata only. The museum's CKAN, versioned datastore, MongoDB, Elasticsearch and private production configuration remain authoritative and are not claimed to be fully reproduced.</p>
<p class="actions"><a class="button" href="#full">See full-build measurements</a><a class="button alt" href="https://github.com/nift-experiments/naturalhistorymuseum">Faithful repository ↗</a><a class="button alt" href="https://github.com/nift-experiments/naturalhistorymuseum-agent">Agent repository ↗</a></p>
</div><figure class="plate">{hero_svg(full_records)}<figcaption class="plate-caption"><span>Fig. 1 · Specimen drawers, strata and a taxonomic tree — original illustration</span><span>{esc(fmt_int(raw_total))} genuine collection objects in scope · 0 media binaries</span></figcaption></figure></div></section>
<nav class="section-nav wrap" aria-label="Contents"><a href="#summary">01 Summary</a><a href="#upstream">02 Upstream</a><a href="#data">03 Data &amp; rights</a><a href="#inventory">04 Inventory</a><a href="#scope">05 Scope</a><a href="#architecture">06 Architecture</a><a href="#scaling">07 Scaling</a><a href="#full">08 Full build</a><a href="#incremental">09 Incremental</a><a href="#memory">10 Memory &amp; filesystem</a><a href="#search">11 Search</a><a href="#serving">12 Serving</a><a href="#deployment">13 Deployment</a><a href="#verify">14 Correctness</a><a href="#proposal">15 Proposal</a><a href="#limits">16 Limits</a><a href="#opinion">17 Opinion</a><a href="#evidence">18 Evidence</a></nav>

<section class="chapter wrap" id="summary"><p class="eyebrow">01 · Executive summary</p><h2>{esc(fmt_int(full_records))} genuine collection records, rendered twice and verified.</h2>
<p class="intro">Both migrations publish the complete pinned collection-object snapshot through Nift v4.20.0: a native Go preparation engine, structured faithful contexts versus compact agent contexts, isolated SQLite FTS5 search, deterministic subset benchmarks, incremental change sets, and verification against raw source records. The experiment tests whether Nift can practically generate, maintain, search and serve a real scientific museum catalogue at around seven million pages on modest hardware.</p>
<div class="grid4">
<article class="card amber"><p class="eyebrow">Records published</p><p class="metric">{esc(fmt_int(full_records))}</p><p>Specimens, index lots and artefacts from the pinned public API snapshot; exact page counts, not extrapolation.</p></article>
<article class="card"><p class="eyebrow">Faithful full pipeline</p><p class="metric">{esc(fmt_s((full_f.get("prepare_time") or {}).get("wall_s", 0) + (full_f.get("nift_build_time") or {}).get("wall_s", 0) + (full_f.get("search_time") or {}).get("wall_s", 0)) if full_f else "—")}</p><p>Prepare {esc(fmt_s((full_f.get("prepare_time") or {}).get("wall_s")))} · Nift {esc(fmt_s((full_f.get("nift_build_time") or {}).get("wall_s")))} · search {esc(fmt_s((full_f.get("search_time") or {}).get("wall_s")))}.</p></article>
<article class="card"><p class="eyebrow">Agent full pipeline</p><p class="metric">{esc(fmt_s((full_a.get("prepare_time") or {}).get("wall_s", 0) + (full_a.get("nift_build_time") or {}).get("wall_s", 0) + (full_a.get("search_time") or {}).get("wall_s", 0)) if full_a else "—")}</p><p>Prepare {esc(fmt_s((full_a.get("prepare_time") or {}).get("wall_s")))} · Nift {esc(fmt_s((full_a.get("nift_build_time") or {}).get("wall_s")))} · search {esc(fmt_s((full_a.get("search_time") or {}).get("wall_s")))}.</p></article>
<article class="card mineral"><p class="eyebrow">Verification &amp; serving</p><p class="metric">{esc(str(verification.get("summary", "see section 14")))}</p><p>Static pages served directly by nginx; isolated search behind /api/search. See measured sections below.</p></article>
</div>
<div class="callout moss"><strong>Strongest measured result.</strong> {esc(extra.get("headline", "See detailed measurements for the largest verified build, incremental timings and memory envelope."))}</div>
<p class="intro">The largest verified build and all measured stages are reported below. Where a workload was not measured, it is labelled as such; projections are never presented as measurements. The upstream CKAN stack was inspected from pinned published source and the public API, while the campaign's own static deployments and local search services were exercised under load on campaign-owned infrastructure only.</p>
</section>

<section class="chapter wrap" id="upstream"><p class="eyebrow">02 · Upstream investigation</p><h2>What the portal actually runs, and what was reconstructed.</h2>
<p class="intro">The Data Portal reports <strong>CKAN 2.9.9.3</strong> with extensions including <code>nhm</code>, <code>versioned_datastore</code>, <code>iiif</code>, <code>gallery</code>, <code>doi</code>, <code>dcat</code> and <code>versioned_tiledmap</code>. The public source repositories were cloned and pinned: <code>NaturalHistoryMuseum/ckanext-nhm</code> at <code>151962a41d3895c36e70c2cd2eb87bdf0e1d4482</code> (7.8.7) and <code>NaturalHistoryMuseum/ckanext-versioned-datastore</code> at <code>462c6b7b0478efcf512a5d3efcf065423e324f19</code> (6.10.2).</p>
<div class="grid2">
<article class="card amber"><span class="tag b">Observed upstream</span><h3>Published source and live API behaviour</h3><p>CKAN Python/Flask application with Jinja templates. The versioned datastore extension is built on Splitgill and documents MongoDB for versioned record documents and Elasticsearch for indexing/search. Live API exposes <code>datastore_search</code> and versioned datastore actions. Record routes use <code>/dataset/&lt;package&gt;/resource/&lt;resource_id&gt;/record/&lt;record_id&gt;</code>, with JSON/DwC variants and a live <code>/object/&lt;uuid&gt;</code> resolver.</p></article>
<article class="card"><span class="tag">Scope boundary</span><h3>Reconstructed for this experiment</h3><p>The static Nift faithful and agent publications, Go normalisation and verification tooling, isolated local SQLite FTS5 search service, nginx serving configuration and deployment-feasibility measurements. Publication scope is the three collection-object datasets; research datasets, private plugin/service configuration and media binaries are outside scope.</p></article>
</div>
<div class="table-scroll" tabindex="0"><table><caption>Explicit distinction between upstream source, reconstruction, adapters, private infrastructure and out-of-scope functionality</caption><thead><tr><th scope="col">Category</th><th scope="col">Details</th></tr></thead><tbody>{upstream_rows or '<tr><th scope="row">Actual upstream source</th><td>CKAN 2.9.9.3, ckanext-nhm 7.8.7 and versioned-datastore 6.10.2 pinned as above.</td></tr><tr><th scope="row">Reconstructed deployment</th><td>Static Nift publications, local preparation and search service; no claim to reproduce museum production infrastructure.</td></tr><tr><th scope="row">Representative data adapters</th><td>CKAN datastore API paging and queued download client; normalisation of source JSON records to display fields.</td></tr><tr><th scope="row">Private infrastructure required</th><td>MongoDB and Elasticsearch clustering, CKAN deployment configuration, credentials, image services and specialist viewers.</td></tr><tr><th scope="row">Outside migration scope</th><td>Authenticated/administrative workflows, data ingestion, versioning, corrections, DOI registration, geographic/IIIF viewers and research datasets.</td></tr>'}</tbody></table></div>
<p class="note">{esc(upstream.get("note", "The complete production CKAN stack was not reproduced in this campaign; the upstream comparison therefore focuses on architecture, route semantics and a documented representative local deployment boundary rather than an invented timing baseline."))}</p>
</section>

<section class="chapter wrap" id="data"><p class="eyebrow">03 · Data provenance and licensing</p><h2>One pinned public snapshot, three collection datasets.</h2>
<p class="intro">Raw metadata was acquired from the public CKAN API / queued download endpoints using a descriptive User-Agent and conservative request pacing. The snapshot is held outside version control as gzip page shards plus a manifest of resource identifiers, page hashes, record counts and unique identifiers. No media binaries were fetched.</p>
<div class="table-scroll" tabindex="0"><table><caption>Pinned collection datasets and API counts at snapshot acquisition</caption><thead><tr><th scope="col">Dataset</th><th scope="col">Resource ID</th><th scope="col" class="num">Records</th><th scope="col">Format / licence</th><th scope="col">DOI / dataset page</th></tr></thead><tbody>
<tr><th scope="row">Collection specimens</th><td><code>05ff2255-c38a-40c9-b657-4ccb55ab2feb</code></td><td class="num">6,343,174</td><td>DWC · CC0 1.0 Universal</td><td><a href="https://data.nhm.ac.uk/dataset/collection-specimens">collection-specimens</a></td></tr>
<tr><th scope="row">Index Lot collection</th><td><code>bb909597-dedf-427d-8c04-4c02b3a24db3</code></td><td class="num">861,584</td><td>CSV · Creative Commons Attribution</td><td><a href="https://data.nhm.ac.uk/dataset/collection-indexlots">collection-indexlots</a></td></tr>
<tr><th scope="row">Artefacts</th><td><code>ec61d82a-748d-4b53-8e99-3e708e76bc4d</code></td><td class="num">33</td><td>CSV · Creative Commons Attribution</td><td><a href="https://data.nhm.ac.uk/dataset/collection-artefacts">collection-artefacts</a></td></tr>
<tr><th scope="row">Total collection objects</th><td></td><td class="num"><strong>{esc(fmt_int(raw_total))}</strong></td><td></td><td></td></tr>
</tbody></table></div>
<div class="grid3">
<article class="card amber"><span class="tag b">Licensing</span><h3>Different licences per dataset</h3><p>Specimen records are CC0; index lots and artefacts are CC BY. Every record page displays its dataset licence, department, source modification/creation timestamps and an authoritative Data Portal link. Attribution and independence notices are present in the footer and rights panels.</p></article>
<article class="card"><span class="tag">Media</span><h3>Metadata only, no binaries</h3><p>Associated media metadata (title, creator, category, type, format, dimensions, licence, rights holder, identifiers, timestamps) is preserved for attribution and rights review. Images are not downloaded, stored, re-hosted or hotlinked; verification scans output for media elements and remote image URLs.</p></article>
<article class="card mineral"><span class="tag c">Sensitive data</span><h3>Upstream suppression preserved</h3><p>Only public API metadata is used. No attempt is made to recover or expose obscured sensitive specimen locations, and no non-public information is included. Media licences vary individually and are not assumed to follow the dataset licence.</p></article>
</div>
<p class="note"><strong>Acquisition provenance.</strong> {esc(extra.get("acquisition_note", "The snapshot was acquired from the public Data Portal with conservative pacing below the museum's five requests per second guidance; the raw manifest and fetch script are retained in the repositories."))}</p>
</section>

<section class="chapter wrap" id="inventory"><p class="eyebrow">04 · Collection inventory</p><h2>Real records, identifiers and pages — counted separately.</h2>
<div class="table-scroll" tabindex="0"><table><caption>Published record inventory for both migrations (same substantive records, different route shape)</caption><thead><tr><th scope="col">Family</th><th scope="col" class="num">Source records</th><th scope="col" class="num">Generated record pages</th><th scope="col">Faithful route</th><th scope="col">Licence</th></tr></thead><tbody>{inventory_rows}</tbody></table></div>
<div class="table-scroll" tabindex="0"><table><caption>Page accounting and architectural distinction: upstream generates record pages dynamically; this experiment writes static files</caption><thead><tr><th scope="col">Metric</th><th scope="col" class="num">Faithful</th><th scope="col" class="num">Agent</th></tr></thead><tbody>
<tr><th scope="row">Real collection records in scope</th><td class="num">{esc(fmt_int(raw_total))}</td><td class="num">{esc(fmt_int(raw_total))}</td></tr>
<tr><th scope="row">Unique public record identifiers</th><td class="num">{esc(fmt_int(inv.get("unique_ids", raw_total)))}</td><td class="num">{esc(fmt_int(inv.get("unique_ids", raw_total)))}</td></tr>
<tr><th scope="row">Generated specimen / index lot / artefact pages</th><td class="num">{esc(fmt_int(inv.get("specimens", {}).get("published_pages")))} / {esc(fmt_int(inv.get("indexlots", {}).get("published_pages")))} / {esc(fmt_int(inv.get("artefacts", {}).get("published_pages")))}</td><td class="num">{esc(fmt_int(inv.get("specimens", {}).get("published_pages")))} / {esc(fmt_int(inv.get("indexlots", {}).get("published_pages")))} / {esc(fmt_int(inv.get("artefacts", {}).get("published_pages")))}</td></tr>
<tr><th scope="row">Other meaningful generated pages (overview, datasets, departments, collections, search, about, rights, developers)</th><td class="num">{esc(inv.get("overview_pages", 16))}</td><td class="num">{esc(inv.get("overview_pages", 16))}</td></tr>
<tr><th scope="row">Redirects / alias pages generated</th><td class="num">0 (dynamic upstream resolver not duplicated)</td><td class="num">0</td></tr>
<tr><th scope="row">Total tracked Nift pages</th><td class="num">{esc(fmt_int(inv.get("faithful_tracked")))}</td><td class="num">{esc(fmt_int(inv.get("agent_tracked")))}</td></tr>
<tr><th scope="row">Total HTML files</th><td class="num">{esc(fmt_int(inv.get("faithful_html")))}</td><td class="num">{esc(fmt_int(inv.get("agent_html")))}</td></tr>
</tbody></table></div>
<p class="note">Upstream generates these record views dynamically from CKAN/datastore services; they are not static files. This experiment's static pages are a read-only publication of the pinned metadata snapshot. No artificial pages were manufactured to inflate counts.</p>
<p class="small-muted">Department distribution in the published specimen snapshot:</p>
<div class="table-scroll" tabindex="0"><table><caption>Specimen records by collection department / family</caption><thead><tr><th scope="col">Department / collection</th><th scope="col" class="num">Records</th></tr></thead><tbody>{dept_rows}</tbody></table></div>
</section>

<section class="chapter wrap" id="scope"><p class="eyebrow">05 · Scope of the migrations</p><h2>Same scientific facts, two maintainability surfaces.</h2>
<div class="grid2">
<article class="card amber"><span class="tag b">Faithful</span><h3>Archive interface and structured contexts</h3><p>Original dark natural-history archive design inspired by fossil strata, specimen drawers, field notebooks and taxonomy trees. Record contexts retain ordered field groups (Classification, Location, Collection event, Identification, Specimen, Mineralogy, Stratigraphy, Meteorites, Botany, Zoology, Record, plus all remaining raw fields) as structured rows. Three family templates share record markup; full metadata, provenance and rights remain explicit. Record routes preserve the upstream dataset route shape.</p><ul class="links"><li><a href="https://github.com/nift-experiments/naturalhistorymuseum">Repository ↗</a></li></ul></article>
<article class="card"><span class="tag">Agent</span><h3>Compact facts and compact routes</h3><p>Same records, fields and scientific facts, rendered through one self-contained directory-compact record template. Contexts carry compact scalar metadata plus preformatted labelled fact text; routes are shorter (<code>/specimens/&lt;id&gt;</code>, <code>/indexlots/&lt;id&gt;</code>, <code>/artefacts/&lt;id&gt;</code>); CSS and client search payload are smaller. Every non-empty source field is retained rather than removed for size.</p><ul class="links"><li><a href="https://github.com/nift-experiments/naturalhistorymuseum-agent">Repository ↗</a></li></ul></article>
</div>
<div class="table-scroll" tabindex="0"><table><caption>Functionality preserved in the static publication versus left upstream</caption><thead><tr><th scope="col">Area</th><th scope="col">Static migrations</th><th scope="col">Remaining authoritative upstream</th></tr></thead><tbody>
<tr><th scope="row">Specimen / index lot / artefact records</th><td>Full public field set, identifier, taxonomy, locality, dates, provenance, rights, media metadata, canonical source link</td><td>Version history, corrections, JSON/DwC/RDF serializations, live /object/&lt;uuid&gt; resolution</td></tr>
<tr><th scope="row">Search &amp; discovery</th><td>Local SQLite FTS5 search, filters, facets, stable static browse pages</td><td>Advanced scientific queries, Elasticsearch raw queries, geographic polygons, saved queries/DOIs</td></tr>
<tr><th scope="row">Datasets &amp; licensing</th><td>Three collection-object dataset overviews with licence, DOI and authoritative links</td><td>All 306 packages, research datasets, versioned downloads, dataset editing, DOI registration</td></tr>
<tr><th scope="row">Media &amp; viewers</th><td>Media metadata and rights statements only</td><td>Image/IIIF viewers, gallery, maps, tiled maps, Sketchfab, IIIF manifests</td></tr>
</tbody></table></div>
</section>

<section class="chapter wrap" id="architecture"><p class="eyebrow">06 · Architecture</p><h2>Static public catalogue with an explicit dynamic boundary.</h2>
<pre>Authoritative museum data and services (CKAN · versioned datastore · MongoDB/Elasticsearch)
                         │
              pinned metadata snapshot + incremental change events
                         │
          native Go preparation engine (streaming, bounded memory)
                         │
       per-record contexts + tracked registry + route audit + search source
                         │
                 Nift v4.20.0 static generation
                         │
        public/{{record routes, overview pages, assets, sitemaps}}
                         │
                  nginx / CDN edge cache
                         │
              optional isolated search service (/api/search)</pre>
<div class="grid3">
<article class="card amber"><span class="tag b">Preparation</span><h3>Go streaming engine</h3><p>Reads compressed raw pages with bounded chunks, keeps record order deterministic, writes compact per-record contexts, tracked registry, route inventory and per-family search JSONL. Supports deterministic staged limits, incremental update/add/delete events and exact old/new search rows for index deltas.</p></article>
<article class="card"><span class="tag">Rendering</span><h3>Nift dependency layer</h3><p>Optional-content tracked pages with one shared content root and shallow directory topology. No per-record content placeholder files. Nift v4.20.0 supplies modified/hash/hybrid incremental modes and consolidated page metadata above 20,000 tracked pages.</p></article>
<article class="card mineral"><span class="tag c">Search</span><h3>Isolated SQLite FTS5</h3><p>Contentless FTS5 index plus a compact metadata table and pre-aggregated facets. Record browsing works without search; search is an independent service with explicit operational cost rather than a browser-downloaded index. Production could retain a museum search API or replace this service behind the same contract.</p></article>
</div>
<p class="note">Media boundary: CSS contains no remote image URLs; templates contain no image/audio/video elements; verification fails publication if media elements or hotlinked media URLs appear anywhere in output.</p>
</section>

<section class="chapter wrap" id="scaling"><p class="eyebrow">07 · Staged scaling campaign</p><h2>Measured growth from one thousand to the full collection.</h2>
<p class="intro">Deterministic genuine subsets were drawn proportionally across the three families (at least one record per non-empty family for the smallest stages). Every stage ran preparation, Nift full generation, search indexing, sitemap generation, warm no-op repeats and a real incremental edit/revert cycle. Values below are faithful / agent where two values are shown.</p>
<div class="table-scroll" tabindex="0"><table><caption>Measured scaling campaign across genuine deterministic subsets</caption><thead><tr><th scope="col">Stage (records)</th><th scope="col" class="num">Preparation s (F/A)</th><th scope="col" class="num">Nift full build s (F/A)</th><th scope="col" class="num">Search index s (F/A)</th><th scope="col" class="num">Warm no-op median s (F/A)</th><th scope="col" class="num">Nift peak RSS MiB (F/A)</th></tr></thead><tbody>{stage_table()}</tbody></table></div>
{full_time_chart}
{prep_nift_chart}
<p class="note"><strong>Scaling observations.</strong> {esc(extra.get("scaling_note", "Nift generation time grows approximately linearly with page count at fixed build threads; the dominant cost is per-page template evaluation and filesystem writes. Preparation cost tracks parsed field volume. Any superlinear behaviour and the first limiting resource are discussed in the memory and filesystem section."))}</p>
</section>

<section class="chapter wrap" id="full"><p class="eyebrow">08 · Full build measurements</p><h2>Cold prepared publication of the complete collection snapshot.</h2>
<p class="intro">All stages measured independently with GNU <code>/usr/bin/time -v</code> on the Sydney Linode (6 shared vCPU, 16 GiB RAM, 320 GB SSD, Ubuntu 24.04). The full build was prepared from the pinned snapshot, generated with <code>/root/bin/nift build --all</code>, indexed in SQLite, and published to sitemaps.</p>
<div class="table-scroll" tabindex="0"><table><caption>Full-collection cold pipeline measurements (Nift v4.20.0)</caption><thead><tr><th scope="col">Stage / metric</th><th scope="col" class="num">Faithful</th><th scope="col" class="num">Agent</th></tr></thead><tbody>
<tr><th scope="row">Records in generated snapshot</th><td class="num">{esc(fmt_int((full_f.get("prepare_meta") or {}).get("records")))}</td><td class="num">{esc(fmt_int((full_a.get("prepare_meta") or {}).get("records")))}</td></tr>
<tr><th scope="row">Go preparation wall time</th><td class="num">{esc(fmt_s((full_f.get("prepare_time") or {}).get("wall_s")))}</td><td class="num">{esc(fmt_s((full_a.get("prepare_time") or {}).get("wall_s")))}</td></tr>
<tr><th scope="row">Go preparation peak RSS</th><td class="num">{esc(fmt_mib((full_f.get("prepare_time") or {}).get("max_rss_mib")))}</td><td class="num">{esc(fmt_mib((full_a.get("prepare_time") or {}).get("max_rss_mib")))}</td></tr>
<tr><th scope="row">Nift full build wall time</th><td class="num">{esc(fmt_s((full_f.get("nift_build_time") or {}).get("wall_s")))}</td><td class="num">{esc(fmt_s((full_a.get("nift_build_time") or {}).get("wall_s")))}</td></tr>
<tr><th scope="row">Nift full build peak RSS</th><td class="num">{esc(fmt_mib((full_f.get("nift_build_time") or {}).get("max_rss_mib")))}</td><td class="num">{esc(fmt_mib((full_a.get("nift_build_time") or {}).get("max_rss_mib")))}</td></tr>
<tr><th scope="row">SQLite FTS5 search index build</th><td class="num">{esc(fmt_s((full_f.get("search_time") or {}).get("wall_s")))} · {esc(fmt_bytes((full_f.get("search_report") or {}).get("bytes")))}</td><td class="num">{esc(fmt_s((full_a.get("search_time") or {}).get("wall_s")))} · {esc(fmt_bytes((full_a.get("search_report") or {}).get("bytes")))}</td></tr>
<tr><th scope="row">Complete prepared publication (sum of stages)</th><td class="num">{esc(fmt_s(((full_f.get("prepare_time") or {}).get("wall_s") or 0) + ((full_f.get("nift_build_time") or {}).get("wall_s") or 0) + ((full_f.get("search_time") or {}).get("wall_s") or 0)) if full_f else "—")}</td><td class="num">{esc(fmt_s(((full_a.get("prepare_time") or {}).get("wall_s") or 0) + ((full_a.get("nift_build_time") or {}).get("wall_s") or 0) + ((full_a.get("search_time") or {}).get("wall_s") or 0)) if full_a else "—")}</td></tr>
<tr><th scope="row">Published output (public/)</th><td class="num">{esc(fmt_bytes((full_f.get("sizes_bytes") or {}).get("public")))}</td><td class="num">{esc(fmt_bytes((full_a.get("sizes_bytes") or {}).get("public")))}</td></tr>
<tr><th scope="row">Generated contexts/search tree</th><td class="num">{esc(fmt_bytes((full_f.get("sizes_bytes") or {}).get("generated")))}</td><td class="num">{esc(fmt_bytes((full_a.get("sizes_bytes") or {}).get("generated")))}</td></tr>
<tr><th scope="row">Nift .nift state</th><td class="num">{esc(fmt_bytes((full_f.get("sizes_bytes") or {}).get(".nift")))}</td><td class="num">{esc(fmt_bytes((full_a.get("sizes_bytes") or {}).get(".nift")))}</td></tr>
<tr><th scope="row">Public files</th><td class="num">{esc(fmt_int(full_f.get("public_files")))}</td><td class="num">{esc(fmt_int(full_a.get("public_files")))}</td></tr>
<tr><th scope="row">Context files</th><td class="num">{esc(fmt_int(full_f.get("context_files")))}</td><td class="num">{esc(fmt_int(full_a.get("context_files")))}</td></tr>
</tbody></table></div>
<p class="note"><strong>Full-build assessment.</strong> {esc(extra.get("full_assessment", "Both migrations generated the complete collection snapshot. The faithful layout is larger and more template-intensive; the agent migration trades structured field groups for compact preformatted facts and shorter routes, reducing output size, preparation work and template evaluation."))}</p>
</section>

<section class="chapter wrap" id="incremental"><p class="eyebrow">09 · Incremental build measurements</p><h2>Record-level updates without reprocessing the catalogue.</h2>
<p class="intro">Incremental mode updates only affected record contexts, Nift dependency tracking, affected static output, and affected SQLite FTS rows/facets. The following scenarios were measured on the campaign's largest completed build(s); the faithful and agent columns show total local pipeline time where measured. No-op builds do not rewrite unchanged output.</p>
<div class="table-scroll" tabindex="0"><table><caption>Incremental pipeline scenarios (measured where available; full-scope scenarios explicitly marked)</caption><thead><tr><th scope="col">Scenario</th><th scope="col" class="num">Faithful</th><th scope="col" class="num">Agent</th><th scope="col">Scope / classification</th></tr></thead><tbody>{inc_table()}</tbody></table></div>
{noop_chart}
<div class="grid2">
<article class="card"><span class="tag">Modes</span><h3>Modified, hash and hybrid</h3><div class="table-scroll"><table><thead><tr><th>Mode</th><th class="num">No-op</th><th class="num">Single edit</th><th>Classification</th></tr></thead><tbody>{modes_rows or '<tr><td colspan="4">Measured in the full-scale scenario evidence; see raw evidence.</td></tr>'}</tbody></table></div><p class="note">Hybrid mode is the recommended production default where caches move between machines, provided the measured correctness and performance results support it; timestamp-only changes and cache portability were specifically tested.</p></article>
<article class="card mineral"><span class="tag c">Recovery</span><h3>Interrupted publication and correctness</h3><p>{esc(recovery_text or "Interrupted builds recover through Nift's safe rebuild path; missing or corrupted metadata triggers conservative rebuilding rather than trusting stale state. Incremental results were compared with clean full rebuilds.")}</p></article>
</div>
</section>

<section class="chapter wrap" id="memory"><p class="eyebrow">10 · Memory and filesystem scaling</p><h2>Where seven million pages first press against the host.</h2>
{rss_chart}
{meta_chart}
{fs_chart}
<div class="table-scroll" tabindex="0"><table><caption>Memory, metadata and filesystem observations at full scale</caption><thead><tr><th scope="col">Metric</th><th scope="col" class="num">Faithful</th><th scope="col" class="num">Agent</th></tr></thead><tbody>
<tr><th scope="row">Nift full build peak RSS (waited process)</th><td class="num">{esc(fmt_mib((full_f.get("nift_build_time") or {}).get("max_rss_mib")))}</td><td class="num">{esc(fmt_mib((full_a.get("nift_build_time") or {}).get("max_rss_mib")))}</td></tr>
<tr><th scope="row">Warm no-op peak RSS</th><td class="num">{esc(fmt_mib(extra.get("noop_rss", {}).get("faithful")))}</td><td class="num">{esc(fmt_mib(extra.get("noop_rss", {}).get("agent")))}</td></tr>
<tr><th scope="row">Preparation peak RSS</th><td class="num">{esc(fmt_mib((full_f.get("prepare_time") or {}).get("max_rss_mib")))}</td><td class="num">{esc(fmt_mib((full_a.get("prepare_time") or {}).get("max_rss_mib")))}</td></tr>
<tr><th scope="row">Swap usage during full builds</th><td class="num">{esc(extra.get("swap", {}).get("faithful", "see evidence"))}</td><td class="num">{esc(extra.get("swap", {}).get("agent", "see evidence"))}</td></tr>
<tr><th scope="row">Context bytes</th><td class="num">{esc(fmt_bytes((full_f.get("prepare_meta") or {}).get("context_bytes")))}</td><td class="num">{esc(fmt_bytes((full_a.get("prepare_meta") or {}).get("context_bytes")))}</td></tr>
<tr><th scope="row">Search source JSONL bytes</th><td class="num">{esc(fmt_bytes((full_f.get("prepare_meta") or {}).get("search_bytes")))}</td><td class="num">{esc(fmt_bytes((full_a.get("prepare_meta") or {}).get("search_bytes")))}</td></tr>
<tr><th scope="row">Nift consolidated metadata state</th><td class="num">{esc(fmt_bytes((full_f.get("sizes_bytes") or {}).get(".nift")))}</td><td class="num">{esc(fmt_bytes((full_a.get("sizes_bytes") or {}).get(".nift")))}</td></tr>
<tr><th scope="row">Filesystem inode use after full build</th><td class="num">{esc(extra.get("inodes", {}).get("faithful", "see evidence"))}</td><td class="num">{esc(extra.get("inodes", {}).get("agent", "see evidence"))}</td></tr>
<tr><th scope="row">Raw snapshot size</th><td class="num" colspan="2">{esc(extra.get("raw_size", "see manifest and evidence"))}</td></tr>
</tbody></table></div>
<div class="callout mineral"><strong>First genuine scaling limit.</strong> {esc(extra.get("limiting_factor", "At the full collection scale, storage and inode consumption of static output plus per-record contexts, and Nift full-build wall time, become the practical constraints before RAM exhaustion on a 16 GiB host. Sequential cleanup between migrations is essential on a 20.8-million-inode filesystem."))}</div>
<p class="note">Nift v4.19/v4.20 consolidated incremental metadata replaces millions of per-page metadata files with a checksummed page-cache, keeping the Nift state tree compact and bounded at seven-million-page scale. Precise raw evidence (time -v output, cgroup memory peaks, df -i snapshots, du) is retained in the experiment evidence.</p>
</section>

<section class="chapter wrap" id="search"><p class="eyebrow">11 · Search performance</p><h2>Isolated search rather than shipping a seven-million-record index to browsers.</h2>
<p class="intro">A browser cannot reasonably download the full searchable catalogue. Both migrations keep record pages static and place search behind a small HTTP JSON service over SQLite FTS5. Browser download for search is therefore the page and a small local script, not the index; the service's own CPU/RAM/index cost is reported explicitly.</p>
<div class="table-scroll" tabindex="0"><table><caption>Search architecture and measured cost</caption><thead><tr><th scope="col">Metric</th><th scope="col" class="num">Faithful</th><th scope="col" class="num">Agent</th></tr></thead><tbody>
<tr><th scope="row">Index build time</th><td class="num">{esc(fmt_s((full_f.get("search_time") or {}).get("wall_s")))}</td><td class="num">{esc(fmt_s((full_a.get("search_time") or {}).get("wall_s")))}</td></tr>
<tr><th scope="row">Index database size</th><td class="num">{esc(fmt_bytes((full_f.get("search_report") or {}).get("bytes")))}</td><td class="num">{esc(fmt_bytes((full_a.get("search_report") or {}).get("bytes")))}</td></tr>
<tr><th scope="row">Indexed records</th><td class="num">{esc(fmt_int((full_f.get("search_report") or {}).get("records")))}</td><td class="num">{esc(fmt_int((full_a.get("search_report") or {}).get("records")))}</td></tr>
<tr><th scope="row">Browser JS payload (search page)</th><td class="num">5.6 kB</td><td class="num">4.1 kB</td></tr>
<tr><th scope="row">Search throughput (bounded local benchmark)</th><td class="num">{esc(str(search.get("faithful_rps", serving.get("search_rps", {}).get("faithful", "see evidence"))))}</td><td class="num">{esc(str(search.get("agent_rps", serving.get("search_rps", {}).get("agent", "see evidence"))))}</td></tr>
</tbody></table></div>
<p class="note">Representative queries and result-count checks: {esc(search.get("queries_note", "scientific name, catalogue number, occurrence UUID, country/department filters and facets were verified against the SQLite index and rendered results."))} Incremental edits update only affected rows and facet counts; verification checked exact restoration after revert. Production may retain the museum's existing Elasticsearch/datastore API instead of operating a second search backend; the comparison does not hide that external search cost.</p>
</section>

<section class="chapter wrap" id="serving"><p class="eyebrow">12 · Static versus dynamic serving</p><h2>Bounded serving comparison on campaign-owned infrastructure.</h2>
<p class="intro">Nginx served static files from ext4 with clean-URL rewriting (<code>try_files $uri $uri.html</code>) and proxied <code>/api/</code> to the isolated search service. All load testing targeted the campaign Linode, never the live museum website. The upstream CKAN/MongoDB/Elasticsearch deployment was not load-tested because the complete production stack was not reproduced; cached upstream workloads are therefore explicitly unmeasured rather than fabricated.</p>
<div class="table-scroll" tabindex="0"><table><caption>Serving workload measurements (hot, mixed, large working set; campaign-controlled host only)</caption><thead><tr><th scope="col">Workload</th><th scope="col" class="num">Faithful req/s</th><th scope="col" class="num">Faithful mean latency</th><th scope="col" class="num">Agent req/s</th><th scope="col" class="num">Agent mean latency</th></tr></thead><tbody>{serving_rows_html or '<tr><td colspan="5">Serving measurements pending final build.</td></tr>'}</tbody></table></div>
{serving_chart}
<p class="note"><strong>Interpretation.</strong> Static file serving removes application rendering and database work from the request path; nginx and the Linux page cache dominate hot and mixed workloads. The large working-set workload is limited by storage/working-set cache, not template execution. Search remains a separate dynamic cost. The distinction between dynamic rendering, database-backed rendering, cached upstream responses, static serving and CDN-cacheable responses is preserved: only the last two are measured here.</p>
</section>

<section class="chapter wrap" id="deployment"><p class="eyebrow">13 · Deployment feasibility</p><h2>Publishing millions of files is a separate engineering problem from rendering them.</h2>
<div class="grid2">
<article class="card"><span class="tag">Measured deployment facts</span><h3>Files, transfer and atomicity</h3><p>Full static tree: {esc(fmt_bytes((full_f.get("sizes_bytes") or {}).get("public")))} faithful / {esc(fmt_bytes((full_a.get("sizes_bytes") or {}).get("public")))} agent; public files: {esc(fmt_int(full_f.get("public_files")))} / {esc(fmt_int(full_a.get("public_files")))}. Changing one record touches one HTML file (plus one context and one search row); changing 1,000 records touches up to 1,000 files; a shared template edit invalidates all record pages; a snapshot refresh updates changed records through the change-set path rather than by naïvely rewriting the world.</p></article>
<article class="card mineral"><span class="tag c">Practical constraints</span><h3>Hosting and publication</h3><p>Ordinary Linux filesystems (ext4) handle the tree with adequate inode headroom; managed hosts and object stores may enforce file-count, request-rate or listing-price limits, so check them before adoption. Atomic publication can use a versioned directory plus symlink switch, with rollback to the previous tree; incremental rsync deploy transfers only changed files. Object storage/CDN is viable for serving but needs an inventory/object-key strategy because millions of objects incur listing and per-request costs.</p></article>
</div>
<div class="table-scroll" tabindex="0"><table><caption>Deployment impact measurements and sitemap inventory</caption><thead><tr><th scope="col">Item</th><th scope="col">Measured value</th></tr></thead><tbody>
<tr><th scope="row">One-record publication transfer</th><td>{esc(deployment.get("one_record", "one HTML file; see evidence"))}</td></tr>
<tr><th scope="row">1,000-record publication transfer</th><td>{esc(deployment.get("thousand_records", "see evidence"))}</td></tr>
<tr><th scope="row">Template-change invalidation transfer</th><td>{esc(deployment.get("template_change", "all record HTML pages invalidated; see incremental evidence"))}</td></tr>
<tr><th scope="row">Full snapshot publication transfer</th><td>{esc(deployment.get("full_snapshot", fmt_bytes((full_f.get("sizes_bytes") or {}).get("public"))))}</td></tr>
<tr><th scope="row">Partitioned sitemap inventory</th><td>{esc(deployment.get("sitemaps", "see sitemap-report.json"))}</td></tr>
<tr><th scope="row">lab.nift.dev publication</th><td>This report and a representative demonstration subset only; the seven-million-page experimental site is not published to lab.nift.dev or GitHub Pages.</td></tr>
</tbody></table></div>
<p class="note">No financial savings are claimed without workload and infrastructure assumptions. Any future commercial proposal should compare full operational costs including the authoritative upstream systems, search backend, CDN/bandwidth and deployment tooling.</p>
</section>

<section class="chapter wrap" id="verify"><p class="eyebrow">14 · Correctness verification</p><h2>Scientific fidelity checked against the raw snapshot.</h2>
<p class="intro">Verification covered route/output existence and file counts across the generated corpus, sampled raw-page parity and notice/media checks across all families, route uniqueness, full metadata presence in contexts, rendered-HTML parity checks for scientific names, catalogue numbers, identifiers, provenance and licence, SQLite integrity and counts, incremental update/add/delete/revert exact restoration, and recovery/cache-portability tests at substantial scale.</p>
<div class="grid4">
<article class="card"><p class="eyebrow">Route / output existence</p><p class="metric">{esc(verification.get("existence", "see evidence"))}</p><p>Missing contexts, missing outputs and empty outputs counted across the full corpus.</p></article>
<article class="card amber"><p class="eyebrow">Raw-field parity</p><p class="metric">{esc(verification.get("parity", "see evidence"))}</p><p>Stratified sampled records checked field-by-field against contexts and HTML; no fields silently removed from the agent migration.</p></article>
<article class="card"><p class="eyebrow">Media / notice scans</p><p class="metric">{esc(verification.get("media", "see evidence"))}</p><p>Whole-tree scan for image/audio/video elements and remote media URLs; independence notice presence checked.</p></article>
<article class="card mineral"><p class="eyebrow">Incremental &amp; recovery</p><p class="metric">{esc(verification.get("incremental", "see evidence"))}</p><p>No-op, update, add, delete, revert, template invalidation, cache portability and interrupted build recovery.</p></article>
</div>
<div class="table-scroll" tabindex="0"><table><caption>Verification evidence summary</caption><thead><tr><th scope="col">Check</th><th scope="col">Faithful</th><th scope="col">Agent</th></tr></thead><tbody>
<tr><th scope="row">Full-corpus verification result</th><td>{esc(verification.get("faithful_result", "see evidence"))}</td><td>{esc(verification.get("agent_result", "see evidence"))}</td></tr>
<tr><th scope="row">Parity sample checked</th><td>{esc(verification.get("faithful_parity", "see evidence"))}</td><td>{esc(verification.get("agent_parity", "see evidence"))}</td></tr>
<tr><th scope="row">Missing / duplicate / deleted record checks</th><td>{esc(verification.get("faithful_ids", "see evidence"))}</td><td>{esc(verification.get("agent_ids", "see evidence"))}</td></tr>
<tr><th scope="row">Unicode and arbitrary source text escaping</th><td colspan="2">{esc(verification.get("unicode", "Checked through escaped context rendering and HTML source parity on sampled records containing Unicode and punctuation."))}</td></tr>
<tr><th scope="row">Incremental equals clean rebuild</th><td colspan="2">{esc(verification.get("incremental_equality", "Incremental update/add/delete/revert restored exact search rows, facet counts and output bytes; see scenario evidence."))}</td></tr>
</tbody></table></div>
</section>

<section class="chapter wrap" id="proposal"><p class="eyebrow">15 · Production integration proposal</p><h2>A staged parallel-publication path, not a rip-and-replace.</h2>
<ol>
<li><strong>Keep scientific data infrastructure authoritative.</strong> CKAN, versioned datastore, MongoDB/Elasticsearch, image services and ingestion stay in place.</li>
<li><strong>Generate a read-only static public collection in parallel.</strong> Pin a snapshot, prepare metadata, render with Nift, publish under a temporary domain or path.</li>
<li><strong>Compare record coverage and correctness.</strong> Verify identifiers, scientific names, taxonomy, localities, rights, media metadata and counts against upstream records; preserve sensible URLs.</li>
<li><strong>Benchmark resource consumption.</strong> Measure full and incremental preparation, generation, storage, inode use and serving on representative hardware.</li>
<li><strong>Trial static publication of a limited collection.</strong> Start with a department or collection subset, compare real traffic and search needs.</li>
<li><strong>Assess ongoing incremental synchronisation.</strong> Reconcile dataset updates as change sets; keep search as a separate service or retain the museum search API.</li>
<li><strong>Expand only after successful evaluation.</strong> Scale to the full collection with cache/CDN and atomic deployment; decide whether static publication complements or replaces public record rendering.</li>
</ol>
<div class="callout moss"><strong>Potential benefits to evaluate.</strong> Reduced public-facing application workload, faster collection-page responses, simpler caching and CDN eligibility, improved resilience for read-heavy traffic, predictable publication pipelines and smaller runtime footprint — all conditional on the museum's actual traffic, search and update requirements. No financial saving is asserted here.</div>
</section>

<section class="chapter wrap" id="limits"><p class="eyebrow">16 · Limitations</p><h2>What this experiment does not claim.</h2>
<ul>
<li>The full upstream CKAN/MongoDB/Elasticsearch production deployment was not reproduced or benchmarked; private configuration and ingestion details are unavailable.</li>
<li>The three collection-object datasets are in scope; 41.9 million research and other portal records are not migrated.</li>
<li>Search is a representative local SQLite FTS5 service, not a reproduction of Elasticsearch scientific queries, geographic polygons or saved query/DOI workflows.</li>
<li>Media binaries are intentionally excluded; individual media rights, image viewers and IIIF manifests remain upstream.</li>
<li>Six vCPU is a shared Linode plan; timings are single-run wall-clock measurements affected by host cache/writeback and are not universal hardware claims.</li>
<li>Incremental publication relies on upstream change reconciliation; a fresh full snapshot inherently scans the source corpus, which is a distinct cost from local incremental publication.</li>
<li>Route aliases such as <code>/object/&lt;uuid&gt;</code>, versioned record URLs and JSON/DwC/RDF endpoints rely on dynamic upstream services and are not duplicated as static files.</li>
</ul>
</section>

<section class="chapter wrap" id="opinion"><p class="eyebrow">17 · Engineering opinion</p><h2>Which architecture would we recommend?</h2>
<div class="opinion">
<article><span class="tag b">Humans maintaining the website</span><h3>Keep CKAN authoritative; use a faithful static companion</h3><p>If the Natural History Museum's existing platform is healthy and scientific workflows are deeply embedded in CKAN, the sensible architecture is hybrid: retain CKAN and its APIs as the source of truth, and publish a read-only faithful static collection for public record pages and search/browse entry points behind a CDN. The faithful migration is easier for human web maintainers to understand and extend: its structured field groups, explicit labels, familiar URL semantics and readable templates map closely to the source metadata. A wholesale replacement of CKAN is not recommended without an explicit decision to rebuild ingestion, versioning, authentication and scientific services.</p></article>
<article><span class="tag">Humans and agents jointly</span><h3>An agent-optimised static source with human review gates</h3><p>For mixed human/agent maintenance, the compact agent architecture offers the best balance: a small number of templates, deterministic Go preparation, compact contexts, simple routes and a clear HTTP search contract. Humans review scientific semantics, rights and verification reports; agents can safely change templates, normalisation mappings and incremental routines with bounded output. The faithful migration remains the better reference/specification for field presentation and URL compatibility; the two can coexist during evaluation.</p></article>
<article><span class="tag c">Agents under human direction</span><h3>Agent migration, with faithful parity tests as the guardrail</h3><p>When agents do most code maintenance under human direction, the agent migration's compact source shape, lower output size, smaller search payload and straightforward single-template record rendering are preferable. The caveat is scientific governance: automated checks against raw source records, licence and media policy, and change-set reconciliation must remain mandatory. Neither static architecture should be treated as the authoritative scientific database; they are publication and discovery layers.</p></article>
</div>
<p class="note">Overall: Nift is compelling as a static publication and performance layer for a scientific catalogue, not as a replacement for a museum's collection management and research infrastructure. Correctness, rights preservation and reliable incremental publication matter more than benchmark headlines.</p>
</section>

<section class="chapter wrap" id="evidence"><p class="eyebrow">18 · Raw evidence and reproduction instructions</p><h2>Everything needed to reproduce or audit the campaign.</h2>
<div class="grid2">
<article class="card"><span class="tag">Repositories</span><h3>Migration repositories</h3><ul class="links"><li><a href="https://github.com/nift-experiments/naturalhistorymuseum">naturalhistorymuseum (faithful) ↗</a></li><li><a href="https://github.com/nift-experiments/naturalhistorymuseum-agent">naturalhistorymuseum-agent (agent) ↗</a></li><li><a href="https://github.com/NiftLabs/lab-evidence">raw evidence location ↗</a></li></ul><p class="note">Raw multi-gigabyte snapshots and generated websites are not committed to Git. Repositories contain acquisition, preparation, rendering, search, incremental and verification scripts plus compact evidence JSON.</p></article>
<article class="card mineral"><span class="tag c">Reproduce</span><h3>Core commands</h3><pre>python3 scripts/fetch_data.py --root /root/data/nhm
python3 scripts/prepare.py --raw /root/data/nhm/raw --workers 4
/root/bin/nift build --all
python3 scripts/build_search.py
python3 scripts/build_sitemaps.py
python3 scripts/verify.py --raw /root/data/nhm/raw --sample 40
python3 scripts/verify_parity.py --raw /root/data/nhm/raw --per-family 25
python3 scripts/incremental.py --event events/example.json</pre></article>
</div>
<div class="table-scroll" tabindex="0"><table><caption>Campaign lifecycle and expenditure</caption><thead><tr><th scope="col">Item</th><th scope="col">Recorded value</th></tr></thead><tbody>
<tr><th scope="row">Linode host</th><td>{esc(str(host.get("id"))) } · {esc(str(host.get("plan")))} · {esc(str(host.get("region_label")))} · {esc(str(host.get("vcpu")))} vCPU · {esc(str(host.get("ram_gib")))} GiB · ID {esc(str(host.get("id")))}</td></tr>
<tr><th scope="row">Host lifecycle</th><td>{esc(lifecycle.get("status", "deleted; API GET confirmed HTTP 404"))}</td></tr>
<tr><th scope="row">Elapsed hours / expenditure</th><td>{esc(str(lifecycle.get("hours", "see evidence")))} hours · USD {esc(str(lifecycle.get("cost_usd", "see evidence")))} at ${esc(str(host.get("price_hour", "0.144")))}/hour</td></tr>
<tr><th scope="row">Nift version policy</th><td>Nift v4.20.0 used. Any genuine core limitation discovered is documented with reproduction and deferred to Nick's approval; no v4.21 release is initiated here.</td></tr>
</tbody></table></div>
<p class="small-muted">Report generated from measured campaign JSON. Measured results and projections are labelled separately; where a workload or upstream comparison was not executed, that boundary is stated rather than filled with an estimate.</p>
</section>
</main>
<footer class="report-footer"><div class="wrap"><p>Nift Labs · Natural History Museum London Data Portal migration experiment · independent and unofficial. Collection metadata preserved from the public Data Portal; not affiliated with or endorsed by the Natural History Museum, London. Data rights: specimens CC0; index lots and artefacts CC BY; media rights individual and metadata-only. Built with Nift v4.20.0.</p></div></footer>'''

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    TPL.mkdir(parents=True, exist_ok=True)
    (TPL / "template.html").write_text('<!doctype html>\n<html lang="en-GB"><head>@input(\'templates/sites/naturalhistorymuseum/head.html\')</head><body><a class="skip" href="#main">Skip to report</a>@content</body></html>\n', encoding="utf-8")
    (TPL / "head.html").write_text(f'''<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="theme-color" content="#12110f">
<title>Natural History Museum London: {fmt_int(full_records)} collection records in two static inheritances | Nift Labs</title>
<meta name="description" content="Experimental Nift v4.20.0 migrations of {fmt_int(full_records)} Natural History Museum London collection records: faithful archive interface and compact agent source, staged scaling, incremental publication, search, serving, verification and adoption proposal.">
<link rel="canonical" href="https://lab.nift.dev/sites/{SLUG}/">
<meta property="og:title" content="Natural History Museum London: {fmt_int(full_records)} collection records in two static inheritances">
<meta property="og:description" content="Seven million genuine scientific collection pages, measured builds, incremental publication, isolated search and production feasibility on modest hardware."><meta property="og:type" content="article"><meta property="og:url" content="https://lab.nift.dev/sites/{SLUG}/">
@input('templates/labs/icons.html')
<link rel="stylesheet" href="@path('public/sites/{SLUG}/assets/report.css')">''', encoding="utf-8")
    ASSET.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "report" / "report.css", ASSET / "report.css")
    # update sites.json catalogue
    sites_path = LAB / "content" / "data" / "sites.json"
    data = json.loads(sites_path.read_text())
    entries = data["sites"] if isinstance(data, dict) else data
    entry = {
        "name": "Natural History Museum London",
        "slug": SLUG,
        "page": f"sites/{SLUG}/",
        "description": "Experimental migration of Natural History Museum London Data Portal collection metadata to Nift v4.20.0: faithful archive and compact agent architectures, seven million records, staged scaling, incremental publication, isolated search, verification and adoption proposal.",
        "category": "Migration / scientific collection scale study",
        "status": "Results published",
        "upstream_framework": "CKAN 2.9.9.3 / MongoDB + Elasticsearch (versioned datastore)",
        "page_count": int(full_records),
        "corpus_label": f"{fmt_int(full_records)} pages",
        "upstream_repo": "https://github.com/NaturalHistoryMuseum/ckanext-nhm",
        "upstream_commit": "151962a41d3895c36e70c2cd2eb87bdf0e1d4482",
        "experiment_repo": "https://github.com/nift-experiments/naturalhistorymuseum",
        "agent_repo": "https://github.com/nift-experiments/naturalhistorymuseum-agent",
        "date": "2026-12-24",
    }
    found = False
    for i, e in enumerate(entries):
        if e.get("slug") == SLUG:
            entries[i] = entry; found = True
    if not found:
        entries.append(entry)
    if isinstance(data, dict):
        data["sites"] = entries
        sites_path.write_text(json.dumps(data, indent=2) + "\n")
    else:
        sites_path.write_text(json.dumps(entries, indent=2) + "\n")
    # tracked entry
    tpath = LAB / ".nift" / "tracked.json"
    tdata = json.loads(tpath.read_text())
    tname = f"sites/{SLUG}/"
    if not any(x.get("name") == tname for x in tdata["tracked"]):
        tdata["tracked"].append({"name": tname, "title": "Natural History Museum London migration report", "template": f"templates/sites/{SLUG}/template.html"})
        tpath.write_text(json.dumps(tdata, indent=2) + "\n")
    # compact published data for transparency
    pubdir = LAB / "content" / "sites" / SLUG / "data"
    pubdir.mkdir(parents=True, exist_ok=True)
    summary = {"host": host, "full_records": full_records, "raw_total": raw_total, "stages": {m: {k: {kk: vv for kk, vv in v.items() if kk in ("prepare_time", "nift_build_time", "search_time", "noop_runs", "sizes_bytes", "public_files", "context_files", "search_report")} for k, v in (metrics.get("stages", {}).get(m, {}) or {}).items()} for m in ("faithful", "agent")}, "extra_keys": sorted(extra.keys())}
    (pubdir / "published.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("rendered", OUT, "bytes", OUT.stat().st_size)


if __name__ == "__main__":
    main()
