"""VinS Realized · Rubrica dei Comuni della Campania a cascata (Provincia → Comune → organi / uffici → persone).
Unisce fonti ufficiali e scrive dati/rubrica-comuni.json. Ogni dato porta fonte, link e data di aggiornamento.

Fonti (cartella passata come argomento, scaricate dai siti ufficiali):
  enti.csv                    Indice PA · Enti (PEC, sito, indirizzo, responsabile legale)
  uo.xlsx                     Indice PA · Unità organizzative (uffici, responsabili, telefoni, mail)
  ammcom.csv                  Ministero dell'Interno · Anagrafe amministratori comunali (sindaco, vicesindaco, giunta, date)
  posas/POSAS_2025_it_Comuni.csv   ISTAT · popolazione al 1/1/2025
  siope_energia.json          SIOPE · pagamenti per energia elettrica (cod. 1.03.02.05.004) 2024 e 2025
Uso: python3 rubrica_comuni.py <cartella-fonti>"""
import csv, json, os, re, sys, collections, datetime
import openpyxl

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
F = sys.argv[1]
# Regione da elaborare: variabile d'ambiente REGIONE (campania = predefinita; basilicata aggiunge PZ e MT senza toccare la Campania)
SOLO_IPA = os.environ.get('SOLO_IPA', '')      # aggiorna UN solo Comune (codice IPA), lasciando intatti gli altri
REGIONE = os.environ.get('REGIONE', 'campania').lower()
REGIONI = {'campania': ({'061': 'CE', '062': 'BN', '063': 'NA', '064': 'AV', '065': 'SA'}, '15', 'Campania'),
           'basilicata': ({'076': 'PZ', '077': 'MT'}, '17', 'Basilicata'),
           'molise': ({'070': 'CB', '094': 'IS'}, '14', 'Molise'),
           'calabria': ({'078': 'CS', '079': 'CZ', '080': 'RC', '101': 'KR', '102': 'VV'}, '18', 'Calabria'),
           'puglia': ({'071': 'FG', '072': 'BA', '073': 'TA', '074': 'BR', '075': 'LE', '110': 'BT'}, '16', 'Puglia'),
           'lazio': ({'056': 'VT', '057': 'RI', '058': 'RM', '059': 'LT', '060': 'FR'}, '12', 'Lazio'),
           'abruzzo': ({'066': 'AQ', '067': 'TE', '068': 'PE', '069': 'CH'}, '13', 'Abruzzo'),
           'umbria': ({'054': 'PG', '055': 'TR'}, '10', 'Umbria'),
           'marche': ({'041': 'PU', '042': 'AN', '043': 'MC', '044': 'AP', '109': 'FM'}, '11', 'Marche'),
           'toscana': ({'045': 'MS', '046': 'LU', '047': 'PT', '048': 'FI', '049': 'LI', '050': 'PI', '051': 'AR', '052': 'SI', '053': 'GR', '100': 'PO'}, '09', 'Toscana'),
           'emilia': ({'033': 'PC', '034': 'PR', '035': 'RE', '036': 'MO', '037': 'BO', '038': 'FE', '039': 'RA', '040': 'FC', '099': 'RN'}, '08', 'Emilia-Romagna'),
           'piemonte': ({'001': 'TO', '002': 'VC', '003': 'NO', '004': 'CN', '005': 'AT', '006': 'AL', '096': 'BI', '103': 'VB'}, '01', 'Piemonte'),
           'valledaosta': ({'007': 'AO'}, '02', 'Valle d’Aosta'),
           'lombardia': ({'012': 'VA', '013': 'CO', '014': 'SO', '015': 'MI', '016': 'BG', '017': 'BS', '018': 'PV', '019': 'CR', '020': 'MN', '097': 'LC', '098': 'LO', '108': 'MB'}, '03', 'Lombardia'),
           'trentino': ({'021': 'BZ', '022': 'TN'}, '04', 'Trentino-Alto Adige'),
           'veneto': ({'023': 'VR', '024': 'VI', '025': 'BL', '026': 'TV', '027': 'VE', '028': 'PD', '029': 'RO'}, '05', 'Veneto'),
           'friuli': ({'030': 'UD', '031': 'GO', '032': 'TS', '093': 'PN'}, '06', 'Friuli-Venezia Giulia'),
           'liguria': ({'008': 'IM', '009': 'SV', '010': 'GE', '011': 'SP'}, '07', 'Liguria'),
           'sicilia': ({'081': 'TP', '082': 'PA', '083': 'ME', '084': 'AG', '085': 'CL', '086': 'EN', '087': 'CT', '088': 'RG', '089': 'SR'}, '19', 'Sicilia'),
           'sardegna': ({'112': 'SS', '113': 'OT', '114': 'NU', '115': 'OR', '116': 'OG', '117': 'VS', '118': 'CA', '119': 'CI'}, '20', 'Sardegna')}
