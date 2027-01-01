#!/usr/bin/env python3
"""Render v4.24 benchmark sections (template VM, incremental modes, cancellation, targeted website)."""
from render_v424_common import *
import json, math

def get(d,*ks):
    cur=d
    for k in ks:
        if not isinstance(cur,dict): return None
        cur=cur.get(k)
    return cur

def rss_mib_kib(d): return mib_from_kib(d)

def render_template_vm():
    f=DATA/'v424-template-vm.json'
    if not f.exists(): print('missing',f); return ''
    d=json.loads(f.read_text()); meta=d['meta']; museum=d.get('museum',{}); workloads=d.get('workloads',{}); inc=d.get('museum_incremental',{}); cross=d.get('crossover',[]); sem=d.get('config_semantics',[])
    hist={}
    if (DATA/'v423-template-vm.json').exists(): hist=json.loads((DATA/'v423-template-vm.json').read_text()).get('museum',{})
    body=f'<p>Nift v4.24.0 preserves the project-level <code>template-engine</code> contract (<code>legacy</code> default, <code>vm</code> with pre-execution fallback, <code>vm-strict</code>). The official Linux binary (<code>{esc(meta["binary_sha256"][:16])}…</code>, source <code>{esc(meta["source_revision"][:12])}…</code>) was measured on one dedicated Sydney <code>g6-dedicated-8</code> Linode (8 dedicated vCPUs / 16 GiB RAM, AMD EPYC 7713). Each run recorded its explicit project configuration; legacy and VM outputs were compared byte-for-byte. v4.23 legacy/VM values are retained as historical context from a different shared-CPU host and are not a controlled cross-version ratio.</p>'
    names=[]
    for k,v in museum.items():
        l=v['runs'].get('legacy',{}); vm=v['runs'].get('vm',{})
        lw=(l.get('wall_ms') or {}).get('median'); vw=(vm.get('wall_ms') or {}).get('median')
        if lw and vw: names.append((k.replace('museum_','').replace('_',' '),lw/1000,vw/1000))
    if names:
        def draw(fig,ax):
            import numpy as np
            labels=[x[0] for x in names]; y=np.arange(len(labels)); h=.34
            ax.barh(y-h/2,[x[1] for x in names],height=h,color=PALETTE[1],label='Legacy (template-engine: legacy)')
            ax.barh(y+h/2,[x[2] for x in names],height=h,color=PALETTE[0],label='VM (template-engine: vm)')
            for i,x in enumerate(names):
                ax.annotate(f'{x[1]:.2f}s',(x[1],i-h/2),xytext=(4,0),textcoords='offset points',va='center',color=INK,fontsize=8)
                ax.annotate(f'{x[2]:.2f}s',(x[2],i+h/2),xytext=(4,0),textcoords='offset points',va='center',color=INK,fontsize=8)
            xmax=max(max(x[1],x[2]) for x in names)*1.34
            ax.set_yticks(y,labels); ax.invert_yaxis(); ax.set_xlim(left=0,right=xmax)
            ax.set_xlabel('Median full-build time (seconds)'); ax.grid(axis='x',alpha=.25); ax.set_axisbelow(True)
            fig.subplots_adjust(left=.18)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
        save_chart('template-engines','v424-vm-museum',draw)
    rows=[]
    for k,v in museum.items():
        l=v['runs'].get('legacy',{}); vm=v['runs'].get('vm',{}); adm=vm.get('admission') or {}
        h=hist.get(k,{}).get('runs',{})
        rows.append([k.replace('museum_','').replace('_',' '),f'{v["pages"]:,}',
            fmt((h.get('legacy',{}).get('wall_ms') or {}).get('median')),fmt((h.get('vm',{}).get('wall_ms') or {}).get('median')),
            fmt((l.get('wall_ms') or {}).get('median')),fmt(mib_from_kib((l.get('rss_kib') or {}).get('median'))),
            fmt((vm.get('wall_ms') or {}).get('median')),fmt(mib_from_kib((vm.get('rss_kib') or {}).get('median'))),
            pct(v.get('change_pct')),f'{adm.get("vm_pages",0):,}/{adm.get("records",0):,}',f'{adm.get("fallback_pages",0):,}',str(v.get('output_equal_legacy_vm'))])
    if rows:
        body+=figure('template-engines','v424-vm-museum','Museum templates at 50,000 pages','v4.24 legacy vs VM full builds from project-level template-engine configuration; lower is better. v4.23 historical values use a different host and remain separated.','Grouped horizontal bars comparing v4.24 legacy and VM full-build seconds for six museum templates')
        body+=table('Representative museum templates, 50,000 pages; median full-build ms and wait4 peak RSS MiB; v4.23 historical values from a different host; v4.24 admission from NIFT_TEMPLATE_STATS',['Template','Pages','v4.23 legacy ms (historical)','v4.23 VM ms (historical)','v4.24 legacy ms','v4.24 legacy RSS MiB','v4.24 VM ms','v4.24 VM RSS MiB','v4.24 change','v4.24 VM admitted pages','Fallback pages','Output equal'],rows)
    wl=[]
    for k,v in workloads.items():
        l=v['runs'].get('legacy',{}); vm=v['runs'].get('vm',{}); adm=vm.get('admission') or {}
        lw=(l.get('wall_ms') or {}).get('median'); vw=(vm.get('wall_ms') or {}).get('median')
        if vw is None: wl.append([k.replace('_',' '),f'{v["pages"]:,}',fmt(lw),'refused/error','—','—','—','—','—'])
        else: wl.append([k.replace('_',' '),f'{v["pages"]:,}',fmt(lw),fmt(vw),pct(v.get('change_pct')),fmt(mib_from_kib((l.get('rss_kib') or {}).get('median'))),fmt(mib_from_kib((vm.get('rss_kib') or {}).get('median'))),f'{adm.get("vm_pages",0):,}/{adm.get("records",0):,}',str(v.get('output_equal_legacy_vm'))])
    if wl:
        body+='<h3>Controlled template workloads</h3>'+table('Small, synthetic and content-shape workloads; median wall ms and wait4 peak RSS MiB; v4.24 config template-engine legacy vs vm; admission from NIFT_TEMPLATE_STATS',['Workload','Pages','Legacy ms','VM ms','Change','Legacy RSS MiB','VM RSS MiB','VM admitted/records','Output equal'],wl)
        reasons={}
        for src in list(workloads.values())+list(museum.values()):
            for r,c in ((src['runs'].get('vm',{}).get('admission') or {}).get('reasons') or {}).items(): reasons[r]=reasons.get(r,0)+c
        if reasons: body+='<p>Observed refusal/fallback reasons across measured workloads: '+esc('; '.join(f'{k}: {v}' for k,v in sorted(reasons.items(),key=lambda x:-x[1])[:8]))+'. Unsupported templates under config <code>vm</code> fall back before VM execution; content-heavy pages remain much slower under the VM, so legacy remains the default.</p>'
    if inc:
        irows=[]
        for k,v in inc.items():
            lm=v['modes']['legacy']; vm=v['modes']['vm']
            irows.append([k.replace('museum_','').replace('_incremental','').replace('_',' '),f'{v["pages"]:,}',
                fmt(lm.get('full_ms')),fmt(mib_from_kib(lm.get('full_rss_kib'))),fmt(lm.get('incremental_ms')),fmt(lm.get('targeted_ms')),fmt(lm.get('shared_template_ms')),
                fmt(vm.get('full_ms')),fmt(mib_from_kib(vm.get('full_rss_kib'))),fmt(vm.get('incremental_ms')),fmt(vm.get('targeted_ms')),fmt(vm.get('shared_template_ms')),
                str(v.get('output_equal') and v.get('shared_template_output_equal'))])
        body+='<h3>Incremental, targeted and shared-template behaviour</h3>'+table('Museum templates: median full, one-page incremental, targeted and shared-template change builds (ms) and full-build wait4 RSS (MiB) under project-level template-engine legacy vs vm',['Template','Pages','Legacy full ms','Legacy full RSS MiB','Legacy inc. ms','Legacy target ms','Legacy shared ms','VM full ms','VM full RSS MiB','VM inc. ms','VM target ms','VM shared ms','Output equal'],irows)
    if cross:
        valid=[r for r in cross if r.get('legacy_ms') and r.get('vm_ms')]
        def draw(fig,ax):
            xs=[r['pages'] for r in valid]; ax.plot(xs,[r['legacy_ms'] for r in valid],marker='s',color=PALETTE[1],label='Legacy (config)',lw=2)
            ax.plot(xs,[r['vm_ms'] for r in valid],marker='o',color=PALETTE[0],label='VM (config)',lw=2)
            ax.set_xscale('log'); ax.set_xticks(xs,[f'{x:,}' for x in xs]); ax.set_xlabel('Corpus pages (log scale)'); ax.set_ylabel('Median full-build time (ms)')
            ax.grid(alpha=.25); ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False)
        save_chart('template-engines','v424-vm-crossover',draw,height=4.2)
        body+='<h3>Where does the VM start to pay off?</h3><p>The crossover is workload-dependent rather than a fixed page count: content-heavy pages compile large page bodies and can be much slower, while admitted template/dependency work can benefit. These results compare explicit config values on one official v4.24.0 host.</p>'
        body+=figure('template-engines','v424-vm-crossover','Repeated-template corpus scaling','Admitted template family with injected context, conditionals and loops. Logarithmic corpus axis, linear millisecond axis; 2–3 samples per point.','Line chart of legacy and VM build time across corpus sizes')
        body+=table('Crossover observations (median ms; 3 samples up to 1,000 pages, 2 samples above)',['Pages','Legacy ms','VM ms','Change','Output equal'],[[f'{r["pages"]:,}',fmt(r['legacy_ms']),fmt(r['vm_ms']),pct(r.get('change_pct')),str(r.get('output_equal'))] for r in cross])
    if sem:
        body+='<h3>Verified project-level <code>template-engine</code> and environment precedence</h3>'+table('Behaviour verified against the official v4.24.0 binary; environment NIFT_VM_TEMPLATES overrides project config. Unknown configuration values produce diagnostics.',['Case','Config template-engine','Environment','Unadmitted template','Exit code','VM pages','Fallback pages','Output exists/marker','Observed'],[[esc(x.get('name')),esc(x.get('config_template_engine') or '(unset)'),esc(x.get('env_NIFT_VM_TEMPLATES') or '(unset)'),str(x.get('unadmitted_template')),esc(x.get('exit_code')),esc(x.get('vm_pages')),esc(x.get('fallback_pages')),f"{x.get('output_exists')}/{x.get('has_marker')}",esc(x.get('expectation'))] for x in sem])
    body+='<p class="note">Measurement boundary: full builds clear generated output and derived metadata before each timed run; OS caches remain warm, so this is not a machine-cold claim. VM compile/execute counters come from <code>NIFT_TEMPLATE_STATS</code>. Raw per-run samples, admission records and output digests are retained in lab-evidence. Legacy remains the default and the VM remains opt-in.</p>'
    return section('template-vm-v424','v4.24 / project template-engine and VM','Legacy and VM preserved across the v4.24 maintenance release.',body)

