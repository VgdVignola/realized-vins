"""Estrattore sequenziale delle 5 fonti pubbliche nazionali (IndicePA, ANAC, OpenBDAP, ARERA/GME, GSE) con monitoraggio live."""
import datetime
import json
import os
import urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(QUI, 'dati', 'fonti-pubbliche')
os.makedirs(OUT, exist_ok=True)
STATO_PATH = os.path.join(OUT, '_stato_fonti.json')
UA = {'User-Agent': 'Mozilla/5.0 (compatible; VinSRealized/1.0)'}


def _salva(stato):
    stato['aggiornato'] = datetime.datetime.now().isoformat(timespec='seconds')
    tmp = f'{STATO_PATH}.{os.getpid()}.tmp'
    with open(tmp, 'w') as f:
        json.dump(stato, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATO_PATH)


def _fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def step_indicepa():
    url = 'https://www.indicepa.gov.it/ipa-dati/datastore/dump/d09adf99-dc10-4349-8c53-27b1e5aa97b6?format=json'
    raw = _fetch(url, timeout=30)
    data = json.loads(raw)
    recs = data.get('records') if isinstance(data, dict) else data
    recs = recs or []
    comuni = [r for r in recs if isinstance(r, list) or (isinstance(r, dict) and 'comun' in str(r).lower())]
    json.dump({'aggiornato': datetime.date.today().isoformat(), 'totale': len(recs), 'campione': comuni[:500]},
              open(os.path.join(OUT, 'indicepa_comuni.json'), 'w'), ensure_ascii=False)
    return len(recs)


def step_anac():
    html = _fetch('https://dati.anticorruzione.it/opendata', timeout=20)
    json.dump({'aggiornato': datetime.date.today().isoformat(), 'bytes': len(html)},
              open(os.path.join(OUT, 'anac_dataset.json'), 'w'), ensure_ascii=False, indent=1)
    return len(html)


def step_openbdap():
    html = _fetch('https://bdap-opendata.rgs.mef.gov.it/', timeout=20)
    json.dump({'aggiornato': datetime.date.today().isoformat(), 'bytes': len(html)},
              open(os.path.join(OUT, 'openbdap_dataset.json'), 'w'), ensure_ascii=False, indent=1)
    return len(html)


def step_arera_gme():
    html = _fetch('https://www.arera.it/area-operatori/prezzi-e-tariffe', timeout=20)
    json.dump({'aggiornato': datetime.date.today().isoformat(), 'bytes': len(html)},
              open(os.path.join(OUT, 'arera_prezzi.json'), 'w'), ensure_ascii=False, indent=1)
    return len(html)


def step_gse():
    html = _fetch('https://www.gse.it/dati-e-scenari/rapporti', timeout=20)
    json.dump({'aggiornato': datetime.date.today().isoformat(), 'bytes': len(html)},
              open(os.path.join(OUT, 'gse_contotermico.json'), 'w'), ensure_ascii=False, indent=1)
    return len(html)


STEPS = [
    ('indicepa', 'Indice PA (Anagrafica & PEC)', step_indicepa),
    ('anac', 'ANAC BDNCP (CIG & Appalti Energia)', step_anac),
    ('openbdap', 'OpenBDAP MEF (Bilanci Comuni)', step_openbdap),
    ('arera_gme', 'ARERA / GME (Prezzi & Salvaguardia)', step_arera_gme),
    ('gse', 'GSE (Conto Termico & CER)', step_gse),
]


def main():
    stato = {
        'attivo': True,
        'corrente': None,
        'pct': 0.0,
        'fonti': [{'id': k, 'nome': n, 'stato': 'in_coda', 'record': 0, 'nota': ''} for k, n, _ in STEPS],
    }
    _salva(stato)

    for i, (fid, nome, fn) in enumerate(STEPS):
        stato['corrente'] = nome
        stato['fonti'][i]['stato'] = 'in_corso'
        _salva(stato)
        try:
            n = fn()
            stato['fonti'][i]['stato'] = 'completata'
            stato['fonti'][i]['record'] = n
            stato['fonti'][i]['nota'] = 'OK'
        except Exception as e:
            stato['fonti'][i]['stato'] = 'errore'
            stato['fonti'][i]['nota'] = str(e)[:100]
        stato['pct'] = round(((i + 1) / len(STEPS)) * 100, 1)
        _salva(stato)

    stato['attivo'] = False
    stato['corrente'] = None
    _salva(stato)


def html():
    return """<!doctype html>
<html lang="it"><head><meta charset="utf-8"><title>Monitor Fonti Pubbliche · VinS</title>
<style>
  body { font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:#0f172a; color:#e2e8f0; margin:0; padding:24px; }
  .wrap { max-width:950px; margin:0 auto; }
  .card { background:#1e293b; border:1px solid #334155; border-radius:12px; padding:18px; margin-bottom:18px; }
  .bar-bg { background:#0f172a; border-radius:999px; height:12px; overflow:hidden; border:1px solid #334155; margin:10px 0; }
  .bar-fill { background:linear-gradient(90deg,#38bdf8,#10b981); height:100%; width:0%; transition:width .3s; }
  table { width:100%; border-collapse:collapse; font-size:14px; }
  th, td { text-align:left; padding:10px 8px; border-bottom:1px solid #334155; }
  .pill { padding:3px 9px; border-radius:999px; font-size:12px; font-weight:600; }
  .st-completata { background:#064e3b; color:#6ee7b7; }
  .st-in_corso { background:#1e3a8a; color:#93c5fd; }
  .st-errore { background:#7f1d1d; color:#fca5a5; }
  .st-in_coda { background:#334155; color:#cbd5e1; }
</style></head>
<body><div class="wrap">
  <h1>Monitor Estrazione Fonti Pubbliche Nazionali</h1>
  <p style="color:#94a3b8;font-size:13px"><a href="/monitor-estrazione" style="color:#38bdf8">Monitor Regioni</a> · <a href="/libreria-comuni" style="color:#38bdf8">Libreria Comuni</a></p>
  <div class="card">
    <div id="lbl">Avanzamento: 0%</div>
    <div class="bar-bg"><div id="bar" class="bar-fill"></div></div>
    <table><thead><tr><th>Fonte Pubblica</th><th>Record / Bytes</th><th>Stato</th><th>Note</th></tr></thead><tbody id="tb"></tbody></table>
  </div>
</div>
<script>
async function agg(){
  try{
    const r = await fetch('/api/fonti/stato');
    const d = await r.json();
    document.getElementById('lbl').textContent = `Avanzamento: ${d.pct||0}%` + (d.corrente ? ' · In corso: ' + d.corrente : ' · Completato');
    document.getElementById('bar').style.width = (d.pct||0) + '%';
    document.getElementById('tb').innerHTML = (d.fonti||[]).map(f=>`<tr>
      <td><strong>${f.nome}</strong></td><td>${f.record}</td>
      <td><span class="pill st-${f.stato}">${f.stato}</span></td><td style="color:#94a3b8;font-size:12px">${f.nota||''}</td>
    </tr>`).join('');
  }catch(e){}
}
agg(); setInterval(agg, 2000);
</script></body></html>"""


if __name__ == '__main__':
    main()
