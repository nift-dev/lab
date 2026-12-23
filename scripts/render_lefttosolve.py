#!/usr/bin/env python3
"""Render the LeftToSolve campaign report from its compact published summary.

Canonical raw evidence lives in nift-experiments/lab-evidence at the commit
recorded in content/sites/lefttosolve/published.json. Running this script only
writes content/sites/lefttosolve/index.html; it performs no network, benchmark
or deployment work.
"""
from pathlib import Path
import html, json, statistics

R = Path(__file__).resolve().parents[1]
D = R / 'content/sites/lefttosolve'
pub = json.loads((D / 'published.json').read_text())
d = json.loads((D / 'results.json').read_text())
E = pub['evidence']
EV_URL = f"https://github.com/nift-experiments/lab-evidence/tree/{E['commit']}/{E['path']}"
UP = d['upstream']
M = pub['measured_commits']

def esc(v):
    return html.escape(str(v), quote=True)

def med(xs):
    return statistics.median(xs)

def rng(xs, nd=2):
    return f"{min(xs):.{nd}f}–{max(xs):.{nd}f}"

def chart(title, sub, rows, maxv, unit='', nd=1):
    s = f'<figure class="chart"><h3>{esc(title)}</h3><p class="chart-sub">{esc(sub)}</p>'
    for label, value, cls in rows:
        pct = max(0, min(100, value / maxv * 100))
        s += (f'<div class="chart-row {cls}"><div class="chart-label">{esc(label)}</div>'
              f'<div class="chart-track" aria-hidden="true"><i style="width:{pct:.3f}%"></i></div>'
              f'<div class="chart-val">{value:,.{nd}f}{unit}</div></div>')
    return s + '</figure>'

def table(caption, head, rows):
    s = f'<div class="table-scroll" tabindex="0" role="region" aria-label="{esc(caption)}"><table><caption>{esc(caption)}</caption><thead><tr>'
    s += ''.join(f'<th scope="col">{h}</th>' for h in head) + '</tr></thead><tbody>'
    for row in rows:
        s += '<tr>' + ''.join((f'<th scope="row">{c}</th>' if i == 0 else f'<td>{c}</td>') for i, c in enumerate(row)) + '</tr>'
    return s + '</tbody></table></div>'

u = d['build']['upstream']; f = d['build']['faithful']; a = d['build']['agent']
up_fresh_med = u['fresh_median']; f_total = f['total_median']; a_total = a['total_median']
sv = d['serving']; se = d['search']; ver = d['verification']

# Hero SVG: graph-lattice / prime constellation motif with two inheritance markers.
hero_svg = '''<svg viewBox="0 0 620 470" role="img" aria-label="Mathematical graph lattice with two static inheritance bars and route count 62,827">
<defs>
  <linearGradient id="lts-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#12213a"/><stop offset="1" stop-color="#060c16"/></linearGradient>
  <pattern id="lts-grid" width="31" height="31" patternUnits="userSpaceOnUse"><path d="M31 0H0V31" fill="none" stroke="#e0aa47" stroke-width=".5" opacity=".16"/></pattern>
  <radialGradient id="lts-glow"><stop offset="0" stop-color="#e0aa47" stop-opacity=".28"/><stop offset="1" stop-color="#e0aa47" stop-opacity="0"/></radialGradient>
</defs>
<rect width="620" height="470" fill="url(#lts-bg)"/><rect width="620" height="470" fill="url(#lts-grid)"/>
<circle cx="410" cy="180" r="170" fill="url(#lts-glow)"/>
<g fill="none" stroke="#65b8ae" stroke-width="1" opacity=".5">
  <path d="M72 292L145 212L218 254L285 164L354 226L430 152L486 205L548 143"/>
  <path d="M145 212L170 120L285 164L310 86L430 152L466 92M218 254L246 328L354 226L396 308L486 205M72 292L122 352L246 328"/>
</g>
<g stroke="#e0aa47" stroke-width="1.1" opacity=".62">
  <path d="M145 212L285 164L430 152L548 143M218 254L354 226L486 205M170 120L310 86L466 92"/>
</g>
<g fill="#fbf7ec"><circle cx="72" cy="292" r="4"/><circle cx="145" cy="212" r="5"/><circle cx="218" cy="254" r="4"/><circle cx="285" cy="164" r="6" fill="#e0aa47"/><circle cx="354" cy="226" r="4"/><circle cx="430" cy="152" r="6" fill="#e46f51"/><circle cx="486" cy="205" r="4"/><circle cx="548" cy="143" r="5" fill="#65b8ae"/><circle cx="170" cy="120" r="3"/><circle cx="310" cy="86" r="4" fill="#65b8ae"/><circle cx="466" cy="92" r="3"/><circle cx="246" cy="328" r="3"/><circle cx="396" cy="308" r="4" fill="#e0aa47"/><circle cx="122" cy="352" r="3"/></g>
<g font-family="ui-monospace,SFMono-Regular,Consolas,monospace" fill="#a9b6c8" font-size="10" letter-spacing="1.3">
  <text x="32" y="40">OPEN-MATH-AGENTS / PINNED 4996fd5</text>
  <text x="32" y="442">FIG. 1 — ONE CORPUS, TWO STATIC INHERITANCES</text>
</g>
<text x="32" y="92" font-family="Georgia,serif" font-style="italic" font-size="47" fill="#fbf7ec">62,827</text>
<text x="213" y="92" font-family="Georgia,serif" font-style="italic" font-size="27" fill="#e0aa47">problems</text>
<text x="32" y="120" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" letter-spacing="1" fill="#a9b6c8">62,848 ROWS − 23 SOLVED OVERRIDES = 62,827 LISTED ROUTES</text>
<g transform="translate(32 382)">
  <text x="0" y="0" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" fill="#a9b6c8">UPSTREAM CACHE-HIT</text>
  <rect x="0" y="10" width="188" height="6" rx="3" fill="#e46f51"/><text x="198" y="17" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" fill="#e46f51">387 rps</text>
  <text x="0" y="42" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" fill="#a9b6c8">NIFT STATIC / NGINX</text>
  <rect x="0" y="52" width="552" height="6" rx="3" fill="#e0aa47"/><text x="0" y="76" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" fill="#e0aa47">FAITHFUL 8,356 · AGENT 8,192 rps · 20 CONNECTIONS, 10 s</text>
</g>
</svg>'''

