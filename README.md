# Nift Labs

Public experiments, benchmarks, scaling investigations, framework comparisons,
runtime/scripting, languages, FFI, packages, and other Nift research.
Only collections with published content are active. Website reports are the first
collection, not the scope of the entire lab.

## Structure and ownership

- `/`: `content/index.html`, the general Labs homepage.
- `/integrations/`: `content/integrations/index.html`, the integration-study collection.
- `/integrations/tanstack/`: the local-review greenfield Nift + TanStack report.
- `/sites/`: `content/sites/index.html`, the website-experiment catalogue.
- `/sites/<slug>/`: `content/sites/<slug>/index.html`, an experiment report.
- Labs templates: `templates/labs/`; Labs assets: `public/labs/`.
- Independent experiment templates: `templates/sites/<slug>/`.
- Independent experiment assets: `public/sites/<slug>/assets/`.
- Catalogue metadata: `content/data/sites.json`.

The source repository uses `stage`. `public/` is an existing, separate deployment
repository on `main`. Preserve both histories. Static assets are edited directly
in `public/`; generated HTML is built from the source repository. Commit source
changes in the source repository and assets/generated output in `public/`.
No deployment or push is implied by a local build or commit.

## Add a website experiment

1. Choose a stable slug and URL `/sites/<slug>/`.
2. Add `content/sites/<slug>/index.html` and any experiment-owned data under that
   directory. The current entries are reports about large external corpora;
   those thousands of benchmark pages are not vendored into this Labs project.
3. Create independent `template.html` and `head.html` in
   `templates/sites/<slug>/`. Include the head with `@input` and execute `@content`
   exactly once. Do not force experiments through a shared website template.
4. Put CSS, JS, fonts, images, icons, and other assets under
   `public/sites/<slug>/assets/`. Use `@path('public/sites/<slug>/assets/...')`
   for local asset links, and `@path('sites/<slug>/')` for the report page.
   Namespace all assets; do not reuse another experiment's asset directory.
5. Add a minimal tracking entry to `.nift/tracked.json`:

   ```json
   {
     "name": "sites/<slug>/",
     "title": "Descriptive experiment title",
     "template": "templates/sites/<slug>/template.html"
   }
   ```

   Nift derives `content/sites/<slug>/index.html` and
   `public/sites/<slug>/index.html` from the trailing-slash name. Do not track
   static assets unless they need Nift rendering. Run `nift build` immediately
   after changing tracking or config. Keep `.nift/` intact.
6. Add an object to `content/data/sites.json`. Required display fields are
   `name`, `slug`, `page` (the tracked name), `description`, `category`, `status`,
   `upstream_framework`, `page_count` (a positive integer: the verified experiment
   corpus size, not the number of Labs report pages), and `corpus_label` (the
   standardised display label, always `N,NNN pages` formatted from `page_count`).
   Keep descriptions accurate and counts qualified. The homepage and catalogue
   share this authoritative inventory and `templates/labs/entry.html`; entries
   are ordered by numeric `page_count` descending (largest verified corpus first).
   Run `python3 scripts/migration_inventory.py --write` after changing inventory
   entries; it rewrites the sorted inventory and `content/data/migration-stats.json`
   used for the automatic aggregate experiment/page statistics shown on both pages.
7. Record `upstream_repo`, the exact 40-character `upstream_commit`, and
   `experiment_repo`. Optional fields may include `date`, capture date, upstream
   build command, benchmark/report links, and measurement scope. Use null for
   genuinely unknown provenance and document why. Cloudflare's SHA is recorded;
   Omarchy's SHA was absent from the supplied report and still needs recovery
   from the experiment's original capture records. Do not substitute current HEAD.
8. Build and validate before committing. No permanent upstream fork is needed for
   provenance: a repository URL and exact commit normally suffice. Store patches
   or use a fork only when comparison changes actually require them.

## Design and methodology

The pages hosted on `lab.nift.dev` / `labs.nift.dev`, including the Labs
homepage, catalogue, and experiment **report pages**, must use dark mode,
regardless of OS preference. No blue belongs in those palettes, including links,
focus rings, charts, gradients, hover states, and browser theme metadata.

