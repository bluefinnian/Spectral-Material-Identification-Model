#!/bin/sh
# Full rebuild of corpus/ from data/raw/ in parallel groups (about two minutes on four cores).
cd "$(dirname "$0")/.." || exit 1
PY=${PYTHON:-python3}
rm -f reports/exact_duplicates.csv
ids=$($PY -c "from agents import gaps6, handover, version4, version5, version6, version7, version8; from agents.registry import SOURCES as S; print(*[k for k,v in S.items() if v['status']=='cleared'])")
big="pla_ldh pet_interlab ftir_plastics ftir_platereader raman_agh usgs_splib07 refl_vnir_mp"
rest=""; for i in $ids; do case " $big " in *" $i "*) ;; *) rest="$rest $i";; esac; done
for b in $big; do $PY -W ignore -m agents.harvest --force $b & done
echo $rest | xargs -n 24 -P 3 $PY -W ignore -m agents.harvest --force
wait
