"""Decisioni dei messaggi automatici WhatsApp: funzioni pure, senza invii e senza
file, cosi' si collaudano senza mai scrivere a un cliente vero."""
import datetime

GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']

# chiave = giorno della settimana di Python (0 = lunedi'): stessi orari dell'Agenda
ORARI_UFFICIO_DEFAULT = dict((str(g), [['09:30', '13:30'], ['15:00', '18:00']]) for g in range(5))
ORARI_UFFICIO_DEFAULT.update({'5': [], '6': []})

REGOLE_PROMEMORIA_DEFAULT = [
    {'id': 'g1', 'attiva': True, 'tipo': 'giorni_prima', 'giorni': 1, 'ora': '18:00', 'testo': ''},
    {'id': 'm60', 'attiva': True, 'tipo': 'minuti_prima', 'minuti': 60, 'testo': ''},
]


def _hm(testo):
    h, m = [int(x) for x in str(testo).strip().split(':')]
    return datetime.time(h, m)


def _dt(quando):
    """ISO con o senza fuso (anche 'Z') -> datetime locale senza fuso."""
    if isinstance(quando, datetime.datetime):
        d = quando
    else:
        d = datetime.datetime.fromisoformat(str(quando).replace('Z', '+00:00'))
    if d.tzinfo:
        d = d.astimezone().replace(tzinfo=None)
    return d


def in_orario(adesso, orari):
    t = adesso.time()
    return any(_hm(a) <= t < _hm(b) for a, b in (orari.get(str(adesso.weekday())) or []))


def prossima_apertura(adesso, orari):
    for giorni in range(0, 8):
        d = adesso.date() + datetime.timedelta(days=giorni)
        for inizio, _ in sorted(orari.get(str(d.weekday())) or [], key=lambda f: f[0]):
            if datetime.datetime.combine(d, _hm(inizio)) > adesso:
                quando = 'oggi' if giorni == 0 else ('domani' if giorni == 1 else GIORNI[d.weekday()])
                return '%s alle %s' % (quando, inizio)
    return 'appena possibile'


def ferie_attive(adesso, ferie):
    if not ferie.get('attiva') or not ferie.get('dal') or not ferie.get('al'):
        return False
    return ferie['dal'] <= adesso.date().isoformat() <= ferie['al']


def _data_it(iso):
    try:
        return datetime.date.fromisoformat(iso).strftime('%d/%m')
    except (TypeError, ValueError):
        return str(iso)


# --- funzione segreta: la barzelletta a richiesta -------------------------------
# Si attiva e si disattiva come i messaggi di assenza. Chi scrive la frase convenuta
# riceve una battuta presa a caso dall'archivio. Volutamente PRIMA di ferie e fuori
# orario: se uno la chiede alle 23 o ad agosto, rispondergli «sono in ferie» sarebbe
# la risposta sbagliata alla domanda sbagliata.
RICHIESTE_BARZELLETTA = [
    'raccontami una barzelletta',
    'raccontami un altra barzelletta',
    'dimmi una barzelletta',
    'unaltra barzelletta',
]


def _senza_fronzoli(testo):
    import re, unicodedata
    t = unicodedata.normalize('NFD', (testo or '').lower())
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9 ]", ' ', t)).strip()


def chiede_barzelletta(testo, frasi=None):
    """True se il messaggio contiene una delle frasi convenute."""
    t = _senza_fronzoli(testo)
    if not t:
        return False
    return any(_senza_fronzoli(f) in t for f in (frasi or RICHIESTE_BARZELLETTA))


