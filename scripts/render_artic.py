from __future__ import annotations
import argparse
import json
import statistics as st
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FAITHFUL = ROOT.parent / "nift-experiments" / "artic"
DEFAULT_AGENT = ROOT.parent / "nift-experiments" / "artic-agent"
ROUTE_COUNT = 166512
PINS = [
 ("Upstream", "artic.edu 0d436991 · v6.63"),
 ("Dataset", "api-data f013453f · VERSION 056b459a"),
 ("Nift", "v4.16.0 · 12f96ac5"),
 ("Host", "Linode g6-standard-4 · 4 vCPU / 8 GiB"),
 ("Snapshot", "13 December 2026 · public data"),
 ("Licence", "AGPL-3.0-or-later · per-record data notices"),
]
def load(p: Path):
 return json.loads(p.read_text())
def med(vals):
 return st.median(vals)
def secs(x):
 return f"{x:.1f} s"
def rss(x):
 return f"{x:.0f} MiB" if x is not None else "—"
def size(n):
 if n is None:
  return "—"
 if n >= 1_000_000_000:
  return f"{n / 1_000_000_000:.2f} GB"
 if n >= 1_000_000:
  return f"{n / 1_000_000:.1f} MB"
 return f"{n / 1000:.0f} KB"
def run_summary(runs, key="seconds", rss_key="peak_rss_mb"):
 runs = [r for r in runs if r.get("rc", 0) == 0 and r.get(key) is not None]
 vals = [r[key] for r in runs]
 rs = [r.get(rss_key) for r in runs if r.get(rss_key) is not None]
 return vals, rs
