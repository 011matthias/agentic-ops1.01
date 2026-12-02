# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx"]
# ///
"""Build or update one walk-in demo on the UnpauseAI demo n8n from a spec file.

Usage: uv run build_demo.py <spec.json> [--dry-run]

The spec names a real business, so it lives in the primary clone's gitignored
.scratch/uwi-prospects/automation/, never in this repo. Shape:

  {"slug": "url-safe-name", "business": "Name as in the Impressum",
   "color": "#1f4a7d", "formTitle": "...", "formDescription": "...",
   "docTitle": "Störungsmeldung", "fileName": "Stoerungsmeldung_{Name}_{date}",
   "letterhead": ["Street, ZIP Town", "Tel ..."],
   "confirmation": "Guten Tag {Name}, ...",
   "fields": [{"label": "Name", "type": "text", "required": true, "placeholder": "..."},
              {"label": "Art", "type": "dropdown", "options": ["A", "B"]}],
   "sources": {"letterhead": "https://.../impressum"}}

Optional "checklist": {"title": "Unterlagenliste", "always": ["..."],
  "from": {"<field label>": {"<option>": ["item", ...]}}} turns ticked options into
one derived list field; quote it in the confirmation as {Unterlagenliste}.

Field types: text, textarea, email, number, date, dropdown, radio, checkbox.
Prefer radio over dropdown: n8n shows an English "Select an option" on dropdowns.
{Label} in confirmation/fileName is replaced by that field's value, {date} by
the submission date. The demo serves /form/<slug>; its PDF link /webhook/<slug>/pdf.
Credentials: vault entry n8n-demo-unpauseai (field api_key), read with
`vault.py field`, so the vault must be remembered on this PC.
"""

import json
import pathlib
import re
import subprocess
import sys
import uuid

import httpx

BASE = "https://unpauseai-demo.fly.dev"
HERE = pathlib.Path(__file__).resolve().parent
TYPES = {"text", "textarea", "email", "number", "date", "dropdown", "radio", "checkbox"}
REQUIRED = ("slug", "business", "color", "formTitle", "docTitle", "confirmation", "fields")


def load_spec(path: str) -> dict:
    spec = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if not spec.get(k)]
    if missing:
        sys.exit(f"spec missing: {', '.join(missing)}")
    if not re.fullmatch(r"[a-z0-9-]+", spec["slug"]):
        sys.exit("slug must be lowercase letters, digits and dashes")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", spec["color"]):
        sys.exit("color must be #rrggbb")
    for f in spec["fields"]:
        if f.get("type", "text") not in TYPES:
            sys.exit(f"field {f.get('label')!r}: unknown type {f.get('type')!r}")
    check = spec.get("checklist")
    if check:
        options = {f["label"]: set(f.get("options", [])) for f in spec["fields"]}
        if not check.get("title"):
            sys.exit("checklist needs a title")
        for field, mapping in check.get("from", {}).items():
            if field not in options:
                sys.exit(f"checklist: no field {field!r}")
            unknown = set(mapping) - options[field]
            if unknown:
                sys.exit(f"checklist: {field!r} has no option(s) {sorted(unknown)}")
    return spec


def form_field(f: dict) -> dict:
    out = {"fieldLabel": f["label"]}
    t = f.get("type", "text")
    if t != "text":
        out["fieldType"] = t
    if f.get("required"):
        out["requiredField"] = True
    if f.get("placeholder"):
        out["placeholder"] = f["placeholder"]
    if t in ("dropdown", "radio", "checkbox"):
        out["fieldOptions"] = {"values": [{"option": o} for o in f["options"]]}
    return out


