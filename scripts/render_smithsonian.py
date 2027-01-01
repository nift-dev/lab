#!/usr/bin/env python3
"""Render the Smithsonian Nift Labs report from canonical published.json evidence."""
from __future__ import annotations
import html, json, math, re, sys, time
from pathlib import Path

from evidence_sources import EvidenceError, fetch_file, sources as evidence_sources
ROOT = Path(__file__).resolve().parents[1]
DATA_KEY = "content/sites/smithsonian/data/published.json"
FINAL_KEY = "content/sites/smithsonian/data/final.json"
OUT = ROOT / "content/sites/smithsonian/index.html"
FIN_HTML_PATH = ROOT / "content/sites/smithsonian/data/final_chapter.html"

def esc(v):
    return html.escape(str(v), quote=True)

def g(d, *keys, default="-"):
    cur = d
    for k in keys:
        if isinstance(cur, dict) and k in cur and cur[k] is not None:
            cur = cur[k]
        elif isinstance(cur, list) and isinstance(k, int) and -len(cur) <= k < len(cur):
            cur = cur[k]
        else:
            return default
    return cur

def n(v, digits=0):
    if v is None or v == "-": return "-"
    try:
        f = float(v)
    except Exception:
        return esc(v)
    if digits == 0:
        return f"{int(round(f)):,}"
    return f"{f:,.{digits}f}"

def dur(sec, digits=1):
    if sec is None or sec == "-": return "-"
    sec = float(sec)
    if sec >= 3600:
        return f"{sec/3600:.2f} h"
    if sec >= 60:
        return f"{sec/60:.1f} min"
    if sec >= 1:
        return f"{sec:.1f} s"
    return f"{sec*1000:.0f} ms"

def mib(v):
    if v is None or v == "-": return "-"
    v = float(v)
    if v >= 1024:
        return f"{v/1024:.2f} GiB"
    return f"{v:.0f} MiB"

def gb(b):
    if b is None or b == "-": return "-"
    return f"{float(b)/1e9:.1f} GB"

def table(headers, rows, caption="", cls=""):
    h = "".join(f'<th scope="col">{esc(x)}</th>' for x in headers)
    body = []
    for r in rows:
        cells = []
        for c in r:
            if isinstance(c, dict):
                cells.append(f'<td class="{c.get("cls","")}">{c.get("html", esc(c.get("v","")))}</td>')
            else:
                cells.append(f"<td>{c}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    cap = f"<caption>{esc(caption)}</caption>" if caption else ""
    return f'<div class="table-wrap"><table class="{cls}">{cap}<thead><tr>{h}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'

_grad_seq = 0

def bars_svg(items, title="", unit="s", log=False, width=900, row=28, left=250, color="#d6a14a", color2="#c56d3d"):
    global _grad_seq
    _grad_seq += 1
    grad_id = f"grad-{_grad_seq}"
    if not items:
        return '<p class="note">No measurements available.</p>'
    maxv = max(max(0.000001, float(v)) for _, v in items)
    if log:
        maxv = max(maxv, 1.0)
    height = len(items) * row + 26
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">']
    if title:
        parts.append(f'<text x="0" y="12" fill="#a89d85" font-size="11" font-family="monospace">{esc(title)}</text>')
    for i, (label, value) in enumerate(items):
        y = 24 + i * row
        val = max(0.0, float(value))
        frac = (math.log10(val + 1) / math.log10(maxv + 1)) if log else (val / maxv)
        bw = max(2, frac * (width - left - 120))
        parts.append(f'<text x="{left-10}" y="{y+13}" text-anchor="end" fill="#d9ceb8" font-size="12" font-family="system-ui,sans-serif">{esc(label)}</text>')
        parts.append(f'<rect x="{left}" y="{y+2}" width="{width-left-120}" height="14" rx="2" fill="#211d15" stroke="#373124"/>')
        parts.append(f'<rect x="{left}" y="{y+2}" width="{bw:.1f}" height="14" rx="2" fill="url(#{grad_id})"/>')
        parts.append(f'<text x="{left+bw+8:.1f}" y="{y+13}" fill="#efe6d2" font-size="11" font-family="monospace">{esc(format_value(val, unit))}</text>')
    parts.append(f'<defs><linearGradient id="{grad_id}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#d6a14a"/><stop offset="1" stop-color="#c56d3d"/></linearGradient></defs>')
    parts.append('</svg>')
    return "".join(parts)

def format_value(v, unit):
    if unit == "s": return dur(v, 2)
    if unit == "ms": return f"{v:,.1f} ms"
    if unit == "MiB": return mib(v)
    if unit == "GB": return f"{v:,.1f} GB"
    if unit == "count": return n(v)
    return f"{v:,.2f} {unit}"


def grouped_bars_svg(groups, series, title="", fmt=None, width=920, left=245, right=128, log=False):
    """Horizontal grouped bar chart with an explicit top legend and value labels."""
    fmt = fmt or (lambda v: f"{v:,.1f}")
    if not groups:
        return '<p class="note">No measurements available.</p>'
    row_h = len(series) * 14 + 12
    top = 46 if title else 30
    height = top + len(groups) * row_h + 10
    maxv = max([max(0.000001, float(v)) for _, vals in groups for v in vals] or [1.0])
    if log:
        maxv = max(maxv, 1.0)
    plot_w = width - left - right
    p = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title or "Bar chart")}" style="min-width:660px">']
    if title:
        p.append(f'<text x="0" y="13" fill="#d6a14a" font-size="11" font-family="monospace" letter-spacing=".06em">{esc(title)}</text>')
    lx = 0
    ly = 31 if title else 13
    for i, s in enumerate(series):
        col = s.get("color", "#d6a14a")
        lab = s.get("label", "")
        p.append(f'<rect x="{lx}" y="{ly-9}" width="10" height="10" rx="1" fill="{col}"/>')
        p.append(f'<text x="{lx+15}" y="{ly}" fill="#d9ceb8" font-size="11.5" font-family="system-ui,sans-serif">{esc(lab)}</text>')
        lx += 28 + int(len(lab) * 6.4)
    for gi, (label, vals) in enumerate(groups):
        gy = top + gi * row_h + 6
        p.append(f'<text x="{left-10}" y="{gy + (len(series)*14)/2 + 2:.1f}" text-anchor="end" fill="#d9ceb8" font-size="12" font-family="system-ui,sans-serif">{esc(label)}</text>')
        for si, v in enumerate(vals):
            val = max(0.0, float(v))
            frac = (math.log10(val + 1) / math.log10(maxv + 1)) if log else (val / maxv)
            bw = max(2.0, frac * plot_w)
            y = gy + si * 14
            p.append(f'<rect x="{left}" y="{y}" width="{plot_w}" height="11" rx="2" fill="#211d15" stroke="#373124"/>')
            p.append(f'<rect x="{left}" y="{y}" width="{bw:.1f}" height="11" rx="2" fill="{series[si].get("color", "#d6a14a")}"/>')
            p.append(f'<text x="{left + bw + 7:.1f}" y="{y + 9.5}" fill="#efe6d2" font-size="11" font-family="monospace">{esc(fmt(val))}</text>')
    p.append('</svg>')
    return "".join(p)


