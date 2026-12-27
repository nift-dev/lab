#!/usr/bin/env python3
"""Render v4.22-specific sections from compact campaign datasets into existing Lab pages."""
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

def table(caption,headers,rows,first_header=True):
    th=''.join(('<th scope="col">' if i==0 else '<th scope="col">')+esc(h)+'</th>' for i,h in enumerate(headers))
    body=''.join('<tr>'+''.join(('<th scope="row">' if i==0 else '<td>')+str(c)+('</th>' if i==0 else '</td>') for i,c in enumerate(r))+'</tr>' for r in rows)
    return f'<div class="table-scroll" tabindex="0" role="region" aria-label="{esc(caption)}"><table><caption>{esc(caption)}</caption><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'

def section(id,kicker,title,body):
    return f'<section class="report" id="{id}"><p class="eyebrow">{kicker}</p><h2>{title}</h2>{body}</section>'

def inject(slug,html_text):
    p=ROOT/f'content/benchmarks/{slug}/index.html'; s=p.read_text()
    a=s.find('<!-- v422-special-start -->'); b=s.find('<!-- v422-special-end -->')
    if a!=-1 and b!=-1: s=s[:a]+s[b+len('<!-- v422-special-end -->'):]
    wrapped=f'<!-- v422-special-start -->{html_text}<!-- v422-special-end -->'
    if '</main>' in s: s=s.replace('</main>',wrapped+'</main>',1)
    else: s+=wrapped
    p.write_text(s)

def save_chart(slug,name,draw,width=10.5,height=4.4):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'figure.facecolor':BG,'axes.facecolor':BG,'axes.edgecolor':LINE,'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':MUTED,'text.color':INK,'grid.color':GRID,'font.family':'DejaVu Sans','font.size':11,'svg.fonttype':'none'})
    fig,ax=plt.subplots(figsize=(width,height))
    fig.subplots_adjust(left=.13,right=.97,top=.82,bottom=.19)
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
    assets=ROOT/f'public/benchmarks/{slug}/assets'; assets.mkdir(parents=True,exist_ok=True)
    for ext in ('svg','png'): fig.savefig(assets/f'{name}.{ext}',dpi=170)
    plt.close(fig)
    return f'public/benchmarks/{slug}/assets/{name}.svg'

def figure(slug,name,title,caption,alt):
    return f'<figure tabindex="0" role="region" aria-label="{esc(title)} chart"><div class="plot-scroll chart-scroll" role="region" tabindex="0" aria-label="{esc(title)} chart scroll"><img src="@path(\'public/benchmarks/{slug}/assets/{name}.svg\')" alt="{esc(alt)}"></div><figcaption>{esc(caption)} <a href="@path(\'public/benchmarks/{slug}/assets/{name}.svg\')">SVG</a> / <a href="@path(\'public/benchmarks/{slug}/assets/{name}.png\')">PNG</a></figcaption></figure>'

