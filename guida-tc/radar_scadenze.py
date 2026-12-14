"""Radar scadenze contratti energia dei Comuni (v1.80.0, 07/12/2026).

Decisioni di Vincenzo (07/12/2026): tutta la Campania; dentro il Radar 9905; primo contatto 6 mesi prima
della scadenza; colonne data sottoscrizione e data scadenza; elettrica + gas + illuminazione; assegnazione
per dimensione del Comune; lista settimanale dentro VinS.

Fonte: CIG e SmartCIG ANAC 2023–2025 (fonti-locali/anac/campania). Nessun dato viene inventato:
- data sottoscrizione = DATA_ULTIMO_PERFEZIONAMENTO (contratto perfezionato), altrimenti data di pubblicazione/comunicazione (marcata «stimata»);
- data scadenza = sottoscrizione + DURATA_PREVISTA. ANAC usa unità diverse: ≤10 → anni, ≤72 → mesi, oltre → giorni (unità dedotta, marcata).
- senza durata la scadenza resta vuota (livello D: da leggere sull'atto).
Livelli: A = letta sull'atto (si aggiunge a mano), B = perfezionamento + durata ANAC, C = pubblicazione + durata ANAC, D = senza durata.
Uso: python3 radar_scadenze.py   → dati/radar-scadenze.json
"""
import os, re, io, csv, json, glob, zipfile, datetime

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
FONTI = os.path.join(QUI, '..', 'fonti-locali', 'anac')   # v1.80.2: tutte le regioni (cartelle per regione, «storico» escluso)
OGGI = datetime.date.today()
PROV = {'NA', 'SA', 'CE', 'AV', 'BN'}

R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
CF = {c['cf']: c for c in R if c.get('cf')}

LUCE = re.compile(r'servizio luce|illuminazione pubblica|pubblica illuminazione|impianti di illuminazione', re.I)
GAS = re.compile(r'gas naturale|fornitura (di )?gas\b|metano|\bgas\b', re.I)
ELE = re.compile(r'energia elettrica|fornitura (di )?energia', re.I)
NO = re.compile(r'lavori|riparazion|cabin[ae]|colonnin|fotovoltaic|materiale elettrico|elettricista|veicol|bici|bombol|caldai|impianto termico|impianto elettrico|progettazion|direzione lavori|collaud|coordinamento|sicurezza|verifica|incarico|tecnic|realizzazione|installazione|adeguamento|gasolio|solare|interventi|intervento|riqualificazion|efficientament|relamping|acquisto impiant|messa a norma|ristrutturazion|raee|ingombranti|spazzamento|rifiuti', re.I)


def categoria(testo, cpv):
    if NO.search(testo): return ''
    if cpv.startswith('502321') or LUCE.search(testo): return 'illuminazione'
    if cpv.startswith('09123') or cpv.startswith('6521') or (GAS.search(testo) and not ELE.search(testo)): return 'gas'
    if cpv.startswith('0931') or cpv.startswith('6531') or ELE.search(testo): return 'elettrica'
    return ''


ANNI = re.compile(r'annual|biennal|triennal|quadriennal|quinquennal|anni|anno', re.I)
def durata_giorni(v, testo):
    """ANAC non dice l'unità: di norma giorni; ≤10 con «anni/biennale…» nell'oggetto = anni (unità dedotta)."""
    try: d = float(v)
    except Exception: return None, ''
    if d <= 0: return None, ''
    if d <= 10 and ANNI.search(testo): return int(d * 365), 'anni (dedotta)'
    if d < 30: return None, 'incerta'
    return int(d), 'giorni'


def dimensione(c):
    a = c.get('abitanti') or 0
    try: a = int(a)
    except Exception: a = 0
    return 'G' if a > 30000 else ('M' if a >= 5000 else ('P' if a else '?')), a


# v1.80.3: atto dell'albo che cita il CIG (dati/atti-albo/<ipa>.json)
ATTI = {}
for f in glob.glob(os.path.join(DATI, 'atti-albo', '*.json')):
    try: d = json.load(open(f))
    except Exception: continue
    for a in d.get('atti', []):
        for g in a.get('cig') or []:
            ATTI.setdefault(g.upper(), {'data': a.get('data_iso'), 'numero': a.get('numero'), 'oggetto': (a.get('oggetto') or '')[:200], 'elenco': a.get('url_elenco'), 'fonte': a.get('fonte')})