parts = []
parts.append(f'''<header class="mast wrap">
  <a class="brand" href="@path('sites/lefttosolve/')"><i aria-hidden="true">∑</i><span>Nift Labs</span> · LeftToSolve</a>
  <nav aria-label="Report sections"><a href="#summary">Summary</a><a href="#scope">Scope</a><a href="#architecture">Architecture</a><a href="#build">Build</a><a href="#serving">Serving</a><a href="#search">Search</a><a href="#verification">Verification</a><a href="#recommendation">Verdict</a><a href="#evidence">Evidence</a></nav>
  <a class="back" href="@path('sites/')">All experiments →</a>
</header>
<main id="main">
<section class="hero wrap">
  <div>
    <p class="eyebrow">Independent migration campaign · 23 December 2026 · Nift v4.20.0</p>
    <h1>62,827 problems,<br><em>published twice</em>.</h1>
    <p class="lede">A fresh second LeftToSolve campaign, rebuilt from the 23 December upstream revision on one dedicated Sydney host: a faithful static inheritance and an agent-optimised one, both carrying the complete listed catalogue, its briefs and programme pages.</p>
    <p>Every listed problem gets a static page and brief. Nift warm full builds settle around <strong>9.6–10.0 s</strong>, no-op incremental checks around <strong>0.15–0.16 s</strong> and single-page edits around <strong>0.23–0.25 s</strong>. nginx serves the problem pages at <strong>8,192–8,356 rps</strong> versus <strong>387 rps</strong> from a warm local upstream Worker cache in the same test. The agent migration prepares the corpus in parallel, ships a 711 MB output and cuts browser search heap to <strong>79 MB</strong> from the faithful migration’s <strong>246 MB</strong>.</p>
    <p><strong>But this is a catalogue migration, not a clone of the whole platform.</strong> Upstream desk leases, accounts, proof verdicts, credits, proposals and submissions remain upstream services. Read the scope and comparability notes before reusing a number.</p>
    <p class="actions"><a class="button" href="#summary">Read the findings</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve/tree/{M['faithful']}">Faithful repository ↗</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve-agent/tree/{M['agent']}">Agent repository ↗</a></p>
  </div>
  <figure class="plate">{hero_svg}<figcaption class="plate-caption"><span>Fig. 1 · Catalogue graph, not a measured prime constellation</span><span>62,827 × 2 static routes</span></figcaption></figure>
</section>
<nav class="section-nav wrap" aria-label="Contents">
  <a href="#summary">01 Summary</a><a href="#scope">02 Provenance</a><a href="#inventory">03 Inventory</a><a href="#architecture">04 Architecture</a><a href="#build">05 Build</a><a href="#incremental">06 Incremental</a><a href="#serving">07 Serving</a><a href="#search">08 Search</a><a href="#memory">09 Memory</a><a href="#verification">10 Verification</a><a href="#recommendation">11 Verdict</a><a href="#limits">12 Limits</a><a href="#evidence">13 Evidence</a>
</nav>''')

parts.append(f'''<section class="chapter wrap" id="summary">
  <p class="eyebrow">01 · Executive summary</p>
  <h2>The static catalogue moves cleanly. The community platform stays upstream.</h2>
  <p class="intro">Two independent implementations of the same pinned corpus pass route and content checks with zero missing or extra routes. Faithful keeps the upstream visual language, fonts, KaTeX and MiniSearch; agent keeps KaTeX but replaces the presentation and search layer with compact vanilla assets and parallel preparation. Neither changes Nift core.</p>
  <div class="grid3">
    <article class="card"><p class="eyebrow">Fresh pipeline · prep + full build</p><p class="metric">{up_fresh_med:.2f} s → {f_total:.1f} / {a_total:.1f} s</p><p>Upstream <code>build:vinext</code> median versus faithful and agent complete static pipeline. Nift’s build phase alone is <strong>{u_med_build if False else '10.5–11.1 s'}</strong>; the remaining gap is mostly Python preparation. Upstream does not prerender the 62,827 pages, so this is not equal output work.</p></article>
    <article class="card"><p class="eyebrow">Serving · warm local upstream cache</p><p class="metric">387 → 8,356 rps</p><p>20 keep-alive connections, 10 s per sample, median of three: faithful problem page <strong>8,356 rps</strong> (p50 2.17 ms), agent <strong>8,192 rps</strong> (p50 2.28 ms). Upstream used a local Vite/Wrangler preview Worker cache HIT, not Cloudflare edge.</p></article>
    <article class="card"><p class="eyebrow">Browser search · Loaded index</p><p class="metric">246 → 79 MB heap</p><p>Agent dominates readiness (<strong>1.08 s</strong> vs <strong>6.29 s</strong>) and heap (<strong>78.8 MB</strong> vs <strong>245.8 MB</strong>). Its index is 19.6 MB versus 23.9 MB raw. Result counts differ from faithful and upstream FTS; this is a different search implementation, not identical relevance.</p></article>
  </div>
  <div class="pill-row"><span class="pill pass">Routes exact: bad_checked 0</span><span class="pill pass">9/9 statement samples match</span><span class="pill pass">80 links checked · 0 broken</span><span class="pill pass">axe-core: 0 migration violations</span><span class="pill warnp">Dynamic services excluded</span><span class="pill warnp">Search counts differ</span></div>
  <div class="upstream-box"><p><strong>Our maintenance verdict.</strong> If the deliverable is the public problem catalogue, either Nift migration is viable; we would maintain the <strong>agent migration</strong> for faster preparation, smaller output and much lower client search memory, or the <strong>faithful migration</strong> where visual and interaction continuity with upstream matters more. Neither replaces upstream for accounts, desk reservations, proof verification, credits, proposals or submissions.</p></div>
</section>''')

