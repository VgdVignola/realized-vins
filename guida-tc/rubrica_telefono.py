"""VinS Realized · Rubrica telefonica dei Comuni per Google Contatti (CSV) e iPhone (vCard), UN FILE PER PROVINCIA.
Nome dei contatti: «R · <Comune> · <Ufficio>» (es. «R · Marcianise · LL.PP.»; la R = contatto Realized). Solo gli uffici utili a Realized
(centralino, sindaco, vicesindaco, tecnico/LL.PP./manutenzioni/patrimonio, ragioneria/tesoreria/economato, fatture, segreteria).
Gruppi Google: «R Campania» (rubrica dedicata) + provincia + ruolo. Ogni dato con fonte e data nelle note.
Uso: python3 rubrica_telefono.py [cartella di uscita]   (predefinita: iCloud Drive/Realized/studi/<Regione>/rubrica-telefono/<data>)"""
import csv, json, os, re, sys, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OGGI = datetime.date.today().isoformat()
REGIONE = os.environ.get('REGIONE', 'campania').lower()
PROVS = {'campania': ['NA', 'SA', 'CE', 'AV', 'BN'], 'basilicata': ['PZ', 'MT'], 'molise': ['CB', 'IS'], 'calabria': ['CS', 'CZ', 'RC', 'KR', 'VV'], 'puglia': ['BA', 'BT', 'BR', 'FG', 'LE', 'TA'], 'lazio': ['RM', 'LT', 'FR', 'VT', 'RI'], 'abruzzo': ['AQ', 'TE', 'PE', 'CH'], 'umbria': ['PG', 'TR'], 'marche': ['PU', 'AN', 'MC', 'AP', 'FM'], 'toscana': ['MS', 'LU', 'PT', 'FI', 'LI', 'PI', 'AR', 'SI', 'GR', 'PO'], 'emilia': ['PC', 'PR', 'RE', 'MO', 'BO', 'FE', 'RA', 'FC', 'RN'], 'piemonte': ['TO', 'VC', 'NO', 'CN', 'AT', 'AL', 'BI', 'VB'], 'valledaosta': ['AO'], 'lombardia': ['VA', 'CO', 'SO', 'MI', 'BG', 'BS', 'PV', 'CR', 'MN', 'LC', 'LO', 'MB'], 'trentino': ['BZ', 'TN'], 'veneto': ['VR', 'VI', 'BL', 'TV', 'VE', 'PD', 'RO'], 'friuli': ['UD', 'GO', 'TS', 'PN'], 'liguria': ['IM', 'SV', 'GE', 'SP'], 'sicilia': ['TP', 'PA', 'ME', 'AG', 'CL', 'EN', 'CT', 'RG', 'SR'], 'sardegna': ['SS', 'OT', 'NU', 'OR', 'OG', 'VS', 'CA', 'CI']}[REGIONE]; NOME_REG = {'emilia': 'Emilia-Romagna', 'piemonte': 'Piemonte', 'valledaosta': 'Valle d’Aosta', 'lombardia': 'Lombardia', 'trentino': 'Trentino-Alto Adige', 'veneto': 'Veneto', 'friuli': 'Friuli-Venezia Giulia', 'liguria': 'Liguria', 'sicilia': 'Sicilia', 'sardegna': 'Sardegna'}.get(REGIONE, REGIONE.capitalize())
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati')), 'studi', NOME_REG, 'rubrica-telefono', OGGI)
os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
try: MAN = json.load(open(os.path.join(DATI, 'realized-manuali.json')))
except Exception: MAN = {}

BREVE = [(r'lavori pubblic|ll\.?\s?pp|opere pubbl', 'LL.PP.'), (r'manutenz', 'Manutenzioni'), (r'patrimonio', 'Patrimonio'), (r'urbanistic|edilizia|suap|territorio', 'Urbanistica'),
         (r'ambiente|ecolog|energi', 'Ambiente'), (r'tecnic', 'Tecnico'), (r'uff_efatturapa|fatturazione', 'Fatture'), (r'economat|provveditor', 'Economato'),
         (r'tesor', 'Tesoreria'), (r'tribut|entrate', 'Tributi'), (r'ragioner|finanz|bilancio|contabil|programmazione econ', 'Ragioneria'),
         (r'segreter|staff del sindaco|gabinetto', 'Segreteria'), (r'affari general|servizi general|amministrativ', 'AA.GG.'), (r'protocollo', 'Protocollo'), (r'urp|relazioni con il pubblico', 'URP')]
RUOLO = {'LL.PP.': 'R Tecnico', 'Manutenzioni': 'R Tecnico', 'Patrimonio': 'R Tecnico', 'Urbanistica': 'R Tecnico', 'Ambiente': 'R Tecnico', 'Tecnico': 'R Tecnico',
         'Fatture': 'R Ragioneria', 'Economato': 'R Ragioneria', 'Tesoreria': 'R Ragioneria', 'Tributi': 'R Ragioneria', 'Ragioneria': 'R Ragioneria',
         'Segreteria': 'R Segreteria', 'AA.GG.': 'R Segreteria', 'Protocollo': 'R Segreteria', 'URP': 'R Centralino'}

