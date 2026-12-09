"""VinS Realized · Studio di una provincia sulle sole utenze elettriche + punteggio «buon Comune».
Mette insieme: Rubrica (Indice PA, Ministero dell'Interno, ISTAT), energia-comuni.json (SIOPE mensile + contratti ANAC),
progetti OpenCUP su illuminazione/efficienza/fotovoltaico, dati dai siti. Scrive:
  - dati/studio-<PROV>.json (per VinS) e il campo «buonComune» in dati/rubrica-comuni.json
  - <crucial>/studi/<data>_studio-energia-provincia-<PROV>.xlsx e .md
Uso: python3 studio_provincia.py CE <cartella-base-crucial>"""
import json, os, re, sys, io, csv, zipfile, glob, datetime, statistics
csv.field_size_limit(10**9)
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
PROV, BASE = sys.argv[1], sys.argv[2]; OGGI = datetime.date.today().isoformat()
RJ = json.load(open(os.path.join(DATI, 'rubrica-comuni.json'))); R = [c for c in RJ['comuni'] if c['provincia'] == PROV]
EN = json.load(open(os.path.join(DATI, 'energia-comuni.json')))['comuni'] if os.path.exists(os.path.join(DATI, 'energia-comuni.json')) else {}
CF = {c['cf']: c for c in R}

# ---------- OpenCUP: progetti del Comune su illuminazione, efficienza, fotovoltaico, CER
cup = {c['ipa']: [] for c in R}
OC = os.path.join(BASE, 'fonti', 'opencup', 'OpendataProgetti.zip')
_OJ = os.path.join(DATI, 'opencup-comuni.json')      # estratto da opencup_estrai.py (una sola lettura dello zip Sud)
if os.path.exists(_OJ):
    _oc = json.load(open(_OJ))['comuni']
    for c in R: cup[c['ipa']] = _oc.get(c['cf'].zfill(11), [])
    OC = ''
KW = re.compile(r'illuminazion|pubblica illum|led\b|efficientament|efficienza energetic|fotovoltaic|comunit[aà] energetic|\bcer\b|energia rinnovabil|risparmio energetic|relamping', re.I)
if OC and os.path.exists(OC):
    z = zipfile.ZipFile(OC)
    for n in z.namelist():
        if not n.lower().endswith(('.csv', '.txt')): continue
        print('OpenCUP', n, flush=True)
        f = io.TextIOWrapper(z.open(n), 'utf-8', errors='ignore'); prima = f.readline(); sep = '|' if prima.count('|') > prima.count(';') else ';'
        h = [x.strip().strip('"').upper() for x in prima.split(sep)]
        for r in csv.reader(f, delimiter=sep):
            d = dict(zip(h, r)); c = CF.get((d.get('PIVA_CODFISCALE_SOG_TITOLARE') or '').strip())
            if not c: continue
            t = ' '.join([d.get('DESCRIZIONE_SINTETICA_CUP', ''), d.get('DESCRIZIONE_INTERVENTO', ''), d.get('CATEGORIA_INTERVENTO', ''), d.get('SOTTOSETTORE_INTERVENTO', '')])
            if KW.search(t):
                cup[c['ipa']].append({'cup': d.get('CODICE_CUP') or d.get('CUP') or '', 'titolo': (d.get('DESCRIZIONE_SINTETICA_CUP') or t)[:200],
                                      'anno': d.get('ANNO_DECISIONE', ''), 'costo': d.get('COSTO_PROGETTO') or d.get('COSTO') or '',
                                      'finanziamento': d.get('FINANZIAMENTO_PROGETTO') or '', 'stato': d.get('STATO_PROGETTO') or d.get('STATO') or ''})

# ---------- indicatori e punteggio
righe = []
spese_pc = [((c['energia']['siope2024'] or 0) / c['abitanti']) for c in R if c['abitanti'] and c['energia']['siope2024']]
mediana = statistics.median(spese_pc) if spese_pc else 0
for c in R:
    e = EN.get(c['ipa'], {}); tot = e.get('totali', {}); k = c['ruoliChiave']
    s24 = tot.get('2024') or c['energia']['siope2024'] or 0; s25 = tot.get('2025') or c['energia']['siope2025'] or 0
    pc = s24 / c['abitanti'] if c['abitanti'] else 0
    scad = e.get('prossimaScadenza', ''); giorni = (datetime.date.fromisoformat(scad) - datetime.date.today()).days if scad else None
    p, perche = 0, []
    p += min(s24 / 25000, 30); perche.append(f'spesa 2024 {s24:,.0f} €'.replace(',', '.'))
    if mediana and pc > mediana * 1.2: p += 15; perche.append(f'spesa per abitante {pc:.1f} € (mediana provincia {mediana:.1f} €)')
    if giorni is not None and 0 <= giorni <= 365: p += 20; perche.append(f'contratto in scadenza ({scad})')
    elif giorni is not None and giorni < 0: p += 15; perche.append(f'contratto scaduto ({scad}): possibile proroga')
    elif not e.get('nContrattiEE'): p += 10; perche.append('nessun contratto energia 2023–2025 trovato: verificare come compra')
    if e.get('consip'): p -= 5; perche.append('in convenzione Consip (argomento: controllo e back office)')
    if e.get('nLuce'): p -= 5; perche.append('contratti su illuminazione pubblica / servizio luce')
    if any('nessun pagamento' in n for n in e.get('note', [])): p += 5; perche.append('mesi senza pagamenti: arretrati o conguagli')
    if k['commissari']: p -= 10; perche.append('Comune commissariato')
    if cup[c['ipa']]: perche.append(f'{len(cup[c["ipa"]])} progetti su illuminazione/efficienza/fotovoltaico (OpenCUP)')
    if k['tecnico'] and any(u['telefono'] for u in k['tecnico']): p += 5
    c['buonComune'] = {'punteggio': round(p, 1), 'perche': perche, 'calcolato': OGGI}
    righe.append({'Comune': c['nome'], 'Punteggio': round(p, 1), 'Abitanti': c['abitanti'], 'Energia 2023': tot.get('2023'), 'Energia 2024': s24, 'Energia 2025': s25,
                  'Energia 2026 (parziale)': tot.get('2026'), 'Ultimo mese SIOPE': e.get('ultimoMese', ''), '€/abitante 2024': round(pc, 2),
                  'Fornitore (ultimo CIG)': e.get('fornitoreUltimo', ''), 'Consip': 'sì' if e.get('consip') else '', 'Contratti energia': e.get('nContrattiEE', 0),
                  'Scadenza stimata': scad, 'Illuminazione/servizio luce': e.get('nLuce', 0), 'Progetti OpenCUP': len(cup[c['ipa']]),
                  'Sindaco/Commissari': k['sindaco']['nome'] if k['sindaco'] else ', '.join(x['nome'] for x in k['commissari']),
                  'Resp. tecnico': k['tecnico'][0]['responsabile'] if k['tecnico'] else '', 'Tel. tecnico': k['tecnico'][0]['telefono'] if k['tecnico'] else '',
                  'Perché': ' · '.join(perche), 'Note': ' | '.join(e.get('note', []))})
