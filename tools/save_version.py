"""Save a corpus version as changes only, and put a full copy together again.

usage: python tools/save_version.py save FOLDER NEW [OLD]      copy to NEW only the files that differ from version OLD, with files.csv (path, sha256, folder that holds it)
       python tools/save_version.py restore VERSION FOLDER     a full copy of VERSION on the local disk, every file checked

OLD must stay in place for as long as NEW needs it: `needs` lists the versions that a version draws files from.
       python tools/save_version.py needs VERSION
"""
import csv, hashlib, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIST = "files.csv"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def listing(v):
    """{path: (sha256, version folder that holds the file, its path there)}; a version saved in full has no list, so its files are read."""
    v = Path(v)
    if (v / LIST).exists():
        with open(v / LIST, newline="") as f:
            return {r["path"]: (r["sha256"], r["held_in"], r["held_as"]) for r in csv.DictReader(f)}
    ps = sorted(p for p in v.rglob("*") if p.is_file())
    with ThreadPoolExecutor(8) as e:
        return {str(p.relative_to(v)): (h, v.name, str(p.relative_to(v))) for p, h in zip(ps, e.map(sha, ps))}


def save(src, new, old=None):
    src, new = Path(src), Path(new)
    if new.exists():
        sys.exit(f"{new} exists already; versions are never written over")
    held = {h: (k, name) for h, k, name in (listing(old) if old else {}).values()}  # content is what counts, not the name
    rows, copy = [], []
    for p, (h, *_) in listing(src).items():
        if h in held:
            rows.append((p, h, *held[h]))
        else:
            rows.append((p, h, new.name, p))
            copy.append(p)
    new.mkdir(parents=True)
    for p in copy:
        (new / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / p, new / p)
    with open(new / LIST, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["path", "sha256", "held_in", "held_as"])
        w.writerows(rows)
    print(f"{len(rows)} files, {len(copy)} copied ({sum((new / p).stat().st_size for p in copy) / 1e6:.0f} of {sum((src / r[0]).stat().st_size for r in rows) / 1e6:.0f} MB)")


def restore(v, out):
    v, out = Path(v), Path(out)
    if not (v / LIST).exists():
        sys.exit(f"{v} was saved in full: copy the folder")
    with open(v / LIST, newline="") as f:
        rows = list(csv.DictReader(f))

    def one(r):
        to = out / r["path"]
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(v.parent / r["held_in"] / r["held_as"], to)
        return r["path"] if sha(to) != r["sha256"] else None
    with ThreadPoolExecutor(8) as e:
        bad = [p for p in e.map(one, rows) if p]
    if bad:
        sys.exit(f"{len(bad)} files are damaged or were changed: {bad[:5]}")
    print(f"{len(rows)} files restored to {out}")


def needs(v):
    with open(Path(v) / LIST, newline="") as f:
        print(*sorted({r["held_in"] for r in csv.DictReader(f)}))


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("save", "restore", "needs"):
        sys.exit(__doc__)
    {"save": save, "restore": restore, "needs": needs}[sys.argv[1]](*sys.argv[2:])
