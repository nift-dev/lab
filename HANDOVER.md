# HANDOVER.md
v0.0.8

This is a living handover for working effectively in a Nift project.

Canonical version:

https://nift.dev/HANDOVER.md

Check the version at the top of this file against the canonical copy when the
project is old, unfamiliar, or behaving differently from the current Nift
documentation.

To replace this file with the latest canonical version:

```sh
curl -fsSL https://nift.dev/HANDOVER.md -o HANDOVER.md
```

If this project has project-specific additions, preserve or reapply them when
updating the canonical handover.

This project uses Nift as part of its website build process.

Nift is the project's build-time templating and dependency layer. It does not determine what the website is about or what other technologies the project should use.

Keep the existing project architecture and use the project's normal HTML, CSS, JavaScript, frameworks, backend, and other tooling where appropriate.

Do not introduce Nift-specific machinery where ordinary web tooling is the clearer solution.

## Start here

Before making substantial changes:

1. Inspect `.nift/config.json` and `.nift/tracked.json`.
2. Inspect the existing `content/`, `templates/`, and output structure.
3. Read this project's `README.md` and other project-specific documentation.
4. Run:

```sh
nift status
```

During normal development, build frequently:

```sh
nift build
```

Use this throughout a task, not only at the end. Rebuild after meaningful
changes so Nift can surface template, path, dependency, configuration, and
tracking errors while the cause is still obvious.

In particular, run `nift build` immediately after editing
`.nift/config.json` or `.nift/tracked.json`.

Use:

```sh
nift status
```

when you want to inspect what Nift considers stale and why.

Successful `nift build` output may include indented `↳ ...` lines explaining
why a page was considered stale and rebuilt, such as a missing generated output
or a changed dependency. These are rebuild reasons, not errors. Actual build
failures are reported as errors and cause the build to fail.

Do not delete or recreate `.nift/`.

## Nift's core template model

Most Nift websites need very little Nift-specific syntax.

The three primitives you will use most often are:

```text
@content
@input(...)
@path(...)
```

`@content` inserts the tracked page's content into its template.

```html
<main>
    @content
</main>
```

`@content` should execute exactly once across the rendered template/input graph
for a tracked page. It is normally placed in the page's template; the tracked
content file supplies the content inserted there.

Content files may still use other Nift syntax when needed. If page text needs
to display Nift syntax literally, prefix the active sigil with `\` rather than
leaving it as template syntax:

```html
<code>\@content</code>
<code>\@path('about')</code>
<code>\$[title]</code>
```

This applies whenever `@...`, `$[...]`, or other Nift syntax is intended as
literal output rather than something Nift should execute or resolve.

`@input(...)` inserts a reusable file and automatically makes it a dependency of the output using it.

```html
@input('templates/header.html')

<main>
    @content
</main>

@input('templates/footer.html')
```

### Structured JSON and markup sources

Use name-first `@json` when a template needs immutable structured data:

```text
@json(name, path)
@json(name, schema-path, path)
@json(name, schema-name, path)
@json(name){...}
@json(name, schema-path){...}
@json(name, schema-name){...}
```

Inline bodies are evaluated as Nift templates before JSON parsing. A schema
name refers to an earlier JSON binding. Data and schema files are automatic
dependencies and paths must stay inside the project.

Use `@markup(format){...}` or `@markup(format, path)` for Markdown (`md`),
AsciiDoc (`adoc`) or reStructuredText (`rst`). Nift evaluates template syntax in
the source first, Markup++ converts it once, and the resulting HTML is appended
without being parsed as Nift syntax again. File sources and host-resolved
AsciiDoc/RST includes are automatic dependencies.

`@path(...)` creates project-aware links to tracked pages and local assets.

Nift has additional features including metadata, JSON data, loops, conditionals, pagination, contracts, and explicit dependencies. Use them when the project actually needs them; do not use advanced features merely because they exist.

When writing expressions inside constructs such as `@if(...)`, refer to values directly rather than wrapping them in `$[...]`. For example:

```html
@if(name == 'about'){...}
```

Use `$[...]` when resolving or rendering a value into output, for example `$[title]`. Consult the expressions and control-flow documentation when using more advanced expression syntax.

## Internal links: use `@path`

Use `@path(...)` for internal links.

This applies to:

- links between pages;
- stylesheets;
- JavaScript;
- images and other local assets where Nift should know the relationship.

For pages, link to the **tracked page name**, not its generated file.

```html
<nav>
    <a href="@path('/')">Home</a>
    <a href="@path('about')">About</a>
    <a href="@path('docs')">Docs</a>
    <a href="@path('contact')">Contact</a>
