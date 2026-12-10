# Window Light Polymer

> **Public, source-available research preview.** Copyright © 2026 Logan June. All rights reserved. Reuse of original project materials requires prior written permission. Third-party materials retain their respective licenses. See [LICENSE](LICENSE).

Meet **Polly**, an interactive, inspectable robot guide to the structural difference between **thermoplastic polyurethane (TPU)** and **thermoset polyurethane**. The project carries forward the visual language of `window-light-scientist` and now includes a deliberately narrow first scientific model: a reproducible polyurethane glass-transition-temperature transfer baseline.

**Live public research preview:** <https://loganjune.github.io/window-light-polymer-pub/>

## What the explorer shows

- Both material families contain urethane linkages, commonly written `—NH—C(=O)—O—`.
- TPU is typically a mostly linear, segmented polymer. Its hard segments can gather into reversible, hydrogen-bonded physical domains while soft segments provide flexibility.
- Thermoset polyurethane is a covalently crosslinked network made with multifunctional reactants. Those network junctions do not melt apart when heated.
- Heating therefore increases chain mobility in a TPU and can permit melt processing, while a thermoset retains its network until thermal damage begins.

The diagrams are deliberately schematic. Real behavior depends on monomer functionality, stoichiometry, segment chemistry, molecular weight, additives, morphology, cure history, moisture, and temperature. This is an educational comparison, not a formulation, processing window, or safety tool.

## First trainable model

The baseline uses the CC BY 4.0 PolyMetriX **Curated Glass Transition Temperature for Polymers** dataset (DOI `10.5281/zenodo.15789599`): 7,367 polymers with 28 full-polymer descriptors and experimental Tg labels. The dataset contains 123 polyurethane records.

The evaluation is designed to expose transfer failures:

1. Train a broad ridge-regression model on non-polyurethane polymers.
2. Select regularization on a general-polymer guard split.
3. Refit with polyurethane sample weights, while limiting allowed damage on the guard split.
4. Evaluate once on a 25-record polyurethane descriptor-tail holdout selected by descriptor distance, with labels hidden during splitting.
5. Audit the same PU-weighted refit on a sealed 663-record general-polymer split.
6. Bootstrap paired record-level error changes to show how uncertain the small before/after differences are.

Current reproduced result:

| Sealed evaluation | Broad model MAE | PU-weighted-refit MAE | Change | Paired 95% interval for change |
| --- | ---: | ---: | ---: | ---: |
| Polyurethane descriptor-tail Tg, 25 records | 26.77 K | 26.65 K | **-0.13 K** | -5.82 to +6.21 K |
| General-polymer audit, 663 records | 44.48 K | 44.98 K | **+0.50 K** | -0.43 to +1.44 K |

Sample reweighting improved the polyurethane validation split, but neither sealed before/after change is established: both paired bootstrap intervals include zero. The point estimates are preserved rather than tuned away. These record-level intervals do not overcome the fact that every PU row comes from one upstream source.

The sealed descriptor-tail set includes specialized azo/chromophore repeat units and should not be read as a representative commodity-TPU benchmark or general out-of-distribution test. It is one deterministic split; laboratory- and chemistry-family-held-out evaluations remain future work.

### Temperature response and distance boundary

The model card reports the observed polyurethane Tg distribution, while the structure explorer's “Apply heat” drawing remains a qualitative educational cue without an Ångström scale. It is not coupled to a molecular simulation or to the PALS chart. The Tg dataset has no 3D coordinates, temperature-indexed trajectories, interatomic-distance labels, density targets or radial-distribution functions, so it cannot train a defensible interatomic-distance predictor. Columns with `distance` in their names are graph/connectivity descriptors rather than Cartesian geometry.

A real distance model requires molecular-dynamics or experimental structural trajectories with temperature, pressure, cell, topology and per-frame coordinates. That requirement is captured in the serious-modeling roadmap.

For additive migration, the intended serious chart is temperature versus the **distribution of accessible free-volume opening diameters**, with the user's additive diameter drawn as a horizontal line. A crossing indicates that a geometrical hopping path may become accessible; it is not, by itself, a leaching prediction. Quantitative migration additionally requires a diffusion coefficient, polymer/additive-to-extractant partition coefficient, starting concentration, material thickness, contact area and exposure time.

### POLLY-MAP research scaffold

