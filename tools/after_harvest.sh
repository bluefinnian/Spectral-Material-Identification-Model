#!/bin/sh
# Everything that is computed from corpus/ after tools/rebuild.sh: lists, diffraction types, side tables, splits, census, checks.
cd "$(dirname "$0")/.." || exit 1
PY=${PYTHON:-python3}
set -e
for m in document diffraction ir_mode tables6 tables7 tables8 eda splits census lookalikes; do $PY -W ignore -m agents.$m > /dev/null; done
$PY -W ignore -m agents.technique_report > /dev/null
$PY -W ignore -m agents.molecule_report > /dev/null
$PY -W ignore -m pytest -q --tb=short
