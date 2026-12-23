#!/usr/bin/env python3
"""Render the LeftToSolve production-readiness report from its compact summary.

Raw evidence lives in nift-experiments/lab-evidence at the commits recorded in
content/sites/lefttosolve/published.json. This script only writes
content/sites/lefttosolve/index.html; it performs no network or benchmark work.
"""
from pathlib import Path
import html, json, statistics

R = Path(__file__).resolve().parents[1]
D = R / 'content/sites/lefttosolve'
pub = json.loads((D / 'published.json').read_text())
d = json.loads((D / 'results.json').read_text())
E = pub['evidence']; EV_URL = f"https://github.com/nift-experiments/lab-evidence/tree/{E['commit']}/{E['path']}"
BASE = d['baseline']; BASE_URL = f"https://github.com/nift-experiments/lab-evidence/tree/{BASE['evidence_commit']}/{BASE['evidence_path']}"
M = pub['measured_commits']; UP = d['upstream']

def esc(v): return html.escape(str(v), quote=True)
def med(xs): return statistics.median(xs)
def rng(xs, nd=2): return f"{min(xs):.{nd}f}–{max(xs):.{nd}f}"
def mib(n): return f"{n/1048576:.2f} MiB"
def ms(s): return f"{s*1000:,.0f} ms"

def table(caption, head, rows):
    s = f'<div class="table-scroll" tabindex="0" role="region" aria-label="{esc(caption)}"><table><caption>{esc(caption)}</caption><thead><tr>'
    s += ''.join(f'<th scope="col">{h}</th>' for h in head) + '</tr></thead><tbody>'
    for row in rows:
        s += '<tr>' + ''.join((f'<th scope="row">{c}</th>' if i == 0 else f'<td>{c}</td>') for i, c in enumerate(row)) + '</tr>'
    return s + '</tbody></table></div>'

def chart(title, sub, rows, maxv, unit='', nd=1):
    s = f'<figure class="chart"><h3>{esc(title)}</h3><p class="chart-sub">{esc(sub)}</p>'
    for label, value, cls in rows:
        pct = max(0, min(100, value / maxv * 100))
        s += (f'<div class="chart-row {cls}"><div class="chart-label">{esc(label)}</div>'
              f'<div class="chart-track" aria-hidden="true"><i style="width:{pct:.3f}%"></i></div>'
              f'<div class="chart-val">{value:,.{nd}f}{unit}</div></div>')
    return s + '</figure>'

def stacked(title, sub, rows, maxv, unit='s'):
    # rows: (label, prep, gen, total, cls, note)
    s = f'<figure class="stack-chart"><h3>{esc(title)}</h3><p class="chart-sub">{esc(sub)}</p>'
    for label, prep, gen, total, cls, note in rows:
        p = prep / maxv * 100; g = gen / maxv * 100
        s += (f'<div class="stack-row"><div class="stack-label">{esc(label)}</div>'
              f'<div class="stack-track" aria-hidden="true">'
              f'<i class="stack-prep" style="width:{p:.3f}%"></i><i class="{"stack-up" if cls=="up" else "stack-gen"}" style="width:{g:.3f}%"></i></div>'
              f'<div class="stack-val">{total:,.2f} {unit}</div></div>')
        if note: s += f'<p class="chart-note" style="margin:-.3rem 0 .4rem">{note}</p>'
    s += '<div class="legend"><span><i class="stack-prep"></i>Preparation / compatibility stage</span><span><i class="stack-gen"></i>Nift generation</span><span><i class="stack-up"></i>Upstream application build</span></div></figure>'
    return s

# Baseline values
bu = BASE['build']['upstream']; bf = BASE['build']['faithful']; ba = BASE['build']['agent']
up_fresh = med(bu['fresh_wall_s']); up_warm = med(bu['warm_wall_s'])
f_prep = med([x['prep_s'] for x in bf['fresh']]); f_build = med([x['build_s'] for x in bf['fresh']]); f_total = med([x['total_s'] for x in bf['fresh']])
a_prep = med([x['prep_s'] for x in ba['fresh']]); a_build = med([x['build_s'] for x in ba['fresh']]); a_total = med([x['total_s'] for x in ba['fresh']])
f_warm = med([x['wall_s'] for x in bf['warm']]); a_warm = med([x['wall_s'] for x in ba['warm']])
bsv = BASE['serving']; bse = BASE['search']; bver = BASE['verification']
modes = d['modes']; pubd = d['publication']; port = d['portability']; srch = d['search']; ver = d['verification']

