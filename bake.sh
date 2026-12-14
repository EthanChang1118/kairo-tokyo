#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
assets=(nature actors vehicles architecture district dragon rail tokyo commuter pedestrians)
if [[ "${1:-}" = --model ]]; then
 for asset in "${assets[@]}"; do
    blender -b --factory-startup --python-exit-code 1 -P "assets/$asset.py"
 done
fi
blender -b -t 3 --python-exit-code 1 -P assets/export.py -- "${assets[@]}"
g++ -O3 -shared -fPIC assets/raster.cpp -o assets/cache/raster.so
OPENBLAS_NUM_THREADS=1 python3 assets/bake.py "${assets[@]}"
python3 assets/pack.py
python3 assets/images.py
