Crosslinked-polyether MD full-ramp connected-opening report
===========================================================

Status: **34 trajectories analyzed; exploratory connected-opening model completed; CL100 source anomaly localized but physical stability remains failed.** Updated 2026-11-30.

What was completed
------------------

The Pinto crosslinked-polyurethane deposit (Zenodo DOI ``10.5281/zenodo.21986975``) now supplies complete 17-temperature ramps from 50.15 to 450.15 K at the CL20 and CL100 endpoints. All 34 trajectories contain 1,251 frames over 250 ns. Inventory, trajectory integrity, final-window density, and local packing diagnostics were run. Connected openings were sampled at frames 750, 1000, and 1250 of every trajectory, for 102 analyzed frames total.

The connected-opening calculation represents each atom by half its GROMACS Lennard-Jones sigma, samples periodic clearance on a nominal 0.05 nm grid, uses six-neighbour connectivity, and estimates the largest hard-sphere diameter that crosses each cell axis. The reported scalar is the smallest of the three axis-specific lower bounds. It is deliberately conservative and orientation-independent.

Descriptive result
------------------

=============== =========================== ============================
Temperature (K) CL20 median lower bound (Å) CL100 median lower bound (Å)
=============== =========================== ============================
50.15           0.653                       0.664
75.15           0.663                       0.690
100.15          0.705                       0.723
125.15          0.705                       0.732
150.15          0.750                       0.735
175.15          0.764                       0.754
200.15          0.777                       0.750
225.15          0.810                       0.778
250.15          0.806                       0.805
275.15          0.855                       0.835
300.15          0.898                       0.872
325.15          0.927                       0.933
350.15          0.992                       0.994
375.15          1.102                       1.030
400.15          1.161                       1.142
425.15          1.269                       1.233
450.15          1.343                       1.317
=============== =========================== ============================

The conservative lower bound grows with temperature at both endpoints. A monotone isotonic line is included only as a descriptive visual smoother. It is not a trained cross-chemistry model and has no predictive coverage claim.

Across all 51 sampled CL20 frames, all-axis path fractions are 1.000, 0.706, 0.255, 0.098, and 0.000 for nominal probe diameters of 0.50, 0.75, 1.00, 1.25, and 1.50 Å. CL100 gives 1.000, 0.706, 0.255, 0.059, and 0.000, but the CL100 values are not stability-qualified.

Uncertainty and failed stability
--------------------------------

The three frames at each temperature are temporally correlated. Their min, max, and median absolute deviation are descriptive spreads, not confidence intervals. There is only one network realization per condition, so independent-cell uncertainty is unavailable.

Grid resolution is a dominant numerical limitation. Repeating CL20 at 300.15 K, frame 1250, with 0.10, 0.05, and 0.025 nm grids gave minimum-axis lower bounds of 0.552, 0.900, and 1.074 Å. The 0.522 Å range is material. Production values at 0.05 nm must therefore be read as conservative grid lower bounds, not converged pore diameters or calibrated uncertainty intervals.

CL100 continues to fail physical stability. Topology bond 30,656–30,658 has equilibrium length 0.13967 nm but stays near 0.26 nm in the initial structure and all 17 trajectories. The anomaly was reproduced and carried forward; the threshold was not relaxed. CL100 may be displayed as a diagnostic but cannot support confirmatory crosslink-density inference or training labels.

The dedicated `md-cl100-anomaly-resolution.rst <md-cl100-anomaly-resolution.rst>`__ audit shows that all 68,273 bulk atom identities align, the other 28 equivalent urethane bonds are normal, the outlier persists in all 102 sampled CL100 frames, and the separately packaged solvated system carries the same mismatch. No production ``.tpr`` or corrected trajectory is deposited, so the audit defines a source-correction gate rather than manufacturing a pass.

Literature comparison and claim boundary
----------------------------------------

The 15 curated TDA/MDA flexible-foam observations cannot quantitatively validate these openings. They have no matched connected-opening trajectory, partition coefficient, raw replicate table, or independent laboratory replication. The comparison is useful for experimental design only.

These calculations describe static grid connectivity in one crosslinked-polyether simulation system. They do not include additive-polymer interactions, transient pathway lifetimes, diffusion, partitioning, migrated mass, leaching, exposure, or safety. No sampled 1.50 Å all-axis path does **not** prove that a similarly sized molecule cannot migrate.

Machine-readable results are in `../artifacts/md-full-ramp-openings.json <../artifacts/md-full-ramp-openings.json>`__, governed by `md-full-ramp-openings.schema.json <md-full-ramp-openings.schema.json>`__. The numerical sensitivity record is `md-connected-opening-grid-sensitivity.json <md-connected-opening-grid-sensitivity.json>`__, and the anomaly evidence is `../artifacts/md-cl100-anomaly-audit.json <../artifacts/md-cl100-anomaly-audit.json>`__. Raw trajectories and frame-level grids remain local and git-ignored.
