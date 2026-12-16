Polly, explained plainly
========================

Polly is a small research prototype for thinking about polyurethane structure, heat, and additive movement. Today, Polly has one trained benchmark: it estimates **glass-transition temperature (Tg)** from 28 precomputed polymer descriptors and measures how well that estimate transfers to unusual polyurethane records. Separately, the website displays matched temperature-dependent **PALS local-cavity observations**. It shows no chart when matched evidence is absent and does not invent an Å-scale fallback curve.

Polly does **not** yet predict additive leaching. Its separate POLLY-MAP code is a research scaffold for a future connected-path model: given suitable validated simulation or experimental connectivity data, it can learn an opening-size curve and compare it with an additive-sized probe. Fitting through is only one requirement for migration. The additive must also move at a useful rate and prefer the receiving material enough to leave the polymer.

One important wording correction: this is not about “subatomic distances becoming too small during melting.” Subatomic means smaller than an atom. Bond lengths also do not normally collapse to release an additive. The useful scale is **nanoscale free-volume pathways between moving polymer segments**. As temperature rises, those pathways may become larger or connect more often.

Polymer and temperature words
-----------------------------

Melting versus softening
~~~~~~~~~~~~~~~~~~~~~~~~

**Softening** means parts of a material gain mobility and the material becomes easier to bend or deform. Crossing Tg can cause this without turning the whole material into a liquid.

**Melting** is a different transition: ordered crystalline regions lose their order. A TPU may soften around Tg and may also have a broad melting or hard-domain-disruption range. A covalently crosslinked thermoset does not melt into separate flowing chains; enough heat eventually damages or decomposes it. Polly must not treat Tg as a melting point.

Polymer segment
~~~~~~~~~~~~~~~

A polymer is a very long molecule, like a cord made from repeating chemical pieces. A **segment** is a useful stretch of that cord. Polyurethanes often have flexible “soft segments” and more polar “hard segments.” Heating can let segments wiggle and rearrange more even though ordinary chemical bonds remain intact.

Polyurethane
~~~~~~~~~~~~

A family of polymers containing urethane linkages. The name does not specify one recipe or one architecture. Polyurethane behavior also depends on the reactants, segment chemistry, molecular weight, branching, crosslinks, additives, morphology, cure history, moisture, and test conditions.

Tg, or glass-transition temperature
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The temperature region where amorphous polymer segments change from relatively frozen, glass-like motion to greater cooperative motion. Tg is not a sharp “all bonds unlock” temperature, and it is not the same as melting. Polly’s first trained model targets experimental Tg in kelvin.

Thermoset polyurethane
~~~~~~~~~~~~~~~~~~~~~~

A polyurethane whose chains are joined into a permanent three-dimensional network by covalent bonds. Heating can increase motion between network junctions, but the junctions do not simply let go. A thermoset therefore cannot be remelted like a typical thermoplastic.

CL20 and CL100
~~~~~~~~~~~~~~

``CL`` means crosslinking level in the `molecular-dynamics source study <https://zenodo.org/records/21986975>`__. ``CL20`` is its model labelled 20% crosslinking degree; ``CL100`` is its model labelled 100% crosslinking degree, the more extensively crosslinked endpoint used in Polly's comparison. Imagine long polymer chains tied together by permanent bridges: the CL100 model represents a more tightly connected network and should constrain chain motion more strongly than CL20. These are source-study simulation labels, not temperatures, confidence scores, “100% polyurethane,” or universal measurements of a real product's crosslink density.

TPU, or thermoplastic polyurethane
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A mostly linear or lightly branched, segmented polyurethane. Its hard segments can gather into physical domains that act like temporary junctions. Heat can weaken or reorganize those associations, allowing more chain movement and, in suitable ranges, melt processing.

Urethane linkage
~~~~~~~~~~~~~~~~

The chemical connection commonly written ``—NH—C(=O)—O—``. Both TPU and thermoset polyurethane can contain this same linkage. Their different large-scale behavior comes mainly from how many chains and junctions are connected, not from changing the definition of the linkage.

