"""VinS Realized · Verifica Consip / salvaguardia per Comune, con regole fisse e nessun modello di linguaggio (bozza 25/11/2026).
Passi: 1) contratti luce/gas dai CIG ANAC · 2) convenzione madre (dati/cig-madri.json) · 3) mesi coperti · 4) spesa SIOPE nei mesi scoperti ·
5) esercente di salvaguardia dell'area. Uscita: dati/verifica-acquisto.json con stato, prove e passaggi spiegati.
Uso: REGIONE=campania python3 verifica_acquisto.py <base-iCloud-Realized>"""
import csv, io, os, re, sys, glob, json, zipfile, datetime
import stato_acquisto as SA
import fornitori_pod as FP
csv.field_size_limit(10**9)
C = sys.argv[1]; REG = os.environ.get('REGIONE', 'campania').lower()
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); OUT = os.path.join(D, 'verifica-acquisto.json')
NOMEREG = {'emilia': 'Emilia-Romagna', 'valledaosta': 'Valle d’Aosta', 'trentino': 'Trentino-Alto Adige', 'friuli': 'Friuli-Venezia Giulia'}.get(REG, REG.capitalize())
ANAC = os.environ.get('ANAC_DIR') or REG
OGGI = datetime.date.today(); MARGINE = 3          # mesi di tolleranza per il ritardo dei pagamenti SIOPE
DUR_CONV = 12                                      # durata tipica di un ordinativo di convenzione se non indicata [IPOTESI]
CONSIP_CF = '05359681003'
CENTRALI = [(r'consip', 'Consip'), (r'so\.?re\.?sa', 'So.Re.Sa. (Campania)'), (r'intercent', 'Intercent-ER'), (r'\bstart\b|toscana', 'START Toscana'),
            (r'innovapuglia', 'InnovaPuglia'), (r'\baric\b', 'ARIC Lazio'), (r'aria s\.?p\.?a|lombardia', 'ARIA Lombardia'), (r'scr piemonte|piemonte', 'SCR Piemonte'), (r'umbria', 'Centrale Umbria')]
# Esercente di salvaguardia per area (Acquirente Unico). 2027-28: esito ufficiale del 25/11/2026. 2025-26: da fonte secondaria [DA VERIFICARE]
_A2728 = {'Liguria': 'A2A ENERGIA', 'Piemonte': 'A2A ENERGIA', 'Valle d’Aosta': 'A2A ENERGIA', 'Lombardia': 'HERA COMM', 'Trentino-Alto Adige': 'HERA COMM', 'Veneto': 'HERA COMM',
          'Emilia-Romagna': 'HERA COMM', 'Friuli-Venezia Giulia': 'HERA COMM', 'Marche': 'HERA COMM', 'Toscana': 'HERA COMM', 'Sardegna': 'HERA COMM', 'Lazio': 'HERA COMM', 'Umbria': 'HERA COMM',
          'Campania': 'HERA COMM', 'Abruzzo': 'HERA COMM', 'Puglia': 'A2A ENERGIA', 'Molise': 'A2A ENERGIA', 'Basilicata': 'A2A ENERGIA', 'Calabria': 'HERA COMM', 'Sicilia': 'HERA COMM'}
SALV = {r: [('2027-01', '2028-12', n, '', 'Acquirente Unico, esito 25/11/2026')] for r, n in _A2728.items()}
_A2526 = dict(_A2728); _A2526.update({'Liguria': 'ENEL ENERGIA', 'Piemonte': 'ENEL ENERGIA', 'Valle d’Aosta': 'ENEL ENERGIA', 'Puglia': 'ENEL ENERGIA', 'Molise': 'ENEL ENERGIA', 'Basilicata': 'ENEL ENERGIA'})
for r, n in _A2526.items(): SALV[r].insert(0, ('2025-01', '2026-12', n, '', 'Acquirente Unico, esito 25/11/2024'))
CANONE = re.compile(r'servizio luce|illuminazione pubblica|pubblica illuminazione|servizio energia|gestione calore|servizio integrato energia|multiservizio tecnologico|\bepc\b|prestazione energetica|rendimento energetico|project financing.*illumin|finanza di progetto.*(illumin|energ)', re.I)
def anni_di(ogg):
    m = re.search(r'(\d{1,2})\s*anni', ogg or '', re.I) or re.search(r'anni\s*(\d{1,2})', ogg or '', re.I)
    if m and 2 <= int(m.group(1)) <= 30: return int(m.group(1))
    m = re.search(r'(20\d{2})\s*[-/–]\s*(20\d{2})', ogg or '')
    return int(m.group(2)) - int(m.group(1)) if m and 1 <= int(m.group(2)) - int(m.group(1)) <= 30 else None
