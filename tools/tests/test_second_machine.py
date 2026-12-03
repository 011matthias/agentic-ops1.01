"""second_machine.py: carry a PC's non-git state to a laptop, encrypted.

The contract: a round trip through export() and import_() reproduces each
repo's branch, local-only commits, uncommitted edits, untracked and gitignored
files, and chosen home files, while excluded and rebuildable paths stay
behind; a damaged, truncated or wrongly keyed transfer is refused; an import
never overwrites a differing file without parking it first; share_memory()
merges local memory into one shared folder and points Claude Code at it.
"""
import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

from hooklib import TOOLS

pytest.importorskip("cryptography")


def _load():
    spec = importlib.util.spec_from_file_location("second_machine", TOOLS / "second_machine.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sm = _load()
KEY = bytes(range(32))
EID = "0123456789abcdef"


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()


@pytest.fixture(autouse=True)
def _git_identity(monkeypatch):
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
    monkeypatch.setattr(sm, "CHUNK", 1024)  # force many parts so ordering + truncation are exercised


def _write(p: Path, text: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


@pytest.fixture
def pc(tmp_path):
    """A source home with: a cloned repo on a local-only branch with uncommitted
    edits, a repo with no remote, a plain folder, and home files."""
    home = tmp_path / "pc"
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    seed = tmp_path / "seed"
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    _write(seed / "app.py", "print(1)\n")
    _write(seed / ".gitignore", "context/\nsecret.env\nbig/\nnode_modules/\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "init")
    git(seed, "remote", "add", "origin", str(remote))
    git(seed, "push", "-q", "origin", "main")

    proj = home / "Repo" / "proj"
    subprocess.run(["git", "clone", "-q", str(remote), str(proj)], check=True)
    git(proj, "checkout", "-qb", "feat")
    _write(proj / "feature.py", "x = 2\n")
    git(proj, "add", "-A")
    git(proj, "commit", "-qm", "local only")
    _write(proj / "app.py", "print(2)  # uncommitted\n")
    _write(proj / "notes.md", "untracked\n")
    _write(proj / "secret.env", "TOKEN=abc\n")
    _write(proj / "context" / "client" / "data.json", '{"a": 1}\n')
    _write(proj / "big" / "huge.bin", "x" * 5000)
    _write(proj / "node_modules" / "dep" / "index.js", "0\n")
    _write(proj / "context" / ".venv" / "lib.py", "0\n")
    _write(proj / "context" / ".env-tools" / "pyvenv.cfg", "home = x\n")      # venv under any name
    _write(proj / "context" / ".env-tools" / "Lib" / "m.py", "0\n")
    _write(proj / "context" / "chrome" / "Local State", "{}\n")              # DPAPI-sealed profile
    _write(proj / "context" / "chrome" / "Default" / "Cookies", "sealed\n")

    local = home / "Repo" / "local"
    subprocess.run(["git", "init", "-q", "-b", "main", str(local)], check=True)
    _write(local / "a.txt", "one\n")
    git(local, "add", "-A")
    git(local, "commit", "-qm", "one")
    git(local, "branch", "side")

    _write(home / "Repo" / "plain" / "readme.txt", "no git here\n")
    _write(home / ".gmail.env", "GMAIL=1\n")
    _write(home / ".claude" / "skills" / "skript" / "SKILL.md", "skill\n")
    plan = {
        "repos_root": "Repo",
        "repos": {"proj": {"exclude": ["big/"]}, "local": {}, "plain": {}},
        "home_files": [".gmail.env", ".claude/skills/skript/", ".missing.env"],
    }
    return home, plan, remote


def test_round_trip_reproduces_repos_and_files(pc, tmp_path):
    home, plan, _ = pc
    out = tmp_path / "transfer"
    m = sm.export(plan, home, out, KEY, EID, log=lambda *_: None)
    assert m["data"]["parts"] > 2, "CHUNK patch should split the stream"
    assert not list(out.glob("*.sm-tmp"))

    lap = tmp_path / "laptop"
    res = sm.import_(out, lap, KEY, log=lambda *_: None)
    proj = lap / "Repo" / "proj"
    assert git(proj, "branch", "--show-current") == "feat"
    assert git(proj, "rev-parse", "HEAD") == git(home / "Repo" / "proj", "rev-parse", "HEAD")
    assert (proj / "feature.py").read_text() == "x = 2\n"           # local-only commit
    assert (proj / "app.py").read_text() == "print(2)  # uncommitted\n"  # uncommitted edit
    assert (proj / "notes.md").exists()                              # untracked
    assert (proj / "secret.env").read_text() == "TOKEN=abc\n"        # gitignored
    assert (proj / "context" / "client" / "data.json").exists()
    assert not (proj / "big").exists()                               # plan exclude
    assert not (proj / "node_modules").exists()                      # always skipped
    assert not (proj / "context" / ".venv").exists()
    assert not (proj / "context" / ".env-tools").exists()
    assert not (proj / "context" / "chrome").exists()

    local = lap / "Repo" / "local"
    assert git(local, "remote") == ""                                # bundle-only repo: no stray origin
    assert {"main", "side"} <= set(git(local, "branch", "--format=%(refname:short)").split())
    assert (lap / "Repo" / "plain" / "readme.txt").exists()
    assert (lap / ".gmail.env").read_text() == "GMAIL=1\n"
    assert (lap / ".claude" / "skills" / "skript" / "SKILL.md").exists()
    assert res["files"]["failed"] == []


def test_reimport_parks_a_differing_file_and_leaves_checkouts_alone(pc, tmp_path):
    home, plan, _ = pc
    out = tmp_path / "transfer"
    sm.export(plan, home, out, KEY, EID, log=lambda *_: None)
    lap = tmp_path / "laptop"
    sm.import_(out, lap, KEY, log=lambda *_: None)
    _write(lap / ".gmail.env", "EDITED ON LAPTOP\n")
    _write(lap / "Repo" / "proj" / "laptop-work.py", "keep me\n")

    res = sm.import_(out, lap, KEY, log=lambda *_: None)
    assert (lap / ".gmail.env").read_text() == "GMAIL=1\n"
    parked = Path(res["backups"]) / ".gmail.env"
    assert parked.read_text() == "EDITED ON LAPTOP\n"
    assert (lap / "Repo" / "proj" / "laptop-work.py").exists()
    assert res["repos"]["proj"] == "existing, untouched"
    assert res["files"]["same"] > 0


def test_altered_part_is_refused(pc, tmp_path):
    home, plan, _ = pc
    out = tmp_path / "transfer"
    sm.export(plan, home, out, KEY, EID, log=lambda *_: None)
    part = out / "data-0001.bin"
    b = bytearray(part.read_bytes())
    b[40] ^= 1
    part.write_bytes(bytes(b))
    with pytest.raises(sm.TransferError, match="integrity"):
        sm.import_(out, tmp_path / "laptop", KEY, log=lambda *_: None)


def test_truncated_transfer_is_refused(pc, tmp_path):
    home, plan, _ = pc
    out = tmp_path / "transfer"
    m = sm.export(plan, home, out, KEY, EID, log=lambda *_: None)
    (out / f"data-{m['data']['parts'] - 1:04d}.bin").unlink()
    with pytest.raises(sm.TransferError, match="missing"):
        sm.import_(out, tmp_path / "laptop", KEY, log=lambda *_: None)


def test_swapped_parts_are_refused(pc, tmp_path):
    home, plan, _ = pc
    out = tmp_path / "transfer"
    sm.export(plan, home, out, KEY, EID, log=lambda *_: None)
    a, b = out / "data-0000.bin", out / "data-0001.bin"
    ab, bb = a.read_bytes(), b.read_bytes()
    a.write_bytes(bb)
    b.write_bytes(ab)
    with pytest.raises(sm.TransferError, match="integrity"):
        sm.import_(out, tmp_path / "laptop", KEY, log=lambda *_: None)


def test_verify_reads_everything_and_writes_nothing(pc, tmp_path):
    home, plan, _ = pc
    out = tmp_path / "transfer"
    m = sm.export(plan, home, out, KEY, EID, log=lambda *_: None)
    before = sorted(p.name for p in tmp_path.iterdir())
    res = sm.verify(out, KEY)
    assert res["data"] == {"files": m["data"]["files"], "parts": m["data"]["parts"]}
    assert sorted(p.name for p in tmp_path.iterdir()) == before
    (out / f"data-{m['data']['parts'] - 1:04d}.bin").unlink()
    with pytest.raises(sm.TransferError, match="missing"):
        sm.verify(out, KEY)


def test_wrong_key_is_refused(pc, tmp_path):
    home, plan, _ = pc
    out = tmp_path / "transfer"
    sm.export(plan, home, out, KEY, EID, log=lambda *_: None)
    with pytest.raises(sm.TransferError, match="manifest"):
        sm.import_(out, tmp_path / "laptop", bytes(32), log=lambda *_: None)


@pytest.mark.parametrize("name", ["../x", "/etc/passwd", "C:/x", "a/../../b", "a\\b"])
def test_unsafe_archive_paths_are_refused(name):
    with pytest.raises(sm.TransferError):
        sm._safe_arc(name)


def test_encode_project_matches_claude_code_folder_names():
    assert sm.encode_project(Path(r"C:\Users\neuma_p1qrsic\Repo\agentic-ops1")) \
        .lower() == "c--users-neuma-p1qrsic-repo-agentic-ops1"


def test_share_memory_merges_points_settings_and_links(tmp_path):
    home = tmp_path / "home"
    repo, other = Path("/r/proj"), Path("/r/other")  # only encoded into a folder name; short keeps Windows under MAX_PATH
    old = sm.memory_dir(home, repo)
    _write(old / "MEMORY.md", "# Memory Index\n\n- [A](a.md) - a\n")
    _write(old / "a.md", "fact a\n")
    _write(sm.memory_dir(home, other) / "MEMORY.md", "# Memory Index\n\n- [B](b.md) - b\n")
    _write(sm.memory_dir(home, other) / "b.md", "fact b\n")
    _write(home / ".claude" / "settings.json", json.dumps({"model": "x"}))
    shared = home / "OneDrive" / "ClaudeMemory" / "proj"

    notes = sm.share_memory(home, shared, [repo, other], tmp_path / "bk")
    assert (shared / "a.md").read_text() == "fact a\n"
    assert (shared / "b.md").read_text() == "fact b\n"
    index = (shared / "MEMORY.md").read_text()
    assert "- [A](a.md) - a" in index and "- [B](b.md) - b" in index
    cfg = json.loads((home / ".claude" / "settings.json").read_text())
    assert cfg == {"model": "x", "autoMemoryDirectory": "~/OneDrive/ClaudeMemory/proj"}
    assert sm._is_link(old)
    assert Path(os.path.realpath(old)) == Path(os.path.realpath(shared))
    assert any("autoMemoryDirectory" in n for n in notes)

    # a session that started before the switch writes through the old path
    (old / "c.md").write_text("fact c\n")
    assert (shared / "c.md").exists()
    # idempotent
    again = sm.share_memory(home, shared, [repo, other], tmp_path / "bk2")
    assert all("already shared" in n for n in again)


def test_share_memory_keeps_shared_copy_when_both_differ(tmp_path):
    home = tmp_path / "home"
    repo = Path("/r/proj")
    _write(sm.memory_dir(home, repo) / "x.md", "laptop version\n")
    shared = home / "OneDrive" / "ClaudeMemory" / "proj"
    _write(shared / "x.md", "pc version\n")
    notes = sm.share_memory(home, shared, [repo], tmp_path / "bk")
    assert (shared / "x.md").read_text() == "pc version\n"
    assert any("differing" in n for n in notes)
    assert (tmp_path / "bk" / f"memory-{sm.encode_project(repo)}" / "x.md").read_text() == "laptop version\n"
