"""VinS Realized · RECAP XLSX di tutti i Comuni, province e regioni, con la data di estrazione di ogni dato (v1.0.0, 21/11/2026).
Un solo file: Cruscotto · Province · un foglio per REGIONE · Tutti i Comuni · Date estrazione · Energia mensile · Contratti ANAC · OpenCUP · Pagamenti · Referenti · Qualità dati · Legenda.
Sola lettura (le note di lavoro stanno nelle Liste di lavoro). Totali con formule vere; date con semaforo di freschezza che segue la data di oggi.
Scrive iCloud Drive/Realized/recap/AAAA-MM-GG_Recap-Comuni.xlsx (una copia al mese) + Recap-Comuni_ULTIMO.xlsx.
Uso: python3 recap_xlsx.py [cartella-uscita]"""
import json, os, re, sys, glob, shutil, datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.formatting.rule import FormulaRule
from openpyxl.cell.cell import Cell, ILLEGAL_CHARACTERS_RE
_cs = Cell.check_string
def _pulisci(self, value):          # i testi presi dai siti possono contenere caratteri di controllo che Excel rifiuta
    return _cs(self, ILLEGAL_CHARACTERS_RE.sub('', value) if isinstance(value, str) else value)
Cell.check_string = _pulisci
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); sys.path.insert(0, QUI)
OGGI = datetime.date.today(); ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ICLOUD, 'recap')
j = lambda n, d: json.load(open(os.path.join(DATI, n))) if os.path.exists(os.path.join(DATI, n)) else d
import mappa_realized as MP, registro_date as RD, canale_acquisto as CA
REGIONI = ['Campania', 'Basilicata', 'Molise', 'Calabria', 'Puglia', 'Lazio', 'Abruzzo', 'Umbria', 'Marche', 'Toscana', 'Emilia-Romagna', 'Piemonte', 'Valle d’Aosta', 'Lombardia', 'Trentino-Alto Adige', 'Veneto', 'Friuli-Venezia Giulia', 'Liguria', 'Sicilia', 'Sardegna']
PROV_ORD = [('Campania', 'NA'), ('Campania', 'CE'), ('Campania', 'SA'), ('Campania', 'AV'), ('Campania', 'BN'), ('Basilicata', 'PZ'), ('Basilicata', 'MT'), ('Molise', 'CB'), ('Molise', 'IS'),
            ('Calabria', 'CS'), ('Calabria', 'CZ'), ('Calabria', 'RC'), ('Calabria', 'KR'), ('Calabria', 'VV'), ('Puglia', 'BA'), ('Puglia', 'BT'), ('Puglia', 'BR'), ('Puglia', 'FG'), ('Puglia', 'LE'), ('Puglia', 'TA'), ('Lazio', 'RM'), ('Lazio', 'LT'), ('Lazio', 'FR'), ('Lazio', 'VT'), ('Lazio', 'RI'), ('Abruzzo', 'AQ'), ('Abruzzo', 'TE'), ('Abruzzo', 'PE'), ('Abruzzo', 'CH'), ('Umbria', 'PG'), ('Umbria', 'TR'), ('Marche', 'PU'), ('Marche', 'AN'), ('Marche', 'MC'), ('Marche', 'AP'), ('Marche', 'FM'), ('Toscana', 'MS'), ('Toscana', 'LU'), ('Toscana', 'PT'), ('Toscana', 'FI'), ('Toscana', 'LI'), ('Toscana', 'PI'), ('Toscana', 'AR'), ('Toscana', 'SI'), ('Toscana', 'GR'), ('Toscana', 'PO'), ('Emilia-Romagna', 'PC'), ('Emilia-Romagna', 'PR'), ('Emilia-Romagna', 'RE'), ('Emilia-Romagna', 'MO'), ('Emilia-Romagna', 'BO'), ('Emilia-Romagna', 'FE'), ('Emilia-Romagna', 'RA'), ('Emilia-Romagna', 'FC'), ('Emilia-Romagna', 'RN'), ('Piemonte', 'TO'), ('Piemonte', 'VC'), ('Piemonte', 'NO'), ('Piemonte', 'CN'), ('Piemonte', 'AT'), ('Piemonte', 'AL'), ('Piemonte', 'BI'), ('Piemonte', 'VB'), ('Valle d’Aosta', 'AO'), ('Lombardia', 'VA'), ('Lombardia', 'CO'), ('Lombardia', 'SO'), ('Lombardia', 'MI'), ('Lombardia', 'BG'), ('Lombardia', 'BS'), ('Lombardia', 'PV'), ('Lombardia', 'CR'), ('Lombardia', 'MN'), ('Lombardia', 'LC'), ('Lombardia', 'LO'), ('Lombardia', 'MB'), ('Trentino-Alto Adige', 'BZ'), ('Trentino-Alto Adige', 'TN'), ('Veneto', 'VR'), ('Veneto', 'VI'), ('Veneto', 'BL'), ('Veneto', 'TV'), ('Veneto', 'VE'), ('Veneto', 'PD'), ('Veneto', 'RO'), ('Friuli-Venezia Giulia', 'UD'), ('Friuli-Venezia Giulia', 'GO'), ('Friuli-Venezia Giulia', 'TS'), ('Friuli-Venezia Giulia', 'PN'), ('Liguria', 'IM'), ('Liguria', 'SV'), ('Liguria', 'GE'), ('Liguria', 'SP'), ('Sicilia', 'TP'), ('Sicilia', 'PA'), ('Sicilia', 'ME'), ('Sicilia', 'AG'), ('Sicilia', 'CL'), ('Sicilia', 'EN'), ('Sicilia', 'CT'), ('Sicilia', 'RG'), ('Sicilia', 'SR'), ('Sardegna', 'SS'), ('Sardegna', 'OT'), ('Sardegna', 'NU'), ('Sardegna', 'OR'), ('Sardegna', 'OG'), ('Sardegna', 'VS'), ('Sardegna', 'CA'), ('Sardegna', 'CI')]