righe.sort(key=lambda r: -r['Punteggio'])
json.dump(RJ, open(os.path.join(DATI, 'rubrica-comuni.json'), 'w'), ensure_ascii=False, indent=1)
json.dump({'provincia': PROV, 'creato': OGGI, 'mediana€ab': mediana, 'righe': righe, 'cup': cup}, open(os.path.join(DATI, f'studio-{PROV}.json'), 'w'), ensure_ascii=False, indent=1)

# ---------- Excel e relazione sul Crucial
import openpyxl
from openpyxl.styles import Font, PatternFill
out = os.path.join(BASE, 'studi'); os.makedirs(out, exist_ok=True)
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Classifica'
ws.append(list(righe[0].keys())); [ws.append(list(r.values())) for r in righe]
for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0B1FD6')
ws.freeze_panes = 'B2'
w2 = wb.create_sheet('Progetti OpenCUP'); w2.append(['Comune', 'CUP', 'Titolo', 'Anno', 'Costo', 'Stato'])
for c in R:
    for x in cup[c['ipa']]: w2.append([c['nome'], x['cup'], x['titolo'], x['anno'], x['costo'], x['stato']])
w3 = wb.create_sheet('Fonti'); [w3.append([x]) for x in ['SIOPE https://www.siope.it/Siope/ (codice 1.03.02.05.004 Energia elettrica)', 'ANAC https://dati.anticorruzione.it/opendata/dataset (CIG, SmartCIG 2023–2025, aggiudicatari)',
    'OpenCUP https://www.opencup.gov.it/portale/web/opencup/accesso-agli-open-data', 'Indice PA https://indicepa.gov.it/ipa-dati/', 'Ministero dell’Interno · Anagrafe amministratori', 'ISTAT popolazione 1/1/2025', f'Elaborazione VinS Realized {OGGI}']]
xl = os.path.join(out, f'{OGGI}_studio-energia-provincia-{PROV}.xlsx'); wb.save(xl)
md = [f'# Studio energia elettrica · provincia di {PROV} · {OGGI}', '', f'{len(R)} Comuni · spesa SIOPE 2024 totale {sum((r["Energia 2024"] or 0) for r in righe):,.0f} € · mediana per abitante {mediana:.1f} €'.replace(',', '.'), '',
      f'- Comuni con contratti energia trovati in ANAC: {sum(1 for r in righe if r["Contratti energia"])}', f'- in Consip: {sum(1 for r in righe if r["Consip"])}',
      f'- con scadenza stimata nei prossimi 12 mesi: {sum(1 for r in righe if r["Scadenza stimata"] and 0 <= (datetime.date.fromisoformat(r["Scadenza stimata"]) - datetime.date.today()).days <= 365)}',
      f'- con contratti su illuminazione/servizio luce: {sum(1 for r in righe if r["Illuminazione/servizio luce"])}', f'- con progetti OpenCUP su illuminazione/efficienza/fotovoltaico: {sum(1 for r in righe if r["Progetti OpenCUP"])}', '',
      '## I primi 20 per punteggio «buon Comune»', '', '| # | Comune | Punti | Energia 2024 | €/ab | Fornitore | Consip | Scadenza | Perché |', '|---|---|---|---|---|---|---|---|---|']
for i, r in enumerate(righe[:20], 1):
    md.append(f"| {i} | {r['Comune']} | {r['Punteggio']} | {r['Energia 2024']:,.0f} € | {r['€/abitante 2024']} | {r['Fornitore (ultimo CIG)'] or '—'} | {r['Consip'] or '—'} | {r['Scadenza stimata'] or '—'} | {r['Perché']} |".replace(',', '.'))
md += ['', '*Punteggio: spesa, spesa per abitante, scadenza o assenza del contratto, mesi senza pagamenti, contatti; meno punti per Consip, servizio luce e commissariamento. Scadenze stimate da data di pubblicazione + durata prevista dei CIG: da verificare.*']
open(xl[:-5] + '.md', 'w').write('\n'.join(md)); print('\n'.join(md[:12])); print(xl)
