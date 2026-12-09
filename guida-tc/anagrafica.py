"""Anagrafica clienti: import della lista base (xlsx esportato dal CRM aziendale),
normalizzazione di telefoni, email e indirizzi, luoghi da localizzare su Google Maps
e controllo di qualita' dei dati. Modulo puro: niente rete e niente file di stato,
li gestisce server.py. A Google va solo l'indirizzo, mai il nome del cliente."""

import collections
import datetime
import hashlib
import re
import unicodedata

# Colonne della lista del CRM (il file non ha intestazione): posizione -> campo
COLONNE = ['paese', 'canale', 'area', 'campo4', 'campo5', 'filiale', 'responsabileArea',
           'commercialePrecedente', 'codiceCliente', 'nome', 'email', 'indirizzo', 'cap',
           'telefono1', 'telefono2', 'tipo', 'statoCrm', 'fonte', 'dataCreazione',
           'fasciaCondomini', 'livello', 'contatore1', 'contatore2',
           'valore1', 'valore2', 'valore3', 'valore4']
COL_CODICE = COLONNE.index('codiceCliente')

FONTI = {'REFERRAL_AMMINISTRATORI': 'Referral da amministratori',
         'REFERRAL_PRIVATI': 'Referral da privati', 'RICERCA_ATTIVA': 'Ricerca attiva',
         'LISTE': 'Liste', 'TARGHETTE PORTONI': 'Targhette portoni', 'CANTIERE': 'Cantiere'}

# location_type di Google -> quanto e' preciso il punto
PRECISIONE = {'ROOFTOP': 'civico', 'RANGE_INTERPOLATED': 'civico stimato',
              'GEOMETRIC_CENTER': 'strada', 'APPROXIMATE': 'zona'}

COMUNI_COMPOSTI = ['San Giorgio a Cremano', 'Torre del Greco', 'Torre Annunziata',
                   'Castellammare di Stabia', "Pomigliano d'Arco", 'San Sebastiano al Vesuvio',
                   'Monte di Procida', "Sant'Anastasia", 'San Giuseppe Vesuviano',
                   'Giugliano in Campania', 'Casalnuovo di Napoli', 'Pozzuoli', 'Marano di Napoli',
                   'Arzano', 'Afragola']

# Zona di Napoli dal CAP: indicativa, usata solo quando Google non restituisce il quartiere
ZONE_CAP_NAPOLI = {
    '80121': 'Chiaia', '80122': 'Chiaia · Mergellina', '80123': 'Posillipo',
    '80124': 'Bagnoli', '80125': 'Fuorigrotta', '80126': 'Soccavo · Pianura',
    '80127': 'Vomero', '80128': 'Vomero', '80129': 'Vomero · Arenella',
    '80131': 'Arenella · Colli Aminei', '80132': 'San Ferdinando', '80133': 'Porto · Pendino',
    '80134': 'Centro storico · Toledo', '80135': 'Stella · Avvocata', '80136': 'Materdei',
    '80137': "San Carlo all'Arena", '80138': 'Centro storico', '80139': 'San Lorenzo · Vicaria',
    '80141': 'Poggioreale', '80142': 'Vasto · Stazione', '80143': 'Centro Direzionale',
    '80144': 'Secondigliano', '80145': 'Scampia · Piscinola', '80146': 'San Giovanni a Teduccio',
    '80147': 'Ponticelli · Barra'}


def pulisci(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = re.sub(r'\s+', ' ', str(v)).strip()
    return '' if s.lower() in ('null', 'none', 'n/a', '-', 'nan') else s


def numero(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def data_excel(v):
    """Numero seriale di Excel (45856) o data gia' letta da openpyxl -> '2025-07-17'."""
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.strftime('%Y-%m-%d')
    n = numero(v)
    if n is None or not 20000 < n < 80000:
        return ''
    return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(n))).isoformat()