PROV, COD_REGIONE, NOME_REGIONE = REGIONI[REGIONE]
NOMI_PROV = {'TO': 'Torino', 'VC': 'Vercelli', 'NO': 'Novara', 'CN': 'Cuneo', 'AT': 'Asti', 'AL': 'Alessandria', 'BI': 'Biella', 'VB': 'Verbano-Cusio-Ossola', 'AO': 'Aosta', 'VA': 'Varese', 'CO': 'Como', 'SO': 'Sondrio', 'MI': 'Milano', 'BG': 'Bergamo', 'BS': 'Brescia', 'PV': 'Pavia', 'CR': 'Cremona', 'MN': 'Mantova', 'LC': 'Lecco', 'LO': 'Lodi', 'MB': 'Monza e Brianza', 'BZ': 'Bolzano', 'TN': 'Trento', 'VR': 'Verona', 'VI': 'Vicenza', 'BL': 'Belluno', 'TV': 'Treviso', 'VE': 'Venezia', 'PD': 'Padova', 'RO': 'Rovigo', 'UD': 'Udine', 'GO': 'Gorizia', 'TS': 'Trieste', 'PN': 'Pordenone', 'IM': 'Imperia', 'SV': 'Savona', 'GE': 'Genova', 'SP': 'La Spezia', 'TP': 'Trapani', 'PA': 'Palermo', 'ME': 'Messina', 'AG': 'Agrigento', 'CL': 'Caltanissetta', 'EN': 'Enna', 'CT': 'Catania', 'RG': 'Ragusa', 'SR': 'Siracusa', 'SS': 'Sassari', 'OT': 'Gallura Nord-Est Sardegna', 'NU': 'Nuoro', 'OR': 'Oristano', 'OG': 'Ogliastra', 'VS': 'Medio Campidano', 'CA': 'Cagliari', 'CI': 'Sulcis Iglesiente', 'MS': 'Massa-Carrara', 'LU': 'Lucca', 'PT': 'Pistoia', 'FI': 'Firenze', 'LI': 'Livorno', 'PI': 'Pisa', 'AR': 'Arezzo', 'SI': 'Siena', 'GR': 'Grosseto', 'PO': 'Prato', 'PC': 'Piacenza', 'PR': 'Parma', 'RE': 'Reggio Emilia', 'MO': 'Modena', 'BO': 'Bologna', 'FE': 'Ferrara', 'RA': 'Ravenna', 'FC': 'Forlì-Cesena', 'RN': 'Rimini', 'PU': 'Pesaro e Urbino', 'AN': 'Ancona', 'MC': 'Macerata', 'AP': 'Ascoli Piceno', 'FM': 'Fermo', 'PG': 'Perugia', 'TR': 'Terni', 'NA': 'Napoli', 'SA': 'Salerno', 'CE': 'Caserta', 'AV': 'Avellino', 'BN': 'Benevento', 'PZ': 'Potenza', 'MT': 'Matera', 'CB': 'Campobasso', 'IS': 'Isernia', 'CS': 'Cosenza', 'CZ': 'Catanzaro', 'RC': 'Reggio Calabria', 'KR': 'Crotone', 'VV': 'Vibo Valentia', 'FG': 'Foggia', 'BA': 'Bari', 'TA': 'Taranto', 'BR': 'Brindisi', 'LE': 'Lecce', 'BT': 'Barletta-Andria-Trani', 'VT': 'Viterbo', 'RI': 'Rieti', 'RM': 'Roma', 'LT': 'Latina', 'FR': 'Frosinone', 'AQ': 'L’Aquila', 'TE': 'Teramo', 'PE': 'Pescara', 'CH': 'Chieti'}
OGGI = datetime.date.today().isoformat()
LINK = {'ipa': 'https://www.indicepa.gov.it/ipa-portale/consultazione/indirizzo-sede/ricerca-ente?#',
        'ipa_dati': 'https://indicepa.gov.it/ipa-dati/',
        'ammcom': 'https://dait.interno.gov.it/elezioni/open-data/amministratori-locali-in-carica',
        'istat': 'https://demo.istat.it/app/?i=POS&l=it',
        'siope': 'https://www.siope.it/Siope/'}