RJ = j('rubrica-comuni.json', {'comuni': []}); R = {c['ipa']: c for c in RJ['comuni']}
E = j('energia-comuni.json', {}); EC = E.get('comuni', {}); OC = j('opencup-comuni.json', {}).get('comuni', {}); PIPE = j('realized-pipeline.json', {})
M = {m['ipa']: m for m in MP.mappa()['comuni']}; REG = RD.leggi()
OP = j('opere-comuni.json', {}).get('comuni', {}); SN = j('spese-siope-comuni.json', {}); SNC = SN.get('comuni', {}); ANNO = str(OGGI.year - 1)
def recente(o, da=2022):
    a = str(o.get('anno') or o.get('data') or '')[:4]; return a.isdigit() and int(a) >= da
opa = lambda c: [o for o in OP.get(c['cf'].zfill(11), []) if recente(o)]       # opere dal 2022 (nel database ci sono anche quelle più vecchie)
sn = lambda c, a, k: (SNC.get(c['ipa'], {}).get(a, {}) or {}).get(k) or None
def data(s):
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)', str(s or '')); return datetime.date(int(m[1]), int(m[2]), int(m[3])) if m else None
def mese(s):
    m = re.fullmatch(r'(\d{4})-(\d\d)', str(s or '')); return f'{m[2]}/{m[1]}' if m else (data(s).strftime('%d/%m/%Y') if data(s) else '')
def num(x):
    try: return float(str(x).replace(',', '.')) if x not in (None, '') else None
    except Exception: return None