Openings and migration words
----------------------------

Accessible opening
~~~~~~~~~~~~~~~~~~

An estimate of how wide a connected route through the polymer is for a probe of a given size. It is more useful for migration screening than one atom-to-atom distance. A local empty pocket is not enough if it does not connect to another pocket. POLLY-MAP’s proposed target is the **median connected, probe-accessible opening diameter** at a stated temperature and material condition.

Additive diameter
~~~~~~~~~~~~~~~~~

A simplified effective size for the additive, expressed in ångströms. One ångström (Å) is ``0.1`` nanometre. A real molecule changes shape and interacts with its surroundings, so its effective kinetic or hydrodynamic diameter is more useful than the longest distance between two atoms. Size alone says nothing about chemical attraction.

Visual size comparison and future crossing band
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The live PALS chart places a user-supplied effective-diameter line beside local-cavity observations. These are not automatically equivalent physical quantities, so the comparison is not called a migration threshold. If the first observation is already above the line, Polly reports that the result is **left-censored**: the comparison threshold occurred at or below the lower evidence boundary and was not observed.

A future connected-opening POLLY-MAP model could report:

- **earliest crossing:** the optimistic upper edge of the opening band reaches the additive size;
- **median crossing:** the middle prediction reaches it;
- **latest crossing:** the conservative lower edge reaches it.

A crossing means “geometric access may be plausible.” It does not mean “leaching starts here.” If a curve never reaches the additive size within the requested temperatures, a crossing can be absent.

Diffusion
~~~~~~~~~

The spreading of molecules through random thermal motion. In a polymer, an additive may wait in one free-volume pocket and occasionally hop to another. A diffusion coefficient, usually written ``D``, summarizes how quickly that spreading occurs under particular conditions. Two additives with the same size can diffuse differently because their shape and chemistry differ.

Free volume
~~~~~~~~~~~

The small, changing spaces not occupied by polymer atoms. These are not permanent round holes. Polymer motion continuously changes their size and connectivity. More segment mobility can make useful pathways appear more often, but crystallinity, crosslinking, pressure, and chemistry also matter.

Leaching or migration
~~~~~~~~~~~~~~~~~~~~~

The movement of an additive from the polymer into another material, such as air, water, food, soil, or a test liquid. A product-scale prediction needs more than an opening size. It normally needs the additive concentration, diffusion coefficient, partition coefficient, sample thickness, contact area, receiving phase, temperature, and exposure time.

Partition coefficient
~~~~~~~~~~~~~~~~~~~~~

A measure of where an additive prefers to be at equilibrium. For example, does it prefer the polyurethane or the contacting liquid? Even a fast-moving additive may remain mostly in the polymer if that environment is much more favorable. Partitioning is therefore a separate gate from geometric fit and diffusion.

Measurement and simulation words
--------------------------------

DFT, or density functional theory
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A quantum-mechanical calculation of electrons and atomic interactions in a relatively small chemical system. DFT can help estimate charges, torsional preferences, and polymer–additive interaction energies. It is usually too expensive and too small in scale to simulate the full melting, morphology, and long-time migration of a polymer product. In Polly’s research plan, DFT helps parameterize or check a force field; molecular dynamics handles the larger moving system.

Molecular dynamics, or MD
~~~~~~~~~~~~~~~~~~~~~~~~~

A computer simulation that moves atoms or coarse-grained beads forward in small time steps using a force model. Running MD across temperatures can produce density, segment motion, free-volume geometry, and additive diffusion estimates. A credible MD dataset must record the formulation, topology, cure state, force field, temperature, pressure, simulation cell, coordinates, and validation checks. Polly has a schema for derived opening records, but no real MD calibration dataset yet.

PALS, or positron annihilation lifetime spectroscopy
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

An experimental method that uses positrons to estimate tiny free-volume hole sizes in materials. PALS can provide valuable temperature-dependent evidence about free volume. It does not automatically prove that holes form a connected escape path, so connected probe accessibility still needs a justified analysis or supporting simulation.

Model and evidence words
------------------------