# Ruoli degli uffici che interessano a Realized (parole chiave sulla descrizione IPA)
RUOLI = [
    ('tecnico',    '🔧 Ufficio tecnico',        r'tecnic|lavori pubblic|ll\.?\s?pp|manutenz|patrimonio|urbanistic|edilizia|ambiente|energi|opere pubbl|territorio|ecolog'),
    ('tesoreria',  '💶 Ragioneria / tesoreria', r'finanz|ragioner|bilancio|contabil|tesor|tribut|economat|entrate|provveditor|programmazione econ'),
    ('fatture',    '🧾 Ufficio fatture (SDI)',  r'uff_efatturapa|fatturazione'),
    ('segreteria', '📋 Segreteria / AA.GG.',    r'segreter|affari general|amministrativ|protocollo|staff del sindaco|gabinetto|servizi general'),
    ('centralino', '☎ Centralino / URP',        r'centralin|urp|relazioni con il pubblico|informazion'),
]

def norm_tel(t):
    t = re.sub(r'[^\d+]', '', str(t or ''))
    if not t: return ''
    if t.startswith('0039'): t = '+39' + t[4:]
    if not t.startswith('+') and len(t) >= 6: t = '+39' + t
    return t

def data_it(d):
    m = re.match(r'(\d\d)/(\d\d)/(\d{4})', d or '')
    return f'{m[3]}-{m[2]}-{m[1]}' if m else (d or '')

# ---------- 1. Enti (IPA)
enti = {}
for r in csv.DictReader(open(os.path.join(F, 'enti.csv'), encoding='utf-8')):
    pr = PROV.get((r['Codice_comune_ISTAT'] or '')[:3])
    if r['Codice_Categoria'] != 'L6' or not pr or not (r['Denominazione_ente'].lower().startswith('comune') or r['Denominazione_ente'].lower() == 'roma capitale') or (SOLO_IPA and r['Codice_IPA'] != SOLO_IPA): continue
    pec = next((r[f'Mail{i}'] for i in range(1, 6) if r[f'Tipo_Mail{i}'] == 'Pec' and r[f'Mail{i}']), '')
    mail = next((r[f'Mail{i}'] for i in range(1, 6) if r[f'Tipo_Mail{i}'] != 'Pec' and r[f'Mail{i}']), '')
    nome = re.sub(r'^Comune (di |d\')', '', r['Denominazione_ente'].strip(), flags=re.I).strip()
    if nome.lower() == 'roma capitale': nome = 'Roma'
    sito = r['Sito_istituzionale'].strip()
    if sito and not sito.startswith('http'): sito = 'https://' + sito
    enti[r['Codice_IPA']] = {
        'id': 'pr-ipa-' + r['Codice_IPA'], 'ipa': r['Codice_IPA'], 'nome': nome, 'denominazione': r['Denominazione_ente'].strip(),
        'provincia': pr, 'nomeProvincia': NOMI_PROV[pr], 'regione': NOME_REGIONE, 'istat': r['Codice_comune_ISTAT'], 'cf': r['Codice_fiscale_ente'],
        'indirizzo': r['Indirizzo'], 'cap': r['CAP'], 'pec': pec, 'mail': mail, 'sito': sito,
        'responsabileIPA': {'nome': (r['Nome_responsabile'] + ' ' + r['Cognome_responsabile']).strip().title(), 'titolo': r['Titolo_responsabile']},
        'aggiornatoIPA': r['Data_aggiornamento'], 'organi': [], 'uffici': [], 'note': [],
        'fonti': [{'nome': 'Indice PA · Ente', 'link': LINK['ipa'].rstrip('#').rstrip('?') + '', 'chiave': 'Codice IPA: ' + r['Codice_IPA'], 'aggiornato': r['Data_aggiornamento'], 'letto': OGGI}],
    }

