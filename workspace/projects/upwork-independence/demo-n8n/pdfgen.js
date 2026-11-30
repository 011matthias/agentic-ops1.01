// Minimal PDF writer for n8n Code nodes: no libraries, so it runs in any n8n.
// A4, Helvetica + Helvetica-Bold (WinAnsi, so German umlauts and the euro sign work).
const PW = 595.28, PH = 841.89;
const WIN = { '€': 0x80, '‚': 0x82, '„': 0x84, '…': 0x85, '‘': 0x91, '’': 0x92, '“': 0x93, '”': 0x94, '•': 0x95, '–': 0x96, '—': 0x97 };
function enc(s) {
  let o = '';
  for (const ch of String(s ?? '')) {
    let c = WIN[ch] ?? ch.codePointAt(0);
    if (c > 255) c = 0x3f;
    const b = String.fromCharCode(c);
    o += (b === '(' || b === ')' || b === '\\') ? '\\' + b : b;
  }
  return o;
}
const f = (n) => Number(n).toFixed(2);
const col = (rgb) => rgb.map((v) => f(v)).join(' ');
function textWidth(s, size, bold) { return String(s ?? '').length * size * (bold ? 0.56 : 0.51); }
class Page {
  constructor() { this.ops = []; }
  text(x, y, s, size = 10, bold = false, rgb = [0, 0, 0]) {
    this.ops.push(`${col(rgb)} rg BT /${bold ? 'F2' : 'F1'} ${size} Tf ${f(x)} ${f(y)} Td (${enc(s)}) Tj ET`);
  }
  rect(x, y, w, h, rgb) { this.ops.push(`${col(rgb)} rg ${f(x)} ${f(y)} ${f(w)} ${f(h)} re f`); }
  box(x, y, w, h, rgb = [0.7, 0.7, 0.7], lw = 0.6) { this.ops.push(`${col(rgb)} RG ${lw} w ${f(x)} ${f(y)} ${f(w)} ${f(h)} re S`); }
  line(x1, y1, x2, y2, rgb = [0.7, 0.7, 0.7], lw = 0.6) { this.ops.push(`${col(rgb)} RG ${lw} w ${f(x1)} ${f(y1)} m ${f(x2)} ${f(y2)} l S`); }
  watermark(s = 'DEMO') {
    this.ops.push(`0.93 0.93 0.93 rg BT /F2 110 Tf 0.766 0.643 -0.643 0.766 150 230 Tm (${enc(s)}) Tj ET`);
  }
  // Word-wrapped paragraph; returns the y below the last line.
  para(x, y, s, size, maxW, bold = false, rgb = [0, 0, 0], lead = 1.35) {
    for (const raw of String(s ?? '').split('\n')) {
      let line = '';
      for (const word of raw.split(/\s+/)) {
        const t = line ? line + ' ' + word : word;
        if (line && textWidth(t, size, bold) > maxW) { this.text(x, y, line, size, bold, rgb); y -= size * lead; line = word; }
        else line = t;
      }
      this.text(x, y, line, size, bold, rgb); y -= size * lead;
    }
    return y;
  }
}
function buildPdf(pages, title) {
  const objs = [];
  const add = (s) => { objs.push(s); return objs.length; };
  add('<< /Type /Catalog /Pages 2 0 R >>');
  const pagesIdx = add(null);
  const f1 = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>');
  const f2 = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>');
  const info = add(`<< /Title (${enc(title)}) /Producer (UnpauseAI Demo) >>`);
  const kids = [];
  for (const p of pages) {
    const content = p.ops.join('\n');
    const c = add(`<< /Length ${Buffer.byteLength(content, 'latin1')} >>\nstream\n${content}\nendstream`);
    const pg = add(`<< /Type /Page /Parent ${pagesIdx} 0 R /MediaBox [0 0 ${PW} ${PH}] /Resources << /Font << /F1 ${f1} 0 R /F2 ${f2} 0 R >> >> /Contents ${c} 0 R >>`);
    kids.push(`${pg} 0 R`);
  }
  objs[pagesIdx - 1] = `<< /Type /Pages /Kids [${kids.join(' ')}] /Count ${kids.length} >>`;
  let out = '%PDF-1.4\n%âãÏÓ\n';
  const offs = [];
  objs.forEach((o, i) => { offs.push(Buffer.byteLength(out, 'latin1')); out += `${i + 1} 0 obj\n${o}\nendobj\n`; });
  const xref = Buffer.byteLength(out, 'latin1');
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n` + offs.map((o) => String(o).padStart(10, '0') + ' 00000 n \n').join('');
  out += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R /Info ${info} 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(out, 'latin1');
}
