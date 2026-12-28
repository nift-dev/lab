# Nift v4.24.0 benchmark refresh

Campaign date: 2026-12-29 (local AEDT). Official release used for every
published v4.24 result:

- Tag/commit: `v4.24.0` / `b1c5d875d00fba06e6851f54e579c109468250ec`
- Linux archive: `nift-4.24.0-linux-x86_64.tar.gz`, SHA-256
  `704d397fd8b7c1a41c6f0eb39b211e19b94f6b0acac6b208bacb10f297f2e642`
- Extracted executable: SHA-256
  `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`,
  reports `Nift v4.24.0`
- Same-host baseline binaries: official v4.23.0
  `0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9`
  and v4.22.0
  `3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47`

No Nift core code was modified for this campaign.

## Hosts and method

Dedicated-CPU Sydney (`ap-southeast`) Linodes, Ubuntu 24.04.5, kernel
`6.8.0-155-generic`, AMD EPYC 7713:

- Website suite and build/template/scripting refresh: `g6-dedicated-4`
  (4 dedicated vCPU / 8 GiB).
- Template VM, incremental modes and cancellation: `g6-dedicated-8`
  (8 dedicated vCPU / 16 GiB).
- Large projects: `g6-dedicated-8` (8 dedicated vCPU / 16 GiB) with a
  1 TiB ext4 volume (134M inodes). `g6-dedicated-16` was blocked by the
  account plan limit during provisioning; the 10M fixture/full build completed
  on the 16 GiB host with kernel reclaim active and no OOM.

The move from shared-CPU (v4.23 series) to dedicated CPUs is explicit; direct
comparisons rely on same-host reruns. Historical series remain separately
labelled.

Measurement retained repeated samples, rotated/interleaved order, retained
warmups, separate wait4 peak RSS and exact cgroup-v2 `memory.peak` plus sampled
working sets, correctness gates, raw machine-readable evidence and separate
cold/warm definitions. Synthetic large fixtures are content-only NHM-shaped
flat and Smithsonian-shaped 256-shard layouts; they are distinct from migration
campaigns. `validate.py` retains only the pre-existing unrelated LeftToSolve
dark/blue findings; no LeftToSolve content was modified.

## Refreshed and retained suites

Refreshed with the official binary: website generator (100/1,000/10,000-page
minimal comparison, production profiles and cgroup memory, development/browser
feedback, agentic workflows, recovery, shared-data incremental), direct
v4.22/v4.23/v4.24 targeted builds, build systems, template engines, template
legacy/VM, supported incremental modes, large-project tracking/global/targeted/
full-build memory and cancellation/recovery, plus scripting regression
verification.

Retained historical with prior version labels: shell, filesystem automation,
concurrency and task runners (v4.18/v4.19); v4.22/v4.23 special sections remain
visible. v4.23 cross-machine cache evidence was not rerun; v4.24 repeats local
repository-copy, git-checkout and missing/corrupt metadata scenarios.

## Principal v4.24 findings

- **Targeted-build correction:** v4.23 scaled with total pages and allocated a
  full page-cache table; v4.24 restores v4.22-level flat time/memory through
  10M (10M clean target: v4.22 15.9 ms / 8.0 MiB; v4.23 1,981 ms / 1,268.5 MiB;
  v4.24 16.0 ms / 8.0 MiB). Deterministic stats show partial tracked path and
  `pack_materialized=0`. Root-page, individual record, multiple-target,
  edit/restore and post-content-change checks all passed.
- **Full-build memory:** wait4 peak RSS reduced from v4.23 by 35.3% (100k),
  36.8% (500k), 45.7% (1M), 43.5% (5M) on NHM flat and 41.8/44.3/49.0% on
  Smithsonian shards; independent v4.24 10M build completed at 6.09 GiB wait4
  RSS (2,880.8 s). Full-build wall times were broadly similar with host/order
  variability.
- **Global validation:** warm settled no-op/status largely preserved (mixed
  small differences at ≤5M; 10M no-op 44.5→36.3 s, status 26.8→26.3 s), keeping
  the v4.23 improvements over historical v4.22.
- **Tracking/batch metadata:** batch add/remove 1k/5k, overlay cliff
  (232–275 ms through 10M) and explicit compaction (28.7 s / 2.86 GiB at 10M)
  preserved; metadata remains 9 files / 1,238.6 MiB total at 10M.
- **Cancellation/resume:** graceful SIGTERM preserves completed pages with zero
  unnecessary rebuilds and byte-equal output at 100k and 1M (signal→exit
  251–411 ms at 100k, 5.0–8.0 s at 1M; pending == rebuilt; resume 1.86–96.6 s).
  Combined cancellation+resume was longer than uninterrupted full in these
  runs; resume memory was higher. v4.23 SIGTERM fallback and v4.24 SIGKILL both
  required conservative recovery (rebuilt all pages correctly).