# Hero SVG: deliberately separated rows; no text sits on a bar.
hero_svg = '''<svg viewBox="0 0 620 640" role="img" aria-label="LeftToSolve catalogue: 62,827 problems; a decorative constellation in its own band; measured problem-page throughput on a linear 0 to 9,000 requests per second scale: upstream 387, faithful 8,356, agent 8,192">
<defs>
  <linearGradient id="lts-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#12213a"/><stop offset="1" stop-color="#060c16"/></linearGradient>
  <pattern id="lts-grid" width="31" height="31" patternUnits="userSpaceOnUse"><path d="M31 0H0V31" fill="none" stroke="#e0aa47" stroke-width=".5" opacity=".16"/></pattern>
  <radialGradient id="lts-glow"><stop offset="0" stop-color="#e0aa47" stop-opacity=".24"/><stop offset="1" stop-color="#e0aa47" stop-opacity="0"/></radialGradient>
</defs>
<rect width="620" height="640" fill="url(#lts-bg)"/><rect width="620" height="640" fill="url(#lts-grid)"/>
<!-- Text region: headline and catalogue count only. -->
<g font-family="ui-monospace,SFMono-Regular,Consolas,monospace" fill="#a9b6c8" font-size="10" letter-spacing="1.2">
  <text x="32" y="38">OPEN-MATH-AGENTS / PINNED 4996fd5</text>
</g>
<text x="32" y="88" font-family="Georgia,serif" font-style="italic" font-size="47" fill="#fbf7ec">62,827</text>
<text x="213" y="88" font-family="Georgia,serif" font-style="italic" font-size="27" fill="#e0aa47">problems</text>
<text x="32" y="116" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9.5" letter-spacing=".8" fill="#a9b6c8">62,848 ROWS − 23 SOLVED OVERRIDES = 62,827 LISTED ROUTES</text>
<!-- Decorative constellation region: y=150..330, no text in this band. -->
<circle cx="310" cy="240" r="90" fill="url(#lts-glow)"/>
<g fill="none" stroke="#65b8ae" stroke-width="1" opacity=".5">
  <path d="M72 300L145 220L218 262L285 172L354 234L430 160L486 213L548 151"/>
  <path d="M145 220L170 160L285 172L310 158L430 160L466 180M218 262L246 326L354 234L396 306L486 213M72 300L122 330L246 326"/>
</g>
<g stroke="#e0aa47" stroke-width="1.1" opacity=".62">
  <path d="M145 220L285 172L430 160L548 151M218 262L354 234L486 213M170 160L310 158L466 180"/>
</g>
<g fill="#fbf7ec"><circle cx="72" cy="300" r="4"/><circle cx="145" cy="220" r="5"/><circle cx="218" cy="262" r="4"/><circle cx="285" cy="172" r="6" fill="#e0aa47"/><circle cx="354" cy="234" r="4"/><circle cx="430" cy="160" r="6" fill="#e46f51"/><circle cx="486" cy="213" r="4"/><circle cx="548" cy="151" r="5" fill="#65b8ae"/><circle cx="170" cy="160" r="3"/><circle cx="310" cy="158" r="4" fill="#65b8ae"/><circle cx="466" cy="180" r="3"/><circle cx="246" cy="326" r="3"/><circle cx="396" cy="306" r="4" fill="#e0aa47"/><circle cx="122" cy="330" r="3"/></g>
<!-- Throughput region: labels above bars, values right-aligned above bars, linear scale below. -->
<g font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" letter-spacing=".7">
  <text x="32" y="372" fill="#a9b6c8">PROBLEM PAGE THROUGHPUT · LINEAR SCALE 0–9,000 rps</text>
  <text x="32" y="402" fill="#a9b6c8">UPSTREAM CACHE-HIT</text><text x="588" y="402" text-anchor="end" fill="#e46f51">387 rps</text>
  <rect x="32" y="410" width="23.7" height="8" rx="3" fill="#e46f51"/>
  <text x="32" y="450" fill="#a9b6c8">NIFT FAITHFUL</text><text x="588" y="450" text-anchor="end" fill="#e0aa47">8,356 rps</text>
  <rect x="32" y="458" width="512.5" height="8" rx="3" fill="#e0aa47"/>
  <text x="32" y="498" fill="#a9b6c8">NIFT AGENT</text><text x="588" y="498" text-anchor="end" fill="#65b8ae">8,192 rps</text>
  <rect x="32" y="506" width="502.4" height="8" rx="3" fill="#65b8ae"/>
  <line x1="32" y1="534" x2="584" y2="534" stroke="#e0aa47" stroke-width="1" opacity=".55"/>
  <line x1="32" y1="534" x2="32" y2="540" stroke="#e0aa47" stroke-width="1"/><line x1="308" y1="534" x2="308" y2="540" stroke="#e0aa47" stroke-width="1"/><line x1="584" y1="534" x2="584" y2="540" stroke="#e0aa47" stroke-width="1"/>
  <text x="32" y="554" fill="#a9b6c8">0</text><text x="308" y="554" text-anchor="middle" fill="#a9b6c8">4,500</text><text x="584" y="554" text-anchor="end" fill="#a9b6c8">9,000 rps</text>
  <text x="32" y="610" fill="#a9b6c8" font-size="9.5" letter-spacing="1">FIG. 1 — CATALOGUE CONSTELLATION AND MEASURED THROUGHPUT</text>
</g>
</svg>'''

parts = []
parts.append(f'''<header class="mast wrap">
  <a class="brand" href="@path('sites/lefttosolve/')"><i aria-hidden="true">∑</i><span>Nift Labs</span> · LeftToSolve</a>
  <nav aria-label="Report sections"><a href="#summary">Summary</a><a href="#baseline">Baseline</a><a href="#modes">Modes</a><a href="#incremental">Incremental</a><a href="#build">Build</a><a href="#serving">Serving</a><a href="#search">Search</a><a href="#production">Production</a><a href="#verification">Verification</a><a href="#verdict">Verdict</a><a href="#evidence">Evidence</a></nav>
  <a class="back" href="@path('sites/')">All experiments →</a>
</header>
<main id="main">
<section class="hero wrap">
  <div>
    <p class="eyebrow">Production-readiness campaign · 23 December 2026 · Nift v4.20.0</p>
    <h1>62,827 problems,<br><em>ready to publish</em>.</h1>
    <p class="lede">A second LeftToSolve campaign on the same pinned catalogue: genuinely incremental data preparation, measured modified/hash/hybrid modes, cross-machine cache portability, end-to-end publication timings, lighter browser search and a concrete production integration plan.</p>
    <p>The static catalogue is now practical to keep current. A no-change end-to-end check takes about <strong>12.8 s</strong>; changing one problem, ten problems, solving one, adding one or removing one takes about <strong>13–14 s</strong> including preparation, search update and Nift generation. That compares with roughly <strong>94 s faithful / 52 s agent</strong> for the original full fresh pipeline. Nift-only incremental builds remain <strong>0.15–0.18 s</strong> no-op and <strong>0.20–0.21 s</strong> for one or ten page edits in the fastest mode.</p>
    <p><strong>Scope stays honest:</strong> this is the public mathematical catalogue and agent briefs. Accounts, desk leases, proof submissions, verdicts, credits, reviews, proposals and live community services remain upstream. The production plan keeps the existing Worker authoritative and uses Nift for the static catalogue.</p>
    <p class="actions"><a class="button" href="#summary">Read the findings</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve/tree/{M['faithful']}">Faithful repository ↗</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve-agent/tree/{M['agent']}">Agent repository ↗</a></p>
  </div>
  <figure class="plate">{hero_svg}<figcaption class="plate-caption"><span>Fig. 1 · Decorative constellation and measured throughput (linear scale)</span><span>62,827 × 2 static routes</span></figcaption></figure>
</section>
<nav class="section-nav wrap" aria-label="Contents">
  <a href="#summary">01 Summary</a><a href="#baseline">02 Baseline</a><a href="#modes">03 Modes</a><a href="#incremental">04 Incremental prep</a><a href="#build">05 Build charts</a><a href="#serving">06 Serving</a><a href="#search">07 Search</a><a href="#production">08 Production</a><a href="#verification">09 Verification</a><a href="#verdict">10 Verdict</a><a href="#limits">11 Limits</a><a href="#evidence">12 Evidence</a>
</nav>''')

