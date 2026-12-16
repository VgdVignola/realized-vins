"""VinS Realized · SCHEDA DEL COMUNE dinamica (v2.0.0, 21/11/2026).
Una sola scheda, costruita ogni volta dalle fonti di VinS (rubrica, energia, siti, pagamenti, OpenCUP, pipeline), con la data di aggiornamento di ogni sezione.
  - schermo:  /scheda/<ipa>            pagina ottimizzata per la lettura (indice, tabelle, grafico, pulsanti)
  - stampa:   /scheda/<ipa>?stampa=1   stessa pagina in A4 a colori con intestazione del Comune e numero di pagina su ogni foglio
  - PDF:      pdf(ipa)                 SOLO quando serve (stampa, Telegram, WhatsApp): generato da Chrome, riusato finché i dati non cambiano
Uso da codice: html(ipa, stampa=False) · pdf(ipa) → percorso del PDF (cache per impronta dei dati) · dati(ipa)."""
import json, os, re, html as H, glob, hashlib, datetime, subprocess, tempfile, shutil, urllib.parse
import piattaforma as P
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati') + '/'
ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))
CHROME = P.CHROME
MESI = ['', 'gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic']
_C = {}
def _j(nome, default=None):
    """json con cache per data di modifica"""
    p = D + nome
    try: m = os.path.getmtime(p)
    except OSError: return default
    if _C.get(nome, (0, None))[0] != m: _C[nome] = (m, json.load(open(p)))
    return _C[nome][1]
e = lambda s: H.escape(str(s if s is not None else '').replace('\x92', '’').replace('¿', '’').replace('\x93', '“').replace('\x94', '”'))
def it(d):
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)', str(d or ''))
    if m: return f'{m[3]}/{m[2]}/{m[1]}'
    m = re.fullmatch(r'(\d{4})-(\d\d)', str(d or ''))
    if m: return f'{MESI[int(m[2])]} {m[1]}'          # solo mese e anno (es. SIOPE «nov 2026»)
    return str(d) if d else '—'
def eur(v): return f'{float(v):,.0f} €'.replace(',', '.') if v not in (None, '', 0) else '—'
def kk(v): return f'{round(v / 1000):,} k€'.replace(',', '.') if v else '—'
def var_html(x):
    if x is None: return ''
    col = '#dc2626' if x > 10 else '#16a34a' if x < -10 else '#6b7280'
    return f'<b style="color:{col}">{"+" if x > 0 else "−" if x < 0 else ""}{abs(x):.1f}%</b>'.replace('.', ',')
def tel(n): return f'<a href="tel:{e(n)}">{e(n.replace("+39", ""))}</a>' if n else ''
def ml(m): return f'<a href="mailto:{e(m)}">{e(m)}</a>' if m else ''
def nome_file(s): return re.sub(r'-+', '-', re.sub(r'[^A-Za-z0-9]+', '-', s.replace("'", '').replace('’', ''))).strip('-')
def cart_nome(s): return re.sub(r'\s+', ' ', re.sub(r'[\\/:*?"<>|’\']', '-', s)).strip()

def comune(ipa):
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']
    return next((c for c in R if c['ipa'] == ipa), None)

def dati(ipa):
    """tutti i dati della scheda con la data di ogni fonte"""
    c = comune(ipa)
    if not c: return None
    E = (_j('energia-comuni.json', {}).get('comuni') or {}).get(ipa) or {}
    EJ = _j('energia-comuni.json', {}); QJ = _j('anac-qualificazione.json', {}); RJ = _j('rubrica-comuni.json', {})
    S = _j(f'rubrica-siti/{ipa}.json', {}) or {}
    TP = _j(f'rubrica-pagamenti/{ipa}.json', {}) or {}
    OC = ((_j('opencup-comuni.json', {}) or {}).get('comuni') or {}).get(c['cf'].zfill(11), [])
    OCJ = _j('opencup-comuni.json', {}) or {}
    OPJ = _j('opere-comuni.json', {}) or {}; OP = (OPJ.get('comuni') or {}).get(c['cf'].zfill(11), [])
    SNJ = _j('spese-siope-comuni.json', {}) or {}; SN = (SNJ.get('comuni') or {}).get(ipa, {})
    P = (_j('realized-pipeline.json', {}) or {}).get(c['id'], {})
    G = ((_j('geo-comuni.json', {}) or {}).get(ipa) or {}).get('municipio') or {}
    import canale_acquisto as CA
    prof = CA.profilo(E); qual = CA.qualifica(c['cf'])
    tt = E.get('totali') or {}
    sp = {a: (tt.get(a) or (c['energia']['siope2024'] if a == '2024' else c['energia']['siope2025'] if a == '2025' else 0) or 0) for a in ('2023', '2024', '2025')}
    pc = lambda x, y: round((y / x - 1) * 100, 1) if x and y else None
    s26 = (E.get('siope') or {}).get('2026') or {}; s25 = (E.get('siope') or {}).get('2025') or {}
    m26 = sorted(m for m, v in s26.items() if v); tot26 = round(sum(s26[m] for m in m26), 2) if m26 else 0
    same25 = round(sum(s25.get(m, 0) for m in m26), 2)
    vals = [sp['2023'], sp['2024'], sp['2025']]
    stabile = all(v > 0 for v in vals) and (max(vals) - min(vals)) / min(vals) <= 0.10
    agg = {'anagrafica': c.get('aggiornatoIPA'), 'amministratori': (RJ.get('aggiornamenti') or {}).get('ammcom'), 'abitanti': '2025-01-01',
          'energia': EJ.get('siopeFinoA'), 'contratti': (EJ.get('creato') or '')[:10], 'qualificazione': QJ.get('letto'), 'punteggio': (c.get('buonComune') or {}).get('calcolato'),
          'sito': (S.get('letto') or '')[:10], 'opere': OPJ.get('letto'), 'speseSiope': SNJ.get('letto'), 'pagamenti': (TP.get('letto') or '')[:10], 'opencup': OCJ.get('letto'),
          'lavoro': max([a.get('data', '') for a in P.get('attivita', [])] or [''])}
    import tempestivita as TEMP
    try: ITP = TEMP.indicatore(ipa, TP)                     # v2.28.0: indicatore di tempestività dei pagamenti (PCC-MEF, riserva sito del Comune)
    except Exception as ex_: ITP = {'stato': 'nd', 'valore': None, 'testo': 'non disponibile', 'motivo': f'errore nella lettura ({type(ex_).__name__})', 'fonte': '', 'url': '', 'aggiornato': ''}
    agg['tempestivita'] = ITP.get('aggiornato') or None
    letti = [v for k, v in agg.items() if v and k not in ('abitanti', 'lavoro') and re.match(r'\d{4}-\d\d-\d\d', str(v)[:10])]
    return {'c': c, 'E': E, 'S': S, 'TP': TP, 'ITP': ITP, 'OC': OC, 'OP': OP, 'SN': SN, 'SNJ': {k: SNJ.get(k) for k in ('gruppi', 'chiave', 'anni', 'ultimoMese')}, 'P': P, 'G': G, 'prof': prof, 'qual': qual, 'sp': sp, 'var': [pc(sp['2023'], sp['2024']), pc(sp['2024'], sp['2025'])],
            'sp26': {'tot': tot26, 'mesi': len(m26), 'fino': m26[-1] if m26 else '', 'var': pc(same25, tot26) if m26 else None, 'stessi25': same25}, 'stabile': stabile, 'agg': agg,
            'ultimo': max([str(v)[:10] for v in letti] or ['']), 'siopeFino': EJ.get('siopeFinoA', '')}

def recente(o, da=2022):
    a = str(o.get('anno') or o.get('data') or '')[:4]; return a.isdigit() and int(a) >= da

