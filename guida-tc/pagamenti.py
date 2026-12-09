"""Pagamenti del TC: contratto -> piano rate -> fatture -> pagamenti -> solleciti.

Copia di lavoro: le fatture le emette l'amministrazione e il registro ufficiale e'
Albert. Qui solo funzioni pure (niente file, niente rete): il server legge, scrive
e invia. Gli stati si calcolano sempre, non si scrivono mai a mano."""
import copy, csv, datetime, hashlib, io, re

MODALITA = {'bonifico': 'Bonifico', 'finanziamento': 'Finanziamento', 'assegno': 'Assegno',
            'contanti': 'Contanti', 'altro': 'Altro'}
EVENTI = {'firma': 'alla firma', 'inizio': 'a inizio lavori', 'sal': 'a SAL',
          'fine': 'a fine lavori', 'data': 'a data fissa'}
STATI_FIN = {'richiesta': 'richiesta inviata', 'documenti': 'documenti mancanti',
             'approvata': 'approvata, si aspetta l’erogazione', 'erogata': 'erogata',
             'rifiutata': 'rifiutata'}
CANALI = ('whatsapp', 'email', 'entrambi')
SEGNAPOSTO = ('nome', 'cliente', 'cantiere', 'fattura', 'data_fattura', 'importo', 'residuo',
              'rif_contratto', 'termini', 'modalita', 'giorni_mancanti',
              'scadenza', 'giorni_ritardo', 'iban', 'intestatario', 'causale', 'finanziaria',
              'documenti', 'limite_rinegoziazione', 'recap')
SOGLIA_MCOM5 = 20000

IMPOSTAZIONI_DEFAULT = {
    'automatico': False,            # interruttore generale: senza, nessun invio parte da solo
    'iban': '', 'intestatario': '',
    'giorniScadenza': 30,           # scadenza proposta per una nuova fattura (gg data fattura)
    'pausaOre': 24,                 # fra due messaggi allo stesso contratto
    'bloccoPagamentoGiorni': 2,     # un pagamento appena registrato ferma i solleciti
    'sogliaContanti': 5000,
    # termini standard se ne' la fattura ne' il contratto li indicano
    'termini': {'giorni': 30, 'decorrenza': 'data_fattura'},
    # dopo l'ultimo livello (+15) si ripete ogni 7 giorni
    'ripeti': {'ogniGiorni': 7, 'massimo': 12},
    # rispetto: 'emissione' = dalla data della fattura, altrimenti dalla scadenza.
    # testoPrivato: variante per il privato (il testo base e' per l'amministratore)
    'livelli': [
        {'id': 'e0', 'nome': 'Invio fattura e termini', 'rispetto': 'emissione', 'giorni': 0, 'canale': 'entrambi', 'modo': 'bozza',
         'oggetto': 'Fattura n. {fattura} del {data_fattura} — {rif_contratto}',
         'testo': 'Gentile {nome}, le invio la fattura n. {fattura} del {data_fattura} di {importo} relativa a {rif_contratto}, '
                  'cantiere {cantiere}.\nTermini di pagamento: {termini}. La fattura si può saldare già da oggi; la scadenza è '
                  'il {scadenza}.\nModalità: {modalita} su IBAN {iban} intestato a {intestatario}, causale «{causale}».\n'
                  'Le chiedo cortesemente di inserirla nel primo riparto utile. Resto a disposizione per qualsiasi chiarimento.',
         'testoPrivato': 'Gentile {nome}, le invio la fattura n. {fattura} del {data_fattura} di {importo} per i lavori in '
                         '{cantiere} ({rif_contratto}).\nCome previsto: {termini}. Può pagare da subito e comunque entro il '
                         '{scadenza}.\nBonifico su IBAN {iban} intestato a {intestatario}, causale «{causale}». Se ha domande '
                         'sono a sua disposizione.'},
        {'id': 'p15', 'nome': 'Promemoria 15 giorni', 'giorni': -15, 'canale': 'email', 'modo': 'bozza',
         'oggetto': 'Promemoria: fattura n. {fattura} in scadenza il {scadenza}',
         'testo': 'Buongiorno {nome}, un promemoria: mancano 15 giorni alla scadenza della fattura n. {fattura} ({residuo}), '
                  'il {scadenza}. Bonifico su IBAN {iban}, causale «{causale}». Grazie!'},
        {'id': 'p7', 'nome': 'Promemoria 7 giorni', 'giorni': -7, 'canale': 'whatsapp', 'modo': 'bozza',
         'oggetto': 'Promemoria: fattura n. {fattura} in scadenza il {scadenza}',
         'testo': 'Buongiorno {nome}, manca una settimana alla scadenza della fattura n. {fattura} ({residuo}), il {scadenza}. '
                  'IBAN {iban}, causale «{causale}». Grazie e buona giornata!'},
        {'id': 'p1', 'nome': 'Scade domani', 'giorni': -1, 'canale': 'whatsapp', 'modo': 'bozza',
         'oggetto': 'Domani scade la fattura n. {fattura}',
         'testo': 'Buongiorno {nome}, domani, {scadenza}, scade la fattura n. {fattura} di {residuo}. Se ha già disposto il '
                  'bonifico, grazie e non consideri questo messaggio.'},
        {'id': 's1', 'nome': 'Scaduta da 1 giorno', 'giorni': 1, 'canale': 'entrambi', 'modo': 'bozza',
         'oggetto': 'Fattura n. {fattura} scaduta il {scadenza}',
         'testo': 'Buongiorno {nome}, la fattura n. {fattura} ({residuo}) è scaduta ieri, {scadenza}: forse le è sfuggita. '
                  'IBAN {iban}, causale «{causale}». Se ha già pagato, mi giri pure la contabile. Grazie!'},
        {'id': 's3', 'nome': 'Scaduta da 3 giorni', 'giorni': 3, 'canale': 'whatsapp', 'modo': 'bozza',
         'oggetto': 'Fattura n. {fattura} scaduta da {giorni_ritardo} giorni',
         'testo': 'Buongiorno {nome}, la fattura n. {fattura} ({residuo}) è scaduta da {giorni_ritardo} giorni. Mi indica '
                  'una data per il bonifico? IBAN {iban}, causale «{causale}». Grazie.'},
        {'id': 's7', 'nome': 'Scaduta da 7 giorni', 'giorni': 7, 'canale': 'entrambi', 'modo': 'bozza',
         'oggetto': 'Fattura n. {fattura} scaduta da {giorni_ritardo} giorni — {rif_contratto}',
         'testo': 'Buongiorno {nome}, la fattura n. {fattura} ({residuo}, {rif_contratto}) è scaduta da {giorni_ritardo} giorni. '
                  'Le chiedo cortesemente di regolarizzare o di indicarmi una data certa. Se è prevista un’assemblea, mi dica '
                  'la data e aspetto quella.'},
        {'id': 's15', 'nome': 'Scaduta da 15 giorni', 'giorni': 15, 'canale': 'entrambi', 'modo': 'bozza',
         'oggetto': 'Ancora aperta: fattura n. {fattura} scaduta da {giorni_ritardo} giorni',
         'testo': 'Buongiorno {nome}, la fattura n. {fattura} ({residuo}) è ancora aperta dopo {giorni_ritardo} giorni dalla '
                  'scadenza. È importante regolarizzare: attendo la conferma del bonifico (IBAN {iban}, causale «{causale}») '
                  'nei prossimi giorni. Grazie.'},
    ],
    'testoRicevuta': 'Buongiorno {nome}, ho ricevuto il pagamento di {importo} del {data}{rif}. Grazie per la puntualità!',
    'testoFinanziamento': 'Buongiorno {nome}, per completare il finanziamento con {finanziaria} '
                          'per il cantiere {cantiere} mancano ancora: {documenti}. Me li può '
                          'inviare appena possibile? Grazie!',
}