parts.append(f'''<section class="chapter wrap" id="summary">
  <p class="eyebrow">01 · Executive summary</p>
  <h2>The missing piece was the data update path. It now works incrementally.</h2>
  <p class="intro">The previous campaign proved static generation and serving. This one makes preparation incremental, measures the three Nift incremental modes and tests cache portability across checkout paths and a second Linode. The result is a credible production pilot, not a claim that the whole community platform has been replaced.</p>
  <div class="grid3">
    <article class="card"><p class="eyebrow">End-to-end catalogue update</p><p class="metric">~12.8–13.9 s</p><p>Preparation + Nift generation for no change, one/ten changed problems, solved, added and removed records. Search update is ~0.6–1.1 s of that; Nift generation is ~0.15–0.66 s. Full fresh pipeline baseline: <strong>93.99 s faithful / 52.29 s agent</strong>.</p></article>
    <article class="card"><p class="eyebrow">Incremental mode decision</p><p class="metric">modified stays default</p><p>Modified is fastest: warm full <strong>9.57 / 9.86 s</strong>, no-op <strong>0.17 / 0.17 s</strong>, shared template <strong>10.48 / 10.87 s</strong>. Hash and hybrid cost ~3.3–3.5 s no-op and ~16.7–17.3 s warm full, with ~57.7 MiB Nift metadata versus 13.0 MiB. Hybrid is not preferred.</p></article>
    <article class="card"><p class="eyebrow">Search on the page</p><p class="metric">index loads on demand</p><p>Initial home page no longer downloads the search index: <strong>0.72 / 0.57 s</strong> load, <strong>2.2 / 2.1 MiB</strong> heap, zero search-data requests. On first search interaction: <strong>7.28 s / 0.77 s</strong> ready, active heap <strong>221.6 / 78.5 MiB</strong>. Faithful active heap is ~10% below the previous 245.8 MiB.</p></article>
  </div>
  <div class="pill-row"><span class="pill pass">62,827 routes + briefs exact</span><span class="pill pass">55,685 Lean targets checked</span><span class="pill pass">Incremental = clean output</span><span class="pill pass">axe-core: 0 violations</span><span class="pill warnp">Dynamic platform remains upstream</span><span class="pill warnp">Production routing not implemented</span></div>
  <div class="upstream-box"><p><strong>Production-readiness verdict.</strong> Ready for a staged pilot with LeftToSolve: Nift can own the static catalogue and briefs, while the existing Worker keeps authentication, desk, submissions, verdicts, credits and live status. The integration plan is documented in <code>PRODUCTION.md</code>; it has not been deployed into their infrastructure. The biggest remaining external checks are Worker/static routing, live-status overlay and Cloudflare/R2 file-count and caching economics.</p></div>
</section>''')

parts.append(f'''<section class="chapter wrap" id="baseline">
  <p class="eyebrow">02 · Preserved v4.20 baseline</p>
  <h2>What the first campaign established</h2>
  <p class="intro">These measurements are retained unchanged from the 23 December baseline evidence bundle (<a href="{BASE_URL}">commit {BASE['evidence_commit'][:12]}</a>). They remain the reference for static generation, serving and the original Nift-only incremental timings.</p>
  {table('Baseline v4.20.0 measurements (same dedicated 4-vCPU Sydney Linode)',
    ['Measurement','Upstream','Faithful','Agent'],
    [['Static problem pages generated','0','62,827','62,827'],
     ['Static agent briefs generated','—','62,827','62,827'],
     ['Fresh complete pipeline',f'{up_fresh:.2f} s*',f'{f_total:.2f} s',f'{a_total:.2f} s'],
     ['Warm full build',f'{up_warm:.2f} s*',f'{f_warm:.2f} s',f'{a_warm:.2f} s'],
     ['Incremental no-op','—',ms(med(bf['incremental']['noop']['wall_s'])),ms(med(ba['incremental']['noop']['wall_s']))],
     ['Single-page rebuild','—',ms(med(bf['incremental']['single']['wall_s'])),ms(med(ba['incremental']['single']['wall_s']))],
     ['Ten-page rebuild','—',ms(med(bf['incremental']['ten']['wall_s'])),ms(med(ba['incremental']['ten']['wall_s']))],
     ['Shared template rebuild','—',ms(med(bf['incremental']['shared_template']['wall_s'])),ms(med(ba['incremental']['shared_template']['wall_s']))],
     ['Problem page requests/sec',f"{bsv['upstream_problem']['median_rps']:,.0f}",f"{bsv['faithful_problem']['median_rps']:,.0f}",f"{bsv['agent_problem']['median_rps']:,.0f}"],
     ['Median request latency',f"{bsv['upstream_problem']['median_p50_ms']:.2f} ms",f"{bsv['faithful_problem']['median_p50_ms']:.2f} ms",f"{bsv['agent_problem']['median_p50_ms']:.2f} ms"],
     ['P99 request latency',f"{bsv['upstream_problem']['median_p99_ms']:.2f} ms",f"{bsv['faithful_problem']['median_p99_ms']:.2f} ms",f"{bsv['agent_problem']['median_p99_ms']:.2f} ms"]])}
  <p class="chart-note">*Upstream builds the application rather than prerendering the catalogue. Serving uses a warm local upstream Worker cache, not Cloudflare's edge. The original serving and search measurements were not rerun in this campaign; they are preserved here as historical baseline.</p>
  <p>The baseline also established exact route/content coverage, 9/9 sample statement parity, zero migration axe violations and the 59.5% authored-line reduction of the agent implementation (765 vs 1,887 lines).</p>
</section>''')

