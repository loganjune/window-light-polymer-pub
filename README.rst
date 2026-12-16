Window Light Polymer
====================

**Which polyurethane measurements can support a prediction?** Polly traces experimental observations to their sources and flags simulation inputs that fail physical checks. Choose a polymer in the `live explorer <https://loganjune.github.io/window-light-polymer-pub/>`__ to see the available measurements and where the evidence runs out.

A bond that failed in two simulation engines
--------------------------------------------

In a published crosslinked polyurethane dataset, the topology specifies a bond length of 0.13967 nm. After separate 10 ps runs in GROMACS and OpenMM, the same bond remained near 0.260 nm. Both deviations exceeded the 0.08 nm threshold. CL100 remains available for diagnosis and is excluded from training.

.. image:: figures/bond.png
   :alt: The same CL100 bond remains near 0.260 nm in GROMACS and OpenMM, compared with 0.13967 nm at equilibrium.

Both runs used the same deposited cell. The engines handled constraints differently. The result identifies a problem with those inputs and leaves the original production trajectory unresolved.

`Anomaly audit <research/md-cl100-anomaly-resolution.rst>`__ · `GROMACS results <research/md-independent-diagnostic/report.rst>`__ · `OpenMM results <research/md-openmm-cross-engine/report.rst>`__

From source figures to usable measurements
------------------------------------------

The pipeline traces positron annihilation lifetime spectroscopy (PALS) observations to paper, formulation and temperature. It tracks 39 numeric observations across seven series from four papers. The viewer separates excluded points and shows gaps for unsupported chemistries. PALS estimates local cavity size. Establishing a connected pathway or predicting leaching requires additional evidence.

.. image:: figures/pals.png
   :alt: A matched polyether series in the live PALS viewer with temperature controls and a source citation.

`Figure calibration <research/literature/pals-redigitization-projects.json>`__ · `Curation rules <research/literature/pu-free-volume-curation.rst>`__ · `Quality checks <research/evidence-quality.rst>`__ · `Full temperature ramp <research/md-full-ramp-opening-report.rst>`__

Glass-transition benchmark
--------------------------

The baseline uses the CC BY 4.0 PolyMetriX **Curated Glass Transition Temperature for Polymers** dataset (DOI ``10.5281/zenodo.15789599``): 7,367 polymers with 28 full-polymer descriptors and experimental Tg labels. The dataset contains 123 polyurethane records.

The evaluation tests how well the model transfers to unfamiliar polymers.

1. Train a broad ridge-regression model on non-polyurethane polymers.
2. Select regularization on a general-polymer guard split.
3. Refit with polyurethane sample weights, while limiting allowed damage on the guard split.
4. Evaluate once on a 25-record polyurethane descriptor-tail holdout selected by descriptor distance, with labels hidden during splitting.
5. Audit the same PU-weighted refit on a sealed 663-record general-polymer split.
6. Bootstrap paired record-level error changes to show how uncertain the small before/after differences are.

=========================================== =============== ===================== =========== ==============================
Sealed evaluation                           Broad model MAE PU-weighted-refit MAE Change      Paired 95% interval for change
=========================================== =============== ===================== =========== ==============================
Polyurethane descriptor-tail Tg, 25 records 26.77 K         26.65 K               **-0.13 K** -5.82 to +6.21 K
General-polymer audit, 663 records          44.48 K         44.98 K               **+0.50 K** -0.43 to +1.44 K
=========================================== =============== ===================== =========== ==============================

Sample reweighting improved the polyurethane validation split, but neither sealed before/after change is established: both paired bootstrap intervals include zero. The point estimates are preserved rather than tuned away. These record-level intervals do not overcome the fact that every PU row comes from one upstream source.

The sealed descriptor-tail set includes specialized azo/chromophore repeat units and should not be read as a representative commodity-TPU benchmark or general out-of-distribution test. It is one deterministic split; laboratory- and chemistry-family-held-out evaluations remain future work.

Run locally
-----------

.. code:: bash

   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --require-hashes -r requirements.lock
   python -m pip install --no-deps --no-build-isolation -e .
   window-light-polymer-fetch
   window-light-polymer-train
   window-light-polymer

Open http://127.0.0.1:4175.

Build the static research preview
---------------------------------

Polly can be published without a Python server. The static build executes packaged Draft 2020-12 JSON Schemas and bundles the Tg model card, literature PALS evidence, scientific validation status, and full-ramp MD connected-opening artifact alongside the browser assets:

.. code:: bash

   window-light-polymer-static-build --output _site
   python -m http.server 4176 --directory _site

The explorer covers PALS and free volume. Migration, exposure and safety estimates require separate validation. Use the research feedback form in the explorer to suggest a dataset or report a problem.

Test
----

.. code:: bash

   python -m unittest discover -s tests -v
   node --test tests/web_logic.test.mjs
   window-light-polymer-artifact-audit
   window-light-polymer-external-evidence-audit

CI uses the same hash-locked environment, pins GitHub Actions to immutable release commits, reruns both test suites, and retrains the Tg artifact from the checksummed source before accepting a change.

Further evidence
----------------

`Research plan <research/serious-modeling-roadmap.rst>`__ · `Glossary <research/polly-eli5-glossary.rst>`__ · `External sources <research/external-evidence.json>`__ · `Migration observations <research/literature/pu-diamine-migration-evidence.json>`__ · `Validation status <research/scientific-validation-status.json>`__

The connected-opening model is a research scaffold tested on synthetic groups. It requires independent trajectories with measured connectivity. The `input schema <research/pu-migrate-opening.schema.json>`__ describes those requirements. The `pilot report <research/md-pilot-report.rst>`__ and `grid sensitivity analysis <research/md-connected-opening-grid-sensitivity.json>`__ document limits on the current estimates.

.. code:: bash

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

.. code:: bash

   window-light-polymer-literature-proxy

   window-light-polymer-migration-train \
     --dataset path/to/temperature-indexed-opening-records.jsonl

All 123 polyurethane records come from the same upstream source (``GREA``) and have the dataset's ``black`` reliability label, which PolyMetriX describes as uncertain or single-source provenance; ``red`` is its unreliable class. This is enough for a first benchmark, not a formulation model. The next research phases are specified in `research/serious-modeling-roadmap.rst <research/serious-modeling-roadmap.rst>`__.

Related projects
----------------

`LiPS-25 benchmark <https://github.com/loganjune/molly-materials-lab-pub>`__ · `Molecular dipoles <https://github.com/loganjune/window-light-scientist-pub>`__

AI tools assisted with code review, testing and documentation. See the `license <LICENSE>`__ for reuse terms.