# ---------------- colonne del foglio «Comuni»: (gruppo, intestazione, funzione, formato, larghezza)
def tr(m): x = (m.get('var') or [None, None])[1]; return '' if x is None else ('▲' if x > 5 else '▼' if x < -5 else '＝')
def ult(P): a = sorted(P.get('attivita', []), key=lambda a: a.get('data', '')); return f"{a[-1].get('data', '')} {a[-1].get('tipo', '')} {a[-1].get('esito', '')}".strip() if a else ''
def uff(c, tipo): return next(iter(c['ruoliChiave'].get(tipo) or []), {})
F = lambda g, h, fn, fmt=None, w=14: (g, h, fn, fmt, w)
COL = [
 F('Identità', 'Regione', lambda c, m, e: c.get('regione') or 'Campania', None, 11), F('Identità', 'Prov.', lambda c, m, e: c['provincia'], None, 6), F('Identità', 'Provincia', lambda c, m, e: c['nomeProvincia'], None, 12),
 F('Identità', 'Comune', lambda c, m, e: c['nome'], None, 26), F('Identità', 'Codice IPA', lambda c, m, e: c['ipa'], None, 10), F('Identità', 'Codice fiscale', lambda c, m, e: c['cf'], None, 13), F('Identità', 'ISTAT', lambda c, m, e: c['istat'], None, 8),
 F('Identità', 'Abitanti', lambda c, m, e: c['abitanti'], '#,##0', 10),
 F('Governo', 'Sindaco / Commissari', lambda c, m, e: m.get('sindaco', ''), None, 26), F('Governo', 'In carica dal', lambda c, m, e: data((c['ruoliChiave']['sindaco'] or (c['ruoliChiave']['commissari'] or [{}])[0] or {}).get('inCarica')), 'dd/mm/yyyy', 11),
 F('Governo', 'Commissariato', lambda c, m, e: 'sì' if m.get('commissariato') else '', None, 10), F('Governo', 'Dissesto (OSL)', lambda c, m, e: 'sì' if any(u['nome'].startswith('ORGANISMO STRAORDINARIO') for u in c['uffici']) else '', None, 10), F('Governo', 'Vicesindaco', lambda c, m, e: m.get('vicesindaco', ''), None, 22),
 F('Contatti', 'Centralino', lambda c, m, e: m.get('centralino', ''), None, 15), F('Contatti', 'PEC', lambda c, m, e: c['pec'], None, 30), F('Contatti', 'Sito', lambda c, m, e: c['sito'], None, 28),
 F('Contatti', 'Resp. tecnico', lambda c, m, e: m['tecnico'].get('resp', ''), None, 22), F('Contatti', 'Tel. tecnico', lambda c, m, e: m['tecnico'].get('tel', ''), None, 15),
 F('Contatti', 'Ufficio fatture / ragioneria', lambda c, m, e: m['fatture'].get('resp', ''), None, 22), F('Contatti', 'Tel. fatture', lambda c, m, e: m['fatture'].get('tel', ''), None, 15), F('Contatti', 'Mail fatture', lambda c, m, e: m['fatture'].get('mail', ''), None, 28),
 F('Energia', 'Spesa 2023 €', lambda c, m, e: (m.get('spese') or {}).get('2023') or None, '#,##0', 12), F('Energia', 'Spesa 2024 €', lambda c, m, e: (m.get('spese') or {}).get('2024') or None, '#,##0', 12),
 F('Energia', 'Spesa 2025 €', lambda c, m, e: (m.get('spese') or {}).get('2025') or None, '#,##0', 12), F('Energia', 'Spesa 2026 parz. €', lambda c, m, e: (m.get('sp26') or {}).get('tot') or None, '#,##0', 13),
 F('Energia', 'Mesi 2026', lambda c, m, e: (m.get('sp26') or {}).get('mesi') or None, '0', 8),
 F('Energia', 'Var. 24/23 %', lambda c, m, e: (m.get('var') or [None])[0], '0.0', 9), F('Energia', 'Var. 25/24 %', lambda c, m, e: (m.get('var') or [None, None])[1], '0.0', 9), F('Energia', 'Var. 2026 vs stessi mesi 25 %', lambda c, m, e: (m.get('sp26') or {}).get('var'), '0.0', 11),
 F('Energia', 'Trend 25/24', lambda c, m, e: tr(m), None, 8), F('Energia', 'Stabile ≈ (≤10% in 3 anni)', lambda c, m, e: '≈' if m.get('stabile') else '', None, 10), F('Energia', '€ per abitante 2024', lambda c, m, e: m.get('euroAb') or None, '0.0', 10),
 F('Energia', 'Ultimo mese SIOPE', lambda c, m, e: e.get('ultimoMese', ''), None, 10),
 F('Contratti', 'Come compra', lambda c, m, e: m.get('canaleNome', ''), None, 20), F('Contratti', 'Aff. diretti (n.)', lambda c, m, e: m.get('nAffDiretti'), '0', 9), F('Contratti', 'Aff. diretto max €', lambda c, m, e: m.get('maxAffDiretto') or None, '#,##0', 12),
 F('Contratti', 'Convenzioni (n.)', lambda c, m, e: m.get('nConvenzioni'), '0', 10), F('Contratti', 'Gare (n.)', lambda c, m, e: m.get('nGare'), '0', 8), F('Contratti', 'CUC', lambda c, m, e: 'sì' if m.get('cuc') else '', None, 6),
 F('Contratti', 'Fornitore (ultimo CIG)', lambda c, m, e: m.get('fornitore', ''), None, 26), F('Contratti', 'Consip', lambda c, m, e: 'sì' if m.get('consip') else '', None, 7), F('Contratti', 'Contratti energia (n.)', lambda c, m, e: m.get('nContratti'), '0', 10),
 F('Contratti', 'Scadenza stimata', lambda c, m, e: data(m.get('scadenza')), 'dd/mm/yyyy', 11),
 F('Qualificazione ANAC', 'Livello serv./forniture', lambda c, m, e: (m.get('qualif') or {}).get('livelloSF') or 'non qualificata', None, 14), F('Qualificazione ANAC', 'Livello lavori', lambda c, m, e: (m.get('qualif') or {}).get('livelloL') or '', None, 10),
 F('OpenCUP', 'Progetti energia (n.)', lambda c, m, e: len(OC.get(c['cf'].zfill(11), [])) or None, '0', 10), F('OpenCUP', 'Costo progetti €', lambda c, m, e: sum(num(x.get('costo')) or 0 for x in OC.get(c['cf'].zfill(11), [])) or None, '#,##0', 14),
 F('Pagamenti trasparenza', 'Documenti scaricati', lambda c, m, e: len((j(f'rubrica-pagamenti/{c["ipa"]}.json', {}) or {}).get('documenti') or []) if os.path.exists(os.path.join(DATI, 'rubrica-pagamenti', c['ipa'] + '.json')) else None, '0', 10),
 F('Pagamenti trasparenza', 'Righe energia', lambda c, m, e: len((j(f'rubrica-pagamenti/{c["ipa"]}.json', {}) or {}).get('righeEnergia') or []) if os.path.exists(os.path.join(DATI, 'rubrica-pagamenti', c['ipa'] + '.json')) else None, '0', 9),
 F('Opere', 'Opere (n.)', lambda c, m, e: len(opa(c)) or None, '0', 8), F('Opere', 'Importo opere €', lambda c, m, e: sum(o.get('importo') or 0 for o in opa(c)) or None, '#,##0', 14),
 F('Opere', 'Opere attive (n.)', lambda c, m, e: sum(1 for o in opa(c) if (o.get('stato') or '').upper() in ('ATTIVO', 'IN CORSO', 'AGGIUDICATO')) or None, '0', 9), F('Opere', 'Opere energia/illuminazione (n.)', lambda c, m, e: sum(1 for o in opa(c) if o.get('energia')) or None, '0', 11),
 F('Spesa per natura (SIOPE)', 'Totale pagamenti anno prec. €', lambda c, m, e: sn(c, ANNO, 'TOT'), '#,##0', 14), F('Spesa per natura (SIOPE)', 'Personale anno prec. €', lambda c, m, e: sn(c, ANNO, '1.01'), '#,##0', 13),
 F('Spesa per natura (SIOPE)', 'Beni e servizi anno prec. €', lambda c, m, e: sn(c, ANNO, '1.03'), '#,##0', 13), F('Spesa per natura (SIOPE)', 'Investimenti anno prec. €', lambda c, m, e: sn(c, ANNO, '2.02'), '#,##0', 13),
 F('Spesa per natura (SIOPE)', 'Manutenzioni anno prec. €', lambda c, m, e: sn(c, ANNO, '1.03.02.09'), '#,##0', 13),
 F('Punteggio', 'Punteggio', lambda c, m, e: m.get('punteggio'), '0.0', 9), F('Punteggio', 'Perché', lambda c, m, e: ' · '.join(m.get('perche') or [])[:230], None, 50),
 F('Lavoro', 'Fase', lambda c, m, e: (m.get('fase') or 'da_contattare').replace('_', ' '), None, 14), F('Lavoro', 'Assegnato a', lambda c, m, e: m.get('assegnato') or 'Vincenzo Vignola', None, 16),
 F('Lavoro', 'Prossima azione', lambda c, m, e: m.get('prossima', ''), None, 22), F('Lavoro', 'Ultima attività', lambda c, m, e: ult(PIPE.get(c['id'], {})), None, 26), F('Lavoro', 'Dati mancanti (n.)', lambda c, m, e: m.get('mancanti'), '0', 9),
 F('Collegamenti', 'Scheda', lambda c, m, e: ('SCHEDA', f'{__import__("piattaforma").base(9903)}/scheda/{c["ipa"]}'), None, 9),
]
# gruppo → fonti la cui data si mostra a destra del gruppo
DATE_GRUPPO = {'Identità': ['istat'], 'Governo': ['ammcom'], 'Contatti': ['ipa', 'sito'], 'Energia': ['siope'], 'Contratti': ['anac'], 'Qualificazione ANAC': ['qualifica'], 'OpenCUP': ['opencup'], 'Opere': ['opere'], 'Spesa per natura (SIOPE)': ['speseSiope'], 'Pagamenti trasparenza': ['pagamenti'], 'Punteggio': ['punteggio']}
NOMEF = dict(RD.FONTI); BREVE = {'ipa': 'Indice PA', 'ammcom': 'Min. Interno', 'istat': 'ISTAT', 'siope': 'SIOPE', 'anac': 'ANAC CIG', 'qualifica': 'ANAC qualif.', 'opencup': 'OpenCUP', 'opere': 'Opere', 'speseSiope': 'SIOPE natura', 'sito': 'Sito', 'pagamenti': 'Pagamenti', 'punteggio': 'Punteggio'}
COLORI = {'Identità': '1F3A93', 'Governo': '5B2C83', 'Contatti': '0B6E99', 'Energia': 'B45309', 'Contratti': '166534', 'Qualificazione ANAC': '0F766E', 'OpenCUP': '9A3412', 'Opere': '78350F', 'Spesa per natura (SIOPE)': 'B45309', 'Pagamenti trasparenza': '7C2D12', 'Punteggio': 'BE123C', 'Lavoro': '374151', 'Collegamenti': '1F2937'}
BIANCO = Font(bold=True, color='FFFFFF'); SOTTILE = Side(style='thin', color='D9DEE8')