# Modes table
mode_rows=[]
for label in ['faithful','agent']:
    for mode in ['modified','hash','hybrid']:
        m=modes[label][mode]
        mode_rows.append([f'{label} · {mode}',f"{m['fresh_s'][0]:.2f} s",f"{m['warm_median_s']:.2f} s",f"{m['noop_median_s']:.3f} s",f"{m['single_median_s']:.3f} s",f"{m['ten_median_s']:.3f} s",f"{m['shared_median_s']:.2f} s",mib(m['metadata_nift_build_bytes'])])
parts.append(f'''<section class="chapter wrap" id="modes">
  <p class="eyebrow">03 · Incremental modes and portability</p>
  <h2>Hybrid is correct, but it is not the performance balance we hoped for</h2>
  <p class="intro">Both migrations were benchmarked in modified, hash and hybrid modes on the same host. Every mode produced output identical to the initial reference build. The performance difference is large and consistent: hash and hybrid hash/check per-consumer dependency state, while modified uses timestamps.</p>
  {table('Nift-only build timings by incremental mode (medians; fresh is one observation)',
    ['Implementation / mode','Fresh full','Warm full','No-op','Single edit','Ten edits','Shared template','Nift build metadata'],
    mode_rows)}
  <div class="two">
    <article class="card"><h3>Why modified wins locally</h3><p>Modified keeps Nift build metadata at <strong>13.0 MiB</strong> and checks are sub-second. Hash and hybrid grow metadata to <strong>57.7 MiB</strong> (about 4.4×) and add ~3.3 s to every no-op build, ~7 s to warm full builds and ~13 s to shared-template rebuilds. Hybrid does not recover modified's speed.</p></article>
    <article class="card"><h3>When hash is useful</h3><p>Hash mode is the portable choice when file timestamps cannot be trusted across machines or restores. It produced a no-op with identical output after mtimes were shifted, while modified and hybrid correctly rebuilt. Hybrid also rebuilt on shifted mtimes, so it offers neither hash's timestamp resilience nor modified's speed.</p></article>
  </div>
  {table('Cache portability: checkout path and second Linode (all output hashes matched the reference)',
    ['Implementation / mode','Path, preserved mtimes','Path, shifted mtimes','Second Linode, preserved mtimes','Second Linode, shifted mtimes'],
    [[f'{label} · {mode}',
      ('reused' if not port[label][mode]['path_preserved_mtime']['rebuilt'] else 'rebuilt')+f" ({port[label][mode]['path_preserved_mtime']['wall_s']:.2f} s)",
      ('reused' if not port[label][mode]['path_shifted_mtime']['rebuilt'] else 'rebuilt')+f" ({port[label][mode]['path_shifted_mtime']['wall_s']:.2f} s)",
      ('reused' if not port[label][mode]['host_preserved_mtime']['rebuilt'] else 'rebuilt')+f" ({port[label][mode]['host_preserved_mtime']['wall_s']:.2f} s)",
      ('reused' if not port[label][mode]['host_shifted_mtime']['rebuilt'] else 'rebuilt')+f" ({port[label][mode]['host_shifted_mtime']['wall_s']:.2f} s)"] for label in ['faithful','agent'] for mode in ['modified','hash','hybrid']])}
  <p class="chart-note">Portability timings are single observations on copied checkouts and vary with cold storage/page cache; the correctness result is the key: every run's output hash matched the reference. Cross-machine tests used a second dedicated Sydney Linode (ID 114562637) with the same Nift v4.20.0 binary.</p>
  <div class="note"><strong>Final committed configuration: modified mode in both repositories.</strong> The measured performance and correctness results do not justify making hybrid the default. Use hash mode explicitly when a CI/object-store cache must survive timestamp changes; keep modified for local and timestamp-preserving deployments.</div>
</section>''')

# Publication table
pub_rows=[]
for label in ['faithful','agent']:
    for name,labeltxt in [('no_changes','No upstream data changes'),('one_changed_problem','One changed problem'),('ten_changed_problems','Ten changed problems'),('one_newly_solved','One newly solved problem'),('one_added_problem','One newly added problem'),('one_removed_problem','One removed problem'),('shared_template_change','Shared template change')]:
        p=pubd[label][name]; c=p['counts'][0] if p['counts'] else {}
        pub_rows.append([f'{label} · {labeltxt}',f"{p['prep_median_s']:.2f} s",f"{p['nift_median_s']:.2f} s",f"{p['total_median_s']:.2f} s",f"{p['search_median_s']:.2f} s",f"{c.get('changed',0)} / {c.get('added',0)} / {c.get('removed',0)}"])