def righe(f):
    z = zipfile.ZipFile(f); return csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';')
def vettore(cpv, ogg):
    o = (ogg or '').lower()
    if re.search(r'gasolio|carburant|benzina|gpl|buoni', o): return None
    if cpv.startswith('0931') or re.search(r'energia elettric|\bee ?\d{2}\b|ee\d{2}_|\bpod\b', o): return 'luce'
    if cpv.startswith('09123') or re.search(r'gas natural|metano|fornitura (di )?gas\b|\bpdr\b', o): return 'gas'
    return None
def mesi_di(ogg):
    m = re.search(r'(?:var|fix)\s*_?(\d{2})', ogg or '', re.I) or re.search(r'(\d{1,2})\s*mesi', ogg or '', re.I)
    return int(m.group(1)) if m and 6 <= int(m.group(1)) <= 60 else None
def piu_mesi(d, n):
    y, m = int(d[:4]), int(d[5:7]) + n; y += (m - 1) // 12; m = (m - 1) % 12 + 1; return f'{y:04d}-{m:02d}'
def centrale(madre):
    if not madre: return None
    if madre.get('cf_amministrazione_appaltante', '').strip() == CONSIP_CF: return 'Consip'
    t = (madre.get('denominazione_amministrazione_appaltante') or '').lower()
    for rx, n in CENTRALI:
        if re.search(rx, t): return n
    return madre.get('denominazione_amministrazione_appaltante') or 'altra centrale'
R = [c for c in json.load(open(os.path.join(D, 'rubrica-comuni.json')))['comuni'] if (c.get('regione') or 'Campania') == NOMEREG]
CF = {c['cf']: c for c in R}
E = json.load(open(os.path.join(D, 'energia-comuni.json')))['comuni']
try: MADRI = json.load(open(os.path.join(D, 'cig-madri.json')))['madri']
except Exception: MADRI = {}
CT = {}
cart = os.path.join(C, 'fonti', 'anac', ANAC)
STO = os.path.join(C, 'fonti', 'anac', 'storico')
CANONI = {}
for f in sorted(glob.glob(os.path.join(cart, 'cig_csv_*.zip')) + glob.glob(os.path.join(cart, 'smartcig_csv_*.zip')) + glob.glob(os.path.join(STO, 'cig_csv_*.zip')) + glob.glob(os.path.join(STO, 'smartcig_csv_*.zip'))):
    smart = 'smartcig' in os.path.basename(f)
    for r in righe(f):
        cf = (r.get('cf_amministrazione_appaltante') or '').strip(); delega = ''
        if cf not in CF:
            dl = (r.get('CF_SA_DELEGANTE') or '').strip()
            if dl in CF: delega = r.get('denominazione_amministrazione_appaltante') or 'centrale delegata'; cf = dl
            else: continue
        ogg = r.get('oggetto_lotto') or r.get('oggetto_gara') or ''
        if CANONE.search(ogg) and not re.search(r'gasolio|carburant', ogg, re.I):
            q0 = (r.get('cig_accordo_quadro') or '').strip().upper()
            CANONI.setdefault(cf, {})[r['cig']] = {'cig': r['cig'], 'data': (r.get('DATA_ULTIMO_PERFEZIONAMENTO') or r.get('data_pubblicazione') or r.get('data_comunicazione') or '')[:10],
                'oggetto': ogg[:160], 'madre': q0 if len(q0) == 10 and q0 != '0000000000' else '', 'importo': r.get('importo_lotto') or '', 'durata': (r.get('DATA_ULTIMO_PERFEZIONAMENTO') and r.get('DURATA_PREVISTA') or '').strip(), 'delega': delega}
        v = vettore((r.get('cod_cpv') or '').strip(), ogg)
        if not v: continue
        data = (r.get('DATA_ULTIMO_PERFEZIONAMENTO') or r.get('data_pubblicazione') or r.get('data_comunicazione') or '')[:10]
        q = (r.get('cig_accordo_quadro') or '').strip().upper()
        CT.setdefault(cf, []).append({'delega': delega, 'cig': r['cig'], 'smart': smart, 'vettore': v, 'data': data, 'oggetto': ogg[:140], 'madre': q if len(q) == 10 and q != '0000000000' else '',
                                      'convenzione': 'DISCENDENTE' in (r.get('modalita_realizzazione') or '').upper() or bool(q and q != '0000000000'),
                                      'importo': r.get('importo_lotto') or '', 'durata': (r.get('DURATA_PREVISTA') or '').strip(), 'scelta': r.get('tipo_scelta_contraente') or r.get('tipo_fattispecie_contrattuale') or ''})
