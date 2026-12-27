#!/usr/bin/env python3
"""Render v4.23-specific sections from compact campaign datasets into existing Lab pages."""
from pathlib import Path
import json, html, math, statistics, hashlib
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'content/benchmarks/data'
PALETTE=['#a3fb68','#eabb63','#e69586','#c9e58f','#dba5ca','#f0d58a']
INK='#e9eddf'; MUTED='#a5afa1'; BG='#181c18'; GRID='#343d32'; LINE='#65735c'
esc=lambda x:html.escape(str(x))
def fmt(x,nd=1):
    if x is None: return '—'
    if isinstance(x,str): return x
    return f'{x:,.{nd}f}'
def secs(ms):
    if ms is None: return '—'
    return f'{ms/1000:,.3f}'
def pct(x):
    return '—' if x is None else f'{x:+.1f}%'

def table(caption,headers,rows,first_header=True):
    th=''.join(('<th scope="col">' if i==0 else '<th scope="col">')+esc(h)+'</th>' for i,h in enumerate(headers))
    body=''.join('<tr>'+''.join(('<th scope="row">' if i==0 else '<td>')+str(c)+('</th>' if i==0 else '</td>') for i,c in enumerate(r))+'</tr>' for r in rows)
    return f'<div class="table-scroll" tabindex="0" role="region" aria-label="{esc(caption)}"><table><caption>{esc(caption)}</caption><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'

def section(id,kicker,title,body):
    return f'<section class="report" id="{id}"><p class="eyebrow">{kicker}</p><h2>{title}</h2>{body}</section>'

def inject(slug,html_text):
    p=ROOT/f'content/benchmarks/{slug}/index.html'; s=p.read_text()
    a=s.find('<!-- v423-special-start -->'); b=s.find('<!-- v423-special-end -->')
    if a!=-1 and b!=-1: s=s[:a]+s[b+len('<!-- v423-special-end -->'):]
    wrapped=f'<!-- v423-special-start -->{html_text}<!-- v423-special-end -->'
    if '<!-- v422-special-start -->' in s: s=s.replace('<!-- v422-special-start -->',wrapped+'<!-- v422-special-start -->',1)
    elif '</main>' in s: s=s.replace('</main>',wrapped+'</main>',1)
    else: s+=wrapped
    p.write_text(s)

def save_chart(slug,name,draw,width=10.5,height=4.6):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'figure.facecolor':BG,'axes.facecolor':BG,'axes.edgecolor':LINE,'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':MUTED,'text.color':INK,'grid.color':GRID,'font.family':'DejaVu Sans','font.size':11,'svg.fonttype':'none'})
    fig,ax=plt.subplots(figsize=(width,height))
    fig.subplots_adjust(left=.14,right=.97,top=.80,bottom=.22)
    draw(fig,ax)
    ax.spines[['top','right']].set_visible(False)
    fig.canvas.draw()
    r=fig.canvas.get_renderer(); fw,fh=fig.canvas.get_width_height()
    leg=ax.get_legend()
    if leg is not None:
        lb=leg.get_window_extent(r); ab=ax.get_window_extent(r)
        if lb.overlaps(ab): raise RuntimeError(f'legend overlaps plot axes in {slug}/{name}: {lb} vs {ab}')
        if lb.x0 < -1 or lb.x1 > fw+1 or lb.y1 > fh+1 or lb.y0 < -1:
            raise RuntimeError(f'legend outside figure in {slug}/{name}: {lb} figure {fw}x{fh}')
    for item in list(ax.texts)+list(ax.get_xticklabels())+list(ax.get_yticklabels())+[ax.xaxis.label,ax.yaxis.label]+(list(leg.get_texts()) if leg is not None else []):
        if not item.get_visible() or not item.get_text(): continue
        bb=item.get_window_extent(r)
        if bb.x1 < 0 or bb.x0 > fw or bb.y1 < 0 or bb.y0 > fh: continue
        if bb.x0 < -2 or bb.x1 > fw+2 or bb.y0 < -2 or bb.y1 > fh+2:
            raise RuntimeError(f'text clipped outside figure in {slug}/{name}: {item.get_text()!r} {bb} figure {fw}x{fh}')
        if leg is not None and item not in leg.get_texts() and bb.overlaps(leg.get_window_extent(r)):
            raise RuntimeError(f'text overlaps legend in {slug}/{name}: {item.get_text()!r}')
    assets=ROOT/f'public/benchmarks/{slug}/assets'; assets.mkdir(parents=True,exist_ok=True)
    for ext in ('svg','png'): fig.savefig(assets/f'{name}.{ext}',dpi=170)
    plt.close(fig)
    return f'public/benchmarks/{slug}/assets/{name}.svg'

