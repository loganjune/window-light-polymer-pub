#!/bin/sh
set -eu

protocol_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repository_dir=$(CDPATH= cd -- "$protocol_dir/../.." && pwd)
run_dir="$repository_dir/data/md/polly-independent-2026-12-01/v1"

if ! command -v gmx >/dev/null 2>&1; then
  echo "GROMACS executable 'gmx' is required." >&2
  exit 1
fi
if [ -e "$run_dir" ]; then
  echo "Refusing to overwrite existing run directory: $run_dir" >&2
  exit 1
fi

mkdir -p "$run_dir"
cp "$protocol_dir/protocol.json" "$run_dir/protocol.json"
cp "$protocol_dir/em.mdp" "$run_dir/em.mdp"
cp "$protocol_dir/nvt-cl20.mdp" "$run_dir/nvt-cl20.mdp"
cp "$protocol_dir/nvt-cl100.mdp" "$run_dir/nvt-cl100.mdp"
gmx --version > "$run_dir/gromacs-version.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run_dir/started-at-utc.txt"

for system in CL20 CL100; do
  case "$system" in
    CL20)
      source_dir="$repository_dir/data/md/pinto-2026/CROSSLINKED_PU/GLASS_T/CL_20"
      source_base="Tg_PU_CL_20"
      nvt_mdp="$run_dir/nvt-cl20.mdp"
      ;;
    CL100)
      source_dir="$repository_dir/data/md/pinto-2026/CROSSLINKED_PU/GLASS_T/CL_100"
      source_base="Tg_PU_CL_100"
      nvt_mdp="$run_dir/nvt-cl100.mdp"
      ;;
  esac

  system_dir="$run_dir/$system"
  mkdir -p "$system_dir"
  cp "$source_dir/$source_base.gro" "$system_dir/input.gro"
  cp "$source_dir/$source_base.top" "$system_dir/input.top"
  (
    cd "$system_dir"
    shasum -a 256 input.gro input.top > input-checksums.sha256
    gmx grompp -f "$run_dir/em.mdp" -c input.gro -p input.top -o em.tpr -po em-expanded.mdp -pp em-processed.top
    gmx mdrun -deffnm em -ntmpi 1 -ntomp 8 -pin auto -v
    gmx grompp -f "$nvt_mdp" -c em.gro -p input.top -o nvt.tpr -po nvt-expanded.mdp -pp nvt-processed.top
    gmx mdrun -deffnm nvt -ntmpi 1 -ntomp 8 -pin auto -v
    printf 'Potential\n0\n' | gmx energy -f em.edr -o em-potential.xvg
    printf 'Potential\nKinetic-En.\nTotal-Energy\nTemperature\nPressure\n0\n' | gmx energy -f nvt.edr -o nvt-energy.xvg
  )
done

date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run_dir/completed-at-utc.txt"
(
  cd "$run_dir"
  find . -type f ! -name checksums.sha256 -print | LC_ALL=C sort | xargs shasum -a 256 > checksums.sha256
)
echo "Completed independent MD diagnostic: $run_dir"
