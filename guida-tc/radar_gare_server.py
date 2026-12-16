import glob
"""VinS Realized · Mappa dei NUOVI AVVISI per la fornitura di energia elettrica (Italia): mappa, filtri, tabella con link.
Legge dati/radar-gare.json (costruito da radar_gare.py). Il pulsante «Aggiorna» rilegge i siti dei Comuni della regione scelta (default Campania),
TED e i dettagli, poi ricostruisce il radar. Uso: python3 radar_gare_server.py [porta=9905]  ->  http://127.0.0.1:9905"""
import os, sys, json, time, threading, subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); RADAR = os.path.join(DATI, 'radar-gare.json')
STATO = {'in_corso': False, 'fase': '', 'inizio': 0, 'esito': ''}
PAGINA = r"""<!doctype html><html lang=it><meta charset=utf-8><script>/* v1.80.1: colonne trascinabili, ordine salvato */
function colonne(trId,tbId,key){const tr=document.getElementById(trId),tb=document.getElementById(tbId),n=tr.children.length;
let o=JSON.parse(localStorage[key]||'null');if(!o||o.length!=n)o=[...Array(n).keys()];
const tag=r=>{if(!r.dataset.ok){[...r.children].forEach((c,i)=>c.dataset.i=i);r.dataset.ok=1}};
const ap=r=>{tag(r);if(r.children.length!=n)return;const c=[...r.children];o.forEach(i=>r.appendChild(c.find(x=>x.dataset.i==i)))};
const tutto=()=>{ap(tr);[...tb.rows].forEach(ap)};tag(tr);
[...tr.children].forEach(th=>{th.draggable=true;th.title=(th.title?th.title+' · ':'')+'trascina per spostare la colonna';
th.ondragstart=e=>e.dataTransfer.setData('text',th.dataset.i);th.ondragover=e=>e.preventDefault();
th.ondrop=e=>{e.preventDefault();const a=+e.dataTransfer.getData('text'),b=+th.dataset.i;if(a==b)return;o=o.filter(x=>x!=a);o.splice(o.indexOf(b),0,a);localStorage[key]=JSON.stringify(o);tutto()}});
new MutationObserver(()=>[...tb.rows].forEach(r=>{if(!r.dataset.ok)ap(r)})).observe(tb,{childList:true});tutto();
window['reset_'+key]=()=>{delete localStorage[key];location.reload()}}</script><title>Radar avvisi · nuovo fornitore elettrico</title>
<link rel=stylesheet href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js">document.addEventListener('click',e=>document.querySelectorAll('details.ms[open]').forEach(d=>{if(!d.contains(e.target))d.open=false}));</script>
<style>body{font:14px -apple-system,sans-serif;margin:0;background:#0f1419;color:#e6e6e6}header{padding:12px 18px}h1{font-size:19px;margin:0}small{color:#8b98a5}
#mappa{height:55vh;margin:0 18px;border-radius:10px}.f{padding:8px 18px}button,select,input{background:#2a3542;color:#e6e6e6;border:0;border-radius:8px;padding:7px 12px;margin:2px;font-size:13px}
button.on{background:#3b9eff;color:#fff}.t{margin:10px 18px 30px;overflow:auto}table{border-collapse:collapse;width:100%}td,th{padding:6px 8px;border-bottom:1px solid #2a3542;text-align:left;vertical-align:top}
th[data-k]{cursor:pointer;user-select:none}th[data-k]:hover{color:#e6e6e6}th{color:#8b98a5;font-weight:500;position:sticky;top:0;background:#0f1419}a{color:#6cb6ff}.b{display:inline-block;padding:1px 7px;border-radius:9px;font-size:12px}.attiva{background:#1f8f4a}.recente{background:#b7791f}.scaduta{background:#7a3030}.storica{background:#444}a.tl{color:inherit;text-decoration:none}a.tl:hover{text-decoration:underline;color:#6cb4ff}.ms{display:inline-block;position:relative;vertical-align:middle}.ms summary{list-style:none;cursor:pointer;background:#1e2633;border:1px solid #33405a;border-radius:8px;padding:7px 28px 7px 12px;min-width:150px;max-width:260px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ms summary::after{content:'▾';position:absolute;right:10px}.ms>div{position:absolute;z-index:2000;background:#1e2633;border:1px solid #33405a;border-radius:8px;padding:6px 10px;max-height:340px;overflow:auto;min-width:240px;margin-top:4px}.ms label{display:block;padding:3px 0;cursor:pointer;white-space:nowrap}.ms .mt a{color:#6cb4ff}</style>
<style>#pn{position:fixed;top:0;right:0;width:46vw;max-width:760px;height:100vh;background:#141b22;box-shadow:-6px 0 18px #0008;z-index:2000;display:none;flex-direction:column}
#pn.ap{display:flex}#pn .tt{display:flex;gap:4px;align-items:center;padding:10px 12px;border-bottom:1px solid #2a3542}#pn .tt b{flex:1;font-size:16px}#pnc{flex:1;overflow:auto;padding:12px 16px}#pn iframe{flex:1;border:0;background:#fff;width:100%}
.sc{background:none;border:1px solid #3b9eff;color:#6cb6ff;padding:0 6px;font-size:12px;margin-left:4px;cursor:pointer}.kv td{border:0;padding:3px 6px}.kv td:first-child{color:#8b98a5;width:38%}.sem{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}</style>
<div id=pn><div class=tt><b id=pnt></b><button id=t1 onclick="vista('radar')">📡 Scheda radar</button><button id=t2 onclick="vista('mappa')">🗺 Scheda mappa 9903</button><button onclick="window.open(U9903+'/scheda/'+PI,'_blank')" title="apri in una nuova finestra">↗</button><button onclick="document.getElementById('pn').classList.remove('ap')">✕</button></div><div id=pnc></div><iframe id=pnf style="display:none"></iframe></div>
<header><h1>Radar avvisi · nuovo fornitore di energia elettrica</h1><small id=sub></small> <a href="/scadenze" style="margin-left:12px">⏳ Scadenze contratti</a> <a href="/guida" style="margin-left:12px">📘 Guida</a> <button onclick="reset_col_avvisi()" title="riporta le colonne all'ordine iniziale">↺ colonne</button></header><script>addEventListener('load',()=>colonne('th','tb','col_avvisi'))</script>
<div class=f><span id=bs></span> <details class=ms id=ft><summary>tutti i tipi</summary><div></div></details> <details class=ms id=fr><summary>tutte le regioni</summary><div></div></details>
<select id=fp onchange=ag() title="periodo di pubblicazione"><option value="">tutto il periodo</option><option value=3>ultimi 3 giorni</option><option value=7>ultimi 7 giorni</option><option value=mese>mese corrente</option><option value=15>ultimi 15 giorni</option><option value=30>ultimi 30 giorni</option><option value=60>ultimi 60 giorni</option><option value=m2>ultimi 2 mesi (dal 1° del mese scorso)</option></select> <button id=bl onclick="legTgl()" title="mostra o nascondi la legenda">🗺 Legenda</button> <input id=q placeholder="cerca ente o testo" oninput=ag()> <button id=ba onclick=agg(false) style="background:#1f8f4a;color:#fff;font-weight:600">⟳ Aggiorna il radar a oggi</button> per <select id=rg><option value=Campania>Campania</option><option value=ITALIA>tutta Italia (lungo)</option><option>Basilicata</option><option>Molise</option><option>Calabria</option><option>Puglia</option><option>Lazio</option><option>Abruzzo</option></select> <button onclick=agg(true) title="ricalcola subito dai dati già scaricati, senza rileggere i siti">solo ricalcola</button> <small id=st></small></div>
<div id=mappa></div><div class=t><table><thead><tr id=th><th data-k=stato>Stato</th><th data-k=tipo>Tipo</th><th data-k=ente>Ente</th><th data-k=pubblicato>Pubblicato</th><th data-k=scadenza title="scadenza della gara o termine entro cui rispondere (offerte, istanze, manifestazioni, preventivi), letto nell'atto e negli allegati">Scadenza / termine</th><th data-k=importo>Importo</th><th data-k=cig>CIG</th><th data-k=titolo>Titolo</th><th>Link</th></tr></thead><tbody id=tb></tbody></table></div>
<script>let SK='',SD=1;const ORD={attiva:0,recente:1,scaduta:2,storica:3};
function ord(k){if(SK==k)SD=-SD;else{SK=k;SD=1}ag()}
document.querySelectorAll('#th th[data-k]').forEach(h=>h.onclick=()=>ord(h.dataset.k));
let D=[],ST=new Set(['attiva','recente']),M,L1;const COL={attiva:'#22c55e',recente:'#f59e0b',scaduta:'#ef4444',storica:'#9ca3af'};
function eur(x){return x?Number(x).toLocaleString('it-IT',{maximumFractionDigits:0})+' €':''}
function it(d){return d?d.split('-').reverse().join('/'):''}
async function carica(){const j=await (await fetch('/dati')).json();D=j.voci||[];document.getElementById('sub').textContent='radar aggiornato il '+(j.aggiornato||'mai').replace('T',' alle ')+' · oggi è '+new Date().toLocaleDateString('it-IT')+' · '+D.length+' voci · ultimi '+(j.giorni||'')+' giorni';
const tp=[...new Set(D.map(x=>x.tipo))].sort(),rg=[...new Set(D.map(x=>x.regione).filter(Boolean))].sort();
msInit('ft',tp,'tutti i tipi','tipi');msInit('fr',rg,'tutte le regioni','regioni');ag()}
function msInit(id,v,tutti,pl){const e=document.getElementById(id),sel=new Set(JSON.parse(localStorage.getItem('radar-'+id)||'[]').filter(t=>v.includes(t)));e.dataset.tutti=tutti;e.dataset.pl=pl;e.querySelector('div').innerHTML='<label class=mt><a href=# onclick="msTutti(\''+id+'\');return false">tutti</a></label>'+v.map(t=>`<label><input type=checkbox value="${t}" ${sel.has(t)?'checked':''} onchange="msCambia('${id}')"> ${t}</label>`).join('');msEt(id)}
function msVal(id){return new Set([...document.querySelectorAll('#'+id+' input:checked')].map(i=>i.value))}
function msEt(id){const e=document.getElementById(id),s=[...msVal(id)];e.querySelector('summary').textContent=!s.length?e.dataset.tutti:s.length<3?s.join(', '):s.length+' '+e.dataset.pl;localStorage.setItem('radar-'+id,JSON.stringify(s))}
function msCambia(id){msEt(id);ag()}
function msTutti(id){document.querySelectorAll('#'+id+' input').forEach(i=>i.checked=false);msCambia(id)}
function dalP(v){if(!v)return '';const o=new Date(),z=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');if(v=='mese')return z(new Date(o.getFullYear(),o.getMonth(),1));if(v=='m2')return z(new Date(o.getFullYear(),o.getMonth()-1,1));const d=new Date(o);d.setDate(d.getDate()-(+v));return z(d)}
const U9903=location.protocol+'//'+location.hostname+':9903';let PI='',PV='radar';
function scheda(ipa){if(!ipa)return;PI=ipa;document.getElementById('pn').classList.add('ap');vista(PV)}
function vista(v){PV=v;document.getElementById('t1').className=v=='radar'?'on':'';document.getElementById('t2').className=v=='mappa'?'on':'';const c=document.getElementById('pnc'),f=document.getElementById('pnf');
 if(v=='mappa'){c.style.display='none';f.style.display='block';if(f.dataset.i!=PI){f.src=U9903+'/scheda/'+PI;f.dataset.i=PI}return}
 f.style.display='none';c.style.display='block';const A=D.filter(x=>x.ipa==PI).sort((a,b)=>(b.pubblicato||'').localeCompare(a.pubblicato||''));document.getElementById('pnt').textContent=(A[0]||{}).ente||PI;
 const cnt={};A.forEach(x=>cnt[x.stato]=(cnt[x.stato]||0)+1);
 c.innerHTML='<p>⏳ dati del Comune…</p>';
 fetch('/sintesi/'+PI).then(r=>r.json()).then(s=>{const e=v=>v==null||v===''?'—':v,col={rosso:'#e5534b',giallo:'#e0a100',verde:'#2ea043'};
  if(s.nome)document.getElementById('pnt').textContent=s.nome+' ('+e(s.provincia)+')';
  const sp=s.spesa||{},s26=s.spesa2026||{};
  let h=s.errore?'<p>⚠️ '+s.errore+'</p>':'<table class=kv>'+
  '<tr><td>Punteggio</td><td><span class=sem style="background:'+col[s.semaforo]+'"></span><b>'+s.punteggio+'</b></td></tr>'+
  '<tr><td>Abitanti · regione</td><td>'+e(s.abitanti&&s.abitanti.toLocaleString('it-IT'))+' · '+e(s.regione||(A[0]||{}).regione)+'</td></tr>'+
  '<tr><td>Come compra</td><td>'+e(s.canale)+' · '+e(s.nAffDiretti)+' diretti, '+e(s.nConvenzioni)+' convenzioni, '+e(s.nGare)+' gare</td></tr>'+
  '<tr><td>Consip</td><td>'+(s.consip?'in convenzione':'non risulta')+'</td></tr>'+
  '<tr><td>Ultimo fornitore EE</td><td>'+e(s.fornitore)+(s.nContrattiEE?' · '+s.nContrattiEE+' contratti':'')+'</td></tr>'+
  '<tr><td>Spesa energia SIOPE</td><td>'+['2023','2024','2025'].map(a=>a+': '+eur(sp[a])).join(' · ')+(s26.tot?'<br>2026 parziale: '+eur(s26.tot)+' (fino al mese '+s26.fino+')':'')+'</td></tr>'+
  '<tr><td>Qualificazione ANAC</td><td>'+e(s.qualificazione)+'</td></tr>'+
  '<tr><td>Come rivolgersi</td><td>'+e(s.comeRivolgersi)+'</td></tr>'+
  '<tr><td>Contatti</td><td>'+[s.pec&&'PEC '+s.pec,s.mail,s.sito&&'<a href="'+(s.sito.startsWith('http')?s.sito:'https://'+s.sito)+'" target=_blank>sito</a>'].filter(Boolean).join(' · ')+'</td></tr></table>';
  h+='<h3 style="margin:14px 0 6px">Avvisi nel radar ('+A.length+'): '+Object.entries(cnt).map(([k,v])=>k+' '+v).join(' · ')+'</h3>'+
  A.map(x=>'<p style="margin:6px 0"><span class="b '+x.stato+'">'+x.stato+'</span> <b>'+it(x.pubblicato)+'</b> · '+x.tipo+(x.importo?' · '+eur(x.importo):'')+(x.cig?' · CIG '+x.cig:'')+'<br>'+x.titolo.slice(0,220)+(x.link?' <a href="'+lnk(x)+'" target=_blank>apri</a>':'')+'</p>').join('');
  c.innerHTML=h})}
const CAT_ACQ=[['cattuale','#2563eb','Consip / convenzione regionale attuale'],['cpassato','#93c5fd','Consip / convenzione regionale passata'],['salvc','#ea580c','In salvaguardia — confermata'],['salvp','#fdba74','In salvaguardia — probabile'],['libero','#e5e7eb','Né Consip né salvaguardia']];
const COL_DEC=['#cbd5e1','#93c5fd','#38bdf8','#2dd4bf','#4ade80','#a3e635','#facc15','#fb923c','#ef4444','#b91c1c'];
const CAN={diretto:['Affidamenti diretti','#111827'],consip:['Consip / convenzione','#1d4ed8'],gara:['Gare','#7c3aed'],nessuno:['Nessun CIG energia','#6b7280']};
let CM={},LEG=JSON.parse(localStorage.getItem('radar-leg')||'{"on":true,"modo":"stato","off":[]}');LEG.off=new Set(LEG.off||[]);let LC=null;
function legSalva(){localStorage.setItem('radar-leg',JSON.stringify({on:LEG.on,modo:LEG.modo,off:[...LEG.off]}))}
function legTgl(){LEG.on=!LEG.on;legSalva();legDisegna()}
function legModo(m){LEG.modo=m;LEG.off.clear();legSalva();ag()}
function legOff(k){LEG.off.has(k)?LEG.off.delete(k):LEG.off.add(k);legSalva();ag()}
function catDi(x){const c=CM[x.ipa];if(LEG.modo=='stato')return[x.stato];if(!c)return['nd'];if(LEG.modo=='acq')return c.acq;if(LEG.modo=='punti')return['d'+Math.min(9,Math.floor(c.p/10))];if(LEG.modo=='can')return[c.can];if(LEG.modo=='pref')return[c.pref?'pref':'nopref'];return['nd']}
function colDi(x){const k=catDi(x)[0];if(LEG.modo=='stato')return COL[k];if(k=='nd')return'#555';if(LEG.modo=='acq')return(CAT_ACQ.find(a=>a[0]==k)||[,'#555'])[1];if(LEG.modo=='punti')return COL_DEC[+k.slice(1)];if(LEG.modo=='can')return(CAN[k]||[,'#555'])[1];return k=='pref'?'#facc15':'#64748b'}
function lnk(x){return (x.origine=='albo/archivio')?'/atto?id='+encodeURIComponent(x.id):pag(x.link)}
function sb(x){if(x.nota_termine)return ` <span title="termine per rispondere, letto nell'atto:\n${x.nota_termine.replace(/"/g,'´')}" style="cursor:help;color:#6cb4ff">ⓘ</span>`;if(x.termine=='nessun termine per rispondere'&&!x.scadenza)return ` <small title="atto e allegati letti: nessun termine per rispondere (determina, adesione, impegno…)" style="opacity:.5;cursor:help">nessun termine</small>`;if(x.termine=='allegati non letti'&&!x.scadenza)return ` <small title="il testo dell'atto non è più scaricabile dall'albo (fine pubblicazione) o è protetto: termine da controllare aprendo l'atto" style="opacity:.5;cursor:help">da controllare</small>`;return ''}
function vb(x){if(!x.verifica)return '';const ok=x.verifica=='verificato';return ` <span title="${ok?'date e importo letti sulla pagina dell\'avviso':'⚠ '+x.verifica+': data di pubblicazione = giorno in cui il radar ha trovato l\'avviso'}${x.nota_verifica?'\n'+x.nota_verifica.replace(/"/g,'´'):''}" style="cursor:help;color:${ok?'#3ecf6e':'#f0a020'}">${ok?'✓':'⚠'}</span>`}
function pag(u){return (u||'').replace(/\/(csv|xls|xlsx|json)\?anno=\d+$/,'').replace(/\/csv$/,'')}
function visibile(x){return !catDi(x).every(k=>LEG.off.has(k))}
function legVoci(){const n={};D.filter(x=>ST.has(x.stato)).forEach(x=>catDi(x).forEach(k=>n[k]=(n[k]||0)+1));
 let v=LEG.modo=='stato'?['attiva','recente','scaduta','storica'].map(k=>[k,COL[k],k]):LEG.modo=='acq'?CAT_ACQ:LEG.modo=='punti'?COL_DEC.map((c,i)=>['d'+i,c,'punteggio '+i*10+'–'+(i*10+9)]):LEG.modo=='can'?Object.entries(CAN).map(([k,[t,c]])=>[k,c,t]):[['pref','#facc15','⭐ cliente preferito (salvaguardia / fuori Consip)'],['nopref','#64748b','altri Comuni']];
 if(LEG.modo!='stato')v=v.concat([['nd','#555','Comune non presente nella mappa 9903']]);return v.map(([k,c,t])=>[k,c,t,n[k]||0])}
function legDisegna(){document.getElementById('bl').className=LEG.on?'on':'';if(!LC){LC=L.control({position:'bottomright'});LC.onAdd=()=>{const d=L.DomUtil.create('div');L.DomEvent.disableClickPropagation(d);L.DomEvent.disableScrollPropagation(d);return d};LC.addTo(M)}
 const el=LC.getContainer();if(!LEG.on){el.style.display='none';return}el.style.display='block';
 el.innerHTML='<div style="background:#141b22ee;color:#e6e6e6;padding:9px 11px;border-radius:8px;font:12px/1.5 -apple-system,sans-serif;max-width:290px;box-shadow:0 2px 8px #0008"><div style="display:flex;justify-content:space-between;gap:8px"><b>Legenda</b><a href="#" onclick="legTgl();return false" style="color:#8b98a5">✕</a></div>'+
 '<select onchange="legModo(this.value)" style="width:100%;margin:5px 0">'+[['stato','Stato dell’avviso'],['acq','Come compra l’energia (mappa 9903)'],['punti','Punteggio del Comune (mappa 9903)'],['can','Come compra · CIG ANAC (mappa 9903)'],['pref','Clienti preferiti (mappa 9903)']].map(([k,t])=>'<option value='+k+(LEG.modo==k?' selected':'')+'>'+t+'</option>').join('')+'</select>'+
 legVoci().map(([k,c,t,n])=>'<div onclick="legOff(\''+k+'\')" style="cursor:pointer;'+(LEG.off.has(k)?'opacity:.35;text-decoration:line-through':'')+'"><span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:'+c+';margin-right:6px;border:1px solid #fff4"></span>'+t+' <small>('+n+')</small></div>').join('')+
 '<small style="color:#8b98a5">clic su una voce per nasconderla'+(LEG.off.size?' · <a href="#" onclick="LEG.off.clear();legSalva();ag();return false">mostra tutto</a>':'')+'</small></div>'}
fetch('/comuni').then(r=>r.json()).then(d=>{CM=d;ag()});
function bs(){const c={};D.forEach(x=>c[x.stato]=(c[x.stato]||0)+1);document.getElementById('bs').innerHTML=['attiva','recente','scaduta','storica'].map(s=>`<button class="${ST.has(s)?'on':''}" onclick="tg('${s}')">${s} (${c[s]||0})</button>`).join('')}
function tg(s){ST.has(s)?ST.delete(s):ST.add(s);ag()}
function ag(){bs();const t=msVal('ft'),r=msVal('fr'),q=document.getElementById('q').value.toLowerCase();
const DA=dalP(document.getElementById('fp').value);const F=D.filter(x=>(!DA||(x.pubblicato||'')>=DA)&&ST.has(x.stato)&&(!t.size||t.has(x.tipo))&&(!r.size||r.has(x.regione))&&(!q||(x.ente+' '+x.titolo).toLowerCase().includes(q)));
if(!M){M=L.map('mappa').setView([41.5,13],6);L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap'}).addTo(M);L1=L.layerGroup().addTo(M)}
if(SK){F.sort((a,b)=>{let x=a[SK],y=b[SK];if(SK=='stato'){x=ORD[x];y=ORD[y]}else if(SK=='importo'){x=x==null?-1:+x;y=y==null?-1:+y}else{x=(x||'')+'';y=(y||'')+'';if(!x&&y)return 1;if(x&&!y)return -1;return SD*x.localeCompare(y,'it')}return SD*(x-y)})}
document.querySelectorAll('#th th[data-k]').forEach(h=>h.textContent=h.textContent.replace(/ [▲▼]$/,'')+(h.dataset.k==SK?(SD>0?' ▲':' ▼'):''));
L1.clearLayers();legDisegna();F.forEach(x=>{if(x.lat&&x.lng&&visibile(x))L.circleMarker([x.lat,x.lng],{radius:x.stato=='attiva'?9:6,color:LEG.modo=='stato'?COL[x.stato]:'#fff',weight:LEG.modo=='stato'?3:1.5,fillColor:colDi(x),fillOpacity:.85}).bindPopup(`<b>${x.ente}</b>${x.ipa?` <a href="#" onclick="scheda('${x.ipa}');return false">📇 scheda</a>`:''}<br>${x.tipo} · ${x.stato}<br>pubblicato ${it(x.pubblicato)}${x.scadenza?' · scade '+it(x.scadenza):''}<br>${eur(x.importo)}<br>${x.titolo.slice(0,160)}<br><a href="${lnk(x)}" target=_blank>apri la pagina</a>`).addTo(L1)});
const FT=F.filter(visibile);document.getElementById('tb').innerHTML=FT.slice(0,600).map(x=>`<tr><td><span class="b ${x.stato}">${x.stato}</span></td><td>${x.tipo}</td><td>${x.ente}${x.ipa?`<button class=sc onclick="scheda('${x.ipa}')" title="scheda del Comune">📇</button>`:''}<br><small>${x.provincia||''} ${x.regione||''}</small></td><td>${it(x.pubblicato)}${vb(x)}</td><td>${it(x.scadenza)}${sb(x)}</td><td>${eur(x.importo)}</td><td>${x.cig||''}</td><td>${x.link?`<a class=tl href="${lnk(x)}" target=_blank title="apri la pubblicazione sul web">${x.titolo.slice(0,200)}</a>`:x.titolo.slice(0,200)}</td><td>${x.link?`<a href="${lnk(x)}" target=_blank>apri</a>`:''}</td></tr>`).join('')+(FT.length>600?`<tr><td colspan=9>… altre ${FT.length-600} voci: restringi i filtri</td></tr>`:'')}
async function agg(solo){await fetch('/aggiorna',{method:'POST',body:JSON.stringify({regione:document.getElementById('rg').value,solo:solo})});st()}
async function st(){const s=await (await fetch('/stato')).json();document.getElementById('st').textContent=s.in_corso?('⏳ '+s.fase+' · '+Math.round(Date.now()/1000-s.inizio)+' s'):(s.esito||'');document.getElementById('ba').disabled=s.in_corso;if(s.in_corso)setTimeout(st,3000);else if(s.esito)carica()}
carica();st()</script></html>"""