def figure(slug,name,title,caption,alt):
    return f'<figure tabindex="0" role="region" aria-label="{esc(title)} chart"><div class="plot-scroll chart-scroll" role="region" tabindex="0" aria-label="{esc(title)} chart scroll"><img src="@path(\'public/benchmarks/{slug}/assets/{name}.svg\')" alt="{esc(alt)}"></div><figcaption>{esc(caption)} <a href="@path(\'public/benchmarks/{slug}/assets/{name}.svg\')">SVG</a> / <a href="@path(\'public/benchmarks/{slug}/assets/{name}.png\')">PNG</a></figcaption></figure>'

# ---------------- template VM / template-engine ----------------
def render_template_vm():
    f=DATA/'v423-template-vm.json'
    if not f.exists(): print('missing',f); return
    d=json.loads(f.read_text()); meta=d['meta']
    museum=d.get('museum',{}); workloads=d.get('workloads',{}); inc=d.get('museum_incremental',{}); cross=d.get('crossover',[]); sem=d.get('config_semantics',[])
    hist={}
    hf=DATA/'v422-template-vm.json'
    if hf.exists():
        hd=json.loads(hf.read_text()); hist=hd.get('museum',{})
    parts=[]
    names=[]
    for k,v in museum.items():
        l=v['runs'].get('legacy',{}).get('wall_ms',{}).get('median'); vm=v['runs'].get('vm',{}).get('wall_ms',{}).get('median')
        if l and vm: names.append((k.replace('museum_','').replace('_',' '),l/1000,vm/1000))
    if names:
        def draw(fig,ax):
            import numpy as np
            labels=[x[0].replace('museum_','').replace('_',' ') for x in names]; y=np.arange(len(labels)); h=.34
            ax.barh(y-h/2,[x[1] for x in names],height=h,color=PALETTE[1],label='Legacy (config template-engine: legacy)')
            ax.barh(y+h/2,[x[2] for x in names],height=h,color=PALETTE[0],label='VM (config template-engine: vm, pre-execution fallback)')
            for i,x in enumerate(names):
                ax.annotate(f'{x[1]:.2f}s',(x[1],i-h/2),xytext=(4,0),textcoords='offset points',va='center',color=INK,fontsize=8)
                ax.annotate(f'{x[2]:.2f}s',(x[2],i+h/2),xytext=(4,0),textcoords='offset points',va='center',color=INK,fontsize=8)
            xmax=max(max(x[1],x[2]) for x in names)*1.32
            ax.set_yticks(y,labels); ax.invert_yaxis(); ax.set_xlim(left=0,right=xmax)
            ax.set_xticks(np.arange(0,xmax,2))
            ax.set_xlabel('Median full-build time (seconds)'); ax.grid(axis='x',alpha=.25); ax.set_axisbelow(True)
            fig.subplots_adjust(left=.18)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
        save_chart('template-engines','v423-vm-museum',draw)
    body=f'<p>Nift v4.23.0 configures the renderer persistently in <code>.nift/config.json</code> with <code>template-engine</code>: <code>legacy</code> (default), <code>vm</code> (VM with pre-execution fallback for unsupported templates) or <code>vm-strict</code>. The same official Linux binary (<code>{esc(meta["binary_sha256"][:12])}…</code>, source <code>{esc(meta["source_revision"][:12])}…</code>) was measured on one dedicated Sydney g6-standard-6 Linode (6 vCPU / 16 GiB). Each run explicitly recorded the project configuration used; no cell silently selects a different engine. Legacy and VM outputs were compared byte-for-byte.</p>'
    rows=[]
    for k,v in museum.items():
        l=v['runs'].get('legacy',{}); vm=v['runs'].get('vm',{}); adm=vm.get('admission') or {}
        h=hist.get(k,{}).get('runs',{})
        hl=(h.get('legacy',{}).get('wall_ms') or {}).get('median'); hv=(h.get('vm',{}).get('wall_ms') or {}).get('median')
        rows.append([k.replace('museum_','').replace('_',' '),f'{v["pages"]:,}',fmt(hl),fmt(hv),
                     fmt((l.get('wall_ms') or {}).get('median')),fmt((vm.get('wall_ms') or {}).get('median')),
                     pct(v.get('change_pct')),f'{adm.get("vm_pages",0):,}/{adm.get("records",0):,}',f'{adm.get("fallback_pages",0):,}',str(v.get('output_equal_legacy_vm'))])
    if rows:
        body+=figure('template-engines','v423-vm-museum','Museum templates at 50,000 pages','v4.23 legacy vs VM full builds from project-level template-engine config; lower is better. v4.22 historical values in the table are from the previous campaign on a separate node and are not a controlled cross-version comparison.','Grouped horizontal bars comparing v4.23 legacy and VM full-build seconds for six museum templates')
        body+=table('Representative museum templates, 50,000 pages; median full-build ms; v4.22 historical values from the previous campaign are shown separately on a different node; v4.23 admission from NIFT_TEMPLATE_STATS',['Template','Pages','v4.22 legacy ms (historical)','v4.22 VM ms (historical)','v4.23 legacy ms','v4.23 VM ms','v4.23 change','v4.23 VM admitted pages','Fallback pages','Output equal'],rows)
    wl=[]
    for k,v in workloads.items():
        l=v['runs'].get('legacy',{}); vm=v['runs'].get('vm',{}); adm=vm.get('admission') or {}
        lw=(l.get('wall_ms') or {}).get('median'); vw=(vm.get('wall_ms') or {}).get('median')
        if vw is None:
            wl.append([k.replace('_',' '),f'{v["pages"]:,}',fmt(lw),'refused/error','—','—','—','—'])
        else:
            wl.append([k.replace('_',' '),f'{v["pages"]:,}',fmt(lw),fmt(vw),pct(v.get('change_pct')),f'{adm.get("vm_pages",0):,}/{adm.get("records",0):,}',f'{adm.get("fallback_pages",0):,}',str(v.get('output_equal_legacy_vm'))])
    if wl:
        body+='<h3>Controlled template workloads</h3>'+table('Small, synthetic and content-shape workloads; median wall ms; v4.23 config template-engine legacy vs vm; admitted/rendered and fallback counts from NIFT_TEMPLATE_STATS',['Workload','Pages','Legacy ms','VM ms','Change','VM admitted pages','Fallback pages','Output equal'],wl)
        reasons={}
        for src in list(workloads.values())+list(museum.values()):
            adm=src['runs'].get('vm',{}).get('admission') or {}
            for r,c in (adm.get('reasons') or {}).items(): reasons[r]=reasons.get(r,0)+c
        if reasons:
            body+='<p>Observed refusal/fallback reasons across the measured workloads: '+esc('; '.join(f'{k}: {v}' for k,v in sorted(reasons.items(),key=lambda x:-x[1])[:8]))+'. Unsupported templates under config <code>vm</code> fall back before VM execution; content-heavy pages are compiled per page and remain much slower under the VM, so legacy stays the default.</p>'
    if inc:
        irows=[]
        for k,v in inc.items():
            lm=v['modes']['legacy']; vm=v['modes']['vm']
            irows.append([k.replace('museum_','').replace('_incremental','').replace('_',' '),f'{v["pages"]:,}',
                fmt(lm.get('full_ms')),fmt(lm.get('incremental_ms')),fmt(lm.get('targeted_ms')),fmt(lm.get('shared_template_ms')),
                fmt(vm.get('full_ms')),fmt(vm.get('incremental_ms')),fmt(vm.get('targeted_ms')),fmt(vm.get('shared_template_ms')),
                str(v.get('output_equal') and v.get('shared_template_output_equal'))])
        body+='<h3>Incremental, targeted and shared-template behaviour</h3>'+table('Museum templates: median full, one-page incremental, targeted and shared-template change builds (ms) under project-level template-engine legacy vs vm',['Template','Pages','Legacy full','Legacy inc.','Legacy target','Legacy shared','VM full','VM inc.','VM target','VM shared','Output equal'],irows)
    if cross:
        valid=[r for r in cross if r.get('legacy_ms') and r.get('vm_ms')]
        def draw(fig,ax):
            xs=[r['pages'] for r in valid]; ax.plot(xs,[r['legacy_ms'] for r in valid],marker='s',color=PALETTE[1],label='Legacy (config)',lw=2)
            ax.plot(xs,[r['vm_ms'] for r in valid],marker='o',color=PALETTE[0],label='VM (config)',lw=2)
            ax.set_xscale('log'); ax.set_xticks(xs,[f'{x:,}' for x in xs]); ax.set_xlabel('Corpus pages (log scale)'); ax.set_ylabel('Median full-build time (ms)')
            ax.grid(alpha=.25); ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False)
        save_chart('template-engines','v423-vm-crossover',draw,height=4.2)
        body+='<h3>Where does the VM start to pay off?</h3><p>The crossover is workload-dependent rather than a fixed page count: content-heavy pages compile large page bodies and can be much slower, while admitted template/dependency work can benefit substantially. These results compare explicit config values on one official v4.23.0 host.</p>'
        body+=figure('template-engines','v423-vm-crossover','Repeated-template corpus scaling','Admitted template family with injected context, conditionals and loops. Logarithmic corpus axis, linear millisecond axis; 2–3 samples per point.','Line chart of legacy and VM build time across corpus sizes')
        body+=table('Crossover observations (median ms; 3 samples up to 1,000 pages, 2 samples above)',['Pages','Legacy ms','VM ms','Change','Output equal'],[[f'{r["pages"]:,}',fmt(r['legacy_ms']),fmt(r['vm_ms']),pct(r.get('change_pct')),str(r.get('output_equal'))] for r in cross])
    if sem:
        body+='<h3>Verified project-level <code>template-engine</code> and environment precedence</h3>'+table('Behaviour verified against the official v4.23.0 binary; environment NIFT_VM_TEMPLATES overrides the project config. Unknown configuration values produce diagnostics.',['Case','Config template-engine','Environment','Unadmitted template','Exit code','VM pages','Fallback pages','Output exists/marker','Observed'],[[esc(x.get('name')),esc(x.get('config_template_engine') or '(unset)'),esc(x.get('env_NIFT_VM_TEMPLATES') or '(unset)'),str(x.get('unadmitted_template')),esc(x.get('exit_code')),esc(x.get('vm_pages')),esc(x.get('fallback_pages')),f"{x.get('output_exists')}/{x.get('has_marker')}",esc(x.get('expectation'))] for x in sem])
    body+='<p class="note">Measurement boundary: full builds clear generated output and derived metadata before each timed run; OS caches remain warm, so this is not a machine-cold claim. VM compile/execute counters come from <code>NIFT_TEMPLATE_STATS</code>. Raw per-run samples, admission records and output digests are retained in lab-evidence. Legacy remains the default and the VM remains opt-in.</p>'
    inject('template-engines',section('template-vm-v423','v4.23 / project template-engine and VM','Legacy and VM configured in the project.',''.join(parts)+body))

