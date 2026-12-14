"""VinS Realized · Pagamenti e contratti per energia elettrica dei Comuni della Campania, da fonti pubbliche.
1) SIOPE: pagamenti mese per mese, codice 1.03.02.05.004 «Energia elettrica», 2023 → ultimo mese pubblicato 2026.
2) ANAC: CIG e SmartCIG 2023–2025 dei Comuni con oggetto/CPV sull'energia elettrica (fornitura, Consip, illuminazione),
   con fornitore dagli «aggiudicatari», importo, procedura, durata e scadenza stimata.
Legge i file grandi dal disco Crucial X9 e scrive: dati/energia-comuni.json (per VinS) e un riepilogo per Comune sul Crucial.
Uso: python3 analisi_energia.py <cartella-base-crucial> [elenco.json per il riepilogo per Comune]"""
import csv, io, json, os, re, sys, zipfile, glob, datetime, collections
csv.field_size_limit(10**9)
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
BASE = sys.argv[1]; F = os.path.join(BASE, 'fonti')
R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
# ENERGIA_PROV=PZ,MT → elabora solo quelle province e AGGIUNGE i risultati a energia-comuni.json (le altre regioni restano intatte)
SOLO = [x for x in os.environ.get('ENERGIA_PROV', '').split(',') if x]
if SOLO: R = [c for c in R if c['provincia'] in SOLO]
COM = os.environ.get('ENERGIA_COMUNE', '')      # ricalcola UN solo Comune (contratti già noti + nuovi CIG)
if COM: R = [c for c in R if c['ipa'] == COM]; SOLO = ['_singolo']
CF = {c['cf']: c for c in R}
OGG = re.compile(r'energia elettrica|fornitura di energia|fornitura energia|elettric|illuminazione pubblica|pubblica illuminazione|\bpod\b|utenze', re.I)
NO = re.compile(r'impianto elettrico|lavori|manutenzione|riparazion|cabin[ae]|colonnin|fotovoltaic|materiale elettrico|elettricista|veicol|bici', re.I)
out = collections.defaultdict(lambda: {'siope': {}, 'contratti': []})
if COM:
    out[COM]['contratti'] = list((json.load(open(os.path.join(DATI, 'energia-comuni.json')))['comuni'].get(COM) or {}).get('contratti', []))

# ---------- 1. SIOPE mese per mese
z = zipfile.ZipFile(os.path.join(F, 'siope', 'SIOPE_ANAGRAFICHE.zip'))
ente = {}
for r in csv.reader(io.TextIOWrapper(z.open([n for n in z.namelist() if n.startswith('ANAG_ENTI_SIOPE')][0]), 'latin-1')):
    if r[3] in CF: ente[r[0]] = CF[r[3]]['ipa']
ultimo = ''
_per_anno = {}                                         # v1.34.0 (30/11): un solo file per anno; le copie di conflitto iCloud («… 2.zip») si ignorano
for p in sorted(glob.glob(os.path.join(F, 'siope', 'SIOPE_USCITE.*.zip'))):
    m_ = re.match(r'SIOPE_USCITE\.(\d{4})\.zip$', os.path.basename(p))
    if m_: _per_anno[m_.group(1)] = p
for p in [_per_anno[a_] for a_ in sorted(_per_anno)]:
    zz = zipfile.ZipFile(p)
    for r in csv.reader(io.TextIOWrapper(zz.open(zz.namelist()[0]), 'latin-1')):
        if r[3] == '1.03.02.05.004' and r[0] in ente:
            s = out[ente[r[0]]]['siope'].setdefault(r[1], {}); s[r[2]] = s.get(r[2], 0) + int(r[4]) / 100
            ultimo = max(ultimo, r[1] + '-' + r[2])
print('SIOPE fino a', ultimo)

