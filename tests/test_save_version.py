import shutil, subprocess, sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools/save_version.py"


def run(*a):
    return subprocess.run([sys.executable, TOOL, *map(str, a)], capture_output=True, text=True)


def test_changes_only_and_back(tmp_path):
    a, store = tmp_path / "a", tmp_path / "store"
    (a / "corpus").mkdir(parents=True)
    store.mkdir()
    (a / "corpus/x").write_text("one")
    (a / "corpus/y").write_text("two")
    shutil.copytree(a, store / "v1")  # saved in full, without a list
    (a / "corpus/y").write_text("changed")
    (a / "corpus/z").write_text("one")  # same content as x, another name
    assert run("save", a, store / "v2", store / "v1").returncode == 0
    (a / "corpus/w").write_text("new")
    assert run("save", a, store / "v3", store / "v2").returncode == 0
    assert sorted(p.name for p in (store / "v3").rglob("*") if p.is_file()) == ["files.csv", "w"]
    assert run("needs", store / "v3").stdout.split() == ["v1", "v2", "v3"]
    assert run("restore", store / "v3", tmp_path / "out").returncode == 0
    assert {p.name: p.read_text() for p in (tmp_path / "out/corpus").iterdir()} == {"x": "one", "y": "changed", "z": "one", "w": "new"}
    (store / "v1/corpus/x").write_text("damaged")
    assert run("restore", store / "v3", tmp_path / "out2").returncode != 0
    assert run("save", a, store / "v3").returncode != 0
