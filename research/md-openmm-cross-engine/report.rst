OpenMM cross-engine MD report
=============================

Date: 2026-12-01 Status: **CL20 completed; CL100 completed but failed the unchanged bond diagnostic.**

Executive result
----------------

OpenMM 8.1.1 completed independent 10 ps, 300.15 K NVT executions of the deposited CL20 and CL100 cells after the GROMACS periodic-bond semantics were mapped explicitly and hydrogen bonds were left flexible. All final state values were finite. The known CL100 bond 30,656–30,658 remained the worst topology-relative bond at **0.259896 nm**, versus its **0.13967 nm** equilibrium length. Its **0.120226 nm** deviation fails the unchanged **0.08 nm** diagnostic threshold.

GROMACS ended at 0.259565 nm. The OpenMM/GROMACS final difference is 0.000331 nm (0.00331 Å, 0.128%). The two engines therefore agree on the short-run structural failure even though their minimizers, thermostats, nonbonded numerics, and constraint treatment are not identical.

Results
-------

====== ====== ============================== ========================== ===================== ===========================
System Atoms  Minimized worst deviation (nm) Final worst deviation (nm) Final temperature (K) Outcome
====== ====== ============================== ========================== ===================== ===========================
CL20   68,275 0.003560                       0.014760                   298.112               finite 10 ps run
CL100  68,273 0.120194                       0.120226                   299.858               finite run; diagnostic fail
====== ====== ============================== ========================== ===================== ===========================

For CL100, the target/worst bond was 0.264992 nm initially, 0.259864 nm after minimization, and 0.259896 nm after NVT. It did not relax toward the topology's 0.13967 nm value.

What failed before the valid run
--------------------------------

The preserved V1 run exposed two silent cross-engine traps. First, OpenMM's GROMACS reader did not enable periodic geometry on bonded forces. A CL100 bond whose minimum-image length is 0.109516 nm appeared as 12.446703 nm in unwrapped coordinates, inflating the harmonic-bond energy to 1.41848×10¹⁰ kJ/mol. Second, OpenMM's minimizer uses RMS force components, while GROMACS ``emtol`` uses maximum force.

V2 corrected both points and passed a measured maximum-force gate below 1,000 kJ/mol/nm. Its CL100 NVT still generated a NaN immediately. The deposited split network contains 703 constrained hydrogen bonds whose raw separations exceed 1 nm. Applying OpenMM constraints displaced atoms by up to 5,419 nm and generated a maximum force of about 1.57×10²³ kJ/mol/nm. This was an engine/setup incompatibility, not physical motion.

V3 therefore used flexible hydrogen bonds at the unchanged 1 fs timestep. That is scientifically executable but not identical to GROMACS's HBonds-constrained NVT. The three protocol files retain the full decision trail; no failed attempt was deleted or relabeled as a pass.

Interpretation
--------------

This is meaningful cross-engine corroboration: two different MD implementations, starting from the same deposited cell, leave the same suspect CL100 bond near 0.260 nm after 10 ps. It strengthens the conclusion that the standalone topology/coordinate pair is internally problematic under execution.

It does **not** show which topology generated the deposited XTC trajectories. It does not clear the original provenance failure, establish equilibrium, validate connected openings, or predict additive migration or leaching. Corrected versioned CL100 inputs or the exact production TPR/logs are still required.

Reproducibility record
----------------------

- OpenMM 8.1.1, CPU platform, eight threads, deterministic forces.
- Python 3.9 and NumPy 1.26.4; OpenMM 8.1.1 failed to import its application layer with NumPy 2.0.2.
- Same source GRO/TOP files, temperature, duration, timestep, and velocity seeds as the GROMACS diagnostic.
- V3 raw run: 42 checksum-manifest entries; manifest SHA-256 ``e08fa34f86ee7da2c66fe3a8c889b91d45ae85fe8d9c454da82ef72f27c92972``.
- Public-safe artifact: `../../artifacts/md-openmm-cross-engine.json <../../artifacts/md-openmm-cross-engine.json>`__.