def stati_a_oggi(d):
    """v2.20.0: lo stato di ogni avviso si ricalcola con la data di oggi a ogni lettura (stessa regola di radar_gare.stato_di),
    così un avviso non resta «attiva» dopo la scadenza né «recente» oltre i 60 giorni se il radar non è stato ricostruito."""
    import datetime
    oggi = datetime.date.today()
    for x in d.get('voci', []):
        scad, pub = x.get('scadenza') or '', x.get('pubblicato') or ''
        if scad: x['stato'] = 'attiva' if scad >= oggi.isoformat() else 'scaduta'
        else:
            try: x['stato'] = 'recente' if pub and (oggi - datetime.date.fromisoformat(pub[:10])).days <= 60 else 'storica'
            except ValueError: pass
    d['stati_al'] = oggi.isoformat()
    return d


def regioni_italia():
    R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
    return ['Campania'] + sorted({c.get('regione') for c in R if c.get('regione')})


def esegui(regione, solo=False):
    STATO.update(in_corso=True, inizio=time.time(), esito='', fase='avvio')
    try:
        passi = []
        if not solo:
            passi.append(('TED (gare europee)', ['python3', 'gare_energia.py', '14']))
            for r in (regioni_italia() if regione == 'ITALIA' else [regione]):
                passi.append((f'siti dei Comuni · {r}', ['python3', 'gare_siti_comuni.py', r]))
            passi.append(('lettura delle pagine trovate', ['python3', 'gare_dettaglio.py']))
        passi.append(('costruzione del radar', ['python3', 'radar_gare.py', '240']))
        passi.append(('verifica di date e importi sulle pagine', ['python3', 'radar_atti.py', 'verifica']))
        passi.append(('termini per rispondere negli atti', ['python3', 'radar_atti.py', 'termini', '120']))
        passi.append(('radar con le verifiche', ['python3', 'radar_gare.py', '240']))
        for nome, cmd in passi:
            STATO['fase'] = nome; subprocess.run(cmd, cwd=QUI, capture_output=True, text=True, timeout=14400)
        STATO['esito'] = 'aggiornato il ' + time.strftime('%d/%m/%Y alle %H:%M')
    except Exception as e:
        STATO['esito'] = 'errore: ' + str(e)[:80]
    STATO['in_corso'] = False