</nav>
```

Do this:

```html
<a href="@path('about')">About</a>
```

Do not do this:

```html
<a href="@path('about.html')">About</a>
```

and do not hard-code the generated output path:

```html
<a href="about.html">About</a>
```

The tracked page name is the stable project identity. Its output filename or location may change independently.

CSS and JavaScript includes should also use `@path(...)`:

```html
<link rel="stylesheet" href="@path('public/assets/style.css')">
<script src="@path('public/assets/app.js')"></script>
```

Do not calculate relative paths such as:

```html
<link rel="stylesheet" href="../../assets/style.css">
```

Using `@path` lets Nift resolve the correct output-relative path and check the project relationship during the build.

## Project configuration

`.nift/config.json` contains project-level Nift configuration.

`.nift/tracked.json` describes tracked pages and their metadata, including things such as their content, template, and output relationships.

By default, ordinary CSS, JavaScript, images, fonts and other static assets live
directly in the configured output tree (normally `public/`) and do not have
entries in `.nift/tracked.json`. Edit those files in place. This keeps Nift's
tracked graph focused on content that Nift actually renders and avoids duplicate
source/output copies for files that need no build-time transformation.

Track an asset only when Nift genuinely needs to generate it from content,
templates or build-time data. Template-less tracked entries remain available for
that advanced case; they are not the default asset workflow.

These files are part of the project and should evolve with its structure.

If you add, remove, or reorganise pages, templates, outputs, deployment settings, or other Nift-managed structure, inspect the relevant `.nift` configuration and update it where necessary.

Do not treat `.nift/` as disposable generated state.

Do not invent `.nift/tracked.json` fields or assume arbitrary fields become
`$[...]` metadata. When you need tracking behaviour or metadata that is not
already demonstrated by the project, consult the tracked-files and metadata
documentation rather than guessing.

## Output directory

Do not assume the generated website always lives in `public/`.

A normal Nift project may use `public/`, but deployment targets can use a different output structure appropriate to the platform.

Inspect `.nift/config.json` before making assumptions about output paths.

Edit Nift-managed page sources rather than their generated output. Edit untracked
static assets directly in the configured output tree, unless the project
documents another tool or source directory as their owner.

## Pagination

Pagination has several related pieces across `.nift/tracked.json`, page
content, pagination templates, and generated page links. Do not infer its full
behaviour from this handover.

If working with pagination, read the dedicated documentation first:

https://nift.dev/docs/pagination.html

Preserve the project's existing pagination structure unless the task actually
requires changing it, and run `nift build` frequently while doing so.

## Other stacks and tools

Nift does not need to own the whole application.

A project may use Nift alongside tools such as Vite, React, Vue, Svelte, TypeScript, Go, Node, Python, PHP, serverless functions, or other systems.

Keep responsibilities separated:

- use Nift for build-time composition, tracked relationships, and dependencies;
- use the neighbouring tool for the job it is designed to do.

Do not replace an existing stack with Nift-specific code simply to make more of the project use Nift.

## Before finishing

Run:

```sh
nift build
nift status
```

The build should succeed and `nift status` should report the project up to date.
Spot-check generated output when changes affect paths, templates, tracked
relationships, or deployment structure.

## Documentation

Nift documentation:

https://nift.dev/docs.html

When unfamiliar with the project, prioritise:

1. Getting started — https://nift.dev/docs/getting-started.html
2. the three-primitives/template-language material;
3. paths and tracked files, especially `@path`;
4. project structure;
5. `.nift/config.json` and `.nift/tracked.json`;
6. incremental builds and CLI commands.

Then read feature documentation only when the task requires it, for example:

- JSON and control flow;
- pagination;
- contracts;
- minification;
- deployment targets;
- integration with other application stacks.

Prefer documented Nift behaviour and the existing project structure over guessing based on another website generator or framework.

## Capgo report publication

Published `/sites/capgo/` and added it to the homepage and website catalogue. Distinguishes faithful human+agent migration from agent-native maintenance near the top; final repeated results, workload/cache caveats, corpus accounting, validation, maintenance tradeoffs and pinned evidence are included. Report owns dark charcoal/plum/ivory assets. Full measurements fit mobile rows. See `docs/CAPGO-PUBLICATION.md` for provenance and validation. Both experiment repos were left untouched.

## Maintenance analysis correction

Report-only investigation pushed to capgo-agent at 7d45594. Public case study now replaces unsupported content/component/i18n/integration superiority with concrete schema/discovery/compiler conveniences, separately deployed translation coverage, and Nift orchestration seams. Choices follow intended authoring/agent workflow; no unconditional retain-Astro recommendation. Experiment implementations and timings remain untouched.


## 2026-10-06 — graphs and visible iteration evidence

Added linear, zero-origin build-time and peak-process-memory graphs. Ordinary edits/no-op and explicit-target edits are visible, with workflow-specific maintenance recommendations. Three real edits per family for both migrations are recorded at capgo-agent b555abe (24 samples); historical ordinary cases are not paired with this new suite. Astro edit/HMR remains unmeasured. Faithful ordinary restoration left targeted test output in some cases; an unmeasured full rebuild restored complete parity. Cause remains unestablished; caveat and raw gates are published. No migration implementation changed.

## Deno Labs report publication

Added `/sites/deno/` with its own dark bone/olive circular pipeline identity, prominent common-edit feedback loop, complete publication/HTTP/browser/lifecycle acceptance, generated five-sample tables and visible workload/RSS/service qualifications. Source models remain distinct; the assessment prefers the Nift authored-source `deno` migration for both agent-led and mixed editing because authoritative source derives ancillary projections. Native changed-input production is explicitly separate from unmeasured dev-server behavior. Historical architecture/campaign results remain visible. See docs/DENO-PUBLICATION.md, retained JSON and responsive/link-validation ledgers. Completed Deno migration repositories and Nift core are untouched.

## AI SDK Labs publication

Added `/sites/ai-sdk/` with independent graphite/acid graph-and-trace assets, three explicit workflow labels, parity before performance, retained React islands, initial/rejected profiling, complete five-sample timing/memory and thirteen production input cases. Generated tables derive from pinned evidence, with Next production versus HMR, source coordination, memory and service boundaries visible. The judgement prefers Nift authored-source in both maintenance scenarios and calls for a serious deployment/backend evaluation. Guidance already allowed frameworks; discoverability and product ownership are the dogfooding lesson. Completed migrations and Nift core remain untouched. See docs/AI-SDK-PUBLICATION.md.

## Temporal Labs publication

Added `/sites/temporal/` with independent amber event-history assets, parity before performance, retained React islands, prominent production iteration and fresh-state ownership distinctions. Qualified memory scopes and initial/rejected evidence remain visible. The judgement prefers Nift authored-source for both maintenance scenarios and supports a bounded Docusaurus-to-Nift evaluation. See docs/TEMPORAL-PUBLICATION.md and responsive/link ledgers. Completed migration repositories and Nift core remain untouched.

## Dedicated report presentation

Temporal now uses an asymmetric event-history/replay system; website-generator uses a graphite/lime measurement rig. Accepted engineering content, values, caveats and evidence are retained. README.md records the family-versus-publication design convention. See docs/REPORT-REDESIGN.md for preservation and responsive gates. No migration repositories changed.


## TanStack.com bounded migration phase publication

Added `/sites/tanstack/` with its own boundary-map / branch-trace / tradeoff-rail design. Classifies the tested migration as unsuccessful/poor architectural fit, not Nift or TanStack generally. Preserves T10 historical results, T12 80 samples, full and incremental individual/tree RSS scopes, real parity/reproduction, rejected session/HTML-authority branches and the pending T11 replacement campaign. The `nift init --rewrite` experiment is planned and not started. No experiment implementation or core changes. See docs/TANSTACK-PUBLICATION.md and compact validation receipts.

User-directed presentation revision: distinct violet/coral technical console replaces the Labs-like serif/amber treatment. Evidence, measurements and migration/rewrite status unchanged; all four viewports rechecked.

## TanStack two-attempt closeout publication

The TanStack report now closes both faithful migration and rewrite as unsuccessful. The migration retained dominant runtime costs; the rewrite’s particular generated corpus/preparation/dependency architecture failed its bounded gate. No general Nift limitation or ordinary-template cost is inferred. Pinned rewrite closeout/evidence, separate memory scopes, workload qualifications, open visual differences and future init guidance are published. Neither experiment nor core was changed or reopened. See docs/TANSTACK-PUBLICATION.md.

### SpaceX report publication — 2026-10-12

Independent flight-test report added at sites/spacex/. It preserves public-output/private-source distinctions, scoped parity qualifications, authored/rendered maintenance tradeoff, complete publication and paired incremental time/RSS graphs. Regenerate from pinned hash-verified evidence with scripts/render_spacex.py; raw campaign and acquired-reference manifest belong in lab-evidence. See docs/SPACEX-PUBLICATION.md for revisions, reproduction, validation and storage scope. Both accepted SpaceX migration closeouts are clean/pushed; no Nift core or experiment rendering input was changed to create this page.

## Agora publication review draft — 2026-10-15

`/sites/agora/` is prepared locally around Nift + TanStack Start cooperation. Corpus parity precedes qualified full/incremental time and sampled tree-RSS charts; authored MDX and maintained React ESM remain distinct. Exact measured/reviewed revisions, inherited saved-dark hydration defect, unit classifications, local CN and actual-provider limits are explicit. See docs/AGORA-PUBLICATION.md. Evidence is a local unpushed lab-evidence cohort, not stored in Labs. Source stage and publication main must remain unpushed until the user explicitly approves release. Local renderer/link/evidence/storage checks and 1440/390/320 viewport validation are required. `--release` only prepares release files; it is not permission to deploy.

Agora design/editorial revision: the local draft uses a coral/green communications-node and signal motif, with the authored Nift-assisted maintenance recommendation immediately below the hero. Homepage card title is Agora Docs. Detailed technical sections, measured values/axes and evidence pins remain intact. Desktop/mobile/contrast/preservation checks pass. Keep both Labs checkpoints and new evidence unpushed until explicit approval.

## Agora published — 2026-10-15

Publication approved and completed at https://lab.nift.dev/sites/agora/. Release source30d7583 and deployed publicationded6a06 retain the approved signal identity and recommendation. Homepage/card activation, exact live HTML/CSS hashes, six repository/evidence links and all97 pinned canonical evidence artifacts pass. Desktop/mobile320/390/1440 checks pass. Evidence pin42a602ad is preserved through a normal merge of concurrent evidence work. See docs/AGORA-PUBLICATION.md and canonical audits/publication/agora/20261015/. Both accepted migration implementations remain untouched. No outreach or announcements are authorized; keep the report's production-certification and measurement qualifications intact. Earlier local-draft/hold notes are historical.

## Nift + TanStack Integrations local draft — 2026-10-15

Added `/integrations/` and `/integrations/tanstack/`, plus navigation and homepage discovery. Distinct pipeline-board report presents the pinned three-way experiment, paired full/incremental time and tree-RSS plots, selective JS delivery, conditional recommendations and retained limitations. No benchmarks rerun, experiment changes, push, deployment or outreach. See docs/TANSTACK-INTEGRATION-REVIEW.md for preview and validation. Keep this draft local pending explicit review/publication approval.

TanStack integration revision: connected green/coral modules and lavender boundaries replace the initial hero; underscore removed. Recommendations now explicitly leave untested full-stack architectures open and retain the negative Start-planner results. Measurements unchanged; local-only publication hold remains.

## Nift + TanStack publication — 2026-10-15

User approved the revised Integrations collection and connected-module report for publication. Release retains all pinned measurements, qualifications and scoped conclusions; removes draft labels only. Canonical evidence is already public at experiment commit c7469b59ba2ccf519ab85ae83485ed3783545a8f. No new raw evidence cohort is required. Source stage precedes deployment main; external announcements and outreach remain unauthorized. See docs/TANSTACK-INTEGRATION-REVIEW.md.

Integration publication verified live: release source3fbc5df, deployment3225ebc, canonical experiment evidencec7469b5. Homepage/collection/report/CSS match local bytes; live navigation, desktop/mobile, ten plots and all15 evidence links pass. Publication receipt is recorded in docs/TANSTACK-INTEGRATION-REVIEW.md; external receipts/screenshots stay outside Labs. No outreach performed.

## Nift v4.23.0 benchmark refresh — 2026-12-28

Refreshed all canonical benchmark pages for the official **v4.23.0** release
(source `5f36485683ba80ed1f7af64c178b8f87f5e4ab07`, Linux binary SHA-256
`0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9`) on fresh
Sydney Linodes. Evidence is pinned in `nift-experiments/lab-evidence` at
compact commit `8ecebf824532f1b5735b1fd7f803aa47cd8c76f8` (raw commit
`2e5fd6feca051d97a5b60d09ec5a396d38e61511`). Campaign workspace scripts and
raw evidence are in `benchmark-v4.23.0/`; see `docs/V423-BENCHMARK-REFRESH.md`
for hosts, suite revisions, exact limits, reproduction commands and validation
notes. New sections cover project-level template-engine legacy/VM, merged
modified/hash/hybrid modes (`hybrid-exp` is an alias), cross-machine cache
portability, 100k–10M tracking mutations, overlay cliff/explicit compaction and
large-project global validation. Shell, filesystem, concurrency and task-runner
reports retain their correctly labelled historical series; scripting was
refreshed as regression verification. Reported limitations: global-validation
synthetic fixtures were content-only and stopped at 1M (flat/sharded); 5M flat
was abandoned for cost, 10M global and 17.36M/25M synthetic cohorts were not
rerun (10M tracking is complete). A targeted-build scaling regression was
observed and recorded for core follow-up; no Nift core code was changed.
Browser viewport checks passed at 1440/390/320 px for the refreshed pages; the
unrelated pre-existing LeftToSolve report retains its existing validation
findings and was not modified. Published source commit 33e9884 (receipt commit follows); deployment commit 268b16e6f52f0f6c4c1ad4b89550d74884a596ec; live pages and downloaded evidence verified byte/hash exact.

## Nift v4.24.0 benchmark refresh — 2026-12-29

Refreshed all relevant canonical benchmark pages for the official **v4.24.0**
release (source `b1c5d875d00fba06e6851f54e579c109468250ec`, Linux binary
SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`)
on dedicated-CPU Sydney Linodes. Evidence is pinned in
`nift-experiments/lab-evidence` at compact commit
`ca0cc08a88cfccdb105c9faf58be8e76ff016786` (raw commit
`3e80f4d6746e30b337e39d320fecf25322df8900`). Campaign workspace scripts and
raw evidence are in `benchmark-v4.24.0/`; see `docs/V424-BENCHMARK-REFRESH.md`
for hosts, exact limits, reproduction and validation notes. New/updated
sections cover the v4.22/v4.23/v4.24 targeted-build correction through 10M
pages, full-build peak memory reductions (100k–10M), global validation,
tracking overlay/metadata preservation, graceful cancellation and resumable
recovery at 100k/1M, project-level legacy/VM templating, incremental modes
with same-host baselines, website production profiles and direct targeted
comparisons. Build systems, template engines and scripting were refreshed as
regression verification; shell, filesystem, concurrency and task runners
retain their correctly attributed historical series. All four campaign Linodes
and the 1 TiB volume were deleted with HTTP 404 verification; estimated spend
US$2.03. Limitations include dedicated-CPU host change, content-only synthetic
large fixtures, historical v4.22 global values, single 10M v4.24 full
observation, retained v4.23 cross-machine evidence and higher cancellation
resume memory. No Nift core code was changed. Published source commit `fedcf787f04565520f22300aa07be903af2701f5` (receipt commit follows) on `origin/methodology-2026`; deployment commit `470cb3805264c2df2b7bf5962cf4d5c03c8fbca2` on `origin/main`. Live pages, new assets and pinned evidence links verified HTTP 200 with exact local/deployed hashes; 1440/390/320 px browser checks found no page-level horizontal overflow, failed images/links or chart overlap/clipping.

