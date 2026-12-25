"""private_sync.py: small private files between devices, through a private repo.

The contract: an edit, a new file and a deletion on one device reach the other;
nothing edited on two devices is ever overwritten silently; nothing leaves a
device without the first yes, to a repo not confirmed private, or when it looks
like a key; nothing private lands where the public repo would commit it.
All files and names here are invented.
"""
import importlib.util
import subprocess
import zipfile
from pathlib import Path

import pytest

from hooklib import TOOLS


def _load():
    spec = importlib.util.spec_from_file_location("private_sync", TOOLS / "private_sync.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ps = _load()
HOURS = "workspace/hours-tracker/hours-tracker-2030-01-january.xlsx"
LOG = "workspace/clients/brisken/context/comms-log.md"


def run(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   check=True, capture_output=True)


def put(dev, rel, data):
    p = dev.primary / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else data.encode())


def read(dev, rel):
    p = dev.primary / rel
    return p.read_bytes() if p.exists() else None


def book(path_or_dev, rel, cell):
    p = path_or_dev.primary / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("xl/sharedStrings.xml", f"<t>{cell}</t>")


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    monkeypatch.setattr(ps, "is_private", lambda slug: True)
    remote = tmp_path / "private.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)

    def device(name):
        primary = tmp_path / name / "agentic-ops1"
        primary.mkdir(parents=True)
        run(primary, "init", "-q", "-b", "main")
        (primary / ".gitignore").write_text("/workspace/hours-tracker/\nworkspace/clients/*/context/\n")
        clone = tmp_path / name / ps.CLONE_NAME
        subprocess.run(["git", "clone", "-q", "--no-checkout", str(remote), str(clone)],
                       check=True, capture_output=True)
        return ps.Device(primary, clone)

    return device


@pytest.fixture
def pair(world):
    """Two devices already in step on one workbook and one text log."""
    a, b = world("pc"), world("laptop")
    book(a, HOURS, "one")
    put(a, LOG, "".join(f"line {i}\n" for i in range(12)))
    ps.sync(a, approve=True)
    ps.sync(b)
    assert read(b, HOURS) == read(a, HOURS)
    return a, b


def remote_files(dev):
    dev.fetch()
    return set(dev.remote(dev.head(), dict(ps.DEFAULTS)))


# --- both directions -----------------------------------------------------------

def test_edits_travel_both_ways(pair):
    a, b = pair
    book(b, HOURS, "two")
    assert ps.sync(b)["uploaded"] == [HOURS]
    assert ps.sync(a)["downloaded"] == [HOURS]
    assert read(a, HOURS) == read(b, HOURS)
    book(a, HOURS, "three")
    ps.sync(a)
    ps.sync(b)
    assert read(b, HOURS) == read(a, HOURS)
    assert not any(ps.sync(a)[k] for k in ("uploaded", "downloaded", "deleted"))


def test_deletion_travels_but_an_edit_beats_it(pair):
    a, b = pair
    (a.primary / HOURS).unlink()
    (a.primary / LOG).unlink()
    put(b, LOG, "edited while the other device deleted it\n")
    ps.sync(a)
    ps.sync(b)
    assert read(b, HOURS) is None
    ps.sync(a)
    assert read(a, LOG) == read(b, LOG) != None  # noqa: E711


def test_bytes_are_kept_exactly(pair):
    a, b = pair
    put(a, "workspace/clients/brisken/context/ü mit space.csv", b"a;b\r\n1;2\n\xff")
    ps.sync(a)
    ps.sync(b)
    assert read(b, "workspace/clients/brisken/context/ü mit space.csv") == b"a;b\r\n1;2\n\xff"


# --- the same file on two devices ----------------------------------------------

def test_workbook_edited_twice_is_a_conflict_and_nothing_is_overwritten(pair):
    a, b = pair
    book(a, HOURS, "from pc")
    book(b, HOURS, "from laptop")
    ps.sync(a)
    mine, theirs = read(b, HOURS), read(a, HOURS)
    res = ps.sync(b)
    assert list(res["conflicts"]) == [HOURS]
    assert read(b, HOURS) == mine
    assert (ps.backups() / "conflicts" / HOURS).read_bytes() == theirs
    ps.sync(a)
    assert read(a, HOURS) == theirs
    assert not ps.locally_changed(b), "a standing conflict must not re-sync every turn"


