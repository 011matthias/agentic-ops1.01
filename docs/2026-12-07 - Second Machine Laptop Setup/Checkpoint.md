# Checkpoint: Second Machine Laptop Setup

**Date:** 2026-12-07
**Status:** PC side done and verified; laptop setup is the owner's to run

---

## Summary
The owner's Windows laptop can now run the same Claude Code setup as the PC. The PC exports an encrypted transfer of 2.75 GB through OneDrive, and Claude memory now lives in one OneDrive folder that both machines share. Earlier in the session, UWI walk-in demos #2-#5 shipped and the vault was rebuilt as an encrypted store in OneDrive.

---

## What Was Done This Session

### UWI walk-in demos (12-02 to 12-03)
1. Demos #2-#5 built and live on unpauseai-demo.fly.dev (PR #1820). The demo builder now reads its n8n key through `vault.py field` (PR #1821). Status file `u10-local-automation-walkins.md` already shows all five as owner-review.

### Vault rebuild (12-03)
1. The vault is now an encrypted store in `OneDrive\Vault`. Its key is remembered via Windows DPAPI on this PC, and fields are read with `vault.py field`, so another device can open it.

### Second machine (12-03 to 12-07, PR #1828, merge 9dfa6f1c)
1. `tools/second_machine.py` has five subcommands: `export`, `import`, `verify`, `link-memory` and `status`.
   - Encryption is AES-256-GCM in 64 MiB parts. Each part carries AAD (authenticated metadata) binding the export id, the stream, the part's position and whether it is the last part.
   - The key lives in the vault entry "Second machine transfer".
   - Per repo, the transfer carries ignored and untracked files, a `git diff --binary HEAD` patch, and local-only commits as a bundle. A repo with no remote travels as a full bundle.
   - Venvs, `node_modules`, caches and Chrome profiles are skipped. Chrome profiles are sealed with this PC's Windows key, so they would not open on the laptop anyway.
2. On import, an existing file that differs is moved to `~/.second-machine-backups/<stamp>/` rather than overwritten. An existing checkout is left alone and receives the PC's state as `pc/*` refs.
3. `tools/second_machine_setup.ps1` runs from `Setup-Laptop.cmd` in the transfer folder. In order, it:
   1. checks BitLocker;
   2. pins the three OneDrive folders;
   3. installs winget and npm tooling;
   4. runs the gh, Fly and Vercel logins;
   5. calls vault `remember`;
   6. verifies the transfer, then imports it.
4. Memory is shared through `autoMemoryDirectory` = `~/OneDrive/ClaudeMemory/agentic-ops1`, set in user settings. The old per-project memory dirs are now junctions into that folder.
5. About ten tools and agents had `C:\Users\neuma_p1qrsic` hardcoded; they now resolve it at runtime. The list is in Files Modified.
6. Export written to `OneDrive\ClaudeTransfer`: 10,587 files, 2,752 MB, 45 parts, export id 998ef1e195da1f2a.

---

## Key Decisions Made

### Scope of what travels
- **Choice:** WW, Brisken, Meji and all side projects, plus mail logins, the hours tracker and personal docs, `.scratch` and the Vinted data. Jochen, air-to-sea and the GTA6 engine data (15.6 GB) stay on the PC.
- **Rationale:** These are the owner's answers to AskUserQuestion. The plan lives in `~/.second-machine.json`, which names clients and is never committed.

### Memory shared live rather than copied
- **Choice:** One OneDrive folder for both machines, selected via `autoMemoryDirectory`.
- **Rationale:** This was the owner's pick. A test without a terminal confirmed that writes there need no permission prompt and that a fresh session reads the shared folder.

### Scheduled tasks stay PC-only
- **Choice:** Nothing gets registered on the laptop.
- **Rationale:** The PC runs the Meji, recon notify, Vinted, repo-sweep and weekly-synthesis tasks. Running them on the laptop too would send everything twice.

---