# v2.15.3: stesso CIG una volta sola per Comune (ANAC ripubblica gli stessi smartCIG ogni mese; storico, annuali e mensili si sovrappongono).
# Vale l'ultima riga letta (le righe ripetute hanno gli stessi dati).
for cf in CT: CT[cf] = list({(x['cig'] or '').upper(): x for x in CT[cf]}.values())
AGG = {}
fa = os.path.join(cart, 'aggiudicatari_csv.zip')
if os.path.exists(fa):
    for r in righe(fa): AGG.setdefault(r['cig'], r.get('denominazione', ''))
def ym(d): return d[:7] if d and len(d) >= 7 else ''
out = {}
for cf, c in CF.items():
    e = E.get(c['ipa']) or {}; S = e.get('siope') or {}; P = []; prove = []
    L = sorted((x for x in CT.get(cf, []) if x['vettore'] == 'luce' and x['data']), key=lambda x: x['data'])
    for x in L:
        m = MADRI.get(x['madre']) if x['madre'] else None; x['centrale'] = centrale(m) if m else ('convenzione (madre non trovata)' if x['convenzione'] else None)
        reg_ = x['convenzione'] and x['centrale'] not in (None, 'Consip') and not str(x['centrale']).startswith('convenzione')
        n = mesi_di(x['oggetto']) or ((24 if reg_ else DUR_CONV) if x['convenzione'] else None); x['mesi'] = n; x['stimata'] = not mesi_di(x['oggetto'])
        x['fine'] = piu_mesi(x['data'], n) if n else ''; x['fornitore'] = AGG.get(x['cig'], '')
    # attivazioni vere (non le piccole pratiche): con madre di convenzione, o affidamenti con importo ≥ 5.000 €
    att = [x for x in L if x['convenzione'] or float(x['importo'] or 0) >= 5000]
    conv = [x for x in att if x['convenzione']]
    ultimo = att[-1] if att else None
    fine = max((x['fine'] for x in att if x['fine']), default='')
    oggi = OGGI.strftime('%Y-%m')
    if conv:
        u = conv[-1]
        P.append(f"{u['data']}: ultimo contratto luce in convenzione {u['centrale'] or ''} (CIG {u['cig']}, madre {u['madre'] or '—'}) — «{u['oggetto'][:90]}»" + (f"; fornitore {u['fornitore']}" if u['fornitore'] else '') + '.')
        P.append(f"Durata {'stimata ' if u['stimata'] else ''}{u['mesi']} mesi → copertura fino a {u['fine']}." if u['fine'] else 'Durata non ricavabile.')
    elif ultimo:
        P.append(f"{ultimo['data']}: ultimo affidamento luce proprio (CIG {ultimo['cig']}, {ultimo['scelta'] or 'procedura non indicata'}) — «{ultimo['oggetto'][:90]}»" + (f"; fornitore {ultimo['fornitore']}" if ultimo['fornitore'] else '') + '; nessuna convenzione Consip o regionale.')
    else:
        P.append('Nessun CIG di fornitura luce dal 2023 (ANAC).')
    # spesa SIOPE dopo la fine della copertura (+ margine)
    dopo = []
    soglia = piu_mesi(fine, MARGINE) if fine else ''
    for a, mm in S.items():
        for m, v in mm.items():
            k = f'{a}-{m}'
            if (v or 0) > 500 and soglia and soglia < k <= oggi: dopo.append((k, v))
    dopo.sort(); tot = sum(v for _, v in dopo)
    nuovi = [x for x in att if fine and x['data'][:7] > fine]
    if fine and fine < oggi:
        P.append(f'Dopo {fine} nessun nuovo CIG luce.' if not nuovi else f'Dopo {fine} {len(nuovi)} nuovi CIG luce.')
        if dopo: P.append(f"Spesa per energia pagata in {len(dopo)} mesi dopo {soglia} (da {dopo[0][0]} a {dopo[-1][0]}, totale {f'{tot:,.0f}'.replace(',', '.')} €) → fornitura senza contratto tracciato: salvaguardia o proroga.")
        elif S: P.append(f'Nessuna spesa SIOPE significativa dopo {soglia}.')
    sa = SALV.get(NOMEREG, [])
    es = [s for s in sa if s[0] <= oggi <= s[1]]
    if es: P.append(f"Esercente di salvaguardia dell'area oggi: {es[0][2]} ({es[0][4]}).")
    pag_es = [x for x in L if es and es[0][2].lower() in (x['fornitore'] or '').lower() and not x['convenzione']]
    if pag_es: prove.append('affidamenti diretti all’esercente di salvaguardia dell’area')
    # 6) pagamenti pubblicati in trasparenza: righe con l'esercente di salvaguardia dell'area, sulla luce (non gas), da file del sito del Comune
    try: TPj = json.load(open(os.path.join(D, 'rubrica-pagamenti', c['ipa'].upper() + '.json')))
    except Exception: TPj = None
    if TPj is None: P.append('Pagamenti in trasparenza: non letti.')
    elif es:
        rr = [x for x in (TPj.get('righeEnergia') or []) if es[0][2].lower() in x.get('riga', '').lower() and not re.search(r'\bgas\b|metano', x.get('riga', ''), re.I)
              and not re.search(r'arera\.it|anticorruzione|consip\.it|mef\.gov', x.get('url', ''))]
        if rr: prove.append('pagamenti in trasparenza all’esercente di salvaguardia dell’area'); P.append(f"Pagamenti in trasparenza: {len(rr)} righe con {es[0][2]} sulla luce (file «{rr[0].get('file', '')}»).")
        else: P.append(f"Pagamenti in trasparenza letti: nessuna riga luce con {es[0][2]}.")
    # 7) atti dell'albo già letti (piattaforma Halley) e note: «salvaguardia» / «ultima istanza»
    PL = FP.pilota(c['ipa']); albo = bool(PL and not PL.get('errore') and (PL.get('n_atti_letti') or 0) > 0)
    sa = SA.stato(e, c['ipa'], '')
    albo_salv = sa.get('salv') == 'confermata'
    if albo: P.append(f"Albo pretorio letto ({PL.get('n_atti_letti')} atti): " + ('trovato un riferimento a salvaguardia/ultima istanza.' if albo_salv else 'nessun riferimento a salvaguardia.'))
    else: P.append('Albo pretorio: non letto in automatico (piattaforma non leggibile).')
    # stato
    _ds = [x['data'] for x in L if re.search(r'salvaguardia|ultima istanza', x['oggetto'], re.I)]
    _ds += [m.group(1) for p in sa.get('perche', []) if p.lower().startswith('salvaguardia') for m in [re.search(r'(\d{4}-\d{2}-\d{2})', p)] if m]
    data_salv = max(_ds) if _ds else ('' if not albo_salv else '0000')
    dopo_salv = [x for x in att if data_salv and x['data'] > data_salv and not re.search(r'salvaguardia|ultima istanza', x['oggetto'], re.I)]
    salv_ok = bool(data_salv) and not dopo_salv
    if data_salv and dopo_salv:
        P.append(f"In salvaguardia in passato ({data_salv if data_salv != '0000' else 'data non indicata'}), poi nuovo contratto il {dopo_salv[-1]['data']}: oggi non risulta in salvaguardia.")
    elif data_salv and data_salv != '0000': P.append(f"Ultimo riferimento a salvaguardia/ultima istanza: {data_salv}, nessun contratto successivo.")
    if salv_ok: stato = 'salv_confermata'; P.append('Un CIG, un atto o una nota cita espressamente «salvaguardia» o «ultima istanza».')
    elif conv and fine >= oggi: cz = conv[-1]['centrale'] or ''; stato = 'consip' if cz == 'Consip' else ('convenzione' if cz.startswith('convenzione') else 'regionale')
    elif fine and fine < oggi and not nuovi and len(dopo) >= 2 and conv and (conv[-1]['centrale'] or '') not in ('Consip',) and not (conv[-1]['centrale'] or '').startswith('convenzione') and not (pag_es or prove):
        stato = 'uscito_convenzione'; P.append('L’ultima convenzione è regionale: la durata reale può essere più lunga dei 24 mesi stimati (adesioni pluriennali). Da verificare prima di parlare di salvaguardia.')
    elif fine and fine < oggi and not nuovi and len(dopo) >= 2: stato = 'salv_molto_probabile' if (pag_es or prove) else 'salv_probabile'
    elif conv: stato = 'uscito_consip' if any(x['centrale'] == 'Consip' for x in conv) else 'uscito_convenzione'
    elif ultimo: stato = 'proprio'
    else: stato = 'dati_insufficienti'
    if stato in ('uscito_consip', 'uscito_convenzione', 'dati_insufficienti') and any(p.startswith('pagamenti in trasparenza') for p in prove):
        stato = 'salv_probabile'; P.append('Nessuna convenzione in corso e pagamenti luce all’esercente di salvaguardia dell’area → salvaguardia probabile.')
    # 3–4) canoni di servizio che possono comprendere l'energia (illuminazione pubblica, servizio energia/calore, EPC)
    can = sorted((CANONI.get(cf) or {}).values(), key=lambda x: x['data'])
    can_corso = []
    for x in can:
        m = MADRI.get(x['madre']) if x['madre'] else None
        x['centrale'] = centrale(m) if m else ''
        n = anni_di(x['oggetto']) or anni_di((m or {}).get('oggetto_gara', '')) or (9 if re.search(r'servizio luce', x['oggetto'] + (m or {}).get('oggetto_gara', ''), re.I) else (5 if x['madre'] else None))
        x['anni'] = n; x['fine'] = piu_mesi(x['data'], 12 * n) if (n and x['data']) else ''
        if x['fine'] and x['fine'] >= oggi and (x['madre'] or float(x['importo'] or 0) >= 40000): can_corso.append(x)
    if can_corso:
        k_ = can_corso[-1]
        P.append(f"Canone di servizio in corso: {k_['data']} «{k_['oggetto'][:90]}» (CIG {k_['cig']}{', convenzione ' + k_['centrale'] if k_['centrale'] else ''}{', tramite ' + k_['delega'] if k_['delega'] else ''}), durata {'stimata ' if not anni_di(k_['oggetto']) else ''}{k_['anni']} anni → fino a {k_['fine']}. Può comprendere la fornitura di energia: verificarlo sul contratto.")
        if stato == 'dati_insufficienti': stato = 'energia_canone'
    deleg = [x for x in L if x.get('delega')]
    if deleg: P.append(f"{len(deleg)} contratti luce fatti per conto del Comune da {deleg[-1]['delega']} (delega).")
    out[c['ipa']] = {'nome': c['nome'], 'prov': c['provincia'], 'stato': stato, 'fineCopertura': fine, 'mesiDopo': len(dopo), 'spesaDopo': round(tot),
                     'passi': P, 'prove': prove, 'contrattiLuce': [{k: x[k] for k in ('data', 'cig', 'madre', 'centrale', 'oggetto', 'mesi', 'fine', 'fornitore', 'importo')} for x in L][-12:]}
import fcntl   # più regioni in parallelo (velocità x2–x10): lettura-unione-scrittura sotto blocco
with open(OUT + '.lock', 'w') as _lk:
    fcntl.flock(_lk, fcntl.LOCK_EX)
    try: TUTTI = json.load(open(OUT))
    except Exception: TUTTI = {}
    TUTTI.update(out); TUTTI['_creato'] = OGGI.isoformat()
    json.dump(TUTTI, open(OUT + '.tmp', 'w'), ensure_ascii=False, indent=1); os.replace(OUT + '.tmp', OUT)
from collections import Counter
print(len(out), 'Comuni', dict(Counter(v['stato'] for v in out.values())))
