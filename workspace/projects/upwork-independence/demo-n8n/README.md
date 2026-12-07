# Demo n8n (UnpauseAI-owned)

Deploy source for the n8n instance that hosts walk-in demos (uwi decision 11,
2026-11-30). Sample data only; every client build runs in the client's own
n8n, never here.

- **Live:** https://unpauseai-demo.fly.dev (Fly app `unpauseai-demo`, region
  `fra`, Fly account `matneumann07@gmail.com`)
- **Parked 2026-12-07:** machine `7844042a066938` stopped with autostart
  off, so the URL does not answer until it is started again:
  `flyctl machine start 7844042a066938 -a unpauseai-demo` (a deploy also
  restores autostart from `fly.toml`). Storage only while stopped.
- **Machine:** shared-cpu-1x 1GB, always on (USD 7.73/mo) + 1GB encrypted
  volume `n8n_data` at `/home/node/.n8n` (USD 0.15/mo), prices read
  2026-11-30 from fly.io/docs/about/pricing
- **Image:** `n8nio/n8n:2.49.9` (stable on 2026-11-30); bump the pin in
  `fly.toml`, never `latest`
- **Credentials:** local vault entry `n8n-demo-unpauseai` (owner login,
  public-API key `agent-demo-builds`, and the `N8N_ENCRYPTION_KEY`, which is
  also a Fly secret). No SMTP, so the vault is the only password recovery.
- **Privacy:** no execution data is saved (success, error, progress, manual);
  what a prospect types into a demo form is not kept.

## Deploy

From this folder in a clean checkout: `flyctl deploy --ha=false`. One
machine only, because the volume (SQLite) attaches to one machine.

## Building a demo

`uv run build_demo.py <spec.json>` creates or updates the workflow
`DEMO - <business>` and activates it: the business's form at `/form/<slug>`,
then a result screen with the confirmation the customer would get, a preview
of what the office receives, and a "PDF öffnen" button. The button calls
`/webhook/<slug>/pdf?d=...`, which rebuilds the office PDF from the link
itself, so nothing is stored. The PDF is written in plain JavaScript
(`pdfgen.js`, Helvetica, umlauts and the euro sign work), so the same
workflow runs in any client's n8n without add-ons.

Specs name real businesses and live in the primary clone's gitignored
`.scratch/uwi-prospects/automation/`; `example-spec.json` is a fictional
template (`DEMO - Beispielbetrieb Kältetechnik`, `/form/beispiel`). Every fact
in a real spec comes from the business's own site, with the URL under
`sources`.

An optional `checklist` in the spec maps ticked options to items (for example
the documents a tax client should bring); the result is one derived field that
the confirmation quotes as `{<title>}` and that appears in the office preview
and the PDF. `build_demo.py` rejects a checklist naming a field or option the
form does not have.

`uv run check_demo.py <form-url> <out-prefix> "Label=value" ...` drives a demo
cold at phone width (fresh browser, no cookies), submits it, opens the PDF
link and saves screenshots plus the PDF.

## Smoke test

Workflow `UTIL - Smoke Form` (kept active as a fixture) serves
https://unpauseai-demo.fly.dev/form/smoke-test: one field, German labels, the
"Demo, bitte keine echten Daten." line. It should render from a fresh
browser at phone width and show "Form Submitted" after sending.

From this laptop, IPv6 to every Fly host resets the TLS handshake (same for
`brisken-expense-recon`), so a headless browser here needs
`--host-resolver-rules=MAP unpauseai-demo.fly.dev 66.241.124.241`. Phones on
mobile data are unaffected; a phone on the same home line may hang.
