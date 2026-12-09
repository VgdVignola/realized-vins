"""VinS Realized · Elenco di lavoro XLSX di tutti i Comuni della regione (REGIONE=campania|basilicata) con punteggio, spesa per abitante e criteri di valutazione.
Foglio «Lista di lavoro» ordinato per punteggio (con colonne da compilare: stato, data contatto, esito, prossima azione),
un foglio per provincia, «Criteri» (come si calcola il punteggio) e «Fonti». Uso: python3 lista_lavoro_xlsx.py [cartella]"""
import json, os, sys, datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.utils import get_column_letter
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OGGI = datetime.date.today().isoformat()
REGIONE = os.environ.get('REGIONE', 'campania').lower(); NOME_REG = {'emilia': 'Emilia-Romagna', 'piemonte': 'Piemonte', 'valledaosta': 'Valle d’Aosta', 'lombardia': 'Lombardia', 'trentino': 'Trentino-Alto Adige', 'veneto': 'Veneto', 'friuli': 'Friuli-Venezia Giulia', 'liguria': 'Liguria', 'sicilia': 'Sicilia', 'sardegna': 'Sardegna'}.get(REGIONE, REGIONE.capitalize())
PROVS = {'piemonte': [('TO', 'Torino'), ('VC', 'Vercelli'), ('NO', 'Novara'), ('CN', 'Cuneo'), ('AT', 'Asti'), ('AL', 'Alessandria'), ('BI', 'Biella'), ('VB', 'Verbano-Cusio-Ossola')], 'valledaosta': [('AO', 'Aosta')], 'lombardia': [('VA', 'Varese'), ('CO', 'Como'), ('SO', 'Sondrio'), ('MI', 'Milano'), ('BG', 'Bergamo'), ('BS', 'Brescia'), ('PV', 'Pavia'), ('CR', 'Cremona'), ('MN', 'Mantova'), ('LC', 'Lecco'), ('LO', 'Lodi'), ('MB', 'Monza e Brianza')], 'trentino': [('BZ', 'Bolzano'), ('TN', 'Trento')], 'veneto': [('VR', 'Verona'), ('VI', 'Vicenza'), ('BL', 'Belluno'), ('TV', 'Treviso'), ('VE', 'Venezia'), ('PD', 'Padova'), ('RO', 'Rovigo')], 'friuli': [('UD', 'Udine'), ('GO', 'Gorizia'), ('TS', 'Trieste'), ('PN', 'Pordenone')], 'liguria': [('IM', 'Imperia'), ('SV', 'Savona'), ('GE', 'Genova'), ('SP', 'La Spezia')], 'sicilia': [('TP', 'Trapani'), ('PA', 'Palermo'), ('ME', 'Messina'), ('AG', 'Agrigento'), ('CL', 'Caltanissetta'), ('EN', 'Enna'), ('CT', 'Catania'), ('RG', 'Ragusa'), ('SR', 'Siracusa')], 'sardegna': [('SS', 'Sassari'), ('OT', 'Gallura Nord-Est Sardegna'), ('NU', 'Nuoro'), ('OR', 'Oristano'), ('OG', 'Ogliastra'), ('VS', 'Medio Campidano'), ('CA', 'Cagliari'), ('CI', 'Sulcis Iglesiente')], 'toscana': [('MS', 'Massa-Carrara'), ('LU', 'Lucca'), ('PT', 'Pistoia'), ('FI', 'Firenze'), ('LI', 'Livorno'), ('PI', 'Pisa'), ('AR', 'Arezzo'), ('SI', 'Siena'), ('GR', 'Grosseto'), ('PO', 'Prato')], 'emilia': [('PC', 'Piacenza'), ('PR', 'Parma'), ('RE', 'Reggio Emilia'), ('MO', 'Modena'), ('BO', 'Bologna'), ('FE', 'Ferrara'), ('RA', 'Ravenna'), ('FC', 'Forlì-Cesena'), ('RN', 'Rimini')], 'marche': [('PU', 'Pesaro e Urbino'), ('AN', 'Ancona'), ('MC', 'Macerata'), ('AP', 'Ascoli Piceno'), ('FM', 'Fermo')], 'umbria': [('PG', 'Perugia'), ('TR', 'Terni')], 'campania': [('NA', 'Napoli'), ('SA', 'Salerno'), ('CE', 'Caserta'), ('AV', 'Avellino'), ('BN', 'Benevento')], 'basilicata': [('PZ', 'Potenza'), ('MT', 'Matera')], 'molise': [('CB', 'Campobasso'), ('IS', 'Isernia')], 'calabria': [('CS', 'Cosenza'), ('CZ', 'Catanzaro'), ('RC', 'Reggio Calabria'), ('KR', 'Crotone'), ('VV', 'Vibo Valentia')], 'puglia': [('BA', 'Bari'), ('BT', 'Barletta-Andria-Trani'), ('BR', 'Brindisi'), ('FG', 'Foggia'), ('LE', 'Lecce'), ('TA', 'Taranto')], 'lazio': [('RM', 'Roma'), ('LT', 'Latina'), ('FR', 'Frosinone'), ('VT', 'Viterbo'), ('RI', 'Rieti')], 'abruzzo': [('AQ', 'L’Aquila'), ('TE', 'Teramo'), ('PE', 'Pescara'), ('CH', 'Chieti')]}[REGIONE]
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(QUI), 'studi', NOME_REG)
j = lambda n, d: json.load(open(os.path.join(DATI, n))) if os.path.exists(os.path.join(DATI, n)) else d
R = {c['ipa']: c for c in j('rubrica-comuni.json', {'comuni': []})['comuni']}
E = j('energia-comuni.json', {}).get('comuni', {}); PIPE = j('realized-pipeline.json', {})
import monitoraggio_realized as MR
import canale_acquisto as CA
MANC = {x['ipa']: x for x in MR.mancanti()}
FASI = {'da_contattare': 'Da contattare', 'contattato': 'Contattato', 'incontro': 'Incontro', 'documenti': 'Documenti ricevuti', 'analisi': 'Analisi presentata', 'atto': 'Atto in corso', 'attivo': 'Cliente attivo', 'scartato': 'Non interessato'}
righe = []
for P in [x[0] for x in PROVS]:
    st = {r['Comune']: r for r in j(f'studio-{P}.json', {'righe': []})['righe']}
    for c in [x for x in R.values() if x['provincia'] == P]:
        s = st.get(c['nome'], {}); e = E.get(c['ipa'], {}); k = c['ruoliChiave']; tec = (k['tecnico'] or [{}])[0]; rag = (k['tesoreria'] or [{}])[0]
        uf = c['uffici']; sito = {}
        try: sito = json.load(open(os.path.join(DATI, 'rubrica-siti', c['ipa'] + '.json')))
        except Exception: pass
        def ml(u): return ', '.join(dict.fromkeys(x for x in [u.get('mail'), u.get('mailResponsabile'), u.get('pec')] if x))
        prot = next((u for u in uf if 'protocollo' in u['nome'].lower()), {})
        mailsito = list(dict.fromkeys(m['mail'].lower() for m in sito.get('mail', []) if m.get('mail')))
        com = k['commissari']; sin = k['sindaco'] or {}
        sp = e.get('siope', {}); mesi = sorted((a_, m_) for a_ in sp for m_ in sp[a_] if sp[a_][m_])
        um, imp_um = (f'{mesi[-1][0]}-{mesi[-1][1]}', sp[mesi[-1][0]][mesi[-1][1]]) if mesi else ('', None)
        try: cen = (json.load(open(os.path.join(DATI, 'rubrica-siti', c['ipa'] + '.json'))).get('centralino') or [{}])[0].get('numero', '')
        except Exception: cen = ''
        p = PIPE.get(c['id'], {}); ultima = (sorted(p.get('attivita', []), key=lambda a: a['data']) or [{}])[-1]
        tot = e.get('totali', {})
        righe.append({'Provincia': P, 'Comune': c['nome'], 'Punteggio': (c.get('buonComune') or {}).get('punteggio', 0), 'Abitanti': c['abitanti'],
            'Energia 2023 €': tot.get('2023'), 'Energia 2024 €': tot.get('2024') or c['energia']['siope2024'], 'Energia 2025 €': tot.get('2025') or c['energia']['siope2025'],
            'Energia 2026 € (parziale)': tot.get('2026'), '€ per abitante 2024': s.get('€/abitante 2024'), 'Ultimo mese SIOPE': um, 'Importo ultimo mese €': imp_um,
            'IVA energia': '22% · split payment', 'Imponibile stimato 2024 € (÷1,22)': round((tot.get('2024') or c['energia']['siope2024'] or 0) / 1.22, 2) or None,
            'Fornitore (ultimo CIG)': e.get('fornitoreUltimo', ''), 'Consip': 'sì' if e.get('consip') else '', 'N. contratti energia 2023–25': e.get('nContrattiEE', 0),
            'Scadenza stimata': e.get('prossimaScadenza', ''), **(lambda q: {'Come compra (ANAC)': q['canaleNome'], 'Affidamenti diretti 2023–25 (n.)': q['nAffDiretti'], 'Affidamento diretto max €': q['maxAffDiretto'] or None, 'Convenzioni/AQ (n.)': q['nConvenzioni'], 'Gare (n.)': q['nGare'], 'CUC / centrale di committenza': ', '.join(q['stazioniCUC']) or ('sì' if q['cuc'] else ''), 'Qualificazione ANAC': CA.qualifica(c['cf'])['testo'], 'Livello ANAC servizi/forniture': CA.qualifica(c['cf'])['livelloSF'] or 'non qualificata', 'Come rivolgersi': q['comeRivolgersi']})(CA.profilo(e)), 'Contratti illuminazione/servizio luce': e.get('nLuce', 0), 'Progetti OpenCUP energia': s.get('Progetti OpenCUP', 0),
            'Commissariato': 'sì' if com else '', 'Sindaco': sin.get('nome', ''), 'Data elezione': sin.get('elezione', '') or (com[0].get('elezione', '') if com else ''),
            'Commissario / Commissione': ', '.join(x['nome'] for x in com), 'Tipo commissariamento': ', '.join(dict.fromkeys(x.get('carica', '') for x in com)),
            'Data nomina commissario': min((x.get('inCarica', '') for x in com), default=''), 'Vicesindaco': (k['vicesindaco'] or {}).get('nome', ''),
            'Resp. Ufficio tecnico': tec.get('responsabile', ''), 'Tel. tecnico': tec.get('telefono', ''), 'Mail/PEC tecnico': ml(tec), 'Resp. Ragioneria': rag.get('responsabile', ''), 'Tel. ragioneria': rag.get('telefono', ''), 'Mail/PEC ragioneria': ml(rag),
            'Centralino': cen, 'PEC': c['pec'], 'Mail/PEC protocollo': ml(prot) or c['pec'], 'Mail dal sito del Comune': ', '.join(mailsito[:6]), 'Sito': c['sito'], 'Dati mancanti (n.)': len(MANC.get(c['ipa'], {}).get('mancanti', [])),
            'Perché (punteggio)': ' · '.join((c.get('buonComune') or {}).get('perche', [])), 'Note energia': ' | '.join(e.get('note', [])),
            'Fase VinS': FASI.get(p.get('fase', 'da_contattare'), ''), 'Ultima attività': f"{ultima.get('data', '')} {ultima.get('tipo', '')} {ultima.get('esito', '')}".strip(),
            'STATO LISTA (compilare)': '', 'Data contatto': '', 'Esito': '', 'Prossima azione': ''})