def render_incremental():
    f=DATA/'v424-incremental.json'
    if not f.exists(): print('missing',f); return ''
    d=json.loads(f.read_text()); local=d.get('local',{}); local423=d.get('local_v423',{}); local422=d.get('local_v422',{}); alias=d.get('hybrid_exp_alias',{}); combined=d.get('combined',[]); inter=d.get('interrupted',{}); rep=d.get('repeated_cycles',[]); shared=d.get('shared_data_website')
    scenarios=['no_changes','one_page_changed','ten_pages_changed','hundred_pages_changed','shared_template_changed','shared_data_changed','mtime_changed_same_content','content_changed_same_mtime','same_tick_edit','new_page_added','page_removed','page_renamed','dependency_added','dependency_removed','project_copied_directory','missing_metadata_recovery','corrupt_metadata_recovery','git_checkout_no_cache','git_checkout_with_cache']
    modes=['modified','hash','hybrid']
    body='<p>All three supported incremental modes were measured against the official v4.24.0 binary on one dedicated Sydney <code>g6-dedicated-8</code> Linode (8 dedicated vCPUs / 16 GiB, AMD EPYC 7713) with 10,000-page projects. <code>hybrid-exp</code> remains a compatibility alias for the standard metadata-filtered hybrid implementation, not a fourth algorithm; v4.22 original hybrid and experimental hybrid-exp are measured separately as historical baselines on the same fixture and host. Each scenario starts from a full build of the same fixture; correctness compares the resulting output tree against an independent clean build. Cross-machine relocation established in the retained v4.23 campaign was not rerun; v4.24 repeats repository-copy, git-checkout and missing/corrupt metadata scenarios locally.</p>'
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
    body+='<h3>Local scenarios (10,000 pages)</h3>'+table('Median incremental build time and rebuilt-page count for v4.24 supported modes; stale warning marks the documented modified-mode mtime contract boundary, not an accepted passing gate. Repeated scenarios use three samples (100-page batch two); structural/recovery/git scenarios use one or two samples as recorded in raw evidence.',['Scenario','modified','hash','hybrid'],rows)
    # same-host three-version comparison
    hrows=[]
    for sc in ['no_changes','one_page_changed','ten_pages_changed','hundred_pages_changed','shared_template_changed','shared_data_changed','mtime_changed_same_content','content_changed_same_mtime','new_page_added','page_removed','project_copied_directory','missing_metadata_recovery']:
        r=[sc.replace('_',' ')]
        for mode,src in [('modified',local422),('hash',local422),('hybrid',local422),('modified',local423),('hash',local423),('hybrid',local423),('modified',local),('hash',local),('hybrid',local)]:
            e=src.get(mode,{}).get(sc)
            r.append('—' if not e else f'{fmt(e.get("median_ms"))} ms / {",".join(str(x) for x in (e.get("built_counts") or []))}')
        hrows.append(r)
    body+='<h3>Direct same-host v4.22 / v4.23 / v4.24 comparison</h3><p>v4.22 original <code>hybrid</code> and experimental <code>hybrid-exp</code> are historical; v4.23 and v4.24 <code>hybrid</code> use the promoted metadata-filtered implementation. The v4.22 hybrid-exp column is not a v4.23/v4.24 algorithm. Cells show median ms / rebuilt pages.</p>'+table('Same-host, same-fixture comparison (10,000 pages); v4.22, v4.23 and v4.24 official binaries measured on the same dedicated host and fixture.',['Scenario','v4.22 modified','v4.22 hash','v4.22 hybrid','v4.23 modified','v4.23 hash','v4.23 hybrid','v4.24 modified','v4.24 hash','v4.24 hybrid'],hrows)
    if rep:
        rr=[]
        for row in rep:
            built='/'.join(str(x) for x in row.get('built', []))
            rr.append([row['mode'],str(row.get('cycles')),fmt(row.get('median_ms')),fmt(row.get('min_ms')),fmt(row.get('max_ms')),built,str(row.get('output_equal_reference'))])
        body+='<h3>Repeated incremental build cycles</h3>'+table('Ten consecutive real single-page edit-and-build cycles per mode starting from a fully built 10,000-page fixture; every cycle must rebuild exactly one page and produce correct output; final output matches a clean rebuild.',['Mode','Cycles','Median ms','Min ms','Max ms','Built per cycle','Output equal reference'],rr)
    if alias:
        arows=[]
        for sc,e in alias.items():
            hy=local.get('hybrid',{}).get(sc,{})
            arows.append([sc.replace('_',' '),fmt(hy.get('median_ms')),','.join(str(x) for x in (hy.get('built_counts') or [])),str(hy.get('output_equal_reference')),fmt(e.get('median_ms')),','.join(str(x) for x in (e.get('built_counts') or [])),str(e.get('output_equal_reference'))])
        body+='<h3><code>hybrid-exp</code> compatibility alias</h3>'+table('v4.24 hybrid-exp uses the same metadata-filtered implementation as hybrid; built counts and output equality match. Timing differences are single-sample noise. Do not treat as a competing algorithm.',['Scenario','hybrid ms','hybrid rebuilt','hybrid output equal','hybrid-exp alias ms','alias rebuilt','alias output equal'],arows)
    srows=[]
    for sc in ['mtime_changed_same_content','content_changed_same_mtime','same_tick_edit','shared_template_changed','shared_data_changed','project_copied_directory','git_checkout_with_cache']:
        for mode in ('hash','hybrid'):
            e=local.get(mode,{}).get(sc); hs=(e or {}).get('hybrid_stats')
            if hs: srows.append([sc.replace('_',' '),mode,f'{hs["hashes"]:,}',f'{hs["metadata_refreshes"]:,}',f'{hs["metadata_bytes"]:,}'])
    if srows: body+=table('Hash and metadata-refresh counters for selected v4.24 scenarios (first sample; raw per-sample counters retained). Metadata-filtered hybrid falls back to content hashing when metadata mismatches, timestamps differ, metadata is absent or invalid, and for directory dependencies; a verified hash lets it refresh metadata without rewriting unchanged output.',['Scenario','Mode','Hashes','Metadata refreshes','Metadata bytes'],srows)
    if inter:
        body+='<h3>Interrupted build recovery (SIGKILL during shared-template rebuild)</h3>'+table('Shared-template rebuild interrupted with SIGKILL, then recovered by a normal nift build without clearing caches; recovered output compared with a clean full build',['Mode','Killed mid-build','Recovery median ms','Recovery wait4 RSS KiB','Recovery cgroup peak bytes','Output equal reference'],[[m,str(v.get('killed_mid_build')),fmt(v.get('recovery_wall_ms')),fmt(v.get('recovery_rss_kib'),0),fmt(v.get('recovery_cgroup_exact_peak_bytes'),0),str(v.get('output_equal_reference'))] for m,v in inter.items()])
    if combined:
        body+='<h3>Combined renderer × incremental-mode matrix</h3><p>Each cell is a separate 1,000-page fixture; three measured repeats; project-level <code>template-engine</code> config legacy vs vm and supported v4.24 incremental modes. Output trees were compared across all six combinations.</p>'
        crows=[]
        for r in combined:
            crows.append([r['incremental_mode'],r['renderer'],fmt(r['full_ms']),fmt(r['full_rss_kib'],0),fmt(r['noop_ms']),fmt(r['one_page_ms']),fmt(r['targeted_ms']),fmt(r['shared_template_ms']),','.join(map(str,r.get('shared_template_built',[]))),str(r.get('output_equal'))])
        body+=table('Renderer × incremental-mode matrix, 1,000 pages; medians of three repeats; full RSS is wait4 KiB',['Incremental mode','Template engine','Full ms','Full RSS KiB','No-op ms','One page ms','Targeted ms','Shared template ms','Shared rebuilt','Output equal'],crows)
        def draw(fig,ax):
            valid=[r for r in combined if r['renderer'] in ('default','vm')]
            labels=[f'{r["incremental_mode"]}\n{r["renderer"]}' for r in valid]
            x=range(len(valid)); ax.bar([i-.18 for i in x],[r['full_ms'] for r in valid],width=.36,color=PALETTE[0],label='Full build')
            ax.bar([i+.18 for i in x],[r['shared_template_ms'] for r in valid],width=.36,color=PALETTE[2],label='Shared-template incremental')
            ax.set_xticks(list(x),labels); ax.set_ylabel('Median ms'); ax.grid(axis='y',alpha=.25); ax.set_axisbelow(True)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
        save_chart('website-generator','v424-combined',draw,height=4.2)
        body+=figure('website-generator','v424-combined','Renderer and incremental-mode interaction','Median full and shared-template incremental time; project-level template-engine legacy vs vm; v4.24 modified, hash and hybrid.','Grouped bars for full and shared-template incremental time across renderer and incremental-mode combinations')
    if shared and shared.get('cases'):
        body+='<h3>Website shared-data change supplement</h3>'
        rows=[]
        for c in shared['cases']:
            rows.append([f'{c["pages"]:,}',fmt(c['wall_ms']['median']),f'{c["wall_ms"]["min"]:,.1f}–{c["wall_ms"]["max"]:,.1f}',fmt((c.get('peak_rss_kib') or {}).get('median'),0),fmt(((c.get('cgroup_exact_peak_bytes') or {}).get('median') or 0)/1048576),str(c.get('full_reference_equal'))])
        body+=table('Nift documentation-fixture shared JSON data change (every page invalidated); profile shared-data tagline changed and rebuilt incrementally, then compared with a full rebuild',['Pages','Median ms','Min–max ms','Wait4 RSS KiB','Cgroup peak MiB','Output equals full rebuild'],rows)
    body+='<p class="note">Single observations are used for some structural/recovery/git cells as shown in raw data; repeated timing cells state their sample count. The <code>modified</code> result for timestamp-preserving content changes is intentionally reported as a stale-output contract boundary. Raw per-sample data, isolated output hashes and v4.22/v4.23 same-host baselines are retained in lab-evidence.</p>'
    return section('incremental-modes-v424','v4.24 / incremental modes & same-host continuity','Three supported modes, v4.22–v4.24 comparison.',body)

