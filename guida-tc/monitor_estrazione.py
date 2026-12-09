"""Monitor live, copertura temporale, parole chiave e controllo ciclico per estrazione_regioni.py e recupera_saltati.py."""
import datetime
import json
import os
import subprocess
import sys

import estrazione_regioni as ER

QUI = os.path.dirname(os.path.abspath(__file__))
KW_PATH = os.path.join(ER.OUT, '_parole_chiave.json')
DETTAGLIO_PATH = os.path.join(ER.OUT, '_saltati_dettaglio.json')

DEFAULT_KW = [
    'energia elettrica', 'fornitura energia', 'corrente elettrica', 'POD', 'PDR',
    'illuminazione pubblica', 'gas naturale', 'gas metano', 'bollette luce/gas',
    'Consip / MEPA', 'salvaguardia / ultima istanza', 'debiti fuori bilancio',
    'Enel Energia', 'Hera Comm', 'A2A Energia', 'Edison', 'Eni Plenitude', 'Engie', 'Iren', 'Acea'
]


def _pid_attivo():
    if not os.path.exists(ER.PID_PATH):
        return False
    try:
        pid = int(open(ER.PID_PATH).read().strip())
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def _leggi_kw():
    if os.path.exists(KW_PATH):
        try:
            return json.load(open(KW_PATH))
        except Exception:
            pass
    return list(DEFAULT_KW)


def stato():
    attivo = _pid_attivo()
    ctrl = ER._leggi_ctrl()
    if os.path.exists(ER.STATO_PATH):
        try:
            d = json.load(open(ER.STATO_PATH))
        except Exception:
            d = {}
    else:
        tutti = json.load(open(os.path.join(ER.DATI, 'albo-piattaforme.json')))
        d = ER.calcola_stato_iniziale(tutti)

    d['attivo'] = attivo
    d['velocita'] = ctrl.get('velocita', 50)
    d['pausa'] = bool(ctrl.get('pausa')) if attivo else False
    d['ciclo'] = ctrl.get('ciclo', 'manuale')
    d['modalita'] = ctrl.get('modalita', 'parole_chiave')
    d['da_mese'] = '01/2023'
    d['a_mese'] = datetime.date.today().strftime('%m/%Y')
    d['parole_chiave'] = _leggi_kw()

    if os.path.exists(DETTAGLIO_PATH):
        try:
            det = json.load(open(DETTAGLIO_PATH))
            d['riepilogo_globale'] = {
                'totale': det.get('totale_comuni', 0),
                'estratti': det.get('estratti', 0),
                'saltati_recuperabili': det.get('saltati_recuperabili', 0),
                'non_pubblicati': det.get('non_pubblicati', 0),
            }
            com_salt = det.get('comuni', [])
            for reg in d.get('regioni', []):
                provs = set(reg.get('province', []))
                in_reg = [c for c in com_salt if c.get('provincia') in provs]
                non_pub = sum(1 for c in in_reg if c.get('causa') == 'NON_PUBBLICATO_NO_URL')
                rec_rim = len(in_reg) - non_pub
                reg['saltati'] = rec_rim
                reg['errori'] = 0
                reg['non_pubblicati'] = non_pub
        except Exception:
            pass
    return d


def controllo(body):
    azione = (body.get('azione') or '').strip().lower()
    ctrl = ER._leggi_ctrl()

    if 'velocita' in body:
        ctrl['velocita'] = max(1, min(100, int(body['velocita'])))
    if 'ciclo' in body:
        ctrl['ciclo'] = body['ciclo']
    if 'modalita' in body:
        ctrl['modalita'] = body['modalita']
    if azione == 'aggiungi_kw' and body.get('kw'):
        kws = _leggi_kw()
        kw = body['kw'].strip()
        if kw and kw not in kws:
            kws.append(kw)
            with open(KW_PATH, 'w') as f:
                json.dump(kws, f, ensure_ascii=False, indent=1)
        return {'ok': True, 'parole_chiave': kws}

    if azione == 'pausa':
        ctrl['pausa'] = True
    elif azione == 'riprendi':
        ctrl['pausa'] = False
    elif azione == 'stop':
        ctrl['stop'] = True
    elif azione in ('avvia', 'avvia_saltati'):
        ctrl['pausa'] = False
        ctrl['stop'] = False

    with open(ER.CTRL_PATH, 'w') as f:
        json.dump(ctrl, f, indent=1)

    if azione in ('avvia', 'avvia_saltati') and not _pid_attivo():
        script = 'recupera_saltati.py' if azione == 'avvia_saltati' else 'estrazione_regioni.py'
        log_path = os.path.join(ER.OUT, '_estrazione.log')
        log_f = open(log_path, 'a')
        subprocess.Popen(
            [sys.executable, os.path.join(QUI, script)],
            cwd=QUI,
            stdout=log_f,
            stderr=log_f,
            start_new_session=True,
        )

    return {'ok': True, 'ctrl': ctrl, 'attivo': _pid_attivo() or azione in ('avvia', 'avvia_saltati')}