def breve(nome):
    for rx, b in BREVE:
        if re.search(rx, nome, re.I): return b
    return None

def tel(t):
    n = re.sub(r'\D', '', str(t or ''))
    if n.startswith('0039'): n = n[4:]
    elif n.startswith('39') and len(n) > 10: n = n[2:]
    if not (9 <= len(n) <= 11 and n[0] in '03'): return ''
    return '+39 ' + n

def leggi_sito(ipa):
    try: return json.load(open(os.path.join(DATI, 'rubrica-siti', ipa + '.json')))
    except Exception: return {}

COLS = ['First Name', 'Last Name', 'Organization Name', 'Organization Title', 'Notes', 'Labels',
        'E-mail 1 - Label', 'E-mail 1 - Value', 'E-mail 2 - Label', 'E-mail 2 - Value',
        'Phone 1 - Label', 'Phone 1 - Value', 'Phone 2 - Label', 'Phone 2 - Value', 'Phone 3 - Label', 'Phone 3 - Value',
        'Address 1 - Label', 'Address 1 - Formatted', 'Website 1 - Label', 'Website 1 - Value', 'Custom Field 1 - Label', 'Custom Field 1 - Value']

# formato A: nome = «Comune · ruolo · persona», cognome vuoto (ordine identico su Android e iPhone)
def contatto(c, etichetta, titolo, tel1, tel1_lab, mail, pec, indirizzo, note, ruolo, idv, centralino, persona=''):
    phones = [(tel1_lab, tel1)] if tel1 else []
    if centralino and centralino != tel1: phones.append(('Centralino', centralino))
    return {'nome': f"R · {c['nome']} · {etichetta}" + (f' · {persona}' if (persona or '').strip() else ''), 'cognome': '', 'org': f"Comune di {c['nome']} ({c['provincia']})", 'titolo': titolo,
            'note': note, 'labels': ['R ' + NOME_REG, 'R ' + c['provincia'], ruolo], 'mail': mail, 'pec': pec, 'phones': phones,
            'indirizzo': indirizzo, 'sito': c.get('sito', ''), 'id': idv}