# ---------- 2. Uffici (IPA unità organizzative)
ws = openpyxl.load_workbook(os.path.join(F, 'uo.xlsx'), read_only=True).active
it = ws.iter_rows(values_only=True); h = list(next(it)); I = {k: i for i, k in enumerate(h)}
for r in it:
    e = enti.get(r[I['Codice_IPA']])
    if not e: continue
    g = lambda k: (r[I[k]] or '') if r[I[k]] is not None else ''
    desc = str(g('Descrizione_uo')).strip()
    ruoli = [k for k, _, rx in RUOLI if re.search(rx, desc, re.I)]
    mails = [(g(f'Mail{i}'), g(f'Tipo_Mail{i}')) for i in (1, 2, 3) if g(f'Mail{i}')]
    e['uffici'].append({
        'codice': g('Codice_uni_uo'), 'padre': g('Codice_uni_uo_padre'), 'nome': desc, 'ruoli': ruoli,
        'responsabile': (str(g('Nome_responsabile')) + ' ' + str(g('Cognome_responsabile'))).strip().title(),
        'mailResponsabile': g('Mail_responsabile'), 'telResponsabile': norm_tel(g('Telefono_responsabile')),
        'telefono': norm_tel(g('Telefono')), 'indirizzo': g('Indirizzo'), 'cap': g('CAP'),
        'mail': next((m for m, t in mails if t != 'Pec'), ''), 'pec': next((m for m, t in mails if t == 'Pec'), ''),
        'url': g('Url'), 'aggiornato': str(g('Data_aggiornamento'))[:10], 'fonte': 'Indice PA · Unità organizzative'})
for e in enti.values():
    e['fonti'].append({'nome': 'Indice PA · Unità organizzative (uffici)', 'link': LINK['ipa_dati'] + 'dataset/unita-organizzative', 'aggiornato': max([u['aggiornato'] for u in e['uffici']] or ['']), 'letto': OGGI})

# ---------- 3. Organi (Ministero dell'Interno)
righe = list(csv.reader(open(os.path.join(F, 'ammcom.csv'), encoding='utf-8-sig'), delimiter=';'))
agg_amm = re.sub(r'[^0-9/]', '', righe[1][0]) if len(righe) > 1 else ''
hh = righe[2]; per_nome = {}
for e in enti.values(): per_nome[(e['provincia'], re.sub(r'[^a-z]', '', e['nome'].lower()))] = e
for x in righe[3:]:
    if len(x) != len(hh): continue
    a = dict(zip(hh, x))
    if a['codice_regione'] != COD_REGIONE: continue
    e = per_nome.get((a['sigla_provincia'], re.sub(r'[^a-z]', '', a['denominazione_comune'].lower())))
    if not e: continue
    carica, inc = a['descrizione_carica'], a['incarico']
    if carica.startswith('Consigliere') and not inc: continue          # i consiglieri semplici non servono
    e['organi'].append({'carica': carica, 'incarico': inc, 'nome': (a['nome'] + ' ' + a['cognome']).title(),
                        'elezione': data_it(a['data_elezione']), 'inCarica': data_it(a['data_entrata_in_carica']),
                        'lista': a.get('lista_appartenenza/collegamento', ''), 'fonte': 'Ministero dell’Interno · Anagrafe amministratori'})
