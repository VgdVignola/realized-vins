"""Possibili clienti (prospect): liste separate dai clienti, assegnate a Vincenzo, con
il flusso dal primo contatto all'appuntamento e alla conversione in cliente.
Modulo puro: niente rete e niente file, li gestisce server.py.

Regole prese dal Mansionario (cap. 4 e 9): la «telefonata su nuovi» conta solo se si
e' parlato direttamente con l'amministratore, non con la segretaria; obiettivo 40 a
settimana e 10 appuntamenti presi."""

import datetime
import re
import uuid

import anagrafica

# Fasi del flusso, nell'ordine in cui si attraversano
FASI = [
    ('da_arricchire', 'Da arricchire', 'Manca il telefono: cercalo prima di chiamare'),
    ('da_contattare', 'Da contattare', 'Pronto per la prima telefonata'),
    ('in_contatto', 'In contatto', 'Tentativi in corso o da richiamare'),
    ('interessato', 'Interessato', 'Ha mostrato interesse: fissa l’incontro'),
    ('appuntamento', 'Appuntamento', 'Incontro fissato'),
    ('convertito', 'Diventato cliente', 'Spostato in Clienti'),
    ('in_pausa', 'In pausa', 'Troppi tentativi a vuoto: si riprova più avanti'),
    ('scartato', 'Scartato', 'Non interessato o dati errati'),
]
NOMI_FASI = dict((k, n) for k, n, _ in FASI)
ATTIVE = ('da_contattare', 'in_contatto', 'interessato', 'appuntamento')

# Esito di una telefonata: fase successiva, giorni al prossimo contatto, se conta
# come "telefonata su nuovi" (parlato con l'amministratore) e come appuntamento preso.
ESITI = {
    'non_risponde':    {'nome': 'Non risponde',                     'fase': 'in_contatto',  'giorni': 2,   'tel': False, 'app': False},
    'segreteria':      {'nome': 'Segreteria / collaboratore',       'fase': 'in_contatto',  'giorni': 2,   'tel': False, 'app': False},
    'richiamare':      {'nome': 'Parlato: da richiamare',           'fase': 'in_contatto',  'giorni': 7,   'tel': True,  'app': False},
    'interessato':     {'nome': 'Parlato: interessato',             'fase': 'interessato',  'giorni': 3,   'tel': True,  'app': False},
    'appuntamento':    {'nome': 'Parlato: appuntamento fissato',    'fase': 'appuntamento', 'giorni': None, 'tel': True, 'app': True},
    'non_interessato': {'nome': 'Parlato: non interessato',         'fase': 'scartato',     'giorni': 180, 'tel': True,  'app': False},
    'numero_errato':   {'nome': 'Numero errato / non esiste',       'fase': 'da_arricchire', 'giorni': None, 'tel': False, 'app': False},
}
MAX_TENTATIVI_A_VUOTO = 3      # poi in pausa
GIORNI_PAUSA = 30

# Controllo su Albert: prima di investire tempo su un contatto, si guarda se e' gia'
# nel gestionale. E' una verifica manuale — Albert e' in sola lettura, non ha una API —
# quindi e' un\'etichetta che l\'utente mette lui stesso dopo aver cercato il nominativo
# sul portale. Indipendente dalla fase della telefonata: due assi diversi, uno dice "a che
# punto sei con la chiamata", l\'altro "vale la pena chiamarlo".
CONTROLLO_ALBERT = {
    'da_controllare': {'nome': 'Da controllare su Albert', 'chiama': True},
    'papabile':       {'nome': 'Papabile',                 'chiama': True},
    'gia_assegnato':  {'nome': 'Già assegnato',             'chiama': False},
    'gia_cliente':    {'nome': 'Già cliente su Albert',     'chiama': False},
    'non_utile':      {'nome': 'Non utile',                 'chiama': False},
}


def _giorno(oggi, giorni):
    """Aggiunge giorni saltando sabato e domenica per le scadenze brevi."""
    d = datetime.date.fromisoformat(oggi)
    if giorni is None:
        return ''
    if giorni >= 30:
        return (d + datetime.timedelta(days=giorni)).isoformat()
    n = 0
    while n < giorni:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return d.isoformat()


def nuova_lista(nome, fonte, proprietario, adesso, descrizione=''):
    return {'id': 'ls-' + uuid.uuid4().hex[:8], 'nome': nome.strip()[:80] or 'Lista senza nome',
            'fonte': fonte, 'descrizione': descrizione, 'proprietario': proprietario, 'creata': adesso}


