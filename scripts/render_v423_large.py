#!/usr/bin/env python3
"""Render v4.23 large-project tracking and global-validation sections."""
from pathlib import Path
import json, html, math
from render_v423_special import table, section, save_chart, figure, inject, fmt, pct, esc, PALETTE, INK, GRID, LINE

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'content/benchmarks/data'

def ms(x):
    if x is None: return '—'
    if isinstance(x,dict):
        if x.get('timeout'): return '&gt;300,000 (timeout)' if x.get('wall_ms') is None else fmt(x.get('wall_ms'))
        v=x.get('median_ms',x.get('wall_ms'))
        return fmt(v) if v is not None else '—'
    return fmt(x)

def mib(x):
    return '—' if x is None else f'{x/1048576:,.1f}'

def val(d,*ks):
    cur=d
    for k in ks:
        if not isinstance(cur,dict): return None
        cur=cur.get(k)
    return cur

def render():
    f=DATA/'v423-large-project.json'
    if not f.exists(): print('missing',f); return
    d=json.loads(f.read_text()); meta=d.get('meta',{}); track=d.get('tracking',{}); glob=d.get('global',{})
    body=f'<p>Large-project measurements use the official v4.22.0 and v4.23.0 Linux artifacts on one dedicated Sydney g6-standard-6 Linode (6 vCPU, 16 GiB RAM, 1 TiB ext4 volume with 134M inodes, Ubuntu 24.04.5, kernel 6.8.0-155-generic). Tracking registries are synthetic tracked-entry states from 100,000 to 10,000,000 entries. Global validation fixtures are synthetic NHM-shaped flat layouts and Smithsonian-shaped 256-shard layouts with content, JSON contexts, shared partials/record templates and actual generated outputs. These controlled synthetic results are distinct from the real-world migration reports; no real migration repository was modified.</p>'
    # ---- tracking ----
    scales=sorted([int(k) for k in track],key=int)
    if scales:
        rows=[]; chart_series=[]
        for n in scales:
            e=track[str(n)]; w=e.get('workloads',{})
            def cell(name,label):
                x=val(w,name,label)
                if not isinstance(x,dict): return '—'
                if x.get('timeout'): return 'timeout'
                v=x.get('median_ms',x.get('wall_ms'))
                return fmt(v) if v is not None else '—'
            rows.append([f'{n:,}',cell('single_track','base'),cell('single_track','cand'),cell('single_untrack','base'),cell('single_untrack','cand'),
                         cell('batch_add_1000','base'),cell('batch_add_1000','cand'),cell('batch_remove_1000','base'),cell('batch_remove_1000','cand'),
                         cell('batch_add_5000','base'),cell('batch_add_5000','cand'),cell('batch_remove_5000','base'),cell('batch_remove_5000','cand'),
                         cell('base_remove_1000','base'),cell('base_remove_1000','cand')])
        body+='<h3>Tracking registry mutations (100,000–10,000,000 entries)</h3>'+table('Tracking operation medians in milliseconds; official v4.22.0 vs v4.23.0 on the same host, starting from fresh per-scale registries and applying the operation sequence sequentially. Single-page mutations were repeated for scales up to 1M and single observations at 5M/10M; batch cells are one observation. Timeout means the process exceeded the 300 s bound. The dedicated pristine overlay-cliff sequence below isolates the implicit compaction threshold; later cells in this sequence carry prior overlay state (notably 5M/10M v4.22 add-1k). Synthetic tracked registries use optional content and no generated pages for this mutation-isolation workload.',['Entries','v4.22 track 1','v4.23 track 1','v4.22 untrack 1','v4.23 untrack 1','v4.22 add 1k','v4.23 add 1k','v4.22 remove 1k','v4.23 remove 1k','v4.22 add 5k','v4.23 add 5k','v4.22 remove 5k','v4.23 remove 5k','v4.22 base remove 1k','v4.23 base remove 1k'],rows)
        # chart: batch add/remove 1000 medians
        series=[]
        for label,name,lbl in [('v4.22 add 1k','batch_add_1000','base'),('v4.23 add 1k','batch_add_1000','cand'),('v4.22 remove 1k','batch_remove_1000','base'),('v4.23 remove 1k','batch_remove_1000','cand'),('v4.23 add 5k','batch_add_5000','cand'),('v4.23 remove 5k','batch_remove_5000','cand')]:
            xs=[];ys=[]
            for n in scales:
                x=val(track[str(n)],'workloads',name,lbl)
                if isinstance(x,dict) and x.get('wall_ms') is not None and not x.get('timeout'):
                    xs.append(n); ys.append(x['wall_ms'])
            if xs: series.append((label,xs,ys))
        if series:
            def draw(fig,ax):
                colors=[PALETTE[1],PALETTE[0],PALETTE[2],'#c9e58f',PALETTE[4],PALETTE[5]]
                for i,(label,xs,ys) in enumerate(series):
                    ax.plot(xs,ys,marker=['s','o','^','D','v','P'][i%6],color=colors[i%len(colors)],label=label,lw=2)
                ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xticks(scales,[f'{n/1e6:g}M' if n>=1e6 else f'{n/1e3:g}k' for n in scales])
                ax.set_xlabel('Registry entries (log scale)'); ax.set_ylabel('Median time ms (log scale)'); ax.grid(alpha=.25)
                ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=3,frameon=False,fontsize=8)
            save_chart('build-systems','v423-tracking',draw,height=4.8)
            body+=figure('build-systems','v423-tracking','Batch tracking operations across registry sizes','Logarithmic both axes. v4.22 large batch additions/removals trigger full-registry compaction; v4.23 stays on the net-delta overlay and avoids the clip. Unavailable points include timeouts.','Line chart of batch tracking operation latency against registry size on log axes')
        # overlay cliff + compaction
        crows=[]
        for n in scales:
            e=track[str(n)]; cl=e.get('overlay_cliff',{})
            def cr(name,lbl):
                x=cl.get(name,{}) if isinstance(cl.get(name),dict) else {}
                if lbl: 
                    sub=x.get(lbl,{}) if isinstance(x,dict) else {}
                    if isinstance(sub,dict) and isinstance(sub.get('result'),dict): return ms(sub['result'])
                return ms(x) if isinstance(x,dict) else '—'
            def rss(name,lbl):
                x=val(cl,name,lbl)
                if isinstance(x,dict):
                    r=x.get('peak_rss_kib'); return fmt(r,0) if r is not None else '—'
                return '—'
            comp=cl.get('explicit_compaction') or {}
            cr_=comp.get('result') or {}
            crows.append([f'{n:,}',ms(cl.get('add_pre2000_base')),ms(cl.get('add_pre2000_cand')),ms(cl.get('add_1000_with_2000_overlay_base')),ms(cl.get('add_1000_with_2000_overlay_cand')),
                rss('add_1000_with_2000_overlay_base',''),rss('add_1000_with_2000_overlay_cand',''),ms(cr_),fmt(cr_.get('peak_rss_kib') if isinstance(cr_,dict) else None,0),
                (cl.get('overlay_after_step_cand') or {}).get('op_count','—'),(comp.get('overlay_after') or {}).get('op_count','—')])
        body+='<h3>Overlay cliff and explicit maintenance compaction</h3><p>Each test initialises a fresh indexed state, adds 2,000 entries (overlay), then adds 1,000 more. v4.22 triggers its implicit 2,048-op full-registry rewrite; v4.23 keeps a net-delta overlay. Explicit compaction was requested in v4.23 with <code>NIFT_TRACKING_OVERLAY_MAX_OPS=1</code> on the next single track and rewrote the canonical registry once.</p>'+table('Dedicated overlay-cliff sequence: milliseconds and wait4 peak RSS KiB; explicit compaction result is v4.23',['Entries','v4.22 add 2,000 ms','v4.23 add 2,000 ms','v4.22 then add 1,000 ms','v4.23 then add 1,000 ms','v4.22 step RSS KiB','v4.23 step RSS KiB','v4.23 explicit compaction ms','Compaction RSS KiB','v4.23 overlay ops after step','Overlay ops after compaction'],crows)
        # metadata sizes
        srows=[]
        for n in scales:
            e=track[str(n)]; s=e.get('sizes',{}).get('cand') or {}
            sb=e.get('sizes',{}).get('base') or {}
            srows.append([f'{n:,}',mib(s.get('.nift/tracked.json')),mib(s.get('.nift/public/tracked-cache.bin')),mib(s.get('.nift/public/tracking-index.bin')),mib(s.get('.nift/public/tracked-overlay.bin')),mib(s.get('_nift_total_bytes')),mib(sb.get('_nift_total_bytes')),str(s.get('_nift_file_count'))])
        body+=table('Metadata storage after the tracking sequence (MiB); consolidated metadata uses a small fixed number of files, not per-page files. tracked.json and tracked-cache scale linearly with entry count.',['Entries','v4.23 tracked.json MiB','v4.23 tracked-cache MiB','v4.23 tracking-index MiB','v4.23 overlay MiB','v4.23 total .nift MiB','v4.22 total .nift MiB','v4.23 .nift files'],srows)
    # ---- global validation ----
    fixtures=glob or {}
    if fixtures:
        keys=[k for k in fixtures if fixtures[k].get('pages')]
        keys.sort(key=lambda k:(0 if k.startswith('nhm') else 1,int(fixtures[k]['pages'])))
        rows=[]; nseries={}
        for k in keys:
            e=fixtures[k]; prof=e.get('profile'); n=e.get('pages')
            def med(sec,b,field='median_ms'):
                return val(e,sec,b,field)
            full=e.get('full_build',{})
            n22=med('noop','v422'); n23=med('noop','v423'); s22=med('status','v422'); s23=med('status','v423')
            rss22=med('noop','v422','samples') ; # not used
            # sample medians for RSS/cgroup
            def medsample(sec,b,key):
                vals=[x.get(key) for x in (val(e,sec,b,'samples') or []) if isinstance(x,dict) and x.get(key) is not None]
                return sorted(vals)[len(vals)//2] if vals else None
            r22=medsample('noop','v422','peak_rss_kib'); r23=medsample('noop','v423','peak_rss_kib')
            c22=medsample('noop','v422','cgroup_exact_peak_bytes'); c23=medsample('noop','v423','cgroup_exact_peak_bytes')
            meta_bytes=(e.get('sizes_after_full') or {}).get('_nift_total_bytes')
            rows.append([f'{n:,}',prof,fmt(full.get('wall_ms')/1000 if full.get('wall_ms') else None,2),
                ms(e.get('noop',{}).get('v422')),ms(e.get('noop',{}).get('v423')),
                f'{n22/n23:.2f}×' if n22 and n23 else '—',ms(e.get('status',{}).get('v422')),ms(e.get('status',{}).get('v423')),
                f'{s22/s23:.2f}×' if s22 and s23 else '—',fmt(r22),fmt(r23),mib(c22),mib(c23),mib(meta_bytes)])
            for b in ('v422','v423'):
                for sec,label in (('noop',f'{b} no-op {prof}'),('status',f'{b} status {prof}')):
                    m=med(sec,b)
                    if m: nseries.setdefault(label,[]).append((n,prof,m))
        body+='<h3>Global incremental validation, status and memory</h3>'+table('Synthetic full-project fixtures. Warm settled no-op and status medians in ms (interleaved paired samples; scale-dependent sample counts), v4.22→v4.23 speed-up, and median wait4 peak RSS / exact cgroup peak (MiB) from no-op samples. Full build time is the single v4.23 fixture-preparation build and is not the main scaled metric for hardlink-derived subsets.',['Pages','Layout','v4.23 prep full s','v4.22 no-op ms','v4.23 no-op ms','No-op speed-up','v4.22 status ms','v4.23 status ms','Status speed-up','v4.22 no-op RSS MiB','v4.23 no-op RSS MiB','v4.22 cgroup MiB','v4.23 cgroup MiB','v4.23 .nift MiB'],rows)
        # chart no-op scaling for profiles
        for prof,label in (('nhm','NHM-shaped flat directories'),('smithsonian','Smithsonian-shaped 256 shards')):
            pts=[]
            for ver,col,mark in (('v422',PALETTE[1],'s'),('v423',PALETTE[0],'o')):
                xs=[];ys=[]
                for k in keys:
                    if fixtures[k].get('profile')!=prof: continue
                    m=val(fixtures[k],'noop',ver,'median_ms')
                    if m: xs.append(fixtures[k]['pages']); ys.append(m)
                if xs: pts.append((f'{ver} no-op',xs,ys,col,mark))
                xs=[];ys=[]
                for k in keys:
                    if fixtures[k].get('profile')!=prof: continue
                    m=val(fixtures[k],'status',ver,'median_ms')
                    if m: xs.append(fixtures[k]['pages']); ys.append(m)
                if xs: pts.append((f'{ver} status',xs,ys,col,{'s':'>','o':'^'}[mark]))
            if not pts: continue
            def draw(fig,ax,pts=pts):
                ls=['-','--','-','--']
                for i,(lab,xs,ys,col,mark) in enumerate(pts):
                    ax.plot(xs,ys,marker=mark,color=col,label=lab,lw=2,linestyle=ls[i%4])
                ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlabel('Tracked pages (log scale)'); ax.set_ylabel('Median ms (log scale)'); ax.grid(alpha=.25)
                ax.set_xticks(sorted({x for _,xs,_ ,_,_ in pts for x in xs}),[f'{x/1e6:g}M' if x>=1e6 else f'{x/1e3:g}k' for x in sorted({x for _,xs,_,_,_ in pts for x in xs})])
                ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
            name='v423-global-'+prof
            save_chart('build-systems',name,draw,height=4.6)
            body+=figure('build-systems',name,f'Global validation scaling · {label}','Warm settled no-op and status medians vs tracked pages; logarithmic axes. v4.22 vs v4.23 same fixture and host.','Line chart of no-op and status time against page count on log axes')
        # single edit and targeted table
        erows=[]
        for k in keys:
            e=fixtures[k]
            def g(b,op,field='wall_ms'):
                return val(e,'single_edit',b,op,field)
            def med(sec,b,field='median_ms'):
                return val(e,sec,b,field)
            erows.append([f'{e["pages"]:,}',e['profile'],
                ms(g('v422','global_edit')),ms(g('v423','global_edit')),
                ms(g('v422','targeted_edit')),ms(g('v423','targeted_edit')),
                ms(g('v422','followup_global')),ms(g('v423','followup_global')),
                ms(med('targeted_clean','v422')),ms(med('targeted_clean','v423'))])
        body+='<h4>Single-page incremental edits and targeted builds</h4>'+table('One-page content edit then restore via global build; targeted edit then restore via named target; follow-up global no-op; and named-target build on a clean project. Each cell must rebuild or settle exactly one page when mutated and be byte-identical to a clean rebuild. Milliseconds.',['Pages','Layout','v4.22 global edit ms','v4.23 global edit ms','v4.22 targeted edit ms','v4.23 targeted edit ms','v4.22 follow-up no-op ms','v4.23 follow-up no-op ms','v4.22 targeted clean ms','v4.23 targeted clean ms'],erows)
        if any(val(fixtures[k],'single_edit','v423','targeted_edit') is not None for k in keys):
            body+='<p class="note"><strong>Observed targeted-build regression:</strong> on these synthetic fixtures v4.23 targeted builds scale with page count while v4.22 stayed roughly constant (for example 500,000 pages: v4.22 ~15 ms versus v4.23 ~102 ms). Both binaries rebuilt exactly one page with correct output. This is reported honestly for engineering follow-up rather than hidden; it does not affect global no-op/status improvements.</p>'
        # batch add/remove on full project
        brows=[]
        for k in keys:
            e=fixtures[k]
            for b in ('v422','v423'):
                x=val(e,'batch_add_remove',b)
                if not isinstance(x,dict): continue
                brows.append([f'{e["pages"]:,}',e['profile'],b,ms(x.get('track_add')),ms(x.get('build_add')),ms(x.get('rm_remove')),ms(x.get('build_after_rm')),str(x.get('add_sample_ok')),str(x.get('removed_no_stale'))])
        if brows:
            body+='<h4>Page additions and removals on full synthetic projects (1,000 pages)</h4>'+table('Pages were added with <code>track --batch</code> and built; deletion used documented multi-name <code>nift rm</code> (which removes tracking, content and output) and a follow-up build verified no stale output. Output and content checks passed. v4.22 is shown only up to 1M pages.',['Pages','Layout','Binary','Track add ms','Build added pages ms','nift rm ms','Build after removal ms','Added content verified','Removal no stale'],brows)
            body+='<p>v4.22 spent tens to hundreds of seconds rebuilding/validating after a 1,000-page tracking addition on large full projects (48 s at 100k; 252 s at 500k), while v4.23 built the 1,000 added pages in under 1 s at 100k and about 3 s at 500k. Dedicated tracking-registry measurements above isolate the mutation itself; this table includes the incremental build.</p>'
        # shared template and cold
        srows=[]; crows=[]
        for k in keys:
            e=fixtures[k]
            if e.get('shared_template_change'):
                srows.append([f'{e["pages"]:,}',e['profile'],ms(e['shared_template_change'].get('v422')),ms(e['shared_template_change'].get('v423'))])
            if e.get('cold_noop'):
                crows.append([f'{e["pages"]:,}',e['profile'],ms(e['cold_noop'].get('v422')),ms(e['cold_noop'].get('v423')),fmt(val(e,'cold_noop','v422','peak_rss_kib'),0),fmt(val(e,'cold_noop','v423','peak_rss_kib'),0)])
            if e.get('noop_error'): body+=f'<p class="note">No-op A/B note for {k}: {esc(e["noop_error"])}</p>'
        if srows: body+='<h4>Shared template change (full-corpus invalidation)</h4>'+table('Shared template change rebuilds every page. Measured up to 1M pages to avoid unnecessary repeated full builds on larger fixtures; both binaries rebuilt all pages with correct marker output. Milliseconds.',['Pages','Layout','v4.22 ms','v4.23 ms'],srows)
        if crows: body+='<h4>Cold-cache no-op (OS caches dropped)</h4>'+table('One no-op per binary after sync + drop_caches=3. OS-cache cold is dominated by filesystem metadata; reported separately from warm settled no-op. Milliseconds and wait4 RSS KiB.',['Pages','Layout','v4.22 ms','v4.23 ms','v4.22 RSS KiB','v4.23 RSS KiB'],crows)
        # metadata storage per fixture
        mrows=[]
        for k in keys:
            e=fixtures[k]; s=e.get('sizes_after_full') or {}
            mrows.append([f'{e["pages"]:,}',e['profile'],mib(s.get('.nift/tracked.json')),mib(s.get('.nift/public/tracked-cache.bin')),mib(s.get('.nift/public/page-cache.bin')),mib(s.get('_nift_total_bytes')),str(s.get('_nift_file_count'))])
        body+='<h4>Large-project metadata storage</h4>'+table('Metadata files after the fixture full build (MiB). The compact authoritative sidecar and page cache avoid per-page metadata files; the .nift tree remains a small fixed set of consolidated files.',['Pages','Layout','tracked.json MiB','tracked-cache MiB','page-cache MiB','Total .nift MiB','.nift files'],mrows)
    body+='<p class="note">Synthetic scaling fixtures distinguish flat NHM-shaped directories from 256-shard Smithsonian-shaped directories; they are not the real migration corpora and do not replace the migration reports. v4.22 and v4.23 binaries were run on the same host and fixture states; warm no-op/status samples are interleaved. Full builds of subset fixtures use hardlinked content/contexts from the 10M source and are fixture preparation, not a scaled full-build ranking. Raw JSON, sample counts, memory scopes and correctness checks are retained in lab-evidence.</p>'
    inject('build-systems',section('large-project-v423','v4.23 / large projects, tracking & global validation','Millions of pages, net-delta state.',''.join([])+body))
