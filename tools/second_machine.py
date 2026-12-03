# /// script
# requires-python = ">=3.12"
# dependencies = ["cryptography"]
# ///
"""Second machine: carry what git does not carry from this PC to a laptop.

export       (PC) pack, per the plan, each repo's gitignored and uncommitted
             files, its local-only commits, chosen home files and the plugin
             list into AES-256-GCM parts in a transfer folder (default
             OneDrive/ClaudeTransfer). The key goes into the vault, which
             already syncs, so only someone with the master password can open it.
import       (laptop) clone the repos, unpack into the home folder (a differing
             file already there is moved to ~/.second-machine-backups first,
             never overwritten), link the shared memory, reinstall plugins.
verify       decrypt and checksum every part, write nothing ("has OneDrive
             finished syncing, and is it intact?").
link-memory  make one OneDrive folder the Claude auto memory on this machine:
             merge the plan's repos' local memory into it, set
             autoMemoryDirectory in ~/.claude/settings.json ('~/'-relative, so
             the same value fits both machines) and turn each old local memory
             folder into a junction to it for sessions already running.
status       what this machine has.

The plan (which repos, exclusions, home files) is a private file,
~/.second-machine.json, never the repo: it names clients. It travels inside the
encrypted manifest, so the laptop ends up with the same plan.

    uv run tools/second_machine.py export --dry-run
    uv run tools/second_machine.py export
    uv run second_machine.py import --from <transfer folder>    (laptop)
"""
from __future__ import annotations

import argparse
import base64
import filecmp
import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path, PurePosixPath

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FORMAT = "sm1"
MAGIC = b"SM1\x00"
CHUNK = 64 * 1024 * 1024
BIG_FILE = 256 * 1024 * 1024
VAULT_ENTRY = "Second machine transfer"
META = "__sm__"
# never carried: rebuildable or machine-bound, wherever they sit
ALWAYS_SKIP = {"node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache",
               ".mypy_cache", ".next", ".astro", ".turbo", ".git"}
SKIP_SUFFIXES = (".tsbuildinfo", ".sm-tmp")


class TransferError(Exception):
    pass


# --- locations -----------------------------------------------------------------

def onedrive_root() -> Path:
    return Path(os.environ.get("OneDriveConsumer") or Path.home() / "OneDrive")