def render_cancellation():
    f=DATA/'v424-cancellation.json'
    if not f.exists(): print('missing',f); return ''
    d=json.loads(f.read_text()); fixtures=d.get('fixtures',{})
    body='<p>New in v4.24: the first Ctrl-C/SIGINT/SIGTERM during an ordinary Linux build requests cooperative cancellation. Nift stops scheduling pages, commits completed output and metadata, records unfinished pages as pending in <code>.nift/failed.json</code>, removes the unfinished marker and lock, and exits 130/143; an ordinary <code>nift build</code> resumes only the remaining pages. Measurements below use official v4.24.0 on a dedicated Sydney <code>g6-dedicated-8</code> Linode with prepared NHM-style content fixtures (100,000 and 1,000,000 pages), <code>NIFT_INFO_PACK_THRESHOLD=20000</code>, legacy renderer and modified mode. Each cancellation point is compared with the uninterrupted full build and a byte-for-byte output digest of all files.</p>'
    rows=[]; chart_data={}
    for key in sorted(fixtures, key=lambda k: fixtures[k].get('pages',0)):
        f=fixtures[key]; pages=f.get('pages'); full=f.get('uninterrupted_full') or {}; full_ms=full.get('wall_ms')
        for pt in sorted(f.get('points',{}), key=lambda x: int(x.rstrip('%'))):
            e=f['points'][pt]; c=e.get('cancel') or {}; r=e.get('resume') or {}; noop=e.get('noop') or {}; tar=e.get('targeted') or {}; edit=e.get('incremental_edit') or {}
            combined=e.get('combined_ms')
            rows.append([f'{pages:,}',pt,secs(full_ms),fmt(c.get('signal_to_exit_ms')),fmt(e.get('pages_preserved'),0),fmt(e.get('pages_pending'),0),fmt(e.get('actual_rebuilt'),0),fmt(e.get('unnecessary_rebuilt'),0),
                secs(r.get('wall_ms')),fmt(mib_from_kib(r.get('peak_rss_kib'))),fmt(mib_from_bytes(r.get('cgroup_exact_peak_bytes'))),secs(combined),pct((combined-full_ms)/full_ms*100 if combined and full_ms else None),
                str(e.get('output_equal_reference')),fmt(noop.get('wall_ms')),fmt(tar.get('wall_ms')),str(e.get('incremental_edit_correct') and e.get('digest_after_restore_equal_reference'))])
            if r.get('wall_ms') is not None and full_ms:
                chart_data.setdefault(f'{pages:,} pages',{})[pt]=r['wall_ms']/full_ms*100.0
    if rows:
        body+='<h3>Graceful cancellation and resume</h3>'+table('Graceful SIGTERM cancellation at approximately 10%, 50% and 90% of the uninterrupted full-build baseline. Preserved/pending counts come from the structured cancellation summary and pending list; rebuilt is the resumed ordinary build; unnecessary_rebuilt = rebuilt − pending (zero required). Resume RSS is wait4 peak RSS and cgroup exact peak where measured; combined elapsed time is cancellation wall time plus resume wall time and is not guaranteed shorter than an uninterrupted full build. Subsequent checks run after resume: global no-op and named target build, plus one real content edit and restore verified against the reference digest.',['Pages','Cancel point','Full baseline s','Signal→exit ms','Preserved pages','Pending pages','Rebuilt pages','Unnecessary rebuilds','Resume s','Resume wait4 RSS MiB','Resume cgroup MiB','Combined s','Combined vs full','Output equals reference','Post-resume no-op ms','Post-resume targeted ms','Post-resume edit/restore correct'],rows)
    if chart_data:
        import numpy as np
        points=sorted({p for v in chart_data.values() for p in v}, key=lambda x: int(x.rstrip('%')))
        def draw(fig,ax):
            x=np.arange(len(points)); w=.36
            pgs=list(chart_data.items())
            for idx,(pages,vals) in enumerate(pgs):
                ys=[vals.get(pt,0) for pt in points]
                ax.bar(x+(idx-(len(pgs)-1)/2)*w,ys,width=w,color=PALETTE[idx%len(PALETTE)],label=pages)
                for i,y in enumerate(ys): ax.annotate(f'{y:.0f}%',(i+(idx-(len(pgs)-1)/2)*w,y),xytext=(0,3),textcoords='offset points',ha='center',color=INK,fontsize=8)
            ax.set_xticks(x,points); ax.set_ylabel('Resume duration as % of uninterrupted full build')
            ax.grid(axis='y',alpha=.25); ax.set_axisbelow(True)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=2,frameon=False,fontsize=8)
            ax.set_ylim(0,max(100,max(v for d0 in chart_data.values() for v in d0.values())*1.18))
        save_chart('website-generator','v424-cancel-resume',draw,height=4.2)
        body+=figure('website-generator','v424-cancel-resume','Resume time relative to an uninterrupted full build','Graceful cancellation points 10%, 50% and 90%; bars show resumed ordinary build duration as a percentage of the uninterrupted full-build baseline. Lower is better; combined cancellation plus resume includes cancellation and recovery work and is not guaranteed shorter than a full build.','Grouped bars of resume duration as a percentage of full-build time for 100,000 and 1,000,000 pages at three cancellation points')
    # fallback comparisons
    comp_rows=[]
    for key,f in fixtures.items():
        pages=f.get('pages')
        vc=f.get('v423_compare')
        if vc:
            comp_rows.append([f'{pages:,}','v4.23.0 SIGTERM fallback',secs((vc.get('base_full') or {}).get('wall_ms')),fmt((vc.get('cancel') or {}).get('signal_to_exit_ms')),str(vc.get('marker_exists_before_resume')),fmt(vc.get('rebuilt'),0),'—',secs((vc.get('recovery') or {}).get('wall_ms')),'—',esc(vc.get('note') or '')])
        sc=f.get('sigkill_compare')
        if sc:
            rec=sc.get('repair') or sc.get('recovery') or {}
            comp_rows.append([f'{pages:,}','v4.24.0 SIGKILL abrupt',secs((sc.get('base_full') or {}).get('wall_ms')),fmt((sc.get('cancel') or {}).get('signal_to_exit_ms')),str(sc.get('marker_exists_before_resume')),fmt(sc.get('rebuilt'),0),str(bool(sc.get('repair'))),secs(rec.get('wall_ms')),str(sc.get('output_equal_reference')),esc(sc.get('note') or '')])
    if comp_rows:
        body+='<h3>Graceful versus abrupt termination</h3>'+table('v4.23 lacked graceful cancellation: SIGTERM leaves .nift/.unfinished and the next ordinary build conservatively rebuilds all pages. v4.24 SIGKILL bypasses graceful cancellation and retains conservative recovery (automatic or --repair); the pending-page list is not preserved. These paths are distinct from graceful SIGTERM/SIGINT cancellation above.',['Pages','Case','Base full s','Signal→exit ms','Unfinished marker before recovery','Rebuilt pages','Needed --repair','Recovery s','Output equals reference','Behaviour'],comp_rows)
    body+='<p class="note">Combined cancellation plus resume time can be shorter or longer than an uninterrupted full build depending on cancellation point, in-flight work, disk/cache state and recovery consolidation; the contract demonstrated here is correct resumption of only the remaining work, not a guaranteed wall-time win. Graceful cancellation is not a substitute for conservative recovery after SIGKILL, OOM or power loss. No combined-time or latency claim is projected to 10,000,000 pages from these fixtures.</p>'
    return section('cancellation-v424','v4.24 / cancellation and resumable recovery','Cooperative cancellation preserves completed work.',body)