for e in enti.values():
    e['fonti'].append({'nome': 'Ministero dell’Interno · Anagrafe amministratori comunali', 'link': LINK['ammcom'], 'aggiornato': data_it(agg_amm), 'letto': OGGI})

# ---------- 4. Popolazione (ISTAT)
pop = collections.Counter()
for r in csv.reader(open(os.path.join(F, 'posas', 'POSAS_2025_it_Comuni.csv'), encoding='utf-8-sig'), delimiter=';'):
    if len(r) > 3 and r[0].isdigit() and r[2] != '999': pop[r[0]] += int(r[-1])
for e in enti.values():
    e['abitanti'] = pop.get(e['istat'], 0)
    e['fonti'].append({'nome': 'ISTAT · popolazione residente al 1/1/2025', 'link': LINK['istat'], 'aggiornato': '2025-01-01', 'letto': OGGI})

# ---------- 5. Spesa per energia elettrica (SIOPE)
siope = json.load(open(os.path.join(F, 'siope_energia.json')))
for e in enti.values():
    s = siope.get(e['ipa'], {})
    e['energia'] = {'siope2024': s.get('2024', {}).get('totale'), 'siope2025': s.get('2025', {}).get('totale'),
                    'mesi2025': s.get('2025', {}).get('mesi', []), 'codice': '1.03.02.05.004 Energia elettrica'}
    e['fonti'].append({'nome': 'SIOPE · pagamenti energia elettrica 2024–2025', 'link': LINK['siope'], 'aggiornato': '2026-11-12', 'letto': OGGI})

