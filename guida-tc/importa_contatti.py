"""Import di contatti da un file qualsiasi (xlsx o csv) trascinato nella dashboard.

Parte "pura": lettura del file, riconoscimento della riga di intestazione, proposta di
abbinamento colonna -> campo, costruzione delle schede e unione non distruttiva con
l'anagrafica. La lista del CRM (senza intestazione) resta affidata ad anagrafica.py.

Un contatto gia' presente si riconosce solo da dati certi: codice cliente, telefono o
email. In quel caso si riempiono i campi vuoti e non si tocca nient'altro.
"""
import csv, io, re, hashlib
import anagrafica as A

CAMPI = {
    'nome': 'Nome e cognome / ragione sociale', 'cognome': 'Cognome (si unisce al nome)',
    'studio': 'Studio / società', 'ruolo': 'Ruolo (amministratore, condominio, privato…)',
    'telefono': 'Telefono', 'telefono2': 'Secondo telefono', 'email': 'Email', 'pec': 'PEC',
    'indirizzo': 'Indirizzo', 'cap': 'CAP', 'citta': 'Città', 'codiceCliente': 'Codice cliente / CRM',
    'codiceFiscale': 'Codice fiscale / P. IVA', 'sito': 'Sito web', 'note': 'Note',
}

# parole che, nell'intestazione, fanno pensare a un campo (confronto su testo normalizzato)
SINONIMI = [
    ('cognome', r'^cognome$|surname|last ?name'),
    ('telefono2', r'(tel|telefono|cell|phone).*(2|secondo|altro)|cellulare$|mobile|cell$'),
    ('pec', r'\bpec\b|posta certificata'),
    ('email', r'e ?mail|posta'),
    ('telefono', r'tel|phone|numero|recapito'),
    ('cap', r'^cap$|postal|zip'),
    ('citta', r'citt|comune|localit|city|provincia'),
    ('indirizzo', r'indirizz|via\b|address|sede'),
    ('codiceFiscale', r'fiscal|p ?iva|partita|vat'),
    ('codiceCliente', r'codice|\bcod\b|id cliente|crm'),
    ('studio', r'studio|societ|azienda|ditta|ragione'),
    ('ruolo', r'ruolo|tipo|categoria|qualifica'),
    ('sito', r'sito|web|url'),
    ('note', r'note|commenti|descrizione'),
    ('nome', r'nome|name|nominativo|contatto|amministratore|titolare|intestatario'),
]


def _norm(s):
    return A._normalizza(A.pulisci(s))


def leggi(percorso, foglio=''):
    """-> (fogli, foglio_scelto, righe grezze)"""
    if percorso.lower().endswith('.csv'):
        with open(percorso, 'rb') as f:
            grezzo = f.read()
        for cod in ('utf-8-sig', 'cp1252', 'latin-1'):
            try:
                testo = grezzo.decode(cod); break
            except UnicodeDecodeError:
                continue
        try:
            dialetto = csv.Sniffer().sniff(testo[:5000], delimiters=';,\t|')
        except csv.Error:
            dialetto = csv.excel
            dialetto.delimiter = ';' if testo[:2000].count(';') > testo[:2000].count(',') else ','
        righe = [list(r) for r in csv.reader(io.StringIO(testo), dialetto)]
        return ['CSV'], 'CSV', _taglia(righe)
    import openpyxl
    wb = openpyxl.load_workbook(percorso, data_only=True, read_only=True)
    fogli = wb.sheetnames
    ws = wb[foglio] if foglio in fogli else wb.active
    righe = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    return fogli, ws.title, _taglia(righe)


def _taglia(righe):
    """toglie solo le righe vuote in fondo: quelle in mezzo restano, cosi' il numero di riga e' quello di Excel"""
    while righe and not any(A.pulisci(v) for v in righe[-1]):
        righe.pop()
    return righe


def piene(righe):
    return [r for r in righe if any(A.pulisci(v) for v in r)]


def e_lista_crm(righe):
    """Il tracciato del CRM: ~27 colonne, niente intestazione, codice numerico in colonna 9."""
    campione = piene(righe)[:20]
    if not campione:
        return False
    buoni = sum(1 for r in campione if len(r) >= 20 and re.fullmatch(r'\d+', A.pulisci(r[A.COL_CODICE] if len(r) > A.COL_CODICE else '')))
    return buoni >= max(1, len(campione) * 0.7)


def indovina(testo):
    t = _norm(testo)
    if not t:
        return ''
    for campo, rx in SINONIMI:
        if re.search(rx, t):
            return campo
    return ''