def impronta(d):
    """cambia solo se cambiano i dati: serve a non rifare il PDF inutilmente"""
    return hashlib.sha1(json.dumps({'_modello': '2026-12-16-tempestivita', '_server': P.base(), **{k: d[k] for k in d if k not in ('G',)}}, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()[:16]

def grafico(E, h=190, w=680):
    """andamento mensile della spesa per anno (SVG)"""
    sp = E.get('siope') or {}; anni = [a for a in ('2023', '2024', '2025', '2026') if sp.get(a)]
    if not anni: return ''
    mx = max(max(sp[a].values() or [0]) for a in anni) or 1; mx = mx * 1.1
    col = {'2023': '#94a3b8', '2024': '#2563eb', '2025': '#16a34a', '2026': '#f59e0b'}
    L, B, T, Rr = 46, h - 24, 10, 10; X = lambda m: L + (w - L - Rr) * (m - 1) / 11; Y = lambda v: B - (B - T) * v / mx
    o = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Spesa mensile per energia">']
    for i in range(5):
        v = mx * i / 4; o.append(f'<line x1="{L}" x2="{w - Rr}" y1="{Y(v):.0f}" y2="{Y(v):.0f}" stroke="#e5e7eb"/><text x="{L - 4}" y="{Y(v) + 3:.0f}" font-size="9" text-anchor="end" fill="#6b7280">{round(v / 1000)}k</text>')
    for m in range(1, 13): o.append(f'<text x="{X(m):.0f}" y="{h - 8}" font-size="9" text-anchor="middle" fill="#6b7280">{MESI[m]}</text>')
    for a in anni:
        pts = [(m, sp[a].get(f'{m:02d}')) for m in range(1, 13) if sp[a].get(f'{m:02d}')]
        if len(pts) > 1:
            tratt = ' stroke-dasharray="5 3"' if a == '2026' else ''; punti = ' '.join('%.0f,%.0f' % (X(m), Y(v)) for m, v in pts)
            o.append(f'<polyline fill="none" stroke="{col[a]}" stroke-width="2"{tratt} points="{punti}"/>')
        for m, v in pts: o.append(f'<circle cx="{X(m):.0f}" cy="{Y(v):.0f}" r="2.4" fill="{col[a]}"/>')
    x0 = L + 8
    for a in anni: o.append(f'<rect x="{x0}" y="{T}" width="10" height="3" fill="{col[a]}"/><text x="{x0 + 13}" y="{T + 5}" font-size="9" fill="#374151">{a}{" parz." if a == "2026" else ""}</text>'); x0 += 70
    return ''.join(o) + '</svg>'

CSS = """
:root{--blu:#0b1fd6;--blu2:#0b4f8a;--grigio:#6b7280;--bordo:#d9dee8;--sfondo:#f5f7fb}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 -apple-system,Helvetica,Arial,sans-serif;color:#111827;background:var(--sfondo);-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pagina{max-width:980px;margin:0 auto;padding:14px 16px 40px}
.barra{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--bordo);padding:8px 16px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.barra a,.barra button{font:600 13px system-ui;border:1px solid var(--bordo);background:#fff;border-radius:8px;padding:6px 10px;cursor:pointer;color:#111827;text-decoration:none}.barra .pr{background:var(--blu);color:#fff;border-color:var(--blu)}
.barra .agg{margin-left:auto;color:var(--grigio);font-size:12px}
.testata{background:linear-gradient(135deg,#0b1fd6,#0b4f8a);color:#fff;border-radius:14px;padding:18px 20px;margin:14px 0}
.testata h1{margin:0;font-size:28px;line-height:1.15}.testata .sub{opacity:.9;margin-top:3px}
.testata .dati{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:4px 18px;margin-top:10px;font-size:13px}.testata a{color:#fff}
.testata .itp{margin-top:8px;font-size:13.5px;background:rgba(255,255,255,.12);border-radius:8px;padding:5px 10px}
.agg-box{margin-top:10px;display:inline-block;background:rgba(255,255,255,.16);border-radius:8px;padding:4px 10px;font-size:12.5px}
.carte{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:12px 0}
.carta{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:10px 12px;break-inside:avoid}.carta small{color:var(--grigio);display:block}.carta b.g{font-size:22px;display:block;line-height:1.2}
.badge{display:inline-block;border-radius:8px;padding:1px 8px;font:700 12px system-ui;color:#fff}
section.sez{background:#fff;border:1px solid var(--bordo);border-radius:12px;margin:12px 0;padding:12px 14px}
section.sez>h2{margin:0 0 8px;font-size:16px;color:var(--blu2);display:flex;justify-content:space-between;align-items:baseline;gap:8px;border-bottom:2px solid #e8edf7;padding-bottom:4px;break-after:avoid}
.agg{font:500 11px system-ui;color:var(--grigio);white-space:nowrap}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid #eef1f6;padding:4px 6px;text-align:left;vertical-align:top}th{background:#f1f5fb;font-size:12px;color:#374151}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.griglia{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:8px}.uff{border:1px solid var(--bordo);border-radius:10px;padding:7px 9px;break-inside:avoid;font-size:13px}.uff small{color:var(--grigio)}
.avviso{background:#fff4e5;border-left:4px solid #f59e0b;padding:6px 9px;margin:6px 0;border-radius:6px;font-size:13px;break-inside:avoid}
.nota{color:var(--grigio);font-size:12px}
#vicini h3{font-size:14px;color:var(--blu2);margin:12px 0 6px}#vicini table.vic{font-size:12px;min-width:860px}#vicini .leg{font-size:11px;border:1px solid var(--bordo);border-radius:8px;padding:6px 9px;margin:6px 0;background:#fafbff}#vicini small{color:var(--grigio)}
#vicini .bd{display:inline-block;padding:1px 8px;border-radius:10px;font-weight:700;color:#111}#vicini .b-ros{background:#ffd6d6;color:#8a0000}#vicini .b-ara{background:#ffe7b8;color:#6b4000}#vicini .b-ver{background:#d7f5df;color:#0d5c24}#vicini .b-gri{background:#e8e8e8;color:#333}#vicini .btn{display:inline-block;background:var(--blu);color:#fff!important;padding:5px 11px;border-radius:8px;font-weight:700;text-decoration:none;font-size:12.5px}a{color:var(--blu2)}.vuoto{color:#b8bec9}
@media print{
 body{background:#fff;font-size:10.5pt}.barra,.noprint{display:none!important}.pagina{max-width:none;padding:0}
 .testata{border-radius:6px;margin:0 0 8px;padding:12px 14px}.testata h1{font-size:22pt}
 section.sez{border-radius:6px;margin:8px 0;padding:8px 10px}section.sez>h2{font-size:12.5pt}table{font-size:9.5pt}.carte{grid-template-columns:repeat(5,1fr);gap:7px}.carte .carta{padding:8px 9px}.carte .carta b.g{font-size:15px!important}
 .griglia{grid-template-columns:repeat(2,1fr)}a{color:#0b4f8a;text-decoration:none}
 #vicini{break-before:page}#vicini table.vic{min-width:0;font-size:7.5pt}#vicini th,#vicini td{padding:2px 3px}#vicini .leg{font-size:7pt}
}
"""

# ---------------------------------------------------------------- ganci e cronostoria
def _media_prov(prov):
    return ((_j(f'studio-{prov}.json', {}) or {}).get('mediana€ab')) or 0

def punteggio_dettaglio(d):
    """scompone il punteggio «buon Comune» come lo calcola studio_provincia.py (stessi criteri): [(voce, punti, nota)]"""
    c, E, bc = d['c'], d['E'], d.get('c', {}).get('buonComune') or {}; k = c['ruoliChiave']
    tot = E.get('totali') or {}; s24 = tot.get('2024') or c['energia']['siope2024'] or 0; pc = s24 / c['abitanti'] if c['abitanti'] else 0; med = _media_prov(c['provincia'])
    rif = datetime.date.fromisoformat(bc['calcolato']) if bc.get('calcolato') else datetime.date.today()
    scad = E.get('prossimaScadenza', ''); giorni = (datetime.date.fromisoformat(scad) - rif).days if scad else None
    R = [('Spesa per energia 2024', min(s24 / 25000, 30), f'{eur(s24)}: 1 punto ogni 25.000 € (massimo 30)')]
    if med and pc > med * 1.2: R.append(('Spesa per abitante sopra la mediana', 15, f'{pc:.1f} € per abitante contro una mediana provinciale di {med:.1f} € (oltre +20%)'))
    if giorni is not None and 0 <= giorni <= 365: R.append(('Contratto in scadenza', 20, f'scadenza stimata {it(scad)} (entro 12 mesi)'))
    elif giorni is not None and giorni < 0: R.append(('Contratto stimato scaduto', 15, f'scadenza stimata {it(scad)}: possibile proroga'))
    elif not E.get('nContrattiEE'): R.append(('Nessun contratto energia trovato', 10, 'nessun CIG sull’energia 2023–25: da capire come compra'))
    if E.get('consip'): R.append(('In convenzione Consip', -5, 'spazio di intervento più stretto (controllo e back office)'))
    if E.get('nLuce'): R.append(('Contratti di servizio luce / illuminazione', -5, 'l’energia può essere dentro un canone pluriennale'))
    if any('nessun pagamento' in n for n in E.get('note', [])): R.append(('Mesi senza pagamenti', 5, 'possibili arretrati o conguagli'))
    if k['commissari']: R.append(('Comune commissariato', -10, 'interlocutori diversi e tempi più lunghi'))
    if k['tecnico'] and any(u['telefono'] for u in k['tecnico']): R.append(('Ufficio tecnico raggiungibile', 5, 'telefono dell’ufficio tecnico noto'))
    return R, round(sum(r[1] for r in R), 1)

def _classifica(c):
    """posizione per punteggio nella provincia e nella regione"""
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']; mio = (c.get('buonComune') or {}).get('punteggio') or 0
    reg = c.get('regione') or 'Campania'
    P = [x for x in R if x['provincia'] == c['provincia']]; G = [x for x in R if (x.get('regione') or 'Campania') == reg]
    pos = lambda L: 1 + sum(1 for x in L if ((x.get('buonComune') or {}).get('punteggio') or 0) > mio)
    return pos(P), len(P), pos(G), len(G)

def _eventi(d):
    """(data, categoria, testo, giunta_attuale) ordinati dal più recente"""
    c, E, OP, SN, P, k = d['c'], d['E'], d['OP'], d['SN'], d['P'], d['c']['ruoliChiave']
    ev = []; sind = k['sindaco']; comm = k['commissari']
    cut = (sind or {}).get('inCarica') or min([x.get('inCarica') or '9999' for x in comm] or ['']) or ''
    if sind:
        ev.append((sind.get('elezione') or '', 'Governo', f'Elezione del sindaco <b>{e(sind["nome"])}</b>' + (f' · lista {e(sind.get("lista", "")[:60])}' if sind.get('lista') else ''), False))
        if sind.get('inCarica'): ev.append((sind['inCarica'], 'Governo', f'Insediamento del sindaco {e(sind["nome"])}', True))
    for x in comm: ev.append((x.get('inCarica') or '', 'Governo', f'{e(x["carica"])}: <b>{e(x["nome"])}</b> (Comune commissariato)', True))
    v = k['vicesindaco']
    if v and v.get('inCarica'): ev.append((v['inCarica'], 'Governo', f'Vicesindaco: {e(v["nome"])}', True))
    for x in E.get('contratti', []):
        if x.get('data'): ev.append((x['data'], 'Energia', f'{e(x.get("categoria", ""))}: {e((x.get("oggetto") or "")[:110])} · {eur(num_(x.get("importo")))} · {e(x.get("procedura", ""))}' + (f' · fornitore {e(x["fornitore"][:40])}' if x.get('fornitore') else ''), x['data'] >= cut > ''))
    altre = 0
    for o in sorted(OP, key=lambda o: -(o.get('importo') or 0)):
        data_ = o.get('data') or (f'{o["anno"]}-06-30~' if str(o.get('anno') or '').isdigit() else '')      # OpenCUP dà solo l'anno: si ordina a metà anno e si mostra l'anno
        if not data_ or data_[:4] < (cut[:4] if cut else '2022'): continue
        if not o.get('energia'):
            if (o.get('importo') or 0) < 250000 or altre >= 8: continue            # opere non energetiche: solo le 8 più grandi
            altre += 1
        ev.append((data_, 'Opere', f'{"⚡ " if o.get("energia") else ""}{e(o["titolo"][:110])} · {eur(o.get("importo"))} · {e(o["fonte"])} {e(o.get("stato", ""))}', bool(cut) and data_[:4] >= cut[:4]))
    tot = E.get('totali') or {}; anni = sorted(a for a in tot if tot[a])
    for a0, a1 in zip(anni, anni[1:]):
        if tot[a0] and abs(tot[a1] / tot[a0] - 1) > 0.25 and a1 != str(datetime.date.today().year): ev.append((f'{a1}-12-31', 'Spesa', f'Spesa energia {a1}: {eur(tot[a1])}, <b>{"+" if tot[a1] > tot[a0] else "−"}{abs(tot[a1] / tot[a0] - 1) * 100:.0f}%</b> sul {a0} ({eur(tot[a0])})', f'{a1}-12-31' >= cut > ''))
    if E.get('prossimaScadenza'): ev.append((E['prossimaScadenza'], 'Energia', f'Scadenza stimata del contratto di energia (da verificare)', False))
    for a in P.get('attivita', []):
        if a.get('data'): ev.append((a['data'], 'Realized', f'{e(a.get("tipo", ""))} · {e(a.get("esito", ""))}', False))
    return sorted([x for x in ev if x[0]], key=lambda x: x[0], reverse=True), cut

def num_(x):
    try: return float(str(x).replace(',', '.'))
    except Exception: return 0.0

RX_EFF = re.compile(r'\bled\b|relamping|efficientament|efficienza energetica|risparmio energetic|riqualificazione energetica|fotovolta|pomp[ae] di calore|cappotto|infissi|serrament|caldai[ae] a condensazione|nzeb|ammodernamento.{0,40}illuminazione|illuminazione pubblica.{0,40}(adeguament|ammodernament|riqualific|efficient)|solare termico|building automation|telecontrollo', re.I)
def opere_efficientamento(OP):
    """opere su efficienza energetica (OpenCUP / ANAC): dopo questi interventi la potenza impegnata dei POD va rivista"""
    v, out = set(), []
    for o in OP:
        t = o.get('titolo') or ''
        if not RX_EFF.search(t) or (o.get('id'), t[:60]) in v: continue
        v.add((o.get('id'), t[:60])); out.append(o)
    return sorted(out, key=lambda o: str(o.get('anno') or o.get('data') or ''), reverse=True)

def miglioramenti(d):
    c, E, prof, qual, var = d['c'], d['E'], d['prof'], d['qual'], d['var']; M = []
    tr = var[1]
    if tr is not None and tr > 10: M.append(f'Spesa in salita del {tr:.0f}% nel 2025: verificare potenza impegnata, energia reattiva, ricalcoli e voci non dovute nelle fatture.')
    if prof['canale'] == 'diretto' and prof['nAffDiretti'] >= 3: M.append(f'{prof["nAffDiretti"]} affidamenti diretti sull’energia: valutare un unico contratto o l’adesione a convenzione, evitando il frazionamento (art. 50 e art. 14 D.Lgs. 36/2023).')
    if prof['canale'] == 'nessuno': M.append('Nessun CIG sull’energia 2023–25: capire con quale atto si compra (proroga, salvaguardia, altra stazione appaltante) e a quali prezzi.')
    if prof['canale'] == 'consip': M.append('Acquisto in convenzione: controllare che le fatture applichino prezzi e parametri della convenzione e verificare la convenienza (deroga solo con prezzo inferiore di almeno il 2%).')
    if E.get('prossimaScadenza') and E['prossimaScadenza'] < datetime.date.today().isoformat(): M.append(f'Contratto stimato scaduto il {it(E["prossimaScadenza"])}: verificare se è in proroga e preparare per tempo la scelta successiva.')
    elif E.get('prossimaScadenza'): M.append(f'Contratto in scadenza stimata il {it(E["prossimaScadenza"])}: preparare per tempo procedura o adesione a convenzione.')
    if E.get('nLuce'): M.append('Contratti di servizio luce o illuminazione: capire se l’energia è inclusa nel canone e chi controlla i consumi reali.')
    if any('nessun pagamento' in n for n in E.get('note', [])): M.append('Mesi senza pagamenti per energia: possibili arretrati o conguagli da riconciliare con le fatture.')
    if not qual.get('qualificato'): M.append('Stazione appaltante non qualificata ANAC: sopra 140.000 € deve passare da una centrale di committenza o da un soggetto aggregatore.')
    if opere_efficientamento(d['OP']): M.append('Opere di efficientamento già fatte (LED, fotovoltaico, pompe di calore, edifici): rivedere i contatori collegati, cioè picchi di assorbimento e potenza impegnata, che spesso restano quelli di prima.')
    M.append('Elenco delle utenze (POD) e fatture degli ultimi 12 mesi: base per accorpare le fatture e controllare ogni punto di prelievo.')
    M.append('Un unico interlocutore verso il fornitore: reclami, rettifiche, scadenze e rapporti con il distributore, senza carico sugli uffici del Comune.')
    return M

def sezioni_ganci(d, corpo, stampa_=False):
    c, E, prof, qual, OP, ag = d['c'], d['E'], d['prof'], d['qual'], d['OP'], d['agg']; sp = d['sp']; k = c['ruoliChiave']; bc = c.get('buonComune') or {}
    nome = c['nome']; opn = [o for o in OP if o.get('energia') and recente(o)][:3]
    # ---- ganci
    sa = []
    sa.append(f'La spesa per energia elettrica è stata <b>{kk(sp["2024"])}</b> nel 2024 e <b>{kk(sp["2025"])}</b> nel 2025' + (f' ({var_html(d["var"][1])})' if d['var'][1] is not None else '') + ' (SIOPE, pagamenti).')
    if E.get('fornitoreUltimo') or prof['canale'] != 'nessuno': sa.append(f'Come compra: <b>{e(prof["canaleNome"])}</b>' + (f', ultimo fornitore noto <b>{e(E["fornitoreUltimo"])}</b>' if E.get('fornitoreUltimo') else '') + (f', scadenza stimata {it(E["prossimaScadenza"])}' if E.get('prossimaScadenza') else '') + '.')
    else: sa.append('Sull’energia non risultano CIG 2023–25: lo chiediamo noi, senza presumere.')
    if opn: sa.append('Progetti su energia e illuminazione: ' + '; '.join(f'<b>{e(o["titolo"][:70])}</b> ({eur(o.get("importo"))}, {e(str(o.get("anno") or it(o.get("data"))))})' for o in opn) + '.')
    oe = opere_efficientamento(OP)
    if oe: sa.append(f'Opere di <b>efficientamento</b> già finanziate o realizzate: <b>{len(oe)}</b> (' + '; '.join(f'{e(o["titolo"][:60])} – {e(str(o.get("anno") or it(o.get("data")) or ""))}' for o in oe[:3]) + ').')
    if k['commissari']: sa.append('Il Comune è <b>commissariato</b>: gli interlocutori sono i commissari e i responsabili degli uffici.')
    ap = {'Sindaco o assessore': f'«Abbiamo studiato i dati pubblici del Comune di {nome}: la spesa per energia è passata da {kk(sp["2024"])} a {kk(sp["2025"])}. Vorremmo mostrarvi in 20 minuti cosa abbiamo visto e come si può alleggerire il lavoro degli uffici.»',
          'Tecnico / RUP': f'«Abbiamo visto i vostri progetti su illuminazione ed efficienza e i contratti di energia. Possiamo aiutarvi a mettere in ordine utenze e fatture e a fare da interlocutore unico verso il fornitore, senza cambiare le vostre competenze.»',
          'Ragioneria': f'«Dai pagamenti pubblicati su SIOPE vediamo l’andamento mensile della spesa per energia. Se ci date l’elenco delle utenze, controlliamo le fatture e le segnaliamo eventuali anomalie prima della liquidazione.»'}
    cal, tot = punteggio_dettaglio(d); pp, np_, pg, ng = _classifica(c)
    tab = '<table><tr><th>Criterio</th><th class="n">Punti</th><th>Perché</th></tr>' + ''.join(f'<tr><td>{e(a)}</td><td class="n"><b>{b:+.1f}</b></td><td class="nota">{e(n)}</td></tr>' for a, b, n in cal) + f'<tr><td><b>Punteggio</b></td><td class="n"><b>{tot:.1f}</b></td><td class="nota">salvato: {bc.get("punteggio", "—")} · calcolato il {it(bc.get("calcolato"))}</td></tr></table>'
    if oe: ap['Tecnico / RUP (opere di efficientamento)'] = f'«Abbiamo visto che il Comune di {nome} ha fatto interventi di efficientamento, per esempio {e(oe[0]["titolo"][:60].lower())}. Spesso dopo questi lavori i contatori restano con la potenza di prima: guardando i picchi di assorbimento si può abbassare la potenza impegnata e far rendere davvero l’investimento. È una pratica, non un lavoro.»'
    prop = ['<b>Revisione preliminare</b> di spese e fatture, a partire dall’elenco delle utenze: controllo di potenza, energia reattiva, IVA e accise, ricalcoli e anomalie.',
            '<b>Accorpamento delle fatture</b> e dei punti di prelievo, dove possibile, per ridurre il carico degli uffici (da verificare sulle utenze reali).',
            '<b>Un unico interlocutore</b> verso il fornitore di energia: reclami, rettifiche, scadenze e passaggi di contratto, con il Comune che decide e firma sempre.',
            '<b>Revisione delle potenze</b> dei POD dopo le opere di efficientamento: studio dei picchi di assorbimento (curve di carico) ed eventuale riduzione della potenza impegnata.',
            'Verifica della <b>convenienza</b> rispetto alla convenzione Consip e preparazione delle scadenze, nei limiti della legge (la scelta resta del Comune).']
    li = lambda L: '<ul style="margin:4px 0;padding-left:20px">' + ''.join(f'<li>{x}</li>' for x in L) + '</ul>'
    corpo.append(sez('🎯 Ganci per la conversazione', f'<h3 style="margin:2px 0;font-size:13px">Cosa sappiamo del Comune (dati pubblici)</h3>{li(sa)}'
                     f'<h3 style="margin:8px 0 2px;font-size:13px">Perché proprio {e(nome)}</h3><p>Nella nostra stima interna il Comune ha <b>{tot:.1f} punti</b>: è <b>{pp}º su {np_}</b> nella provincia e <b>{pg}º su {ng}</b> nella regione. Il punteggio non è un giudizio sul Comune: indica dove la spesa per energia e la situazione dei contratti lasciano più spazio a un controllo.</p>'
                     f'<h3 style="margin:8px 0 2px;font-size:13px">Come si calcola il punteggio</h3>{tab}'
                     f'<h3 style="margin:8px 0 2px;font-size:13px">Cosa possiamo proporre (ipotesi da verificare insieme)</h3>{li(prop)}'
                     + (('<h3 style="margin:8px 0 2px;font-size:13px">⚡ Dopo l’efficientamento: i contatori vanno rivisti</h3>'
                        '<p>Gli interventi di efficientamento riducono i consumi, ma <b>da soli possono non bastare</b>: se la <b>potenza impegnata</b> dei contatori resta quella di prima, il Comune continua a pagare in bolletta la quota potenza e gli oneri legati alla potenza come se nulla fosse cambiato.</p>'
                        + li(['<b>Quali contatori</b>: i POD collegati alle opere (illuminazione pubblica, scuole, palestre, uffici).',
                              '<b>Studio dei picchi</b>: potenza massima prelevata mese per mese (bollette o curve di carico del distributore) confrontata con la potenza impegnata.',
                              '<b>Riduzione della potenza impegnata</b> (variazione di potenza in diminuzione) dove i picchi restano stabilmente più bassi, con un margine di sicurezza per evitare distacchi o supplementi.',
                              '<b>Controllo dopo la variazione</b>: verifica nelle bollette successive di quota potenza e superamenti.'])
                        + '<p class="nota">È una pratica <b>solo contrattuale</b> verso fornitore e distributore, nessun lavoro. Le opere elencate vengono da OpenCUP/ANAC: verificare con il tecnico quali sono state davvero completate e quali POD alimentano.</p>'
                        + '<table><tr><th>Anno</th><th>Opera</th><th class="n">Importo</th><th>Fonte</th></tr>' + ''.join(f'<tr><td>{e(str(o.get("anno") or it(o.get("data")) or ""))}</td><td>{e(o["titolo"][:110])}</td><td class="n">{eur(o.get("importo"))}</td><td>{e(o.get("fonte", ""))}</td></tr>' for o in oe[:8]) + '</table>') if oe else '')
                     + f'<h3 style="margin:8px 0 2px;font-size:13px">Frasi di apertura</h3>' + ''.join(f'<p style="margin:3px 0"><b>{e(r)}</b> — {t}</p>' for r, t in ap.items())
                     + ('' if stampa_ else '<div class="noprint" style="margin-top:10px;padding:8px 10px;background:#f1f5fb;border-radius:8px"><b>✨ Testo personalizzato (modelli NVIDIA Nemotron)</b> '
                        '<select id="ttipo"><option value="apertura_sindaco">Apertura per sindaco/assessore</option><option value="apertura_tecnico">Apertura per tecnico/RUP</option><option value="apertura_ragioneria">Apertura per ragioneria</option><option value="riepilogo">Riepilogo per chi telefona</option><option value="miglioramenti">Aree di miglioramento</option><option value="cronostoria">Commento sulla cronostoria</option></select> '
                        '<button id="tgen" style="font:600 13px system-ui;border:1px solid #0b1fd6;background:#0b1fd6;color:#fff;border-radius:8px;padding:4px 10px;cursor:pointer">Genera</button> <span id="tinfo" class="nota"></span>'
                        '<textarea id="ttesto" rows="6" style="display:none;width:100%;margin-top:6px;font:13px system-ui;padding:6px;border:1px solid #d9dee8;border-radius:8px"></textarea>'
                        '<div id="tcopia" style="display:none;margin-top:4px"><button onclick="navigator.clipboard.writeText(document.getElementById(\'ttesto\').value)" style="font:12px system-ui;border:1px solid #d9dee8;background:#fff;border-radius:8px;padding:3px 8px;cursor:pointer">Copia</button> <span class="nota">Il testo usa solo i dati della scheda e i numeri sono controllati; rileggilo prima di usarlo.</span></div>'
                        '<script>document.getElementById("tgen").onclick=async function(){const i=document.getElementById("tinfo"),t=document.getElementById("ttesto");this.disabled=true;i.textContent="genero con Nemotron…";t.style.display="none";document.getElementById("tcopia").style.display="none";'
                        f'try{{const r=await (await fetch("/api/realized/comune/testo",{{method:"POST",headers:{{"Content-Type":"application/json"}},body:JSON.stringify({{ipa:"{e(c["ipa"])}",tipo:document.getElementById("ttipo").value}})}})).json();'
                        'if(r.errore){i.textContent="✗ "+r.errore}else if(!r.testo){i.textContent="✗ "+(r.avvisi||[]).join(" · ")}else{t.value=r.testo;t.style.display="block";document.getElementById("tcopia").style.display="block";i.textContent="✓ "+r.modello.split("/")[1]+" · "+r.secondi+" s · "+r.verifica+((r.avvisi||[]).length?" · "+r.avvisi.join(" · "):"")}}catch(x){i.textContent="✗ "+x}this.disabled=false}</script></div>')
                     + '<p class="nota"><b>Attenzione:</b> nessuna promessa di risparmio prima dell’analisi; il Comune decide e firma; niente doni o favori; dire che i dati sono pubblici e da verificare con loro. Vedi il mansionario (ruolo dell’intermediario).</p>', ag['punteggio'], 'ganci'))
    # ---- cronostoria
    ev, cut = _eventi(d); COL = {'Governo': '#7c3aed', 'Energia': '#d97706', 'Opere': '#78350f', 'Spesa': '#dc2626', 'Realized': '#0b1fd6'}
    riga = lambda x: f'<tr style="{"background:#f5f3ff" if x[3] else ""}"><td class="n" style="white-space:nowrap">{x[0][:4] if x[0].endswith("~") else it(x[0])}</td><td><span class="badge" style="background:{COL.get(x[1], "#6b7280")}">{x[1]}</span></td><td>{x[2]}{" <small class=nota>· giunta attuale</small>" if x[3] else ""}</td></tr>'
    nuovi = [x for x in ev if x[3]]; contr = [x for x in nuovi if x[1] == 'Energia']; ope = [x for x in nuovi if x[1] == 'Opere']
    intro = (f'<p>Dal <b>{it(cut)}</b> (insediamento dell’attuale amministrazione): <b>{len(contr)}</b> atti di acquisto su energia/illuminazione e <b>{len(ope)}</b> opere rilevanti registrati nelle fonti pubbliche.</p>' if cut else '<p class="vuoto">Data di insediamento non disponibile: gli eventi non sono separati per amministrazione.</p>')
    mg = miglioramenti(d)
    corpo.append(sez(f'🕰 Cronostoria del Comune ({len(ev)} eventi)', intro + ('<table><tr><th>Data</th><th>Tipo</th><th>Cosa è successo</th></tr>' + ''.join(riga(x) for x in ev[:30]) + '</table>' if ev else '<p class="vuoto">Nessun evento ricavabile dalle fonti.</p>')
                     + (f'<p class="nota">Primi 30 eventi su {len(ev)}. Fonti: Ministero dell’Interno (elezioni e organi), ANAC (CIG), OpenCUP e ANAC (opere), SIOPE (spesa), diario VinS. Le scadenze sono stime da verificare. «Giunta attuale» = dopo l’insediamento indicato.</p>' if len(ev) > 30 else '<p class="nota">Fonti: Ministero dell’Interno, ANAC, OpenCUP, SIOPE, diario VinS. Scadenze stimate da verificare.</p>')
                     + '<h3 style="margin:8px 0 2px;font-size:13px">Come si può migliorare ancora</h3>' + li(mg), ag['amministratori'], 'cronostoria'))


RX_C = {'tecnico': r'tecnic|lavori pubblic|\bll\.?pp|urbanistic|edilizia|manutenz|patrimonio|ambiente|territorio',
        'ragioneria': r'ragioner|bilancio|finanz|tribut|economat|contabil|tesor|entrate',
        'segreteria': r'segreter|affari general|protocollo|aa\.?\s?gg|gabinetto|staff del sindaco|sindaco'}
def contatti_suggeriti(d, max_per_ruolo=2):
    """chi chiamare, in ordine di priorità, con telefono e mail (solo uffici e numeri istituzionali, da Indice PA e dal sito del Comune)"""
    c, S, k = d['c'], d['S'], d['c']['ruoliChiave']; out = []; visti = set()
    def aggiungi(ruolo, perche, nome, uff, tel, diretto, mail, pec, fonte, data):
        chiave = (ruolo, tel or mail or nome)
        if chiave in visti or not (tel or diretto or mail or pec): return
        visti.add(chiave); out.append({'ruolo': ruolo, 'perche': perche, 'nome': nome, 'ufficio': uff, 'tel': tel, 'diretto': diretto, 'mail': mail, 'pec': pec, 'fonte': fonte, 'data': data})
    PER = {'tecnico': ('Responsabile tecnico / RUP', 'gestisce utenze, illuminazione e contratti di energia'), 'tesoreria': ('Ragioneria / servizio finanziario', 'liquida le fatture e conosce i pagamenti'),
           'segreteria': ('Segreteria / AA.GG. / protocollo', 'fissa gli appuntamenti con sindaco e assessori e smista la PEC')}
    for tipo in ('tecnico', 'tesoreria', 'fatture', 'segreteria'):
        n = 0
        for u in sorted(k.get(tipo) or [], key=lambda u: -(1 if (u['telefono'] or u['telResponsabile']) else 0)):
            if n >= max_per_ruolo: break
            ruolo, perche = PER.get('tesoreria' if tipo == 'fatture' else tipo, ('Ufficio', ''))
            if tipo == 'fatture': ruolo = 'Ufficio fatture (SDI)'; perche = 'riceve e registra le fatture elettroniche'
            aggiungi(ruolo, perche, u['responsabile'], u['nome'].title(), u['telefono'], u['telResponsabile'] if u['telResponsabile'] != u['telefono'] else '', u['mailResponsabile'] or u['mail'], u['pec'], 'Indice PA', u['aggiornato']); n += 1
    cen = (S.get('centralino') or [{}])[0].get('numero', '')
    if cen: aggiungi('Centralino', 'primo numero da chiamare; chiedere gli uffici sopra', '', 'Centralino del Comune', cen, '', c['mail'], c['pec'], 'sito del Comune', (S.get('letto') or '')[:10])
    elif c['pec']: aggiungi('Protocollo / PEC', 'per le comunicazioni scritte', '', 'Protocollo', '', '', c['mail'], c['pec'], 'Indice PA', c.get('aggiornatoIPA') or '')
    # candidati dal sito (numeri che per pagina o contesto sembrano di quell'ufficio): da verificare
    for tipo, ruolo in (('tecnico', 'Responsabile tecnico / RUP'), ('ragioneria', 'Ragioneria / servizio finanziario'), ('segreteria', 'Segreteria / AA.GG. / protocollo')):
        if any(x['ruolo'] == ruolo and x['tel'] for x in out): continue
        for t in S.get('telefoni') or []:
            testo = (t.get('pagina', '') + ' ' + t.get('contesto', '')).lower()
            if re.search(RX_C[tipo], testo) and not t['numero'].startswith('+390000'):
                aggiungi(ruolo, 'numero trovato sul sito, DA VERIFICARE', '', t.get('pagina', '')[:40], t['numero'], '', '', '', 'sito del Comune (candidato)', (S.get('letto') or '')[:10]); break
    ordine = {'Responsabile tecnico / RUP': 0, 'Ragioneria / servizio finanziario': 1, 'Ufficio fatture (SDI)': 2, 'Segreteria / AA.GG. / protocollo': 3, 'Centralino': 4}
    return sorted(out, key=lambda x: ordine.get(x['ruolo'], 9))

def orari_sito(d):
    return [f'{x.get("pagina", "")[:24]}: {x.get("testo", "")[:80]}' for x in (d['S'].get('orari') or [])[:2]]

def testo_contatti(d, n=4):
    """righe per il messaggio WhatsApp: chi chiamare con numero e mail"""
    R = []
    for i, x in enumerate([y for y in contatti_suggeriti(d, 1) if (y['tel'] or y['diretto'] or y['mail'])][:n], 1):
        tel = (x['tel'] or x['diretto'] or '').replace('+39', '')
        R.append(f"{i}. {x['ruolo']}" + (f" · {x['nome']}" if x['nome'] else '') + (f" · ☎ {tel}" if tel else '') + (f" · ✉ {x['mail']}" if x['mail'] else '') + (' (da verificare)' if 'candidato' in x['fonte'] else ''))
    return R

def sez(titolo, corpo, agg=None, idn=''):
    return f'<section class="sez" id="{idn}"><h2><span>{titolo}</span>{f"<span class=agg>agg. {it(agg)}</span>" if agg else ""}</h2>{corpo}</section>'

# ---------------------------------------------------------------- v2.16.0 quadro del Comune (quadro_comuni.py → dati/quadro-comuni.json)
def _num(v, dec=1): return f'{float(v):,.{dec}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
def _m(v):
    """«dato mancante» scritto in chiaro, mai una cella vuota"""
    return '<span style="color:#b91c1c;font-style:italic">dato mancante</span>' if v in (None, '', 'dato mancante') else e(v)
def _d(v): return _m(v) if v in (None, '', 'dato mancante') else e(it(v))
AGG_COL = {'aderisce': ('Aderisce', '#7c3aed'), 'potrebbe': ('Potrebbe aderire', '#d97706'), 'nessuno': ('Nessun aggregatore', '#64748b')}
def quadro_carte_sezioni(ipa):
    """carte in testata e sezioni nuove: contratto attuale e convenzione con le date, soggetto aggregatore e prezzo da battere,
    spesa elettrica per abitante e benchmark, segnali di rischio, referente. Niente dati: liste vuote."""
    import quadro_comuni as QC
    q = QC.per_comune(ipa)
    if not q: return [], [], None
    sp, ag, bm = q['spesa'], q['aggregatore'], q.get('benchmark') or {}
    t, col = AGG_COL[ag['stato']]
    carte = [f'<div class="carta"><small>Energia elettrica per abitante ({e(sp["anno"])})</small><b class="g">{(_num(sp["euroAb"]) + " €") if sp.get("euroAb") else "—"}</b>'
             f'<small>{(_num(sp["pctCorrente"]) + "% della spesa corrente") if sp.get("pctCorrente") else "% spesa corrente: dato mancante"}'
             + (f' · mediana fascia {_num(bm["medianaRegione"] or bm["medianaItalia"])} €' if (bm.get("medianaRegione") or bm.get("medianaItalia")) else '') + '</small></div>',
             f'<div class="carta"><small>Soggetto aggregatore</small><b class="g" style="font-size:16px;color:{col}">{t}</b><small>{e(ag["ente"] or "solo Consip o gare proprie")}{" · Consip in corso" if ag.get("consip") else ""}</small></div>']
    S = []
    # ---- contratto attuale e convenzione
    def riga(nome, k):
        if not k or k.get('stato') == 'dato mancante':
            return (f'<tr><td><b>{nome}</b></td><td colspan="6">{_m(None)}: nessun contratto di fornitura nei CIG ANAC'
                    + (' · risultano atti di <b>salvaguardia</b>' if (k or {}).get('salvaguardia') else '') + '. Chiedere al Comune o leggere una bolletta.</td></tr>')
        cv = k.get('convenzione')
        conv = (f'{_m(cv["gara"])}<br><small class="nota">{_m(cv["centrale"])} · {_d(cv["inizio"])} → {_d(cv["fine"])} · {e(cv["aff"])}</small>' if cv else '—')
        st = {'in corso': '#16a34a', 'scaduto': '#b91c1c'}.get(k['stato'], '#64748b')
        return (f'<tr><td><b>{nome}</b><br><small class="nota">{e(k["tipo"])}</small></td><td>{_m(k["fornitore"])}<br><small class="nota">{e(k.get("fonteFornitore") or "")}</small></td>'
                f'<td><a href="{e(k["linkAnac"])}" target="_blank">{e(k["cig"])}</a><br><small class="nota">{e(k["oggetto"][:110])}</small></td>'
                f'<td>{_d(k["inizio"])}{"<br><small class=nota>stimata</small>" if k.get("inizioStimato") else ""}</td>'
                f'<td><b>{_d(k["fine"])}</b><br><small style="color:{st};font-weight:700">{e(k["stato"] if k["stato"] != "scaduto" else "ultimo noto scaduto")}</small></td>'
                f'<td>{e(k["livello"])}<br><small class="nota">{e(k.get("comeFine") or "")}</small></td><td>{conv}</td></tr>')
    S.append(('📅 Contratto attuale e convenzione (date di inizio e fine)', '<table><tr><th>Fornitura</th><th>Fornitore</th><th>CIG</th><th>Inizio</th><th>Fine</th><th>Affidabilità</th><th>Convenzione (inizio → fine)</th></tr>'
              + riga('⚡ Energia elettrica', q.get('elettrica')) + riga('🔥 Gas', q.get('gas')) + '</table>'
              + '<p class="nota">Contratto principale = il più grande per importo fra quelli in corso e quelli firmati nell’ultimo anno (CIG ANAC). Affidabilità della data: A letta sull’atto · B perfezionamento ANAC + durata · C stima (convenzione, anno nell’oggetto) · C~ stima dalla cadenza dei rinnovi (±2–4 mesi) · D senza durata. '
              '«Ultimo noto scaduto» = non risulta un CIG più recente: possibile proroga, salvaguardia o contratto non ancora pubblicato. Elenco di tutti i Comuni: <a href="/scadenze-comuni" target="_blank">scadenze dei contratti</a>.</p>', 'contrattoattuale'))
    # ---- soggetto aggregatore e prezzo da battere
    pot, cl = ag.get('potenziale'), ag.get('consipLotto')
    ade = ''.join(f'<tr><td>{e(o["nome"])}</td><td>{e(", ".join(o["categorie"]))}</td><td>{o["n"]}</td><td>{_d(o["ultimo"])}</td><td>{_d(o["fine"])}</td><td>{"in corso" if o["fine"] and o["fine"] >= datetime.date.today().isoformat() else ("recente, copertura finita" if o["attuale"] else "passata")}</td></tr>' for o in ag.get('aderenze') or [])
    prezzo = []
    if pot and pot.get('offerta'): prezzo.append(f'<li><b>{e(pot["nome"])}</b>: {e(pot["offerta"])}{(" · <b>prezzo da battere " + e(pot["spread"]) + "</b>") if pot.get("spread") else " · spread non pubblicato"} <small class="nota">{e(pot["aff"])}{(" · <a href=" + chr(34) + e(pot["fonte"]) + chr(34) + " target=_blank>fonte</a>") if pot.get("fonte") else ""}</small></li>')
    if cl: prezzo.append(f'<li><b>Consip</b>: {e(cl["convenzione"])} lotto {e(cl["lotto"])} ({e(cl["area"])}), fornitore <b>{e(cl["fornitore"])}</b> · spread da leggere sulla guida alla convenzione <small class="nota">[Probabile] tabella dei lotti · <a href="{e(cl["fonte"])}" target="_blank">fonte</a></small></li>')
    S.append(('🤝 Soggetto aggregatore e prezzo da battere',
              f'<p><b style="background:{col};color:#fff;padding:2px 8px;border-radius:8px">{t}</b> {e(ag["ente"])} <small class="nota">{e(ag["aff"])}</small></p>'
              + (f'<table><tr><th>Convenzione</th><th>Forniture</th><th>CIG derivati</th><th>Ultima adesione</th><th>Copertura fino a</th><th>Stato</th></tr>{ade}</table>' if ade else '<p class="vuoto">Nessuna adesione a Consip o a un aggregatore nei CIG ANAC 2023–2026.</p>')
              + ('<h3 style="margin:8px 0 2px;font-size:13px">Offerte disponibili oggi (prezzo da battere)</h3><ul style="margin:0;padding-left:18px">' + ''.join(prezzo) + '</ul>' if prezzo else '')
              + '<p class="nota">Tre stati: «aderisce» = adesione in corso o degli ultimi 18 mesi letta nei CIG; «potrebbe aderire» = l’aggregatore della regione fa gare energia per i Comuni; «nessuno» = solo Consip o gare proprie. Per legge (art. 1 c. 7 DL 95/2012) il Comune compra tramite Consip o la centrale regionale, oppure fuori convenzione a prezzi più bassi [Probabile]. Nessuna promessa di risparmio.</p>', 'aggregatore'))
    # ---- spesa per abitante e benchmark
    ser = ''.join(f'<tr><td>{a}{" <small>parziale</small>" if int(a) >= datetime.date.today().year else ""}</td><td class="n">{eur(x.get("energia"))}</td><td class="n">{eur(x.get("corrente"))}</td>'
                  f'<td class="n">{(_num(x["energia"] / x["corrente"] * 100, 2) + "%") if x.get("energia") and x.get("corrente") else "—"}</td>'
                  f'<td class="n">{(_num(x["energia"] / q["abitanti"]) + " €") if x.get("energia") and q.get("abitanti") else "—"}</td></tr>' for a, x in sorted((sp.get('serie') or {}).items()))
    bmt = (f'<p>Fascia <b>{e(bm.get("fascia"))}</b> abitanti: mediana <b>{(_num(bm["medianaRegione"]) + " €/ab") if bm.get("medianaRegione") else "n.d."}</b> in {e(q["regione"])} ({bm.get("nRegione", 0)} Comuni) · '
           f'<b>{(_num(bm["medianaItalia"]) + " €/ab") if bm.get("medianaItalia") else "n.d."}</b> in Italia ({bm.get("nItalia", 0)} Comuni).'
           + (f' Il Comune spende più del <b>{bm["posizione"]}%</b> dei Comuni simili della regione ({"+" if bm["scarto"] >= 0 else ""}{_num(bm["scarto"])}% sulla mediana).' if bm.get('posizione') is not None else '') + '</p>')
    S.append(('💶 Spesa elettrica per abitante e confronto',
              (f'<p><b>{_num(q["abitanti"], 0)}</b> abitanti ({e(q["fonteAbitanti"])}) · ' if q.get('abitanti') else f'<p>Abitanti: {_m(None)} · ')
              + f'ultimo anno completo {e(sp["anno"])}: <b>{(_num(sp["euroAb"]) + " € per abitante") if sp.get("euroAb") else "€/abitante: dato mancante"}</b> · '
              + f'<b>{(_num(sp["pctCorrente"], 2) + "% della spesa corrente") if sp.get("pctCorrente") else "% spesa corrente: dato mancante"}</b></p>'
              + (f'<table><tr><th>Anno</th><th class="n">Energia elettrica</th><th class="n">Spesa corrente</th><th class="n">% energia</th><th class="n">€ per abitante</th></tr>{ser}</table>' if ser else '') + bmt
              + '<p class="nota">SIOPE uscite (pagamenti di cassa, lordi IVA): energia elettrica = codice 1.03.02.05.004, spesa corrente = tutti i codici del titolo 1. Benchmark: mediana dei Comuni della stessa fascia di popolazione (almeno 5 Comuni). Il triennio mese per mese è nella sezione «Spesa per energia elettrica».</p>', 'perabitante'))
    # ---- segnali di rischio dall'albo
    al = q.get('albo') or {}
    sg = al.get('segnali') or {}
    fl = [n for k, n in (('salvaguardia', 'salvaguardia'), ('contenzioso', 'contenzioso'), ('debiti_fuori_bilancio', 'debiti fuori bilancio')) if sg.get(k)]
    rr = ''.join(f'<tr><td><b>{e(r["tipo"])}</b></td><td class="n">{r["n"]}</td><td>{_d(r["ultimo"])}</td><td>{e(r["oggetto"])}{(" · <a href=" + chr(34) + e(r["url"]) + chr(34) + " target=_blank>albo</a>") if r.get("url") else ""}</td></tr>' for r in al.get('rischi') or [])
    S.append(('⚠ Segnali di rischio dall’albo pretorio',
              (f'<p>Segnali trovati: <b style="color:#b91c1c">{e(", ".join(fl))}</b></p>' if fl else '<p>Nessun segnale di salvaguardia, contenzioso o debiti fuori bilancio negli atti letti.</p>')
              + (f'<table><tr><th>Segnale</th><th class="n">Atti</th><th>Ultimo</th><th>Oggetto dell’ultimo atto</th></tr>{rr}</table>' if rr else '')
              + f'<p class="nota">{al.get("nAtti", 0)} atti letti dall’albo pretorio (aggiornato {e(it(al.get("aggiornato")))}). Se gli atti letti sono pochi, l’assenza di segnali non è una prova.</p>', 'rischi'))
    # ---- referente
    rup = al.get('rup')
    S.append(('👤 Referente degli atti energia',
              (f'<p><b>{e(rup["nome"])}</b>{(" · " + e(rup["ufficio"])) if rup.get("ufficio") else ""} · {rup["nAtti"]} atti firmati, l’ultimo il {e(it(rup["ultimo"]))}</p><p class="nota">Ultimo atto: {e(rup["oggetto"])}<br>{e(rup["aff"])}. Contattarlo tramite centralino o PEC dell’ufficio, mai su numeri personali.</p>')
              if rup else f'<p>{_m(None)}: gli atti energia letti non riportano il responsabile. Chiedere al centralino chi è il RUP delle forniture di energia.</p>', 'referente'))
    return carte, S, dict(q, creato=QC.quadro().get('creato'))

def riga_itp(I):
    """v2.28.0 — riga in testata: indicatore di tempestività dei pagamenti con periodo e data dei dati (o «non disponibile» e perché)"""
    if I.get('stato') in ('pcc', 'sito'):
        col = '#bbf7d0' if I['valore'] <= 0 else '#fde68a' if I['valore'] <= 30 else '#fecaca'
        dett = f'{e(I["periodo"])}' + (f' · dati al {it(I["aggiornato"])}' if I.get('aggiornato') else '')
        fonte = f'<a href="{e(I["url"])}" target="_blank">{e(I["fonte"])}</a>' if I.get('url') else e(I['fonte'])
        return (f'<div class="itp">⏱ Indicatore di tempestività dei pagamenti: <b style="color:{col}">{e(I["testo"])}</b> · {dett} · fonte {fonte}'
                + (f' · {e(I["annuale"]["periodo"])}: {e(_gg_(I["annuale"]["valore"]))}' if I.get('annuale') else '') + '</div>')
    if I.get('stato') == 'pubblicato':
        return (f'<div class="itp">⏱ Indicatore di tempestività dei pagamenti: <a href="{e(I["url"])}" target="_blank"><b>pubblicato sul sito del Comune</b></a>'
                f' (valore da leggere sul documento{", sito letto il " + it(I["aggiornato"]) if I.get("aggiornato") else ""})</div>')
    return f'<div class="itp">⏱ Indicatore di tempestività dei pagamenti: <b>non disponibile</b> <span style="opacity:.85">({e(I.get("motivo") or "")})</span></div>'


def _gg_(v):
    import tempestivita as TEMP
    return TEMP._gg(v)


def html(ipa, stampa=False):
    d = dati(ipa)
    if not d: return f'<!doctype html><meta charset=utf-8><body>Comune non trovato ({e(ipa)})'
    c, E, S, TP, OC, PL, G, prof, qual, ag = d['c'], d['E'], d['S'], d['TP'], d['OC'], d['P'], d['G'], d['prof'], d['qual'], d['agg']; OPT = d['OP']; OP, SN, SNJ = [o for o in d['OP'] if recente(o)], d['SN'], d['SNJ']   # v2.16.0: PL (prima P) copriva il modulo piattaforma e la scheda andava in errore su link_assoluto
    k = c['ruoliChiave']; oggi = datetime.date.today().isoformat(); regione = c.get('regione') or 'Campania'
    mappa_url = 'https://www.google.com/maps/dir/?api=1&destination=' + (f"{G['lat']},{G['lng']}" if G.get('lat') else urllib.parse.quote(c['indirizzo'] + ' ' + c['cap'] + ' ' + c['nome'])) + '&travelmode=driving'
    cen = (S.get('centralino') or [{}])[0].get('numero', '')
    bc = c.get('buonComune') or {}
    try: QCARTE_, QSEZ_, QA_ = quadro_carte_sezioni(ipa)      # v2.16.0
    except Exception as ex_: QCARTE_, QSEZ_, QA_ = [], [('📅 Contratto attuale e convenzione', f'<p class="vuoto">Quadro non disponibile ({e(repr(ex_)[:120])}).</p>', 'contrattoattuale')], None
    QA_ = QA_ or {}
    # ---- testata
    t = [f'<div class="testata"><div class="sub">{e(regione)} · Provincia di {e(c["nomeProvincia"])} ({e(c["provincia"])})</div><h1>{e(c["denominazione"])}</h1>',
         '<div class="dati">',
         (f'<div><b>{QA_["abitanti"]:,}</b> abitanti ({QA_["fonteAbitanti"]})</div>'.replace(',', '.') if QA_.get('abitanti') else f'<div><b>{c["abitanti"]:,}</b> abitanti (ISTAT 1/1/2025)</div>'.replace(',', '.')),
         f'<div>Codici: IPA <b>{e(c["ipa"])}</b> · CF <b>{e(c["cf"])}</b> · ISTAT {e(c["istat"])}</div>',
         f'<div>📍 <a href="{mappa_url}" target="_blank" title="Apre il percorso su Google Maps">{e(c["indirizzo"])}, {e(c["cap"])} {e(c["nome"])}</a> · <a href="{mappa_url}" target="_blank">🧭 percorso</a></div>',
         f'<div>☎ {tel(cen) or "centralino: da cercare"} · ✉ PEC {ml(c["pec"])}</div>',
         f'<div>🌐 <a href="{e(P.link_assoluto(c["sito"]))}" target="_blank">{e(c["sito"])}</a></div></div>' if P.link_assoluto(c.get('sito')) else '<div>🌐 sito: da cercare</div></div>',
         riga_itp(d['ITP']),
         f'<div class="agg-box">🔄 Dati aggiornati al <b>{it(d["ultimo"])}</b> · scheda generata il {it(oggi)}</div></div>']
    # ---- carte in sintesi
    sp = d['sp']; s26 = d['sp26']
    tr = d['var'][1]
    carte = [f'<div class="carta"><small>Punteggio «buon Comune»</small><b class="g">{bc.get("punteggio", "—")}</b><small>{e(" · ".join((bc.get("perche") or [])[:2]))}</small></div>',
             f'<div class="carta"><small>Spesa energia 2025 (SIOPE)</small><b class="g">{kk(sp["2025"])}</b><small>{var_html(tr)} sul 2024{" · ≈ stabile nel triennio" if d["stabile"] else ""}</small></div>',
             f'<div class="carta"><small>Come compra l’energia</small><b class="g" style="font-size:16px">{e(prof["canaleNome"])}</b><small>{prof["nAffDiretti"]} aff. diretti · {prof["nConvenzioni"]} convenzioni · {prof["nGare"]} gare</small></div>',
             f'<div class="carta"><small>Qualificazione ANAC</small><b class="g" style="font-size:16px">{"SF " + qual["livelloSF"] if qual.get("livelloSF") else ("solo lavori" if qual.get("qualificato") else "non qualificata")}</b><small>{e(qual["testo"][:90])}</small></div>']
    # 26/11/2026 — stato finanziario: dissesto / riequilibrio (Corte dei conti, delib. 15/2026, dati al 31/12/2025) e commissariamento (Min. Interno)
    import dissesto_comuni as DC, mappa_realized as MR_
    try: SF_ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'stato-finanziario-comuni.json')))
    except Exception: SF_ = {}
    fin_ = SF_.get((c.get('regione') or MR_.REG_DI.get(c.get('provincia'), '')) + '|' + DC.norm(c['nome'])) or {}
    comm_ = bool((c.get('ruoliChiave') or {}).get('commissari'))
    if fin_.get('stato') == 'dissesto': fs_, fc_, fd_ = 'In dissesto', '#b91c1c', 'dal ' + str(fin_.get('anno') or '—') + ' (art. 244 TUEL)'
    elif fin_.get('stato') == 'riequilibrio': fs_, fc_, fd_ = 'In riequilibrio', '#ea580c', 'predissesto dal ' + str(fin_.get('anno') or '—') + (' · Patto con il Governo' if fin_.get('patto') else '') + ' (art. 243-bis TUEL)'
    elif comm_: fs_, fc_, fd_ = 'Commissariato', '#7c3aed', 'gestione commissariale, nessun dissesto o riequilibrio attivo'
    else: fs_, fc_, fd_ = 'Gestione normale', '#16a34a', 'nessun dissesto o riequilibrio attivo al 31/12/2025'
    if comm_ and fin_.get('stato'): fd_ += ' · anche commissariato'
    carte.append(f'<div class="carta"><small>Stato finanziario</small><b class="g" style="font-size:16px;color:{fc_}">{fs_}</b><small>{e(fd_)}</small></div>')
    carte += QCARTE_
    corpo = ['<div class="carte">' + ''.join(carte) + '</div>']
    # ---- avvisi
    avvisi = ''.join(f'<div class="avviso">{e(n.replace("**", ""))}</div>' for n in c.get('note', []) if n.startswith(('⚠', '💡')))
    if any(u['nome'].startswith('ORGANISMO STRAORDINARIO DI LIQUIDAZIONE') for u in c['uffici']):
        avvisi += '<div class="avviso">⚠ Presente l’<b>Organismo Straordinario di Liquidazione</b> (OSL): Comune in <b>dissesto</b>; fino alla dichiarazione i debiti li gestisce l’OSL. [DA VERIFICARE]</div>'
    if fin_.get('stato') == 'dissesto':
        avvisi += '<div class="avviso">⚠ Comune <b>in dissesto</b>: i debiti precedenti li gestisce l’Organismo Straordinario di Liquidazione (OSL); per le nuove spese servono copertura e impegno nel bilancio stabilmente riequilibrato. Parlare con la Ragioneria prima di proporre. Fonte: Corte dei conti, delib. 15/2026 (dati al 31/12/2025).</div>'
    elif fin_.get('stato') == 'riequilibrio':
        avvisi += '<div class="avviso">⚠ Comune <b>in riequilibrio finanziario pluriennale</b> (predissesto): la spesa corrente è sotto controllo della Corte dei conti; argomento utile il contenimento dei costi energetici. Fonte: Corte dei conti, delib. 15/2026 (dati al 31/12/2025).</div>'
    if comm_:
        avvisi += '<div class="avviso">⚖ Comune <b>commissariato</b>: decide il commissario (o la commissione straordinaria); tempi più lunghi.</div>'
    if avvisi: corpo.append(avvisi)
    # ---- spesa energia
    rig = [('2023', sp['2023'], None, ''), ('2024', sp['2024'], d['var'][0], ''), ('2025', sp['2025'], d['var'][1], '')]
    if s26['tot']: rig.append(('2026 <small>parziale</small>', s26['tot'], s26['var'], f'gen–{MESI[int(s26["fino"])]} ({s26["mesi"]} mesi) · var. sugli stessi mesi del 2025'))
    if s26['tot'] and s26['mesi'] < 12 and s26.get('stessi25') and sp['2025']:
        pr_ = round(sp['2025'] * s26['tot'] / s26['stessi25'], 2); mm_ = 12 - int(s26['fino'])
        rig.append(('2026 <small>proiezione annua</small>', pr_, round((pr_ / sp['2025'] - 1) * 100, 1), f'stima: parziale + {mm_} {"mese mancante" if mm_ == 1 else "mesi mancanti"} calcolati sul 2025 con lo stesso rapporto ({s26["var"]:+.1f}%) · rapporto sul 2025 intero'.replace('.', ',')))
    tab = '<table><tr><th>Anno</th><th class="n">Spesa</th><th class="n">vs anno prima</th><th></th></tr>' + ''.join(f'<tr><td>{a}</td><td class="n"><b>{eur(v)}</b></td><td class="n">{var_html(x)}</td><td class="nota">{n}</td></tr>' for a, v, x, n in rig) + '</table>'
    tab += f'<p class="nota">Importi SIOPE lordi IVA (22%, split payment): imponibile ≈ ÷ 1,22. Pagamenti fino a {e(d["siopeFino"])}. La proiezione 2026 è una stima (i pagamenti SIOPE variano da mese a mese), non un dato.{" Segno ≈: la spesa 2023–25 varia al massimo del 10%." if d["stabile"] else ""}</p>'
    corpo.append(sez('⚡ Spesa per energia elettrica', tab + (f'<div>{grafico(E)}</div>' if E.get('siope') else ''), ag['energia'], 'energia'))
    for t_, h_, id_ in QSEZ_: corpo.append(sez(t_, h_, (QA_ or {}).get('creato') or None, id_))      # v2.16.0
    # v2.27.2: subito dopo energia e scadenze (prima era in fondo, dopo i contatti, e nel pannello della Mappa dei Comuni non si vedeva)
    if stampa:       # v2.27.1: anche in stampa A4 e nel PDF (Vincenzo 15/12/2026), calcolata subito: il PDF ci mette di più
        try: import scheda_modello as SM; vic_ = SM.vicini_web(ipa)
        except Exception as ex_: vic_ = f'<p class="vuoto">Sezione non disponibile ({e(repr(ex_)[:120])}).</p>'
        corpo.append(sez('📍 Dove si trova e i 20 Comuni vicini', vic_, None, 'vicini'))
    else:            # v2.27.0: mappa, distanze e 20 Comuni vicini come nel PDF del bot (scheda_modello.vicini_web), caricati dopo la pagina per non rallentarla
        corpo.append(sez('📍 Dove si trova e i 20 Comuni vicini', '<div id="vic-corpo"><p class="nota">Carico mappa e distanze su strada…</p></div>'
                         f'<script>fetch("/scheda-vicini/{e(ipa)}").then(r=>r.text()).then(t=>{{document.getElementById("vic-corpo").innerHTML=t}}).catch(x=>{{document.getElementById("vic-corpo").innerHTML="<p class=vuoto>Sezione non disponibile: "+x+"</p>"}})</script>', None, 'vicini'))
    # ---- simulazione PUN a consumi invariati (24/11/2026)
    import pun_simulazione as PS
    _sim = PS.simula(E)
    if _sim:
        MA = PS.medie_annue(); q_ = PS.QUOTE
        vg = lambda x: f'{x:+.1f}'.replace('.', ',')
        rr = ''.join(f'<tr><td>{int(q * 100)}%</td><td class="n"><b>+{eur(_sim["parziale"][q])}</b></td><td class="n"><b>+{eur(_sim["anno"][q])}</b></td><td class="n">{vg(_sim["annoPct"][q])}%</td></tr>' for q in q_)
        ver = PS.etichetta_contratto(_sim)
        corpo.append(sez('🔮 Simulazione PUN · a consumi invariati',
            f'<p>Se i <b>consumi fossero gli stessi del 2025</b> e il prezzo seguisse il PUN, nel 2026 il Comune pagherebbe in più (stima su <b>spesa 2025 {eur(_sim["spesa2025"])}</b>):</p>'
            f'<table><tr><th>Quota «materia energia» ipotizzata</th><th class="n">gen–{MESI[_sim["ultimoMese"]]} 2026 vs 2025</th><th class="n">Anno 2026 proiettato</th><th class="n">su spesa 2025</th></tr>{rr}</table>'
            f'<p class="nota"><b>PUN medio</b> 2025: {str(MA[2025]["media"]).replace(".", ",")} €/MWh · 2026 ({MA[2026]["mesi"]} mesi): {str(MA[2026]["media"]).replace(".", ",")} €/MWh ({(MA[2026]["media"] / MA[2025]["media"] - 1) * 100:+.0f}%).</p>'
            + (f'<p><b>Controprova con i pagamenti reali (SIOPE):</b> variazione effettiva gen–{MESI[_sim["ultimoMese"]]} <b>{vg(_sim["realeSiopePct"])}%</b> contro <b>{vg(_sim["attesaPct"][0.5])}%</b> attesi con prezzo indicizzato (quota 50%). {e(ver)}</p>' if _sim.get("realeSiopePct") is not None else '')
            + '<p class="nota">STIMA, non un dato: vale solo se il contratto è indicizzato al PUN (a prezzo fisso l\u2019effetto è nullo fino alla scadenza; il contratto attuale si legge sulla bolletta). I pagamenti SIOPE sono lordi IVA e non sono kWh; la quota di materia energia (40–60%) è un\u2019ipotesi da affinare con la bolletta. PUN Index GME baseload, medie da report settimanali (<a href="https://www.mercatoelettrico.org/">GME</a>), lette il ' + it(PS.pun().get('letto', '')) + '; fasce F1/F2/F3 non incluse; dicembre 2026 = ultimo mese noto. Nessuna promessa di risparmio.</p>', None, 'pun'))
    sezioni_ganci(d, corpo, stampa)
    cs = contatti_suggeriti(d); ors = orari_sito(d)
    if cs:
        tr_ = ''.join(f'<tr><td><b>{e(x["ruolo"])}</b><br><small class="nota">{e(x["perche"])}</small></td><td>{e(x["nome"]) or "<span class=vuoto>—</span>"}<br><small class="nota">{e(x["ufficio"])}</small></td>'
                      f'<td>{tel(x["tel"]) or "<span class=vuoto>—</span>"}{("<br>diretto " + tel(x["diretto"])) if x["diretto"] else ""}</td><td>{ml(x["mail"])}{("<br>PEC " + ml(x["pec"])) if x["pec"] else ""}</td>'
                      f'<td class="nota">{e(x["fonte"])}<br>{it(x["data"])}</td></tr>' for x in cs)
        corpo.append(sez('📞 Contatti da contattare (in ordine)', '<table><tr><th>Chi</th><th>Nome / ufficio</th><th>Telefono</th><th>Mail / PEC</th><th>Fonte</th></tr>' + tr_ + '</table>'
                         + (f'<p><b>Orari dal sito:</b> {" · ".join(e(o) for o in ors)}</p>' if ors else '')
                         + '<p class="nota">Solo uffici e numeri istituzionali (Indice PA e sito del Comune); nessun numero personale. Le righe «candidato» vengono dal sito e vanno verificate. Prima chiamata: centralino o segreteria per fissare l’appuntamento con chi decide.</p>', ag['anagrafica'], 'contatti'))
    # ---- vertice
    v = []
    if k['sindaco']: v.append(('Sindaco', k['sindaco']['nome'], k['sindaco'].get('inCarica')))
    for x in k['commissari']: v.append((x['carica'], x['nome'], x.get('inCarica')))
    if k['vicesindaco']: v.append(('Vicesindaco', k['vicesindaco']['nome'], k['vicesindaco'].get('inCarica')))
    r = c.get('responsabileIPA') or {}
    if r.get('nome'): v.append(('Resp. (Indice PA)', f'{r["nome"]} · {r.get("titolo", "")}', None))
    corpo.append(sez('🏛 Chi decide', ('<table>' + ''.join(f'<tr><td>{e(a)}</td><td><b>{e(b)}</b></td><td class="n">{("dal " + it(z)) if z else ""}</td></tr>' for a, b, z in v) + '</table>' if v else '<p class="vuoto">Nessun dato nell’anagrafe degli amministratori.</p>')
                     + '<p class="nota">Nessun numero personale: segreteria o centralino. Fonte: Ministero dell’Interno.</p>', ag['amministratori'], 'vertice'))
    # ---- referenti
    pri = {'tecnico': 0, 'tesoreria': 1, 'fatture': 1}
    U = sorted(c['uffici'], key=lambda u: (min([pri.get(x, 2) for x in u['ruoli']] or [3]), u['nome']))
    ETI = {'tecnico': '🔧 tecnico', 'tesoreria': '💶 ragioneria', 'fatture': '🧾 fatture', 'segreteria': '📁 segreteria', 'centralino': '☎ centralino'}
    ug = ''.join(f'<div class="uff"><b>{e(u["nome"].title())}</b> <small>{" · ".join(ETI.get(x, x) for x in u["ruoli"])}</small><br>👤 {e(u["responsabile"]) or "<span class=vuoto>responsabile n.d.</span>"}'
                 + (f'<br>☎ {tel(u["telefono"])}' if u['telefono'] else '') + (f' · diretto {tel(u["telResponsabile"])}' if u['telResponsabile'] and u['telResponsabile'] != u['telefono'] else '')
                 + (f'<br>✉ {ml(u["mailResponsabile"] or u["mail"])}' if (u['mailResponsabile'] or u['mail']) else '') + (f'<br>PEC {ml(u["pec"])}' if u['pec'] else '')
                 + f'<br><small>agg. {it(u["aggiornato"])}</small></div>' for u in U)
    corpo.append(sez(f'👥 Uffici e referenti ({len(U)})', f'<div class="griglia">{ug}</div>' if ug else '<p class="vuoto">Nessun ufficio in Indice PA.</p>', ag['anagrafica'], 'referenti'))
    # ---- contratti
    ct = sorted(E.get('contratti', []), key=lambda x: x.get('data', ''), reverse=True)
    if ct:
        riga = lambda x: f'<tr><td>{it(x["data"])}</td><td>{e(x["tipo"])}<br><a href="https://dettaglio-cig.anticorruzione.it/cig/{urllib.parse.quote(str(x["cig"]))}" target="_blank">{e(x["cig"])}</a></td><td>{e(x["oggetto"][:150])}<br><small class="nota">{e(x["categoria"])} · {e(x["procedura"])}{" · Consip" if x.get("consip") else ""}</small></td><td class="n">{eur(x["importo"]) if x.get("importo") else "—"}</td><td>{e(x.get("fornitore") or "—")}</td></tr>'
        corpo.append(sez(f'📑 Contratti ANAC collegati all’energia ({len(ct)})',
                         f'<p><b>Fornitore ultimo CIG:</b> {e(E.get("fornitoreUltimo") or "n.d.")}{" · scadenza stimata " + it(E["prossimaScadenza"]) + " (da verificare)" if E.get("prossimaScadenza") else ""}</p><table><tr><th>Data</th><th>CIG</th><th>Oggetto</th><th class="n">Importo</th><th>Fornitore</th></tr>' + ''.join(riga(x) for x in ct[:25]) + '</table>' + (f'<p class="nota">… e altri {len(ct) - 25} nell’Excel del fascicolo.</p>' if len(ct) > 25 else ''), ag['contratti'], 'contratti'))
    else: corpo.append(sez('📑 Contratti ANAC collegati all’energia', '<p class="vuoto">Nessun CIG su energia 2023–2025: contratto più vecchio, proroga o acquisto tramite altra stazione appaltante. Prima domanda: chi è il fornitore e con quale atto?</p>', ag['contratti'], 'contratti'))
    # ---- POD / PDR: fornitori di energia elettrica e di gas, con tutte le informazioni disponibili
    import fornitori_pod as FP
    _P = FP.pilota(ipa)
    def _blocco_fornitori(FO, vuoto):
        if not FO: return f'<p class="vuoto">{vuoto}</p>'
        bl = ''
        for r in FO:
            amb = ''.join(f'<span class="nota" style="background:#fff7ed;border:1px solid #ea580c;border-radius:8px;padding:0 6px;margin-left:4px">{e(a)}</span>' for a in r['ambiti'])
            an = ''.join(f'<tr><td>{it(a["data"])}</td><td>{e(a["tipo"])}<br><a href="https://dettaglio-cig.anticorruzione.it/cig/{urllib.parse.quote(str(a["cig"]))}" target="_blank">{e(a["cig"])}</a></td><td>{e(a["oggetto"][:160])}<br><small class="nota">{e(a["procedura"])}{" · " + e(a["centroCosto"]) if a["centroCosto"] else ""}{" · durata " + e(str(a["durataGiorni"])) + " gg" if a["durataGiorni"] else ""}{" · scad. stimata " + it(a["scadenzaStimata"]) if a["scadenzaStimata"] else ""}{" · " + e(a["esito"]) if a["esito"] else ""}</small></td><td class="n">{eur(a["importo"])}</td></tr>' for a in sorted(r['anac'], key=lambda x: x['data'], reverse=True))
            al = ''.join(f'<tr><td>{e(a["data"])}</td><td>Albo pretorio{" n. " + e(a["numero"]) if a["numero"] else ""}</td><td>{e(a["oggetto"][:200])}<br><small class="nota">{e(a["ufficio"])}{" · resp. " + e(a["responsabile"]) if a["responsabile"] else ""} · <i>{e(a["stato"])}</i></small></td><td class="n">—</td></tr>' for a in r['albo'])
            bl += (f'<div class="uff"><b>{e(r["nome"])}</b>{amb}<br><small class="nota">{r["nAtti"]} atti · dal {it(r["primo"]) or "n.d."} al {it(r["ultimo"]) or "n.d."} · importo CIG totale {eur(r["importoAnac"])}</small>'
                   f'<table><tr><th>Data</th><th>Atto / CIG</th><th>Oggetto</th><th class="n">Importo</th></tr>{an}{al}</table></div>')
        return bl
    def _tab_punti(D, nome, kw):
        if not D: return ''
        rr = ''.join(f'<tr><td><b>{e(c)}</b></td><td>{e(", ".join(sorted({x["fornitore"] for x in v if x["fornitore"]})) or "n.d.")}</td><td>{e(", ".join(sorted({k + " kW" for x in v for k in x.get("kw", [])})) or "—") if kw else ""}</td><td class="nota">{"<br>".join(e(x["fonte"] + " · " + it(x["data"]) + " · " + x["rif"]) for x in v)}<br><i>{e(v[0]["oggetto"][:140])}</i></td></tr>' for c, v in sorted(D.items()))
        return f'<h3 style="margin:8px 0 2px;font-size:13px">{nome} individuati ({len(D)})</h3><table><tr><th>Codice {nome}</th><th>Fornitore</th><th>{"Potenza citata" if kw else ""}</th><th>Dove compare</th></tr>{rr}</table>'
    FE = FP.fornitori(E, _P, 'elettrica'); FG = FP.fornitori(E, _P, 'gas'); PD = FP.pod(E, _P); PR = FP.pdr(E, _P)
    corpo.append(sez(f'🔌 POD / PDR · fornitori di elettricità ({len(FE)}) e gas ({len(FG)})',
        '<h3 style="margin:2px 0;font-size:13px">⚡ Energia elettrica: fornitori</h3>' + _blocco_fornitori(FE, 'Nessun fornitore di elettricità trovato nei CIG ANAC né negli atti letti: dato non disponibile (non vuol dire che non esista). Chiedere al Comune o leggere una bolletta.')
        + (_tab_punti(PD, 'POD', True) or '<p class="vuoto">Nessun POD citato negli atti letti.</p>')
        + '<h3 style="margin:10px 0 2px;font-size:13px">🔥 Gas: fornitori</h3>' + _blocco_fornitori(FG, 'Nessun fornitore di gas trovato nei CIG ANAC né negli atti letti: dato non disponibile (non vuol dire che il Comune non abbia utenze gas). Chiedere al Comune o leggere una bolletta.')
        + (_tab_punti(PR, 'PDR', False) or '<p class="vuoto">Nessun PDR (14 cifre) citato negli atti letti.</p>')
        + '<p class="nota">Tutto ciò che è emerso dai CIG ANAC 2023–25 (energia e gas) e dagli atti dell’albo pretorio letti: un Comune può avere più fornitori (utenze diverse, lotti Consip, salvaguardia / ultima istanza). I nomi letti dall’oggetto di un atto vanno verificati sull’atto. I POD/PDR citati sono solo una parte: il numero totale e le letture dei consumi non sono pubblici, si chiedono al Comune con le bollette 2025 (ultima bolletta di ogni utenza). Se mancano dati, l’albo/archivio non è stato letto a sufficienza.</p>', ag['contratti'], 'podpdr'))
    # ---- perché è / non è in Consip (verifica_acquisto.py, regole fisse)
    _VA = (_j('verifica-acquisto.json', {}) or {}).get(ipa)
    if _VA:
        _ST = {'consip': ('In Consip (copertura in corso)', '#2563eb'), 'regionale': ('In convenzione regionale', '#2563eb'), 'convenzione': ('In convenzione (centrale da verificare)', '#60a5fa'),
               'proprio': ('Non in Consip · contratto proprio', '#64748b'), 'uscito_consip': ('Uscito da Consip', '#f59e0b'), 'uscito_convenzione': ('Uscito da convenzione', '#f59e0b'),
               'salv_probabile': ('Salvaguardia probabile', '#fb923c'), 'salv_molto_probabile': ('Salvaguardia molto probabile', '#ea580c'), 'salv_confermata': ('Salvaguardia confermata', '#c2410c'),
               'energia_canone': ('Energia probabilmente in un canone di servizio', '#16a34a'), 'dati_insufficienti': ('Dati insufficienti *', '#a3a3a3')}
        _t, _col = _ST.get(_VA['stato'], (_VA['stato'], '#64748b'))
        _pp = ''.join(f'<li>{e(p)}</li>' for p in _VA['passi'])
        _rc = ''.join(f"<tr><td>{e(x['data'])}</td><td>{e(x['cig'])}</td><td>{e(x.get('centrale') or ('—' if not x.get('madre') else 'madre ' + x['madre']))}</td><td>{e(x['oggetto'][:80])}</td><td>{e(x.get('fine') or '')}</td><td>{e(x.get('fornitore') or '')}</td></tr>" for x in reversed(_VA['contrattiLuce']))
        corpo.append(sez('🧭 Perché è (o non è) in Consip',
            f'<p><b style="background:{_col};color:#fff;padding:2px 8px;border-radius:8px">{_t}</b></p><ol>{_pp}</ol>'
            + (f'<table><tr><th>Data</th><th>CIG</th><th>Convenzione</th><th>Oggetto</th><th>Copertura fino a</th><th>Fornitore</th></tr>{_rc}</table>' if _rc else '')
            + '<p class="nota">Regole fisse, senza intelligenza artificiale: contratti luce dai CIG ANAC, convenzione madre dai file ANAC nazionali, mesi coperti (durata dall’oggetto o 12 mesi stimati per le convenzioni), spesa SIOPE nei mesi scoperti (3 mesi di margine). «Probabile» non è una certezza: la conferma arriva solo da bolletta, fattura, atto o dichiarazione del Comune.</p>',
            (_j('verifica-acquisto.json', {}) or {}).get('_creato'), 'consipwhy'))
    # ---- v1.93.0: salvaguardia (gruppi A/B/C da lista_salvaguardia_xlsx.py, esercenti ufficiali Acquirente Unico)
    _SGJ = _j('salvaguardia-comuni.json', {}) or {}; _SG = (_SGJ.get('comuni') or {}).get(ipa)
    if _SG:
        _GC = {'A': ('#b91c1c', 'A · salvaguardia scritta negli atti'), 'B': ('#d97706', 'B · paga l’esercente della salvaguardia'), 'C': ('#2563eb', 'C · CIG con «salvaguardia»')}[_SG['gruppo']]
        _at = _SG.get('atto') or {}
        corpo.append(sez('🛟 Salvaguardia',
            f'<p><b style="background:{_GC[0]};color:#fff;padding:2px 8px;border-radius:8px">{_GC[1]}</b></p>'
            + f'<table><tr><td>Cosa risulta</td><td><b>{e(_SG["evidenza"])}</b></td></tr>'
            + (f'<tr><td>Fornitori citati negli atti</td><td>{e(", ".join(f"{k} ({v})" for k, v in _SG["fornitori"].items()))}</td></tr>' if _SG.get('fornitori') else '')
            + (f'<tr><td>Atto di riferimento</td><td><a href="{e(P.link_assoluto(_at.get("link"), 9905))}" target="_blank">n. {e(str(_at.get("numero") or ""))} del {e(it(_at.get("data")) or str(_at.get("data") or ""))}</a><br><small>{e((_at.get("oggetto") or "")[:200])}</small></td></tr>' if _at else '')
            + (f'<tr><td>Energia pagata negli ultimi 12 mesi (SIOPE)</td><td>{eur(_SG.get("siope12mesi"))}</td></tr>' if _SG.get('siope12mesi') else '')
            + f'<tr><td>Esercente della salvaguardia nella regione</td><td>2025–26: <b>{e(_SG.get("esercente2025_26") or "")}</b> (Ω {_SG.get("omega2025_26")} €/MWh) → 2027–28: <b>{e(_SG.get("esercente2027_28") or "")}</b> (Ω {_SG.get("omega2027_28")} €/MWh)'
            + (' · <b>cambia esercente dal 2027</b>' if _SG.get('cambia2027') else '') + '</td></tr></table>'
            + '<p class="nota">A = «salvaguardia» scritta nelle determine; B = nessun CIG di fornitura dal 2023 ma fatture liquidate all’esercente della salvaguardia della regione (da confermare sull’atto: lo stesso fornitore vince anche lotti Consip); C = CIG ANAC con «salvaguardia» nell’oggetto (può essere vecchio: guardare l’ultimo pagamento). Ω = maggiorazione dell’esercente fissata dalla gara di Acquirente Unico. Nessuna cifra di risparmio va promessa.</p>',
            _SGJ.get('aggiornato'), 'salvaguardia'))
    # ---- v1.95.0: completezza dei dati (anagrafe_comuni.py): cosa c'è, cosa manca, perché e cosa fare
    _ANJ = _j('anagrafe-comuni.json', {}) or {}; _AN = (_ANJ.get('comuni') or {}).get(ipa)
    if _AN:
        _SIM = {'ok': ('✅', 'completo', '#dcfce7'), 'parziale': ('🟡', 'parziale', '#fef9c3'), 'assente': ('❌', 'assente', '#fee2e2'), 'non applicabile': ('⚪', 'non applicabile', '#f3f4f6')}
        _LC = {'completo': '#15803d', 'buono': '#65a30d', 'parziale': '#d97706', 'scarso': '#b91c1c'}[_AN['livello']]
        _rr = ''.join(f'<tr style="background:{_SIM[a["stato"]][2]}"><td>{e(_ANJ["nomi"][k])}</td><td>{_SIM[a["stato"]][0]} {_SIM[a["stato"]][1]}</td><td>{e(a.get("aggiornato") or "n/d")}</td><td>{e(a.get("datiAl") or "n/d")}</td><td>{e(a["motivo"])}</td><td>{e(a["azione"])}</td><td>{e(a["metodo"])}</td></tr>'
                      for k, a in sorted(_AN['aree'].items(), key=lambda x: -_ANJ['pesi'][x[0]]))
        corpo.append(sez('🧩 Completezza dei dati',
            f'<p><b style="background:{_LC};color:#fff;padding:2px 8px;border-radius:8px">{_AN["punteggio"]}/100 · {e(_AN["livello"])}</b>'
            + (f' · prossima azione: <b>{e(_AN["azionePrincipale"])}</b> ({e(_AN["areaPrincipale"])})' if _AN.get('azionePrincipale') else '') + '</p>'
            + f'<p class="nota">Ultimo aggiornamento totale del Comune: <b>{e(_AN.get("ultimoAggiornamentoTotale") or "n/d")}</b> · <a href="{P.base(9905)}/aggiorna-comuni?ipa={urllib.parse.quote(ipa)}" target="_blank">🔄 aggiorna questo Comune</a></p>'
            + f'<table><tr><th>Area</th><th>Stato</th><th>Ultimo aggiornamento</th><th>Dati al</th><th>Perché manca</th><th>Come si recupera</th><th>Metodo</th></tr>{_rr}</table>'
            + '<p class="nota">Calcolato sui dati già raccolti (SIOPE, ANAC, Consip, albo pretorio, trasparenza, Indice PA), aggiornato il mercoledì e il sabato. «Ultimo aggiornamento» = quando abbiamo riletto la fonte; «Dati al» = fino a quando arriva il dato; n/d = non disponibile. «Assente» vuol dire che non l’abbiamo trovato, non che il dato non esista. Le verifiche fatte a mano restano segnate «a mano».</p>',
            _ANJ.get('creato'), 'completezza'))
    # ---- pagamenti trasparenza
    docs = TP.get('documenti') or []; righe = TP.get('righeEnergia') or []
    pg = [x for x in (TP.get('pagine') or []) if re.search(r'pagament|tempestiv|debiti|liquidazione|bilanci', x['etichetta'], re.I)][:6]
    pb = f'<p>{len(docs)} documenti scaricati · {len(righe)} righe sull’energia.</p>' if TP else '<p class="vuoto">Pagamenti non ancora letti dal sito del Comune.</p>'
    if righe: pb += '<table><tr><th>Riga (estratta)</th><th>File</th></tr>' + ''.join(f'<tr><td>{e(x["riga"][:170])}</td><td class="nota">{e(x["file"][:40])}</td></tr>' for x in righe[:12]) + '</table>'
    if pg: pb += '<ul>' + ''.join((f'<li><a href="{e(P.link_assoluto(x["url"]))}" target="_blank">{e(x["etichetta"])}</a></li>' if P.link_assoluto(x.get("url")) else f'<li>{e(x["etichetta"])}</li>') for x in pg) + '</ul>'
    pb += '<p class="nota">Estratto automatico da pagine e documenti pubblici del Comune: da verificare. Altre fonti: <a href="https://www.siope.it/Siope/">SIOPE</a> · <a href="https://openbdap.rgs.mef.gov.it/">OpenBDAP</a>.</p>'
    corpo.append(sez('🧾 Fatture e pagamenti (Amministrazione trasparente)', pb, ag['pagamenti'], 'pagamenti'))
    # ---- OpenCUP
    if OC:
        top = sorted(OC, key=lambda x: float((x.get('costo') or '0').replace(',', '.') or 0), reverse=True)[:12]
        corpo.append(sez(f'🏗 Progetti OpenCUP su energia e illuminazione ({len(OC)})',
                         '<table><tr><th>CUP</th><th>Progetto</th><th>Anno</th><th class="n">Costo</th><th>Stato</th></tr>' + ''.join(f'<tr><td>{e(x["cup"])}</td><td>{e(x["titolo"][:120])}</td><td>{e(x["anno"])}</td><td class="n">{eur(float((x.get("costo") or "0").replace(",", ".") or 0))}</td><td>{e(x["stato"])}</td></tr>' for x in top) + '</table>'
                         + (f'<p class="nota">Primi 12 per costo su {len(OC)}: elenco completo nell’Excel energia del fascicolo. Segnale diffuso (quasi tutti i Comuni hanno progetti): da leggere, non da usare come filtro.</p>'), ag['opencup'], 'opencup'))
    # ---- opere (OpenCUP + ANAC lavori): oltre 50.000 € e tutte quelle su energia e illuminazione
    if OP:
        att = [o for o in OP if (o.get('stato') or '').upper() in ('ATTIVO', 'IN CORSO', 'AGGIUDICATO')]; tot = sum(o.get('importo') or 0 for o in OP); en = [o for o in OP if o.get('energia')]
        top = OP[:15] + [o for o in en if o not in OP[:15]][:10]
        riga_o = lambda o: (f'<tr><td>{e(o["fonte"])}</td><td>{e(o["id"])}</td><td>{e(o["titolo"][:120])}{" ⚡" if o.get("energia") else ""}</td><td class="n">{eur(o.get("importo"))}</td><td>{e(o.get("stato", ""))}</td>'
                            f'<td>{e(o.get("anno") or it(o.get("data")))}</td><td class="nota">{e(o.get("aggiudicatario") or ("finanz. " + eur(o["finanziamento"]) if o.get("finanziamento") else ""))[:50]}</td></tr>')
        corpo.append(sez(f'🏗 Opere e lavori pubblici dal 2022 ({len(OP)})', f'<p><b>{len(OP)}</b> opere dal 2022 (su {len(OPT)} nei database) · totale <b>{eur(tot)}</b> · {len(att)} attive · <b>{len(en)}</b> su energia e illuminazione ⚡ · fonti: OpenCUP e ANAC (lavori)</p>'
                         '<table><tr><th>Fonte</th><th>CUP / CIG</th><th>Opera</th><th class="n">Importo</th><th>Stato</th><th>Anno</th><th>Finanz. / aggiudicatario</th></tr>' + ''.join(riga_o(o) for o in top) + '</table>'
                         f'<p class="nota">Regola: opere oltre 50.000 € più tutte quelle su energia e illuminazione, di qualunque importo. Primi 15 per importo + opere energia (max 10 in più): elenco completo nel Recap Excel. Lo stato «attivo» indica un progetto non chiuso (programmato o in corso): OpenCUP non distingue le due fasi.</p>', ag.get('opere'), 'opere'))
    # ---- spesa per natura (SIOPE, ultimi 2 anni + anno in corso)
    if SN:
        anni = sorted(SN)[-3:]; gr = SNJ.get('gruppi') or {}; ch = SNJ.get('chiave') or {}
        righe_n = [(gr.get(k, k), k, False) for k in sorted(gr) if any(SN.get(a, {}).get(k) for a in anni)] + [(ch[k], k, True) for k in ch if any(SN.get(a, {}).get(k) for a in anni)]
        def cel(a, k): v = SN.get(a, {}).get(k); return eur(v) if v else '—'
        def varn(k):
            a0, a1 = (anni[-3], anni[-2]) if len(anni) >= 3 else (anni[0], anni[-1]); x, y = SN.get(a0, {}).get(k), SN.get(a1, {}).get(k)
            return var_html(round((y / x - 1) * 100, 1)) if x and y else ''
        tabn = '<table><tr><th>Voce</th>' + ''.join(f'<th class="n">{a}{" parz." if a == anni[-1] and a == str(datetime.date.today().year) else ""}</th>' for a in anni) + f'<th class="n">Var. {anni[-2] if len(anni) > 2 else anni[0]}/{anni[-3] if len(anni) > 2 else anni[0]}</th></tr>'
        tabn += '<tr><td><b>Totale pagamenti</b></td>' + ''.join(f'<td class="n"><b>{cel(a, "TOT")}</b></td>' for a in anni) + f'<td class="n">{varn("TOT")}</td></tr>'
        for nome, k, sotto in righe_n: tabn += f'<tr><td{" class=nota" if sotto else ""}>{"&nbsp;&nbsp;" if sotto else ""}{e(nome)}</td>' + ''.join(f'<td class="n">{cel(a, k)}</td>' for a in anni) + f'<td class="n">{varn(k)}</td></tr>'
        corpo.append(sez('💶 Spesa per natura (pagamenti SIOPE)', tabn + '</table>' + f'<p class="nota">Pagamenti di cassa per codice del piano dei conti (D.Lgs. 118/2011), IVA compresa; non è il bilancio di competenza. Ultimi due anni completi più l’anno in corso fino a {e(str(SNJ.get("ultimoMese", {}).get(anni[-1], "")))}.</p>', ag.get('speseSiope'), 'spesenatura'))
    # ---- sito
    sb = ''
    for chiave, tit in (('telefoni', 'Telefoni'), ('mail', 'Mail e PEC'), ('orari', 'Orari')):
        vv = S.get(chiave) or []
        if vv: sb += f'<h3 style="margin:6px 0 2px;font-size:13px">{tit}</h3><ul style="margin:0;padding-left:18px">' + ''.join(f'<li>{(tel(x["numero"]) if x.get("numero") else ml(x["mail"]) if x.get("mail") else e(x.get("testo", "")[:140]))} <small class="nota">{e(x.get("pagina", ""))}</small></li>' for x in vv[:8]) + '</ul>'
    if sb: corpo.append(sez('🌐 Dal sito del Comune', sb + '<p class="nota">Estratto automatico: verificare prima dell’uso.</p>', ag['sito'], 'sito'))
    # ---- stato del lavoro
    att = sorted(PL.get('attivita', []), key=lambda a: a.get('data', ''))
    sl = f'<p><b>Fase:</b> {e((PL.get("fase") or "da_contattare").replace("_", " "))} · <b>Assegnato:</b> {e(PL.get("assegnato") or "Vincenzo Vignola")} · <b>Prossima azione:</b> {e(PL.get("prossima") or "—")}</p>'
    if att: sl += '<table><tr><th>Data</th><th>Tipo</th><th>Esito</th></tr>' + ''.join(f'<tr><td>{it(a.get("data"))}</td><td>{e(a.get("tipo"))}</td><td>{e(a.get("esito"))}</td></tr>' for a in att[-6:]) + '</table>'
    if PL.get('note'): sl += f'<p class="nota">Note: {e(PL["note"][:400])}</p>'
    corpo.append(sez('📌 Stato del lavoro (VinS)', sl, ag['lavoro'] or None, 'lavoro'))
    # ---- domande
    corpo.append(sez('❓ Da chiarire durante l’incontro', '<ul><li>Chi è il fornitore attuale di energia elettrica (e gas) e con quale atto (Consip, So.Re.Sa./centrale regionale, affidamento proprio)? Scadenza?</li><li>Chi è il RUP e chi decide la spesa? Responsabile tecnico e ragioneria?</li><li>Come mai la spesa è cambiata tra un anno e l’altro? Arretrati, cambio fornitore, altro codice di spesa?</li><li>Illuminazione pubblica: servizio luce a canone o utenze dirette? Quanti POD?</li><li>Ci sono debiti fuori bilancio, riequilibrio o dissesto?</li></ul>', None, 'domande'))
    # ---- fonti
    fr = [('Indice PA (ente e uffici)', ag['anagrafica'], 'https://indicepa.gov.it/ipa-dati/'), ('Ministero dell’Interno · amministratori', ag['amministratori'], 'https://dait.interno.gov.it/elezioni/open-data/amministratori-locali-in-carica'), ('ISTAT · popolazione', ag['abitanti'], 'https://demo.istat.it/'),
          ('SIOPE · pagamenti energia', ag['energia'], 'https://www.siope.it/Siope/'), ('ANAC · CIG e SmartCIG', ag['contratti'], 'https://dati.anticorruzione.it/opendata/dataset'), ('ANAC · qualificazione stazioni appaltanti', ag['qualificazione'], 'https://portale-servizi.anticorruzione.it/qualificazione'),
          ('OpenCUP · progetti', ag['opencup'], 'https://www.opencup.gov.it/portale/web/opencup/accesso-agli-open-data'), ('Opere (OpenCUP + ANAC lavori)', ag.get('opere'), ''), ('SIOPE · spesa per natura', ag.get('speseSiope'), 'https://www.siope.it/Siope/'), ('Sito del Comune', ag['sito'], P.link_assoluto(c['sito'])), ('Pagamenti da Amministrazione trasparente', ag['pagamenti'], P.link_assoluto(c['sito'])), ('Punteggio «buon Comune» (VinS)', ag['punteggio'], '')]
    corpo.append(sez('🔗 Fonti e date di aggiornamento', '<table><tr><th>Fonte</th><th>Dati al</th></tr>' + ''.join(f'<tr><td>{"<a href=" + chr(34) + e(u) + chr(34) + ">" + e(n) + "</a>" if u else e(n)}</td><td>{it(a)}</td></tr>' for n, a, u in fr) + '</table><p class="nota">Dati ufficiali estratti automaticamente: da verificare prima di decisioni importanti. Aggiornamento mensile di tutti i Comuni; aggiornamento integrale di un singolo Comune dal pulsante «Aggiorna questo Comune».</p>', None, 'fonti'))
    # ---- barra (solo schermo)
    barra = ''
    if not stampa:
        _ids = ''.join(t) + ''.join(corpo)   # v2.23.0: nell'indice solo le sezioni presenti (prima #opere, #opencup e #spesenatura portavano a vuoto)
        idx = ' '.join(f'<a href="#{i}">{n}</a>' for i, n in (('energia', 'Energia'), ('contrattoattuale', 'Scadenze'), ('aggregatore', 'Aggregatore'), ('perabitante', '€/abitante'), ('rischi', 'Rischi'), ('referente', 'RUP'), ('consipwhy', 'Consip?'), ('pun', 'PUN'), ('podpdr', 'POD/PDR'), ('ganci', 'Ganci'), ('contatti', 'Contatti'), ('cronostoria', 'Cronostoria'), ('opere', 'Opere'), ('spesenatura', 'Spesa per natura'), ('vertice', 'Chi decide'), ('referenti', 'Referenti'), ('contratti', 'Contratti'), ('pagamenti', 'Pagamenti'), ('opencup', 'OpenCUP'), ('lavoro', 'Lavoro'), ('fonti', 'Fonti')) if f'id="{i}"' in _ids)
        f_ = M_tel(c, G, cen, bc, d)
        invio = ('<div id="velo" style="display:none;position:fixed;inset:0;background:rgba(17,24,39,.55);z-index:20;align-items:center;justify-content:center" class="noprint"><div style="background:#fff;border-radius:12px;max-width:560px;width:92%;padding:16px 18px;box-shadow:0 10px 40px rgba(0,0,0,.35)">'
                 '<h3 style="margin:0 0 6px">📲 Invia percorso + scheda PDF su WhatsApp</h3><p class="nota" style="margin:0 0 6px">Da: WhatsApp collegato a VinS · allegato: scheda A4 a colori. Parte solo quando premi «Invia».</p>'
                 '<label><b>A:</b> <input id="tel" list="rub" style="width:250px;padding:4px" placeholder="numero o cerca in rubrica"></label><datalist id="rub"></datalist><div id="rec" style="margin:5px 0"></div>'
                 f'<textarea id="msg" rows="7" style="width:100%;font:12.5px system-ui;padding:6px;border:1px solid #d9dee8;border-radius:8px">{e(f_)}</textarea>'
                 '<div style="margin-top:8px;display:flex;gap:8px"><button class="pr" id="ok" style="font:600 13px system-ui;border:1px solid #0b1fd6;background:#0b1fd6;color:#fff;border-radius:8px;padding:6px 12px;cursor:pointer">Invia</button>'
                 '<button onclick="document.getElementById(\'velo\').style.display=\'none\'" style="font:600 13px system-ui;border:1px solid #d9dee8;background:#fff;border-radius:8px;padding:6px 12px;cursor:pointer">Annulla</button></div><p id="esito" class="nota"></p></div></div>'
                 '<script>(function(){const $=i=>document.getElementById(i);const rec=()=>{try{return JSON.parse(localStorage.getItem("vz-recenti")||"[]")}catch(x){return[]}};'
                 'const chip=(n,t)=>`<button type="button" onclick="document.getElementById(\'tel\').value=\'${n}\'" style="font:12px system-ui;border:1px solid #d9dee8;background:#f3f4f6;border-radius:8px;padding:2px 8px;margin:0 3px 3px 0;cursor:pointer">${t||n}</button>`;'
                 'window.inviaTel=async function(){$("velo").style.display="flex";$("esito").textContent="";$("tel").value=localStorage.getItem("vz-wa")||"3779610657";'
                 '$("rec").innerHTML=chip("3779610657","Il mio numero")+(rec().length?" <small>Recenti:</small> ":"")+rec().map(x=>chip(x.numero,x.nome||x.numero)).join("");'
                 'try{const d=(await (await fetch("/api/realized/destinatari")).json()).destinatari||[];$("rub").innerHTML=d.map(x=>`<option value="${x.numero}">${(x.nome||"")}${x.fonte?" · "+x.fonte:""}</option>`).join("")}catch(x){}};'
                 f'$("ok").onclick=async function(){{let n=($("tel").value||"").replace(/[^\d]/g,"");if(n.startsWith("39")&&n.length>10)n=n.slice(2);if(n.length<9){{$("esito").textContent="Numero non valido";return}}'
                 'const r0=rec().filter(x=>x.numero!==n);r0.unshift({numero:n,nome:n==="3779610657"?"Il mio numero":""});localStorage.setItem("vz-recenti",JSON.stringify(r0.slice(0,8)));localStorage.setItem("vz-wa",n);'
                 '$("esito").textContent="Preparo il PDF e invio a +39"+n+"…";'
                 f'try{{const r=await (await fetch("/api/realized/wa/percorso-scheda",{{method:"POST",headers:{{"Content-Type":"application/json"}},body:JSON.stringify({{ipa:"{e(ipa)}",numero:"39"+n,testo:$("msg").value}})}})).json();'
                 '$("esito").textContent=r.errore?"✗ "+r.errore:"✓ Inviati percorso e scheda PDF a +39"+n;if(!r.errore)setTimeout(()=>$("velo").style.display="none",1600)}catch(x){$("esito").textContent="✗ VinS non raggiungibile"}}})();</script>')
        barra = (invio + f'<div class="barra noprint"><button class="pr" onclick="window.print()" title="Stampa su A4 a colori o salva in PDF">🖨 Stampa A4 colore</button>'
                 f'<a href="/api/realized/scheda-pdf?ipa={e(ipa)}" target="_blank" title="PDF A4 pronto: si rifà solo se i dati sono cambiati">📄 PDF</a>'
                 f'<button onclick="inviaTel()" title="Invia sul telefono (WhatsApp collegato a VinS) il percorso e la scheda in PDF">📲 Invia scheda + percorso</button>'
                 f'<a href="{mappa_url}" target="_blank" title="Apre il navigatore verso il municipio">🧭 Naviga</a>'
                 f'<a href="#vicini" title="Mappa, distanze e i 20 Comuni più vicini (clic sul nome = la sua scheda)">📍 Comuni vicini</a>'
                 f'<a href="/scheda-punteggio/{e(ipa)}" target="_blank" title="Scheda A4 da dare agli interlocutori del Comune: indice, Consip, possibilità, criticità, miglioramenti">📋 Scheda per il Comune</a>'
                 f'<button onclick="aggiorna()" id="bagg" title="Rilegge tutte le fonti per questo solo Comune">↻ Aggiorna questo Comune</button>{idx}<span class="agg" id="stato">dati al {it(d["ultimo"])}</span></div>'
                 '<script>async function aggiorna(){const b=document.getElementById("bagg"),s=document.getElementById("stato");b.disabled=true;s.textContent="aggiornamento in corso…";'
                 f'try{{const r=await fetch("/api/realized/comune/aggiorna",{{method:"POST",headers:{{"Content-Type":"application/json"}},body:JSON.stringify({{ipa:"{e(ipa)}"}})}});const j=await r.json();if(j.errore){{s.textContent=j.errore;b.disabled=false;return}}'
                 f'const t=setInterval(async()=>{{const q=await (await fetch("/api/realized/comune/aggiorna-stato?ipa={e(ipa)}")).json();s.textContent=q.fase||"…";if(q.finito){{clearInterval(t);location.reload()}}}},2500)}}catch(x){{s.textContent="errore: "+x;b.disabled=false}}}}</script>')
    margini = (f'@page{{size:A4;margin:17mm 12mm 15mm;@top-left{{content:"{c["denominazione"].replace(chr(34), "")} ({c["provincia"]}) · IPA {c["ipa"]} · CF {c["cf"]}";font:600 8pt system-ui;color:#0b4f8a}}'
               f'@top-right{{content:"Dati aggiornati al {it(d["ultimo"])}";font:8pt system-ui;color:#6b7280}}'
               f'@bottom-left{{content:"VinS Realized · scheda generata il {it(oggi)}";font:8pt system-ui;color:#6b7280}}@bottom-right{{content:"Pag. " counter(page) " di " counter(pages);font:8pt system-ui;color:#6b7280}}}}')
    return f'<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(c["denominazione"])} · scheda</title><style>{CSS}{margini}</style><body class="{"stampa" if stampa else "schermo"}">{barra}<div class="pagina">{"".join(t)}{"".join(corpo)}</div></body></html>'

