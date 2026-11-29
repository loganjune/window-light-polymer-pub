# Polly reconnect handover

Updated: 2026-11-28

## Current state

Polly is an exploratory polyurethane research-software prototype:

- Private repository: <https://github.com/loganjune/window-light-polymer>
- Public mirror: <https://github.com/loganjune/window-light-polymer-pub>
- Live static preview: <https://loganjune.github.io/window-light-polymer-pub/>
- Local private checkout: `/Users/pjh/chat/chemical safety/window-light-polymer`
- Local public checkout: `/Users/pjh/chat/chemical safety/window-light-polymer-pub`
- Local preview: <http://127.0.0.1:4175/>

The scientific status is deliberately narrow. Polly has a reproducible descriptor-to-Tg benchmark, a separate literature PALS local-cavity evidence display, and a completed six-trajectory crosslinked-polyether MD pilot. The MD pilot failed its physical-stability check because the CL100 topology and coordinates disagree on one persistent bond. Polly is not a connected-opening, additive-diffusion, migration, leaching, exposure, formulation, processing, or safety predictor.

## Reconnect commands

```bash
cd "/Users/pjh/chat/chemical safety/window-light-polymer"
git status --short
.venv/bin/python -m unittest discover -s tests -v
node --test tests/web_logic.test.mjs
PYTHONPATH=src .venv/bin/python -m window_light_polymer.artifact_audit
PYTHONPATH=src .venv/bin/python -m window_light_polymer.external_evidence
.venv/bin/window-light-polymer
```

Expected local regression result at this revision: **48 Python tests and 4 Node browser-logic tests pass**. The artifact audit retrains the explicitly converged LSQR Tg benchmark from the checksummed source and compares it with the committed model and model card, allowing only documented `1e-6` relative/`1e-5` absolute numeric tolerance for cross-platform linear-algebra noise. The evidence checks execute the registry, migration-curation, recovered PALS-source, MD protocol, and MD-result schemas. Unit tests never download the 25.1 GB MD deposit.

## What is implemented

- Educational TPU and thermoset structure diagrams covering polyether, polyester, PCL, and polycarbonate soft-segment choices.
- A PolyMetriX Tg ridge baseline trained on 7,367 records, including a 123-record PU subset from one upstream source.
- A PU-sample-weighted refit—not modern parameter fine-tuning—with a sealed PU descriptor-tail holdout and general-polymer audit.
- Paired record-bootstrap intervals around the before/after MAE changes. Both intervals include zero; no performance change is established.
- A schema-validated `artifacts/polly-pals-evidence.json` artifact with 63 curated records, 39 numeric local-cavity observations, four source papers, seven polymer series, and 23 observations displayed by default.
- Direct DOI/source links in the evidence panel.
- Descriptor-level Tg inference through `window-light-polymer-predict`; it requires all 28 precomputed descriptors and is not formulation-level inference.
- Hash-locked dependencies, immutable GitHub Action commits, executed JSON Schema checks, Python tests, Node browser-logic tests, and a staged clean static-site build.
- A schema-validated external-evidence registry for a crosslinked-PU atomistic MD deposit and a time-resolved PU-foam diamine migration study. Fifteen explicitly reported migration observations are curated with exact/range/censored semantics, and remain excluded from POLLY-MAP training.
- A reproducible ZIP64 range extractor and optional MDTraj analysis command. The local six-trajectory pilot covers CL20 and CL100 at 50.15, 300.15, and 450.15 K; raw trajectories are git-ignored, while checksums, summaries, and the failure report are public-safe.
- The official Europe PMC supplementary bundle was inspected; all six supplement PDFs matched the MD5 values declared in the publisher XML. The PDFs are not committed.

## Corrections made after executive review

The original implementation optimized for an always-populated chart. When matched evidence was absent, it silently generated a precise-looking Tg-anchored curve from hand-set slopes. This was the root cause of several overclaims. The fallback has been deleted: missing evidence now produces an explicit “not available” state.

Additional corrections:

