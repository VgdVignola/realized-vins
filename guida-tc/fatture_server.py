"""VinS Realized · Fatture di energia elettrica (porta 9003).
Trascini un gruppo di fatture PDF nella pagina: ognuna viene riconosciuta (modello del fornitore), letta, rinominata e archiviata
in Comune/Anno/Fornitore; per ogni Comune si scarica il modulo EE.xlsx compilato (una riga per POD, fattura più recente).
Pagina /modelli: i modelli dei fornitori (crea, modifica, prova su tutte le fatture, versioni precedenti conservate).
Pagina /offerte: le offerte dei fornitori da proporre (es. Econenergia) e il PUN mensile per fascia.
Uso: python3 fatture_server.py [porta=9003]  ->  http://127.0.0.1:9003   (cartella dati: vedi fatture_estrai.cartella_fatture)"""
import json, mimetypes, os, re, sys, time, urllib.parse
from http.server import BaseHTTPRequestHandler
import fatture_estrai as FE, fatture_archivio as FA, fatture_analisi as FN, aggiorna_pun_fasce as PUN, fatture_telegram as FT

VERSIONE = 'v1.9.0'
MAX_FILE = 60 * 1024 * 1024
CAMPI_STANDARD = [('numero_fattura', 'testo'), ('data_fattura', 'data'), ('cliente', 'testo'), ('piva_cliente', 'piva'), ('pec', 'email'), ('sede', 'testo'),
                  ('pod', 'pod'), ('indirizzo_fornitura', 'testo'), ('potenza_impegnata', 'numero'), ('potenza_disponibile', 'numero'), ('tensione', 'numero'),
                  ('tipologia', 'testo'), ('consumo_annuo', 'numero'), ('periodo_consumo_annuo', 'testo'), ('iva', 'numero')]

STILE = r"""<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@600;700;800&family=Roboto:wght@400;500&display=swap"><style>body{font:14px Roboto,-apple-system,Segoe UI,sans-serif;margin:0;background:#f3f5fb;color:#111827}header{background:#fff;border-bottom:1px solid #dde1e7;padding:12px 18px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
h1{font:800 20px Montserrat,sans-serif;margin:0;color:#0b1fd6;text-transform:uppercase;letter-spacing:.5px}h2{font:700 16px Montserrat,sans-serif;margin:20px 0 8px;border-left:4px solid #1730ff;padding-left:10px}a{color:#0b1fd6}small,.mut{color:#5b6472}main{padding:10px 18px 40px}
button,select,input{font:inherit;border:1px solid #c5cbd5;background:#fff;color:#1d2330;border-radius:8px;padding:6px 11px;margin:2px}button{cursor:pointer}button.p{background:#1e88e5;color:#fff;border-color:#1e88e5;font-weight:600}button.p:hover{background:#1730ff}
#drop{border:2px dashed #8aa4cf;border-radius:14px;background:#fff;padding:28px;text-align:center;font-size:16px;cursor:pointer}#drop.su{background:#e8f0fd;border-color:#1f5fbf}
table{border-collapse:collapse;width:100%;background:#fff}td,th{padding:5px 7px;border-bottom:1px solid #e3e6eb;text-align:left;vertical-align:top;font-size:13px}th{background:#eef1f5;position:sticky;top:0;font-weight:600}
.s{display:inline-block;width:11px;height:11px;border-radius:50%}.verde{background:#2e9d52}.giallo{background:#e0a800}.rosso{background:#d0453b}
td.v{background:#fff6cc}td[contenteditable]{outline:none}td[contenteditable]:focus{box-shadow:inset 0 0 0 2px #1f5fbf}td.c{background:#e5f4ea}
.card{display:inline-block;vertical-align:top;background:#fff;border:1px solid #dde1e7;border-radius:12px;padding:10px 14px;margin:4px;min-width:200px}
#pn{position:fixed;top:0;right:0;width:48vw;height:100vh;background:#fff;box-shadow:-4px 0 16px #0003;display:none;flex-direction:column;z-index:9}#pn.ap{display:flex}#pn iframe{flex:1;border:0}
.avv{background:#fff6cc;border:1px solid #e0c060;border-radius:8px;padding:6px 10px}.ind{color:#5b6472}
.box{background:#fff;border:1px solid #dde1e7;border-radius:12px;padding:10px 14px;margin:8px 0}pre{white-space:pre;overflow:auto;background:#fbfbfd;border:1px solid #e3e6eb;padding:8px;font-size:12px;max-height:60vh}
aside.vs{position:fixed;top:0;left:0;bottom:0;width:240px;background:linear-gradient(180deg,#06138a 0%,#0b1fd6 100%);color:#fff;overflow:auto;z-index:5}
aside.vs .logo{font:800 26px Montserrat,sans-serif;padding:22px 20px 2px;letter-spacing:1px}aside.vs .sub{font-size:11.5px;color:#c9d3ff;padding:0 20px 16px;text-transform:uppercase;letter-spacing:.4px;border-bottom:1px solid rgba(255,255,255,.14)}
aside.vs nav{padding:10px}aside.vs a{display:flex;gap:10px;align-items:center;padding:10px 12px;margin:6px 0;border-radius:10px;background:#fff6c7;color:#0b1fd6;font-weight:600;text-decoration:none;font-size:15px}
aside.vs a:hover{background:#ffeea0}aside.vs a.att{background:#fff;box-shadow:0 0 0 3px #F2E33C}aside.vs a.vins{background:transparent;color:#fff;border:1px solid rgba(255,255,255,.35);font-weight:500}
aside.vs .ver{position:absolute;bottom:12px;left:20px;font-size:11.5px;color:#c9d3ff}#etich{position:fixed;top:0;left:50%;transform:translateX(-50%);z-index:9;background:#0b1fd6;color:#fff;font:700 12px system-ui;padding:3px 12px;border-radius:0 0 8px 8px}
.princ{margin-left:240px}header{background:#fff;border-bottom:1px solid #dfe3ee;padding-top:26px!important}
@media(max-width:800px){#pn{width:100vw}.nasc{display:none}aside.vs{position:static;width:auto;bottom:auto}aside.vs nav{display:flex;flex-wrap:wrap;gap:6px}aside.vs a{margin:0;font-size:13px;padding:7px 10px}aside.vs .ver,aside.vs .sub{display:none}.princ{margin-left:0}}.filtri select,.filtri input{margin:2px 4px 2px 0;color:#1a1a1a;background:#fff}#ftot{margin:6px 0}
</style>"""

VOCI = [('/', '⚡', 'Fatture e moduli EE'), ('/modelli', '🧩', 'Modelli dei fornitori'), ('/offerte', '⚖', 'Offerte e PUN')]


def vins(pagina, attiva):
    """impagina come VinS: barra blu a sinistra con le voci della 9003 e il ritorno a VinS (9903)"""
    menu = ''.join(f'<a href="{u}" class="{"att" if u == attiva else ""}"><span>{i}</span><span>{t}</span></a>' for u, i, t in VOCI)
    barra = (f'<div id=etich>VinS Realized · porta 9003</div><aside class=vs><div class=logo>VinS</div><div class=sub>Fatture energia elettrica</div><nav>{menu}'
             '<a class=vins id=avins href="#"><span>←</span><span>Torna a VinS</span></a></nav>'
             f'<div class=ver>{VERSIONE}</div></aside><script>document.getElementById("avins").href=location.protocol+"//"+location.hostname+":9903/"</script><div class=princ>')
    return pagina.replace('<header>', barra + '<header>', 1) + '</div>'


