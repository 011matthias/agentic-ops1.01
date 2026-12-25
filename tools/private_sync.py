# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Two-way sync of small private files between devices, through a PRIVATE repo.

This repo is public, so hours workbooks and client context/ are gitignored and
used to exist on one machine only. This tool mirrors them, at the same relative
paths, into a private companion repo cloned next to the primary checkout
(`agentic-ops1-context`, or $AGENTIC_OPS_PRIVATE).

    uv run tools/private_sync.py plan        list every file and what would happen; writes nothing
    uv run tools/private_sync.py setup --repo OWNER/NAME
    uv run tools/private_sync.py sync [--approve-first-upload] [--allow-deletes]
    uv run tools/private_sync.py resolve PATH... | --all  --keep local|remote

How it decides: for each path it compares the live file, the private repo and
the version both agreed on at the last sync. Changed on one side: that side
wins. Changed on both: text is merged when the edits do not touch, anything
else (every workbook) is a CONFLICT: both versions are kept and nothing is
overwritten until `resolve`. An edit beats a deletion.

What is refused:
  - uploading to a repo GitHub does not report as private
  - a device's first upload without --approve-first-upload (the owner's yes)
  - clients that are not listed: scope is an allow-list, so a new client's data
    never travels by default. Override the defaults with `private-sync.json` at
    the root of the private repo: {"include": [...], "max_mb": N, "allow": [...]}
  - credential-named files, files whose content looks like a key, files above
    the size cap. Keys stay in the vault. The content check is a net, not proof:
    it reads text and Office files, not PDFs or images.
  - restoring a file to a path the public repo does not ignore
  - mass deletion, without --allow-deletes

Hooks run `sync --hook` at session start (.claude/settings.json) and
`sync --hook --if-changed` at turn end (tools/wire-hooks.py). They are silent until the private clone exists and
never fail a session.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLONE_NAME = "agentic-ops1-context"
CONFIG = "private-sync.json"
REF = "refs/remotes/origin/main"
DEFAULTS = {
    "include": ["workspace/hours-tracker/", "workspace/clients/brisken/context/",
                "workspace/clients/meji-media/context/"],
    "max_mb": 10,
    "allow": [],  # exact paths the owner cleared after the content check held them
}
RULES_VERSION = 1  # bump when the content check changes: it invalidates the scan cache
LOCK_STALE_SECONDS = 15 * 60
OFFICE = (".xlsx", ".xlsm", ".docx", ".pptx")
BAD_NAME = re.compile(r'[<>:"|?*\\\x00-\x1f]|[. ]$')

SECRET_CONTENT = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    rb"|\bsk-[A-Za-z0-9_-]{20,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}"
    rb"|\bgithub_pat_[A-Za-z0-9_]{30,}|\bxox[abprs]-[A-Za-z0-9-]{10,}|\bAIza[0-9A-Za-z_-]{30,}"
    rb"|\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}"
    rb"|(?i:api[_-]?key|secret|passw(?:or[dt]|d)|passwort|access[_-]?token|refresh[_-]?token)"
    rb"[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-./+~]{16,}"
    rb"|(?i:bearer)\s+[A-Za-z0-9_\-./+~]{20,}")


class SyncError(Exception):
    pass


class Offline(SyncError):
    pass


# --- git -----------------------------------------------------------------------

