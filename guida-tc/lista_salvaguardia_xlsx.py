"""Lista dei Comuni in (probabile) salvaguardia da contattare (v1.92.0, 07/12/2026).
Gruppi: A salvaguardia scritta nelle determine dell'albo; B paga l'esercente della salvaguardia della propria regione
(esiti ufficiali Acquirente Unico) senza CIG di fornitura dal 2023; C CIG ANAC con «salvaguardia» nell'oggetto.
Nessuna promessa di risparmio: la lista dice solo cosa risulta dalle fonti. Uso: python3 lista_salvaguardia_xlsx.py"""
import json, os, datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OGGI = datetime.date.today()
R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
N = json.load(open(os.path.join(DATI, 'comuni-non-censiti.json')))['comuni']
SG = {r: x for x in json.load(open(os.path.join(DATI, 'salvaguardia-esercenti.json')))['aree'] for r in x['regioni']}
S = json.load(open(os.path.join(DATI, 'energia-comuni.json')))['comuni']
righe = {}
for o in N:
    ev = o.get('evidenza') or ''
    g = 'A' if ev.startswith('salvaguardia') else ('B' if ev.startswith("paga l'esercente") else None)
    if g: righe[o['ipa']] = dict(o, gruppo=g)
for v in json.load(open(os.path.join(DATI, 'radar-scadenze.json')))['voci']:
    if v.get('natura') == 'salvaguardia' and v['categoria'] == 'elettrica' and v['ipa'] not in righe:
        c = R.get(v['ipa'], {}); a = int(c.get('abitanti') or 0)
        righe[v['ipa']] = {'ipa': v['ipa'], 'comune': v['comune'], 'provincia': v['provincia'], 'regione': v['regione'], 'abitanti': a, 'dimensione': v['dimensione'], 'gruppo': 'C',
                           'evidenza': 'CIG ANAC «salvaguardia» ' + v['cig'] + ' del ' + v['dataSottoscrizione'], 'siope12mesi': None, 'mesiConPagamenti12': None, 'ultimoPagamento': '',
                           'albo': {'atto': {'link': v['linkAnac'], 'oggetto': v['oggetto'], 'data': v['dataSottoscrizione'], 'numero': v['cig']}, 'fornitori': {}}}
def tecnico(c):
    t = (c.get('ruoliChiave') or {}).get('tecnico') or []
    t = t[0] if t else {}
    return t.get('responsabile') or '', t.get('nome') or '', t.get('mailResponsabile') or t.get('mail') or '', t.get('telResponsabile') or t.get('telefono') or ''
COL = ['Gruppo', 'Comune', 'Prov.', 'Regione', 'Dim.', 'Abitanti', 'Pagato energia ultimi 12 mesi € (SIOPE)', 'Mesi con pagamenti', 'Ultimo pagamento', 'Cosa risulta',
       'Fornitori citati negli atti', 'Atto o CIG di riferimento', 'Link', 'Esercente salvaguardia 2025–26', 'Ω 2025–26 €/MWh', 'Esercente 2027–28', 'Ω 2027–28 €/MWh', 'Cambia esercente nel 2027',
       'PEC', 'Sito', 'Sindaco', 'Ufficio tecnico', 'Responsabile tecnico', 'Mail resp.', 'Tel. resp.', 'Stato', 'Data contatto', 'Esito', 'Prossima azione']
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Da contattare'
ws.append(COL)
for x in sorted(righe.values(), key=lambda x: (x['gruppo'], -(x.get('siope12mesi') or 0), -x['abitanti'])):
    c = R.get(x['ipa'], {}); sg = SG.get(x['regione']) or {}; a = (x.get('albo') or {}).get('atto') or {}
    if x.get('siope12mesi') is None:
        s = (S.get(x['ipa']) or {}).get('siope') or {}
        x['siope12mesi'] = round(sum(v for an, mm in s.items() for m, v in mm.items() if an + m >= f'{OGGI.year - 1}{OGGI.month:02d}'), 2)
    e1 = (sg.get('2025-2026') or {}); e2 = (sg.get('2027-2028') or {}); rt = tecnico(c)
    ws.append([x['gruppo'], x['comune'], x['provincia'], x['regione'], x['dimensione'], x['abitanti'], x.get('siope12mesi') or 0, x.get('mesiConPagamenti12'), x.get('ultimoPagamento') or '',
               x['evidenza'], ', '.join(f'{k} ({v})' for k, v in ((x.get('albo') or {}).get('fornitori') or {}).items()),
               (f"n. {a.get('numero') or ''} del {a.get('data') or ''} — {(a.get('oggetto') or '')[:160]}" if a else ''), a.get('link') or '',
               e1.get('esercente'), e1.get('omega'), e2.get('esercente'), e2.get('omega'), 'sì' if e1 and e1.get('esercente') != e2.get('esercente') else 'no',
               c.get('pec') or '', c.get('sito') or '', ((c.get('ruoliChiave') or {}).get('sindaco') or {}).get('nome', ''), rt[1], rt[0], rt[2], rt[3], '', '', '', ''])