_CM = {'t': 0, 'd': {}}
def comuni():
    if time.time() - _CM['t'] < 600 and _CM['d']: return _CM['d']
    import urllib.request
    try: D = json.loads(urllib.request.urlopen('http://127.0.0.1:9903/api/realized/mappa', timeout=90).read())
    except Exception: return _CM['d'] or {}
    out = {}
    for c in D.get('comuni') or []:
        a = c.get('stAcq') or {}; acq = []
        if a.get('consip') == 'attuale': acq.append('cattuale')
        elif a.get('consip') == 'passato': acq.append('cpassato')
        if a.get('salv') == 'confermata': acq.append('salvc')
        elif a.get('salv') == 'probabile': acq.append('salvp')
        out[c['ipa']] = {'p': float(c.get('punteggio') or 0), 'acq': acq or ['libero'], 'can': c.get('canale') or 'nessuno', 'pref': bool((c.get('epc') or {}).get('preferito')), 'parz': bool(a.get('parziale'))}
    _CM.update(t=time.time(), d=out); return out


def sintesi(ipa):
    import re
    ipa = re.sub(r'[^a-z0-9_]', '', ipa.lower())
    try:
        import scheda_comune as SC
        d = SC.dati(ipa)
    except Exception as e:
        return {'errore': 'scheda non disponibile: %s' % str(e)[:80]}
    if not d: return {'errore': 'Comune non trovato nei dati del 9903'}
    c, E, prof, qual = d['c'], d['E'] or {}, d['prof'] or {}, d['qual'] or {}
    p = float((c.get('buonComune') or {}).get('punteggio') or 0)
    return {'nome': c.get('nome'), 'provincia': c.get('provincia'), 'regione': c.get('regione'), 'abitanti': c.get('abitanti'),
            'punteggio': round(p), 'semaforo': 'rosso' if p < 20 else 'giallo' if p < 40 else 'verde',
            'canale': prof.get('canaleNome'), 'comeRivolgersi': prof.get('comeRivolgersi'), 'nAffDiretti': prof.get('nAffDiretti'), 'nConvenzioni': prof.get('nConvenzioni'), 'nGare': prof.get('nGare'),
            'consip': bool(E.get('consip')), 'fornitore': E.get('fornitoreUltimo'), 'nContrattiEE': E.get('nContrattiEE'), 'prossimaScadenza': E.get('prossimaScadenza'),
            'spesa': d.get('sp') or {}, 'spesa2026': d.get('sp26') or {}, 'qualificazione': qual.get('testo'),
            'pec': c.get('pec'), 'mail': c.get('mail'), 'sito': c.get('sito'), 'indirizzo': c.get('indirizzo'), 'note': (E.get('note') or [])[:3], 'ipa': ipa}


