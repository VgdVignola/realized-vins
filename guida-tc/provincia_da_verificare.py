"""VinS Realized · Foglio «Da verificare» di una provincia: per ogni Comune cosa manca, i numeri candidati già trovati sui siti (da verificare) e le domande da fare al telefono.
NON rilegge le fonti: usa i dati già estratti (se una fonte ha meno di 6 mesi non si aggiorna). Colonne da compilare in fondo (esito, referente, telefono diretto, note).
Uso: python3 provincia_da_verificare.py NA   → iCloud/Realized/studi/<Regione>/AAAA-MM-GG_<Provincia>_da-verificare.xlsx"""
import json, os, re, sys, datetime, collections
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
from openpyxl.cell.cell import Cell, ILLEGAL_CHARACTERS_RE
_cs = Cell.check_string
Cell.check_string = lambda self, v: _cs(self, ILLEGAL_CHARACTERS_RE.sub('', v) if isinstance(v, str) else v)
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); sys.path.insert(0, QUI)
PROV = (sys.argv[1] if len(sys.argv) > 1 else 'NA').upper(); OGGI = datetime.date.today()
ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized'))
j = lambda n, d: json.load(open(os.path.join(DATI, n))) if os.path.exists(os.path.join(DATI, n)) else d
import mappa_realized as MP, monitoraggio_realized as MR, registro_date as RD
R = [c for c in j('rubrica-comuni.json', {'comuni': []})['comuni'] if c['provincia'] == PROV]
if not R: sys.exit('provincia non trovata')
REGIONE = R[0].get('regione') or 'Campania'; NOMEPROV = R[0]['nomeProvincia']
M = {m['ipa']: m for m in MP.mappa()['comuni']}; MAN = {x['ipa']: x for x in MR.mancanti()}; REG = RD.leggi(); EC = j('energia-comuni.json', {}).get('comuni', {})
CF = j('realized-manuali.json', {})

RX = {'centralino': r'centralin|chiama il comune|municipio|sede comunale|urp|relazioni con il pubblico|numero unico|contatt',
      'tecnico': r'tecnic|lavori pubblic|\bll\.?pp|urbanistic|edilizia|manutenz|patrimonio|ambiente|territorio',
      'ragioneria': r'ragioner|bilancio|finanz|tribut|economat|contabil|tesor|entrate',
      'segreteria': r'segreter|affari general|protocollo|aa\.?\s?gg|gabinetto'}
def candidati(S, tipo, n=2):
    """numeri dal sito del Comune che, per pagina o contesto, sembrano di quell'ufficio (da verificare)"""
    out = []; visti = set()
    for t in (S.get('centralino') or []) if tipo == 'centralino' else []:
        if t['numero'] not in visti: visti.add(t['numero']); out.append((t['numero'], 'centralino dal sito', t.get('pagina', '')))
    for t in S.get('telefoni') or []:
        testo = (t.get('pagina', '') + ' ' + t.get('contesto', '')).lower()
        if re.search(RX[tipo], testo) and t['numero'] not in visti and not t['numero'].startswith('+390000'):
            visti.add(t['numero']); out.append((t['numero'], t.get('contesto', '')[:60], t.get('pagina', '')))
    return out[:n]
def fmt_cand(lst): return ' · '.join(f'{x[0].replace("+39", "")} ({x[2][:28]})' for x in lst)
def pagina(S, rx):
    return next((x['url'] for x in S.get('pagine', []) if re.search(rx, x.get('etichetta', '') + ' ' + x.get('url', ''), re.I)), '')

DOMANDE = {'Centralino': 'Qual è il numero del centralino e fino a che ora risponde? Chi risponde per l’Ufficio tecnico?',
           'Orari degli uffici': 'Quali sono gli orari di apertura al pubblico degli uffici (tecnico, ragioneria, segreteria)? Si riceve su appuntamento?',
           'Vicesindaco': 'Chi è il vicesindaco e quali deleghe ha? Come si prende un appuntamento?',
           'Assessore con delega bilancio/energia': 'Chi è l’assessore con delega a bilancio, patrimonio o energia? Chi segue le utenze?',
           'Telefono dell’Ufficio tecnico': 'Qual è il numero diretto dell’Ufficio tecnico e chi è il responsabile (RUP) delle forniture di energia?',
           'Ufficio tecnico': 'Qual è l’ufficio che gestisce le utenze e l’illuminazione pubblica? Chi lo dirige?',
           'Segreteria / AA.GG.': 'Qual è la segreteria / protocollo a cui mandare la PEC e chi la smista?',
           'Ragioneria / tesoreria': 'Chi è il responsabile del servizio finanziario e chi liquida le fatture di energia?',
           'Fornitore attuale': 'Chi è oggi il fornitore di energia elettrica e con quale atto (Consip, So.Re.Sa., affidamento)? Quando scade il contratto?',
           'Scadenza del contratto': 'Quando scade il contratto di fornitura di energia? È stata fatta proroga?',
           'Contratto fornitura energia (ANAC)': 'Non risultano CIG sull’energia 2023–25: come acquistate l’energia (convenzione, altra stazione appaltante, proroga)?',
           'Elenco utenze (POD) e fatture': 'Possono inviarci l’elenco delle utenze (POD) e le fatture degli ultimi 12 mesi, con richiesta scritta?'}
