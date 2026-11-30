---
project: upwork-independence
workstream: u10-local-automation-walkins
group: uwi
spec:
state: active
updated: 2026-11-30
general_ref: status/uwi-general.md
---

# uwi / u10 — Local automation, walk-in demos

First paid local automation clients through walk-ins: each pick gets a demo of
its own form or intake running in n8n, shown on the phone at the counter, plus
a QR leave-behind card. Offer and channel are decisions 10-12 in
`uwi-general.md`. Prospect names never enter the repo: candidates, notes and
the per-business ledger live in the primary clone's gitignored
`.scratch/uwi-prospects/`; counts go into the sends ledger in `uwi-general.md`.

## Elements

| Element | State | Status | Next action | Blocker | Detail |
|---|---|---|---|---|---|
| Demo host | live | https://unpauseai-demo.fly.dev, n8n 2.49.9, owner account set up, no execution data saved; smoke form passed a cold phone-width drive 2026-11-30 | Bump the image pin when needed | — | `../demo-n8n/README.md` |
| Prospect pool | in-progress | 5 hand-verified candidates + 3 reserves from the 2026-11-30 Karlsruhe lists | Regional automation scan (35 km), hand-verify, owner confirms the final 5 | — | `.scratch/uwi-prospects/automation/` |
| Demo #1 (template) | not-started | Their own form as an n8n Form Trigger on sample data; result screen shows the office PDF and the customer confirmation | Build after the owner confirms the pick | final 5 | — |
| Demos #2-#5 | not-started | Same shape as #1 | After owner review of #1 | demo #1 | — |
| QR leave-behind cards | not-started | One per business; printing approved per item | After each demo | demos | `workspace/projects/local-web/make_cards.py` |
| Walk-ins | not-started | Owner does them; ledger row per business, counts in `uwi-general.md` | — | demos + cards | — |

## Gates

- Every fact in a demo or card comes from the business's own site (B4).
- Law firms, tax advisers and vets (§ 203 StGB) need a signed confidentiality
  undertaking and a DPA before any paid build.
- Nothing is sent, printed, posted or bought without the owner's per-action yes.