def M_tel(c, G, cen, bc, d):
    """testo del messaggio WhatsApp con percorso e riferimenti (modificabile prima dell'invio)"""
    nav = 'https://www.google.com/maps/dir/?api=1&destination=' + (f"{G['lat']},{G['lng']}" if G.get('lat') else (c['indirizzo'] + ' ' + c['cap'] + ' ' + c['nome']).replace(' ', '+')) + '&travelmode=driving&dir_action=navigate'
    f = (d['c']['ruoliChiave'].get('fatture') or d['c']['ruoliChiave'].get('tesoreria') or [{}])[0]; tf = f.get('telefono') or f.get('telResponsabile') or ''
    return (f"🚗 Comune di {c['nome']} ({c['provincia']}) · punteggio {round(bc.get('punteggio') or 0)}\n▶ Avvia il navigatore: {nav}\n☎ Centralino: {cen.replace('+39', '') if cen else '—'}"
            + (f"\n☎ Ufficio fatture: {tf.replace('+39', '')}" + (f" ({f['responsabile']})" if f.get('responsabile') else '') if tf else '')
            + ("\n\n📞 Chi contattare:\n" + "\n".join(testo_contatti(d)) if testo_contatti(d) else '') + "\n\n📄 In allegato la scheda del Comune (PDF).")