PAGINA = r"""<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Fatture energia · Realized</title>""" + STILE + r"""
<header><h1>Fatture energia elettrica</h1><a href="#" onclick="imp();return false">Impostazioni</a><small id=cart></small></header>
<main><div id=drop onclick="document.getElementById('fi').click()">Trascina qui le fatture PDF (anche tante insieme) oppure tocca per sceglierle<input id=fi type=file accept=".pdf,application/pdf" multiple hidden></div>
<div id=prog class=mut style="margin:8px 2px"></div>
<div><button onclick="raw()">Leggi la cartella raw</button><button onclick="riel()">Rileggi le non riconosciute con i modelli di adesso</button>
<select id=vista onchange="disegna()"><option value=lotto>solo l'ultimo gruppo caricato</option><option value=tutte>tutte le fatture</option><option value=problemi>solo gialle e rosse</option></select>
<input id=q placeholder="cerca Comune, POD, fornitore" oninput="disegna()"></div>
<div id=imp class=box style="display:none"></div>
<h2>Moduli EE per Comune</h2><div id=comuni class=mut>nessuna fattura ancora</div>
<h2>Archivio delle attività <small class=mut>(ogni modulo EE creato, dal più recente)</small></h2>
<div class=filtri><select id=fr onchange="file(ST.file)"></select><select id=fp onchange="file(ST.file)"></select><select id=fc onchange="file(ST.file)"></select><select id=ff onchange="file(ST.file)"></select><select id=fo onchange="file(ST.file)"></select><select id=fs onchange="file(ST.file)"></select><select id=fa onchange="file(ST.file)"></select>
<input id=fq placeholder="cerca (Comune, fornitore, file…)" oninput="file(ST.file)"> <label><input type=checkbox id=fu onchange="file(ST.file)"> solo l'ultimo per Comune</label> <label><input type=checkbox id=fn onchange="file(ST.file)"> solo con non pagati</label>
<button onclick="azzera()">Azzera filtri</button> <button onclick="arch()">Scarica in xlsx (righe filtrate)</button></div>
<div id=ftot class=mut></div>
<div id=file class=box style="overflow:auto">nessuno ancora</div>
<h2>Fatture <small id=conta></small></h2><div style="overflow:auto"><table><thead><tr><th></th><th>Comune</th><th>Fornitore</th><th>POD</th><th>kWh anno</th><th>kW imp.</th><th>kW disp.</th><th>V</th><th>Classe</th><th>IVA %</th>
<th class=nasc>Via</th><th class=nasc>Civico</th><th>N. fattura</th><th>Data</th><th>Note</th><th>Interventi possibili e come farli</th><th></th></tr></thead><tbody id=tb></tbody></table></div>
<p class=mut>Le celle bianche e gialle si possono correggere: tocca, scrivi, poi esci dalla cella. Le correzioni restano salvate e finiscono nel modulo EE. In giallo i dati stimati o da controllare, in verde chiaro quelli corretti a mano.</p></main>
<div id=pn><div style="padding:8px;border-bottom:1px solid #ddd"><b id=pnt></b> <button onclick="document.getElementById('pn').classList.remove('ap')" style="float:right">Chiudi</button></div><iframe id=pnf></iframe></div>
<script>
let V=[],LOTTO='',ST={};const $=id=>document.getElementById(id);
const COL=[['comune'],['fornitore',0],['pod'],['kwh'],['kw_imp'],['kw_disp'],['tensione'],['classe'],['iva'],['via',1],['civico',1],['numero_fattura'],['data_fattura']];
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
async function J(u,o){const r=await fetch(u,o);return r.json()}
async function carica(){const j=await J('/api/stato');V=j.voci;ST=j;if(!LOTTO)LOTTO=(j.lotti[0]||{}).id||'';$('cart').textContent='cartella: '+j.cartella+' · '+j.versione+(j.pdftotext?'':' · ATTENZIONE: manca pdftotext, lettura meno precisa');comuni(j.comuni);file(j.file);disegna()}
async function crea(c,i){const o=$('of'+i)?$('of'+i).value:'';$('prog').textContent='creo il modulo EE di '+c+' (con analisi e confronto)…';const r=await J('/api/crea',{method:'POST',body:JSON.stringify({comune:c,offerta:o})});if(r.errore){$('prog').textContent=r.errore;return}location.href='/vedi?f='+encodeURIComponent(r.file)}
const eu=x=>x==null||x===''?'':Number(x).toLocaleString('it-IT',{maximumFractionDigits:0});
const SAL={ok:'<span class="s verde"></span> buono',attenzione:'<span class="s giallo"></span> da controllare',errori:'<span class="s rosso"></span> con errori'};
function opz(id,tutti,L){const v=$(id).value;$(id).innerHTML=`<option value="">${tutti}</option>`+L.map(k=>`<option ${k==v?'selected':''}>${esc(k)}</option>`).join('');if(v&&!L.includes(v))$(id).value=''}
const uniq=L=>[...new Set(L.filter(Boolean))].sort();
function azzera(){['fr','fp','fc','ff','fo','fs','fa','fq'].forEach(i=>$(i).value='');$('fu').checked=$('fn').checked=false;file(ST.file)}
let FILTRATE=[];
function file(F){const A=(ST.attivita||[]).slice().sort((a,b)=>b.quando.localeCompare(a.quando)),noti=new Set(A.map(a=>a.file));
 const x=F.filter(f=>f.tipo=='xlsx'&&!noti.has(f.nome)),c=F.filter(f=>f.tipo=='registro'&&f.nome.startsWith('caricamento_'));
 // filtri a cascata: Regione -> Provincia -> Comune
 opz('fr','tutte le Regioni',uniq(A.map(a=>a.regione)));const fr=$('fr').value;
 opz('fp','tutte le Province',uniq(A.filter(a=>!fr||a.regione==fr).map(a=>a.provincia)));const fp=$('fp').value;
 const A2=A.filter(a=>(!fr||a.regione==fr)&&(!fp||a.provincia==fp));
 opz('fc','tutti i Comuni',uniq(A2.map(a=>a.comune)));
 const forn=uniq(A.flatMap(a=>String(a.fornitori||'').split(', ').map(t=>t.replace(/ \(\d+\)$/,''))));
 opz('ff','tutti i fornitori',forn);opz('fo','tutte le offerte',uniq(A.map(a=>a.offerta||'nessuna')));
 const vs=$('fs').value;$('fs').innerHTML='<option value="">ogni stato</option>'+[['ok','buono'],['attenzione','da controllare'],['errori','con errori']].map(([k,t])=>`<option value="${k}" ${k==vs?'selected':''}>${t}</option>`).join('');
 opz('fa','tutti gli anni',uniq(A.map(a=>a.quando.slice(0,4))).reverse());
 const fc=$('fc').value,ff=$('ff').value,fo=$('fo').value,fs=$('fs').value,fa=$('fa').value,fq=$('fq').value.toLowerCase();
 let R=A2.filter(a=>(!fc||a.comune==fc)&&(!fa||a.quando.startsWith(fa))&&(!fs||a.salute==fs)&&(!fo||(a.offerta||'nessuna')==fo)
  &&(!ff||String(a.fornitori||'').split(', ').some(t=>t.replace(/ \(\d+\)$/,'')==ff))&&(!$('fn').checked||a.non_pagato)
  &&(!fq||[a.comune,a.provincia,a.regione,a.fornitori,a.offerta,a.file].join(' ').toLowerCase().includes(fq)));
 if($('fu').checked){const vis=new Set();R=R.filter(a=>!vis.has(a.comune)&&vis.add(a.comune))}
 FILTRATE=R;const filtro=fr||fp||fc||ff||fo||fs||fa||fq||$('fu').checked||$('fn').checked;
 const S=k=>R.reduce((t,a)=>t+(Number(a[k])||0),0);
 $('ftot').innerHTML=R.length?`<b>${R.length}</b> moduli · <b>${uniq(R.map(a=>a.comune)).length}</b> Comuni · ${eu(S('pod'))} POD · ${eu(S('kwh_anno'))} kWh anno · vendita attuale ${eu(S('costo_attuale'))} € · offerta ${eu(S('costo_offerta'))} € · differenza (simulazione) ${eu(S('differenza'))} €`+(fc||$('fu').checked?'':' <small>(se un Comune ha più moduli, i totali li sommano tutti: usa «solo l\'ultimo per Comune»)</small>'):'nessuna riga con questi filtri';
 const lk=f=>`<a href="/vedi?f=${encodeURIComponent(f.file)}">Apri</a> · <a href="/scarica?f=${encodeURIComponent(f.file)}">Scarica</a>`+(f.registro?` · <a href="/vedi?f=${encodeURIComponent(f.registro)}">Registro</a>`:'')+(f.report?` · <a href="/scarica?f=${encodeURIComponent(f.report)}"><b>Report PDF</b></a>`:'');
 $('file').innerHTML=(R.length||x.length?'<table><tr><th>Creato il</th><th>Regione</th><th>Prov.</th><th>Comune</th><th>POD</th><th>Fornitori</th><th>Fatture</th><th>Periodo simulato</th><th>kWh anno</th><th>kW imp.</th><th>Offerta confrontata</th><th>Vendita attuale 12 mesi €</th><th>Vendita offerta €</th><th>Differenza € (simulazione)</th><th>Stato</th><th>Anomalie</th><th>Non pagato</th><th></th></tr>'+
  R.map(a=>`<tr><td>${a.quando.slice(8,10)}/${a.quando.slice(5,7)}/${a.quando.slice(0,4)} ${a.quando.slice(11,16)}</td><td>${esc(a.regione||'')}</td><td>${esc(a.provincia||'')}</td><td><b>${esc(a.comune)}</b></td><td>${a.pod}</td><td>${esc(a.fornitori)}</td><td>${esc(a.fatture_dal)} → ${esc(a.fatture_al)}</td><td>${esc(a.periodo)}</td><td>${eu(a.kwh_anno)}</td><td>${eu(a.kw_impegnati)}</td><td>${esc(a.offerta)||'<span class=mut>nessuna</span>'}</td><td>${eu(a.costo_attuale)}</td><td>${eu(a.costo_offerta)}</td><td>${eu(a.differenza)}</td><td>${SAL[a.salute]||''}</td><td>${a.anomalie||0}</td><td>${a.non_pagato?'sì':''}</td><td>${lk(a)}</td></tr>`).join('')+
  (filtro?'':x.map(f=>`<tr><td>${f.quando}</td><td colspan=16 class=mut>${esc(f.nome)} (creato prima dell'archivio)</td><td>${lk({file:f.nome,registro:f.registro})}</td></tr>`).join(''))+'</table>':'<span class=mut>nessun modulo EE ancora</span>')+
  (c.length?'<p><b>Registri dei caricamenti</b><br>'+c.slice(0,15).map(f=>`<a href="/vedi?f=${encodeURIComponent(f.nome)}">${esc(f.nome.replace('caricamento_','').replace('_registro.txt',''))}</a>`).join(' · ')+'</p>':'')}
async function arch(){const r=await J('/api/attivita/xlsx',{method:'POST',body:JSON.stringify({chiavi:FILTRATE.map(a=>a.quando+'|'+a.file)})});if(r.errore){alert(r.errore);return}location.href='/scarica?f='+encodeURIComponent(r.file)}
function comuni(C){const k=Object.keys(C).sort(),O=ST.offerte||{};const op='<option value="">confronto: nessuna offerta (copia attuale)</option>'+Object.entries(O).sort((a,b)=>(b[1].riferimento?1:0)-(a[1].riferimento?1:0)).map(([i,o])=>`<option value="${esc(i)}" ${i=='econenergia'?'selected':''}>confronto: ${esc(o.nome)}${o.riferimento?' (riferimento)':''}</option>`).join('');
 $('comuni').innerHTML=k.length?k.map((c,i)=>`<div class=card><b>${esc(c)}</b><br><span class=mut>${C[c].pod} POD · ${C[c].gialli} da controllare</span><br><select id=of${i} style="max-width:260px">${op}</select><br><button class=p onclick="crea('${esc(c).replace(/'/g,"\\'")}',${i})">Crea e apri EE.xlsx</button></div>`).join(''):'nessuna fattura ancora'}
function disegna(){const v=$('vista').value,q=$('q').value.toLowerCase();let R=V;
 if(v=='lotto')R=R.filter(x=>x.lotti.includes(LOTTO));if(v=='problemi')R=R.filter(x=>x.stato!='verde');
 if(q)R=R.filter(x=>[x.dati.comune,x.dati.pod,x.dati.fornitore,x.nome_originale].join(' ').toLowerCase().includes(q));
 R.sort((a,b)=>({rosso:0,giallo:1,verde:2}[a.stato]-{rosso:0,giallo:1,verde:2}[b.stato])||String(a.dati.comune).localeCompare(String(b.dati.comune))||String(a.dati.pod).localeCompare(String(b.dati.pod)));
 $('conta').textContent=R.length+' su '+V.length;
 $('tb').innerHTML=R.map(x=>{const d=x.dati,ver=d.verifica||[],cor=x.corretti||[];return `<tr><td><span class="s ${x.stato}" title="${esc(x.esito)}"></span></td>`+
  COL.map(([k,f])=>{const ed=f!==0&&x.esito!='doppione';const cl=cor.includes(k)?'c':ver.includes(k)?'v':'';return `<td class="${cl} ${f===1?'nasc':''}" ${ed?`contenteditable data-s="${x.sha}" data-k="${k}"`:''}>${esc(d[k])}</td>`}).join('')+
  `<td><small>${esc((x.note||[]).join(' · '))}${x.esito=='doppione'?' (doppione)':''}<br><span class=mut>${esc(x.nome_originale)}</span></small></td><td style="min-width:260px"><small>${(x.interventi||[]).map(t=>'• '+esc(t)).join('<br>')||'<span class=mut>nessuno evidente</span>'}</small></td><td><button onclick="pdf('${x.sha}','${esc(x.nome_archivio||x.nome_originale).replace(/'/g,'')}')">PDF</button></td></tr>`}).join('')}
document.addEventListener('focusout',async e=>{const t=e.target;if(!t.dataset||!t.dataset.k)return;const x=V.find(v=>v.sha==t.dataset.s);if(!x)return;const nuovo=t.textContent.trim();if(String(x.dati[t.dataset.k]??'')==nuovo)return;
 const r=await J('/api/correggi',{method:'POST',body:JSON.stringify({sha:t.dataset.s,campo:t.dataset.k,valore:nuovo})});if(r.errore){alert(r.errore);return}carica()});
function pdf(s,n){$('pnt').textContent=n;$('pnf').src='/pdf/'+s;$('pn').classList.add('ap')}
const dz=$('drop');['dragenter','dragover'].forEach(e=>dz.addEventListener(e,ev=>{ev.preventDefault();dz.classList.add('su')}));['dragleave','drop'].forEach(e=>dz.addEventListener(e,ev=>{ev.preventDefault();dz.classList.remove('su')}));
dz.addEventListener('drop',ev=>invia([...ev.dataTransfer.files]));$('fi').onchange=e=>invia([...e.target.files]);
async function invia(F){F=F.filter(f=>/\.pdf$/i.test(f.name)||f.type=='application/pdf');if(!F.length){$('prog').textContent='nessun PDF tra i file scelti';return}
 const l=await J('/api/lotto/nuovo',{method:'POST',body:'{}'});LOTTO=l.id;$('vista').value='lotto';const t0=Date.now();let n=0,es={};
 for(const f of F){const r=await J('/api/carica?lotto='+l.id+'&nome='+encodeURIComponent(f.name),{method:'POST',body:f});n++;es[r.stato||'rosso']=(es[r.stato||'rosso']||0)+1;
  const s=(Date.now()-t0)/1000,rit=s/n;$('prog').textContent=`${n} di ${F.length} · ${rit.toFixed(1)} s a fattura · restano circa ${Math.round(rit*(F.length-n))} s`}
 const s=(Date.now()-t0)/1000;$('prog').textContent=`Fatto: ${F.length} fatture in ${s.toFixed(1)} s (${(F.length/s).toFixed(1)} al secondo) · verdi ${es.verde||0}, gialle ${es.giallo||0}, rosse ${es.rosso||0}. Fasi: invio e lettura insieme, archiviazione subito dopo ogni file. `;
 const g=await J('/api/lotto/'+l.id+'/chiudi',{method:'POST',body:'{}'});if(g.file)$('prog').innerHTML+=`<a href="/vedi?f=${encodeURIComponent(g.file)}">Apri il registro del caricamento</a>`;carica()}
async function raw(){$('prog').textContent='leggo la cartella raw…';const t0=Date.now();const r=await J('/api/leggi-raw',{method:'POST',body:'{}'});if(r.lotto)LOTTO=r.lotto;$('prog').innerHTML=r.n?`Cartella raw: ${r.n} fatture nuove lette in ${((Date.now()-t0)/1000).toFixed(1)} s · <a href="/vedi?f=${encodeURIComponent(r.registro)}">Apri il registro</a>`:'Nella cartella raw non ci sono fatture nuove';carica()}
async function riel(){$('prog').textContent='rileggo…';const r=await J('/api/rielabora',{method:'POST',body:'{}'});$('prog').textContent=`Rilette ${r.n} fatture in ${r.secondi} s`;$('vista').value='tutte';carica()}
function imp(){const b=$('imp'),i=ST.impostazioni;if(b.style.display=='block'){b.style.display='none';return}b.style.display='block';
 b.innerHTML=`<b>Regole di calcolo</b><br>Soglia bassa tensione <input id=i1 size=4 value="${i.soglia_kw_bt}"> kW · oltre la soglia, classe <select id=i2><option ${i.oltre_soglia=='BTA 6'?'selected':''}>BTA 6</option><option ${i.oltre_soglia=='MEDIA TENSIONE'?'selected':''}>MEDIA TENSIONE</option></select>
 · media tensione da <input id=i3 size=5 value="${i.tensione_mt_v}"> V · potenza disponibile mancante = impegnata + <input id=i4 size=3 value="${i.pot_disp_percento}"> %
 · <label><input id=i5 type=checkbox ${i.stima_consumo_parziale?'checked':''}> stima il consumo annuo se la fornitura ha meno di 12 mesi</label>
 <br><b>IVA attesa</b> per tutti i POD <input id=i6 size=3 value="${i.iva_attesa??22}"> % · eccezioni, una per riga «POD=aliquota» (es. IT001E00000000=10):<br><textarea id=i7 rows=3 cols=40>${Object.entries(i.iva_attesa_pod||{}).map(([k,v])=>k+'='+v).join('\n')}</textarea>
 <small class=mut>Il 10% spetta solo a usi particolari (es. uso domestico): da verificare con il commercialista.</small><br><button class=p onclick="impSalva()">Salva</button><br><small class=mut>Valgono per le fatture caricate da ora; per le vecchie usa «Rileggi» dalla pagina Modelli.</small>`}
async function impSalva(){await J('/api/impostazioni',{method:'POST',body:JSON.stringify({soglia_kw_bt:+$('i1').value,oltre_soglia:$('i2').value,tensione_mt_v:+$('i3').value,pot_disp_percento:+$('i4').value,stima_consumo_parziale:$('i5').checked,iva_attesa:+$('i6').value,iva_attesa_pod:Object.fromEntries($('i7').value.split('\n').map(r=>r.split('=').map(x=>x.trim())).filter(r=>r[0]&&r[1]&&!isNaN(+r[1])).map(r=>[r[0].toUpperCase(),+r[1]]))})});$('imp').style.display='none';carica()}
carica();
</script>"""

