# Mini-Checkpoint: UWI Automation Pivot and Walk-in Channel

**Date:** 2026-11-30
**Status:** Decisions recorded and merged (PRs #1814, #1815); no demo built, no business contacted yet
**Type:** mini

---

## Summary

Planned the shortest path to first invoices from the two Karlsruhe scan lists; the owner retired local website builds for good, priced the automation offer, chose Fly for demos, and, after a sourced UWG §7 risk picture, chose walk-ins ranked by close probability over email or post.

## What Was Done

- Position against the EUR2,000 floor (due today), sourced: not met. Brisken logged Oct 21.17 h (EUR296), Nov 1.25 h (EUR17.50), the EUR600 licence is not agreed on record; Meji agreed 6 h/wk 2026-10-06 (billings TBD); Air to Sea pay model unset; owned channels EUR0.
- Hand-verified 32 candidate sites from both lists against their live sites (homepage, Impressum, downloads, jobs). Several scan signals did not hold (Leinweber, Kuhn back up; Mohr, Heß, Schäfer parked or gone; Yetkin phone-only not found). Verified automation candidates, ranked by close probability, are in the primary clone's gitignored `.scratch/uwi-prospects/automation/candidates-2026-11-30.md`.
- Owner decisions 9-12 recorded in `uwi-general.md` (#1814, #1815): website builds retired for good; automation offer EUR1,225 setup + EUR200/mo care, build invoiced 50% on order / 50% at go-live, § 203 professions need a confidentiality undertaking + DPA; demo host = UnpauseAI-owned n8n on Fly (USD7.73/mo 1GB fra vs n8n Cloud EUR20/mo annual); channel = walk-in only, ranked by close probability not distance. u9 D3 closed. Strategy amended; conversation guide rewritten for automation; counts-only sends ledger added (October: 3 website letters delivered, no reply).
- 22 tracked prospect files naming business owners untracked and ignored (archived to the primary clone's `.scratch/uwi-prospects/website-archive-2026/`).
- Sourced UWG research (agnt_sourced-researcher): one advertising email is unlawful (§7 Abs. 2 Nr. 2, BGH I ZR 218/07); about EUR170-570 demand fees per recipient (derived from the 2025 RVG table at Streitwert 1,000-3,000) plus a EUR500-6,000 penalty promise; no base rate exists; postal letters lawful.

## What Did NOT Work (and why)

- **The connected Jotform account as a demo host:** it is Wärme Wimmer's account (their heat-pump, Regiebericht and Personalfragebogen forms), client-owned, so off limits.
- **Northdata search to prove a dead-site business still trades:** fuzzy search returns many HRB hits for one name; not conclusive.
- **Common Crawl for dead-site owner names:** latest captures held only robots.txt (Mohr) or the placeholder (Zelka, a WordPress default post from 2022).
- **curl -o into the scratchpad path from Git Bash:** wrote nothing (the `NEUMA_~1` short path); Python httpx works.
- **Chaining `cd` before `gh pr merge`:** blocked by pattern rule `block-merge-chained-after-any-command`; run the merge as its own call.

## Current Status

upwork-independence: no infrastructure.yaml, no comms log. Fly n8n not created. No demo built. Five-plus verified candidates waiting for a final close-probability pick (possibly beyond Karlsruhe). Owner open: whether to delete the old website demo app (`workspace/projects/local-web/app`, 75 tracked files naming businesses).

## Next Steps

1. Create the UnpauseAI demo n8n on Fly (decision 11).
2. Widen the pool by close probability (regional automation scan), hand-verify, pick 5.
3. Build demo #1 as the template for owner review, then the rest plus a QR leave-behind card.
4. Owner walk-ins; log per-business rows privately and counts in `uwi-general.md`.

## Files to Read First

- `workspace/projects/upwork-independence/status/uwi-general.md` (decisions 9-12, sends ledger)
- `C:\Users\neuma_p1qrsic\Repo\agentic-ops1\.scratch\uwi-prospects\automation\candidates-2026-11-30.md`
- `workspace/projects/local-web/GESPRAECHSLEITFADEN.md`

## Continuation prompt

````markdown
/comd_resume upwork-independence

Goal of this session: get the first local automation clients to a paid yes, inside the committed uwi strategy as amended 2026-11-30. Nothing is sent, printed, posted or bought beyond decision 11 without my explicit per-action yes.

## Where it stands (2026-11-30)
- Merged: PR #1814 (website builds retired for good; automation offer EUR1,225 setup + EUR200/mo care, build invoiced 50% on order / 50% at go-live; demo host = UnpauseAI-owned n8n on Fly; strategy amended; conversation guide rewritten for automation; counts-only sends ledger; 22 prospect files naming owners untracked) and PR #1815 (decision 12: walk-in only, prospects ranked by close probability, not distance). All in `workspace/projects/upwork-independence/status/uwi-general.md` decisions 9-12.
- Cold email stays retired. I asked for email on 2026-11-30; the sourced risk (one email unlawful, BGH I ZR 218/07; about EUR170-570 demand fees per recipient plus a EUR500-6,000 penalty promise; no base rate) made me choose walk-ins. Do not re-propose email or post.
- Verified candidates (hand-checked 2026-11-30, owner names, gitignored): `C:\Users\neuma_p1qrsic\Repo\agentic-ops1\.scratch\uwi-prospects\automation\candidates-2026-11-30.md`. Current ranking: Roth Kälteanlagen (dispatcher hire, HVAC-adjacent), 3F3E Hausverwaltung, Burkard Steuerberater, Auto Böhler, Kanzlei Küster; reserves Maler Gros (site down 11-30), Krüger StB, Dr. Britsch.
- The connected Jotform account is Wärme Wimmer's (client-owned): never use it for our demos.
- Floor (EUR2,000 gross/mo by Nov 30) is not met; about three EUR200/mo care contracts close the gap in the best case.

## Queue, in order
1. Create the demo n8n on Fly (decision 11, approved): app in region fra, shared-cpu-1x 1GB (USD7.73/mo + a small volume; confirm with `flyctl platform vm-sizes` / pricing before create), image n8nio/n8n, volume at /home/node/.n8n, N8N_ENCRYPTION_KEY + WEBHOOK_URL/N8N_HOST/N8N_PROTOCOL=https, GENERIC_TIMEZONE=Europe/Berlin, execution data not saved. Set up the n8n owner account the moment it boots; store credentials in the vault with an `-unpauseai` suffix. Verify cold: a test Form Trigger opens from a fresh browser and renders. Flyctl gotchas: memory `reference_local_machine` (IPv4 preference, reinstall recipe).
2. Widen the pool by close probability: `uv run tools/local_site_scan.py --around 49.0094,8.4044,35 --lens automation` in the background (register `tools/bg_watch.py`; Overpass can sit ~30 min in backoff). Favor visible admin cost (office or dispatcher job ads), paper forms or fax, owner-run 5-50 staff, Handwerk/HVAC (closest to our proof), Hausverwaltung, Steuerberater (January tax season). Hand-verify each pick on its live site (still trading, owner from the Impressum, signal true today). Present the final 5 with the reason for each; I confirm.
3. Build demo #1 (the top pick) as the template: their own form or intake as an n8n Form Trigger on sample data ("Demo, bitte keine echten Daten"), result screen showing what the office would receive (filled PDF in their layout, named) and the customer's confirmation; nothing stored, nothing mailed. Every fact from their own site (B4); private notes in the primary clone's `.scratch/uwi-prospects/automation/`. My review before the other four.
4. Remaining four demos plus a QR leave-behind card per business (`workspace/projects/local-web/make_cards.py`; card printing is approved per item).
5. I do the walk-ins; log each in the private ledger (`.scratch/uwi-prospects/ledger.csv` in the primary clone) and the counts table in uwi-general.

## Waiting on me
- Delete the old website demo app (`workspace/projects/local-web/app`, 75 tracked files naming businesses) or keep it.

## How to work
- Use your own worktree off origin/main (`git worktree add -b uwi/<name> ../agentic-ops1-<name> origin/main`); sibling sessions are live on main.
- Project files only under `workspace/projects/upwork-independence/` and `workspace/projects/local-web/`. Prospect data with personal names stays gitignored (the primary clone's `.scratch/`); the repo is public.
- Every fact in a demo or card comes from the business's own site (B4); TBD beats a guess.
- Law firms, tax advisers and vets are § 203 StGB professions: any paid build needs a signed confidentiality undertaking (§ 43e BRAO / § 62a StBerG) and a DPA first.

## SESSION LOOP (copy this whole section verbatim into every continuation prompt you write)

1. Measure YOUR session's context, not the machine's. `uv run tools/session_state.py --status` prints the most recently active session on the machine; trust its `context=` only when its `session=` matches the UUID in your scratchpad path. Otherwise read your own transcript: the last assistant record's `usage` (input_tokens + cache_read_input_tokens + cache_creation_input_tokens) in `~/.claude/projects/c--Users-neuma-p1qrsic-Repo-agentic-ops1/<your-session-uuid>.jsonl` (keep a small script for it in your scratchpad), or the per-session `[PRESSURE: ...]` advisory. On 2026-09-17 `--status` read a sibling's 474k while this session sat at 307k. Bands on the 1M window: moderate 300k, high 500k, critical 700k. A resumed session starts near 170k before any work.
2. Measure before starting each item and after each merge or deploy. A small backend item with tests, suite, deploy and live check cost about 45k on 2026-09-17 (item 102); a matcher item with before/after measurement cost about 225k (item 137, 173k to 396k); a two-builder PDF restructure is budgeted at 150-250k. Never start an item that would cross 500k.
3. At moderate: keep replies short, read targeted line ranges instead of whole files, do not re-read what is already in context.
4. When the next item will not fit, or context is at or past 500k: leave nothing uncommitted (commit and push the branch; open the PR even if the item is unfinished and say so in its body; merge only on green and only when the item is actually done). Never stop half-deployed: if a merge landed, deploy it and verify it first. Close browser sessions and clear `tools/bg_watch.py` entries.
5. Checkpoint: invoke the `/comd_checkpoint --mini` skill (never hand-roll it), with the ledger edits in a `docs/...` worktree off origin/main and `finalize --root <that worktree>`; write the checkpoint prose after `finalize`; do not clear friction candidates that belong to sibling sessions; commit, push, PR, merge on green.
6. Write the next continuation prompt: first line `/comd_resume upwork-independence`; where it stands (what shipped this session with PR numbers, what is in flight and why, what waits on the owner); the remaining queue in order with the exact code pointers and live evidence the next session needs; the "How to work" section; then this SESSION LOOP section verbatim. Deliver it in the reply inside a FOUR-backtick fence, together with any other paste-ready prompt written this session, and append the same continuation text to the checkpoint file.
7. The closing reply of every loop iteration lays out, in the chat itself and not only inside the prompt, the items still left to work through: the remaining queue in order, then what waits on the owner (owner directive 2026-09-17).
8. At critical (700k): stop right after step 4's commit and push, then do steps 5, 6 and 7.
9. When the queue is empty, do not write another prompt: say the loop is done and list what shipped and what waits on the owner.
````