# ---------------- template VM ----------------
def render_template_vm():
    f=DATA/'v422-template-vm.json'
    if not f.exists(): print('missing',f); return
    d=json.loads(f.read_text()); meta=d['meta']
    museum=d.get('museum',{}); workloads=d.get('workloads',{}); inc=d.get('museum_incremental',{}); cross=d.get('crossover',[])
    parts=[]
    # Museum full builds chart + table
    mus_rows=[]; names=[]
    for k,v in museum.items():
        l=v['runs'].get('legacy',{}); vm=v['runs'].get('vm',{}); fb=v['runs'].get('fallback',{})
        lw=l.get('wall_ms',{}).get('median'); vw=vm.get('wall_ms',{}).get('median')
        adm=vm.get('admission') or {}
        mus_rows.append([k.replace('museum_','').replace('_',' '),f'{v["pages"]:,}',fmt(lw),fmt(vw),f'{v.get("change_pct",0):+.1f}%' if v.get('change_pct') is not None else '—',
                         fmt((l.get('rss_kib') or {}).get('median'),0),fmt((vm.get('rss_kib') or {}).get('median'),0),
                         f'{adm.get("vm_pages",0):,}/{adm.get("records",0):,}',f'{adm.get("fallback_pages",0):,}',str(v.get('output_equal_legacy_vm'))])
        if lw and vw: names.append((k.replace('museum_',''),lw/1000,vw/1000))
    if names:
        def draw(fig,ax):
            import numpy as np
            labels=[x[0] for x in names]; y=np.arange(len(labels)); h=.34
            ax.barh(y-h/2,[x[1] for x in names],height=h,color=PALETTE[1],label='Legacy default')
            ax.barh(y+h/2,[x[2] for x in names],height=h,color=PALETTE[0],label='Opt-in VM (NIFT_VM_TEMPLATES=1)')
            for i,x in enumerate(names):
                ax.annotate(f'{x[1]:.2f}s',(x[1],i-h/2),xytext=(4,0),textcoords='offset points',va='center',color=INK,fontsize=8)
                ax.annotate(f'{x[2]:.2f}s',(x[2],i+h/2),xytext=(4,0),textcoords='offset points',va='center',color=INK,fontsize=8)
            ax.set_yticks(y,labels); ax.invert_yaxis(); ax.set_xlim(right=max(x[1] for x in names)*1.16)
            ax.set_xlabel('Median full-build time (seconds)'); ax.grid(axis='x',alpha=.25); ax.set_axisbelow(True)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncols=3,frameon=False,fontsize=8)
        save_chart('template-engines','v422-vm-museum',draw)
    body='<p>Nift v4.22.0 adds an opt-in Runtime 2.0 bytecode template VM (<code>NIFT_VM_TEMPLATES=1|require|fallback</code>); the legacy renderer remains the default. The same official Linux binary (<code>'+esc(meta['binary_sha256'][:12])+'…</code>, source <code>'+esc(meta['source_revision'][:12])+'…</code>) was measured on one dedicated Sydney g6-standard-6 Linode (6 vCPU/16 GiB), with warm OS caches and 2 measured full builds per museum cell at 50,000 pages.</p>'
    if mus_rows:
        body+=figure('template-engines','v422-vm-museum','Museum migration templates at 50,000 pages','Every one of the 300,000 resident pages was VM-admitted with zero fallback and byte-identical output. Lower values are better.','Grouped horizontal bars comparing legacy and VM full-build seconds for six museum templates')
        body+=table('Representative museum templates, 50,000 pages each; median of two builds; wait4 peak RSS; cgroup exact peak is retained in raw evidence',['Template','Pages','Legacy ms','VM ms','Change','Legacy RSS KiB','VM RSS KiB','VM admitted pages','Fallback pages','Output equal'],mus_rows)
    # other workloads table
    wl_rows=[]
    for k,v in workloads.items():
        l=v['runs'].get('legacy',{}); vm=v['runs'].get('vm',{}); lw=l.get('wall_ms',{}).get('median'); vw=vm.get('wall_ms',{}).get('median'); adm=vm.get('admission') or {}
        if vw is None:
            wl_rows.append([k.replace('_',' '),f'{v["pages"]:,}',fmt(lw),'refused/error','—','—','—','fallback equal: '+str(v.get('output_equal_legacy_fallback'))])
        else:
            wl_rows.append([k.replace('_',' '),f'{v["pages"]:,}',fmt(lw),fmt(vw),f'{v.get("change_pct",0):+.1f}%' if v.get('change_pct') is not None else '—',f'{adm.get("vm_pages",0):,}/{adm.get("records",0):,}',f'{adm.get("fallback_pages",0):,}',str(v.get('output_equal_legacy_vm'))])
    if wl_rows:
        body+='<h3>Controlled template workloads</h3>'+table('Small, synthetic and content-shape workloads; median wall ms; 3 samples except 50-page/refusal cells; admitted/templates rendered and fallback counts from NIFT_TEMPLATE_STATS',['Workload','Pages','Legacy ms','VM ms','Change','VM admitted pages','Fallback pages','Output equal'],wl_rows)
    # admission notes
    reasons={}
    for src in list(workloads.values())+list(museum.values()):
        adm=src['runs'].get('vm',{}).get('admission') or {}
        for r,c in (adm.get('reasons') or {}).items(): reasons[r]=reasons.get(r,0)+c
    if reasons:
        body+='<p>Observed refusal/fallback reasons across the measured workloads: '+esc('; '.join(f'{k}: {v}' for k,v in sorted(reasons.items(),key=lambda x:-x[1])[:8]))+'. Refusals are per template unit; unadmitted templates under <code>fallback</code> render with legacy before VM execution.</p>'
    # incremental table
    if inc:
        irows=[]
        for k,v in inc.items():
            lm=v['modes']['legacy']; vm=v['modes']['vm']
            irows.append([k.replace('museum_','').replace('_incremental','').replace('_',' '),f'{v["pages"]:,}',fmt(lm.get('full_ms')),fmt(lm.get('incremental_ms')),fmt(lm.get('targeted_ms')),fmt(vm.get('full_ms')),fmt(vm.get('incremental_ms')),fmt(vm.get('targeted_ms')),str(v.get('output_equal'))])
        body+='<h3>Incremental and targeted behaviour</h3>'+table('Museum templates: full, one-page incremental and targeted build medians (ms); VM gains are concentrated in full/near-full generation',['Template','Pages','Legacy full','Legacy inc.','Legacy target','VM full','VM inc.','VM target','Output equal'],irows)
    # crossover
    if cross:
        valid=[r for r in cross if r.get('legacy_ms') and r.get('vm_ms')]
        def draw(fig,ax):
            xs=[r['pages'] for r in valid]; ax.plot(xs,[r['legacy_ms'] for r in valid],marker='s',color=PALETTE[1],label='Legacy default',lw=2)
            ax.plot(xs,[r['vm_ms'] for r in valid],marker='o',color=PALETTE[0],label='Opt-in VM',lw=2)
            ax.set_xscale('log'); ax.set_xticks(xs,[f'{x:,}' for x in xs]); ax.set_xlabel('Corpus pages (log scale)'); ax.set_ylabel('Median full-build time (ms)')
            ax.grid(alpha=.25); ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False)
        draw_ok=save_chart('template-engines','v422-vm-crossover',draw,height=4.1)
        body+='<h3>Where does the VM start to pay off?</h3><p>The crossover is workload-dependent rather than a fixed page count: content-heavy pages compile large page bodies and can be markedly slower; minimal pages can be at parity. A profile without page-body compilation overhead (complex injected context, branches and loops) crossed over within a few hundred pages on this host, with 10–21% gains at 500–50,000 pages and some small-site noise.</p>'
        body+=figure('template-engines','v422-vm-crossover','Repeated-template corpus scaling','One admitted template family with injected context, conditional output and loops. Logarithmic corpus axis, linear millisecond axis; 2–3 samples per point.','Line chart of legacy and VM build time across corpus sizes')
        body+=table('Crossover observations (median ms; 3 samples up to 1,000 pages, 2 samples above)',['Pages','Legacy ms','VM ms','Change','Output equal'],[[f'{r["pages"]:,}',fmt(r['legacy_ms']),fmt(r['vm_ms']),f'{r["change_pct"]:+.1f}%' if r.get('change_pct') is not None else '—',str(r.get('output_equal'))] for r in cross])
    # semantics
    sem=d.get('semantics',[])
    if sem:
        body+='<h3>Verified <code>NIFT_VM_TEMPLATES</code> semantics</h3>'+table('Behaviour verified against the official v4.22.0 binary',['Value','Admitted template','Unadmitted template','Summary'],[[esc(x['value']),esc(x['admitted']),esc(x['refused']),esc(x['result'])] for x in sem])
    body+='<p class="note">Measurement boundary: full builds clear generated output and derived metadata before each timed run; OS caches remain warm, so this is not a machine-cold claim. Pure template compile/execute times come from <code>NIFT_TEMPLATE_STATS</code>; page content can itself be compiled as a separate template unit. Raw per-run samples, exact cgroup peaks, admission records and outputs are preserved in lab-evidence.</p>'
    inject('template-engines',section('template-vm-v422','v4.22 / opt-in template VM','Same templates, compiled bytecode.',''.join(parts)+body))