SCADENZE = r"""<!doctype html><html lang=it><meta charset=utf-8><title>Radar · Scadenze contratti energia</title><script>/* v1.80.1: colonne trascinabili, ordine salvato */
function colonne(trId,tbId,key){const tr=document.getElementById(trId),tb=document.getElementById(tbId),n=tr.children.length;
let o=JSON.parse(localStorage[key]||'null');if(!o||o.length!=n)o=[...Array(n).keys()];
const tag=r=>{if(!r.dataset.ok){[...r.children].forEach((c,i)=>c.dataset.i=i);r.dataset.ok=1}};
const ap=r=>{tag(r);if(r.children.length!=n)return;const c=[...r.children];o.forEach(i=>r.appendChild(c.find(x=>x.dataset.i==i)))};
const tutto=()=>{ap(tr);[...tb.rows].forEach(ap)};tag(tr);
[...tr.children].forEach(th=>{th.draggable=true;th.title=(th.title?th.title+' · ':'')+'trascina per spostare la colonna';
th.ondragstart=e=>e.dataTransfer.setData('text',th.dataset.i);th.ondragover=e=>e.preventDefault();
th.ondrop=e=>{e.preventDefault();const a=+e.dataTransfer.getData('text'),b=+th.dataset.i;if(a==b)return;o=o.filter(x=>x!=a);o.splice(o.indexOf(b),0,a);localStorage[key]=JSON.stringify(o);tutto()}});
new MutationObserver(()=>[...tb.rows].forEach(r=>{if(!r.dataset.ok)ap(r)})).observe(tb,{childList:true});tutto();
window['reset_'+key]=()=>{delete localStorage[key];location.reload()}}</script><style>body{font:14px -apple-system,sans-serif;margin:0;background:#0f1419;color:#e6e6e6}header{padding:12px 18px}h1{font-size:19px;margin:0}small{color:#8b98a5}
#mappa{height:55vh;margin:0 18px;border-radius:10px}.f{padding:8px 18px}button,select,input{background:#2a3542;color:#e6e6e6;border:0;border-radius:8px;padding:7px 12px;margin:2px;font-size:13px}
button.on{background:#3b9eff;color:#fff}.t{margin:10px 18px 30px;overflow:auto}table{border-collapse:collapse;width:100%}td,th{padding:6px 8px;border-bottom:1px solid #2a3542;text-align:left;vertical-align:top}
th[data-k]{cursor:pointer;user-select:none}th[data-k]:hover{color:#e6e6e6}th{color:#8b98a5;font-weight:500;position:sticky;top:0;background:#0f1419}a{color:#6cb6ff}.b{display:inline-block;padding:1px 7px;border-radius:9px;font-size:12px}.attiva{background:#1f8f4a}.recente{background:#b7791f}.scaduta{background:#7a3030}.storica{background:#444}a.tl{color:inherit;text-decoration:none}a.tl:hover{text-decoration:underline;color:#6cb4ff}.ms{display:inline-block;position:relative;vertical-align:middle}.ms summary{list-style:none;cursor:pointer;background:#1e2633;border:1px solid #33405a;border-radius:8px;padding:7px 28px 7px 12px;min-width:150px;max-width:260px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ms summary::after{content:'▾';position:absolute;right:10px}.ms>div{position:absolute;z-index:2000;background:#1e2633;border:1px solid #33405a;border-radius:8px;padding:6px 10px;max-height:340px;overflow:auto;min-width:240px;margin-top:4px}.ms label{display:block;padding:3px 0;cursor:pointer;white-space:nowrap}.ms .mt a{color:#6cb4ff}</style><style>tr.r td{background:#3a2a12}.liv{display:inline-block;padding:1px 7px;border-radius:9px;font-size:12px}.lA{background:#2b6cb0}.lB{background:#1f8f4a}.lC{background:#b7791f}.lD{background:#444}.lCs{background:#6b5a2e;border:1px dashed #e0b050}.leg{margin:8px 0;padding:10px 14px;background:#1e2633;border:1px solid #33405a;border-radius:8px;line-height:1.8;font-size:13px}.leg.no{display:none}</style>
<header><h1>⏳ Scadenze contratti energia dei Comuni — Italia</h1><small>Fonte ANAC CIG/SmartCIG 2023–2025 · primo contatto 6 mesi prima della scadenza · trascina le intestazioni per spostare le colonne, clic per ordinare</small>
<a href="/" style="margin-left:12px">📡 Radar avvisi</a> <a href="/non-censiti" style="margin-left:12px">🔍 Comuni non censiti</a> <a href="/guida#pagina-2-scadenze-contratti-scadenze" style="margin-left:12px">📘 Guida</a> <button onclick="reset_col_scad()">↺ colonne</button></header>
<div class=f><select id=fc onchange=vedi()><option value="">tutte le categorie</option><option>elettrica</option><option>gas</option><option>illuminazione</option></select>
<select id=ff onchange=vedi()><option value="">tutte le finestre</option><option>entro 6 mesi</option><option>entro 12 mesi</option><option>oltre 12 mesi</option><option>scaduto</option><option value="-">senza scadenza (D)</option></select>
<select id=fd onchange=vedi()><option value="">tutte le dimensioni</option><option value=P>P &lt;5.000 ab.</option><option value=M>M 5–30.000</option><option value=G>G &gt;30.000</option><option value=GM>G + M</option></select>
<select id=fn onchange=vedi() title="natura della riga"><option value="">tutte le righe</option><option value=contratto>solo contratti</option><option value=salvaguardia>salvaguardie (Comune da contattare)</option><option value="non contratto">non contratti (allacci, pagamenti…)</option></select><select id=fr onchange="prov();vedi()"><option value="">tutte le regioni</option></select><select id=fp onchange=vedi()><option value="">tutte le province</option></select>
<button onclick="settimana()" title="Comuni grandi e medi (G, M) con scadenza entro 6 mesi">📋 Lista della settimana</button> <input id=fq placeholder="Comune o oggetto" oninput=vedi()> <b id=n></b>
<button onclick="document.getElementById('leg').classList.toggle('no');localStorage.leg_scad=document.getElementById('leg').classList.contains('no')?'0':'1'">ℹ️ legenda</button>
<div id=leg class=leg><b>Legenda</b><br>Liv. = affidabilità della data di scadenza: <span class="liv lA">A</span> letta sulla determina (passa il mouse sulla data per la frase dell'atto) · <span class="liv lB">B</span> contratto perfezionato + durata ANAC · <span class="liv lCs">C~</span> stima dalla cadenza dei rinnovi (firma del contratto successivo o intervallo medio): errore tipico ±2–4 mesi, serve a decidere quando chiamare e <b>non conta nella copertura</b> · <span class="liv lC">C</span> stimata: data di pubblicazione + durata ANAC, oppure adesione a convenzione (Consip, So.Re.Sa.…) + 12 mesi di fornitura standard [da verificare sull'atto: alcune edizioni sono a 18 mesi] · <span class="liv lD">D</span> durata assente, leggere sull'atto<br><span style="background:#3a2a12;padding:0 6px">riga arancio</span> = scadenza entro 6 mesi: è il momento del primo contatto · Dim.: P &lt;5.000 ab., M 5–30.000, G &gt;30.000 · Sottoscrizione «stim.» = data di pubblicazione, non di firma · durata «dedotta» = unità non dichiarata da ANAC · Primo contatto = scadenza − 6 mesi · Atto: 📄 determina sull'albo del Comune che cita il CIG (si apre il singolo atto), colonne 📄 Albo · 🏛 Trasparenza · 📎 PDF · 🌐 Sito: link agli atti che citano il CIG (si tiene un link solo se la pagina contiene davvero il CIG); «—» = cercato e non trovato su quella fonte, «·» = non ancora cercato; 📋 ANAC = record del CIG, fonte di importo, date e oggetto · Trascina le intestazioni per spostare le colonne, clic per ordinare</div></div>
<div class=t><table><thead><tr id=th><th data-k=comune>Comune</th><th data-k=dimensione>Dim.</th><th data-k=categoria>Cat.</th><th data-k=oggetto>Oggetto</th><th data-k=importo>Importo €</th><th data-k=dataSottoscrizione>Data sottoscrizione</th><th data-k=dataScadenza>Data scadenza</th><th data-k=livello title="affidabilità della data di scadenza">Liv.</th><th data-k=primoContatto>Primo contatto</th><th data-k=cig>CIG</th><th title="determina sull'albo del Comune che cita il CIG">📄 Albo</th><th title="Amministrazione trasparente: bandi di gara e contratti / provvedimenti">🏛 Trasparenza</th><th title="documento (PDF/allegato) che cita il CIG">📎 PDF</th><th title="altra pagina del sito del Comune che cita il CIG">🌐 Sito</th><th title="record ANAC del CIG: la fonte di importo, date e oggetto">📋 ANAC</th></tr></thead><tbody id=t></tbody></table></div>
<script>let V=[],K='dataScadenza',D=1;const it=d=>d?d.split('-').reverse().join('/'):'';
if(localStorage.leg_scad=='0')document.getElementById('leg').classList.add('no');
const opz=(el,a,t)=>{el.innerHTML='<option value="">'+t+'</option>'+[...new Set(a)].sort().map(x=>'<option>'+x+'</option>').join('')};
function prov(){opz(fp,V.filter(x=>!fr.value||x.regione==fr.value).map(x=>x.provincia),'tutte le province')}
fetch('/scadenze.json').then(r=>r.json()).then(d=>{V=d.voci;opz(fr,V.map(x=>x.regione),'tutte le regioni');prov();vedi()});
document.querySelectorAll('th[data-k]').forEach(h=>h.onclick=()=>{D=K==h.dataset.k?-D:1;K=h.dataset.k;vedi()});
function settimana(){fc.value='';fn.value='contratto';ff.value='entro 6 mesi';fd.value='GM';K='dataScadenza';D=1;vedi()}
function vedi(){const c=fc.value,nn=fn.value,f=ff.value,d=fd.value,p=fp.value,g=fr.value,q=fq.value.toLowerCase(),oggi=new Date().toISOString().slice(0,10);
const L=V.filter(x=>(!c||x.categoria==c)&&(!nn||(x.natura||'contratto')==nn)&&(!f||(f=='-'?!x.dataScadenza:x.finestra==f))&&(!d||d.includes(x.dimensione))&&(!g||x.regione==g)&&(!p||x.provincia==p)&&(!q||(x.comune+' '+x.oggetto).toLowerCase().includes(q)));
const v=x=>K=='importo'?+x.importo||0:(K=='dataScadenza'&&!f?(x.dataScadenza?(x.dataScadenza<oggi?'2'+x.dataScadenza:'1'+x.dataScadenza):'3'):(x[K]||''));
L.sort((a,b)=>v(a)<v(b)?-D:v(a)>v(b)?D:0);
{const K2=L.filter(x=>(x.natura||'contratto')!='non contratto'&&x.natura!='salvaguardia');const pc=f=>K2.length?Math.round(100*K2.filter(f).length/K2.length):0;n.textContent=L.length+' righe · copertura (solo contratti): '+pc(x=>x.dataScadenza&&x.livello!='C~')+'% + '+pc(x=>x.livello=='C~')+'% stimato da rinnovi'};t.innerHTML=L.slice(0,1500).map(x=>`<tr class="${x.finestra=='entro 6 mesi'?'r':''}"><td>${x.comune} <small>(${x.provincia})</small></td><td>${x.dimensione}</td><td>${x.categoria}</td><td>${x.oggetto}<br><small>${x.procedura}</small></td><td>${x.importo?Number(x.importo).toLocaleString('it-IT'):''}</td><td>${it(x.dataSottoscrizione)}${x.sottoscrizioneStimata?' <small>stim.</small>':''}</td><td>${x.fraseAtto?`<span title="${(x.fonteFrase+': «'+x.fraseAtto+'»').replace(/"/g,'')}" style="border-bottom:1px dotted">${it(x.dataScadenza)}</span>`:x.dataScadenza?it(x.dataScadenza):'<small>sull\'atto</small>'}${x.unitaDurata?'<br><small>'+x.durata+' '+x.unitaDurata+'</small>':''}${x.convenzione?'<br><small title="'+(x.convenzione.gara||'').replace(/"/g,'')+'">conv. '+(x.convenzione.centrale||'')+'</small>':''}</td><td><span class="liv l${x.livello=='C~'?'Cs':x.livello}" title="${x.livello=='C~'?'stima dalla cadenza dei rinnovi, ±2–4 mesi':''}">${x.livello}</span>${x.natura&&x.natura!='contratto'?'<br><small>'+x.natura+'</small>':''}</td><td>${it(x.primoContatto)}</td><td><a target=_blank href="${x.linkAnac}">${x.cig}</a></td>${(()=>{const T=x.linkTipo||{},A=x.atto||x.attoCig,nc=x.cercato?'<small title="cercato il '+it(x.cercato)+': CIG non trovato su questa fonte">—</small>':'<small title="non ancora cercato">·</small>',c=(k,lab)=>T[k]?`<a target=_blank href="${T[k]}">${lab}</a>`:nc;return `<td>${x.atto?`<a target=_blank href="${x.urlAtto||x.linkAtto}" title="${(A.oggetto||'').replace(/"/g,'')}">📄 n. ${A.numero||''} del ${it(A.data)}</a>`:T.albo?`<a target=_blank href="${T.albo}" title="${((A&&A.oggetto)||'').replace(/"/g,'')}">📄 ${A?'n. '+(A.numero||'')+' del '+it(A.data):'atto'}</a>`:nc}</td><td>${c('trasparenza','🏛 pagina')}</td><td>${c('pdf','📎 pdf')}</td><td>${c('sito','🌐 pagina')}</td><td><a target=_blank href="${x.linkAnac}">📋 ANAC</a></td>`})()}</tr>`).join('')}
colonne('th','t','col_scad')</script>"""

