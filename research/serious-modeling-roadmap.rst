Polly serious-modeling roadmap
==============================

The first Tg transfer baseline is intentionally narrow. It establishes a reproducible training and evaluation spine without claiming that repeat-unit descriptors capture polyurethane formulations or cured networks.

+-------------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------+----------------------------------------------------------------------------------------------------------+-------------------------------------------------------------------+
| Scientific question                                         | First model                                                                                                                             | Serious-modeling requirement                                                                             | Evidence needed before claiming success                           |
+=============================================================+=========================================================================================================================================+==========================================================================================================+===================================================================+
| Chemically meaningful downstream task                       | Held-out polyurethane Tg prediction                                                                                                     | Add tensile strength, modulus, elongation, DMA, swelling/gel fraction, density and decomposition targets | Chemistry-family and laboratory-held-out results with uncertainty |
+-------------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------+----------------------------------------------------------------------------------------------------------+-------------------------------------------------------------------+
| Disorder and unusual conditions                             | Descriptor-tail holdout only                                                                                                            | Atomistic or coarse-grained ensembles across temperature, humidity, strain, morphology and cure states   | Performance by condition and distance from training distribution  |
+-------------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------+----------------------------------------------------------------------------------------------------------+-------------------------------------------------------------------+
| Physical stability                                          | Not modeled                                                                                                                             | Energy/force model or validated MD with bond, density, clash, drift and long-trajectory checks           | Stability audits and comparison with experimental observables     |
+-------------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------+----------------------------------------------------------------------------------------------------------+-------------------------------------------------------------------+
| Sample reweighting helps one regime without harming another | PU validation plus sealed general-polymer audit and paired record-bootstrap intervals                                                   | Matrix across TPU, foams, coatings, elastomers and thermosets                                            | Before/after metrics and uncertainty for every regime             |
+-------------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------+----------------------------------------------------------------------------------------------------------+-------------------------------------------------------------------+
| Reproducibility                                             | DOI, checksum, deterministic splits, locked dependencies, executed schemas, coefficients, commands and train-from-source artifact audit | Container, hardware record and archived raw digitization projects                                        | Independent rerun reproducing splits and metrics within tolerance |
+-------------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------+----------------------------------------------------------------------------------------------------------+-------------------------------------------------------------------+

Data representation required for thermosets
-------------------------------------------

A repeat-unit SMILES is not enough. Each serious record should include:

- isocyanate, polyol, chain extender and crosslinker structures;
- reactant functionality, equivalent weights and molecular-weight distributions;
- NCO/OH index, hard/soft-segment ratio and stoichiometry;
- catalyst, surfactant, blowing agent, filler and other additives;
- mixing, cure, annealing, humidity and specimen history;
- network descriptors such as gel fraction and crosslink density;
- the measurement method and conditions attached to every target.

State-of-the-art comparison
---------------------------

The ridge model is a transparent baseline, not a state-of-the-art polymer representation. A serious benchmark should compare it with:

- PolyMetriX hierarchy-aware features with its implemented ``TgSplitter``, plus the MOFDScribe Kennard–Stone and LOCO splitters documented by PolyMetriX, followed by a Polly-specific chemistry-family and laboratory grouping layer: https://lamalab-org.github.io/PolyMetriX/ and https://lamalab-org.github.io/PolyMetriX/splitters/;
- pretrained polymer representations such as `TransPolymer <https://www.nature.com/articles/s41524-023-01016-5>`__ and `polyBERT <https://doi.org/10.1038/s41467-023-39868-6>`__;
- graph, tree, and pretrained baselines on modern multi-property benchmarks such as `PolyBench26 <https://arxiv.org/abs/2609.27036>`__;
- automated polymer MD workflows such as `RadonPy <https://www.nature.com/articles/s41524-022-00906-4>`__;
- connected-pore analysis that distinguishes largest local cavity from largest traversable free sphere, as in `Zeo++ <https://doi.org/10.1016/j.micromeso.2011.08.020>`__; and
- integrated simulation, Bayesian optimization, and experimental validation workflows such as `SPACIER <https://doi.org/10.1038/s41524-024-01492-3>`__.

Any future calibrated uncertainty should use a justified hierarchical or group-level method rather than treating temperatures from one formulation as independent. One relevant reference is `Dunn, Wasserman, and Ramdas on distribution-free prediction sets with random effects <https://doi.org/10.1080/01621459.2022.2060112>`__.

Proposed phases
---------------