# ---------- 6. Ruoli chiave e note «qualcosa non torna»
def chiave(e):
    org = e['organi']
    sind = next((o for o in org if o['carica'] == 'Sindaco'), None)
    vice = next((o for o in org if 'icesindaco' in (o['incarico'] or '')), None)
    comm = [o for o in org if o['carica'].startswith('Commiss')]
    e['ruoliChiave'] = {
        'sindaco': sind, 'vicesindaco': vice, 'commissari': comm,
        'tecnico': [u for u in e['uffici'] if 'tecnico' in u['ruoli']],
        'tesoreria': [u for u in e['uffici'] if 'tesoreria' in u['ruoli']],
        'fatture': [u for u in e['uffici'] if 'fatture' in u['ruoli']],
        'segreteria': [u for u in e['uffici'] if 'segreteria' in u['ruoli']],
        'centralino': [u for u in e['uffici'] if 'centralino' in u['ruoli']],
    }
    n = e['note']
    if comm: n.append(f'⚠ Comune **commissariato** ({comm[0]["carica"]} dal {comm[0]["inCarica"]}): niente Sindaco né Giunta; interlocutori sono i commissari e i responsabili degli uffici.')
    if sind and e['responsabileIPA']['nome'] and sind['nome'].split()[-1].lower() not in e['responsabileIPA']['nome'].lower():
        n.append(f'⚠ Il responsabile indicato nell’Indice PA ({e["responsabileIPA"]["nome"]}, {e["responsabileIPA"]["titolo"]}) non coincide con il Sindaco del Ministero ({sind["nome"]}): uno dei due dati non è aggiornato.')
    if not sind and not comm: n.append('⚠ Nessun Sindaco nell’Anagrafe degli amministratori: verificare sul sito del Comune.')
    if not vice and sind: n.append('ℹ Vicesindaco non indicato nell’Anagrafe: cercarlo sul sito (decreto di nomina della Giunta).')
    if not e['ruoliChiave']['tecnico']: n.append('⚠ Nessun ufficio tecnico nell’Indice PA: cercarlo su Amministrazione trasparente › Organizzazione.')
    if not e['ruoliChiave']['tesoreria']: n.append('⚠ Nessun ufficio finanziario/ragioneria nell’Indice PA.')
    if e['uffici'] and not any(u['telefono'] or u['telResponsabile'] for u in e['uffici']): n.append('⚠ Nessun telefono degli uffici nell’Indice PA: serve il centralino dal sito.')
    if not e['ruoliChiave']['centralino']: n.append('ℹ Centralino, interni e orari non presenti nelle fonti nazionali: si ricavano dal sito del Comune (su richiesta).')
    if e['aggiornatoIPA'] and e['aggiornatoIPA'] < '2024-01-01': n.append(f'ℹ Dati dell’Ente nell’Indice PA fermi al {e["aggiornatoIPA"]}.')
    if not e['energia']['siope2024'] and not e['energia']['siope2025']: n.append('ℹ Nessun pagamento per energia elettrica registrato in SIOPE 2024–2025 con il codice standard: forse pagata da una società partecipata o con altro codice.')
    s4, s5 = e['energia']['siope2024'] or 0, e['energia']['siope2025'] or 0
    if s4 and s5 and abs(s5 - s4) / s4 > 0.4: n.append(f'⚠ Spesa per energia molto diversa tra 2024 ({s4:,.0f} €) e 2025 ({s5:,.0f} €): possibili pagamenti arretrati, cambio fornitore o pagamenti con altro codice.'.replace(',', '.'))
    n.append('ℹ Deleghe degli assessori (bilancio, patrimonio, energia, spesa per utenze) non presenti nelle fonti nazionali: si ricavano dal sito (decreti di nomina della Giunta).')

for e in enti.values(): chiave(e)

# ---------- 7. Priorità: spesa energia + abitanti
for e in enti.values():
    spesa = e['energia']['siope2024'] or e['energia']['siope2025'] or 0
    e['priorita'] = round(min(spesa / 20000, 60) + min(e['abitanti'] / 2500, 30) + (10 if e['provincia'] == 'NA' else 0), 1)

out = {'creato': datetime.datetime.now().isoformat(timespec='seconds'), 'fonti': LINK,
       'aggiornamenti': {'ammcom': data_it(agg_amm), 'siope': '2026-11-12', 'istat': '2025-01-01'},
       'comuni': sorted(enti.values(), key=lambda e: (e['provincia'], e['nome']))}
if REGIONE != 'campania' or SOLO_IPA:   # altra regione o singolo Comune: si aggiunge al file esistente, lasciando intatti i Comuni delle altre regioni
    esistente = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))
    nuovi_ipa = {x['ipa'] for x in out['comuni']}
    resto = [x for x in esistente['comuni'] if (x['ipa'] not in nuovi_ipa if SOLO_IPA else x['provincia'] not in PROV.values())]
    out['comuni'] = sorted(resto + out['comuni'], key=lambda e: (e['provincia'], e['nome']))
    out['aggiornamenti'] = {**esistente.get('aggiornamenti', {}), 'ammcom': out['aggiornamenti']['ammcom']}
json.dump(out, open(os.path.join(DATI, 'rubrica-comuni.json'), 'w'), ensure_ascii=False, indent=1)
c = out['comuni']
print(len(c), 'comuni ·', sum(len(e['uffici']) for e in c), 'uffici ·', sum(len(e['organi']) for e in c), 'organi ·',
      sum(1 for e in c if e['ruoliChiave']['vicesindaco']), 'vicesindaci ·', sum(1 for e in c if e['ruoliChiave']['commissari']), 'commissariati ·',
      sum(1 for e in c if e['energia']['siope2024']), 'con spesa 2024')