H = PatternFill('solid', fgColor='1F3B57'); G = {'A': 'FDE2E2', 'B': 'FFF4D6', 'C': 'E8F1FB'}
for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = H; c.alignment = Alignment(wrap_text=True, vertical='top')
for r in ws.iter_rows(min_row=2):
    for c in r: c.fill = PatternFill('solid', fgColor=G[r[0].value]); c.alignment = Alignment(vertical='top', wrap_text=c.column in (10, 11, 12))
    r[6].number_format = '#,##0'; r[5].number_format = '#,##0'
    if r[12].value: r[12].hyperlink = r[12].value; r[12].value = 'apri'; r[12].font = Font(color='0B5CAD', underline='single')
W = [7, 24, 6, 14, 5, 10, 14, 9, 11, 36, 30, 50, 8, 18, 9, 18, 9, 10, 32, 28, 22, 28, 22, 22, 14, 12, 12, 18, 22]
for i, w in enumerate(W, 1): ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = 'C2'; ws.auto_filter.ref = ws.dimensions
f = wb.create_sheet('Come leggere')
for t in ['Lista dei Comuni in probabile salvaguardia da contattare — creata il ' + OGGI.strftime('%d/%m/%Y'), '',
          'Gruppo A (rosso): la parola «salvaguardia» è scritta nelle determine dell\'albo dal 2024.',
          'Gruppo B (giallo): nessun CIG di fornitura elettrica dal 2023, ma il Comune liquida fatture all\'esercente della salvaguardia della sua regione. Probabile salvaguardia: confermare sull\'atto (lo stesso fornitore vince anche lotti Consip).',
          'Gruppo C (azzurro): CIG ANAC con «salvaguardia» nell\'oggetto.', '',
          'Ω (omega) = maggiorazione dell\'esercente della salvaguardia in €/MWh, fissata dalla gara di Acquirente Unico per area.',
          '«Cambia esercente nel 2027» = sì in Piemonte, Liguria, Valle d\'Aosta, Puglia, Molise e Basilicata (da Enel Energia ad A2A Energia).',
          'Nessuna cifra di risparmio va promessa al Comune: la lista dice solo cosa risulta dalle fonti.', '',
          'Fonti: SIOPE voce 1.03.02.05.004 «Energia elettrica» (pagamenti); ANAC CIG/SmartCIG 2019–2025; albi pretori dei Comuni; esiti Acquirente Unico 25/11/2024 e 25/11/2026; Indice PA e Anagrafe amministratori (contatti).']:
    f.append([t])
f.column_dimensions['A'].width = 160
out = os.path.join(os.path.dirname(QUI), 'studi', OGGI.isoformat() + '_Lista-Comuni-salvaguardia-da-contattare.xlsx')
wb.save(out); import collections
# v1.93.0: stesso contenuto in JSON per la scheda del Comune e la mappa (dati/salvaguardia-comuni.json)
J = {}
for x in righe.values():
    sg = SG.get(x['regione']) or {}; e1 = sg.get('2025-2026') or {}; e2 = sg.get('2027-2028') or {}; a = (x.get('albo') or {}).get('atto') or {}
    J[x['ipa']] = {'gruppo': x['gruppo'], 'evidenza': x['evidenza'], 'fornitori': (x.get('albo') or {}).get('fornitori') or {},
                   'atto': {k: a.get(k) for k in ('numero', 'data', 'oggetto', 'link')} if a else None,
                   'siope12mesi': x.get('siope12mesi'), 'ultimoPagamento': x.get('ultimoPagamento') or '',
                   'esercente2025_26': e1.get('esercente'), 'omega2025_26': e1.get('omega'), 'esercente2027_28': e2.get('esercente'), 'omega2027_28': e2.get('omega'),
                   'cambia2027': bool(e1) and e1.get('esercente') != e2.get('esercente')}
json.dump({'aggiornato': datetime.datetime.now().isoformat(timespec='minutes'), 'gruppi': {'A': 'salvaguardia scritta nelle determine dell\'albo', 'B': 'paga l\'esercente della salvaguardia della regione, senza CIG di fornitura dal 2023', 'C': 'CIG ANAC di energia elettrica con «salvaguardia» nell\'oggetto'},
           'fonti': 'SIOPE 1.03.02.05.004; ANAC CIG/SmartCIG 2019–2025; albi pretori; esiti Acquirente Unico 25/11/2024 e 25/11/2026', 'comuni': J},
          open(os.path.join(DATI, 'salvaguardia-comuni.json'), 'w'), ensure_ascii=False)
print(out, len(righe), collections.Counter(x['gruppo'] for x in righe.values()), collections.Counter(x['dimensione'] for x in righe.values()))
