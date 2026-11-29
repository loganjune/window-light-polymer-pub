# Polly website credibility review

Date: 2026-11-29  
Lens: hiring manager for scientific software, experienced research engineer, and computational-polymer reviewer  
Reviewed: live GitHub Pages site, private and public repositories, generated artifacts, validation matrix, evidence registry, tests, CI configuration, the MD pilot, and the completed full-ramp connected-opening analysis

## Executive verdict

Polly is an **interview-worthy research-software prototype**, especially for a research engineering, scientific data, or early-career scientific-ML role. Its strongest signal is not the model accuracy; it is the willingness to preserve null results, missing evidence, provenance, censoring, and a failed physical-stability check. The reproducibility work is substantially better than a typical portfolio demo.

It is **not yet credible as a polyurethane migration predictor, a general polyurethane property model, or proof of senior-level computational-polymer validation**. The live website now separates the structure selector, PALS chart, and fixed Tg benchmark more clearly, but it still contains public statements that conflict with the repository's own machine-readable status. It also computes a size “comparison threshold” after correctly stating that the two plotted sizes are not automatically comparable transport quantities. A technical hiring manager is likely to notice that contradiction.

The best portfolio description today is:

> An auditable polyurethane research-software scaffold combining an educational structure explorer, a small literature PALS evidence display, a reproducible Tg transfer baseline, and an in-progress MD validation program. It deliberately does not claim additive migration or leaching prediction.

## Same-day remediation status

The review below records the gaps as found. The highest-risk presentation issues were corrected after review:

- the live five-question table is now rendered from the schema-validated scientific-status artifact;
- the PALS/additive crossing-temperature calculation was removed, and the UI states that no transport threshold can be inferred;
- the website now surfaces the 34-trajectory ramp, persistent CL100 failure, and grid-resolution limitation;
- the public README now uses public-preview licensing language and no longer links to the excluded private disclosure;
- the handover no longer hardcodes test counts that can drift.

Remaining concerns include formulation breadth, adaptive-axis comparison risk, uncertainty semantics, independent cells, transient-path analysis, real-browser/accessibility coverage, and matched migration validation.

## What was verified

- The live site and current source place the structure-linked PALS panel before the separate, fixed Tg benchmark.
- The private and public web directories match at the reviewed revision.
- **60 Python tests** and **5 Node browser-logic tests** pass after the full-ramp analysis additions.
- The Tg model and model card reproduce from the checksummed PolyMetriX source.
- The external-evidence audit validates 2 registered sources and 15 curated migration observations.
- The digitization audit covers 5 reconstructed projects and all 35 figure-derived records.
- The MD pilot audit preserves its historical failure. The full-ramp artifact covers 34 trajectories and 102 final-window frames while retaining the CL100 failure.
- GitHub CI uses hash-locked Python dependencies, commit-pinned Actions, schema validation, artifact reproduction, and a test-gated Pages deployment.
- The scientific status remains one failed, one not-tested, and three partial checks. The complete 17-temperature analysis is now public-safe evidence, but it remains one simulation study with one network realization per condition.

## Strong credibility signals

### Scientific restraint

The banner, chart boundary, README, model card, and validation matrix repeatedly state that Polly does not predict migration, leaching, exposure, or safety. Missing PALS combinations produce no curve. Two-point evidence is not interpolated. Author-cautioned observations are excluded from the live interpolation but retained for audit. Those are good scientific decisions.

### Negative results are retained

The PU-weighted Tg refit changes sealed PU MAE by only -0.13 K, with a paired interval spanning -5.82 to +6.21 K. The general-audit change also has an interval spanning zero. The CL100 MD topology/coordinate mismatch is reported as a physical-stability failure instead of being tuned away. This is unusually credible portfolio behavior.

### Reproducible data handling

The project records source identities, checksums, schemas, digitization calibrations, extraction tolerances, censored migration values, and generated artifacts. The selective ZIP64 extraction and the decision not to treat PALS local cavities as connected-opening labels are technically sensible.