# ------------------------------------------------------------------ utilita'

def d_(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10]) if s else None
    except ValueError:
        return None

def num(x):
    try:
        return round(float(x), 2)
    except (TypeError, ValueError):
        return 0.0

def euro(x):
    s = '{:,.2f}'.format(num(x)).replace(',', 'X').replace('.', ',').replace('X', '.')
    return s + ' €'

def data_it(d):
    d = d_(d) if not isinstance(d, datetime.date) else d
    return d.strftime('%d/%m/%Y') if d else ''

def componi(testo, valori):
    return re.sub(r'\{(\w+)\}', lambda m: str(valori.get(m.group(1), m.group(0))), testo or '')

def unisci(base, sopra):
    out = copy.deepcopy(base)
    for k, v in (sopra or {}).items():
        out[k] = unisci(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out

def impostazioni(salvate):
    return unisci(IMPOSTAZIONI_DEFAULT, salvate)

def totale_contratto(c):
    return num(num(c.get('imponibile')) * (1 + num(c.get('iva')) / 100))

def importo_rata(c, r):
    if num(r.get('importo')) > 0:
        return num(r['importo'])
    return num(totale_contratto(c) * num(r.get('percentuale')) / 100)

# --------------------------------------------------------------- validazione

def _ok_data(v, nome, errori, obbligatoria=False):
    if v and not d_(v):
        errori.append('%s: data non valida' % nome)
    if obbligatoria and not v:
        errori.append('%s: obbligatoria' % nome)

def valida_contratto(c):
    e = []
    if not (c.get('cliente') or '').strip():
        e.append('Serve il cliente')
    if num(c.get('imponibile')) <= 0:
        e.append('L’imponibile deve essere maggiore di zero')
    if not 0 <= num(c.get('iva')) <= 30:
        e.append('IVA fra 0 e 30%')
    if c.get('modalita') not in MODALITA:
        e.append('Modalità di pagamento sconosciuta')
    _ok_data(c.get('dataFirma'), 'Data di firma', e)
    perc = 0
    for r in c.get('rate') or []:
        if r.get('evento') not in EVENTI:
            e.append('Rata «%s»: evento sconosciuto' % r.get('descrizione', ''))
        if num(r.get('percentuale')) <= 0 and num(r.get('importo')) <= 0:
            e.append('Rata «%s»: servono percentuale o importo' % r.get('descrizione', ''))
        perc += num(r.get('percentuale')) if num(r.get('importo')) <= 0 else \
            num(r['importo']) / max(totale_contratto(c), 0.01) * 100
        _ok_data(r.get('dataEvento'), 'Rata, data evento', e)
        _ok_data(r.get('dataPrevista'), 'Rata, data prevista', e)
    if perc > 100.5:
        e.append('Le rate superano il 100%% del contratto (%.1f%%)' % perc)
    if c.get('telefono') and len(re.sub(r'\D', '', c['telefono'])) < 8:
        e.append('Numero di telefono non valido')
    if c.get('email') and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', c['email']):
        e.append('Email non valida')
    fin = c.get('finanziamento') or {}
    if c.get('modalita') == 'finanziamento' and fin.get('stato') and fin['stato'] not in STATI_FIN:
        e.append('Stato del finanziamento sconosciuto')
    return e

def valida_fattura(f, contratti_id):
    e = []
    if f.get('contrattoId') not in contratti_id:
        e.append('Contratto inesistente')
    if not (f.get('numero') or '').strip():
        e.append('Serve il numero della fattura')
    if num(f.get('importo')) <= 0:
        e.append('Importo maggiore di zero')
    _ok_data(f.get('data'), 'Data fattura', e, True)
    _ok_data(f.get('scadenza'), 'Scadenza', e, True)
    if d_(f.get('data')) and d_(f.get('scadenza')) and d_(f['scadenza']) < d_(f['data']):
        e.append('La scadenza è prima della data della fattura')
    return e

def valida_pagamento(p, contratti_id):
    e = []
    if p.get('contrattoId') not in contratti_id:
        e.append('Contratto inesistente')
    if num(p.get('importo')) <= 0:
        e.append('Importo maggiore di zero')
    if p.get('modalita') not in MODALITA:
        e.append('Modalità di pagamento sconosciuta')
    _ok_data(p.get('data'), 'Data del pagamento', e, True)
    return e

def valida_impostazioni(imp):
    imp = impostazioni(imp)
    e = []
    iban = re.sub(r'\s', '', imp.get('iban') or '').upper()
    if iban and not re.match(r'^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$', iban):
        e.append('IBAN non valido')
    if iban.startswith('IT') and len(iban) != 27:
        e.append('Un IBAN italiano ha 27 caratteri')
    imp['iban'] = iban
    if not 24 <= num(imp['pausaOre']) <= 720:
        e.append('Pausa fra due solleciti: da 24 a 720 ore')
    if not 0 <= num(imp['bloccoPagamentoGiorni']) <= 15:
        e.append('Blocco dopo un pagamento: da 0 a 15 giorni')
    if not 1 <= num(imp['giorniScadenza']) <= 180:
        e.append('Scadenza fatture: da 1 a 180 giorni')
    r = imp['ripeti']
    if not 1 <= num(r.get('ogniGiorni')) <= 60:
        e.append('Ripetizione: ogni 1–60 giorni')
    if not 1 <= num(r.get('massimo')) <= 50:
        e.append('Numero massimo di solleciti: da 1 a 50')
    livelli = imp.get('livelli') or []
    if not 1 <= len(livelli) <= 16:
        e.append('Da 1 a 16 livelli di sollecito')
    for l in livelli:
        nome = l.get('nome') or 'livello'
        if not -30 <= num(l.get('giorni')) <= 120:
            e.append('%s: giorni dalla scadenza fra -30 e 120' % nome)
        if l.get('canale') not in CANALI:
            e.append('%s: canale sconosciuto' % nome)
        if l.get('modo') not in ('bozza', 'automatico'):
            e.append('%s: modo sconosciuto' % nome)
        if not (l.get('testo') or '').strip():
            e.append('%s: testo vuoto' % nome)
        ignoti = set(re.findall(r'\{(\w+)\}', (l.get('testo') or '') + (l.get('testoPrivato') or '') + (l.get('oggetto') or ''))) - set(SEGNAPOSTO)
        if ignoti:
            e.append('%s: segnaposto sconosciuti %s' % (nome, ' '.join('{%s}' % i for i in sorted(ignoti))))
        if l.get('modo') == 'automatico' and '{iban}' in (l.get('testo') or '') and not iban:
            e.append('%s: invio automatico con {iban} ma l’IBAN non è impostato' % nome)
    return imp, e

# ------------------------------------------------------------------- calcolo

def alloca(fatture, pagamenti):
    """Pagamenti in ordine di data. Uno legato a una fattura va prima su quella; il resto
    (o un pagamento generico) chiude le fatture aperte dello stesso contratto dalla piu'
    vecchia. Torna {fattura: {pagato, saldataIl}} e {contratto: credito non usato}."""
    stato = dict((f['id'], {'pagato': 0.0, 'saldataIl': None, 'importo': num(f['importo']),
                            'contratto': f['contrattoId'], 'ordine': (f.get('scadenza') or '', f.get('data') or '')})
                 for f in fatture)
    credito = {}
    for p in sorted(pagamenti, key=lambda p: (p.get('data') or '', p.get('id') or '')):
        resto = num(p['importo'])

        def versa(fid):
            nonlocal resto
            s = stato[fid]
            quota = min(resto, round(s['importo'] - s['pagato'], 2))
            if quota <= 0:
                return
            s['pagato'] = round(s['pagato'] + quota, 2)
            resto = round(resto - quota, 2)
            if s['pagato'] >= s['importo'] - 0.005:
                s['saldataIl'] = p.get('data')

        if p.get('fatturaId') in stato:
            versa(p['fatturaId'])
        for fid in sorted((k for k, s in stato.items() if s['contratto'] == p['contrattoId']),
                          key=lambda k: stato[k]['ordine']):
            if resto <= 0:
                break
            versa(fid)
        if resto > 0:
            credito[p['contrattoId']] = round(credito.get(p['contrattoId'], 0) + resto, 2)
    return stato, credito

def stato_fattura(f, pagato, oggi):
    residuo = round(num(f['importo']) - pagato, 2)
    scad = d_(f.get('scadenza'))
    ritardo = (oggi - scad).days if scad and scad < oggi and residuo > 0.005 else 0
    if residuo <= 0.005:
        stato = 'pagata'
    elif f.get('contestata'):
        stato = 'contestata'
    elif ritardo > 0:
        stato = 'scaduta'
    elif pagato > 0:
        stato = 'parziale'
    elif scad and (scad - oggi).days <= 7:
        stato = 'in_scadenza'
    else:
        stato = 'fatturata'
    return {'stato': stato, 'pagato': round(pagato, 2), 'residuo': max(residuo, 0.0),
            'giorniRitardo': ritardo, 'parziale': 0 < pagato < num(f['importo']) - 0.005}

def _rata_scattata(c, r, oggi):
    if r.get('evento') == 'firma':
        return bool(d_(c.get('dataFirma')))
    if r.get('evento') == 'data':
        return bool(d_(r.get('dataPrevista'))) and d_(r['dataPrevista']) <= oggi
    return bool(d_(r.get('dataEvento')))

def calcola(dati, oggi, imp):
    contratti = dati.get('contratti', [])
    fatture = dati.get('fatture', [])
    pagamenti = dati.get('pagamenti', [])
    per_id = dict((c['id'], c) for c in contratti)
    allocate, credito = alloca(fatture, pagamenti)

    out_f = []
    for f in fatture:
        c = per_id.get(f['contrattoId'], {})
        x = dict(f, **stato_fattura(f, allocate[f['id']]['pagato'], oggi))
        x.update(saldataIl=allocate[f['id']]['saldataIl'], cliente=c.get('cliente', ''),
                 cantiere=c.get('cantiere', ''))
        out_f.append(x)
    f_per_c = {}
    for f in out_f:
        f_per_c.setdefault(f['contrattoId'], []).append(f)

    controlli, out_c, previste = [], [], []
    for c in contratti:
        tot = totale_contratto(c)
        miei = f_per_c.get(c['id'], [])
        fatturato = round(sum(num(f['importo']) for f in miei), 2)
        incassato = round(sum(num(p['importo']) for p in pagamenti if p['contrattoId'] == c['id']), 2)
        rate = []
        for r in c.get('rate') or []:
            fatt = [f for f in miei if f.get('rataId') == r['id']]
            scattata = _rata_scattata(c, r, oggi)
            st = 'fatturata' if fatt else ('da_fatturare' if scattata else 'futura')
            rate.append(dict(r, importoCalcolato=importo_rata(c, r), stato=st))
            if st == 'da_fatturare':
                controlli.append({'tipo': 'rata', 'contrattoId': c['id'],
                                  'testo': '%s: rata «%s» (%s) scattata ma non ancora fatturata'
                                           % (c['cliente'], r.get('descrizione') or EVENTI[r['evento']],
                                              euro(importo_rata(c, r)))})
            if st != 'fatturata':
                prev = d_(r.get('dataPrevista')) or (oggi if st == 'da_fatturare' else None)
                if prev:
                    previste.append((prev + datetime.timedelta(days=int(num(imp['giorniScadenza']))),
                                     importo_rata(c, r)))
        if fatturato > tot + 0.5:
            controlli.append({'tipo': 'eccesso', 'contrattoId': c['id'],
                              'testo': '%s: fatturato %s oltre il contratto (%s)' % (c['cliente'], euro(fatturato), euro(tot))})
        if num(c.get('imponibile')) > SOGLIA_MCOM5 and not c.get('mcom5'):
            controlli.append({'tipo': 'mcom5', 'contrattoId': c['id'],
                              'testo': '%s: contratto sopra %s senza M-COM-5 segnato' % (c['cliente'], euro(SOGLIA_MCOM5))})
        if credito.get(c['id']):
            controlli.append({'tipo': 'credito', 'contrattoId': c['id'],
                              'testo': '%s: %s pagati senza una fattura da chiudere (manca una fattura?)'
                                       % (c['cliente'], euro(credito[c['id']]))})
        stati = [f['stato'] for f in miei]
        sintesi = 'scaduta' if 'scaduta' in stati else 'contestata' if 'contestata' in stati else \
            'aperta' if any(s != 'pagata' for s in stati) or incassato < tot - 0.5 else 'saldato'
        out_c.append(dict(c, totale=tot, fatturato=fatturato, incassato=incassato,
                          residuo=round(max(tot - incassato, 0), 2), credito=credito.get(c['id'], 0),
                          rate=rate, sintesi=sintesi))
    for p in pagamenti:
        if p.get('modalita') == 'contanti' and num(p['importo']) >= num(imp['sogliaContanti']):
            c = per_id.get(p['contrattoId'], {})
            controlli.append({'tipo': 'contanti', 'contrattoId': p['contrattoId'],
                              'testo': '%s: pagamento in contanti di %s oltre la soglia di legge impostata (%s)'
                                       % (c.get('cliente', ''), euro(p['importo']), euro(imp['sogliaContanti']))})

    aperte = [f for f in out_f if f['stato'] != 'pagata']
    aging = {'0-30': 0.0, '31-60': 0.0, '61-90': 0.0, '90+': 0.0}
    for f in aperte:
        g = f['giorniRitardo']
        if g > 0:
            k = '0-30' if g <= 30 else '31-60' if g <= 60 else '61-90' if g <= 90 else '90+'
            aging[k] = round(aging[k] + f['residuo'], 2)
    anno, mese = oggi.year, oggi.month
    inc_mese = sum(num(p['importo']) for p in pagamenti if d_(p['data']) and d_(p['data']).year == anno and d_(p['data']).month == mese)
    inc_anno = sum(num(p['importo']) for p in pagamenti if d_(p['data']) and d_(p['data']).year == anno)
    inc_sett = sum(num(p['importo']) for p in pagamenti if d_(p['data']) and 0 <= (oggi - d_(p['data'])).days < 7)
    saldate = [f for f in out_f if f['stato'] == 'pagata' and d_(f.get('saldataIl')) and d_(f.get('data'))
               and (oggi - d_(f['saldataIl'])).days <= 365]
    peso = sum(num(f['importo']) for f in saldate)
    dso = round(sum((d_(f['saldataIl']) - d_(f['data'])).days * num(f['importo']) for f in saldate) / peso) if peso else None
    puntuali = [f for f in saldate if d_(f.get('scadenza')) and d_(f['saldataIl']) <= d_(f['scadenza'])]
    previsione = {}
    for n in (30, 60, 90):
        lim = oggi + datetime.timedelta(days=n)
        previsione[str(n)] = round(sum(f['residuo'] for f in aperte if f['stato'] != 'contestata'
                                       and (d_(f.get('scadenza')) or oggi) <= lim)
                                   + sum(i for q, i in previste if q <= lim), 2)
    non_fatturato = sum(r['importoCalcolato'] for c in out_c for r in c['rate'] if r['stato'] != 'fatturata')
    kpi = {'incassatoMese': round(inc_mese, 2), 'incassatoAnno': round(inc_anno, 2),
           'incassatoSettimana': round(inc_sett, 2),
           'daIncassare': round(sum(f['residuo'] for f in aperte) + non_fatturato, 2),
           'scaduto': round(sum(aging.values()), 2), 'fattureScadute': sum(1 for f in aperte if f['giorniRitardo'] > 0),
           'aging': aging, 'dso': dso,
           'puntualita': round(100 * len(puntuali) / len(saldate)) if saldate else None,
           'previsione': previsione}
    seguire = sorted([f for f in aperte if f['stato'] in ('scaduta', 'in_scadenza', 'parziale')],
                     key=lambda f: -f['residuo'] * (1 + f['giorniRitardo'] / 10.0))
    return {'contratti': out_c, 'fatture': out_f, 'pagamenti': pagamenti, 'kpi': kpi,
            'controlli': controlli, 'daSeguire': seguire}

# ----------------------------------------------------------------- solleciti

def scadenza_da_termini(data, giorni, decorrenza='data_fattura'):
    """'30 giorni data fattura' o '30 giorni fine mese' -> data di scadenza (AAAA-MM-GG)."""
    d = d_(data)
    if not d:
        return ''
    s = d + datetime.timedelta(days=int(num(giorni)))
    if decorrenza == 'fine_mese':
        prossimo = (s.replace(day=28) + datetime.timedelta(days=4))
        s = prossimo - datetime.timedelta(days=prossimo.day)
    return s.isoformat()

def termini_di(f, c, imp):
    t = imp.get('termini') or {}
    g = f.get('terminiGiorni') if f.get('terminiGiorni') not in (None, '') else c.get('terminiGiorni')
    if g in (None, ''):
        g = t.get('giorni', imp.get('giorniScadenza', 30))
    dec = f.get('terminiDecorrenza') or c.get('terminiDecorrenza') or t.get('decorrenza') or 'data_fattura'
    return int(num(g)), dec

def termini_testo(giorni, decorrenza):
    if not giorni:
        return 'pagamento a vista, alla ricezione della fattura'
    return 'pagamento a %d giorni %s' % (giorni, 'fine mese' if decorrenza == 'fine_mese' else 'dalla data della fattura')

def riferimento_contratto(f, c):
    rif = (f.get('riferimentoContratto') or '').strip()
    if rif:
        return rif
    if c.get('numeroContratto'):
        rif = 'contratto n. %s' % c['numeroContratto']
    if c.get('dataFirma'):
        rif = (rif + ' del ' if rif else 'contratto del ') + data_it(c['dataFirma'])
    return rif or 'i lavori concordati'

def date_livelli(f, livelli):
    """(data, livello) per una fattura: i livelli prima della scadenza che cadrebbero
    prima dell'emissione si saltano (una fattura a 10 giorni non ha il «mancano 15»)."""
    data, scad = d_(f.get('data')), d_(f.get('scadenza'))
    out = []
    for l in livelli:
        base = data if l.get('rispetto') == 'emissione' else scad
        if not base:
            continue
        q = base + datetime.timedelta(days=int(num(l.get('giorni'))))
        if data and q < data:
            continue
        out.append((q, l))
    return sorted(out, key=lambda x: (x[0], 0 if x[1].get('rispetto') == 'emissione' else 1))

def valori_testo(f, c, imp, oggi):
    fin = c.get('finanziamento') or {}
    return {'nome': c.get('destinatario') or c.get('cliente', ''), 'cliente': c.get('cliente', ''),
            'cantiere': c.get('cantiere') or '', 'fattura': f.get('numero', ''),
            'data_fattura': data_it(f.get('data')), 'importo': euro(f.get('importo')),
            'residuo': euro(f.get('residuo', f.get('importo'))), 'scadenza': data_it(f.get('scadenza')),
            'giorni_ritardo': f.get('giorniRitardo', 0),
            # vuoti restano visibili da correggere: l'invio automatico con {iban} senza IBAN
            # e' comunque rifiutato dalla validazione delle impostazioni
            'iban': imp.get('iban') or '[IBAN da impostare]',
            'intestatario': imp.get('intestatario') or '[intestatario da impostare]',
            'causale': 'Saldo fattura n. %s del %s' % (f.get('numero', ''), data_it(f.get('data'))),
            'finanziaria': fin.get('finanziaria', ''), 'documenti': fin.get('documenti', ''),
            'rif_contratto': riferimento_contratto(f, c), 'termini': termini_testo(*termini_di(f, c, imp)),
            'modalita': 'bonifico bancario' if c.get('modalita', 'bonifico') == 'bonifico' else MODALITA.get(c.get('modalita'), 'bonifico').lower(),
            'giorni_mancanti': (d_(f['scadenza']) - oggi).days if d_(f.get('scadenza')) else '',
            # mansionario (parte 3, p. 19): rinegoziazione in soluzione unica, max 30 giorni dalla scadenza originale
            'limite_rinegoziazione': data_it(d_(f['scadenza']) + datetime.timedelta(days=30)) if d_(f.get('scadenza')) else ''}

def solleciti_dovuti(calc, dati, imp, adesso, tutti=False):
    """Per ogni fattura aperta: il prossimo sollecito della scala, quando tocca e,
    se c'e', il motivo per cui e' fermo. Dopo l'ultimo livello si ripete l'ultimo
    ogni N giorni fino al massimo. Un solo sollecito conta anche se fatto a mano.
    tutti=True: anche quelli non ancora dovuti (anteprima di un sollecito a mano)."""
    oggi = adesso.date()
    livelli = sorted(imp['livelli'], key=lambda l: num(l['giorni']))
    fatti = dati.get('solleciti', [])
    per_c = dict((c['id'], c) for c in calc['contratti'])
    out = []
    for f in calc['fatture']:
        if f['stato'] in ('pagata',) or not d_(f.get('scadenza')) or not livelli:
            continue
        c = per_c.get(f['contrattoId'], {})
        miei = sorted((s for s in fatti if s.get('fatturaId') == f['id']), key=lambda s: s['quando'])
        n = len(miei)
        blocco = ''
        # a fattura gia' scaduta i livelli "prima della scadenza" mai mandati si saltano:
        # un promemoria che dice "scade il..." su una fattura scaduta sarebbe sbagliato
        mandati = set(x.get('livello') for x in miei)
        fatto = lambda l: l.get('id') in mandati or l.get('nome') in mandati
        date_l = date_livelli(f, livelli)
        if not date_l:
            continue
        e0 = next((l for _, l in date_l if l.get('rispetto') == 'emissione'), None)
        passati = [(q, l) for q, l in date_l if q <= oggi]
        if e0 and not fatto(e0):
            # il primo messaggio con fattura e termini viene sempre prima di tutti gli altri
            liv, dovuto = e0, d_(f.get('data')) or oggi
        elif passati:
            q, liv = passati[-1]          # il livello di oggi: quelli precedenti non mandati si saltano
            dovuto = q
            if fatto(liv):
                futuri = [(q2, l2) for q2, l2 in date_l if q2 > oggi]
                if futuri:
                    dovuto, liv = futuri[0]
                else:                     # oltre l'ultimo livello: si ripete ogni N giorni
                    dovuto = d_(miei[-1]['quando']) + datetime.timedelta(days=int(num(imp['ripeti']['ogniGiorni'])))
        else:
            dovuto, liv = date_l[0]
        if n >= int(num(imp['ripeti']['massimo'])):
            # il tetto vale sempre, anche se nella scala restano livelli non usati
            blocco = 'raggiunto il massimo di %d solleciti' % int(num(imp['ripeti']['massimo']))
        promessa = d_(f.get('promessa'))
        if f['stato'] == 'contestata':
            blocco = 'fattura contestata'
        elif promessa and promessa >= oggi:
            blocco = 'promessa di pagamento al %s' % data_it(promessa)
        elif promessa:
            dovuto = min(dovuto, promessa + datetime.timedelta(days=1))
        fin = c.get('finanziamento') or {}
        testo_modello, oggetto_modello = liv['testo'], liv.get('oggetto', '')
        if c.get('soggetto') == 'privato' and liv.get('testoPrivato'):
            testo_modello = liv['testoPrivato']
        if c.get('modalita') == 'finanziamento' and fin.get('stato') in ('richiesta', 'documenti', 'approvata'):
            if fin['stato'] == 'approvata' or not (fin.get('documenti') or '').strip():
                blocco = blocco or 'finanziamento %s' % STATI_FIN[fin['stato']]
            else:
                testo_modello = imp['testoFinanziamento']
                oggetto_modello = 'Documenti per il finanziamento — {cantiere}'
        ultimo_pag = max((d_(p['data']) for p in dati.get('pagamenti', [])
                          if p['contrattoId'] == f['contrattoId'] and d_(p.get('data'))), default=None)
        if not blocco and ultimo_pag and (oggi - ultimo_pag).days < int(num(imp['bloccoPagamentoGiorni'])):
            blocco = 'pagamento appena registrato (%s): prima abbinalo' % data_it(ultimo_pag)
        ultimo_sol = max((s['quando'] for s in fatti if s.get('contrattoId') == f['contrattoId']), default=None)
        if not blocco and ultimo_sol:
            ore = (adesso - datetime.datetime.fromisoformat(ultimo_sol)).total_seconds() / 3600
            if ore < num(imp['pausaOre']):
                blocco = 'già scritto il %s' % data_it(ultimo_sol[:10])
        if not tutti and oggi < dovuto and not (blocco and blocco.startswith('raggiunto')):
            continue
        val = valori_testo(f, c, imp, oggi)
        out.append({'chiave': '%s:%d' % (f['id'], n), 'fatturaId': f['id'], 'contrattoId': f['contrattoId'],
                    'cliente': c.get('cliente', ''), 'numero': f.get('numero', ''), 'residuo': f['residuo'],
                    'giorniRitardo': f['giorniRitardo'], 'n': n + 1, 'livello': liv['nome'], 'livelloId': liv.get('id', ''),
                    'canale': liv['canale'], 'modo': liv['modo'], 'dovutoIl': dovuto.isoformat(),
                    'blocco': blocco, 'testo': componi(testo_modello, val),
                    'oggetto': componi(oggetto_modello, val),
                    'telefono': c.get('telefono', ''), 'email': c.get('email', '')})
    return sorted(out, key=lambda s: (bool(s['blocco']), -s['giorniRitardo']))

# ----------------------------------------------------- incassi da fuori (CSV, mail)

def numero_it(s):
    s = re.sub(r'[^\d,.\-]', '', str(s or ''))
    if not s:
        return None
    if ',' in s and '.' in s:
        s = s.replace('.', '').replace(',', '.') if s.rfind(',') > s.rfind('.') else s.replace(',', '')
    elif ',' in s:
        s = s.replace(',', '.')
    elif s.count('.') > 1:
        s = s.replace('.', '')
    try:
        return round(float(s), 2)
    except ValueError:
        return None

def data_libera(s):
    s = (s or '').strip()
    for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d.%m.%Y', '%d/%m/%y'):
        try:
            return datetime.datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None

def _chiave(*parti):
    return hashlib.sha1('|'.join(str(p) for p in parti).encode()).hexdigest()[:16]

def leggi_csv(testo):
    """Estratto conto esportato dalla banca: tiene solo gli accrediti."""
    testo = testo.lstrip('﻿')
    try:
        dialetto = csv.Sniffer().sniff(testo[:4000], delimiters=';,\t')
    except csv.Error:
        dialetto = csv.excel
        dialetto.delimiter = ';'
    righe = [r for r in csv.reader(io.StringIO(testo), dialetto) if any(x.strip() for x in r)]
    testa_i = next((i for i, r in enumerate(righe) if any('data' in x.lower() for x in r)), None)
    if testa_i is None:
        raise ValueError('Non trovo la riga di intestazione (manca una colonna «Data»)')
    testa = [x.strip().lower() for x in righe[testa_i]]

    def col(*parole, escludi=()):
        for i, h in enumerate(testa):
            if any(p in h for p in parole) and not any(x in h for x in escludi):
                return i
        return None
    c_data = col('data contabile', 'data operazione', 'data')
    c_avere = col('avere', 'accredit', 'entrate')
    c_importo = col('importo', escludi=('dare', 'addebit'))
    c_descr = col('descrizione', 'causale', 'dettagli', 'operazione', escludi=('data',))
    if c_avere is None and c_importo is None:
        raise ValueError('Non trovo la colonna degli importi (Importo o Avere/Accrediti)')
    out = []
    for r in righe[testa_i + 1:]:
        get = lambda i: r[i] if i is not None and i < len(r) else ''
        importo = numero_it(get(c_avere) if c_avere is not None else get(c_importo))
        data = data_libera(get(c_data))
        if not importo or importo <= 0 or not data:
            continue
        descr = ' '.join(get(c_descr).split()) if c_descr is not None else ' '.join(r)
        out.append({'data': data.isoformat(), 'importo': importo, 'descrizione': descr[:300],
                    'fonte': 'csv', 'chiave': 'csv:' + _chiave(data, importo, descr)})
    return out

RE_IMPORTO = re.compile(r'(?:€|EUR|euro)\s*([\d.]+,\d{2})|([\d.]+,\d{2})\s*(?:€|EUR|euro)', re.I)
RE_BONIFICO = re.compile(r'bonific|accredit|contabile|\bCRO\b|\bTRN\b', re.I)

def movimenti_da_email(messaggi):
    out = []
    for m in messaggi:
        testo = ' '.join(str(m.get(k) or '') for k in ('subject', 'messageText', 'snippet'))
        if not RE_BONIFICO.search(testo):
            continue
        mid = m.get('messageId') or m.get('id') or ''
        quando = str(m.get('messageTimestamp') or '')[:10]
        data = d_(quando) or datetime.date.today()
        visti = set()
        for a, b in RE_IMPORTO.findall(testo):
            imp = numero_it(a or b)
            if imp and imp > 0 and imp not in visti:
                visti.add(imp)
                out.append({'data': data.isoformat(), 'importo': imp,
                            'descrizione': ' '.join(((m.get('subject') or '') + ' — ' +
                                                     (m.get('snippet') or m.get('messageText') or '')).split())[:300],
                            'mittente': m.get('sender') or m.get('from') or '',
                            'fonte': 'gmail', 'chiave': 'gmail:%s:%s' % (mid, imp)})
    return out

def abbina(movimenti, calc, ignorati=()):
    """Per ogni accredito le fatture aperte che gli somigliano: stesso importo (residuo
    o totale), numero di fattura o nome del cliente nella causale."""
    aperte = [f for f in calc['fatture'] if f['stato'] != 'pagata']
    registrati = set((p.get('data'), num(p.get('importo'))) for p in calc['pagamenti'])
    per_c = dict((c['id'], c) for c in calc['contratti'])
    out = []
    for m in movimenti:
        if m['chiave'] in ignorati:
            continue
        basso = m['descrizione'].lower() + ' ' + m.get('mittente', '').lower()
        cand = []
        for f in aperte:
            punti, motivi = 0, []
            if abs(m['importo'] - f['residuo']) < 0.01:
                punti += 3; motivi.append('importo = residuo')
            elif abs(m['importo'] - num(f['importo'])) < 0.01:
                punti += 2; motivi.append('importo = fattura')
            if f.get('numero') and re.search(r'(?<![\w])%s(?![\w])' % re.escape(f['numero'].lower()), basso):
                punti += 3; motivi.append('numero fattura in causale')
            c = per_c.get(f['contrattoId'], {})
            parole = [w for w in re.findall(r'\w{4,}', (c.get('cliente', '') + ' ' + (c.get('destinatario') or '')).lower())
                      if w not in ('condominio', 'studio', 'amministrazioni', 'amministrazione', 'srl', 'sas', 'snc')]
            trovate = [w for w in parole if w in basso]
            if trovate:
                punti += min(len(trovate), 2); motivi.append('nome in causale')
            if punti >= 3:
                cand.append({'fatturaId': f['id'], 'contrattoId': f['contrattoId'], 'numero': f['numero'],
                             'cliente': f['cliente'], 'residuo': f['residuo'], 'punti': punti, 'motivi': motivi})
        cand.sort(key=lambda x: -x['punti'])
        out.append(dict(m, candidati=cand[:3], giaRegistrato=(m['data'], m['importo']) in registrati))
    return out

def riepilogo_testo(calc, oggi):
    k = calc['kpi']
    if not calc['contratti']:
        return ''
    righe = ['PAGAMENTI',
             '- incassato negli ultimi 7 giorni: %s (mese %s)' % (euro(k['incassatoSettimana']), euro(k['incassatoMese'])),
             '- scaduto: %s su %d fatture; da incassare in tutto %s' % (euro(k['scaduto']), k['fattureScadute'], euro(k['daIncassare'])),
             '- previsione di incasso a 30 giorni: %s' % euro(k['previsione']['30'])]
    for f in calc['daSeguire'][:3]:
        righe.append('  · %s, fattura %s: %s%s' % (f['cliente'], f['numero'], euro(f['residuo']),
                                                  ' (%d gg di ritardo)' % f['giorniRitardo'] if f['giorniRitardo'] else ' in scadenza'))
    return '\n'.join(righe)


# ------------------------------------------------- v1.136.0 — dal mansionario
# Scala dei solleciti del mansionario (parte 2 p. 25-26, parte 3 pp. 13-21): sempre piu' pressante.
# Tono: cortese -> aiuto ("le sara' sfuggito") -> rinegoziazione -> mail formali 1/2/3 -> messa in mora.
# Si attiva da Impostazioni solleciti con «Usa la scala del mansionario»; ogni livello resta regolabile.
LIVELLI_MANSIONARIO = [
    {'id': 'e0', 'nome': 'Invio fattura e termini', 'tono': 'cortese', 'rispetto': 'emissione', 'giorni': 0, 'canale': 'entrambi', 'modo': 'bozza',
     'oggetto': 'Fattura n. {fattura} del {data_fattura} — {rif_contratto}',
     'testo': 'Gentile {nome}, le invio la fattura n. {fattura} del {data_fattura} di {importo} relativa a {rif_contratto}, cantiere {cantiere}.\n'
              'Termini: {termini}: da saldare entro il {scadenza}.\nBonifico su IBAN {iban} intestato a {intestatario}, '
              'indicando in causale «{causale}» (il numero di fattura ci permette di registrarlo subito).\n'
              'Le chiedo cortesemente di inserirla nel primo riparto utile. Resto a disposizione.'},
    {'id': 'p7', 'nome': 'Promemoria 7 giorni prima', 'tono': 'cortese', 'giorni': -7, 'canale': 'whatsapp', 'modo': 'bozza',
     'oggetto': 'Promemoria: fattura n. {fattura} in scadenza il {scadenza}',
     'testo': 'Buongiorno {nome}, come d’accordo le ricordo che il {scadenza} scade la fattura n. {fattura} ({residuo}). '
              'IBAN {iban}, causale «{causale}». Grazie e buona giornata!'},
    {'id': 'p1', 'nome': 'Scade domani', 'tono': 'cortese', 'giorni': -1, 'canale': 'whatsapp', 'modo': 'bozza',
     'oggetto': 'Domani scade la fattura n. {fattura}',
     'testo': 'Buongiorno {nome}, domani, {scadenza}, scade la fattura n. {fattura} di {residuo}. Se ha già disposto il bonifico, '
              'grazie e non consideri questo messaggio.'},
    {'id': 's1', 'nome': 'Scaduta da 1 giorno — telefonata', 'tono': 'aiuto', 'giorni': 1, 'canale': 'whatsapp', 'modo': 'bozza',
     'oggetto': 'Fattura n. {fattura} scaduta il {scadenza}',
     'testo': 'Buongiorno {nome}, chiudendo le mie pratiche ho visto che la fattura n. {fattura} ({residuo}) per {cantiere} è scaduta ieri. '
              'Preso com’è da riunioni e assemblee, le sarà sfuggita: vuole che scegliamo insieme una data per il bonifico? '
              'Se ha già pagato, mi giri pure la contabile. Grazie!'},
    {'id': 's7', 'nome': 'Scaduta da 7 giorni — proposta di rinegoziazione', 'tono': 'rinegoziazione', 'giorni': 7, 'canale': 'entrambi', 'modo': 'bozza',
     'oggetto': 'Fattura n. {fattura}: fissiamo una nuova data — {rif_contratto}',
     'testo': 'Buongiorno {nome}, la fattura n. {fattura} ({residuo}) è scaduta da {giorni_ritardo} giorni. La invito a saldarla appena possibile; '
              'se le serve qualche giorno possiamo fissare insieme una nuova data di pagamento in un’unica soluzione, al massimo entro il '
              '{limite_rinegoziazione}: le preparo il documento di rinegoziazione da firmare in giornata. Mi fa sapere? Grazie.'},
    {'id': 's10', 'nome': 'Mail formale — primo invio', 'tono': 'formale', 'giorni': 10, 'canale': 'email', 'modo': 'bozza',
     'oggetto': 'RILEVAZIONE INSOLVENZA {cantiere}, PRIMO INVIO',
     'testo': 'Gentile Cliente,\nricevo segnalazione dalla contabilità del mancato pagamento della fattura n. {fattura} del {data_fattura} '
              '({residuo}) relativa a {cantiere}.\nLa prego di volermi contattare a stretto giro per definire la posizione.'},
    {'id': 's17', 'nome': 'Mail formale — secondo invio', 'tono': 'formale', 'giorni': 17, 'canale': 'email', 'modo': 'bozza',
     'oggetto': 'RILEVAZIONE INSOLVENZA {cantiere}, SECONDO INVIO',
     'testo': 'Gentile Cliente,\nfaccio seguito alla mia precedente per segnalare che risulta ancora insoluta la fattura n. {fattura} '
              '({residuo}). Si invita a voler provvedere entro 2 giorni dalla ricezione della presente.'},
    {'id': 's23', 'nome': 'Ultimo invio e preavviso di messa in mora', 'tono': 'mora', 'giorni': 23, 'canale': 'email', 'modo': 'bozza',
     'oggetto': 'RILEVAZIONE INSOLVENZA {cantiere}, ULTIMO INVIO E PREAVVISO DI MESSA IN MORA',
     'testo': 'Gentile Cliente,\ncon riferimento a quanto in oggetto, devo mio malgrado rilevare l’assenza di riscontro alle comunicazioni '
              'precedenti relative alla fattura n. {fattura} ({residuo}).\nLa invito a voler provvedere ENTRO E NON OLTRE 7 GIORNI DALLA '
              'RICEZIONE DELLA PRESENTE, indicando gli estremi del pagamento.\nDevo anticipare che, inutilmente decorso il termine sopra '
              'indicato, non potremo escludere azioni dirette di recupero da parte dei Ns Uffici Legali.\n'
              'Qualora avesse già provveduto, La invito a ritenere nulla la presente comunicazione.'},
]
TONI = {'cortese': 'cortese', 'aiuto': 'aiuto', 'rinegoziazione': 'rinegoziazione', 'formale': 'formale', 'mora': 'messa in mora'}

# Tabella delle condizioni di pagamento standard (parte 2, p. 26 — immagine trascritta, DA VERIFICARE con l'RA)
CONDIZIONI_MANSIONARIO = [
    {'da': 0, 'a': 1200, 'A': [('Saldo a fine lavori', 100, 'fine')],
     'B': [('Acconto', 30, 'firma'), ('Saldo a 15 gg dal fine lavori', 70, 'fine')]},
    {'da': 1201, 'a': 19999, 'A': [('Acconto', 50, 'firma'), ('Saldo a fine lavori', 50, 'fine')],
     'B': [('Acconto', 30, 'firma'), ('Fine lavori', 50, 'fine'), ('Saldo a 30 gg dal fine lavori', 20, 'fine')]},
    {'da': 20000, 'a': 50000, 'A': [('Acconto', 30, 'firma'), ('SAL al 50% dei lavori', 30, 'sal'), ('Fine lavori', 30, 'fine'),
                                    ('Saldo a 30 gg dal fine lavori', 10, 'fine')], 'B': []},
    {'da': 50001, 'a': 100000, 'A': [('Acconto', 30, 'firma'), ('SAL al 30% dei lavori', 20, 'sal'), ('SAL al 60% dei lavori', 20, 'sal'),
                                     ('Fine lavori', 20, 'fine'), ('Saldo a 30 gg dal fine lavori', 5, 'fine'),
                                     ('Saldo a 60 gg dal fine lavori', 5, 'fine')], 'B': []},
    {'da': 100001, 'a': None, 'A': [('Acconto', 30, 'firma'), ('Rateazione concordata con la Direzione Commerciale', 70, 'data')], 'B': []},
]


def calendario_credito(calc, imp, dal, al):
    """eventi del calendario dei pagamenti fra dal e al (date): scadenze per tipo, comunicazioni della scala,
    rinegoziazioni, rate previste e le soglie interne del mansionario (25 / 30 / 60 giorni dalla scadenza)."""
    per_c = dict((c['id'], c) for c in calc['contratti'])
    livelli = imp.get('livelli') or []
    out = []

    def add(g, tipo, testo, **x):
        if g and dal <= g <= al:
            out.append(dict(x, data=g.isoformat(), tipo=tipo, testo=testo))
    for f in calc['fatture']:
        c = per_c.get(f['contrattoId'], {})
        rata = next((r for r in c.get('rate') or [] if r.get('id') == f.get('rataId')), {})
        ev = rata.get('evento') or ''
        tipo = 'acconto' if ev in ('firma', 'inizio') else 'sal' if ev == 'sal' else 'saldo' if ev == 'fine' else 'fattura'
        base = dict(fatturaId=f['id'], contrattoId=f['contrattoId'], cliente=f.get('cliente', ''), numero=f.get('numero', ''),
                    importo=f.get('residuo', f.get('importo')), stato=f['stato'])
        scad = d_(f.get('scadenza'))
        if f['stato'] == 'pagata':
            add(d_(f.get('saldataIl')), 'pagata', 'Pagata: fattura n. %s · %s' % (f.get('numero', ''), f.get('cliente', '')), **base)
            continue
        add(scad, tipo, 'Scadenza %s: fattura n. %s · %s · %s' % (tipo, f.get('numero', ''), f.get('cliente', ''), euro(f.get('residuo'))), **base)
        if d_(f.get('promessa')):
            add(d_(f['promessa']), 'rinegoziazione', 'Rinegoziata: pagamento promesso, fattura n. %s · %s' % (f.get('numero', ''), f.get('cliente', '')), **base)
        inizio = d_(c.get('inizioLavori')) or next((d_(r.get('dataEvento') or r.get('dataPrevista')) for r in c.get('rate') or []
                                                   if r.get('evento') == 'inizio' and d_(r.get('dataEvento') or r.get('dataPrevista'))), None)
        if ev in ('firma', 'inizio') and inizio:
            add(inizio - datetime.timedelta(days=7), 'controllo',
                'Verifica acconto 7 giorni prima dell’inizio lavori: %s' % f.get('cliente', ''), **base)
        for q, l in date_livelli(f, livelli):
            add(q, 'comunicazione', '%s · fattura n. %s · %s' % (l.get('nome'), f.get('numero', ''), f.get('cliente', '')),
                livello=l.get('id'), tono=l.get('tono', ''), canale=l.get('canale'), **base)
        if scad and not f.get('contestata'):
            add(scad + datetime.timedelta(days=25), 'interno', 'Fra 5 giorni la fattura n. %s (%s) passa all’ufficio crediti: incasso o rinegoziazione scritta'
                % (f.get('numero', ''), f.get('cliente', '')), **base)
            add(scad + datetime.timedelta(days=30), 'ufficio_crediti', 'Passaggio all’ufficio crediti (30 gg) senza incasso né rinegoziazione: fattura n. %s · %s'
                % (f.get('numero', ''), f.get('cliente', '')), **base)
            add(scad + datetime.timedelta(days=60), 'compenso', 'Oltre 60 giorni: compenso a rischio (recupero interno 30%%, legale 0) · fattura n. %s · %s'
                % (f.get('numero', ''), f.get('cliente', '')), **base)
    for c in calc['contratti']:
        for r in c.get('rate') or []:
            if r.get('stato') == 'futura' and d_(r.get('dataPrevista')):
                add(d_(r['dataPrevista']), 'prevista', 'Rata prevista: %s · %s · %s' % (r.get('descrizione') or EVENTI.get(r.get('evento'), ''),
                                                                                    c.get('cliente', ''), euro(r.get('importoCalcolato'))),
                    contrattoId=c['id'], cliente=c.get('cliente', ''), importo=r.get('importoCalcolato'))
        fin = c.get('finanziamento') or {}
        if fin.get('stato') and fin.get('stato') not in ('erogata',) and d_(fin.get('aggiornato')):
            add(d_(fin['aggiornato']), 'finanziamento', 'Finanziamento %s: %s · %s' % (fin.get('finanziaria', ''), STATI_FIN.get(fin['stato'], fin['stato']),
                                                                                     c.get('cliente', '')), contrattoId=c['id'], cliente=c.get('cliente', ''))
    return sorted(out, key=lambda x: x['data'])


def recap_pagamento(calc, contratto_id, fattura_id):
    """riepilogo per la ricevuta: cosa resta della fattura e del contratto, e la prossima scadenza"""
    c = next((x for x in calc['contratti'] if x['id'] == contratto_id), {})
    f = next((x for x in calc['fatture'] if x['id'] == fattura_id), {})
    parti = []
    if f:
        parti.append('la fattura n. %s è saldata' % f.get('numero', '') if f.get('stato') == 'pagata'
                     else 'sulla fattura n. %s restano %s, da saldare entro il %s' % (f.get('numero', ''), euro(f.get('residuo')), data_it(f.get('scadenza'))))
    aperte = sorted([x for x in calc['fatture'] if x['contrattoId'] == contratto_id and x['stato'] != 'pagata' and x['id'] != fattura_id],
                    key=lambda x: x.get('scadenza') or '9')
    if aperte:
        x = aperte[0]
        parti.append('la prossima scadenza è la fattura n. %s di %s, entro il %s' % (x.get('numero', ''), euro(x.get('residuo')), data_it(x.get('scadenza'))))
    prossima = next((r for r in c.get('rate') or [] if r.get('stato') != 'fatturata'), None)
    if prossima:
        parti.append('il prossimo passo previsto è «%s» (%s)' % (prossima.get('descrizione') or EVENTI.get(prossima.get('evento'), ''),
                                                               euro(prossima.get('importoCalcolato'))))
    if c and c.get('residuo') is not None:
        parti.append('sul lavoro %s restano complessivamente %s' % (c.get('cantiere') or '', euro(c.get('residuo'))) if c.get('residuo', 0) > 0.5
                     else 'il lavoro %s è interamente saldato' % (c.get('cantiere') or ''))
    return ('Riepilogo: ' + '; '.join(parti) + '.') if parti else ''
