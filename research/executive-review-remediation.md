# Executive-review remediation record

Updated: 2026-11-28

## Root cause

The main failure was not a difficult numerical bug. The interface had an implicit product requirement that every selector state should return a polished quantitative chart. Missing chemistry evidence therefore fell through to hand-authored slopes, a fixed cavity value at Tg, and a fixed uncertainty band. Once those values existed, surrounding language (“screen,” “crossing,” “POLLY-MAP alpha”) made a teaching illustration look like a scientific result.

Three process gaps allowed that behavior to survive:

1. Scientific boundaries existed mainly as prose, not executable invariants.
2. Browser behavior had no functional tests, so left-censoring and missing-data semantics were not reviewed as data states.
3. Handover and glossary files were snapshots with no reconciliation step against current artifacts, tests, and deployment behavior.

## Permanent controls added

| Failure mode | Correction | Regression control |
| --- | --- | --- |
| Invented curve for missing evidence | Deleted the generic Tg-anchored Å curve; no evidence returns no estimate | Node test asserts missing evidence returns no value or crossing |
| First point mislabeled as crossing | Added explicit left-censored result | Python and Node boundary tests |
| Two endpoints treated as a curve | Series with fewer than three accepted observations are `observations_only` | Artifact and Node tests reject interpolation |
| PALS cavity presented as transport opening | Renamed UI to PALS local-cavity visual comparison and separated POLLY-MAP branding | Artifact target and web-copy assertions |
| Correlated residuals treated as conformal cases | One maximum residual per held-out group; descriptive empirical band only | Artifact text and group-score-count tests |
| Invalid holdout topology/rank | Require ten groups, at least three per topology, full-rank scaled design, and finite condition number | Synthetic fit and rejection tests |
| Tiny metric changes implied to be real | Added paired 95% record-bootstrap intervals | Model-card schema and model tests |
| “Fine-tuning” overstates ridge reweighting | Renamed to PU sample reweighting / weighted refit | Generated artifact schema and UI fields |
| Artifact “validation” was a field check | Execute packaged Draft 2020-12 JSON Schemas | Negative schema test and static build |
| Python-only CI missed browser bug | Added dependency lock and Node built-in tests | Quality and Pages workflows |
| Deployment could bypass tests | Pages build runs Python and Node tests before upload | Single gated Pages build job |
| Tg artifacts could drift from training data | CI downloads the checksummed source and retrains for comparison | `window-light-polymer-artifact-audit` |
| Documentation drift | Handover, glossary, README, roadmap, curation report, and private disclosure reconciled together | Release checklist in handover |
| Significance copy derived from a point threshold | UI classifies gain/loss only when the paired 95% interval excludes zero | Pure browser-logic tests cover improved, worsened, uncertain and unavailable states |
| Author-cautioned PALS points remained interpolatable in an audit collection | Accepted `points` and non-interpolatable `excluded_points` are structurally separated in every series | Artifact invariant and schema tests |
| Reused static output retained obsolete files; an initial staged-replacement fix could target an unsafe directory | Build into a fresh sibling directory, cleanly replace only sentinel-marked generated output, and reject project/source/input ancestors and unmarked nonempty directories | Pre-populated-output, protected-target, and unmarked-directory regression tests |
| LSQR's loose default stopping tolerance produced different terminal coefficients across macOS and Linux, breaking the train-from-source audit | Record LSQR with explicit `1e-12` tolerance and `100000`-iteration cap in the artifacts/schema, keep structure and metadata exact, and allow only `1e-6` relative/`1e-5` absolute audit tolerance | Regression test accepts tiny platform noise and rejects material drift; CI retrains from the checksummed source |
| A group label could inflate nominal independence | Enforce one polymer and topology per group and one group per polymer identifier | Synthetic rejection tests |
| Descriptor inference silently selected the weighted model on typos | Reject every model kind except `base` and `pu-weighted` | Negative inference test |
| Shallow schemas accepted semantically incomplete nested artifacts | Type closed nested structures, source links, series metadata, evaluations and reproducibility fields | Executed Draft 2020-12 validation |
| Version pins and movable Action tags left supply-chain drift | Hash-lock Python distributions and pin Actions to release commit SHAs | CI installs with `--require-hashes` |
| Useful external evidence could be mentioned without a reproducible intake state | Added a schema-validated registry with source status, limitations, and official archive MD5 values | Unit tests and CI execute the registry; optional local checksum audit never auto-downloads large files |
| Migration values could lose censoring or source-file identity during transcription | Curated only explicitly reported exact/range/censored values, recorded dependence and geometry, and preserved the article/supplement MD5 inventory | Schema and tests reject pseudo-exact values, duplicate records, reversed ranges, and training eligibility; all six retrieved supplement PDFs matched the publisher XML MD5 values |

## Remaining evidence gaps—not software bugs

- The 123 PU Tg rows are all from one source and are not formulation records.
- The descriptor-tail holdout is one deterministic descriptor-distance split, not a laboratory- or chemistry-family-held-out benchmark.
- The PALS set contains four papers and seven correlated temperature series; it is not connected-opening training data.
- Source PDFs/images for all figure-digitized PALS observations were recovered. A new public-safe reconstruction records source hashes, axis pixels, selected marker pixels, software, operator/date, and affine transforms for all 35 records. An executable audit verifies complete one-to-one coverage and agreement within each record's digitization tolerance. This reconstruction does not recreate the lost historical clicks; it provides a new independently inspectable extraction.
- An open crosslinked-PU atomistic MD deposit is registered with archive checksums and its archive inventory is checked, but its 25.1 GB of trajectories is not downloaded, independently reproduced, or converted into validated connected-opening labels. The preview confirms crosslinked temperature ramps for the 20% and 100% endpoints; it does not justify claiming ramps for all five production crosslink densities.
- A schema-validated MD pilot protocol now fixes the archive, temperature grid, endpoint scope, grouped evaluation, and acceptance checks. Every physical-analysis check remains pending until the archive is downloaded and analyzed.
- Fifteen explicitly reported narrative-level TDA/MDA migration observations from flexible polyether PU foams are schema-curated with exact, range, dependence, and `<LOQ` semantics. The study does not publish a raw replicate table or matched PALS/connected-opening trajectories and is not a POLLY-MAP training set.
- No validated additive diffusion, partition, or cross-family migrated-mass training dataset exists in this repository.
- The public repository’s source-available license remains a product-owner decision; changing legal reuse rights requires an explicit license choice.

These gaps must remain visible. They should be closed with new evidence, not with synthetic precision or stronger wording.

The five research questions and their current pass/partial/not-tested states are recorded in [`scientific-validation-status.json`](./scientific-validation-status.json); CI rejects an accidental all-pass narrative.
