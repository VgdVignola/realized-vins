"""VinS Realized · Scheda del Comune configurabile (26/11/2026)
Le voci da mettere nella scheda e l'impaginazione si scelgono con le caselle (pagina /scheda-config.html del 9903 o comando /impostascheda su Telegram).
La configurazione salvata (dati/scheda-config.json) vale per tutte le schede successive, finché non si cambia.
Nessun modello di linguaggio: la scheda si compone solo con i dati di VinS."""
import os, json, time, html, re, subprocess

QUI = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(QUI, 'dati', 'scheda-config.json')
CHROME = __import__('piattaforma').CHROME

def _e(x): return html.escape(str(x if x is not None else ''))
def _eur(v):
    try: return '{:,.0f} €'.format(float(v)).replace(',', '.') if v not in (None, '') else '—'
    except Exception: return '—'
def _num(v):
    try: return '{:,.0f}'.format(float(v)).replace(',', '.')
    except Exception: return '—'
def _mese(s):
    m = re.fullmatch(r'(\d{4})-(\d{2})(?:-(\d{2}))?', str(s or ''))
    return ('%s/%s/%s' % (m.group(3), m.group(2), m.group(1)) if m.group(3) else '%s/%s' % (m.group(2), m.group(1))) if m else (str(s) if s else '—')
def _stato_acq(c):
    a = c.get('stAcq') or {}; p = []
    if a.get('consip') in ('attuale', 'passato'): p.append('Consip ' + a['consip'])
    if a.get('salv') == 'confermata': p.append('Salvaguardia confermata')
    elif a.get('salv') == 'probabile': p.append('Salvaguardia probabile (stima)')
    return ' + '.join(p) or ('Dati parziali' if a.get('parziale') else 'Né Consip né salvaguardia')
FIN = {'dissesto': 'In dissesto (TUEL art. 244)', 'riequilibrio': 'Riequilibrio / predissesto (TUEL art. 243-bis)', 'normale': 'Gestione normale'}