def riga_intestazione(righe):
    """la prima riga (tra le prime 10) in cui almeno due celle sembrano nomi di campo"""
    for i, r in enumerate(righe[:10]):
        # una riga con email o numeri lunghi e' un contatto, non l'intestazione
        # (nella lista «Edere clienti I» la prima riga di dati era presa per intestazione)
        if any(re.search(r'@|\d{6,}', A.pulisci(v)) for v in r if A.pulisci(v)):
            continue
        riconosciuti = [indovina(v) for v in r if A.pulisci(v) and not re.search(r'\d{5,}|@', A.pulisci(v))]
        if len([x for x in riconosciuti if x]) >= 2:
            return i
    return -1


def proposta(righe):
    """-> intestazione (indice), colonne [{i, titolo, esempi, campo}]"""
    h = riga_intestazione(righe)
    larghezza = max((len(r) for r in righe[:200]), default=0)
    dati = righe[h + 1:] if h >= 0 else righe
    usati, colonne = set(), []
    for i in range(larghezza):
        titolo = A.pulisci(righe[h][i]) if h >= 0 and i < len(righe[h]) else ''
        esempi = [A.pulisci(r[i]) for r in dati[:40] if i < len(r) and A.pulisci(r[i])]
        campo = indovina(titolo) if titolo else ''
        if not campo and esempi:                       # senza intestazione si guarda il contenuto
            s = esempi[:10]
            if sum('@' in x for x in s) >= len(s) / 2:
                campo = 'pec' if sum(bool(A.email(x)['pec']) for x in s) >= len(s) / 2 else 'email'
            elif sum(bool(re.fullmatch(r'[+\d][\d\s./-]{6,}', x)) for x in s) >= len(s) / 2:
                campo = 'telefono'
            elif sum(bool(re.fullmatch(r'\d{5}', x)) for x in s) >= len(s) / 2:
                campo = 'cap'
            elif sum(bool(re.match(r'(via|viale|piazza|corso|largo|vico|p\.?zza|c\.so)\b', x.lower())) for x in s) >= len(s) / 2:
                campo = 'indirizzo'
        if campo in usati:
            campo = 'telefono2' if campo == 'telefono' and 'telefono2' not in usati else ''
        if campo:
            usati.add(campo)
        colonne.append({'i': i, 'titolo': titolo or 'Colonna %d' % (i + 1), 'esempi': esempi[:3], 'campo': campo})
    if 'nome' not in usati:                            # la prima colonna di testo e' quasi sempre il nome
        for c in colonne:
            if not c['campo'] and c['esempi'] and not re.search(r'\d', c['esempi'][0]):
                c['campo'] = 'nome'; break
    return h, colonne


RUOLI = ['amministratore', 'condominio', 'privato', 'tecnico', 'avvocato', 'impresa', 'altro']


def _ruolo(v, predefinito):
    t = _norm(v)
    for r, rx in (('condominio', r'condomin'), ('amministratore', r'amminist'), ('avvocato', r'avvocat|\bavv\.?\b|studio legale|legale'), ('tecnico', r'tecnic|ingegner|architett|geometr'),
                  ('impresa', r'impresa|ditta|srl|spa'), ('privato', r'privat')):
        if re.search(rx, t):
            return r
    return predefinito or 'altro'