PAGINA_MODELLI = r"""<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Modelli fornitori · Realized</title>""" + STILE + r"""
<header><h1>Modelli dei fornitori</h1><a href="/">← Fatture</a><small>Un modello dice come riconoscere un fornitore e dove si trova ogni dato nella sua fattura.</small></header>
<main><div class=box><b>Modelli salvati</b> <button onclick="nuovo()">+ Nuovo modello vuoto</button><div id=lista></div></div>
<div class=box id=dacl></div>
<div id=ed class=box style="display:none"><b id=edt></b><br>
Nome file <input id=mn size=14> Fornitore <input id=mf size=24> Variante <input id=mv size=28 placeholder="es. bolletta bimestrale 2026"><br>
<b>Come si riconosce</b> <small class=mut>(una frase o regola per riga, devono esserci tutte: meglio la partita IVA del fornitore)</small><br><textarea id=mr rows=2 style="width:100%"></textarea>
<b>Campi</b> <small class=mut>«dopo» = il testo che in fattura sta subito prima del valore (es. Potenza impegnata). «regola» = espressione regolare per i casi difficili.</small>
<table><thead><tr><th>Campo</th><th>Modo</th><th>Testo prima del valore / regola</th><th>Tipo di valore</th><th>Risultato della prova</th><th></th></tr></thead><tbody id=mc></tbody></table>
<button onclick="riga('', 'dopo', '', 'testo')">+ campo</button> Nota <input id=mnote size=60><br>
<button onclick="prova()">Prova su tutte le fatture di questo fornitore</button><button class=p onclick="salva()">Salva il modello</button><button onclick="riel()">Rileggi le non riconosciute</button><span id=msg class=mut></span>
<div id=pr></div>
<div id=txw style="display:none"><b>Testo della fattura</b> <small class=mut>Seleziona con il mouse il testo che sta prima di un valore, scegli il campo e premi «usa».</small>
<select id=cs></select><button onclick="usaSel()">usa il testo selezionato</button><pre id=tx></pre></div></div></main>
<script>const $=id=>document.getElementById(id);let M={},CUR=null,SHA='';const STD=__CAMPI__;const TIPI=['testo','numero','data','pod','piva','email'];
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
async function J(u,o){const r=await fetch(u,o);return r.json()}
async function carica(){const j=await J('/api/modelli');M=j.modelli;$('lista').innerHTML='<table><tr><th>Fornitore</th><th>Variante</th><th>Versione</th><th>Origine</th><th>Fatture lette</th><th></th></tr>'+Object.values(M).map(m=>`<tr><td>${esc(m.fornitore)}</td><td>${esc(m.variante)}</td><td>v${m.versione||1} ${esc(m.salvato||'')}</td><td>${m._origine=='tuo'?'modificato da te':'di base'}</td><td>${j.conteggi[m._nome]||0}</td><td><button onclick="apri('${m._nome}')">Apri</button></td></tr>`).join('')+'</table>';
 $('dacl').innerHTML='<b>Fatture non riconosciute</b> '+(j.non_riconosciute.length?j.non_riconosciute.map(v=>`<div>${esc(v.nome_originale)} <span class=mut>${esc(v.caricato)}</span> <button onclick="daFattura('${v.sha}')">Crea un modello da questa fattura</button></div>`).join(''):'<span class=mut>nessuna</span>')}
function riga(k,modo,val,tipo){const tr=document.createElement('tr');tr.innerHTML=`<td><input value="${esc(k)}" size=20 list=std></td><td><select><option ${modo=='dopo'?'selected':''}>dopo</option><option ${modo=='regola'?'selected':''}>regola</option></select></td><td><input value="${esc(val)}" style="width:100%"></td><td><select>${TIPI.map(t=>`<option ${t==tipo?'selected':''}>${t}</option>`).join('')}</select></td><td class=out></td><td><button onclick="this.closest('tr').remove()">✕</button></td>`;$('mc').appendChild(tr);aggCs()}
function aggCs(){$('cs').innerHTML=[...$('mc').rows].map((r,i)=>`<option value=${i}>${esc(r.cells[0].querySelector('input').value)}</option>`).join('')}
function mostra(m,titolo){CUR=m;$('ed').style.display='block';$('edt').textContent=titolo;$('mn').value=m._nome||'';$('mf').value=m.fornitore||'';$('mv').value=m.variante||'';$('mr').value=(m.riconosci||[]).join('\n');$('mnote').value=m.note||'';$('mc').innerHTML='';$('pr').innerHTML='';
 for(const[k,s]of Object.entries(m.campi||{})){if(typeof s=='string')riga(k,'regola',s,'testo');else if(s.regex)riga(k,'regola',s.regex,'testo');else riga(k,'dopo',s.dopo||'',s.tipo||'testo')}
 $('ed').scrollIntoView()}
function apri(n){SHA='';$('txw').style.display='none';mostra(JSON.parse(JSON.stringify(M[n])),'Modifica: '+M[n].fornitore)}
function nuovo(){SHA='';$('txw').style.display='none';mostra({campi:Object.fromEntries(STD.map(([k,t])=>[k,{dopo:'',tipo:t}]))},'Nuovo modello')}
async function daFattura(s){SHA=s;const j=await J('/api/testo/'+s);nuovo();$('edt').textContent='Nuovo modello da: '+j.nome;$('mr').value=j.suggerimento||'';$('tx').textContent=j.testo;$('txw').style.display='block';aggCs()}
function usaSel(){const s=String(getSelection()).trim();if(!s){alert('seleziona prima del testo nella fattura');return}const r=$('mc').rows[+$('cs').value];r.cells[1].querySelector('select').value='dopo';r.cells[2].querySelector('input').value=s}
function leggi(){const campi={};for(const r of $('mc').rows){const k=r.cells[0].querySelector('input').value.trim(),modo=r.cells[1].querySelector('select').value,v=r.cells[2].querySelector('input').value,t=r.cells[3].querySelector('select').value;if(!k||!v.trim())continue;campi[k]=modo=='regola'?v:{dopo:v.trim(),tipo:t}}
 return{...Object.fromEntries(Object.entries(CUR||{}).filter(([k])=>!k.startsWith('_'))),_nome:$('mn').value.trim()||($('mf').value.split(' ')[0]||'nuovo').toLowerCase(),fornitore:$('mf').value.trim(),variante:$('mv').value.trim(),riconosci:$('mr').value.split('\n').map(x=>x.trim()).filter(Boolean),note:$('mnote').value.trim(),versione:(CUR||{}).versione||1,campi}}
async function prova(){const m=leggi();$('msg').textContent='provo…';const j=await J('/api/modelli/prova',{method:'POST',body:JSON.stringify({modello:m,sha:SHA})});if(j.errore){$('msg').textContent=j.errore;return}
 $('msg').textContent=`provato su ${j.risultati.length} fatture in ${j.secondi} s`;const K=Object.keys(m.campi);
 for(const r of $('mc').rows){const k=r.cells[0].querySelector('input').value.trim();const vals=j.risultati.map(x=>x.campi[k]);const ok=vals.filter(v=>v!=null&&v!=='').length;r.cells[4].innerHTML=`<small>${ok}/${vals.length} trovati${vals.length?': '+esc(vals.slice(0,3).join(' · ')):''}</small>`}
 $('pr').innerHTML=j.risultati.length?'<h3>Risultato per fattura</h3><div style="overflow:auto"><table><tr><th>File</th><th>Stato</th>'+K.map(k=>`<th>${esc(k)}</th>`).join('')+'<th>Note</th></tr>'+j.risultati.map(x=>`<tr><td><small>${esc(x.nome)}</small></td><td><span class="s ${x.stato}"></span></td>`+K.map(k=>`<td class="${x.campi[k]==null?'v':''}">${esc(x.campi[k])}</td>`).join('')+`<td><small>${esc(x.note.join(' · '))}</small></td></tr>`).join('')+'</table></div>':'<p>Nessuna fattura in archivio è riconosciuta da questo modello: controlla le righe di «Come si riconosce».</p>'}
async function salva(){const m=leggi();if(!m.fornitore||!m.riconosci.length){alert('servono il nome del fornitore e almeno una riga in «Come si riconosce»');return}
 const j=await J('/api/modelli/salva',{method:'POST',body:JSON.stringify({modello:m})});$('msg').textContent=j.errore||('salvato come '+j.nome+'.json (la versione di prima resta nello storico)');carica()}
async function riel(){$('msg').textContent='rileggo…';const r=await J('/api/rielabora',{method:'POST',body:JSON.stringify({tutte:confirm('Rileggere TUTTE le fatture con i modelli di adesso? (Annulla = solo quelle non riconosciute)')})});$('msg').textContent=`rilette ${r.n} fatture in ${r.secondi} s`;carica()}
carica();
</script><datalist id=std>__STD__</datalist>"""


