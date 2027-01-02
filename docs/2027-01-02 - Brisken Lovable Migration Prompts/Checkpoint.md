# Checkpoint: Brisken Lovable Migration Prompts

**Date:** 2027-01-02
**Status:** Migration prompts ready; element 0 (probes) is next

---

## Summary
Dirk (through the owner) made the 1:1 move to Lovable the priority and parked design work for the improvement pass. The session explored MotionSites styles for that later pass, then produced the migration driver prompt (Claude Code) and the Lovable project starter prompt, and corrected the status file.

---

## What Was Done This Session
### Design exploration (parked)
1. Installed the `motionsites-web-builder@motionsites` plugin (user scope, 16 free designs; the paid MCP connector was not installed).
2. First top 5 (Mobius, Nexus, Strata, Aethera, Distill) rejected by the owner as not minimal enough; Dirk wants minimalistic.
3. Minimal shortlist from roughly 700 designs (finance, SaaS, AI, agency, portfolio): FinFlow (paid), NeuralKinetics (paid), TrustFlow, Archform and Tidewell (free); Fogdoor (free) as the dark OnePilot variant. Boards saved to the gitignored `workspace/clients/brisken/context/design/`.

### Migration
1. `status/p2-lovable-rebuild.md` (PR #1877): Dirk's 2027-01-02 reconfirmation, the port-not-prompt method as a proposal, element 0 widened to five probes, redirect count corrected to 23.
2. Confirmed no Lovable MCP is connected (`claude mcp list`: GitHub connected, Vercel needs auth), so the owner presses Publish.
3. Wrote the continuation prompt and the Lovable starter prompt (below).

---

## Key Decisions Made
### Migration before improvements
- **Choice:** every pass until cutover is 1:1 with live; no new look, no copy edits.
- **Rationale:** Dirk, relayed by the owner 2027-01-02, confirming the 2026-12-19 handover-first decision.

### Port, not prompt (proposed, owner to confirm)
- **Choice:** the owner creates a blank Lovable project and connects GitHub; Claude Code ports the live page into that repo; two-way sync brings it into the editor; the owner publishes.
- **Rationale:** a page rebuilt from a prompt is Lovable's retelling of it and cannot pass a 1:1 parity check; the 455 KB brisken.com page and the OnePilot hero script have to arrive as they are.

---

## What Did NOT Work (and why)
- **Capturing DeepThink's preview:** the preview never loaded (blank grey capture), so it was left out.
- **Grepping `.mcp.json` / `~/.claude.json` for a Lovable connector:** blind to claude.ai account connectors (pattern rule warned); `claude mcp list` answered.
- **Python heredoc with a triple-quoted block for the status edit:** blocked by the heredoc gate; done with four Edit calls.
- **Tailing a background task's output file while its stdout was piped through `tail`:** the file stays empty until exit; wait for the completion notice instead.

---

## Files Modified
| File | Action | Purpose |
|------|--------|---------|
| `workspace/clients/brisken/status/p2-lovable-rebuild.md` | Edited (PR #1877) | Priority, method, probes, redirect count |
| `workspace/clients/brisken/context/design/motionsites-*.jpg` | Created (gitignored) | Shortlist boards for the improvement pass |

---

## Current Status
Nothing is built in Lovable yet. Target remains Fri 2027-02-12 for all three sites. Brisken platform line from `pre`: unknown plan, no ops data. Seven other Brisken status files are stale (p1 x3, p2-lead-gen-general, p2-onepilot-site, p2-outreach-engine, p2-rome); not touched here.

---

## Next Steps
1. Owner: confirm port-not-prompt, then start a fresh Claude Code session with the continuation prompt below.
2. Element 0: probe project, five probes, a decision on the 301 fallback if probe (a) fails.
3. onepilot, then resources, then brisken.com, each through the per-site loop.

---

## Context for Next Session
### Files to Read First
- `workspace/clients/brisken/status/p2-lovable-rebuild.md`
- `workspace/clients/brisken/website/vercel.json`
- `workspace/clients/brisken/OWNERSHIP-HANDOFF.md` (surface table)

### Open Questions
- Does a TanStack Start route issue a real 301 on Lovable hosting? (probe a)
- Which Brisken mailbox receives demo requests? tools@ is planned, UNVERIFIED that it exists.
- Does `brisken.com/onepilot` stay a page (1:1) or redirect to onepilot.brisken.com?
- At handover: disconnect GitHub from each project, or transfer the repos to a Brisken GitHub org?

### Working Notes
- Redirects in `vercel.json`: 20 permanent, 3 temporary (`/privacy`, `/privacy-policy`, `/privacy-statement`); two destinations are cross-host (onepilot.brisken.com) and three carry fragments (`/#mdh`, `/#bst`, `/#rag`).
- Design shortlist per site for later: brisken.com FinFlow (or NeuralKinetics), onepilot the approved gravity-well hero with the rest Fogdoor-style, resources Tidewell. Paid picks need a MotionSites plan ($129 per 3 months, $279 a year, $399 lifetime).

### Reference Materials
- https://motionsites.ai/design/finflow, /design/bio-digital, /design/trustflow, /design/custom-spaces, /design/coastal-cards, /design/intelligence-layer

---

## How to Continue
Paste the continuation prompt below into a fresh Claude Code session. It asks the owner to create each Lovable project with the starter prompt when that project's turn comes.

### Continuation prompt for Claude Code

````markdown
/comd_resume brisken

Run the Brisken website migration to Lovable (workstream p2-lovable-rebuild), one site at a time, starting at element 0. Dirk's order, reconfirmed 2027-01-02: migration is the priority, improvements come later. Every pass in this loop is 1:1 with the live site: no new look, no copy edits, no "while we're here" fixes. Note anything you would improve in the status file for the improvement pass instead.

Read first:
- `workspace/clients/brisken/status/p2-lovable-rebuild.md` (element table, brisken.com detail, per-site loop, definition of done). If PR #1877 is not merged yet, read it from branch `client/brisken/p2-lovable-migration-prompts`.
- `workspace/clients/brisken/OWNERSHIP-HANDOFF.md`, the rows for brisken.com, resources, the `/demo` lead capture and brisken.com DNS.
- `workspace/clients/brisken/website/vercel.json` (23 redirects, the onepilot host rewrite, security headers).
- Memories: `reference_lovable_merge_is_not_live`, `feedback_no_invasive_action_without_ask`, `feedback_no_unrequested_client_drafts`, `feedback_live_means_deployed_origin`, `project_brisken_onepilot_marketing`, `feedback_prompts_are_pasteable_text`, `feedback_label_prompt_target`, `feedback_talking_to_owner`.

## Where it stands (2027-01-02)

- Nothing is built yet. Element 0 (probes) is next. Target: all three sites live on Lovable by Fri 2027-02-12. That date counts as committed only once the owner's reply to Dirk is sent; whether it was is not recorded.
- Lovable access is in hand (owner, 2026-12-14). Build in Brisken's existing Lovable workspace, the one already serving brisklet, mbc-faq, tac-2025, token, articles, insights and sap-ai-brief on `185.158.133.1`.
- No Lovable MCP is connected (checked with `claude mcp list`), so `deploy_project` is not available and the owner presses Publish. Merging into a Lovable repo syncs the editor only; it never publishes.
- `vercel.json` holds 23 redirects: 20 permanent and 3 temporary (`/privacy`, `/privacy-policy`, `/privacy-statement`, to the privacy PDF). Two point cross-host at onepilot.brisken.com and three carry fragments (`/#mdh`, `/#bst`, `/#rag`).
- Known Lovable limits (docs, checked 2026-09-09): no redirect manager, and domain-level redirects are 302 only; no import of an existing repo; 10 MB per file; new projects are TanStack Start with server rendering.
- A design shortlist from 2027-01-02 is parked in `workspace/clients/brisken/context/design/` for the improvement pass. It is not used in this loop.

## Method: port, not prompt

The owner creates each project in Lovable with the starter prompt below and connects it to GitHub (account `011matthias` for the build; whether to disconnect or transfer the repos at handover is decided after probe e). If the owner says yes, you may do these clicks yourself in the browser instead. You then port the LIVE page into that project's repo: copy, CSS, scripts and assets carried exactly, pages as components whose text Lovable's inline editor can change. Lovable's two-way sync brings the push into the editor; the owner publishes. If element 0 shows that a push does not reach the editor on a TanStack Start project, stop and bring it to the owner before building anything else.

Clone each Lovable repo outside the monorepo, at `C:\Users\neuma_p1qrsic\Repo\lovable\<repo>`. Work on a branch, open a PR in that repo, and merge once your checks pass. That repo has no CI, so your checks are the gate: a clean `npm run build`, every inventoried route answering in the local preview, zero em-dashes in the ported text.

The live site is the source of truth, fetched now, not the repo copy; they have drifted before. Before each port, fetch every live route and asset and diff it against `workspace/clients/brisken/website/` or `resources-site/`. Port from live and record any drift in the status file.

## Queue, in order

0. **Probe project** (throwaway, `brisken-probe`). Ask the owner to create it with the starter prompt and connect GitHub, push a probe commit, and have the owner publish. Answer five questions, each with the command you ran and its output:
   a. A route that answers 301: TanStack Start `redirect` with `statusCode: 301`, or a server route returning a 301 `Response`. Check the current TanStack Start docs through Context7 first. `curl -sI` the published URL: expect `301` and the right `Location`, including a fragment target like `/#mdh`.
   b. A PDF pushed into `public/docs/`. Published, it answers `200` and its `Content-Length` equals the local file's byte size.
   c. A text change pushed to the repo shows up in the Lovable editor without a prompt.
   d. The owner changes that text with the inline editor and publishes; the change comes back into the repo.
   e. Disconnecting GitHub leaves the project and its code intact in Lovable. Run this last, on the probe only.
   If (a) fails, stop and put the fallback to the owner as a decision with your recommendation (for example client-side redirect pages at the legacy paths, which lose the permanent-move signal to search engines). Do not pick silently.
1. **onepilot.brisken.com**, project `onepilot`. Today it is `website/onepilot.html`, served at that host's root by the `vercel.json` host rewrite. Live title "OnePilot, the orbit of your working day", 144,532 bytes on 2026-12-19 (measure again). Carry `og-op.png`, the favicon, meta and OG tags, and the security headers where Lovable allows them. Keep any hero script or WebGL exactly as live.
2. **resources.brisken.com**, project `resources`. The index, the 10 deck pages, the 10 deck PDFs and the Rome one-pager, all at their current root paths, files byte-identical. `smart-trading-deck.html` is linked from nothing: confirm that on live and ask before dropping it (the default is to carry it).
3. **brisken.com + www**, project `brisken.com`. `/` and `/treasury` (the same document today), `/onepilot`, `/demo`; the five legal PDFs in `public/docs/`, byte-identical and never renamed; all 23 redirects with their current status codes; `og-tc.png`, `og-op.png`, `favicon.png`, `robots.txt`, `sitemap.xml`. Ask the owner two things before building: which Brisken mailbox receives demo requests (OWNERSHIP-HANDOFF plans tools@, UNVERIFIED that it exists), and whether `brisken.com/onepilot` stays a page here (1:1) or redirects to onepilot.brisken.com. Before the old form stops taking requests, export Neon's leads table to CSV into the gitignored `context/`.
4. **rome2026.brisken.com** is retired, not rebuilt. Hand Dirk the GoDaddy subdomain-forward steps only if the owner asks.
5. **Lead Desk** is outside this loop; it is scoped after brisken.com ships.

## Per site, every time

1. Inventory the live site: routes, status codes, byte sizes, every link and asset, forms, meta tags, response headers.
2. Port, build locally, push, have the owner publish.
3. Parity pass against the inventory: every route 200, every PDF's `Content-Length` equal to its local size, every redirect at its status and target, nav and footer links, copy identical to live, zero em-dashes, mobile width. Record Lighthouse; it does not block a 1:1 port.
4. A preview link for Dirk's sign-off. The owner sends it; you never draft that message unasked.
5. Cutover is a DNS change on brisken.com at GoDaddy: an A record to `185.158.133.1` plus the `_lovable` TXT for that hostname. It is invasive: each record change gets the owner's yes for that change, after a plain-language scope (what changes, who sees it, how to roll back by pointing the record back at Vercel, and that the M365, Zoho and expenses MX records are not touched). Nothing on Vercel or Neon is deleted in this loop; Vercel stays the rollback through a seven-day soak.
6. Verify cold, from a private browser with no session. Then update `status/p2-lovable-rebuild.md` (element state, measured numbers, drift found).

## Hard lines

- The expense reconciliation tool, its Lovable SPA and the Fly apps stay untouched.
- Mail, DNS, publishing and any write on Brisken's live accounts need the owner's yes for that action. Reading and fetching need nothing.
- Lovable prompts you write go to the owner as text in a four-backtick fence, labelled "Paste into Lovable:".
- Monorepo edits go on a `client/brisken/...` branch in a worktree off origin/main (other sessions share the main checkout), then PR, then merge on green.

## Starter prompt (the owner pastes it when creating each project)

```text
Create a minimal, empty website project. It is a container: the real pages will be pushed into it through the connected GitHub repository, so build as little as possible.

- One route, "/", showing only the word "Placeholder".
- No design work, no images, no extra component libraries.
- Do not enable Lovable Cloud or Supabase. No database, no authentication, no backend functions.
- No analytics, cookie banners or third-party scripts.

After this first build I will connect GitHub. From then on the code in the repository is the source of truth: do not regenerate, restyle or reorganise pages unless I ask for a specific change.
```

## SESSION LOOP (copy this whole section verbatim into every continuation prompt you write)

1. Measure YOUR session's context. `uv run tools/session_state.py --status` should resolve your own session; trust its `context=` only when its `session=` matches your session id (your transcript's file name under `~/.claude/projects/c--Users-neuma-p1qrsic-Repo-agentic-ops1/`). Otherwise read your own transcript's last assistant `usage` (input_tokens + cache_read_input_tokens + cache_creation_input_tokens), or use the per-session `[PRESSURE: ...]` advisory. Bands on the 1M window: moderate 300k, high 500k, critical 700k.
2. Measure before starting each element and after each publish or cutover. A port reads and diffs a large live page, so budget generously (an estimate, not measured: 100-150k for onepilot or resources, 200k or more for brisken.com, whose main page is 455 KB). Never start a step that would cross 500k; split an element at a clean boundary instead (inventory, port, parity pass, cutover).
3. At moderate: keep replies short, grep the live HTML or read targeted ranges instead of loading it whole, and do not re-read what is already in context.
4. When the next step will not fit, or context is at or past 500k: leave nothing uncommitted (commit and push the branch in the Lovable repo and in the monorepo; open the PR and say in its body what is unfinished). Never stop between a publish and its parity pass, or in the middle of a DNS cutover: finish and verify it first. Close browser sessions and clear `tools/bg_watch.py` entries.
5. Checkpoint: invoke the `/comd_checkpoint --mini` skill (never hand-roll it), with the ledger edits in a `docs/...` worktree off origin/main and `finalize --root <that worktree>`; leave sibling sessions' friction candidates alone; commit, push, PR, merge on green.
6. Write the next continuation prompt: first line `/comd_resume brisken`; where it stands (what shipped, with PR numbers, project names, published URLs and measured results; what is in flight; what waits on the owner or Dirk); the remaining queue in order; the Method, Per site, Hard lines and Starter prompt sections; then this SESSION LOOP verbatim. Deliver it in the reply inside a FOUR-backtick fence labelled "Continuation prompt for Claude Code:", with any Lovable prompt from this session labelled "Paste into Lovable:", and append the same text to the checkpoint file.
7. At critical (700k): stop right after step 4's commit and push, then do steps 5 and 6.
8. Every closing reply lists what is left, in queue order, then what waits on the owner or Dirk. When brisken.com has cut over and soaked and nothing is left in this queue, do not write another prompt: say the loop is done and list what shipped and what waits on the owner.
````

---

## Strategic Feedback

### What Worked Well This Session
- Capture-and-board for design comparison: one labelled board per round let the owner judge six designs at a glance instead of six links.

### Suggestions
- The top-5 round should have asked what Dirk likes before browsing; "minimal" arrived one round late and cost a second sweep.

### System Health
- Seven Brisken status files are past the 21-day stale line, including `p2-onepilot-site.md` (89 days), which the onepilot port will lean on. Autonomy: 1 human intervention (the interrupted checkpoint call).