### Engineering foundations

The code has deterministic splits, input validation, applicability warnings, protected static builds, test-gated deployment, and a clear public/private mirroring rule. This demonstrates useful research-engineering judgment even though the scientific dataset is not yet sufficient.

## Critical website credibility gaps

### P0 — The public five-question table contradicts the recorded scientific status

The live table is hardcoded in `src/window_light_polymer/web/index.html`; it is not generated from `research/scientific-validation-status.json`.

Specific conflicts:

| Website statement | Recorded project status | Why a reviewer will object |
| --- | --- | --- |
| “Meaningful downstream task — Partial — Held-out polyurethane Tg prediction” | `downstream_task: not_tested` | Predicting the same Tg target on a holdout is an evaluation task, not a chemically meaningful downstream validation of the PALS/opening/migration concept. |
| “Physical stability — Not yet — No energy, force or dynamics model” | `physical_stability: failed` | A dynamics pilot now exists, and its CL100 stability check failed. “Not yet” hides the most important negative result. |
| “Reproducibility — Code-level — legacy digitization projects remain missing” | Reconstructed digitization audit is complete; overall reproducibility remains `partial` | The sentence is factually stale in one direction and too confident in another. The missing items are now full MD reproduction and independent experimental validation. |
| “Sample-reweighting tradeoff — Measured” | `regime_tradeoff: partial` | The measurements exist, but neither before/after change is established and all PU records come from one upstream source. |

**Required correction:** bundle the scientific-validation JSON into the static site and render the table from it. Add a regression test that compares every public status and finding with the machine-readable record. Do not maintain a second hand-written truth table.

### P0 — The additive-size interaction implies a transport threshold that the caveat disclaims

The site correctly says that a PALS spherical-equivalent local cavity and an additive effective diameter are not automatically comparable. It nevertheless computes and displays statements such as “comparison threshold is ≤ 268 K.” That turns an illustrative overlay into a precise-looking mechanistic result.

A polymer or transport specialist can reasonably ask: threshold for what—local occupancy, connected hopping, diffusion, partitioning, or migrated mass? Polly has evidence for none of those mappings.

**Required correction:** until a PALS-to-connected-opening calibration exists, remove the calculated crossing/threshold result. Keep the horizontal line only as an explicitly non-inferential visual reference, or replace the result with “No transport threshold can be inferred from these quantities.” If the interaction remains, require a named diameter definition such as kinetic, hydrodynamic, or simulation-probe diameter.

### P0 — The live site does not surface the MD failure

The README and repository preserve the CL100 failure, but the website's primary scientific-status experience does not show it. A visitor can leave believing that physical stability has simply not been attempted.

**Required correction:** add a compact “Current validation status” block showing the completed 34-trajectory ramp, the failed CL100 topology/coordinate check at all 17 temperatures, material grid-resolution sensitivity, and the remaining independent-cell and experimental work. Link directly to the public full-ramp report and machine-readable result.

## High-priority scientific and product gaps

### P1 — The chart presents family selections more broadly than the evidence supports

Only four of the eight architecture/family combinations have numeric curves:

- thermoplastic polyether;
- thermoplastic polyester;
- thermoplastic polycaprolactone;
- thermoset polyether.

The thermoset-polyether curve is actually a mixed PPO/PCL urethane–urea formulation. The thermoplastic-polyether default is a specific PTMG/PEG/MDI/BDO formulation. Those details are visible, but the large selector labels can still make the curves look representative of entire families.

**Required correction:** lead with the formulation or series name, then show the broad family as metadata. Add a visible “1 formulation, 1 paper” style badge. Where three eligible polyether series exist, expose a series selector or small-multiple view instead of silently choosing the most temperature-resolved series.

### P1 — The adaptive y-axis can exaggerate differences and blocks cross-curve comparison