rec_f=pubd['faithful']['interrupted_build_recovery']; rec_a=pubd['agent']['interrupted_build_recovery']
parts.append(f'''<section class="chapter wrap" id="incremental">
  <p class="eyebrow">04 · Incremental data preparation and complete publication</p>
  <h2>From “rebuild the world” to a ~13-second catalogue update</h2>
  <p class="intro">Both <code>tools/prepare.py</code> implementations now fingerprint each problem record, compare against a deterministic preparation state, render only changed/missing pages and briefs, remove deleted/solved outputs, and write search, sitemap, programme and tracked files only when bytes change. Unchanged files keep their mtimes and bytes.</p>
  <div class="two">
    <article class="card"><h3>Record-level dependencies</h3><p>Each record fingerprint covers the complete problem payload (statement, Lean, title, kind, fields, difficulty, level, source, claim, etc.). A changed statement updates one page, one brief and search data. Deletions and solved-status changes remove both page and brief. Global dependencies are explicit: difficulty levels depend on the whole catalogue, so adding a problem changed 7 existing pages in this corpus; shared templates fan out through Nift.</p></article>
    <article class="card"><h3>Deterministic and verified</h3><p>Incremental output was compared byte-for-byte with an independent clean build (<code>--full</code> plus <code>nift build --all</code>) for a combined scenario containing a statement edit, an added problem, a solved problem and a removed problem. Both migrations matched exactly. The manifest is deterministic (no wall-clock timestamp), and the preparation state is gitignored cache.</p></article>
  </div>
  {table('Complete incremental publication: preparation + Nift generation (medians of repeated observations)',
    ['Scenario','Preparation','Nift generation','Complete pipeline','Search update','Changed / added / removed'],
    pub_rows)}
  <p>Search update is included in preparation and shown separately; it is ~0.5–0.6 s for a no-op and ~0.9–1.1 s when the search dataset changes. Preparation still reads and fingerprints the full catalogue (~4.5 s load + ~4.5 s record scan), which sets a ~12–13 s floor; the expensive page rendering is now proportional to changed records. Nift generation is ~0.15–0.66 s for data changes and ~10–11 s for a shared template.</p>
  <div class="note"><strong>Interrupted publication recovery.</strong> Killing a shared-template Nift build after 1.3 s and rerunning it restored all outputs correctly: faithful <strong>{rec_f['nift_recovery_s']:.2f} s</strong> and agent <strong>{rec_a['nift_recovery_s']:.2f} s</strong> for the recovery build (preparation was a no-op ~{rec_f['prep_s']:.1f} s / {rec_a['prep_s']:.1f} s). Recovery is slower than a clean shared rebuild because the interrupted build leaves partial state to repair, but it converges to the exact reference output.</div>
  <p class="chart-note">These are end-to-end catalogue update timings, not Nift-only timings. The baseline Nift-only incremental numbers in section 02 exclude Python preparation and are preserved separately.</p>
</section>''')

# Build charts requested: three distinct charts
parts.append(f'''<section class="chapter wrap" id="build">
  <p class="eyebrow">05 · Build comparisons without hidden work</p>
  <h2>Three different workloads, three separate charts</h2>
  <p class="intro">The previous report's single comparison mixed application compilation with complete static publication. These charts separate the workloads and show the preparation/generation split explicitly.</p>
  {stacked('Application compilation versus complete static publication — different workloads',
    'Upstream builds the application with zero prerendered problem HTML. Nift pipelines prepare data and generate 62,827 problem pages plus briefs, search and sitemaps.',
    [('Upstream Vinext',0,up_fresh,up_fresh,'up','Produces 0 static problem HTML pages.'),
     ('Nift faithful pipeline',f_prep,f_build,f_total,'','Produces 62,827 problem HTML pages + 62,827 briefs.'),
     ('Nift agent pipeline',a_prep,a_build,a_total,'','Produces 62,827 problem HTML pages + 62,827 briefs.')], 115)}
  {chart('Rendering an entire prepared catalogue — warm full build', 'Baseline v4.20.0 medians of three warm full builds; lower is better.', [('Nift faithful',f_warm,''),('Nift agent',a_warm,'alt')], 12, ' s', 2)}
  <div class="chart-pair">
    {chart('Incremental publishing of a prebuilt catalogue — sub-second edits', 'Baseline Nift-only medians in milliseconds; preparation excluded. Lower is better.', [('Faithful no changes',med(bf['incremental']['noop']['wall_s'])*1000,''),('Agent no changes',med(ba['incremental']['noop']['wall_s'])*1000,'alt'),('Faithful one problem',med(bf['incremental']['single']['wall_s'])*1000,''),('Agent one problem',med(ba['incremental']['single']['wall_s'])*1000,'alt'),('Faithful ten problems',med(bf['incremental']['ten']['wall_s'])*1000,''),('Agent ten problems',med(ba['incremental']['ten']['wall_s'])*1000,'alt')], 300, ' ms', 0)}
    {chart('Incremental publishing — shared template change', 'Baseline Nift-only medians in milliseconds; preparation excluded. Lower is better.', [('Faithful shared template',med(bf['incremental']['shared_template']['wall_s'])*1000,''),('Agent shared template',med(ba['incremental']['shared_template']['wall_s'])*1000,'alt')], 12000, ' ms', 0)}
  </div>
  <p class="chart-note">The sub-second chart uses milliseconds rather than rounded seconds so 151 ms, 162 ms, 219 ms and 240 ms remain distinguishable. End-to-end data updates add ~12–13 s of preparation and are reported in section 04.</p>
</section>''')