# v1.81.0: convenzioni madre (Consip, So.Re.Sa. e altre centrali) da dati/cig-madri.json
try: MADRI = json.load(open(os.path.join(DATI, 'cig-madri.json')))['madri']
except Exception: MADRI = {}
MESI_FORNITURA = 12   # v1.87.0 [VERIFICATO 07/12/2026 su determine ARERA 26/DAGR/2022 e 55/DAGR/2025]: nelle convenzioni Consip la PA sceglie 12 mesi (variabile o fisso), 18 mesi (fisso) o 24 mesi (variabile, edizioni recenti); 12 resta lo standard se l'oggetto non dice altro
MESI_RX = re.compile(r'(\d{1,2}|DODICI|DICIOTTO|VENTIQUATTRO|TRENTASEI)\s*(?:\(\w+\)\s*)?MESI', re.I)
MESI_N = {'DODICI': 12, 'DICIOTTO': 18, 'VENTIQUATTRO': 24, 'TRENTASEI': 36}
def mesi_oggetto(o):
    m = MESI_RX.search(o or '')
    if not m: return None
    g = m.group(1); n = int(g) if g.isdigit() else MESI_N[g.upper()]
    return n if 6 <= n <= 36 else None
# durata standard del contratto di fornitura nelle convenzioni energia (alcune edizioni prevedono anche 18 mesi)
voci = []
for nome in sorted(glob.glob(os.path.join(FONTI, '*', '*cig_csv_20*.zip'))):
    reg = os.path.basename(os.path.dirname(nome))
    if reg == 'storico': continue
    z = zipfile.ZipFile(nome); smart = 'smartcig' in os.path.basename(nome)
    for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';'):
        c = CF.get((r.get('cf_amministrazione_appaltante') or '').strip())
        if not c or r.get('DATA_CANCELLAZIONE'): continue
        testo = ' '.join([r.get('oggetto_gara') or '', r.get('oggetto_lotto') or '', r.get('descrizione_cpv') or ''])
        cpv = r.get('cod_cpv') or ''
        cat = categoria(testo, cpv)
        if not cat: continue
        perf = (r.get('DATA_ULTIMO_PERFEZIONAMENTO') or '')[:10]
        pubb = (r.get('data_pubblicazione') or r.get('data_comunicazione') or '')[:10]
        sott = perf or pubb
        gg, unita = durata_giorni(r.get('DURATA_PREVISTA'), testo)
        scad = ''
        if sott and gg:
            try: scad = (datetime.date.fromisoformat(sott) + datetime.timedelta(days=gg)).isoformat()
            except Exception: scad = ''
        livello = 'D' if not scad else ('B' if perf else 'C')
        dim, ab = dimensione(c)
        voci.append({
            'ipa': c['ipa'], 'comune': c.get('nome') or c.get('denominazione'), 'provincia': c['provincia'], 'regione': c.get('regione') or reg.capitalize(), 'abitanti': ab, 'dimensione': dim,
            'categoria': cat, 'cig': r.get('cig'), 'tipo': 'SmartCIG' if smart else 'CIG',
            'oggetto': (r.get('oggetto_lotto') or r.get('oggetto_gara') or '')[:220],
            'importo': r.get('importo_lotto') or r.get('importo_complessivo_gara') or '',
            'procedura': r.get('tipo_scelta_contraente') or '', 'accordoQuadro': r.get('cig_accordo_quadro') or '',
            'dataSottoscrizione': sott, 'sottoscrizioneStimata': not perf,
            'durata': r.get('DURATA_PREVISTA') or '', 'unitaDurata': unita, 'dataScadenza': scad, 'livello': livello,
            'linkAnac': 'https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=' + (r.get('cig') or ''),
            'atto': ATTI.get((r.get('cig') or '').upper()), 'linkAtto': '/atto_cig?cig=' + (r.get('cig') or '')})