def workflow(spec: dict) -> dict:
    cfg = {k: spec.get(k) for k in ("slug", "business", "color", "docTitle", "fileName", "letterhead", "confirmation", "checklist")}
    head = f"const CFG = {json.dumps(cfg, ensure_ascii=False)};\n"
    result_js = head + (HERE / "demo_result.js").read_text(encoding="utf-8")
    pdf_js = (HERE / "pdfgen.js").read_text(encoding="utf-8") + "\n" + head + (HERE / "demo_pdf.js").read_text(encoding="utf-8")
    c = spec["color"]
    css = f":root {{ --color-submit-btn-bg: {c}; --color-required: {c}; --color-html-link: {c}; --color-focus-border: {c}; }}"
    slug = spec["slug"]

    def link(a: str, b: str) -> dict:
        return {a: {"main": [[{"node": b, "type": "main", "index": 0}]]}}

    return {
        "name": f"DEMO - {spec['business']}",
        "settings": {"executionOrder": "v1"},
        "nodes": [
            {"name": "Formular", "type": "n8n-nodes-base.formTrigger", "typeVersion": 2.6, "position": [0, 0],
             "webhookId": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{slug}/form")),
             "parameters": {"formTitle": spec["formTitle"], "formDescription": spec.get("formDescription", ""),
                            "formFields": {"values": [form_field(f) for f in spec["fields"]]},
                            "options": {"path": slug, "appendAttribution": False,
                                        "buttonLabel": spec.get("buttonLabel", "Absenden"), "customCss": css}}},
            {"name": "Ergebnis bauen", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [220, 0],
             "parameters": {"jsCode": result_js}},
            {"name": "Ergebnis", "type": "n8n-nodes-base.form", "typeVersion": 2.5, "position": [440, 0],
             "webhookId": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{slug}/result")),
             "parameters": {"operation": "completion", "respondWith": "showText", "responseText": "={{ $json.html }}"}},
            {"name": "PDF-Link", "type": "n8n-nodes-base.webhook", "typeVersion": 2.2, "position": [0, 240],
             "webhookId": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{slug}/pdf")),
             "parameters": {"httpMethod": "GET", "path": f"{slug}/pdf", "responseMode": "responseNode", "options": {}}},
            {"name": "PDF erzeugen", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [220, 240],
             "parameters": {"jsCode": pdf_js}},
            {"name": "PDF senden", "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.5, "position": [440, 240],
             "parameters": {"respondWith": "binary", "options": {"responseHeaders": {"entries": [
                 {"name": "Content-Disposition", "value": "={{ 'inline; filename=\"' + $json.fileName + '\"' }}"}]}}}},
        ],
        "connections": {**link("Formular", "Ergebnis bauen"), **link("Ergebnis bauen", "Ergebnis"),
                        **link("PDF-Link", "PDF erzeugen"), **link("PDF erzeugen", "PDF senden")},
    }


def api_key() -> str:
    # The vault is encrypted and synced; `vault.py field` opens it with the key
    # remembered on this PC and prints only the value, captured here.
    r = subprocess.run(["uv", "run", "-q", str(pathlib.Path.home() / "vault.py"), "field",
                        "n8n-demo-unpauseai", "api_key"], capture_output=True, text=True)
    if r.returncode or not r.stdout:
        sys.exit(f"vault: {r.stderr.strip() or 'empty api_key'}")
    return r.stdout


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    spec = load_spec(args[0])
    wf = workflow(spec)
    if "--dry-run" in sys.argv:
        print(json.dumps(wf, ensure_ascii=False, indent=1)[:3000])
        return
    api = httpx.Client(base_url=BASE + "/api/v1", headers={"X-N8N-API-KEY": api_key()}, timeout=60)
    existing = [w for w in api.get("/workflows", params={"limit": 250}).json()["data"] if w["name"] == wf["name"]]
    if existing:
        wid = existing[0]["id"]
        api.post(f"/workflows/{wid}/deactivate")
        r = api.put(f"/workflows/{wid}", json=wf)
    else:
        r = api.post("/workflows", json=wf)
        wid = r.json().get("id")
    if r.status_code >= 300:
        sys.exit(f"save failed: {r.status_code} {r.text[:300]}")
    r = api.post(f"/workflows/{wid}/activate")
    if r.status_code >= 300:
        sys.exit(f"activate failed: {r.status_code} {r.text[:300]}")
    print(f"{'updated' if existing else 'created'} {wf['name']} (id {wid}), active")
    print(f"form: {BASE}/form/{spec['slug']}")


if __name__ == "__main__":
    main()