@pytest.mark.parametrize("keep", ["local", "remote"])
def test_resolve_settles_the_conflict_on_both_devices(pair, keep):
    a, b = pair
    book(a, HOURS, "from pc")
    book(b, HOURS, "from laptop")
    ps.sync(a)
    ps.sync(b)
    mine, theirs = read(b, HOURS), read(a, HOURS)
    ps.resolve(b, [HOURS], keep)
    assert not ps.sync(b)["conflicts"]
    ps.sync(a)
    want = mine if keep == "local" else theirs
    assert read(a, HOURS) == read(b, HOURS) == want
    if keep == "remote":
        assert [p.read_bytes() for p in ps.backups().glob(f"2*/{HOURS}")] == [mine]


def test_text_edited_in_different_places_merges(pair):
    a, b = pair
    put(a, LOG, read(a, LOG).replace(b"line 1\n", b"pc edit\n"))
    put(b, LOG, read(b, LOG).replace(b"line 10\n", b"laptop edit\n"))
    ps.sync(a)
    assert ps.sync(b)["merged"] == [LOG]
    ps.sync(a)
    assert read(a, LOG) == read(b, LOG)
    assert b"pc edit" in read(a, LOG) and b"laptop edit" in read(a, LOG)


def test_text_edited_in_the_same_place_is_a_conflict(pair):
    a, b = pair
    put(a, LOG, read(a, LOG).replace(b"line 5\n", b"pc\n"))
    put(b, LOG, read(b, LOG).replace(b"line 5\n", b"laptop\n"))
    ps.sync(a)
    assert LOG in ps.sync(b)["conflicts"]


def test_new_device_with_a_different_old_copy_is_asked_not_overwritten(pair, world):
    c = world("third")
    book(c, HOURS, "older copy")
    before = read(c, HOURS)
    assert HOURS in ps.sync(c)["conflicts"]
    assert read(c, HOURS) == before


def test_other_device_pushing_in_between_is_retried(pair, monkeypatch):
    a, b = pair
    put(b, "workspace/clients/brisken/context/b.md", "b\n")
    put(a, "workspace/clients/brisken/context/a.md", "a\n")
    real, raced = ps.commit_and_push, []

    def racing(dev, *args):
        if dev is a and not raced:
            raced.append(1)
            ps.sync(b)
        return real(dev, *args)
    monkeypatch.setattr(ps, "commit_and_push", racing)
    ps.sync(a)
    assert {"workspace/clients/brisken/context/a.md", "workspace/clients/brisken/context/b.md"} <= remote_files(a)


# --- what must not leave -------------------------------------------------------

def test_first_upload_waits_for_the_owner(world):
    a = world("pc")
    book(a, HOURS, "one")
    assert ps.sync(a)["awaiting_approval"] == [HOURS]
    assert remote_files(a) == set()
    ps.sync(a, approve=True)
    assert remote_files(a) == {HOURS}


def test_remote_not_confirmed_private_gets_nothing(world, monkeypatch):
    a = world("pc")
    book(a, HOURS, "one")
    monkeypatch.setattr(ps, "is_private", lambda slug: False)
    with pytest.raises(ps.SyncError, match="private"):
        ps.sync(a, approve=True)
    assert remote_files(a) == set()


def test_unlisted_client_never_travels(world):
    a = world("pc")
    book(a, HOURS, "one")
    put(a, "workspace/clients/newco/context/list.csv", "x\n")
    ps.sync(a, approve=True)
    assert remote_files(a) == {HOURS}


def test_keys_and_big_files_are_held_and_never_read_as_deleted(pair):
    a, b = pair
    base = "workspace/clients/brisken/context/"
    fake = "sk-" + "a1B2" * 8
    put(a, base + ".env", "X=1\n")
    put(a, base + "notes.md", f"use {fake} here\n")
    book(a, base + "sheet.xlsx", fake)
    put(a, base + "deck.bin", b"\0" * (11 * 1024 * 1024))
    put(a, LOG, f"api_key: {'q9' * 12}\n")  # was synced before, now holds a key
    res = ps.sync(a)
    assert {base + n for n in (".env", "notes.md", "sheet.xlsx", "deck.bin")} | {LOG} == set(res["held"])
    assert remote_files(a) == {HOURS, LOG}
    ps.sync(b)
    assert b"line 5" in read(b, LOG)