_CIG = {}
def atto_cig(cig):
    """v1.80.3: link all'atto che cita il CIG: singolo atto sull'albo (radar_atti) se è in archivio, altrimenti ricerca web del CIG"""
    import radar_atti, urllib.parse
    if not _CIG:
        try:
            for v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'radar-scadenze.json')))['voci']: _CIG[v['cig']] = v
        except Exception: pass
    v = _CIG.get(cig) or {}
    a = v.get('atto')
    if a and a.get('elenco'):
        try: return radar_atti.atto({'id': 'cig:' + cig, 'link': a['elenco'], 'titolo': a.get('oggetto') or '', 'pubblicato': a.get('data') or ''}) or a['elenco']
        except Exception: return a['elenco']
    return 'https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=' + urllib.parse.quote(cig)  # v1.96.2: fonte usata (record ANAC), niente ricerca web

def atto(vid):
    """v1.68.0: link al singolo atto (Halley, OpenWeb/soluzionipa, jcityGov) con radar_atti.py"""
    import radar_atti
    try: V = {x['id']: x for x in json.load(open(RADAR))['voci']}
    except Exception: V = {}
    x = V.get(vid)
    return radar_atti.atto(x) if x else ''

# v1.89.0 (07/12/2026): pagina dei Comuni senza CIG elettrico 2023–2025 (ANAC 2019–2022 + SIOPE)
_i = SCADENZE.index('<header>')
NONCENSITI = SCADENZE[:_i].replace('Radar · Scadenze contratti energia', 'Radar · Comuni non censiti') + r"""<header><h1>🔍 Comuni non censiti — nessun CIG di energia elettrica dal 2023</h1>
<small>Fonti: ANAC CIG/SmartCIG 2019–2022 (ultimo contratto) e SIOPE voce 1.03.02.05.004 «Energia elettrica» (pagamenti ultimi 12 mesi). «Paga senza CIG» = probabile salvaguardia o contratto non tracciato: da verificare e contattare. «Dagli atti» = determine dell'albo dal 2024 (esercenti della salvaguardia per regione: esiti ufficiali Acquirente Unico 2025–2026 e 2027–2028).</small>
<a href="/scadenze" style="margin-left:12px">⏳ Scadenze contratti</a> <a href="/guida#pagina-3-comuni-non-censiti-non-censiti" style="margin-left:12px">📘 Guida</a> <button onclick="reset_col_nc()">↺ colonne</button></header>
<div class=f><select id=fs onchange=vedi()><option value="">tutte le situazioni</option></select>
<select id=fe onchange=vedi()><option value="">tutte le evidenze</option><option>salvaguardia scritta negli atti</option><option value=eserc>paga l'esercente della salvaguardia</option><option value=forn>fornitore dagli atti</option><option>atti energia senza fornitore</option><option>albo senza atti energia</option><option>albo non in archivio</option></select><select id=fd onchange=vedi()><option value="">tutte le dimensioni</option><option value=G>G &gt;30.000</option><option value=M>M 5–30.000</option><option value=P>P &lt;5.000</option><option value=GM selected>G + M</option></select>
<select id=fr onchange=vedi()><option value="">tutte le regioni</option></select> <input id=fq placeholder="cerca Comune" oninput=vedi()> <small id=n></small></div>
<div class=t><table><thead><tr id=th><th data-k=comune>Comune</th><th data-k=dimensione>Dim.</th><th data-k=abitanti>Abitanti</th><th data-k=situazione>Situazione</th><th data-k=evidenza title="cosa dicono gli atti dell'albo dal 2024">Dagli atti</th><th data-k=siope12mesi>Pagato energia 12 mesi €</th><th data-k=mesiConPagamenti12>Mesi con pagamenti</th><th data-k=ultimoPagamento>Ultimo pagamento</th><th>Ultimo contratto 2019–2022</th><th>Scadenza stimata</th></tr></thead><tbody id=t></tbody></table></div>
<script>let V=[],K='siope12mesi',D=-1;const it=d=>d?d.split('-').reverse().join('/'):'';colonne('th','t','col_nc');
const opz=(el,a,t)=>{el.innerHTML='<option value="">'+t+'</option>'+[...new Set(a)].sort().map(x=>'<option>'+x+'</option>').join('')};
fetch('/non-censiti.json').then(r=>r.json()).then(d=>{V=d.comuni;opz(fs,V.map(x=>x.situazione),'tutte le situazioni');opz(fr,V.map(x=>x.regione),'tutte le regioni');vedi()});
document.querySelectorAll('th[data-k]').forEach(h=>h.onclick=()=>{D=K==h.dataset.k?-D:-1;K=h.dataset.k;vedi()});
function vedi(){const e=fe.value,s=fs.value,d=fd.value,g=fr.value,q=fq.value.toLowerCase();
const L=V.filter(x=>(!e||(e=='forn'?(x.evidenza||'').startsWith('fornitore'):e=='eserc'?(x.evidenza||'').startsWith('paga l'):x.evidenza==e))&&(!s||x.situazione==s)&&(!d||d.includes(x.dimensione))&&(!g||x.regione==g)&&(!q||x.comune.toLowerCase().includes(q)));
const v=x=>typeof x[K]=='number'?x[K]:(x[K]||'');L.sort((a,b)=>v(a)<v(b)?-D:v(a)>v(b)?D:0);
n.textContent=L.length+' Comuni';t.innerHTML=L.map(x=>{const c=x.ultimoContratto,i=(x.contrattiInCorso||[])[0];return `<tr><td>${x.comune} <small>(${x.provincia})</small></td><td>${x.dimensione}</td><td>${x.abitanti.toLocaleString('it-IT')}</td><td>${x.situazione}</td><td>${x.evidenza||''}${x.salvaguardia?'<br><small title="esiti ufficiali Acquirente Unico; Ω in €/MWh">salvaguardia della regione: '+x.salvaguardia.esercente2025_26+' (Ω '+x.salvaguardia.omega2025_26+') → 2027–28: '+x.salvaguardia.esercente2027_28+' (Ω '+x.salvaguardia.omega2027_28+')</small>':''}${x.albo&&x.albo.attiEnergia?'<br><small>'+x.albo.attiEnergia+' atti energia'+(x.albo.attiSalvaguardia?' · '+x.albo.attiSalvaguardia+' salvaguardia':'')+(Object.keys(x.albo.fornitori||{}).length?' · '+Object.entries(x.albo.fornitori).map(([k,v])=>k+' '+v).join(', '):'')+'</small>':''}${x.albo&&x.albo.atto?'<br><a target=_blank href="'+(x.albo.atto.link||'#')+'" title="'+(x.albo.atto.oggetto||'').replace(/"/g,'')+'">📄 n. '+(x.albo.atto.numero||'')+' del '+it(x.albo.atto.data)+'</a>':''}</td><td>${x.siope12mesi?Math.round(x.siope12mesi).toLocaleString('it-IT'):''}</td><td>${x.mesiConPagamenti12}</td><td>${x.ultimoPagamento?x.ultimoPagamento.split('-').reverse().join('/'):''}</td><td>${c?`<a target=_blank href="${c.linkAnac}">${c.cig}</a> ${it(c.dataSottoscrizione)}<br><small>${c.oggetto.slice(0,110)}</small>`:'<small>nessuno</small>'}</td><td>${i?it(i.dataScadenza)+' <small>liv. '+i.livello+'</small>':(c&&c.dataScadenza?'<small>scaduto il '+it(c.dataScadenza)+'</small>':'')}</td></tr>`}).join('')}
</script></html>"""



