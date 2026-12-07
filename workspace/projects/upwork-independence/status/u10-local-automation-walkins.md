---
project: upwork-independence
workstream: u10-local-automation-walkins
group: uwi
spec:
state: paused
updated: 2026-12-07
general_ref: status/uwi-general.md
---

# uwi / u10 — Local automation, walk-in demos

First paid local automation clients through walk-ins: each pick gets a demo of
its own form or intake running in n8n, shown on the phone at the counter, plus
a QR leave-behind card. Offer and channel are decisions 10-12 in
`uwi-general.md`. Prospect names never enter the repo: candidates, notes and
the per-business ledger live in the primary clone's gitignored
`.scratch/uwi-prospects/`; counts go into the sends ledger in `uwi-general.md`.

**Parked 2026-12-07** (owner filed it with the side-project ideas). Nothing
was shown, printed or handed out. The demo machine is stopped with autostart
off, so the links do not open until it is started again (see Demo host).
Resume: start the machine, then the owner reviews the five demos and decides
the #5 swap; cards and walk-ins follow.

## Elements

| Element | State | Status | Next action | Blocker | Detail |
|---|---|---|---|---|---|
| Demo host | stopped | https://unpauseai-demo.fly.dev, n8n 2.49.9, owner account set up, no execution data saved. Stopped 2026-12-07 on owner order while parked (volume, workflows and login kept; ~USD 0.15/mo) | On resume: `flyctl machine start 7844042a066938 -a unpauseai-demo`, or a deploy, which also restores autostart | parked | `../demo-n8n/README.md` |
| Prospect pool | done | 35 km scan 2026-11-30 (1,745 businesses); final 5 hand-verified and confirmed by the owner 2026-11-30. Re-read 2026-12-03: pick #5 already runs a trade-software maintenance configurator on its site, so a property manager from the reserves (four office roles open, no damage-report form) is proposed in its place | Owner decides the #5 swap | parked | `.scratch/uwi-prospects/automation/candidates-2026-11-30.md` |
| Demo builder | built | Spec-driven: form, result screen (customer confirmation + office preview), stateless PDF link; optional `checklist` turns ticked options into a derived list (2026-12-03, tax-document list); fictional example at `/form/beispiel` | — | — | `../demo-n8n/README.md` |
| Demos #1-#5 | owner-review | Five live 2026-12-03: three HVAC/SHK service or dispatch request forms, a tax adviser's income-tax document check (personal document list from the firm's own checklist PDF), a property manager's damage report. Each cold-driven at phone width (submit, result screen, PDF opened and parsed); the tax demo's worst case (all boxes) fits one PDF page | Owner reviews on the phone | parked | specs in `.scratch/uwi-prospects/automation/specs/` |
| QR leave-behind cards | not-started | One per business; printing approved per item | After each demo | demos | `workspace/projects/local-web/make_cards.py` |
| Walk-ins | not-started | Owner does them; ledger row per business, counts in `uwi-general.md` | — | demos + cards | — |

## Gates

- Every fact in a demo or card comes from the business's own site (B4).
- Law firms, tax advisers and vets (§ 203 StGB) need a signed confidentiality
  undertaking and a DPA before any paid build.
- Nothing is sent, printed, posted or bought without the owner's per-action yes.