def costruisci(righe, h, mappa, ruolo_predefinito, nome_file, adesso):
    """mappa: {indice_colonna: campo}. -> (clienti, luoghi, scartate)"""
    clienti, luoghi, scartate = [], {}, []
    per_campo = {}
    for i, campo in mappa.items():
        if campo:
            per_campo.setdefault(campo, []).append(int(i))
    val = lambda r, campo: ' '.join(A.pulisci(r[i]) for i in per_campo.get(campo, []) if i < len(r) and A.pulisci(r[i])).strip()
    for n, r in enumerate(righe[h + 1:] if h >= 0 else righe, (h + 2) if h >= 0 else 1):
        nome = ' '.join(x for x in [val(r, 'nome'), val(r, 'cognome')] if x)
        studio = val(r, 'studio')
        tels, avvisi = [], []
        for grezzo in [val(r, 'telefono'), val(r, 'telefono2')]:
            for pezzo in re.split(r'\s*[/;,]\s*|\s+-\s+', grezzo):
                num, tp = A.telefono(pezzo)
                if num and num not in [x['numero'] for x in tels]:
                    tels.append({'numero': num, 'tipo': tp})
        m, pec = A.email(val(r, 'email')), A.email(val(r, 'pec'))
        mail = m['indirizzo'] if not m['pec'] else ''
        pec_ind = pec['indirizzo'] or (m['indirizzo'] if m['pec'] else '')
        if not (nome or studio or tels or mail or pec_ind):
            continue
        if not nome and not studio:
            scartate.append({'riga': n, 'motivo': 'senza nome', 'dati': (mail or pec_ind or (tels[0]['numero'] if tels else ''))})
        cap = re.sub(r'\D', '', val(r, 'cap'))[:5]
        via, citta = val(r, 'indirizzo'), val(r, 'citta')
        if via and not citta:
            via, citta = A.dividi_indirizzo(via, cap)
        ruolo = _ruolo(val(r, 'ruolo'), ruolo_predefinito) if per_campo.get('ruolo') else (ruolo_predefinito or 'altro')
        cid = 'cl-imp' + hashlib.sha1(('%s|%d|%s' % (nome_file, n, nome or studio or mail)).encode()).hexdigest()[:10]
        luogo = None
        if via:
            tipo_luogo = 'condominio' if ruolo == 'condominio' else 'studio'
            nuovo = A.nuovo_luogo(via, cap, citta, tipo_luogo, ('Condominio ' + via) if tipo_luogo == 'condominio' else 'Studio ' + (studio or nome or mail))
            luogo = luoghi.setdefault(nuovo['id'], nuovo)
            if cid not in luogo['collegati']:
                luogo['collegati'].append(cid)
        if not tels: avvisi.append('Nessun telefono')
        elif not any(t['tipo'] == 'cellulare' for t in tels): avvisi.append('Nessun cellulare: WhatsApp non utilizzabile')
        if not mail: avvisi.append('Email mancante' if not pec_ind else 'Solo PEC: per le mail commerciali serve un indirizzo ordinario')
        principale = next((t for t in tels if t['tipo'] == 'cellulare'), tels[0] if tels else None)
        clienti.append({
            'id': cid, 'codiceCliente': val(r, 'codiceCliente'), 'codiceFiscale': val(r, 'codiceFiscale').upper(),
            'nome': nome or studio or mail or pec_ind or (tels[0]['numero'] if tels else ''), 'ruolo': ruolo, 'studio': studio if nome else '',
            'telefono': principale['numero'] if principale else '', 'telefoni': tels,
            'email': mail or pec_ind, 'emailPec': bool(pec_ind and not mail), 'pec': pec_ind,
            'indirizzo': luogo['indirizzo'] if luogo else '', 'cap': cap, 'citta': citta,
            'luogoId': luogo['id'] if luogo else '', 'amministratoreId': '', 'sito': val(r, 'sito'),
            'fonte': 'Import ' + nome_file, 'delibere': [], 'note': val(r, 'note'), 'seguiti': [], 'avvisi': avvisi,
            'creato': adesso[:10], 'origine': {'base': nome_file, 'riga': n, 'importatoIl': adesso}})
    return clienti, list(luoghi.values()), scartate


def _chiavi(c):
    k = set()
    if c.get('codiceCliente'): k.add('cod:' + c['codiceCliente'])
    if c.get('codiceFiscale'): k.add('cf:' + c['codiceFiscale'].upper())
    for t in c.get('telefoni') or []:
        if t.get('numero'): k.add('tel:' + t['numero'])
    if c.get('telefono'): k.add('tel:' + A.telefono(c['telefono'])[0])
    for e in (c.get('email'), c.get('pec')):
        if e: k.add('mail:' + e.lower())
    k.discard('tel:')
    return k


def unisci(esistenti, nuovi):
    """riempie solo i campi vuoti delle schede gia' presenti; -> (esistenti, conti, gia_presenti, id_nuovo -> id_scheda)"""
    indice = {}
    for c in esistenti:
        for k in _chiavi(c):
            indice.setdefault(k, c)
    conti = {'nuovi': 0, 'aggiornati': 0, 'invariati': 0}
    gia, mappa_id = [], {}
    for n in nuovi:
        c = next((indice[k] for k in _chiavi(n) if k in indice), None)
        if not c:
            esistenti.append(n); mappa_id[n['id']] = n['id']
            for k in _chiavi(n):
                indice.setdefault(k, n)
            conti['nuovi'] += 1
            continue
        mappa_id[n['id']] = c['id']
        cambiato = False
        for k, v in n.items():
            if k in ('id', 'delibere', 'note', 'creato', 'origine', 'avvisi', 'fonte', 'seguiti', 'luogoId'):
                continue
            if k == 'telefoni':
                have = {t['numero'] for t in c.get('telefoni') or []}
                agg = [t for t in v if t['numero'] not in have]
                if agg: c['telefoni'] = (c.get('telefoni') or []) + agg; cambiato = True
                continue
            if c.get(k) in (None, '', []) and v not in (None, '', []):
                c[k] = v; cambiato = True
        if not c.get('luogoId') and n.get('luogoId'):
            c['luogoId'] = n['luogoId']; cambiato = True
        conti['aggiornati' if cambiato else 'invariati'] += 1
        gia.append({'riga': n['origine']['riga'], 'nome': n['nome'], 'esistente': c.get('nome'), 'completato': cambiato})
    return esistenti, conti, gia, mappa_id