def dettaglio_regione(rid):
    """Restituisce l'elenco dei comuni della regione con piattaforma e numero atti."""
    import glob, albo_archivia_icloud as A
    reg = next((r for r in ER.REGIONI if r[0] == rid), None)
    if not reg:
        return {'errore': 'Regione non trovata', 'comuni': []}
    provs = set(reg[2])
    tutti = json.load(open(os.path.join(ER.DATI, 'albo-piattaforme.json')))
    rc = {c['ipa']: c for c in json.load(open(os.path.join(ER.DATI, 'rubrica-comuni.json')))['comuni']}
    out = []
    for c in tutti:
        if c.get('provincia') not in provs:
            continue
        ipa = c['ipa']
        n_atti = 0
        note = ''
        loc_p = os.path.join(ER.OUT, ipa + '.json')
        if os.path.exists(loc_p):
            try:
                d = json.load(open(loc_p))
                n_atti = d.get('n_atti', 0)
                note = d.get('note', '')
            except Exception:
                pass
        else:
            r_c = rc.get(ipa)
            if r_c:
                d_dir = os.path.join(A._cartella_comune(r_c.get('regione') or A.REGIONE_DI_PROV.get(c['provincia'], ''), r_c.get('nomeProvincia') or c['provincia'], c['nome']), '02_Energia', 'albo-pretorio')
                if os.path.isdir(d_dir):
                    js = sorted(glob.glob(os.path.join(d_dir, '*_atti-energia.json')))
                    if js:
                        try:
                            d = json.load(open(js[-1]))
                            n_atti = d.get('n_atti', 0)
                            note = d.get('note', '')
                        except Exception:
                            pass
        out.append({
            'ipa': ipa,
            'nome': c['nome'],
            'provincia': c['provincia'],
            'piattaforma': c.get('piattaforma') or 'nessuna',
            'n_atti': n_atti,
            'note': note,
        })
    out.sort(key=lambda x: (x['n_atti'], x['nome']))
    return {'regione': reg[1], 'comuni': out}


