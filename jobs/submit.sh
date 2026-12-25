#!/usr/bin/env bash
# Submit one config over several seeds.
#   jobs/submit.sh jobs/configs/mixtures.yaml "0 1 2" [extra run.py arguments]
# The scheduler is the only thing to change for another machine: set MMI_SCHEDULER to slurm, pbs or local, and the resources below.
set -euo pipefail
cd "$(dirname "$0")/.."
config=$1; seeds=${2:-0}; shift; shift || true
scheduler=${MMI_SCHEDULER:-local}
cpus=${MMI_CPUS:-16}; mem=${MMI_MEM:-32G}; hours=${MMI_HOURS:-8}
setup=${MMI_SETUP:-:}          # for example: "module load python/3.13 && source .venv/bin/activate"
name=mmi-$(basename "$config" .yaml)
mkdir -p results/logs
for s in $seeds; do
  cmd="$setup && export MMI_THREADS=$cpus && python jobs/run.py --config $config --seed $s --out results $*"
  case $scheduler in
    slurm) sbatch --job-name="$name-$s" --cpus-per-task="$cpus" --mem="$mem" --time="$hours:00:00" --output="results/logs/$name-$s.log" ${MMI_EXTRA:-} --wrap="$cmd" ;;
    pbs) echo "cd $PWD && $cmd" | qsub -N "$name-$s" -l "select=1:ncpus=$cpus:mem=${mem%G}gb,walltime=$hours:00:00" -j oe -o "results/logs/$name-$s.log" ${MMI_EXTRA:-} ;;
    local) export MMI_THREADS=${MMI_CPUS:-$(nproc)}; bash -c "${cmd/MMI_THREADS=$cpus/MMI_THREADS=$MMI_THREADS}" 2>&1 | tee "results/logs/$name-$s.log" ;;
    *) echo "MMI_SCHEDULER must be slurm, pbs or local" >&2; exit 2 ;;
  esac
done