# v1.94.0: pagina dei giri di aggiornamento (report ed esiti di giro_fonti.py)
GIRI_HTML = """<!doctype html><html lang=it><meta charset=utf-8><title>Giri di aggiornamento · VinS Realized</title>
<style>body{font:14px system-ui;margin:20px;color:#111;background:#fff}h1{font-size:20px}table{border-collapse:collapse;width:100%;margin:8px 0 18px}
td,th{border:1px solid #ddd;padding:5px 7px;text-align:left;vertical-align:top}th{background:#f3f4f6}.verde{background:#dcfce7}.giallo{background:#fef9c3}.rosso{background:#fee2e2}
.b{display:inline-block;padding:1px 7px;border-radius:9px;font-weight:600}small{color:#444}details{margin:4px 0}code{font-size:12px}</style>
<h1>🔁 Giri di aggiornamento delle fonti</h1>
<p><small>Ogni notte: SIOPE, ANAC, PUN, gare TED · mercoledì e sabato: albi, gare sui siti, determine, scadenze, salvaguardia · primo e terzo sabato: Indice PA, tabelle L. 190, fonti sorvegliate (Acquirente Unico, Consip).
I dati si aggiungono, non si sostituiscono. 🟢 tutto ok · 🟡 avvisi · 🔴 errori da correggere.</small></p>
<h2>Anomalie aperte</h2><div id=an></div><h2>Ultimi giri</h2><div id=g></div>
<script>
const E={verde:'🟢',giallo:'🟡',rosso:'🔴'};const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
fetch('/giri.json').then(r=>r.json()).then(d=>{
 const a=d.anomalie.filter(x=>x.livello!=='causa');
 an.innerHTML=a.length?'<table><tr><th>Quando</th><th>Giro</th><th>Passo</th><th>Livello</th><th>Cosa</th><th>Causa probabile</th></tr>'+a.map(x=>`<tr class="${x.livello==='errore'?'rosso':'giallo'}"><td>${esc(x.quando).slice(0,16)}</td><td>${esc(x.giro)}</td><td>${esc(x.passo)}</td><td>${esc(x.livello)}</td><td>${esc(x.testo)}</td><td>${esc(d.anomalie.filter(y=>y.livello==='causa'&&y.passo===x.passo&&y.quando.slice(0,10)===x.quando.slice(0,10)).map(y=>y.testo).join(' · '))}</td></tr>`).join('')+'</table>':'<p>Nessuna anomalia aperta.</p>';
 g.innerHTML=d.giri.map(r=>`<details ${r===d.giri[0]?'open':''}><summary><span class="b ${r.esito}">${E[r.esito]} ${esc(r.giro)}</span> ${esc(r.data)} · ${esc((r.inizio||'').slice(11,16))}–${esc((r.fine||'').slice(11,16))} · ${r.anomalieTot.filter(x=>x[0]!=='causa').length} anomalie ${r.prova?'· <i>prova</i>':''}</summary>
 <table><tr><th>Passo</th><th>Esito</th><th>Min</th><th>Dati nuovi</th><th>Anomalie</th></tr>${r.passi.map(p=>`<tr class=${p.esito}><td>${esc(p.nome)}</td><td>${E[p.esito]}</td><td>${Math.round(p.secondi/60)}</td><td>${Object.entries(p.nuovi||{}).map(([k,v])=>esc(k)+' '+(v>0?'+':'')+v).join('<br>')||'—'}</td><td>${p.anomalie.map(x=>'<b>'+esc(x[0])+'</b> '+esc(x[1])).join('<br>')||'—'}</td></tr>`).join('')}</table></details>`).join('')||'<p>Nessun giro ancora.</p>';});
</script></html>"""


def giri_json():
    G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'giri')
    giri = []
    for f in sorted(glob.glob(os.path.join(G, '20*.json')), reverse=True)[:40]:
        try: giri.append(json.load(open(f)))
        except Exception: pass
    giri = [x for x in giri if x.get('esito')]
    giri.sort(key=lambda x: x.get('fine', ''), reverse=True)
    an = []
    try: an = [json.loads(l) for l in open(os.path.join(G, 'anomalie.jsonl')) if l.strip()]
    except Exception: pass
    an = [x for x in an if x.get('stato') == 'aperta'][-200:][::-1]
    return {'giri': giri, 'anomalie': an}



# v1.95.0: coda del lavoro a mano (anagrafe_comuni.py) e registrazione delle verifiche fatte a mano
CODA_HTML = """<!doctype html><html lang=it><meta charset=utf-8><title>Coda lavoro a mano · Anagrafe Comuni</title>
<style>body{font:14px system-ui;margin:20px;color:#111;background:#fff}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ddd;padding:5px;vertical-align:top;text-align:left}
th{background:#f3f4f6;position:sticky;top:0}select,input{font:13px system-ui}.fatto{background:#dcfce7}.box{display:inline-block;padding:6px 10px;margin:0 8px 8px 0;border:1px solid #ddd;border-radius:8px;background:#f8fafc}</style>
<h1>🧩 Anagrafe dei Comuni · coda del lavoro a mano</h1>
<div id=rie></div>
<p><small>In ordine di priorità (abitanti, spesa luce, salvaguardia, Campania/Basilicata/Molise). Quando hai verificato un Comune scegli lo stato e salva:
resta segnato «a mano» con la data e prevale sul calcolo automatico. Nessun dato si cancella.</small></p>
<p>Regione <select id=fr onchange=draw()><option value="">tutte</option></select> Metodo <select id=fm onchange=draw()><option value="">tutti</option><option>a mano</option><option>lettura assistita</option></select>
Area <select id=fa onchange=draw()><option value="">tutte</option></select> <label><input type=checkbox id=nf onchange=draw() checked> nascondi i fatti</label></p>
<table id=t></table>
<script>
let D,M;const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
fetch('/coda.json').then(r=>r.json()).then(x=>{D=x;M=x.mano||{};const r=x.riepilogo;
 rie.innerHTML=`<span class=box>Comuni <b>${r.comuni}</b></span><span class=box>Punteggio medio <b>${r.punteggioMedio}</b>/100</span>`+Object.entries(r.livelli).map(([k,v])=>`<span class=box>${k} <b>${v}</b></span>`).join('')+Object.entries(r.metodi).map(([k,v])=>`<span class=box>da recuperare con «${k}»: <b>${v}</b></span>`).join('');
 [...new Set(x.coda.map(c=>c.regione))].sort().forEach(v=>fr.add(new Option(v,v)));[...new Set(x.coda.map(c=>c.area))].sort().forEach(v=>fa.add(new Option(v,v)));draw();});
function draw(){const q=D.coda.filter(c=>(!fr.value||c.regione===fr.value)&&(!fm.value||c.metodo===fm.value)&&(!fa.value||c.area===fa.value)&&!(nf.checked&&(M[c.ipa]||{})[c.chiave])).slice(0,400);
 t.innerHTML='<tr><th>Prio</th><th>Comune</th><th>Ab.</th><th>Salv.</th><th>Area</th><th>Perché manca</th><th>Cosa fare</th><th>Esito della verifica</th></tr>'+q.map((c,i)=>{const m=(M[c.ipa]||{})[c.chiave];return `<tr class="${m?'fatto':''}"><td>${c.priorita}</td><td><b>${esc(c.nome)}</b> (${esc(c.provincia)})<br><a href="/aggiorna-comuni?ipa=${c.ipa}" target=_blank>🔄 aggiorna</a> ${c.sito?`<a href="${esc(c.sito.startsWith('http')?c.sito:'https://'+c.sito)}" target=_blank>sito</a>`:''}</td><td>${(c.abitanti||0).toLocaleString('it')}</td><td>${esc(c.salvaguardia||'')}</td><td>${esc(c.area)}</td><td>${esc(c.motivo)}</td><td>${esc(c.azione)}<br><small>${esc(c.metodo)}</small></td>
 <td><select id=s${i}><option value="">—</option><option value=ok ${m&&m.stato==='ok'?'selected':''}>✅ trovato</option><option value=parziale ${m&&m.stato==='parziale'?'selected':''}>🟡 parziale</option><option value=assente ${m&&m.stato==='assente'?'selected':''}>❌ non esiste / non pubblicato</option></select>
 <input id=n${i} placeholder="nota o link" value="${esc(m?m.nota:'')}" size=24> <button onclick="salva(${i},'${c.ipa}','${c.chiave}')">Salva</button>${m?`<br><small>a mano il ${esc(m.quando.slice(0,10))}</small>`:''}</td></tr>`}).join('');}
function salva(i,ipa,k){const st=document.getElementById('s'+i).value;if(!st)return alert('Scegli lo stato');
 fetch('/coda/salva',{method:'POST',body:JSON.stringify({ipa,chiave:k,stato:st,nota:document.getElementById('n'+i).value})}).then(r=>r.json()).then(x=>{M=x.mano;draw();});}
</script></html>"""
MANO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'anagrafe-a-mano.json')


