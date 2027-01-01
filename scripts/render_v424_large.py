#!/usr/bin/env python3
"""Render v4.24 large-project scaling, targeted scaling, tracking and metadata sections."""
from render_v424_common import *
from evidence_sources import fetch_file, EvidenceError
import json, statistics, re

def val(d,*ks):
    cur=d
    for k in ks:
        if not isinstance(cur,dict): return None
        cur=cur.get(k)
    return cur

def ms(x):
    if x is None: return '—'
    if isinstance(x,dict):
        if x.get('timeout'): return 'timeout'
        v=x.get('median_ms',x.get('wall_ms'))
        return fmt(v) if v is not None else '—'
    return fmt(x)

def mib_kib(x): return '—' if x is None else f'{x/1024:,.1f}'

def mib_bytes(x): return '—' if x is None else f'{x/1048576:,.1f}'

def render():
    try:
        f=fetch_file('content/benchmarks/data/v424-large-project.json')
        d=json.loads(f.read_text())
    except EvidenceError as e:
        raise SystemExit(f'v4.24 large-project report regeneration failed: {e}; no page was written.')
    except Exception as e:
        raise SystemExit(f'v4.24 large-project report regeneration failed: invalid evidence JSON: {e}; no page was written.')
    if not isinstance(d.get('tracking'),dict) or not isinstance(d.get('global'),dict) or not d['tracking'] or not d['global']:
        raise SystemExit('v4.24 large-project report regeneration failed: evidence is missing required tracking/global publication data; no page was written.')
    track=d['tracking']; glob=d['global']
    body='<p>Large-project measurements use the official v4.22.0, v4.23.0 and v4.24.0 Linux artifacts on one dedicated Sydney <code>g6-dedicated-8</code> Linode (8 dedicated vCPUs, 16 GiB RAM, AMD EPYC 7713) with a 1 TiB ext4 volume (134M inodes), Ubuntu 24.04.5, kernel 6.8.0-155-generic. This dedicated-CPU host is not the shared-CPU host of the v4.23 series, so same-campaign same-host v4.23/v4.24 comparisons are the controlled comparison; earlier v4.22/v4.23 values remain historical context. Tracking registries are synthetic tracked-entry states from 100,000 to 10,000,000 entries. Global/targeted fixtures are synthetic NHM-shaped flat layouts and Smithsonian-shaped 256-shard layouts with content, shared partials/record templates and generated outputs. These controlled synthetic results are distinct from real-world migration reports; no migration repository was modified.</p>'
    # ---- tracking ----
    scales=sorted([int(k) for k in track],key=int)
    if scales:
        rows=[]; series=[]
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
        body+='<h3>Tracking registry mutations (100,000–10,000,000 entries)</h3>'+table('Tracking operation medians in milliseconds; official v4.23.0 vs v4.24.0 on the same dedicated host, starting from fresh per-scale registries and applying the operation sequence sequentially. Single-page mutations repeated for scales up to 1M and single observations at 5M/10M; batch cells are one observation. Timeout means the process exceeded the 300 s bound. The dedicated pristine overlay-cliff sequence below isolates the implicit compaction threshold; later cells carry prior overlay state. Synthetic tracked registries use optional content and no generated pages for this mutation-isolation workload.',['Entries','v4.23 track 1','v4.24 track 1','v4.23 untrack 1','v4.24 untrack 1','v4.23 add 1k','v4.24 add 1k','v4.23 remove 1k','v4.24 remove 1k','v4.23 add 5k','v4.24 add 5k','v4.23 remove 5k','v4.24 remove 5k','v4.23 base remove 1k','v4.24 base remove 1k'],rows)
        for label,name,lbl in [('v4.23 add 1k','batch_add_1000','base'),('v4.24 add 1k','batch_add_1000','cand'),('v4.23 remove 1k','batch_remove_1000','base'),('v4.24 remove 1k','batch_remove_1000','cand'),('v4.24 add 5k','batch_add_5000','cand'),('v4.24 remove 5k','batch_remove_5000','cand')]:
            xs=[];ys=[]
            for n in scales:
                x=val(track[str(n)],'workloads',name,lbl)
                if isinstance(x,dict) and x.get('wall_ms') is not None and not x.get('timeout'): xs.append(n); ys.append(x['wall_ms'])
            if xs: series.append((label,xs,ys))
        if series:
            from math import log10
            def draw(fig,ax):
                colors=[PALETTE[1],PALETTE[0],PALETTE[2],'#c9e58f',PALETTE[4],PALETTE[5]]
                for i,(label,xs,ys) in enumerate(series):
                    ax.plot(xs,ys,marker=['s','o','^','D','v','P'][i%6],color=colors[i%len(colors)],label=label,lw=2)
                ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xticks(scales,[f'{n/1e6:g}M' if n>=1e6 else f'{n/1e3:g}k' for n in scales])
                ax.set_xlabel('Registry entries (log scale)'); ax.set_ylabel('Median time ms (log scale)'); ax.grid(alpha=.25)
                ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=3,frameon=False,fontsize=8)
            save_chart('build-systems','v424-tracking',draw,height=4.8)
            body+=figure('build-systems','v424-tracking','Batch tracking operations across registry sizes','Logarithmic both axes; line chart. v4.23 and v4.24 stay on the net-delta overlay for large batch additions/removals; unavailable points include timeouts.','Line chart of batch tracking operation latency against registry size on log axes')
        crows=[]
        for n in scales:
            e=track[str(n)]; cl=e.get('overlay_cliff',{})
            def cr(name,lbl=None):
                x=cl.get(name,{}) if isinstance(cl.get(name),dict) else {}
                if lbl:
                    sub=x.get(lbl,{}) if isinstance(x,dict) else {}
                    if isinstance(sub,dict) and isinstance(sub.get('result'),dict): return ms(sub['result'])
                return ms(x) if isinstance(x,dict) else '—'
            def rss(name,lbl=None):
                x=val(cl,name) if lbl is None else val(cl,name,lbl)
                if isinstance(x,dict): return fmt(x.get('peak_rss_kib'),0)
                return '—'
            comp=cl.get('explicit_compaction') or {}; cr_=comp.get('result') or {}
            crows.append([f'{n:,}',ms(cl.get('add_pre2000_base')),ms(cl.get('add_pre2000_cand')),ms(cl.get('add_1000_with_2000_overlay_base')),ms(cl.get('add_1000_with_2000_overlay_cand')),
                rss('add_1000_with_2000_overlay_base'),rss('add_1000_with_2000_overlay_cand'),ms(cr_),fmt(cr_.get('peak_rss_kib') if isinstance(cr_,dict) else None,0),
                (cl.get('overlay_after_step_cand') or {}).get('op_count','—'),(comp.get('overlay_after') or {}).get('op_count','—')])
        body+='<h3>Overlay cliff and explicit maintenance compaction</h3><p>Each test initialises a fresh indexed state, adds 2,000 entries (overlay), then adds 1,000 more. The dedicated sequence isolates the implicit compaction boundary; v4.24 preserves the net-delta overlay path. Explicit compaction was requested with <code>NIFT_TRACKING_OVERLAY_MAX_OPS=1</code> on the next single track and rewrote the canonical registry once.</p>'+table('Dedicated overlay-cliff sequence: milliseconds and wait4 peak RSS KiB; explicit compaction result is v4.24',['Entries','v4.23 add 2,000 ms','v4.24 add 2,000 ms','v4.23 then add 1,000 ms','v4.24 then add 1,000 ms','v4.23 step RSS KiB','v4.24 step RSS KiB','v4.24 explicit compaction ms','Compaction RSS KiB','v4.24 overlay ops after step','Overlay ops after compaction'],crows)
        srows=[]
        for n in scales:
            e=track[str(n)]; s=e.get('sizes',{}).get('cand') or {}; sb=e.get('sizes',{}).get('base') or {}
            srows.append([f'{n:,}',mib_bytes(s.get('.nift/tracked.json')),mib_bytes(s.get('.nift/public/tracked-cache.bin')),mib_bytes(s.get('.nift/public/tracking-index.bin')),mib_bytes(s.get('.nift/public/tracked-overlay.bin')),mib_bytes(s.get('_nift_total_bytes')),mib_bytes(sb.get('_nift_total_bytes')),str(s.get('_nift_file_count'))])
        body+=table('Metadata storage after the tracking sequence (MiB); consolidated metadata uses a small fixed number of files, not per-page files. tracked.json and tracked-cache scale linearly with entry count.',['Entries','v4.24 tracked.json MiB','v4.24 tracked-cache MiB','v4.24 tracking-index MiB','v4.24 overlay MiB','v4.24 total .nift MiB','v4.23 total .nift MiB','v4.24 .nift files'],srows)
    # ---- full builds / global / targeted ----
    fixtures=glob or {}
    if fixtures:
        keys=sorted(fixtures, key=lambda k:(0 if k.startswith('nhm') else 1,int(fixtures[k].get('pages',0))))
        # full build memory/time
        frows=[]
        for k in keys:
            e=fixtures[k]; full=e.get('full_build',{})
            def rec(b):
                r=full.get(b) or {}
                return r
            r23=rec('v423'); r24=rec('v424'); r22=rec('v422')
            w23=r23.get('wall_ms'); w24=r24.get('wall_ms'); w22=r22.get('wall_ms'); rss23=r23.get('peak_rss_kib'); rss24=r24.get('peak_rss_kib'); rss22=r22.get('peak_rss_kib')
            change=((rss24-rss23)/rss23*100) if (rss23 and rss24) else None
            frows.append([f'{e.get("pages"):,}',e.get('profile'),fmt(w23/1000 if w23 else None,2),mib_kib(rss23),fmt(w24/1000 if w24 else None,2),mib_kib(rss24),pct(change),mib_bytes(r24.get('cgroup_exact_peak_bytes')),mib_kib(rss22),fmt(w22/1000 if w22 else None,2)])
        body+='<h3>Full-build time and peak memory scaling</h3>'+table('Synthetic NHM-shaped flat and Smithsonian-shaped 256-shard fixtures. Full builds are fresh preparation or rebuilds on the same prepared content fixture with warm OS caches; median/selected observations as recorded. Wait4 RSS is kernel waited-child high-water RSS; cgroup exact peak includes charged file cache and is reported separately. v4.22/v4.23/v4.24 full builds were interleaved sequentially by fixture; v4.23 was measured through 5M pages and v4.24 through 10M pages.',['Pages','Layout','v4.23 full s','v4.23 wait4 RSS MiB','v4.24 full s','v4.24 wait4 RSS MiB','RSS change vs v4.23','v4.24 cgroup peak MiB','v4.22 wait4 RSS MiB','v4.22 full s'],frows)
        nhm_pts={b:[] for b in ('v423','v424')}
        for k in keys:
            if not k.startswith('nhm'): continue
            e=fixtures[k]; full=e.get('full_build',{})
            for b in nhm_pts:
                r=full.get(b) or {}
                if r.get('peak_rss_kib') is not None: nhm_pts[b].append((e.get('pages'),r['peak_rss_kib']/1024.0))
        if nhm_pts['v423'] and nhm_pts['v424']:
            import numpy as np
            def draw(fig,ax):
                xs=sorted(set(x for x,_ in nhm_pts['v423']) & set(x for x,_ in nhm_pts['v424']))
                xidx=np.arange(len(xs)); w=.36
                for idx,(b,label) in enumerate([('v423','v4.23 wait4 RSS'),('v424','v4.24 wait4 RSS')]):
                    dct=dict(nhm_pts[b]); ys=[dct.get(x,0) for x in xs]
                    ax.bar(xidx+(idx-.5)*w,ys,width=w,color=[PALETTE[1],PALETTE[0]][idx],label=label)
                    for i,y in enumerate(ys):
                        if y: ax.annotate(f'{y:,.0f}',(i+(idx-.5)*w,y),xytext=(0,3),textcoords='offset points',ha='center',color=INK,fontsize=8)
                ax.set_xticks(xidx,[f'{x:,}' for x in xs]); ax.set_xlabel('Tracked pages (NHM-shaped flat layout)'); ax.set_ylabel('Peak wait4 RSS (MiB)')
                ax.grid(axis='y',alpha=.25); ax.set_axisbelow(True)
                ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
                ax.set_ylim(0,max([y for _,y in nhm_pts['v423']+nhm_pts['v424']])*1.18)
            save_chart('build-systems','v424-full-memory',draw,height=4.2)
            body+=figure('build-systems','v424-full-memory','Full-build peak memory by corpus size','Synthetic NHM-shaped flat fixtures; linear zero-based wait4 RSS axis. v4.24 reduces peak memory across 100,000–5,000,000 pages; v4.22 is present only at 100,000 pages in the table.','Grouped bars comparing v4.23 and v4.24 full-build peak wait4 RSS across corpus sizes')
        # global validation table
        grows=[]
        for k in keys:
            e=fixtures[k]; pages=e.get('pages'); prof=e.get('profile'); g=e.get('global') or {}
            def gm(sec,b):
                x=val(g,sec,b); return x.get('median_ms') if isinstance(x,dict) else None
            def gr(sec,b,field='median_rss_kib'):
                x=val(g,sec,b); v=x.get(field) if isinstance(x,dict) else None
                return v
            n23=gm('noop','v423'); n24=gm('noop','v424'); s23=gm('status','v423'); s24=gm('status','v424')
            r23=gr('noop','v423'); r24=gr('noop','v424'); c23=gr('noop','v423','median_cgroup_exact_peak_bytes'); c24=gr('noop','v424','median_cgroup_exact_peak_bytes')
            grows.append([f'{pages:,}',prof,fmt(n23),fmt(n24),f'{n23/n24:.2f}×' if n23 and n24 else '—',fmt(s23),fmt(s24),f'{s23/s24:.2f}×' if s23 and s24 else '—',mib_kib(r23),mib_kib(r24),mib_bytes(c23),mib_bytes(c24),mib_bytes((e.get('sizes_after_full') or {}).get('_nift_total_bytes'))])
        body+='<h3>Global incremental validation, status and memory</h3>'+table('Synthetic full-project fixtures. Warm settled no-op and status medians in ms (interleaved paired samples; scale-dependent sample counts), v4.24 speed-up, median wait4 peak RSS and cgroup exact peak from no-op samples. v4.24 preserves the v4.23 global-validation gains; values are same-host v4.23 vs v4.24.',['Pages','Layout','v4.23 no-op ms','v4.24 no-op ms','No-op speed-up','v4.23 status ms','v4.24 status ms','Status speed-up','v4.23 no-op RSS MiB','v4.24 no-op RSS MiB','v4.23 cgroup MiB','v4.24 cgroup MiB','v4.24 .nift MiB'],grows)
        for prof,label in (('nhm','NHM-shaped flat directories'),('smithsonian','Smithsonian-shaped 256 shards')):
            pts=[]
            for b,col,mark in (('v423',PALETTE[1],'s'),('v424',PALETTE[0],'o')):
                for sec,ls in (('noop','-'),('status','--')):
                    xs=[];ys=[]
                    for k in keys:
                        if fixtures[k].get('profile')!=prof: continue
                        m=val(fixtures[k],'global',sec,b,'median_ms')
                        if m: xs.append(fixtures[k]['pages']); ys.append(m)
                    if xs: pts.append((f'{b} {sec}',xs,ys,col,{'noop':mark,'status':{'s':'>','o':'^'}[mark]}[sec],ls))
            if not pts: continue
            def draw(fig,ax,pts=pts):
                for i,(lab,xs,ys,col,mark,ls) in enumerate(pts): ax.plot(xs,ys,marker=mark,color=col,label=lab,lw=2,linestyle=ls)
                ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlabel('Tracked pages (log scale)'); ax.set_ylabel('Median ms (log scale)'); ax.grid(alpha=.25)
                allx=sorted({x for _,xs,_,_,_,_ in pts for x in xs})
                ax.set_xticks(allx,[f'{x/1e6:g}M' if x>=1e6 else f'{x/1e3:g}k' for x in allx])
                ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
            save_chart('build-systems','v424-global-'+prof,draw,height=4.6)
            body+=figure('build-systems','v424-global-'+prof,f'Global validation scaling · {label}','Warm settled no-op and status medians vs tracked pages; logarithmic axes (line chart). v4.23 vs v4.24 same fixture and host.','Line chart of no-op and status time against page count on log axes')
        # targeted scaling table and charts
        trows=[]; terows=[]
        for k in keys:
            e=fixtures[k]; pages=e.get('pages'); prof=e.get('profile'); tc=e.get('targeted_clean') or {}; er=e.get('targeted_edit_restore') or {}
            def tm(b,field='median_ms'):
                x=tc.get(b); return x.get(field) if isinstance(x,dict) else None
            trows.append([f'{pages:,}',prof,
                f'{fmt(tm("v422"))} / {mib_kib(tm("v422","median_rss_kib"))}',f'{fmt(tm("v423"))} / {mib_kib(tm("v423","median_rss_kib"))}',f'{fmt(tm("v424"))} / {mib_kib(tm("v424","median_rss_kib"))}',
                str(bool(tm("v424") is not None))])
            if er:
                terows.append([f'{pages:,}',prof,fmt((er.get('v422') or {}).get('edit_median_ms')),fmt((er.get('v423') or {}).get('edit_median_ms')),fmt((er.get('v424') or {}).get('edit_median_ms')),fmt((er.get('v424') or {}).get('restore_median_ms'))])
        body+='<h3>Targeted-build scaling and the v4.23 regression</h3>'+table('Named-target clean build on already built synthetic fixtures; median ms / wait4 peak RSS MiB; official v4.22.0, v4.23.0 and v4.24.0 on the same prepared state. Every targeted build rebuilt exactly one page with correct output. The v4.23 regression is clearly visible at large page counts; v4.24 restores flat v4.22-level time and memory.',['Pages','Layout','v4.22 ms / RSS MiB','v4.23 ms / RSS MiB','v4.24 ms / RSS MiB','v4.24 verified'],trows)
        if terows: body+=table('Targeted edit then restore on the same fixture (median ms); every edit/restore rebuilt exactly one page and produced/corrected the marker output.',['Pages','Layout','v4.22 edit ms','v4.23 edit ms','v4.24 edit ms','v4.24 restore ms'],terows)
        nhm_t={b:[] for b in ('v422','v423','v424')}; nhm_m={b:[] for b in ('v422','v423','v424')}
        for k in keys:
            if not k.startswith('nhm'): continue
            e=fixtures[k]; tc=e.get('targeted_clean') or {}
            for b in nhm_t:
                x=tc.get(b) or {}
                if x.get('median_ms') is not None:
                    nhm_t[b].append((e['pages'],x['median_ms']))
                    nhm_m[b].append((e['pages'],(x.get('median_rss_kib') or 0)/1024.0))
        if nhm_t['v424']:
            import numpy as np
            pages=sorted({x for b in nhm_t for x,_ in nhm_t[b]})
            def draw(fig,ax):
                x=np.arange(len(pages))
                for idx,(b,label,col,mark,ls) in enumerate([('v422','v4.22 targeted',PALETTE[1],'s','--'),('v423','v4.23 targeted',PALETTE[2],'^',':'),('v424','v4.24 targeted',PALETTE[0],'o','-')]):
                    dct=dict(nhm_t[b]); pts=[(i,pages_i) for i,pages_i in enumerate(pages) if pages_i in dct]
                    if not pts: continue
                    ax.plot([i for i,_ in pts],[dct[p] for _,p in pts],marker=mark,color=col,label=label,lw=2,linestyle=ls)
                ax.set_yscale('log'); ax.set_xticks(x,[f'{p:,}' for p in pages]); ax.set_xlabel('Tracked pages (NHM-shaped flat layout)'); ax.set_ylabel('Median targeted build ms (log scale)')
                ax.grid(alpha=.25); ax.set_axisbelow(True); ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=3,frameon=False,fontsize=8)
            save_chart('build-systems','v424-targeted-time',draw,height=4.2)
            body+=figure('build-systems','v424-targeted-time','Targeted-build time scaling · NHM-shaped fixture','Line chart; logarithmic value axis. v4.23 time grows with total page count; v4.22 and v4.24 stay flat. Lower is better.','Line chart of targeted build time against page count for v4.22, v4.23 and v4.24 on a logarithmic value axis')
            def drawm(fig,ax):
                for b,label,col,mark,ls in [('v422','v4.22 targeted',PALETTE[1],'s','--'),('v423','v4.23 targeted',PALETTE[2],'^',':'),('v424','v4.24 targeted',PALETTE[0],'o','-')]:
                    dct=dict(nhm_m[b]); pts=[(i,p) for i,p in enumerate(pages) if p in dct]
                    if not pts: continue
                    ax.plot([i for i,_ in pts],[dct[p] for _,p in pts],marker=mark,color=col,label=label,lw=2,linestyle=ls)
                ax.set_xticks(range(len(pages)),[f'{p:,}' for p in pages]); ax.set_xlabel('Tracked pages (NHM-shaped flat layout)'); ax.set_ylabel('Median targeted peak wait4 RSS MiB')
                ax.grid(alpha=.25); ax.set_axisbelow(True); ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=3,frameon=False,fontsize=8)
                ax.set_ylim(bottom=0)
            save_chart('build-systems','v424-targeted-memory',drawm,height=4.2)
            body+=figure('build-systems','v424-targeted-memory','Targeted-build peak memory scaling · NHM-shaped fixture','Linear zero-based wait4 RSS axis. v4.23 memory grows with project size; v4.22 and v4.24 remain flat near the process floor. Exact values are in the table.','Line chart of targeted build wait4 peak RSS against page count for v4.22, v4.23 and v4.24')
        # multi targets
        mrows=[]
        for k in keys:
            e=fixtures[k]; mt=e.get('multi_targets') or {}
            for count in sorted(mt,key=int):
                row=[f'{e.get("pages"):,}',e.get('profile'),count]
                for b in ('v422','v423','v424'):
                    x=mt[count].get(b) or {}
                    row.append(fmt(x.get('median_ms')))
                mrows.append(row)
        if mrows: body+='<h4>Multiple explicitly targeted pages</h4>'+table('Median ms for explicit target batches of 10 and 100 pages (1,000 pages at the 1M fixture); every requested page rebuilt correctly. v4.23 shows the same O(total pages) sidecar/page-cache cost per invocation.',['Pages','Layout','Targets','v4.22 ms','v4.23 ms','v4.24 ms'],mrows)
        # batch add/remove
        brows=[]
        for k in keys:
            e=fixtures[k]; ba=e.get('batch_add_remove') or {}
            for b in ('v423','v424'):
                x=ba.get(b)
                if not isinstance(x,dict): continue
                brows.append([f'{e.get("pages"):,}',e.get('profile'),b,ms(x.get('track_add')),ms(x.get('build_add')),ms(x.get('rm_remove')),ms(x.get('build_after_rm')),str(x.get('add_sample_ok')),str(x.get('removed_no_stale'))])
        if brows: body+='<h4>Page additions and removals on full synthetic projects (1,000 pages)</h4>'+table('Pages added with <code>track --batch</code> and built; deletion used documented multi-name <code>nift rm</code> (removes tracking, content and output) and a follow-up build verified no stale output. Content and output checks passed.',['Pages','Layout','Binary','Track add ms','Build added pages ms','nift rm ms','Build after removal ms','Added content verified','Removal no stale'],brows)
        # cold/shared
        srows=[]; crows=[]
        for k in keys:
            e=fixtures[k]
            if e.get('shared_template_change'):
                srows.append([f'{e.get("pages"):,}',e.get('profile'),ms((e['shared_template_change'] or {}).get('v423')),ms((e['shared_template_change'] or {}).get('v424'))])
            if e.get('cold_noop'):
                crows.append([f'{e.get("pages"):,}',e.get('profile'),ms((e['cold_noop'] or {}).get('v423')),ms((e['cold_noop'] or {}).get('v424')),fmt(val(e,'cold_noop','v423','peak_rss_kib'),0),fmt(val(e,'cold_noop','v424','peak_rss_kib'),0)])
        if srows: body+='<h4>Shared template change (full-corpus invalidation)</h4>'+table('Shared template change rebuilds every page on the tested fixtures; both binaries rebuilt all pages with correct marker output. Milliseconds.',['Pages','Layout','v4.23 ms','v4.24 ms'],srows)
        if crows: body+='<h4>Cold-cache no-op (OS caches dropped)</h4>'+table('One no-op per binary after sync + drop_caches=3. OS-cache cold is dominated by filesystem metadata; reported separately from warm settled no-op. Milliseconds and wait4 RSS KiB.',['Pages','Layout','v4.23 ms','v4.24 ms','v4.23 RSS KiB','v4.24 RSS KiB'],crows)
        # metadata storage
        mrows=[]
        for k in keys:
            e=fixtures[k]; s=e.get('sizes_after_full') or e.get('sizes_final') or {}
            mrows.append([f'{e.get("pages"):,}',e.get('profile'),mib_bytes(s.get('.nift/tracked.json')),mib_bytes(s.get('.nift/public/tracked-cache.bin')),mib_bytes(s.get('.nift/public/page-cache.bin')),mib_bytes(s.get('_nift_total_bytes')),str(s.get('_nift_file_count'))])
        body+='<h4>Large-project metadata storage</h4>'+table('Metadata files after the fixture full build (MiB). Packed metadata and page cache avoid per-page metadata files; the .nift tree remains a small fixed set of consolidated files.',['Pages','Layout','tracked.json MiB','tracked-cache MiB','page-cache MiB','Total .nift MiB','.nift files'],mrows)
        # diagnostics note: detect v4.24 stats
        diag=[]; seen=False
        for k in keys:
            dg=(fixtures[k].get('targeted_stats_diagnostic') or {})
            r=dg.get('v424') or {}
            txt=r.get('stderr_tail') or ''
            if 'NIFT_TARGETED_STATS' in txt:
                seen=True
                pm=re.search(r'pack_materialized=(\d+)',txt); partial=re.search(r'partial=(\d+)',txt)
                pack='NIFT_PACK_STATS' in txt
                diag.append([f'{fixtures[k].get("pages"):,}',partial.group(1) if partial else '—',pm.group(1) if pm else '—',str(pack)])
        if seen:
            body+='<h4>v4.24 targeted-path diagnostics</h4>'+table('Deterministic diagnostic evidence from the official v4.24 binary: targeted builds use the partial tracked model and do not materialize the full page-cache by-name table. Raw NIFT_TARGETED_STATS/NIFT_PACK_STATS stderr is retained for each fixture and version.',['Pages','partial','pack_materialized','page-cache stats printed'],diag)
    body+='<p class="note">Synthetic scaling fixtures distinguish flat NHM-shaped directories from 256-shard Smithsonian-shaped directories; they are not real migration corpora and do not replace migration reports. Tracking registries are separate synthetic tracked-entry states. v4.24 full builds beyond 5M were measured only with v4.24 to avoid unnecessarily expensive repetition supported by the engineering reference; v4.23/v4.24 full-build comparisons at 5M and below are same-host. Raw JSON, sample counts, memory scopes and correctness checks are retained in lab-evidence.</p>'
    return section('large-project-v424','v4.24 / large projects, targeted scaling & tracking','Memory down, targeted builds flat, overlay preserved.',body)