# Serving section: equivalent problem page only; separate non-equivalent context
uc=bsv['upstream_problem']; fc=bsv['faithful_problem']; ac=bsv['agent_problem']; us=bsv['upstream_search_api']; fh=bsv['faithful_home']; ah=bsv['agent_home']
parts.append(f'''<section class="chapter wrap" id="serving">
  <p class="eyebrow">06 · Static serving (preserved baseline)</p>
  <h2>Equivalent problem-page requests, plus separate context</h2>
  <p class="intro">The serving comparison below is preserved from the baseline campaign. The main comparison is the same problem-page workload. Homepage and search-API figures are shown separately because they are not equivalent work.</p>
  {chart('Problem page throughput — equivalent route workload', 'wrk, 20 keep-alive connections, 10 s per sample, median of three. Upstream is a warm local Worker cache HIT; migrations are nginx static files on the same host.', [('Upstream problem page',uc['median_rps'],'up'),('Faithful problem page',fc['median_rps'],''),('Agent problem page',ac['median_rps'],'alt')], 9000, ' rps', 0)}
  {table('Problem page latency and throughput (baseline, median of three samples)',
    ['Target','Median rps','p50','p95','p99'],
    [['Upstream problem (warm Worker cache HIT)',f"{uc['median_rps']:,.1f}",f"{uc['median_p50_ms']:.2f} ms",f"{uc['median_p95_ms']:.2f} ms",f"{uc['median_p99_ms']:.2f} ms"],
     ['Faithful problem (nginx static)',f"{fc['median_rps']:,.1f}",f"{fc['median_p50_ms']:.2f} ms",f"{fc['median_p95_ms']:.2f} ms",f"{fc['median_p99_ms']:.2f} ms"],
     ['Agent problem (nginx static)',f"{ac['median_rps']:,.1f}",f"{ac['median_p50_ms']:.2f} ms",f"{ac['median_p95_ms']:.2f} ms",f"{ac['median_p99_ms']:.2f} ms"]])}
  {table('Separate context — not equivalent to the problem-page comparison',
    ['Target','Median rps','p50','p95','p99'],
    [['Upstream search API',f"{us['median_rps']:,.1f}",f"{us['median_p50_ms']:.2f} ms",f"{us['median_p95_ms']:.2f} ms",f"{us['median_p99_ms']:.2f} ms"],
     ['Faithful home (nginx static)',f"{fh['median_rps']:,.1f}",f"{fh['median_p50_ms']:.2f} ms",f"{fh['median_p95_ms']:.2f} ms",f"{fh['median_p99_ms']:.2f} ms"],
     ['Agent home (nginx static)',f"{ah['median_rps']:,.1f}",f"{ah['median_p50_ms']:.2f} ms",f"{ah['median_p95_ms']:.2f} ms",f"{ah['median_p99_ms']:.2f} ms"]])}
  <p class="chart-note">Do not compare the search API row with the static homepage row as if they were the same operation. The upstream baseline is a local preview with a warm Worker cache, not Cloudflare's production edge; the migrations are static files on the same 4-vCPU host.</p>
</section>''')

# Search section
fs=srch['faithful']; ags=srch['agent']; fr=fs['resource'][0] if fs['resource'] else {}; ar=ags['resource'][0] if ags['resource'] else {}
parts.append(f'''<section class="chapter wrap" id="search">
  <p class="eyebrow">07 · Browser search improvements</p>
  <h2>Stop paying for search before someone searches</h2>
  <p class="intro">Both migrations now keep the server-rendered initial results visible and defer fetching/building the search index until the visitor focuses the search field or uses a filter/tab. Once loaded, search semantics, filters, sorting and result counts are unchanged. The faithful migration also releases its temporary MiniSearch document array after indexing.</p>
  {table('Initial page load versus active search (Chromium, 1280×900, one observation each)',
    ['Measurement','Faithful','Agent'],
    [['Initial page load time',f"{fs['initial_ms']:,.0f} ms",f"{ags['initial_ms']:,.0f} ms"],
     ['Search index requested before engagement',f"{fs['initial_search_requests']} requests",f"{ags['initial_search_requests']} requests"],
     ['Initial JS heap',mib(fs['initial_heap_bytes']),mib(ags['initial_heap_bytes'])],
     ['Initial page transfer (all resources)',mib(fs['initial_transfer_bytes']),mib(ags['initial_transfer_bytes'])],
     ['On-demand search ready after focus',f"{fs['on_demand_ready_ms']/1000:.2f} s",f"{ags['on_demand_ready_ms']/1000:.2f} s"],
     ['Active JS heap after index load',mib(fs['active_heap_bytes']),mib(ags['active_heap_bytes'])],
     ['Search dataset raw',mib(fs['raw_bytes']),mib(ags['raw_bytes'])],
     ['Search dataset gzip (gzip -9)',mib(fs['gzip_bytes']),mib(ags['gzip_bytes'])],
     ['Resource load duration',f"{fr.get('duration',0):,.0f} ms",f"{ar.get('duration',0):,.0f} ms"],
     ['Query evaluation (5 runs)',f"{rng(fs['eval_timings_ms'],1)} ms",f"{rng(ags['eval_timings_ms'],1)} ms"],
     ['Filter / sort checks','source, kind and sort passed','source, kind and sort passed']])}
  <div class="two">
    <article class="card"><h3>What improved</h3><p>Initial catalogue pages avoid a <strong>22.8 MiB / 18.7 MiB</strong> raw index download and index construction. Initial heap is ~2 MiB and initial load is under a second. Faithful active heap fell from <strong>245.8 MiB</strong> to <strong>221.6 MiB</strong> (~10%) after releasing temporary documents. Agent active search remains much lighter at <strong>78.5 MiB</strong>.</p></article>
    <article class="card"><h3>What did not change</h3><p>On-demand search still downloads the full index and builds the engine; lazy loading improves initial page cost, not the cost when someone actually searches. Faithful on-demand readiness was 7.28 s in this run (baseline 6.29 s; single-observation host variance), agent 0.77 s (baseline 1.08 s). Result counts still differ between implementations and upstream FTS (e.g. “twin primes”: 183 faithful / 171 agent vs upstream API 209).</p></article>
  </div>
  <p>Further options—partitioned/lazy indexes, a server search endpoint or retaining upstream's search API—remain open. We did not sacrifice mathematical search coverage or correctness to improve the numbers; the lazy-loading change preserves the same index and query behavior.</p>
</section>''')

