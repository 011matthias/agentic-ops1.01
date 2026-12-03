# Checkpoint: Brisken Privacy Statement Live

**Date:** 2026-12-03
**Status:** Shipped and live-verified; the replies to Juliano and Dirk are not sent yet

---

## Summary

Juliano (compliance) and Dirk asked for brisken.com to link the approved Privacy Statement P09-A v2.0 before today's audit. It is now live on brisken.com, www, onepilot.brisken.com and /demo, and every older privacy URL redirects to it. The hour is logged in the December book.

---

## What Was Done This Session

### Privacy statement on the Vercel site (`brisken-onepilot`)
1. Read the thread "Update website: approved Brisken Privacy Statement" over Graph (app-only, read-only). The requests: Juliano on 12-01, Dirk on 12-02, and Dirk's "audit is today" on 12-03.
2. Byte-copied Juliano's attachment to `website/docs/brisken-privacy-statement.pdf`, a stable, unversioned path (md5 0016d7fc601fa93dbb8f102eb771acc9, 157,348 B). Deleted the 2018 and 2021 statements.
3. Footer links on `treasury.html` (homepage), `onepilot.html` and `demo.html` now point at the new path. The demo form note also names the statement. Each page's "Last updated" line is now 2026-12-03.
4. In `vercel.json`, four legacy URLs (the Wix `_files/ugd`, `/assets/pdfs/...20211101.pdf`, and the old `-2018`/`-2021` paths) now 308 to the new file. Three aliases (`/privacy`, `/privacy-policy`, `/privacy-statement`) now 307 to it.
5. PR #1822 went green and merged at 12:30. Deployed `vercel deploy --prod` on the owner's explicit order (dpl_AJqW3kdypyTN31forSzQKeoumhUu). Verified live:
   - the new link is present and the 2021 link is gone on all four hosts/pages;
   - the PDF returns 200 and its md5 matches;
   - the legacy URLs return 308 and the aliases 307.
6. Updated `status/p2-lovable-rebuild.md` (legal-PDF list) and `OWNERSHIP-HANDOFF.md` step 11 so the Lovable rebuild carries the stable path. Logged the thread in `context/comms-log.md`.

### Hours
7. Logged 2026-12-03 12:00-13:00 (1.0h, EUR 14.00) on the Lead Generation tab of `hours-tracker-2026-12-december.xlsx`. The Excel tie-out passed: K3 = by-week sum = 1.00h.

---

## Key Decisions Made

### Stable path, not a versioned filename
- **Choice:** `/docs/brisken-privacy-statement.pdf` with no version in the name.
- **Rationale:** a future approved version replaces the file and no page or redirect changes.

### Deploy the repo tree as-is
- **Choice:** deployed `main` rather than a cherry-picked change.
- **Rationale:** the repo was ahead of live only by #551 and #1568, both cosmetic and already reviewed, so nothing regressed.

### Hours on the Lead Generation tab
- **Choice:** the hour goes on the Lead Generation tab.
- **Rationale:** the website belongs to the lead-generation group (p2 Lovable rebuild). The block is widened from the 12:21-12:39 transcript span to 12:00-13:00 per the hours rule. It contains the 12:28 commit and the 12:30 merge stamp.

---

## What Did NOT Work (and why)
- **First `vercel deploy --prod` call:** the auto-mode classifier denied it as a destructive action. Not worked around; asked via AskUserQuestion and reran on "Deploy now".
- **curl redirect check from Git Bash without `MSYS_NO_PATHCONV=1`:** MSYS rewrote the `-w` label strings that began with `/`. The URLs were unaffected, so the status codes stand, but the labels read as Windows paths.
- **`/comd_brisken-hours` context block (`log-brisken-hours.py --status`):** crashed with "hours-tracker-2026-11-november.xlsx: no sheet carries table(s) ['LeadGenLog']". The November book carries only the expense-recon tab. It resolved itself once a sibling session created the December book (16:28) with both tabs.

---