def telefono(t):
    """-> (numero '+39…', tipo 'cellulare'|'fisso'|'')."""
    s = re.sub(r'\D', '', pulisci(t))
    if s.startswith('0039'):
        s = s[4:]
    elif s.startswith('39') and len(s) >= 11:
        s = s[2:]
    if len(s) < 6:
        return '', ''
    tipo = 'cellulare' if s.startswith('3') else 'fisso' if s.startswith('0') else ''
    return '+39' + s, tipo


def email(e):
    e = pulisci(e).lower()
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[a-z]{2,}', e):
        return {'indirizzo': '', 'pec': False}
    dominio = e.split('@')[1]
    pec = bool(re.search(r'(^|\.)(pec|legalmail|postacert|arubapec|cert)\.', dominio + '.'))
    return {'indirizzo': e, 'pec': pec}


def dividi_indirizzo(testo, cap=''):
    """'Via Giordano Bruno 11 Nola' -> ('Via Giordano Bruno 11', 'Nola')."""
    t = pulisci(testo)
    for c in COMUNI_COMPOSTI:
        if t.lower().endswith(' ' + c.lower()):
            return t[:-len(c)].strip(' ,'), c
    parti = t.rsplit(' ', 1)
    if len(parti) == 2 and not re.search(r'\d', parti[1]) and parti[1][:1].isupper():
        return parti[0].strip(' ,'), parti[1]
    return t, 'Napoli' if cap.startswith('801') else ''


def _normalizza(s):
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def id_luogo(indirizzo):
    return 'lg-' + hashlib.sha1(_normalizza(indirizzo).encode()).hexdigest()[:10]


def zona_da_cap(cap, citta):
    if cap in ZONE_CAP_NAPOLI:
        return ZONE_CAP_NAPOLI[cap]
    return citta if citta and citta.lower() != 'napoli' else ''


def nuovo_luogo(indirizzo, cap, citta, tipo, nome):
    leggibile = ', '.join(x for x in [indirizzo, ' '.join(x for x in [cap, citta] if x)] if x)
    return {'id': id_luogo(leggibile), 'tipo': tipo, 'nome': nome, 'indirizzo': leggibile,
            'query': leggibile + ', Italia', 'cap': cap, 'citta': citta,
            'zona': zona_da_cap(cap, citta), 'lat': '', 'lng': '', 'placeId': '', 'maps': '',
            'indirizzoGoogle': '', 'precisione': '', 'stato': 'da_localizzare', 'collegati': []}


def leggi_xlsx(percorso):
    import openpyxl
    ws = openpyxl.load_workbook(percorso, data_only=True, read_only=True).active
    righe = [list(r) for r in ws.iter_rows(values_only=True)]
    # la prima riga e' un'intestazione solo se al posto del codice cliente non c'e' un numero
    if righe and not re.fullmatch(r'\d+', pulisci(righe[0][COL_CODICE] if len(righe[0]) > COL_CODICE else '')):
        righe = righe[1:]
    return [r for r in righe if any(pulisci(v) for v in r)]


