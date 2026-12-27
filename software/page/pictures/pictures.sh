#!/bin/bash
# All still pictures of the README, about 15 minutes on two processor cores: PAGE=PAGE_WITH_FINE_PICTURES ./pictures.sh OUT_FOLDER      (see figure.py)
set -e; O=$(realpath -m "$1"); shift; mkdir -p $O; cd "$(dirname "$0")"
for v in ${@:-hero back heart half bones}; do python3 figure.py $v /tmp/$v.png 1500 1125 44 > /dev/null 2>&1; ffmpeg -v error -y -i /tmp/$v.png -q:v 3 $O/$v.jpg; ls -la $O/$v.jpg; done
