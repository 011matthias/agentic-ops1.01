# Checkpoint: Splash Pitch and LinkedIn Presence Plan

**Date:** 2026-12-07
**Status:** Plan complete, parked as a side-project idea; nothing sent or published

---

## Summary

On 2026-11-09 a six-file plan was written: how to land Splash (German party-game app) as an automation client, and how to build the owner's LinkedIn/GitHub presence so that pitch lands. On 2026-12-07 the owner filed it with the side-project ideas instead of executing it.

---

## What Was Done This Session

### Intake (2026-11-09)

1. Read the repo before asking anything. The outbound case study (#1725/#1727), the uwi status/ICP files, the Brisken and Meji status files, the unpauseai-web About and /work pages, and the GitHub profile together answered the shareable-results question.
2. Four questions asked, and the owner's answers:
   - Brisken and Meji may both be named.
   - 2-3 h/week.
   - The approach to Splash is fully cold.
   - The plan lives outside the public repo.

### Research

1. A background subagent fact-checked the Splash claims and contact routes. Every figure is founder-stated:
   - 20M is downloads, not users.
   - Revenue was ~EUR7M in 13 months.
   - Splash House is produced by Leonine.
   - The Deichmann deal ran through BlackFly Media.
   - The app publisher is Cranberry Apps GmbH, a separate Berlin company.
   - The team works in Köln.
   - The "too big for the founder team" quote is ~14 months old.

### Plan files

Written to `C:\Users\neuma_p1qrsic\Documents\UnpauseAI\plan\`, outside the repo:

1. `00-strategy`: positioning and offers. The micro-influencer campaign pipeline leads, a numbers board across accounts comes second, and hallo@ inbox triage is a small entry option.
2. `01-splash-outreach`: channels in order (Founder Mode podcast route → pitch-free LinkedIn connect with Jeremy and Jason → DM or kontakt@), the n8n demo spec, a Loom outline, three German first messages and three follow-ups.
3. `02-linkedin-profile`: German headline, About and featured section, every claim sourced.
4. `03-content-plan`: 15 posts over 8 weeks, posts 1-4 written in full.
5. `04-online-presence`: GitHub profile README, pins, site changes and a Brisken case-study page draft.
6. `05-roadmap`: a week-by-week roadmap at ~20 h total.

### Repo

1. PR #1743 (merged 2026-11-09) set the u3 "Owned identity" row to planned.
2. This checkpoint sets it to parked.

### Memory (2026-12-07)

1. New section "Splash pitch + LinkedIn presence plan" in `project_monetization_loops_research.md`, the side-project ideas collection.
2. The index line in `MEMORY.md` updated to match.

---

## Key Decisions Made

### Plan stays outside the public repo

- **Choice:** `Documents\UnpauseAI\plan\` on this machine, no git.
- **Rationale:** It names Hannes and Jeremy and holds draft DMs to them. The repo is world-readable, including to Splash.

### Lead offer moved off the owner's examples

- **Choice:** Lead with the micro-influencer campaign pipeline and the numbers board. Drop Splash House coordination and clip cutting.
- **Rationale:** Partners already own both starting offers: Leonine produces Splash House and BlackFly Media brokers the deals. Splash's own volume is unowned (10+ accounts at 10-30+ videos/day; 1,000+ micro-influencers for Latin America, US planned), and it matches the Brisken/Meji proof.

### Pace and naming

- **Pace:** two posts/week, not three, because of the 2-3 h budget.
- **Naming:** posts name clients only in success stories; stories about what went wrong stay anonymous.
- **Platform:** new builds are pitched on n8n, per the 2026-10-26 n8n decision.

---

## What Did NOT Work (and why)

- **Python heredoc with triple quotes for the memory edit:** blocked by the heredoc hook ("nested triple quotes inside a heredoc"). Rewritten as a scratchpad `.py` file run with `python -I`.
- **`cd … && gh pr merge` in one command:** blocked by the `block-merge-chained-after-any-command` pattern rule. The no-auto-commit gate reads CI only once per command. Re-run as a standalone `gh pr merge -R`.

---

## Files Modified

| File | Action | Purpose |
|------|--------|---------|
| `Documents\UnpauseAI\plan\00-05*.md` (local, untracked) | created | the plan |
| `workspace/projects/upwork-independence/status/u3-linkedin-outbound.md` | edited (#1743, then this PR) | Owned identity: planned → parked |
| memory `project_monetization_loops_research.md`, `MEMORY.md` | edited | filed with the side-project ideas |

---

## Current Status

Parked. Nothing was sent to Splash and nothing was published.

- **Week-1 items are not applied.** As of 2026-12-07 the GitHub profile still has no name or bio and no profile README, and `agentic-dev1` is still PUBLIC.
- **The roadmap dates have lapsed.** It assumed a Mon 2026-11-09 start, with the message on Tue 2026-12-01.
- **Ops status:** upwork-independence has no `infrastructure.yaml` platform section and no comms log, because it is an internal project.

---

## Next Steps

1. If resumed: re-run the Splash fact check first (events, hires, any Splash House 4), then re-date `05-roadmap.md` from the restart week.
2. Before any contact: make `agentic-dev1` private. Its product is CREW Impostor, an impostor party game, which is Splash's own category ("Splash: Imposter Game"). If CREW stays a live product, decide whether to pitch Splash at all.
3. Independent of Splash, worth doing anyway:
   - Cut item 5 (WW work, contract § 7a) from the outbound case-study PDF.
   - Trace or cut the untraced figures on unpauseai.com/work ("24-48 hours to under 60 seconds", "15+ Zapier workflows", the n8n lead-scoring case).

---

## Context for Next Session

### Files to Read First

- `C:\Users\neuma_p1qrsic\Documents\UnpauseAI\plan\00-strategy.md` (offers, risks, facts table)
- `C:\Users\neuma_p1qrsic\Documents\UnpauseAI\plan\05-roadmap.md`
- memory `project_monetization_loops_research.md` § Splash pitch

### Open Questions

- Pilot price and the owner's weekly pilot hours (both [PLACEHOLDER] in 00/01).
- Does CREW Impostor stay a live product? This decides whether Splash is pitchable.
- Whose Fly.io account runs Lead Desk? The case-study page claims it runs "in Brisken's accounts" only if it does.

### Working Notes

- **Contact routes:** kontakt@splash-games.com is the company address. hallo@hannesundjeremy.de is the brand-deal inbox, so don't pitch there.
- **People:** Jeremy posts on LinkedIn. Jason Kravet is Founder's Associate and Splash House lead in Köln.
- **Hiring:** the Founder Mode episode (2025-12-19) has a chapter on hiring and how to contact them. Listen to it before choosing a channel.
- **Legal:** UWG §7 applies to the email channel, and the 2026-02-23 IT-Recht Kanzlei note applies to advertising DMs.

### Reference Materials

- Sources for the Splash facts:
  - DWDL, 2026-04-28 and 2026-10-26
  - Unicorn Bakery, 2026-05-29
  - Founder Mode, 2025-12-19
  - Leonine press release, 2026-07-22
  - Deichmann press release, 2026-10-08
  - splash-games.com/imprint
- Outbound case study: `workspace/projects/platform/upwork-agency/assets/outbound-case-study.html`

---

## How to Continue

Start from the memory section, then `00-strategy.md`. Re-verify the Splash facts before re-using any of them, then re-date the roadmap.

---

## Strategic Feedback

### What Worked Well This Session

- **Research before the offer-dependent files.** 02-04 were written while the fact check ran; 00/01/05 waited for it. That caught the main finding: the owner's own example offers already belonged to Leonine and BlackFly. Writing 00/01 first would have pitched work Splash already outsources.

### Suggestions

- A plan with dated steps for the owner should carry a "start date" variable, with weeks derived from it. Then parking and resuming costs one edit instead of a re-date pass.

### System Health

- The pattern rules fired correctly twice (heredoc, chained merge); both were fixed in one retry.
- The session header came after three read calls instead of as the first block. That is a recurring skipped-gate.
- Autonomy: 0 human interventions. The four-question intake was the brief's own requirement.