# Production section
parts.append(f'''<section class="chapter wrap" id="production">
  <p class="eyebrow">08 · Production integration plan</p>
  <h2>Keep the platform. Put the catalogue on Nift.</h2>
  <p class="intro">The full plan is committed as <code>PRODUCTION.md</code> in both migration repositories. It is a proposal for LeftToSolve review, not a deployed change to their site.</p>
  <div class="two">
    <article class="card"><h3>Request ownership</h3><p>Keep the existing <code>open-math-agents</code> Worker on <code>lefttosolve.com</code>. Serve the static catalogue allowlist from Nift: home, programmes, <code>/p/&lt;id&gt;</code>, <code>/p/&lt;id&gt;/agent.txt</code>, search data, sitemaps, robots and static assets. All <code>/api/*</code>, auth, desk, submissions, verdicts, credits, reviews, proposals, non-GET requests and dynamic per-problem sections stay with the existing Worker.</p></article>
    <article class="card"><h3>Live status overlay</h3><p>Static pages render immediately with a snapshot notice. A small read-only upstream endpoint such as <code>/api/catalogue-status?ids=…</code> can supply current solved/claimed/lease/verdict badges with short cache headers; a tiny same-origin script updates the status region progressively and fails open to the snapshot. No private or authenticated data enters the static build.</p></article>
  </div>
  <div class="two">
    <article class="card"><h3>Cloudflare fit and file count</h3><p>The output is 125,760–125,816 files (~678–719 MiB). Direct Pages/Workers Static Assets upload must be checked against current file-count limits (Pages documents a 20,000-file limit; verify Workers Assets too). The realistic options are an R2/static origin served through the existing Worker with cache, or a dedicated static origin/CDN behind the same domain. Keep the existing D1/KV/R2/Supabase bindings and secrets untouched.</p></article>
    <article class="card"><h3>Sync, rollback and SEO</h3><p>CI restores preparation/Nift caches, runs incremental prepare + Nift build, validates routes/content/search, uploads a versioned output manifest and atomically promotes it. Keep the previous version and a Worker feature flag that falls back to the existing application. Preserve canonical URLs, JSON-LD, sitemaps, robots and <code>agent.txt</code>; decide a terminal-page or redirect policy for solved/removed problem URLs instead of silent 404s.</p></article>
  </div>
  <div class="note"><strong>What is still needed before production.</strong> Implement and test the static-route branch in the Worker, the status endpoint/overlay, R2/CDN deployment and cache purge, CI caching/rollback, and a canary with instant fallback. The experiment provides the static catalogue, incremental update path, evidence and plan; it does not claim those production integration steps are already done.</div>
</section>''')

# Verification section
routes=ver['routes']; browser=ver['browser']; axe=ver['axe']
parts.append(f'''<section class="chapter wrap" id="verification">
  <p class="eyebrow">09 · Verification and correctness</p>
  <h2>Exact routes, clean equivalence, browser checks</h2>
  <div class="proof-grid">
    <div><strong>0</strong><span>bad routes after checking 62,827 pages + briefs + 33 programmes</span></div>
    <div><strong>55,685</strong><span>Lean targets checked in generated pages</span></div>
    <div><strong>0</strong><span>broken links among 41 / 42 sampled internal links</span></div>
    <div><strong>0</strong><span>axe-core violations in both migrations</span></div>
  </div>
  <div class="columns">
    <article class="card"><h3>Route and content audit</h3><p>Both final clones contain exactly 62,827 problem HTML pages, 62,827 briefs, 33 programme pages and 62,827 search rows, with zero missing/extra pages or briefs. Sitemaps contain 62,827 problem URLs. Every generated page was checked for title, canonical, description, JSON-LD, statement and Lean structure; 55,685 Lean targets matched their source text.</p><p>Browser checks at 390 px and 1280 px found no overflow and no console errors on home, programme, problem and brief pages. KaTeX rendered on sample problems; JSON-LD parsed; search worked after lazy engagement.</p></article>
    <article class="card"><h3>Incremental and clean equivalence</h3><p>Incremental preparation and Nift build were compared with an independent clean build for a combined mutation (statement edit, added problem, solved problem, removed problem). The complete generated tree hashes matched for both migrations: faithful <code>5cada43a…</code>, agent <code>01647040…</code>. Deletion checks confirmed removed pages, briefs and search rows disappear; added records appear in pages, briefs, search and counts.</p><p>These are representative browser/accessibility checks plus exhaustive route/content checks, not an exhaustive pixel or assistive-technology audit of every route.</p></article>
  </div>
</section>''')

# Verdict section
parts.append(f'''<section class="chapter wrap" id="verdict">
  <p class="eyebrow">10 · Maintenance models and recommendation</p>
  <h2>Which implementation for which maintenance model?</h2>
  <div class="recommend">
    <article class="preferred"><p class="eyebrow">Human + agent maintenance</p><h3>Faithful or agent, by priority</h3><p>For a team maintaining the catalogue with both humans and agents, <strong>faithful</strong> is the safer default when upstream visual continuity, fonts and MiniSearch behavior matter. <strong>Agent</strong> is attractive when lower source size, faster preparation and lower client search heap matter more; its custom styling and search ranking are deliberate differences. Both now have incremental preparation and the same route coverage.</p></article>
    <article><p class="eyebrow">Agent-led, human-directed maintenance</p><h3>Agent migration</h3><p>For agent-led maintenance under human review, the <strong>agent migration</strong> is the stronger fit: 765 authored lines versus 1,887 (59.5% fewer), parallel preparation, no web fonts/MiniSearch, 78.5 MiB active search heap and compact assets. Human review is still required for mathematical content, Lean statements and upstream data changes; deterministic generation does not replace correctness review.</p></article>
  </div>
  <div class="upstream-box"><p><strong>Agent-only maintenance is not recommended for the mathematical corpus.</strong> Agents can run the incremental pipeline and inspect diffs, but statement/Lean correctness, source licensing and upstream status changes need human ownership. For the platform as a whole, keep the existing Worker authoritative for dynamic community functionality and pilot Nift on the static catalogue with a fallback.</p></div>
  <p><strong>Recommendation to approach LeftToSolve:</strong> propose a staged pilot, not a wholesale replacement. Start with the static catalogue and briefs, integrate through the existing Worker with a feature flag, add the live-status overlay and validate hosting/caching. The engineering case is now stronger: exact static generation, sub-second Nift edits, ~13 s end-to-end catalogue updates, lighter initial search and a documented rollback/integration path.</p>
</section>''')

