"""optimize_run.py engine: protocol regression tests in throwaway git repos.

Each test builds a minimal tmp repo (toy scorer pinned in ITS OWN PINS.json,
asset file, RUN.md manifest), then drives the REAL engine as a subprocess
(`uv run <real engine path>` with cwd=tmp repo; the engine discovers its
repo via `git rev-parse`, so state/journal/branches are fully isolated).

The engine executes everything a fumble could corrupt - so these tests
assert BEHAVIOR: branch history shape, TSV rows, git tree state after
keep/discard/crash, lock-state lifecycle.
"""
import datetime as _dt
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from hooklib import REPO

ENGINE = REPO / "tools" / "optimize_run.py"
FIXTURES = REPO / "tools" / "fixtures" / "optimize"
PYEXE = sys.executable.replace("\\", "/")

sys.path.insert(0, str(REPO / "tools"))
import importlib.util as _ilu

_spec = _ilu.spec_from_file_location("pin_scorer", REPO / "tools" / "pin_scorer.py")
_pin = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_pin)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert proc.returncode == 0, f"git {args}: {proc.stderr}"
    return proc


def make_repo(tmp_path: Path, numbers=("5", "4"), guard=False,
              scorer="toy-scorer.py", direction="minimize",
              budgets: dict | None = None, stop: dict | None = None,
              assets=("numbers.txt",), mode="converge",
              pin_sha: str | None = None, guard_runner: str | None = None,
              omit_budgets: bool = False) -> Path:
    repo = tmp_path / "repo"
    (repo / "tools" / "scorers").mkdir(parents=True)
    (repo / ".claude" / "hooks").mkdir(parents=True)
    (repo / "docs" / "optimize" / "t1").mkdir(parents=True)

    shutil.copy(REPO / "tools" / "pin_scorer.py", repo / "tools" / "pin_scorer.py")
    shutil.copy(REPO / ".claude" / "hooks" / "_globs.py",
                repo / ".claude" / "hooks" / "_globs.py")
    scorer_dst = repo / "tools" / "scorers" / scorer
    shutil.copy(FIXTURES / scorer, scorer_dst)

    pins = {scorer: {"sha": pin_sha or _pin.blob_sha(str(scorer_dst)),
                     "direction": _pin.scorer_direction(str(scorer_dst)),
                     "pinned": "2026-07-17"}}
    (repo / "tools" / "scorers" / "PINS.json").write_text(
        json.dumps(pins, indent=2), encoding="utf-8")

    (repo / "numbers.txt").write_text("\n".join(numbers) + "\n",
                                      encoding="utf-8")
    (repo / ".gitignore").write_text(
        "/.claude/optimize/\ndocs/optimize/*/logs/\n__pycache__/\n",
        encoding="utf-8")

    b = {"rounds": 10, "wall_clock_minutes": 240,
         "score_timeout_seconds": 120, "max_rework_attempts": 2}
    b.update(budgets or {})
    s = {"consecutive_reverts": 5}
    s.update(stop or {})
    guard_lines = ""
    if guard:
        # guard=True -> the default toy guard; guard="<file>" -> that fixture.
        gscript = "toy-guard.py" if guard is True else guard
        shutil.copy(FIXTURES / gscript, repo / gscript)
        # PYEXE by default (instant); `uv run` where a test needs a real
        # parent->grandchild process tree to kill.
        runner = guard_runner or PYEXE
        guard_lines = (f"guards:\n  - {runner} {gscript} numbers.txt\n"
                       f"guard_files:\n  - {gscript}\n")
    manifest = (
        "---\n"
        "tag: t1\n"
        "goal: minimize the sum of numbers.txt\n"
        f"scorer: tools/scorers/{scorer}\n"
        "scorer_args:\n  - numbers.txt\n"
        f"direction: {direction}\n"
        "assets:\n" + "".join(f"  - {a}\n" for a in assets)
        + guard_lines
        + ("" if omit_budgets else
           "budgets:\n" + "".join(f"  {k}: {v}\n" for k, v in b.items()))
        + f"mode: {mode}\n"
        + "stop:\n" + "".join(f"  {k}: {v}\n" for k, v in s.items())
        + "---\n\nToy run for engine tests.\n"
    )
    (repo / "docs" / "optimize" / "t1" / "RUN.md").write_text(
        manifest, encoding="utf-8")

    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    _git(repo, "config", "user.email", "test@test.local")
    _git(repo, "config", "user.name", "Engine Test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "seed")
    return repo


def engine(repo: Path, *args: str, env: dict | None = None,
           expect: int = 0) -> subprocess.CompletedProcess:
    import os
    full_env = dict(os.environ)
    full_env.update(env or {})
    proc = subprocess.run(["uv", "run", str(ENGINE), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(repo),
                          env=full_env, timeout=300)
    if expect is not None:
        assert proc.returncode == expect, (
            f"engine {args}: rc={proc.returncode}\n"
            f"stdout: {proc.stdout}\nstderr: {proc.stderr}")
    return proc


def tsv_rows(repo: Path) -> list[list[str]]:
    text = (repo / "docs" / "optimize" / "t1" / "results.tsv").read_text(
        encoding="utf-8")
    return [ln.split("\t") for ln in text.splitlines()[1:] if ln]


def edit_numbers(repo: Path, numbers) -> None:
    (repo / "numbers.txt").write_text("\n".join(numbers) + "\n",
                                      encoding="utf-8")


def state(repo: Path) -> dict | None:
    p = repo / ".claude" / "optimize" / "run.json"
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


# --------------------------------------------------------------- lifecycle --

def test_happy_path_lifecycle(tmp_path):
    """start -> keep -> discard -> stop: branch shape, TSV, tree state."""
    repo = make_repo(tmp_path)                       # baseline sum = 9
    out = engine(repo, "start", "t1").stdout
    assert "LOCK-ON" in out and "baseline: SCORE=9" in out
    st = state(repo)
    assert st["branch"] == "optimize/t1" and st["best_score"] == 9
    assert _git(repo, "rev-parse", "--abbrev-ref",
                "HEAD").stdout.strip() == "optimize/t1"

    edit_numbers(repo, ("2", "3"))                   # sum 5 -> improvement
    out = engine(repo, "round", "--desc", "shrink both numbers").stdout
    assert "r1: KEEP" in out and "SCORE=5" in out
    assert (repo / "numbers.txt").read_text().startswith("2")

    edit_numbers(repo, ("9", "9"))                   # sum 18 -> worse
    out = engine(repo, "round", "--desc", "try bigger numbers").stdout
    assert "r2: DISCARD" in out
    # revert restored the last KEPT asset, not the seed
    assert (repo / "numbers.txt").read_text().splitlines() == ["2", "3"]

    rows = tsv_rows(repo)
    assert [r[5] for r in rows] == ["baseline (asset as-is)",
                                    "shrink both numbers",
                                    "try bigger numbers"]
    assert [r[4] for r in rows] == ["baseline", "keep", "discard"]

    out = engine(repo, "stop", "--reason", "test done").stdout
    assert "Locks OFF" in out and state(repo) is None
    assert tsv_rows(repo)[-1][4] == "stopped"
    # every round left exactly one durable journal commit
    log = _git(repo, "log", "--oneline").stdout
    assert log.count("journal") == 2 and "r0 baseline" in log


def test_maximize_direction(tmp_path):
    repo = make_repo(tmp_path, direction="minimize")
    # flip scorer+manifest to maximize by rewriting scorer header + re-pin
    scorer = repo / "tools" / "scorers" / "toy-scorer.py"
    scorer.write_text(scorer.read_text(encoding="utf-8").replace(
        "# direction: minimize", "# direction: maximize"), encoding="utf-8")
    pins = {"toy-scorer.py": {"sha": _pin.blob_sha(str(scorer)),
                              "direction": "maximize", "pinned": "2026-07-17"}}
    (repo / "tools" / "scorers" / "PINS.json").write_text(
        json.dumps(pins), encoding="utf-8")
    run = repo / "docs" / "optimize" / "t1" / "RUN.md"
    run.write_text(run.read_text(encoding="utf-8").replace(
        "direction: minimize", "direction: maximize"), encoding="utf-8")
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "flip")

    engine(repo, "start", "t1")
    edit_numbers(repo, ("2", "3"))                   # 5 < 9 = WORSE now
    out = engine(repo, "round", "--desc", "smaller is worse here").stdout
    assert "r1: DISCARD" in out


# ------------------------------------------------------------ start refusals

def test_start_refuses_dirty_tree(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "unrelated.txt").write_text("x", encoding="utf-8")
    proc = engine(repo, "start", "t1", expect=1)
    assert "not clean" in proc.stderr


def test_start_refuses_unpinned_scorer(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "tools" / "scorers" / "PINS.json").write_text("{}", encoding="utf-8")
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "unpin")
    proc = engine(repo, "start", "t1", expect=1)
    assert "not pinned" in proc.stderr