PAGINA_VEDI = r"""<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>__T__ · Realized</title>""" + STILE + r"""
<style>table.x td,table.x th{border:1px solid #dde1e7;white-space:nowrap;font-size:12px}table.x th{background:#eef1f5;color:#5b6472}table.x td.lungo{white-space:normal;min-width:520px;max-width:900px}.sc{overflow:auto;max-height:75vh;background:#fff}td.nota{position:relative}td.nota::after{content:'';position:absolute;top:0;right:0;border:5px solid transparent;border-top-color:#d0453b;border-right-color:#d0453b}
pre.reg{white-space:pre-wrap;max-height:none;font-size:13px;background:#fff}</style>
<header><h1>__T__</h1><a href="/">← Fatture</a>__AZ__</header><main>__C__</main>"""


def pagina_vedi(cart, nome):
    import html
    p = FA.percorso_uscita(cart, nome); n = os.path.basename(p); q = urllib.parse.quote(n)
    if n.endswith('_registro.txt'):
        x = n[:-len('_registro.txt')] + '.xlsx'
        az = f' <a href="/scarica?f={q}">Scarica il registro</a>' + (f' · <a href="/vedi?f={urllib.parse.quote(x)}">Apri il modulo EE</a>' if os.path.exists(os.path.join(os.path.dirname(p), x)) else '')
        testo = open(p, encoding='utf-8').read()
        col = '#2e9d52' if 'STATO DI SALUTE: BUONA' in testo else '#d0453b' if 'STATO DI SALUTE: CON ERRORI' in testo else '#b88700'
        c = f'<div class=box style="border-left:6px solid {col}"><pre class=reg>{html.escape(testo)}</pre></div>'
    else:
        r = n[:-5] + '_registro.txt'; hr = os.path.exists(os.path.join(os.path.dirname(p), r))
        az = f' <a href="/scarica?f={q}">Scarica il file xlsx</a>' + (f' · <a href="/vedi?f={urllib.parse.quote(r)}">Registro dell\'estrazione</a>' if hr else '')
        testa = ''
        if hr:
            t = open(os.path.join(os.path.dirname(p), r), encoding='utf-8').read()
            g = re.search(r'STATO DI SALUTE: (.+)', t)
            testa = f'<div class=box><b>Stato di salute:</b> {html.escape(g.group(1) if g else "-")} · <a href="/vedi?f={urllib.parse.quote(r)}">leggi il registro completo</a></div>'
        c = testa + '<p class=mut>In giallo i dati da controllare; il triangolo rosso indica una nota (tieni il dito o il mouse sulla cella per leggerla).</p>' + FA.xlsx_html(p)
    return PAGINA_VEDI.replace('__T__', html.escape(n)).replace('__AZ__', az).replace('__C__', c)