def percorso_pdf(c):
    return os.path.join(ICLOUD, 'comuni', c.get('regione') or 'Campania', cart_nome(c['nomeProvincia']), cart_nome(c['nome']), '00_Scheda')

def pdf(ipa, forza=False):
    """PDF A4 a colori; si rifà solo se l'impronta dei dati è cambiata"""
    d = dati(ipa)
    if not d: return None
    c = d['c']; cart = percorso_pdf(c); os.makedirs(cart, exist_ok=True); nf = nome_file(c['nome']); imp = impronta(d)
    esistenti = sorted(glob.glob(os.path.join(cart, f'*_Scheda-{nf}.pdf')))
    if esistenti and not forza and os.path.exists(esistenti[-1] + '.hash') and open(esistenti[-1] + '.hash').read().strip() == imp: return esistenti[-1]
    for f in esistenti:      # i PDF del mese scorso vanno in 99_Storico, quelli di oggi si sostituiscono
        m = re.match(r'(\d{4}-\d\d)-\d\d_', os.path.basename(f))
        if m and m[1] != datetime.date.today().isoformat()[:7]:
            dst = os.path.join(os.path.dirname(cart), '99_Storico', m[1], '00_Scheda'); os.makedirs(dst, exist_ok=True); shutil.move(f, os.path.join(dst, os.path.basename(f)))
            if os.path.exists(f + '.hash'): os.remove(f + '.hash')
        else:
            os.remove(f); os.path.exists(f + '.hash') and os.remove(f + '.hash')
    out = os.path.join(cart, f'{datetime.date.today().isoformat()}_Scheda-{nf}.pdf')
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as t: t.write(P.sistema_link(html(ipa, stampa=True))); tmp = t.name
    try: subprocess.run([CHROME, '--headless', '--disable-gpu', '--no-pdf-header-footer', '--hide-scrollbars', f'--print-to-pdf={out}', tmp], capture_output=True, timeout=120)
    finally: os.remove(tmp)
    if os.path.exists(out): open(out + '.hash', 'w').write(imp); return out
    return None

