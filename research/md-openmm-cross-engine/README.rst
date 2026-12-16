OpenMM cross-engine diagnostic
==============================

Status: **completed with a replicated CL100 diagnostic failure.**

This experiment asks whether an independent MD implementation reaches the same short-run conclusion as Polly's GROMACS diagnostic when given the same deposited CL20 and CL100 polyurethane cells. It does not create an independent polymer network and cannot recover the missing source-production TPR.

The machine-readable result is `../../artifacts/md-openmm-cross-engine.json <../../artifacts/md-openmm-cross-engine.json>`__. The large raw outputs are git-ignored but covered by SHA-256 manifests. See `report.rst <report.rst>`__ for the results and claim boundary.

Why OpenMM needed explicit corrections
--------------------------------------

The failed attempts are retained because they explain why native GROMACS was the correct first engine.

1. `protocol.json <protocol.json>`__ used OpenMM's direct ``GromacsGroFile``/``GromacsTopFile`` path. OpenMM left bonds, angles, and torsions nonperiodic. A normal CL100 bond split across the box was interpreted as 12.45 nm, producing an artificial 14.18-billion-kJ/mol bond energy. It also interpreted ``1000`` as an RMS force tolerance, while GROMACS ``emtol`` is a maximum-force tolerance.
2. `protocol-v2.json <protocol-v2.json>`__ corrected bonded periodic geometry and enforced a strict maximum-force gate. CL100 still failed immediately because 703 hydrogen-bond constraints cross periodic boundaries in the split coordinates; OpenMM's constraint solver treated those as unwrapped distances.
3. `protocol-v3.json <protocol-v3.json>`__ retained periodic bonded geometry and the strict minimization gate, but used flexible bonds for NVT. Both 10 ps runs completed. This constraint difference is explicit and prevents an exact engine equivalence claim.

Reproduction
------------

Install the optional OpenMM environment with NumPy 1.x for OpenMM 8.1.1, then run:

.. code:: bash

   python -m pip install -e '.[openmm]'
   python -m window_light_polymer.openmm_diagnostic \
     --protocol research/md-openmm-cross-engine/protocol-v3.json \
     --run-dir data/md/polly-openmm-cross-engine-2026-12-01/v3

The runner refuses to overwrite an existing run directory. It records serialized OpenMM systems and states, DCD trajectories, CSV state traces, NPY stage coordinates, checkpoints, exact inputs, platform properties, and a checksum manifest.
