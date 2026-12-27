# Nift v4.23.0 benchmark refresh

Campaign date: 2026-12-28. Official release used for every published v4.23 result:

- Tag/commit: `v4.23.0` / `5f36485683ba80ed1f7af64c178b8f87f5e4ab07`
- Linux archive: `nift-4.23.0-linux-x86_64.tar.gz`, SHA-256
  `48bc477cf44857c3d6e801afb22d3f0665c19896a8bedc892df5c52f41b205c2`
- Extracted executable: SHA-256
  `0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9`,
  reports `Nift v4.23.0`
- Same-host historical baseline: official v4.22.0 Linux executable
  `3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47`
  (archive `5b64df15db4c0ba75e2159349fb581966c45512a4269b7f85fb9d371146c0968`)

No Nift core code was modified for this campaign.

## Hosts and method

Provisioning used fresh Sydney (`ap-southeast`) Linodes with Ubuntu 24.04.5,
kernel 6.8.0-155-generic. Four-suite hosts were `g6-standard-4` (4 vCPU /
8 GiB); template-engine and incremental hosts were `g6-standard-6` (6 vCPU /
16 GiB). Large-project tracking ran on a `g6-standard-6` with a 1 TiB ext4
volume (134M inodes); the sharded global-validation host used a `g6-standard-6`
with the 315 GiB root ext4 filesystem. All measured processes ran sequentially
per host. Full machine/tool receipts, swap/filesystem state and per-suite
logs are retained in lab-evidence.

Measurement followed the established methodology: repeated samples, rotated
or ABBA/interleaved ordering where applicable, retained raw samples and
warmups, separate `wait4` peak RSS and exact cgroup-v2 `memory.peak` plus
sampled anon/file/working-set estimates, correctness gates before publication,
and separate cold/warm or fresh/warm state definitions. Synthetic large-project
results are distinct from real migration campaigns.

Large-project synthetic fixtures: tracking registries from 100,000 to
10,000,000 entries used optional content and isolated registry mutations.
Global-validation synthetic projects used content-only tracked records and a
shared record template/partials (no per-page JSON context dependency) to bound
fixture-preparation I/O across repeated scale states. Flat NHM-shaped and
256-shard Smithsonian-shaped layouts were measured on same-plan Sydney hosts;
the flat and sharded profiles are not cross-profile paired. Flat states were
measured at 100,000, 500,000 and 1,000,000 pages; sharded states at 100,000,
500,000 and 1,000,000 pages. A 5M flat fixture full build was abandoned after
demonstrating prohibitive flat-directory output creation on the 16 GiB host;
10M global states, 17.36M/25M synthetic cohorts and 32/64 GiB memory sweeps
were not rerun. The 10M tracking registry work is complete. These limits are
disclosed in the published sections rather than projected as measurements.

## Refreshed and retained suites

Refreshed with the official binary: website generator (minimal 100/1,000/10,000
pages, production profiles, cgroup accounting, development/browser feedback,
agentic workflows, recovery, shared-data incremental), build systems,
template engines (embedded library built from the release source),
template-engine legacy vs VM (project `template-engine` configuration),
supported incremental modes (`modified`, `hash`, `hybrid`; `hybrid-exp` verified
as a compatibility alias), cross-machine cache transfer, scripting regression
verification, and large-project tracking/global validation.

Retained historical with their prior version labels: shell, filesystem
automation, concurrency and task runners (v4.18/v4.19). v4.22 template-VM,
incremental and large-project sections remain visible as historical context;
all v4.23 results are separately labelled.

## Evidence layout

- Website: `benchmarks/website-generator/20261228-v4230-allcore/`
- Template engines: `benchmarks/template-engines/20261228-v4230/`
- Build systems: `benchmarks/build-systems/20261228-v4230/`
- Scripting: `benchmarks/scripting/20261228-v4230-bench/`
- Template engine legacy/VM: `benchmarks/template-vm/20261228-v4230/`
- Incremental modes/cross-machine: `benchmarks/incremental-modes/20261228-v4230/`
- Large project/tracking: `benchmarks/large-project/20261228-v4230/`
- Campaign report/raw copy/teardown: `campaigns/20261228-v4230-competitive-benchmark/`

## Reproduction