- **Website/incremental/VM:** 10k minimal Nift full medians were 1,381.5 ms
  fresh / 870.1 ms warm; Nift incremental no-op/one-page/shared-template
  147.3 / 156.8 / 1,143.5 ms at 10k; production profiles were 163.6–353.3 ms
  fresh with 8.9–40.1 MiB wait4 RSS; development, agentic and 14 recovery
  scenarios passed. v4.24 retains v4.23 hybrid gains over v4.22. VM museum
  templates improved −39.4% to −55.2% with byte-equal output, but content-heavy
  pages remained +584.8% slower; legacy default unchanged.
- **Regression gates:** build systems 762 observations/114 cells passed;
  template engines 375 cells/17,950 measured observations/750 warmups/5,790
  corpus hashes passed; scripting Runtime 2 verification passed all 30 cases.

## Evidence layout

- Website: `benchmarks/website-generator/20261229-v4240-allcore/`
- Build systems: `benchmarks/build-systems/20261229-v4240/`
- Template engines: `benchmarks/template-engines/20261229-v4240/`
- Scripting: `benchmarks/scripting/20261229-v4240-bench/`
- Template engine legacy/VM: `benchmarks/template-vm/20261229-v4240/`
- Incremental modes: `benchmarks/incremental-modes/20261229-v4240/`
- Large project/tracking: `benchmarks/large-project/20261229-v4240/`
- Cancellation/recovery: `benchmarks/cancellation/20261229-v4240/`
- Campaign report/raw copy/teardown: `campaigns/20261229-v4240-competitive-benchmark/`

## Reproduction and publication identity

Campaign inputs, scripts, raw outputs and teardown are in
`benchmark-v4.24.0/`. Reproduction order: verify official archive/binary
hashes; provision dedicated hosts (salt-free cloud-config); run per-suite
scripts (`website424.sh` + `website_rest424.sh`, `build424.sh`, `special424.sh`
+ `special_rest424.sh`/`special_rest2.sh`, `large424.sh`); fetch `/root/out`;
stage evidence; generate website methodology and compact datasets
(`prep_publication_v424.py`, `make_compact_v424.py`); commit lab-evidence; run
`update_lab_data_v424.py --commit <compact-commit>`; build/validate Labs with
Nift v4.24; review browser screenshots at desktop/mobile widths; push source
then deployment.

- Raw evidence commit: `3e80f4d6746e30b337e39d320fecf25322df8900`
- Compact datasets/report/teardown commit: `ca0cc08a88cfccdb105c9faf58be8e76ff016786`
- Lab source branch worktree: `lab-v424` (from `origin/methodology-2026`)
- All four Linodes and 1 TiB volume deleted with HTTP 404 verification;
  estimated spend US$2.03 (`campaigns/.../teardown.json`).

## Limitations

Synthetic large fixtures are content-only shapes without per-page context JSON;
they do not replace migration reports. v4.22 global validation values remain
historical from the v4.23 campaign. 5M full-build comparison is same-host
v4.23/v4.24; 10M v4.23 full-build memory is engineering reference from a
different host/fixture and v4.24 10M is one independent observation (48 min).
v4.23 cross-machine transfer was retained rather than rerun. Cancellation used
one observation per point per size; resume memory is higher than uninterrupted
full and combined time is not guaranteed shorter. No direct 17.5M
cancellation/resume claim is made. Website profile cross-version comparison is
historical rather than same-host. Shell/filesystem/concurrency/task runners are
retained historical suites.

## Publication receipt

 - Lab source publication commit: `fedcf787f04565520f22300aa07be903af2701f5` on `origin/methodology-2026` (plus this receipt commit).
- Lab deployment commit: `470cb3805264c2df2b7bf5962cf4d5c03c8fbca2` on `origin/main`.
- Live verification: `/benchmarks/`, `/benchmarks/website-generator/`, `/benchmarks/template-engines/`, `/benchmarks/build-systems/` and `/benchmarks/scripting/` returned HTTP 200 with exact local/deployed SHA-256 hashes; new `v424-*` SVG/PNG assets returned HTTP 200; sampled raw evidence files and the campaign report returned HTTP 200 from lab-evidence commits `3e80f4d6746e30b337e39d320fecf25322df8900` and `ca0cc08a88cfccdb105c9faf58be8e76ff016786`. Browser checks at 1440/390/320 px found no page-level horizontal overflow and zero failed images/links; chart overlap/clipping assertions passed for every generated chart.