def test_start_refuses_pin_hash_mismatch(tmp_path):
    repo = make_repo(tmp_path, pin_sha="0" * 40)
    proc = engine(repo, "start", "t1", expect=1)
    assert "re-pin" in proc.stderr


def test_start_refuses_direction_mismatch(tmp_path):
    repo = make_repo(tmp_path, direction="maximize")  # scorer header says minimize
    proc = engine(repo, "start", "t1", expect=1)
    assert "direction mismatch" in proc.stderr


def test_start_refuses_asset_glob_covering_machinery(tmp_path):
    repo = make_repo(tmp_path, assets=("tools/**",))
    proc = engine(repo, "start", "t1", expect=1)
    assert "locked machinery" in proc.stderr


def test_start_refuses_second_run(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    proc = engine(repo, "start", "t1", expect=1)
    assert "already active" in proc.stderr


def test_start_broken_baseline_leaves_nothing(tmp_path):
    repo = make_repo(tmp_path, numbers=("not-a-number",))
    proc = engine(repo, "start", "t1", expect=1)
    assert "baseline scoring failed" in proc.stderr
    assert state(repo) is None
    branches = _git(repo, "branch", "--list").stdout
    assert "optimize/t1" not in branches
    assert not (repo / "docs" / "optimize" / "t1" / "results.tsv").exists()


def test_start_refuses_failing_baseline_guard(tmp_path):
    repo = make_repo(tmp_path, guard=True, numbers=("5", "4"))  # 2 lines < 3
    proc = engine(repo, "start", "t1", expect=1)
    assert "baseline guard failed" in proc.stderr
    assert state(repo) is None


# ------------------------------------------------------------- round rules --

def test_round_crash_on_scorer_nonzero(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    edit_numbers(repo, ("oops",))
    out = engine(repo, "round", "--desc", "break the asset").stdout
    assert "r1: CRASH" in out
    assert (repo / "numbers.txt").read_text().splitlines() == ["5", "4"]
    assert tsv_rows(repo)[-1][4] == "crash"


def test_round_timeout_kills_process_tree(tmp_path):
    repo = make_repo(tmp_path, scorer="toy-slow-scorer.py",
                     budgets={"score_timeout_seconds": 3})
    # slow scorer would sleep 300s at baseline; start must crash fast
    t0 = time.monotonic()
    proc = engine(repo, "start", "t1", expect=1)
    elapsed = time.monotonic() - t0
    assert "baseline scoring failed (timeout)" in proc.stderr
    assert elapsed < 60, f"timeout kill took {elapsed:.0f}s - tree not killed?"


def test_round_guard_fail_discards_score_win_then_rework(tmp_path):
    repo = make_repo(tmp_path, guard=True, numbers=("3", "3", "3"))  # sum 9, 3 lines
    engine(repo, "start", "t1")
    edit_numbers(repo, ("4",))                       # sum 4: BETTER score, 1 line: guard FAIL
    out = engine(repo, "round", "--desc", "collapse to one line").stdout
    assert "guard failed" in out
    st = state(repo)
    assert st["best_score"] == 9                     # win NOT kept
    edit_numbers(repo, ("1", "1", "2"))              # sum 4 AND 3 lines
    out = engine(repo, "round", "--rework", "--desc",
                 "same sum, restore 3 lines").stdout
    assert "r1: KEEP" in out and state(repo)["best_score"] == 4


def test_round_rework_cap_discards(tmp_path):
    repo = make_repo(tmp_path, guard=True, numbers=("3", "3", "3"))
    engine(repo, "start", "t1")
    edit_numbers(repo, ("4",))
    engine(repo, "round", "--desc", "guard-failing win")
    edit_numbers(repo, ("2",))                       # still 1 line
    engine(repo, "round", "--rework", "--desc", "still failing")
    edit_numbers(repo, ("1",))                       # still 1 line -> cap
    out = engine(repo, "round", "--rework", "--desc", "third strike").stdout
    assert "r1: GUARD_FAIL" in out or "GUARD_FAIL" in out.upper()
    # tree restored to baseline; journal records the round as guard_fail
    assert (repo / "numbers.txt").read_text().splitlines() == ["3", "3", "3"]
    assert tsv_rows(repo)[-1][4] == "guard_fail"
    assert state(repo)["best_score"] == 9


def test_round_simplification_keeps_equal_score(tmp_path):
    repo = make_repo(tmp_path, numbers=("5", "4", "0"))
    engine(repo, "start", "t1")
    edit_numbers(repo, ("5", "4"))                   # same sum 9, simpler
    out = engine(repo, "round", "--simplification",
                 "--desc", "drop the zero line").stdout
    assert "r1: KEEP" in out
    # without the flag, equal is a discard
    edit_numbers(repo, ("4", "5"))
    out = engine(repo, "round", "--desc", "reorder, same sum").stdout
    assert "r2: DISCARD" in out


def test_round_forced_discard(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    edit_numbers(repo, ("1",))                       # huge win
    out = engine(repo, "round", "--discard",
                 "--desc", "win not worth the complexity").stdout
    assert "r1: DISCARD" in out and state(repo)["best_score"] == 9


def test_round_refuses_without_asset_change(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    proc = engine(repo, "round", "--desc", "nothing changed", expect=1)
    assert "no asset change" in proc.stderr


def test_round_refuses_foreign_dirty_path(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    (repo / "unrelated.txt").write_text("drift", encoding="utf-8")
    edit_numbers(repo, ("1", "1"))
    proc = engine(repo, "round", "--desc", "x", expect=1)
    assert "OUTSIDE the asset scope" in proc.stderr


def test_round_refuses_rounds_exhausted(tmp_path):
    repo = make_repo(tmp_path, budgets={"rounds": 1})
    engine(repo, "start", "t1")
    edit_numbers(repo, ("1", "1"))
    engine(repo, "round", "--desc", "use the only round")
    edit_numbers(repo, ("1", "0"))
    proc = engine(repo, "round", "--desc", "over budget", expect=1)
    assert "ROUNDS EXHAUSTED" in proc.stderr


def test_round_refuses_wall_clock_exhausted(tmp_path):
    repo = make_repo(tmp_path, budgets={"wall_clock_minutes": 60})
    engine(repo, "start", "t1")
    st = state(repo)
    edit_numbers(repo, ("1", "1"))
    # Relative to now: a fixed date went stale at the 2027 new year.
    late = (_dt.datetime.now() + _dt.timedelta(days=1)).isoformat(timespec="seconds")
    proc = engine(repo, "round", "--desc", "too late",
                  env={"OPTIMIZE_NOW": late}, expect=1)
    assert "WALL-CLOCK EXHAUSTED" in proc.stderr
    assert st is not None


def test_round_aborts_on_scorer_hash_drift(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    scorer = repo / "tools" / "scorers" / "toy-scorer.py"
    scorer.write_text(scorer.read_text(encoding="utf-8")
                      .replace("SCORE: {total}", "SCORE: 0"), encoding="utf-8")
    edit_numbers(repo, ("1", "1"))
    proc = engine(repo, "round", "--desc", "gamed metric", expect=1)
    assert "scorer hash drift" in proc.stderr


def test_round_aborts_on_manifest_drift(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    run = repo / "docs" / "optimize" / "t1" / "RUN.md"
    run.write_text(run.read_text(encoding="utf-8")
                   .replace("rounds: 10", "rounds: 999"), encoding="utf-8")
    edit_numbers(repo, ("1", "1"))
    proc = engine(repo, "round", "--desc", "moved instructions", expect=1)
    assert "manifest" in proc.stderr and "drift" in proc.stderr


def test_round_aborts_on_tsv_tamper(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    tsv = repo / "docs" / "optimize" / "t1" / "results.tsv"
    tsv.write_text(tsv.read_text(encoding="utf-8").replace("9", "1"),
                   encoding="utf-8")
    edit_numbers(repo, ("1", "1"))
    proc = engine(repo, "round", "--desc", "rewrote history", expect=1)
    assert "append-only" in proc.stderr


def test_goal_reached_announced(tmp_path):
    repo = make_repo(tmp_path, stop={"goal_score": 5})
    engine(repo, "start", "t1")
    edit_numbers(repo, ("2", "3"))
    out = engine(repo, "round", "--desc", "hit the goal").stdout
    assert "GOAL REACHED" in out


def test_plateau_announced(tmp_path):
    repo = make_repo(tmp_path, stop={"consecutive_reverts": 2})
    engine(repo, "start", "t1")
    for i, nums in enumerate((("9", "9"), ("8", "8"))):
        edit_numbers(repo, nums)
        out = engine(repo, "round", "--desc", f"worse try {i}").stdout
    assert "PLATEAU" in out


# ------------------------------------------------------------------ resume --

def test_resume_restores_dirty_tree_and_repro_checks(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    edit_numbers(repo, ("1", "1"))                   # in-flight edit, no round
    out = engine(repo, "resume").stdout
    assert "restoring last kept state" in out
    assert (repo / "numbers.txt").read_text().splitlines() == ["5", "4"]
    assert "reproducibility check OK" in out


def test_resume_logs_dangling_experiment_as_crash(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    # simulate crash between experiment commit and journal commit
    edit_numbers(repo, ("1", "1"))
    _git(repo, "add", "--", "numbers.txt")
    _git(repo, "commit", "-q", "-m", "experiment(t1): r1: interrupted try")
    out = engine(repo, "resume").stdout
    assert "logging r1 as crash" in out
    assert tsv_rows(repo)[-1][4] == "crash"
    assert (repo / "numbers.txt").read_text().splitlines() == ["5", "4"]
    # numbering continues after the recovered round
    edit_numbers(repo, ("2", "2"))
    out = engine(repo, "round", "--desc", "post-recovery round").stdout
    assert "r2: KEEP" in out


def test_resume_surfaces_reproducibility_mismatch(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    # drift the ENVIRONMENT the score depends on without touching the run
    # branch state: rewrite the asset via a committed change on the branch
    # is asset-visible; instead simulate by tampering state's best_score
    st_path = repo / ".claude" / "optimize" / "run.json"
    st = json.loads(st_path.read_text(encoding="utf-8"))
    st["best_score"] = 42
    st_path.write_text(json.dumps(st), encoding="utf-8")
    out = engine(repo, "resume").stdout
    assert "REPRODUCIBILITY MISMATCH" in out


# -------------------------------------------------------------------- stop --

def test_stop_with_missing_branch_still_unlocks(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "branch", "-q", "-D", "optimize/t1")
    out = engine(repo, "stop", "--reason", "stale lock").stdout
    assert "locks off" in out.lower()
    assert state(repo) is None


def test_status_reports_run(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    out = engine(repo, "status").stdout
    assert '"tag": "t1"' in out and '"best_score": 9' in out


# --- FIX-2: resume must ADOPT a committed journal, never discard a kept win --

def test_resume_adopts_committed_keep_after_crash_window(tmp_path):
    repo = make_repo(tmp_path)                        # baseline 9
    engine(repo, "start", "t1")
    st0 = state(repo)                                 # base_sha=r0, round0, best9
    edit_numbers(repo, ("2", "3"))                    # 5, a real win
    engine(repo, "round", "--desc", "shrink")         # KEEP -> HEAD=J1, round1
    # Simulate SIGKILL in the journal-commit -> save_state window: roll the
    # run-state cache back to the pre-round values while HEAD stays at J1.
    stp = repo / ".claude" / "optimize" / "run.json"
    st = json.loads(stp.read_text(encoding="utf-8"))
    st.update({"base_sha": st0["base_sha"], "round": 0, "best_score": 9.0,
               "consecutive_non_keeps": 0,
               "tsv_lines": st0["tsv_lines"], "tsv_sha256": st0["tsv_sha256"]})
    stp.write_text(json.dumps(st), encoding="utf-8")
    out = engine(repo, "resume").stdout
    assert "adopting the durable journal" in out
    s2 = state(repo)
    assert s2["best_score"] == 5.0 and s2["round"] == 1      # win recovered
    assert (repo / "numbers.txt").read_text().splitlines() == ["2", "3"]
    assert [r[4] for r in tsv_rows(repo)] == ["baseline", "keep"]  # no crash row
    assert "reproducibility check OK" in out


# --- FIX-4: a parked guard_fail is never destroyed or mislabeled by resume --

def test_resume_preserves_parked_guard_fail(tmp_path):
    repo = make_repo(tmp_path, guard=True, numbers=("3", "3", "3"))  # 9, 3 lines
    engine(repo, "start", "t1")
    edit_numbers(repo, ("4",))                        # 4 (better) but 1 line: guard fail
    engine(repo, "round", "--desc", "collapse to one line")
    assert state(repo).get("pending_rework")
    out = engine(repo, "resume").stdout
    assert "parked guard_fail" in out
    assert (repo / "numbers.txt").read_text().strip() == "4"   # not destroyed
    assert [r[4] for r in tsv_rows(repo)] == ["baseline"]       # no crash row
    edit_numbers(repo, ("1", "1", "2"))               # 4 AND 3 lines
    out = engine(repo, "round", "--rework", "--desc", "restore lines").stdout
    assert "r1: KEEP" in out and state(repo)["best_score"] == 4


def test_plain_round_refused_on_parked_rework(tmp_path):
    repo = make_repo(tmp_path, guard=True, numbers=("3", "3", "3"))
    engine(repo, "start", "t1")
    edit_numbers(repo, ("4",))
    engine(repo, "round", "--desc", "guard-failing win")
    edit_numbers(repo, ("2", "2", "2"))
    proc = engine(repo, "round", "--desc", "plain round on parked", expect=1)
    assert "parked guard_fail" in proc.stderr


# --- FIX-3: guard scripts are auto-locked, hash-verified, refused in-scope ---

def test_start_refuses_guard_script_inside_asset_scope(tmp_path):
    repo = make_repo(tmp_path, guard=True, numbers=("1", "1", "1"),
                     assets=("numbers.txt", "toy-guard.py"))
    proc = engine(repo, "start", "t1", expect=1)
    assert "sits inside the asset scope" in proc.stderr


def test_round_aborts_on_guard_script_drift(tmp_path):
    repo = make_repo(tmp_path, guard=True, numbers=("3", "3", "3"))
    engine(repo, "start", "t1")
    g = repo / "toy-guard.py"
    g.write_text(g.read_text(encoding="utf-8") + "\n# tamper\n", encoding="utf-8")
    edit_numbers(repo, ("1", "1", "1"))
    proc = engine(repo, "round", "--desc", "win while guard is neutered",
                  expect=1)
    assert "guard script" in proc.stderr and "changed mid-run" in proc.stderr


# --- FIX-5: stop clears a corrupt run.json instead of dying -----------------

def test_stop_clears_corrupt_state(tmp_path):
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    stp = repo / ".claude" / "optimize" / "run.json"
    stp.write_text("{ this is not json", encoding="utf-8")
    out = engine(repo, "stop", "--reason", "corrupt state cleanup").stdout
    assert "unparseable" in out and "locks OFF" in out
    assert not stp.exists()


def test_round_still_dies_on_corrupt_state(tmp_path):
    # only stop recovers corrupt state; round must not silently proceed
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    edit_numbers(repo, ("1", "1"))
    (repo / ".claude" / "optimize" / "run.json").write_text(
        "{bad", encoding="utf-8")
    proc = engine(repo, "round", "--desc", "x", expect=1)
    assert "unparseable" in proc.stderr


# --- E4: confirmation probes must not be punished as failed climbs ----------

def test_probe_discards_without_counting_toward_plateau(tmp_path):
    """A boundary probe PREDICTS a discard to confirm an optimum is real.

    Counting it like a failed climb punished the one technique that verifies
    convergence: gtm-v2 (r5-r8) and pricing-tiers (r3-r6) each ran 4 planned
    discards against a default limit of 5, and every run after v1 silently
    worked around it by raising consecutive_reverts in its manifest.
    """
    repo = make_repo(tmp_path, stop={"consecutive_reverts": 2})
    engine(repo, "start", "t1")                      # baseline 9
    for i in range(4):
        edit_numbers(repo, ("9", str(9 + i)))        # always worse
        out = engine(repo, "round", "--probe", "--desc",
                     f"expect DISCARD: boundary probe {i}").stdout
        assert f"r{i + 1}: PROBE" in out
        assert "PLATEAU" not in out
    assert state(repo)["consecutive_non_keeps"] == 0
    assert [r[4] for r in tsv_rows(repo)] == ["baseline"] + ["probe"] * 4
    # a genuine failed climb still counts
    edit_numbers(repo, ("9", "9"))
    engine(repo, "round", "--desc", "a real hypothesis that loses")
    assert state(repo)["consecutive_non_keeps"] == 1


def test_probe_that_unexpectedly_improves_is_kept_and_flagged(tmp_path):
    """The prediction was wrong, which is the most informative outcome the
    loop can produce - keep it and say so rather than bury it."""
    repo = make_repo(tmp_path)                       # baseline 9
    engine(repo, "start", "t1")
    edit_numbers(repo, ("1", "1"))                   # 2: better, not worse
    out = engine(repo, "round", "--probe", "--desc",
                 "expect DISCARD: assumed we were already at the floor").stdout
    assert "r1: KEEP" in out
    assert "PROBE UNEXPECTEDLY IMPROVED" in out
    assert state(repo)["best_score"] == 2
    assert tsv_rows(repo)[-1][4] == "keep"


def test_start_warns_when_the_manifest_has_no_action_catalog(tmp_path):
    repo = make_repo(tmp_path)
    out = engine(repo, "start", "t1").stdout
    assert "no '## Action catalog' section" in out
    assert "LOCK-ON" in out                          # warning, not a refusal


# --- E1: the wall-clock budget bounds ACTIVE burn, not calendar time --------

def test_wallclock_budget_excludes_idle_session_gaps(tmp_path):
    """A run resumed after a session gap must still be runnable.

    started_at was frozen at lock-on and never adjusted, so any run picked up
    the next day was permanently WALL-CLOCK EXHAUSTED - and the engine's own
    advice ("raise the budget in a NEW run") is impossible because RUN.md is
    locked. That structurally killed the cross-session `continuous` mode the
    command doc promises.
    """
    repo = make_repo(tmp_path, budgets={"wall_clock_minutes": 60})
    engine(repo, "start", "t1")
    t0 = _dt.datetime.fromisoformat(state(repo)["started_at"])
    next_session = (t0 + _dt.timedelta(days=2)).isoformat(timespec="seconds")
    a_minute_later = (t0 + _dt.timedelta(days=2, minutes=1)).isoformat(
        timespec="seconds")

    # The run sat idle for two days; resuming banks that gap as idle, not burn.
    engine(repo, "resume", env={"OPTIMIZE_NOW": next_session})
    assert state(repo)["idle_minutes"] > 2800

    edit_numbers(repo, ("2", "3"))
    out = engine(repo, "round", "--desc", "round after an overnight gap",
                 env={"OPTIMIZE_NOW": a_minute_later}).stdout
    assert "r1: KEEP" in out


def test_wallclock_budget_still_binds_on_continuous_burn(tmp_path):
    """The idle carve-out must not defang the budget for a run that really
    does burn past it without ever being resumed."""
    repo = make_repo(tmp_path, budgets={"wall_clock_minutes": 60})
    engine(repo, "start", "t1")
    t0 = _dt.datetime.fromisoformat(state(repo)["started_at"])
    way_later = (t0 + _dt.timedelta(minutes=90)).isoformat(timespec="seconds")
    edit_numbers(repo, ("2", "3"))
    proc = engine(repo, "round", "--desc", "burned past the budget",
                  env={"OPTIMIZE_NOW": way_later}, expect=1)
    assert "WALL-CLOCK EXHAUSTED" in proc.stderr


# --- E2: a crash in the append -> journal-commit window must not eat a keep --

def test_resume_recovers_keep_from_uncommitted_append_window(tmp_path):
    """append_tsv() writes the row, then the journal commit lands.

    A SIGKILL between them left HEAD at the experiment commit with a dirty
    results.tsv - and cmd_resume's dirty-tree branch fired BEFORE the
    adopt-journal branch, hard-resetting to the stale on-disk base_sha. The
    scored, guard-passed win was destroyed with no crash row, and because the
    on-disk best_score and TSV anchors were equally stale the reproducibility
    check still passed. Silent loss.
    """
    repo = make_repo(tmp_path)                        # baseline 9
    engine(repo, "start", "t1")
    edit_numbers(repo, ("2", "3"))                    # 5 = a real win

    # Simulate the crash: experiment commit landed, journal row written but
    # NOT committed, run-state cache untouched (save_state never ran).
    _git(repo, "add", "--", "numbers.txt")
    _git(repo, "commit", "-q", "-m", "experiment(t1): r1: shrink both numbers")
    exp_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()
    tsv = repo / "docs" / "optimize" / "t1" / "results.tsv"
    tsv.write_text(
        tsv.read_text(encoding="utf-8")
        + f"1\t{exp_sha[:7]}\t5\t-4\tkeep\tshrink both numbers\n",
        encoding="utf-8")

    out = engine(repo, "resume").stdout
    assert (repo / "numbers.txt").read_text().splitlines() == ["2", "3"], out
    st = state(repo)
    assert st["round"] == 1 and st["best_score"] == 5.0, out
    assert [r[4] for r in tsv_rows(repo)] == ["baseline", "keep"], out
    assert not _git(repo, "status", "--porcelain").stdout.strip()
    # and the recovered round is a normal base for the next one
    edit_numbers(repo, ("1", "1"))
    assert "r2: KEEP" in engine(repo, "round", "--desc", "shrink again").stdout


# --- E3: a crash inside stop must not resurrect the run ---------------------

def test_resume_completes_an_interrupted_stop(tmp_path):
    """cmd_stop journals its row as round+1, which is exactly the row number
    cmd_resume's adopt-branch tests for. A crash between the stop commit and
    os.remove(state) therefore made the next resume adopt the `stopped` row as
    an ordinary non-keep round and bring the run back to life, with future
    rounds appending after a `stopped` row in the durable journal."""
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1")
    edit_numbers(repo, ("2", "3"))
    engine(repo, "round", "--desc", "shrink")
    st_before_stop = state(repo)

    engine(repo, "stop", "--reason", "converged")
    assert state(repo) is None
    # Simulate the crash: the stop row is committed, but the state file
    # removal never happened.
    stp = repo / ".claude" / "optimize" / "run.json"
    stp.parent.mkdir(parents=True, exist_ok=True)
    stp.write_text(json.dumps(st_before_stop), encoding="utf-8")

    out = engine(repo, "resume").stdout
    assert "already stopped" in out.lower(), out
    assert state(repo) is None, "a stopped run must never resurrect"
    assert [r[4] for r in tsv_rows(repo)].count("stopped") == 1
    assert tsv_rows(repo)[-1][4] == "stopped"


def test_start_commits_every_run_dir_file_not_just_the_manifest(tmp_path):
    """A guard DATA file written by the setup interview must be committed at
    lock-on, not left untracked.

    cmd_start deliberately exempts docs/optimize/<tag>/ from its clean-tree
    requirement, because the setup interview just wrote the manifest there. But
    it staged only the manifest and results.tsv, so any OTHER file the
    interview wrote there stayed untracked - most importantly a guard's
    baseline data file, which the manifest declares in guard_files and which
    the engine hash-anchors in guard_shas.

    Consequences on the shipped engine: the very first `round` aborts with
    "changes OUTSIDE the asset scope" and calls it a harness event, and the
    run's integrity anchor points at content git does not track. Found by the
    first optimize run against a production asset (platform-alpha-research-
    weight), where the guard's text baseline is exactly such a file.
    """
    repo = make_repo(tmp_path, numbers=("5", "4", "3"), guard=True)
    data = repo / "docs" / "optimize" / "t1" / "baseline.json"
    data.write_text('{"floor": 0}\n', encoding="utf-8")
    man = repo / "docs" / "optimize" / "t1" / "RUN.md"
    man.write_text(
        man.read_text(encoding="utf-8").replace(
            "guard_files:\n  - toy-guard.py\n",
            "guard_files:\n  - toy-guard.py\n  - docs/optimize/t1/baseline.json\n"),
        encoding="utf-8")

    engine(repo, "start", "t1")

    porcelain = _git(repo, "status", "--porcelain").stdout
    assert "baseline.json" not in porcelain, (
        f"guard data file left uncommitted by lock-on:\n{porcelain}")
    assert _git(repo, "ls-files", "docs/optimize/t1/baseline.json").stdout.strip(), \
        "guard data file is not tracked after lock-on"

    # ...and the immediate consequence: round 1 must not abort on a dirty tree.
    (repo / "numbers.txt").write_text("1\n1\n1\n", encoding="utf-8")
    proc = engine(repo, "round", "--desc", "shrink", expect=None)
    assert "OUTSIDE the asset scope" not in proc.stdout + proc.stderr, proc.stdout


def test_every_journal_row_carries_a_timestamp(tmp_path):
    """append_tsv stamps every row, including baseline and stopped.

    Per-round timing used to be reconstructable only from round-commit dates,
    which are unreachable from any ref once a run branch is squash-merged and
    deleted - true for 3 of the first 4 runs. The column is written in the one
    append path so no caller can forget it and no caller can choose the value.

    OPTIMIZE_NOW pins the clock so the assertion is exact rather than a
    "looks like a date" smell test.
    """
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1", env={"OPTIMIZE_NOW": "2026-07-22T09:00:00"})
    (repo / "numbers.txt").write_text("1\n1\n", encoding="utf-8")
    engine(repo, "round", "--desc", "shrink",
           env={"OPTIMIZE_NOW": "2026-07-22T09:07:00"})
    engine(repo, "stop", "--reason", "done",
           env={"OPTIMIZE_NOW": "2026-07-22T09:09:00"})

    header, *rows = (repo / "docs" / "optimize" / "t1" / "results.tsv") \
        .read_text(encoding="utf-8").strip().split("\n")
    assert header.split("\t")[-1] == "timestamp"
    assert rows, "no journal rows written"
    stamps = [r.split("\t")[6] for r in rows]
    assert all(len(r.split("\t")) == 7 for r in rows), rows
    assert stamps[0] == "2026-07-22T09:00:00", "baseline row unstamped"
    assert stamps[-1] == "2026-07-22T09:09:00", "stopped row unstamped"
    assert "2026-07-22T09:07:00" in stamps, "experiment row unstamped"


def test_timestamp_is_appended_last_so_positional_readers_survive(tmp_path):
    """The column goes at the END because every reader indexes by position.

    resume reconciles on row[0]/row[4]; optimize_overview reads row[2]/row[4].
    Inserting the stamp anywhere else would silently reinterpret four
    already-shipped journals.
    """
    repo = make_repo(tmp_path)
    engine(repo, "start", "t1", env={"OPTIMIZE_NOW": "2026-07-22T09:00:00"})
    row = tsv_rows(repo)[0]
    assert row[0] == "0" and row[4] == "baseline", row
    assert row[6].startswith("2026-07-22"), row


def test_start_refuses_a_guard_that_drifted_from_its_reviewed_pin(tmp_path):
    """A guard weakened BETWEEN runs must not be locked in at the next start.

    guard_shas anchors guards for the run's DURATION, but it reads the live
    tree, so before the guard-pin registry there was nothing to compare a
    guard against at lock-on. Guards carry the whole RECIPES rule-3
    anti-overfit floor, so that window mattered more than its size suggests.
    """
    repo = make_repo(tmp_path, numbers=("5", "4", "3"), guard=True)
    (repo / "tools" / "guard-pins.json").write_text(
        json.dumps({"toy-guard.py": {"sha": "0" * 40, "pinned": "2026-07-22"}},
                   indent=2), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "pin the guard")

    proc = engine(repo, "start", "t1", expect=1)
    assert "does not match its reviewed pin" in proc.stderr, proc.stderr
    assert "pin-guard" in proc.stderr, "must name the re-pin seam command"
    # A refused lock-on leaves nothing behind.
    assert state(repo) is None
    assert _git(repo, "branch", "--list", "optimize/t1").stdout.strip() == ""


def test_start_warns_but_proceeds_when_a_guard_is_unpinned(tmp_path):
    """Absence is advisory, not fatal: every manifest shipped before the
    registry existed names unpinned guards and must keep working."""
    repo = make_repo(tmp_path, numbers=("5", "4", "3"), guard=True)
    proc = engine(repo, "start", "t1")
    assert "no entry in tools/guard-pins.json" in proc.stdout, proc.stdout
    assert "toy-guard.py" in proc.stdout
    assert state(repo) is not None, "advisory must not block lock-on"


def test_start_accepts_a_guard_matching_its_pin(tmp_path):
    repo = make_repo(tmp_path, numbers=("5", "4", "3"), guard=True)
    sha = _pin.blob_sha(str(repo / "toy-guard.py"))
    (repo / "tools" / "guard-pins.json").write_text(
        json.dumps({"toy-guard.py": {"sha": sha, "pinned": "2026-07-22"}},
                   indent=2), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "pin the guard")

    proc = engine(repo, "start", "t1")
    assert "does not match its reviewed pin" not in proc.stderr
    assert "no entry in tools/guard-pins.json" not in proc.stdout
    assert state(repo) is not None


# --- 2026-07-22 verify follow-ups (findings #22 warn-path, #30) -------------

def test_stop_requires_reason(tmp_path):
    """Bare `stop` is an argparse error; an all-whitespace reason dies.

    Mirrors round --desc: 7/7 real runs ended via stop, so an optional
    reason was a hole in every journal (verify finding #30)."""
    repo = make_repo(tmp_path)
    engine(repo, "stop", expect=2)
    proc = engine(repo, "stop", "--reason", "   ", expect=1)
    assert "--reason is required" in (proc.stdout + proc.stderr)


def test_start_warns_on_zero_guards(tmp_path):
    """A guardless manifest locks on but says so LOUDLY (verify finding #22:
    guards carry the anti-overfit floor; RUN.md locks at lock-on so guards
    cannot be added later). Warning, not refusal: the held-out mandate is
    scoped to constructed metrics, which the engine cannot detect."""
    repo = make_repo(tmp_path)
    out = engine(repo, "start", "t1").stdout
    assert "ZERO guards" in out
    engine(repo, "stop", "--reason", "test done")


def test_start_with_guard_has_no_zero_guard_warning(tmp_path):
    repo = make_repo(tmp_path, numbers=("5", "4", "3"), guard=True)
    out = engine(repo, "start", "t1").stdout
    assert "ZERO guards" not in out
    engine(repo, "stop", "--reason", "test done")


# --- 2026-07-22 verify: guard timeouts (#6) + budget-default drift (#28) ----

def _recipes_skeleton_budgets() -> dict[str, int]:
    text = (REPO / "docs" / "optimize" / "RECIPES.md").read_text(
        encoding="utf-8")
    m = re.search(r"^budgets:\n((?:  \w+: \d+\n)+)", text, re.MULTILINE)
    assert m, "RECIPES.md manifest skeleton has no budgets block"
    return {k: int(v) for k, v in re.findall(r"  (\w+): (\d+)", m.group(1))}


def test_engine_budget_defaults_match_the_recipes_skeleton(tmp_path):
    """The skeleton an author copies IS the default the engine applies.

    They had diverged (engine wall_clock_minutes=240 vs skeleton 120), so the
    documented default was never the real one - and no real run has ever
    declared more than 120. Reconciled onto the skeleton's numbers; this test
    is the anti-drift lock on the pair.

    It doubles as the backward-compat proof for new budget keys: a manifest
    with NO budgets block at all still locks on.
    """
    repo = make_repo(tmp_path, omit_budgets=True)
    engine(repo, "start", "t1")
    assert state(repo)["budgets"] == _recipes_skeleton_budgets()


def test_round_guard_timeout_is_journaled_not_as_a_guard_fail(tmp_path):
    """A guard that never finished judged nothing - it is not a guard FAIL.

    Guards used to share the scorer's timeout budget and to catch
    TimeoutExpired into the same `(False, cmd)` a real failure returns, so an
    environmental hang journaled as `guard_fail` and offered a rework cycle
    against a hypothesis no guard had evaluated. Guards also ran under plain
    subprocess.run, whose timeout kills only the direct child, while the
    scorer path already killed the tree.
    """
    repo = make_repo(tmp_path, guard="toy-slow-guard.py", guard_runner="uv run",
                     numbers=("3", "3", "3"),
                     budgets={"guard_timeout_seconds": 8})
    engine(repo, "start", "t1")                  # guard fast-passes: no -999
    edit_numbers(repo, ("-999", "3", "3"))       # improves AND hangs the guard

    t0 = time.monotonic()
    out = engine(repo, "round", "--desc", "trip the guard timeout").stdout
    elapsed = time.monotonic() - t0
    assert elapsed < 90, f"guard timeout took {elapsed:.0f}s - tree not killed?"

    assert "r1: GUARD_TIMEOUT" in out, out
    assert "no rework is offered" in out, out
    row = tsv_rows(repo)[-1]
    assert row[4] == "guard_timeout", row
    assert float(row[2]) == -993, row      # the score that was NOT kept
    st = state(repo)
    assert st["pending_rework"] is None, "a timeout must not park a rework"
    assert st["best_score"] == 9          # the unjudged win is not adopted
    assert (repo / "numbers.txt").read_text().splitlines() == ["3", "3", "3"]
    # ...and the round is over: the next PLAIN round is accepted, not refused
    # as a parked guard_fail awaiting a fix.
    edit_numbers(repo, ("1", "1", "1"))
    assert "r2: KEEP" in engine(repo, "round", "--desc", "next one").stdout


def test_start_refuses_a_baseline_guard_that_times_out(tmp_path):
    """A hanging baseline guard is a broken harness, not a failing baseline -
    and lock-on must leave nothing behind either way."""
    repo = make_repo(tmp_path, guard="toy-slow-guard.py", guard_runner="uv run",
                     numbers=("-999", "3", "3"),
                     budgets={"guard_timeout_seconds": 8})
    t0 = time.monotonic()
    proc = engine(repo, "start", "t1", expect=1)
    elapsed = time.monotonic() - t0
    assert "baseline guard timed out" in proc.stderr, proc.stderr
    assert "guard_timeout_seconds" in proc.stderr, "must name the budget key"
    assert elapsed < 90, f"timeout kill took {elapsed:.0f}s - tree not killed?"
    assert state(repo) is None
    assert _git(repo, "branch", "--list", "optimize/t1").stdout.strip() == ""
    assert not (repo / "docs" / "optimize" / "t1" / "results.tsv").exists()


# --- 2026-07-22 verify (#7): the untested crash windows --------------------

def test_resume_adopts_a_committed_rework_keep_after_crash_window(tmp_path):
    """The rework variant of the adopt-journal window.

    test_resume_adopts_committed_keep_after_crash_window covers a PLAIN round
    whose journal commit landed before save_state ran. A reworked round enters
    that same window from a different starting state: the on-disk run state is
    the PARKED snapshot (pending_rework set, round not yet advanced), so
    resume must both adopt the durable journal AND clear the stale park
    marker. A surviving marker wedges the run - every later plain round is
    refused as "a parked guard_fail awaiting a fix".
    """
    repo = make_repo(tmp_path, guard=True, numbers=("3", "3", "3"))   # 9, 3 lines
    engine(repo, "start", "t1")
    edit_numbers(repo, ("4",))                    # better score, 1 line: guard fail
    engine(repo, "round", "--desc", "collapse to one line")
    parked = state(repo)
    assert parked["pending_rework"], "precondition: the round is parked"

    edit_numbers(repo, ("1", "1", "2"))           # sum 4 AND 3 lines: a KEEP
    engine(repo, "round", "--rework", "--desc", "same sum, restore 3 lines")
    # Simulate SIGKILL in the journal-commit -> save_state window: HEAD holds
    # the committed journal, the state file is still the parked snapshot.
    (repo / ".claude" / "optimize" / "run.json").write_text(
        json.dumps(parked), encoding="utf-8")

    out = engine(repo, "resume").stdout
    assert "adopting the durable journal" in out, out
    st = state(repo)
    assert st["round"] == 1 and st["best_score"] == 4.0, out
    assert st["pending_rework"] is None, "stale park marker would wedge the run"
    assert st["rework_count"] == 0, out
    assert (repo / "numbers.txt").read_text().splitlines() == ["1", "1", "2"]
    assert [r[4] for r in tsv_rows(repo)] == ["baseline", "keep"], out
    assert "reproducibility check OK" in out
    assert not _git(repo, "status", "--porcelain").stdout.strip()
    # the recovered round is a normal base for the next PLAIN round
    edit_numbers(repo, ("1", "1", "1"))
    assert "r2: KEEP" in engine(repo, "round", "--desc", "shrink again").stdout