def coda_json():
    A = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'anagrafe-comuni.json')))
    try: m = json.load(open(MANO))
    except Exception: m = {}
    return {'riepilogo': A['riepilogo'], 'coda': A['coda'], 'mano': m, 'creato': A['creato']}


def coda_salva(d):
    import datetime as _dt
    try: m = json.load(open(MANO))
    except Exception: m = {}
    if d.get('ipa') and d.get('chiave') and d.get('stato') in ('ok', 'parziale', 'assente'):
        prec = (m.get(d['ipa']) or {}).get(d['chiave'])
        voce = {'stato': d['stato'], 'nota': (d.get('nota') or '')[:500], 'quando': _dt.datetime.now().isoformat(timespec='minutes')}
        if prec: voce['storia'] = (prec.get('storia') or []) + [{k: prec[k] for k in ('stato', 'nota', 'quando')}]   # si aggiunge, non si sostituisce
        m.setdefault(d['ipa'], {})[d['chiave']] = voce
        json.dump(m, open(MANO, 'w'), ensure_ascii=False, indent=1)
    return {'mano': m}



# v1.96.0: aggiornamento totale di un Comune o di un gruppo (aggiorna_gruppo_comuni.py): piano con date, avvio, stato, report
AGGC_HTML = """<!doctype html><html lang=it><meta charset=utf-8><title>Aggiorna Comuni · VinS Realized</title>
<style>body{font:14px system-ui;margin:20px;color:#111;background:#fff}table{border-collapse:collapse;width:100%;margin:8px 0}td,th{border:1px solid #ddd;padding:4px 6px;vertical-align:top;text-align:left;font-size:13px}
th{background:#f3f4f6}.si{background:#dcfce7}.nd{background:#f3f4f6;color:#444}input,select,button{font:14px system-ui}button{padding:5px 12px}#st{padding:8px;border-radius:8px;margin:8px 0}pre{white-space:pre-wrap;background:#f8fafc;padding:10px;border:1px solid #e5e7eb}</style>
<h1>🔄 Aggiornamento totale di un Comune o di un gruppo</h1>
<p><small>Scegli i Comuni, guarda il piano (cosa si aggiorna, con quale fonte, data dell'ultimo aggiornamento; «n/d» dove non si può o non c'è il dato), poi avvia.
SIOPE e ANAC sono file nazionali: si aggiornano ogni notte per tutti; con «integrale» (fino a 5 Comuni) si riscaricano anche per quei Comuni.</small></p>
<p>Comuni (nomi o codici IPA, separati da virgola) <input id=nomi size=40 placeholder="Nola, Pomigliano d'Arco, c_f839"> oppure provincia <input id=pr size=4 placeholder="NA">
oppure regione <input id=rg size=12 placeholder="Molise"> <label><input type=checkbox id=ig> integrale</label> <button onclick=piano()>Mostra il piano</button> <button onclick=avvia() id=bav disabled>▶ Aggiorna tutto</button></p>
<p>⚡ Comuni in parallelo <input id=par type=number min=1 max=20 value=20 style="width:50px"> <button onclick=salvaPar()>Applica</button>
<button onclick="cmd('pausa')" title="non parte nessun Comune nuovo; quelli in lavorazione finiscono">⏸ Pausa</button> <button onclick="cmd('riprendi')" title="riprende dal prossimo Comune">▶ Riprendi</button>
<button onclick="if(confirm('Fermare? I Comuni non ancora iniziati (anche delle regioni in coda) restano da fare e si riprendono con «Riparti dai Comuni rimasti».'))cmd('ferma')">⏹ Ferma e riprendi dopo</button> <button onclick="cmd('riparti')" id=brip>⏭ Riparti dai Comuni rimasti</button> <small id=cmdinfo></small><br>
<small id=parinfo>base 20, da 1 a 20 · vale subito anche per il giro in corso · più alto = più veloce ma più memoria (il Mac ha poca memoria libera: oltre 8–10 controllare che non rallenti)</small></p>
<div id=st></div><div id=pl></div><div id=rp></div>
<script>
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function q(){const n=nomi.value.split(',').map(x=>x.trim()).filter(Boolean);return {ipa:n.filter(x=>/^c_[a-z0-9]{4}$/i.test(x)),nome:n.filter(x=>!/^c_[a-z0-9]{4}$/i.test(x)),provincia:pr.value.trim()?[pr.value.trim()]:[],regione:rg.value.trim()?[rg.value.trim()]:[],integrale:ig.checked};}
const A=['albo','durate','pagamenti','gare','anagrafica','siope','contratti','consip'];
function piano(){fetch('/aggiorna-gruppo/piano',{method:'POST',body:JSON.stringify(q())}).then(r=>r.json()).then(d=>{const c=Object.entries(d);
 if(!c.length){pl.innerHTML='<p>Nessun Comune trovato.</p>';bav.disabled=true;return}
 pl.innerHTML=`<p><b>${c.length} Comuni</b>${c.length>60?' (mostro i primi 60)':''} · in ogni casella: azione · ultimo aggiornamento</p><table><tr><th>Comune</th>${A.map(a=>'<th>'+a+'</th>').join('')}</tr>`+c.slice(0,60).map(([i,x])=>`<tr><td><b>${esc(x.nome)}</b> (${esc(x.provincia)})<br><small>${i}</small></td>${A.map(a=>{const p=x.piano[a];return `<td class="${p.azione==='si fa'?'si':'nd'}" title="${esc(p.come)}">${p.azione==='si fa'?'✔ si aggiorna':'n/d'}<br><small>ultimo: ${esc(p.ultimoAggiornamento)}</small><br><small>${esc(p.come)}</small></td>`}).join('')}</tr>`).join('')+'</table>';bav.disabled=false;});}
function salvaPar(){fetch('/aggiorna-gruppo/paralleli',{method:'POST',body:JSON.stringify({n:+par.value})}).then(r=>r.json()).then(x=>{par.value=x.paralleli;parinfo.textContent='impostato: '+x.paralleli+' Comuni insieme (dal prossimo Comune che parte)'})}
fetch('/aggiorna-gruppo/paralleli').then(r=>r.json()).then(x=>par.value=x.paralleli);
function cmd(a){fetch('/aggiorna-gruppo/comando',{method:'POST',body:JSON.stringify({azione:a})}).then(r=>r.json()).then(x=>{cmdinfo.textContent=x.msg||x.errore||'';stato()})}
function avvia(){if(!confirm('Avviare l\\'aggiornamento? I dati si aggiungono, non si sostituiscono.'))return;fetch('/aggiorna-gruppo/avvia',{method:'POST',body:JSON.stringify(q())}).then(r=>r.json()).then(x=>{if(x.errore)alert(x.errore);stato();});}
function stato(){fetch('/aggiorna-gruppo/stato').then(r=>r.json()).then(s=>{if(!s.etichetta){st.innerHTML='';return}
 st.style.background=s.in_corso?'#fef9c3':(s.esito==='rosso'?'#fee2e2':'#dcfce7');
 st.innerHTML=(s.ripresa&&s.ripresa.length?`⏭ Da riprendere: ${s.ripresa.map(w=>esc(w.etichetta)+' '+w.ipa.length+' Comuni').join(' · ')}<br>`:'')+(s.in_corso?`${s.pausa?'⏸ IN PAUSA':s.ferma?'⏹ in chiusura (finiscono i Comuni già iniziati)':'⏳ In corso'}: ${esc(s.etichetta)} · ${(s.fatti||[]).length}/${s.totale} Comuni · ultimo: ${esc(s.ultimo||'')}`:`${s.esito==='rosso'?'🔴':'🟢'} Ultimo aggiornamento: ${esc(s.etichetta)} · ${s.totale} Comuni · finito ${esc((s.fine||'').replace('T',' '))} · <a href="#" onclick="rep();return false">apri il report</a>`);
 if(s.in_corso)setTimeout(stato,5000);});}
function rep(){fetch('/aggiorna-gruppo/report').then(r=>r.text()).then(t=>rp.innerHTML='<pre>'+esc(t)+'</pre>');}
const u=new URLSearchParams(location.search);if(u.get('ipa')){nomi.value=u.get('ipa');piano();}stato();
</script></html>"""
AGGC_STATO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'aggiorna-gruppo-stato.json')


