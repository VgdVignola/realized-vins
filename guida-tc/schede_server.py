"""VinS Realized · porta 9906: l'Excel dei Comuni sempre consultabile, con una vista che sembra un file xlsx (v2.33.0, 16/12/2026).

Decisione di Vincenzo (16/12/2026): i file Excel dei Comuni (uno per regione ogni domenica, più quello notturno di tutta Italia, schede_xlsx.py)
devono essere sempre visibili su un server dedicato, porta 9906, con una visualizzazione «come un file xlsx»:
schede dei fogli in basso, riga della data e intestazioni bloccate, prime colonne bloccate come nel file, filtro per colonna, ordinamento,
celle colorate come nel file, link cliccabili, scarico del file originale.

Solo lettura: legge dati/schede-xlsx/ (mai scrive nel file; la vista convertita si tiene in dati/schede-xlsx/.vista/, si rifà se il file cambia).
Uso: python3 schede_server.py [porta=9906]  ->  http://desktop-1hsp2e0:9906   (servizio vins-9906, si attiva con server-windows/attiva_9906.sh)"""
import os, re, sys, json, glob, html, time, datetime, threading, urllib.parse
from http.server import BaseHTTPRequestHandler

QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
VERSIONE = 'v2.33.0'
CART = os.path.join(QUI, 'dati', 'schede-xlsx')
VISTA = os.path.join(CART, '.vista')
_LK = threading.Lock(); _MEM = {}


# --------------------------------------------------------------------------------------------- file disponibili
def _rel(p): return os.path.relpath(p, CART).replace(os.sep, '/')


def percorso(rel):
    """percorso sicuro dentro dati/schede-xlsx (niente ../), solo .xlsx"""
    p = os.path.realpath(os.path.join(CART, rel or ''))
    if not p.startswith(os.path.realpath(CART) + os.sep) or not p.endswith('.xlsx') or not os.path.isfile(p): raise ValueError('file non trovato')
    return p