Chemistry-group holdout
~~~~~~~~~~~~~~~~~~~~~~~

A tougher test in which all records from one chemistry or formulation group are left out together, the model learns from the other groups, and then it is tested on the missing group. Repeated temperatures from that group stay together. Polly’s scaffold requires at least ten independent groups, including at least three thermoplastic and three thermoset groups, and rejects rank-deficient designs.

Group-held-out empirical error band
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A descriptive error band. POLLY-MAP first predicts each group it was not trained on and records one worst-case residual for the complete held-out trajectory. It then chooses an empirical quantile of those group scores. This avoids pretending that correlated temperature points are independent, but it does **not** provide a conformal finite-sample coverage guarantee. A validated hierarchical or group-level conformal method remains future work.

MAE, or mean absolute error
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The average size of the model’s misses, ignoring whether each miss is high or low. An MAE of ``26.8 K`` means the predictions are about 26.8 kelvin away from the measured values on average for that test set. It does not mean every prediction is within 26.8 K.

Model card
~~~~~~~~~~

A structured report saved beside a model. Polly’s Tg model card records the dataset identity and checksum, split rules, candidate settings, selected settings, evaluation results, software versions, and limitations. The web server reads this card instead of hiding the benchmark numbers inside the page.

Descriptor-tail holdout
~~~~~~~~~~~~~~~~~~~~~~~

Polly’s Tg benchmark selects the 20% of polyurethane records farthest from the polyurethane descriptor center, without using their Tg labels to choose them. That tests the tail of this descriptor distribution; it is not a general out-of-distribution test. Several sealed examples are specialized azo/chromophore repeat units, not representative commodity TPU formulations. The split does **not** test real-world disorder, extreme temperatures, new laboratories, or thermoset stability.

How the code moves information through Polly
--------------------------------------------

.. _1-download-and-verify-the-tg-data:

1. Download and verify the Tg data
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``src/window_light_polymer/data.py`` downloads the published PolyMetriX CSV, checks its MD5 checksum, and reads 7,367 polymer records. Each record contains an experimental Tg label, polymer metadata, and 28 numeric full-polymer descriptors. There are 123 records labeled as polyurethanes. All 123 come from the ``GREA`` source and carry the dataset’s ``black`` reliability label, meaning uncertain or single-source provenance in PolyMetriX. ``Red``, not black, is the unreliable class. This is a first benchmark rather than a broad formulation dataset.

.. _2-train-and-audit-the-tg-baseline:

2. Train and audit the Tg baseline
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``src/window_light_polymer/model.py`` trains a standardized ridge regression. In plain language, ridge regression fits a weighted straight-line relationship while discouraging extreme coefficients.

The code:

1. puts non-polyurethane records into a broad training split, a guard split, and a sealed audit split using repeatable SHA-256 buckets;
2. selects the ridge regularization strength on the guard split;
3. reserves 25 unusual polyurethane records as a descriptor-tail holdout, then divides the remaining polyurethane records into training and validation sets;
4. tries different polyurethane training weights;
5. rejects a candidate if it worsens general guard MAE by more than 5%;
6. selects the allowed weight with the best polyurethane validation MAE; and
7. evaluates the broad and PU-weighted refits on the sealed polyurethane descriptor-tail holdout and general-polymer audit; and
8. uses a paired record bootstrap to show uncertainty around the MAE change.

``src/window_light_polymer/train.py`` writes the learned coefficients to ``artifacts/polly-tg-model.json`` and the evidence report to ``artifacts/polly-tg-model-card.json``. The current polyurethane descriptor-tail MAE is ``26.77 K`` for the broad model and ``26.65 K`` after polyurethane sample reweighting. The paired 95% interval for the change is approximately ``-5.82 to +6.21 K``. The general audit changes from ``44.48 K`` to ``44.98 K``, with an interval of about ``-0.43 to +1.44 K``. Both intervals include zero; neither change is established.

.. _3-serve-the-evidence-to-the-browser:

