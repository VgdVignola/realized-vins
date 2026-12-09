"""Libreria unificata dei Comuni: ricerca, vista esplosa (Anagrafica + Atti iCloud + SIOPE+) ed export."""
import glob
import json
import os
import re
import sqlite3

import albo_archivia_icloud as A

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'atti-energia')
DB_PATH = os.path.join(os.path.dirname(QUI), 'archivio-energia', 'energia.sqlite')


def _leggi_rubrica():
    return json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']


def cerca(q='', reg=''):
    q = (q or '').strip().lower()
    reg = (reg or '').strip().lower()
    comuni = _leggi_rubrica()
    res = []
    for c in comuni:
        if reg and (c.get('regione') or '').lower() != reg:
            continue
        if q and q not in (c.get('nome') or '').lower() and q not in (c.get('provincia') or '').lower() and q not in (c.get('ipa') or '').lower():
            continue
        res.append({
            'ipa': c['ipa'],
            'nome': c['nome'],
            'provincia': c.get('provincia', ''),
            'regione': c.get('regione', ''),
            'abitanti': c.get('abitanti') or 0,
            'sito': c.get('sito') or '',
            'pec': c.get('pec') or '',
        })
        if len(res) >= 200:
            break
    return {'totale': len(res), 'comuni': res}


def esplodi(ipa):
    comuni = {c['ipa']: c for c in _leggi_rubrica()}
    c = comuni.get(ipa)
    if not c:
        return {'errore': 'Comune non trovato'}

    atti_data = {}
    loc_p = os.path.join(OUT, ipa + '.json')
    if os.path.exists(loc_p):
        try:
            atti_data = json.load(open(loc_p))
        except Exception:
            pass
    else:
        d_dir = os.path.join(A._cartella_comune(c.get('regione') or A.REGIONE_DI_PROV.get(c.get('provincia', ''), ''), c.get('nomeProvincia') or c.get('provincia', ''), c['nome']), '02_Energia', 'albo-pretorio')
        if os.path.isdir(d_dir):
            js = sorted(glob.glob(os.path.join(d_dir, '*_atti-energia.json')))
            if js:
                try:
                    atti_data = json.load(open(js[-1]))
                except Exception:
                    pass

    siope = []
    if os.path.exists(DB_PATH):
        try:
            con = sqlite3.connect(DB_PATH)
            nome_n = re.sub(r'[^a-z0-9]', '', re.sub(r'^comune di\s+', '', c['nome'], flags=re.I).lower())
            for id_s, n_db in con.execute("SELECT id_siope, nome FROM enti WHERE comparto='COMUNI' OR sottocomparto='COMUNE'"):
                if re.sub(r'[^a-z0-9]', '', re.sub(r'^comune di\s+', '', n_db, flags=re.I).lower()) == nome_n:
                    siope = [
                        {'anno': a, 'mese': m, 'importo': imp}
                        for a, m, imp in con.execute("SELECT anno, mese, importo FROM spesa_mensile WHERE id_siope=? AND anno>=2023 AND importo>0 ORDER BY anno DESC, mese DESC LIMIT 60", (id_s,))
                    ]
                    break
        except Exception:
            pass

    opere = []
    op_p = os.path.join(DATI, 'opere-comuni.json')
    if os.path.exists(op_p):
        try:
            op_data = json.load(open(op_p))
            if isinstance(op_data, dict):
                op_com = op_data.get(ipa) or op_data.get(c['nome']) or []
                if isinstance(op_com, dict):
                    opere = op_com.get('opere') or op_com.get('progetti') or []
                elif isinstance(op_com, list):
                    opere = op_com
        except Exception:
            pass

    fonti_pub = []
    fp_p = os.path.join(DATI, 'fonti-pubbliche', '_indice_comuni_fonti.json')
    if os.path.exists(fp_p):
        try:
            fp_d = json.load(open(fp_p))
            fonti_pub = (fp_d.get('comuni') or {}).get(ipa, {}).get('fonti_applicate', [])
        except Exception:
            pass

    return {
        'aggiornato': 'Novembre 2026',
        'anagrafica': c,
        'atti_totali': atti_data.get('n_atti', 0),
        'piattaforma': atti_data.get('piattaforma', ''),
        'segnali': atti_data.get('segnali', {}),
        'fornitori': atti_data.get('fornitori_citati', {}),
        'cig': atti_data.get('cig', []),
        'pod': atti_data.get('pod', []),
        'atti': atti_data.get('atti', [])[:100],
        'siope': siope,
        'opere_pnrr': opere[:50],
        'fonti_pubbliche': fonti_pub,
    }