parts.append(f'''<section class="chapter wrap" id="scope">
  <p class="eyebrow">02 · Provenance and scope</p>
  <h2>A frozen corpus, a precise boundary</h2>
  <p class="intro">Pinned upstream: <code>lefttosolve2/open-math-agents</code> at <code>{esc(UP['upstream_commit'])}</code> (23 Dec 2026 01:56 UTC), read-only. The generated corpus was not vendored or modified. Both new repositories pin the same upstream revision and link back for dynamic functionality.</p>
  <div class="columns">
    <article class="card"><span class="tag">Included</span><h3>Public mathematical catalogue</h3><p>Every listed problem page, agent brief, source programme page, home and programme indexes, sitemaps, robots, KaTeX rendering, statement/Lean/source metadata, JSON-LD and canonical metadata. Static search/filter/sort over the pinned catalogue.</p><ul class="clean"><li>62,848 catalogue rows; 23 solved overrides → <strong>62,827</strong> listed problems.</li><li>46,123 open, 9,480 known, 7,142 unformalized, 82 warmup; 33 source programmes.</li><li>61,637 problem statements and 55,685 Lean declarations available in the frozen data.</li></ul></article>
    <article class="card"><span class="tag b">Deliberately not reimplemented</span><h3>Dynamic community platform</h3><p>Desk leases, authentication/accounts, proof verdict and credit workflows, reviews/comments, proposals, submissions, live/solved/research maps, news, papers, letters, biology/physics/challenges and other per-problem dynamic sections. These remain upstream surfaces; the static migrations do not pretend to be a full application replacement.</p><ul class="clean"><li>No user-generated state, no server-side search index, no D1/KV/Supabase equivalent.</li><li>No regression suite for upstream account, submission or proof workflows was claimed.</li><li>Independent experiment; no LeftToSolve or upstream endorsement.</li></ul></article>
  </div>
  <div class="note warn"><strong>Prior v1 campaign retained.</strong> The earlier LeftToSolve migration cohort was archived before this campaign in <a href="https://github.com/nift-experiments/lab-evidence/tree/bb8026d5/sites/lefttosolve/historical-v1">lab-evidence historical-v1</a>, with old repository bundles and timings preserved. This is a fresh second campaign on the current upstream revision, not a rewrite or silent replacement of those results. Old GitHub repos were archived/renamed because the token lacked repository deletion permission; the new repos use the original names.</div>
</section>''')

parts.append(f'''<section class="chapter wrap" id="inventory">
  <p class="eyebrow">03 · Corpus and route inventory</p>
  <h2>62,827 problem pages plus briefs and programmes</h2>
  <p class="intro">Both migrations generate the same content inventory from the pinned <code>data/gen</code> files. Outputs are generated and gitignored; only authored templates, vendored assets, notices and preparation tooling are tracked.</p>
  {table('Generated static route inventory (identical in both migrations)',
    ['Surface','Count','Pattern / notes'],
    [['Problem pages','62,827','<code>/p/&lt;id&gt;.html</code>'],
     ['Agent briefs','62,827','<code>/p/&lt;id&gt;/agent.txt</code>'],
     ['Programme pages','33','<code>/programs/&lt;source&gt;</code>'],
     ['Entry and machine routes','home, programmes, search, sitemaps, robots','static discovery and brief surfaces'],
     ['Route verification','bad_checked: 0','zero missing/extra pages, briefs or programme pages']])}
  <div class="proof-grid">
    <div><strong>125,816</strong><span>faithful public files</span></div>
    <div><strong>125,760</strong><span>agent public files</span></div>
    <div><strong>62,862</strong><span>generated content files per migration</span></div>
    <div><strong>33</strong><span>source programmes</span></div>
  </div>
  <div class="note"><strong>Counts come from the pinned data, not the README.</strong> Upstream prose counts disagree with the generated catalogue. This report uses the 62,848 generated rows and 62,827 post-override routes actually verified in both migrations.</div>
</section>''')