# v2.15.3: stesso Comune e stesso CIG una volta sola (ANAC ripubblica gli stessi smartCIG ogni mese; annuali e mensili si sovrappongono).
# I file sono in ordine di nome, quindi vale la riga dell'ultimo file letto (la più aggiornata).
voci = list({(v['ipa'], (v['cig'] or '').upper()): v for v in voci}.values())
# v1.81.0: scadenza stimata dalla convenzione madre (livello C, «convenzione»)
for v in voci:
    m = MADRI.get(v['accordoQuadro']) if v['accordoQuadro'] else None
    if m:
        v['convenzione'] = {'cig': v['accordoQuadro'], 'centrale': m.get('denominazione_amministrazione_appaltante'), 'gara': (m.get('oggetto_gara') or '')[:200], 'lotto': (m.get('oggetto_lotto') or '')[:120], 'perfezionata': m.get('DATA_ULTIMO_PERFEZIONAMENTO') or m.get('data_pubblicazione')}
    if v['dataScadenza'] or not m or v['categoria'] == 'illuminazione' or not v['dataSottoscrizione']: continue
    d = datetime.date.fromisoformat(v['dataSottoscrizione']); mo = mesi_oggetto(v['oggetto'])
    mm = d.month - 1 + (mo or MESI_FORNITURA); v['dataScadenza'] = datetime.date(d.year + mm // 12, mm % 12 + 1, min(d.day, 28)).isoformat()
    v['livello'] = 'C'; v['unitaDurata'] = 'mesi (convenzione, durata scritta nell\'oggetto)' if mo else 'mesi (convenzione, standard: possibili anche 18 o 24)'; v['durata'] = str(mo or MESI_FORNITURA)

# v1.88.0 [VERIFICATO 07/12/2026] durate delle convenzioni Consip del gas:
# - Gas Naturale 15 bis e 16: unica opzione «prezzo variabile 12 mesi» (Prefettura di Campobasso, adesione GN16 lotto 8; ARERA 48/DAGR/2025 per GN15 bis)
# - Gas Naturale 17 e successive (ID 2958): 12 o 24 mesi a prezzo variabile; i PdR attivati nel 1° trimestre scadono il 31 marzo dell'anno dopo (o di due anni dopo)
#   (determina a contrarre Consip ID 2958, v1.9 del 12/11/2025)
for v in voci:
    c = v.get('convenzione')
    if not c or v['categoria'] != 'gas' or v['livello'] != 'C' or 'oggetto' in (v['unitaDurata'] or ''): continue
    g = (c.get('gara') or '').upper()
    if '15 BIS' in g or 'DODICI LOTTI' in g:
        v['unitaDurata'] = 'mesi (convenzione gas: unica opzione 12 mesi, verificata)'
    elif '12 LOTTI' in g or 'ID 2958' in g:
        v['unitaDurata'] = 'mesi (convenzione gas: 12 o 24 mesi a scelta; standard 12)'

# v1.82.0: livello A dalla determina letta (determine_scadenze.py): prevale su B e C
try: DET = json.load(open(os.path.join(DATI, 'scadenze-determine.json')))
except Exception: DET = {}
for v in voci:
    r = DET.get(v['cig'])
    if r and r.get('scadenza'):
        v['dataScadenza'] = r['scadenza']; v['livello'] = 'A'; v['unitaDurata'] = 'letta sulla determina'; v['durata'] = ''
        v['fraseAtto'] = r.get('frase'); v['fonteFrase'] = r.get('fonte')
        if r.get('atto'): v['urlAtto'] = r['atto']

# v1.81.1: altre stime di livello C dal testo, mai inventate
for v in voci:
    if v['dataScadenza'] or v['categoria'] == 'illuminazione' or not v['dataSottoscrizione']: continue
    o = v['oggetto'].upper()
    m = re.search(r"\b(?:ANNO|ANNUALIT[AÀ]|PERIODO)\s+(20\d\d)\b", o) or re.search(r"\b(20\d\d)\s*$", o)
    a = re.findall(r"\b(20\d\d)\b", o)
    if m or (len(set(a)) == 1 and 'ANNO' in o):
        anno = (m.group(1) if m else a[0]); v['dataScadenza'] = anno + '-12-31'; v['livello'] = 'C'; v['unitaDurata'] = "anno indicato nell'oggetto"; v['durata'] = anno; continue
    if 'ADESIONE' in v['procedura'].upper():
        d = datetime.date.fromisoformat(v['dataSottoscrizione']); mo = mesi_oggetto(v['oggetto']); mm = d.month - 1 + (mo or MESI_FORNITURA)
        v['dataScadenza'] = datetime.date(d.year + mm // 12, mm % 12 + 1, min(d.day, 28)).isoformat(); v['livello'] = 'C'; v['unitaDurata'] = 'mesi (adesione, durata scritta nell\'oggetto)' if mo else 'mesi (adesione a convenzione, standard: possibili anche 18 o 24)'; v['durata'] = str(mo or MESI_FORNITURA)

# v1.84.0 (decisione di Vincenzo 07/12/2026): le righe D che non sono contratti di fornitura restano nel radar,
# marcate e fuori dal calcolo della copertura; le salvaguardie sono un elenco a parte (Comune senza contratto = da contattare)
NON_CONTRATTO = re.compile(r'PAGAMENT|LIQUIDAZ|IMPEGNO|ATTIVAZIONE|ALLACCI|STRAORDINARI|FATTUR|CONGUAGL|ARRETRAT|DEBIT|RIMBORS|EVENT|MANIFESTAZ|FESTA|NATALE|ESTATE|VOLTURA|SPOSTAMENTO', re.I)
for v in voci:
    v['natura'] = 'contratto'
    if v['livello'] == 'A': continue   # v1.85.1: vale anche per le righe con scadenza (forniture temporanee, attivazioni…)
    if re.search(r'SALVAGUARDIA|ULTIMA ISTANZA', v['oggetto'], re.I): v['natura'] = 'salvaguardia'
    elif NON_CONTRATTO.search(v['oggetto']): v['natura'] = 'non contratto'

# v1.85.0 (decisione di Vincenzo 07/12/2026): livello «C~», stima dalla cadenza dei rinnovi. Serve a decidere quando
# chiamare, non conta nella copertura. Verificata sui contratti A/B: errore tipico 75 giorni, 43% entro 2 mesi, 64% entro 4.
import statistics
GR = {}
for v in voci:
    if v['natura'] == 'contratto' and v['categoria'] != 'illuminazione' and v['dataSottoscrizione']: GR.setdefault((v['ipa'], v['categoria']), []).append(v)
for L in GR.values():
    L.sort(key=lambda v: v['dataSottoscrizione'])
    d = [datetime.date.fromisoformat(x + '-01') for x in sorted({v['dataSottoscrizione'][:7] for v in L})]
    gaps = [(b - a).days for a, b in zip(d, d[1:]) if (b - a).days >= 150]; med = statistics.median(gaps) if len(gaps) >= 2 else None
    for i, v in enumerate(L):
        if v['livello'] != 'D': continue
        s0 = datetime.date.fromisoformat(v['dataSottoscrizione'])
        nxt = [w for w in L[i + 1:] if 150 <= (datetime.date.fromisoformat(w['dataSottoscrizione']) - s0).days <= 1100]
        if nxt: v['dataScadenza'] = nxt[0]['dataSottoscrizione']; v['unitaDurata'] = 'stima: firma del contratto successivo (CIG ' + nxt[0]['cig'] + ')'
        elif med and 180 <= med <= 1100: v['dataScadenza'] = (s0 + datetime.timedelta(days=med)).isoformat(); v['unitaDurata'] = 'stima: intervallo medio fra i rinnovi (' + str(int(med)) + ' gg)'
        else: continue
        v['livello'] = 'C~'; v['durata'] = '±2–4 mesi,'

# finestra di contatto: 6 mesi prima della scadenza
for v in voci:
    v['finestra'] = ''
    if v['dataScadenza']:
        s = datetime.date.fromisoformat(v['dataScadenza']); g = (s - OGGI).days
        v['giorniAllaScadenza'] = g
        v['primoContatto'] = (s - datetime.timedelta(days=183)).isoformat()
        v['finestra'] = 'scaduto' if g < 0 else ('entro 6 mesi' if g <= 183 else ('entro 12 mesi' if g <= 365 else 'oltre 12 mesi'))

out = {'creato': OGGI.isoformat(), 'fonte': 'ANAC CIG e SmartCIG 2023–2025, tutte le regioni', 'regole': __doc__, 'voci': voci}
json.dump(out, open(os.path.join(DATI, 'radar-scadenze.json'), 'w'), ensure_ascii=False)
import collections
print('con atto in archivio:', sum(1 for v in voci if v['atto']))
print(collections.Counter(v['regione'] for v in voci))
print(len(voci), 'contratti;', collections.Counter(v['categoria'] for v in voci), collections.Counter(v['livello'] for v in voci), collections.Counter(v['finestra'] for v in voci))