righe.sort(key=lambda r: -r['Punteggio'])
for i, r in enumerate(righe, 1): r['N. globale'] = i
for P in [x[0] for x in PROVS]:
    for i, r in enumerate([x for x in righe if x['Provincia'] == P], 1): r['N. in provincia'] = i
COLS = ['N. globale', 'N. in provincia'] + [k for k in righe[0] if k not in ('N. globale', 'N. in provincia')]
BLU, GIALLO = PatternFill('solid', fgColor='0B1FD6'), PatternFill('solid', fgColor='FFF3C4')
LARG = {'Commissario / Commissione': 30, 'Tipo commissariamento': 24, 'Mail/PEC tecnico': 34, 'Mail/PEC ragioneria': 34, 'Mail/PEC protocollo': 34, 'Mail dal sito del Comune': 50, 'IVA energia': 18, 'Comune': 26, 'Perché (punteggio)': 70, 'Note energia': 60, 'Sindaco / Commissario': 24, 'Fornitore (ultimo CIG)': 24, 'PEC': 30, 'Sito': 28, 'Ultima attività': 30, 'Prossima azione': 30, 'Esito': 30}

def foglio(ws, L):
    ws.append(COLS)
    for r in L: ws.append([r.get(c) for c in COLS])
    for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = BLU; c.alignment = Alignment(wrap_text=True, vertical='center')
    ws.row_dimensions[1].height = 42; ws.freeze_panes = 'D2'; ws.auto_filter.ref = ws.dimensions
    for i, c in enumerate(COLS, 1):
        L_ = get_column_letter(i); ws.column_dimensions[L_].width = LARG.get(c, 13)
        if c.endswith('€') or '€ (' in c:
            for cell in ws[L_][1:]: cell.number_format = '#,##0 €'
        if c == '€ per abitante 2024':
            for cell in ws[L_][1:]: cell.number_format = '0.0'
        if c.startswith(('STATO', 'Data contatto', 'Esito', 'Prossima')):
            for cell in ws[L_][1:]: cell.fill = GIALLO
    n = len(L) + 1
    ARANCIO = PatternFill('solid', fgColor='FCE4D6'); ROSSO = PatternFill('solid', fgColor='F4B183')
    ic = COLS.index('Commissariato')
    for row in ws.iter_rows(min_row=2, max_row=n):
        if row[ic].value == 'sì':
            for cell in row:
                if cell.fill != GIALLO: cell.fill = ARANCIO
            for nome in ('Commissariato', 'Commissario / Commissione', 'Data nomina commissario', 'Tipo commissariamento'): row[COLS.index(nome)].fill = ROSSO
    CF = {'Affidamento diretto': 'C6EFCE', 'Consip / convenzione': 'DDEBF7', 'Gare / CUC': 'FFE699', 'Nessun CIG energia': 'D9D9D9'}
    if 'Come compra (ANAC)' in COLS:
        ia = COLS.index('Come compra (ANAC)'); ib = COLS.index('Come rivolgersi')
        for row in ws.iter_rows(min_row=2, max_row=n):
            f = CF.get(row[ia].value)
            if f: row[ia].fill = PatternFill('solid', fgColor=f); row[ia].font = Font(bold=True)
            row[ib].alignment = Alignment(wrap_text=True, vertical='top')
        ws.column_dimensions[get_column_letter(ib + 1)].width = 70
    col = lambda nome: get_column_letter(COLS.index(nome) + 1)
    ws.conditional_formatting.add(f"{col('Punteggio')}2:{col('Punteggio')}{n}", ColorScaleRule(start_type='min', start_color='F8696B', mid_type='percentile', mid_value=50, mid_color='FFEB84', end_type='max', end_color='63BE7B'))
    ws.conditional_formatting.add(f"{col('€ per abitante 2024')}2:{col('€ per abitante 2024')}{n}", DataBarRule(start_type='min', end_type='max', color='1E88E5'))
    ws.conditional_formatting.add(f"{col('Energia 2024 €')}2:{col('Energia 2024 €')}{n}", DataBarRule(start_type='min', end_type='max', color='0B1FD6'))

wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Lista di lavoro'; foglio(ws, righe)
for P, nome in PROVS:
    foglio(wb.create_sheet(nome), [r for r in righe if r['Provincia'] == P])
cr = wb.create_sheet('Criteri')
for x in [['Criterio', 'Effetto sul punteggio', 'Fonte'],
          ['Spesa per energia elettrica 2024', '+1 punto ogni 25.000 € (massimo 30)', 'SIOPE'],
          ['Spesa per abitante oltre il 120% della mediana provinciale', '+15', 'SIOPE + ISTAT'],
          ['Contratto in scadenza entro 12 mesi', '+20', 'ANAC (data + durata prevista, stimata)'],
          ['Contratto stimato scaduto (possibile proroga)', '+15', 'ANAC'],
          ['Nessun contratto energia 2023–2025 trovato', '+10 (verificare come compra)', 'ANAC'],
          ['Mesi senza pagamenti (arretrati/conguagli)', '+5', 'SIOPE'],
          ['Ufficio tecnico con telefono', '+5', 'Indice PA'],
          ['Adesione Consip', '−5 (resta un cliente: controllo fatture e back office)', 'ANAC'],
          ['Contratti su illuminazione pubblica / servizio luce', '−5 (verificare canone con energia inclusa)', 'ANAC'],
          ['Comune commissariato', '−10', 'Ministero dell’Interno'],
          ['', '', ''],
          ['Come compra · Affidamento diretto (verde)', 'Compra da solo con affidamenti diretti. Servizi e forniture sotto 140.000 €: affidamento diretto (art. 50 c.1 lett. b D.Lgs. 36/2023) senza qualificazione (art. 62 c.1). Rivolgersi al responsabile del settore/RUP; serve determina con CIG.', 'D.Lgs. 36/2023; ANAC CIG 2023–2025'],
          ['Come compra · Consip / convenzione (azzurro)', 'Energia in convenzione Consip o accordo quadro. Obbligo/facoltà da DL 95/2012 art. 1 c. 7: deroga solo con prezzi inferiori almeno del 2%. Argomento: controllo fatture e confronto prezzi; l’incarico di analisi resta affidabile direttamente sotto 140.000 €.', 'DL 95/2012; ANAC'],
          ['Come compra · Gare / CUC (giallo)', 'Usa gare o centrale unica di committenza/Unione. Sopra 140.000 € (servizi) serve stazione appaltante qualificata o CUC/soggetto aggregatore (So.Re.Sa. per la Campania). Coinvolgere RUP e CUC.', 'D.Lgs. 36/2023 art. 62-63'],
          ['Come compra · Nessun CIG energia (grigio)', 'Nessun CIG energia 2023–2025: proroga di contratto vecchio, salvaguardia o acquisto tramite altro ente. Prima domanda: fornitore e atto.', 'ANAC'],
          ['Qualificazione ANAC', 'Da elenco pubblico ANAC delle SA qualificate (scaricato il 20/11/2026). Servizi e forniture: SF1 senza limiti, SF2 fino a 5 mln €, SF3 fino a 750.000 €; lavori L1/L2/L3. Non qualificata: da sola solo sotto 140.000 € (servizi/forniture) e 500.000 € (lavori), art. 62 D.Lgs. 36/2023; sopra tramite CUC o soggetto aggregatore.', 'https://portale-servizi.anticorruzione.it/qualificazione'],
          ['Righe arancioni', 'Comune commissariato: le colonne del commissario sono in arancio scuro, con data di nomina (Ministero dell’Interno)', ''],
          ['IVA sull’energia elettrica · aliquota', '22% (ordinaria). Il 10% vale solo per usi domestici/condomìni residenziali e imprese estrattive, agricole e manifatturiere (DPR 633/72, Tab. A, parte III, n. 103): non per edifici comunali né illuminazione pubblica (anche i fornitori, es. Enel e ASM Benevento, indicano «illuminazione pubblica 22%»). L’IVA si calcola anche sulle accise. Eccezione: utenze di attività commerciali del Comune (es. lampade votive, farmacia) possono avere trattamento diverso — verificare in fattura.', 'DPR 633/72; tabelle imposte Enel, ASM Benevento'],
          ['IVA · split payment', 'Il Comune paga al fornitore l’imponibile e versa l’IVA all’Erario (art. 17-ter DPR 633/72). Prorogato fino al 30/06/2029 (Decisione di esecuzione UE 2026/1728 del 10/07/2026; comunicato MEF 30/06/2026).', 'MEF; Consiglio UE'],
          ['IVA · importi SIOPE', 'Il mandato si emette per l’importo LORDO (imponibile + IVA) sul codice di spesa 1.03.02.05.004; la quota IVA è trattenuta con reversale e poi versata all’Erario con mandato di tipo «IVA» sulle partite di giro. Quindi gli importi SIOPE di questa lista comprendono l’IVA: «Imponibile stimato» = importo ÷ 1,22 (accise comprese nell’imponibile). Controllo consigliato: confrontare una fattura reale con il mese SIOPE corrispondente.', 'AgID · Linee guida OPI / SIOPE+'],
          ['Come usare la lista', 'Ordine «N. globale» o «N. in provincia»; compilare le colonne gialle; riportare in VinS (Rubrica › fascicolo) data, esito e prossima azione.', ''],
          ['Attenzione', 'Scadenze stimate e «nessun contratto trovato» sono indizi da verificare al telefono, non certezze.', '']]:
    cr.append(x)
cr.column_dimensions['A'].width = 55; cr.column_dimensions['B'].width = 70; cr.column_dimensions['C'].width = 35
for c in cr[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = BLU
fo = wb.create_sheet('Fonti')
for x in ['Indice PA (enti e uffici) · 19/11/2026', 'Ministero dell’Interno · anagrafe amministratori al 24/08/2026', 'ISTAT · popolazione al 1/1/2025',
          'SIOPE · pagamenti energia elettrica (cod. 1.03.02.05.004) 2023 → 12/11/2026', 'ANAC · CIG e SmartCIG 2023–2025, aggiudicatari al 1/11/2026', 'OpenCUP · progetti al 1/11/2026',
          'Siti dei Comuni · letti il 19/11/2026', f'Elaborazione VinS Realized · {OGGI}']: fo.append([x])
fo.column_dimensions['A'].width = 90
os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, f'{OGGI}_Lista-di-lavoro-Comuni-{NOME_REG}.xlsx'); wb.save(p); print(p, len(righe))
