"""Comuni non censiti nel radar scadenze (nessun CIG di energia elettrica ANAC 2023–2025). v1.89.0, 07/12/2026.
Decisione di Vincenzo (07/12/2026): fonti 1 e 3.
1) ANAC 2019–2022 (fonti-locali/anac/storico, CIG + SmartCIG): ultimo contratto elettrico, fornitore se c'è, durata e scadenza stimata.
3) SIOPE voce 1.03.02.05.004 «Energia elettrica» (dati/energia-comuni.json): pagamenti mese per mese.
Ogni Comune finisce in una situazione:
 - «contratto vecchio forse in corso»: scadenza stimata dal 2019–2022 non ancora passata;
 - «paga senza CIG»: paga bollette elettriche negli ultimi 12 mesi ma nessun CIG dal 2023 → probabile salvaguardia o contratto non tracciato: da contattare;
 - «contratto vecchio scaduto, nessun pagamento»; «nessun segnale» → fonte 2 (Unioni, CUC, partecipate).
Nessun dato inventato: le scadenze sono stime (livello C/D) dalla durata ANAC.
Uso: python3 comuni_non_censiti.py  → dati/comuni-non-censiti.json"""
import os, io, re, csv, json, glob, zipfile, datetime, collections
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
OGGI = datetime.date.today()
R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
V = json.load(open(os.path.join(DATI, 'radar-scadenze.json')))['voci']
CON = {v['ipa'] for v in V if v['categoria'] == 'elettrica'}
X = {c['cf']: c for c in R if c['ipa'] not in CON and c.get('cf')}
ELE = re.compile(r'energia elettrica|fornitura (di )?energia', re.I)
NO = re.compile(r'lavori|progettazion|impiant|fotovoltaic|install|manutenz|illuminazione|colonnin|cabin|gasolio|solare|efficient|riqualific|incarico|tecnic', re.I)
ANNI = re.compile(r'annual|biennal|triennal|anni|anno', re.I)
def giorni(d, t):
    try: d = float(d)
    except Exception: return None
    if d <= 0: return None
    if d <= 10 and ANNI.search(t): return int(d * 365)
    return int(d) if d >= 30 else None
C = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(QUI, '..', 'fonti-locali', 'anac', 'storico', '*cig_csv_20[12][0-9]_*.zip'))):
    if re.search(r'_202[345]_', f): continue
    z = zipfile.ZipFile(f)
    for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';'):
        cf = (r.get('cf_amministrazione_appaltante') or '').strip()
        if cf not in X or r.get('DATA_CANCELLAZIONE'): continue
        t = (r.get('oggetto_gara') or '') + ' ' + (r.get('oggetto_lotto') or '')
        if NO.search(t) or not (ELE.search(t) or (r.get('cod_cpv') or '').startswith('0931')): continue
        perf = (r.get('DATA_ULTIMO_PERFEZIONAMENTO') or '')[:10]; sott = perf or (r.get('data_pubblicazione') or r.get('data_comunicazione') or '')[:10]
        gg = giorni(r.get('DURATA_PREVISTA'), t); sc = ''
        if sott and gg:
            try: sc = (datetime.date.fromisoformat(sott) + datetime.timedelta(days=gg)).isoformat()
            except Exception: pass
        C[cf].append({'cig': r.get('cig'), 'tipo': 'SmartCIG' if 'smartcig' in f else 'CIG', 'oggetto': t.strip()[:200], 'importo': r.get('importo_lotto') or '',
                      'procedura': r.get('tipo_scelta_contraente') or '', 'accordoQuadro': r.get('cig_accordo_quadro') or '', 'dataSottoscrizione': sott,
                      'durata': r.get('DURATA_PREVISTA') or '', 'dataScadenza': sc, 'livello': ('B' if perf else 'C') if sc else 'D',
                      'linkAnac': 'https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=' + (r.get('cig') or '')})
S = json.load(open(os.path.join(DATI, 'energia-comuni.json')))['comuni']
ultimo = max((a + '-' + m) for s in S.values() for a, mm in (s.get('siope') or {}).items() for m in mm)
y, m = map(int, ultimo.split('-')); dodici = {f'{(y * 12 + m - 1 - i) // 12}-{(y * 12 + m - 1 - i) % 12 + 1:02d}' for i in range(12)}
out = []
for cf, c in X.items():
    s = (S.get(c['ipa']) or {}).get('siope') or {}
    pag12 = round(sum(v for a, mm in s.items() for mo, v in mm.items() if f'{a}-{mo}' in dodici), 2)
    mesi12 = sum(1 for a, mm in s.items() for mo, v in mm.items() if f'{a}-{mo}' in dodici and v > 0)
    ult_pag = max((a + '-' + mo for a, mm in s.items() for mo, v in mm.items() if v > 0), default='')
    L = sorted(C.get(cf, []), key=lambda x: x['dataSottoscrizione'], reverse=True)
    vivi = [x for x in L if x['dataScadenza'] and x['dataScadenza'] >= OGGI.isoformat()]
    if vivi: sit = 'contratto vecchio forse in corso'
    elif pag12 > 0: sit = 'paga senza CIG'
    elif L: sit = 'contratto vecchio scaduto, nessun pagamento'
    else: sit = 'nessun segnale'
    a = int(c.get('abitanti') or 0)
    out.append({'ipa': c['ipa'], 'comune': c.get('nome'), 'provincia': c.get('provincia'), 'regione': c.get('regione') or 'Campania', 'abitanti': a,
                'dimensione': 'G' if a > 30000 else ('M' if a >= 5000 else 'P'), 'situazione': sit,
                'siope12mesi': pag12, 'mesiConPagamenti12': mesi12, 'ultimoPagamento': ult_pag, 'siopeFinoA': ultimo,
                'ultimoContratto': L[0] if L else None, 'contrattiInCorso': vivi, 'nContratti2019_2022': len(L)})