## Files Modified
| File | Action | Purpose |
|------|--------|---------|
| `workspace/clients/brisken/website/docs/brisken-privacy-statement.pdf` | added | approved v2.0 at a stable path |
| `workspace/clients/brisken/website/docs/brisken-privacy-statement-2018.pdf`, `-2021.pdf` | deleted | superseded statements |
| `workspace/clients/brisken/website/{treasury,onepilot,demo}.html` | edited | footer / form-note links, Last updated |
| `workspace/clients/brisken/website/vercel.json` | edited | 308 legacy URLs + 307 aliases to the new file |
| `workspace/clients/brisken/status/p2-lovable-rebuild.md` | edited | legal-PDF list for the rebuild |
| `workspace/clients/brisken/OWNERSHIP-HANDOFF.md` | edited | step 11 file list |
| `workspace/clients/brisken/context/comms-log.md` | edited (gitignored) | thread entry, open items |
| `workspace/hours-tracker/hours-tracker-2026-12-december.xlsx` | edited (gitignored) | 1.0h Lead Generation row |

---

## Current Status

brisken.com, www, onepilot.brisken.com and /demo all link the approved statement, and no superseded statement is reachable. Juliano asked to be told when it is live so he can check; he has not been told yet. Dirk's second question ("Did you ever hand over the website? Where is it running? How do we have access to it?") is unanswered.

Ops status: platform unknown plan, not assessed (no `platform` section for this client). Comms log current (0 days).

---

## Next Steps
1. Reply in the thread, on the owner's word only (a gated Graph send, by id). Juliano gets the live link `https://www.brisken.com/docs/brisken-privacy-statement.pdf`. Dirk gets the hosting answer: Vercel project `brisken-onepilot` on Matthias's personal Vercel team, deployed by CLI, never handed over. The handover path is the Lovable rebuild, blocked on Dirk naming Brisken's Lovable account and inviting matthias.silva@.
2. Tell whoever holds Nico's Lovable workspace that tac-2025, articles and insights link "Brisken Privacy Policy (lite)" on linkjar.to, and that those links need repointing. sap-ai-brief fails TLS.
3. Walk the stale status files `pre` flagged: p1-recon-loop-prompt (79d), p2-lead-gen-general (79d), p2-outreach-engine (74d), p2-onepilot-site (59d), p2-rome (34d). Update each from live state or delete it; do not just bump the dates.

---

## Context for Next Session
### Files to Read First
- `workspace/clients/brisken/context/comms-log.md` (2026-12-01 to 12-03 entry, open items)
- `workspace/clients/brisken/status/p2-lovable-rebuild.md`

### Open Questions
- Does a later approved version than P09-A v2.0 exist? Juliano's mail assumed none; nobody has confirmed it.
- The homepage "General Terms & Conditions" link opens the MDH terms PDF, not the Cloud Services GTC. It was left unchanged; it is Dirk's or Juliano's call.

### Working Notes
- Deploy path: `vercel deploy --prod` from `workspace/clients/brisken/website/` (linked via `.vercel/project.json`). It is gated (B6 Band 3) and needs the owner's order each time.
- The November hours book lacks the Lead Generation tab, so `log-brisken-hours.py --status --file …november.xlsx` still crashes. November had no lead-gen work, so nothing is missing from the books.

### Reference Materials
- PR #1822; deploy dpl_AJqW3kdypyTN31forSzQKeoumhUu
- Live: https://www.brisken.com/docs/brisken-privacy-statement.pdf

---

## How to Continue
`/comd_resume brisken`, then ask the owner whether to send the two replies. Draft only on that ask, then apply the send-by-id guard.

---

## Strategic Feedback

### What Worked Well This Session
- Diffing the live site against the repo before deploying turned "deploy the tree" from a guess into a known two-PR delta.
- Redirecting every old privacy URL instead of only swapping the footer link means the audit cannot land on the 2021 statement by any path, including Nico's dead `/privacy-policy` link.

### Suggestions
- `log-brisken-hours.py --status` should report a missing required tab and still print the tabs it found, instead of exiting. The crash took six tool calls to diagnose on a 1-hour log.

### System Health
- Session header came at the end, not first; the register has carried this row repeatedly since 10-21. The Stop-event header check deferred since 2026-10-29 is still the structural fix.
- Autonomy: 1 human intervention (the deploy order at the Band-3 floor, required by design).