- A first observation already above the size reference is reported as left-censored (`≤ lower evidence boundary`), not as an observed crossing.
- Two-point PCL evidence is drawn as two observations. Polly does not interpolate across its reported transition.
- The chart is a “visual size comparison,” not an additive-size screen. PALS local-cavity diameter and additive effective diameter are not treated as equivalent transport quantities.
- POLLY-MAP branding is separated from the PALS evidence display.
- The future POLLY-MAP scaffold uses one worst-case residual per held-out chemistry group, rejects inadequate/rank-deficient designs, requires ten groups with topology coverage, and calls its uncertainty a descriptive empirical band. It does not claim conformal coverage.
- “Fine-tuning” was replaced with “PU sample reweighting” or “PU-weighted refit.”
- PolyMetriX `black` is described as uncertain or single-source provenance, not as its lowest/unreliable category.
- PCL-PU is used in the display where the source abbreviation `PCU` would be ambiguous.
- User-facing improvement/worsening claims are derived from the paired 95% interval, never an arbitrary point-change threshold.
- Author-cautioned PALS points are stored under `excluded_points`; no consumer-facing series advertises interpolation through them.
- Static builds stage a clean replacement only for sentinel-marked generated destinations. They reject protected project/source/input ancestors and unmarked nonempty directories, so obsolete files cannot survive a rebuild without risking unrelated data. This is a staged clean swap, not a transactionally atomic filesystem exchange.
- Chemistry groups reject mixed polymer identifiers, mixed topology, and one polymer split across aliases; predictions report fitted-domain warnings and cannot return a negative median opening.
- The future opening-record schema now captures pressure, humidity, morphology, probe definition, replicate count, and target uncertainty for audit.

The root-cause record is `research/executive-review-remediation.md`.

## Evidence boundaries

The default live series are formulation-specific:

- Polyether TPU: PTMG with 5 wt% PEG, 25 wt% hard segment; not generic polyether TPU.
- Polyester TPU: one amorphous PBA-based TPU below the source’s 300 K reliability boundary.
- PCL-PU: two endpoints only, displayed without interpolation.
- “Crosslinked polyether”: a mixed PPO/PCL urethane–urea material, not a neat family representative.
- Polycarbonate-PU: no matched temperature-resolved PALS series; no curve is shown.

PALS estimates local spherical-equivalent cavities. It does not establish a sample-spanning connected path. A serious migration model still needs validated connected-pore metrics, independent MD cells or experiments, additive/probe diffusion, partitioning, and measured migrated mass under defined geometry and boundary conditions.

One suitable external atomistic trajectory deposit is registered with official archive checksums. Ten selected members totaling 2.14 GB were extracted and analyzed: CL20 and CL100 at 50.15, 300.15, and 450.15 K plus their topology/structure pairs. Inventory and basic trajectory integrity passed. Physical stability failed because CL100 bond 30,656–30,658 is defined at 0.13967 nm but remains near 0.26 nm in the supplied `.gro` and all sampled trajectories. The complete 17-temperature ramps, RDF reproduction, connected openings, and independent cells remain outstanding. See `research/md-pilot-report.md` and `artifacts/md-pilot-results.json`.

The experimental paper's explicitly reported migration values are curated with censoring retained, but its raw replicate table is unavailable and it has no matched connected-opening measurements. The recovered PALS figures have been independently re-digitized into five machine-audited calibration projects covering all 35 figure-derived records. These changes close provenance and intake-process gaps, not the external validation gaps.

## Public/private rule

The public mirror may contain source, tests, generated lightweight artifacts, traceable literature evidence, the glossary, remediation record, and roadmap. It must not contain:

- `research/polly-map-invention-disclosure.md`;
- the raw 42 MB PolyMetriX CSV;
- downloaded papers or extracted source images;
- `.venv`, generated package metadata, secrets, credentials, or local configuration.

Before publishing, rebuild artifacts, run Python and Node tests in both repositories, inspect the public staged file list, and ensure the Pages build runs the same tests before deployment.