stat = {}; TUTTI = []
for P in PROVS + [NOME_REG]:
    contatti = []
    if P == NOME_REG: contatti = TUTTI  # rubrica unica: tutte le province
    for c in ([] if P == NOME_REG else [x for x in R if x['provincia'] == P]):
        k = c['ruoliChiave']; S = leggi_sito(c['ipa']); M = MAN.get(c['ipa'], {})
        avvisi = []
        if k['commissari']: avvisi.append('Comune commissariato')
        cen = tel((M.get('centralino') or {}).get('valore')) or tel(((S.get('centralino') or [{}])[0]).get('numero'))
        fonte_cen = 'inserito a mano ' + M['centralino']['data'] if M.get('centralino') else (f"sito del Comune {S.get('letto', '')[:10]}" if cen else '')
        orari = ' | '.join(o['testo'] for o in (S.get('orari') or [])[:3])
        ind = f"{c['indirizzo']} {c['cap']} {c['nome']}".strip()
        base_note = f"Comune di {c['nome']} ({c['provincia']}) · PEC {c['pec']}" + (f" · Centralino {cen} (fonte: {fonte_cen})" if cen else '') + (f" · Orari: {orari}" if orari else '') + (' · ' + ' · '.join(avvisi) if avvisi else '')
        # Centralino
        if cen:
            contatti.append(contatto(c, 'Centralino', 'Centralino del Comune', cen, 'Centralino', c.get('mail', ''), c['pec'], ind, base_note, 'R Centralino', c['ipa'] + '-centralino', ''))
        # Vertice: sindaco/commissari e vicesindaco (numero: segreteria o centralino)
        segr = next((u for u in k['segreteria'] if u['telefono']), None)
        num_vert = tel((segr or {}).get('telefono')) or cen
        vert = [('Sindaco', k['sindaco'])] if k['sindaco'] else [('Commissario', x) for x in k['commissari'][:1]]
        if k['vicesindaco']: vert.append(('Vicesindaco', k['vicesindaco']))
        for et, o in vert:
            contatti.append(contatto(c, et, f"{o['nome']} · {o.get('carica', et)}{' · ' + o['incarico'] if o.get('incarico') else ''} · in carica dal {o.get('inCarica', '')}",
                                     num_vert, 'Segreteria' if segr else 'Centralino', c.get('mail', ''), c['pec'], ind,
                                     f"{base_note} · Numero: {'segreteria' if segr else 'centralino'} (nessun numero personale pubblicato) · Fonte: Ministero dell’Interno, anagrafe amministratori",
                                     'R Vertice', f"{c['ipa']}-{et.lower()}", '' if num_vert == cen else cen, o['nome']))
        # Uffici utili
        visti = {}
        for r in ('tecnico', 'tesoreria', 'fatture', 'segreteria', 'centralino'):
            for u in k[r]:
                b = breve(u['nome']) or {'tecnico': 'Tecnico', 'tesoreria': 'Ragioneria', 'fatture': 'Fatture', 'segreteria': 'Segreteria', 'centralino': 'URP'}[r]
                if u['codice'] in visti: continue
                n = sum(1 for v in visti.values() if v == b); visti[u['codice']] = b
                et = b if n == 0 else f'{b} {n + 1}'
                t1 = tel(u['telefono']) or tel(u['telResponsabile'])
                nota = (f"{u['nome']} · Resp. {u['responsabile']}" + (f" · tel. diretto resp. {tel(u['telResponsabile'])}" if tel(u['telResponsabile']) and tel(u['telResponsabile']) != t1 else '')
                        + (' · numero diretto non pubblicato: usare il centralino' if not t1 else '') + f" · Fonte: Indice PA, aggiornato {u['aggiornato']} · " + base_note)
                contatti.append(contatto(c, et, f"Resp. {u['responsabile']} · {u['nome'].title()}", t1 or cen, 'Ufficio' if t1 else 'Centralino',
                                         u['mail'] or u['mailResponsabile'], u['pec'], f"{u['indirizzo']} {u['cap']} {c['nome']}".strip(), nota,
                                         RUOLO.get(b, 'R Uffici'), f"{c['ipa']}-{u['codice']}", cen if t1 else '', u['responsabile']))
    contatti = [x for x in contatti if x['phones'] or x['mail'] or x['pec']]
    if P != NOME_REG: TUTTI += contatti
    # ---- CSV Google
    # solo i possibili contatti utili a Realized, con almeno un telefono (centralino, sindaco/commissario, tecnico, ragioneria/fatture, segreteria)
    ESCLUSI = re.compile(r'Urbanistica|Ambiente|Vicesindaco|Tributi|URP|Assessor|Anagrafe|Polizia|Scuola|Cultura|Sociali|Turismo', re.I)
    contatti = [x for x in contatti if x['phones'] and not ESCLUSI.search(x['nome'].split(' · ')[2] if x['nome'].count(' · ') >= 2 else '')]
    p = os.path.join(OUT, f'R-{P}_Google-Contatti_{OGGI}.csv')
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(COLS)
        for x in contatti:
            ph = x['phones'] + [('', '')] * 3
            w.writerow([x['nome'], x['cognome'], x['org'], x['titolo'], x['note'], ' ::: '.join(x['labels'] + ['* myContacts']),
                        'Lavoro' if x['mail'] else '', x['mail'], 'PEC' if x['pec'] else '', x['pec'],
                        ph[0][0], ph[0][1], ph[1][0], ph[1][1], ph[2][0], ph[2][1], 'Lavoro', x['indirizzo'], 'Sito', x['sito'], 'VinS ID', x['id']])
    # ---- vCard (iPhone)
    def e(s): return str(s or '').replace('\\', '\\\\').replace(',', '\\,').replace(';', '\\;').replace('\n', ' ')
    v = os.path.join(OUT, f'R-{P}_iPhone_{OGGI}.vcf')
    with open(v, 'w', encoding='utf-8') as f:
        for x in contatti:
            f.write('BEGIN:VCARD\r\nVERSION:3.0\r\n' + f"N:;{e(x['nome'])};;;\r\nFN:{e(x['nome'])}\r\nORG:{e(x['org'])}\r\nTITLE:{e(x['titolo'])}\r\n"
                    + ''.join(f"TEL;TYPE=WORK,VOICE:{t}\r\n" for _, t in x['phones'])
                    + (f"EMAIL;TYPE=WORK:{x['mail']}\r\n" if x['mail'] else '') + (f"EMAIL;TYPE=INTERNET:{x['pec']}\r\n" if x['pec'] else '')
                    + f"ADR;TYPE=WORK:;;{e(x['indirizzo'])};;;;\r\n" + (f"URL:{x['sito']}\r\n" if x['sito'] else '')
                    + f"CATEGORIES:{','.join(e(l) for l in x['labels'])}\r\nNOTE:{e(x['note'])}\r\nEND:VCARD\r\n")
    stat[P] = {'contatti': len(contatti), 'conTelefono': sum(1 for x in contatti if x['phones']),
               'centralini': sum(1 for x in contatti if x['id'].endswith('-centralino')), 'vertice': sum(1 for x in contatti if 'R Vertice' in x['labels'])}
json.dump({'creato': OGGI, 'cartella': OUT, 'province': stat}, open(os.path.join(DATI, 'rubrica-telefono-ultima.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stat, ensure_ascii=False)); print(OUT)