# piano colonne: dati + colonne data per gruppo
PIANO = []      # (gruppo, titolo, tipo, indice/fonte, fmt, larghezza)
gruppi = []
for g, h, fn, fmt, w in COL:
    if g not in gruppi: gruppi.append(g)
for g in gruppi:
    for gg, h, fn, fmt, w in [x for x in COL if x[0] == g]: PIANO.append((g, h, 'd', fn, fmt, w))
    for fo in DATE_GRUPPO.get(g, []):
        PIANO.append((g, f'{BREVE[fo]} · dato al', 'da', fo, None, 11)); PIANO.append((g, f'{BREVE[fo]} · letto il', 'le', fo, 'dd/mm/yyyy', 11))

def riga(c):
    m = M.get(c['ipa'], {}); e = EC.get(c['ipa'], {}); r = REG.get(c['ipa'], {}); out = []
    for g, h, t, x, fmt, w in PIANO:
        if t == 'd': out.append(x(c, m, e))
        elif t == 'da': out.append(mese(r.get(x, {}).get('datoAl')))
        else: out.append(data(r.get(x, {}).get('lettoIl')))
    return out

def foglio_comuni(wb, nome, comuni, colore_tab=None):
    ws = wb.create_sheet(nome)
    if colore_tab: ws.sheet_properties.tabColor = colore_tab
    # riga 1: gruppi, riga 2: intestazioni
    col = 1
    while col <= len(PIANO):
        g = PIANO[col - 1][0]; fine = col
        while fine < len(PIANO) and PIANO[fine][0] == g: fine += 1
        ws.cell(1, col, g).font = BIANCO; ws.cell(1, col).fill = PatternFill('solid', fgColor=COLORI.get(g, '374151')); ws.cell(1, col).alignment = Alignment(horizontal='center')
        if fine > col: ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=fine)
        for k in range(col, fine + 1):
            ws.cell(2, k, PIANO[k - 1][1]).font = BIANCO; ws.cell(2, k).fill = PatternFill('solid', fgColor=COLORI.get(g, '374151')); ws.cell(2, k).alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
            ws.column_dimensions[L(k)].width = PIANO[k - 1][5]
        col = fine + 1
    ws.row_dimensions[2].height = 42
    for i, c in enumerate(comuni, 3):
        for k, v in enumerate(riga(c), 1):
            cel = ws.cell(i, k)
            if isinstance(v, tuple): cel.value = v[0]; cel.hyperlink = v[1]; cel.font = Font(color='0563C1', underline='single')
            else: cel.value = v
            if PIANO[k - 1][4]: cel.number_format = PIANO[k - 1][4]
    ultima = len(comuni) + 2; ws.freeze_panes = ws.cell(3, 5); ws.auto_filter.ref = f'A2:{L(len(PIANO))}{ultima}'
    # semaforo sulle colonne «letto il»
    for k, p in enumerate(PIANO, 1):
        if p[2] == 'le':
            rg = f'{L(k)}3:{L(k)}{ultima}'; a = f'{L(k)}3'
            ws.conditional_formatting.add(rg, FormulaRule(formula=[f'AND(ISNUMBER({a}),TODAY()-{a}<=35)'], fill=PatternFill('solid', bgColor='BBF7D0', fgColor='BBF7D0')))
            ws.conditional_formatting.add(rg, FormulaRule(formula=[f'AND(ISNUMBER({a}),TODAY()-{a}>35,TODAY()-{a}<=70)'], fill=PatternFill('solid', bgColor='FEF08A', fgColor='FEF08A')))
            ws.conditional_formatting.add(rg, FormulaRule(formula=[f'AND(ISNUMBER({a}),TODAY()-{a}>70)'], fill=PatternFill('solid', bgColor='FECACA', fgColor='FECACA')))
            ws.conditional_formatting.add(rg, FormulaRule(formula=[f'NOT(ISNUMBER({a}))'], fill=PatternFill('solid', bgColor='E5E7EB', fgColor='E5E7EB')))
    # variazioni: rosso/verde
    for k, p in enumerate(PIANO, 1):
        if p[1].startswith('Var.'):
            rg = f'{L(k)}3:{L(k)}{ultima}'; a = f'{L(k)}3'
            ws.conditional_formatting.add(rg, FormulaRule(formula=[f'AND(ISNUMBER({a}),{a}>10)'], font=Font(color='DC2626', bold=True)))
            ws.conditional_formatting.add(rg, FormulaRule(formula=[f'AND(ISNUMBER({a}),{a}<-10)'], font=Font(color='16A34A', bold=True)))
    return ws