parts.append(f'''<section class="chapter wrap" id="architecture">
  <p class="eyebrow">04 · Architecture and implementations</p>
  <h2>Same publish boundary, two inheritance choices</h2>
  <p class="intro">Both migrations run a Python preparation step over the read-only upstream data, write tracked content and derived search/brief artefacts, then ask Nift v4.20.0 for a complete static build. Nift core is unchanged in this campaign.</p>
  <div class="columns">
    <article class="card"><span class="tag">Faithful — lefttosolve</span><h3>Preserve the upstream surface</h3><p>Retains upstream CSS, Newsreader/Inter/JetBrains Mono fonts, KaTeX and MiniSearch. Templates mirror upstream page structure; statement/Lean/source metadata and JSON-LD are preserved. Preparation is serial Python.</p><ul class="clean"><li>1,887 authored source lines; 140 tracked files; 3.13 MB tracked.</li><li>0 npm runtime dependencies (vendored KaTeX/MiniSearch/assets); Nift binary + Python stdlib prep.</li><li>Public output 753.4 MB / 125,816 files; assets 3.04 MB.</li></ul></article>
    <article class="card"><span class="tag b">Agent — lefttosolve-agent</span><h3>Compact assets and parallel preparation</h3><p>Custom CSS and vanilla JavaScript, no web-font payload, no MiniSearch dependency, compact server-generated linear token search, and 4-worker Python preparation. KaTeX is retained for mathematics.</p><ul class="clean"><li>765 authored source lines; 84 tracked files; 1.48 MB tracked.</li><li>0 npm runtime dependencies (vendored KaTeX only); parallel prep.</li><li>Public output 710.6 MB / 125,760 files; assets 1.40 MB.</li></ul></article>
  </div>
  <p>Thus the agent migration is not merely a visual reskin: it changes preparation parallelism, client search structure and assets, while sharing the same route coverage and correct mathematical content. Both remain static nginx deployments with no runtime application server.</p>
</section>''')

parts.append(f'''<section class="chapter wrap" id="build">
  <p class="eyebrow">05 · Build measurements</p>
  <h2>Fast build phase, preparation-dominated full pipeline</h2>
  <p class="intro">All build observations ran on the same 4-vCPU Linode. Upstream observations use <code>npm run build:vinext</code>; migration fresh observations use clean clones with three fresh and three warm-end-state runs. First fresh observations are retained below because cold-cache variability is real.</p>
  {chart('Complete fresh pipeline wall time', 'Median & ranges in tables below; prep + Nift build for migrations, build:vinext for upstream. Not equal output work.', [('Upstream build:vinext',up_fresh_med,'up'),('Faithful prep + Nift',f_total,''),('Agent prep + Nift',a_total,'alt')], 115, ' s')}
{table('Fresh pipeline timings (seconds) — all observations and median',
  ['Implementation','Preparation observations','Build observations','Total observations','Median total'],
  [['Upstream <code>build:vinext</code>','—','—',', '.join(f'{x:.3f}' for x in u['fresh_s']),f"{up_fresh_med:.3f}"],
   ['Faithful',', '.join(f'{x:.3f}' for x in f['prep_s']),', '.join(f'{x:.3f}' for x in f['build_s']),', '.join(f'{x:.3f}' for x in f['total_s']),f"{f_total:.3f}"],
   ['Agent',', '.join(f'{x:.3f}' for x in a['prep_s']),', '.join(f'{x:.3f}' for x in a['build_s']),', '.join(f'{x:.3f}' for x in a['total_s']),f"{a_total:.3f}"]])}
  {table('Warm and recovery observations (seconds)',
    ['Implementation','Warm observations','Median warm','Recovery rerun'],
    [['Upstream',', '.join(f'{x:.3f}' for x in u['warm_s']),f"{u['warm_median']:.3f}",f"{u['recovery_s']:.3f} s"],
     ['Faithful',', '.join(f'{x:.3f}' for x in f['warm_s']),f"{f['warm_median']:.3f}",f"{f['incremental']['recovery_s']:.3f} s"],
     ['Agent',', '.join(f'{x:.3f}' for x in a['warm_s']),f"{a['warm_median']:.3f}",f"{a['incremental']['recovery_s']:.3f} s"]])}
  <div class="note"><strong>Do not read this as “Nift builds 2–4× faster than upstream.”</strong> Upstream’s <code>build:vinext</code> produces an application build with zero static problem HTML; both Nift totals generate the entire 62,827-route catalogue plus briefs, search data and sitemaps. Nift’s own build phase is {rng(f['build_s'])} s faithful and {rng(a['build_s'])} s agent, while Python preparation dominates faithful’s pipeline. A fair upstream static-export comparison would need a different workload and was not measured.</div>
  <p>Upstream install reference: <code>npm ci</code> took {UP.get('install_reference', {}).get('wall_s', 17.23) if isinstance(UP.get('install_reference'), dict) else '17.23'} s (first install), with 861 MB <code>node_modules</code>. Node 24.22.0, Python 3.12.3 and the Nift v4.20.0 binary were identical across migration runs.</p>
</section>''')