The repository includes a topology-aware connected-opening research scaffold. It constrains thermal slopes to be nonnegative, uses different response bases for thermoplastics and thermosets, and excludes complete chemistry groups during error analysis. Correlated temperatures are no longer counted as independent calibration cases: each held-out group contributes one worst-case trajectory score. The resulting band is explicitly **descriptive and empirical**, with no conformal finite-sample coverage claim.

The scaffold rejects fewer than ten independent groups, inconsistent polymer/group identities, mixed topology within a group, insufficient thermoplastic/thermoset coverage, rank-deficient designs, and ill-conditioned designs. Predictions are nonnegative and report when a query leaves the fitted numeric or categorical domain. It is not calibrated: unit tests use synthetic records only. Real training data must follow [research/pu-migrate-opening.schema.json](research/pu-migrate-opening.schema.json), record pressure, humidity, morphology, probe definition, replicates and target uncertainty, and measure validated connected accessibility. Local PALS cavity diameters are not eligible without an independent connectivity mapping. The [research roadmap](research/serious-modeling-roadmap.md) describes the measurements and independent validation needed to test this approach.

The browser loads a separate **literature PALS local-cavity evidence layer**. The evidence set has 63 traceable records, including 39 numeric observations from 4 independent papers and 7 polymer series. Polly keeps papers and formulations separate. It displays 23 accepted observations by default: 5 from a specific PTMG/PEG polyether TPU, 13 from one amorphous polyester TPU below the authors' 300 K reliability boundary, 2 PCL-PU endpoints, and 3 mixed crosslinked PPO/PCL observations. The PCL-PU endpoints are not interpolated across their reported transition. Four higher-temperature polyester observations remain auditable but excluded. Polycarbonate-PU has no matched curve, so Polly displays no estimate rather than inventing a fallback. The PALS evidence is never passed to the connected-opening trainer. Recovered source figures are fingerprinted in a [public-safe source manifest](research/literature/pals-digitization-sources.json); [reconstructed pixel calibrations and selected points](research/literature/pals-redigitization-projects.json) cover all 35 figure-digitized records and are checked against the curated values and tolerances.

### Registered external evidence

The machine-validated [external evidence registry](research/external-evidence.json) records two concrete sources: an open 25.1 GB atomistic crosslinked-PU trajectory deposit and a time-resolved TDA/MDA migration study in flexible polyether PU foams. The complete 17-temperature CL20 and CL100 ramps have now been extracted and analyzed: 34 trajectories and 102 final-window frames. Inventory and trajectory integrity passed, but physical stability failed because one CL100 topology bond is 0.13967 nm while the supplied coordinates remain near 0.26 nm at every temperature.

The connected-opening analysis reports conservative periodic-grid lower bounds, a descriptive monotone temperature smoother, probe-size sensitivity, and a paired endpoint comparison. A three-grid rerun changed one minimum-axis lower bound from 0.552 to 1.074 Å, so the 0.05 nm production values are not presented as converged pore diameters. CL100 remains diagnostic-only and cannot be used as a stability-qualified training label. The public-safe [full-ramp result](artifacts/md-full-ramp-openings.json), [report](research/md-full-ramp-opening-report.md), and [grid-sensitivity record](research/md-connected-opening-grid-sensitivity.json) preserve those limits. The [CL100 anomaly audit](research/md-cl100-anomaly-resolution.md) localizes the source-package mismatch, records a machine-readable [reproduction](artifacts/md-cl100-anomaly-audit.json), and defines what corrected evidence would clear it without weakening the diagnostic. The earlier [pilot result](artifacts/md-pilot-results.json) and [pilot report](research/md-pilot-report.md) remain as the audit trail. The [scientific validation matrix](research/scientific-validation-status.json) answers the five serious-model questions.

A preregistered [independent GROMACS diagnostic](research/md-independent-diagnostic/report.md) now executes new CL20 and CL100 minimizations and 10 ps NVT smoke tests from the deposited standalone inputs. Both runs completed, but CL100 bond 30,656–30,658 remained at 0.259565 nm versus its 0.13967 nm equilibrium length and failed the unchanged 0.08 nm deviation diagnostic. The [machine-readable result](artifacts/md-independent-diagnostic.json) fingerprints all local raw outputs. This is an independent execution, not an independent network realization or a reproduction of the missing source production TPR.