def render_targeted_website():
    f=DATA/'v424-targeted-publication.json'
    if not f.exists():
        raise SystemExit(f'v4.24 targeted-website report regeneration failed: missing bounded publication data {f}; no page was written.')
    try:
        d=json.loads(f.read_text()); web=d.get('website') or {}; fixtures=web.get('fixtures',{})
    except Exception as e:
        raise SystemExit(f'v4.24 targeted-website report regeneration failed: invalid bounded publication JSON: {e}; no page was written.')
    if not fixtures:
        raise SystemExit('v4.24 targeted-website report regeneration failed: bounded publication data is missing website fixture data; no page was written.')
    meta=d.get('meta',{})
    body='<p>Direct same-host comparison of official v4.22.0, v4.23.0 and v4.24.0 on identical website-generator minimal fixtures (100, 1,000 and 10,000 pages). Each version used its own built copy to avoid state-format interference; measurement order rotated across samples; five measured samples plus one warm-up per cell. All runs used the dedicated 4-vCPU/8-GiB host, all four vCPUs and <code>build-threads=-1</code>. Every targeted operation verified route/content correctness, unchanged unrelated output, and output equality with a full rebuild. Root-page targeting uses <code>nift build /</code>; multiple targets uses the root plus nine record pages.</p>'
    # Samples are retained per operation with the command path identifying the official version.
    import statistics
    rows=[]
    for pages in sorted(fixtures,key=int):
        entry=fixtures[pages]
        for op,job in entry.get('operations',{}).items():
            row=[f'{int(pages):,}',op.replace('_',' ')]
            for label,bin_glob in [('v4.22.0','nift-4.22.0'),('v4.23.0','nift-4.23.0'),('v4.24.0','/nift')]:
                ss=[s for s in job.get('samples',[]) if not s.get('warmup') and s.get('command') and (bin_glob in s['command'][0] if bin_glob!='/nift' else (s['command'][0].endswith('/nift') and '4.2' not in s['command'][0]))]
                if not ss: row.append('—'); continue
                ms=statistics.median(x['wall_ms'] for x in ss); rss=statistics.median((x.get('peak_rss_kib') or 0)/1024 for x in ss)
                row.append(f'{ms:,.2f} ms / {rss:,.1f} MiB')
            rows.append(row)
    body+=table('Identical website fixtures; median targeted wall time and median wait4 peak RSS across five measured samples per cell; all targeted builds rebuilt the named target(s) and matched a full rebuild.',['Pages','Operation','v4.22.0','v4.23.0','v4.24.0'],rows)
    # chart for 10,000 pages operations x three versions
    if '10000' in fixtures:
        entry=fixtures['10000']; ops=[('targeted_no_change_record','Record page'),('targeted_root','Root page /'),('multiple_targets_10','10 targets'),('targeted_after_content_change','After edit')]
        vals={}
        for label,bin_glob in [('v4.22.0','nift-4.22.0'),('v4.23.0','nift-4.23.0'),('v4.24.0','/nift')]:
            arr=[]
            for op,_ in ops:
                job=entry.get('operations',{}).get(op,{})
                ss=[s for s in job.get('samples',[]) if not s.get('warmup') and s.get('command') and (bin_glob in s['command'][0] if bin_glob!='/nift' else (s['command'][0].endswith('/nift') and '4.2' not in s['command'][0]))]
                arr.append(statistics.median(x['wall_ms'] for x in ss) if ss else 0)
            vals[label]=arr
        import numpy as np
        def draw(fig,ax):
            x=np.arange(len(ops)); w=.26
            for idx,(label,arr) in enumerate(vals.items()):
                ax.bar(x+(idx-1)*w,arr,width=w,color=[PALETTE[1],PALETTE[4],PALETTE[0]][idx],label=label)
                for i,y in enumerate(arr): ax.annotate(f'{y:.1f}',(i+(idx-1)*w,y),xytext=(0,3),textcoords='offset points',ha='center',color=INK,fontsize=7)
            ax.set_xticks(x,[o[1] for o in ops]); ax.set_ylabel('Median targeted build time (ms)'); ax.set_ylim(bottom=0)
            ax.grid(axis='y',alpha=.25); ax.set_axisbelow(True); ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncols=3,frameon=False,fontsize=8)
            ax.set_ylim(0,max(max(v) for v in vals.values())*1.18 if vals else 1)
        save_chart('website-generator','v424-targeted-website',draw,height=4.2)
        body+=figure('website-generator','v424-targeted-website','Targeted builds at 10,000 pages by operation','Median milliseconds; lower is better. All outputs and routes were validated against a full rebuild. Larger-scale NHM-shaped scaling is reported in the Build Systems large-project section.','Grouped bars comparing v4.22, v4.23 and v4.24 targeted website build times for record, root, ten-target and after-edit operations')
    body+='<p class="note">These small website fixtures do not exercise the packed page-cache path that produced the large v4.23 targeted-build regression; the large-project targeted scaling table (100,000–10,000,000 pages) shows that regression and the v4.24 correction clearly. Raw samples, binary hashes, output digests and per-version fixture copies are retained in lab-evidence.</p>'
    return section('targeted-v424','v4.24 / explicit target builds on website fixtures','v4.22 / v4.23 / v4.24 direct comparison.',body)

def main():
    parts={'template-engines':[],'website-generator':[],'build-systems':[]}
    t=render_template_vm()
    if t: parts['template-engines'].append(t)
    inc=render_incremental()
    if inc: parts['website-generator'].append(inc)
    can=render_cancellation()
    if can: parts['website-generator'].append(can)
    tw=render_targeted_website()
    if tw: parts['website-generator'].append(tw)
    try:
        import render_v424_large
        lg=render_v424_large.render()
        if lg: parts['build-systems'].append(lg)
    except ImportError:
        pass
    for slug,ps in parts.items():
        if ps: inject_page(slug,''.join(ps))
    print('v4.24 special sections rendered')
if __name__=='__main__': main()
