"""One batch job: python jobs/run.py --config jobs/configs/<name>.yaml --seed 0 [--out results] [--set key=value ...]

The config names the task. Results land as CSV and JSON files under --out, with a copy of the config and the seed beside them.
"""
import argparse, importlib, json, platform, sys, time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TASKS = {"sweep": "ident.sweep", "evaluate": "ident.evaluate", "mixtures": "ident.mix_benchmark", "xrd": "ident.xrd_benchmark", "simulate": "ident.simulate_structures"}

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", required=True); a.add_argument("--seed", type=int, default=0); a.add_argument("--out", default="results")
    a.add_argument("--set", nargs="*", default=[], help="override a config key, value read as YAML")
    a = a.parse_args()
    cfg = yaml.safe_load(open(a.config)) | {k: yaml.safe_load(v) for k, v in (s.split("=", 1) for s in a.set)}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t = time.time()
    importlib.import_module(TASKS[cfg["task"]]).run(cfg, a.seed, out)
    tag = "_".join([cfg["task"], *(str(v) for v in cfg.get("tag", [])), f"seed{a.seed}"])
    (out / f"run_{tag}.json").write_text(json.dumps(dict(config=cfg, seed=a.seed, minutes=round((time.time() - t) / 60, 2), host=platform.platform(), python=platform.python_version()), indent=1))
