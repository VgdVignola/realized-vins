"""VinS Realized · Cruscotto della libreria atti: avanzamento dello scarico PDF, pausa e moltiplicatore di velocità (1-100x).
Legge dati/libreria-progresso.json e scrive dati/libreria-controllo.json, che lo scaricatore rilegge a ogni richiesta.
Uso: python3 libreria_dashboard.py [porta=9904]  ->  http://127.0.0.1:9904"""
import os, sys, json, time, subprocess
import libreria_termini as T
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
from percorso_libreria import libreria_base
ICL = os.path.join(libreria_base(), 'NA')   # 10/12/2026: C:\\Realized\\library sul server Windows
PROG = os.path.join(DATI, 'libreria-progresso.json'); CTRL = os.path.join(DATI, 'libreria-controllo.json')
PAGINA = r"""<!doctype html><html lang=it><meta charset=utf-8><title>Libreria atti · avanzamento</title>
<style>body{font:15px -apple-system,sans-serif;background:#0f1419;color:#e6e6e6;margin:0;padding:24px;max-width:860px}
h1{font-size:20px;margin:0 0 4px}small{color:#8b98a5}.k{background:#1a222c;border-radius:10px;padding:14px 16px;margin:12px 0}
.bar{height:18px;background:#2a3542;border-radius:9px;overflow:hidden;margin:6px 0}.bar i{display:block;height:100%;background:#3b9eff;width:0;transition:width .5s}
.g{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.g div{background:#1a222c;border-radius:10px;padding:10px}.g b{display:block;font-size:20px}
button{background:#2a3542;color:#e6e6e6;border:0;border-radius:8px;padding:8px 14px;margin:3px;cursor:pointer;font-size:14px}button.on{background:#3b9eff;color:#fff}
.ok{color:#4cd964}.warn{color:#ffb020}.bad{color:#ff5d5d}</style>
<h1>Libreria atti · scarico PDF <a href="/guida" style="font-size:14px;font-weight:400;color:#6cb6ff;margin-left:10px">📘 Guida</a> <a href="/guida-mepa" style="font-size:14px;font-weight:400;color:#6cb6ff;margin-left:10px">📗 Guida MePA</a></h1><small id=sub></small>
<div class=k><b id=stato></b> <span id=dove></span>
<div>Comuni <span id=cn></span></div><div class=bar><i id=b1></i></div>
<div>Comune in corso: <span id=cc></span></div><div class=bar><i id=b2></i></div></div>
<div class=g><div><small>PDF scaricati</small><b id=pdf>0</b></div><div><small>MB archiviati</small><b id=mb>0</b></div>
<div><small>Atti trovati / fatti</small><b id=atti>0</b></div><div><small>Doppioni · errori · bloccati</small><b id=err>0</b></div>
<div><small>Tempo trascorso</small><b id=el></b></div><div><small>Tempo stimato mancante</small><b id=eta></b></div>
<div><small>Spazio libero</small><b id=sp></b></div><div><small>Velocità</small><b id=vel></b></div></div>
<div class=k><button id=pz onclick=pausa()>⏸ Pausa</button> <button onclick="fetch('/apri',{method:'POST',body:'{}'})">📂 Apri cartella nel Finder</button> Velocità: <span id=bv></span><br><small>Il moltiplicatore riduce la pausa tra le richieste (0,6 s a 1x). Oltre 10x la velocità reale dipende dalla rete e dai siti: se un sito risponde 403/429 il freno automatico riporta a 1x.</small></div>
<div class=k><b>Finestre in parallelo</b> <span id=fn></span><br><input type=range id=fr min=1 max=25 value=6 style="width:70%" oninput="document.getElementById('fn').textContent=this.value" onchange="ctrl({finestre:+this.value})"><br><small>Quante richieste lavorano insieme (1-25). Vale dalla fase successiva (ricerca o scarico di un anno). Più finestre = più veloce ma più rischio di blocco dei siti: con 403/429 il freno automatico riporta tutto a 1.</small></div>
<div class=k><b>Tempi di estrazione</b> <small id=tf></small><table id=tt style='width:100%;margin-top:8px;border-collapse:collapse;font-size:14px'></table></div>
<div class=k><b>Termini di selezione</b> <small id=tn></small>
<div id=chips style="margin:8px 0"></div>
<input id=nt placeholder="nuovo termine (es. teleriscaldamento)" style="background:#0f1419;color:#e6e6e6;border:1px solid #2a3542;border-radius:8px;padding:8px;width:280px" onkeydown="if(event.key=='Enter')addT()"><button onclick=addT()>＋ Aggiungi</button><br>
<label style="display:block;margin:8px 3px"><input type=checkbox id=tutti onchange=setTutti()> Scarica <b>tutto</b> l'archivio (ignora i termini; i file vanno in «Comune_tutto»)</label>
<small>Si cerca nell'oggetto dell'atto, senza maiuscole e accenti; pod, pdr, gas, luce valgono solo come parola intera. Le modifiche valgono dalla prossima partenza dello scaricatore.</small>
<br><button onclick="filtra()">♻ Estrai solo i pertinenti da «Agerola tutto»</button> <small id=fm></small></div>
<script>let TT={termini:[],tutti:false};
async function leggiT(){TT=await (await fetch('/termini')).json();document.getElementById('tn').textContent=TT.termini.length+' termini';document.getElementById('tutti').checked=TT.tutti;
document.getElementById('chips').innerHTML=TT.termini.map((t,i)=>`<button onclick=rmT(${i}) title="clic per togliere">${t} ✕</button>`).join('')}
async function saveT(){await fetch('/termini',{method:'POST',body:JSON.stringify(TT)});leggiT()}
function addT(){const e=document.getElementById('nt');const v=e.value.trim();if(v&&!TT.termini.includes(v)){TT.termini.push(v);e.value='';saveT()}}
function rmT(i){TT.termini.splice(i,1);saveT()}function setTutti(){TT.tutti=document.getElementById('tutti').checked;saveT()}
async function filtra(){document.getElementById('fm').textContent='in corso…';const r=await (await fetch('/filtra',{method:'POST',body:'{}'})).json();document.getElementById('fm').textContent=r.esito||''}
leggiT();
const V=[1,2,5,10,25,50,100];let C={pausa:false,velocita:1};
document.getElementById('bv').innerHTML=V.map(v=>`<button id=v${v} onclick=vel(${v})>${v}x</button>`).join('');
function fmt(s){if(!isFinite(s)||s<0)return'—';s=Math.round(s);const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return h?h+' h '+m+' min':m+' min '+s%60+' s'}
async function ctrl(o){C={...C,...o};await fetch('/controllo',{method:'POST',body:JSON.stringify(C)});agg()}
function pausa(){ctrl({pausa:!C.pausa})}function vel(v){ctrl({velocita:v})}
async function agg(){const p=await (await fetch('/stato')).json();C=p.controllo;const s=p.progresso||{};
const el=(Date.now()/1000)-(s.inizio||0);const cf=s.comuni_fatti||0,ct=s.comuni_totali||0;
const vec=s.aggiornato&&Date.now()/1000-s.aggiornato>120;/* v2.20.0: senza segnali da 2 minuti lo scaricatore è fermo, non «in corso» */
document.getElementById('stato').textContent=C.pausa?'In pausa':vec?'fermo · ultimo segnale '+new Date(s.aggiornato*1000).toLocaleString('it-IT')+' (lo stato sotto è di quel momento)':((s.stato=='in pausa'?'in corso':s.stato)||'fermo');document.getElementById('stato').className=C.pausa?'warn':vec?'bad':(s.stato=='in corso'?'ok':'');
document.getElementById('dove').textContent=[s.comune,s.fase,s.anno].filter(Boolean).join(' · ');
document.getElementById('cn').textContent=cf+' / '+ct;document.getElementById('b1').style.width=(ct?cf/ct*100:0)+'%';
let pc=0;if(s.fase=='ricerca atti')pc=(s.ricerche_totali?s.ricerche_fatte/s.ricerche_totali*40:0);else if(s.fase=='scarico PDF')pc=40+(s.atti_trovati?Math.min(1,s.atti_fatti/s.atti_trovati)*60:0);
document.getElementById('cc').textContent=Math.round(pc)+'% (ricerca 40% · scarico 60%)';document.getElementById('b2').style.width=pc+'%';
document.getElementById('pdf').textContent=s.pdf||0;document.getElementById('mb').textContent=(s.mb||0).toFixed(1);
document.getElementById('atti').textContent=(s.atti_trovati||s.atti_elenco_tipo||0)+' / '+(s.atti_fatti||0);document.getElementById('err').textContent=(s.doppioni||0)+' · '+(s.errori||0)+' · '+(s.bloccati||0);
document.getElementById('el').textContent=s.inizio&&!vec?fmt(el):'—';
const eta=cf>0&&!vec?el/cf*(ct-cf):NaN;document.getElementById('eta').textContent=vec?'—':cf>0?fmt(eta):'dopo il 1° Comune';
const g=s.libero_gb;const e=document.getElementById('sp');e.textContent=(g??'—')+' GB';e.className=g<6?'bad':g<12?'warn':'ok';
document.getElementById('vel').textContent=C.velocita+'x';if(document.activeElement.id!='fr'){document.getElementById('fr').value=C.finestre||6;document.getElementById('fn').textContent=C.finestre||6}V.forEach(v=>document.getElementById('v'+v).className=C.velocita==v?'on':'');
document.getElementById('pz').textContent=C.pausa?'▶ Riprendi':'⏸ Pausa';
document.getElementById('tf').textContent=s.fase_inizio?('· fase «'+(s.fase||'')+'» da '+fmt(Date.now()/1000-s.fase_inizio)+(s.comune_inizio?' · Comune in corso da '+fmt(Date.now()/1000-s.comune_inizio):'')):'';
const T_=s.tempi||[];const med=T_.length?T_.reduce((a,x)=>a+x.secondi,0)/T_.length:0;
document.getElementById('tt').innerHTML=T_.length?('<tr style="color:#8b98a5"><td>Comune</td><td>Tempo</td><td>Atti</td><td>PDF</td><td>MB</td></tr>'+T_.map(x=>`<tr><td>${x.comune}</td><td>${fmt(x.secondi)}</td><td>${x.atti}</td><td>${x.pdf}</td><td>${x.mb}</td></tr>`).join('')+`<tr style="color:#8b98a5"><td>Media</td><td>${fmt(med)}</td><td colspan=3>stima per i ${ct-cf} Comuni rimasti: ${fmt(med*(ct-cf))}</td></tr>`):'<tr><td style="color:#8b98a5">Nessun Comune completato: i tempi compaiono qui Comune per Comune.</td></tr>';
document.getElementById('sub').textContent='aggiornato '+new Date().toLocaleTimeString()+(s.aggiornato&&Date.now()/1000-s.aggiornato>120?' · lo scaricatore non scrive da oltre 2 minuti':'')}
agg();setInterval(agg,2000)</script></html>"""