def nuovo_prospetto(dati, lista_id, proprietario, adesso):
    tels = []
    for t in dati.get('telefoni') or [dati.get('telefono'), dati.get('telefono2')]:
        num, tipo = anagrafica.telefono(t)
        if num and num not in [x['numero'] for x in tels]:
            tels.append({'numero': num, 'tipo': tipo})
    principale = next((x for x in tels if x['tipo'] == 'cellulare'), tels[0] if tels else None)
    mail = anagrafica.email(dati.get('email'))
    p = {'id': 'pr-' + uuid.uuid4().hex[:10], 'listaId': lista_id,
         'nome': anagrafica.pulisci(dati.get('nome')) or 'Senza nome',
         'ruolo': dati.get('ruolo') or 'amministratore', 'studio': anagrafica.pulisci(dati.get('studio')),
         'telefono': principale['numero'] if principale else '', 'telefoni': tels,
         'email': mail['indirizzo'], 'emailPec': mail['pec'], 'sito': anagrafica.pulisci(dati.get('sito')),
         'indirizzo': anagrafica.pulisci(dati.get('indirizzo')), 'cap': anagrafica.pulisci(dati.get('cap')),
         'citta': anagrafica.pulisci(dati.get('citta')), 'zona': anagrafica.pulisci(dati.get('zona')),
         'lat': dati.get('lat') or '', 'lng': dati.get('lng') or '',
         'placeId': anagrafica.pulisci(dati.get('placeId')), 'maps': anagrafica.pulisci(dati.get('maps')),
         'codiceFiscale': anagrafica.pulisci(dati.get('codiceFiscale')),
         'fonte': anagrafica.pulisci(dati.get('fonte')), 'extra': dati.get('extra') or {},
         'proprietario': proprietario, 'tentativi': 0, 'storia': [],
         'prossimaData': '', 'prossimaAzione': '', 'motivoScarto': '', 'clienteId': '',
         'controlloAlbert': dati.get('controlloAlbert') or 'da_controllare',
         'controlloAlbertNota': anagrafica.pulisci(dati.get('controlloAlbertNota')),
         'creato': adesso, 'aggiornato': adesso}
    p['fase'] = 'da_contattare' if p['telefono'] else 'da_arricchire'
    p['priorita'] = priorita(p)
    return p


def priorita(p):
    """0-100: chi conviene chiamare prima. Cellulare, email ordinaria, posizione nota,
    studio con molte recensioni su Google (piu' condomini, di solito)."""
    punti = 0
    if any(t['tipo'] == 'cellulare' for t in p.get('telefoni') or []):
        punti += 35
    elif p.get('telefono'):
        punti += 25
    if p.get('email') and not p.get('emailPec'):
        punti += 15
    if p.get('lat'):
        punti += 10
    if p.get('sito'):
        punti += 10
    recensioni = (p.get('extra') or {}).get('recensioni') or 0
    try:
        punti += min(30, int(recensioni) * 2)
    except (TypeError, ValueError):
        pass
    return min(100, punti)