def stato_pagina(cart):
    V = FA.voci(cart); L = FA.lotti(cart)
    per_lotto = {}
    for l in L:
        for v in l.get('voci', []): per_lotto.setdefault(v['sha'], []).append(l['id'])
    out = []
    for v in V:
        x = {k: v.get(k) for k in ('sha', 'nome_originale', 'nome_archivio', 'stato', 'esito', 'note', 'corretti', 'caricato')}
        x['dati'] = {k: v['dati'].get(k) for k in ('comune', 'fornitore', 'pod', 'kwh', 'kw_imp', 'kw_disp', 'tensione', 'classe', 'iva', 'via', 'civico', 'toponimo',
                                                    'citta', 'cap', 'prov', 'numero_fattura', 'data_fattura', 'verifica')}
        if v.get('corretti'): x['stato'] = 'giallo' if set(v['dati'].get('verifica', [])) - set(v['corretti']) else ('verde' if v.get('stato') != 'rosso' else 'rosso')
        x['lotti'] = per_lotto.get(v['sha'], [])
        x['interventi'] = FN.interventi(v['dati'])
        out.append(x)
    for l in L:     # i doppioni non sono nell'indice: si mostrano dal lotto
        for v in l.get('voci', []):
            if v.get('esito') == 'doppione': out.append(v | {'dati': {}, 'lotti': [l['id']], 'sha': v['sha'] + '-' + l['id']})
    C = {c: {'pod': len(p), 'gialli': sum(1 for v in p.values() if set(v['dati'].get('verifica', [])) - set(v.get('corretti', [])))} for c, p in FA.per_comune(cart).items()}
    import shutil
    return {'voci': out, 'lotti': [{k: l.get(k) for k in ('id', 'inizio', 'durata', 'nota')} for l in L[:30]], 'comuni': C, 'cartella': cart,
            'impostazioni': FE.impostazioni(cart), 'versione': VERSIONE, 'offerte': FA.offerte(cart), 'attivita': FA.attivita_complete(cart), 'file': FA.file_uscita(cart), 'pdftotext': bool(shutil.which('pdftotext'))}


