---
project: upwork-independence
workstream: uwi-general
group: uwi
spec:
state: active
updated: 2026-12-07
---

# Upwork Independence (group general reference)

Shared context for the owned-acquisition program. Workstream state lives in the
u2-u7 files beside this one; this file holds pointers, the decisions taken, and
the weekly hours ledger. It is a roll-up, not a copy.

## Shared context (belongs to the program, not one workstream)

| Topic | Canonical source | Note |
|---|---|---|
| Committed strategy | `../context/monetization-strategy.md` | Floor, sequencing, decoupling math, u7 milestone parameters; owner rulings 2026-09-05 |
| Strategy verdicts | `docs/optimize/upwork-independence-{gtm-v1,gtm-v2,gtm-v2-confirm,leadgen-portfolio,pricing-tiers,portfolio-no-cold}/SUMMARY.md` | Dead ends + sensitivities machine-readable via `optimize_overview.py --prior-art upwork-independence` |
| Decision assets | `../gtm-plan.json`, `../acquisition-portfolio.json`, `../pricing-tiers.json` | Locked optimize assets; byte-stable outside runs |
| Two-routes framing | memory `project_upwork_independence_two_routes` | Route 1 local SMB / Route 2 B2B lead-gen; UWG §7 fence |
| ICP | `../context/icp.md` | Shared prerequisite for u2 (buyer-intent queries), u3 (recipes) |
| Accounts roster | `../infrastructure.yaml` | absent -> live as purchased |
| Prospect finder | `tools/local_site_scan.py` | Demo-first feeder (2026-11-19, owner choice after the Sellbird trial, which was not adopted): a town's businesses from OpenStreetMap, ranked dead/broken site first; `--lens automation` (2026-11-25, owner ask) ranks admin-heavy trades by manual back-office signals for the automation offer; output gitignored |

## Decisions taken (owner)

1. **Purchases: plan-only** (2026-07-22). u1 stops at a ready-to-purchase
   checklist; every purchase needs its own explicit approval.
2. **Capacity: ~14 h/wk from day one** (2026-07-22; the model's acquisition
   budget). Owner decides which client load gives way; the ledger below
   measures actuals. Planning basis since 2026-09-05: 5-7 h/wk with a
   send-gated ramp toward 14 (see the committed strategy); 14 stands as the
   destination.
3. **Referral: ledger + offer definition only** (2026-07-22). No outbound
   drafts until a separate go.
4. **Warm retainer conversion is OFF the table** (2026-07-28; re-landed here
   2026-09-05, previously recorded only in memory + an unmerged sweep
   commit). Brisken/Jochen are special agreements, Meji is hour-capped; new
   income runs through NEW clients only. Rate/cap terms INSIDE an existing
   hourly agreement are not fenced by this order.
5. **Committed strategy adopted** (2026-09-05, `../context/monetization-strategy.md`).
   Fork rulings: income floor EUR2,000 gross/mo by Nov 30; Meji = asset
   reading (kit + case-study raw material + instrument; its revenue never
   counts toward growth bands); defense-first concentration weeks 1-12 with
   exit trigger, settled mix retained as destination.