# ---------- 2. ANAC: aggiudicatari (fornitore per CIG)
forn = {}
pa = os.path.join(F, 'anac', 'aggiudicatari_csv.zip')
cig_utili = set()
def leggi_cig(nome):
    zz = zipfile.ZipFile(nome)
    for r in csv.DictReader(io.TextIOWrapper(zz.open(zz.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';'):
        c = CF.get((r.get('cf_amministrazione_appaltante') or '').strip())
        if not c: continue
        testo = ' '.join([r.get('oggetto_gara') or '', r.get('oggetto_lotto') or '', r.get('descrizione_cpv') or ''])
        cpv = (r.get('cod_cpv') or '')
        luce = re.search(r'servizio luce|illuminazione pubblica|pubblica illuminazione|impianti di illuminazione|project financing|finanza di progetto|partenariato pubblico', testo, re.I)
        if not (cpv.startswith('0931') or cpv.startswith('6531') or cpv.startswith('502321') or luce or (OGG.search(testo) and not NO.search(testo))): continue
        cat = 'Fornitura energia elettrica' if (cpv.startswith('0931') or re.search(r'fornitura (di )?energia|energia elettrica', testo, re.I)) and not luce else ('Illuminazione pubblica / servizio luce' if luce or cpv.startswith('502321') else 'Altro energia')
        durata = r.get('DURATA_PREVISTA') or r.get('durata_prevista') or ''
        data = (r.get('data_pubblicazione') or r.get('data_comunicazione') or '')[:10]
        try: scad = (datetime.date.fromisoformat(data) + datetime.timedelta(days=int(float(durata)))).isoformat() if data and durata else ''
        except Exception: scad = ''
        mod = ' '.join([r.get('modalita_realizzazione') or '', r.get('tipo_scelta_contraente') or '', r.get('MODALITA_REALIZZAZIONE') or ''])
        out[c['ipa']]['contratti'].append({
            'categoria': cat, 'cig': r.get('cig') or r.get('CIG'), 'tipo': 'SmartCIG' if 'smartcig' in nome else 'CIG', 'oggetto': (r.get('oggetto_lotto') or r.get('oggetto_gara') or r.get('oggetto') or '')[:220],
            'importo': r.get('importo_lotto') or r.get('importo_complessivo_gara') or r.get('importo') or '', 'data': data, 'durataGiorni': durata, 'scadenzaStimata': scad,
            'cpv': cpv + ' ' + (r.get('descrizione_cpv') or ''), 'procedura': (r.get('tipo_scelta_contraente') or r.get('DESCRIZIONE_SCELTA_CONTRAENTE') or '')[:120],
            'accordoQuadro': r.get('cig_accordo_quadro') or '', 'consip': bool(r.get('cig_accordo_quadro')) or bool(re.search(r'consip|convenzione', testo + mod, re.I)),
            'stato': r.get('stato') or '', 'esito': r.get('ESITO') or '', 'centroCosto': r.get('denominazione_centro_costo') or '', 'fornitore': ''})
        cig_utili.add(r.get('cig') or r.get('CIG'))
for nome in sorted(glob.glob(os.path.join(F, 'anac', '*cig_csv_20*.zip')) + glob.glob(os.path.join(F, 'anac', '*', '*cig_csv_20*.zip'))):
    try: leggi_cig(nome)
    except Exception as e: print('salto', os.path.basename(nome), e)
for pa in [pa] + glob.glob(os.path.join(F, 'anac', '*', 'aggiudicatari_csv.zip')):
  if os.path.exists(pa):
    zz = zipfile.ZipFile(pa)
    for r in csv.DictReader(io.TextIOWrapper(zz.open(zz.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';'):
        if r.get('cig') in cig_utili: forn.setdefault(r['cig'], set()).add((r.get('denominazione') or r.get('ragione_sociale') or '').strip())
for v in out.values():
    v['contratti'] = list({c['cig']: c for c in v['contratti']}.values())      # stesso CIG: vale il più recente (v2.15.3: sempre, ANAC ripubblica gli stessi smartCIG ogni mese)
    for c in v['contratti']: c['fornitore'] = ', '.join(sorted(x for x in forn.get(c['cig'], []) if x)) or c.get('fornitore', '')
    v['contratti'].sort(key=lambda c: c['data'], reverse=True)

# ---------- 3. Note «qualcosa non torna» e sintesi
oggi = datetime.date.today().isoformat()
for ipa, v in out.items():
    n = []; s = v['siope']
    anni = {a: round(sum(m.values()), 2) for a, m in s.items()}
    v['totali'] = anni; v['ultimoMese'] = max([a + '-' + max(m) for a, m in s.items() if m] or [''])
    for a, m in s.items():
        if a < ultimo[:4]:
            mancanti = [f'{i:02d}' for i in range(1, 13) if f'{i:02d}' not in m]
            if len(mancanti) >= 3: n.append(f'ℹ {a}: nessun pagamento per energia in {len(mancanti)} mesi ({", ".join(mancanti)}) → pagamenti cumulati o arretrati.')
    el = [c for c in v['contratti'] if c.get('categoria') == 'Fornitura energia elettrica']
    lu = [c for c in v['contratti'] if c.get('categoria', '').startswith('Illuminazione')]
    if lu: n.append(f'💡 {len(lu)} contratti su illuminazione pubblica / servizio luce: verificare se l’energia è inclusa in un canone pluriennale.')
    forn_ult = next((c['fornitore'] for c in el if c['fornitore']), '')
    v['fornitoreUltimo'] = forn_ult; v['consip'] = any(c['consip'] for c in el); v['nContrattiEE'] = len(el); v['nLuce'] = len(lu)
    if not el: n.append('ℹ Nessun CIG/SmartCIG 2023–2025 sull’energia elettrica: possibile contratto più vecchio, proroga, o acquisto tramite altra stazione appaltante (es. unione, CUC).')
    scad = sorted(c['scadenzaStimata'] for c in el if c['scadenzaStimata'])
    if scad: v['prossimaScadenza'] = next((x for x in scad if x >= oggi), scad[-1]); n.append(f'📅 Scadenza stimata dell’ultimo contratto sull’energia: {v["prossimaScadenza"]} (data pubblicazione + durata prevista; da verificare).')
    if any(c['consip'] for c in el): n.append('🏛 Risulta almeno un’adesione a convenzione/accordo quadro (Consip o centrale di committenza).')
    v['note'] = n
risultato = {'creato': datetime.datetime.now().isoformat(timespec='minutes'), 'siopeFinoA': ultimo, 'anac': 'CIG e SmartCIG 2023–2025 + aggiudicatari',
           'link': {'siope': 'https://www.siope.it/Siope/', 'anac': 'https://dati.anticorruzione.it/opendata/dataset'}, 'comuni': dict(out)}
if SOLO:
    prima = json.load(open(os.path.join(DATI, 'energia-comuni.json')))
    risultato = {**prima, 'comuni': {**prima['comuni'], **out}, 'siopeFinoA': max(prima.get('siopeFinoA', ''), ultimo)}
json.dump(risultato, open(os.path.join(DATI, 'energia-comuni.json'), 'w'), ensure_ascii=False, indent=1)
print(len(out), 'Comuni con dati ·', sum(len(v['contratti']) for v in out.values()), 'contratti')

# ---------- 4. Riepilogo per Comune sul Crucial (per l'elenco richiesto)
if len(sys.argv) > 2:
    import openpyxl
    for c in json.load(open(sys.argv[2])):
        e = next(x for x in R if x['ipa'] == c['ipa']); v = out.get(e['ipa'], {'siope': {}, 'contratti': [], 'note': [], 'totali': {}})
        cart = os.path.join(BASE, 'comuni', e['provincia'], e['nome'], 'energia'); os.makedirs(cart, exist_ok=True)
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'SIOPE mensile'
        ws.append(['Anno'] + [f'{i:02d}' for i in range(1, 13)] + ['Totale'])
        for a in sorted(v['siope']): ws.append([a] + [round(v['siope'][a].get(f'{i:02d}', 0), 2) for i in range(1, 13)] + [round(sum(v['siope'][a].values()), 2)])
        w2 = wb.create_sheet('Contratti ANAC'); k = ['data', 'tipo', 'cig', 'oggetto', 'importo', 'fornitore', 'consip', 'accordoQuadro', 'procedura', 'durataGiorni', 'scadenzaStimata', 'cpv', 'stato', 'esito', 'centroCosto']
        w2.append(k); [w2.append([str(x.get(j, '')) for j in k]) for x in v['contratti']]
        w3 = wb.create_sheet('Note e fonti'); [w3.append([x]) for x in v.get('note', [])]
        w3.append(['Fonti: SIOPE https://www.siope.it/Siope/ (fino a ' + ultimo + ') · ANAC https://dati.anticorruzione.it/opendata/dataset · elaborazione ' + oggi])
        wb.save(os.path.join(cart, f'{oggi}_energia_{e["nome"].replace(" ", "-")}.xlsx'))
        json.dump(v, open(os.path.join(cart, 'energia.json'), 'w'), ensure_ascii=False, indent=1)
        print(e['nome'], '·', v.get('totali'), '·', len(v['contratti']), 'contratti')
