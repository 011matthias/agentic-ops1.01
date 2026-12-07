# Checkpoint: Meji Instantly Wind-down

**Date:** 2026-12-07
**Status:** Wind-down paused on our side; closing message drafted, NOT sent; nothing changed in Gurmej's Instantly by us

---

## Summary

Gurmej asked (11-08, 11-10) to cut his email bill: whether to cancel Instantly, a downgrade, removing every mailbox except Banter, and how to clean the database. We exported all 10,728 contacts. He then did the downgrade and the mailbox deletion himself, objected to the quoted 8 hours, and the owner decided to draw a line. The closing message is drafted and unsent, and no campaigns were deleted.

---

## What Was Done This Session

### Meji: grounding and export (11-11 to 11-12)
1. Read live Instantly state before answering: Hyper Growth $107, 10,728 contacts, 16 accounts, 12 campaigns (none active), renewal 2026-11-19 20:19Z. Billing has no API write path, so a downgrade can only be done in the UI.
2. Exported every contact to `workspace/clients/meji-media/context/Meji-Instantly-contacts-export-2026-11-11.xlsx`: one tab per campaign plus a Summary tab. Each tab's count was checked against analytics `leads_count`; the total of 10,728 matched exactly.
3. Drafted the reply to his four questions. The owner sent it 11-12 22:34, adding "Just letting you know: this will cost 8 hrs of work."

### Meji: after his pushback (11-13)
1. Read Instantly at 14:47Z, after his 14:11Z message. It was on Growth $47 and the downgrade had deleted nothing (10,728 contacts against a 1,000 cap). All 16 accounts were still listed, so his "deleted those mailboxes" most likely happened in Google Workspace.
2. Merged the owner's own draft with ours into a closing message. It cut the "no respect for the time I put in" paragraph and returned his access (Workspace temp admin, Instantly API key, Make seat).
3. Transcribed his 11-13 messages verbatim into the comms log.

### Meji: delete request (11-19)
1. The owner asked to remove "the old campaigns ... just the ones he wanted removed". The scope was worked out: 4 campaigns sent only from the dropped mailboxes, holding 3,018 contacts. The owner then asked whether doing nothing matters and what Gurmej had asked for. Answer: a partial delete leaves 7,710 contacts, still over the cap, and Gurmej never asked us to delete anything. Nothing was deleted.

### Checkpoint housekeeping (12-07)
1. Owner confirmed the closing message was NOT sent. Logged in the comms log.
2. Read Make A0-A3 via REST (the MCP needs re-auth): all four active, no edits since 2026-10-12. Brought `status/enquiry-automation.md` current.

---

## Key Decisions Made

### No charge, and the line is drawn
- **Choice:** The closing message charges nothing, hands back access and says why the 8 h estimate covered mostly the contacts. The owner holds it unsent.
- **Rationale:** He did 2 of the 3 jobs himself. Holding 8 h was not defensible. Arguing would cost more than the fee, and he can still leave public feedback on Upwork.

### Do not delete campaigns
- **Choice:** Leave his Instantly account as it is.
- **Rationale:** Nothing is sending and the $47 is the same either way. Getting under 1,000 means deleting nearly all campaigns, he has not asked for it, and he or anyone can do it when he restarts. The export already holds every contact.

---

## What Did NOT Work (and why)

- **Recommending deletion of the 4 dropped-mailbox campaigns (11-19):** I prepared B5 scope and recommended the deletion before asking whether deleting achieved anything. It would have left 7,710 contacts against a 1,000 cap, and Gurmej never asked for it. The owner stopped it twice: he rejected the read, then interrupted the confirmation question.
- **Make MCP `scenarios_list` (12-07):** the server needs re-authentication (`/mcp`). I used REST with `MAKE_API_TOKEN` instead.

---

## Files Modified