def encode_project(path: Path) -> str:
    """Claude Code's folder name for a project: every non-alphanumeric char -> '-'."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


def memory_dir(home: Path, repo_dir: Path) -> Path:
    return home / ".claude" / "projects" / encode_project(repo_dir) / "memory"


# --- crypto --------------------------------------------------------------------

def _seal(key: bytes, data: bytes, aad: bytes) -> bytes:
    nonce = secrets.token_bytes(12)
    return MAGIC + nonce + AESGCM(key).encrypt(nonce, data, aad)


def _unseal(key: bytes, blob: bytes, aad: bytes) -> bytes:
    if blob[:4] != MAGIC:
        raise InvalidTag()
    return AESGCM(key).decrypt(blob[4:16], blob[16:], aad)


def _aad(eid: str, label: str, index: int, last: bool) -> bytes:
    return f"{FORMAT}|{eid}|{label}|{index}|{'last' if last else 'more'}".encode()


class PartWriter:
    """File-like sink: encrypts the stream in CHUNK-sized parts. Each part's
    associated data binds export id, stream, position and whether it is the
    last one, so parts cannot be swapped, reordered or silently dropped."""

    def __init__(self, out: Path, label: str, key: bytes, eid: str):
        self.out, self.label, self.key, self.eid = out, label, key, eid
        self.buf = bytearray()
        self.index = 0
        self.sha = hashlib.sha256()
        self.size = 0

    def write(self, b) -> int:
        self.buf += b
        self.sha.update(b)
        self.size += len(b)
        while len(self.buf) > CHUNK:  # keep >= 1 byte back: the last part is written by finish()
            self._emit(bytes(self.buf[:CHUNK]), last=False)
            del self.buf[:CHUNK]
        return len(b)

    def _emit(self, data: bytes, last: bool) -> None:
        part = self.out / f"{self.label}-{self.index:04d}.bin"
        part.write_bytes(_seal(self.key, data, _aad(self.eid, self.label, self.index, last)))
        self.index += 1

    def finish(self) -> int:
        self._emit(bytes(self.buf), last=True)
        self.buf.clear()
        return self.index


class PartReader:
    def __init__(self, src: Path, label: str, key: bytes, eid: str):
        self.src, self.label, self.key, self.eid = src, label, key, eid
        self.index = 0
        self.buf = b""
        self.pos = 0
        self.done = False
        self.sha = hashlib.sha256()

    def _next(self) -> bytes:
        part = self.src / f"{self.label}-{self.index:04d}.bin"
        if not part.exists():
            raise TransferError(f"{part.name} is missing: the transfer is incomplete "
                                "(still syncing, or the export was cut short)")
        blob = part.read_bytes()
        for last in (False, True):
            try:
                data = _unseal(self.key, blob, _aad(self.eid, self.label, self.index, last))
                break
            except InvalidTag:
                continue
        else:
            raise TransferError(f"{part.name} failed its integrity check: wrong key, or the "
                                "file was damaged or altered. Nothing from it was used.")
        self.index += 1
        self.done = last
        self.sha.update(data)
        return data

    def read(self, n: int = -1) -> bytes:
        out = bytearray()
        while n < 0 or len(out) < n:
            if self.pos >= len(self.buf):
                if self.done:
                    break
                self.buf, self.pos = self._next(), 0
                continue
            take = len(self.buf) - self.pos if n < 0 else min(n - len(out), len(self.buf) - self.pos)
            out += self.buf[self.pos:self.pos + take]
            self.pos += take
        return bytes(out)

    def drain(self) -> None:
        while not (self.done and self.pos >= len(self.buf)):
            self.read(CHUNK)


# --- selection -----------------------------------------------------------------

def _git(repo: Path, *args: str, check: bool = True, binary: bool = False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode:
        raise TransferError(f"git {' '.join(args)} in {repo}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout if binary else r.stdout.decode("utf-8", errors="replace")


def _skipped(rel: str, excludes: list[str]) -> bool:
    parts = rel.split("/")
    if any(p in ALWAYS_SKIP for p in parts) or rel.endswith(SKIP_SUFFIXES):
        return True
    for e in excludes:
        e = e.rstrip("/")
        if rel == e or rel.startswith(e + "/"):
            return True
    return False


def _dead_weight(d: Path) -> bool:
    """A Python environment under any name (rebuildable), or a Chromium
    user-data folder: its cookies and logins are sealed with this machine's
    Windows key (DPAPI), so a copy cannot sign anything in elsewhere."""
    return (d / "pyvenv.cfg").is_file() or (d / "Local State").is_file()


def _walk(root: Path, start: str, excludes: list[str]) -> list[str]:
    """Files under root/start, as root-relative posix paths, pruning skips."""
    out = []
    base = root / start if start else root
    if start and _dead_weight(base):
        return out
    for dirpath, dirnames, filenames in os.walk(base):
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        rel_dir = "" if rel_dir == "." else rel_dir
        dirnames[:] = [d for d in dirnames
                       if not _skipped(f"{rel_dir}/{d}" if rel_dir else d, excludes)
                       and not _dead_weight(Path(dirpath) / d)]
        for f in filenames:
            rel = f"{rel_dir}/{f}" if rel_dir else f
            if not _skipped(rel, excludes) and (root / rel).is_file():
                out.append(rel)
    return out


def repo_files(repo: Path, excludes: list[str]) -> list[str]:
    """Gitignored plus untracked files to carry, repo-relative."""
    files = []
    ignored = _git(repo, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory")
    for e in filter(None, ignored.split("\0")):
        if e.endswith("/"):
            if not _skipped(e.rstrip("/"), excludes):
                files += _walk(repo, e.rstrip("/"), excludes)
        elif not _skipped(e, excludes) and (repo / e).is_file():
            files.append(e)
    untracked = _git(repo, "ls-files", "-z", "--others", "--exclude-standard")
    files += [u for u in filter(None, untracked.split("\0"))
              if not _skipped(u, excludes) and (repo / u).is_file()]
    return sorted(set(files))


def _plugins(home: Path) -> dict:
    pdir = home / ".claude" / "plugins"
    out = {"marketplaces": [], "plugins": []}
    try:
        for name, m in json.loads((pdir / "known_marketplaces.json").read_text(encoding="utf-8")).items():
            src = m.get("source", {})
            ref = src.get("repo") if src.get("source") == "github" else src.get("url")
            if ref:
                out["marketplaces"].append({"name": name, "source": ref})
        out["plugins"] = sorted(json.loads((pdir / "installed_plugins.json").read_text(encoding="utf-8"))
                                .get("plugins", {}))
    except (OSError, ValueError):
        pass
    return out


def collect(plan: dict, home: Path, workdir: Path, log=print) -> tuple[dict, list, list]:
    """Resolve the plan into (repo entries, meta files, data files).
    Files are (archive name, source path); archive names are home-relative."""
    root_rel = plan.get("repos_root", "Repo")
    entries, meta, data = [], [], []
    for name, spec in plan.get("repos", {}).items():
        repo = home / root_rel / name
        if not repo.is_dir():
            log(f"  skip repo {name}: not found")
            continue
        excludes = spec.get("exclude", [])
        entry = {"name": name}
        if (repo / ".git").exists():
            remote = _git(repo, "remote", "get-url", "origin", check=False).strip() or None
            branch = _git(repo, "branch", "--show-current").strip() or None
            entry.update(remote=remote, branch=branch, head=_git(repo, "rev-parse", "HEAD").strip())
            bundle = workdir / f"{name}.bundle"
            if remote is None:
                _git(repo, "bundle", "create", str(bundle), "--all")
                entry["bundle"] = "all"
            else:
                _git(repo, "fetch", "--prune", "--quiet", "origin", check=False)
                ahead = int(_git(repo, "rev-list", "--count", "HEAD", "--not", "--remotes").strip() or 0)
                if ahead:
                    _git(repo, "bundle", "create", str(bundle), "HEAD", "--not", "--remotes")
                    entry.update(bundle="head", local_only_commits=ahead)
            if bundle.exists():
                meta.append((f"{META}/{name}.bundle", bundle))
            patch = _git(repo, "diff", "--binary", "HEAD", binary=True)
            if patch.strip():
                (workdir / f"{name}.patch").write_bytes(patch)
                meta.append((f"{META}/{name}.patch", workdir / f"{name}.patch"))
                entry["patch"] = True
            rels = repo_files(repo, excludes)
        else:
            entry["plain"] = True
            rels = _walk(repo, "", excludes)
        data += [(f"{root_rel}/{name}/{r}", repo / r) for r in rels]
        entry["files"] = len(rels)
        entry["bytes"] = sum((repo / r).stat().st_size for r in rels)
        entries.append(entry)
    for hf in plan.get("home_files", []):
        p = home / hf.rstrip("/")
        if p.is_dir():
            data += [(f"{hf.rstrip('/')}/{r}", p / r) for r in _walk(p, "", [])]
        elif p.is_file():
            data.append((hf, p))
        else:
            log(f"  skip home file {hf}: not found")
    return {"repos": entries}, meta, data


def _write_stream(out: Path, label: str, key: bytes, eid: str, files: list, log=print) -> dict:
    w = PartWriter(out, label, key, eid)
    skipped, count = [], 0
    with tarfile.open(fileobj=w, mode="w|", format=tarfile.PAX_FORMAT) as tf:
        for arc, path in files:
            try:
                st = path.stat()
                ti = tarfile.TarInfo(arc)
                ti.mtime, ti.mode = st.st_mtime, 0o644
                if st.st_size > BIG_FILE:  # copy first: a file that changes mid-read would corrupt the stream
                    with tempfile.TemporaryDirectory() as td:
                        tmp = Path(td) / "f"
                        shutil.copyfile(path, tmp)
                        ti.size = tmp.stat().st_size
                        with tmp.open("rb") as fh:
                            tf.addfile(ti, fh)
                else:
                    blob = path.read_bytes()
                    ti.size = len(blob)
                    tf.addfile(ti, _Bytes(blob))
                count += 1
            except OSError as e:  # locked (a browser profile in use) or vanished
                skipped.append(f"{arc}: {e.strerror or e}")
    parts = w.finish()
    for s in skipped:
        log(f"  not carried (unreadable): {s}")
    return {"parts": parts, "sha256": w.sha.hexdigest(), "bytes": w.size, "files": count, "skipped": skipped}


class _Bytes:
    def __init__(self, b: bytes):
        self.b, self.p = b, 0

    def read(self, n: int = -1) -> bytes:
        end = len(self.b) if n < 0 else self.p + n
        out = self.b[self.p:end]
        self.p += len(out)
        return out


def export(plan: dict, home: Path, out: Path, key: bytes, eid: str, log=print) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    for old in list(out.glob("*.bin")) + [out / "info.json"]:
        old.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as td:
        manifest, meta, data = collect(plan, home, Path(td), log)
        manifest.update(format=FORMAT, export_id=eid, created=datetime.now().isoformat(timespec="seconds"),
                        source=platform.node(), plan=plan, plugins=_plugins(home))
        manifest["meta"] = _write_stream(out, "meta", key, eid, meta, log)
        manifest["data"] = _write_stream(out, "data", key, eid, data, log)
    (out / "manifest.bin").write_bytes(_seal(key, json.dumps(manifest).encode(), f"{FORMAT}|{eid}|manifest".encode()))
    (out / "info.json").write_text(json.dumps({
        "format": FORMAT, "export_id": eid, "created": manifest["created"],
        "parts": manifest["meta"]["parts"] + manifest["data"]["parts"] + 1,
        "bytes": manifest["data"]["bytes"]}, indent=1), encoding="utf-8")
    return manifest


# --- import --------------------------------------------------------------------

def _safe_arc(name: str) -> PurePosixPath:
    p = PurePosixPath(name)
    if p.is_absolute() or "\\" in name or ":" in name or any(x in ("..", "") for x in p.parts):
        raise TransferError(f"refusing unsafe path in transfer: {name!r}")
    return p


def _read_stream(src: Path, label: str, key: bytes, eid: str, expect: dict, dest_root: Path,
                 backups: Path | None) -> dict:
    r = PartReader(src, label, key, eid)
    stats = {"written": 0, "same": 0, "backed_up": 0, "failed": []}
    with tarfile.open(fileobj=r, mode="r|") as tf:
        for m in tf:
            if not m.isfile():
                continue
            arc = _safe_arc(m.name)
            dest = dest_root.joinpath(*arc.parts)
            tmp = dest.with_name(dest.name + ".sm-tmp")
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tf.extractfile(m) as fsrc, tmp.open("wb") as fdst:
                    shutil.copyfileobj(fsrc, fdst, 1 << 20)
                if dest.is_file() and filecmp.cmp(tmp, dest, shallow=False):
                    tmp.unlink()
                    stats["same"] += 1
                    continue
                if dest.exists() and backups is not None:
                    bk = backups.joinpath(*arc.parts)
                    bk.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(dest), str(bk))
                    stats["backed_up"] += 1
                os.replace(tmp, dest)
                os.utime(dest, (m.mtime, m.mtime))
                stats["written"] += 1
            except OSError as e:  # e.g. a path over Windows' 260-char limit; the rest still lands
                stats["failed"].append(f"{arc}: {e.strerror or e}")
                tmp.unlink(missing_ok=True)
    r.drain()
    if r.sha.hexdigest() != expect["sha256"]:
        raise TransferError(f"{label} stream checksum differs from the manifest")
    return stats


def verify(src: Path, key: bytes) -> dict:
    """Decrypt and checksum every part without writing anything."""
    eid = json.loads((src / "info.json").read_text(encoding="utf-8"))["export_id"]
    try:
        manifest = json.loads(_unseal(key, (src / "manifest.bin").read_bytes(), f"{FORMAT}|{eid}|manifest".encode()))
    except InvalidTag:
        raise TransferError("manifest.bin failed its integrity check: wrong key, or a different export") from None
    out = {}
    for label in ("meta", "data"):
        r = PartReader(src, label, key, eid)
        with tarfile.open(fileobj=r, mode="r|") as tf:
            files = sum(1 for m in tf if m.isfile())
        r.drain()
        if r.sha.hexdigest() != manifest[label]["sha256"] or files != manifest[label]["files"]:
            raise TransferError(f"{label} stream does not match the manifest")
        out[label] = {"files": files, "parts": r.index}
    return out


def _place_repo(dest: Path, entry: dict, meta_dir: Path, backups: Path, log=print) -> str:
    name = entry["name"]
    if entry.get("plain"):
        dest.mkdir(parents=True, exist_ok=True)
        return "folder"
    bundle, patch = meta_dir / f"{name}.bundle", meta_dir / f"{name}.patch"
    if (dest / ".git").exists():
        # never move a checkout this machine already works in: park the PC's state beside it
        if bundle.exists():
            spec = "+refs/heads/*:refs/remotes/pc/*" if entry.get("bundle") == "all" \
                else f"+HEAD:refs/remotes/pc/{entry.get('branch') or 'HEAD'}"
            _git(dest, "fetch", "--quiet", str(bundle), spec, check=False)
        if patch.exists():
            backups.mkdir(parents=True, exist_ok=True)
            shutil.copy2(patch, backups / f"{name}.uncommitted.patch")
            log(f"  {name}: already here, left as is; the PC's uncommitted changes are in "
                f"{backups / (name + '.uncommitted.patch')}")
        return "existing, untouched"
    if dest.exists() and any(dest.iterdir()):
        raise TransferError(f"{dest} exists but is not a git checkout: move it aside and re-run")
    dest.parent.mkdir(parents=True, exist_ok=True)
    branch = entry.get("branch")
    if entry.get("bundle") == "all":  # no remote anywhere: the bundle IS the repo
        subprocess.run(["git", "clone", "--quiet", str(bundle), str(dest)], check=True, capture_output=True)
        local = set(_git(dest, "for-each-ref", "--format=%(refname:strip=2)", "refs/heads").split())
        for b in _git(dest, "for-each-ref", "--format=%(refname:strip=3)", "refs/remotes/origin").split():
            if b != "HEAD" and b not in local:
                _git(dest, "branch", "--quiet", "--no-track", b, f"origin/{b}")
        if branch:
            _git(dest, "checkout", "--quiet", "-f", branch)
        _git(dest, "remote", "remove", "origin", check=False)
    else:
        r = subprocess.run(["git", "clone", "--quiet", "--no-checkout", entry["remote"], str(dest)],
                           capture_output=True)
        if r.returncode:
            raise TransferError(f"clone {entry['remote']} failed: {r.stderr.decode(errors='replace').strip()}")
        target = entry["head"]
        if entry.get("bundle") == "head":
            _git(dest, "fetch", "--quiet", str(bundle), "HEAD")
            target = "FETCH_HEAD"
        if branch:
            _git(dest, "checkout", "--quiet", "-f", "-B", branch, target)
            _git(dest, "branch", "--quiet", f"--set-upstream-to=origin/{branch}", check=False)
        else:
            _git(dest, "checkout", "--quiet", "-f", "--detach", target)
    if patch.exists():
        r = subprocess.run(["git", "-C", str(dest), "apply", "--binary", "--whitespace=nowarn", str(patch)],
                           capture_output=True)
        if r.returncode:
            backups.mkdir(parents=True, exist_ok=True)
            shutil.copy2(patch, backups / f"{name}.uncommitted.patch")
            log(f"  {name}: uncommitted changes did not apply cleanly; patch kept in {backups}")
    return f"cloned on {branch or 'detached ' + entry['head'][:8]}" + (" + uncommitted" if patch.exists() else "")


def import_(src: Path, home: Path, key: bytes, *, log=print) -> dict:
    info = json.loads((src / "info.json").read_text(encoding="utf-8"))
    eid = info["export_id"]
    try:
        manifest = json.loads(_unseal(key, (src / "manifest.bin").read_bytes(), f"{FORMAT}|{eid}|manifest".encode()))
    except InvalidTag:
        raise TransferError("manifest.bin failed its integrity check: wrong key, or a different export") from None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backups = home / ".second-machine-backups" / stamp
    root = home / manifest["plan"].get("repos_root", "Repo")
    result = {"repos": {}}
    with tempfile.TemporaryDirectory() as td:
        _read_stream(src, "meta", key, eid, manifest["meta"], Path(td), None)
        for entry in manifest["repos"]:
            result["repos"][entry["name"]] = _place_repo(root / entry["name"], entry, Path(td) / META, backups, log)
            log(f"  {entry['name']}: {result['repos'][entry['name']]}")
    result["files"] = _read_stream(src, "data", key, eid, manifest["data"], home, backups)
    result["backups"] = str(backups) if backups.exists() else None
    result["manifest"] = manifest
    return result


# --- memory --------------------------------------------------------------------

def _is_link(p: Path) -> bool:
    return p.is_symlink() or os.path.isjunction(p)


def _make_link(link: Path, target: Path) -> None:
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        if r.returncode:
            raise TransferError(f"mklink /J failed: {r.stdout.decode(errors='replace')}{r.stderr.decode(errors='replace')}")
    else:
        link.symlink_to(target, target_is_directory=True)


def _merge_memory(src: Path, shared: Path) -> int:
    """Copy memory files the shared folder lacks. Where both hold a different
    file the shared one wins (the caller parks the source in a backup), except
    the MEMORY.md index, which gains the source's index lines it is missing.
    Returns how many differing files were left out."""
    differed = 0
    for f in src.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(src)
        t = shared / rel
        if not t.exists():
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
        elif rel.as_posix() == "MEMORY.md":
            have = t.read_text(encoding="utf-8").splitlines()
            extra = [ln for ln in f.read_text(encoding="utf-8").splitlines()
                     if ln.startswith("- ") and ln not in have]
            if extra:
                t.write_text("\n".join(have + extra) + "\n", encoding="utf-8")
        elif not filecmp.cmp(f, t, shallow=False):
            differed += 1
    return differed


def memory_setting(home: Path, shared: Path) -> str:
    """autoMemoryDirectory value: '~/'-relative when possible, so one value
    fits both machines whatever their user folder is called."""
    try:
        return "~/" + shared.relative_to(home).as_posix()
    except ValueError:
        return shared.as_posix()


def share_memory(home: Path, shared: Path, repo_dirs: list[Path], backups: Path) -> list[str]:
    """Make `shared` the one auto-memory folder: merge each repo's local memory
    into it, set autoMemoryDirectory in the user settings (every project and
    worktree reads it there), and turn each old local folder into a junction to
    `shared`, so sessions that started before the switch still write into it."""
    notes = []
    shared.mkdir(parents=True, exist_ok=True)
    for repo_dir in repo_dirs:
        old = memory_dir(home, repo_dir)
        if _is_link(old):
            if Path(os.path.realpath(old)) != Path(os.path.realpath(shared)):
                raise TransferError(f"{old} already points somewhere else ({os.path.realpath(old)})")
            notes.append(f"{repo_dir.name}: already shared")
            continue
        if not old.exists():
            continue
        _merge_memory(old, shared)
        backups.mkdir(parents=True, exist_ok=True)
        parked = backups / f"memory-{encode_project(repo_dir)}"
        shutil.move(str(old), str(parked))
        differed = _merge_memory(parked, shared)  # anything written between the pass and the move
        _make_link(old, shared)
        notes.append(f"{repo_dir.name}: merged into {shared}" +
                     (f" ({differed} differing file(s) kept only in {parked})" if differed else ""))
    settings = home / ".claude" / "settings.json"
    cfg = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
    value = memory_setting(home, shared)
    if cfg.get("autoMemoryDirectory") != value:
        if settings.exists():
            backups.mkdir(parents=True, exist_ok=True)
            shutil.copy2(settings, backups / "settings.json")
        cfg["autoMemoryDirectory"] = value
        settings.parent.mkdir(parents=True, exist_ok=True)
        tmp = settings.with_name("settings.json.sm-tmp")
        tmp.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, settings)
        notes.append(f"autoMemoryDirectory = {value}")
    return notes


# --- vault + cli ---------------------------------------------------------------

def _vault_store():
    app = onedrive_root() / "Vault" / "app"
    if not (app / "vault_store.py").exists():
        raise TransferError(f"vault app not found at {app}: is OneDrive signed in and synced?")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(app))
    import vault_store  # noqa: PLC0415  (lives in OneDrive, not on the import path until now)
    return vault_store


def _load_plan(path: Path) -> dict:
    if not path.exists():
        raise TransferError(f"no plan at {path}; write one first (see the module docstring)")
    return json.loads(path.read_text(encoding="utf-8"))


def _mb(n: int) -> str:
    return f"{n / 1024 / 1024:,.0f} MB"


def cmd_export(a) -> int:
    home = Path.home()
    plan = _load_plan(Path(a.plan))
    if a.dry_run:
        with tempfile.TemporaryDirectory() as td:
            manifest, meta, data = collect(plan, home, Path(td))
            meta_bytes = sum(p.stat().st_size for _, p in meta)
        for e in manifest["repos"]:
            extra = " + ".join(x for x in (e.get("bundle") and f"{e.get('local_only_commits', 'all')} local commits",
                                           e.get("patch") and "uncommitted changes") if x)
            print(f"  {e['name']:<28} {e['files']:>6} files {_mb(e['bytes']):>10}  {extra}")
        home_bytes = sum(p.stat().st_size for arc, p in data if not arc.startswith(plan.get("repos_root", "Repo") + "/"))
        print(f"  {'home files':<28} {'':>12} {_mb(home_bytes):>10}")
        print(f"  total {_mb(sum(p.stat().st_size for _, p in data) + meta_bytes)}")
        return 0
    vs = _vault_store()
    opened = vs.open_remembered()
    if opened is None:
        raise TransferError("the vault is locked on this PC: run 'vault.py remember' once")
    out = Path(a.out)
    key, eid = secrets.token_bytes(32), secrets.token_hex(8)
    print(f"exporting to {out} ...")
    manifest = export(plan, home, out, key, eid)
    data, pw = vs.open_remembered()
    data[VAULT_ENTRY] = {"key": base64.b64encode(key).decode(), "export_id": eid,
                         "notes": f"Key for {out} ({manifest['created']}). Replaced on every export."}
    vs.save(data, pw)
    for e in manifest["repos"]:
        print(f"  {e['name']:<28} {e['files']:>6} files {_mb(e['bytes']):>10}")
    print(f"done: {manifest['data']['files']} files, {_mb(manifest['data']['bytes'])}, "
          f"{manifest['meta']['parts'] + manifest['data']['parts']} parts; key stored in the vault "
          f"as '{VAULT_ENTRY}' (export {eid})")
    for f in ("second_machine.py", "second_machine_setup.ps1"):
        shutil.copy2(Path(__file__).with_name(f), out / f)
    (out / "Setup-Laptop.cmd").write_text(
        '@powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0second_machine_setup.ps1" & pause\r\n',
        encoding="ascii")
    return 0


def _key_for(src: Path) -> bytes:
    if not (src / "info.json").exists():
        raise TransferError(f"no transfer in {src} (info.json missing; still syncing?)")
    eid = json.loads((src / "info.json").read_text(encoding="utf-8"))["export_id"]
    vs = _vault_store()
    try:
        if vs.read_field(VAULT_ENTRY, "export_id") != eid:
            raise TransferError("the vault holds the key of a different export: wait until OneDrive "
                                "has synced the vault, then re-run")
        return base64.b64decode(vs.read_field(VAULT_ENTRY, "key"))
    except (KeyError, vs.WrongPassword) as e:
        raise TransferError(f"vault: {e}") from None


def cmd_verify(a) -> int:
    src = Path(a.src)
    res = verify(src, _key_for(src))
    print(f"intact: {res['data']['files']} files in {res['meta']['parts'] + res['data']['parts']} parts, "
          "every part authenticated and the checksums match")
    return 0


def cmd_import(a) -> int:
    src, home = Path(a.src), Path.home()
    key = _key_for(src)
    print(f"importing {src} ...")
    res = import_(src, home, key)
    f = res["files"]
    print(f"files: {f['written']} written, {f['same']} already identical, {f['backed_up']} older ones backed up")
    for x in f["failed"]:
        print(f"  NOT written: {x}")
    if res["backups"]:
        print(f"backups: {res['backups']}")
    manifest = res["manifest"]
    plan_path = home / ".second-machine.json"
    if not plan_path.exists():
        plan_path.write_text(json.dumps(manifest["plan"], indent=2), encoding="utf-8")
    mem = manifest["plan"].get("memory")
    if mem:
        shared = onedrive_root() / mem["shared"]
        if shared.exists():
            _share(home, manifest["plan"])
        else:
            print(f"memory: {shared} has not synced down yet; run 'link-memory' once it has")
    if not a.no_plugins:
        _install_plugins(manifest.get("plugins", {}))
    return 0


def _install_plugins(p: dict) -> None:
    claude = shutil.which("claude")
    if not claude:
        print("plugins: 'claude' not on PATH; skipped")
        return
    for m in p.get("marketplaces", []):
        subprocess.run([claude, "plugin", "marketplace", "add", m["source"]], capture_output=True)
    for pid in p.get("plugins", []):
        r = subprocess.run([claude, "plugin", "install", pid], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"plugin {pid}: {'ok' if r.returncode == 0 else 'FAILED ' + (r.stderr or r.stdout).strip()[:200]}")


def _share(home: Path, plan: dict) -> None:
    mem = plan["memory"]
    shared = onedrive_root() / mem["shared"]
    root = home / plan.get("repos_root", "Repo")
    backups = home / ".second-machine-backups" / datetime.now().strftime("%Y%m%d-%H%M%S")
    for note in share_memory(home, shared, [root / r for r in mem.get("repos", [])], backups):
        print(f"memory: {note}")
    if os.name == "nt":  # OneDrive "always keep on this device": memory is read at every session start
        subprocess.run(["attrib", "+P", str(shared)], capture_output=True)
        subprocess.run(["attrib", "+P", str(shared / "*"), "/S", "/D"], capture_output=True)


def cmd_link_memory(a) -> int:
    plan = _load_plan(Path(a.plan))
    if not plan.get("memory"):
        raise TransferError("the plan has no 'memory' section")
    _share(Path.home(), plan)
    return 0


def cmd_status(a) -> int:
    home = Path.home()
    plan = _load_plan(Path(a.plan))
    root = home / plan.get("repos_root", "Repo")
    for name in plan.get("repos", {}):
        d = root / name
        if not d.exists():
            print(f"  repo {name:<26} missing")
        elif (d / ".git").exists():
            dirty = len([x for x in _git(d, "status", "--porcelain").splitlines() if x])
            print(f"  repo {name:<26} {_git(d, 'branch', '--show-current').strip() or 'detached'}"
                  f"{f', {dirty} uncommitted' if dirty else ''}")
        else:
            print(f"  repo {name:<26} folder")
    mem = plan.get("memory")
    if mem:
        shared = onedrive_root() / mem["shared"]
        settings = home / ".claude" / "settings.json"
        cfg = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
        ok = cfg.get("autoMemoryDirectory") == memory_setting(home, shared)
        print(f"  memory         {'shared: ' + str(shared) if ok else 'NOT shared (run link-memory)'}"
              f"{'' if shared.exists() else ', folder missing'}")
        for repo in mem.get("repos", []):
            old = memory_dir(home, root / repo)
            if old.exists() and not _is_link(old):
                print(f"    {repo}: a separate local memory folder still exists at {old}")
        # OneDrive names a conflict copy '<name>-<COMPUTERNAME>.md'; memory files are lower-case
        copies = [p.name for p in shared.glob("*.md") if re.search(r"-[A-Z0-9][A-Z0-9-]{3,}\.md$", p.name)] \
            if shared.exists() else []
        if copies:
            print(f"    OneDrive conflict copies to merge by hand: {', '.join(copies)}")
    for tool in ("git", "gh", "uv", "node", "flyctl", "vercel", "claude", "code", "agent-browser"):
        print(f"  {tool:<14} {'ok' if shutil.which(tool) else 'missing'}")
    try:
        vs = _vault_store()
        print(f"  vault          {'remembered' if vs.device_password() else 'locked (run vault.py remember)'}")
    except TransferError as e:
        print(f"  vault          {e}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--plan", default=str(Path.home() / ".second-machine.json"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--out", default=str(onedrive_root() / "ClaudeTransfer"))
    e.add_argument("--dry-run", action="store_true")
    i = sub.add_parser("import")
    i.add_argument("--from", dest="src", default=str(Path(__file__).resolve().parent))
    i.add_argument("--no-plugins", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("--from", dest="src", default=str(onedrive_root() / "ClaudeTransfer"))
    sub.add_parser("link-memory")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    try:
        return {"export": cmd_export, "import": cmd_import, "verify": cmd_verify,
                "link-memory": cmd_link_memory, "status": cmd_status}[a.cmd](a)
    except TransferError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