Campaign inputs, scripts and disposable Linode driver are in the campaign
workspace `benchmark-v4.23.0/` (`driver.py`/`driver_run.py`, `inputs/`,
`scripts/`, `out/`). Reproduction order: verify the official archive and
binary hash; provision hosts; run per-suite scripts (`website.sh`,
`build423.sh`, `template.sh`, `scripting.sh`, `special.sh`, `remote.sh` +
`remote2.sh`, `bigscale.sh`/`smith.sh`); fetch `out/` before deleting hosts;
stage raw evidence; generate `website-methodology.json` and compact v4.23
datasets (`scripts/make_compact_v423.py`); commit lab-evidence; run
`scripts/update_lab_data_v423.py --commit <evidence-commit>`; build and
validate Labs; review screenshots at 1440/390/320 px; push source then
deployment; verify live pages; record teardown.

## Known observations / limitations

- v4.23 materially improves global no-op/status validation and memory on
  million-page synthetic states (same-host v4.22 comparison), and removes the
  batch tracking add/remove cliff at 10M entries.
- A targeted-build scaling regression was observed on synthetic large projects:
  v4.22 targeted builds stayed roughly constant (tens of ms) while v4.23
  scaled with total page count (e.g. ~208 ms at 1M pages). Correctness passed;
  recorded for separate core follow-up, not fixed in this campaign.
- VM templating remains workload-dependent and opt-in; content-heavy pages
  remain much slower under the VM. Legacy remains the default and the VM
  produced byte-identical output on all measured admitted workloads.
- `modified` retains its documented mtime contract boundary; timestamp-
  preserving content changes are detected by `hash` and `hybrid` only.
  Metadata-filtered `hybrid` falls back to hashing on metadata mismatch,
  timestamp differences, missing/invalid metadata and directory dependencies.

## Published campaign identity

- Raw evidence commit: `2e5fd6feca051d97a5b60d09ec5a396d38e61511`
- Compact datasets/report/teardown commit: `8ecebf824532f1b5735b1fd7f803aa47cd8c76f8`
- Lab source branch: `methodology-2026` (worktree `lab-v423`)
- Lab deployment branch: `main` (`public/` deployment checkout)
- v4.23 series names: `20261228-v4230-allcore` (website),
  `20261228-v4230-bench` (scripting), `20261228-v4230` (template engines,
  build systems, template VM, incremental modes, large project), campaign
  `20261228-v4230-competitive-benchmark`.

Regeneration sequence used:

```sh
# in benchmark-v4.23.0
python3 scripts/prep_publication_v423.py --commit <raw-evidence-commit>
python3 scripts/make_compact_v423.py
python3 scripts/update_lab_data_v423.py --commit <compact-evidence-commit>
cd lab
../inputs/nift-4.23.0 build --all
../inputs/nift-4.23.0 build
../inputs/nift-4.23.0 status
python3 scripts/validate.py
python3 scripts/check_storage_policy.py
```

Browser/viewport validation used Playwright headless Chromium at 1440, 390 and
320 px on the refreshed benchmarks pages: all refreshed pages had no page-level
horizontal overflow after wrapping all special-section charts in the existing
scroll containers; all images loaded; chart legends were asserted not to
overlap plot axes and no chart text was clipped outside figure bounds. The
pre-existing LeftToSolve report (unrelated to this campaign, unchanged in the
deployment diff) still reports the existing dark/blue validation findings in
`scripts/validate.py`; it was not modified.


## Publication receipt

- Lab source publication commit: `33e9884` on `origin/methodology-2026`
  (plus this receipt commit).
- Lab deployment commit: `268b16e6f52f0f6c4c1ad4b89550d74884a596ec` on
  `origin/main`.
- Live verification: `/benchmarks/`, `/benchmarks/website-generator/`,
  `/benchmarks/build-systems/`, `/benchmarks/template-engines/` and
  `/benchmarks/scripting/` returned HTTP 200 with exact local/deployed byte
  hashes; v4.23 sections and the new `v423-*` SVG/PNG assets returned HTTP 200;
  six sampled canonical evidence files and campaign report/teardown returned
  HTTP 200 from lab-evidence commit `8ecebf824532f1b5735b1fd7f803aa47cd8c76f8`.
