CL100 topology/coordinate anomaly audit
=======================================

Status: **root-cause class isolated; physical-stability failure remains open.** Updated 2026-12-01.

Decision
--------

Polly cannot legitimately clear the CL100 physical-stability failure from the deposited files. The evidence now localizes the problem to one urethane N–C connection in the source package, rules out Polly's atom indexing and download path, and defines exactly what corrected evidence is required. The diagnostic threshold was not changed.

The machine-readable audit is `../artifacts/md-cl100-anomaly-audit.json <../artifacts/md-cl100-anomaly-audit.json>`__, governed by `md-cl100-anomaly-audit.schema.json <md-cl100-anomaly-audit.schema.json>`__. It can be regenerated with ``python -m window_light_polymer.md_anomaly`` from the checksum-recorded files.

What the audit established
--------------------------

- All 68,273 CL100 topology atoms match the deposited ``.gro`` atoms by index, residue number, residue name, and atom name. This is not a global topology-to-coordinate ordering error.
- The largest initial bonded-geometry discrepancy is topology bond **30,656–30,658**, the ``N–C`` urethane connection in ``T6I`` residue 2704. Its equilibrium length is 0.13967 nm, while the deposited coordinate distance is 0.264992 nm.
- The other 28 equivalent same-residue ``T6I N–C`` bonds span 0.130150–0.147177 nm. The affected residue is therefore a single, extreme chemical outlier rather than a force-field-wide offset.
- The four other bonds incident to the affected N or C deviate from their equilibrium lengths by at most 0.005871 nm. The anomaly is localized to that one intended connection.
- Under the deposited harmonic force constant, the initial displacement implies approximately 2,086 kJ mol⁻¹ for this bond term alone. A trajectory should not remain near that geometry if this exact bonded term were active during production.
- The same pair is the worst topology-relative bond outlier in all **102 sampled CL100 frames across all 17 temperatures**, ranging from 0.253886 to 0.268658 nm.
- The archive's bulk ``PU_CL_100`` and glass-ramp ``Tg_PU_CL_100`` coordinate/topology pairs have identical ZIP CRCs and sizes, so the bulk pair is a duplicate, not independent resolving evidence.
- The separately packaged water-solvated CL100 system contains the same active 0.13967 nm topology bond and places the same indexed pair at 0.258445 nm. It corroborates persistence of the deposited mismatch but is derived from the same network and is not an independent realization.
- The public deposit provides ``.gro``, ``.top``, and ``.xtc`` files, but no production ``.tpr``, energy file, or log that can prove which bonded graph generated the trajectory.

Root-cause conclusion
---------------------

The defensible root-cause class is a **deposited topology/coordinate provenance mismatch**. The available files cannot distinguish whether the standalone topology contains a bond that was absent from the production run, the coordinates/trajectories were generated from another topology, or an earlier network-construction defect was carried into both packages. Choosing among those author-side causes without the production run input would be speculation.

This is a source-evidence problem, not a Polly charting or atom-indexing bug. Polly correctly detected it and must continue to treat CL100 as diagnostic-only.

Independent execution follow-up
-------------------------------

On 2026-12-01, Polly ran a preregistered new GROMACS diagnostic from the deposited standalone ``.gro`` and ``.top``. CL20 and CL100 both completed energy minimization and a 10 ps NVT smoke test. CL20 minimized in 30 steps and ended with a worst bond deviation of 0.013903 nm. CL100 required 261 minimization steps; its final maximum force remained on atom 30,658, and the target 30,656–30,658 bond changed only from 0.264992 nm initially to 0.260046 nm after minimization and 0.259565 nm after NVT. The final 0.119895 nm deviation still exceeds the unchanged 0.08 nm diagnostic threshold.

This result demonstrates how the deposited standalone topology behaves in a new Polly-controlled execution. It is not evidence of the bonded graph used to create the deposited XTC files and therefore does not clear their provenance failure. See `md-independent-diagnostic/report.rst <md-independent-diagnostic/report.rst>`__ and `../artifacts/md-independent-diagnostic.json <../artifacts/md-independent-diagnostic.json>`__.

Cross-engine OpenMM follow-up
-----------------------------

Polly also executed the same source GRO/TOP pairs in OpenMM 8.1.1. The first two preserved attempts exposed cross-engine representation issues rather than being discarded: OpenMM's direct GROMACS import left bonded forces nonperiodic, then its constraint solver could not represent 703 hydrogen bonds split across the CL100 periodic network. The final declared protocol restored periodic bonded geometry and used flexible bonds at the same 1 fs timestep.

Both final OpenMM runs completed 10 ps with finite states. CL100 bond 30,656–30,658 remained 0.259864 nm after minimization and 0.259896 nm after NVT. The final value differs from the GROMACS result by only 0.000331 nm and fails the same unchanged 0.08 nm deviation threshold. This is useful cross-engine corroboration of the standalone-input diagnostic, but it still cannot prove which topology generated the deposited trajectories. See `md-openmm-cross-engine/report.rst <md-openmm-cross-engine/report.rst>`__ and `../artifacts/md-openmm-cross-engine.json <../artifacts/md-openmm-cross-engine.json>`__.

What clears the failure
-----------------------

One of these source corrections is required:

1. The source authors publish a corrected, versioned CL100 ``.gro``/``.top``/``.xtc`` set and identify what changed; or
2. the exact production ``.tpr`` and logs demonstrate the bonded graph used for the deposited trajectories, followed by corrected coordinates/topology where necessary.

Polly must then rerun a preregistered stability check, the complete connected-opening analysis, and numerical sensitivity tests on the corrected inputs. A hand-edited bond, an excluded atom pair, a relaxed threshold, or coordinate surgery on saved frames would not clear the original trajectories.

Reproduction command
--------------------

.. code:: bash

   PYTHONPATH=src python -m window_light_polymer.md_anomaly \
     --topology data/md/pinto-2026/CROSSLINKED_PU/GLASS_T/CL_100/Tg_PU_CL_100.top \
     --coordinates data/md/pinto-2026/CROSSLINKED_PU/GLASS_T/CL_100/Tg_PU_CL_100.gro \
     --trajectory-analysis data/md/pinto-2026/full-ramp-analysis.raw.json \
     --reference-topology data/md/pinto-2026-water-crosscheck/WATER/CL_100/wat_PU_CL_100.top \
     --reference-coordinates data/md/pinto-2026-water-crosscheck/WATER/CL_100/wat_PU_CL_100.gro \
     --output artifacts/md-cl100-anomaly-audit.json

The large source files remain git-ignored. Their SHA-256 identifiers and the extracted audit facts are preserved in the artifact.

Source-author correction request
--------------------------------

   In Zenodo record 10.5281/zenodo.21986975, CL100 topology bond 30,656–30,658 (``T6I`` residue 2704, urethane ``N–C``) has equilibrium length 0.13967 nm, while ``Tg_PU_CL_100.gro`` places it at 0.264992 nm. The same pair remains 0.253886–0.268658 nm in 102 sampled frames across all 17 Tg trajectories. The water-solvated CL100 pair reproduces it at 0.258445 nm. Atom identities align throughout the 68,273-atom bulk system, the other 28 equivalent ``T6I N–C`` bonds are 0.130150–0.147177 nm, and the other bonds incident to these atoms are near equilibrium. Could you confirm the production ``.tpr``/bonded graph or publish corrected, versioned CL100 topology, coordinates, and trajectories?
