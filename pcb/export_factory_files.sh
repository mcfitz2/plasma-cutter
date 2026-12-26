#!/bin/bash
# Export Gerbers, drill files, part positions and the parts list for each board.
#   bash pcb/export_factory_files.sh <folder>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$1
for b in cutter-board thc-board z-interposer fake-cutter; do
  d=$out/$b
  mkdir -p "$d/gerbers"
  kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts -o "$d/gerbers/" "$here/$b/$b.kicad_pcb"
  kicad-cli pcb export drill --format excellon --excellon-separate-th -o "$d/gerbers/" "$here/$b/$b.kicad_pcb"
  kicad-cli pcb export pos --format csv --units mm --side both -o "$d/$b-positions.csv" "$here/$b/$b.kicad_pcb"
  cp "$here/$b/$b-bom.csv" "$d/"
  # nothing missing, nothing empty
  for f in F_Cu.gtl B_Cu.gbl F_Mask.gts B_Mask.gbs F_Silkscreen.gto Edge_Cuts.gm1 PTH.drl; do
    test -s "$d/gerbers/$b-$f"
  done
done