def html():
    return """<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Libreria Comuni · VinS</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background:#0f172a; color:#e2e8f0; margin:0; padding:24px; }
  .wrap { max-width:1150px; margin:0 auto; }
  h1 { margin:0 0 6px; font-size:22px; }
  .sub { color:#94a3b8; font-size:13px; margin-bottom:18px; }
  .card { background:#1e293b; border:1px solid #334155; border-radius:12px; padding:18px; margin-bottom:18px; }
  .row { display:flex; flex-wrap:wrap; gap:10px; align-items:center; }
  input, select { background:#0f172a; color:#e2e8f0; border:1px solid #334155; border-radius:8px; padding:9px 12px; font-size:14px; }
  button { border:0; border-radius:8px; padding:9px 14px; font-weight:600; cursor:pointer; font-size:13px; background:#38bdf8; color:#082f49; }
  table { width:100%; border-collapse:collapse; font-size:13px; margin-top:10px; }
  th, td { text-align:left; padding:9px 8px; border-bottom:1px solid #334155; }
  th { color:#94a3b8; font-size:12px; text-transform:uppercase; }
  tr:hover { background:#0f172a; cursor:pointer; }
  .pill { display:inline-block; padding:3px 8px; border-radius:999px; font-size:11px; background:#334155; margin:2px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Libreria Base Comuni · Archivio Unificato (Novembre 2026)</h1>
  <div class="sub">Aggiornamento: <strong>Novembre 2026</strong> (01/2023 → 11/2026) · Anagrafica + Atti iCloud + Spesa SIOPE+ · <a href="/monitor-estrazione" style="color:#38bdf8">Monitor Estrazione</a> · <a href="/" style="color:#38bdf8">VinS 9903</a></div>

  <div class="card">
    <div class="row">
      <input id="q" type="text" placeholder="Cerca Comune, Provincia o IPA..." style="flex:1;min-width:220px" onkeydown="if(event.key==='Enter')cerca()">
      <button onclick="cerca()">🔍 Cerca</button>
      <button onclick="esportaJSON()" style="background:#10b981;color:#052e16">⬇ Esporta JSON</button>
    </div>
    <table>
      <thead><tr><th>Comune</th><th>Prov</th><th>Regione</th><th>Abitanti</th><th>PEC</th></tr></thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>

  <div id="detCard" class="card" style="display:none">
    <div class="row" style="justify-content:space-between">
      <h2 id="detTit" style="margin:0;font-size:18px"></h2>
      <button onclick="document.getElementById('detCard').style.display='none'" style="background:#f59e0b;color:#451a03">✕ Chiudi</button>
    </div>
    <div id="detMeta" style="margin:10px 0;font-size:13px;color:#94a3b8"></div>
    <div id="detAtti"></div>
  </div>
</div>
<script>
let ultimi = [];
async function cerca(){
  const q = document.getElementById('q').value;
  const r = await fetch('/api/libreria/cerca?q=' + encodeURIComponent(q));
  const d = await r.json();
  ultimi = d.comuni || [];
  document.getElementById('tbody').innerHTML = ultimi.map(c=>`<tr onclick="esplodi('${c.ipa}')">
    <td><strong style="color:#38bdf8">${c.nome}</strong></td>
    <td>${c.provincia}</td><td>${c.regione}</td><td>${c.abitanti}</td><td>${c.pec||'—'}</td>
  </tr>`).join('');
}
async function esplodi(ipa){
  document.getElementById('detCard').style.display='block';
  document.getElementById('detTit').textContent='Caricamento...';
  document.getElementById('detCard').scrollIntoView({behavior:'smooth'});
  const r = await fetch('/api/libreria/comune?ipa=' + encodeURIComponent(ipa));
  const d = await r.json();
  const a = d.anagrafica || {};
  document.getElementById('detTit').textContent = `${a.nome} (${a.provincia}) — ${d.atti_totali} atti`;
  document.getElementById('detMeta').innerHTML = `IPA: ${a.ipa} · Sito: <a href="${a.sito}" target="_blank" style="color:#38bdf8">${a.sito}</a> · Record SIOPE+: ${d.siope.length} · Progetti PNRR/Opere: ${(d.opere_pnrr||[]).length} · Fonti Pubbliche: ${(d.fonti_pubbliche||[]).join(', ')||'—'}`;
  let h = '';
  if ((d.opere_pnrr||[]).length) {
    h += `<h3 style="margin:12px 0 6px;font-size:15px">Progetti PNRR / CUP / Opere (${d.opere_pnrr.length})</h3><table><thead><tr><th>CUP / Anno</th><th>Titolo / Descrizione</th><th>Importo</th></tr></thead><tbody>` +
      d.opere_pnrr.map(o=>`<tr><td>${o.cup||o.anno||''}</td><td>${o.titolo||o.oggetto||o.descrizione||JSON.stringify(o).slice(0,120)}</td><td>${o.importo||o.costo||''}</td></tr>`).join('') + `</tbody></table>`;
  }
  h += `<h3 style="margin:14px 0 6px;font-size:15px">Atti Albo Pretorio &amp; SIOPE+ (${(d.atti||[]).length})</h3><table><thead><tr><th>Data</th><th>Tipo</th><th>Oggetto</th></tr></thead><tbody>` +
    (d.atti||[]).slice(0,50).map(x=>`<tr><td>${x.data||''}</td><td><span class="pill">${x.tipo||x.fonte||''}</span></td><td>${x.oggetto||''}</td></tr>`).join('') + `</tbody></table>`;
  document.getElementById('detAtti').innerHTML = h;
}
function esportaJSON(){
  const blob = new Blob([JSON.stringify(ultimi, null, 2)], {type:'application/json'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'libreria_comuni.json'; a.click();
}
cerca();
</script>
</body>
</html>"""