def intestazione_tabella(ws, riga1, titoli, colore='1F3A93', larg=None):
    for k, t in enumerate(titoli, 1):
        c = ws.cell(riga1, k, t); c.font = BIANCO; c.fill = PatternFill('solid', fgColor=colore); c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
        if larg: ws.column_dimensions[L(k)].width = larg[k - 1]
    ws.row_dimensions[riga1].height = 32

def main():
    comuni = sorted(RJ['comuni'], key=lambda c: (REGIONI.index(c.get('regione') or 'Campania'), [p for r, p in PROV_ORD].index(c['provincia']), c['nome']))
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    cru = wb.create_sheet('Cruscotto'); pro = wb.create_sheet('Province')
    tutti = foglio_comuni(wb, 'Tutti i Comuni', comuni, '111827')
    for rg in REGIONI: foglio_comuni(wb, rg, [c for c in comuni if (c.get('regione') or 'Campania') == rg], COLORI['Energia'])
    ind = {p[1]: k for k, p in enumerate(PIANO, 1)}; ult_t = len(comuni) + 2
    rngs = lambda titolo: f"'Tutti i Comuni'!${L(ind[titolo])}$3:${L(ind[titolo])}${ult_t}"
    cr, cp = rngs('Regione'), rngs('Prov.')
    # ---------- Cruscotto + Province (formule su «Tutti i Comuni»)
    TIT = ['Comuni', 'Abitanti', 'Spesa 2023 €', 'Spesa 2024 €', 'Spesa 2025 €', 'Var. 25/24 %', 'Commissariati', 'In Consip', '% in Consip', 'Non qualificati ANAC', 'Spesa in salita ▲', 'Spesa in discesa ▼', 'Spesa stabile ≈', 'Progetti OpenCUP', 'Letti da (giorni, media)']
    def righe_aggr(ws, r0, etichetta, crit):
        c1 = lambda t: rngs(t)
        for i, (nome, k, v) in enumerate(crit, r0):
            ws.cell(i, 1, nome).font = Font(bold=True)
            cond = f'{k},"{v}"' if k else ''
            S = lambda t: f'SUMIFS({c1(t)},{cond})' if cond else f'SUM({c1(t)})'
            N = lambda t, val: f'COUNTIFS({cond},{c1(t)},"{val}")' if cond else f'COUNTIF({c1(t)},"{val}")'
            f = [f'=COUNTIFS({cond})' if cond else f'=COUNTA({c1("Comune")})', '=' + S('Abitanti'), '=' + S('Spesa 2023 €'), '=' + S('Spesa 2024 €'), '=' + S('Spesa 2025 €'),
                 f'=IFERROR((F{i}/E{i}-1)*100,"")', '=' + N('Commissariato', 'sì'), '=' + N('Consip', 'sì'), f'=IFERROR(I{i}/B{i}*100,"")', '=' + N('Livello serv./forniture', 'non qualificata'),
                 '=' + N('Trend 25/24', '▲'), '=' + N('Trend 25/24', '▼'), '=' + N('Stabile ≈ (≤10% in 3 anni)', '≈'), '=' + S('Progetti energia (n.)'),
                 f'=IFERROR(TODAY()-AVERAGEIFS({c1("Indice PA · letto il")},{cond}),"")' if cond else f'=IFERROR(TODAY()-AVERAGE({c1("Indice PA · letto il")}),"")']
            for k, fo in enumerate(f, 2): ws.cell(i, k, fo).number_format = '#,##0' if k not in (7, 10, 16) else '0.0'
            ws.cell(i, 2).number_format = '#,##0'; ws.cell(i, 7).number_format = '0.0'
    cru['A1'] = 'VinS Realized · Recap dei Comuni'; cru['A1'].font = Font(bold=True, size=16, color='0B1FD6')
    cru['A2'] = f'Generato il {OGGI.strftime("%d/%m/%Y")} · dati SIOPE fino a {mese(E.get("siopeFinoA"))} · sola lettura: le note di lavoro stanno nelle Liste di lavoro'; cru['A2'].font = Font(color='6B7280')
    intestazione_tabella(cru, 4, ['Regione'] + TIT, '0B1FD6', [16] + [13] * 15)
    righe_aggr(cru, 5, 'Regione', [(r, cr, r) for r in REGIONI])
    n = 5 + len(REGIONI); cru.cell(n, 1, 'TOTALE').font = Font(bold=True)
    righe_aggr(cru, n, 'Totale', [('TOTALE', None, None)])
    for k in range(1, 17): cru.cell(n, k).fill = PatternFill('solid', fgColor='E8EDFB'); cru.cell(n, k).font = Font(bold=True)
    cru.freeze_panes = 'B5'
    cru.cell(n + 2, 1, 'Età dei dati: giorni dalla lettura dell’Indice PA (media). Il dettaglio per fonte e Comune è nel foglio «Date estrazione»; il semaforo (verde ≤35 giorni, giallo ≤70, rosso oltre) si aggiorna da solo con la data di oggi.').font = Font(color='6B7280', italic=True)
    intestazione_tabella(pro, 1, ['Regione', 'Provincia'] + TIT, '0B4F8A', [14, 12] + [13] * 15)
    for i, (rg, pv) in enumerate(PROV_ORD, 2):
        pro.cell(i, 1, rg); nome = next(c['nomeProvincia'] for c in comuni if c['provincia'] == pv); pro.cell(i, 2, f'{nome} ({pv})')
        c1 = lambda t: rngs(t); cond = f'{cp},"{pv}"'
        f = [f'=COUNTIFS({cond})', f'=SUMIFS({c1("Abitanti")},{cond})', f'=SUMIFS({c1("Spesa 2023 €")},{cond})', f'=SUMIFS({c1("Spesa 2024 €")},{cond})', f'=SUMIFS({c1("Spesa 2025 €")},{cond})',
             f'=IFERROR((G{i}/F{i}-1)*100,"")', f'=COUNTIFS({cond},{c1("Commissariato")},"sì")', f'=COUNTIFS({cond},{c1("Consip")},"sì")', f'=IFERROR(J{i}/C{i}*100,"")',
             f'=COUNTIFS({cond},{c1("Livello serv./forniture")},"non qualificata")', f'=COUNTIFS({cond},{c1("Trend 25/24")},"▲")', f'=COUNTIFS({cond},{c1("Trend 25/24")},"▼")',
             f'=COUNTIFS({cond},{c1("Stabile ≈ (≤10% in 3 anni)")},"≈")', f'=SUMIFS({c1("Progetti energia (n.)")},{cond})', f'=IFERROR(TODAY()-AVERAGEIFS({c1("Indice PA · letto il")},{cond}),"")']
        for k, fo in enumerate(f, 3): pro.cell(i, k, fo).number_format = '0.0' if k in (8, 11, 17) else '#,##0'
    pro.freeze_panes = 'C2'
    # ---------- Date estrazione (Comune × fonte)
    de = wb.create_sheet('Date estrazione'); intestazione_tabella(de, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'Fonte', 'Dato al', 'Letto il', 'Età (giorni)'], '374151', [11, 7, 26, 10, 36, 12, 12, 10])
    r = 2
    for c in comuni:
        for fo, nome in RD.FONTI:
            x = REG.get(c['ipa'], {}).get(fo, {}); de.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], nome, mese(x.get('datoAl')), data(x.get('lettoIl')), None])
            de.cell(r, 8, f'=IF(ISNUMBER(G{r}),TODAY()-G{r},"")'); de.cell(r, 7).number_format = 'dd/mm/yyyy'; r += 1
    de.freeze_panes = 'A2'; de.auto_filter.ref = f'A1:H{r - 1}'
    for rg, f in ((f'H2:H{r - 1}', 'AND(ISNUMBER(H2),H2<=35)'), (f'H2:H{r - 1}', 'AND(ISNUMBER(H2),H2>35,H2<=70)'), (f'H2:H{r - 1}', 'AND(ISNUMBER(H2),H2>70)'), (f'H2:H{r - 1}', 'NOT(ISNUMBER(H2))')):
        col = {'AND(ISNUMBER(H2),H2<=35)': 'BBF7D0', 'AND(ISNUMBER(H2),H2>35,H2<=70)': 'FEF08A', 'AND(ISNUMBER(H2),H2>70)': 'FECACA', 'NOT(ISNUMBER(H2))': 'E5E7EB'}[f]
        de.conditional_formatting.add(rg, FormulaRule(formula=[f], fill=PatternFill('solid', bgColor=col, fgColor=col)))
    # ---------- fogli lunghi
    en = wb.create_sheet('Energia mensile'); intestazione_tabella(en, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'Anno', 'Mese', 'Spesa €'], '1F3A93', [11, 7, 26, 10, 7, 6, 13])
    for c in comuni:
        for a, mm in sorted((EC.get(c['ipa'], {}).get('siope') or {}).items()):
            for mo, v in sorted(mm.items()):
                if v: en.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], int(a), int(mo), round(v, 2)])
    en.freeze_panes = 'A2'; en.auto_filter.ref = f'A1:G{en.max_row}'
    for row in en.iter_rows(min_row=2, min_col=7, max_col=7):
        row[0].number_format = '#,##0.00'
    ct = wb.create_sheet('Contratti ANAC'); intestazione_tabella(ct, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'Data', 'Tipo', 'CIG', 'Categoria', 'Oggetto', 'Importo €', 'Procedura', 'Fornitore', 'Consip', 'Scadenza stimata', 'Centro di costo'], '166534', [11, 7, 24, 10, 11, 9, 13, 24, 60, 13, 24, 28, 7, 12, 30])
    for c in comuni:
        for x in sorted(EC.get(c['ipa'], {}).get('contratti', []), key=lambda x: x.get('data', ''), reverse=True):
            ct.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], data(x.get('data')), x.get('tipo'), x.get('cig'), x.get('categoria'), (x.get('oggetto') or '')[:220], num(x.get('importo')), x.get('procedura'), x.get('fornitore'), 'sì' if x.get('consip') else '', data(x.get('scadenzaStimata')), x.get('centroCosto')])
    ct.freeze_panes = 'A2'; ct.auto_filter.ref = f'A1:O{ct.max_row}'
    for row in ct.iter_rows(min_row=2, min_col=5, max_col=5): row[0].number_format = 'dd/mm/yyyy'
    for row in ct.iter_rows(min_row=2, min_col=14, max_col=14): row[0].number_format = 'dd/mm/yyyy'
    for row in ct.iter_rows(min_row=2, min_col=10, max_col=10): row[0].number_format = '#,##0'
    oc = wb.create_sheet('OpenCUP'); intestazione_tabella(oc, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'CUP', 'Progetto', 'Anno', 'Costo €', 'Finanziamento €', 'Stato'], '9A3412', [11, 7, 24, 10, 17, 70, 7, 13, 13, 18])
    for c in comuni:
        for x in sorted(OC.get(c['cf'].zfill(11), []), key=lambda x: num(x.get('costo')) or 0, reverse=True):
            oc.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], x.get('cup'), (x.get('titolo') or '')[:200], num(x.get('anno')), num(x.get('costo')), num(x.get('finanziamento')), x.get('stato')])
    oc.freeze_panes = 'A2'; oc.auto_filter.ref = f'A1:J{oc.max_row}'
    for row in oc.iter_rows(min_row=2, min_col=8, max_col=9):
        for cel in row: cel.number_format = '#,##0'
    op = wb.create_sheet('Opere'); intestazione_tabella(op, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'Fonte', 'CUP / CIG', 'Opera', 'Importo €', 'Stato', 'Anno / data', 'Finanziamento € / aggiudicatario', 'Energia / illuminazione', 'Natura / procedura'], '78350F', [11, 7, 24, 10, 9, 17, 70, 13, 12, 11, 30, 11, 26])
    for c in comuni:
        for o in opa(c): op.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], o['fonte'], o['id'], o['titolo'], o.get('importo'), o.get('stato'), o.get('anno') or o.get('data'), o.get('aggiudicatario') or o.get('finanziamento'), 'sì' if o.get('energia') else '', o.get('natura') or o.get('procedura')])
    op.freeze_panes = 'A2'; op.auto_filter.ref = f'A1:M{op.max_row}'
    for row in op.iter_rows(min_row=2, min_col=8, max_col=8): row[0].number_format = '#,##0'
    sp = wb.create_sheet('Spesa per natura'); intestazione_tabella(sp, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'Anno', 'Voce (piano dei conti)', 'Codice', 'Pagamenti €'], 'B45309', [11, 7, 24, 10, 7, 46, 14, 14])
    NOMI = {**(SN.get('gruppi') or {}), **(SN.get('chiave') or {}), 'TOT': 'Totale pagamenti'}
    for c in comuni:
        for a, d in sorted((SNC.get(c['ipa']) or {}).items()):
            for k, v in sorted(d.items()): sp.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], int(a), NOMI.get(k, k), k, v])
    sp.freeze_panes = 'A2'; sp.auto_filter.ref = f'A1:H{sp.max_row}'
    for row in sp.iter_rows(min_row=2, min_col=8, max_col=8): row[0].number_format = '#,##0'
    pa = wb.create_sheet('Pagamenti'); intestazione_tabella(pa, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'Letto il', 'Tipo', 'Voce', 'File / pagina', 'Indirizzo'], '7C2D12', [11, 7, 24, 10, 11, 12, 80, 30, 40])
    for c in comuni:
        TP = j(f'rubrica-pagamenti/{c["ipa"]}.json', {}) or {}
        if not TP: continue
        l = data((TP.get('letto') or '')[:10]); base = [c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], l]
        for x in TP.get('righeEnergia') or []: pa.append(base + ['riga energia', x.get('riga', '')[:300], x.get('file', ''), x.get('url', '')])
        for x in TP.get('documenti') or []: pa.append(base + ['documento', x.get('titolo', '') or x.get('file', ''), x.get('file', ''), x.get('url', '')])
        for x in [y for y in (TP.get('pagine') or []) if re.search(r'pagament|tempestiv|debiti|bilanci', y.get('etichetta', ''), re.I)][:6]: pa.append(base + ['pagina', x.get('etichetta', ''), '', x.get('url', '')])
    pa.freeze_panes = 'A2'; pa.auto_filter.ref = f'A1:I{pa.max_row}'
    for row in pa.iter_rows(min_row=2, min_col=5, max_col=5): row[0].number_format = 'dd/mm/yyyy'
    rf = wb.create_sheet('Referenti'); intestazione_tabella(rf, 1, ['Regione', 'Provincia', 'Comune', 'Codice IPA', 'Ufficio', 'Ruolo', 'Responsabile', 'Telefono', 'Tel. diretto', 'Mail', 'PEC', 'Agg. Indice PA'], '0B6E99', [11, 7, 24, 10, 40, 16, 24, 15, 15, 30, 30, 12])
    for c in comuni:
        for u in c['uffici']: rf.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], c['ipa'], u['nome'].title(), ', '.join(u['ruoli']), u['responsabile'], u['telefono'], u['telResponsabile'], u['mail'] or u['mailResponsabile'], u['pec'], data(u['aggiornato'])])
    rf.freeze_panes = 'A2'; rf.auto_filter.ref = f'A1:L{rf.max_row}'
    for row in rf.iter_rows(min_row=2, min_col=12, max_col=12): row[0].number_format = 'dd/mm/yyyy'
    qd = wb.create_sheet('Qualità dati'); intestazione_tabella(qd, 1, ['Regione', 'Provincia', 'Comune', 'Dati mancanti (n.)', 'Voci mancanti', 'Avvisi'], '374151', [11, 7, 26, 11, 60, 90])
    import monitoraggio_realized as MR
    manc = {x['ipa']: x for x in MR.mancanti()}
    for c in comuni:
        mm = manc.get(c['ipa'], {}).get('mancanti', []); qd.append([c.get('regione') or 'Campania', c['provincia'], c['nome'], len(mm), ' · '.join(v.get('voce', v.get('codice', '')) for v in mm)[:300], ' | '.join(n.replace('**', '') for n in c.get('note', []) if n.startswith('⚠'))[:400]])
    qd.freeze_panes = 'A2'; qd.auto_filter.ref = f'A1:F{qd.max_row}'
    lg = wb.create_sheet('Legenda'); lg.column_dimensions['A'].width = 34; lg.column_dimensions['B'].width = 120
    righe_lg = [('Come leggere il file', ''), ('Cruscotto / Province', 'Totali con formule sul foglio «Tutti i Comuni»: seguono le correzioni e si ricalcolano da soli.'), ('Fogli per regione', 'Gli stessi dati di «Tutti i Comuni», una regione per foglio. Filtri e ordinamento attivi.'),
                ('Colonne «dato al» e «letto il»', 'Accanto a ogni gruppo: «dato al» = fino a quando arriva il dato (mese o giorno); «letto il» = quando VinS lo ha estratto. Semaforo: verde ≤ 35 giorni, giallo 36–70, rosso oltre, grigio = mai letto.'),
                ('Trend', '▲ spesa 2025 oltre +5% sul 2024; ▼ oltre −5%; ＝ entro ±5%.'), ('Stabile ≈', 'Spesa 2023–25: differenza tra anno più alto e più basso al massimo del 10%.'),
                ('Spesa 2026 parziale', 'Mesi con pagamenti SIOPE; la variazione è calcolata sugli stessi mesi del 2025.'), ('Punteggio «buon Comune»', 'Spesa, spesa per abitante, scadenza o assenza di contratto, mesi senza pagamenti, contatti; meno punti per Consip, servizio luce, commissariamento (vedi Liste di lavoro › Criteri).'),
                ('Fonti', 'Indice PA · Ministero dell’Interno · ISTAT · SIOPE · ANAC (CIG, SmartCIG, qualificazione) · OpenCUP · siti dei Comuni · Amministrazione trasparente.'),
                ('Opere', 'Foglio «Opere»: progetti OpenCUP (lavori sopra 50.000 € e tutti quelli su energia e illuminazione) e appalti di lavori ANAC, con anno di decisione/pubblicazione dal 2022. Lo stato «attivo» di OpenCUP non è «in corso» (molti progetti restano aperti da anni).'), ('Spesa per natura', 'Pagamenti SIOPE per codice del piano dei conti, ultimi 2 anni completi e anno in corso: cassa, non competenza.'), ('Avvertenza', 'Dati ufficiali estratti automaticamente: da verificare prima di decisioni importanti. Scadenze stimate e «nessun contratto» sono indizi, non certezze. OpenCUP è un segnale diffuso: da leggere, non da usare come filtro.'),
                ('Aggiornamento', 'Si rigenera a ogni aggiornamento mensile e dopo l’aggiornamento di un singolo Comune (python3 recap_xlsx.py). Una copia al mese in iCloud/Realized/recap/.')]
    for i, (a, b) in enumerate(righe_lg, 1): lg.cell(i, 1, a).font = Font(bold=True); lg.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical='top')
    lg['A1'].font = Font(bold=True, size=14, color='0B1FD6')
    os.makedirs(OUT, exist_ok=True); nome = f'{OGGI.isoformat()}_Recap-Comuni.xlsx'; p = os.path.join(OUT, nome)
    wb.save(p)
    for f in glob.glob(os.path.join(OUT, '*_Recap-Comuni.xlsx')):        # una copia al mese: restano le ultime di ogni mese precedente, quella del mese si sostituisce
        b = os.path.basename(f)
        if b != nome and b[:7] == nome[:7]: os.remove(f)
    shutil.copy2(p, os.path.join(OUT, 'Recap-Comuni_ULTIMO.xlsx'))
    print(p, len(comuni), 'Comuni ·', len(PIANO), 'colonne ·', os.path.getsize(p) // 1024, 'KB')
main()
