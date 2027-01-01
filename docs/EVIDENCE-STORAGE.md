# Labs evidence storage

The Labs repository contains website source and compact rendering datasets only.
Canonical benchmark evidence lives in experiment repositories or the dedicated
[nift-experiments/lab-evidence](https://github.com/nift-experiments/lab-evidence)
repository. Large raw outputs, repeated input trees, verbose logs, binary archives,
caches and benchmark history do not belong in the website repository.

The source plus used publication assets should normally remain in single-digit MB;
a zipped source checkout should be a few MB or less. These are guidelines, not a
reason to remove genuine displayed assets or necessary rendering data. Git history
is measured separately and is never rewritten without explicit approval.

content/data/evidence-sources.json records exact canonical commits, paths and SHA256
hashes. Graph summaries carry their canonical source reference. Pages use pinned
GitHub URLs. Normal Nift builds render maintained HTML/templates and local compact
summaries without network access or an evidence checkout. Explicit report-generation
scripts retrieve SHA-verified frozen raw inputs via scripts/evidence_sources.py and
cache them outside Labs under the system temporary directory. Audits produce previews
outside Labs. The evidence repository indexes original relative paths and deduplicates
identical bytes, preserving environment, revisions, scope and sample policy.

Never mutate accepted migration implementations to update Labs evidence. Append a
new identified evidence cohort instead of replacing old measurements. Store validation receipts, raw samples and audit dumps in lab-evidence;
verification screenshots are temporary unless actually displayed. Keep generated publication assets only when used by a route.

Run `python3 scripts/check_storage_policy.py` before publication. It checks tracked
source/publication files for large evidence payloads, archives, logs, cache/build
paths and duplicate large JSON; genuine displayed assets have a separate allowance.
Untracked concurrent work is reported but never silently removed or published.

### Evidence index allowance

`content/data/evidence-sources.json` is a canonical pointer/hash index (repository,
commit, path, SHA-256/origin SHA-256, aliases and documented migration annotations),
not raw benchmark evidence. It is therefore allowed up to a bounded 1 MiB (1,048,576
bytes) instead of the ordinary 256 KiB JSON limit. Ordinary JSON still cannot exceed
256 KiB, and the index itself still fails if it grows beyond 1 MiB, is malformed,
contains unexpected top-level keys or entries/fields, embeds oversized or payload-like
string values, or leaks duplicate raw benchmark JSON. The checker's `--self-test`
mode asserts that ordinary large JSON stays rejected while the index within/over its
cap is accepted/rejected.

### Published website budget — 2026-10-12

The SpaceX report brought genuine tracked source plus displayed publication assets to about 10.07 MiB, exceeding the original 10 MiB total bound by about 76 KiB. The bounded total website allowance is now 11 MiB. Per-file, JSON/index, archive, raw-payload, canonical-evidence-directory and duplicate-data guards remain unchanged. This accommodates accepted report growth; it does not authorize benchmark payloads in Labs or a history rewrite. Canonical SpaceX logs/reference manifest remain in lab-evidence.

## 2027-01-01 relocation of oversized report evidence

The tracked website previously held 19,142,840 bytes across 281 files, above the
11 MiB aggregate policy, because five report/evidence JSON files above the
ordinary 256 KiB JSON limit remained in `content/`. The original files were
preserved byte-for-byte and the website now keeps only bounded rendering data:

| Original path | Original bytes | Canonical evidence (`nift-experiments/lab-evidence`) | SHA-256 (identical) |
|---|---:|---|---|
| `content/sites/smithsonian/data/published.json` | 6,329,740 | `sites/smithsonian/20261229-v424/published.json` | `34fda67b9452dc4733d6b09ccb0076cd6dbe8990d80b6b4ad413d32da3e631bf` |
| `content/sites/smithsonian/data/final.json` | 4,152,011 | `sites/smithsonian/20261229-v424/final.json` | `cf1405d7feb984886f33e41ce9ad08f1d336a179b9e73a031c58ad47b6930dc7` |
| `content/sites/acl-anthology/results.json` | 371,658 | `sites/acl-anthology/20261224-v420-r3/results.json` | `a26567fdc853f4da3e71d2c6f1fc3cbc65cd0640ee271dc4ac99a39cd0913bd9` |
| `content/benchmarks/data/v424-large-project.json` | 797,301 | `benchmarks/large-project/20261229-v4240/v424-large-project.json` (existing pinned copy, commit `ca0cc08a88cfccdb105c9faf58be8e76ff016786`) | `d76fc90d59b63411f755be52a7a511307b08510e2a455e98af22e3b45acaf91f` |
| `content/benchmarks/data/v424-targeted.json` | 473,555 | `benchmarks/website-generator/20261229-v4240-allcore/v424-targeted.json` (existing pinned copy, commit `ca0cc08a88cfccdb105c9faf58be8e76ff016786`) | `79163722ecf3e850399684cfda467a7999541ab0162a2dfd7f45283440e3ef71` |

The relocated Smithsonian and ACL copies are pinned in the evidence index at
lab-evidence commit `da23dddcf11aedf1dee6a0a7651210bbfae1b3cb` (the v4.24 benchmark
copies retain their original pinned commit). `content/sites/acl-anthology/publication.json`
and `content/benchmarks/data/v424-targeted-publication.json` are deterministic
bounded rendering datasets containing the subsets needed by their generators;
their full originals remain in lab-evidence. The Smithsonian report generator is
now `scripts/render_smithsonian.py` and fetches both complete canonical datasets
with SHA-256 verification only when explicitly regenerating the report.

Normal Nift builds remain offline and use maintained HTML and local bounded
datasets only:

```sh
nift build --all
nift build
python3 scripts/validate.py
python3 scripts/migration_inventory.py
python3 scripts/check_storage_policy.py
python3 scripts/check_storage_policy.py --self-test
```

Explicit report regeneration (may fetch pinned lab-evidence into the temporary
cache; never writes evidence into the checkout):

```sh
python3 scripts/render_acl.py              # local bounded publication dataset
python3 scripts/render_v424_special.py     # bounded targeted data; fetches v4.24 large-project evidence
python3 scripts/render_smithsonian.py      # fetches full pinned Smithsonian evidence
```

`scripts/evidence_sources.py` validates the pinned commit, downloads with
actionable errors, verifies SHA-256 before consumption and refuses missing or
corrupted evidence. Evidence is cached outside the checkout under the system
temporary directory.