## What Did NOT Work (and why)
- **First export pass:** came out at 3.7 GB, because it packed venvs and Chrome profiles. Both are useless on another machine. Skipping them brought it to 2.73 GB, which leaves room under the 5 GB free OneDrive plan.
- **`Path.home()` in weekly_synthesis.py:** CI went red, because on Linux `Path.home()` is `/home/runner` and the test asserts Windows task paths. Fixed with `ntpath` plus `USERPROFILE`.
- **Real repo paths in the memory tests:** failed on Windows MAX_PATH, because LongPathsEnabled is off. Fixed with short fake paths (`/r/proj`).
- **regress_check against `target = "FETCH_HEAD"`:** did not turn the suite red, because that line is redundant. Regressing the bundle-fetch line instead made the suite go red.
- **`preflight-hooks.py --full`:** 15 tests failed locally because `bash` resolves to the WSL launcher. This is the open 2026-11-09 register row; Linux CI was green on the same change.

---

## Files Modified
| File | Action | Purpose |
|------|--------|---------|
| tools/second_machine.py | created | export / import / verify / memory sharing |
| tools/second_machine_setup.ps1 | created | laptop bootstrap |
| tools/tests/test_second_machine.py | created | 15 tests: round trip, tamper/swap/truncate/wrong key refused, unsafe paths, memory merge |
| tools/{send_email, local-web-deploy, eval-agents, memory_audit, sync-hours, weekly_synthesis, repo-sweep}.py | edited | no hardcoded user folder |
| .claude/agents/{brisken-mail-reader, done-verifier, comms-critic, intent-reviewer}, comd_brisken-hours.md, skil_pinchtab | edited | same |
| .github/workflows/ci.yml, tools/preflight-hooks.py | edited | `--with cryptography` |
| tools/INDEX.md | edited | two rows |
| ~/.second-machine.json, ~/.claude/settings.json | private | export plan; `autoMemoryDirectory` |
| memory: reference_local_machine.md, MEMORY.md | edited | second-machine section, index line |

---

## Current Status
- **Verified on the PC:**
  - 15 unit tests pass.
  - Four deliberate regressions each turn the suite red.
  - CI is green.
  - `verify` passes on the real transfer.
  - A real import into a throwaway home reproduced all 9 git repos with identical HEAD and status, plus all 2907 of 2907 Brisken context files, and the exclusions held. That home has been deleted.
- **Not yet checked:** whether the OneDrive upload has finished.
- **Not yet run:** the laptop side.

---

## Next Steps
1. Owner, on the laptop:
   1. Sign in to OneDrive and wait until `Vault`, `ClaudeMemory` and `ClaudeTransfer` have synced.
   2. Run `ClaudeTransfer\Setup-Laptop.cmd`.
   3. Open `~\Repo\agentic-ops1` in VS Code and sign in to Claude.
   4. Let the script delete the transfer, then empty the OneDrive recycle bin.
2. Run `/mcp` re-auth for Vercel and make-meji-media on the laptop.
3. Owner decision: permanently delete the 4 plaintext vault backups in home (`.passwords.json.bak-*`). Ask once; never delete without a yes.
4. Fix the WSL bash resolution in the hook tests (register row 2026-11-09, recurring).

---

## Context for Next Session

### Files to Read First
- tools/second_machine.py (module docstring)
- ~/OneDrive/ClaudeMemory/agentic-ops1/reference_local_machine.md, section "Second machine"

### Open Questions
- Delete the 4 plaintext `.passwords.json.bak-*` files?
- Walk-in pick #5 (Huber vs 3F3E): do not re-ask; the owner said "nevermind".

### Working Notes
- To refresh the laptop: run `uv run tools\second_machine.py export` on the PC, then `Setup-Laptop.cmd` on the laptop.
- OneDrive is the personal free plan, 5 GB, about 0.8 GB used before the transfer. Deleted files keep counting against the quota for 30 days.
- WW AVV: the laptop now holds WW personal data, so device encryption is the minimum there.

---

## How to Continue
Nothing more is pending on the PC side. Pick up when the owner reports how the laptop setup went, or with the backup-deletion question.

---

## Strategic Feedback

### What Worked Well This Session
- The real import went into a throwaway home on the same PC. That caught the size problem and proved the result byte-identical before the owner touched the laptop.

### Suggestions
- Make the hook tests prefer Git Bash (`C:\Program Files\Git\bin\bash.exe`). The WSL launcher has now masked local preflight twice; it is cheap to fix and keeps "passes locally" honest.

### System Health
- Autonomy: 0 corrections. The owner answered 2 AskUserQuestion rounds, both on scope, which were genuine decisions.
- The register is 309 KB, but no resolved row is old enough to archive yet.