# v1.90.0: cosa dicono gli atti dell'albo (dal 2024): salvaguardia scritta, fornitore citato, ultimo atto
SALV = re.compile(r'salvaguardia|ultima istanza|maggior tutela', re.I)
EN = re.compile(r'energia elettrica|fornitura elettric|bollett|utenze elettric|consumi elettric', re.I)
NOEN = re.compile(r'interruzione|lavori|fotovoltaic|riqualific|contributo|realizzazione|posa', re.I)
FORN = re.compile(r'\b(enel energia|hera comm|a2a energia|a2a|edison|iren|plenitude|acea energia|sorgenia|engie|axpo|dolomiti energia|estra|agsm|duferco|servizio elettrico nazionale|unica s\.p\.a|ecoenergia|sienergia)\b', re.I)
for o in out:
    try: d = json.load(open(os.path.join(DATI, 'atti-albo', o['ipa'] + '.json')))
    except Exception: d = {}
    A = [a for a in d.get('atti') or [] if EN.search(a.get('oggetto') or '') and not NOEN.search(a.get('oggetto') or '') and (a.get('data_iso') or '') >= '2024-01-01']
    sv = [a for a in A if SALV.search(a['oggetto'])]
    f = collections.Counter(m.group(1).upper().replace('A2A ENERGIA', 'A2A') for a in A for m in FORN.finditer(a['oggetto']))
    ult = (sv or A or [None])[0]
    o['albo'] = {'inArchivio': bool(d.get('atti')), 'attiEnergia': len(A), 'attiSalvaguardia': len(sv), 'fornitori': dict(f.most_common(4)),
                 'atto': {'data': ult.get('data_iso') or ult.get('data'), 'numero': ult.get('numero'), 'oggetto': (ult.get('oggetto') or '')[:220],
                          'link': ult.get('url_atto') or ult.get('url_pdf') or ult.get('url_elenco')} if ult else None}
    o['evidenza'] = ('salvaguardia scritta negli atti' if sv else ('fornitore dagli atti: ' + f.most_common(1)[0][0] if f else
                    ('atti energia senza fornitore' if A else ('albo senza atti energia' if d.get('atti') else 'albo non in archivio'))))
# v1.91.0: esercente della salvaguardia della regione (esiti ufficiali Acquirente Unico, dati/salvaguardia-esercenti.json)
SG = {r: x for x in json.load(open(os.path.join(DATI, 'salvaguardia-esercenti.json')))['aree'] for r in x['regioni']}
for o in out:
    x = SG.get(o['regione'])
    if not x: continue
    e = x['2025-2026']['esercente']; o['salvaguardia'] = {'esercente2025_26': e, 'omega2025_26': x['2025-2026']['omega'], 'esercente2027_28': x['2027-2028']['esercente'], 'omega2027_28': x['2027-2028']['omega']}
    if (o['albo'] or {}).get('fornitori', {}).get(e) and not o['evidenza'].startswith('salvaguardia'):
        o['evidenza'] = 'paga l\'esercente della salvaguardia (' + e + ')'
json.dump({'creato': OGGI.isoformat(), 'regole': __doc__, 'comuni': out}, open(os.path.join(DATI, 'comuni-non-censiti.json'), 'w'), ensure_ascii=False)
print(len(out), 'Comuni;', collections.Counter(o['situazione'] for o in out))
print('G/M:', collections.Counter(o['situazione'] for o in out if o['dimensione'] in 'GM'))
print('evidenza G/M paga senza CIG:', collections.Counter(o['evidenza'].split(':')[0] for o in out if o['dimensione'] in 'GM' and o['situazione'] == 'paga senza CIG'))
print('evidenza tutti:', collections.Counter(o['evidenza'] for o in out if o['situazione'] == 'paga senza CIG').most_common(6))
print('fornitori:', collections.Counter(o['evidenza'][22:] for o in out if o['evidenza'].startswith('fornitore')).most_common(10))
for o in sorted(out, key=lambda o: -o['abitanti'])[:16]: print(' ', o['dimensione'], o['comune'], '|', o['situazione'], '| SIOPE 12m', o['siope12mesi'], '| ultimo', (o['ultimoContratto'] or {}).get('dataSottoscrizione'))