parts.append(f'''<section class="chapter wrap" id="limits">
  <p class="eyebrow">11 · Limits and what is not claimed</p>
  <h2>Read the boundaries with the numbers</h2>
  <dl class="method">
    <dt>Static scope only</dt><dd>Dynamic accounts, desk leases, proof submissions, verdicts, credits, reviews, proposals, live status and other upstream services are not reimplemented. Production routing/status integration is a plan, not a deployed result.</dd>
    <dt>Preparation floor</dt><dd>Incremental preparation still reads and fingerprints the full catalogue (~4.5 s load + ~4.5 s record scan), so end-to-end updates have a ~12–13 s floor even when one page changes. Page rendering is proportional to changed records; search serialization is ~0.5–1.1 s.</dd>
    <dt>Mode tradeoffs</dt><dd>Modified relies on timestamps; hash is portable across timestamp changes but costs ~3.3–3.5 s per no-op and ~57.7 MiB metadata; hybrid behaves like hash in these tests and rebuilds on shifted mtimes. Final committed config is modified for both; hash is available for portable CI caches.</dd>
    <dt>Single-host and small samples</dt><dd>Mode and publication timings are from one dedicated 4-vCPU Sydney Linode; some scenarios have two or three repeats and recovery/portability are single observations. Host/cache variance is visible (e.g. first fresh builds and shared-template outliers). Portability timings are not a performance distribution.</dd>
    <dt>Search</dt><dd>Lazy loading improves initial page cost, not on-demand index download/construction. Faithful on-demand readiness was 7.28 s in this run; agent 0.77 s. Search result counts differ from upstream FTS and between migrations; query timings include Playwright/DOM overhead. No exhaustive relevance evaluation was performed.</dd>
    <dt>Baseline serving</dt><dd>The serving comparison is preserved from the first campaign and uses a warm local upstream Worker cache, not Cloudflare edge. Home and search API rows are not equivalent work and are not compared as a speedup.</dd>
    <dt>Verification</dt><dd>All route paths, briefs, programme pages, search rows and Lean targets were checked; browser, link and axe checks used representative samples. Clean equivalence was verified for a combined mutation, not every possible mutation sequence.</dd>
    <dt>No core changes</dt><dd>Nift v4.20.0 was used unmodified. No v4.21 candidate or core performance claim is made.</dd>
  </dl>
</section>''')

parts.append(f'''<section class="chapter wrap" id="evidence">
  <p class="eyebrow">12 · Evidence and reproduction</p>
  <h2>Pinned revisions, raw observations and plan</h2>
  <p class="intro">Raw JSON, logs, portability receipts, clean-equivalence receipt and source manifest are pinned in lab-evidence at commit <code>{esc(E['commit'][:12])}</code>; the teardown receipt is recorded in the following evidence commit. The baseline evidence remains at commit <code>{BASE['evidence_commit'][:12]}</code>.</p>
  <p class="actions"><a class="button" href="{EV_URL}">Production-readiness evidence ↗</a><a class="button alt" href="{BASE_URL}">Baseline v4.20 evidence ↗</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve/tree/{M['faithful']}">Faithful at {M['faithful'][:7]} ↗</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve-agent/tree/{M['agent']}">Agent at {M['agent'][:7]} ↗</a><a class="button alt" href="https://github.com/lefttosolve2/open-math-agents/tree/{M['upstream']}">Upstream at {M['upstream'][:7]} ↗</a></p>
  {table('Pinned revisions and campaign hosts',
    ['Item','Value'],
    [['Upstream','<code>lefttosolve2/open-math-agents</code> @ <code>'+esc(M['upstream'])+'</code>'],
     ['Faithful migration','<code>nift-experiments/lefttosolve</code> @ <code>'+esc(M['faithful'])+'</code>'],
     ['Agent migration','<code>nift-experiments/lefttosolve-agent</code> @ <code>'+esc(M['agent'])+'</code>'],
     ['Nift','v4.20.0 Linux binary SHA-256 <code>'+esc(UP['nift_binary']['sha256'])+'</code>'],
     ['Primary host','Linode <code>114558009</code>, g6-dedicated-4, ap-southeast (Sydney), 4 vCPU / 8 GiB / 160 GB'],
     ['Portability host','Linode <code>114562637</code>, g6-dedicated-4, ap-southeast (Sydney), same Nift binary'],
     ['Production plan','<code>PRODUCTION.md</code> in both migration repositories (routing, live status, Cloudflare/R2 fit, sync, rollback, SEO)']])}
  <pre><code># read-only upstream checkout at the pinned commit, with data/gen built
git clone https://github.com/nift-experiments/lefttosolve.git
git clone https://github.com/nift-experiments/lefttosolve-agent.git
export UPSTREAM_DIR=/path/to/open-math-agents
cd lefttosolve    # or lefttosolve-agent
python3 tools/prepare.py --timings   # incremental catalogue preparation
nift build                           # incremental Nift publication
nift build --all                     # full/recovery build
python3 tools/prepare.py --full      # force full preparation for clean comparison
# serve public/ with nginx; map /p/&lt;id&gt; to /p/&lt;id&gt;.html</code></pre>
  <p>Generated corpus, content and public outputs are gitignored; the upstream corpus is read-only and not redistributed. See each repository’s <code>README.md</code>, <code>PRODUCTION.md</code>, <code>UPSTREAM.md</code>, <code>THIRD_PARTY_NOTICES.md</code> and <code>investigation/KNOWN-DIVERGENCES.md</code> for provenance, licences and known gaps.</p>
</section>
<footer class="wrap"><span>LeftToSolve / Nift v4.20.0 · production-readiness campaign · 23 December 2026</span><a href="@path('sites/')">Explore the migration series →</a><span>Independent experiment · not affiliated with LeftToSolve</span></footer>
</main>''')

(D / 'index.html').write_text('\n'.join(parts) + '\n')
print('rendered', D / 'index.html')