def costruisci(righe, nome_base, adesso):
    """Righe grezze -> {'clienti', 'luoghi', 'report'}."""
    clienti, luoghi = [], {}
    for n, riga in enumerate(righe, 1):
        g = dict((COLONNE[i], riga[i] if i < len(riga) else None) for i in range(len(COLONNE)))
        codice, nome = pulisci(g['codiceCliente']), pulisci(g['nome'])
        if not codice and not nome:
            continue
        tipo = pulisci(g['tipo']).lower()
        ruolo = ('condominio' if tipo.startswith('condomin') else
                 'amministratore' if tipo.startswith('amministr') else tipo or 'altro')
        avvisi = []
        grezzi = [pulisci(g['telefono1']), pulisci(g['telefono2'])]
        tels = []
        for campo, grezzo in (('telefono1', grezzi[0]), ('telefono2', grezzi[1])):
            num, tp = telefono(grezzo)
            if num and num not in [x['numero'] for x in tels]:
                tels.append({'numero': num, 'tipo': tp})
            elif num:
                avvisi.append('Lo stesso numero è scritto in tutti e due i campi telefono')
        principale = next((x for x in tels if x['tipo'] == 'cellulare'), tels[0] if tels else None)
        mail = email(g['email'])
        cap = pulisci(g['cap'])
        via, citta = dividi_indirizzo(g['indirizzo'], cap)
        if not nome:
            avvisi.append('Nome mancante: nel CRM c’è solo l’email')
        if not mail['indirizzo']:
            avvisi.append('Email mancante')
        elif mail['pec']:
            avvisi.append('Solo PEC: per le mail commerciali serve un indirizzo ordinario')
        if not tels:
            avvisi.append('Nessun telefono')
        elif not any(x['tipo'] == 'cellulare' for x in tels):
            avvisi.append('Nessun cellulare: WhatsApp non utilizzabile')

        cid = 'cl-' + codice if codice else 'cl-riga%d' % n
        luogo = None
        if via:
            tipo_luogo = 'condominio' if ruolo == 'condominio' else 'studio'
            etichetta = ('Condominio ' + via) if tipo_luogo == 'condominio' else \
                        ('Studio ' + (nome or mail['indirizzo'] or codice))
            nuovo = nuovo_luogo(via, cap, citta, tipo_luogo, etichetta)
            luogo = luoghi.setdefault(nuovo['id'], nuovo)
            if cid not in luogo['collegati']:
                luogo['collegati'].append(cid)
        else:
            avvisi.append('Indirizzo mancante')

        valori = [numero(g[k]) for k in ('valore1', 'valore2', 'valore3', 'valore4')]
        clienti.append({
            'id': cid, 'codiceCliente': codice,
            'nome': nome or mail['indirizzo'] or ('Cliente ' + codice), 'ruolo': ruolo,
            'studio': '', 'telefono': principale['numero'] if principale else '', 'telefoni': tels,
            'email': mail['indirizzo'], 'emailPec': mail['pec'],
            'indirizzo': luogo['indirizzo'] if luogo else '', 'cap': cap, 'citta': citta,
            'luogoId': luogo['id'] if luogo else '', 'amministratoreId': '',
            'fonte': FONTI.get(pulisci(g['fonte']).upper(), pulisci(g['fonte'])),
            'statoCrm': pulisci(g['statoCrm']).lower(),
            'fasciaCondomini': pulisci(g['fasciaCondomini']), 'livello': pulisci(g['livello']),
            'commercialePrecedente': pulisci(g['commercialePrecedente']),
            'responsabileArea': pulisci(g['responsabileArea']), 'filiale': pulisci(g['filiale']),
            'dataCrm': data_excel(g['dataCreazione']),
            'valoriCrm': valori if any(valori) else [],
            'condominiAlbert': int(numero(g['contatore1']) or 0), 'condominiAmministrati': int(numero(g['contatore2']) or 0),   # v1.181.0: per il livello
            'delibere': [], 'note': '', 'avvisi': avvisi, 'creato': adesso[:10],
            'origine': {'base': nome_base, 'riga': n, 'importatoIl': adesso}})

    # stesso telefono o stessa email su schede diverse: spesso e' lo stesso studio
    per_tel = collections.defaultdict(list)
    for c in clienti:
        for t in c['telefoni']:
            per_tel[t['numero']].append(c)
    condivisi = []
    for num, lista in per_tel.items():
        if len(lista) > 1:
            nomi = [c['nome'] for c in lista]
            condivisi.append({'numero': num, 'clienti': nomi})
            for c in lista:
                altri = ', '.join(x for x in nomi if x != c['nome'])
                c['avvisi'].append('Stesso telefono (%s) di %s: forse stesso studio' % (num, altri))

    report = {
        'righe': len(clienti),
        'perRuolo': dict(collections.Counter(c['ruolo'] for c in clienti)),
        'perFonte': dict(collections.Counter(c['fonte'] or '—' for c in clienti)),
        'senzaNome': sum(1 for c in clienti if 'Nome mancante' in ' '.join(c['avvisi'])),
        'senzaEmail': sum(1 for c in clienti if not c['email']),
        'soloPec': sum(1 for c in clienti if c['emailPec']),
        'senzaTelefono': sum(1 for c in clienti if not c['telefoni']),
        'senzaCellulare': sum(1 for c in clienti if not any(t['tipo'] == 'cellulare' for t in c['telefoni'])),
        'telefoniCondivisi': condivisi,
        'luoghi': len(luoghi),
        'completezzaMedia': round(sum(completezza(c) for c in clienti) / len(clienti)) if clienti else 0}
    return {'clienti': clienti, 'luoghi': list(luoghi.values()), 'report': report}