1. Curate a polyurethane formulation schema and 50–100 fully sourced pilot records.
2. Rebenchmark Tg with PolyMetriX ``TgSplitter``, the documented MOFDScribe Kennard–Stone and LOCO splitters, plus explicit chemistry-family/laboratory grouping, tree/graph/pretrained baselines, and confidence intervals.
3. Reconcile the failed CL100 topology/coordinate bond check from the complete 17-temperature CL20/CL100 analysis (DOI `10.5281/zenodo.21986975 <https://doi.org/10.5281/zenodo.21986975>`__), reproduce RDF observables, and add 5–10 independently initialized cells for one precisely defined formulation per selected family. The deposit alone is one study and must not be presented as cross-family validation.
4. Extend the completed 102-frame static connected-opening diagnostic with converged spatial grids, pathway lifetimes, and rare/transient opening events. Retain complete trajectories as evaluation groups rather than treating static per-frame pore size as transport.
5. Simulate one or two known additives plus a small size/interaction probe grid; estimate diffusion and partitioning separately.
6. Add thermoset network construction and physical-stability audits.
7. Compare against independent migrated-mass experiments, then run laboratory- and chemistry-family-held-out evaluation and archive the benchmark.

The `external evidence registry <external-evidence.json>`__ records download/extraction status and limitations. Fifteen explicitly reported observations from its flexible-foam TDA/MDA study are preserved in a `schema-validated curation <literature/pu-diamine-migration-evidence.json>`__, with ranges, summary dependence, ``<LOQ`` censoring, and conflicts of interest retained. They are useful for designing the first migrated-mass check, but are not a general additive dataset or a matched POLLY-MAP training set.

Data contract for temperature-dependent distances
-------------------------------------------------

The Tg table cannot supervise atomic geometry. A trainable distance model needs a separate trajectory table:

========================================================= ============================================================
Required field                                            Why it is needed
========================================================= ============================================================
Per-frame atomic coordinates and simulation cell          Defines real distances in Å and periodic neighbors
Atom identities, bonds and network topology               Distinguishes bonded geometry from nonbonded segment spacing
Temperature, pressure and ensemble                        Attaches each geometry to a thermodynamic condition
Formulation, cure state and morphology                    Separates TPU softening from a thermoset network response
Force field or electronic-structure method                Makes generated labels traceable and comparable
Density, energy, forces and radial-distribution functions Supports physical-stability and structural validation
========================================================= ============================================================

Evaluation must hold out chemistry families and entire trajectories—not random frames from trajectories also present in training. Report bonded-distance errors, radial-distribution errors, density versus temperature, long-run stability and uncertainty separately.

Additive-migration model
------------------------

The useful geometric quantity is not one interatomic distance. It is the distribution of connected, probe-accessible free-volume openings at each temperature. The proposed chart is:

- **x-axis:** temperature, with Tg and any thermoplastic melting interval shown separately;
- **y-axis:** accessible-opening diameter in Å, reported as a distribution or uncertainty band;
- **overlay:** a user-supplied additive kinetic or hydrodynamic diameter;
- **geometric result:** the temperatures where an opening path becomes plausible;
- **migration result:** additive diffusion coefficient and predicted mass transfer versus time.

The size-line crossing must not be labeled “leaching.” It ignores chemical affinity, concentration, crystallinity, crosslink density and the receiving phase.

+----------------------------------+---------------------------------------------------------------------------------+----------------------------------------------------------------------------------------+
| Layer                            | Method                                                                          | Output                                                                                 |
+==================================+=================================================================================+========================================================================================+
| Local chemistry                  | DFT on representative urethane, soft-segment and additive fragments             | Charges, torsions and polymer–additive interaction energies for force-field validation |
+----------------------------------+---------------------------------------------------------------------------------+----------------------------------------------------------------------------------------+
| Temperature-dependent morphology | All-atom MD, then validated coarse-grained MD for longer times and larger cells | Density, Tg/melting behavior, free-volume opening distribution and morphology          |
+----------------------------------+---------------------------------------------------------------------------------+----------------------------------------------------------------------------------------+
| Additive motion                  | MD or enhanced sampling with additive probes spanning size and chemistry        | Mean-square displacement, hopping barriers and diffusion coefficient D(T)              |
+----------------------------------+---------------------------------------------------------------------------------+----------------------------------------------------------------------------------------+
| Leaching boundary                | Experiment or free-energy/solvation calculation                                 | Polymer/receiving-phase partition coefficient K                                        |
+----------------------------------+---------------------------------------------------------------------------------+----------------------------------------------------------------------------------------+
| Product-scale transport          | Fickian or validated non-Fickian continuum model                                | Migrated mass versus time, thickness, temperature and contact condition                |
+----------------------------------+---------------------------------------------------------------------------------+----------------------------------------------------------------------------------------+

What can be done when the additive identity is unknown
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Size alone supports a conservative **geometric screen**, not a material-specific migration prediction. Use probe beads covering a size grid and at least a small interaction grid (repulsive, weakly polar, strongly polar). Report an envelope across those interaction classes. Once additive chemistry is known, replace the envelope with an interaction-specific DFT/MD calculation and a measured or calculated partition coefficient.