3. Serve the evidence to the browser
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``src/window_light_polymer/server.py`` serves the HTML, CSS, JavaScript, and schema-validated artifacts for local use. The static build bundles the same artifacts under relative ``data/`` URLs for GitHub Pages. Compatibility API routes remain available locally, but the browser uses the bundled relative files in both modes. This is an educational preview, not a production prediction service.

.. _4-draw-the-structure-explorer-and-current-chart:

4. Draw the structure explorer and current chart
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``src/window_light_polymer/web/app.js`` draws schematic TPU chains or a thermoset network. The “Apply heat” control changes the drawing and explanatory text; it does not run molecular simulation.

The browser loads the PALS evidence artifact and selects one explicitly named formulation series without pooling papers or formulations. Series with at least three accepted observations receive a visibly labeled piecewise-linear display interpolation. The two-point PCL-PU series shows observations only because an interpolated line would cross a reported material transition. Missing selections, including polycarbonate-PU, show “not available.” The user’s diameter remains a visual reference line, not a validated transport threshold.

.. _5-train-polly-map-when-opening-data-exist:

5. Train POLLY-MAP when opening data exist
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``research/pu-migrate-opening.schema.json`` defines one temperature-indexed training record. It includes polymer and chemistry-group IDs, topology, temperature, Tg, hard-segment fraction, crosslink density, pressure, humidity, morphology state, probe definition, replicate count, target uncertainty, median opening diameter, and whether the value came from experiment or simulation.

``src/window_light_polymer/migration.py`` implements the POLLY-MAP research scaffold. It fits separate nonnegative temperature and above-Tg slopes for thermoplastic and thermoset records while also using hard-segment fraction and crosslink density. It repeatedly leaves out a whole chemistry group, reduces the correlated trajectory to one worst-case group score, and builds a descriptive empirical error band. It rejects inconsistent group identities and too-small, rank-deficient, or ill-conditioned designs; predicted medians cannot be negative and carry fitted-domain warnings. The extra condition and uncertainty fields are audited but are not yet learned effects.

``src/window_light_polymer/migration_train.py`` reads newline-delimited records that follow the schema and writes a model artifact. The algorithm is implemented and unit-tested with synthetic data. There is no real calibrated POLLY-MAP artifact today, so its code is a research framework rather than evidence of migration accuracy.

What is real today, and what is still planned?
----------------------------------------------

+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Part of Polly                             | Status today                                            | Safe interpretation                                                                                             |
+===========================================+=========================================================+=================================================================================================================+
| TPU and thermoset structure drawings      | Implemented educational diagrams                        | Explains chain versus network topology; not a molecular simulation                                              |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| PolyMetriX Tg dataset pipeline            | Implemented and checksum-verified                       | Reproducible source for the Tg benchmark                                                                        |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Tg ridge-regression benchmark             | Trained, audited, and saved                             | Measures descriptor-to-Tg transfer; not a formulation or safety predictor                                       |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Tg sample-reweighting result              | Measured, uncertain transfer result                     | Sealed PU and general changes are small and both 95% intervals include zero                                     |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Website PALS chart                        | Matched observations plus limited display interpolation | Local-cavity evidence only; missing evidence remains missing                                                    |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| POLLY-MAP algorithm and data schema       | Implemented; synthetic tests only                       | Requires validated connected-opening records; local PALS cavities are ineligible without a connectivity mapping |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Temperature-dependent opening predictions | Research plan                                           | Requires several independent chemistry groups and physical validation                                           |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Additive diffusion prediction             | Research plan                                           | Requires additives or probe classes, trajectories, and diffusion validation                                     |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Partitioning and product-scale leaching   | Research plan                                           | Requires receiving-phase data, transport conditions, and migration experiments                                  |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+
| Patentability or novelty                  | Not established by the code                             | Requires a professional claim-level prior-art search and supporting evidence                                    |
+-------------------------------------------+---------------------------------------------------------+-----------------------------------------------------------------------------------------------------------------+

The practical rule is simple: **Tg tells Polly when segment mobility may change; opening data would tell Polly about geometric access; diffusion and partitioning are still needed before Polly can say anything quantitative about leaching.**