def scegli_barzelletta(archivio, precedenti):
    """Una a caso, evitando le ultime gia' mandate a questo contatto: se l'archivio
    e' piccolo o il contatto insiste, meglio ripetersi il piu' tardi possibile."""
    import random
    lista = [b for b in (archivio or []) if str(b).strip()]
    if not lista:
        return None
    gia = [m.get('testo') for m in precedenti if m.get('automatico') == 'barzelletta']
    recenti = set(gia[-max(1, len(lista) // 2):])
    disponibili = [b for b in lista if b not in recenti] or lista
    return random.choice(disponibili)


# --- risposte a parole chiave (v2.42.0) -------------------------------------------
# Chi scrive «appuntamento», «urgente», «calendario», «problema»... riceve un testo FISSO
# scelto da Vincenzo. Si confrontano parole intere (senza maiuscole, accenti, punteggiatura):
# «problema» non scatta dentro «problematica». Una parola che finisce con * vale come
# inizio di parola: «prenot*» trova prenotare, prenotazione, prenotiamo.
# I testi qui sotto sono solo proposte: tutto parte spento e si accende dal pannello.
PAROLE_CHIAVE_DEFAULT = {
    'attiva': False,
    'regole': [
        {'id': 'appuntamento', 'nome': 'Appuntamento', 'attiva': True, 'avvisa': False, 'intervalloOre': 12,
         'parole': ['appuntamento', 'appuntamenti', 'prenot*', 'consulenza', 'sopralluogo', 'incontro'],
         'testo': 'Grazie per il messaggio! Per fissare un appuntamento mi scriva due o tre giorni '
                  'e orari che preferisce: le confermo io la data appena possibile.'},
        {'id': 'urgente', 'nome': 'Urgente', 'attiva': True, 'avvisa': True, 'intervalloOre': 2,
         'parole': ['urgente', 'urgenti', 'urgenza', 'urgentissimo'],
         'testo': 'Ho ricevuto il suo messaggio urgente e mi è già arrivato un avviso: '
                  'la ricontatto prima possibile.'},
        {'id': 'calendario', 'nome': 'Calendario', 'attiva': True, 'avvisa': False, 'intervalloOre': 12,
         'parole': ['calendario', 'disponibilita', 'quando possiamo', 'che giorno'],
         'testo': 'Grazie! Controllo il calendario e le propongo una data. '
                  'Se ha già dei giorni preferiti, me li scriva pure qui.'},
        {'id': 'problema', 'nome': 'Problema', 'attiva': True, 'avvisa': True, 'intervalloOre': 6,
         'parole': ['problema', 'problemi', 'guasto', 'errore', 'non funziona', 'non riesco'],
         'testo': 'Mi dispiace per il problema. Mi descriva in breve cosa succede e, se può, '
                  'mandi una foto o una schermata: la guardo e le rispondo.'},
    ],
}


def _parola_trovata(testo_pulito, parola):
    """testo_pulito e' gia' passato da _senza_fronzoli. Parole intere, o inizio di parola con *."""
    import re
    p = parola.strip()
    prefisso = p.endswith('*')
    p = _senza_fronzoli(p.rstrip('*'))
    if not p:
        return False
    return re.search(r'(?<![a-z0-9])' + re.escape(p) + (r'' if prefisso else r'(?![a-z0-9])'), testo_pulito) is not None


def regola_parola_chiave(testo, cfg):
    """La prima regola accesa (nell'ordine del pannello) che trova una sua parola nel testo, o None."""
    cfg = cfg or {}
    if not cfg.get('attiva'):
        return None
    t = _senza_fronzoli(testo)
    if not t:
        return None
    for r in cfg.get('regole') or []:
        if r.get('attiva') is False:
            continue
        if any(_parola_trovata(t, p) for p in (r.get('parole') or []) if str(p).strip()):
            return r
    return None


def _ultimo_automatico(messaggi, tipo):
    ultimo = None
    for m in messaggi:
        t = m.get('automatico')
        if t is True:
            t = 'saluto'
        if t != tipo:
            continue
        try:
            q = _dt(m.get('quando'))
        except (TypeError, ValueError):
            continue
        if ultimo is None or q > ultimo:
            ultimo = q
    return ultimo


def scegli_risposta_automatica(precedenti, arrivo, adesso, saluto, fuori, ferie,
                               eta_massima_min=15, barzellette=None, testo_arrivato='',
                               parole_chiave=None):
    """(tipo, testo) del messaggio automatico da mandare, oppure None.
    precedenti = messaggi della conversazione prima di quello appena arrivato.
    Priorita': barzelletta > ferie > parola chiave > fuori orario > saluto.
    In ferie vince il messaggio di ferie: «la ricontatto subito» sarebbe una promessa falsa
    (l'avviso a Vincenzo per «urgente» parte comunque, lo decide server.py).
    Si risponde solo a messaggi freschi, cosi'
    un ponte rimasto spento non manda risposte in ritardo a messaggi vecchi."""
    try:
        if (adesso - _dt(arrivo)).total_seconds() > eta_massima_min * 60:
            return None
    except (TypeError, ValueError):
        return None

    # la barzelletta vince su tutto: e' una richiesta esplicita, non un messaggio di servizio
    barz = barzellette or {}
    if barz.get('attiva') and chiede_barzelletta(testo_arrivato, barz.get('frasi')):
        # Chi chiede una barzelletta riceve una barzelletta, oppure NIENTE. Mai cadere
        # nelle risposte di servizio: a chi insiste dopo trenta secondi, rispondere
        # «sono in ferie» sarebbe la risposta sbagliata alla domanda sbagliata.
        gia = _ultimo_automatico(precedenti, 'barzelletta')
        minuti = float(barz.get('intervalloMinuti') or 2)
        if gia and (adesso - gia).total_seconds() < minuti * 60:
            return None
        testo = scegli_barzelletta(barz.get('archivio'), precedenti)
        return ('barzelletta', testo) if testo else None

    if ferie_attive(adesso, ferie):
        gia = _ultimo_automatico(precedenti, 'ferie')
        if gia and gia.date().isoformat() >= ferie['dal']:
            return None
        rientro = (datetime.date.fromisoformat(ferie['al']) + datetime.timedelta(days=1)).isoformat()
        testo = (ferie.get('testo') or '').replace('{dal}', _data_it(ferie['dal'])) \
            .replace('{al}', _data_it(ferie['al'])).replace('{rientro}', _data_it(rientro))
        return ('ferie', testo) if testo.strip() else None

    regola = regola_parola_chiave(testo_arrivato, parole_chiave)
    if regola:
        tipo = 'parola:' + str(regola.get('id') or regola.get('nome') or '')
        gia = _ultimo_automatico(precedenti, tipo)
        ore = float(regola.get('intervalloOre') or 12)
        if gia and (adesso - gia).total_seconds() < ore * 3600:
            return None                     # stessa regola, stesso contatto, troppo presto: niente doppioni
        testo = (regola.get('testo') or '').replace(
            '{riapertura}', prossima_apertura(adesso, (fuori or {}).get('orari') or ORARI_UFFICIO_DEFAULT))
        if testo.strip():
            return (tipo, testo)

    if fuori.get('attiva') and not in_orario(adesso, fuori.get('orari') or {}):
        gia = _ultimo_automatico(precedenti, 'fuori_orario')
        if gia and (adesso - gia).total_seconds() < float(fuori.get('intervalloOre') or 12) * 3600:
            return None
        testo = (fuori.get('testo') or '').replace(
            '{riapertura}', prossima_apertura(adesso, fuori.get('orari') or {}))
        return ('fuori_orario', testo) if testo.strip() else None

    testo = (saluto.get('testo') or '').strip()
    if saluto.get('attiva') and testo and (not precedenti or not saluto.get('soloPrimoMessaggio')):
        return ('saluto', testo)
    return None


def istante_regola(inizio, regola):
    if regola.get('tipo') == 'minuti_prima':
        return inizio - datetime.timedelta(minutes=int(regola.get('minuti') or 60))
    giorno = inizio.date() - datetime.timedelta(days=int(regola.get('giorni') or 1))
    return datetime.datetime.combine(giorno, _hm(regola.get('ora') or '18:00'))


def _quando_testo(inizio, adesso):
    giorni = (inizio.date() - adesso.date()).days
    if giorni == 0:
        minuti = int((inizio - adesso).total_seconds() // 60)
        return 'tra %d minuti' % minuti if minuti < 120 else 'oggi'
    if giorni == 1:
        return 'domani'
    return '%s %s' % (GIORNI[inizio.weekday()], inizio.strftime('%d/%m'))


def promemoria_dovuti(voci, clienti, luoghi, adesso, cfg, gia_inviati, cade, tolleranza_min=30):
    """Promemoria da mandare adesso. Per ogni impegno futuro con cliente e telefono e per
    ogni regola attiva: dovuto se l'istante della regola e' passato da meno della
    tolleranza e l'impegno non e' ancora iniziato. 'gia_inviati' evita i doppioni."""
    regole = [r for r in (cfg.get('regole') or []) if r.get('attiva')]
    if not cfg.get('attiva') or not regole:
        return []
    giorni_max = max([int(r.get('giorni') or 0) for r in regole if r.get('tipo') == 'giorni_prima'] + [0]) + 1
    per_cliente = dict((c.get('id'), c) for c in clienti)
    per_luogo = dict((l.get('id'), l) for l in luoghi)
    dovuti = []
    for v in voci:
        cliente = per_cliente.get(v.get('clienteId'))
        if not cliente or not cliente.get('telefono') or not v.get('ora'):
            continue
        for offset in range(0, giorni_max + 1):
            giorno = adesso.date() + datetime.timedelta(days=offset)
            if not cade(v, giorno):
                continue
            try:
                inizio = datetime.datetime.combine(giorno, _hm(v['ora']))
            except (TypeError, ValueError):
                continue
            if inizio <= adesso:
                continue
            for r in regole:
                chiave = '%s|%s|%s' % (v['id'], giorno.isoformat(), r['id'])
                if chiave in gia_inviati:
                    continue
                quando = istante_regola(inizio, r)
                if not quando <= adesso < min(quando + datetime.timedelta(minutes=tolleranza_min), inizio):
                    continue
                luogo = per_luogo.get(v.get('luogo'))
                testo = r.get('testo') or cfg.get('template') or ''
                for k, val in (('{nome}', cliente.get('nome', '')), ('{titolo}', v.get('t', '')),
                               ('{tipo}', v.get('area', 'impegno')), ('{data}', giorno.strftime('%d/%m')),
                               ('{ora}', v['ora']), ('{luogo}', (' presso ' + luogo['nome']) if luogo else ''),
                               ('{quando}', _quando_testo(inizio, adesso))):
                    testo = testo.replace(k, val)
                dovuti.append({'chiave': chiave, 'cliente': cliente, 'voce': v['id'],
                               'regola': r['id'], 'testo': testo})
    return dovuti
