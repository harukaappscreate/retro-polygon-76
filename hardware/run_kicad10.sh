#!/bin/zsh
# KiCad 10 で ERC・DRC のレポートを作る（2 枚分）
KICAD=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
cd "$(dirname "$0")" || exit 1
mkdir -p checks
$KICAD version
for N in retro-polygon-76-bones retro-polygon-76-skin; do
echo "== $N ERC"; $KICAD sch erc --format report --units mm --severity-all -o checks/ERC_${N##*-}.rpt $N.kicad_sch 2>&1 | grep -v Fontconfig
echo "== $N DRC"; $KICAD pcb drc --format report --units mm --severity-all --refill-zones -o checks/DRC_${N##*-}.rpt $N.kicad_pcb
done
echo "== done"
