"""VinS Realized · OPERE dei Comuni (21/11/2026): progetti e lavori pubblici con stato, importo e finanziamento, da fonti strutturate.
Fonti: OpenCUP (zip «Sud», tutti i progetti del Comune) e ANAC CIG/SmartCIG (appalti di LAVORI, file ridotti ai Comuni per regione, con l'aggiudicatario).
Regola scelta da Vincenzo: SOLO opere sopra 50.000 € + TUTTE quelle su energia e illuminazione (qualunque importo).
Scrive dati/opere-comuni.json {codice fiscale: [opere]}; ogni opera ha fonte, id (CUP/CIG), titolo, importo, stato, anno/data, finanziamento o aggiudicatario, flag energia.
Uso: python3 opere_comuni.py [--solo-anac] [--solo-opencup]"""
import csv, io, json, os, re, sys, glob, zipfile, datetime
csv.field_size_limit(10**9)
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OGGI = datetime.date.today().isoformat(); SOGLIA = 50000
IC = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized'))
P = os.path.dirname(QUI)
CF = {c['cf'].zfill(11): c['ipa'] for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
ENERGIA = re.compile(r'illuminazion|pubblica illum|\bled\b|efficientament|efficienza energetic|fotovoltaic|comunit[aà] energetic|energia|elettric|relamping|risparmio energetic|impianto termico|riscaldament|pannelli solari|colonnin|punti luce|lampion|cabina', re.I)
NATURA_OK = re.compile(r'LAVORI', re.I)
def num(x):
    try: return float(str(x).replace(',', '.')) if x not in (None, '') else 0.0
    except Exception: return 0.0
out = {}
def aggiungi(cf, o): out.setdefault(cf, []).append(o)

def da_opencup():
    z = sorted(glob.glob(os.path.join(IC, 'fonti', 'opencup', '*OpendataCsvSud.zip')))[-1]; n = 0; tenute = 0
    zf = zipfile.ZipFile(z)
    for nome in zf.namelist():
        print('OpenCUP', nome, flush=True)
        f = io.TextIOWrapper(zf.open(nome), 'utf-8', errors='ignore'); h = [x.strip().strip('"').upper() for x in f.readline().split(';')]
        for r in csv.reader(f, delimiter=';'):
            n += 1
            if len(r) < 20: continue
            d = dict(zip(h, r)); cf = (d.get('PIVA_CODFISCALE_SOG_TITOLARE') or '').strip().zfill(11)
            if cf not in CF: continue
            nat = d.get('NATURA_INTERVENTO', '')
            if 'INCENTIVI' in nat or 'CAPITALE' in nat: continue                 # non sono opere del Comune
            testo = ' '.join([d.get('DESCRIZIONE_SINTETICA_CUP', ''), d.get('DESCRIZIONE_INTERVENTO', ''), d.get('SOTTOSETTORE_INTERVENTO', ''), d.get('CATEGORIA_INTERVENTO', '')])
            en = bool(ENERGIA.search(testo)); costo = num(d.get('COSTO_PROGETTO'))
            if not (en or (NATURA_OK.search(nat) and costo >= SOGLIA)): continue
            tenute += 1
            aggiungi(cf, {'fonte': 'OpenCUP', 'id': d.get('CUP', ''), 'titolo': (d.get('DESCRIZIONE_SINTETICA_CUP') or testo)[:220], 'importo': costo, 'finanziamento': num(d.get('FINANZIAMENTO_PROGETTO')),
                          'anno': d.get('ANNO_DECISIONE', ''), 'stato': d.get('STATO_PROGETTO', ''), 'natura': nat[:60], 'settore': d.get('SETTORE_INTERVENTO', '')[:50], 'chiusura': (d.get('DATA_CHIUSURA_REVOCA') or '')[:10], 'energia': en})
    print('OpenCUP:', n, 'righe lette ·', tenute, 'opere tenute', flush=True)

def da_anac():
    cartelle = []
    for r in ('campania', 'basilicata', 'molise', 'calabria', 'puglia', 'lazio', 'abruzzo', 'umbria', 'marche', 'toscana', 'emilia', 'piemonte', 'valledaosta', 'lombardia', 'trentino', 'veneto', 'friuli', 'liguria', 'sicilia', 'sardegna', 'nordisole'):
        for c in (os.path.join(IC, 'fonti', 'anac', r), os.path.join(P, 'fonti-ufficiali', f'_lavoro-{r}', 'fonti', 'anac')):
            if os.path.isdir(c) and glob.glob(os.path.join(c, 'cig_csv_*.zip')): cartelle.append((r, c)); break
    tot = 0; visti = set(); agg = {}
    for r, c in cartelle:
        pa = os.path.join(c, 'aggiudicatari_csv.zip')
        if os.path.exists(pa):
            zz = zipfile.ZipFile(pa)
            for x in csv.DictReader(io.TextIOWrapper(zz.open(zz.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';'):
                agg.setdefault(x.get('cig'), set()).add((x.get('denominazione') or x.get('ragione_sociale') or '').strip())
        for fz in sorted(glob.glob(os.path.join(c, '*cig_csv_20*.zip'))):
            try: zz = zipfile.ZipFile(fz)
            except Exception as e: print('salto', fz, e); continue
            for x in csv.DictReader(io.TextIOWrapper(zz.open(zz.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';'):
                cf = (x.get('cf_amministrazione_appaltante') or '').strip().zfill(11)
                if cf not in CF or (x.get('oggetto_principale_contratto') or '').upper() != 'LAVORI' or x.get('cig') in visti: continue
                imp = num(x.get('importo_lotto')) or num(x.get('importo_complessivo_gara')); testo = ' '.join([x.get('oggetto_gara') or '', x.get('oggetto_lotto') or '', x.get('descrizione_cpv') or ''])
                en = bool(ENERGIA.search(testo))
                if not (en or imp >= SOGLIA): continue
                visti.add(x.get('cig')); tot += 1
                aggiungi(cf, {'fonte': 'ANAC', 'id': x.get('cig', ''), 'titolo': (x.get('oggetto_lotto') or x.get('oggetto_gara') or '')[:220], 'importo': imp, 'data': (x.get('data_pubblicazione') or '')[:10], 'stato': x.get('stato', ''),
                              'procedura': (x.get('tipo_scelta_contraente') or '')[:60], 'cpv': (x.get('cod_cpv') or '')[:12], 'centroCosto': x.get('denominazione_centro_costo', '')[:60], 'cigAccordo': x.get('cig_accordo_quadro', ''), '_agg': x.get('cig'), 'energia': en})
    for lst in out.values():                      # aggiudicatario dai file «aggiudicatari»
        for o in lst:
            if o.get('_agg'): o['aggiudicatario'] = ', '.join(sorted(a for a in agg.get(o.pop('_agg'), []) if a))
    print('ANAC lavori:', tot, 'opere tenute da', [r for r, _ in cartelle], flush=True)

PARZIALE = '--solo-anac' in sys.argv or '--solo-opencup' in sys.argv
if PARZIALE and os.path.exists(os.path.join(DATI, 'opere-comuni.json')):      # un solo pezzo: si tiene l'altro già estratto
    _vecchio = json.load(open(os.path.join(DATI, 'opere-comuni.json')))['comuni']; _tieni = 'OpenCUP' if '--solo-anac' in sys.argv else 'ANAC'
    for _cf, _l in _vecchio.items():
        for _o in _l:
            if _o['fonte'] == _tieni: aggiungi(_cf, _o)
if '--solo-anac' not in sys.argv: da_opencup()
if '--solo-opencup' not in sys.argv: da_anac()
for cf in out: out[cf].sort(key=lambda o: -(o.get('importo') or 0))
json.dump({'letto': OGGI, 'soglia': SOGLIA, 'fonti': 'OpenCUP (zip Sud, novembre 2026) · ANAC CIG/SmartCIG 2023–2026 (lavori)', 'regola': 'opere > 50.000 € + tutte quelle su energia e illuminazione', 'comuni': out},
          open(os.path.join(DATI, 'opere-comuni.json'), 'w'), ensure_ascii=False)
print(len(out), 'Comuni con opere ·', sum(len(v) for v in out.values()), 'opere ·', sum(1 for v in out.values() for o in v if o['energia']), 'su energia/illuminazione')