An evidence-focused axis makes a nearly flat curve readable, but every selection can receive a different range. A visitor switching materials may interpret the apparent slopes as comparable when they are not.

**Required correction:** display the numeric y-range prominently and offer a “fixed comparison scale” toggle. Do not encourage between-material visual comparison on independently rescaled axes.

### P1 — The uncertainty band is not explained adequately

The evidence artifact may use reported uncertainty, digitization tolerance, or null uncertainty. The chart does not clearly distinguish these from a predictive confidence interval. A band assembled from point tolerances and linearly interpolated values is not model uncertainty.

**Required correction:** label each series' uncertainty source in the chart legend and source panel. Use different rendering for experimental uncertainty, digitization tolerance, and unavailable uncertainty. Never call this a prediction interval.

### P1 — The project narrative contains four distinct products without a concise systems explanation

The site combines:

1. a schematic structure educator;
2. a literature PALS viewer;
3. an unrelated descriptor-to-Tg benchmark; and
4. a future connected-opening/migration research program.

The reordered page helps, but a visitor still has to infer why the Tg model belongs beside the PALS viewer and which components exchange data. They currently do not.

**Required correction:** add a one-screen architecture/status diagram stating “educational,” “literature evidence,” “trained baseline,” and “planned/experimental” with arrows only where a real data dependency exists. Explicitly state that the Tg benchmark does not drive the PALS chart or MD pipeline.

### P1 — The current evidence cannot support the intended predictor

- The Tg benchmark has 123 PU records, all from one upstream source and all carrying uncertain/single-source provenance.
- The PALS set has 39 numeric observations from 4 papers and 7 correlated series; only 23 points appear in default curves.
- The migration curation contains 15 narrative-level observations without a matched opening trajectory or raw replicate table.
- The MD evidence is one crosslinked-polyether study, one network realization per condition, two crosslink endpoints, 17 temperatures per endpoint, and three correlated final-window samples per temperature.
- No TPU MD family, independent cell, matched additive diffusion, partition coefficient, or migrated-mass dataset is available.

This is enough for a scaffold and literature viewer, not training or external validation of POLLY-MAP.

## Public-repository and documentation gaps

### P1 — Public licensing and audience language conflict

The public README opens with “Authorized collaborators only” and says the repository is shared solely with expressly authorized collaborators. The public license instead describes a publicly visible, source-available portfolio showcase. Both can preserve all rights, but the audience statements conflict and look like an unreviewed private-to-public copy.

**Required correction:** give the public README a public-specific introduction consistent with the license. Keep the private collaborator warning only in the private repository.

### P1 — The public README contains a broken private-file link

The public README links to `research/polly-map-invention-disclosure.md`, but that private file is intentionally absent from the public repository.

**Required correction:** replace the link with plain text stating that an internal disclosure exists, or remove the sentence from the public README. Add an automated local-link check to CI.

### P1 — Memory/handover records are stale

`HANDOVER.md` formerly hardcoded stale test counts; it now instructs the reader to run the suites rather than trust a hand-maintained number. The website still says digitization projects are missing even though the reconstruction audit is complete. That discrepancy directly undermines the project's reproducibility message.

**Required correction:** generate a release-status block from tests/artifacts, or make CI fail when documented counts and public validation states drift. The handover should distinguish committed evidence from active, uncommitted MD transfers.

### P2 — Portfolio/research packaging is incomplete

There is no tagged release, citation file, changelog, contribution guide, security policy, or formal data/model card landing page. The repository is still version `0.1.0`. These omissions are acceptable for an active prototype but reduce senior-level polish.

## Engineering gaps a hiring manager may probe