# (chiave, etichetta, gruppo, funzione che restituisce il testo/HTML)
CAMPI = [
    ('anagrafica', 'Provincia, regione, abitanti', 'Anagrafica', lambda c: '%s (%s) · %s · %s abitanti' % (_e(c['nome']), _e(c.get('prov')), _e(c.get('regione')), _num(c.get('abitanti')))),
    ('indirizzo', 'Indirizzo del Comune', 'Anagrafica', lambda c: _e(c.get('indirizzo') or '—')),
    ('sindaco', 'Sindaco e vicesindaco', 'Contatti', lambda c: 'Sindaco: <b>%s</b>%s' % (_e(c.get('sindaco') or '—'), (' · Vicesindaco: ' + _e(c['vicesindaco'])) if c.get('vicesindaco') else '')),
    ('centralino', 'Centralino', 'Contatti', lambda c: _e(c.get('centralino') or '—')),
    ('pec', 'PEC del Comune', 'Contatti', lambda c: _e(c.get('pec') or '—')),
    ('tecnico', 'Responsabile tecnico (nome, ufficio, telefono, mail)', 'Contatti', lambda c: (lambda t: '<b>%s</b> · %s<br>☎ %s%s' % (_e(t.get('resp') or '—'), _e(t.get('nome') or ''), _e(t.get('tel') or '—'), (' · ✉ ' + _e(t['mail'])) if t.get('mail') else ''))(c.get('tecnico') or {})),
    ('fatture', 'Ufficio fatture / Ragioneria', 'Contatti', lambda c: (lambda t: '<b>%s</b> · %s<br>☎ %s%s' % (_e(t.get('resp') or '—'), _e(t.get('nome') or ''), _e(t.get('tel') or '—'), (' · ✉ ' + _e(t.get('mail') or t.get('pec'))) if (t.get('mail') or t.get('pec')) else ''))(c.get('fatture') or {})),
    ('spesa', 'Spesa energia 2023–2025 e 2026 a oggi', 'Energia', lambda c: '<table class="t"><tr>%s<th>2026 (a %s)</th></tr><tr>%s<td>%s</td></tr></table>' % (''.join('<th>%s</th>' % a for a in sorted((c.get('spese') or {}))), _e((c.get('sp26') or {}).get('fino', '')), ''.join('<td>%s</td>' % _eur(v) for k, v in sorted((c.get('spese') or {}).items())), _eur((c.get('sp26') or {}).get('tot')))),
    ('euroab', 'Spesa per abitante', 'Energia', lambda c: '%s € per abitante (2024)' % _e(str(c.get('euroAb') or '—').replace('.', ','))),
    ('fornitore', 'Fornitore e ultimo contratto', 'Energia', lambda c: '%s · contratti luce: %s · scadenza: %s' % (_e(c.get('fornitore') or '—'), _e(c.get('nContratti') or 0), _mese(c.get('scadenza')))),
    ('acquisto', 'Stato di acquisto (Consip / salvaguardia)', 'Acquisto', lambda c: '<b>%s</b>%s' % (_e(_stato_acq(c)), (' · ultimo contratto fino a ' + _mese((c.get('va') or {}).get('fine'))) if (c.get('va') or {}).get('fine') else '')),
    ('verifica', 'Perché (passi della verifica)', 'Acquisto', lambda c: '<ul>%s</ul>' % ''.join('<li>%s</li>' % _e(p) for p in ((c.get('va') or {}).get('passi') or [])[:4]) or '—'),
    ('canale', 'Come compra e come rivolgersi', 'Acquisto', lambda c: '<b>%s</b> · affidamenti diretti %s (max %s) · convenzioni %s · gare %s<br>%s' % (_e(c.get('canaleNome')), _e(c.get('nAffDiretti')), _eur(c.get('maxAffDiretto')), _e(c.get('nConvenzioni')), _e(c.get('nGare')), _e(c.get('comeRivolgersi')))),
    ('qualif', 'Qualificazione ANAC', 'Acquisto', lambda c: _e((c.get('qualif') or {}).get('testo') or '—')),
    ('finanziario', 'Stato finanziario (dissesto / riequilibrio)', 'Bilancio', lambda c: '<b>%s</b>%s' % (_e(FIN.get((c.get('fin') or {}).get('stato', 'normale'), '')), (' dal ' + _e((c.get('fin') or {}).get('anno'))) if (c.get('fin') or {}).get('anno') else '')),
    ('commissariato', 'Commissariamento', 'Bilancio', lambda c: 'Commissariato (decide il commissario)' if c.get('commissariato') else 'Organi elettivi in carica'),
    ('punteggio', 'Punteggio e motivi', 'Commerciale', lambda c: '<b>%s punti</b><ul>%s</ul>' % (_e(c.get('punteggio')), ''.join('<li>%s</li>' % _e(p) for p in (c.get('perche') or [])[:5]))),
    ('epc', 'Potenziale cliente preferito', 'Commerciale', lambda c: (lambda e: '%s · %s punti%s' % ('⭐ preferito' if e.get('preferito') else 'non prioritario', _e(e.get('punti')), ('<ul>%s</ul>' % ''.join('<li>%s</li>' % _e(p) for p in (e.get('perche') or [])[:4]))))(c.get('epc') or {})),
    ('fase', 'Fase, prossima azione e note', 'Commerciale', lambda c: 'Fase: <b>%s</b>%s%s' % (_e(str(c.get('fase') or '').replace('_', ' ')), ('<br>Prossima azione: ' + _e(c.get('prossimaAzione'))) if c.get('prossimaAzione') else '', ('<br>Note: ' + _e(c.get('nota'))) if c.get('nota') else '')),
    ('uffici', 'Uffici del Comune (Indice PA)', 'Altro', lambda c: '<ul>%s</ul>' % ''.join('<li>%s</li>' % _e(u.get('nome')) for u in (c.get('uffici') or [])[:12])),
]
VOCI = {k: (t, g, f) for k, t, g, f in CAMPI}
PREDEFINITA = {'campi': ['anagrafica', 'sindaco', 'centralino', 'pec', 'tecnico', 'fatture', 'spesa', 'fornitore', 'acquisto', 'finanziario', 'punteggio'],
               'impaginazione': {'colonne': 2, 'carattere': 'normale', 'colore': '#0b1fd6', 'intestazione': 'Realized · Gestione energetica per la PA', 'avvertenza': True, 'orientamento': 'verticale'}}

def carica():
    try:
        c = json.load(open(FILE))
        c['campi'] = [k for k in c.get('campi', []) if k in VOCI] or PREDEFINITA['campi']
        c['impaginazione'] = dict(PREDEFINITA['impaginazione'], **(c.get('impaginazione') or {}))
        return c
    except Exception: return json.loads(json.dumps(PREDEFINITA))