def line_chart_svg(categories, series, title="", ylabel="", fmt=None, width=920, height=360,
                   left=78, right=158, top=62, bottom=48, min_y=0.0):
    """Line chart with categorical x labels, gridlines, legend and endpoint labels."""
    fmt = fmt or (lambda v: f"{v:,.2f}")
    if not categories or not series:
        return '<p class="note">No measurements available.</p>'
    vals = [float(v) for _, ys in [(0, s.get("values", [])) for s in series] for v in ys]
    ymax = max([min_y] + vals + [1e-9])
    if ymax <= 0:
        ymax = 1.0
    # round ymax up to a readable tick
    mag = 10 ** math.floor(math.log10(ymax)) if ymax > 0 else 1
    step = mag / 2 if ymax / mag <= 2 else (mag if ymax / mag <= 5 else mag * 2)
    ymax_plot = math.ceil(ymax / step) * step
    if ymax_plot <= 0:
        ymax_plot = step
    plot_w = width - left - right
    plot_h = height - top - bottom
    p = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title or "Line chart")}" style="min-width:680px">']
    if title:
        p.append(f'<text x="0" y="14" fill="#d6a14a" font-size="11" font-family="monospace" letter-spacing=".06em">{esc(title)}</text>')
    lx = 0; ly = 34
    for s in series:
        col = s.get("color", "#d6a14a"); lab = s.get("label", "")
        p.append(f'<rect x="{lx}" y="{ly-9}" width="10" height="10" rx="1" fill="{col}"/>')
        p.append(f'<text x="{lx+15}" y="{ly}" fill="#d9ceb8" font-size="11.5" font-family="system-ui,sans-serif">{esc(lab)}</text>')
        lx += 28 + int(len(lab) * 6.4)
    # grid + y labels
    ticks = 4
    for i in range(ticks + 1):
        yv = ymax_plot * i / ticks
        y = top + plot_h - (yv / ymax_plot) * plot_h
        p.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#2d281d" stroke-width="1"/>')
        p.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" fill="#a89d85" font-size="10.5" font-family="monospace">{esc(fmt(yv))}</text>')
    p.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#4c4331"/>')
    p.append(f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#4c4331"/>')
    if ylabel:
        p.append(f'<text x="14" y="{top + plot_h/2:.1f}" transform="rotate(-90 14 {top + plot_h/2:.1f})" text-anchor="middle" fill="#a89d85" font-size="10.5" font-family="monospace">{esc(ylabel)}</text>')
    n = len(categories)
    xs = [left + (plot_w * (i / (n - 1)) if n > 1 else plot_w / 2) for i in range(n)]
    for i, c in enumerate(categories):
        p.append(f'<text x="{xs[i]:.1f}" y="{top+plot_h+18}" text-anchor="middle" fill="#d9ceb8" font-size="10.5" font-family="monospace">{esc(str(c))}</text>')
    endpoints = []
    for s in series:
        col = s.get("color", "#d6a14a")
        pts = []
        for i, v in enumerate(s.get("values", [])[:n]):
            y = top + plot_h - (max(0.0, float(v)) / ymax_plot) * plot_h
            pts.append((xs[i], y, float(v)))
        if not pts:
            continue
        p.append('<polyline fill="none" stroke="' + col + '" stroke-width="2" points="' + ' '.join(f'{x:.1f},{y:.1f}' for x, y, _ in pts) + '"/>')
        for x, y, v in pts:
            p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{col}"><title>{esc(str(v))}</title></circle>')
        endpoints.append([pts[-1][1], col, fmt(pts[-1][2])])
    endpoints.sort()
    min_gap = 14
    for i in range(1, len(endpoints)):
        if endpoints[i][0] - endpoints[i-1][0] < min_gap:
            endpoints[i][0] = endpoints[i-1][0] + min_gap
    for y, col, lab in endpoints:
        yy = min(top + plot_h - 2, max(top + 4, y))
        p.append(f'<text x="{left+plot_w+8}" y="{yy+3.5:.1f}" fill="{col}" font-size="10.5" font-family="monospace">{esc(lab)}</text>')
    p.append('</svg>')
    return "".join(p)


def callout(text, kind=""):
    return f'<div class="callout {kind}">{text}</div>'

def historical_note(label: str) -> str:
    note = callout(f'<strong>Historical campaign · {esc(label)}.</strong> These measurements preserve the earlier engineering baseline and methodology. Current v4.24 results are presented in <a href="#current-results">Current results</a>; v4.23 and v4.22 evidence remains in the <a href="#v4-23-historical-evidence">v4.23</a> and <a href="#v4-22-detailed-evidence">v4.22</a> historical chapters. Do not compare across different hosts or measurement boundaries.', "warn")
    note += '<p class="note"><strong>Historical corpus count.</strong> v4.21, v4.22 and v4.23 measurements in these historical chapters were recorded against the earlier acquisition: <strong>17,361,470 raw records</strong> and <strong>17,356,747 unique identifiers</strong> (48,790,489,839 bytes). They are preserved at that count and are not retrospectively relabeled as the v4.24 acquisition count of 17,359,996 unique identifiers (17,364,719 raw occurrences).</p>'
    if label == "v4.21 first campaign":
        links = [
            ("full-publication-performance","Full builds"),("scaling-performance","Scaling"),("incremental-publication-performance","Incremental"),("native-targeted-build-performance","Targeted builds"),("agent-development-and-iteration-workflows","Agent workflow"),("memory-and-storage-consumption","Memory and storage"),("metadata-architecture","Metadata"),("cache-portability-and-recovery","Portability"),("search-performance","Search"),("static-serving-performance","Serving"),("verification-and-correctness","Verification"),("optimisation","Optimisation"),("supplementary-validation","Supplementary validation")
        ]
        note += '<div class="panel"><h3>Historical v4.21 campaign chapters</h3><p class="note">The engineering journey that produced the current v4.23 capabilities:</p><p>' + ' · '.join(f'<a href="#{k}">{esc(v)}</a>' for k,v in links) + '</p></div>'
    return note

def chapter(num, title, body, eyebrow=""):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return f'<section class="chapter" id="{esc(slug)}"><div class="wrap"><div class="chapter-head"><div class="chapter-num">{esc(num)}</div><div><p class="eyebrow">{esc(eyebrow or title)}</p><h2>{esc(title)}</h2></div></div>{body}</div></section>'

def main():
    try:
        data_path = fetch_file(DATA_KEY)
        fin_path = fetch_file(FINAL_KEY)
    except EvidenceError as e:
        raise SystemExit(f"Smithsonian report regeneration failed: {e}; no page was written.")
    try:
        d = json.loads(data_path.read_text())
        fin = json.loads(fin_path.read_text())
    except Exception as e:
        raise SystemExit(f"Smithsonian report regeneration failed: invalid evidence JSON: {e}; no page was written.")
    if not isinstance(d, dict) or not isinstance(fin, dict) or not d.get("snapshot") or not d.get("v424") or not fin.get("counts"):
        raise SystemExit("Smithsonian report regeneration failed: required publication data (snapshot, v424, final counts) is missing; no page was written.")
    if not FIN_HTML_PATH.exists():
        raise SystemExit(f"Smithsonian report regeneration failed: missing required chapter source {FIN_HTML_PATH}; no page was written.")
    fin_html = FIN_HTML_PATH.read_text()
    snap = d.get("snapshot", {})
    an = snap.get("analysis", {})
    raw = snap.get("raw", {})
    full = d.get("full", {})
    ff = full.get("faithful", {})
    fa = full.get("agent", {})
    life = d.get("lifecycle", {})
    scaling = d.get("scaling", {})
    targeted = d.get("targeted", {})
    incremental = d.get("incremental", {})
    modes = d.get("modes", {})
    port = d.get("portability", {})
    search = d.get("search", {})
    serving = d.get("serving", {})
    verify = d.get("verification", {})
    metrics = d.get("metrics", {})
    workflow = d.get("workflow", {})
    v420 = d.get("v420", {})
    opinion = d.get("opinion", {})
    optim = d.get("optimisation", {}) or {}
    supp = d.get("supplementary", {}) or {}
    v422 = d.get("v422", {}) or {}
    v423 = d.get("v423", {}) or {}
    v424 = d.get("v424", {}) or {}
    life = (v424.get("lifecycle") or life)
    meta = d.get("meta", {})
    def _cur(mode):
        f = (v422.get("full") or {}).get(mode, {}) or {}
        st = (v422.get("settled") or {}).get(mode, {}) or {}
        se = (v422.get("search") or {}).get(mode, {}) or {}
        b = (f.get("build") or {}).get("seconds")
        rss = (f.get("build") or {}).get("rss_mib")
        tot = f.get("total_seconds")
        tgt = st.get("targeted_forced_s")
        smooth = st.get("smooth")
        return {
            "build_min": (int(b / 6.0 + 0.5) / 10.0) if b is not None else None,
            "build_s": b, "rss_gib": (rss / 1024.0) if rss is not None else None,
            "pipeline_min": round(tot / 60.0, 1) if tot is not None else None,
            "prep_s": (f.get("prepare") or {}).get("seconds"), "search_s": (f.get("search") or {}).get("seconds"),
            "sitemaps_s": (f.get("sitemaps") or {}).get("seconds"), "prep_rss": (f.get("prepare") or {}).get("rss_mib"),
            "search_db": f.get("search_db_bytes"),
            "target_ms": round(tgt * 1000) if tgt is not None else None,
            "target_touch_ms": round((st.get("targeted_s") or 0) * 1000) if st.get("targeted_s") is not None else None,
            "settled_median": st.get("settled_median"), "settled_s": st.get("settled_s") or [],
            "settled_rebuilt": st.get("settled_rebuilt") or [], "first_s": st.get("first_s"),
            "first_rebuilt": st.get("first_rebuilt"), "dirty_s": st.get("dirty_s"), "dirty_rebuilt": st.get("dirty_rebuilt"),
            "status_s": st.get("status_s"), "single": se.get("single") or {}, "classes": se.get("classes") or {},
            "scaling": se.get("scaling") or [],
        }
    cur = {m: _cur(m) for m in ("faithful", "agent")}
    fc = fin.get("counts", {}) or {}
    total_records = fc.get("raw_occurrences", an.get("records", 17361470))
    unique = fc.get("unique", an.get("unique_record_ids", 17356747))
    units = fc.get("units") or an.get("units", {})
    types = fc.get("types") or an.get("types", {})
    if fin.get("snapshot"):
        for fk in ("objects", "bytes", "generated", "manifest_sha256", "aggregate_sha256"):
            if fin["snapshot"].get(fk) is not None:
                raw[fk] = fin["snapshot"][fk]
    top_units = sorted(units.items(), key=lambda kv: -kv[1])[:12]

    # Build HTML
    nav = [("executive-summary","Summary"),("current-results","v4.24 results")]
    if fin_html:
        nav.append(("final-correctness-and-reliability-round","Final round"))
    nav += [("hardware-scaling","Hardware scaling"),("corpus-scope-and-record-inventory","Corpus"),("data-provenance-licensing-and-acquisition","Provenance"),("existing-architecture-and-migration-feasibility","Feasibility"),("faithful-migration-architecture","Faithful"),("agent-optimised-migration-architecture","Agent"),("full-publication-performance","Historical v4.21"),("v4-22-detailed-evidence","v4.22 evidence"),("v4-23-historical-evidence","v4.23 evidence"),("operational-and-production-considerations","Operations"),("known-limitations","Limitations"),("reproduction-instructions-and-raw-evidence","Reproduce"),("independent-engineering-opinion","Opinion")]
    nav_html = "".join(f'<a href="#{k}">{esc(v)}</a>' for k, v in nav)
    f24 = v424.get("full", {}) or {}
    vf24 = f24.get("faithful", {}) or {}
    va24 = f24.get("agent", {}) or {}
    def mins(sec):
        return f"{float(sec)/60.0:.1f}" if sec is not None else "-"
    def gib(mibv):
        return f"{float(mibv)/1024.0:.1f}" if mibv is not None else "-"
    fb_min = mins((vf24.get("build") or {}).get("seconds"))
    ab_min = mins((va24.get("build") or {}).get("seconds"))
    fb_sec = (vf24.get("build") or {}).get("seconds") or 1
    ab_sec = (va24.get("build") or {}).get("seconds") or 1
    max_b = max(fb_sec, ab_sec)
    fbar = int(430 * fb_sec / max_b)
    abar = int(430 * ab_sec / max_b)
    f_rss_gib = gib((vf24.get("build") or {}).get("rss_mib"))
    a_rss_gib = gib((va24.get("build") or {}).get("rss_mib"))
    use_fin = bool(fin)
    fin_hm = fin.get("highmem") or {}
    fin_ref = fin.get("reference_fullbuild") or {}
    fin_cancel = fin.get("cancellation") or {}
    settled_row = "31.2 s at 32-90 GiB; 439.6 s at 16 GiB (agent final round)" if use_fin else "103.8 s / 95.3 s (zero pages rebuilt)"
    settled_grid = "31.2 s at >=32 GiB" if use_fin else "103.8 s / 95.3 s"
    host_grid = "8 vCPU/32 GiB; 4 vCPU/90 GiB" if use_fin else "8 dedicated vCPU · 32 GiB"
    ref_min = f"{float(fin_ref.get('wall_s') or 0)/60:.1f}" if fin_ref else None
    ref_rss = f"{float(fin_ref.get('max_rss_kib') or 0)/1024/1024:.2f}" if fin_ref else None
    if use_fin:
        hero_lede = f'Two independent <strong>Nift v4.24.0</strong> migrations of the Smithsonian Open Access EDAN metadata repository: a faithful human-oriented catalogue and an agent-optimised compact publication. The 8-vCPU/32-GiB reference builds took <strong>{fb_min} minutes faithful</strong> and <strong>{ab_min} minutes agent</strong>; a final 4-vCPU/90-GiB agent reference rebuild took <strong>{ref_min} minutes</strong> at <strong>{ref_rss} GiB</strong> peak RSS. v4.24 restores <strong>51 ms / 10.3 MiB</strong> targeted record builds, resumes complete-corpus SIGTERM cancellations with zero unnecessary rebuilds and exact restored output, and fixes the duplicate-canonical restoration/search defect. Settled global validation is <strong>31.2 s</strong> at 32 GiB or more, but <strong>439.6 s</strong> at 16 GiB; the measured working set is <strong>31.4 GiB</strong> and a cold pass still costs ~142-144 s.'
        indep_extra = 'Full-corpus cancellation takes about 95-99 s to exit after SIGTERM at 17.4M pages, and global validation remains a ~31 s warm / ~144 s cold pass at 32 GiB or more.'
    else:
        hero_lede = f'Two independent <strong>Nift v4.24.0</strong> migrations of the Smithsonian Open Access EDAN metadata repository: a faithful human-oriented catalogue and an agent-optimised compact publication. Both generated every unique record once on an 8-dedicated-vCPU / 32 GiB Linode in <strong>{fb_min} minutes faithful</strong> and <strong>{ab_min} minutes agent</strong>. v4.24 restores <strong>51 ms / 10.3 MiB</strong> targeted record builds on the complete projects, supports graceful cancellation, and certifies full-corpus update batches. Settled global validation is still about <strong>104 s faithful / 95 s agent</strong>; 64-128 GiB and 16-32 vCPU plans remained account-plan restricted, and full-build peak RSS measured {f_rss_gib} / {a_rss_gib} GiB.'
        indep_extra = 'Full-build memory increases measured on this host remain a practical constraint, global validation still costs ~95-104 s, and broad search ranking remains unfinished.'
    hero_plate = f'''<figure class="plate"><svg viewBox="0 0 640 450" role="img" aria-label="Archival catalogue ledger and specimen tags representing the Smithsonian Open Access collection migration">
<rect width="640" height="450" fill="#100f0b"/>
<g opacity=".85"><rect x="26" y="28" width="588" height="394" rx="6" fill="#15130e" stroke="#4c4331"/><path d="M26 96H614M26 164H614M26 232H614M26 300H614M26 368H614" stroke="#2d281d"/><path d="M92 28V422M292 28V422M438 28V422" stroke="#2d281d"/></g>
<text x="46" y="58" fill="#d6a14a" font-family="monospace" font-size="10" letter-spacing="1.6">SMITHSONIAN OPEN ACCESS · EDAN REGISTER · V4.24.0</text>
<text x="46" y="132" fill="#f6efdf" font-family="Georgia,serif" font-size="32">{n(unique)}</text>
<text x="46" y="154" fill="#a89d85" font-family="monospace" font-size="10">UNIQUE RECORDS · 52 UNITS · CC0 METADATA</text>
<g font-family="monospace" font-size="10" fill="#d9ceb8">
<text x="46" y="188">V4.24 FULL BUILD · FAITHFUL</text><text x="594" y="188" text-anchor="end">{esc(fb_min)} min</text>
<rect x="46" y="198" width="430" height="8" rx="3" fill="#211d15"/><rect x="46" y="198" width="{fbar}" height="8" rx="3" fill="#d6a14a"/>
<text x="46" y="224">V4.24 FULL BUILD · AGENT</text><text x="594" y="224" text-anchor="end">{esc(ab_min)} min</text>
<rect x="46" y="234" width="430" height="8" rx="3" fill="#211d15"/><rect x="46" y="234" width="{abar}" height="8" rx="3" fill="#8fa276"/>
<text x="46" y="260">PEAK BUILD RSS · FAITHFUL / AGENT</text><text x="594" y="260" text-anchor="end">{esc(f_rss_gib)} / {esc(a_rss_gib)} GiB</text>
<text x="46" y="286">TARGETED RECORD · V4.24 / V4.23</text><text x="594" y="286" text-anchor="end">51 ms / 4.05 s</text>
<rect x="46" y="296" width="430" height="8" rx="3" fill="#211d15"/><rect x="46" y="296" width="18" height="8" rx="3" fill="#c56d3d"/>
</g>
<g transform="translate(46 330)">
<rect width="170" height="66" rx="3" fill="#1d1a13" stroke="#4c4331"/><text x="10" y="18" fill="#d6a14a" font-family="monospace" font-size="9">TAG · TARGETED RECORD</text><text x="10" y="38" fill="#f6efdf" font-family="Georgia,serif" font-size="17">51 ms · 10 MiB</text><text x="10" y="55" fill="#a89d85" font-family="monospace" font-size="9">RESTORED V4.24 FIX</text>
</g>
<g transform="translate(232 330)">
<rect width="170" height="66" rx="3" fill="#1d1a13" stroke="#4c4331"/><text x="10" y="18" fill="#8fa276" font-family="monospace" font-size="9">TAG · FULL PUBLICATION</text><text x="10" y="38" fill="#f6efdf" font-family="Georgia,serif" font-size="17">{esc(fb_min)} / {esc(ab_min)} min</text><text x="10" y="55" fill="#a89d85" font-family="monospace" font-size="9">8 vCPU · 32 GiB · 17.36M</text>
</g>
<g transform="translate(418 330)">
<rect width="176" height="66" rx="3" fill="#1d1a13" stroke="#4c4331"/><text x="10" y="18" fill="#c56d3d" font-family="monospace" font-size="9">TAG · MEDIA POLICY</text><text x="10" y="38" fill="#f6efdf" font-family="Georgia,serif" font-size="19">Metadata only</text><text x="10" y="55" fill="#a89d85" font-family="monospace" font-size="9">NO BINARIES · NO HOTLINKING</text>
</g>
</svg></figure>'''

    parts = []
    parts.append(f'<header class="mast"><div class="wrap"><a class="brand" href="@path(\'sites/smithsonian/\')"><i aria-hidden="true"></i><span>Nift Labs · Smithsonian Open Access</span></a><nav aria-label="Report sections">{nav_html}</nav><a class="back" href="@path(\'sites/\')">← All experiments</a></div></header>')
    parts.append('<main id="main">')
    # Hero
    parts.append(f'''<section class="hero"><div class="wrap hero-grid"><div>
<p class="eyebrow">Collection-scale migration study · Smithsonian Open Access · v4.24 update · December 2026</p>
<h1>{n(unique)} records.<br><em>America's attic, maintained at millisecond scale.</em></h1>
<p class="lede">{hero_lede}</p>
<p class="independent"><strong>Read this first.</strong> Unofficial Nift Labs experiment, not affiliated with or endorsed by the Smithsonian Institution. The Smithsonian's live collection search, APIs and museum websites were not reproduced, scraped or load-tested. Metadata only: no image, audio, video or 3D binaries are stored, redistributed or hotlinked. Counts distinguish raw metadata records, unique identifiers and public website routes; they are not Smithsonian total holdings. {indep_extra} Broad search ranking remains unfinished.</p>
<p class="actions"><a class="button" href="#current-results">Current v4.24 results</a><a class="button alt" href="#hardware-scaling">Hardware scaling</a><a class="button alt" href="#v4-22-detailed-evidence">v4.22 history</a><a class="button alt" href="#independent-engineering-opinion">Engineering opinion</a></p>
</div>{hero_plate}</div></section>''')

    # 1 Summary
    sum_rows = [
        ["Genuine raw metadata records acquired", n(total_records)],
        ["Unique record identifiers published", n(unique)],
        ["Contributing Smithsonian units", n(len(units))],
        ["Full v4.24 Nift build · faithful", f"{fb_min} min · {f_rss_gib} GiB peak RSS"],
        ["Full v4.24 Nift build · agent", f"{ab_min} min · {a_rss_gib} GiB peak RSS"],
        ["Targeted record build · v4.24 / v4.23 / historical v4.22", "51 ms / 4.05 s / 34 ms"],
        ["Complete v4.24 pipeline · faithful / agent", f"{mins((vf24.get('complete_seconds') or 0))} / {mins((va24.get('complete_seconds') or 0))} min including preparation, search and sitemaps"],
        ["Settled global no-op", settled_row],
        ["Verification", "complete v4.24 outputs checked; faithful full-tree verification passed"],
    ]
    body = '<div class="grid4">'
    for label, val in [
        ("Collection records", n(unique)),
        ("v4.24 full build · faithful / agent", f"{fb_min} / {ab_min} min"),
        ("Peak RSS (GiB) · faithful / agent", f"{f_rss_gib} / {a_rss_gib}"),
        ("Targeted record build", "51 ms · 10.3 MiB"),
        ("Settled no-op", settled_grid),
        ("Build hosts", host_grid),
        ("Media binaries", "0"),
    ]:
        body += f'<div class="stat"><b>{esc(val)}</b><span>{esc(label)}</span></div>'
    body += '</div>'
    body += table(["Measure", "Result"], sum_rows, "Current verified results (v4.24.0; faithful / agent where paired)")
    mem_head = [
        ['Agent reference full-build peak process RSS', '14.68 GiB (15,395,056 KiB)'],
        ['Corresponding cgroup memory peak on the 90 GiB host', '62.8 GiB (67.4 GB decimal; 67,403,284,480 bytes)'],
        ['Settled global validation working set', '~31.4 GiB (about 8.8 GiB file cache + 22.7 GiB kernel slab at the 32 GiB limit)'],
        ['Faithful recovery peak process RSS', '19.64 GiB (20,590,972 KiB)'],
        ['Agent recovery peak process RSS', '16.44 GiB (17,241,284 KiB)'],
    ]
    body += table(['Memory measurement', 'Result'], mem_head, 'Memory sizing summary: process RSS, cgroup total and validation working set')
    body += '<p class="note">These measurements are not interchangeable. Nift process RSS is the process peak reported by GNU time. Total cgroup memory also includes reclaimable filesystem caches and kernel metadata caches (dentries and inodes); the 62.8 GiB (67.4 GB) build cgroup peak therefore does <strong>not</strong> mean a machine needs that much physical RAM to complete a build, as successful 32 GiB full builds demonstrate. The ~31.4 GiB validation working set is the cgroup-resident cache/kernel metadata required to avoid repeated reclaim during a global pass. Recovery headroom (19.64 / 16.44 GiB process RSS, plus reclaimable caches and kernel metadata) is separate from both fresh-build RSS and total system memory consumption.</p>'
    body += '<p class="note">Paired values are faithful / agent unless labelled otherwise. Native targeted generation is the Nift command latency for an explicitly requested page; complete publication includes preparation, rendering, search maintenance, sitemaps and deployment. Cross-run host differences are explicit; same-host subset comparisons are included in the current results.</p>'
    if use_fin:
        finding = '<strong>Final finding.</strong> Official Nift v4.24.0 generated both complete 17,359,996-record migrations (superseding the earlier headline). The duplicate-canonicalisation defect that moved non-canonical NMAA copies and broke restoration/search units is fixed and covered by regression tests. On 90 GiB hosts with 4 vCPUs, the agent reference full build took ' + ref_min + ' min at ' + ref_rss + ' GiB peak RSS. A 50% full-corpus SIGTERM cancellation preserved all completed pages on both implementations, then an ordinary build resumed exactly the remainder with zero unnecessary rebuilds and zero sampled hash changes. Controlled memory limits show a ~31.4 GiB working set: 32 GiB or more settles at ~31 s warm while 16 GiB thrashes at ~440 s. Full-corpus maintenance results are in the Final correctness and reliability round below.'
        limits = '<strong>Candid limits.</strong> Full-corpus cancellation takes about 95-99 s from SIGTERM to process exit, not the sub-second latency measured on 100k subsets. Resumed full builds peak at 19.64 GiB (faithful) and 16.44 GiB (agent) peak process RSS, above fresh-build peak process RSS (14.83 / 13.29 GiB on 8 vCPUs; 14.68 GiB final agent reference). These are process peaks, not total system memory consumption (kernel slab, dentries and file caches are additional). Warm global validation remains ~31 s and cold validation ~142-144 s at 32 GiB or more; 90 GiB does not remove that pass. The 16/32/64 GiB sweep used the agent project only; broad search ranking remains out of scope. Metadata only; no Smithsonian contact or endorsement.'
    else:
        finding = '<strong>Current finding.</strong> Official Nift v4.24.0 generated both complete 17.36M-record migrations on 8 dedicated vCPUs / 32 GiB, restored millisecond targeted builds (51 ms / 10.3 MiB versus 4.05 s / 4.0 GiB with v4.23 on the same complete project), and kept both 100k VM builds byte-identical with 2.0–3.2× speedups over legacy. Full-corpus 10,000-record update and batch publication pipelines, graceful cancellation with zero unnecessary rebuilds, and the search facet-accounting regression are verified. Existing Smithsonian collection systems and dynamic services can remain authoritative.'
        limits = '<strong>Candid limits.</strong> The 5M-fixture 44% v4.24 memory reduction did not translate into lower measured 17.36M full-build peak RSS on this 8-vCPU/32 GiB host (14.8 GiB faithful / 13.3 GiB agent); full builds still pressure a 16 GiB machine. Global settled validation remains ~95–104 s (32 GiB), and 64–128 GiB / 16–32 vCPU plans were blocked by Linode account limits, so the proposed larger hardware experiment remains unresolved. Broad search ranking was not re-optimised, and faithful full-corpus maintenance measurements after the 32 GiB build were scoped to the complete faithful verification/targeted suite with the remaining maintenance matrix on 100k subsets and the complete agent project.'
    body += callout(finding, "ok")
    body += callout(limits, "warn")
    parts.append(chapter("01", "Executive summary", body, "Summary"))

    # 2 Current results — v4.24 campaign
    v = v424
    cf = (v.get("full") or {}).get("faithful", {}) or {}
    ca = (v.get("full") or {}).get("agent", {}) or {}
    ch23 = (v.get("full") or {}).get("historical_v423", {}) or {}
    ch22 = (v.get("full") or {}).get("historical_v422", {}) or {}
    ci = v.get("incremental") or {}
    cif = ci.get("faithful", {}) or {}
    cia = ci.get("agent", {}) or {}
    tg = v.get("targeted") or {}
    tgf = tg.get("faithful", {}) or {}
    tga = tg.get("agent", {}) or {}
    tr = v.get("targeted_regression") or {}
    vmt = v.get("vm") or {}
    modesv = v.get("modes") or {}
    portav = v.get("portability") or {}
    can = v.get("cancel") or {}
    thv = v.get("threads") or {}
    thr = thv.get("rows") or {}
    updates = v.get("updates") or {}
    batch = v.get("batch") or {}
    snapv = v.get("snapshot") or {}
    sopt = v.get("sitemap_optimisation") or {}
    cplans = (v.get("plan_limits_sydney") or []) + (v.get("plan_limits_probe") or [])
    cb = '<p class="eyebrow">Current verified capabilities · Nift v4.24.0</p>'
    if use_fin:
        cb += callout('<strong>Archived initial-campaign record.</strong> This chapter preserves historical measurements from the initial 28 December v4.24 campaign. Its narrative, the old ~95-104 s global-validation claims, the 100k-subset cancellation coverage, incomplete restoration counts and the account-plan limitation are historical where superseded by the <a href="#final-correctness-and-reliability-round">Final correctness and reliability round</a>. The initial campaign\'s preparation evidence already recorded 17,359,996 unique records / 17,364,719 raw occurrences from the v4.24 acquisition even though the first report headline mistakenly displayed the earlier 17,356,747 count; the headline below is rendered with the corrected 17,359,996 figure. Use the Final round chapter for current conclusions.', 'warn')
    cb += '<p>These are verified results from the initial v4.24 campaign for both complete ' + n(unique) + '-record migrations using the official Nift v4.24.0 release binary (Linux x86_64 archive SHA-256 <span class="mono">' + esc((v.get("bin") or {}).get("archive_sha256", "-")) + '</span>; extracted executable SHA-256 <span class="mono">' + esc((v.get("bin") or {}).get("binary_sha256", "-")) + '</span>). The full builds ran on a dedicated 8-vCPU / 32 GiB Linode in us-sea and processed the v4.24 acquisition (17,359,996 unique records; 17,364,719 raw occurrences); historical v4.23 full builds ran on shared 6-vCPU / 16 GiB Sydney hosts against the earlier acquisition (17,356,747 unique records; 17,361,470 raw occurrences), so both corpus counts and hardware differ across campaigns and cross-campaign full-build wall times are indicative rather than controlled A/B measurements. Same-host 100k subset and same-project targeted comparisons are used for controlled comparisons.</p>'
    cb += '<div class="grid4"><div class="stat"><b>' + n(unique) + '</b><span>Verified records</span></div><div class="stat"><b>' + dur((cf.get("build") or {}).get("seconds")) + ' / ' + dur((ca.get("build") or {}).get("seconds")) + '</b><span>Full Nift build · faithful / agent</span></div><div class="stat"><b>' + dur(cif.get("noop_median_s")) + ' / ' + dur(cia.get("noop_median_s")) + '</b><span>Settled global no-op · faithful / agent</span></div><div class="stat"><b>' + str(tr.get("full_v424_ms", 51)) + ' ms</b><span>v4.24 targeted record (v4.23: ' + dur(tr.get("full_v423_s")) + ')</span></div></div>'
    rows = []
    for label, x in [("Faithful v4.24", cf), ("Agent v4.24", ca)]:
        pr = x.get("prepare") or {}; bu = x.get("build") or {}; se = x.get("search") or {}; sm = x.get("sitemaps") or {}
        rows.append([esc(label), f"{dur(pr.get('seconds'))} · {mib(pr.get('rss_mib'))}", f"{dur(bu.get('seconds'))} · {mib(bu.get('rss_mib'))}", f"{dur(se.get('seconds'))} · {mib(se.get('rss_mib'))}", f"{dur(sm.get('seconds'))} · {mib(sm.get('rss_mib'))}", dur(x.get("complete_seconds"))])
    for label, x in [("Faithful historical v4.23 (6 shared vCPU/16 GiB)", ch23.get("faithful") or {}), ("Agent historical v4.23 (6 shared vCPU/16 GiB)", ch23.get("agent") or {})]:
        rows.append([esc(label), f"{dur(x.get('prepare_s') or (x.get('prepare') or {}).get('seconds'))}", f"{dur(x.get('build_s') or (x.get('build') or {}).get('seconds'))} · {mib(x.get('rss_mib') or (x.get('build') or {}).get('rss_mib'))}", dur(x.get('search_s') or (x.get('search') or {}).get('seconds')), dur(x.get('sitemaps_s') or (x.get('sitemaps') or {}).get('seconds')), dur(x.get('complete_s') or x.get('complete_seconds'))])
    cb += table(["Run", "Prepare", "Nift full build", "Search build", "Sitemaps", "Complete pipeline"], rows, f"Initial v4.24 publication ({n(unique)} records, v4.24 acquisition) versus preserved v4.23 baseline (17,356,747 records, earlier acquisition) on different hosts")
    cb += '<p class="note">v4.24 full builds used <span class="mono">NIFT_VM_TEMPLATES=fallback</span>. Faithful complete output verification passed (Go fast-files structural/counting verifier over every context, route and output inventory plus 240-record content sample and final search/sitemap/accessibility checks: ' + dur((cf.get("verify") or {}).get("seconds")) + ' · ' + mib((cf.get("verify") or {}).get("rss_mib")) + '). Agent structural verification passed (17,359,996 records, 59 page routes, 0 missing/extra; fast-files output inventory 0 missing/extra); after rebuilding the search index from maintained source (438.1 s), final search/sitemap/accessibility support checks passed (607.5 s / 6.66 GiB). v4.24 full-build peak process RSS was ' + mib((cf.get("build") or {}).get("rss_mib")) + ' faithful / ' + mib((ca.get("build") or {}).get("rss_mib")) + ' agent; sampled process-tree peaks were ' + mib((cf.get("build") or {}).get("sampled_peak_tree_rss_mib")) + ' / ' + mib((ca.get("build") or {}).get("sampled_peak_tree_rss_mib")) + '. Although v4.24 reduced peak RSS by 44% on a 5M fixture, that reduction did not translate into lower measured full-corpus process peak here, and both builds still exceed a 16 GiB working comfort zone.</p>'
    # Global incremental
    cb += '<h3>Global incremental validation and the memory cliff</h3>'
    grows = [
        ["Faithful v4.24", dur(cif.get("noop_median_s")), mib(cif.get("noop_rss_mib")), "-", dur((ch23.get("faithful") or {}).get("settled_median_s") or (ch23.get("faithful") or {}).get("settled", {}).get("noop_median_s"))],
        ["Agent v4.24", dur(cia.get("noop_median_s")), mib(cia.get("noop_rss_mib")), "-", dur((ch23.get("agent") or {}).get("settled_median_s") or (ch23.get("agent") or {}).get("settled", {}).get("noop_median_s"))],
    ]
    cb += table(["Mode", "Settled warm no-op", "Warm no-op RSS", "Cold no-op", "v4.23 historical settled (6 shared vCPU/16 GiB)"], grows, "Full-corpus settled global validation on 8 dedicated vCPUs / 32 GiB; clean authoritative fast path")
    cb += '<p class="note">Compact authoritative state was measured on both complete projects: in the initial campaign faithful 103.8 s / 2.75 GiB, agent 95.3 s / 1.56 GiB (zero rebuilt pages). The final round re-measured controlled limits and found a ~31.4 GiB working set: 32, 64 and 90 GiB settle at ~31.2-31.8 s warm, whereas 16 GiB thrashes at 439.6 s; cold passes cost ~142-144 s at 32 GiB or more. The account-plan restriction recorded in this dated paragraph was resolved in the final round with two temporary 4-vCPU/90-GiB hosts.</p>'
    # Hardware scaling
    cb += '<div id="hardware-scaling"></div><h3>Hardware scaling and account plan limits</h3>'
    pl_rows = []
    seen = set()
    for r in cplans:
        key = (r.get("plan"), r.get("region"))
        if key in seen: continue
        seen.add(key)
        if r.get("status") == 400:
            pl_rows.append([esc(r.get("plan")), esc(r.get("region")), "400", "Account plan limit: deployment prevented; contact Support with plan name"])
        elif r.get("status") == 200:
            pl_rows.append([esc(r.get("plan")), esc(r.get("region")), "200", "Allowed (campaign did not keep additional probe host)"])
    cb += '<p>In the <em>initial</em> campaign only 8 dedicated vCPUs and 32 GiB RAM could be provisioned: <span class="mono">g8-dedicated-32-8</span> in us-sea at $0.42/h plus a 1 TiB volume at $0.14/h. The requested 16-vCPU/64 GiB and 32-vCPU/128 GiB newer-generation instances were rejected by Linode account plan limits in both us-sea and Sydney (ap-southeast). The exact rejected plan IDs, regions and API responses are retained in the evidence (summarised below). The final round subsequently provisioned two temporary 4-vCPU / 90 GiB <span class="mono">g7-highmem-4</span> hosts for the memory, cancellation and maintenance experiments; no 32-core full build was run.</p>'
    if pl_rows:
        cb += table(["Plan ID", "Region", "API status", "Observed result"], pl_rows[:24], "Linode plan probes relevant to larger-hardware campaign goals")
    # thread scaling table/graphs
    if thr:
        trows = []
        for m in ("faithful", "agent"):
            for x in thr.get(m) or []:
                trows.append([esc(m), str(x.get("threads")), dur(x.get("build_s"), 3), n(x.get("build_rss_mib")), dur(x.get("noop_s"), 3), f"{((112230 if m == 'faithful' else 101167) / (x.get('build_s') or 1)):,.0f}" if x.get("build_s") else "-"])
        cb += table(["Mode", "Threads", "100k full build", "Build RSS MiB", "100k warm no-op", "Pages/s"], trows, "Clean 100k-page subset full-build and no-op scaling on the same 8-vCPU/32 GiB host")
        order = sorted(set(int(x.get("threads")) for m in ("faithful", "agent") for x in (thr.get(m) or []) if x.get("threads") is not None))
        groups = []
        for t in order:
            vals = []
            for m in ("faithful", "agent"):
                found = next((x for x in (thr.get(m) or []) if int(x.get("threads", -1)) == t), None)
                vals.append(found.get("build_s") if found else 0)
            groups.append((f"{t} threads", vals))
        cb += '<figure class="figure"><p class="chart-title">100k full build wall time by configured threads</p>' + grouped_bars_svg(groups, [{"label":"Faithful · 112,230 routes","color":"#d6a14a"},{"label":"Agent · 101,167 routes","color":"#8fa276"}], "100k-page full build versus build-threads (8-vCPU host)", lambda v: dur(v, 2)) + '<figcaption>Both migrations scale to 4–8 threads and then saturate; 12–32 threads are oversubscribed on an 8-vCPU host and do not improve wall time. Peak RSS stays roughly 100–180 MiB across thread counts; the 100k subset fits comfortably in memory. The 1-thread faithful value is the warm repeat; the initial first-run cold-cache value was higher and is retained in raw evidence.</figcaption></figure>'
        cb += '<p class="note">On the complete 17.36M projects, 8 dedicated vCPUs generated faithful in 74.4 minutes and agent in 77.8 minutes; historical v4.23 on 6 shared vCPUs/16 GiB took 79.1 / 136.3 minutes. The agent improvement is consistent with both the dedicated host and v4.24 changes; this campaign cannot separate those contributions because larger/smaller dedicated hosts were unavailable. A 16-vCPU/64 GiB or 32-vCPU/128 GiB full build remains unmeasured.</p>'
    # Target builds
    cb += '<h3>Restored millisecond targeted builds</h3>'
    trows = []
    labels_tg = [("root_target","Root target (nift build /)"),("collection_target","Collection page"),("unit_page_target","Institution/unit page"),("record_target_current","Single record target"),("ten_targets","10 explicit targets"),("hundred_targets","100 explicit targets"),("record_target_edit","Single record after context edit"),("record_target_restore","Single record restore"),("record_target_after_global_validation","Single record after global validation"),("record_target_after_tracking_mutation","Single record after track mutation"),("root_target_after_tracking_mutation","Root after track mutation")]
    for m, dd in (("faithful", tgf), ("agent", tga)):
        runs = dd.get("runs") or {}
        for key, label in labels_tg:
            x = runs.get(key)
            if not x: continue
            trows.append([esc(m), esc(label), f"{x.get('ms', '-')} ms", f"{x.get('max_rss_mib', '-')} MiB", str(x.get("built", "-")), str(x.get("built_kind", "-"))])
    if trows:
        cb += table(["Mode", "Targeted operation on complete 17.36M project", "Wall time", "Peak RSS", "Built", "Result"], trows, "Nift v4.24.0 targeted build validation (complete projects)")
    cb += '<p class="note">v4.24 restores targeted builds on the complete projects: single-record and root/collection targets measure ~51–102 ms at ~10 MiB RSS; ten targets ~152 ms and 100 targets ~1.0–1.7 s. Context edit and restore both pass, markers appear, restored output hashes match, and target performance stays in the tens of milliseconds after global validation and tracking mutations. v4.23 on the same complete faithful project measured ' + dur(tr.get("full_v423_s")) + ' / ' + mib(tr.get("full_v423_rss_mib")) + ' (median of same-session samples ' + ", ".join(f"{x:.2f} s" for x in (tr.get("full_v423_samples_s") or []) if x) + '); historical v4.22 measured 0.034 s / 10.8 MiB. The improvement is about 80× in wall time and ~390× in memory versus v4.23, and near the historical v4.22 baseline. The list-total overhead of the measurement harness means 51 ms is an upper bound on Nift command latency; the release-fixture measurements show ~10 ms native.</p>'
    # incremental modes / vm
    cb += '<h3>VM templating, incremental modes and cache portability</h3>'
    vmrows = []
    for m in ("faithful", "agent"):
        x = vmt.get(m) or {}
        vt = x.get("vm_threads") or {}
        vmrows.append([esc(m), dur(x.get("legacy_build_s")), dur((vt.get("8") or {}).get("build_s")), mib(x.get("legacy_rss_mib")), mib((vt.get("8") or {}).get("rss_mib")), str((x.get("parity") or {}).get("identical")), str((x.get("parity") or {}).get("mismatches")), dur(x.get("targeted_s"), 3), str(x.get("edit_marker")), str(x.get("restore_hash"))])
    if vmrows:
        cb += table(["Mode", "Legacy 100k build", "VM t=8 build", "Legacy RSS", "VM RSS", "Byte parity", "Mismatches", "VM targeted", "Edit marker", "Restore hash"], vmrows, "100k-page legacy versus VM renderer comparison (v4.24.0, 8-vCPU host)")
        vmt_rows = []
        for m in ("faithful", "agent"):
            for t, y in sorted(((vmt.get(m) or {}).get("vm_threads") or {}).items(), key=lambda kv: int(kv[0])):
                vmt_rows.append([esc(m), str(t), dur(y.get("build_s"), 2), n(y.get("rss_mib"))])
        cb += table(["Mode", "VM threads", "VM full build", "VM RSS MiB"], vmt_rows, "100k VM build scaling on 8-vCPU host")
        cb += '<p class="note">On the representative 100,000-record subsets of both migrations, VM outputs were byte-identical to legacy (112,232 faithful / 101,169 agent files checked). Byte-equivalence was not re-verified across the entire 17.36M-record corpus. VM is faster at every thread count on this host; legacy t=8 reference builds in the same script took ' + dur((vmt.get("faithful") or {}).get("legacy_build_s")) + ' faithful and ' + dur((vmt.get("agent") or {}).get("legacy_build_s")) + ' agent.</p>'
    if modesv:
        mrows = []
        for m in ("faithful", "agent"):
            for mode, x in (modesv.get(m) or {}).items():
                ed = x.get("edits") or {}
                mrows.append([esc(m), esc(mode), dur(x.get("mode_init_wall_s")), dur(x.get("noop_median_s"), 3), dur((ed.get("1") or {}).get("update"), 3), dur((ed.get("100") or {}).get("update"), 3), dur((ed.get("1000") or {}).get("update"), 3), f"{((ed.get('1000') or {}).get('restored') or '-')} / {((ed.get('1000') or {}).get('markers') or '-')}"])
        cb += table(["Mode", "Incremental mode", "State init", "No-op median", "1-record edit", "100-record edit", "1,000-record edit", "Restored / markers"], mrows, "modified, hash and hybrid incremental modes on 100k subsets")
    if portav:
        prow = []
        for m in ("faithful", "agent"):
            for mode, x in (portav.get(m) or {}).items():
                cor = x.get("corrupted") or {}
                inc = x.get("incremental_recovery") or {}
                prow.append([esc(m), esc(mode), dur(x.get("warm_noop_s"), 3), dur(x.get("relocated_noop_s"), 3), dur(x.get("changed_mtimes_s"), 3), dur(x.get("missing_cache_s"), 3), str(cor.get("recovered")), str(inc.get("marker_ok")) + "/" + str(inc.get("restore_ok"))])
        cb += table(["Mode", "Incremental mode", "Warm no-op", "Relocated no-op", "Changed mtimes", "Missing cache", "Corrupt metadata recovered", "Prep marker/restore"], prow, "Cache portability and recovery on 10k-record subsets (relocation, timestamp churn, removed metadata, interrupted builds, incremental preparation recovery)")
        cb += '<p class="note">Portability checks pass for all modes on both implementations: relocation preserves hashes, changed context mtimes are handled according to mode (modified rebuilds when mtimes change; hash/hybrid avoid unnecessary rebuilds), missing caches and corrupted metadata recover, interrupted builds resume, and incremental preparation markers restore. The 10k subset is used for portability because copying the full 17.36M tree is a storage operation; v4.23 full-corpus relocation evidence remains historical.</p>'
    # updates/adds
    if updates or batch or sopt:
        cb += '<h3>Full-corpus updates, batch additions/deletions and sitemaps</h3>'
        if updates:
            urows = []
            for m, mv in updates.items():
                for nrec, x in (mv.get("updates") or {}).items():
                    urows.append([esc(m), str(nrec), dur(x.get("wall_s")), dur(x.get("prepare_s"), 3), dur(x.get("nift_s"), 3), dur(x.get("search_s"), 3), str(x.get("marked")), str(x.get("restored_hashes")) + "/" + str(x.get("hash_total")), esc(x.get("scope", "complete"))])
            if urows:
                cb += table(["Mode", "Records", "Update wall", "Prepare", "Nift", "Search", "Marked outputs", "Restored hashes", "Scope"], urows, "Historical initial-campaign update/restore pipeline; restoration counts are superseded by the Final correctness and reliability round")
        if batch:
            brows = []
            for m, mv in batch.items():
                for op in ("add", "deladded", "delbase", "restorebase"):
                    for nrec, x in (mv.get(op) or {}).items():
                        if isinstance(x, dict):
                            brows.append([esc(m), esc(op), str(nrec), dur(x.get("wall_s")), dur(x.get("prepare_s"), 3), dur(x.get("nift_s"), 3), dur(x.get("search_s"), 3), dur(x.get("sitemaps_s"), 3), esc(x.get("scope", "complete")), str(x.get("ok", "-"))])
            if brows:
                cb += table(["Mode", "Operation", "Records", "Pipeline wall", "Prepare", "Nift", "Search", "Sitemaps", "Scope", "Verified"], brows, "Historical initial-campaign batch add/delete pipelines (mostly subset evidence); superseded for complete-corpus restoration by the Final correctness and reliability round")
        if sopt:
            cb += '<p class="note">' + esc(sopt.get("note", "")) + '</p>'
            sr = sopt.get("rows") or []
            if sr:
                cb += table(["Sitemap workload", "v4.23 script", "v4.24 shard script", "URLs / events", "Result"], [[esc(x.get("label", "")), dur(x.get("old_s")), dur(x.get("new_s")), esc(x.get("volume", "")), esc(x.get("result", ""))] for x in sr], "Incremental sitemap regeneration comparison")
    if snapv:
        cb += '<h3>Weekly snapshot reconciliation</h3>'
        if snapv.get("rows"):
            cb += table(["Scenario", "Index", "Diff", "Apply", "Restore", "Result"], snapv.get("rows"), "Snapshot reconciliation cycles on the v4.24 projects")
        for note in snapv.get("notes", []):
            cb += '<p class="note">' + esc(note) + '</p>'
    # cancellation
    if can:
        cb += '<h3>Graceful cancellation and resumable recovery</h3>'
        crows = []
        for m in ("faithful", "agent"):
            x = can.get(m) or {}
            for label, p in (x.get("points") or {}).items():
                crows.append([esc(m), esc(label), dur(p.get("cancel_wall_s"), 2), str(p.get("signal_to_exit_ms")), n(p.get("preserved_pages")), n(p.get("remaining_pages")), dur(p.get("resume_wall_s"), 2), n(p.get("rebuilt_pages")), n(p.get("unnecessary_rebuilt")), dur(p.get("combined_s"), 2), mib(p.get("resume_rss_mib"))])
        if crows:
            cb += table(["Mode", "Cancel point", "Cancel wall", "Signal→exit ms", "Preserved pages", "Remaining", "Resume wall", "Rebuilt", "Unnecessary", "Cancel+resume", "Resume RSS"], crows, "Graceful SIGTERM cancellation and resumable recovery on complete 100k-page subsets (v4.24.0)")
        cb += '<p class="note">All cancellation points preserved completed pages, returned to a resumable state, and rebuilt only the remaining pages with zero unnecessary page rebuilds (computed against total routes). Combined cancel+resume wall time is about the same as a clean full build of the subset; the benefit is preserved work and bounded signal-to-exit latency (roughly 120–370 ms), not faster total elapsed time. <strong>Superseded by the final round:</strong> a 50% SIGTERM cancellation followed by ordinary resume was subsequently run on both complete projects (faithful and agent), rebuilding exactly the remaining pages with zero unnecessary rebuilds; see the Final correctness and reliability round.</p>'
    cb += callout('<strong>Superseded historical restoration evidence.</strong> The tables in this archived chapter retain the earlier incomplete results, including <strong>9,818/10,000</strong> update-restoration hashes and batch add/delete coverage concentrated on 100k subsets, so the investigation remains visible. The duplicate-canonicalisation fix and final full-corpus campaign supersede them: both complete migrations now have <strong>10,000/10,000</strong> exact update-restoration hashes, successful 1,000-record add/delete/restore cycles on both architectures with exact search and sitemap state, and graceful 50% cancellation/resume with <strong>zero unnecessary rebuilds</strong>. See <a href="#final-correctness-and-reliability-round">Final correctness and reliability round</a> and <code>investigation/evidence/v424-final/</code> in both repositories.', 'warn')
    # Historical v4.23 summary preserved
    cb += '<div id="v4-23-historical-evidence"></div><h3>Historical v4.23 reference</h3>'
    hrows = []
    for m in ("faithful", "agent"):
        x = ch23.get(m) or {}
        hrows.append([esc(m), dur(x.get("build_s") or (x.get("build") or {}).get("seconds")), mib(x.get("rss_mib") or (x.get("build") or {}).get("rss_mib")), dur(x.get("prepare_s") or (x.get("prepare") or {}).get("seconds")), dur(x.get("search_s") or (x.get("search") or {}).get("seconds")), dur(x.get("sitemaps_s") or (x.get("sitemaps") or {}).get("seconds")), dur(x.get("complete_s") or x.get("complete_seconds")), dur(x.get("settled_median_s") or (x.get("settled") or {}).get("noop_median_s")), dur(x.get("status_s") or (x.get("settled") or {}).get("status_s"))])
    cb += table(["Mode", "v4.23 build", "v4.23 RSS", "Prepare", "Search", "Sitemaps", "Complete", "Settled no-op", "Status"], hrows, "Preserved v4.23 complete-project measurements on the earlier 17,356,747-record acquisition (shared 6-vCPU / 16 GiB hosts)")
    cb += '<p class="note">The v4.23 campaign measured the earlier <strong>17,356,747-record acquisition</strong> and established the 129 s / 158 s global settled no-op, 79.1 / 136.3 min full builds, ~5.1 s / 3.2 GiB targeted regression, full-corpus additions/deletions (1–10,000), weekly snapshot reconciliation, overlay compaction (~50 s / 7 GiB) and search facet repair. Its detailed evidence remains in the v4.23 evidence files; the final v4.24 round supersedes the headline results, restoration coverage and memory interpretation without erasing these historical measurements.</p>'
    cb += callout('<strong>Dated recommendation · superseded in part.</strong> Use v4.24 targeted builds for interactive and targeted record edits (restored to ~51 ms / 10 MiB on the complete projects), use incremental mode <span class="mono">modified</span> locally and <span class="mono">hybrid</span> only with explicit reconciliation for cross-machine caches, and schedule full global validation or compaction deliberately. The final round subsequently measured complete-corpus cancellation and maintenance on both migrations and a 16/32/64/90 GiB memory series: 32 GiB is sufficient for ~31 s warm validation, while cold validation remains ~142-144 s and 16 GiB thrashes at 439.6 s. See the Final correctness and reliability round for current conclusions.', "ok")
    parts.append(chapter("02", "Current results", cb, "Current results"))
    if fin_html:
        parts.append(fin_html)

    # 2 Corpus
    unit_rows = [[esc(k), n(v)] for k, v in top_units]
    type_rows = [[esc(k), n(v)] for k, v in sorted(types.items(), key=lambda kv: -kv[1])]
    body = f'<p>The pinned snapshot contains <strong>{n(total_records)}</strong> raw metadata records in <strong>{n(an.get("files", 13568))}</strong> JSON Lines files from the public Smithsonian Open Access S3 bucket. After deterministic duplicate handling, <strong>{n(unique)}</strong> unique record identifiers are published.</p>'
    body += '<div class="grid4"><div class="stat"><b>' + n(total_records) + '</b><span>Raw records</span></div><div class="stat"><b>' + n(unique) + '</b><span>Unique identifiers</span></div><div class="stat"><b>' + n(len(units)) + '</b><span>Contributing units</span></div><div class="stat"><b>' + n(an.get("unique_setnames", 148822)) + '</b><span>Unique collection/set names</span></div></div>'
    body += '<div class="grid2"><div>' + table(["Record type", "Records"], type_rows, "Record types in the Open Access metadata snapshot") + '</div><div>' + table(["Top units", "Records"], unit_rows, "Largest contributing units") + '</div></div>'
    body += bars_svg([(k, v) for k, v in top_units[:10]], "Largest contributing units by record count", "count", log=False)
    body += callout(f'<strong>Not total holdings.</strong> Smithsonian institutional descriptions refer to roughly 155 million objects, 2.1 million library volumes and 156,000 cubic feet of archives. The Open Access metadata snapshot is a different, smaller, machine-readable subset: {n(total_records)} raw records and {n(unique)} unique identifiers. No count here is presented as a total Smithsonian holdings or live website route count.')
    body += f'<p class="note">Recorded media metadata appears on {n(an.get("media_records", 5255595))} records ({n(an.get("media_items", 5949249))} media items). All media usage statements in this snapshot record CC0, but binaries are excluded from this experiment by design.</p>'
    body += callout('<strong>Acquisition discrepancy and count terminology.</strong> The v4.21, v4.22 and v4.23 historical campaigns processed an earlier acquisition with <strong>17,361,470 raw occurrences</strong> and <strong>17,356,747 unique record identifiers</strong> (48,790,489,839 bytes). The v4.24 campaigns acquired a later snapshot with <strong>17,364,719 raw occurrences</strong> and <strong>17,359,996 unique record identifiers</strong> (48,803,123,483 bytes), a difference of 3,249 unique records; the initial v4.24 report initially displayed the earlier 17,356,747 figure in error and is corrected here. Both acquisitions skipped 4,723 cross-bucket duplicate occurrences. Duplicate canonicalisation determines which occurrence is authoritative; it does not change the unique-ID count. Raw occurrences, unique record identifiers and generated routes are distinct: the current faithful publication generates <strong>17,501,234 routes</strong> (including 141,179 collection pages) while the agent publication generates <strong>17,360,055 routes</strong>.', 'warn')
    parts.append(chapter("03", "Corpus scope and record inventory", body, "Corpus"))

    # 3 Provenance
    body = table(["Item", "Recorded value"], [
        ["Source", "Anonymous S3 bucket <span class='mono'>smithsonian-open-access</span>, prefix <span class='mono'>metadata/edan/</span> (us-west-2)"],
        ["Objects / bytes", f"{n(raw.get('objects', 13568))} JSONL files · {n(raw.get('bytes'))} bytes ({gb(raw.get('bytes'))})"],
        ["Acquisition wall time", dur(raw.get("seconds", 257.81), 1)],
        ["Snapshot generated", esc(raw.get("generated", "-"))],
        ["Aggregate SHA-256", f"<span class='mono'>{esc(raw.get("aggregate_sha256","-"))}</span>"],
        ["Manifest SHA-256", f"<span class='mono'>{esc(raw.get('manifest_sha256','-'))}</span>"],
        ["Metadata licence", "Every raw record records CC0 metadata access (17,364,719 / 17,364,719)"],
        ["Media policy", "Metadata only; 0 media binaries downloaded, stored, redistributed or hotlinked"],
        ["Duplicate policy", "Keep first occurrence in sorted (unit, filename, line) order; skip later occurrences (4,723 skip keys)"],
    ], "Snapshot provenance and rights")
    body += '<div class="grid2"><div class="panel gold"><h3>Acquisition</h3><p>The acquisition script lists and downloads the S3 metadata objects in parallel with no API key, no Smithsonian API calls, no website scraping and no media requests. Per-file sizes, ETags and SHA-256 hashes are retained in a manifest; the aggregate digest above pins the sorted manifest content. A second independent Sydney host reacquired the same snapshot in 324.8 s for the agent implementation.</p></div><div class="panel moss"><h3>Lawful republication</h3><p>All metadata records carry CC0 access statements. Record pages preserve per-record licence/access text and link to authoritative upstream records. Media binaries are excluded; recorded media metadata and usage statements are retained as text for attribution and rights review. Every page carries an explicit unofficial/no-affiliation notice.</p></div></div>'
    body += f'<p class="note">Duplicate identifiers are not hidden: 4,718 occur in both <span class="mono">FSG</span> and <span class="mono">NMAA</span> buckets with the same EDAN identifier, and five archival collections repeat within SIA/AAA. Preparation publishes each logical record once and verification compares the unique identifier count against a fresh raw scan.</p>'
    parts.append(chapter("04", "Data provenance, licensing and acquisition", body, "Provenance"))

    # 4 Feasibility
    body = table(["Smithsonian surface investigated", "Status", "What this migration does"], [
        ["Open Access S3 bulk metadata", "Public anonymous access; weekly refresh documented", "Acquired full snapshot; prepared and published all unique records"],
        ["Smithsonian public API (api.si.edu)", "Requires api.data.gov key; not used", "Avoided millions of API calls; no key requested"],
        ["collections.si.edu search application", "Dynamic public site; production source/deployment not publicly reproducible", "Not reproduced or scraped; local SQLite FTS5 search implemented instead"],
        ["Individual museum/unit websites", "Dynamic unit-specific applications", "Record metadata and recorded links preserved; sites not reproduced"],
        ["Media/IIIF services", "Separate digital asset delivery services", "Metadata only; no binaries, thumbnails or viewers"],
        ["Upstream build/serving baseline", "Not available as a reproducible build", "No upstream timing or dynamic serving baseline fabricated; static nginx measured independently"],
    ], "Upstream architecture and reproducibility boundary")
    body += callout("<strong>Feasibility conclusion.</strong> The public Open Access metadata repository is genuinely acquirable and lawfully republishable as static metadata pages. The Smithsonian's live search, collection-management systems, media delivery and individual museum sites are not reproducible from public sources. This is therefore a metadata publication migration and search reimplementation, not a faithful clone of the Smithsonian production website.", "warn")
    body += '<div class="grid2"><div class="panel"><h3>Identifiers and URL structures</h3><p>Source identifiers are <span class="mono">record_ID</span> for collection objects and <span class="mono">record_id</span> for archival records, with EDAN references such as <span class="mono">edanmdm:nmah_415942</span>. Faithful pages use <span class="mono">/object/&lt;unit&gt;/&lt;record_ID&gt;</span>; agent pages use <span class="mono">/r/&lt;shard&gt;/&lt;record_ID&gt;</span>. Upstream record links (ARK GUIDs, unit sites, SOVA) are preserved in metadata.</p></div><div class="panel"><h3>Change feeds and updates</h3><p>The bulk repository is refreshed weekly, but no per-record delta feed is exposed. This experiment therefore implements deterministic snapshot preparation plus explicit change events for incremental preparation, Nift builds, search rows and sitemap shards. Production synchronisation would compare weekly snapshots or consume a future official change feed.</p></div></div>'
    parts.append(chapter("05", "Existing architecture and migration feasibility", body, "Feasibility"))

    # 5 Faithful
    body = '<p>The faithful implementation is a conventional, human-maintainable static catalogue: one page per unique record, institution index and unit pages, collection-set pages, search UI, rights/about/developer pages, and a complete sitemap inventory. Its visual identity is an original archival natural-history ledger, clearly unofficial, with warm paper/ink/ochre/moss tones, semantic headings, skip links, responsive layouts and accessible form controls.</p>'
    body += table(["Faithful component", "Implementation"], [
        ["Record routes", "/object/&lt;unit&gt;/&lt;record_ID&gt; (17,359,996 pages)"],
        ["Record contexts", "Structured metadata sections preserving freetext, indexed terms, archival fields, media metadata, provenance and rights as JSON contexts under generated/data/routes/object/"],
        ["Templates", "Two record templates (collection object / archival) sharing head, header, record-body and footer partials; dedicated institution, collection, search, about, rights and developer templates"],
        ["Navigation", "Home, all institutions, per-unit pages with type/object-type/collection/source facets, collection pages linked from record relationships and unit pages"],
        ["Search", "Per-unit sharded SQLite FTS5 with rich display fields and exact facets, exact unit-routed filtering and isolated Python JSON API; progressive-enhancement browser UI"],
        ["Metadata", "Nift v4.24 tracked registry with validation witnesses and bounded overlays; route inventory sharded per unit; sitemaps sharded per unit/pages"],
        ["Rights", "Per-record metadata licence/access, source links, collection relationships, media metadata and usage statements; no media binaries"],
    ], "Faithful architecture")
    cp = ff.get("collection_pages", 0) or 0
    body += f'<p class="note">Collection pages: {n(cp)}. Collection pages are generated for each unit × collection-set pair and link into search; counts are membership counts and are not mutually exclusive.</p>'
    parts.append(chapter("06", "Faithful migration architecture", body, "Faithful"))

    # 6 Agent
    body = '<p>The agent-optimised implementation targets full-build throughput, incremental iteration, low memory, compact metadata and predictable automated verification. It uses one compact record template, a preformatted facts text block preserving all source fields, sharded record routes, compact search rows, fewer navigation pages and a smaller static CSS/JS payload.</p>'
    body += table(["Agent optimisation", "Implementation"], [
        ["Compact route names", "/r/&lt;hash-shard&gt;/&lt;record_ID&gt; across 256 output/context shards"],
        ["Compact contexts", "One preformatted facts string plus minimal identifiers, sets, media metadata and rights fields; no per-section template loops"],
        ["One record template", "A single self-contained record template; minimal base templates and small static assets"],
        ["Search", "Per-unit sharded SQLite FTS5 with compact schema, exact unit/type/object-type facets and truncated FTS text; same isolated API model"],
        ["Derived artifacts", "Per-unit route shards and gzip-compressed search source; no collection pages; deterministic sitemap shards; change-feed driven incremental updates; adaptive physical sub-shard support implemented"],
        ["Dependency boundaries", "Preparation engine, templates, search builder, search server, verifier and benchmark scripts are separate, documented entry points with explicit evidence files"],
    ], "Agent-optimised architecture")
    body += callout('<strong>Distinct implementations, shared evidence discipline.</strong> Both sites use the same pinned snapshot and Go preparation lineage, but their templates, routes, contexts, navigation, search schemas and output sizes differ. Both are meaningful Nift publications: pages are composed from Nift contexts and templates, not copied upstream HTML.', "ok")
    parts.append(chapter("07", "Agent-optimised migration architecture", body, "Agent"))

    # 7 Full publication
    def full_row(label, getter):
        vals = [esc(label)]
        for mode in ["faithful", "agent"]:
            m = full.get(mode, {})
            mm = metrics.get(mode, {})
            vals.append(getter(m, mm))
        return vals
    body = table(["Pipeline stage", "Faithful", "Agent"], [
        ["Data acquisition (S3 metadata, 48.79 GB)", dur(raw.get("seconds", 257.81)), "324.8 s (independent second host)"],
        ["Data decompression", "Not applicable (plain JSON Lines)", "Not applicable (plain JSON Lines)"],
        full_row("Data preparation (parse, dedupe, contexts, route/search source, stats)", lambda m, mm: f"{dur(g(m,'prepare','seconds',default=None))} · {mib(g(m,'prepare','max_rss_mib',default=None))} · {gb(g(mm,'sizes','contexts','bytes',default=None))} contexts"),
        full_row("Project tracking registry / Nift metadata", lambda m, mm: f"included in preparation; tracked.json {gb(g(mm,'sizes','tracked_json','bytes',default=None))}; Nift state {gb(g(mm,'sizes','nift_state','bytes',default=None))}"),
        full_row("Nift full build", lambda m, mm: f"{dur(g(m,'nift_build','seconds',default=None))} · {mib(g(m,'nift_build','max_rss_mib',default=None))} · {gb(g(m,'public_bytes',default=None))} output"),
        full_row("Search index generation", lambda m, mm: f"{dur(g(m,'search_build','seconds',default=None))} · {mib(g(m,'search_build','max_rss_mib',default=None))} · {gb(g(m,'search_db_bytes',default=None))} DB"),
        full_row("Sitemap generation", lambda m, mm: f"{dur(g(m,'sitemaps','seconds',default=None))} · {mib(g(m,'sitemaps','max_rss_mib',default=None))}"),
        full_row("Complete source-to-publication pipeline", lambda m, mm: f"{dur(g(m,'total_seconds',default=None))} sequential"),
    ], "Full clean publication pipeline (single host per implementation; historical acquisition: 17,361,470 raw records, 17,356,747 unique records published)")
    body += '<p class="note">Acquisition and decompression are reported separately: the snapshot is uncompressed JSON Lines, so decompression is not applicable. Preparation includes parsing, deduplication, context writing, tracked registry generation, route shards, search source and statistics/base-page contexts. “Complete pipeline” is the sequential wall time of preparation → Nift full build → search index → sitemaps on one clean host; full-build RSS is the Nift process peak from <span class="mono">/usr/bin/time -v</span>. Full-build samples at 17.36M pages are single clean observations and are labelled as such.</p>'
    full_items = []
    for mode in ["faithful", "agent"]:
        m = full.get(mode, {})
        for label, key in [("prepare", "prepare"), ("Nift full", "nift_build"), ("search", "search_build"), ("sitemaps", "sitemaps")]:
            v = g(m, key, "seconds", default=None)
            if v is not None:
                full_items.append((f"{mode} · {label}", v))
    if full_items:
        body += '<figure class="figure"><p class="chart-title">Full pipeline stages</p>' + bars_svg(full_items, "", "s", log=False) + '<figcaption>Stage wall times on one Sydney Linode (6 shared vCPU / 16 GiB). Values derive from the canonical build-report JSON; full-build samples are single clean observations and are labelled as such.</figcaption></figure>'
    body += callout('<strong>Full build is the deployment gate, not the inner loop.</strong> At 17.36 million pages, a complete Nift build is hours of filesystem work even though peak RSS stays within a 16 GiB host. Targeted builds and incremental change pipelines are the practical day-to-day workflow; full builds remain necessary for clean publication and shared-template invalidation.')
    parts.append(chapter("08", "Full publication performance", historical_note("v4.21 first campaign") + body, "Full publication (v4.21)"))

    # 8 Scaling
    sc_rows = []
    for mode in ["faithful", "agent"]:
        for item in scaling.get(mode, []):
            sc_rows.append([esc(mode), n(item.get("records")), dur(item.get("prepare_s")), dur(item.get("nift_s")), dur(item.get("search_s")), mib(item.get("rss_mib")), gb(item.get("public_bytes"))])
    if sc_rows:
        body = table(["Mode", "Pages / records", "Prepare", "Nift build", "Search", "Nift RSS", "Public output"], sc_rows, "Measured scaling subsets (genuine Smithsonian records)")
    else:
        body = '<p>Scaling measurements are recorded in the evidence JSON.</p>'
    body += '<p class="note">Scaling subsets use genuine records proportionally sampled across Smithsonian units, never synthetic duplication. The historical full-corpus endpoint is <strong>17,356,747 unique records</strong> from the earlier acquisition; it is not relabeled as the final 17,359,996-record acquisition. Intermediate 5M and 10M full-build sweeps were not separately run in this campaign; measured subsets plus the historical full endpoint establish the scaling curve, and this omission is explicit.</p>'
    sc_items = []
    for mode in ["faithful", "agent"]:
        for item in scaling.get(mode, []):
            sc_items.append((f"{mode} · {n(item.get('records'))} pages", item.get("nift_s")))
    if sc_items:
        body += '<figure class="figure"><p class="chart-title">Nift full-build wall time by corpus size</p>' + bars_svg(sc_items, "", "s", log=False) + '<figcaption>Measured subset and full-corpus Nift builds on the same plan. Subsets are genuine Smithsonian records; missing intermediate sizes are not interpolated as measurements.</figcaption></figure>'
    parts.append(chapter("09", "Scaling performance", historical_note("v4.21 subset campaign") + body, "Scaling (v4.21)"))

    # 9 Incremental
    inc = incremental
    rows = []
    for mode in ["faithful", "agent"]:
        m = inc.get(mode, {})
        noop = g(m, "noop", "median_s", default=None)
        edits = g(m, "edits", default={})
        for k in ["1", "10", "100", "1000"]:
            e = edits.get(k) if isinstance(edits, dict) else None
            if e:
                rows.append([esc(mode), f"{k} record edit", dur(g(e, "update", "pipeline_wall_s", default=None), 3), dur(g(e, "update", "stages", "nift_build", default=None), 3), dur(g(e, "update", "stages", "prepare", default=None), 3), dur(g(e, "revert", "pipeline_wall_s", default=None), 3), f"{g(e,'markers_found',default='-')}/{k}"])
        if noop is not None:
            nf = incremental.get(mode, {}).get("noop", {}) or {}
            rebuilt = nf.get("files_rebuilt")
            label = f"Global incremental scan ({rebuilt} stale page{'s' if rebuilt != 1 else ''})" if rebuilt else "Global incremental scan (no stale pages)"
            rows.insert(0, [esc(mode), label, dur(noop), dur(noop), "-", "-", "-"])
    if rows:
        body = table(["Mode", "Workload", "End-to-end pipeline", "Nift stage", "Prepare stage", "Revert pipeline", "Markers"], rows, "Incremental publication workloads")
    else:
        body = '<p>Incremental results are recorded in the evidence JSON.</p>'
    mode_rows = []
    for impl in ["faithful", "agent"]:
        mroot = modes.get(impl, {}) if isinstance(modes, dict) else {}
        for mode in ["modified", "hash", "hybrid"]:
            mm = g(mroot, mode, "bench", "scenarios", default={})
            mode_rows.append([f"{impl} · {mode}", dur(g(mm, "noop", "median_s", default=None)), dur(g(mm, "edits", "1", "update", "pipeline_wall_s", default=None), 3), dur(g(mm, "edits", "1000", "update", "pipeline_wall_s", default=None), 3), dur(g(mroot, mode, "mode_init_wall_s", default=None))])
    if any(r[1] != "-" for r in mode_rows):
        body += table(["Nift incremental mode", "Global no-op median", "1-record edit", "1,000-record edit", "Mode-state reconciliation"], mode_rows, "Modified, hash and hybrid modes on the same project")
    body += callout('<strong>Incremental preparation is proportional to the change set.</strong> A record edit updates only the affected context, tracked/route/search change feed, Nift targeted output, search row/facets and (for add/delete) sitemap shards. Global <span class="mono">nift build</span> remains the fallback for shared template/partial changes, deletions and periodic reconciliation; a shared template edit is not a per-record incremental operation.', "ok")
    body += '<p class="note">Shared partial/template invalidation, CSS static-asset handling, fully dirty projects and clean-vs-incremental fixture equivalence are measured on a 100k-page subset to keep repeated full-rebuild experiments bounded; full-scale edit/no-op/targeted workloads are measured on the complete 17.36M project. See the evidence files for raw samples and sample counts.</p>'
    parts.append(chapter("10", "Incremental publication performance", historical_note("v4.21 campaign") + body, "Incremental (v4.21)"))

    # 10 Targeted
    trows = []
    order = ["homepage_target", "collection_page_target", "record_page_target", "forced_single_rebuild", "contiguous_10", "contiguous_100", "contiguous_1000", "random_10", "random_100", "random_1000", "targeted_after_shared_template_change"]
    labels = {"homepage_target":"Homepage / root target (`nift build /`)", "collection_page_target":"Single collection page", "record_page_target":"Single record page", "forced_single_rebuild":"Forced single-page rebuild", "contiguous_10":"10 contiguous targets", "contiguous_100":"100 contiguous targets", "contiguous_1000":"1,000 contiguous targets", "random_10":"10 random targets", "random_100":"100 random targets", "random_1000":"1,000 random targets", "targeted_after_shared_template_change":"Targeted build after shared template change"}
    for mode in ["faithful", "agent"]:
        w = g(targeted, mode, "workloads", default={})
        for key in order:
            x = w.get(key) if isinstance(w, dict) else None
            if x:
                trows.append([esc(mode), labels.get(key, key), dur(x.get("wall_s"), 3), mib(x.get("max_rss_mib")), x.get("rc", "-"), g(x, "targets", default="-")])
    if trows:
        body = table(["Mode", "Targeted workload", "Wall time", "Peak RSS", "rc", "Targets"], trows, "Native Nift v4.21.0 targeted builds (warm cache)")
    else:
        body = '<p>Targeted build evidence is pending.</p>'
    tchart = []
    for mode in ["faithful", "agent"]:
        for key in ["record_page_target", "contiguous_100", "contiguous_1000", "random_1000"]:
            x = g(targeted, mode, "workloads", key, default=None)
            if isinstance(x, dict) and x.get("wall_s") is not None:
                tchart.append((f"{mode} · {key.replace('_',' ')}", x["wall_s"]))
    if tchart:
        body += '<figure class="figure"><p class="chart-title">Targeted build latency (log scale)</p>' + bars_svg(tchart, "", "s", log=True) + '<figcaption>Warm filesystem cache. Single-page and small batch targets remain sub-second to low-second on 17.36M-page projects; random target selections can materialise more metadata pages and memory than contiguous targets.</figcaption></figure>'
    body += callout('<strong>Targeted feedback is the headline improvement.</strong> Nift v4.21.0’s indexed V5 metadata fast path makes <span class="mono">nift build &lt;tracked-name&gt;</span> practical on a 17.36M-page project. The root page is tracked as <span class="mono">/</span> in both implementations, so <span class="mono">nift build /</span> is a genuine root target rather than an untracked-name error. Targeted builds update only the requested page(s); they do not imply that shared-template dependents are globally reconciled.')
    if v420:
        vrows = []
        for impl, vv in v420.items():
            if isinstance(vv, dict):
                for name, x in vv.items():
                    if isinstance(x, dict):
                        vrows.append([esc(impl), esc(name), dur(x.get("wall_s"), 3), mib(x.get("max_rss_mib"))])
        if vrows:
            body += table(["Implementation", "v4.20.0 comparison workload", "Wall time", "Peak RSS"], vrows, "Same-project v4.20.0 comparison (where practical)")
    parts.append(chapter("11", "Native targeted build performance", historical_note("v4.21 campaign") + body, "Targeted builds (v4.21)"))

    # 11 Workflow
    wrows = []
    for mode in ["faithful", "agent"]:
        for st in g(workflow, mode, "steps", default=[]):
            wrows.append([esc(mode), esc(st.get("step")), dur(st.get("wall_s", st.get("seconds"))), esc(st.get("decision", "-")), esc(st.get("targets", "-"))])
    body = '<p>A realistic agent loop was measured on the built full-scale project: inspect the prepared context and template, apply a record edit through the incremental preparation pipeline, run a native targeted build, inspect the resulting HTML, correct the record and iterate, revert, then run the broader global incremental gate. The loop distinguishes targeted development feedback from deployment readiness.</p>'
    if wrows:
        body += table(["Mode", "Agent workflow step", "Wait time", "Decision", "Targets"], wrows, "Measured agent development loop")
    body += callout('<strong>What this does and does not show.</strong> Targeted builds give an agent a responsive feedback loop while editing a multi-million-page publication. Updating one targeted page after a shared template change does not update every dependent page; a global incremental build or full rebuild is still the correctness gate. No model token-savings or live-agent productivity improvement is claimed because those were not measured here.')
    parts.append(chapter("12", "Agent development and iteration workflows", historical_note("v4.21 campaign") + body, "Workflow (v4.21)"))

    # 12 Memory & storage
    rows = []
    for mode in ["faithful", "agent"]:
        m = metrics.get(mode, {})
        sz = m.get("sizes", {})
        rows.append([esc(mode), gb(g(sz, "contexts", "bytes", default=None)), n(g(sz, "contexts", "files", default=None)), gb(g(sz, "public", "bytes", default=None)), n(g(sz, "public", "files", default=None)), gb(g(sz, "search_source", "bytes", default=None)), gb(g(sz, "search_database", "bytes", default=None)), gb(g(sz, "nift_state", "bytes", default=None)), n(g(sz, "nift_state", "files", default=None))])
    if any(r[1] != "-" for r in rows):
        body = table(["Mode", "Contexts", "Context files", "Public output", "Public files", "Search source", "Search DB", "Nift state", "State files"], rows, "Storage and file counts after full publication")
    else:
        body = '<p>Storage metrics are pending.</p>'
    mem_rows = []
    for mode in ["faithful", "agent"]:
        mem_rows.append([esc(mode), mib(g(full, mode, "prepare", "max_rss_mib", default=None)), mib(g(full, mode, "nift_build", "max_rss_mib", default=None)), mib(g(full, mode, "search_build", "max_rss_mib", default=None)), mib(g(full, mode, "sitemaps", "max_rss_mib", default=None))])
    body += table(["Mode", "Prepare peak RSS", "Nift full peak RSS", "Search build peak RSS", "Sitemap peak RSS"], mem_rows, "Peak process memory by pipeline stage")
    body += '<p class="note">Inode capacity was planned before provisioning: a 1 TiB attached ext4 volume was formatted with 134,217,728 inodes (8 KiB inode ratio) instead of relying on the small root volume. Filesystem consumption is measured on both hosts; Nift v4.21 consolidated metadata avoids millions of per-page metadata files.</p>'
    if metrics:
        mi = g(metrics, "faithful", "df_i", default="")
        body += f'<p class="note"><span class="mono">{esc(str(mi)[:300])}</span></p>'
    parts.append(chapter("13", "Memory and storage consumption", historical_note("v4.21 campaign") + body, "Memory & storage (v4.21)"))

    # 13 Metadata
    body = table(["Metadata / derived artifact", "Faithful", "Agent"], [
        ["Per-record context", "Structured sections JSON (~3.9–5.3 KB/record on sampled subsets)", "Compact preformatted facts JSON (~3.9–5.3 KB/record on sampled subsets)"],
        ["Tracked registry", "Monolithic .nift/tracked.json (V5 indexed format)", "Monolithic .nift/tracked.json (V5 indexed format)"],
        ["Consolidated metadata cache", "V5 page-cache + delta overlay under .nift", "V5 page-cache + delta overlay under .nift"],
        ["Route inventory", "Per-unit JSONL shards + pages shard", "Per-unit JSONL shards + pages shard"],
        ["Search source", "Per-unit JSONL with structured display fields", "Per-unit JSONL with compact title/sub/facets"],
        ["Search database", "SQLite FTS5, contentless text index, unit/type/object-type/collection facets", "Compact SQLite FTS5, fewer columns, unit/type/object-type facets"],
        ["Sitemaps", "Deterministic gzip XML shards (50k URL max) + index", "Deterministic gzip XML shards (50k URL max) + index"],
    ], "Metadata and derived artifact architecture")
    body += callout('<strong>Optimisation lessons.</strong> (1) The first search build stored a full text column in <span class="mono">records</span> in addition to the contentless FTS index, and indexed all metadata text. On a 1M-record subset that produced a 3.73 GB database and a 203 s build. Removing the redundant text column, prioritising title/names/places/topics/identifiers in the FTS text, truncating long notes and dropping high-cardinality place/topic facets reduced the same subset to a ~1.2 GB database and ~136 s build - applied before the full publication runs completed. (2) Initial incremental preparation loaded and rewrote the complete statistics/base-page set for every record edit, so a one-record edit on the full agent project spent 6.19 s in preparation and 0.24 s in Nift. Deferring statistics and base-page regeneration unless unit/type/collection/object-type/source counts actually change reduced the same one-record edit pipeline to 0.416 s (prepare 0.053 s, Nift 0.222 s, search update 0.071 s) and targeted the record page alone. 1,000-record edits complete end-to-end in ~8.8 s. Additions that append <span class="mono">tracked.json</span> still trigger Nift metadata-digest reconciliation (~180 s at 17.36M pages), and deletions fall back to a global incremental build (~389 s): both are documented operational costs rather than hidden.', "ok")
    parts.append(chapter("14", "Metadata architecture", historical_note("v4.21 campaign") + body, "Metadata (v4.21)"))

    # 14 Portability
    prow = []
    for impl in ["faithful", "agent"]:
        proot = port.get(impl, {}) if isinstance(port, dict) else {}
        if not isinstance(proot, dict):
            continue
        for mode in ["modified", "hash", "hybrid"]:
            pm = proot.get(mode, {})
            if pm:
                prow.append([esc(impl), esc(mode), dur(g(pm, "warm_noop", "seconds", default=None)), dur(g(pm, "relocated_noop", "seconds", default=None)), dur(g(pm, "changed_mtimes_build", "seconds", default=None)), dur(g(pm, "missing_cache_build", "seconds", default=None)), str(g(pm, "corrupted_metadata", "recovered", default="-")), str(g(pm, "incremental_prepare_recovery", "restore_ok", default="-"))])
    if prow:
        body = table(["Implementation", "Nift mode", "Warm no-op", "Relocated no-op", "Changed mtimes", "Missing cache", "Corrupt metadata recovered", "Incremental prep restore"], prow, "Cache portability and recovery (100k-page subset)")
    else:
        body = '<p>Portability evidence is pending.</p>'
    body += table(["Maintenance scenario", "Modified", "Hash", "Hybrid"], [
        ["Local human development", "Suitable: mtime checks are intuitive", "Suitable: content hash robust to copies", "Suitable with documented reconciliation"],
        ["Local agent development", "Suitable for targeted builds", "Suitable; hash avoids mtime churn", "Tested behaviour recorded above; prefer explicit verification"],
        ["Cached CI workflows", "Suitable if mtimes preserved", "Suitable for restored caches with changed mtimes", "Use with reconciliation and verification"],
        ["Development across machines", "Sensitive to copied mtimes", "Content-hash portable", "Hybrid semantics measured; verify rather than assume"],
    ], "Suitability by maintenance scenario (based on measured behaviour)")
    pcc = port.get("_page_cache_corruption") if isinstance(port, dict) else None
    if isinstance(pcc, dict) and pcc:
        pcc_rows = []
        for impl, x in pcc.items():
            if isinstance(x, dict) and x.get("rc") is not None:
                pcc_rows.append([esc(impl), "page-cache.bin", dur(x.get("seconds")), str(x.get("rc")), "rebuild all pages; recovered" if x.get("rc") == 0 else "failed"])
        if pcc_rows:
            body += table(["Implementation", "Corrupted file", "Recovery build", "rc", "Observed behaviour"], pcc_rows, "Deliberate consolidated page-cache corruption recovery (100k-page subset)")
    body += '<p class="note">Tests cover directory relocation, preserved timestamps, changed mtimes, modified source after relocation, missing generated outputs, missing incremental cache files, corrupted metadata, interrupted builds and incremental data-preparation recovery. Deliberate corruption of the consolidated page cache caused Nift to detect missing/corrupt page metadata and rebuild all pages. Cross-host transfer was evaluated by copying a bounded subset project; full 17M-project relocation is a storage copy operation and is reported as an operational cost, not re-benchmarked repeatedly.</p>'
    parts.append(chapter("15", "Cache portability and recovery", historical_note("v4.21 campaign") + body, "Portability (v4.21)"))

    # 15 Search
    srows = []
    for mode in ["faithful", "agent"]:
        s = search.get(mode, {})
        srows.append([esc(mode), gb(s.get("database_bytes")), dur(g(full, mode, "search_build", "seconds", default=None)), g(s, "warm_ms", "p50", default="-"), g(s, "warm_ms", "p95", default="-"), g(s, "cold_ms", "p95", default="-"), g(s, "concurrency", "req_per_s", default="-"), mib(g(s, "server_rss_mib", "after_queries", default=None)), n(g(s, "response_bytes", "mean", default=None))])
    body = table(["Mode", "DB size", "Index build", "Warm p50 (ms)", "Warm p95 (ms)", "Cold p95 (ms)", "Concurrent req/s", "Server RSS", "Mean response bytes"], srows, "Search index and API performance")
    body += table(["Search architecture", "Assessment for Smithsonian scale"], [
        ["Single browser JSON index", "Rejected: tens of GB and multi-million tokens cannot load in a browser; memory and transfer fail."],
        ["Sharded static indexes", "Viable for prefix/facet navigation; requires deterministic shard selection and browser merge; not chosen for full text relevance."],
        ["SQLite FTS5 (first campaign, single DB, both modes)", "Compact local index, fast warm queries, incremental row updates, low server memory; faithful richer schema, agent compact schema. Superseded in the optimisation round by per-unit shards."],
        ["Per-unit sharded SQLite FTS5 (optimisation round)", "Tested on 100k, 1M and full agent corpus: parallel shard builds, unit-routed filter queries, exact counts/facets and in-process touched-shard updates; cross-shard BM25 ordering is approximate."],
        ["Dedicated search service (e.g. Elasticsearch/OpenSearch)", "Strong relevance and scale, but adds a large operational service, memory footprint and deployment complexity; retained as a production option, not reproduced."],
        ["Collection-specific indexes", "Useful for per-unit search slices; could be layered on the same per-unit source shards if query isolation matters."],
    ], "Search architecture comparison")
    body += '<p class="note">Cold-query latency was measured after dropping filesystem caches where supported. Search relevance was checked with deterministic sample title queries and fixture updates; no claim is made that SQLite FTS5 matches Smithsonian production search ranking or advanced scientific/geographic queries.</p>'
    parts.append(chapter("16", "Search performance", historical_note("v4.21 first campaign and supplementary search diagnosis") + body, "Search (v4.21)"))

    # 16 Serving
    ser_rows = []
    for mode in ["faithful", "agent"]:
        sm = g(serving, mode, "workloads", default={})
        for name in ["static_record_hot", "static_home_hot", "mixed_1000", "large_working_set_10000", "mixed_with_search_api", "mixed_1000_gzip_off"]:
            x = sm.get(name) if isinstance(sm, dict) else None
            if x:
                ser_rows.append([esc(mode), esc(name.replace("_", " ")), n(x.get("rps"), 1), x.get("latency_ms", {}).get("p50", "-"), x.get("latency_ms", {}).get("p95", "-"), x.get("latency_ms", {}).get("p99", "-"), x.get("latency_ms", {}).get("p999", "-"), x.get("errors", 0)])
    if ser_rows:
        body = table(["Mode", "Workload", "req/s", "p50 ms", "p95 ms", "p99 ms", "p99.9 ms", "Errors"], ser_rows, "Static nginx serving and mixed search traffic (campaign-owned host)")
    else:
        body = '<p>Serving evidence is pending.</p>'
    body += callout('<strong>Serving scope.</strong> All load was generated against campaign-owned nginx and the local search service, never against the live Smithsonian website. No upstream serving baseline is available; local throughput is not a production CDN capacity claim. Static file serving removes application rendering from the request path; search remains a separate dynamic cost.', "warn")
    parts.append(chapter("17", "Static serving performance", historical_note("v4.21 campaign") + body + '<p class="note">These measurements use a representative 100k-record project and are not directly comparable to the full-corpus serving measurements reported elsewhere.</p>', "Serving (v4.21)"))

    # 17 Verification
    vrows = []
    for mode in ["faithful", "agent"]:
        vg = g(verify, mode, "go", default={})
        vs = g(verify, mode, "support", default={})
        vi = g(verify, mode, "incremental", default={})
        vrows.append([esc(mode), "PASS" if vg.get("ok") else ("FAIL" if vg else "-"), n(vg.get("unique_record_ids")), n(vg.get("missing_tracked")), n(vg.get("missing_contexts")), n(vg.get("missing_outputs")), n(vg.get("missing_routes")), "PASS" if vs.get("ok") else ("FAIL" if vs else "-"), "PASS" if vi.get("ok") else ("FAIL" if vi else "-")])
    body = table(["Mode", "Structural/content", "Unique IDs", "Missing tracked", "Missing contexts", "Missing outputs", "Missing routes", "Search/sitemap/a11y", "Incremental fixture"], vrows, "Verification outcomes")
    body += '<div class="grid2"><div class="panel gold"><h3>Exhaustive structural checks</h3><ul class="list"><li>Raw scan independently extracts canonical record identifiers and compares unique IDs, tracked entries, contexts, output HTML files and route shards for every record.</li><li>Zero missing or extra routes and zero duplicate identifiers/tracked entries required for pass.</li><li>Search database record count, unit/type facet sums, sample FTS queries and schema columns checked.</li><li>Every sitemap decompressed, parsed, deduplicated and compared against the complete route URL set.</li><li>Accessibility/semantic checks on base and stratified sample record pages: language, viewport, headings, skip link, disclaimers, rights notices, no media elements or remote scripts, unique IDs.</li></ul></div><div class="panel moss"><h3>Incremental and escaping checks</h3><ul class="list"><li>Clean vs incremental output equivalence across edit, revert, add, delete, restore, shared partial, record template and CSS changes.</li><li>Search rows/facets logical equality after edit/revert; sitemap URL-set equality after add/delete.</li><li>Malicious metadata fixture (<span class="mono">&lt;script&gt;</span>, <span class="mono">&lt;img onerror&gt;</span>) verified escaped in output.</li><li>Missing output, removed cache and clean-rebuild determinism tested.</li><li>Sampling boundary: exhaustive structural checks over every record; content preservation and HTML semantics checked on deterministic stratified samples, not exhaustive semantic review of 17 million records.</li></ul></div></div>'
    parts.append(chapter("18", "Verification and correctness", historical_note("v4.21 campaign") + body, "Verification (v4.21)"))

    # 18 Optimisation round
    opt_body = '<p>This second campaign re-ran preparation, search indexing and incremental publication against the <strong>official released v4.21.0 binary</strong> (<span class="mono">38185e85…</span>) while keeping Nift core unchanged. Changes were confined to the faithful and agent project scripts, schemas and operational workflow. The original full-build observations above remain the baseline; the tables below record the measured changes and the approaches that were rejected.</p>'
    of = optim.get("full", {}) if isinstance(optim, dict) else {}
    if of:
        orows = []
        for mode in ["faithful", "agent"]:
            x = of.get(mode, {}) if isinstance(of, dict) else {}
            if not x:
                continue
            build_cell = dur(x.get("build_s")) if x.get("build_s") is not None else (f"incomplete: stopped at {n(x.get('build_attempted_files', 0))} files / {dur(x.get('build_attempted_s'))}" if x.get("build_attempted_s") else "-")
            orows.append([esc(mode), dur(x.get("prepare_s")), mib(x.get("prepare_rss_mib")), dur(x.get("search_s")), gb(x.get("search_db_bytes")), build_cell, mib(x.get("build_rss_mib") or x.get("build_attempted_rss_mib")), gb(x.get("public_bytes"))])
        if orows:
            opt_body += table(["Mode", "Prepare", "Prepare RSS", "Search build", "Search DB", "Nift full build", "Nift RSS", "Public output"], orows, "Optimisation campaign full-corpus pipeline on the official release binary")
        if optim.get("faithful_build_note"):
            opt_body += f'<p class="note">{esc(optim["faithful_build_note"])}</p>'
    storage = optim.get("storage", {}) if isinstance(optim, dict) else {}
    if storage:
        srows = []
        for k in ("contexts", "search_source", "search_db", "public"):
            if k in storage:
                x = storage[k]
                srows.append([esc(k), gb(x.get("before")), gb(x.get("after")), esc(x.get("note", ""))])
        if srows:
            opt_body += table(["Artifact", "First campaign", "Optimisation campaign", "Effect"], srows, "Storage and derived-source changes")
    tune = optim.get("build_tuning", []) if isinstance(optim, dict) else []
    if tune:
        opt_body += table(["Build execution", "Shards", "Threads", "Workers", "Wall time", "Peak aggregate RSS", "Result"], [[esc(x.get("label", "")), str(x.get("shards", "1")), str(x.get("threads", "")), str(x.get("workers", "")), dur(x.get("wall_s")), mib(x.get("peak_rss_mib")), esc(x.get("result", "PASS"))] for x in tune], "Build-thread and partition sweeps (100k-record subset, official binary)")
    sc = optim.get("search", {}) if isinstance(optim, dict) else {}
    cases = sc.get("cases", []) if isinstance(sc, dict) else []
    if cases:
        srows = []
        for x in cases:
            srows.append([esc(x.get("label", "")), dur(x.get("build_s")), gb(x.get("db_bytes")), x.get("warm_title_p50", "-"), x.get("warm_broad_p50", "-"), x.get("warm_filter_p50", "-"), gb(x.get("source_bytes")), mib(x.get("server_rss_mib"))])
        opt_body += table(["Index case", "Build", "DB size", "Title p50 ms", "Broad p50 ms", "Filter p50 ms", "Search source", "Server RSS"], srows, "Single-file vs sharded unit search indexes and warm latency (ms)")
    inc = optim.get("incremental", []) if isinstance(optim, dict) else []
    if inc:
        opt_body += table(["Workload", "End-to-end", "Prepare", "Nift", "Search update", "Result"], [[esc(x.get("label", "")), dur(x.get("total_s"), 3), dur(x.get("prepare_s"), 3), dur(x.get("nift_s"), 3), dur(x.get("search_s"), 3), esc(x.get("result", ""))] for x in inc], "Incremental and reconciliation workloads after pipeline changes")
    snap = optim.get("snapshot", {}) if isinstance(optim, dict) else {}
    if isinstance(snap, dict) and snap:
        opt_body += '<div class="grid2"><div class="panel gold"><h3>Weekly snapshot reconciliation</h3><p>' + esc(snap.get("summary", "")) + '</p></div><div class="panel"><h3>Measured overhead</h3><p>' + esc(snap.get("overhead", "")) + '</p></div></div>'
        opt_body += table(["Stage", "Seconds", "Detail"], [[esc(x.get("stage", "")), dur(x.get("seconds"), 3), esc(x.get("detail", ""))] for x in snap.get("stages", [])], "Snapshot index, diff, event application and equality verification")
    notes = optim.get("notes", []) if isinstance(optim, dict) else []
    if notes:
        opt_body += '<div class="panel"><h3>Decisions and rejected approaches</h3><ul class="list">' + ''.join(f'<li>{esc(x)}</li>' for x in notes) + '</ul></div>'
    if optim.get("verification"):
        opt_body += callout(optim["verification"], "ok" if str(optim.get("verification_ok", True)).lower() != "false" else "warn")
    if optim.get("opinion"):
        opt_body += '<div class="panel"><h3>Revised engineering opinion after optimisation</h3><p>' + esc(optim["opinion"]) + '</p></div>'
    if opt_body:
        parts.append(chapter("19", "Optimisation", historical_note("v4.21 second campaign") + opt_body, "Optimisation (v4.21)"))

    # 19 Supplementary validation
    if supp:
        sb = '<p>This supplementary campaign targeted the remaining visitor-facing search bottlenecks and the maintainer-facing incremental cost. Full search databases were rebuilt for both implementations from the pinned snapshot without regenerating static output, then diagnosed with SQLite query plans, single-client stage profiling and concurrency sweeps against the official v4.21.0 binary. Nift core was not modified.</p>'
        fs = supp.get("full_search", {})
        if fs:
            rows=[]
            for mode in ["agent","faithful"]:
                x=fs.get(mode,{})
                if x: rows.append([esc(mode), n(x.get("records")), dur(x.get("seconds")), gb(x.get("bytes")), str(x.get("shards"))])
            sb += table(["Mode","Search records","Sharded index build","Search DB","Shards"], rows, "Full-corpus search indexes rebuilt for supplementary diagnosis")
        single=supp.get("single",{})
        if single:
            rows=[]
            for mode in ["agent","faithful"]:
                for arm in ["baseline","candidate"]:
                    x=single.get(mode,{}).get(arm,{})
                    if not x: continue
                    ov=x.get("overall",{}); cl=x.get("classes",{})
                    rows.append([f"{mode} · {arm}", x.get("n"), ov.get("p50"), ov.get("p95"), ov.get("p99"), cl.get("narrow",{}).get("p95"), cl.get("filter",{}).get("p95"), cl.get("broad",{}).get("p95"), x.get("errors")])
            sb += table(["Mode / arm","Queries","Overall p50 ms","Overall p95 ms","Overall p99 ms","Narrow p95 ms","Filter p95 ms","Broad p95 ms","Errors"], rows, "Single-client persistent-connection warm query latency by class (uncached response cache)")
        conc=supp.get("concurrency",{})
        if conc:
            rows=[]
            for mode in ["agent","faithful"]:
                base={x["clients"]:x for x in conc.get(mode,{}).get("baseline",[])}
                cand={x["clients"]:x for x in conc.get(mode,{}).get("candidate",[])}
                for c in [1,8,16,32,64]:
                    if c in base or c in cand:
                        b=base.get(c,{}); q=cand.get(c,{})
                        rows.append([f"{mode} · {c}", f"{b.get('req_per_s','-')} → {q.get('req_per_s','-')}", f"{b.get('p95','-')} → {q.get('p95','-')}", f"{b.get('p99','-')} → {q.get('p99','-')}", f"{b.get('errors','-')} → {q.get('errors','-')}", f"{b.get('cpu_percent','-')}% → {q.get('cpu_percent','-')}%", f"{b.get('rss_mib','-')} → {q.get('rss_mib','-')}"])
            sb += table(["Workload · clients","req/s baseline → candidate","p95 ms","p99 ms","Errors","CPU","RSS MiB"], rows, "Closed-loop concurrency scaling on deterministic mixed workload (broad-inclusive; SEARCH_NO_CACHE=1)")
        cold=supp.get("cold",{})
        if cold:
            rows=[]
            for mode in ["agent","faithful"]:
                qs=cold.get(mode,[])
                if qs:
                    rows.append([esc(mode), min(x.get("cold_ms") or 0 for x in qs), max(x.get("cold_ms") or 0 for x in qs), next((x.get("cold_ms") for x in qs if x.get("name")=="common_specimen"), None), next((x.get("warm_after_cold_ms") for x in qs if x.get("name")=="common_specimen"), None)])
            sb += table(["Mode","Cold min ms","Cold max ms","Cold common_specimen ms","Warm repeat ms"], rows, "Representative cold-cache single queries (filesystem cache dropped and server restarted per query)")
        plans=supp.get("query_plans",{})
        if plans.get("largest_shard"):
            lsh=plans["largest_shard"]
            prow=[]
            for c in plans.get("cases",[]):
                if c.get("name") in ("fts_count_unfiltered_common","fts_rank_top_unfiltered_common","fts_rowid_top_unfiltered_common","fts_count_filtered_type","filter_type_count","filter_unit_count","records_by_rid"):
                    prow.append([esc(c.get("name")), c.get("result"), c.get("ms"), esc("; ".join(x[3] if len(x)>3 else str(x) for x in (c.get("plan") or [])[:3]))])
            sb += table(["Query plan probe","Result","ms","Plan fragment"], prow, f"SQLite EXPLAIN QUERY PLAN and single-step timings on largest shard; probes included cold-cache and warm states, not a latency distribution {lsh.get('unit')} ({n(lsh.get('records'))} records) after warm-up/cache pressure")
        if supp.get("search_findings"):
            sb += '<div class="panel gold"><h3>Diagnosed search bottlenecks</h3><ul class="list">' + ''.join(f'<li>{esc(x)}</li>' for x in supp["search_findings"]) + '</ul></div>'
        if supp.get("optimisations_accepted"):
            sb += '<div class="grid2"><div class="panel moss"><h3>Accepted optimisations</h3><ul class="list">' + ''.join(f'<li>{esc(x)}</li>' for x in supp["optimisations_accepted"]) + '</ul></div><div class="panel"><h3>Rejected or deferred</h3><ul class="list">' + ''.join(f'<li>{esc(x)}</li>' for x in supp.get("optimisations_rejected",[])) + '</ul></div></div>'
        st=supp.get("settled",{})
        if st:
            rows=[]
            for mode in ["agent","faithful"]:
                x=st.get(mode,{})
                s=x.get("settled_s") or []
                rows.append([esc(mode), x.get("first_rebuilt"), dur(x.get("first_s"),3), str(x.get("settled_rebuilt")), dur(sorted(s)[len(s)//2] if s else None,3) if s else "-", dur(x.get("dirty_s"),3), x.get("dirty_rebuilt"), dur(x.get("targeted_rebuild_s"),3), dur(x.get("targeted_repeat_s"),3)])
            sb += table(["Mode","First incremental rebuilt","First incremental","Settled rebuilt (5)","Settled median","Dirty global","Dirty rebuilt","Targeted rebuild","Targeted repeat"], rows, "Genuine settled incremental measurements on complete ~100k/page projects (zero rebuilt verified)")
                # note limitation and NHM comparison
            sb += f'<p class="note">{esc(supp.get("nhm_comparison",{}).get("note",""))}</p>'
        if supp.get("v420_note"):
            sb += '<p class="note">' + esc(supp["v420_note"]) + '</p>'
        if supp.get("negative_controls"):
            nrows=[]
            for k,v in supp["negative_controls"].items():
                nrows.append([esc(k), "PASS" if v.get("ok") else "FAIL", esc("; ".join(v.get("problems") or [])[:180])])
            sb += table(["Negative control","Expected verifier result","Observed problems"], nrows, "Search verification negative controls")
        if supp.get("equivalence"):
            sb += '<p class="note">Search response equivalence after optimisation: ' + ', '.join(f"{esc(x.get('mode'))}: {x.get('queries')} queries / {x.get('diffs')} diffs" for x in supp["equivalence"].get("modes",[])) + '.</p>'
        if supp.get("serving"):
            srows=[]
            for mode in ["agent","faithful"]:
                for w,x in supp["serving"].get(mode,{}).items():
                    srows.append([esc(mode), esc(w), n(x.get("rps"),1), x.get("p50"), x.get("p95"), x.get("p99"), x.get("p999"), x.get("errors")])
            sb += table(["Mode","Workload","req/s","p50 ms","p95 ms","p99 ms","p99.9 ms","Errors"], srows, "Repeated nginx serving and mixed search-API load on 100k projects (campaign-owned host)")
        sb += '<p class="note">Reproducible inputs: <span class="mono">scripts/supplementary/</span> (query suite, single-client/cold/concurrency/settled-no-op diagnostics, query-plan and stage profilers) and raw JSON/log evidence under <span class="mono">investigation/evidence/opt-supp/</span> in both repositories. Representative commands: <span class="mono">python3 scripts/supplementary/bench_search_scaling.py --project . --port 8098 --set mixed --levels 1,2,4,8,16,32,64</span>; <span class="mono">python3 scripts/supplementary/bench_settled_noop.py --project . --settled 5 --out settled.json</span>; <span class="mono">python3 scripts/supplementary/inspect_search_plans.py --db generated/search-shards --out plans.json</span>. Full-scale settled no-op remains queued for the next v4.22 full publication.</p>'
        sb += callout('<strong>Supplementary scope and limits.</strong> Full-corpus search indexes were rebuilt and diagnosed, and search optimisations were validated on the full agent and faithful indexes. The complete full-scale settled no-op series and exhaustive second-round Go content verification are not claimed here because full public output trees were not regenerated in this pass; they remain queued for the next v4.22 full publication, with scripts and evidence retained. Broad multi-million-match queries remain a known expensive class. ' + esc(supp.get("verification","")), "warn")
        parts.append(chapter("20", "Supplementary validation", historical_note("v4.21 supplementary campaign") + sb, "Supplementary (v4.21)"))

    # 20 v4.22 validation
    if v422:
        vb = '<p>This round revisited both complete 17,356,747-record migrations (earlier acquisition; 17,361,470 raw occurrences) on the official <strong>Nift v4.22.0</strong> release (binary SHA-256 <span class="mono">3e890ff1…</span>; archive <span class="mono">5b64df15…</span>) using the same pinned EDAN snapshot, Linode class and project-side preparation/search architecture. Full publication used the opt-in template VM in <span class="mono">fallback</span> mode; v4.21 comparisons remain historical except for controlled subset experiments.</p>'
        ff=v422.get('full',{})
        if ff:
            rows=[]
            for m in ['agent','faithful']:
                x=ff.get(m,{})
                if not x: continue
                rows.append([esc(m),dur(x.get('prepare',{}).get('seconds')),mib(x.get('prepare',{}).get('rss_mib')),dur(x.get('build',{}).get('seconds')),mib(x.get('build',{}).get('rss_mib')),dur(x.get('search',{}).get('seconds')),gb(x.get('search_db_bytes')),dur(x.get('sitemaps',{}).get('seconds')),dur(x.get('total_seconds'))])
            vb+=table(['Mode','Prepare','Prepare RSS','Nift full build (VM)','Nift RSS','Search build','Search DB','Sitemaps','Complete pipeline'],rows,'v4.22 full-corpus publication pipeline (historical acquisition: 17,356,747 unique records; VM fallback)')
        st=v422.get('settled',{})
        if st:
            rows=[]
            for m in ['agent','faithful']:
                x=st.get(m,{})
                rows.append([esc(m),x.get('first_rebuilt'),dur(x.get('first_s')),str(x.get('settled_rebuilt')),dur(x.get('settled_median')),dur(x.get('dirty_s')),x.get('dirty_rebuilt'),dur(x.get('status_s')),dur(x.get('targeted_s'),3),dur(x.get('targeted_forced_s'),3)])
            vb+=table(['Mode','First rebuilt','First incremental','Settled rebuilt (5)','Settled median','Dirty global','Dirty rebuilt','Status','Targeted touch','Targeted forced'],rows,'Genuine full-corpus settled no-op and targeted measurements')
        mat=v422.get('subset_matrix',{})
        if mat:
            rows=[]
            for m in ['agent','faithful']:
                for k,x in mat.get(m,{}).items():
                    rows.append([esc(m),esc(k),dur(x.get('full',{}).get('wall_ms',0)/1000),dur(x.get('noop',{}).get('wall_ms',0)/1000,3),x.get('touch',{}).get('rebuilt'),x.get('output_equal_legacy_modified')])
            vb+=table(['Mode','Renderer + incremental mode','50k full build','No-op','Template-mtime rebuilt','Output equal'],rows,'Controlled 50k-record renderer × incremental-mode matrix (v4.21 legacy and v4.22 VM); all outputs byte-identical on the 50k-record fixture')
        inc=v422.get('incremental_100k',{})
        if inc:
            rows=[]
            for m in ['agent','faithful']:
                x=inc.get(m,{})
                for cnt in ['1','10','100','1000']:
                    e=x.get('edits',{}).get(cnt,{})
                    if e: rows.append([esc(m),f'{cnt} edits',dur(e.get('total'),3),dur(e.get('stages',{}).get('prepare'),3),dur(e.get('stages',{}).get('nift_build'),3),dur(e.get('stages',{}).get('search_update'),3),str(e.get('markers'))])
                for op in ['add','delete']:
                    a=x.get(op,{})
                    rows.append([esc(m),op,dur(a.get('pipeline_wall_s'),3),dur(a.get('stages',{}).get('prepare'),3),dur(a.get('stages',{}).get('nift_build'),3),dur(a.get('stages',{}).get('search_update'),3),esc(a.get('decision'))])
            vb+=table(['Mode','100k workload','Complete pipeline','Prepare','Nift','Search','Result'],rows,'Complete incremental publication workflows on 100k projects (v4.22 tracking batch)')
        se=v422.get('search',{})
        if se:
            rows=[]
            for m in ['agent','faithful']:
                x=se.get(m,{})
                sm=x.get('single',{}).get('ms',{})
                rows.append([esc(m),sm.get('p50'),sm.get('p95'),sm.get('p99'),str(x.get('single',{}).get('errors')),' ; '.join(f"{c.get('clients')}c: {c.get('req_per_s')}/s p95 {c.get('p95')}ms err {c.get('errors')}" for c in x.get('scaling',[]) if c.get('clients') in (1,16,64))])
            vb+=table(['Mode','Single p50 ms','Single p95 ms','Single p99 ms','Errors','Full-corpus concurrency (selected)'],rows,'v4.22 full-corpus search validation (uncached response cache)')
        for note in v422.get('notes',[]):
            vb+='<p class="note">'+esc(note)+'</p>'
        vb+=callout('<strong>v4.22 historical status.</strong> Both complete migrations were published and passed verification (fast structural counts + content sample; exhaustive stat mode not rerun due time). Full settled no-ops are now established. At the time, full-corpus add/delete remained uncertified after a registry-mutation attempt triggered a >10-minute targeted base-page build; 100k agent add/delete were targeted, while faithful add was targeted and delete fell back to full incremental, with basic page cleanup asserted. Adaptive sub-shard code was implemented and synthetic-tested but full-scale partition benchmarking was deferred. <strong>Superseded for v4.24:</strong> the final round verified complete-corpus 1,000-record add/delete/restore cycles with exact search/sitemap restoration on both migrations; see <a href="#final-correctness-and-reliability-round">Final correctness and reliability round</a>.', 'warn')
        parts.append(chapter("21","v4.22 detailed evidence",vb,"v4.22 detailed evidence"))
    # 21 Operations
    body = '<div class="grid2"><div class="panel"><h3>Publication and hosting</h3><p>Full static trees contain millions of HTML files and tens to hundreds of GB. Atomic publication should use versioned directories plus a symlink switch, with rsync only changed files; object storage/CDN serving needs an object-key strategy and awareness of per-request/listing costs. Inode capacity must be planned explicitly: millions of contexts plus millions of output pages exceed small root volumes even when byte capacity looks sufficient.</p></div><div class="panel"><h3>Weekly refresh and incremental operation</h3><p>The Smithsonian refreshes Open Access metadata weekly without a per-record delta feed. Experimental verification on the complete projects now covers 10,000-record update/restore batches and 1,000-record add/delete/restore cycles on both migrations, with exact output hashes and restored search and sitemap state. A production pilot still needs acceptance work for weekly cadence: comparing weekly manifests, applying add/update/delete events through preparation, tracking-batch updates, Nift builds, search updates and sitemap shard regeneration, verifying output hashes plus search/route/sitemap restoration, and exercising snapshot reconciliation at complete-corpus scale. Search and media delivery should remain authoritative Smithsonian services or be operated as separate, monitored services.</p></div><div class="panel"><h3>Rights and media</h3><p>Metadata-only publication is straightforward under recorded CC0 terms. Media binaries remain excluded; any future media publication needs per-asset rights validation, storage/CDN planning and a separate media pipeline. Cultural, archival and donor restrictions recorded in metadata must be preserved and reviewed.</p></div><div class="panel"><h3>Infrastructure and cost</h3><p>The v4.24 work used three temporary Linodes in us-sea across two campaigns: the initial 8-vCPU / 32 GiB host plus a 1 TiB ext4 volume, then two 4-vCPU / 90 GiB high-memory hosts with 1 TiB volumes for the final correctness, memory, cancellation and maintenance round. All instances and volumes were deleted after evidence retrieval. Individual lifecycle hours, costs and teardown confirmations are recorded below and in the Final correctness and reliability round, with raw evidence JSON retained. No campaign host remains running.</p></div></div>'
    combined_cost_rows = [
        ['Initial v4.24 campaign', f"US${n((life or {}).get('estimated_total_cost_usd', 5.79), 2)}", '8-vCPU / 32 GiB host + 1 TiB volume; individual lifecycle table below'],
        ['Final correctness and high-memory campaign', f"US${n(((fin.get('lifecycle') or {}).get('estimated_total_cost_usd', 4.89)), 2)}", 'Two 4-vCPU / 90 GiB hosts + two 1 TiB volumes; lifecycle table in Final correctness and reliability round'],
        ['Combined v4.24 expenditure', f"US${n(((life or {}).get('estimated_total_cost_usd', 5.79) + ((fin.get('lifecycle') or {}).get('estimated_total_cost_usd', 4.89))), 2)}", 'All campaign instances and volumes deleted; HTTP 404 confirmations retained in evidence'],
    ]
    body += table(['Campaign', 'Estimated infrastructure cost', 'Scope / evidence'], combined_cost_rows, 'Consolidated v4.24 infrastructure expenditure (estimated; billing-rounded invoice may differ)')
    ram_rows = [
        ['16 GiB', 'Not recommended for efficient full-corpus operation', 'Severe reclaim/refault thrash: 439.6 s warm validation and 306.3 s cold versus ~31 s warm at 32 GiB or more.'],
        ['32 GiB', 'Practical demonstrated baseline for full builds and efficient warm validation', 'Both initial full builds completed here; 31.4 GiB cache/kernel-metadata working set fits with no cgroup max events and ~31 s warm validation. Recovery can need more headroom.'],
        ['64 GiB', 'Additional operational headroom for recovery, preparation and concurrent services', 'No warm-validation gain over 32 GiB; useful headroom for ~16-20 GiB recovery process RSS plus caches, other services and build headroom.'],
        ['90 GiB', 'No demonstrated additional settled-validation benefit over 32-64 GiB', '31.2 s warm / ~144 s cold, effectively identical to 32 and 64 GiB.'],
    ]
    body += table(['RAM', 'Recommendation for the Smithsonian 17.36M-record publication', 'Evidence / qualification'], ram_rows, 'Smithsonian-specific memory guidance (controlled sweep performed on the complete agent migration only)')
    body += '<p class="note">Qualification: the 16/32/64/90 GiB controlled sweep was performed on the <strong>complete agent migration only</strong>, not both architectures. These recommendations are for a dedicated build/validation machine; a production host running additional services (search API, web serving, monitoring, backups or concurrent jobs) needs separate capacity planning and is not covered by these figures. They should not be extrapolated to the substantially smaller NHM London corpus.</p>'
    infra_rows = []
    for h in life.get("hosts", []):
        infra_rows.append([esc(h.get("name")), esc(h.get("id")), esc(h.get("plan")), esc(h.get("region")), esc(h.get("created")), n(h.get("hours"), 2), f"${n(h.get('cost_usd', 0), 2)}", esc(h.get("status"))])
    for v in life.get("volumes", []):
        infra_rows.append([f"{v.get('name')} volume", esc(v.get("id")), f"{v.get('size_gb')} GB ext4", esc(v.get("region", "us-sea")), "-", n(v.get("hours"), 2), f"${n(v.get('cost_usd', 0), 2)}", esc(v.get("status"))])
    if infra_rows:
        body += table(["Resource", "ID", "Plan / size", "Region", "Created (UTC)", "Hours", "Est. cost", "Teardown"], infra_rows, f"Campaign infrastructure lifecycle (estimated total US${n(life.get('estimated_total_cost_usd', 0), 2)}; {esc(life.get('note',''))})")
    parts.append(chapter("22", "Operational and production considerations", body, "Operations"))

    # 19 Limits
    limits = [
        "The Smithsonian's live collection search, collection-management systems, APIs, media/IIIF services and individual museum websites were not reproduced or load-tested; no upstream build timing or dynamic serving baseline exists in public sources.",
        "Media binaries are excluded. Metadata-only rights analysis does not certify media reuse. No Smithsonian affiliation or endorsement is implied.",
        "v4.24 full builds at 17.36M pages are single observations per host: the initial builds ran on one 8-dedicated-vCPU / 32 GiB host in us-sea, the final agent reference build on a 4-vCPU / 90 GiB host, and historical v4.23 full builds on shared 6-vCPU / 16 GiB hosts in Sydney. Cross-campaign full-build wall time, RSS and hardware comparisons are therefore indicative, not controlled A/B benchmarks.",
        "Final high-memory round: the agent reference full build ran on a 4-vCPU/90-GiB host in 100.0 min at 14.68 GiB peak RSS. Controlled cgroup limits on the complete agent project measured a ~31.4 GiB working set (kernel slab/dentry/inode plus file cache): 32, 64 and 90 GiB settle at ~31.2-31.8 s warm, while 16 GiB thrashes at 439.6 s warm / 306.3 s cold with millions of refaults. Cold validation still costs ~142-144 s at 32 GiB or more because it performs ~18.4M file-system inputs; extra RAM does not remove that metadata pass.",
        "After full-corpus maintenance, restoration is content-exact (10,000/10,000 update hashes, 1,000/1,000 base-restoration hashes, exact search counts/facets and baseline sitemap URL counts/sizes), but the first ordinary build is not a no-op: it rebuilt 1,056 agent / 1,646 faithful aggregate pages once, and a second build settled at 57.2 s / 61.5 s with the 2,000-op tracking overlay uncompacted. Explicit overlay compaction is recommended before expecting a clean settled state.",
        "Full-corpus SIGTERM cancellation at 50% preserved 8,750,811 faithful / 8,680,319 agent pages and a normal build rebuilt exactly the remaining 8,750,423 / 8,679,736 pages with zero unnecessary rebuilds and zero of 2,000 sampled hashes changed. However SIGTERM-to-exit took 99.4 s faithful / 94.1 s agent (not the 120-370 ms measured on 100k subsets), and resumed builds peaked at 19.64 / 16.44 GiB peak process RSS, above fresh-build peak process RSS (~14.8 / 13.3 GiB on 8 vCPUs; 14.68 GiB final agent reference); these are not total system memory consumption. Complete-corpus add 1,000 / delete / restore 1,000 and update 10,000 / restore passed output, context and search verification on both migrations; search and sitemap totals returned to baseline and base-restoration hashes matched 1,000/1,000.",
        "A v4.24 cache-state incident during cross-version testing invalidated the complete faithful metadata cache during the initial campaign; that earlier faithful complete-project measurement set comprised the full build, full verification, targeted suite and settled no-op before the incident. The final round subsequently performed full-corpus cancellation/resume, search and sitemap builds, 10,000-record update/restore and 1,000-record add/delete/restore testing on the complete faithful project as well as the complete agent project, addressing those coverage gaps. Mode, portability and VM matrices remain measured on 100k/10k subsets.",
        "Broad search query optimization and full-corpus search p95 latency were not re-benchmarked in v4.24; saved v4.23 search measurements (~2.4 s p95 broad) remain the reference. Full search index builds were measured at 439.4 s faithful / 427.6 s agent.",
        "Full-corpus v4.24 verification used the Go verifier fast-files mode (per-shard inventory counts over every context/route/output plus a deterministic 240-record content sample and all 17.36M route records) for faithful; agent full structural counts, 59 page routes and sampled content passed, and after rebuilding the search index from the maintained source both search and sitemap support checks passed. Byte-identical legacy-versus-VM output was confirmed on 100k subsets (112,232 / 101,169 files), not across all 17.36M pages.",
        "Duplicate canonicalisation corrected: across 17,364,719 raw occurrences there are zero top-level unitCode/bucket mismatches. All 4,723 duplicate IDs are cross-bucket copies (skipped NMAA 4,718, SIA 4, AAA 1; canonical FSG 4,718, SIA 4, AAA 1). The earlier 203-'mismatch' explanation and 9,818/10,000 restore result were caused by selecting non-canonical NMAA copies; canonical skip + old_unit handling now yields 10,000/10,000 restorations and exact search/route restoration.",
        "Structural verification covers identifiers, routes, inventories and counts; semantic content checks use deterministic stratified sampling. No independent external review of the v4.24 additions has yet occurred and none of this is a formal certification.",
    ]
    body = '<ul class="list">' + ''.join(f'<li>{esc(x)}</li>' for x in limits) + '</ul>'
    parts.append(chapter("23", "Known limitations", body, "Limitations"))

    # 24 Reproduce
    repro = """# on the 8-vCPU/32 GiB Linode, official Nift v4.24.0 binary
python3 scripts/fetch_data.py --dest /data/raw --workers 48
python3 scripts/prepare.py --raw /data/raw/metadata/edan --workers 8
NIFT_VM_TEMPLATES=fallback /root/bin/nift-v4.24.0 build --all
python3 scripts/build_search.py --workers 8
python3 scripts/build_sitemaps.py
python3 scripts/verify.py --raw /data/raw/metadata/edan --sample 240 --fast-files
# targeted validation (complete project)
NIFT_VM_TEMPLATES=fallback /root/bin/nift-v4.24.0 build <tracked-record-name>
# complete-corpus maintenance (10,000 update/restore; 1,000 add/delete/restore)
python3 /data/scripts/update_pipeline.py --project /data/projects/faithful --mode faithful --count 10000 --op update --out update.json --state update-state.json
python3 /data/scripts/update_pipeline.py --project /data/projects/faithful --mode faithful --count 10000 --op restore --out restore.json --state update-state.json
python3 /data/scripts/full_mutations.py --project /data/projects/faithful --mode faithful --count 1000 --op add --out add.json --state add-state.json
# complete-corpus SIGTERM cancellation and resume
python3 /data/scripts/full_cancel.py --project /data/projects/faithful --mode faithful --fraction 0.5 --out cancel.json
# controlled high-memory global validation (agent matrix)
python3 /data/scripts/highmem_global.py --project /data/projects/agent --mode agent --limits-gib 16,32,64,0 --cold --out highmem.json
# VM/modes/portability on 100k or 10k subsets
NIFT_BIN=/root/bin/nift-v4.24.0 python3 scripts/bench_modes.py --project . --counts 1,10,100,1000"""
    ev_entry = evidence_sources()["files"][DATA_KEY]
    ev_url = f"https://github.com/{ev_entry['repo']}/blob/{ev_entry['commit']}/{ev_entry['path']}"
    body = f'<div class="grid2"><div class="panel"><h3>Reproduction commands (current v4.24)</h3><pre class="raw">{esc(repro)}</pre></div><div class="panel"><h3>Pinned identity</h3><dl class="kv"><dt>Current Nift release</dt><dd>Official released Nift v4.24.0, Linux x86_64 archive <span class="mono">704d397fd8b7c1a41c6f0eb39b211e19b94f6b0acac6b208bacb10f297f2e642</span>; extracted binary SHA-256 <span class="mono">43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92</span></dd><dt>Historical v4.23 release</dt><dd>Official released Nift v4.23.0, binary SHA-256 <span class="mono">0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9</span></dd><dt>Historical v4.22 release</dt><dd>Official released Nift v4.22.0, binary SHA-256 <span class="mono">3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47</span></dd><dt>Snapshot digest</dt><dd class="mono">{esc(raw.get("aggregate_sha256","-"))}</dd><dt>Repositories</dt><dd><a href="https://github.com/nift-experiments/smithsonian">nift-experiments/smithsonian</a> · <a href="https://github.com/nift-experiments/smithsonian-agent">nift-experiments/smithsonian-agent</a></dd><dt>Evidence</dt><dd><span class="mono">investigation/evidence/v424/</span> and <span class="mono">investigation/evidence/v424-final/</span> in both repositories (initial and final rounds), earlier evidence alongside, and complete report datasets <span class="mono">sites/smithsonian/20261229-v424/published.json</span> and <span class="mono">final.json</span> in <a href="{ev_url}">{esc(ev_entry['repo'])}</a> at pinned commit <span class="mono">{esc(ev_entry['commit'][:12])}</span> (relocated from the Nift Labs source repository)</dd></dl></div></div>'
    body += '<p class="note">Raw multi-gigabyte snapshots, generated contexts, HTML outputs and search databases are intentionally outside Git. The repositories retain acquisition/preparation/template code, verification and benchmark scripts, compact analysis/evidence JSON, documentation and handover notes. Do not run <span class="mono">nift build --all</span> casually: it takes about 74–78 minutes on an 8-dedicated-vCPU / 32 GiB host and 13–15 GiB peak RSS, or about 100 minutes on a 4-vCPU / 90 GiB host at 14.7 GiB peak RSS, at full Smithsonian scale.</p>'
    parts.append(chapter("24", "Reproduction instructions and raw evidence", body, "Reproduce"))

    # 25 Opinion
    body = '<div class="opinion"><p class="eyebrow">Independent engineering opinion</p><h2>Which architecture would I choose now?</h2>'
    body += '<p>After the final v4.24 round, my recommendation depends on who maintains the publication. For a Smithsonian team with human editors, curators and developers, I would choose the <strong>faithful</strong> migration as the public-facing candidate: its navigation, collection pages, readable templates, semantic markup and rights presentation are closer to a cultural institution\'s editorial needs. Full generation on 8 dedicated vCPUs took 74.4 minutes with complete verification, targeted record builds are ~51 ms / 10 MiB, and full-corpus cancellation and restoration now behave predictably. On the representative 100,000-record subsets of both migrations, VM output was byte-identical to legacy (112,232 faithful / 101,169 agent files checked); byte-equivalence was not re-verified across the entire 17.36M-record corpus. Budget 32 GiB RAM, schedule the ~2.4 min cold validation / compaction windows and plan for the 99 s cancellation exit.</p>'
    body += '<p>For an agent-primary maintenance model with small human direction, frequent automated edits and strict verification gates, I would choose the <strong>agent-optimised</strong> migration. It has fewer moving parts, compact contexts and search rows, predictable script boundaries, a 77.8-minute complete build on 8 vCPUs (100.0 minutes on the final 4-vCPU / 90 GiB host), complete-corpus update/add/delete/restore verification, exact duplicate-canonical restoration and facet-accounting regression checks. Both implementations should use <span class="mono">incremental-mode: modified</span> locally and <span class="mono">hybrid</span> only when cross-machine cache portability is verified; <span class="mono">hash</span> is robust but incurs a visible full-content verification cost. <span class="mono">NIFT_VM_TEMPLATES=fallback</span> remains the sensible default until production VM admission is verified on the actual templates.</p>'
    body += '<p>I would not replace the Smithsonian\'s production search, collection-management systems, media delivery or unit websites. The strongest commercial case is a <strong>reversible, bounded parallel publication pilot</strong> that layers a static metadata publication and a monitored archival search service alongside authoritative Smithsonian systems. That pilot should start with a named unit or collection, keep upstream search and media authoritative, and define acceptance tests for metadata completeness, rights preservation, search relevance, weekly reconciliation and update operations.</p>'
    body += '<p>The final results strengthen the case and sharpen its limits: complete generation fits a dedicated 32 GiB host in about 75-78 minutes on 8 vCPUs or 100 minutes on 4 vCPUs / 90 GiB at ~14.7 GiB RSS; targeted edits are ~51 ms; duplicate-canonical restoration, full-corpus 10,000-update/restore, 1,000 add/delete/restore cycles and exact search/sitemap restoration are verified on both migrations. Graceful cancellation preserves work but takes 94-99 s to exit and recovery peaks at 16-20 GiB. A 32 GiB working set is enough for ~31 s warm validation, but cold validation remains ~2.4 min and 16 GiB thrashes at ~440 s. Completed experimental verification now covers the earlier maintenance and cancellation coverage gaps; remaining production-pilot acceptance work is operational and editorial rather than another performance campaign: weekly snapshot cadence at complete scale, monitored search service design and relevance acceptance, named ownership, rights/media policy, rollback/monitoring runbooks, overlay-compaction scheduling and upstream system boundaries. That supports a scoped pilot conversation, not an immediate full migration or a claim of production readiness.</p>'
    body += '<div class="score-grid"><div class="score"><h4>Human-assisted maintenance</h4><p>Choose faithful with modified mode, VM fallback and targeted builds; keep upstream collection systems authoritative.</p></div><div class="score"><h4>Humans and agents together</h4><p>Faithful for public presentation, agent-written preparation and verification, with explicit full-build and review gates.</p></div><div class="score"><h4>Agents under human direction</h4><p>Choose agent-optimised for compact surfaces and predictable scripts. Full add/delete and update/restore are now verified at complete scale; pilot acceptance still covers weekly snapshot reconciliation, search relevance and operational controls.</p></div></div>'
    body += '<p class="note">This assessment is deliberately conditional. The Smithsonian is a credible potential pilot partner for metadata publication and archival navigation, but the pilot needs a named owner, a rights and media policy, a search service boundary, an operations plan and a clear acceptance contract. No Smithsonian endorsement or adoption is implied.</p></div>'
    parts.append(chapter("25", "Independent engineering opinion", body, "Opinion"))
    parts.append(f'<footer class="report-footer"><div class="wrap"><div><strong>Nift Labs · Smithsonian Open Access migration study</strong><br>Independent experimental migration, not affiliated with or endorsed by the Smithsonian Institution.</div><div>Nift v4.24.0 · {esc(meta.get("generated", time.strftime("%Y-%m-%d")))} · <a href="@path(\'sites/\')">All experiments</a></div></div></footer>')
    parts.append('</main>')
    rendered = "\n".join(parts) + "\n"
    OUT.write_text(rendered)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")

if __name__ == "__main__":
    main()