def _run(root: Path, *args: str, data: bytes | None = None, env: dict | None = None,
         timeout: int = 300) -> subprocess.CompletedProcess:
    full = {**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})}
    try:
        return subprocess.run(["git", "-C", str(root), *args], input=data,
                              capture_output=True, env=full, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Offline(f"git {args[0]} timed out") from None


def git(root: Path, *args: str, data: bytes | None = None, env: dict | None = None) -> bytes:
    r = _run(root, *args, data=data, env=env)
    if r.returncode:
        raise SyncError(f"git {args[0]} failed: {r.stderr.decode(errors='replace').strip()[:300]}")
    return r.stdout


def primary_root(start: Path = HERE.parent) -> Path:
    """The main checkout: gitignored files live there, never in a linked worktree."""
    r = _run(start, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = Path(r.stdout.decode().strip()) if r.returncode == 0 else None
    return common.parent if common and common.name == ".git" else start


def private_dir(primary: Path) -> Path:
    env = os.environ.get("AGENTIC_OPS_PRIVATE")
    return Path(env) if env else primary.parent / CLONE_NAME


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def slug_of(url: str) -> str | None:
    m = re.match(r"(?:https?://(?:[^/@]*@)?(?:github\.com|localhost|127\.0\.0\.1)(?::\d+)?/|git@github\.com:)"
                 r"(?:.*/)?([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", url)
    return f"{m[1]}/{m[2]}" if m else None


def is_private(slug: str | None) -> bool:
    """True only when GitHub itself says so; unknown counts as not private."""
    if not slug or not shutil.which("gh"):
        return False
    try:
        r = subprocess.run(["gh", "api", f"repos/{slug}", "--jq", ".private"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
    except subprocess.TimeoutExpired:
        return False
    return r.returncode == 0 and r.stdout.strip() == "true"


# --- scope and scan ------------------------------------------------------------

def _load_sweep():
    spec = importlib.util.spec_from_file_location("repo_sweep", HERE / "repo-sweep.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_sweep = _load_sweep()  # one credential-name list for both tools


def in_scope(rel: str, cfg: dict) -> bool:
    parts = rel.split("/")
    if rel.startswith("/") or any(p in ("", ".", "..") or p in _sweep.JUNK_DIRS or BAD_NAME.search(p)
                                  for p in parts):
        return False
    return any(rel.startswith(i) for i in cfg["include"])


def name_reason(rel: str) -> str | None:
    if _sweep.is_credential_name(rel):
        return "credential-style name"
    return None


def content_reason(rel: str, data: bytes) -> str | None:
    if rel.lower().endswith(OFFICE):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                xml = [re.sub(rb"<[^>]+>", b" ", z.read(i)) for i in z.infolist()
                       if i.filename.endswith(".xml") and i.file_size < 50 * 1024 * 1024]
        except (zipfile.BadZipFile, RuntimeError, OSError):
            return "Office file could not be read for the key check"
        return "content looks like a key" if any(SECRET_CONTENT.search(x) for x in xml) else None
    return "content looks like a key" if SECRET_CONTENT.search(data) else None


def _is_link(p: Path) -> bool:
    return p.is_symlink() or getattr(os.path, "isjunction", lambda _: False)(p)


def scan(primary: Path, cfg: dict, cache: dict) -> tuple[dict, dict, dict]:
    """(live {rel: sha}, held {rel: reason}, new cache). A file that exists but
    cannot travel is `held`, never absent: absent would read as a deletion."""
    live, held, fresh = {}, {}, {}
    cap = cfg["max_mb"] * 1024 * 1024
    for inc in cfg["include"]:
        base = primary / inc
        for folder, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in _sweep.JUNK_DIRS
                       and not _is_link(Path(folder) / d)]
            for f in files:
                p = Path(folder) / f
                rel = p.relative_to(primary).as_posix()
                if f.startswith("~$") or f.endswith(".ps-tmp"):
                    continue
                if p.is_symlink() or not in_scope(rel, cfg):
                    held[rel] = "link or unsupported name"
                    continue
                why = name_reason(rel)
                try:
                    st = p.stat()
                    if not why and st.st_size > cap:
                        why = f"larger than {cfg['max_mb']} MB"
                    if why:
                        held[rel] = why
                        continue
                    hit = cache.get(rel)
                    if hit and hit[:3] == [RULES_VERSION, st.st_size, st.st_mtime_ns]:
                        sha, why = hit[3], hit[4]
                    else:
                        data = p.read_bytes()
                        sha, why = blob_sha(data), content_reason(rel, data)
                except FileNotFoundError:
                    continue
                except OSError as e:
                    held[rel] = f"not readable ({type(e).__name__})"
                    continue
                fresh[rel] = [RULES_VERSION, st.st_size, st.st_mtime_ns, sha, why]
                if why and rel not in cfg["allow"]:
                    held[rel] = why
                else:
                    live[rel] = sha
    return live, held, fresh


# --- one device's view ---------------------------------------------------------

class Device:
    def __init__(self, primary: Path, clone: Path):
        self.primary, self.clone = primary, clone
        self.ready = (clone / ".git").exists()
        if self.ready:
            box = clone / ".git" / "private-sync"
            box.mkdir(exist_ok=True)
            key = hashlib.sha1(str(primary).encode()).hexdigest()[:12]
            self.state_file, self.lock_file = box / f"{key}.json", box / "lock"
        self.state = {"base": {}, "base_commit": None, "approved": False, "conflicts": {}, "cache": {}}
        if self.ready and self.state_file.exists():
            self.state.update(json.loads(self.state_file.read_text(encoding="utf-8")))

    def save(self) -> None:
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state), encoding="utf-8")
        os.replace(tmp, self.state_file)

    @contextmanager
    def lock(self):
        try:
            if time.time() - self.lock_file.stat().st_mtime > LOCK_STALE_SECONDS:
                self.lock_file.unlink()
        except FileNotFoundError:
            pass
        try:
            os.close(os.open(self.lock_file, os.O_CREAT | os.O_EXCL))
        except FileExistsError:
            raise SyncError("another sync is running on this device") from None
        try:
            yield
        finally:
            self.lock_file.unlink(missing_ok=True)

    def fetch(self) -> None:
        r = _run(self.clone, "fetch", "--quiet", "origin")
        if r.returncode:
            raise Offline(f"could not reach the private repo: {r.stderr.decode(errors='replace').strip()[:200]}")

    def head(self) -> str | None:
        if not self.ready:
            return None
        r = _run(self.clone, "rev-parse", "--verify", "--quiet", REF)
        return r.stdout.decode().strip() or None

    def blob(self, sha: str) -> bytes:
        return git(self.clone, "cat-file", "blob", sha)

    def config(self, head: str | None) -> dict:
        cfg = dict(DEFAULTS)
        if head:
            r = _run(self.clone, "cat-file", "blob", f"{head}:{CONFIG}")
            if r.returncode == 0:
                try:
                    cfg.update(json.loads(r.stdout))
                    cfg["include"] = [i.rstrip("/") + "/" for i in cfg["include"]]
                    if any(len(i.split("/")) < 3 or ".." in i.split("/") for i in cfg["include"]):
                        raise ValueError("an include is too broad")
                except (ValueError, TypeError, AttributeError) as e:
                    raise SyncError(f"{CONFIG} in the private repo is not usable: {e}") from None
        return cfg

    def remote(self, head: str | None, cfg: dict) -> dict:
        out = {}
        if head:
            for row in git(self.clone, "ls-tree", "-r", "-z", head).split(b"\0"):
                if row:
                    meta, name = row.split(b"\t", 1)
                    mode, _kind, sha = meta.decode().split()
                    rel = name.decode("utf-8", "replace")
                    if mode in ("100644", "100755") and in_scope(rel, cfg) and not name_reason(rel):
                        out[rel] = sha
        return out


def merge_text(dev: Device, ours: bytes, base_sha: str | None, theirs_sha: str) -> bytes | None:
    if not base_sha:
        return None
    try:
        base, theirs = dev.blob(base_sha), dev.blob(theirs_sha)
    except SyncError:
        return None
    if any(b"\0" in x for x in (ours, base, theirs)):
        return None
    with tempfile.TemporaryDirectory() as td:
        names = []
        for n, d in (("ours", ours), ("base", base), ("theirs", theirs)):
            (Path(td) / n).write_bytes(d)
            names.append(str(Path(td) / n))
        r = _run(dev.clone, "merge-file", "-p", *names)
    return r.stdout if r.returncode == 0 else None


def decide(live: dict, held: dict, remote: dict, base: dict) -> dict:
    """Pure three-way comparison: {rel: action}."""
    out = {}
    for rel in sorted(set(live) | set(remote) | set(base)):
        if rel in held:
            continue
        mine, theirs, was = live.get(rel), remote.get(rel), base.get(rel)
        if mine == theirs:
            continue
        if mine is None:
            out[rel] = "delete-remote" if theirs == was else "download"
        elif theirs is None:
            out[rel] = "delete-local" if mine == was else "upload"
        elif mine == was:
            out[rel] = "download"
        elif theirs == was:
            out[rel] = "upload"
        else:
            out[rel] = "both-changed"
    return out


def too_many_deletes(actions: dict, base: dict) -> bool:
    n = sum(a.startswith("delete") for a in actions.values())
    return n > max(5, len(base) // 4)


def not_ignored(primary: Path, rels: list[str]) -> set[str]:
    """Paths the PUBLIC repo would pick up. Private files must never land there."""
    if not rels:
        return set()
    r = _run(primary, "check-ignore", "-z", "--stdin", data="\0".join(rels).encode() + b"\0")
    if r.returncode not in (0, 1):
        return set(rels)
    return set(rels) - set(r.stdout.decode("utf-8", "replace").split("\0"))


def commit_and_push(dev: Device, head: str | None, puts: dict[str, bytes], drops: list[str]) -> str | None:
    """New commit id, or None when another device pushed first."""
    rows = []
    for rel, data in puts.items():
        sha = git(dev.clone, "hash-object", "-w", "--stdin", data=data).decode().strip()
        rows.append(f"100644 {sha}\t{rel}")
    rows += [f"0 {'0' * 40}\t{rel}" for rel in drops]
    with tempfile.TemporaryDirectory() as td:
        env = {"GIT_INDEX_FILE": str(Path(td) / "index")}
        for k in ("AUTHOR", "COMMITTER"):
            env |= {f"GIT_{k}_NAME": "private-sync", f"GIT_{k}_EMAIL": "private-sync@localhost"}
        if head:
            git(dev.clone, "read-tree", head, env=env)
        git(dev.clone, "update-index", "-z", "--index-info", data="\0".join(rows).encode() + b"\0", env=env)
        tree = git(dev.clone, "write-tree", env=env).decode().strip()
        msg = f"sync from {socket.gethostname()}: {len(puts)} changed, {len(drops)} deleted"
        new = git(dev.clone, "commit-tree", tree, *(["-p", head] if head else []), "-m", msg,
                  env=env).decode().strip()
    r = _run(dev.clone, "push", "--quiet", "origin", f"{new}:refs/heads/main")
    if r.returncode:
        dev.fetch()
        if dev.head() != head:
            return None
        raise SyncError(f"upload refused: {r.stderr.decode(errors='replace').strip()[:300]}")
    git(dev.clone, "update-ref", REF, new)
    return new


def sync(dev: Device, *, approve: bool = False, allow_deletes: bool = False) -> dict:
    with dev.lock():
        for _ in range(4):
            dev.fetch()
            res = _sync_once(dev, approve, allow_deletes)
            if res is not None:
                return res
        raise SyncError("other devices keep pushing; run it again")


def _sync_once(dev: Device, approve: bool, allow_deletes: bool) -> dict | None:
    st, head = dev.state, dev.head()
    cfg = dev.config(head)
    live, held, st["cache"] = scan(dev.primary, cfg, st["cache"])
    remote, base = dev.remote(head, cfg), st["base"]
    actions = decide(live, held, remote, base)
    res = {"uploaded": [], "downloaded": [], "merged": [], "deleted": [], "conflicts": {},
           "skipped": {}, "held": held, "awaiting_approval": [], "deletes_refused": []}

    if too_many_deletes(actions, base) and not allow_deletes:
        res["deletes_refused"] = [r for r, a in actions.items() if a.startswith("delete")]
        actions = {r: a for r, a in actions.items() if not a.startswith("delete")}

    outgoing = [r for r, a in actions.items() if a in ("upload", "delete-remote", "both-changed")]
    if approve or (remote and not outgoing):
        st["approved"] = True
    if not st["approved"]:
        res["awaiting_approval"] = [r for r in outgoing if actions[r] != "both-changed"]
        actions = {r: a for r, a in actions.items() if r not in res["awaiting_approval"]}

    puts, writes = {}, {}
    for rel, act in actions.items():
        if act not in ("upload", "both-changed"):
            continue
        try:
            data = (dev.primary / rel).read_bytes()
        except OSError as e:
            res["skipped"][rel] = f"not readable ({type(e).__name__})"
            continue
        if blob_sha(data) != live[rel]:
            res["skipped"][rel] = "changed while syncing"
        elif act == "upload":
            puts[rel] = data
        else:
            merged = merge_text(dev, data, base.get(rel), remote[rel]) if st["approved"] else None
            if merged is None or (content_reason(rel, merged) and rel not in cfg["allow"]):
                res["conflicts"][rel] = [live[rel], remote[rel]]
            else:
                puts[rel] = writes[rel] = merged
    drops = [r for r, a in actions.items() if a == "delete-remote"]

    new = head
    if puts or drops:
        slug = slug_of(git(dev.clone, "remote", "get-url", "origin").decode().strip())
        if not is_private(slug):
            raise SyncError(f"GitHub does not confirm that {slug or 'the remote'} is private; nothing uploaded")
        new = commit_and_push(dev, head, puts, drops)
        if new is None:
            return None

    # The remote is settled; now bring this device in line. Base moves only for
    # paths that really match, so an interrupted run simply continues next time.
    for rel, act in actions.items():
        if act == "download":
            writes[rel] = dev.blob(remote[rel])
    exposed = not_ignored(dev.primary, list(writes))
    agreed = {r: s for r, s in live.items() if remote.get(r) == s}
    for rel, data in puts.items():
        if rel not in writes:
            agreed[rel] = blob_sha(data)
            res["uploaded"].append(rel)
    for rel, data in writes.items():
        why = "the public repo does not ignore this path" if rel in exposed else \
            _replace(dev.primary, rel, live.get(rel), data)
        if why:
            res["skipped"][rel] = why
            continue
        agreed[rel] = blob_sha(data)
        res["merged" if rel in puts else "downloaded"].append(rel)
    for rel, act in actions.items():
        if act == "delete-local":
            p = dev.primary / rel
            try:
                if blob_sha(p.read_bytes()) != live[rel]:
                    res["skipped"][rel] = "changed while syncing"
                    continue
                p.unlink()
            except OSError as e:
                res["skipped"][rel] = f"could not delete ({type(e).__name__})"
                continue
            res["deleted"].append(rel)
        elif act == "delete-remote":
            res["deleted"].append(rel)
    gone = set(res["deleted"]) | {r for r in base if r not in live and r not in remote and r not in held}
    st["base"] = {**{r: s for r, s in base.items() if r not in gone}, **agreed}
    st["base_commit"], st["conflicts"] = new, res["conflicts"]
    for rel, (_, theirs) in res["conflicts"].items():
        out = backups() / "conflicts" / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(dev.blob(theirs))
    dev.save()
    return res


def backups() -> Path:
    return Path.home() / ".private-sync-backups"


def _replace(primary: Path, rel: str, expected: str | None, data: bytes) -> str | None:
    """Write `rel` unless it changed since the scan. Returns why not, or None."""
    p = primary / rel
    try:
        now = blob_sha(p.read_bytes()) if p.exists() else None
        if now != expected:
            return "changed while syncing"
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.parent.resolve().is_relative_to(primary.resolve()):
            return "folder points outside the repo"
        tmp = p.with_name(p.name + ".ps-tmp")
        tmp.write_bytes(data)
        try:
            os.replace(tmp, p)
        finally:
            tmp.unlink(missing_ok=True)
    except OSError as e:
        return f"open in another program? ({type(e).__name__})"
    return None


def resolve(dev: Device, rels: list[str], keep: str) -> None:
    """Settle conflicts by moving the agreed version; the next sync does the rest."""
    with dev.lock():
        known = dev.state["conflicts"]
        for rel in rels:
            if rel not in known:
                raise SyncError(f"no conflict recorded for {rel}")
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        for rel in rels:
            p = dev.primary / rel
            mine, theirs = known[rel]
            if keep == "local":
                dev.state["base"][rel] = theirs
            else:
                data = p.read_bytes()
                if blob_sha(data) != mine:
                    raise SyncError(f"{rel} changed since the conflict was found; run sync first")
                parked = backups() / stamp / rel
                parked.parent.mkdir(parents=True, exist_ok=True)
                parked.write_bytes(data)
                dev.state["base"][rel] = mine
        dev.save()


def locally_changed(dev: Device) -> bool:
    """Cheap turn-end question: did a file here move since the last sync?"""
    cfg = dev.config(dev.head())
    live, held, dev.state["cache"] = scan(dev.primary, cfg, dev.state["cache"])
    base, conflicts = dev.state["base"], dev.state["conflicts"]
    return any(base.get(r) != s and conflicts.get(r, [None])[0] != s for r, s in live.items()) \
        or any(r not in live and r not in held and in_scope(r, cfg) for r in base)


# --- used by the hours tools ---------------------------------------------------

def before_write(path: Path) -> str | None:
    """Pull before editing a synced workbook. Returns a reason to STOP, or None.
    Offline is no reason: the next sync still detects a double edit."""
    return _around(path, "before")


def after_write(path: Path) -> str | None:
    return _around(path, "after")


def _around(path: Path, when: str) -> str | None:
    primary = primary_root()
    dev = Device(primary, private_dir(primary))
    try:
        rel = Path(path).resolve().relative_to(primary.resolve()).as_posix()
    except ValueError:
        return None
    if not dev.ready:
        return None
    try:
        res = sync(dev)
    except SyncError as e:
        print(f"private-sync: {e}; continuing with this device's copy", file=sys.stderr)
        return None
    # a folder (month rollover) stands for every workbook in it
    hit = [r for r in {**res["conflicts"], **res["skipped"]} if r == rel or r.startswith(rel + "/")]
    if hit:
        return (f"private-sync: {', '.join(hit)} differs between devices. " +
                ("Nothing was written. " if when == "before" else "") +
                "Compare the copies, then run private_sync.py resolve.")
    return None


# --- cli -----------------------------------------------------------------------

def _mb(n: int) -> str:
    return f"{n / 1024 / 1024:,.1f} MB"


def cmd_plan(dev: Device) -> int:
    if dev.ready:
        dev.fetch()
    head = dev.head()
    cfg = dev.config(head)
    live, held, _ = scan(dev.primary, cfg, dev.state["cache"])
    actions = decide(live, held, dev.remote(head, cfg), dev.state["base"])
    up = 0
    for rel, act in actions.items():
        size = (dev.primary / rel).stat().st_size if rel in live else 0
        up += size if act == "upload" else 0
        print(f"{act:<14} {_mb(size):>10}  {rel}")
    for rel, why in sorted(held.items()):
        print(f"{'stays here':<14} {'':>10}  {rel}  ({why})")
    counts = {a: list(actions.values()).count(a) for a in sorted(set(actions.values()))}
    print(f"\n{', '.join(f'{n} {a}' for a, n in counts.items()) or 'nothing to do'}; "
          f"{len(held)} stay on this device; upload size {_mb(up)}")
    clients = dev.primary / "workspace" / "clients"
    out = [d.name for d in sorted(clients.glob("*")) if (d / "context").is_dir()
           and not any(i.startswith(f"workspace/clients/{d.name}/") for i in cfg["include"])] if clients.is_dir() else []
    if out:
        print(f"not in scope, never synced: {', '.join(out)}")
    if not dev.ready:
        print(f"no private repo at {dev.clone} yet; nothing can be uploaded")
    print("nothing was written")
    return 0


def report(res: dict, *, quiet: bool = False) -> int:
    parts = [f"{len(res[k])} {k}" for k in ("uploaded", "downloaded", "merged", "deleted") if res[k]]
    if parts or not quiet:
        print("private-sync: " + (", ".join(parts) or "already up to date"))
    for rel in res["conflicts"]:
        print(f"  CONFLICT {rel}: changed on two devices, nothing overwritten. Other version: "
              f"{backups() / 'conflicts' / rel}. Ask the owner, then: "
              f"uv run tools/private_sync.py resolve \"{rel}\" --keep local|remote")
    for rel, why in res["skipped"].items():
        print(f"  skipped {rel}: {why}")
    if res["awaiting_approval"]:
        print(f"  {len(res['awaiting_approval'])} file(s) wait for the owner's yes to a first upload from this "
              "device: show `plan`, then sync --approve-first-upload")
    if res["deletes_refused"]:
        print(f"  {len(res['deletes_refused'])} deletions held back; if intended: sync --allow-deletes")
    if not quiet and res["held"]:
        print(f"  {len(res['held'])} file(s) stay on this device (see plan)")
    return 1 if res["conflicts"] or res["skipped"] or res["deletes_refused"] else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    s = sub.add_parser("setup")
    s.add_argument("--repo", required=True, metavar="OWNER/NAME")
    y = sub.add_parser("sync")
    y.add_argument("--hook", action="store_true", help="quiet, never fails")
    y.add_argument("--if-changed", action="store_true")
    y.add_argument("--approve-first-upload", action="store_true", help="only after the owner's explicit yes")
    y.add_argument("--allow-deletes", action="store_true")
    r = sub.add_parser("resolve")
    r.add_argument("paths", nargs="*")
    r.add_argument("--all", action="store_true")
    r.add_argument("--keep", choices=("local", "remote"), required=True)
    a = ap.parse_args(argv)
    hook = getattr(a, "hook", False)
    try:
        primary = primary_root()
        dev = Device(primary, private_dir(primary))
        if a.cmd == "plan":
            return cmd_plan(dev)
        if a.cmd == "setup":
            if dev.ready:
                print(f"already set up: {dev.clone}")
                return 0
            if not is_private(a.repo):
                raise SyncError(f"GitHub does not confirm that {a.repo} is private")
            git(primary, "clone", "--quiet", "--no-checkout", f"https://github.com/{a.repo}.git", str(dev.clone))
            print(f"cloned to {dev.clone}. Next: plan, then sync.")
            return 0
        if not dev.ready:
            if hook:
                return 0
            raise SyncError(f"no private repo at {dev.clone}; run setup first")
        if a.cmd == "resolve":
            rels = list(dev.state["conflicts"]) if a.all else [p.replace("\\", "/") for p in a.paths]
            if not rels:
                raise SyncError("name the files, or use --all")
            resolve(dev, rels, a.keep)
            return report(sync(dev))
        if a.if_changed and not locally_changed(dev):
            return 0
        code = report(sync(dev, approve=a.approve_first_upload, allow_deletes=a.allow_deletes), quiet=hook)
        return 0 if hook else code
    except SyncError as e:
        print(f"private-sync: {e}", file=sys.stdout if hook else sys.stderr)
        return 0 if hook else 1
    except Exception as e:  # noqa: BLE001 - a hook must never break a session
        if not hook:
            raise
        print(f"private-sync: unexpected {type(e).__name__}: {e}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