parts.append(f'''<section class="chapter wrap" id="incremental">
  <p class="eyebrow">06 · Incremental work and recovery</p>
  <h2>Small edits stay sub-second</h2>
  <p class="intro">Nift <code>build</code> (without <code>--all</code>) uses tracked state and rebuilt only affected outputs in these scenarios. Values below are one or three observations on the live migration projects; no upstream per-edit comparison was collected.</p>
  {chart('Incremental build wall time', 'Median of repeat observations: no-op (3), single edit (3), ten edits (3), shared template edit (3), missing record (1).', [('Faithful no-op',med(f['incremental']['noop_s']),''),('Agent no-op',med(a['incremental']['noop_s']),'alt'),('Faithful single edit',med(f['incremental']['single_s']),''),('Agent single edit',med(a['incremental']['single_s']),'alt'),('Faithful ten edits',med(f['incremental']['ten_s']),''),('Agent ten edits',med(a['incremental']['ten_s']),'alt'),('Faithful shared template',med(f['incremental']['shared_s']),''),('Agent shared template',med(a['incremental']['shared_s']),'alt')], 12, ' s')}
  {table('Incremental and recovery observations',
    ['Scenario','Faithful','Agent'],
    [['No-op build (3 runs)',f"{rng(f['incremental']['noop_s'],3)} s",f"{rng(a['incremental']['noop_s'],3)} s"],
     ['Single route textual edit (3 runs)',f"{rng(f['incremental']['single_s'],3)} s",f"{rng(a['incremental']['single_s'],3)} s"],
     ['Ten route edits (3 runs)',f"{rng(f['incremental']['ten_s'],3)} s",f"{rng(a['incremental']['ten_s'],3)} s"],
     ['Shared template edit (3 runs)',f"{rng(f['incremental']['shared_s'],3)} s",f"{rng(a['incremental']['shared_s'],3)} s"],
     ['Removed record then build',f"{f['incremental']['missing_s']:.3f} s; output absent: {f['incremental']['missing_output_exists']}",f"{a['incremental']['missing_s']:.3f} s; output absent: {a['incremental']['missing_output_exists']}"],
     ['Interrupted full build → rerun',f"{f['incremental']['recovery_s']:.3f} s; {f['incremental']['problem_pages']:,} pages",f"{a['incremental']['recovery_s']:.3f} s; {a['incremental']['problem_pages']:,} pages"]])}
  <p>Single-page edits complete in roughly a quarter second; ten page edits retain nearly the same wall time because per-file work overlaps with fixed startup/planning. A shared template change correctly fans out to the whole catalogue and costs around 10.5 s, still far below a cold pipeline. Recovery reruns after a killed full build were ~27 s in this cohort, with all 62,827 problem pages restored and checked by the scenario harness. Recovery and shared-template observations are small-sample engineering checks, not distributions.</p>
</section>''')

uc = sv['upstream_problem']; fc = sv['faithful_problem']; ac = sv['agent_problem']; us = sv['upstream_search_api']; fh = sv['faithful_home']; ah = sv['agent_home']
parts.append(f'''<section class="chapter wrap" id="serving">
  <p class="eyebrow">07 · Static serving</p>
  <h2>Static pages turn latency into housekeeping</h2>
  <p class="intro">wrk used 20 persistent connections for 10 seconds, repeated three times per target on the same host. Upstream is a local preview serving a warm Wrangler Worker cache (cache HIT); migrations are nginx serving static files from disk. This is a controlled single-host comparison, not a Cloudflare edge benchmark.</p>
  <div class="grid3">
    <article class="card"><p class="eyebrow">Problem page</p><p class="metric">{uc['median_rps']:,.0f} → {fc['median_rps']:,.0f} rps</p><p>Upstream cache-hit median p50 <strong>{uc['median_p50_ms']:.1f} ms</strong>, p95 {uc['median_p95_ms']:.1f} ms. Faithful nginx p50 <strong>{fc['median_p50_ms']:.2f} ms</strong>, p95 {fc['median_p95_ms']:.2f} ms. Agent steady around {ac['median_rps']:,.0f} rps.</p></article>
    <article class="card"><p class="eyebrow">Search / home</p><p class="metric">{us['median_rps']:,.0f} → 7,390 rps</p><p>Upstream search API median {us['median_rps']:,.0f} rps, p50 {us['median_p50_ms']:.1f} ms. Faithful home {fh['median_rps']:,.0f} rps, agent home {ah['median_rps']:,.0f} rps; p50 ≈2.4 ms.</p></article>
    <article class="card"><p class="eyebrow">Errors in this test</p><p class="metric">0</p><p>No wrk errors and no non-2xx responses were recorded across the measured target samples. This exercises a warm cache/static path, not write operations, cold TLS, global edge distribution or bypass traffic.</p></article>
  </div>
  {table('Serving load — median of three 10-second wrk samples (20 connections)',
    ['Target','Median rps','p50 ms','p95 ms','p99 ms','Sample rps'],
    [['Upstream problem (Worker cache HIT)',f"{uc['median_rps']:,.1f}",f"{uc['median_p50_ms']:.2f}",f"{uc['median_p95_ms']:.2f}",f"{uc['median_p99_ms']:.2f}",', '.join(f'{x:,.0f}' for x in uc['samples_rps'])],
     ['Faithful problem (nginx static)',f"{fc['median_rps']:,.1f}",f"{fc['median_p50_ms']:.2f}",f"{fc['median_p95_ms']:.2f}",f"{fc['median_p99_ms']:.2f}",', '.join(f'{x:,.0f}' for x in fc['samples_rps'])],
     ['Agent problem (nginx static)',f"{ac['median_rps']:,.1f}",f"{ac['median_p50_ms']:.2f}",f"{ac['median_p95_ms']:.2f}",f"{ac['median_p99_ms']:.2f}",', '.join(f'{x:,.0f}' for x in ac['samples_rps'])],
     ['Upstream search API',f"{us['median_rps']:,.1f}",f"{us['median_p50_ms']:.2f}",f"{us['median_p95_ms']:.2f}",f"{us['median_p99_ms']:.2f}",', '.join(f'{x:,.0f}' for x in us['samples_rps'])],
     ['Faithful home (nginx static)',f"{fh['median_rps']:,.1f}",f"{fh['median_p50_ms']:.2f}",f"{fh['median_p95_ms']:.2f}",f"{fh['median_p99_ms']:.2f}",', '.join(f'{x:,.0f}' for x in fh['samples_rps'])],
     ['Agent home (nginx static)',f"{ah['median_rps']:,.1f}",f"{ah['median_p50_ms']:.2f}",f"{ah['median_p95_ms']:.2f}",f"{ah['median_p99_ms']:.2f}",', '.join(f'{x:,.0f}' for x in ah['samples_rps'])]])}
  <div class="note warn"><strong>Upstream baseline is warm local infrastructure.</strong> The preview Worker cache had already been warmed and returned HITs for the measured problem route. A real Cloudflare deployment could be faster or slower at the edge; these numbers establish same-host request handling and the huge cost of avoiding per-request worker/database work, not a global CDN comparison.</div>
</section>''')