def test_private_file_never_lands_where_the_public_repo_would_commit_it(pair):
    a, b = pair
    (b.primary / ".gitignore").write_text("")
    new = "workspace/clients/brisken/context/new.md"
    put(a, new, "x\n")
    ps.sync(a)
    assert new in ps.sync(b)["skipped"]
    assert read(b, new) is None
    (b.primary / ".gitignore").write_text("workspace/clients/*/context/\n")
    ps.sync(b)
    assert read(b, new) == b"x\n"


@pytest.mark.parametrize("rel", ["../x", "workspace/clients/brisken/context/../../../../x", "/etc/x",
                                 "workspace/clients/brisken/context/a:b", "tools/x.py"])
def test_unsafe_paths_are_out_of_scope(rel):
    assert not ps.in_scope(rel, ps.DEFAULTS)


def test_losing_the_folder_does_not_empty_the_other_device(world):
    a = world("pc")
    for i in range(12):
        put(a, f"workspace/clients/brisken/context/{i}.md", f"{i}\n")
    ps.sync(a, approve=True)
    for p in (a.primary / "workspace/clients/brisken/context").iterdir():
        p.unlink()
    assert len(ps.sync(a)["deletes_refused"]) == 12
    assert len(remote_files(a)) == 12
    ps.sync(a, allow_deletes=True)
    assert remote_files(a) == set()


# --- privacy check, hours tools, hooks -----------------------------------------

@pytest.mark.parametrize("url,slug", [
    ("https://github.com/o/n.git", "o/n"), ("https://github.com/o/n", "o/n"), ("git@github.com:o/n.git", "o/n"),
    ("http://proxy@127.0.0.1:4100/git/o/n", "o/n"), ("https://example.com/o/n", None), ("/tmp/x.git", None)])
def test_slug_of(url, slug):
    assert ps.slug_of(url) == slug


def test_unknown_visibility_counts_as_not_private(monkeypatch):
    monkeypatch.setattr(ps.shutil, "which", lambda _: None)
    assert ps.is_private("o/n") is False


def test_hours_write_pulls_first_and_stops_on_a_double_edit(pair, monkeypatch):
    a, b = pair
    monkeypatch.setattr(ps, "primary_root", lambda: b.primary)
    monkeypatch.setattr(ps, "private_dir", lambda _: b.clone)
    folder = b.primary / "workspace" / "hours-tracker"
    book(a, HOURS, "newer on pc")
    ps.sync(a)
    assert ps.before_write(folder) is None
    assert read(b, HOURS) == read(a, HOURS)
    book(a, HOURS, "again on pc")
    book(b, HOURS, "and on laptop")
    ps.sync(a)
    assert "differs between devices" in ps.before_write(folder)
    assert ps.before_write(a.primary / "elsewhere.xlsx") is None


def test_hook_is_silent_without_the_private_repo_and_survives_offline(pair, monkeypatch, capsys, tmp_path):
    a, _ = pair
    monkeypatch.setattr(ps, "primary_root", lambda: a.primary)
    monkeypatch.setenv("AGENTIC_OPS_PRIVATE", str(tmp_path / "none"))
    assert ps.main(["sync", "--hook"]) == 0
    assert capsys.readouterr().out == ""
    monkeypatch.setenv("AGENTIC_OPS_PRIVATE", str(a.clone))
    run(a.clone, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    assert ps.main(["sync", "--hook"]) == 0
    assert "could not reach" in capsys.readouterr().out


def test_plan_writes_nothing_and_works_before_the_repo_exists(world, monkeypatch, capsys, tmp_path):
    a = world("pc")
    book(a, HOURS, "one")
    put(a, "workspace/clients/newco/context/x.md", "x\n")
    monkeypatch.setattr(ps, "primary_root", lambda: a.primary)
    monkeypatch.setenv("AGENTIC_OPS_PRIVATE", str(tmp_path / "none"))
    assert ps.main(["plan"]) == 0
    out = capsys.readouterr().out
    assert HOURS in out and "newco" in out and "nothing was written" in out
    assert remote_files(a) == set()


def test_hours_tools_call_the_guard():
    for name in ("log-brisken-hours.py", "roll-hours-month.py"):
        text = (Path(TOOLS) / name).read_text(encoding="utf-8")
        assert "private_sync.before_write" in text and "private_sync.after_write" in text
