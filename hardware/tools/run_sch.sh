set -e
cd "$(dirname "$0")"
for D in design design_skin; do export DESIGN=$D; N=$(python3 -c "import $D;print($D.NAME)"); python3 check.py | sed -n 1,3p; python3 make_sch.py; cd ..
kicad-cli sch export pdf $N.kicad_sch -o $N-schematic.pdf >/dev/null 2>&1; kicad-cli sch export netlist $N.kicad_sch -o $N.net >/dev/null 2>&1; sed -i "s|$PWD/||g" $N.net; cd tools; python3 netcmp.py; done