# ---------------- incremental modes ----------------
def render_incremental():
    f=DATA/'v422-incremental.json'
    if not f.exists(): print('missing',f); return
    d=json.loads(f.read_text()); local=d.get('local',{}); cross=d.get('cross_machine',{}); combined=d.get('combined',[]); inter=d.get('interrupted',{})
    body='<p>All four incremental modes were measured against the official v4.22.0 binary on a dedicated Sydney g6-standard-6 Linode with 10,000-page projects. Each scenario starts from a full build of the same fixture; correctness compares the resulting output tree against an independent clean full build. This section reports the per-scenario contracts, interrupted-build recovery, cross-machine portability and the combined renderer × incremental-mode matrix.</p>'
    # scenario timing table
    scenarios=['no_changes','one_page_changed','ten_pages_changed','shared_template_changed','mtime_changed_same_content','content_changed_same_mtime','new_page_added','page_removed','page_renamed','dependency_added','dependency_removed']
    modes=['modified','hash','hybrid','hybrid-exp']
    rows=[]
    for sc in scenarios:
        row=[sc.replace('_',' ')]
        for mode in modes:
            e=local.get(mode,{}).get(sc)
            if not e: row.append('—'); continue
            built=e.get('built_counts') or []
            b=','.join(str(x) for x in built)
            ok='ok' if e.get('output_equal_reference') else 'STALE'
            cell=f'{fmt(e.get("median_ms"))} ms<br><small>{b} rebuilt · {ok}</small>'
            if sc=='content_changed_same_mtime' and mode=='modified' and not e.get('output_equal_reference'):
                cell=f'{fmt(e.get("median_ms"))} ms<br><strong>stale output</strong> (outside mtime contract)'
            row.append(cell)
        rows.append(row)
    body+='<h3>Local scenarios (10,000 pages)</h3>'+table('Median incremental build time and rebuilt-page count; stale warning marks a documented contract boundary, not an accepted passing gate. Three samples for the first six scenarios, one for structural mutations.',['Scenario','modified','hash','hybrid','hybrid-exp'],rows)
    # hybrid stats summary for key scenarios
    stats_rows=[]
    for sc in ['mtime_changed_same_content','content_changed_same_mtime','one_page_changed','shared_template_changed']:
        for mode in modes:
            e=local.get(mode,{}).get(sc); hs=(e or {}).get('hybrid_stats')
            if hs: stats_rows.append([sc.replace('_',' '),mode,f'{hs["hashes"]:,}',f'{hs["metadata_refreshes"]:,}',f'{hs["metadata_bytes"]:,}'])
    if stats_rows:
        body+=table('Nift hybrid reconciliation counters for selected scenarios (first repeat; raw per-sample values retained)',['Scenario','Mode','Hashes','Metadata refreshes','Metadata bytes'],stats_rows)
    # interrupted
    if inter:
        body+='<h3>Interrupted build recovery</h3>'+table('Shared-template rebuild interrupted with SIGKILL, then recovered by a normal nift build without clearing caches; recovered output compared with a clean full build',['Mode','Killed mid-build','Recovery median ms','Recovery RSS KiB','Output equal reference'],[[m,str(v.get('killed_mid_build')),fmt(v.get('recovery_wall_ms')),fmt(v.get('recovery_rss_kib'),0),str(v.get('output_equal_reference'))] for m,v in inter.items()])
    # cross-machine
    if cross and 'modes' in cross:
        body+='<h3>Cross-machine relocation (10,000 pages)</h3><p>A fully built project was tarred on one Linode, transferred to a second Linode at a different checkout path, restored, and rebuilt. Transfer time, extraction time and Nift build time are separate. Both hosts were Sydney g6-standard-4 Linodes; the tar included output and <code>.nift</code> metadata.</p>'
        crows=[]
        for mode,v in cross['modes'].items():
            crows.append([mode,f'{v.get("tar_bytes",0):,}',fmt(v.get('transfer_ms')),fmt(v.get('extract_ms')),f'{fmt(v.get("preserved_build_ms"))} / {v.get("preserved_built")}',f'{fmt(v.get("new_timestamp_build_ms"))} / {v.get("new_timestamp_built")}',f'{v.get("new_timestamp_hashes")} / {v.get("new_timestamp_metadata_refreshes")}',f'{fmt(v.get("content_change_build_ms"))} / {v.get("content_change_built")}',str(not v.get('delete_old_output_stale'))])
        body+=table('Cross-machine transfer, restoration and rebuild behaviour; preserved timestamps first, then identical content with new timestamps, then one real content edit',['Mode','Tar bytes','Transfer ms','Extract ms','Preserved build ms / rebuilt','New timestamps ms / rebuilt','Hashes / meta refreshes','Content edit ms / rebuilt','Delete leaves no stale'],crows)
        if cross.get('compat_v421'):
            c=cross['compat_v421']; body+=table('Compatible-version cache portability (v4.21-built project opened by v4.22, then downgraded)',['Step','Median ms','Rebuilt pages','Output equal'],[[ 'v4.22 first open of v4.21 cache',fmt(c.get('open_ms')),str(c.get('open_built')),str(c.get('open_output_equal'))],['v4.22 subsequent no-op',fmt(c.get('noop_ms')),str(c.get('noop_built')),'—'],['v4.21 open on V6 cache',fmt(c.get('downgrade_open_ms')),str(c.get('downgrade_built')),'reconstructed']])
    # combined
    if combined:
        body+='<h3>Combined renderer × incremental-mode matrix</h3><p>Each cell is a separate 1,000-page fixture; three measured repeats. Output trees were compared across all eight combinations. Experimental <code>hybrid-exp</code> results are shown separately and are not default configurations.</p>'
        rows=[]
        for r in combined:
            rows.append([r['incremental_mode']+(' (experimental)' if r['incremental_mode']=='hybrid-exp' else ''),r['renderer'],fmt(r['full_ms']),fmt(r['full_rss_kib'],0),fmt(r['noop_ms']),fmt(r['one_page_ms']),fmt(r['targeted_ms']),fmt(r['shared_template_ms']),','.join(map(str,r.get('shared_template_built',[]))),str(r.get('output_equal'))])
        body+=table('Renderer × incremental-mode matrix, 1,000 pages; medians of three repeats (except single-value rebuilt counts); full RSS is wait4 KiB',['Incremental mode','Renderer','Full ms','Full RSS KiB','No-op ms','One page ms','Targeted ms','Shared template ms','Shared rebuilt','Output equal'],rows)
        valid=[r for r in combined if r['incremental_mode'] in ('modified','hybrid-exp')]
        def draw(fig,ax):
            labels=[f'{r["incremental_mode"]}\n{r["renderer"]}' for r in valid]
            x=range(len(valid)); ax.bar([i-.18 for i in x],[r['full_ms'] for r in valid],width=.36,color=PALETTE[0],label='Full build')
            ax.bar([i+.18 for i in x],[r['shared_template_ms'] for r in valid],width=.36,color=PALETTE[2],label='Shared-template incremental')
            ax.set_xticks(list(x),labels); ax.set_ylabel('Median ms'); ax.grid(axis='y',alpha=.25); ax.set_axisbelow(True)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncols=3,frameon=False,fontsize=8)
        save_chart('website-generator','v422-combined',draw,height=4.0)
        body+=figure('website-generator','v422-combined','Renderer and incremental-mode interaction','Median full and shared-template incremental time; default vs opt-in VM and established modified vs experimental hybrid-exp.','Grouped bars for full and shared-template incremental time across renderer and incremental-mode combinations')
    body+='<p class="note">Single observations are used for structural mutation scenarios and some cross-machine steps; repeated timing cells state their sample count. The <code>content_changed_same_mtime</code> result for <code>modified</code> is intentionally reported as a stale-output contract boundary. Raw per-sample data, transfer receipts and isolated output hashes are retained in lab-evidence.</p>'
    inject('website-generator',section('incremental-modes-v422','v4.22 / incremental modes & cross-machine','Four modes, explicit contracts.',''.join([])+body))

