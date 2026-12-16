Independent CL20/CL100 GROMACS diagnostic
=========================================

Status: **completed; CL100 failed the preregistered bond diagnostic.** Protocol ID: ``polly-independent-gromacs-diagnostic-2026-12-01-v1``. See the `result report <report.rst>`__ and `machine-readable summary <../../artifacts/md-independent-diagnostic.json>`__.

This is a new Polly-controlled experiment using the deposited standalone ``.gro`` and ``.top`` files. It is not a reproduction of the source production simulations because their ``.mdp``, ``.tpr``, energy, checkpoint, and log files are unavailable. It also cannot repair or clear the provenance failure in the deposited CL100 trajectories.

Why GROMACS first
-----------------

The inputs are already native GROMACS files, and the topology says it was generated for GROMACS 2024.4. GROMACS therefore tests the deposited topology without converting its bonded terms, exclusions, pair-generation rules, nonbonded parameters, or periodic cell into another engine's representation.

Other engines are not rejected. OpenMM can read GROMACS ``.gro`` and ``.top`` files and would be valuable as a later cross-engine implementation check. AMBER would be natural if the original ``prmtop`` and coordinate inputs named in the topology header were available. LAMMPS and NAMD are also capable MD engines, but using them here would first require a conversion whose correctness would have to be validated separately.

Preregistered run
-----------------

Both CL20 and CL100 receive the same two-stage diagnostic:

1. steepest-descent energy minimization, with a 1,000 kJ mol⁻¹ nm⁻¹ force tolerance and 10,000-step cap;
2. a deterministic-seed 10 ps NVT smoke test at 300.15 K with a 1 fs timestep and no pressure coupling.

The preprocessor must pass without ``-maxwarn``. Full-precision coordinate, velocity, and force trajectories are disabled; the run preserves the generated TPR, expanded MDP, processed topology, log, energy file, checkpoint, final structure, and a compressed trajectory every 1 ps.

CL100 bond 30,656–30,658 is measured before minimization, after minimization, and after NVT. The previously registered 0.08 nm absolute-deviation diagnostic is retained unchanged. CL20 is the control. Energies and temperatures are reported, but 10 ps is not an equilibration study.

Execute
-------

From the repository root:

.. code:: sh

   research/md-independent-diagnostic/run.sh

Raw output is written under ignored ``data/md/polly-independent-2026-12-01/``. The checked-in protocol remains the source of truth. Regenerate the public-safe summary after a completed run with:

.. code:: sh

   PYTHONPATH=src python -m window_light_polymer.independent_md \
     --run-dir data/md/polly-independent-2026-12-01/v1 \
     --output artifacts/md-independent-diagnostic.json

Claim boundary
--------------

This experiment asks: *what does the deposited standalone topology do when Polly executes it?* It cannot identify the exact production topology used by the source authors, retroactively qualify their CL100 trajectories, establish equilibrium material properties, validate connected openings, or predict additive migration or leaching.