def dom(voce):
    for k, v in DOMANDE.items():
        if k.lower().replace('’', "'") in voce.lower().replace('’', "'") or voce.lower().replace('’', "'") in k.lower().replace('’', "'"): return v
    return ''

def ordinamento(c): return -((c.get('buonComune') or {}).get('punteggio') or 0)
comuni = sorted(R, key=ordinamento)
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Da verificare'
COL = [('#', 5), ('Comune', 22), ('Punteggio', 9), ('Abitanti', 10), ('Sindaco / commissari', 24), ('Mancano (n.)', 9), ('Cosa manca', 44),
       ('Centralino noto', 15), ('Centralino · candidati dal sito (da verificare)', 36), ('Orari (dal sito)', 34), ('Ufficio tecnico · responsabile e telefono (IPA)', 34), ('Ufficio tecnico · candidati dal sito', 32),
       ('Ragioneria · responsabile e telefono (IPA)', 34), ('Ragioneria · candidati dal sito', 32), ('Segreteria · candidati dal sito', 30),
       ('Vicesindaco', 22), ('Pagina Giunta / organi', 30), ('Energia 2025 €', 12), ('Var. 25/24 %', 9), ('Fornitore (ultimo CIG)', 24), ('Scadenza stimata', 11), ('Come compra', 18),
       ('Domande da fare', 70), ('Sito', 28), ('Dati dal sito letti il', 11), ('Età dati (giorni)', 9),
       ('ESITO CHIAMATA', 16), ('Data chiamata', 12), ('Referente (nome)', 20), ('Telefono diretto', 15), ('Nuovi dati / note', 40), ('Prossima azione', 22)]
for k, (t, w) in enumerate(COL, 1):
    c = ws.cell(1, k, t); c.font = Font(bold=True, color='FFFFFF'); c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center'); ws.column_dimensions[L(k)].width = w
    c.fill = PatternFill('solid', fgColor='FFE08A' if k >= 27 else ('0B1FD6' if k < 8 else '0B4F8A'))
    if k >= 27: c.font = Font(bold=True, color='5B4500')
ws.row_dimensions[1].height = 48
def ufficio(c, tipo):
    u = next((x for x in (c['ruoliChiave'].get(tipo) or []) if x['telefono'] or x['telResponsabile']), (c['ruoliChiave'].get(tipo) or [{}])[0] if c['ruoliChiave'].get(tipo) else {})
    return f"{u.get('responsabile', '')} · {(u.get('telefono') or u.get('telResponsabile') or '').replace('+39', '')}".strip(' ·') if u else ''