def leggi(p, d):
    try: return json.load(open(p))
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, o):
        b = json.dumps(o).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith('/termini'): return self._j(T.carica())
        if self.path.startswith('/guida-mepa'):   # v2.41.0: guida MePA dalle pagine del wiki Consip (wiki_acquisti_in_rete.py); prima del primo giro, docs/GUIDA_MEPA.md
            g = os.path.join(os.path.dirname(QUI), 'companybrain', '11_Appalti', 'MePA-acquisti-in-rete', '_GUIDA.md')
            b = __import__('guida_pagina').pagina(g if os.path.exists(g) else 'GUIDA_MEPA.md', '/').encode(); self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); return self.wfile.write(b)
        if self.path.startswith('/guida'):   # v2.19.0: guida con tutorial e funzionamento (docs/GUIDA_9904_LIBRERIA.md)
            b = __import__('guida_pagina').pagina('GUIDA_9904_LIBRERIA.md', '/').encode(); self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); return self.wfile.write(b)
        if self.path.startswith('/stato'): return self._j({'progresso': leggi(PROG, {}), 'controllo': leggi(CTRL, {'pausa': False, 'velocita': 1})})
        b = PAGINA.encode(); self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0)); d = json.loads(self.rfile.read(n) or b'{}')
        if self.path.startswith('/termini'):
            return self._j(T.salva(d.get('termini', []), d.get('tutti', False)))
        if self.path.startswith('/filtra'):
            r = subprocess.run(['python3', os.path.join(QUI, 'libreria_filtra.py'), 'Agerola tutto', 'Agerola', 'NA'], capture_output=True, text=True, cwd=QUI)
            return self._j({'esito': (r.stdout or r.stderr).strip()[:300]})
        if self.path.startswith('/apri'):
            os.makedirs(ICL, exist_ok=True); subprocess.Popen(['open', ICL]); return self._j({'aperta': ICL})
        c = {'pausa': bool(d.get('pausa')), 'velocita': max(1, min(100, int(d.get('velocita', 1)))), 'finestre': max(1, min(25, int(d.get('finestre', 6))))}
        json.dump(c, open(CTRL, 'w')); self._j(c)


if __name__ == '__main__':
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 9904
    __import__('piattaforma').ServerTailnet((__import__('piattaforma').BIND, porta), H).serve_forever()   # v2.3.0: VINS_BIND=0.0.0.0 sul server, solo locale e tailnet