fs = se['faithful']; ags = se['agent']; f_idx = fs['resource'] or {}; a_idx = ags['resource'] or {}
parts.append(f'''<section class="chapter wrap" id="search">
  <p class="eyebrow">08 · Browser search</p>
  <h2>A lighter index changes the client budget</h2>
  <p class="intro">Both migrations ship a static search dataset loaded in Chromium. Faithful uses upstream-style MiniSearch; agent uses a compact generated dataset and a custom linear token search. Measurements were taken with Playwright on the same host.</p>
  {chart('Search readiness and heap after load', 'Lower is better. Ready ms / used JS heap MiB. Agent avoids MiniSearch construction and web fonts.', [('Faithful ready time',fs['ready_ms'],''),('Agent ready time',ags['ready_ms'],'alt')], 7000, ' ms', 0)}
  {table('Static search measurements in Chromium',
    ['Dimension','Faithful','Agent'],
    [['Ready time',f"{fs['ready_ms']:,.0f} ms",f"{ags['ready_ms']:,.0f} ms"],
     ['Used JS heap',f"{fs['heap_bytes']/1048576:,.1f} MB",f"{ags['heap_bytes']/1048576:,.1f} MB"],
     ['Search dataset raw',f"{f_idx.get('decodedBodySize',0)/1048576:,.2f} MB",f"{a_idx.get('decodedBodySize',0)/1048576:,.2f} MB"],
     ['Search dataset gzip',f"{f_idx.get('transferSize',0)/1048576:,.2f} MB",f"{a_idx.get('transferSize',0)/1048576:,.2f} MB"],
     ['Resource load duration',f"{f_idx.get('duration',0):,.0f} ms",f"{a_idx.get('duration',0):,.0f} ms"],
     ['Query round-trip in browser harness',f"{rng(fs['timings_ms'],0)} ms",f"{rng(ags['timings_ms'],0)} ms"],
     ['Filter / sort checks','source, kind and sort passed','source, kind and sort passed']])}
  <div class="two">
    <article class="card"><h3>What the agent saves</h3><p>Search readiness improves by about <strong>5.2 s</strong>, used JS heap falls by about <strong>167 MB</strong>, and the raw index shrinks by roughly <strong>4.3 MB</strong>. For a catalogue where search is a convenience over static pages, that is a substantial client-weight improvement.</p></article>
    <article class="card"><h3>What differs</h3><p>Result counts are not identical: “twin primes” returns <strong>183</strong> faithful, <strong>171</strong> agent and <strong>209</strong> from upstream’s API; “graph” returns <strong>1,487</strong> versus <strong>2,216</strong>. Query round-trip figures include Playwright/DOM overhead and are not pure JS algorithm timings. Text matching semantics differ across all three implementations.</p></article>
  </div>
</section>''')

parts.append(f'''<section class="chapter wrap" id="memory">
  <p class="eyebrow">09 · Memory and deployment footprint</p>
  <h2>Dependencies, output size and what has to run</h2>
  <p class="intro">The campaign tracked both individual build-process memory and cgroup v2 peak memory for representative warm full builds. cgroup peaks include charged file cache and therefore are not equivalent to process RSS.</p>
  <div class="two">
    <article class="card"><h3>Build memory</h3><p>cgroup v2 <code>memory.peak</code> for warm full builds: upstream <strong>2.17 GB</strong>, faithful <strong>1.89 GB</strong>, agent <strong>1.85 GB</strong>. Individual migration build processes peaked at roughly <strong>0.44–0.47 GB RSS</strong>; parallel agent preparation peaked around 626 MB. Upstream’s fresh build process peaked around 1.62 GB RSS in the baseline capture.</p></article>
    <article class="card"><h3>What serving needs</h3><p>Both migrations are static trees: no Node server, no Worker, no D1/KV and no Supabase at request time. Upstream’s complete app depends on Cloudflare Worker/D1/KV plus Supabase for dynamic surfaces; its working checkout also contains ~5 GB proofs and ~792 MB reductions. Those data are not needed to serve the static catalogue.</p></article>
  </div>
  {chart('Warm full-build cgroup peak memory', 'Includes charged cache; lower is better.', [('Upstream',d['cgroup']['upstream_bytes']/1e9,'up'),('Faithful',d['cgroup']['faithful_bytes']/1e9,''),('Agent',d['cgroup']['agent_bytes']/1e9,'alt')], 2.4, ' GB', 2)}
  {table('Repository and published-output footprint',
    ['Dimension','Upstream app (pinned)','Faithful migration','Agent migration'],
    [['Tracked files','177,862 (incl. proofs/data)',f"{d['footprint']['faithful']['tracked_files']}",f"{d['footprint']['agent']['tracked_files']}"],
     ['Tracked bytes (exported)','~8.7 GB checkout; 861 MB node_modules',f"{d['footprint']['faithful']['tracked_bytes']:,} B",f"{d['footprint']['agent']['tracked_bytes']:,} B"],
     ['Authored source lines','41,857',f"{d['footprint']['faithful']['source_lines']:,}",f"{d['footprint']['agent']['source_lines']:,}"],
     ['Static output size','app dist 3 files / 0 HTML',f"{d['footprint']['faithful']['public_bytes']:,} B",f"{d['footprint']['agent']['public_bytes']:,} B"],
     ['Static output files','dist 3 files',f"{d['footprint']['faithful']['public_files']:,}",f"{d['footprint']['agent']['public_files']:,}"],
     ['npm runtime dependencies','8 runtime + 11 dev','0 (vendored KaTeX/MiniSearch/fonts)','0 (vendored KaTeX only)'],
     ['Generated content bytes','data/gen 171 MB',f"{d['footprint']['faithful']['content_bytes']:,} B",f"{d['footprint']['agent']['content_bytes']:,} B"],
     ['Search raw / gzip','n/a; dynamic API',f"{d['footprint']['faithful']['search_raw_bytes']:,} / {d['footprint']['faithful']['search_gzip_bytes']:,} B",f"{d['footprint']['agent']['search_raw_bytes']:,} / {d['footprint']['agent']['search_gzip_bytes']:,} B"]])}
  <p>Both migrations depend on the Nift v4.20.0 binary (11.3 MB) and Python 3.12 standard library for preparation; neither installs npm packages. Assets include KaTeX; faithful additionally carries upstream fonts and MiniSearch. Output and content trees are regenerated and gitignored, so a checkout is small while deployment output is hundreds of MB.</p>
</section>''')