riepilogo = collections.Counter(); stat_cand = collections.Counter()
for i, c in enumerate(comuni, 1):
    m = M.get(c['ipa'], {}); S = j(f'rubrica-siti/{c["ipa"]}.json', {}) or {}; mm = MAN.get(c['ipa'], {}).get('mancanti', []); E = EC.get(c['ipa'], {})
    voci = [v['voce'] for v in mm if v['voce'] != 'Elenco utenze (POD) e fatture']
    cen = candidati(S, 'centralino'); tec = candidati(S, 'tecnico'); rag = candidati(S, 'ragioneria'); seg = candidati(S, 'segreteria')
    if not m.get('centralino') and cen: stat_cand['centralino'] += 1
    if tec: stat_cand['tecnico'] += 1
    if rag: stat_cand['ragioneria'] += 1
    for v in voci: riepilogo[v] += 1
    orari = ' | '.join(f'{x.get("pagina", "")[:20]}: {x.get("testo", "")[:70]}' for x in (S.get('orari') or [])[:2])
    d = [dom(v) for v in voci] + [dom('Elenco utenze (POD) e fatture')]; letto = REG.get(c['ipa'], {}).get('sito', {}).get('lettoIl') or ''
    k = c['ruoliChiave']; sind = (k['sindaco'] or (k['commissari'] or [{}])[0] or {}).get('nome', '')
    riga = [i, c['nome'], (c.get('buonComune') or {}).get('punteggio'), c['abitanti'], ('⚖ ' if m.get('commissariato') else '') + sind, len(voci), ' · '.join(voci),
            (m.get('centralino') or '').replace('+39', ''), fmt_cand(cen), orari, ufficio(c, 'tecnico'), fmt_cand(tec), ufficio(c, 'tesoreria'), fmt_cand(rag), fmt_cand(seg),
            (k['vicesindaco'] or {}).get('nome', '') or 'MANCA', pagina(S, r'giunta|organi|amministrazione/organi|governo'), (m.get('spese') or {}).get('2025') or None, (m.get('var') or [None, None])[1],
            m.get('fornitore') or '', m.get('scadenza') or '', m.get('canaleNome', ''), ' \n'.join(f'• {x}' for x in d if x), c['sito'], datetime.date.fromisoformat(letto) if letto else None,
            None, '', None, '', '', '', '']
    ws.append(riga); r = ws.max_row
    ws.cell(r, 26, f'=IF(ISNUMBER(Y{r}),TODAY()-Y{r},"")'); ws.cell(r, 25).number_format = 'dd/mm/yyyy'; ws.cell(r, 18).number_format = '#,##0'; ws.cell(r, 19).number_format = '0.0'
    for kc in (7, 9, 10, 23, 31): ws.cell(r, kc).alignment = Alignment(wrap_text=True, vertical='top')
    for kc in range(27, 33): ws.cell(r, kc).fill = PatternFill('solid', fgColor='FFF8DC')
    if c['sito']: ws.cell(r, 24).hyperlink = c['sito']; ws.cell(r, 24).font = Font(color='0563C1', underline='single')
    ws.cell(r, 2).hyperlink = f'{__import__("piattaforma").base(9903)}/scheda/{c["ipa"]}'; ws.cell(r, 2).font = Font(color='0563C1', underline='single', bold=True)
ws.freeze_panes = 'C2'; ws.auto_filter.ref = f'A1:{L(len(COL))}{ws.max_row}'
# riepilogo e domande
rs = wb.create_sheet('Riepilogo', 0); rs['A1'] = f'Provincia di {NOMEPROV} ({PROV}) · {len(R)} Comuni · da verificare'; rs['A1'].font = Font(bold=True, size=15, color='0B1FD6')
rs['A2'] = f'Generato il {OGGI.strftime("%d/%m/%Y")} · nessuna fonte riletta: i dati dei siti, di Indice PA, SIOPE e ANAC hanno meno di 6 mesi · i numeri «candidati» vengono dai siti e vanno verificati'; rs['A2'].font = Font(color='6B7280')
rs.append([]); rs.append(['Cosa manca', 'Comuni', 'Su ' + str(len(R)), 'Candidati dal sito']);
for c in rs[4]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0B1FD6')
cand_voce = {'Centralino': stat_cand['centralino'], 'Telefono dell’Ufficio tecnico': stat_cand['tecnico'], 'Ragioneria / tesoreria': stat_cand['ragioneria']}
for v, n in riepilogo.most_common(): rs.append([v, n, f'=B{rs.max_row + 1}/{len(R)}', cand_voce.get(v, '')]); rs.cell(rs.max_row, 3).number_format = '0%'
rs.column_dimensions['A'].width = 48; rs.column_dimensions['B'].width = 10; rs.column_dimensions['C'].width = 10; rs.column_dimensions['D'].width = 18
rs.append([]); rs.append(['I POD (elenco utenze e fatture) non sono nelle fonti pubbliche: vanno chiesti al Comune per iscritto. Le bozze PEC sono SOSPESE a data da destinarsi.']); rs.cell(rs.max_row, 1).font = Font(italic=True, color='9A3412')
dq = wb.create_sheet('Domande tipo'); dq.append(['Lacuna', 'Domanda da fare al telefono']); dq.column_dimensions['A'].width = 40; dq.column_dimensions['B'].width = 130
for c in dq[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0B1FD6')
for a, b in DOMANDE.items(): dq.append([a, b])
os.makedirs(os.path.join(ICLOUD, 'studi', REGIONE), exist_ok=True)
p = os.path.join(ICLOUD, 'studi', REGIONE, f'{OGGI.isoformat()}_{NOMEPROV.replace(" ", "-")}_da-verificare.xlsx'); wb.save(p)
print(p, len(R), 'Comuni ·', dict(riepilogo.most_common(6)), '· candidati:', dict(stat_cand))