## Nift v4.25 provenance reconciliation and LeftToSolve validation resolution — 2027-01-01

Final closure of the Lab v4.25 release-provenance reconciliation. Retrospective
certification workflow `53061479354` (`Test integrity guards`, clean Linux
test-all) completed successfully on released source revision
`a1e63417ec7346b7bb0caa17d5210bd1f6d9a147`; all mandatory retrospective
release-guard workflows completed successfully. Genuine limitations remain
documented (published GitHub Linux v4.25.0 executable requires x86-64-v3 while
the original certified executable and Snap amd64 retain baseline compatibility;
no fix was applied to v4.25.0).

Report updates: Operation Silverback Pipeline retains separate dedicated-host
(`505eecf1…`) and hosted-CI (`2c50eeaf…`) executable provenance with the
retrospective explanation consolidated under methodology/limitations; CERN
states the retained-evidence provenance boundary honestly (Rounds 5–6 used
v4.25.0 `/root/nift425` but no retained executable SHA-256 exists; earlier
ROUND4 tarball/binary mislabelling noted); the v4.25 Task Runner benchmark
retains its original certified checksum and adds the qualified retrospective
comparison; Operation Imagineering remains correct with public executable
identity and compatibility limitation. Historical evidence and benchmark
numbers/graphs are preserved.