def main() -> int:
 ap = argparse.ArgumentParser()
 ap.add_argument("--faithful", default=str(DEFAULT_FAITHFUL))
 ap.add_argument("--agent", default=str(DEFAULT_AGENT))
 ap.add_argument("--out", default=str(ROOT / "content/sites/artic/data/report.json"))
 args = ap.parse_args()
 fa = Path(args.faithful)
 ag = Path(args.agent)
 bench = load(fa / "evidence/benchmarks/bench-results.json")
 runtime = load(fa / "evidence/benchmarks/runtime-results.json")
 lifecycle = load(fa / "evidence/benchmarks/host-lifecycle.json")
 vf = load(fa / "investigation/verification-report.json")
 va = load(ag / "investigation/verification-report.json")
 parity = load(fa / "evidence/baseline/parity-vs-faithful.json")
 parity_a = load(fa / "evidence/baseline/parity-vs-agent.json")
 maint_raw = load(fa / "evidence/maintenance/results.json")
 summary = load(fa / "investigation/route-inventory-summary.json")
 assert vf["verified_routes"] == va["verified_routes"] == ROUTE_COUNT
 assert vf["pages_with_issues"] == va["pages_with_issues"] == 0
 assert vf["comparison"]["metadata_mismatches"] == {}
 assert vf["img_tags_in_output"] == va["img_tags_in_output"] == 0
 assert parity["marker_missing_migration"] == 0 and parity_a["marker_missing_migration"] == 0
 bi = bench["implementations"]
 f, a = bi["artic"], bi["artic-agent"]
 fp_runs = f["full_pipeline_runs"]
 ap_runs = a["full_pipeline_runs"]
 fpv, fpr = run_summary(fp_runs)
 apv, apr = run_summary(ap_runs)
 def stage_row(name, fruns, aruns, note, with_range=False):
  fv, fr = run_summary(fruns)
  av, ar = run_summary(aruns)
  if with_range:
   fs = f"{med(fv):.1f} s ({min(fv):.1f}–{max(fv):.1f}) · {rss(med(fr) if fr else None)}"
   as_ = f"{med(av):.1f} s ({min(av):.1f}–{max(av):.1f}) · {rss(med(ar) if ar else None)}"
  else:
   fs = f"{med(fv):.1f} s · {rss(med(fr) if fr else None)}"
   as_ = f"{med(av):.1f} s · {rss(med(ar) if ar else None)}"
  return {"k": name, "f": fs, "a": as_, "n": note}
 builds = [
  {"k": "Full pipeline", "f": f"{med(fpv):.1f} s ({min(fpv):.1f}–{max(fpv):.1f}) · {rss(med(fpr) if fpr else None)}",
  "a": f"{med(apv):.1f} s ({min(apv):.1f}–{max(apv):.1f}) · {rss(med(apr) if apr else None)}",
  "n": "post-release v4.16.0 complete cold pipeline, n=1 each · peak RSS"},
  stage_row("Prepare + route registry", f["prepare_runs"], a["prepare_runs"], "post-release v4.16.0, n=1 each · peak RSS"),
  stage_row("Nift build --all", f["nift_full_runs"], a["nift_full_runs"], "post-release v4.16.0, n=1 each · peak RSS"),
  stage_row("Search indexes", f["search_index_runs"], a["search_index_runs"], "post-release v4.16.0, n=1 each · 166,251 records · peak RSS"),
]
 rr = bench.get("release_rebenchmark", {})
 if rr.get("comparison"):
  def refval(key, field):
   return rr["comparison"][key].get(field)
  builds.append({"k": "v4.15.0 reference build --all",
   "f": f"{refval('artic','v4_15_full_seconds'):.1f} s",
   "a": f"{refval('artic-agent','v4_15_full_seconds'):.1f} s",
   "n": "same prepared content; metadata equal; output bytes differ"})
 max_b = max(med(fpv), med(apv), med(run_summary(f["nift_full_runs"])[0]), med(run_summary(a["nift_full_runs"])[0]))
 def bar(label, v, cls):
  return {"l": label, "v": secs(v), "p": f"{100 * v / max_b:.1f}", "c": cls}
 bars = [
  bar("Full pipeline · faithful", med(fpv), "c-gilt"),
  bar("Full pipeline · agent", med(apv), "c-olive"),
  bar("Nift render · faithful", med(run_summary(f["nift_full_runs"])[0]), "c-gilt"),
  bar("Nift render · agent", med(run_summary(a["nift_full_runs"])[0]), "c-olive"),
 ]
 def scale_rows():
  fm = {r["routes"]: r for r in f["scaling"]}
  am = {r["routes"]: r for r in a["scaling"]}
  out = []
  for r in f["scaling"]:
   k = r["routes"]
   x, y = fm[k], am[k]
   out.append({"k": f"{k:,} routes", "f": f"{x['nift_build_all']['seconds']:.1f} s · {rss(x['nift_build_all']['peak_rss_mb'])}",
      "a": f"{y['nift_build_all']['seconds']:.1f} s · {rss(y['nift_build_all']['peak_rss_mb'])}"})
  return out
 scale = scale_rows()
 inc_labels = [("noop", "No-op build"), ("single_update", "One artwork edited"), ("batch10_update", "Ten artworks edited"), ("shared_template", "Shared head template edited")]
 incremental = []
 for key, label in inc_labels:
  ft, fr = run_summary(f["incremental_10k"][key])
  at, ar = run_summary(a["incremental_10k"][key])
  incremental.append({
   "k": label,
   "f": f"{med(ft):.1f} s · {rss(max(fr) if fr else None)}",
   "a": f"{med(at):.1f} s · {rss(max(ar) if ar else None)}",
   "n": "no output change" if key == "noop" else "affected output re-rendered",
  })
 probes = bench.get("full_size_incremental_probe", {})
 if probes and all(probes.get(n, {}).get("timeout") for n in ("artic", "artic-agent")):
  probe_note = "A full-size no-op probe hit a 300 s cap for both implementations and was terminated; the 36,385-route subset above is the honest incremental measurement."
 elif probes:
  probe_note = "Full-size no-op probe: " + "; ".join(
   f"{n} {secs(probes[n]['seconds'])}" if not probes[n].get("timeout") else f"{n} exceeded 300 s"
   for n in ("artic", "artic-agent") if n in probes) + "."
 else:
  probe_note = "The full-size incremental probe was timeout-bounded at 300 s."
 rload = runtime["load"]
 def ru(key):
  r = rload.get(key)
  if not r or r.get("requests_per_sec") is None:
   return "—"
  p99 = r.get("latency_p99_ms")
  rps = r["requests_per_sec"]
  rps_s = f"{rps:,.0f}" if rps >= 1000 else f"{rps:.1f}"
  dagger = "†" if r.get("socket_timeouts") else ""
  return f"{rps_s} req/s · " + (f"{p99:.0f} ms p99" if p99 is not None else "p99 n/a") + dagger
 runtime_rows = []
 for key, label in [("artwork", "Artwork detail"), ("artist", "Artist detail"), ("gallery", "Gallery detail"), ("exhibition", "Exhibition detail"), ("home", "Home"), ("collection", "Collection")]:
  runtime_rows.append({
   "k": label,
   "f": ru(f"faithful_static:{key}"), "a": ru(f"agent_static:{key}"),
   "l": ru(f"laravel:{key}"), "u": ru(f"laravel_uncached:{key}"),
  })
 runtime_rows.append({
  "k": "Artwork @ c100",
  "f": ru("faithful_static:artwork-c100"), "a": ru("agent_static:artwork-c100"),
  "l": ru("laravel:artwork-c100"), "u": "—",
 })
 fp = runtime.get("footprint", {})
 fp_rows = [
  {"k": "Nift binary", "v": size(runtime.get("deployment", {}).get("nift_binary_bytes"))},
  {"k": "Faithful HTML root", "v": size(fp.get("faithful_static", {}).get("public_bytes"))},
  {"k": "Agent HTML root", "v": size(fp.get("agent_static", {}).get("public_bytes"))},
  {"k": "Faithful assets", "v": size(fp.get("faithful_static", {}).get("assets_bytes"))},
  {"k": "Agent assets", "v": size(fp.get("agent_static", {}).get("assets_bytes"))},
  {"k": "Laravel vendor", "v": size(fp.get("baseline_laravel", {}).get("vendor_bytes"))},
  {"k": "Laravel database", "v": size(fp.get("baseline_laravel", {}).get("db_size_bytes"))},
  {"k": "Laravel runtime", "v": "nginx + PHP-FPM + PostgreSQL + adapter"},
 ]
 def cold_max(label):
  vals = []
  for s in runtime.get("cold_start_curl", {}).get(label, []):
   parts = s.split()
   if len(parts) >= 2 and parts[0] == "200":
    vals.append(float(parts[1]) * 1000)
  return max(vals) if vals else None
 cf, ca, cl = cold_max("faithful_static"), cold_max("agent_static"), cold_max("laravel")
 def fmtms(v):
  if v is None:
   return "—"
  return f"{v:.2f} ms" if v < 1 else f"{v:.0f} ms"
 rss_peak = runtime.get("process_rss_peak_mb", {})
 timeout_parts = []
 for tk, tv in rload.items():
  if tv.get("socket_timeouts"):
   timeout_parts.append(f"{tk.replace(':', ' ')} ({tv['socket_timeouts']} timeouts/{tv.get('wrk_requests_sample', '—')} wrk requests)")
 timeout_note = ("wrk socket timeouts occurred in: " + "; ".join(timeout_parts) + ". † marks lower-bound throughput; p99 is timeout-capped or unavailable." if timeout_parts else "No wrk socket timeouts were recorded.")
 rt_notes = [
  f"Cold artwork requests (three tries, all HTTP 200) peaked at {fmtms(cf)} for faithful static, {fmtms(ca)} for agent static and {fmtms(cl)} for Laravel.",
  "Peak sampled process RSS during the load campaign (0.25 s samples): " + ", ".join(f"{k} {rss(v)}" for k, v in rss_peak.items()) + ". These are separate persistent process pools, not a summed process-tree total.",
  timeout_note,
  "Static needs nginx only; Laravel needs PHP-FPM 8.5, PostgreSQL 18, the local adapter and an API cache. The adapter stands in for the production API and CDN.",
  "Throughput is host- and workload-specific: cached static hosting versus a local PHP/PostgreSQL stack on one 4-vCPU machine, not production artic.edu latency.",
  f"The Linode host ({lifecycle['type']}, instance {lifecycle['instance_id']}) ran {lifecycle['hours']} h at list ${lifecycle['list_price_usd_per_hour']}/h (≈US${lifecycle['projected_cost_usd']:.2f}); deletion was confirmed by HTTP 404 and an empty instance list.",
 ]
 compare = [
  {"k": "Canonical routes", "f": f"{ROUTE_COUNT:,}", "a": f"{ROUTE_COUNT:,}"},
  {"k": "Average HTML", "f": f"{vf['average_html_bytes']:,.0f} B", "a": f"{va['average_html_bytes']:,.0f} B"},
  {"k": "HTML bytes (avg × routes)", "f": size(round(vf['average_html_bytes'] * ROUTE_COUNT)), "a": size(round(va['average_html_bytes'] * ROUTE_COUNT))},
  {"k": "Search index", "f": size(max(r.get("bytes") or 0 for r in f["search_index_runs"])), "a": size(max(r.get("bytes") or 0 for r in a["search_index_runs"]))},
  {"k": "Assets", "f": "8 files · compiled upstream CSS/JS + notices", "a": "3 files · 5.8 KB CSS + 17 KB JS"},
  {"k": "Templates", "f": f"{len(list((fa / 'templates').rglob('*.html')))} HTML template files · upstream component model", "a": f"{len(list((ag / 'templates').rglob('*.html')))} HTML template files · one per family"},
  {"k": "Build dependencies", "f": "Python stdlib + Nift; compiled assets committed", "a": "Python stdlib + Nift; no Node or asset build"},
  {"k": "Design intent", "f": "Recognisable artic.edu surface and inherited behaviours", "a": "Same information architecture, lean agent-readable source"},
 ]
 metrics = [
  {"l": "Canonical routes", "v": f"{ROUTE_COUNT:,}", "n": "Both migrations; identical route set, redirects, rewrites and metadata."},
  {"l": "Parity misses", "v": "0", "n": "166,445 raw-dataset checks and cross-migration metadata comparison."},
  {"l": "Laravel fixtures", "v": "260", "n": "1,002 content markers checked; 0 missing in either migration."},
  {"l": "Image requests", "v": "0", "n": "No image binaries or remote hotlinks; every slot is a placeholder."},
  {"l": "Maintenance tasks", "v": "5", "n": "Equivalent edits attempted in both migrations and the baseline."},
  {"l": "Nift version", "v": "4.16.0", "n": "Official release binary, unchanged and unpatched."},
 ]
 checks = [
  {"l": "Routes verified", "v": f"{ROUTE_COUNT:,}", "d": "Every generated page checked for presence, metadata, structure and raw/content markers."},
  {"l": "Page issues", "v": "0", "d": "No missing pages, metadata mismatches, unresolved syntax or content-marker failures."},
  {"l": "Raw dataset checks", "v": f"{vf['raw_dataset_checked_pages']:,}", "d": "Independent reads of pinned JSON records: titles, descriptions, references and dates."},
  {"l": "Image policy", "v": "0", "d": "Image tags and remote image sources in generated HTML; placeholders only."},
  {"l": "Redirect rules", "v": "166,001", "d": "165,536 redirects + 465 rewrites matched against generated maps."},
  {"l": "Baseline fixtures", "v": "260", "d": "258/260 titles, 260/260 canonical paths, 202/260 descriptions; 0 missing markers."},
  {"l": "Browser errors", "v": "0", "d": "Console, page and local request failures; events filter and mobile navigation verified."},
  {"l": "Indexed records", "v": "166,251", "d": "10 search-index files; every indexed URL resolves to a tracked route."},
 ]
 gaps = [
  "Private Twill layouts, forms, ticketing, tours, kiosks and live facets are unavailable; 19 navigation targets are placeholders.",
  "All images are placeholders: no image binaries ship in the dataset and the museum host rejects cross-origin/bot requests.",
  "The Laravel baseline covers 260 fixtures, not a full-site export; production CDN and private CMS pages are outside the comparison.",
  "Maintenance is one attempt per task by the same agent; token use is unavailable.",
  "The benchmark host is a 4-vCPU Linode, not a workstation or production CDN; nginx load tests used try_files and redirects are verified separately.",
  "Full-size v4.16.0 releases complete warm incremental no-op/status checks in a few seconds; the historical v4.15.0 full-size incremental scan timed out at 166k pages. Complete publication builds continue to use nift build --all.",
 ]
 def r1(v):
  return f"{v + 1e-9:.1f}"
 def fmt_maint(x):
  m = x.get("measured_command_s", {})
  if "nift_build_all" in m:
   parts = []
   if "prepare" in m:
    parts.append(f"prepare {r1(m['prepare'])}s")
   if "search_index" in m:
    parts.append(f"index {r1(m['search_index'])}s")
   parts.append(f"build {r1(m['nift_build_all'])}s")
   if "verify_sample" in m:
    parts.append(f"verify {r1(m['verify_sample'])}s")
   return " · ".join(parts)
  if "nift_build_fix" in m:
   return f"build {r1(m['nift_build_fix'])}s"
  if "curl_fix" in m:
   return f"{m['curl_fix']:.1f}s live curl"
  if "curl" in m:
   return f"{m['curl']:.2f}s live curl"
  return "—"
 labels = {"M1": "M1 Begin/End dates", "M2": "M2 Shared footer note", "M3": "M3 Dataset date update", "M4": "M4 Repair broken link", "M5": "M5 New classification family"}
 maint = []
 for t in maint_raw["tasks"]:
  maint.append({"k": labels.get(t["id"], t["id"] + " " + t["task"][:36]), "f": fmt_maint(t["faithful"]), "a": fmt_maint(t["agent"]), "l": fmt_maint(t["laravel"])})
 links = [
  {"n": "Faithful experiment", "u": "https://github.com/nift-experiments/artic", "d": "source, evidence, baseline and verification"},
  {"n": "Agent experiment", "u": "https://github.com/nift-experiments/artic-agent", "d": "lean source, compact indexes and verification"},
  {"n": "Benchmark evidence", "u": "https://github.com/nift-experiments/artic/blob/main/evidence/benchmarks/bench-results.json", "d": "raw host samples and scaling/incremental results"},
  {"n": "Runtime evidence", "u": "https://github.com/nift-experiments/artic/blob/main/evidence/benchmarks/runtime-results.json", "d": "wrk load tests, footprint and process RSS"},
  {"n": "Verification report", "u": "https://github.com/nift-experiments/artic/blob/main/investigation/VERIFICATION.md", "d": "method, counts and boundary notes"},
  {"n": "Maintenance evidence", "u": "https://github.com/nift-experiments/artic/blob/main/investigation/AGENT-MAINTENANCE.md", "d": "five-task trial results and limits"},
 ]
 report = {
  "routes": f"{ROUTE_COUNT:,}",
  "redirects": f"{summary['redirects']:,}",
  "rewrites": f"{summary['path_length_rewrites']:,}",
  "probe": probe_note,
  "release": rr,
  "metrics": metrics, "compare": compare, "builds": builds, "bars": bars,
  "scale": scale, "incremental": incremental, "runtime": runtime_rows,
  "footprint": fp_rows, "runtimeNotes": rt_notes, "checks": checks,
  "maint": maint, "gaps": gaps, "pins": [{"k": k, "v": v} for k, v in PINS] + [{"k": "Host cost", "v": f"Linode {lifecycle['instance_id']} · {lifecycle['hours']} h · ≈US${lifecycle['projected_cost_usd']:.2f} · deleted"}], "links": links,
 }
 out = Path(args.out)
 out.parent.mkdir(parents=True, exist_ok=True)
 out.write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n")
 print(f"wrote {out} ({out.stat().st_size} bytes)")
 return 0
if __name__ == "__main__":
 raise SystemExit(main())