def _voto(testo):
    """«⭐ 4.300000 (3 rec.)» -> (4.3, 3)."""
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*\((\d+)\s*rec', testo or '')
    return (round(float(m.group(1).replace(',', '.')), 1), int(m.group(2))) if m else (None, 0)


def da_excel(righe, file='', proprietario=''):
    """Foglio con intestazione (nome nella prima colonna, poi Comune, Quartiere / Zona, CAP,
    Telefono, Email / PEC, Sito, Indirizzo, Fonte Dati, Rating / Note) -> contatti.
    Lo stesso studio nello stesso comune, trovato su più fonti, diventa un contatto solo."""
    if not righe:
        return []
    testa = [anagrafica.pulisci(x).lower() for x in righe[0]]

    def col(*nomi):
        return next((i for i, h in enumerate(testa) if any(n in h for n in nomi)), None)

    c = {'nome': 0, 'comune': col('comune'), 'zona': col('quartiere', 'zona'), 'cap': col('cap'),
         'tel': col('telefono'), 'email': col('email', 'pec'), 'sito': col('sito'), 'ind': col('indirizzo'),
         'fonte': col('fonte'), 'voto': col('rating')}
    vuoti = ('N/D', 'ND', '-', '#VALUE!', 'NONE')

    def v(r, k):
        i = c[k]
        x = anagrafica.pulisci(r[i]) if i is not None and i < len(r) and r[i] is not None else ''
        return '' if x.upper() in vuoti else x

    uniti = {}
    for r in righe[1:]:
        nome = v(r, 'nome')
        if not nome:
            continue
        comune = v(r, 'comune')
        chiave = re.sub(r'[^a-z0-9]+', ' ', (nome + ' | ' + comune).lower()).strip()
        x = uniti.setdefault(chiave, {'nome': nome, 'citta': comune, 'zona': '', 'cap': '', 'telefoni': [], 'email': '',
                                      'sito': '', 'indirizzo': '', 'fonti': [], 'voto': None, 'recensioni': 0, 'righe': 0})
        x['righe'] += 1
        for k, dest in (('zona', 'zona'), ('cap', 'cap'), ('sito', 'sito'), ('ind', 'indirizzo')):
            if v(r, k) and not x[dest]:
                x[dest] = v(r, k)
        if v(r, 'tel') and v(r, 'tel') not in x['telefoni']:
            x['telefoni'].append(v(r, 'tel'))
        if v(r, 'email') and not x['email']:
            x['email'] = re.split(r'[\s;,/]+', v(r, 'email'))[0]
        if v(r, 'fonte') and v(r, 'fonte') not in x['fonti']:
            x['fonti'].append(v(r, 'fonte'))
        voto, rec = _voto(v(r, 'voto'))
        if rec > x['recensioni']:
            x['voto'], x['recensioni'] = voto, rec
    chi = proprietario or 'Vincenzo Vignola'
    return [{'nome': x['nome'], 'telefoni': x['telefoni'], 'email': x['email'], 'sito': x['sito'],
             'indirizzo': x['indirizzo'], 'cap': x['cap'] if re.fullmatch(r'\d{5}', x['cap']) else '',
             'citta': x['citta'], 'zona': x['zona'],
             # la lista è di Vincenzo: le fonti originali restano solo come dettaglio
             'fonte': 'Ricerca personale di %s' % chi,
             'extra': {'origine': 'personale', 'proprietario': chi, 'file': file, 'fontiOriginali': x['fonti'],
                       'voto': x['voto'], 'recensioni': x['recensioni'], 'righeUnite': x['righe']}}
            for x in uniti.values()]


def chiavi(x):
    """Impronte per riconoscere la stessa persona o lo stesso studio."""
    k = set()
    for t in x.get('telefoni') or []:
        k.add('t:' + t['numero'])
    if x.get('telefono'):
        k.add('t:' + x['telefono'])
    if x.get('email'):
        k.add('e:' + x['email'].lower())
    if x.get('placeId'):
        k.add('g:' + x['placeId'])
    if x.get('codiceFiscale'):
        k.add('cf:' + x['codiceFiscale'].upper())
    return k


def _nome_norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', (s or '').lower()).strip()


MOTIVI_CHIAVE = {'t': 'stesso telefono', 'e': 'stessa email', 'g': 'stessa scheda Google dello studio', 'cf': 'stesso codice fiscale'}


def doppioni_clienti(prosp, clienti, placeid_luoghi):
    """Possibili clienti che sono già Clienti. «certo»: stesso telefono, email, codice fiscale
    o scheda Google dello studio. «possibile»: stesso nome, o stesso palazzo (la scheda Google
    dell'indirizzo trovata con la localizzazione: due studi possono stare allo stesso civico)."""
    certe, nomi, palazzi = {}, {}, {}
    for c in clienti:
        for k in chiavi(c):
            certe.setdefault(k, c)
        for n in (_nome_norm(c.get('nome')), _nome_norm(c.get('studio'))):
            if len(n) >= 4:
                nomi.setdefault(n, c)
        pid = placeid_luoghi.get(c.get('luogoId'))
        if pid:
            palazzi.setdefault(pid, c)
    out = []
    for p in prosp:
        if p.get('fase') == 'convertito' or p.get('clienteId'):
            continue
        k = next((k for k in chiavi(p) if k in certe), None)
        if k:
            tipo, valore = k.split(':', 1)
            out.append({'p': p, 'c': certe[k], 'livello': 'certo', 'motivo': '%s (%s)' % (MOTIVI_CHIAVE.get(tipo, tipo), valore)})
        elif _nome_norm(p.get('nome')) in nomi:
            out.append({'p': p, 'c': nomi[_nome_norm(p.get('nome'))], 'livello': 'possibile', 'motivo': 'stesso nome'})
        elif p.get('geoPlaceId') and p['geoPlaceId'] in palazzi:
            out.append({'p': p, 'c': palazzi[p['geoPlaceId']], 'livello': 'possibile', 'motivo': 'stesso indirizzo (stesso palazzo)'})
    return out


def aggiungi(esistenti, nuovi, clienti):
    """Aggiunge senza doppioni: salta chi e' gia' cliente o gia' nelle liste."""
    gia_clienti = set()
    for c in clienti:
        gia_clienti |= chiavi(c)
    gia_prospetti = set()
    for p in esistenti:
        gia_prospetti |= chiavi(p)
    conti = {'aggiunti': 0, 'giaClienti': 0, 'doppioni': 0}
    for n in nuovi:
        k = chiavi(n)
        if k & gia_clienti:
            conti['giaClienti'] += 1
            continue
        if k & gia_prospetti:
            conti['doppioni'] += 1
            continue
        esistenti.append(n)
        gia_prospetti |= k
        conti['aggiunti'] += 1
    return esistenti, conti


def da_apify(item):
    """Un risultato di Google Maps (Apify) -> dati del prospetto."""
    loc = item.get('location') or {}
    emails = item.get('emails') or []
    cap = ''
    m = re.search(r'\b(8\d{4})\b', item.get('address') or '')
    if m:
        cap = m.group(1)
    return {'nome': item.get('title'), 'studio': item.get('title'), 'telefono': item.get('phone'),
            'email': emails[0] if emails else '', 'sito': item.get('website'),
            'indirizzo': (item.get('address') or '').strip(' ,'), 'cap': cap, 'citta': item.get('city'),
            'zona': anagrafica.zona_da_cap(cap, item.get('city') or '') or item.get('neighborhood') or '',
            'lat': loc.get('lat'), 'lng': loc.get('lng'), 'placeId': item.get('placeId'),
            'maps': item.get('url'), 'fonte': 'Google Maps (Apify)',
            'extra': {'categoria': item.get('categoryName'), 'recensioni': item.get('reviewsCount'),
                      'voto': item.get('totalScore')}}


def da_rubrica(v):
    """Una voce della rubrica Telemaco (Registro Imprese) -> dati del prospetto."""
    s = lambda k: anagrafica.pulisci(v.get(k))
    return {'nome': s('denominazione'), 'studio': s('denominazione'), 'telefono': s('telefono'),
            'telefono2': s('telefono2'), 'email': s('email'), 'sito': s('sito'),
            'indirizzo': s('indirizzo'), 'cap': s('cap'), 'citta': s('comune'),
            'zona': s('quartiere'), 'lat': s('lat'), 'lng': s('lon'), 'placeId': s('place_id'),
            'maps': s('maps_url'), 'codiceFiscale': s('cf'), 'fonte': 'Registro Imprese (Telemaco)',
            'extra': {'ateco': s('ateco_desc'), 'forma': s('forma'), 'pec': s('pec')}}


def registra_esito(p, esito, oggi, nota='', prossima_data='', prossima_azione=''):
    """Aggiorna il prospetto dopo una telefonata. Restituisce i contatori da sommare
    ai sottoprodotti della settimana: {'telefonateNuovi': 0|1, 'appuntamenti': 0|1}."""
    e = ESITI.get(esito)
    if not e:
        raise ValueError('Esito sconosciuto: %s' % esito)
    p['storia'].append({'data': oggi, 'esito': esito, 'nota': (nota or '').strip()})
    p['fase'] = e['fase']
    if esito in ('non_risponde', 'segreteria'):
        p['tentativi'] = p.get('tentativi', 0) + 1
        if p['tentativi'] >= MAX_TENTATIVI_A_VUOTO:
            p['fase'] = 'in_pausa'
            p['prossimaData'] = _giorno(oggi, GIORNI_PAUSA)
            p['prossimaAzione'] = 'Riprovare dopo la pausa (%d tentativi a vuoto)' % p['tentativi']
            return {'telefonateNuovi': 0, 'appuntamenti': 0}
    else:
        p['tentativi'] = 0
    if esito == 'non_interessato':
        p['motivoScarto'] = (nota or 'Non interessato').strip()
    if esito == 'numero_errato':
        p['telefono'], p['telefoni'] = '', []
    p['prossimaData'] = prossima_data or _giorno(oggi, e['giorni'])
    p['prossimaAzione'] = prossima_azione or {
        'non_risponde': 'Richiamare', 'segreteria': 'Richiamare e chiedere dell’amministratore',
        'richiamare': 'Richiamare', 'interessato': 'Richiamare per fissare l’incontro',
        'appuntamento': 'Incontro', 'non_interessato': 'Ricontattare fra 6 mesi',
        'numero_errato': 'Cercare il numero giusto'}[esito]
    p['aggiornato'] = oggi
    return {'telefonateNuovi': 1 if e['tel'] else 0, 'appuntamenti': 1 if e['app'] else 0}


def coda_chiamate(prospetti, oggi, lista_id='', limite=40):
    """Chi chiamare adesso: prima i richiami scaduti o di oggi (dal piu' vecchio), poi i
    nuovi da contattare per priorita'. Solo chi ha un telefono."""
    scelti = [p for p in prospetti if p.get('telefono') and (not lista_id or p.get('listaId') == lista_id)
              and CONTROLLO_ALBERT.get(p.get('controlloAlbert') or 'da_controllare', {}).get('chiama', True)]
    richiami = [p for p in scelti if p['fase'] in ('in_contatto', 'interessato', 'in_pausa', 'scartato')
                and p.get('prossimaData') and p['prossimaData'] <= oggi]
    nuovi = [p for p in scelti if p['fase'] == 'da_contattare']
    richiami.sort(key=lambda p: (p['prossimaData'], -p.get('priorita', 0)))
    nuovi.sort(key=lambda p: -p.get('priorita', 0))
    return (richiami + nuovi)[:limite]


def imbuto(prospetti, lista_id=''):
    scelti = [p for p in prospetti if not lista_id or p.get('listaId') == lista_id]
    conti = dict((k, 0) for k, _, _ in FASI)
    for p in scelti:
        conti[p['fase']] = conti.get(p['fase'], 0) + 1
    contattati = sum(1 for p in scelti if any(s['esito'] not in ('non_risponde', 'segreteria', 'numero_errato')
                                             for s in p.get('storia') or []))
    appuntamenti = sum(1 for p in scelti if any(s['esito'] == 'appuntamento' for s in p.get('storia') or []))
    return {'fasi': conti, 'totale': len(scelti), 'parlati': contattati, 'appuntamenti': appuntamenti,
            'convertiti': conti['convertito'],
            'tassoAppuntamento': round(100 * appuntamenti / contattati) if contattati else 0}


def in_cliente(p, oggi):
    """Scheda cliente dal prospetto: la storia delle telefonate diventa il diario."""
    seguiti = [{'id': uuid.uuid4().hex[:8], 'data': s['data'], 'tipo': 'telefonata',
                'testo': ESITI.get(s['esito'], {}).get('nome', s['esito']) + (': ' + s['nota'] if s.get('nota') else ''),
                'prossimaAzione': '', 'prossimaData': '', 'fatto': True, 'creato': s['data']}
               for s in p.get('storia') or []]
    if p.get('prossimaData') and p['fase'] not in ('scartato',):
        seguiti.append({'id': uuid.uuid4().hex[:8], 'data': oggi, 'tipo': 'nota',
                        'testo': 'Diventato cliente dalla lista dei possibili clienti',
                        'prossimaAzione': p.get('prossimaAzione', ''), 'prossimaData': p['prossimaData'],
                        'fatto': False, 'creato': oggi})
    return {'id': 'cl-' + p['id'][3:], 'codiceCliente': '', 'nome': p['nome'], 'ruolo': p.get('ruolo', 'amministratore'),
            'studio': p.get('studio', ''), 'telefono': p.get('telefono', ''), 'telefoni': p.get('telefoni', []),
            'email': p.get('email', ''), 'emailPec': p.get('emailPec', False), 'sito': p.get('sito', ''),
            'indirizzo': p.get('indirizzo', ''), 'cap': p.get('cap', ''), 'citta': p.get('citta', ''),
            'luogoId': '', 'amministratoreId': '', 'fonte': p.get('fonte', ''), 'delibere': [], 'note': '',
            'seguiti': seguiti, 'avvisi': [], 'creato': oggi,
            'origine': {'base': 'possibili clienti', 'prospettoId': p['id'], 'importatoIl': oggi}}
