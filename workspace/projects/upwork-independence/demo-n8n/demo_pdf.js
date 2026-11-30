// Rebuilds the office PDF from the link (?d=...), so nothing is stored.
// build_demo.py prepends pdfgen.js and `const CFG = {...};`.
const q = $input.first().json.query || {};
let data = null;
try { data = JSON.parse(Buffer.from(String(q.d || ''), 'base64url').toString('utf8')); } catch (e) { data = null; }
const fields = (data && data.f) || { Hinweis: 'Link unvollständig, bitte das Formular neu absenden.' };
const when = data && data.t ? new Date(data.t) : new Date();
const parts = Object.fromEntries(new Intl.DateTimeFormat('de-DE', {
  timeZone: 'Europe/Berlin', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
}).formatToParts(when).map((x) => [x.type, x.value]));
const stamp = `${parts.day}.${parts.month}.${parts.year}, ${parts.hour}:${parts.minute} Uhr`;
const ref = `D-${parts.year.slice(2)}${parts.month}${parts.day}-${parts.hour}${parts.minute}`;
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const grey = [0.42, 0.42, 0.45];

const p = new Page();
p.watermark('DEMO');
p.rect(0, PH - 64, PW, 64, hex(CFG.color));
p.text(40, PH - 40, CFG.business, 17, true, [1, 1, 1]);
let y = PH - 84;
for (const l of CFG.letterhead || []) { p.text(40, y, l, 8.5, false, grey); y -= 11; }
y -= 18;
p.text(40, y, CFG.docTitle, 16, true); y -= 20;
p.text(40, y, `Eingegangen über das Online-Formular am ${stamp}`, 9, false, grey);
p.text(PW - 140, y, `Vorgang ${ref}`, 9, true, grey); y -= 22;
p.line(40, y + 8, PW - 40, y + 8, [0.8, 0.8, 0.8]);
for (const [k, v] of Object.entries(fields)) {
  if (v === '' || v == null) continue;
  if (y < 90) break;
  p.text(40, y - 4, String(k), 9, true, [0.3, 0.3, 0.3]);
  y = p.para(200, y - 4, String(v), 10, 350);
  y -= 6; p.line(40, y + 4, PW - 40, y + 4, [0.88, 0.88, 0.88]); y -= 8;
}
p.text(40, 40, 'Demo von UnpauseAI, erstellt aus dem Online-Formular. Keine echten Daten.', 7.5, false, grey);

const ascii = (s) => String(s).replace(/Ä/g, 'Ae').replace(/Ö/g, 'Oe').replace(/Ü/g, 'Ue').replace(/ä/g, 'ae')
  .replace(/ö/g, 'oe').replace(/ü/g, 'ue').replace(/ß/g, 'ss').replace(/[^A-Za-z0-9_-]+/g, '-').replace(/-*_-*/g, '_').replace(/-+/g, '-').replace(/^[-_]|[-_]$/g, '');
const name = String(CFG.fileName || CFG.docTitle).replace(/\{([^}]+)\}/g, (_, k) => (k === 'date' ? `${parts.year}-${parts.month}-${parts.day}` : (fields[k] || '')));
const fileName = (ascii(name) || 'Demo') + '.pdf';
const buf = buildPdf([p], `${CFG.docTitle} ${ref}`);
return [{ json: { fileName }, binary: { data: { data: buf.toString('base64'), mimeType: 'application/pdf', fileName, fileExtension: 'pdf' } } }];
