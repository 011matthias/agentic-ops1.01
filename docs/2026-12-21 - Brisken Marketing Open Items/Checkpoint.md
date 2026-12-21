# Checkpoint: Brisken Marketing Open Items

**Date:** 2026-12-21
**Status:** Read-only review done on 2026-12-09; most of its list has since moved (handover to Lovable, committed for Fri 2027-02-12)

---

## Summary
On 2026-12-09 the owner asked what was still open on Brisken marketing. The answer came from the p2 status files on origin/main, the 12-03 privacy checkpoint, the comms log and read-only Graph searches of both mailboxes. By 12-21 the hosting question has been answered and dated, Lovable access is in hand, and the remaining open item on direction is Dirk's reply to the 12-14 "what would you like next" mail.

---

## What Was Done This Session
### Review (2026-12-09)
1. Read every `status/p2-*.md` from origin/main (the checkout was 28 commits behind), the 12-03 privacy checkpoint's next steps and the comms log from 11-30 to 12-03.
2. Graph reads via `tools/brisken-mail-search.py`, all read-only. Matthias's mailbox since 12-03 (all 13 of 13 folders read) and Dirk's mailbox for subject "Privacy" since 12-03 showed the privacy thread closed on 12-03. Matthias's Sent Items since 09-19 hold nothing in the "Post Event Outreach" thread, so the Lead Desk sign-in fix mail (drafted 09-20) was never sent.
3. Gave the owner an 8-item list in three groups (do now, waits on Dirk, our housekeeping), with a recommendation to combine the hosting answer and the Lovable-sites finding in one mail.

### At checkpoint (2026-12-21)
1. Re-read the comms log, which had moved on since 12-09 (entries for 12-11, 12-14 and 12-19), plus PRs #1849, #1859 and #1860.
2. Corrected the comms log: its 12-14 entry still listed the privacy-link reply as open, but the 12-09 Graph read shows it closed on 12-03.

---

## Key Decisions Made
None by the owner in this session. The 12-09 recommendation was overtaken by what the owner did on 12-14: he sent two separate mails, left out the Lovable invite ask ("we have access to lovable") and left out the linkjar finding.

---

## What Did NOT Work (and why)
- **`MSYS_NO_PATHCONV=1 git -C /c/Users/...` in Git Bash:** blocked by the pattern rule `block-msys-noconv-git-c-posix-path`. With path conversion off, git.exe receives the POSIX path verbatim and cannot cd into it. Use `git -C "C:/Users/..."`.
- **`brisken-mail-search.py search --preview` in text mode:** prints only date, folder, sender and subject, with no preview. The 255-character previews arrive only with `--json`.

---

## Files Modified
| File | Action | Purpose |
|------|--------|---------|
| `workspace/clients/brisken/context/comms-log.md` | edited (gitignored) | correction note under the 12-14 entry: privacy item closed 12-03; linkjar/TLS finding still never told to Dirk |
| `docs/2026-12-21 - Brisken Marketing Open Items/Checkpoint.md` | created | this file |
| `docs/friction-register.md` | archived | `archive-register --days 14` per the size advisory |

---

