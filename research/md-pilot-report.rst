Crosslinked-polyether MD pilot report
=====================================

Status: **six-trajectory pilot completed; physical-stability check failed and anomaly localized.** Updated 2026-11-30.

Scope and provenance
--------------------

The source is Pinto, Fernandes, and Ramos, *Molecular Dynamics Simulations of Crosslinked Polyurethane*, Zenodo DOI `10.5281/zenodo.21986975 <https://doi.org/10.5281/zenodo.21986975>`__, associated with ChemRxiv DOI `10.26434/chemrxiv.15007171/v3 <https://doi.org/10.26434/chemrxiv.15007171/v3>`__. Polly used HTTP byte ranges to extract ten members from the registered 18,595,362,128-byte ZIP64 archive: CL20 and CL100 topologies, initial structures, and trajectories at 50.15, 300.15, and 450.15 K. The selected files total 2,139,977,903 uncompressed bytes. Each member passed its ZIP CRC32 check and has a local SHA-256 record. The full archive MD5 was registered from Zenodo but was not recomputed because the full archive was not downloaded.

Each trajectory contains 1,251 frames over 250 ns. The final 100 ns (501 frames) supplies density summaries. There is one source study and one network realization per condition, so temporal block errors are not independent-network uncertainty.

Pilot result
------------

========= =============== ================ ================== =============================================== ===================
Crosslink Temperature (K) Density (g cm⁻³) Temporal-block SEM Median nearest nonbonded heavy-atom spacing (Å) Temporal-sample SEM
========= =============== ================ ================== =============================================== ===================
20%       50.15           1.146086         0.000039           3.5030                                          0.0007
20%       300.15          1.079088         0.000218           3.5507                                          0.0007
20%       450.15          0.968340         0.000204           3.6108                                          0.0024
100%      50.15           1.154347         0.000030           3.4919                                          0.0012
100%      300.15          1.091639         0.000204           3.5397                                          0.0006
100%      450.15          0.989094         0.000180           3.5976                                          0.0010
========= =============== ================ ================== =============================================== ===================

Density decreases and local nonbonded packing distance increases with temperature at both crosslink endpoints. Higher crosslinking is associated with slightly higher density and smaller packing distance at all three pilot temperatures. These are useful pipeline and direction checks, not a thermal-transition fit: all 17 temperatures are required for Tg analysis.

The spacing statistic excludes bonded, 1–3, and listed 1–4 pairs. It is not a cavity diameter, connected opening, additive-size threshold, diffusion coefficient, or leaching prediction.

Physical-stability failure
--------------------------

CL20 passed the broad topology-relative bond diagnostic at all 18 sampled frames. CL100 did not. Its topology defines bond 30,656–30,658 with a 0.13967 nm equilibrium length, while the supplied initial ``.gro`` places the pair at 0.264992 nm. The same pair remains the worst outlier at every sampled frame in all three CL100 trajectories, approximately 0.256–0.260 nm in the final sampled frames. This is a persistent topology/coordinate mismatch, not a one-frame fluctuation.

The 0.08 nm absolute-deviation flag was added after the first inspection and was not preregistered. It may identify this anomaly but cannot support a confirmatory stability pass. The mismatch must be reconciled with the source authors or reproduced from a corrected topology/trajectory before Polly treats CL100 as physically stable.

The follow-up `md-cl100-anomaly-resolution.rst <md-cl100-anomaly-resolution.rst>`__ rules out a global atom-order mismatch, identifies this as one outlier among 29 equivalent ``T6I N–C`` bonds, reproduces it in the separately packaged water-solvated CL100 system, and records the exact correction required. It does not change the failed status.

Acceptance result
-----------------

+-------------------------------+------------+------------------------------------------------------------------------------------------------+
| Protocol check                | Result     | Reason                                                                                         |
+===============================+============+================================================================================================+
| Selected-file inventory       | Pass       | Ten selected members have CRC32-verified extraction and SHA-256 inventory.                     |
+-------------------------------+------------+------------------------------------------------------------------------------------------------+
| Trajectory integrity          | Pass       | Atom counts, frame counts, time/step ordering, coordinates, and periodic cells are consistent. |
+-------------------------------+------------+------------------------------------------------------------------------------------------------+
| Physical stability            | **Failed** | Persistent CL100 topology/coordinate bond mismatch.                                            |
+-------------------------------+------------+------------------------------------------------------------------------------------------------+
| Structural reproduction       | Partial    | Density and packing trends reproduced; RDF comparison remains pending.                         |
+-------------------------------+------------+------------------------------------------------------------------------------------------------+
| Thermal endpoint reproduction | Partial    | Three of 17 temperatures analyzed per endpoint.                                                |
+-------------------------------+------------+------------------------------------------------------------------------------------------------+
| Connected-opening sensitivity | Not tested | No periodic probe-accessibility calculation yet.                                               |
+-------------------------------+------------+------------------------------------------------------------------------------------------------+
| Grouped evaluation            | Not tested | No opening or migration model fitted.                                                          |
+-------------------------------+------------+------------------------------------------------------------------------------------------------+

The public-safe machine-readable result is `../artifacts/md-pilot-results.json <../artifacts/md-pilot-results.json>`__, governed by `md-pilot-results.schema.json <./md-pilot-results.schema.json>`__. Raw trajectories remain local and git-ignored.