def html():
    return """<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Monitor Estrazione Regioni · VinS</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background:#0f172a; color:#e2e8f0; margin:0; padding:24px; }
  .wrap { max-width:1150px; margin:0 auto; }
  h1 { margin:0 0 6px; font-size:22px; }
  .sub { color:#94a3b8; font-size:13px; margin-bottom:20px; }
  .card { background:#1e293b; border:1px solid #334155; border-radius:12px; padding:18px; margin-bottom:18px; }
  .row { display:flex; flex-wrap:wrap; gap:14px; align-items:center; justify-content:space-between; }
  .btns { display:flex; gap:10px; align-items:center; flex-wrap:wrap; }
  button { border:0; border-radius:8px; padding:10px 14px; font-weight:600; cursor:pointer; font-size:13px; }
  .btn-start { background:#10b981; color:#052e16; }
  .btn-rec { background:#6366f1; color:#eef2ff; }
  .btn-pause { background:#f59e0b; color:#451a03; }
  .btn-resume { background:#3b82f6; color:#eff6ff; }
  .speed-box { display:flex; align-items:center; gap:10px; background:#0f172a; padding:8px 14px; border-radius:8px; border:1px solid #334155; }
  .speed-val { font-weight:700; color:#38bdf8; min-width:42px; text-align:right; }
  select, input[type=text] { background:#0f172a; color:#e2e8f0; border:1px solid #334155; border-radius:8px; padding:8px 10px; font-size:13px; }
  .bar-bg { background:#0f172a; border-radius:999px; height:12px; overflow:hidden; border:1px solid #334155; }
  .bar-fill { background:linear-gradient(90deg,#38bdf8,#10b981); height:100%; width:0%; transition:width .3s; }
  .stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-top:14px; }
  .stat { background:#0f172a; padding:12px; border-radius:8px; border:1px solid #334155; }
  .stat .k { font-size:12px; color:#94a3b8; }
  .stat .v { font-size:19px; font-weight:700; margin-top:4px; }
  .kw-list { display:flex; flex-wrap:wrap; gap:6px; margin-top:10px; }
  .kw { background:#0f172a; border:1px solid #334155; padding:4px 10px; border-radius:999px; font-size:12px; color:#cbd5e1; }
  table { width:100%; border-collapse:collapse; font-size:14px; }
  th, td { text-align:left; padding:10px 8px; border-bottom:1px solid #334155; }
  th { color:#94a3b8; font-weight:600; font-size:12px; text-transform:uppercase; }
  .pill { display:inline-block; padding:3px 9px; border-radius:999px; font-size:12px; font-weight:600; }
  .st-completata { background:#064e3b; color:#6ee7b7; }
  .st-in_corso { background:#1e3a8a; color:#93c5fd; }
  .st-in_pausa { background:#78350f; color:#fcd34d; }
  .st-in_coda { background:#334155; color:#cbd5e1; }
  .mini-bar { width:130px; height:8px; background:#0f172a; border-radius:999px; overflow:hidden; display:inline-block; vertical-align:middle; margin-right:8px; }
  .mini-fill { height:100%; background:#38bdf8; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Monitor Estrazione Albi Pretori · Regia Ciclica</h1>
  <div class="sub">Copertura archivio: <strong id="copertura">01/2023 → 11/2026</strong> · <a href="/" style="color:#38bdf8">Torna a VinS 9903</a></div>

  <div class="card">
    <div class="row">
      <div class="btns">
        <button class="btn-start" onclick="ctrl('avvia')">▶ Avvia Tutte le Regioni</button>
        <button class="btn-rec" onclick="ctrl('avvia_saltati')">🔄 Recupera Saltati (WP/HyperSIC/Retry)</button>
        <button id="btnPausa" class="btn-pause" onclick="togglePausa()">⏸ Metti in Pausa</button>
      </div>
      <div class="btns">
        <select id="modalita" onchange="sendModalita(this.value)" title="Modalità di estrazione">
          <option value="parole_chiave">Modalità: Solo parole chiave</option>
          <option value="tutti_documenti">Modalità: Tutti i singoli documenti del registro pretorio &amp; Archivio</option>
        </select>
        <select id="ciclo" onchange="sendCiclo(this.value)" title="Frequenza ciclo automatico">
          <option value="manuale">Ciclo: Manuale</option>
          <option value="giornaliero">Ciclo: Giornaliero</option>
          <option value="settimanale">Ciclo: Settimanale</option>
          <option value="mensile">Ciclo: Mensile</option>
        </select>
        <div class="speed-box">
          <span>Velocità:</span>
          <input id="speed" type="range" min="1" max="100" value="50" oninput="setSpeedUI(this.value)" onchange="sendSpeed(this.value)">
          <span id="speedVal" class="speed-val">50x</span>
        </div>
      </div>
    </div>

    <div style="margin-top:16px">
      <div class="row" style="margin-bottom:6px;font-size:13px">
        <span id="globLabel">Avanzamento globale: 0%</span>
        <span id="lastComune" style="color:#94a3b8">—</span>
      </div>
      <div class="bar-bg"><div id="globBar" class="bar-fill"></div></div>
    </div>

    <div class="stats">
      <div class="stat"><div class="k">Stato</div><div class="v" id="statoTxt">—</div></div>
      <div class="stat"><div class="k">Regione / Fase</div><div class="v" id="regCorr">—</div></div>
      <div class="stat"><div class="k">Velocità reale</div><div class="v" id="velReale">0/min</div></div>
      <div class="stat"><div class="k">Estratti (iCloud)</div><div class="v" id="cntEstratti" style="color:#10b981">—</div></div>
      <div class="stat"><div class="k">Saltati Recuperabili</div><div class="v" id="cntSaltati" style="color:#f59e0b">—</div></div>
      <div class="stat"><div class="k">Non Pubblicati</div><div class="v" id="cntNonPub" style="color:#94a3b8">—</div></div>
      <div class="stat"><div class="k">Totale Atti Estratti</div><div class="v" id="cntAttiTot" style="color:#38bdf8">—</div></div>
    </div>

    <div id="boxRec" style="margin-top:14px;padding:12px;background:#0f172a;border:1px solid #334155;border-radius:8px;">
      <div class="row" style="margin-bottom:6px;font-size:13px">
        <strong id="recLabel">Recupero Saltati: 0% (0 / 0)</strong>
        <span>Recuperati OK: <strong id="recOk" style="color:#10b981">0</strong> · Tornati in errore: <strong id="recErr" style="color:#ef4444">0</strong></span>
      </div>
      <div class="bar-bg"><div id="recBar" class="bar-fill" style="background:linear-gradient(90deg,#6366f1,#10b981)"></div></div>
    </div>
  </div>

  <div class="card">
    <div class="row">
      <strong>Parole chiave attive nell'estrazione</strong>
      <div class="btns">
        <input id="newKw" type="text" placeholder="Aggiungi parola chiave...">
        <button class="btn-start" onclick="addKw()">+ Aggiungi</button>
      </div>
    </div>
    <div id="kwList" class="kw-list"></div>
  </div>

  <div class="card">
    <div class="sub" style="margin-bottom:8px">Clicca su una regione per vedere il dettaglio comune per comune (ordinati da 0 atti in su):</div>
    <table>
      <thead>
        <tr><th>#</th><th>Regione</th><th>Avanzamento</th><th>Comuni</th><th>Atti</th><th>A 0 atti</th><th>Saltati / Err</th><th>Non Pub.</th><th>Stato</th></tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>

  <div id="detCard" class="card" style="display:none">
    <div class="row" style="margin-bottom:10px">
      <strong id="detTitle">Dettaglio Regione</strong>
      <button class="btn-pause" onclick="document.getElementById('detCard').style.display='none'">✕ Chiudi</button>
    </div>
    <table>
      <thead><tr><th>Comune</th><th>Prov</th><th>Piattaforma</th><th>Atti</th><th>Note</th></tr></thead>
      <tbody id="detBody"></tbody>
    </table>
  </div>
</div>
<script>
let inPausa = false;
function setSpeedUI(v){ document.getElementById('speedVal').textContent = v + 'x'; }
async function sendSpeed(v){
  await fetch('/api/estrazione/controllo', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({azione:'velocita', velocita:Number(v)})});
}
async function sendCiclo(c){
  await fetch('/api/estrazione/controllo', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ciclo:c})});
}
async function sendModalita(m){
  await fetch('/api/estrazione/controllo', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({modalita:m})});
}
async function addKw(){
  const el = document.getElementById('newKw');
  if(!el.value.trim()) return;
  await fetch('/api/estrazione/controllo', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({azione:'aggiungi_kw', kw:el.value.trim()})});
  el.value = '';
  aggiorna();
}
async function ctrl(azione){
  const v = Number(document.getElementById('speed').value);
  await fetch('/api/estrazione/controllo', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({azione, velocita:v})});
  aggiorna();
}
function togglePausa(){ ctrl(inPausa ? 'riprendi' : 'pausa'); }

async function aggiorna(){
  try{
    const r = await fetch('/api/estrazione/stato');
    const d = await r.json();
    inPausa = !!d.pausa;
    const bp = document.getElementById('btnPausa');
    bp.textContent = inPausa ? '▶ Riprendi' : '⏸ Metti in Pausa';
    bp.className = inPausa ? 'btn-resume' : 'btn-pause';

    if (document.activeElement.id !== 'speed') {
      document.getElementById('speed').value = d.velocita || 50;
      setSpeedUI(d.velocita || 50);
    }
    if (d.ciclo && document.activeElement.id !== 'ciclo') {
      document.getElementById('ciclo').value = d.ciclo;
    }
    if (d.modalita && document.activeElement.id !== 'modalita') {
      document.getElementById('modalita').value = d.modalita;
    }
    document.getElementById('copertura').textContent = `${d.da_mese || '01/2023'} → ${d.a_mese || '11/2026'}`;

    const rg = d.riepilogo_globale || {};
    document.getElementById('cntEstratti').textContent = rg.estratti ?? '—';
    document.getElementById('cntSaltati').textContent = rg.saltati_recuperabili ?? '—';
    document.getElementById('cntNonPub').textContent = rg.non_pubblicati ?? '—';

    const rs = d.recupero_saltati || {};
    const rPct = rs.pct ?? 0;
    document.getElementById('recLabel').textContent = `Recupero Saltati: ${rPct}% (${rs.elaborati || 0} / ${rs.totali || 0})`;
    document.getElementById('recBar').style.width = rPct + '%';
    document.getElementById('recOk').textContent = rs.recuperati ?? 0;
    document.getElementById('recErr').textContent = rs.errori ?? 0;

    if (d.parole_chiave) {
      document.getElementById('kwList').innerHTML = d.parole_chiave.map(k=>`<span class="kw">${k}</span>`).join('');
    }

    const regs = d.regioni || [];
    const tot = regs.reduce((s,x)=>s+x.totali,0);
    const comp = regs.reduce((s,x)=>s+x.completati,0);
    const totAtti = regs.reduce((s,x)=>s+(x.atti||0),0);
    document.getElementById('cntAttiTot').textContent = totAtti.toLocaleString('it-IT');
    const pct = tot ? ((comp/tot)*100).toFixed(1) : '0.0';
    document.getElementById('globLabel').textContent = `Avanzamento globale: ${pct}%`;
    document.getElementById('globBar').style.width = pct + '%';
    document.getElementById('lastComune').textContent = d.ultimo_comune ? 'Ultimo: ' + d.ultimo_comune : '—';
    document.getElementById('statoTxt').textContent = !d.attivo ? 'Fermo' : (d.pausa ? 'In Pausa' : 'In Corso');
    document.getElementById('regCorr').textContent = d.regione_corrente || '—';
    document.getElementById('velReale').textContent = (d.comuni_min || 0) + ' / min';

    const tb = document.getElementById('tbody');
    tb.innerHTML = regs.map((x,i)=>{
      const p = x.totali ? Math.round((x.completati/x.totali)*100) : 0;
      const lbl = {completata:'Completata', in_corso:'In corso', in_pausa:'In pausa', in_coda:'In coda'}[x.stato] || x.stato;
      return `<tr style="cursor:pointer" onclick="apriReg('${x.id}','${x.nome.replace(/'/g,"\\'")}')">
        <td>${i+1}</td>
        <td><strong style="color:#38bdf8">${x.nome}</strong></td>
        <td><div class="mini-bar"><div class="mini-fill" style="width:${p}%"></div></div>${p}%</td>
        <td>${x.completati} / ${x.totali}</td>
        <td>${x.atti}</td>
        <td style="color:${(x.zero_atti||0)>0?'#f59e0b':'#10b981'};font-weight:600">${x.zero_atti ?? '—'}</td>
        <td>${x.saltati} / ${x.errori}</td>
        <td>${x.non_pubblicati ?? 0}</td>
        <td><span class="pill st-${x.stato}">${lbl}</span></td>
      </tr>`;
    }).join('');
  }catch(e){}
}
aggiorna();
setInterval(aggiorna, 2000);
async function apriReg(id, nome){
  document.getElementById('detCard').style.display='block';
  document.getElementById('detTitle').textContent='Caricamento ' + nome + '...';
  document.getElementById('detBody').innerHTML='';
  document.getElementById('detCard').scrollIntoView({behavior:'smooth'});
  const r = await fetch('/api/estrazione/regione?id=' + encodeURIComponent(id));
  const d = await r.json();
  document.getElementById('detTitle').textContent=`Dettaglio ${d.regione} (${d.comuni.length} comuni)`;
  document.getElementById('detBody').innerHTML=d.comuni.map(c=>`<tr>
    <td>${c.nome}</td><td>${c.provincia}</td><td>${c.piattaforma}</td>
    <td style="font-weight:700;color:${c.n_atti===0?'#f59e0b':'#10b981'}">${c.n_atti}</td>
    <td style="color:#94a3b8;font-size:12px">${c.note||''}</td>
  </tr>`).join('');
}
</script>
</body>
</html>"""
