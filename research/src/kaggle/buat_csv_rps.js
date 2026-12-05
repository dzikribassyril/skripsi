const fs = require('fs');
const dataset = JSON.parse(fs.readFileSync('data/processed/rps_web_dataset.json', 'utf8'));
const csvText = fs.readFileSync('data/processed/bahan_metode_terverifikasi.csv', 'utf8').replace(/^\uFEFF/, '');
function parseCSV(text) {
  const rows = []; let row = [], field = '', quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted && c === '"' && text[i + 1] === '"') { field += '"'; i++; }
    else if (c === '"') quoted = !quoted;
    else if (!quoted && c === ',') { row.push(field); field = ''; }
    else if (!quoted && (c === '\n' || c === '\r')) {
      if (c === '\r' && text[i + 1] === '\n') i++;
      row.push(field); rows.push(row); row = []; field = '';
    } else field += c;
  }
  if (quoted) throw Error('CSV kutip tidak tertutup');
  if (row.length || field) { row.push(field); rows.push(row); }
  const header = rows.shift();
  return rows.map(r => { if (r.length !== header.length) throw Error('Jumlah kolom CSV salah'); return Object.fromEntries(header.map((h, i) => [h, r[i]])); });
}
const mapping = {
  'PBO/pbo_unhas.pdf': ['PBO', 'univ_a'], 'PBO/pbo_uma.pdf': ['PBO', 'univ_b'],
  'BASIS_DATA/bd_telkom.pdf': ['BASIS_DATA', 'univ_a'], 'BASIS_DATA/bd_unima.pdf': ['BASIS_DATA', 'univ_b'],
  'JARKOM/jk_unhas.pdf': ['JARKOM', 'univ_a'], 'JARKOM/jk_telkom.pdf': ['JARKOM', 'univ_b'],
  'STRUKTUR_DATA/sd_unhas.pdf': ['STRUKTUR_DATA', 'univ_a'], 'STRUKTUR_DATA/sd_gunadarma.pdf': ['STRUKTUR_DATA', 'univ_b'],
  'AI/ai_gunadarma.pdf': ['KECERDASAN_BUATAN', 'univ_a'], 'AI/ai_unesa.pdf': ['KECERDASAN_BUATAN', 'univ_b']
};
const fields = ['id_pasangan_mk','nama_mk','sisi','universitas','prodi','jenis','id_entitas','teks','sumber','berkas','halaman_pdf','status_cakupan','asal_data'];
const rows = [];
function add(id, side, jenis, entity, text, extra = {}) {
  const mk = dataset.mata_kuliah[id], univ = mk[side];
  rows.push({id_pasangan_mk:id,nama_mk:mk.nama_mk,sisi:side,universitas:univ.nama,prodi:univ.prodi,jenis,id_entitas:entity,teks:text,sumber:univ.source,berkas:'',halaman_pdf:'',status_cakupan:'tidak_diketahui',asal_data:'data/processed/rps_web_dataset.json',...extra});
}
for (const [id, mk] of Object.entries(dataset.mata_kuliah)) for (const side of ['univ_a','univ_b']) {
  const u = mk[side];
  for (const type of ['cpmk','sub_cpmk']) for (const [key, text] of Object.entries(u[type] || {})) add(id, side, type, key, text);
}
for (const r of parseCSV(csvText)) {
  const match = mapping[`${r.mata_kuliah}/${r.berkas}`];
  if (!match || !r.teks_sumber || !r.halaman_pdf || !r.status_cakupan) throw Error('Baris sumber tidak valid: ' + JSON.stringify(r));
  const type = {'Bahan kajian':'bahan_kajian','Metode pembelajaran':'metode'}[r.komponen];
  if (!type) throw Error('Komponen tidak dikenal');
  r.teks_sumber.split(';').forEach((s, i) => {
    if (!s.trim()) throw Error('Butir kosong');
    add(match[0], match[1], type, `${r.berkas} | ${r.komponen} | halaman ${r.halaman_pdf} | ${r.status_cakupan} | ${i+1}`, s.trim(), {berkas:r.berkas,halaman_pdf:r.halaman_pdf,status_cakupan:r.status_cakupan,asal_data:'data/processed/bahan_metode_terverifikasi.csv'});
  });
}
const keys = rows.map(r => [r.id_pasangan_mk,r.sisi,r.jenis,r.id_entitas].join('\0'));
if (new Set(keys).size !== keys.length) throw Error('ID entitas duplikat');
const quote = value => '"' + String(value ?? '').replace(/"/g, '""') + '"';
const output = [fields.join(','), ...rows.map(r => fields.map(f => quote(r[f])).join(','))].join('\n') + '\n';
fs.writeFileSync('data/processed/rps_entitas.csv', '\uFEFF' + output, 'utf8');
const parsed = parseCSV(output);
if (parsed.length !== rows.length || parsed.some((r,i) => fields.some(f => r[f] !== String(rows[i][f] ?? '')))) throw Error('Uji round-trip gagal');
console.log(`${rows.length} entitas, round-trip CSV lulus`);