- Browser tests cover pure logic but not real user flows. There is no end-to-end test that changes architecture/family selections and verifies the visible curve, missing-data state, source, axis, and status copy.
- There is no automated accessibility audit, keyboard-flow test, cross-browser test, or visual regression test.
- CI did not catch the broken public-only link or semantic disagreement between the website and validation JSON.
- The MD optional dependency and raw-data workflow are not containerized; environment, hardware, and GROMACS/runtime provenance remain incomplete for an independent full rerun.
- The ridge baseline is transparent but not state of the art. The roadmap names appropriate graph/pretrained and group-aware comparisons, but none has been executed.
- One deterministic descriptor-tail split is not a substitute for repeated chemistry-family, laboratory, or formulation-group holdouts.

## User and computer mistakes

### Conceptual mistakes made during product definition

The original idea treated “subatomic/interatomic distance becoming too small during melting” as the driver of additive loss. That is not a defensible migration mechanism. Heating generally increases mobility and can enlarge or connect transient free volume; additive transport also depends on chemical affinity, morphology, crystallinity, diffusion, partitioning, concentration, geometry, time, and receiving phase. The current repository has largely corrected this by using local PALS cavities as evidence and reserving connected openings, diffusion, and partitioning for future work.

Broad family choices—polyether, polyester, PCL, and polycarbonate—were also initially treated as if one curve could represent each category. The current evidence is formulation-specific and too sparse for that generalization.

### Mistakes introduced by the computer implementation

Earlier versions invented polished fallback curves for missing evidence and overstated a local cavity as an opening. Those were corrected. The remaining computer-generated problems share the same root cause: public copy and interaction states are duplicated rather than derived from one evidence/status source.

Current examples are the stale five-question table, stale digitization sentence, private README text copied to the public repository, broken private link, and calculated “comparison threshold” that conflicts with the scientific caveat. These are not signs that more prose is needed; they are signs that claim-bearing UI must be generated and tested from validated artifacts.

## Hiring decision by role

| Role | Current signal |
| --- | --- |
| Research software engineer | **Strong interview artifact.** Good provenance, schemas, tests, CI, failure preservation, and data-boundary judgment. |
| Scientific data engineer | **Strong-to-moderate.** Curation and audit design are credible; source breadth and independent reproduction remain limited. |
| Junior/mid computational polymer scientist | **Promising.** Shows the right questions and improving restraint, but needs deeper simulation validation and formulation knowledge. |
| Senior scientific ML / computational materials scientist | **Not yet sufficient as a flagship result.** No independent family-held-out benchmark, no modern representation comparison, and no validated downstream predictor. |
| Front-end/product engineer | **Visually polished prototype, incomplete quality envelope.** Real-browser, accessibility, responsive, and visual regression coverage are missing. |

## Recommended order of work

### Before presenting the site in an interview

1. Make the validation matrix the single source of truth for the live status table.
2. Remove the PALS/additive crossing-temperature calculation until quantities are calibrated.
3. Surface the failed MD pilot on the website.
4. Fix public README/license language, the broken private link, and stale handover counts.
5. Add an end-to-end test for all eight selector combinations and an automated link/accessibility check.

### Next product-quality pass

1. Add formulation/series selection and explicit uncertainty semantics.
2. Add fixed/adaptive y-axis modes and prevent unsupported cross-series visual comparison.
3. Add a compact architecture/status explanation connecting—or explicitly separating—the four project layers.
4. Create a tagged research-preview release with citation, changelog, contribution, and model/data-card entry points.

### Research required before stronger claims

1. Reconcile or replace the failed CL100 topology/coordinate inputs before any stability pass.
2. Converge the connected-opening grid and add pathway-lifetime and rare/transient-path analysis.
3. Add independent cells and TPU plus multiple chemistry families.
4. Add matched additive diffusion and partition evidence.
5. Validate against independent migrated-mass experiments.
6. Rebenchmark Tg with chemistry/laboratory group splits and modern polymer representations.

## Bottom line

Polly is already credible as a **transparent research process and software-engineering portfolio piece**. It is not credible as the predictor originally imagined, and the website should stop implying a size threshold until the missing physics and validation exist. Fixing the public status contradictions is the fastest, highest-value improvement: it will make the interface reflect the unusually careful work already present in the repository.