if __name__ == '__main__':
    import sys
    ipa = sys.argv[1]
    if '--html' in sys.argv: print(html(ipa, '--stampa' in sys.argv))
    else: print(pdf(ipa, forza='--forza' in sys.argv))

def messaggio_wa(ipa):
    """testo del messaggio WhatsApp (percorso, centralino, contatti suggeriti con telefono) per l'agente Telegram"""
    d = dati(ipa)
    if not d: return None
    c = d['c']; cen = ((d['S'].get('centralino') or [{}])[0]).get('numero', '')
    return M_tel(c, d['G'], cen, c.get('buonComune') or {}, d)


def percorso_link(ipa, origine=None):
    """link Google Maps: dalla sede (o dall'origine data) al municipio"""
    d = dati(ipa)
    if not d: return ''
    c, G = d['c'], d['G']; dest = f"{G['lat']},{G['lng']}" if G.get('lat') else (c['indirizzo'] + ' ' + c['cap'] + ' ' + c['nome']).replace(' ', '+')
    o = ('&origin=' + origine) if origine else ''
    return 'https://www.google.com/maps/dir/?api=1' + o + '&destination=' + dest + '&travelmode=driving'

def testo_ganci(ipa):
    """ganci in testo semplice per Telegram: stato Consip/salvaguardia, spesa, opere di efficientamento con importi e date, referente, frasi"""
    d = dati(ipa)
    if not d: return ''
    c, sp, k = d['c'], d['sp'], d['c']['ruoliChiave']; nome = c['nome']
    VA = (_j('verifica-acquisto.json', {}) or {}).get(ipa) or {}
    ST = {'consip': 'in Consip', 'regionale': 'in convenzione regionale', 'convenzione': 'in convenzione', 'proprio': 'non in Consip, contratto proprio', 'uscito_consip': 'uscito da Consip',
          'uscito_convenzione': 'uscito da convenzione', 'salv_probabile': 'salvaguardia probabile', 'salv_molto_probabile': 'salvaguardia molto probabile', 'salv_confermata': 'salvaguardia confermata',
          'energia_canone': 'energia probabilmente in un canone', 'dati_insufficienti': 'dati insufficienti'}
    R = [f'🎯 GANCI · Comune di {nome} ({c.get("provincia", "")})']
    R.append(f'💶 Spesa energia (SIOPE): {kk(sp.get("2024"))} nel 2024, {kk(sp.get("2025"))} nel 2025.')
    if VA:
        R.append(f'🧭 Stato: {ST.get(VA.get("stato"), VA.get("stato"))}.')
        for p in VA.get('passi', [])[:3]: R.append('   · ' + p)
    oe = opere_efficientamento(d['OP'])
    if oe:
        tot = sum(float(o.get('importo') or 0) for o in oe)
        R.append(f'⚡ Opere di efficientamento: {len(oe)} (totale {eur(tot)}):')
        for o in oe[:6]: R.append(f'   · {str(o.get("anno") or it(o.get("data")) or "")} — {o["titolo"][:90]} — {eur(o.get("importo"))} ({o.get("fonte", "")})')
        R.append('   → Dopo questi interventi i contatori collegati vanno rivisti: picchi di assorbimento e potenza impegnata (pratica solo contrattuale).')
    tec = (k.get('tecnico') or [{}])[0] if isinstance(k.get('tecnico'), list) else (k.get('tecnico') or {})
    if isinstance(tec, dict) and (tec.get('responsabile') or tec.get('nome')):
        R.append(f'👷 Tecnico: {tec.get("responsabile") or ""} {("· " + tec["telefono"]) if tec.get("telefono") else ""} ({tec.get("nome", "")})'.strip())
    R.append('🗣 Apertura (tecnico): «Sono Vincenzo Vignola di Realized: facciamo energy management per i Comuni, cioè contratti e utenze elettriche. '
             + (f'Ho visto gli interventi di efficientamento del Comune, per esempio {oe[0]["titolo"][:60].lower()}: spesso i contatori restano con la potenza di prima e il risparmio non si vede tutto in bolletta. ' if oe else '')
             + 'Le chiedo 20 minuti, anche con la Ragioneria.»')
    R.append('📋 Da chiedere: ultime 12 fatture, elenco POD con potenze, contratto in corso e scadenza, chi firma e chi paga.')
    R.append('⚠️ Nessuna cifra di risparmio prima dell’analisi; dati pubblici da verificare con il Comune.')
    return '\n'.join(R)

def gancio_progetti(ipa):
    """gancio per parlare con l'interlocutore dei progetti realizzati o avviati dal Comune (fonti pubbliche: OpenCUP, ANAC, opere)"""
    d = dati(ipa)
    if not d: return None
    OP = [o for o in d['OP'] if recente(o)]; en = [o for o in OP if o.get('energia')]; scelti = (en or OP)[:3]
    if not scelti: return {'progetti': [], 'frase': 'Nelle fonti pubbliche non risultano progetti recenti: chiedere quali interventi su edifici, illuminazione o efficienza sono in programma.'}
    righe = [f'{o["titolo"][:80].title()} ({eur(o.get("importo"))}, {o.get("anno") or it(o.get("data"))})' for o in scelti]
    tema = 'energia e illuminazione' if en else 'opere'
    return {'progetti': righe, 'frase': f'«Ho visto che il Comune ha portato avanti {len(scelti)} progett{"o" if len(scelti) == 1 else "i"} su {tema}, tra cui {righe[0]}: chi li segue? Vorrei capire come si collegano ai consumi e ai contratti di energia di oggi.»'}