| File | Action | Purpose |
|------|--------|---------|
| `workspace/clients/meji-media/context/comms-log.md` (gitignored) | Edited | 11-10 and 11-13 entries: verbatim messages, live reads, unsent closing message, 11-19 no-delete decision |
| `workspace/clients/meji-media/context/Meji-Instantly-contacts-export-2026-11-11.xlsx` (gitignored) | Created 11-11 | Only full copy of the 10,728 contacts |
| `workspace/clients/meji-media/status/enquiry-automation.md` | Edited | Wind-down gate bullet; `updated: 2026-12-07` |

---

## Current Status

- **Gurmej's Instantly** (last read 11-13): Growth $47, 10,728 contacts against the 1,000 cap, 16 accounts listed, nothing sending. The paused November wave `da3b2966` still has 172 contacts waiting for touch 2, and he has never been told about it.
- **Make enquiry pipeline A0-A3:** live on his org (read 12-07). There has been no maintenance since the 10-30 stop.
- **Ops status:** no `platform` section in `infrastructure.yaml`.
- **Closing message:** drafted and unsent. If it is sent, the line "deleting the old campaigns gets you under 1,000" holds only if he deletes nearly all of them.

---

## Next Steps

1. The owner decides whether to send the closing message. The verbatim text is in the comms log's 2026-11-13 entry. If it goes, attach the export.
2. If it is sent: disable the local tasks `MejiReplySLA` and `MejiWeeklyReview` straight away. Then, once he has revoked access, delete his credentials from `context/.env` (Instantly, Apollo, Porkbun, Workspace admin, bookings mailbox, Make token, NeverBounce).
3. Check the July $589.60 bonus, which the comms-log frontmatter still marks as awaiting, before closing the client.
4. Re-authenticate the `make-meji-media` MCP (`/mcp`) if any Meji work resumes.

---

## Context for Next Session

### Files to Read First
- `workspace/clients/meji-media/context/comms-log.md` (2026-11-13 and 2026-11-10 entries, top of the dated log)
- `workspace/clients/meji-media/status/enquiry-automation.md`

### Open Questions
- Will the owner send the closing message, or let the engagement lapse silently?
- Does the `matthias@mejimedia.com` temp Super Admin still exist in his Workspace?

### Working Notes
- Instantly documents only that uploads are blocked over the cap. It is silent on resuming a paused campaign while over. Deleting a campaign deletes its leads, and the count refreshes 5-10 min later. Replies stay in Unibox (v2 note).
- Campaign senders: Banter reactivation `c83adc69` used banterexp ×3 plus mejiai ×3. The 4 campaigns that sent only from dropped mailboxes are `1f40cb36` (mejimedia.co, 983), `d5db8ea5` and `486e263f` (mejiai, 259 + 1,207) and `f9e61441` (mejixmas, 569).
- Read-only scripts are in the session scratchpad (`meji_instantly_read.py`, `meji_instantly_export.py`). They are not kept in the repo.

### Reference Materials
- https://help.instantly.ai/en/articles/7918680-uploaded-contacts-limits
- https://help.instantly.ai/en/articles/7917024-how-to-upgrade-downgrade-your-plan
- https://help.instantly.ai/en/articles/8797578-unibox-v2

---

## How to Continue

Run `/comd_resume meji-media`, then ask the owner one question: was the closing message sent? Everything else waits on that. Nothing invasive is pending.

---

## Strategic Feedback

### What Worked Well This Session
- Reading the live API before every answer turned a scare ("have we lost 9000 contacts?") into a one-line no, with numbers behind it. The 11-11 export is what made the downgrade harmless.

### Suggestions
- When the owner orders an invasive cleanup, first say what the action achieves against the stated goal: "this leaves 7,710, still over 1,000". Do that before preparing the B5 scope. The arithmetic was already in hand and should have led.

### System Health
- The session header was not output at the resume again. That is the sixth recurrence of the same skipped-gate row, and the Stop-event header check is still unbuilt.
- **Autonomy:** 2 human interventions (rejected read with "just the ones he wanted removed"; interrupted confirmation with "what happens if I don't do anything").