def salva(cfg, da=''):
    c = carica()
    if 'campi' in cfg: c['campi'] = [k for k in cfg['campi'] if k in VOCI]
    if 'impaginazione' in cfg: c['impaginazione'].update({k: v for k, v in (cfg['impaginazione'] or {}).items() if k in PREDEFINITA['impaginazione']})
    c['aggiornata'] = time.strftime('%Y-%m-%dT%H:%M'); c['da'] = da
    json.dump(c, open(FILE, 'w'), ensure_ascii=False, indent=1); return c

def elenco():   # per la pagina e per Telegram
    c = carica()
    return {'voci': [{'k': k, 't': t, 'g': g, 'on': k in c['campi']} for k, t, g, f in CAMPI], 'config': c}

def html_scheda(c, cfg=None):
    cfg = cfg or carica(); imp = cfg['impaginazione']; col = imp.get('colore') or '#0b1fd6'
    fs = {'piccolo': '9.5pt', 'normale': '10.5pt', 'grande': '12pt'}.get(imp.get('carattere'), '10.5pt')
    gruppi = []
    for k in cfg['campi']:
        t, g, f = VOCI[k]
        try: v = f(c)
        except Exception: v = '—'
        gruppi.append('<div class="box%s"><div class="lab">%s</div><div>%s</div></div>' % (' largo' if k in ('spesa', 'verifica', 'canale', 'punteggio', 'epc', 'uffici') else '', _e(t), v))
    pagina = imp.get('orientamento') == 'orizzontale' and 'A4 landscape' or 'A4'
    return ('<!doctype html><meta charset="utf-8"><title>Scheda %s</title><style>@page{size:%s;margin:12mm}body{font:%s/1.4 -apple-system,Helvetica,Arial;color:#111;margin:0}'
            'header{border-bottom:3px solid %s;padding-bottom:6px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:flex-end}'
            'h1{margin:0;color:%s;font-size:20pt}.int{font-size:9pt;color:#475569;text-align:right}.griglia{display:grid;grid-template-columns:repeat(%d,1fr);gap:8px}'
            '.largo{grid-column:1/-1}.box{border:1px solid #cbd5e1;border-radius:7px;padding:7px 9px;break-inside:avoid}.lab{font-size:8.5pt;text-transform:uppercase;letter-spacing:.04em;color:%s;font-weight:700;margin-bottom:3px}'
            'ul{margin:2px 0 0 16px;padding:0}.t{border-collapse:collapse;width:100%%}.t th,.t td{border:1px solid #e2e8f0;padding:2px 5px;text-align:right;font-size:.95em}.t th{background:#f1f5f9}'
            '.avv{margin-top:10px;font-size:8pt;color:#64748b}</style>'
            '<header><div><h1>Comune di %s</h1><div>%s (%s) · %s</div></div><div class="int">%s<br>Scheda del %s</div></header><div class="griglia">%s</div>%s') % (
        _e(c['nome']), pagina, fs, col, col, max(1, min(3, int(imp.get('colonne') or 2))), col, _e(c['nome']), _e(c.get('prov')), _e(c.get('regione')), _num(c.get('abitanti')) + ' ab.',
        _e(imp.get('intestazione')), time.strftime('%d/%m/%Y'), ''.join(gruppi),
        '<div class="avv">Dati pubblici (SIOPE, ANAC, Indice PA, Corte dei conti, Ministero dell’Interno) da verificare con il Comune. «Salvaguardia probabile» è una stima. Nessuna cifra di risparmio prima dell’analisi delle bollette.</div>' if imp.get('avvertenza') else '')

def pdf(c, cartella, cfg=None):
    os.makedirs(cartella, exist_ok=True)
    nome = '%s_scheda-%s.pdf' % (time.strftime('%Y-%m-%d'), re.sub(r'[^a-z0-9]+', '-', c['nome'].lower()).strip('-'))
    out = os.path.join(cartella, nome); tmp = out[:-4] + '.html'
    open(tmp, 'w', encoding='utf-8').write(__import__('piattaforma').sistema_link(html_scheda(c, cfg)))
    subprocess.run([CHROME, '--headless', '--disable-gpu', '--no-pdf-header-footer', '--hide-scrollbars', '--print-to-pdf=' + out, tmp], capture_output=True, timeout=120)
    os.remove(tmp)
    return out if os.path.exists(out) else ''
