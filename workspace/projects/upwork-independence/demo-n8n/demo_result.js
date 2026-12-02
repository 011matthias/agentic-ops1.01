// Result screen after a demo form is sent: what the customer would get, what
// the office would receive, and a link that rebuilds the office PDF.
// build_demo.py prepends `const CFG = {...};`. Nothing is stored or mailed.
const d = $input.first().json;
const skip = new Set(['submittedAt', 'formMode']);
const show = (v) => (Array.isArray(v) ? v.join(', ') : String(v ?? ''));
const fields = Object.fromEntries(Object.entries(d).filter(([k]) => !skip.has(k)).map(([k, v]) => [k, show(v)]));
// Optional checklist: every ticked option adds its items to one derived field
// (e.g. the documents a tax client should bring), which the confirmation can
// quote as {title} and which lands in the office preview and the PDF.
if (CFG.checklist) {
  const c = CFG.checklist;
  const items = [...(c.always || [])];
  for (const [field, map] of Object.entries(c.from || {})) {
    const v = d[field];
    const picked = Array.isArray(v) ? v : (v == null || v === '' ? [] : [String(v)]);
    for (const opt of picked) for (const it of map[opt] || []) if (!items.includes(it)) items.push(it);
  }
  fields[c.title] = items.map((x) => '- ' + x).join('\n');
}
const payload = Buffer.from(JSON.stringify({ f: fields, t: d.submittedAt })).toString('base64url');
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fill = (t) => String(t ?? '').replace(/\{([^}]+)\}/g, (_, k) => fields[k] ?? '');
const card = 'background:#fff;border:1px solid #dbdfe7;border-radius:8px;padding:14px;margin:0 0 16px';
const small = 'font-size:12px;color:#7e8186;margin:0 0 6px';
const rows = Object.entries(fields)
  .filter(([, v]) => v !== '')
  .map(([k, v]) => `<tr><td style="padding:5px 8px 5px 0;color:#555;font-weight:600;vertical-align:top;width:38%">${esc(k)}</td><td style="padding:5px 0">${esc(v).replace(/\n/g, '<br>')}</td></tr>`)
  .join('');
const html = `<div style="font-family:system-ui,-apple-system,sans-serif;max-width:520px;margin:0 auto;padding:0 16px;box-sizing:border-box;text-align:left;color:#222;font-size:14px;line-height:1.45">
<div style="${card}"><p style="${small}">Bestätigung an den Kunden (per E-Mail)</p><p style="margin:0">${esc(fill(CFG.confirmation)).replace(/\n/g, '<br>')}</p></div>
<p style="${small}">So kommt es bei ${esc(CFG.business)} an</p>
<div style="${card};border-top:4px solid ${CFG.color}"><p style="margin:0 0 8px;font-weight:700">${esc(CFG.docTitle)}</p><table style="width:100%;border-collapse:collapse">${rows}</table></div>
<p style="margin:0 0 12px"><a href="/webhook/${CFG.slug}/pdf?d=${payload}" style="display:inline-block;background:${CFG.color};color:#fff;padding:12px 18px;border-radius:8px;text-decoration:none;font-weight:600">PDF öffnen</a></p>
<p style="${small}">Demo von UnpauseAI. Nichts wird gespeichert oder verschickt.</p></div>`;
return [{ json: { html } }];