6. **Purchases approved per-item** (2026-09-05): Sales Nav seat ~EUR25/mo
   (spend starts at rebalance), AEO probe key, postal + card printing
   ~EUR20-40/mo. One polite-firm bonus re-raise to Gurmej approved (lifts
   do-not-chase once, sequenced after ask-1's reply). Everything else stays
   per-item.
7. **Local offer terms + demo channel** (2026-10-05, during the first
   Karlsruhe field session). Care EUR200/mo runs 12 months, then monthly
   cancellable. UnpauseAI is Kleinunternehmer: EUR1,225 / EUR200 are end
   prices, no VAT. Domain and content belong to the client; on cancellation
   the client gets an export. Repair of a compromised site (first case: a
   hacked architect homepage) is quoted as a fixed price after a short
   review, never on the spot. New demos are built as Lovable one-pagers
   (prompts + sourced facts in `workspace/projects/local-web/prospects/`).
   Conversation guide: `workspace/projects/local-web/GESPRAECHSLEITFADEN.md`.
8. **n8n is the platform; HERO channel opened** (2026-10-26). Make is not a
   growth route: no own Make account, no new clients onto Make, no Make
   partner program. Platform-partner reach runs through n8n. The HERO x n8n
   channel (publish the missing n8n node for HERO, WW as proof,
   HERO's partner doors) opens as u9.
9. **Local website builds retired for good** (2026-11-30). No website demos,
   no website builds; the local route sells automation only. Decision 7's
   website terms and the five Karlsruhe demo sites are history. The three
   website letters from the 2026-10-05 field session were delivered and got
   no reply; no follow-up. The scanner's website lens has no offer behind it.
10. **Local automation offer, price and terms** (2026-11-30, closes u9 D3).
    One workflow (e.g. a business's own PDF form as an online form that
    files itself) at EUR1,225 setup + EUR200/mo care, same terms as decision
    7 (care 12 months then monthly; Kleinunternehmer end prices). Runs in the
    client's own n8n; that hosting cost is extra and checked before the first
    quote. Any build is invoiced 50% on order, 50% at go-live; care is billed
    monthly from go-live. Law firms, tax advisers and vets (§ 203 StGB) need a
    signed confidentiality undertaking and a data-processing agreement before
    any paid build.
11. **Demo host: UnpauseAI-owned n8n on Fly** (2026-11-30, "if fly is among
    the cheaper options"). Checked 2026-11-30: Fly shared-cpu-1x 1GB in
    Frankfurt USD 7.73/mo plus a volume, against n8n Cloud Starter EUR20/mo
    billed annually. Demos run on sample data only; client builds never run
    on it.
12. **Channel: walk-in only, chosen by close probability, not distance**
    (2026-11-30). After the sourced UWG §7 risk picture (one advertising email
    is unlawful, BGH I ZR 218/07; per recipient about EUR170-570 in demand
    fees plus a EUR500-6,000 penalty promise; base rate unknown), the owner
    chose walk-ins with the demo on the phone over email and post. Prospects
    are ranked by how likely they are to buy, so the area may reach beyond
    Karlsruhe. Cold email stays retired.

## Cross-model reconciliation (do not re-litigate)

The operative acquisition plan is the **portfolio-no-cold mix** (run
2026-09-05, after the owner retired cold email: LinkedIn 0.3683, demo-first
0.2992, AEO 0.1778, referral 0.1547, cold-email 0.0 pinned). The retirement
is an owner order, priced by the model at ~1,149 kEUR vs the prior
leadgen-portfolio winner; re-adding the channel is the owner's call, never a
run's. gtm-v2-confirm's +35.62 kEUR referral keep is an artifact of the GTM
model's missing referral-supply constraint (its own SUMMARY says so); u4's
ledger probe is the validation, not a channel pivot. Demo-first is no longer
fill-only: with cold email gone it takes the freed hours (its ~144 EUR/h
marginal beats the 33 EUR/h reinvestment), reversing the leadgen-portfolio
drop verdict under the new constraint regime.

## Workstreams

u1 (cold-email infra plan: status file, purchase checklist, list + sequences)
deleted 2026-09-05 on owner order; git history holds the last version.

- `u2-aeo-content.md` — sprint-zero platform fixes + corpus + probe loop
- `u3-linkedin-outbound.md` — identity, recipes, cadences (seat GATED)
- `u4-referral-partnership.md` — partner ledger + offer (drafts GATED)
- `u5-delivery-kit.md` — meji pipeline -> `workspace/templates/leadgen-delivery/`
- `u6-offer-surface.md` — pricing/service pages from `pricing-tiers.json`
- `u7-subcontracting.md` — starts when u5 exists (kit = contractor runbook)
- `u9-hero-n8n-channel.md` — n8n node for HERO + templates + HERO partner listing
- `u10-local-automation-walkins.md` — demo host, prospect pool, demos, cards, walk-ins (parked 2026-12-07)

## Weekly acquisition-hours ledger (target ~14 h/wk)

| Week (Mon) | u1 | u2 | u3 | u4 | u5 | u6 | u7 | Total | Note |
|---|---|---|---|---|---|---|---|---|---|
| 2026-07-20 | ~1 | ~2.5 | — | ~1 | — | — | — | ~4.5 | scaffold 07-22 + week-1 batch 07-22 (u1 checklist, u2 backlog + 3 posts, u4 ledger); agent-session ESTIMATES, owner corrects |

## Sends ledger (counts only)

The strategy's KPI table. Names never go here (the repo is public): the
per-business rows (date, channel, demo link, follow-up date, outcome) live in
the gitignored `.scratch/uwi-prospects/ledger.csv` of the primary clone. A send
is one personalised pitch delivered to one named business.

| Week (Mon) | Offer | Sends | Follow-ups | Conversations | Meetings | Quotes | Wins | Note |
|---|---|---|---|---|---|---|---|---|
| 2026-10-05 | website | 3 | 0 | 0 | 0 | 0 | 0 | Field-session letters, delivered; no reply as of 2026-11-30 (owner) |
