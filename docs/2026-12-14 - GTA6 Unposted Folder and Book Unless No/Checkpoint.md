# Checkpoint: GTA6 Unposted Folder and Book Unless No

**Date:** 2026-12-14 (work done 2026-12-07 and 2026-12-08)
**Status:** Shipped and running. Book-unless-no has booked automatically since the 09.12. run.

---

## Summary
YouTube Shorts were getting no views, so the register moved to mid-size streamers with same-day clips (#1841). New drops now land in `Unposted/YYYY-MM/` and the engine never touches `gepostet/` (#1843). The daily run books without waiting for a yes, and `clipengine cancel` takes a booking back off (#1844).

---

## What Was Done This Session

### Traction (owner 2026-12-07: "none of my videos on youtube are gaining traction")
1. #1841: `engine/config/streamers.yaml` holds mid-size GTA 6 streamers; DAILY-RUN.md fetches `--days 1` only and stops offering earlier days' leftovers. Evidence: 21 Shorts of the biggest streamers, posted 1-4 days after the moment, had 17 YouTube views in total while the same files ran on TikTok.

### iCloud sorting (owner 2026-12-08)
2. #1843: `publish --go` drops into `Unposted/YYYY-MM/` (German-time month of the slot); `clipengine tidy` files top-level drops there; nothing moves into `gepostet/` any more. The owner moves a drop there once it is up on both platforms. Tidy dry run on the real folder: 0 moves.

### Autonomy (owner chose "Book unless I say no" via AskUserQuestion)
3. #1844: DAILY-RUN.md steps 9-11. The run sends the 720p previews, then books every video that passed step 8 without a question. New `clipengine cancel ID [--go]`: YouTube goes private with no publishAt (read back before anything else changes), the drop leaves `Unposted/`, the `posts` rows go and the slot is free. A drop already moved to `gepostet/` is left alone and reported. 125 engine tests; regress-checked (unschedule call removed → cancel test red).
4. 08.12. 23:18, on the owner's "go ahead": booked m138 (09.12. 00:00) and m144 (02:00) from this session, read back private + publishAt, drops in `Unposted/2026-12/`. m140 left in `ready/`. Messaged the waiting daily-run session not to book them again.

---

## Key Decisions Made

### Book unless the owner says no
- **Choice:** the daily run books right after the previews; a "no" before the slot cancels.
- **Rationale:** a blocking question has no timeout. On 08.12. it was asked at 14:10, answered at 23:16, and the 20:00 slot went out empty. YouTube keeps an upload private until `publishAt`, so a veto window exists without the question.

### `gepostet/` is the owner's
- **Choice:** the engine writes only to `Unposted/`, and tidy never reads or moves anything in `gepostet/`.
- **Rationale:** the owner sorts a drop as posted only once it is up on TikTok as well, which the engine cannot see.

### m140 not booked into 09.12. 20:00
- **Choice:** leave it in `ready/`.
- **Rationale:** the owner's 2026-12-07 same-day rule. By the next free slot the moment was a day old, and that slot belonged to the next run's fresh clips.

---

## What Did NOT Work (and why)
- **First regress check on #1843:** `TEST DOES NOT BITE`. `tidy` inside `publish --go` moved the top-level drop into `Unposted/` and masked the mutation. Fixed with a direct `drop_tiktok` test, including a German-time month boundary (01.12. 00:00 Berlin → `Unposted/2026-12`).
- **Per-video yes over Remote Control:** the AskUserQuestion has no timeout. An unanswered question means an empty slot (08.12. 20:00 lost).
- **Read-only DB probe at `engine/data/clipengine.db`:** no such file. The database is `clipengine.sqlite` (`config.db_path()`).

---

## Files Modified
| File | Action | Purpose |
|------|--------|---------|
| `workspace/projects/gta6-clipping/engine/config/streamers.yaml` | modified (#1841) | mid-size streamer register |
| `workspace/projects/gta6-clipping/engine/src/clipengine/publish.py` | modified (#1843, #1844) | `Unposted/` drop + tidy; `cancel`; `GoogleYouTube.unschedule` |
| `workspace/projects/gta6-clipping/engine/src/clipengine/cli.py` | modified (#1843, #1844) | tidy/publish output; `cancel` subcommand |
| `workspace/projects/gta6-clipping/engine/tests/test_publish.py` | modified (#1843, #1844) | 5 Unposted tests, 4 cancel tests |
| `workspace/projects/gta6-clipping/DAILY-RUN.md` | modified (#1841, #1843, #1844) | same-day fetch, Unposted tidy, steps 9-11 |
| `workspace/projects/gta6-clipping/status/p1-clip-pipeline.md` | modified (#1841, #1844, this PR) | autonomy gate; 08.12. outcome corrected |

---

## Current Status
Bookings in the `posts` table since the switch (read 14.12. 12:25, before that day's 13:00 run): the 09.12. run booked 3 without a question (m149, m156, m153), then only m160 (11.12. 20:00) and m167 (12.12. 20:00). The 10.12. evening slots and every 00:00/02:00 slot after 10.12. stayed empty, and nothing is booked from 13.12. on. A sibling session's status update (`updated: 2026-12-14`) explains 13.12.: one section at `--min-views 100`, rejected, because NickEh30's GTA clips point at VODs days old and the day's other VODs were not GTA. 10.12. has no entry. `clipengine cancel --go` has never run against real YouTube; the first real "no" is its live test, and the read-back stops it before the drop or the booking changes. No infrastructure.yaml or comms log for this project.

---

## Next Steps
1. Supply: one keeper or none a day since 10.12. (13.12.: one same-day GTA section in the whole register). The 13.12. session put Samwitch and Alyska to the owner as register additions; on a yes, `clipengine approve samwitch alyska` and layouts at first render (that session's context YAML carries this).
2. Around 16.12., compare YouTube views of the same-day Shorts (m149 onward) against the 17-views baseline of the 21 late Shorts.

---

## Context for Next Session

### Files to Read First
- `workspace/projects/gta6-clipping/DAILY-RUN.md`
- `workspace/projects/gta6-clipping/status/p1-clip-pipeline.md`

### Open Questions
- The `GTA6DailyRun` task's last result is 267014 (0x41306, task terminated) for the 13.12. 13:00 start. Did that run end early?

### Working Notes
- Read the DB only read-only: `file:{data}/clipengine.sqlite?mode=ro`, data in the primary checkout's `engine/data/`.
- `videos.update` with `part=status` replaces the whole status part; leaving out `publishAt` un-schedules. Needs `youtube.force-ssl`, which the current token carries.
- Run tidy and publish from PowerShell; an iCloud move from Bash reported success and did not land (2026-12-05).

### Reference Materials
- PRs #1841, #1843, #1844 (`011matthias/agentic-ops1.01`)

---

## How to Continue
`/comd_resume gta6-clipping`, then query `posts` read-only and read the last daily-run transcripts before changing the register.

---

## Strategic Feedback

### What Worked Well This Session
- The owner's question "why can't you run automatically" was answered with data: a read-only count (21 videos) and the 08.12. timeline turned an open offer into a two-option decision, and the chosen option shipped the same evening.

### Suggestions
- Make "status line for this run" an explicit DAILY-RUN.md step (sections, kept, booked). The 09.12., 11.12./12.12. and 13.12. runs wrote theirs; 10.12. left none.

### System Health
- stop-b1-gate blocked three open offers in this session; each was redone as a done step or a decision. Containment works, but the first draft still defaults to an offer.
- Autonomy: 2 human interventions (the owner reporting the empty-slot gap; his late "go ahead" for 08.12.).