def prova_modello(cart, m, sha=''):
    """applica un modello (anche non salvato) alle fatture in archivio che riconosce, o a una fattura precisa"""
    t0 = time.time(); m = dict(m); m['_nome'] = m.get('_nome') or 'prova'
    for x in m.get('riconosci', []):
        try: re.compile(x)
        except re.error as e: return {'errore': f'regola di riconoscimento non valida «{x}»: {e}'}
    imp = FE.impostazioni(cart); R = []
    for v in FA.indice(cart).values():
        if sha and v['sha'] != sha: continue
        if not sha and '-p' in v['sha']: continue      # altri POD dello stesso PDF: il PDF si prova una volta sola
        p = os.path.join(cart, v.get('archivio') or v.get('raw') or '')
        if not os.path.isfile(p): continue
        t = FE.testo_pdf(p)
        if not sha and not all(re.search(x, t) for x in m.get('riconosci', [])): continue
        for parte in FE.dividi_per_pod(t, m):     # un PDF con più POD dà una riga per POD
            campi, err = FE.applica_campi(parte, m)
            d = FE.estrai_testo(parte, None, imp, modello=m)
            R.append({'nome': v.get('nome_originale'), 'campi': campi, 'stato': d['stato'], 'note': err + d.get('note', [])})
        if len(R) >= 200: break
    return {'risultati': R, 'secondi': round(time.time() - t0, 1)}


def testo_fattura(cart, sha):
    v = FA.indice(cart).get(sha)
    if not v: return {'errore': 'fattura non trovata'}
    t = FE.testo_pdf(os.path.join(cart, v.get('archivio') or v.get('raw')))
    clienti = {x['dati'].get('piva_cliente') for x in FA.indice(cart).values()} | {x['dati'].get('cf_cliente') for x in FA.indice(cart).values()}
    piva = [p for p in dict.fromkeys(re.findall(r'(?:P\.?\s?IVA|Partita IVA)[^\d]{0,12}(\d{11})', t, re.I)) if p not in clienti]
    sug = piva[-1] if piva else ''     # P.IVA che non è di un Comune già noto: di solito quella del fornitore, in fondo (dati societari)
    return {'nome': v.get('nome_originale'), 'testo': t, 'suggerimento': sug}


PAGINA_OFFERTE = r"""<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Offerte e PUN · Realized</title>""" + STILE + r"""
<header><h1>Offerte dei fornitori e PUN</h1></header>
<main>
<h2>Offerte da proporre</h2>
<p class=mut>Qui inserisci le offerte dei fornitori (Econenergia o altri). Quando crei il modulo EE di un Comune scegli l'offerta da confrontare: va su tutti i POD,
e nel foglio ECONENERGIA puoi cambiarla per un singolo POD. Il fornitore attuale invece si legge POD per POD dalla sua fattura, anche se lo stesso fornitore ha offerte diverse nello stesso Comune.
Prezzo = (PUN + alfa) × moltiplicatore + componenti €/kWh, più la quota fissa €/mese. Solo la vendita, IVA esclusa.</p>
<div id=lista class=box>nessuna offerta</div>
<div class=box><b id=tit>Nuova offerta</b><br>
<input id=o_nome placeholder="Nome offerta (es. Econenergia PA 2027)" size=34> <input id=o_fornitore placeholder="Fornitore" size=18>
<select id=o_tipo><option>FASCE</option><option>MONORARIO</option></select><br>
<label>Moltiplicatore PUN <input id=o_molt value="1" size=6></label> <small class=mut>(1 = PUN puro; 1,1 = PUN + 10% di perdite)</small><br>
<label>Alfa €/kWh <input id=o_alfa value="0" size=8></label> <small class=mut>(sommato al PUN prima del moltiplicatore)</small><br>
<label>Spread €/kWh <input id=o_comp value="0" size=8></label> <small class=mut>(margine del fornitore per kWh)</small><br>
<label>Dispacciamento + capacità €/kWh <input id=o_pas placeholder="vuoto = stima 0,020" size=10></label> <small class=mut>(voci addebitate a parte; 0 se già incluse nel prezzo)</small><br>
<label>Quota fissa €/mese <input id=o_qf value="0" size=8></label> <label>Valida dal <input id=o_dal placeholder="2027-01" size=8></label><br>
<input id=o_note placeholder="Note (condizioni, durata, chi l'ha proposta)" size=70> <label><input type=checkbox id=o_rif> fornitore di riferimento</label><br>
<button class=p onclick="salva()">Salva offerta</button> <button onclick="nuova()">Svuota</button> <span id=msg class=mut></span></div>
<h2>PUN mensile per fascia</h2>
<p class=mut>Valori del GME (Prezzo medio di acquisto per fasce orarie). Servono a simulare i 12 mesi. Se un mese manca, il foglio usa l'ultimo disponibile e lo colora di giallo.</p>
<div class=box><button onclick="gme()">Aggiorna dal sito del GME</button> <span id=gm class=mut></span><br>
oppure a mano: <input id=p_m placeholder="2026-12" size=8> F1 <input id=p_1 size=7 placeholder="€/MWh"> F2 <input id=p_2 size=7> F3 <input id=p_3 size=7> <button onclick="pun()">Aggiungi mese</button> <span id=pm class=mut></span></div>
<div id=tpun class=box></div>
</main><script>
const $=id=>document.getElementById(id);let O={};
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
async function J(u,o){const r=await fetch(u,o);return r.json()}
const n=x=>x==null?'':String(x).replace('.',',');
async function carica(){const j=await J('/api/offerte');O=j.offerte;const k=Object.keys(O);
 $('lista').innerHTML=k.length?'<table><tr><th>Offerta</th><th>Fornitore</th><th>Tipo</th><th>Molt.</th><th>Alfa</th><th>Spread</th><th>Disp.+cap.</th><th>Quota fissa</th><th>Dal</th><th>Note</th><th></th></tr>'+k.map(i=>{const o=O[i];return `<tr><td>${esc(o.nome)}${o.riferimento?' <small class=mut>riferimento</small>':''}</td><td>${esc(o.fornitore)}</td><td>${o.tipo}</td><td>${n(o.moltiplicatore)}</td><td>${n(o.alfa)}</td><td>${n(o.componenti)}</td><td>${o.passanti==null?"stima 0,020":n(o.passanti)}</td><td>${n(o.quota_fissa)}</td><td>${esc(o.valida_dal)}</td><td>${esc(o.note)}</td><td><button onclick="apri('${i}')">Modifica</button></td></tr>`}).join('')+'</table>':'<span class=mut>nessuna offerta: inseriscine una qui sotto</span>';
 $('tpun').innerHTML='<table><tr><th>Mese</th><th>F1 €/kWh</th><th>F2 €/kWh</th><th>F3 €/kWh</th><th>Fonte</th></tr>'+Object.keys(j.pun).reverse().map(m=>{const p=j.pun[m];return `<tr><td>${m}</td><td>${n(p.F1)}</td><td>${n(p.F2)}</td><td>${n(p.F3)}</td><td>${esc(p.fonte||'')}</td></tr>`}).join('')+'</table>'}
function apri(i){const o=O[i];$('tit').textContent='Modifica: '+o.nome+' (la versione di prima resta nello storico)';$('o_nome').value=o.nome;$('o_fornitore').value=o.fornitore||'';$('o_tipo').value=o.tipo;
 $('o_molt').value=n(o.moltiplicatore);$('o_alfa').value=n(o.alfa);$('o_comp').value=n(o.componenti);$('o_pas').value=n(o.passanti);$('o_qf').value=n(o.quota_fissa);$('o_dal').value=o.valida_dal||'';$('o_note').value=o.note||'';$('o_rif').checked=!!o.riferimento;scrollTo(0,$('tit').offsetTop-20)}
function nuova(){$('tit').textContent='Nuova offerta';['o_nome','o_fornitore','o_dal','o_note'].forEach(x=>$(x).value='');$('o_molt').value='1';$('o_alfa').value='0';$('o_comp').value='0';$('o_pas').value='';$('o_qf').value='0'}
async function salva(){const r=await J('/api/offerte/salva',{method:'POST',body:JSON.stringify({nome:$('o_nome').value,fornitore:$('o_fornitore').value,tipo:$('o_tipo').value,moltiplicatore:$('o_molt').value,alfa:$('o_alfa').value,componenti:$('o_comp').value,passanti:$('o_pas').value===''?null:$('o_pas').value,quota_fissa:$('o_qf').value,valida_dal:$('o_dal').value,note:$('o_note').value,riferimento:$('o_rif').checked})});
 $('msg').textContent=r.errore||'offerta salvata';carica()}
async function pun(){const r=await J('/api/pun/salva',{method:'POST',body:JSON.stringify({mese:$('p_m').value,F1:$('p_1').value,F2:$('p_2').value,F3:$('p_3').value})});$('pm').textContent=r.errore||'mese aggiunto';carica()}
async function gme(){$('gm').textContent='leggo il sito del GME…';const r=await J('/api/pun/gme',{method:'POST',body:'{}'});$('gm').textContent=r.errore||(`mesi aggiunti: ${r.nuovi.join(', ')||'nessuno'} in ${r.secondi} s`+(r.errori.length?' · '+r.errori.join(' · '):''));carica()}
carica()</script>"""