LeftToSolve validation: `public/sites/lefttosolve/assets/report.css` (maintained
in the publication branch) and the source report template/hero SVG were updated
to a dark-only, non-blue warm charcoal/olive/sage palette with explicit
`color-scheme:dark`; the report's text, tables, chart values and layout remain
unchanged. `scripts/validate.py` now passes all 47 HTML pages and local
references, and `scripts/migration_inventory.py` passes. A fresh clean build of
authoritative source reproduces the reconciled publication deterministically
(settled incremental rebuild 0 pages). Final audit and receipt:
`../v425-retrospective/reports/LAB_V425_PROVENANCE_RECONCILIATION.md`.

## Evidence storage policy reconciliation and CI closure — 2027-01-01

The Lab website exceeded the 11 MiB tracked-size policy because five report/evidence JSON files (11.56 MiB) remained in `content/`. They were classified and reconciled without changing benchmark values or report content:

- Smithsonian `content/sites/smithsonian/data/{published,final}.json` (6.33 MB + 4.15 MB) moved byte-for-byte to `nift-experiments/lab-evidence` `sites/smithsonian/20261229-v424/` at commit `da23dddcf11aedf1dee6a0a7651210bbfae1b3cb`; `scripts/render_smithsonian.py` is the reproducible Lab generator and fetches/verifies them only when explicitly regenerating.
- ACL `content/sites/acl-anthology/results.json` (371,658 bytes) moved byte-for-byte to `sites/acl-anthology/20261224-v420-r3/results.json` at the same evidence commit; `content/sites/acl-anthology/publication.json` is a bounded 13 KB rendering dataset containing the round-three subset used by `scripts/render_acl.py`.
- v4.24 benchmark `content/benchmarks/data/v424-large-project.json` and `v424-targeted.json` were already present byte-identically in lab-evidence at pinned commit `ca0cc08a88cfccdb105c9faf58be8e76ff016786`; the Lab copies were removed. `v424-targeted-publication.json` is a bounded 175 KB rendering dataset; `render_v424_large.py` fetches the pinned full large-project evidence with checksum verification.
- `scripts/evidence_sources.py` now provides verified single-file access with actionable missing/corrupt/wrong-revision errors. `content/data/evidence-sources.json` records all relocated paths, pinned commits and SHA-256 hashes.

Ordinary Nift builds remain offline. Explicit report regeneration commands and the relocation manifest are documented in `docs/EVIDENCE-STORAGE.md`; local validation (`validate.py`, `migration_inventory.py`, `check_storage_policy.py`) passes under the unchanged limits. Final audit: `../v425-retrospective/reports/LAB_STORAGE_POLICY_RECONCILIATION.md`.