parts.append(f'''<section class="chapter wrap" id="verification">
  <p class="eyebrow">10 · Functional verification</p>
  <h2>Routes and samples checked; limits made explicit</h2>
  <div class="proof-grid">
    <div><strong>0</strong><span>bad routes after checking 62,827 pages + briefs + 33 programmes</span></div>
    <div><strong>9/9</strong><span>sample statements equal upstream after normalized wrapper comparison</span></div>
    <div><strong>0</strong><span>broken links among 80 internal links checked</span></div>
    <div><strong>0</strong><span>axe-core violations in both migrations</span></div>
  </div>
  <div class="columns">
    <article class="card"><h3>Route and content audit</h3><p>Verified exact page, brief and programme path sets against the pinned catalogue; canonical, description, JSON-LD and Lean presence checked. Zero missing, zero extra, <code>bad_checked: 0</code> after normalizing line endings. Sample statement text matched upstream after accounting for the added <code>div.statement</code> wrapper.</p><p>Playwright checked home, problem, programme and brief pages at 390 px and 1280 px widths: no horizontal overflow and no console errors. KaTeX rendered on sample problems; JSON-LD parsed correctly.</p></article>
    <article class="card"><h3>Accessibility and interaction</h3><p>axe-core WCAG A/AA checks found zero violations in both migration surfaces. Upstream’s problem page had one serious <code>scrollable-region-focusable</code> finding. Search, source/kind filters and sort order were exercised. These are representative samples, not an exhaustive pixel or assistive-technology audit of every route.</p><p>Known divergences: dynamic upstream sections and services are omitted, and search result counts differ. Neither is hidden behind a “100% parity” claim.</p></article>
  </div>
</section>''')

parts.append(f'''<section class="chapter wrap" id="recommendation">
  <p class="eyebrow">11 · Judgment and recommendation</p>
  <h2>Migrate the catalogue. Keep the platform honest.</h2>
  <p class="intro">The static catalogue is a strong Nift fit: fixed mathematical content, thousands of similar routes, high read traffic and a strict need for correct rendering. The dynamic community platform is a different product and was not replaced.</p>
  <div class="recommend">
    <article class="preferred"><p class="eyebrow">Our preference for catalogue-only maintenance</p><h3>Agent migration</h3><p>Choose <strong>lefttosolve-agent</strong> when the goal is a maintained static catalogue with low client cost: 4-worker preparation (~42 s vs ~83–96 s serial), 711 MB output vs 753 MB, search ready in 1.08 s with 79 MB heap, and sub-second incremental edits. Accept custom styling and different search ranking/counts; preserve upstream for community workflows.</p></article>
    <article><p class="eyebrow">When fidelity wins</p><h3>Faithful migration</h3><p>Choose <strong>lefttosolve</strong> when visual continuity, upstream fonts, MiniSearch behavior and statement presentation matter most. It preserves the look and interactions more closely and still serves fast static pages with no npm runtime dependencies. Its serial Python preparation is the main pipeline cost.</p></article>
  </div>
  <div class="upstream-box"><p><strong>Do not replace upstream wholesale with either migration.</strong> Accounts, desk reservations, proof verdicts, credits/reviews, proposals, submission APIs and data-driven status pages remain upstream responsibilities. A production recommendation is a split or phased one: static catalogue on Nift, dynamic platform retained (or separately re-platformed later), with a shared link and content-update process.</p></div>
  <p>This campaign does not argue that Nift is universally faster at building this upstream app: its full static pipeline is slower than the app-only upstream build once Python preparation is included, and the workloads differ. The case for Nift here rests on exact static route generation, tiny runtime dependency surface, very fast request serving, and cheap incremental catalogue publishing.</p>
</section>''')