## Current Status
- **Handover (top priority, set 12-19 by owner and Dirk):** brisken.com, onepilot.brisken.com and resources.brisken.com move into Brisken's Lovable workspace by Fri 2027-02-12. The Vercel copies are deleted afterwards. The expense tool, Lead Desk and One Assessment demo also move to Brisken. The plan lives in `status/p2-lovable-rebuild.md` (element 0 is no longer blocked, because access is in hand) and in `OWNERSHIP-HANDOFF.md`.
- **Marketing direction:** the 12-14 mail "Marketing and outreach: what would you like next?" has no reply yet. It replaced the re-send of the September Lead Desk packet, so the packet stays parked.
- **Privacy statement:** closed. v2.0 is live at `https://www.brisken.com/docs/brisken-privacy-statement.pdf`, and Dirk confirmed it to Juliano on 12-03.
- **Still never told to Dirk:** tac-2025, articles and insights (Nico's Lovable sites) link "Brisken Privacy Policy (lite)" on linkjar.to, and sap-ai-brief failed TLS. Both observations date from 12-03.
- **Dormant and unchanged, all waiting on Dirk:** publishing the outreach assets (since June), choosing which Overview deck is canonical (since July), and the Zoho rename Ortega to Dorta (UI only, because the CRM token is read-only).
- **Ops status line (pre):** brisken has no `platform` section in `infrastructure.yaml` ("unknown plan").

---

## Next Steps
1. Run element 0 of the Lovable rebuild: a throwaway project that probes a route-loader 301 and a PDF pushed into `public/` (expect 200 at the pushed byte size). Then rebuild onepilot.brisken.com, then resources.brisken.com, then brisken.com, toward 2027-02-12 (`status/p2-lovable-rebuild.md`).
2. Owner decision on the Fly route for the expense tool, Lead Desk and demo. The 12-19 comms log recommends a new org "brisken" with Dirk as admin and `fly apps move`.
3. While in Brisken's Lovable workspace, re-check and then repoint the linkjar "lite" privacy links on tac-2025, articles and insights, and check sap-ai-brief's TLS. Re-verify live first, because the finding is from 12-03.
4. Watch for Dirk's reply to the 12-14 marketing-direction mail before reopening outreach, decks or the Lead Desk packet.
5. Walk the stale status files: p2-lead-gen-general (97d), p2-outreach-engine (92d), p2-onepilot-site (77d), p2-rome (52d). Update each from live state or delete it. The hosting rows in p2-onepilot-site are superseded by the handover.
6. Add a `platform` section for brisken to `infrastructure.yaml` covering the Vercel, Fly and Lovable estate, so the handover has one inventory to tick off.

---

## Context for Next Session
### Files to Read First
- `workspace/clients/brisken/context/comms-log.md` (entries 12-11 to 12-19 plus the 12-21 correction note)
- `workspace/clients/brisken/status/p2-lovable-rebuild.md`
- `workspace/clients/brisken/OWNERSHIP-HANDOFF.md`

### Open Questions
- How does the Lead Desk move? The 12-19 mail says it "moves to Brisken"; `p2-lovable-rebuild.md` element 5 scopes a Lovable Cloud rebuild, while the Fly route would move the app as it is.
- Does the homepage "General Terms & Conditions" link stay on the MDH terms PDF, or switch to the Cloud Services GTC? That is Dirk's or Juliano's call, still open since 12-03.

### Working Notes
- Dirk files privacy mail in his own "Data Privacy" folder. A received-mail query finds it there; Sent copies need `--walk`.
- `brisken-mail-search.py --mailbox matthias --walk` is fast (13 folders). On Dirk's mailbox `--walk` is slow (1851 folders), so prefer the default one-query received search plus a `--subject` filter.

### Reference Materials
- `docs/2026-12-03 - Brisken Privacy Statement Live/Checkpoint.md`
- PRs #1849 (Lovable access), #1859 (handover first, target 2027-02-12), #1860 (one-assessment-demo joins the handover)

---

## How to Continue
`/comd_resume brisken`, then open `status/p2-lovable-rebuild.md` and start element 0. The probe project can be thrown away; nothing is published to a brisken.com hostname until a site passes its parity pass and Dirk signs off.

---

## Strategic Feedback

### What Worked Well This Session
- Reading the live mailboxes before presenting status files as current. It showed the privacy thread had closed on 12-03, and that the Lead Desk fix mail had never gone out, neither of which any status file said.

### Suggestions
- When a read-only review finds that canonical state is wrong, write the correction into the canonical file in the same turn. The 12-09 finding stayed in chat, so the 12-14 session carried an already-closed item forward into a new comms-log entry.

### System Health
- 7 of 11 Brisken status files are past the 21-day stale threshold, and four of them by 50 to 97 days. The SessionStart sweep flags them every session, but nothing drains them, so the flag has become background noise.
- Autonomy: 0 human interventions (fully autonomous session).