# ---------------- incremental modes / cross-machine ----------------
def render_incremental():
    f=DATA/'v423-incremental.json'
    if not f.exists(): print('missing',f); return
    d=json.loads(f.read_text()); local=d.get('local',{}); local422=d.get('local_v422',{}); alias=d.get('hybrid_exp_alias',{}); cross=d.get('cross_machine',{}); combined=d.get('combined',[]); inter=d.get('interrupted',{})
    scenarios=['no_changes','one_page_changed','ten_pages_changed','shared_template_changed','shared_data_changed','mtime_changed_same_content','content_changed_same_mtime','same_tick_edit','new_page_added','page_removed','page_renamed','dependency_added','dependency_removed','project_copied_directory','missing_metadata_recovery','corrupt_metadata_recovery','git_checkout_no_cache','git_checkout_with_cache']
    modes=['modified','hash','hybrid']
    body='<p>All three supported v4.23 incremental modes were measured against the official v4.23.0 binary on a dedicated Sydney g6-standard-6 Linode with 10,000-page projects. <code>hybrid-exp</code> is a compatibility alias for the same standard hybrid implementation, not a fourth algorithm; v4.22 original hybrid and experimental hybrid-exp are measured separately as historical baselines on the same fixture and host. Each scenario starts from a full build of the same fixture; correctness compares the resulting output tree against an independent clean build.</p>'
    rows=[]
    for sc in scenarios:
        row=[sc.replace('_',' ')]
        for mode in modes:
            e=local.get(mode,{}).get(sc)
            if not e: row.append('—'); continue
            built=','.join(str(x) for x in (e.get('built_counts') or []))
            ok='ok' if e.get('output_equal_reference') else 'STALE'
            cell=f'{fmt(e.get("median_ms"))} ms<br><small>{built} rebuilt · {ok}</small>'
            if sc in ('content_changed_same_mtime','same_tick_edit') and mode=='modified' and not e.get('output_equal_reference'):
                cell=f'{fmt(e.get("median_ms"))} ms<br><strong>stale output</strong> (outside mtime contract)'
            row.append(cell)
        rows.append(row)
    body+='<h3>Local scenarios (10,000 pages)</h3>'+table('Median incremental build time and rebuilt-page count for v4.23 supported modes; stale warning marks the documented modified-mode mtime contract boundary, not an accepted passing gate. Repeated scenarios use three samples; structural/recovery/git scenarios use one or two samples as recorded in raw evidence.',['Scenario','modified','hash','hybrid'],rows)
    # historical same-host baseline comparison
    hrows=[]
    for sc in ['no_changes','one_page_changed','mtime_changed_same_content','content_changed_same_mtime','shared_template_changed','shared_data_changed','new_page_added','page_removed']:
        r=[sc.replace('_',' ')]
        for mode,ver in [('modified','v422'),('hash','v422'),('hybrid','v422'),('hybrid-exp','v422'),('modified','v423'),('hash','v423'),('hybrid','v423')]:
            src=local422 if ver=='v422' else local
            e=src.get(mode,{}).get(sc)
            r.append('—' if not e else f'{fmt(e.get("median_ms"))} ms / {",".join(str(x) for x in (e.get("built_counts") or []))}')
        hrows.append(r)
    body+='<h3>v4.22 same-host baseline versus v4.23</h3><p>v4.22 original <code>hybrid</code> and experimental <code>hybrid-exp</code> are labelled historically; v4.23 <code>hybrid</code> is the promoted metadata-filtered implementation. The v4.22 hybrid-exp column is not a v4.23 algorithm.</p>'+table('Same-host, same-fixture comparison (10,000 pages); cell = median ms / rebuilt pages. v4.22 original hybrid rebuilt timestamp-only changes and searched metadata differently; v4.23 hybrid avoids output rebuilds on metadata-only changes.',['Scenario','v4.22 modified','v4.22 hash','v4.22 hybrid','v4.22 hybrid-exp (experimental)','v4.23 modified','v4.23 hash','v4.23 hybrid'],hrows)
    # alias
    if alias:
        arows=[]
        for sc,e in alias.items():
            hy=local.get('hybrid',{}).get(sc,{})
            arows.append([sc.replace('_',' '),fmt(hy.get('median_ms')),','.join(str(x) for x in (hy.get('built_counts') or [])),str(hy.get('output_equal_reference')),
                          fmt(e.get('median_ms')),','.join(str(x) for x in (e.get('built_counts') or [])),str(e.get('output_equal_reference'))])
        body+='<h3><code>hybrid-exp</code> compatibility alias</h3>'+table('v4.23 hybrid-exp uses the same metadata-filtered implementation as hybrid; built counts and output equality match. Timing differences are single-sample noise. Do not treat as a competing algorithm.',['Scenario','hybrid ms','hybrid rebuilt','hybrid output equal','hybrid-exp alias ms','alias rebuilt','alias output equal'],arows)
    # hybrid counters
    srows=[]
    for sc in ['mtime_changed_same_content','content_changed_same_mtime','same_tick_edit','shared_template_changed','shared_data_changed','project_copied_directory','git_checkout_with_cache']:
        for mode in ('hash','hybrid'):
            e=local.get(mode,{}).get(sc); hs=(e or {}).get('hybrid_stats')
            if hs: srows.append([sc.replace('_',' '),mode,f'{hs["hashes"]:,}',f'{hs["metadata_refreshes"]:,}',f'{hs["metadata_bytes"]:,}'])
    if srows:
        body+=table('Hash and metadata-refresh counters for selected v4.23 scenarios (first sample; raw per-sample counters retained). Metadata-filtered hybrid falls back to content hashing when metadata mismatches, timestamps differ, metadata is absent or invalid, and for directory dependencies; a verified hash lets it refresh metadata without rewriting unchanged output.',['Scenario','Mode','Hashes','Metadata refreshes','Metadata bytes'],srows)
    if inter:
        body+='<h3>Interrupted build recovery</h3>'+table('Shared-template rebuild interrupted with SIGKILL, then recovered by a normal nift build without clearing caches; recovered output compared with a clean full build',['Mode','Killed mid-build','Recovery median ms','Recovery wait4 RSS KiB','Recovery cgroup peak bytes','Output equal reference'],[[m,str(v.get('killed_mid_build')),fmt(v.get('recovery_wall_ms')),fmt(v.get('recovery_rss_kib'),0),fmt(v.get('recovery_cgroup_exact_peak_bytes'),0),str(v.get('output_equal_reference'))] for m,v in inter.items()])
    if cross and 'modes' in cross:
        body+='<h3>Cross-machine relocation (10,000 pages, two Linodes)</h3><p>A fully built project was archived on one Sydney g6-standard-4 Linode, transferred to a second Linode at a different path, restored, and rebuilt. Transfer and extraction times are separate from Nift build time. Missing metadata means derived <code>.nift/public</code> state was removed while outputs remained; corrupt metadata means derived metadata files were overwritten with invalid bytes. Content-change output sha256 was verified against a local clean reference built from the same transferred archive with the official binary.</p>'
        crows=[]
        for mode,v in cross['modes'].items():
            crows.append([mode,f'{v.get("tar_bytes",0):,}',fmt(v.get('transfer_ms')),fmt(v.get('extract_ms')),
                f'{fmt(v.get("preserved_build_ms"))} / {v.get("preserved_built")}',
                f'{fmt(v.get("new_timestamp_build_ms"))} / {v.get("new_timestamp_built")}',
                f'{fmt(v.get("new_timestamp_hashes"))} / {fmt(v.get("new_timestamp_metadata_refreshes"))}',
                f'{fmt(v.get("missing_metadata_build_ms"))} / {v.get("missing_metadata_built")}',
                f'{fmt(v.get("corrupt_metadata_build_ms"))} / {v.get("corrupt_metadata_built")}',
                f'{fmt(v.get("content_change_build_ms"))} / {v.get("content_change_built")}',
                str(v.get('content_change_matches_reference')),str(not v.get('delete_old_output_stale'))])
        body+=table('Cross-machine transfer, restoration and rebuild behaviour (10,000 pages); preserved timestamps, then identical content with new timestamps, missing metadata, corrupt metadata, one real content edit, deletion',['Mode','Tar bytes','Transfer ms','Extract ms','Preserved ms / rebuilt','New timestamps ms / rebuilt','Hashes / metadata refreshes','Missing metadata ms / rebuilt','Corrupt metadata ms / rebuilt','Content edit ms / rebuilt','Content edit reference equal','Delete leaves no stale output'],crows)
        body+='<p>Preserved-timestamp transfer is a zero-rebuild no-op in every mode. Recreating timestamps rebuilds all 10,000 pages in <code>modified</code> (timestamp contract), while <code>hash</code> and <code>hybrid</code> rebuild 0; hybrid verifies/refreshes stamps through hashes. Missing or corrupt derived metadata safely rebuilds all 10,000 pages with byte-identical output. A real post-transfer edit rebuilds exactly one page and matches a clean reference; deletion leaves no stale output.</p>'
        if cross.get('compat'):
            crows=[]
            for key,c in cross['compat'].items():
                crows.append([key,c.get('source_mode'),c.get('built_by'),f'{c.get("pages"):,}',fmt(c.get('open_build_ms')),c.get('open_built'),fmt(c.get('open_hashes'),0),fmt(c.get('open_metadata_refreshes'),0),str(c.get('output_equal')),fmt(c.get('subsequent_noop_ms')),c.get('subsequent_noop_built')])
            body+='<h4>Older cache compatibility on the second machine</h4>'+table('Projects built by older official binaries, transferred and opened by v4.23.0. v4.22 original hybrid lacks verified fingerprints and rebuilds once; v4.22 hybrid-exp metadata is reverified and refreshed without rebuilding output; v4.21 modified cache rebuilds conservatively once. All outputs equal the original builds.',['Compatibility project','Source mode','Built by','Pages','Open ms','Open built','Hashes','Metadata refreshes','Output equal','Subsequent no-op ms','Subsequent no-op built'],crows)
    if combined:
        body+='<h3>Combined renderer × incremental-mode matrix</h3><p>Each cell is a separate 1,000-page fixture; three measured repeats; project-level <code>template-engine</code> config legacy vs vm and supported v4.23 incremental modes. Output trees were compared across all six combinations.</p>'
        rows=[]
        for r in combined:
            rows.append([r['incremental_mode'],r['renderer'],fmt(r['full_ms']),fmt(r['full_rss_kib'],0),fmt(r['noop_ms']),fmt(r['one_page_ms']),fmt(r['targeted_ms']),fmt(r['shared_template_ms']),','.join(map(str,r.get('shared_template_built',[]))),str(r.get('output_equal'))])
        body+=table('Renderer × incremental-mode matrix, 1,000 pages; medians of three repeats; full RSS is wait4 KiB',['Incremental mode','Template engine','Full ms','Full RSS KiB','No-op ms','One page ms','Targeted ms','Shared template ms','Shared rebuilt','Output equal'],rows)
        def draw(fig,ax):
            valid=[r for r in combined if r['renderer']=='default' or r['renderer']=='vm']
            labels=[f'{r["incremental_mode"]}\n{r["renderer"]}' for r in valid]
            x=range(len(valid)); ax.bar([i-.18 for i in x],[r['full_ms'] for r in valid],width=.36,color=PALETTE[0],label='Full build')
            ax.bar([i+.18 for i in x],[r['shared_template_ms'] for r in valid],width=.36,color=PALETTE[2],label='Shared-template incremental')
            ax.set_xticks(list(x),labels); ax.set_ylabel('Median ms'); ax.grid(axis='y',alpha=.25); ax.set_axisbelow(True)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
        save_chart('website-generator','v423-combined',draw,height=4.2)
        body+=figure('website-generator','v423-combined','Renderer and incremental-mode interaction','Median full and shared-template incremental time; project-level template-engine legacy vs vm; v4.23 modified, hash and hybrid.','Grouped bars for full and shared-template incremental time across renderer and incremental-mode combinations')
    sd=d.get('shared_data_website')
    if sd and sd.get('cases'):
        body+='<h3>Website shared-data change supplement</h3>'
        rows=[]
        for c in sd['cases']:
            rows.append([f'{c["pages"]:,}',fmt(c['wall_ms']['median']),f'{c["wall_ms"]["min"]:,.1f}–{c["wall_ms"]["max"]:,.1f}',fmt((c.get('peak_rss_kib') or {}).get('median'),0),fmt(((c.get('cgroup_exact_peak_bytes') or {}).get('median') or 0)/1048576),str(c.get('full_reference_equal'))])
        body+=table('Nift documentation-fixture shared JSON data change (every page invalidated); profile shared-data tagline changed and rebuilt incrementally, then compared with a full rebuild',['Pages','Median ms','Min–max ms','Wait4 RSS KiB','Cgroup peak MiB','Output equals full rebuild'],rows)
    body+='<p class="note">Single observations are used for some structural/recovery/git cells as shown in raw data; repeated timing cells state their sample count. The <code>modified</code> result for timestamp-preserving content changes is intentionally reported as a stale-output contract boundary. Raw per-sample data, transfer receipts and isolated output hashes are retained in lab-evidence.</p>'
    inject('website-generator',section('incremental-modes-v423','v4.23 / incremental modes & cross-machine','Three supported modes, explicit metadata contracts.',''.join([])+body))

if __name__=='__main__':
    render_template_vm(); render_incremental()
    try:
        import render_v423_large
        render_v423_large.render()
    except ImportError:
        pass
    print('v4.23 special sections rendered')