This rule does **not** apply to recreated experiment websites maintained in their
own repositories. Those sites may preserve their upstream design language,
support light/dark themes, and use blue. In particular, both Capgo websites should
follow the existing Capgo visual family. The published sibling experiments are
[`capgo`](https://github.com/nift-experiments/capgo), the faithful human+agent migration, and [`capgo-agent`](https://github.com/nift-experiments/capgo-agent),
the agent-native reconstruction with maintained converted HTML. Layouts may differ
where maintainability benefits; different branding is not the experiment goal.
Both prefer HTML/CSS/vanilla JS and allow justified local framework islands for
complex state. Future reports compare build/system and equivalent maintenance
work separately. Their published comparison is `/sites/capgo/`; frozen revisions, benchmark scope and limitations are recorded there.
Do not confuse a Labs report about an experiment with the experiment website.

There is no blanket static-only requirement for experiment websites. Nift can
compose pages and assets while ordinary client/server tooling handles APIs and
runtime features. Downloaded projects should be usable with users' own API
configuration. GitHub Pages can host a static preview, but cannot run backend
features; document the full application's local and deployment requirements.

Labs report designs remain independent: the parent catalogue has a
charcoal/amber notebook identity, Cloudflare a warm orange editorial layout,
and Omarchy a green technical layout.

Use public content corpora to investigate real workloads and implementation
characteristics. Pixel-perfect upstream migration is not the default goal.
Similar independent designs, completely new designs, and Nift-native choices
are welcome. The Cloudflare experiment's extensive parity work is an explicit
experiment constraint, not a requirement for every future entry. Reports must
state measurement boundaries and limitations rather than imply universal rankings.

## Pagination

Nift renders all JSON entries into the catalogue using the shared entry template.
`public/labs/catalogue.js` handles pagination in the browser with eight entries
per page and shareable URLs `/sites/?page=2`, `/sites/?page=3`, etc. It hides cards
outside the selected page, creates previous/next links, and supports browser
back/forward. There is no Nift pagination metadata, `@item`, or `@paginate`.
Pagination controls appear only when there is more than one page. With JavaScript
disabled all entries remain visible. Change `data-page-size` in
`content/sites/index.html` to adjust the page size. Data changes still use Nift's
ordinary JSON/template dependency tracking.

## Build and validation

Run from this directory:

```sh
nift build --all
nift build
nift build /
nift build sites/
nift build sites/cloudflare-docs/
nift build sites/omarchy/
python3 scripts/validate.py
nift status
```

For a fresh-output build without deleting the deployment checkout, copy sources
and static assets into a temporary directory, retaining `.nift/config.json` and
`.nift/tracked.json`, and run `nift build --all` there. Do not remove `.git` or
wipe `public/`. Preview with `python3 -m http.server --directory public`.

Check desktop and mobile rendering, section navigation, assets, metadata, and
pagination when adding entries. Existing report content and measured results
should remain intact when reorganising routes.

Other collections can add `content/<category>/`, `templates/<category>/`, and
`public/<category>/` independently; nothing assumes all future research is a site.

## Benchmark publication

The October benchmark articles have independent templates and palettes in
`templates/benchmarks/` and `public/benchmarks/*/assets/`. Their content and
standalone startup figure are generated from retained raw JSON, not hand-entered
medians. Explicit generators acquire frozen campaign inputs from pinned canonical evidence into an external temporary cache:

```sh
python3 -m venv ../.lab-tools/.venv-benchmarks
../.lab-tools/.venv-benchmarks/bin/pip install -r scripts/requirements-benchmarks.txt
../.lab-tools/.venv-benchmarks/bin/python scripts/render_benchmarks.py
nift build --all
python3 scripts/validate.py
```

The generator rejects non-publishable runs or incorrect samples and checks raw
medians/sample counts against retained summaries. Use each suite's
`scripts/summarize.py` to regenerate every distribution statistic independently.
The plotting library is a publication dependency only, outside all measurements.
Retain historical diagnostics separately; never merge them into official tables.

## Deno report publication

The independent bone/olive report at `/sites/deno/` emphasizes source ownership and everyday iteration. Its raw snapshots are pinned in the canonical evidence index and fetched outside Labs for explicit regeneration; `scripts/render_deno.py` validates headline medians, sample counts, changed-versus-forced equality and retained browser differences before rendering. Full upstream, prepared-input publication, forced migration and cached publication remain separate. `scripts/check_deno_links.py` verifies every external repository/evidence link through read-only GitHub API calls. Both completed migration repositories remain untouched. See [DENO-PUBLICATION.md](https://github.com/nift-experiments/lab-evidence/blob/6250bc46604ad82713644cfb2a8bb46850573340/audits/publication/DENO-PUBLICATION.md).

```sh
python3 scripts/render_deno.py
nift build --all
nift build
python3 scripts/validate.py
python3 scripts/check_deno_links.py
nift status
```

## AI SDK report publication

The independent graphite/acid report at `/sites/ai-sdk/` compares three complete production workflows while retaining React islands and the distinction between authored and rendered source. `scripts/render_ai_sdk.py` validates frozen JSON provenance, five-sample medians, components/memory, all thirteen changed-input rows and parity gates. `scripts/check_ai_sdk_links.py` verifies all pinned repository/evidence links. See [AI-SDK-PUBLICATION.md](https://github.com/nift-experiments/lab-evidence/blob/6250bc46604ad82713644cfb2a8bb46850573340/audits/publication/AI-SDK-PUBLICATION.md).

```sh
python3 scripts/render_ai_sdk.py
nift build --all
nift build
python3 scripts/validate.py
python3 scripts/check_ai_sdk_links.py
nift status
```

## Temporal report publication

Independent amber event-history report at `/sites/temporal/`. Run `python3 scripts/render_temporal.py` to regenerate from hash-verified accepted T9 evidence, then normal full/incremental builds and validation. `python3 scripts/check_temporal_links.py` checks pinned links. See [TEMPORAL-PUBLICATION.md](https://github.com/nift-experiments/lab-evidence/blob/6250bc46604ad82713644cfb2a8bb46850573340/audits/publication/TEMPORAL-PUBLICATION.md). Both accepted migrations remain untouched.

## Major report publication identity

The Labs homepage establishes the family identity; individual major experiments establish their own publication identity. Share navigation, footer conventions, evidence access, typography families and dark responsive quality. Give each report its own hero composition, section layout, visualization language, accent palette and motif rather than the catalogue card system. Temporal uses asymmetric event-history rails and replay/edit traces; website-generator uses an instrumentation timing rig. Presentation additions regenerate from accepted evidence; they do not replace methodology or change measured values.

## Incremental timing and memory

When changed-input or incremental timing is published, capture and report peak memory for the same workload whenever technically meaningful. Preserve the experiment’s exact memory metric and qualification. Full-build memory alone is not a substitute for iteration memory. Match the timing sample policy, keep original and supplemental cohorts distinct, verify forced-output equality/restoration where required, retain raw observations and do not substitute dev/HMR or aggregate-tree metrics for production individual-process peaks. See investigation/incremental-memory-audit.md. Regenerate additions with `python3 scripts/iteration_memory.py` and the audit ledger with `python3 scripts/audit_iteration_memory.py`; the migration report generators preserve the panels.

Labs stores compact published evidence and pinned references. Large input backups,
verbose benchmark logs, binary bundles and disposable exports belong in a preserved
measurement workspace or canonical experiment evidence, rather than repeated copies
in Labs. Retain numeric receipts, metric/sample definitions, exact revisions, hashes
and correctness gates. Preserve published Git history unless a history rewrite is
explicitly approved. Incremental memory graphs use zero-based linear bars with MiB
labels; individual RSS and aggregate/sampled metrics must remain distinct.

The formal [evidence storage policy](docs/EVIDENCE-STORAGE.md) governs publication. Canonical Labs evidence: [nift-experiments/lab-evidence](https://github.com/nift-experiments/lab-evidence/tree/6250bc46604ad82713644cfb2a8bb46850573340). Run `python3 scripts/check_storage_policy.py` before committing/publishing.
## Expanded shell workloads

The shell report reads its active immutable series from `content/benchmarks/data/series.json`. Its graphical rows and numeric rows share table columns through `scripts/shell_visuals.py`, preventing legend/header alignment drift. File-count, process-count and pipeline-count plots use logarithmic task-count spacing and share a linear ordinate across participant columns; ordinary task charts show medians with accompanying p95 rows, and startup retains min/max/median/p95/p99. All numeric vectors come from hash-verified raw summaries in nift-experiments/lab-evidence, cached outside Labs for explicit regeneration. Normal site builds use maintained HTML and local compact datasets without network access. `content/benchmarks/styles/shell-workloads.css` is copied into public assets by the renderer. Render only the shell article with:

```sh
../.lab-tools/.venv-benchmarks/bin/python scripts/render_benchmarks.py --suites shell
nift build --all
python3 scripts/validate.py
```

The v4.9 report and its original chart/style bytes are archived under `/benchmarks/shell/series/20261009-v490/`; original dated raw evidence stays unchanged. The added workload schema, sources, manifests and every correctness record live with the new dated raw series. See `docs/SHELL-EXPANDED-20261009.md` for measurement and lifecycle identity.


## TanStack.com architecture phase publication

`/sites/tanstack/` publishes the bounded negative migration result and planned rewrite. Its independent boundary/branch design separates retained Start build cost from Nift publication, T10 from T12, and individual-process from sampled-tree RSS. Regenerate with `python3 scripts/render_tanstack.py`, then full/incremental builds, `scripts/validate.py`, `scripts/check_tanstack_links.py` and `scripts/check_storage_policy.py`. Canonical evidence stays pinned in the experiment repositories. See docs/TANSTACK-PUBLICATION.md. Rewrite work and the pending replacement campaign are not part of this publication.

## Build systems benchmark

Additive `/benchmarks/build-systems/` graph-console report. Accepted evidence is pinned to `75c1588149a295702ec4006e25efc7ba4f05394f`; no historical report or graph is regenerated. Reproduce with:

```sh
../.lab-tools/.venv-benchmarks/bin/python scripts/render_build_systems.py --evidence /path/to/lab-evidence/benchmarks/build-systems/20261010-v4110-dev --commit 75c1588149a295702ec4006e25efc7ba4f05394f --series 20261010-v4110-dev
nift build --all
python3 scripts/validate.py
python3 scripts/check_storage_policy.py
nift status
```

See docs/BUILD-SYSTEMS-PUBLICATION.md for boundaries and certification.

## Concurrency benchmark

`/benchmarks/concurrency/` has a distinct execution-lanes identity. Compact `published.json` holds audited cell summaries only; raw observations, traces, profiles and lifecycle receipts live in the pinned `lab-evidence` series. Generate using the external plotting environment (Matplotlib 3.11.2):

```sh
../.lab-tools/.venv-benchmarks/bin/python scripts/render_concurrency.py
nift build
python3 scripts/validate.py
python3 scripts/check_storage_policy.py
```

`--preview` permits local feasibility data and must never be used for publication. Each plot is paired with its exact displayed table; booted isolated requests are explicitly separate from long-lived reuse diagnostics. Preserve all prior report bytes.

## SpaceX reconstruction report

`/sites/spacex/` publishes the scoped public-output reconstruction and two-way Nift source-model evaluation. There is no private upstream build benchmark. Run `python3 scripts/render_spacex.py`, full/incremental Nift builds, `scripts/validate.py`, `scripts/check_spacex_links.py` and `scripts/check_storage_policy.py`. See docs/SPACEX-PUBLICATION.md. Accepted experiment repositories remain untouched after closeout; large reference/campaign evidence stays in canonical experiment/lab-evidence locations.

`/benchmarks/filesystem-automation/` compares native project-tree APIs with exact output/reset audits. Its filesystem-inspector layout integrates bars and numbers; memory is a separately labelled post-exec diagnostic. See docs/FILESYSTEM-PUBLICATION.md. Raw evidence remains outside Labs.

## Agora Docs publication

`/sites/agora/` is the approved Agora Docs report, centered on the hybrid Nift + TanStack Start architecture. Its single-observation values and process-tree RSS remain explicitly qualified. Canonical evidence is pinned to its immutable published lab-evidence cohort. Run `python3 scripts/check_agora_evidence.py`, `python3 scripts/render_agora.py`, normal Nift/validation/storage checks and `python3 scripts/check_agora_links.py`. See docs/AGORA-PUBLICATION.md for certification gaps and the exact approval-gated release sequence. Labs/evidence release was approved on 15 October 2026; social announcements and maintainer outreach remain outside scope.

## Nift + TanStack integration

The new Integrations collection is separate from production-site migrations. Agora remains under Migrations. `/integrations/tanstack/` compares the integrated Nift + Start application, the optimized Start control and Nift-first islands using the pinned `c7469b5` evidence. The report has its own pipeline-board assets and displays both time and sampled process-tree memory for full and incremental cases.

```sh
python3 scripts/render_tanstack_integration.py
nift build --all
nift build
python3 scripts/render_tanstack_integration.py --check
python3 scripts/validate.py
python3 scripts/check_tanstack_integration_links.py
python3 scripts/check_storage_policy.py
nift status
```

The renderer verifies canonical evidence hashes outside Labs and maintains only compact `published.json` plus displayed HTML here. Ordinary Nift builds are offline. See `docs/TANSTACK-INTEGRATION-REVIEW.md` for review scope and validation. Publication approved on 15 October 2026. External announcements and maintainer outreach remain outside scope.
