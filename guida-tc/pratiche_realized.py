"""VinS Realized · Pratica del Comune: cartelle su iCloud Drive/Realized, lista di controllo per fase e tabella utenze (POD) con controlli.
Funzioni usate dal server: crea(ipa), importa(ipa, nome_file, bytes), salva_check(ipa, codice, fatto)."""
import json, os, re, io, csv, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); PR = os.path.join(DATI, 'pratiche')
CRUCIAL = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized') + '/comuni')   # iCloud Drive/Realized/comuni
SOTTO = ['01_richiesta-documenti', '02_elenco-utenze', '03_fatture', '04_analisi', '05_presentazione', '06_atti-incarico', '07_back-office', '08_bill-audit']
CHECK = [
    ('Documenti', 'pec_richiesta', 'PEC di richiesta documenti inviata'), ('Documenti', 'elenco_pod', 'Elenco utenze (POD) ricevuto'),
    ('Documenti', 'fatture', 'Fatture ultimi 12 mesi ricevute'), ('Documenti', 'storico', 'Storico consumi ricevuto'),
    ('Documenti', 'contratto', 'Estremi del contratto in corso (fornitore, CIG, scadenza)'), ('Documenti', 'referente', 'Referente interno per le utenze'),
    ('Analisi', 'import', 'Utenze importate in VinS e controllate'), ('Analisi', 'analisi_rz', 'Analisi consegnata al back office Realized'),
    ('Analisi', 'anomalie', 'Anomalie e risparmio stimato ricevuti'), ('Presentazione', 'incontro', 'Incontro di presentazione con tecnico e ragioneria'),
    ('Atto', 'bozza_atto', 'Bozza di incarico/determina consegnata'), ('Atto', 'atto', 'Atto adottato (numero e data)'),
    ('Avvio', 'attivazione', 'Servizio avviato / passaggio al back office'), ('Avvio', 'audit1', 'Primo Bill Audit semestrale fissato'),
]
CAMPI = {'pod': r'\bpod\b|punto di prelievo|it0', 'indirizzo': r'indirizz|ubicaz|via\b|luogo', 'uso': r'\buso\b|destinaz|tipolog|descriz', 'potenza': r'potenza|kw\b',
         'tensione': r'tension', 'iva': r'\biva\b|aliquot', 'kwh': r'kwh|consum|energia annua', 'fornitore': r'fornitor|venditor|trader', 'tariffa': r'tariff|opzione'}

def _p(ipa): return os.path.join(PR, re.sub(r'[^A-Za-z0-9_]', '', ipa) + '.json')
def leggi(ipa):
    try: return json.load(open(_p(ipa)))
    except Exception: return None
def scrivi(ipa, d): os.makedirs(PR, exist_ok=True); json.dump(d, open(_p(ipa), 'w'), ensure_ascii=False, indent=1)

def crea(ipa):
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}; c = R[ipa]
    d = leggi(ipa) or {'ipa': ipa, 'comune': c['nome'], 'provincia': c['provincia'], 'creata': datetime.date.today().isoformat(), 'check': {}, 'utenze': [], 'controlli': []}
    d['lista'] = [{'gruppo': g, 'codice': k, 'voce': v} for g, k, v in CHECK]
    if os.path.isdir(os.path.dirname(CRUCIAL)):
        base = os.path.join(CRUCIAL, c['provincia'], c['nome'], 'pratica')
        for s in SOTTO: os.makedirs(os.path.join(base, s), exist_ok=True)
        d['cartella'] = base
    else: d['avviso'] = 'Cartella iCloud Drive/Realized non trovata: cartelle da creare appena disponibile'
    scrivi(ipa, d); return d

def salva_check(ipa, codice, fatto, nota=''):
    d = leggi(ipa) or crea(ipa); d['check'][codice] = {'fatto': bool(fatto), 'data': datetime.date.today().isoformat(), 'nota': nota}; scrivi(ipa, d); return d

def _num(x):
    try: return float(str(x).replace('.', '').replace(',', '.')) if re.search(r'\d,\d', str(x)) else float(x)
    except Exception: return None

def importa(ipa, nome, dati):
    d = leggi(ipa) or crea(ipa); righe = []
    if nome.lower().endswith(('.xlsx', '.xlsm')):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(dati), read_only=True, data_only=True)
        righe = [[str(v) if v is not None else '' for v in r] for r in wb.active.iter_rows(values_only=True)]
    else:
        t = dati.decode('utf-8', 'ignore'); sep = ';' if t.count(';') > t.count(',') else ','
        righe = list(csv.reader(io.StringIO(t), delimiter=sep))
    if not righe: return {'errore': 'file vuoto'}
    # riga di intestazione = la prima che contiene «pod»
    hi = next((i for i, r in enumerate(righe[:20]) if any(re.search(CAMPI['pod'], x, re.I) for x in r)), 0)
    h = righe[hi]; mappa = {}
    for k, rx in CAMPI.items():
        j = next((i for i, x in enumerate(h) if re.search(rx, x, re.I) and i not in mappa.values()), None)
        if j is not None: mappa[k] = j
    ut = []
    for r in righe[hi + 1:]:
        g = lambda k: r[mappa[k]].strip() if k in mappa and mappa[k] < len(r) else ''
        pod = re.sub(r'\s', '', g('pod')).upper()
        if not pod: continue
        ut.append({'pod': pod, 'indirizzo': g('indirizzo'), 'uso': g('uso'), 'potenza': _num(g('potenza')), 'tensione': g('tensione'), 'iva': g('iva'),
                   'kwh': _num(g('kwh')), 'fornitore': g('fornitore'), 'tariffa': g('tariffa')})
    # controlli automatici
    ctr = []; visti = {}
    for u in ut:
        if not re.fullmatch(r'IT\d{3}E\d{8}', u['pod']): ctr.append({'pod': u['pod'], 'tipo': 'Formato POD', 'testo': 'non nel formato ITxxxExxxxxxxx'})
        if u['pod'] in visti: ctr.append({'pod': u['pod'], 'tipo': 'POD doppio', 'testo': 'presente più volte nell’elenco'})
        visti[u['pod']] = 1
        if u['potenza'] and u['kwh'] is not None and u['potenza'] >= 6 and u['kwh'] < u['potenza'] * 300:
            ctr.append({'pod': u['pod'], 'tipo': 'Potenza alta', 'testo': f"{u['potenza']} kW per {u['kwh']:.0f} kWh/anno: possibile potenza sovradimensionata"})
        if u['kwh'] == 0: ctr.append({'pod': u['pod'], 'tipo': 'Utenza senza consumi', 'testo': 'possibile POD inattivo che paga quote fisse'})
        if '10' in (u['iva'] or '') and re.search(r'uffic|municip|sede|scuol', u['uso'] or '', re.I):
            ctr.append({'pod': u['pod'], 'tipo': 'IVA da verificare', 'testo': f"IVA {u['iva']} con uso «{u['uso']}»"})
    d['utenze'] = ut; d['controlli'] = ctr; d['importato'] = {'file': nome, 'data': datetime.date.today().isoformat(), 'colonne': {k: h[v] for k, v in mappa.items()}}
    d['check']['import'] = {'fatto': True, 'data': datetime.date.today().isoformat(), 'nota': f'{len(ut)} utenze da {nome}'}
    if d.get('cartella'):
        try: open(os.path.join(d['cartella'], '02_elenco-utenze', nome), 'wb').write(dati)
        except Exception: pass
    scrivi(ipa, d); return d
