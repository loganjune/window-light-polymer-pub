Independent CL20/CL100 MD diagnostic result
===========================================

| Protocol: ``polly-independent-gromacs-diagnostic-2026-12-01-v1``
| Execution: 2026-12-01 09:23:11–09:26:09 UTC
| Engine: GROMACS 2026.4-Homebrew, mixed precision, 1 thread-MPI rank × 8 OpenMP threads
| Status: **completed; CL100 failed the preregistered bond diagnostic**

Result
------

The native GROMACS preprocessor accepted both deposited standalone ``.gro``/``.top`` pairs without ``-maxwarn``. Both energy minimizations converged below 1,000 kJ mol⁻¹ nm⁻¹, and both deterministic-seed 10 ps NVT smoke tests completed with 11 intact compressed-trajectory frames from 0–10 ps.

========================================== ==================== ================================
Check                                      CL20 control         CL100
========================================== ==================== ================================
Minimization steps                         30                   261
Final maximum force (kJ mol⁻¹ nm⁻¹)        649.276, atom 26,828 983.578, atom **30,658**
Initial worst bond deviation (nm)          0.014855             **0.125322**, pair 30,656–30,658
Post-minimization worst deviation (nm)     0.005429             **0.120376**, same pair
Post-NVT worst deviation (nm)              0.013903             **0.119895**, same pair
Final-window mean temperature, 8–10 ps (K) 298.158              298.482
Final-window mean pressure, 8–10 ps (bar)  163.696              251.583
========================================== ==================== ================================

CL100 bond 30,656–30,658 is defined at 0.13967 nm. Its distance changed only from 0.264992 nm initially to 0.260046 nm after minimization and 0.259565 nm after NVT. The final 0.119895 nm absolute deviation remains above the unchanged 0.08 nm preregistered diagnostic threshold. The affected atom pair dominated the difficult CL100 minimization and remained the worst topology-relative bond after both stages. CL20 did not show a comparable outlier.

The temperature approached the 300.15 K target in the last 2 ps, but pressure remained large and noisy because this was fixed-volume NVT initialized from a deposited structure, not an NPT equilibration. Those pressure values are diagnostics, not material-property estimates.

Interpretation
--------------

This new execution strengthens the conclusion that the deposited CL100 coordinates and deposited standalone topology are mutually strained. It does **not** determine whether the source trajectories were produced without this bond, with a different bonded graph, or from a construction defect that other terms mechanically balance. Most importantly, it does not clear or replace the original CL100 provenance failure.

The experiment is independent in the narrow sense that Polly generated new TPRs, logs, energy files, checkpoints, final coordinates, and trajectories from a preregistered protocol. It is **not** an independent network realization or independent formulation: it starts from the same deposited CL20 and CL100 cells.

Reproducibility record
----------------------

The raw local run occupies 297 MB under ignored ``data/md/polly-independent-2026-12-01/v1/``. Its 47-file SHA-256 manifest validated after execution. The public-safe machine summary is `../../artifacts/md-independent-diagnostic.json <../../artifacts/md-independent-diagnostic.json>`__; its raw-output hashes include both TPRs, logs, energy files, checkpoints, final structures, and trajectories. The source protocol and exact MDP files are in this directory.

Claim boundary
--------------

This 10 ps smoke test is not an equilibrated thermodynamic simulation, a source-production reproduction, an independent-cell study, a connected-opening validation, or evidence of additive diffusion, migration, leaching, exposure, or safety. Corrected versioned CL100 trajectories or the source production TPR/logs remain necessary to clear the original failure.
