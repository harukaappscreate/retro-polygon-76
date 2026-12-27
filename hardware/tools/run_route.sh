#!/bin/bash
# Automatic wiring, one kind of board at a time: ./run_route.sh bone|floor. The results are route_<board>.txt and route_<board>.json
set -e; cd "$(dirname "$0")"; b=$1; X=${TMPDIR:-/tmp}/route_poly; [ $X -nt route.cpp ] || g++ -O3 -march=native -o $X route.cpp
python3 route_prep.py $b; B=999999
for s in ${SEEDS:-1 2}; do R=$($X /tmp/route_$b.in /tmp/r_$b$s.txt ${IT:-60} $s ${STITCH:--1} 2>&1 | tee /tmp/r_$b$s.log | grep -E "NOT|end" | tr '\n' ' '); echo "$s $R"; if [[ "$R" == *"end conflict 0"* && "$R" != *NOT* ]]; then L=$(echo "$R" | sed 's/.*len \([0-9]*\) mm via \([0-9]*\).*/\1+12*\2/'); L=$((L)); if [ $L -lt $B ]; then B=$L; cp /tmp/r_$b$s.txt route_$b.txt; cp /tmp/route_$b.json route_$b.json; fi; fi; done; echo best $B; [ $B -lt 999999 ]