# v1.8.0: pagina del link monouso creato dal bot Telegram (/carica <Comune>): le bollette arrivano qui, mai in chat
PAGINA_LINK = r"""<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><meta name=robots content=noindex><title>Carica bollette · Realized</title>
<style>body{font:16px -apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f3f5fb;color:#111827}main{max-width:620px;margin:0 auto;padding:18px}
h1{font-size:20px;color:#0b1fd6;margin:6px 0 4px}.box{background:#fff;border:1px solid #dde1e7;border-radius:12px;padding:14px;margin:12px 0}.mut{color:#4b5563;font-size:14px}
#drop{border:2px dashed #8aa4cf;border-radius:14px;background:#fff;padding:26px 14px;text-align:center;cursor:pointer}button{font:inherit;border:0;border-radius:10px;padding:12px 16px;background:#1e88e5;color:#fff;font-weight:600;width:100%;margin-top:10px;cursor:pointer}
button:disabled{background:#9db4cf}.r{padding:4px 0;border-bottom:1px solid #eef0f3;font-size:14px}.s{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}.verde{background:#2e9d52}.giallo{background:#e0a800}.rosso{background:#d0453b}
.err{background:#fdecea;border-color:#e3a39c}pre{white-space:pre-wrap;font:14px inherit}</style>
<main><h1>Carica le bollette · __COMUNE__</h1><div class=mut>Link per __NOME__ · vale fino alle __SCADE__ · si usa una volta sola</div>
__CORPO__</main>
<script>const COD="__COD__";const $=i=>document.getElementById(i);let F=[],fatti=0;
function el(){const L=$('lista');L.innerHTML=F.map((f,i)=>`<div class=r id=f${i}>${f.name.replace(/[<>&]/g,'')}</div>`).join('');$('vai').disabled=!F.length}
if($('fi')){$('drop').onclick=()=>$('fi').click();$('fi').onchange=e=>{F=[...e.target.files].filter(f=>/\.pdf$/i.test(f.name)||f.type=='application/pdf');el()};
['dragover','dragenter'].forEach(t=>$('drop').addEventListener(t,e=>e.preventDefault()));$('drop').addEventListener('drop',e=>{e.preventDefault();F=[...e.dataTransfer.files].filter(f=>/\.pdf$/i.test(f.name));el()})}
async function vai(){$('vai').disabled=true;$('fi').disabled=true;const t0=Date.now();
 for(let i=0;i<F.length;i++){const r=await(await fetch('/c/'+COD+'/carica?nome='+encodeURIComponent(F[i].name),{method:'POST',body:F[i]})).json();
  if(r.errore){$('esito').innerHTML='<div class="box err">'+r.errore+'</div>';return}
  $('f'+i).innerHTML=`<span class="s ${r.stato}"></span>${F[i].name.replace(/[<>&]/g,'')} <span class=mut>${r.esito||''}${r.comune?' · '+r.comune:''}</span>`;
  const s=(Date.now()-t0)/1000;$('prog').textContent=`${i+1} di ${F.length} · ${(s/(i+1)).toFixed(1)} s a bolletta · restano circa ${Math.round(s/(i+1)*(F.length-i-1))} s`}
 $('prog').textContent='Bollette lette. Creo il confronto (Excel e Report PDF): di solito meno di un minuto…';
 const r=await(await fetch('/c/'+COD+'/fine',{method:'POST',body:'{}'})).json();
 if(r.errore){$('esito').innerHTML='<div class="box err">'+r.errore+'</div>';return}
 $('prog').textContent=`Fatto in ${r.secondi} s.`;$('esito').innerHTML='<div class=box><pre>'+r.testo.replace(/[<>&]/g,'')+'</pre><b>Riceverai lo stesso esito, con l\'Excel e il Report PDF, nella chat del bot entro un minuto.</b> Puoi chiudere questa pagina.</div>'}
</script>"""


def pagina_link(cod):
    import html
    L = FT.leggi_link(cod); m = FT.controlla(L)
    e = lambda x: html.escape(str(x or ''))
    if m:
        corpo = f'<div class="box err">{e(m)}</div>'
    else:
        corpo = ('<div class=box><b>Solo PDF originali del fornitore</b> (non foto o scansioni). Vanno direttamente al server Realized, non passano da Telegram.'
                 '<div class=mut>Puoi caricare anche bollette di più POD dello stesso Comune insieme. Il confronto usa la bolletta più recente di ogni POD già in archivio.</div></div>'
                 '<div id=drop>Tocca qui per scegliere le bollette PDF<input id=fi type=file accept=".pdf,application/pdf" multiple hidden></div>'
                 '<div id=lista></div><button id=vai onclick="vai()" disabled>Carica e crea il confronto</button><p id=prog class=mut></p><div id=esito></div>')
    return (PAGINA_LINK.replace('__COMUNE__', e((L or {}).get('comune') or '-')).replace('__NOME__', e((L or {}).get('nome') or 'consulente'))
            .replace('__SCADE__', time.strftime('%H:%M', time.localtime((L or {}).get('scade', 0)))).replace('__COD__', e(cod)).replace('__CORPO__', corpo))