def completezza(c, luogo=None):
    """Percentuale di scheda utile per lavorare: nome, cellulare, email ordinaria,
    indirizzo, posizione sulla mappa."""
    punti = [bool(c.get('nome')) and not c.get('nome', '').startswith(('Cliente ', '@')) and '@' not in c.get('nome', ''),
             any(t.get('tipo') == 'cellulare' for t in c.get('telefoni') or []),
             bool(c.get('email')) and not c.get('emailPec'),
             bool(c.get('indirizzo')),
             bool(luogo and luogo.get('lat'))]
    if luogo is None:
        punti = punti[:4]
    return round(100 * sum(punti) / len(punti))


DATI_ALBERT = ('valoriCrm', 'statoCrm', 'livello', 'fasciaCondomini', 'condominiAlbert', 'condominiAmministrati')


def unisci_clienti(esistenti, nuovi):
    """Import non distruttivo: per codice cliente riempie solo i campi vuoti, non tocca
    note, delibere e correzioni fatte a mano."""
    per_codice = dict((c.get('codiceCliente'), c) for c in esistenti if c.get('codiceCliente'))
    conti = {'nuovi': 0, 'aggiornati': 0, 'invariati': 0}
    for n in nuovi:
        c = per_codice.get(n['codiceCliente'])
        if not c:
            esistenti.append(n)
            per_codice[n['codiceCliente']] = n
            conti['nuovi'] += 1
            continue
        cambiato = False
        for k, v in n.items():
            if k in ('id', 'delibere', 'note', 'creato'):
                continue
            if k in ('origine', 'avvisi'):
                c[k] = v
                continue
            if k in DATI_ALBERT and v not in (None, '', []) and c.get(k) != v:    # v1.181.0: i numeri di Albert si aggiornano
                c[k] = v
                cambiato = True
                continue
            if c.get(k) in (None, '', []) and v not in (None, '', []):
                c[k] = v
                cambiato = True
        conti['aggiornati' if cambiato else 'invariati'] += 1
    return esistenti, conti


def unisci_luoghi(esistenti, nuovi):
    per_id = dict((l['id'], l) for l in esistenti)
    for n in nuovi:
        l = per_id.get(n['id'])
        if not l:
            esistenti.append(n)
            per_id[n['id']] = n
        else:
            l['collegati'] = sorted(set(l.get('collegati') or []) | set(n['collegati']))
    return esistenti


def da_geocode(dati):
    """Risposta di GOOGLE_MAPS_GEOCODE_ADDRESS -> campi del luogo."""
    res = (dati or {}).get('results') or []
    if not res:
        return {'stato': 'non_trovato'}
    x = res[0]
    geo = x.get('geometry') or {}
    loc = geo.get('location') or {}
    if loc.get('lat') is None:
        return {'stato': 'non_trovato'}
    tipo = geo.get('location_type', '')
    zona = next((c.get('long_name') for c in x.get('address_components') or []
                 if set(c.get('types') or []) & {'sublocality', 'sublocality_level_1', 'neighborhood'}), '')
    pid = x.get('place_id', '')
    lat, lng = round(loc['lat'], 7), round(loc['lng'], 7)
    esito = {'lat': lat, 'lng': lng, 'indirizzoGoogle': x.get('formatted_address', ''),
             'placeId': pid, 'precisione': PRECISIONE.get(tipo, tipo.lower()),
             'maps': 'https://www.google.com/maps/search/?api=1&query=%s,%s%s'
                     % (lat, lng, '&query_place_id=' + pid if pid else ''),
             'stato': 'ok' if tipo in ('ROOFTOP', 'RANGE_INTERPOLATED') and not x.get('partial_match')
                      else 'da_verificare'}
    if zona:
        esito['zona'] = zona
    return esito