parts.append(f'''<section class="chapter wrap" id="limits">
  <p class="eyebrow">12 · Limitations and what is not claimed</p>
  <h2>Read these before quoting a result</h2>
  <dl class="method">
    <dt>Static scope only</dt><dd>The excluded upstream dynamic features are substantial. This is not a full application migration, account workflow test or submission-system assessment. It also does not cover Cloudflare Worker/D1/KV/Supabase production operations.</dd>
    <dt>Unequal build work</dt><dd>Upstream <code>build:vinext</code> builds the app with zero prerendered problem HTML. Nift observations build 62,827 pages plus briefs/search/sitemaps from prepared content; Python prep is part of the migration total and is the dominant affordable improvement target for faithful.</dd>
    <dt>Single-host timing</dt><dd>Three repeats for build, serving and incremental edit scenarios improve confidence but do not establish distributions across hosts. The first fresh build is often slower (upstream 34.50 s; faithful 111.99 s; agent 60.89 s). Recovery and missing-record checks are single observations.</dd>
    <dt>Serving baseline</dt><dd>Upstream was a local Vite/Wrangler preview with a warm Worker cache returning HITs, not an edge PoP. nginx static is same-host and cache-warm. Both used 20 keep-alive connections for 10 s; results are not global latency claims.</dd>
    <dt>Search differences</dt><dd>Faithful MiniSearch, agent linear token search and upstream FTS produce different counts and ordering. Browser query timings include Playwright/DOM overhead. Search parity is functional (filters, sorts, result UI), not relevance-identical.</dd>
    <dt>Sample verification</dt><dd>All 62,827 route paths and brief paths were checked, but browser rendering, axe checks, statement parity and link checks used representative samples (9 statements, 80 links, selected pages/widths). No exhaustive pixel diff or assistive-technology audit of every page was performed.</dd>
    <dt>Memory scope</dt><dd>cgroup peaks include charged file cache and are not process RSS; individual RSS is reported separately. Heap numbers are Chromium used JS heap, not total browser process memory.</dd>
    <dt>No core changes</dt><dd>Nift v4.20.0 was used unmodified. This campaign generated no v4.21 candidate and makes no new core-engine performance claim.</dd>
  </dl>
</section>''')

parts.append(f'''<section class="chapter wrap" id="evidence">
  <p class="eyebrow">13 · Evidence and reproduction</p>
  <h2>Pinned revisions and raw observations</h2>
  <p class="intro">Raw JSON, logs, SHA-256 manifest, source/toolchain manifest and the derived campaign summary are published in lab-evidence at commit <code>{esc(E['commit'][:12])}</code>. The website keeps only this compact summary.</p>
  <p class="actions"><a class="button" href="{EV_URL}">Canonical evidence ↗</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve/tree/{M['faithful']}">Faithful at {M['faithful'][:7]} ↗</a><a class="button alt" href="https://github.com/nift-experiments/lefttosolve-agent/tree/{M['agent']}">Agent at {M['agent'][:7]} ↗</a><a class="button alt" href="https://github.com/lefttosolve2/open-math-agents/tree/{M['upstream']}">Upstream at {M['upstream'][:7]} ↗</a></p>
  {table('Pinned revisions and host',
    ['Item','Value'],
    [['Upstream','<code>lefttosolve2/open-math-agents</code> @ <code>'+esc(M['upstream'])+'</code>'],
     ['Faithful migration','<code>nift-experiments/lefttosolve</code> @ <code>'+esc(M['faithful'])+'</code>'],
     ['Agent migration','<code>nift-experiments/lefttosolve-agent</code> @ <code>'+esc(M['agent'])+'</code>'],
     ['Nift','v4.20.0 Linux binary SHA-256 <code>'+esc(UP['nift_binary']['sha256'])+'</code>'],
     ['Host','Linode <code>'+str(d['linode']['id'])+'</code>, g6-dedicated-4, ap-southeast (Sydney), 4 vCPU / 8 GiB / 160 GB; Node v24.22.0, Python 3.12.3, nginx 1.24'],
     ['Cost','List price US$0.108/hour; approximately US$0.36 for this campaign (hourly billing). Host deleted after publication; teardown receipt recorded in evidence main branch after deletion.']])}
  <pre><code># read-only upstream checkout at the pinned commit, with data/gen built
git clone https://github.com/nift-experiments/lefttosolve.git
git clone https://github.com/nift-experiments/lefttosolve-agent.git
export UPSTREAM_DIR=/path/to/open-math-agents
cd lefttosolve    # or lefttosolve-agent
python3 tools/prepare.py
nift build --all # full static catalogue
nift build       # incremental: no-op / edited pages
# serve public/ with nginx; map /p/&lt;id&gt; to /p/&lt;id&gt;.html</code></pre>
  <p>Generated corpus, content and public outputs are intentionally gitignored; the upstream corpus is read-only and not redistributed in the migration repositories. See each repository’s <code>UPSTREAM.md</code>, <code>THIRD_PARTY_NOTICES.md</code>, <code>investigation/KNOWN-DIVERGENCES.md</code> and <code>investigation/STATUS.md</code> for provenance, licences and known gaps. Historical v1 archive: <a href="https://github.com/nift-experiments/lab-evidence/tree/bb8026d5/sites/lefttosolve/historical-v1">lab-evidence historical-v1</a>.</p>
</section>
<footer class="wrap"><span>LeftToSolve / Nift v4.20.0 · 23 December 2026</span><a href="@path('sites/')">Explore the migration series →</a><span>Independent experiment · not affiliated with LeftToSolve</span></footer>
</main>''')

(D / 'index.html').write_text('\n'.join(parts) + '\n')
print('rendered', D / 'index.html')