testo_esito = FT.testo_esito


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _s(self, corpo, tipo='text/html; charset=utf-8', codice=200, extra=None):
        if isinstance(corpo, str): corpo = corpo.encode()
        self.send_response(codice); self.send_header('Content-Type', tipo); self.send_header('Content-Length', str(len(corpo)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(corpo)

    def _j(self, x, codice=200): self._s(json.dumps(x, ensure_ascii=False, default=str), 'application/json; charset=utf-8', codice)

    def _corpo(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > MAX_FILE: raise ValueError('file troppo grande')
        return self.rfile.read(n) if n else b''

    def do_GET(self):
        cart = FE.cartella_fatture(); u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); p = u.path
        try:
            if p == '/': return self._s(vins(PAGINA, '/'))
            m = re.fullmatch(r'/c/([A-Za-z0-9_-]{20,64})', p)
            if m: return self._s(pagina_link(m.group(1)), extra={'Referrer-Policy': 'no-referrer'})
            if p == '/modelli':
                return self._s(vins(PAGINA_MODELLI.replace('__CAMPI__', json.dumps(CAMPI_STANDARD)).replace('__STD__', ''.join(f'<option value="{k}">' for k, _ in CAMPI_STANDARD)), '/modelli'))
            if p == '/api/stato': return self._j(stato_pagina(cart))
            if p == '/api/modelli':
                I = FA.indice(cart); cont = {}
                for v in I.values(): cont[v['dati'].get('modello')] = cont.get(v['dati'].get('modello'), 0) + 1
                nr = [{k: v.get(k) for k in ('sha', 'nome_originale', 'caricato')} for v in I.values() if not v['dati'].get('fornitore')]
                return self._j({'modelli': FE.modelli(cart), 'conteggi': cont, 'non_riconosciute': nr})
            if p.startswith('/api/testo/'): return self._j(testo_fattura(cart, p.rsplit('/', 1)[1]))
            if p.startswith('/pdf/'):
                v = FA.indice(cart).get(p.rsplit('/', 1)[1])
                if not v: return self._s('non trovata', codice=404)
                f = os.path.realpath(os.path.join(cart, v.get('archivio') or v.get('raw')))
                if not f.startswith(os.path.realpath(cart)): return self._s('no', codice=403)
                return self._s(open(f, 'rb').read(), 'application/pdf', extra={'Content-Disposition': 'inline; filename="%s"' % urllib.parse.quote(os.path.basename(f))})
            if p == '/vedi': return self._s(vins(pagina_vedi(cart, (q.get('f') or [''])[0]), '/'))
            if p == '/scarica':
                f = FA.percorso_uscita(cart, (q.get('f') or [''])[0])
                tipo = 'text/plain; charset=utf-8' if f.endswith('.txt') else 'application/pdf' if f.endswith('.pdf') else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                return self._s(open(f, 'rb').read(), tipo, extra={'Content-Disposition': "attachment; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(f))})
            if p == '/api/file': return self._j(FA.file_uscita(cart))
            if p == '/offerte': return self._s(vins(PAGINA_OFFERTE, '/offerte'))
            if p == '/api/offerte':
                P = FN.pun_fasce(cart)
                return self._j({'offerte': FA.offerte(cart), 'pun': {k: P[k] for k in sorted(P)[-24:]}})
            self._s('pagina non trovata', codice=404)
        except ValueError as e:
            self._s(str(e), 'text/plain; charset=utf-8', 404)
        except Exception as e:
            self._j({'errore': str(e)}, 500)

    def do_POST(self):
        cart = FE.cartella_fatture(); u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); p = u.path
        try:
            corpo = self._corpo()
            m = re.fullmatch(r'/c/([A-Za-z0-9_-]{20,64})/(carica|fine)', p)
            if m:       # v1.8.0: caricamento dal link monouso del bot Telegram
                try:
                    if m.group(2) == 'carica': return self._j(FT.carica_file(m.group(1), (q.get('nome') or ['bolletta.pdf'])[0], corpo))
                    es = FT.chiudi(m.group(1)); return self._j({'testo': testo_esito(es), 'secondi': es.get('secondi')})
                except PermissionError as e:
                    return self._j({'errore': str(e)}, 403)
            if p == '/api/carica':
                lid = (q.get('lotto') or [''])[0]
                if not re.fullmatch(r'[\dA-Za-z-]+', lid): return self._j({'errore': 'lotto non valido'}, 400)
                if not corpo.startswith(b'%PDF'): return self._j({'stato': 'rosso', 'esito': 'non è un PDF', 'note': ['il file non è un PDF']})
                v = FA.salva_caricato(cart, lid, (q.get('nome') or ['fattura.pdf'])[0], corpo)
                return self._j({k: v.get(k) for k in ('sha', 'stato', 'esito', 'note', 'secondi')})
            d = json.loads(corpo or b'{}')
            if p == '/api/crea':
                o = FA.offerte(cart).get(d.get('offerta') or '') if d.get('offerta') else None
                out, n, log = FA.compila_xlsx(cart, d.get('comune') or '', o)
                return self._j({'file': os.path.basename(out), 'registro': os.path.basename(log), 'pod': n})
            m = re.fullmatch(r'/api/lotto/([\dA-Za-z-]+)/chiudi', p)
            if m:
                f = FA.log_lotto(cart, m.group(1)); return self._j({'file': os.path.basename(f) if f else ''})
            if p == '/api/lotto/nuovo': return self._j({'id': FA.nuovo_lotto(cart, d.get('nota', ''))})
            if p == '/api/correggi': FA.correggi(cart, d['sha'], d['campo'], d.get('valore')); return self._j({'ok': True})
            if p == '/api/leggi-raw':
                lid, n = FA.leggi_cartella_raw(cart); f = FA.log_lotto(cart, lid) if lid else ''
                return self._j({'lotto': lid, 'n': n, 'registro': os.path.basename(f) if f else ''})
            if p == '/api/rielabora':
                n, s = FA.rielabora(cart, not d.get('tutte')); return self._j({'n': n, 'secondi': s})
            if p == '/api/impostazioni':
                imp = {k: d[k] for k in FE.IMPOSTAZIONI_BASE if k in d}
                FE.scrivi_json(os.path.join(cart, 'impostazioni.json'), FE.impostazioni(cart) | imp); return self._j({'ok': True})
            if p == '/api/attivita/xlsx': return self._j({'file': os.path.basename(FA.attivita_xlsx(cart, d.get('chiavi')))})
            if p == '/api/offerte/salva': return self._j({'id': FA.salva_offerta(cart, d)})
            if p == '/api/pun/salva':
                PUN.aggiungi_a_mano(cart, d.get('mese'), d.get('F1'), d.get('F2'), d.get('F3')); return self._j({'ok': True})
            if p == '/api/pun/gme':
                t0 = time.time(); n, e = PUN.aggiorna(cart); return self._j({'nuovi': n, 'errori': e, 'secondi': round(time.time() - t0, 1)})
            if p == '/api/modelli/prova': return self._j(prova_modello(cart, d.get('modello') or {}, d.get('sha') or ''))
            if p == '/api/modelli/salva':
                m = d.get('modello') or {}
                for x in m.get('riconosci', []): re.compile(x)
                for k, s in (m.get('campi') or {}).items():
                    rx = FE.regex_campo(s)
                    if rx: re.compile(rx)
                return self._j({'nome': FE.salva_modello(cart, m.get('_nome') or m.get('fornitore', 'nuovo').split()[0], m)})
            self._j({'errore': 'azione sconosciuta'}, 404)
        except Exception as e:
            self._j({'errore': str(e)}, 500)


if __name__ == '__main__':
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 9003
    os.makedirs(FE.cartella_fatture(), exist_ok=True)
    import piattaforma
    piattaforma.ServerTailnet((piattaforma.BIND, porta), H).serve_forever()     # solo questo computer e la tailnet