An [OpenMM cross-engine diagnostic](research/md-openmm-cross-engine/report.md) independently reached the same short-run result. The audit retains two failed setup attempts: direct GROMACS-topology import omitted bonded periodic geometry, and OpenMM constraints could not represent 703 hydrogen bonds split across the periodic CL100 network. After explicitly restoring periodic bonded semantics and using disclosed flexible bonds, both 10 ps runs completed with finite states. CL100 ended at 0.259896 nm—only 0.000331 nm from GROMACS—and still failed the unchanged threshold. The [public-safe artifact](artifacts/md-openmm-cross-engine.json) preserves the three-protocol correction trail. This corroborates the standalone-input failure but does not clear the source trajectories or validate migration.

For the migration study, Polly now preserves 15 explicitly reported narrative-level observations in a separate [schema-validated curation](research/literature/pu-diamine-migration-evidence.json). Exact values, ranges, summary-level dependence, and `<LOQ` censoring remain distinct; no half-LOQ pseudo-observation is invented. This is useful external validation design evidence, not POLLY-MAP training data: it has no matched connected-opening trajectory, partition coefficient, raw replicate table, or independent laboratory replication.

```bash
window-light-polymer-external-evidence-audit
window-light-polymer-digitization-audit
window-light-polymer-md-pilot-audit
# Optional local MD tooling; raw trajectories remain git-ignored:
pip install -e '.[md]'
window-light-polymer-md-analyze --input-root data/md/pinto-2026
window-light-polymer-opening-model
# After a full manual archive download:
window-light-polymer-external-evidence-audit --archive-dir path/to/archives
window-light-polymer-md-pilot-audit --archive-dir path/to/archives
```

```bash
window-light-polymer-literature-proxy

window-light-polymer-migration-train \
  --dataset path/to/temperature-indexed-opening-records.jsonl
```

All 123 polyurethane records come from the same upstream source (`GREA`) and have the dataset's `black` reliability label, which PolyMetriX describes as uncertain or single-source provenance; `red` is its unreliable class. This is enough for a first benchmark, not a formulation model. The next research phases are specified in [research/serious-modeling-roadmap.md](research/serious-modeling-roadmap.md).

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --require-hashes -r requirements.lock
python -m pip install --no-deps --no-build-isolation -e .
window-light-polymer-fetch
window-light-polymer-train
window-light-polymer
```

Open <http://127.0.0.1:4175>.

## Build the static research preview

Polly can be published without a Python server. The static build executes packaged Draft 2020-12 JSON Schemas and bundles the Tg model card, literature PALS evidence, scientific validation status, and full-ramp MD connected-opening artifact alongside the browser assets:

```bash
window-light-polymer-static-build --output _site
python -m http.server 4176 --directory _site
```

The published interface is explicitly labeled as an exploratory PALS/free-volume proxy, not a validated additive-
migration, leaching, exposure, or safety model. Public feedback is directed to the public repository's research-feedback
issue template so data suggestions and scientific criticism remain reproducible and inspectable.

## Test

```bash
python -m unittest discover -s tests -v
node --test tests/web_logic.test.mjs
window-light-polymer-artifact-audit
window-light-polymer-external-evidence-audit
```

CI uses the same hash-locked environment, pins GitHub Actions to immutable release commits, reruns both test suites, and retrains the Tg artifact from the checksummed source before accepting a change.

## Repository layout

```text
src/window_light_polymer/server.py  standard-library static server and health endpoint
src/window_light_polymer/data.py    download, checksum and dataset parser
src/window_light_polymer/model.py   deterministic splits, transfer fit and audits
src/window_light_polymer/train.py   reproducible training command
src/window_light_polymer/migration.py connected-opening scaffold and descriptive group-held-out error band
src/window_light_polymer/migration_train.py POLLY-MAP training command
src/window_light_polymer/literature_proxy.py curated PALS evidence artifact builder
src/window_light_polymer/static_site.py schema-validated static-site packager
src/window_light_polymer/artifact_audit.py train-from-source artifact comparison
src/window_light_polymer/external_evidence.py external-source registry and archive checksum audit
src/window_light_polymer/remote_zip.py selective CRC/SHA-verified ZIP64 range extraction
src/window_light_polymer/md_analysis.py trajectory integrity, density and packing diagnostics
src/window_light_polymer/md_anomaly.py localized topology/coordinate anomaly audit
src/window_light_polymer/connected_opening.py periodic grid connected-opening analysis
src/window_light_polymer/opening_model.py full-ramp descriptive model and sensitivity summary
src/window_light_polymer/predict.py descriptor-level Tg inference command
src/window_light_polymer/web/       interactive structure explorer
artifacts/                           model coefficients and complete model card
research/                            serious-modeling roadmap
tests/                               Python and browser-logic regression checks
```