def aggc_args(d):
    a = []
    for k in ('ipa', 'nome', 'provincia', 'regione'):
        v = [x for x in (d.get(k) or []) if x]
        if v: a += ['--' + k] + v
    if d.get('integrale'): a.append('--integrale')
    return a


def aggc_piano(d):
    a = aggc_args(d)
    if not a: return {}
    r = subprocess.run([sys.executable, 'aggiorna_gruppo_comuni.py', '--piano'] + a, cwd=os.path.dirname(os.path.abspath(__file__)), capture_output=True, text=True, timeout=300)
    try: return json.loads(r.stdout)
    except Exception: return {}


def aggc_avvia(d):
    try:
        s = json.load(open(AGGC_STATO))
        if s.get('in_corso') and s.get('pid'):
            try: os.kill(s['pid'], 0); return {'errore': 'un aggiornamento è già in corso: ' + s.get('etichetta', '')}
            except Exception: pass
    except Exception: pass
    a = aggc_args(d)
    if not a: return {'errore': 'scegli almeno un Comune, una provincia o una regione'}
    subprocess.Popen([sys.executable, 'aggiorna_gruppo_comuni.py'] + a, cwd=os.path.dirname(os.path.abspath(__file__)),
                     stdout=open('/tmp/aggiorna-gruppo.log', 'a'), stderr=subprocess.STDOUT, start_new_session=True)
    return {'ok': True}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _s(self, b, t):
        self.send_response(200); self.send_header('Content-Type', t); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith('/dati'):
            try: return self._s(json.dumps(stati_a_oggi(json.load(open(RADAR)))).encode(), 'application/json')
            except Exception: return self._s(b'{"voci":[]}', 'application/json')
        if self.path.startswith('/sintesi/'):          # v1.64.0: dati in sintesi del Comune (stessi della scheda 9903)
            return self._s(json.dumps(sintesi(self.path[9:].split('?')[0])).encode(), 'application/json')
        if self.path.startswith('/comuni'):            # v1.65.0: dati dei Comuni della mappa 9903 per la legenda
            return self._s(json.dumps(comuni()).encode(), 'application/json')
        if self.path.startswith('/atto?id='):          # v1.67.0: apre il singolo atto
            import urllib.parse
            u = atto(urllib.parse.unquote(self.path[9:]))
            self.send_response(302); self.send_header('Location', u or '/'); self.end_headers(); return
        if self.path.startswith('/atto_link?'):        # v1.102.0: singolo atto da link elenco + oggetto + data (schede del Comune)
            import urllib.parse, radar_atti, re
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); g = lambda k: (q.get(k) or [''])[0]
            x = {'id': 'scheda:' + g('l') + ':' + g('n') + ':' + g('p'), 'link': g('l'), 'titolo': g('t'), 'pubblicato': g('p'), 'numero': g('n')}
            try: u = radar_atti.atto(x)
            except Exception: u = g('l')
            u = re.sub(r'/csv(\?anno=\d*)?$', '/index', u or g('l') or '/')      # mai il download del CSV: al massimo la pagina dell'albo
            self.send_response(302); self.send_header('Location', u); self.end_headers(); return
        if self.path.startswith('/atto_cig?cig='):     # v1.80.3: singolo atto del contratto (albo), altrimenti ricerca
            import urllib.parse
            u = atto_cig(urllib.parse.unquote(self.path[14:]))
            self.send_response(302); self.send_header('Location', u); self.end_headers(); return
        if self.path.startswith('/non-censiti.json'):  # v1.89.0: Comuni senza CIG elettrico 2023–2025
            try: return self._s(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'comuni-non-censiti.json'), 'rb').read(), 'application/json')
            except Exception: return self._s(b'{"comuni":[]}', 'application/json')
        if self.path.startswith('/aggiorna-gruppo/paralleli'):
            import aggiorna_gruppo_comuni as AGC; return self._s(json.dumps({'paralleli': AGC.paralleli()}).encode(), 'application/json')
        if self.path.startswith('/aggiorna-gruppo/stato'):
            try: S0 = json.load(open(AGGC_STATO))
            except Exception: S0 = {}
            import aggiorna_gruppo_comuni as AGC; k = AGC.conf()
            S0.update({'pausa': k.get('pausa', False), 'ferma': k.get('ferma', False), 'paralleli': AGC.paralleli()})
            try: S0['ripresa'] = json.load(open(AGC.RIPRESA))
            except Exception: S0['ripresa'] = []
            return self._s(json.dumps(S0, ensure_ascii=False).encode(), 'application/json')
        if self.path.startswith('/aggiorna-gruppo/report'):
            try: b = open(json.load(open(AGGC_STATO))['report'], 'rb').read()
            except Exception: b = 'Nessun report.'.encode()
            return self._s(b, 'text/plain; charset=utf-8')
        if self.path.startswith('/aggiorna-comuni'): return self._s(AGGC_HTML.encode(), 'text/html; charset=utf-8')
        if self.path.startswith('/coda.json'): return self._s(json.dumps(coda_json(), ensure_ascii=False).encode(), 'application/json')
        if self.path.startswith('/coda'): return self._s(CODA_HTML.encode(), 'text/html; charset=utf-8')
        if self.path.startswith('/giri.json'): return self._s(json.dumps(giri_json(), ensure_ascii=False).encode(), 'application/json')
        if self.path.startswith('/giri'): return self._s(GIRI_HTML.encode(), 'text/html; charset=utf-8')
        if self.path.startswith('/non-censiti'): return self._s(NONCENSITI.encode(), 'text/html; charset=utf-8')
        if self.path.startswith('/scadenze.json'):     # v1.80.0: scadenze contratti energia
            try:   # v1.97.0: link agli atti trovati per CIG (cerca_atti_cig.py), una colonna per tipo
                _d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati'); S = json.load(open(os.path.join(_d, 'radar-scadenze.json')))
                try: AC = json.load(open(os.path.join(_d, 'atti-cig.json')))
                except Exception: AC = {}
                for v in S['voci']:
                    x = AC.get((v.get('cig') or '').upper())
                    if x: v['linkTipo'] = x.get('link') or {}; v['cercato'] = x.get('cercato'); v.setdefault('attoCig', x.get('atto'))
                return self._s(json.dumps(S, ensure_ascii=False).encode(), 'application/json')
            except Exception: return self._s(b'{"voci":[]}', 'application/json')
        if self.path.startswith('/scadenze'): return self._s(SCADENZE.encode(), 'text/html; charset=utf-8')
        if self.path.startswith('/guida'):             # v2.19.0: guida con tutorial e funzionamento (docs/GUIDA_9905_RADAR.md)
            return self._s(__import__('guida_pagina').pagina('GUIDA_9905_RADAR.md', '/').encode(), 'text/html; charset=utf-8')
        if self.path.startswith('/stato'): return self._s(json.dumps(STATO).encode(), 'application/json')
        self._s(PAGINA.encode(), 'text/html; charset=utf-8')
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0)); d = json.loads(self.rfile.read(n) or b'{}')
        if self.path.startswith('/aggiorna-gruppo/piano'): return self._s(json.dumps(aggc_piano(d), ensure_ascii=False).encode(), 'application/json')
        if self.path.startswith('/aggiorna-gruppo/paralleli'):
            import aggiorna_gruppo_comuni as AGC; return self._s(json.dumps({'paralleli': AGC.paralleli(d.get('n') or 20)}).encode(), 'application/json')
        if self.path.startswith('/aggiorna-gruppo/comando'):   # v1.99.0: pausa, riprendi, ferma, riparti
            import aggiorna_gruppo_comuni as AGC; az = d.get('azione')
            if az == 'pausa': AGC.conf(pausa=True); m = 'in pausa: nessun Comune nuovo parte, quelli iniziati finiscono'
            elif az == 'riprendi': AGC.conf(pausa=False); m = 'ripreso dal prossimo Comune'
            elif az == 'ferma': AGC.conf(ferma=True, pausa=False); m = 'fermo: i Comuni non iniziati vanno in «da riprendere»'
            elif az == 'riparti':
                occupato = subprocess.run(['pgrep', '-f', 'aggiorna_gruppo_comuni.py'], capture_output=True).returncode == 0
                if occupato: return self._s(json.dumps({'errore': 'un aggiornamento è ancora in corso: aspetta che chiuda'}).encode(), 'application/json')
                subprocess.Popen([sys.executable, 'aggiorna_gruppo_comuni.py', '--riprendi'], cwd=os.path.dirname(os.path.abspath(__file__)),
                                 stdout=open('/tmp/aggiorna-gruppo.log', 'a'), stderr=subprocess.STDOUT, start_new_session=True); m = 'ripartito dai Comuni rimasti'
            else: m = 'azione sconosciuta'
            return self._s(json.dumps({'msg': m}, ensure_ascii=False).encode(), 'application/json')
        if self.path.startswith('/aggiorna-gruppo/avvia'): return self._s(json.dumps(aggc_avvia(d), ensure_ascii=False).encode(), 'application/json')
        if self.path.startswith('/coda/salva'): return self._s(json.dumps(coda_salva(d), ensure_ascii=False).encode(), 'application/json')
        if self.path.startswith('/aggiorna') and not STATO['in_corso']:
            threading.Thread(target=esegui, args=(d.get('regione') or 'Campania', bool(d.get('solo'))), daemon=True).start()
        self._s(b'{}', 'application/json')


if __name__ == '__main__':
    __import__('piattaforma').ServerTailnet((__import__('piattaforma').BIND, int(sys.argv[1]) if len(sys.argv) > 1 else 9905), H).serve_forever()   # v2.3.0: VINS_BIND=0.0.0.0 sul server, solo locale e tailnet