# ---------------- large project ----------------
def render_large():
    f=DATA/'v422-large-project.json'
    if not f.exists(): print('missing',f); return
    d=json.loads(f.read_text()); meta=d['meta']; track=d.get('tracking',{}); reg=d.get('regression',{})
    body='<p>Large-project measurements use the official v4.21.0 and v4.22.0 Linux artifacts on dedicated Sydney nodes. The tracking suite uses synthetic registries from 100,000 to 10,000,000 entries; the million-page full-build regression uses interleaved paired ABBA runs with explicit writeback and I/O observation. Raw samples and teardown receipts are retained in lab-evidence.</p>'
    # tracking table
    if track:
        rows=[]
        scales=sorted([int(k) for k in track])
        for n in scales:
            e=track[str(n)]; w=e.get('workloads',{})
            def cell(name,label='cand'):
                v=w.get(name,{})
                if isinstance(v,dict) and label in v:
                    x=v[label]
                    if isinstance(x,dict):
                        ms=x.get('median_ms',x.get('wall_ms'))
                        if ms is None: return '—'
                        return f'{ms:,.2f}'
                return '—'
            valid=w.get('invalid_batch_rollback',{})
            rows.append([f'{n:,}',cell('single_track','base'),cell('single_track','cand'),cell('single_untrack','base'),cell('single_untrack','cand'),
                         cell('untrack_1000','base'),cell('untrack_1000','cand'),cell('batch_add_1000'),cell('batch_remove_1000'),cell('batch_add_100'),cell('batch_remove_100')])
        body+='<h3>Tracking additions and deletions</h3>'+table('Tracking mutation medians in milliseconds (single observation for ≥5M scales; repeated for smaller scales; blank/cell — means not run). Batch rows are v4.22 track --batch or batch untrack.',['Entries','v4.21 track one','v4.22 track one','v4.21 untrack one','v4.22 untrack one','v4.21 untrack 1000','v4.22 untrack 1000','v4.22 batch add 1000','v4.22 batch remove 1000','v4.22 batch add 100','v4.22 batch remove 100'],rows)
        # chart log scale for selected operations across scales where both available
        selected=[]
        def val_for(n,kind,label):
            w=track[str(n)].get('workloads',{})
            if kind=='single_track': v=w.get('single_track',{}).get(label)
            elif kind=='batch_add_1000': v=w.get('batch_add_1000',{}).get('cand')
            elif kind=='batch_remove_1000': v=w.get('batch_remove_1000',{}).get('cand')
            elif kind=='untrack_1000': v=w.get('untrack_1000',{}).get(label)
            else: v=None
            if isinstance(v,dict): return v.get('median_ms',v.get('wall_ms'))
            return None
        for label,kind,sub in [('v4.21 single track','single_track','base'),('v4.22 single track','single_track','cand'),('v4.21 untrack 1000','untrack_1000','base'),('v4.22 untrack 1000','untrack_1000','cand'),('v4.22 batch remove 1000','batch_remove_1000','cand'),('v4.22 batch add 1000','batch_add_1000','cand')]:
            xs=[];ys=[]
            for n in scales:
                ms=val_for(n,kind,sub)
                if ms: xs.append(n); ys.append(ms)
            if xs: selected.append((label,xs,ys))
        if selected:
            def draw(fig,ax):
                for i,(label,xs,ys) in enumerate(selected):
                    ax.plot(xs,ys,marker=['s','o','^','D','v','P'][i%6],color=PALETTE[i%len(PALETTE)],label=label,lw=2)
                ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xticks(scales,[f'{n/1e6:g}M' if n>=1e6 else f'{n/1e3:g}k' for n in scales]); ax.set_xlabel('Registry entries (log scale)'); ax.set_ylabel('Median time ms (log scale)')
                ax.grid(alpha=.25); ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncols=3,frameon=False,fontsize=8)
            save_chart('build-systems','v422-tracking',draw,height=4.1)
            body+=figure('build-systems','v422-tracking','Tracking operations across registry sizes','Logarithmic both axes; v4.22 single-page mutations stay near tens of milliseconds while large batch additions scale with registry size.','Line chart of tracking operation latency against registry size on log axes')
        # sizes + correctness note
        szrows=[]
        for n in scales:
            e=track[str(n)]; sz=e.get('sizes',{}); inv=e.get('workloads',{}).get('invalid_batch_rollback')
            base=sz.get('base',{}); cand=sz.get('cand',{})
            szrows.append([f'{n:,}',f'{(base.get(".nift/tracked.json") or 0)/1048576:,.1f}',f'{(cand.get(".nift/tracked.json") or 0)/1048576:,.1f}',f'{(base.get(".nift/public/tracked-cache.bin") or 0)/1048576:,.1f}',f'{(cand.get(".nift/public/tracked-cache.bin") or 0)/1048576:,.1f}',str(inv.get('tracked_unchanged')) if inv else '—'])
        body+=table('Metadata storage sizes (MiB) after tracking operations; invalid-batch rollback confirms atomic registry validation',['Entries','v4.21 tracked.json','v4.22 tracked.json','v4.21 tracked cache','v4.22 tracked cache','Invalid batch leaves registry unchanged'],szrows)
        body+='<p class="note"><strong>Observed large-batch addition limit:</strong> batch <em>removal</em> of 1,000 entries at 10,000,000 entries took '+esc(fmt(track.get('10000000',{}).get('workloads',{}).get('batch_remove_1000',{}).get('wall_ms')))+' ms, but batch <em>addition</em> of 1,000 took '+esc(fmt(track.get('10000000',{}).get('workloads',{}).get('batch_add_1000',{}).get('wall_ms')))+' ms. Registry rewrite/validation cost for large addition manifests grows with registry size; this is recorded for follow-up rather than hidden.</p>'
        # v4.21 batch misparse note
        base_batch=track.get('100000',{}).get('workloads',{}).get('batch_unsupported_base')
        if base_batch: body+='<p class="note">Compatibility observation: v4.21.0 does not implement <code>track --batch</code>; invoking it is silently parsed as positional tracking arguments (it tracked a page named <code>--batch</code>). The new batch command requires v4.22.0 or later.</p>'
    # regression summary
    if reg and 'summary' in reg:
        sb=reg['summary'].get('base',{}); sc=reg['summary'].get('cand',{})
        runs=reg.get('runs',[])
        body+='<h3>Million-page full-build regression investigation</h3>'
        if runs:
            rows=[]
            for r in runs:
                rows.append([f"B{r['block']}P{r['position']}",r['label'],secs(r['wall_ms']),fmt(r.get('user_s'),1),fmt(r.get('sys_s'),1),fmt((r.get('maxrss_kib') or 0)/1024,0),fmt(r.get('fsinput'),0),fmt(r.get('fsoutput'),0),fmt(r.get('max_dirty_kib'),0),fmt(r.get('sync_after_ms')),fmt(r.get('first_incremental_ms'))])
            body+=table('Interleaved ABBA million-page full builds; seconds, CPU seconds, max RSS MiB, filesystem input/output blocks, sampled peak dirty KiB, post-build sync ms and immediate first incremental ms',['Order','Binary','Full s','User s','Sys s','Max RSS MiB','FS input','FS output','Peak dirty KiB','Sync after ms','First inc. ms'],rows)
            rows2=[]
            for label,s2 in [('v4.21.0',sb),('v4.22.0',sc)]:
                w=s2.get('wall_ms') or {}; fi=s2.get('first_incremental_ms') or {}; fs=s2.get('fsinput') or {}; sy=s2.get('sync_after_ms') or {}; dw=s2.get('disk_write_sectors') or {}; us=s2.get('user_s') or {}; sysv=s2.get('sys_s') or {}; rss=s2.get('maxrss_kib') or {}
                rows2.append([label,f"{fmt(w.get('median')/1000 if w.get('median') else None,2)} ({fmt(w.get('min')/1000 if w.get('min') else None,2)}–{fmt(w.get('max')/1000 if w.get('max') else None,2)})",f"{fmt(us.get('median'),1)} / {fmt(sysv.get('median'),1)}",fmt((rss.get('median') or 0)/1024,0),fmt(fi.get('median')),fmt(sy.get('median')),fmt(fs.get('median'),0),fmt(dw.get('median'),0)])
            body+=table('ABBA summary (median and range); CPU, RSS, I/O and sync times are reported separately from build time',['Binary','Full s median (range)','User / sys s','Max RSS MiB','First incremental ms','Sync-after median ms','FS input median','Disk write sectors median'],rows2)
            change=reg['summary'].get('median_change_pct'); stable=reg.get('stable_summary',{}); sch=stable.get('median_change_pct')
            if change is not None:
                txt=f'<p><strong>Result:</strong> across all {sb.get("wall_ms",{}).get("n")} versus {sc.get("wall_ms",{}).get("n")} observations the median wall-time change v4.21.0 → v4.22.0 was {change:+.1f}%. '
                if sch is not None: txt+=f'Excluding the first run (block 0 position 0), whose source files were still resident from fixture creation and showed filesystem input {runs[0].get("fsinput")} versus {fmt(next((x.get("fsinput") for x in runs[1:]),0),0)}, the median change was {sch:+.1f}% (base {secs(stable.get("base",{}).get("wall_ms",{}).get("median"))} s vs candidate {secs(stable.get("cand",{}).get("wall_ms",{}).get("median"))} s). '
                txt+='The earlier single paired observation reporting a 12.8% regression was not reproduced as a 12.8% effect. The refreshed controlled runs show substantial run-to-run spread (base 233–299 s, candidate 283–337 s) and an evident first-run source-cache acquisition effect; the two four-run block medians differ by +11.2% and +7.4%, while the all-run median differs by +2.5% and the stable-median comparison by +0.8%. These measurements therefore rule out a reproducible 12.8% regression on this workload, but they cannot exclude a small single-digit overhead and are too noisy to establish equivalence confidently. Immediate first-incremental latency improved substantially.</p>'
                body+=txt
            blocks=reg.get('blocks',[])
            if blocks:
                body+=table('ABBA block medians (order-balanced drift check); each block contains two runs of each binary',['Block','Order','v4.21 runs s','v4.22 runs s','v4.21 median s','v4.22 median s','Block median change'],[[str(b['block']),'base-cand-cand-base' if b['block']%2==0 else 'cand-base-base-cand',', '.join(f'{x/1000:.1f}' for x in b.get('base_runs_ms',[])),', '.join(f'{x/1000:.1f}' for x in b.get('cand_runs_ms',[])),f"{b['base_median_ms']/1000:.1f}" if b.get('base_median_ms') else '—',f"{b['cand_median_ms']/1000:.1f}" if b.get('cand_median_ms') else '—',f"{b['change_pct']:+.1f}%" if b.get('change_pct') is not None else '—'] for b in blocks])
            def draw(fig,ax):
                xs=list(range(1,len(runs)+1)); labels=[f"B{r['block']}P{r['position']}\n{r['label']}" for r in runs]
                cols=[PALETTE[1] if r['label']=='base' else PALETTE[0] for r in runs]
                ax.bar(xs,[r['wall_ms']/1000 for r in runs],color=cols)
                for x,r in zip(xs,runs): ax.annotate(f"{r['wall_ms']/1000:.0f}s",(x,r['wall_ms']/1000),xytext=(0,3),textcoords='offset points',ha='center',color=INK,fontsize=8)
                ax.set_xticks(xs,labels); ax.set_ylabel('Full-build wall time (s)'); ax.grid(axis='y',alpha=.25); ax.set_axisbelow(True)
                from matplotlib.patches import Patch
                ax.legend(handles=[Patch(color=PALETTE[1],label='v4.21.0 baseline'),Patch(color=PALETTE[0],label='v4.22.0')],loc='lower left',bbox_to_anchor=(0,1.01),ncols=2,frameon=False)
            save_chart('build-systems','v422-million-regression',draw,height=4.3)
            body+=figure('build-systems','v422-million-regression','Million-page full builds in ABBA order','Each bar is one fresh full build of the same 1,000,000-page synthetic NHM-shaped corpus; order and filesystem/writeback observations are in the table.','Bar chart of million-page full build durations in ABBA order for v4.21 and v4.22')
        # global incremental summary
        gl=reg.get('global',{})
        if gl:
            rows=[]
            def metric_row(label,m):
                return [label,
                        fmt((m.get('settled_noop') or {}).get('median_ms')),
                        fmt((m.get('status') or {}).get('median_ms')),
                        fmt((m.get('dirty_one') or {}).get('wall_ms')),
                        fmt((m.get('dirty_ten') or {}).get('wall_ms')),
                        fmt((m.get('targeted_single') or {}).get('wall_ms')),
                        fmt((m.get('targeted_10') or {}).get('wall_ms')),
                        fmt((m.get('targeted_100') or {}).get('wall_ms'))]
            if '100k' in gl:
                g=gl['100k']
                for label,key in [('base','full_base'),('cand','full_cand')]:
                    fs=g.get(key,[])
                    fullm=statistics.median([x['wall_ms'] for x in fs]) if fs else None
                    fim=statistics.median([(x.get('first_incremental') or {}).get('wall_ms') for x in fs if (x.get('first_incremental') or {}).get('wall_ms') is not None]) if fs else None
                    rows.append([f'100k {label} full / first inc.',fmt(fullm),'—','—','—','—','—','—'])
                for label in ('base','cand'):
                    m=(g.get('metrics') or {}).get(label)
                    if m: rows.append(metric_row(f'100k {label} global',m))
            for key,label in [('1M-base','1M v4.21.0'),('1M-cand','1M v4.22.0')]:
                if key in gl: rows.append(metric_row(label,gl[key]))
            if rows:
                body+='<h3>Global incremental, status and targeted checks</h3>'+table('Medians in ms from the built 100k/1M projects; first-incremental and full-build rows are medians of the repeated ABBA runs. Single observations are identified in raw evidence.',['Run','Settled no-op ms','Status ms','Dirty one ms','Dirty ten ms','Targeted one ms','Targeted 10 ms','Targeted 100 ms'],rows)
        if gl.get('cache_conversion_100k'):
            c=gl['cache_conversion_100k']; rows=[['v4.21 full build (creates cache)',fmt(c['v421_build'].get('wall_ms')),str(c['v421_build'].get('built'))],['v4.22 first open/upgrade',fmt(c['v422_first_open'].get('wall_ms')),str(c['v422_first_open'].get('built'))],['v4.22 subsequent no-op',fmt(c['v422_noop'].get('wall_ms')),str(c['v422_noop'].get('built'))],['v4.21 downgrade open on V6 cache',fmt(c['v421_downgrade_open'].get('wall_ms')),str(c['v421_downgrade_open'].get('built'))]]
            body+='<h3>V5 → V6 cache compatibility</h3>'+table('v4.21 V5 cache opened by v4.22 (upgraded once) and then reopened by v4.21 (conservative rebuild); 100,000 pages',['Step','Wall ms','Built/rebuild count'],rows)
            body+=f"<p class=\"note\">Both compatibility opens reported zero rebuilt pages and left generated output intact; the v4.22 one-time open overhead was ~{fmt((c['v422_first_open'].get('wall_ms') or 0)-(c['v422_noop'].get('wall_ms') or 0))} ms over the subsequent no-op, while the downgrade open took {fmt(c['v421_downgrade_open'].get('wall_ms'))} ms.</p>"
    # combine section
    inject('build-systems',section('large-project-v422','v4.22 / large projects & tracking','Millions of pages, indexed state.',''.join([])+body))

if __name__=='__main__':
    render_template_vm(); render_incremental(); render_large()
    print('v4.22 special sections rendered')