def elenco():
    """{'settimane': [(data, [(regione, rel, KB)])...] dalla più recente, 'notte': [(data, rel, KB)...]}"""
    S = []
    for d in sorted(glob.glob(os.path.join(CART, 'settimanali', '20??-??-??')), reverse=True):
        F = []
        for f in sorted(glob.glob(os.path.join(d, '*_Schede-Comuni_*.xlsx'))):
            reg = os.path.basename(f)[:-5].split('_Schede-Comuni_', 1)[1].replace('-', ' ')
            F.append((reg, _rel(f), os.path.getsize(f) // 1024))
        if F: S.append((os.path.basename(d), F))
    N = [(os.path.basename(f)[:10], _rel(f), os.path.getsize(f) // 1024) for f in sorted(glob.glob(os.path.join(CART, '20??-??-??_Schede-Comuni.xlsx')), reverse=True)]
    return {'settimane': S, 'notte': N}


# --------------------------------------------------------------------------------------------- xlsx -> vista (JSON)
def _testo(v, fmt):
    if v is None: return '', None
    if isinstance(v, bool): return ('sì' if v else 'no'), None
    if isinstance(v, (datetime.datetime, datetime.date)):
        d = v.date() if isinstance(v, datetime.datetime) else v
        return d.strftime('%d/%m/%Y'), d.toordinal()
    if isinstance(v, (int, float)):
        f = fmt or ''
        dec = len(f.split('.')[1].rstrip('%')) if '.' in f else (0 if f in ('0', '#,##0') else (2 if isinstance(v, float) and v != int(v) else 0))
        mig = ',' in f or abs(v) >= 10000
        s = f'{v:,.{dec}f}' if mig else f'{v:.{dec}f}'
        return s.replace(',', 'X').replace('.', ',').replace('X', '.'), float(v)
    return str(v), None


def _colore(c):
    try:
        x = c.rgb if c is not None and c.type == 'rgb' else None
        return ('#' + x[-6:]) if isinstance(x, str) and len(x) >= 6 and x[-6:] not in ('000000',) else None
    except Exception: return None


def converti(p):
    """legge il file (modo completo, per avere link e colori) e prepara una vista per foglio"""
    import openpyxl
    from openpyxl.utils import get_column_letter, column_index_from_string
    t0 = time.time(); wb = openpyxl.load_workbook(p, data_only=True); fogli = []
    for ws in wb.worksheets:
        fp = ws.freeze_panes or 'A1'; m = re.fullmatch(r'([A-Z]+)(\d+)', fp)
        bc, br = (column_index_from_string(m[1]) - 1, int(m[2]) - 1) if m else (0, 0)
        righe = list(ws.iter_rows())
        testata = ''
        # riga 1 con una sola cella piena = testata (data di aggiornamento), poi le intestazioni
        if len(righe) > 1 and sum(1 for c in righe[0] if c.value not in (None, '')) == 1 and sum(1 for c in righe[1] if c.value not in (None, '')) >= 2:
            testata = str(righe[0][0].value or ''); righe = righe[1:]; br = max(br - 1, 0)
        nc = max((len(r) for r in righe), default=0)
        larg = [round((ws.column_dimensions[get_column_letter(i + 1)].width or 10) * 7.2) for i in range(nc)]
        R = []
        for r in righe:
            out = []
            for c in r:
                t, s = _testo(c.value, c.number_format)
                x = {'v': t}
                if s is not None: x['n'] = s
                try:
                    if c.fill is not None and c.fill.fill_type == 'solid':
                        f = _colore(c.fill.fgColor)
                        if f and f.upper() != '#FFFFFF': x['f'] = f
                except Exception: pass
                try:
                    if c.font is not None:
                        k = _colore(c.font.color)
                        if k and k.upper() not in ('#111827', '#000000'): x['c'] = k
                        if c.font.italic: x['i'] = 1
                        if c.font.bold: x['b'] = 1
                except Exception: pass
                if c.hyperlink is not None and c.hyperlink.target and re.match(r'https?://', c.hyperlink.target): x['l'] = c.hyperlink.target
                out.append(x)
            R.append(out)
        testa = [c['v'] for c in R[0]] if R and br >= 1 else []
        fogli.append({'nome': ws.title, 'testata': testata, 'intestazioni': testa, 'righe': R[1:] if testa else R,
                      'bloccaColonne': bc, 'larghezze': larg, 'filtro': bool(ws.auto_filter and ws.auto_filter.ref)})
    return {'file': os.path.basename(p), 'fogli': fogli, 'convertito': time.strftime('%d/%m/%Y %H:%M'), 'secondi': round(time.time() - t0, 1)}


def vista(rel):
    """vista del file, in cache su disco e in memoria finché il file non cambia"""
    p = percorso(rel); m = os.path.getmtime(p); k = (rel, m)
    if _MEM.get('k') == k: return _MEM['v']
    with _LK:
        if _MEM.get('k') == k: return _MEM['v']
        os.makedirs(VISTA, exist_ok=True); fc = os.path.join(VISTA, re.sub(r'[^A-Za-z0-9_.-]+', '_', rel) + '.json')
        v = None
        try:
            if os.path.getmtime(fc) >= m: v = json.load(open(fc, encoding='utf-8'))
        except Exception: pass
        if v is None:
            v = converti(p); json.dump(v, open(fc + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); os.replace(fc + '.tmp', fc)
        _MEM.update(k=k, v=v); return v


def prepara():
    """in sottofondo: prepara la vista degli ultimi file (all'avvio e ogni 10 minuti), così la prima apertura è veloce"""
    while True:
        try:
            E = elenco()
            for _, rel, _ in (E['settimane'][0][1] if E['settimane'] else []) + E['notte'][:1]:
                try: vista(rel)
                except Exception as ex: print('vista non riuscita', rel, repr(ex)[:120], flush=True)
        except Exception as ex: print('prepara:', repr(ex)[:120], flush=True)
        time.sleep(600)


# --------------------------------------------------------------------------------------------- pagine (testo scuro su fondo chiaro)
STILE = """<style>
*{box-sizing:border-box}body{font:14px -apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f3f5fb;color:#111827}
header{background:#fff;border-bottom:1px solid #dde1e7;padding:10px 16px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header h1{font-size:18px;margin:0;color:#0b1fd6}a{color:#1d4ed8}.mut{color:#4b5563;font-size:12px}
main{padding:14px 16px}.box{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:12px 14px;margin-bottom:12px}
.reg{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px}.reg div{border:1px solid #dde1e7;border-radius:6px;padding:8px 10px;background:#fafbff}
.b{display:inline-block;padding:4px 10px;border:1px solid #c7d2fe;border-radius:6px;background:#eef2ff;color:#111827;text-decoration:none;font-size:13px}
</style>"""

PAGINA_INDICE = """<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Excel dei Comuni · VinS 9906</title>""" + STILE + """
<header><h1>Excel dei Comuni</h1><span class=mut>VinS Realized · porta 9906 · __V__</span><a id=avins href="#">← Torna a VinS</a></header><main>__C__</main>
<script>document.getElementById('avins').href=location.protocol+'//'+location.hostname+':9903/'</script>"""


def pagina_indice():
    E = elenco(); e = html.escape; q = urllib.parse.quote
    lk = lambda rel: f'<a class=b href="/vedi?f={q(rel)}">Apri</a> <a class=b href="/scarica?f={q(rel)}">⬇ xlsx</a>'
    data = lambda d: datetime.date.fromisoformat(d).strftime('%d/%m/%Y')
    c = ''
    if E['settimane']:
        d, F = E['settimane'][0]
        c += (f'<div class=box><b>File della settimana · {data(d)}</b> <span class=mut>(uno per regione, si rifanno ogni domenica; il foglio Novità confronta con la settimana prima)</span>'
              '<div class=reg style="margin-top:8px">' + ''.join(f'<div><b>{e(r)}</b> <span class=mut>{kb} KB</span><br>{lk(rel)}</div>' for r, rel, kb in F) + '</div></div>')
    else:
        c += '<div class=box>Non c’è ancora nessun file settimanale: si crea la domenica nel giro di notte (a mano sul server: <code>python3 schede_xlsx.py settimana --forza</code>).</div>'
    if E['notte']:
        d, rel, kb = E['notte'][0]
        c += f'<div class=box><b>Tutta Italia · file della notte del {data(d)}</b> <span class=mut>{kb} KB · si rifà ogni notte</span><br>{lk(rel)}</div>'
    if len(E['settimane']) > 1:
        c += '<div class=box><b>Settimane precedenti</b> <span class=mut>(restano tutte)</span>' + ''.join(
            f'<details><summary>{data(d)} · {len(F)} regioni</summary>' + ' · '.join(f'{e(r)}: <a href="/vedi?f={q(rel)}">apri</a> / <a href="/scarica?f={q(rel)}">xlsx</a>' for r, rel, _ in F) + '</details>'
            for d, F in E['settimane'][1:]) + '</div>'
    if len(E['notte']) > 1:
        c += '<div class=box><b>Notti precedenti (tutta Italia)</b><br>' + ' · '.join(f'<a href="/vedi?f={q(rel)}">{data(d)}</a>' for d, rel, _ in E['notte'][1:31]) + '</div>'
    return PAGINA_INDICE.replace('__V__', VERSIONE).replace('__C__', c)


PAGINA_VEDI = r"""<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>__T__ · VinS 9906</title>
<style>
*{box-sizing:border-box}html,body{height:100%}body{margin:0;font:13px -apple-system,Segoe UI,Roboto,sans-serif;color:#111827;background:#fff;display:flex;flex-direction:column}
#barra{display:flex;gap:10px;align-items:center;padding:6px 10px;border-bottom:1px solid #d1d5db;background:#f8fafc;flex-wrap:wrap}
#barra b{color:#0b1fd6}#barra a{color:#1d4ed8}#barra input{padding:4px 6px;border:1px solid #c7cdd6;border-radius:4px;min-width:200px}
#testata{padding:5px 10px;background:#fff7cc;color:#0b1fd6;font-weight:700;border-bottom:1px solid #e5d98a}
#griglia{flex:1;overflow:auto;position:relative;background:#fff}
table{border-collapse:separate;border-spacing:0;table-layout:fixed}
td,th{border-right:1px solid #e2e5ea;border-bottom:1px solid #e2e5ea;padding:3px 5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;background:#fff;color:#111827;height:22px}
td.lungo{white-space:normal}
thead th{position:sticky;background:#e8edf6;color:#111827;font-weight:600;z-index:3;vertical-align:top;white-space:normal;text-align:left}
thead tr.t th{top:0;cursor:pointer}thead tr.fl th{top:var(--h1);padding:2px}
thead tr.fl input{width:100%;font-size:12px;padding:2px 3px;border:1px solid #c7cdd6;border-radius:3px;background:#fff;color:#111827}
th.rn,td.rn{position:sticky;left:0;background:#eef1f5;color:#4b5563;text-align:right;z-index:2;width:46px;font-size:11px}
thead th.rn{z-index:5}td.bl,th.bl{position:sticky;z-index:2}thead th.bl{z-index:4}td.bl.ultima,th.bl.ultima{box-shadow:2px 0 0 #9aa3b2}
td.num{text-align:right}td a{color:#1d4ed8}
#schede{display:flex;gap:2px;padding:0 6px;border-top:1px solid #d1d5db;background:#f1f5f9;overflow-x:auto}
#schede button{border:1px solid #cbd5e1;border-top:none;background:#e2e8f0;color:#111827;padding:6px 12px;cursor:pointer;font:13px inherit;border-radius:0 0 6px 6px;white-space:nowrap}
#schede button.att{background:#fff;font-weight:700;color:#0b1fd6}
#piu{padding:8px;text-align:center}#piu button{padding:5px 12px}
</style>
<div id=barra><a href="/">← Elenco file</a><b>__T__</b><input id=cerca placeholder="Cerca in tutto il foglio"><span id=conta class=mut></span>
<a href="/scarica?f=__Q__">⬇ Scarica l'xlsx</a><span style="color:#4b5563;font-size:12px">Clic sull'intestazione = ordina · riga sotto = filtro per colonna (anche «>100», «<0», «vuoto»)</span></div>
<div id=testata></div><div id=griglia><p style="padding:12px">Preparo la vista del file…</p></div><div id=schede></div>
<script>
const F='__F__';let V={fogli:[]},S=0,ORD=null,PASSO=400,MOSTRA=PASSO;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function prendi(i){if(V.fogli[i])return true;$('griglia').innerHTML='<p style="padding:12px">Preparo la vista del foglio… (la prima apertura di un file grande può chiedere un minuto)</p>';
 const r=await fetch('/api/vista?f='+encodeURIComponent(F)+'&s='+i);const j=await r.json();if(j.errore){$('griglia').innerHTML='<p style="padding:12px">'+esc(j.errore)+'</p>';return false}
 if(!V.schede){V.schede=j.schede;$('schede').innerHTML=j.schede.map((f,k)=>`<button onclick="foglio(${k})" id=sc${k}>${esc(f.nome)} <small>(${f.righe})</small></button>`).join('')}
 V.fogli[j.indice]=j.foglio;return true}
async function avvia(){const h=new URLSearchParams(location.hash.slice(1));const i=+h.get('s')||0;if(!await prendi(i))return;foglio(Math.min(i,V.schede.length-1))}
async function foglio(i){if(!await prendi(i))return;S=i;ORD=null;MOSTRA=PASSO;location.hash='s='+i;document.querySelectorAll('#schede button').forEach((b,k)=>b.className=k==i?'att':'');
 const f=V.fogli[i];$('testata').textContent=f.testata||'';$('testata').style.display=f.testata?'':'none';$('cerca').value='';disegna(true)}
function filtro(t,c){t=t.trim();if(!t)return true;const v=(c&&c.v||'').toLowerCase(),n=c&&c.n;
 if(t=='vuoto')return !v; if(t=='pieno')return !!v;
 const m=t.match(/^(>=|<=|>|<|=)\s*(-?[\d.,]+)$/);if(m&&n!=null){const x=parseFloat(m[2].replace(/\./g,'').replace(',','.'));return m[1]=='>'?n>x:m[1]=='<'?n<x:m[1]=='>='?n>=x:m[1]=='<='?n<=x:n==x}
 return v.includes(t.toLowerCase())}
function righe(){const f=V.fogli[S],q=$('cerca').value.trim().toLowerCase(),fl=[...document.querySelectorAll('tr.fl input')].map(x=>x.value);
 let R=f.righe.map((r,k)=>[r,k]).filter(([r])=>(!q||r.some(c=>c&&c.v&&c.v.toLowerCase().includes(q)))&&fl.every((t,j)=>filtro(t,r[j])));
 if(ORD){const[j,d]=ORD;R.sort((a,b)=>{const x=a[0][j]||{},y=b[0][j]||{};const kx=x.n!=null?x.n:(x.v||''),ky=y.n!=null?y.n:(y.v||'');
  if(kx===''&&ky!=='')return 1;if(ky===''&&kx!=='')return -1;return (typeof kx=='number'&&typeof ky=='number'?kx-ky:String(kx).localeCompare(String(ky),'it'))*d})}
 return R}
function disegna(testa){const f=V.fogli[S],nc=Math.max(f.intestazioni.length,...f.righe.slice(0,50).map(r=>r.length),1),L=f.larghezze,bc=f.bloccaColonne;
 let left=[];let acc=46;for(let j=0;j<nc;j++){left.push(acc);acc+=Math.max(L[j]||70,40)}
 const bl=j=>j<bc?` bl${j==bc-1?' ultima':''}" style="left:${left[j]}px`:'';
 if(testa||!$('tb')){const vecchi=[...document.querySelectorAll('tr.fl input')].map(x=>x.value);
  let h='<table id=tab style="width:'+acc+'px"><colgroup><col style="width:46px">'+Array.from({length:nc},(_,j)=>`<col style="width:${Math.max(L[j]||70,40)}px">`).join('')+'</colgroup><thead><tr class=t><th class=rn>#</th>'+
  Array.from({length:nc},(_,j)=>`<th class="${bl(j)}" onclick="ordina(${j})" title="ordina">${esc(f.intestazioni[j]||'')}<span id=o${j}></span></th>`).join('')+'</tr>'+
  (f.intestazioni.length?'<tr class=fl><th class=rn></th>'+Array.from({length:nc},(_,j)=>`<th class="${bl(j)}"><input oninput="ridisegna()" placeholder="filtro"></th>`).join('')+'</tr>':'')+'</thead><tbody id=tb></tbody></table><div id=piu></div>';
  $('griglia').innerHTML=h;const h1=document.querySelector('tr.t').getBoundingClientRect().height;document.documentElement.style.setProperty('--h1',h1+'px')}
 const R=righe(),n=Math.min(R.length,MOSTRA);let b='';
 for(let k=0;k<n;k++){const[r,o]=R[k];b+='<tr><td class=rn>'+(o+1)+'</td>';for(let j=0;j<nc;j++){const c=r[j]||{};let st='';
   if(c.f)st+='background:'+c.f+';';if(c.c)st+='color:'+c.c+';';if(c.i)st+='font-style:italic;';if(c.b)st+='font-weight:700;';
   const cls=(c.n!=null?'num':'')+((c.v||'').length>60&&!c.l?' lungo':'')+(j<bc?' bl'+(j==bc-1?' ultima':''):'');
   const lf=j<bc?`left:${left[j]}px;`:'';const t=c.l?`<a href="${esc(c.l)}" target=_blank rel=noopener>${esc(c.v||'apri')}</a>`:esc(c.v);
   b+=`<td class="${cls}" style="${lf}${st}" title="${esc(c.v)}">${t}</td>`}b+='</tr>'}
 $('tb').innerHTML=b;$('conta').textContent=R.length+' righe di '+f.righe.length+(n<R.length?' · ne mostro '+n:'');
 $('piu').innerHTML=n<R.length?`<button onclick="MOSTRA+=${PASSO*5};disegna()">Mostra altre righe</button>`:''}
let tmr=null;function ridisegna(){clearTimeout(tmr);tmr=setTimeout(()=>{MOSTRA=PASSO;disegna()},180)}
function ordina(j){ORD=ORD&&ORD[0]==j?(ORD[1]==1?[j,-1]:null):[j,1];document.querySelectorAll('[id^=o]').forEach(x=>x.textContent='');if(ORD)$('o'+j).textContent=ORD[1]==1?' ▲':' ▼';disegna()}
$('cerca').oninput=ridisegna;avvia();
</script>"""


def pagina_vedi(rel):
    percorso(rel); n = os.path.basename(rel)
    return PAGINA_VEDI.replace('__T__', html.escape(n)).replace('__Q__', urllib.parse.quote(rel)).replace('__F__', json.dumps(rel)[1:-1].replace("'", "\\'").replace('<', '\\u003c'))


# --------------------------------------------------------------------------------------------- server
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _s(self, corpo, tipo='text/html; charset=utf-8', codice=200, extra=None):
        if isinstance(corpo, str): corpo = corpo.encode()
        self.send_response(codice); self.send_header('Content-Type', tipo); self.send_header('Content-Length', str(len(corpo))); self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(corpo)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); p = u.path; f = (q.get('f') or [''])[0]
        try:
            if p == '/': return self._s(pagina_indice())
            if p == '/ultimo':             # v2.68.0: l'ultimo file di tutta Italia, già aperto con la casella di ricerca (pulsante del bot)
                N = elenco()['notte']
                return self._s('', codice=302, extra={'Location': '/vedi?f=' + urllib.parse.quote(N[0][1]) if N else '/'})
            if p == '/vedi': return self._s(pagina_vedi(f))
            if p == '/api/vista':          # un foglio alla volta (il file di tutta Italia è grande): ?f=…&s=indice
                v = vista(f); i = max(0, min(int((q.get('s') or ['0'])[0] or 0), len(v['fogli']) - 1))
                out = {'file': v['file'], 'convertito': v['convertito'], 'schede': [{'nome': x['nome'], 'righe': len(x['righe'])} for x in v['fogli']], 'indice': i, 'foglio': v['fogli'][i]}
                return self._s(json.dumps(out, ensure_ascii=False, separators=(',', ':')), 'application/json; charset=utf-8')
            if p == '/api/elenco': return self._s(json.dumps(elenco(), ensure_ascii=False), 'application/json; charset=utf-8')
            if p == '/scarica':
                x = percorso(f)
                return self._s(open(x, 'rb').read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                               extra={'Content-Disposition': "attachment; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(x))})
            if p.startswith('/regione/'):        # /regione/Campania → ultimo file settimanale della regione
                import schede_xlsx as SX
                x = SX.file_settimana(urllib.parse.unquote(p[len('/regione/'):]))
                if not x: return self._s('Nessun file settimanale per questa regione', 'text/plain; charset=utf-8', 404)
                return self._s('', codice=302, extra={'Location': '/vedi?f=' + urllib.parse.quote(_rel(x))})
            self._s('pagina non trovata', 'text/plain; charset=utf-8', 404)
        except ValueError as e: self._s(json.dumps({'errore': str(e)}) if p.startswith('/api/') else str(e), 'application/json' if p.startswith('/api/') else 'text/plain; charset=utf-8', 404)
        except Exception as e: self._s(json.dumps({'errore': repr(e)[:300]}), 'application/json', 500)


if __name__ == '__main__':
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 9906
    threading.Thread(target=prepara, daemon=True).start()
    import piattaforma
    print('Excel dei Comuni su porta', porta, flush=True)
    piattaforma.ServerTailnet((piattaforma.BIND, porta), H).serve_forever()     # solo questo computer e la tailnet
