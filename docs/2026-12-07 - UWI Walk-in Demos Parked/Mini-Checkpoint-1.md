# Mini-Checkpoint: UWI Walk-in Demos Parked

**Date:** 2026-12-07
**Status:** Parked with the side-project ideas; demo machine stopped; nothing shown, printed or handed out
**Type:** mini

---

## Summary

This session (2026-11-30 to 2026-12-07) built the walk-in demo stack for local automation clients: an UnpauseAI-owned n8n on Fly, a spec-driven demo builder, and demo #1. A sibling session added demos #2 to #5 on 2026-12-03 without a checkpoint. On 2026-12-07 the owner filed the program with the side-project ideas and had the demo machine stopped.

## What Was Done

- **#1817** demo n8n live on Fly (uwi decision 11): app `unpauseai-demo`, fra, shared-cpu-1x 1GB, encrypted volume, n8n 2.49.9 pinned, owner account in the vault entry `n8n-demo-unpauseai`, no execution data saved. Also the u10 workstream and the infra row.
- **#1818** demo builder in `workspace/projects/upwork-independence/demo-n8n/`: `build_demo.py` (spec to Form Trigger, result screen, stateless PDF link), `pdfgen.js` (plain-JS PDF writer, so the setup ports to a client's own n8n), `check_demo.py` (cold phone-width drive, opens and parses the PDF).
- **#1819** demo #1 for the top pick, cold-checked; result-screen padding; radio clicks in the checker.
- Found on main (sibling, 2026-12-03, `4e6f1221`, `72795ba1`): demos #2 to #5 live, a `checklist` field in the builder, the API key read through `vault.py field`, and a proposed #5 swap.
- 2026-12-07, read-only check: five demos active plus `/form/beispiel` and `/form/smoke-test`, 0 executions stored.
- 2026-12-07, owner order: machine `7844042a066938` stopped with autostart off (storage only, ~USD 0.15/mo against ~USD 7.90 running). **#1839** records it in u10 (state `paused`), the demo README, `infrastructure.yaml` and uwi-general.
- Memory: a new section "Local automation walk-in demos (UWI u10)" in `project_monetization_loops_research.md` (the side-project collection); a parked line in `project_upwork_independence_two_routes.md`; both index lines updated.

## What Did NOT Work (and why)

- **Playwright MCP for the cold drive:** ECONNREFUSED on :9222, because it attaches to a CDP browser that was not running; `agent-browser open` hung. Python Playwright via `uv run --with playwright` worked.
- **Headless Chromium to the Fly app over IPv6:** ERR_CONNECTION_CLOSED, because this line resets TLS over IPv6 to Fly. Fixed with `--host-resolver-rules=MAP unpauseai-demo.fly.dev 66.241.124.241`; `ctx.request.get` ignores that rule (ECONNRESET), so the PDF is fetched by clicking under `expect_download`.
- **Localizing the n8n dropdown placeholder:** "Select an option ..." cannot be changed, so the specs use radio fields.
- **Deleting an active n8n workflow:** 409 until it is deactivated and unpublished.

## Current Status

Parked. The demo links do not answer while the machine is stopped, which is intended. Prospect names, facts and specs stay only in the primary clone's gitignored `.scratch/uwi-prospects/automation/`. Waiting on the owner when resumed: review of the five demos, the #5 swap, and whether to delete `workspace/projects/local-web/app` (59 tracked files on main as of 2026-12-07).

## Next Steps

1. Only on the owner's order to resume: `~/.fly/bin/flyctl.exe machine start 7844042a066938 -a unpauseai-demo` (or `flyctl deploy --ha=false` from `demo-n8n/`, which also restores autostart), then one cold `check_demo.py` drive.
2. Owner reviews the five demos on the phone (mobile data, not home Wi-Fi) and decides the #5 swap.
3. Re-check each business's site, then QR cards via `workspace/projects/local-web/make_cards.py` (printing approved per item), then walk-ins logged in `.scratch/uwi-prospects/ledger.csv`, with counts in uwi-general.

## Files to Read First

- `workspace/projects/upwork-independence/status/u10-local-automation-walkins.md`
- `workspace/projects/upwork-independence/demo-n8n/README.md`
- primary clone `.scratch/uwi-prospects/automation/candidates-2026-11-30.md`

## Continuation prompt (for when the owner resumes)

````
/comd_resume upwork-independence

Goal: get the first local automation clients to a paid yes, inside the committed uwi strategy as amended 2026-11-30. The walk-in program was PARKED 2026-12-07 (filed with the side-project ideas); resume only because the owner asked to. Nothing is sent, printed, posted or bought without my explicit per-action yes.

Where it stands
- Shipped: #1817 demo n8n on Fly (decision 11) + u10 workstream; #1818 demo builder (build_demo.py, pdfgen.js, check_demo.py); #1819 demo #1; sibling 2026-12-03 (4e6f1221, 72795ba1) demos #2-#5, checklist field, API key via `vault.py field`; #1839 parked, machine stopped.
- Live state 2026-12-07: five demos active as `DEMO - <business>` workflows plus /form/beispiel and /form/smoke-test; 0 executions stored. Machine 7844042a066938 STOPPED with autostart false, volume and login kept (vault entry n8n-demo-unpauseai).
- Waiting on the owner: review of the five demos; the #5 swap (the original pick already runs a trade-software maintenance configurator, a property manager from the reserves is built in its place); delete or keep workspace/projects/local-web/app.

Queue, in order
1. Start the machine: `~/.fly/bin/flyctl.exe machine start 7844042a066938 -a unpauseai-demo` (a `flyctl deploy --ha=false` from demo-n8n/ also restores autostart from fly.toml). Drive one form cold with `uv run demo-n8n/check_demo.py <form-url> <out-prefix>`; the script pins IPv4 because this line resets IPv6 to Fly.
2. The owner reviews all five demos on his phone (mobile data; home Wi-Fi may hang on IPv6) and decides the #5 swap. List the form URLs from the n8n public API (key via `vault.py field n8n-demo-unpauseai api_key`); business names and specs are in the primary clone's `.scratch/uwi-prospects/automation/` (candidates-2026-11-30.md, specs/).
3. Re-check each business's own site (job ads and forms go stale), fix any spec with build_demo.py, then a QR leave-behind card per business with workspace/projects/local-web/make_cards.py; printing is approved per item.
4. The owner does the walk-ins; log each in `.scratch/uwi-prospects/ledger.csv` and the counts in the sends ledger of status/uwi-general.md.

How to work
- Use your own worktree off origin/main (`git worktree add -b uwi/<name> ../agentic-ops1-<name> origin/main`); sibling sessions are live on main.
- Project files only under `workspace/projects/upwork-independence/` and `workspace/projects/local-web/`. Prospect data with personal names stays gitignored (the primary clone's `.scratch/`); the repo is public.
- Every fact in a demo or card comes from the business's own site (B4); TBD beats a guess.
- Law firms, tax advisers and vets are § 203 StGB professions: any paid build needs a signed confidentiality undertaking (§ 43e BRAO / § 62a StBerG) and a DPA first.
- Cold email stays retired. Do not re-propose email or post.
- The connected Jotform account is Wärme Wimmer's (client-owned): never use it for our demos.

SESSION LOOP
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
