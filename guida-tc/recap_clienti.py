"""Recap degli appuntamenti al cliente: quando preparare le bozze (3 giorni prima,
24 ore prima, mattina dell'appuntamento, sera dopo) e con quali testi. Modulo puro:
nessun invio e nessun file. Le bozze le approva sempre Vincenzo (server.py)."""

import datetime
import re

import titoli                                   # v3.67.0: «Amm. Cognome» / «Dott. Cognome»

GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']
MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto',
        'settembre', 'ottobre', 'novembre', 'dicembre']

MOMENTI = [
    {'id': 'conferma', 'nome': 'Conferma dell’appuntamento', 'canali': ['whatsapp']},   # v1.166.0: subito, alla conferma
    {'id': 'r3', 'nome': 'Recap 3 giorni prima', 'canali': ['whatsapp', 'email']},
    {'id': 'r24', 'nome': 'Promemoria 24 ore prima', 'canali': ['whatsapp', 'email']},
    {'id': 'sera', 'nome': 'Promemoria della sera prima', 'canali': ['whatsapp']},
    {'id': 'r0', 'nome': 'Buongiorno del giorno stesso', 'canali': ['whatsapp']},
    {'id': 'dopo', 'nome': 'Grazie e prossimo passo', 'canali': ['whatsapp', 'email']},
]
NOMI_MOMENTI = dict((m['id'], m['nome']) for m in MOMENTI)
# v1.133.0 — ogni momento si accende/spegne e ha il suo orario (dati/recap-impostazioni.json, da Comunicazioni)
IMPOSTAZIONI_DEFAULT = {
    'conferma': {'attivo': True, 'ora': ''},     # v1.166.0: appena confermi l'appuntamento
    'r3': {'attivo': True, 'ora': '18:00', 'giorni': 3},   # v1.166.0: la SERA di 3 giorni prima (decisione 04/10/2026)
    'r24': {'attivo': False, 'ora': ''},          # '' = alla stessa ora dell'appuntamento
    'sera': {'attivo': False, 'ora': '18:00'},    # la sera prima (spenta dal 04/10/2026, attivabile); di lunedì → domenica sera
    'r0': {'attivo': True, 'ora': '08:00'},
    'dopo': {'attivo': True, 'ora': '18:30'},
}


def impostazioni(salvate=None):
    out = {}
    for k, d in IMPOSTAZIONI_DEFAULT.items():
        out[k] = dict(d)
        out[k].update((salvate or {}).get(k) or {})
    return out


def _ora(s, default):
    try:
        h, m = [int(x) for x in str(s).split(':')[:2]]
        return datetime.time(h, m)
    except (ValueError, TypeError):
        return default
FIRMA_WA = 'Arch. Vincenzo Vignola — Realized S.r.l.'
FIRMA_MAIL = ('Cordiali saluti,\n\nArch. Vincenzo Vignola\nTecnico Commerciale — Realized S.r.l.\n'
              'Napoli e provincia')

COSA = {'sopralluogo': 'il sopralluogo', 'incontro': 'il nostro incontro', 'assemblea': 'l’assemblea',
        'impegno': 'il nostro appuntamento'}
PREPARARE = {
    'sopralluogo': 'Per lavorare bene mi servirebbero l’accesso al tetto o al lastrico solare (chiavi o portiere) '
                   'e, se li ha, foto o segnalazioni dei condomini sui punti da vedere.',
    'incontro': 'Porterò il materiale su Realized S.r.l. e sui lavori su fune; se ha stabili che le danno '
                'pensieri, ne parliamo volentieri.',
    'assemblea': 'Porterò copie a colori dell’offerta, schede tecniche e foto dei lavori per rispondere ai '
                 'condomini. Se può, mi anticipi l’ordine del giorno.',
    'impegno': '',
}


def pulisci_indirizzo(i):
    """v3.67.0 — «Na Via Chieti 24» (provincia davanti, dall'anagrafica) → «Via Chieti 24»."""
    return re.sub(r'^\s*(na|napoli)\s+(?=(via|vico|viale|piazza|largo|corso|calata|salita|traversa|discesa|rampa|parco|vicolo|p\.?zza|v\.)\b)', '', i or '', flags=re.I).strip()


def _tu(n):
    """il nome di battesimo per i toni informali (dall'anagrafica, in minuscolo se era tutto maiuscolo)"""
    a = titoli.analizza(n)
    t = (n or '').split()
    proprio = [w for w in t if w.lower() in titoli.NOMI]
    w = proprio[0] if proprio else (t[0] if t else '')
    return w.capitalize() if w.isupper() else w


def cliente_id(v):
    """il cliente dell'impegno: campo clienteId o, per gli impegni nati da note e azioni, origine.clienteId"""
    return v.get('clienteId') or (v.get('origine') or {}).get('clienteId') or ''


def _dt(v):
    if isinstance(v, datetime.datetime):
        return v
    return datetime.datetime.fromisoformat(str(v).replace('Z', '+00:00')).replace(tzinfo=None)


def lavorativo_prima(d):
    while d.weekday() >= 5:
        d -= datetime.timedelta(days=1)
    return d


def _limita(t, da, a):
    return max(da, min(a, t))


def istante(momento, inizio, fine, imp=None):
    """Quando preparare la bozza di un momento. Mai di notte e mai nel weekend:
    se un momento cadrebbe di sabato o domenica, si anticipa al venerdi'.
    Eccezione: la «sera prima» di un lunedi' e' la domenica sera (scelta di Vincenzo, 01/10/2026)."""
    imp = impostazioni(imp)
    if momento == 'r3':
        giorni = int(imp['r3'].get('giorni') or 3)
        d = lavorativo_prima((inizio - datetime.timedelta(days=giorni)).date())
        return datetime.datetime.combine(d, _ora(imp['r3'].get('ora'), datetime.time(9, 30)))
    if momento == 'r24':
        d = lavorativo_prima((inizio - datetime.timedelta(days=1)).date())
        ora = _ora(imp['r24'].get('ora'), None) or _limita(inizio.time(), datetime.time(9, 30), datetime.time(17, 30))
        return datetime.datetime.combine(d, ora)
    if momento == 'sera':
        d = (inizio - datetime.timedelta(days=1)).date()
        return datetime.datetime.combine(d, _ora(imp['sera'].get('ora'), datetime.time(18, 0)))
    if momento == 'r0':
        if inizio.time() < datetime.time(9, 0):
            d = lavorativo_prima((inizio - datetime.timedelta(days=1)).date())
            return datetime.datetime.combine(d, datetime.time(18, 0))
        return datetime.datetime.combine(inizio.date(), _ora(imp['r0'].get('ora'), datetime.time(8, 0)))
    if momento == 'dopo':
        sera = datetime.datetime.combine(inizio.date(), _ora(imp['dopo'].get('ora'), datetime.time(18, 30)))
        return max(sera, fine + datetime.timedelta(minutes=30))
    return None


def tipo_evento(v):
    t = ('%s %s' % (v.get('t') or '', v.get('area') or '')).lower()
    if re.search(r'sopralluog|ispezion', t):
        return 'sopralluogo'
    if 'assemble' in t:
        return 'assemblea'
    if re.search(r'incontr|appuntament|conoscenz|presentazion|riunione con', t):
        return 'incontro'
    return 'impegno'


def data_lunga(d):
    return '%s %d %s' % (GIORNI[d.weekday()], d.day, MESI[d.month - 1])


def testo(momento, canale, dati):
    """Testo della bozza. dati: nome, tipo, giorno, ora, indirizzo, mappa, prossimo, minuti."""
    tipo = dati.get('tipo', 'impegno')
    cosa = COSA.get(tipo, COSA['impegno'])
    presso = (' presso ' + dati['indirizzo']) if dati.get('indirizzo') else ''
    mappa = ('\nMappa: ' + dati['mappa']) if dati.get('mappa') else ''
    mail = canale == 'email'
    if dati.get('tono') in INFORMALI and not mail:
        return testo_tu(momento, dati)
    saluto = ('Gentile %s,\n\n' if mail else 'Buongiorno %s, ') % (dati.get('nome') or '')
    firma = ('\n\n' + FIRMA_MAIL) if mail else ('\n' + FIRMA_WA)
    if momento == 'conferma':
        cal = ('\nPuò aggiungerlo al suo calendario qui: ' + dati['calendario']) if dati.get('calendario') else ''
        return saluto + 'le confermo %s di %s alle %s%s.%s%s%s' % (cosa, dati.get('giorno', ''), dati.get('ora', ''), presso,
                                                                  _altri(dati), mappa.replace('Mappa:', 'Indicazioni:'), cal) + firma
    if momento == 'r3':
        conferma = '' if dati.get('copia') else ('Mi conferma rispondendo a questa mail? Se preferisce un altro giorno, le propongo io delle alternative.'
                    if mail else 'Mi conferma? Risponda 1 per confermare, 2 per spostare, 3 per disdire.')
        corpo = 'le ricordo %s di %s alle %s%s.%s%s' % (cosa, dati.get('giorno', ''), dati.get('ora', ''), presso, _altri(dati), mappa)
        prep = PREPARARE.get(tipo, '')
        return saluto + corpo + ('\n' + prep if prep else '') + '\n' + conferma + firma
    if momento == 'r24':
        return saluto + 'a domani: %s alle %s%s.%s A presto!' % (cosa, dati.get('ora', ''), presso, mappa) + firma
    if momento == 'sera':
        prep = {'sopralluogo': 'Se possibile, mi faccia trovare l’accesso al tetto o al lastrico solare.',
                'assemblea': 'Porterò le copie dell’offerta per i condomini.'}.get(tipo, '')
        return ('Buonasera %s, le ricordo %s di domani, %s, alle %s%s.%s\n%s'
                'Per qualsiasi cambio mi scriva pure qui. A domani!' % (
                    dati.get('nome') or '', cosa, dati.get('giorno', ''), dati.get('ora', ''), presso,
                    mappa, (prep + '\n') if prep else '')) + firma
    if momento == 'r0':
        return saluto + 'oggi alle %s sono da lei%s. A tra poco!' % (dati.get('ora', ''), presso) + firma
    if momento == 'dopo':
        prossimo = dati.get('prossimo') or ''
        return (saluto.replace('Buongiorno', 'Grazie') if not mail else saluto + 'grazie ') + \
            ('per il tempo che mi ha dedicato oggi. ' if mail else 'per il tempo di oggi. ') + \
            prossimo + 'Resto a disposizione per qualsiasi cosa.' + firma
    if momento == 'ritardo':
        return saluto + 'sto arrivando: sono in ritardo di circa %s minuti. Mi scuso, a tra poco.' % dati.get('minuti', 15) + firma
    return ''


INFORMALI = ('tu', 'amico', 'famiglia')


def link_calendario(titolo, inizio, fine, luogo='', dettagli=''):
    """link «Aggiungi a Google Calendar» per il cliente: tocca e salva"""
    from urllib.parse import urlencode
    f = '%Y%m%dT%H%M%S'
    return 'https://calendar.google.com/calendar/render?' + urlencode({
        'action': 'TEMPLATE', 'text': titolo, 'dates': '%s/%s' % (inizio.strftime(f), fine.strftime(f)),
        'ctz': 'Europe/Rome', 'location': luogo, 'details': dettagli})


def _altri(dati):
    a = [x for x in (dati.get('altri') or []) if x]
    if not a:
        return ''
    return '\nSaranno presenti anche: %s.' % (', '.join(a[:-1]) + ' e ' + a[-1] if len(a) > 1 else a[0])


def testo_tu(momento, dati):
    """stessi messaggi con il tu (toni tu / amico / famiglia), nome di battesimo"""
    nome = dati.get('nomeTu') or (dati.get('nome') or '').split(' ')[0]
    cosa = {'sopralluogo': 'il sopralluogo', 'incontro': 'il nostro incontro', 'assemblea': 'l’assemblea'}.get(dati.get('tipo'), 'il nostro appuntamento')
    presso = (' presso ' + dati['indirizzo']) if dati.get('indirizzo') else ''
    mappa = ('\nIndicazioni: ' + dati['mappa']) if dati.get('mappa') else ''
    cal = ('\nSe vuoi aggiungilo al calendario: ' + dati['calendario']) if dati.get('calendario') else ''
    firma = '\n' + ('Vincenzo' if dati.get('tono') == 'famiglia' else 'Vincenzo — Realized S.r.l.')
    if momento == 'conferma':
        return 'Ciao %s, ti confermo %s di %s alle %s%s.%s%s%s%s' % (nome, cosa, dati.get('giorno', ''), dati.get('ora', ''), presso, _altri(dati), mappa, cal, firma)
    if momento == 'r3':
        return 'Ciao %s, ti ricordo %s di %s alle %s%s.%s%s%s%s' % (
            nome, cosa, dati.get('giorno', ''), dati.get('ora', ''), presso, _altri(dati), mappa,
            '' if dati.get('copia') else '\nMi confermi? Se ti serve spostarlo dimmelo pure.', firma)
    if momento == 'sera':
        return 'Ciao %s, ci vediamo domani alle %s%s.%s A domani!%s' % (nome, dati.get('ora', ''), presso, mappa, firma)
    if momento == 'r0':
        return 'Buongiorno %s! A più tardi, alle %s%s.%s%s' % (nome, dati.get('ora', ''), presso, mappa, firma)
    if momento == 'dopo':
        return 'Grazie %s per il tempo di oggi! %sCi sentiamo presto.%s' % (nome, dati.get('prossimo') or '', firma)
    return ''


def oggetto(momento, dati):
    if momento == 'dopo':
        return 'Grazie per l’incontro di oggi — Realized S.r.l.'
    return '%s di %s alle %s — Realized S.r.l.' % (COSA.get(dati.get('tipo'), 'Appuntamento').capitalize(),
                                                   dati.get('giorno', ''), dati.get('ora', ''))


def cellulare(c):
    """il numero utile per WhatsApp: un cellulare (+39 3…), mai un fisso"""
    nums = [c.get('telefono') or ''] + [t.get('numero') or '' for t in (c.get('telefoni') or []) if t.get('tipo') != 'fisso']
    for n in nums:
        cifre = re.sub(r'\D', '', n)
        if cifre.startswith('39'):
            cifre = cifre[2:]
        if cifre.startswith('3') and len(cifre) >= 9:
            return n
    return ''


def canali_cliente(c, momento_canali):
    pref = c.get('canaleRecap') or 'entrambi'
    if pref == 'nessuno':
        return []
    ammessi = momento_canali if pref == 'entrambi' else [x for x in momento_canali if x == pref]
    out = []
    for ch in ammessi:
        if ch == 'whatsapp' and cellulare(c):
            out.append(ch)
        if ch == 'email' and c.get('email'):
            out.append(ch)
    return out


def prossimo_passo(c):
    """Dalla nota piu' recente con un'azione aperta: 'Come d'accordo, ... entro il ...'."""
    aperte = []
    for n in c.get('seguiti') or []:
        for a in n.get('azioni') or []:
            if not a.get('fatto') and a.get('testo'):
                aperte.append(a)
    if not aperte:
        return ''
    a = sorted(aperte, key=lambda x: x.get('data') or '9')[0]
    quando = ''
    if a.get('data'):
        try:
            quando = ' entro ' + data_lunga(datetime.date.fromisoformat(a['data']))
        except ValueError:
            pass
    return 'Come d’accordo: %s%s. ' % (a['testo'].rstrip('.'), quando)


def bozze_dovute(voci, clienti, luoghi, adesso, cade, esistenti, conferme, orizzonte=5, imp=None):
    """Bozze da preparare adesso. 'esistenti' sono le chiavi gia' create (qualunque stato)."""
    per_c = dict((c.get('id'), c) for c in clienti)
    per_l = dict((l.get('id'), l) for l in luoghi)
    out = []
    for v in voci:
        c = per_c.get(cliente_id(v))
        if not c or not v.get('ora'):
            continue
        for off in range(-1, orizzonte + 1):
            g = adesso.date() + datetime.timedelta(days=off)
            if not cade(v, g):
                continue
            try:
                h, m = [int(x) for x in v['ora'].split(':')[:2]]
            except (ValueError, AttributeError):
                continue
            inizio = datetime.datetime.combine(g, datetime.time(h, m))
            fine = inizio + datetime.timedelta(minutes=int(v.get('durata') or 60))
            ch_evento = '%s|%s' % (v['id'], g.isoformat())
            imp = impostazioni(imp)
            istanti = dict((mm['id'], istante(mm['id'], inizio, fine, imp) if imp[mm['id']].get('attivo') else None)
                           for mm in MOMENTI)
            luogo = per_l.get(v.get('luogo')) or {}
            dati = {'nome': titoli.come_rivolgersi(c), 'nomeTu': _tu(c.get('nome', '')), 'tipo': tipo_evento(v), 'giorno': data_lunga(g), 'ora': v['ora'],
                    'indirizzo': pulisci_indirizzo(luogo.get('indirizzo') or luogo.get('nome') or c.get('indirizzo') or ''),
                    'mappa': luogo.get('maps') or '', 'prossimo': prossimo_passo(c)}
            for mm in MOMENTI:
                k = mm['id']
                q = istanti[k]
                if q is None or adesso < q:
                    continue
                if k != 'dopo' and adesso >= inizio:
                    continue
                if k == 'dopo' and adesso > fine + datetime.timedelta(days=2):
                    continue
                # un momento "superato" dal successivo non si prepara (evento fissato all'ultimo)
                if k == 'r3' and istanti['r24'] and istanti['r3'] >= istanti['r24']:
                    continue
                if k in ('r3', 'r24') and istanti['sera'] and adesso >= istanti['sera']:
                    continue      # e' gia' ora del promemoria della sera: uno basta
                if k == 'r24' and ((istanti['r0'] and istanti['r24'] >= istanti['r0']) or conferme.get(ch_evento) == 'confermato'):
                    continue
                for canale in canali_cliente(c, mm['canali']):
                    chiave = '%s|%s|%s' % (ch_evento, k, canale)
                    if chiave in esistenti:
                        continue
                    out.append({'id': chiave, 'tipo': 'recap', 'momento': k, 'nomeMomento': mm['nome'],
                                'canale': canale, 'clienteId': c['id'], 'cliente': c.get('nome', ''),
                                'destinatario': cellulare(c) if canale == 'whatsapp' else c.get('email'),
                                'oggetto': oggetto(k, dati) if canale == 'email' else '',
                                'testo': testo(k, canale, dati), 'dovutoIl': q.isoformat(timespec='minutes'),
                                'evento': {'chiave': ch_evento, 'titolo': v.get('t', ''), 'giorno': dati['giorno'],
                                           'ora': v['ora'], 'inizio': inizio.isoformat(timespec='minutes'),
                                           'indirizzo': dati['indirizzo']}})
    return out


def non_confermati(bozze, conferme, adesso):
    """Recap dei 3 giorni inviato da oltre 24 ore senza risposta: chiamalo tu."""
    out = []
    for b in bozze:
        if b.get('momento') != 'r3' or b.get('stato') != 'inviata' or not b.get('inviataIl'):
            continue
        ev = b.get('evento') or {}
        if conferme.get(ev.get('chiave')) or not ev.get('inizio') or _dt(ev['inizio']) <= adesso:
            continue
        if adesso - _dt(b['inviataIl']) >= datetime.timedelta(hours=24):
            out.append({'clienteId': b['clienteId'], 'cliente': b['cliente'], 'evento': ev,
                        'testo': 'Chiama %s: non ha confermato %s alle %s' % (b['cliente'], ev.get('giorno', ''), ev.get('ora', ''))})
    uniche = {}
    for x in out:
        uniche[x['evento']['chiave']] = x
    return list(uniche.values())


def interpreta_risposta(testo_msg):
    t = (testo_msg or '').strip().lower()
    if re.match(r'^(1|sì|si|confermo|confermato|ok|okay|va bene|perfetto|d’accordo|d\'accordo)\b', t):
        return 'confermato'
    if re.match(r'^(3|disdic|disdett|annull|non serve|non mi serve)', t):     # v1.166.0
        return 'disdetta'
    if re.match(r'^(2|spost|rimand|non posso|non riesco|cambi)', t):
        return 'da_spostare'
    m = re.match(r'^([abc])\)?\s*$', t)                                         # scelta fra le date proposte
    if m:
        return 'scelta:' + m.group(1).upper()
    return None


def promemoria_mancanti(voci, clienti, luoghi, giorno, cade):
    """appuntamenti, incontri e sopralluoghi di quel giorno per cui la sera prima non si puo' preparare
    il WhatsApp: senza cliente collegato, senza cellulare o senza indirizzo. Con il motivo, per sistemarli."""
    per_c = dict((c.get('id'), c) for c in clienti)
    per_l = dict((l.get('id'), l) for l in luoghi)
    out = []
    for v in voci:
        if v.get('tipo') != 'una' or not v.get('ora') or not cade(v, giorno) or tipo_evento(v) == 'impegno':
            continue
        if re.match(r'^(blocco|telefonat|albert|recupero)', (v.get('t') or '').lower()):
            continue
        c = per_c.get(cliente_id(v))
        luogo = per_l.get(v.get('luogo')) or {}
        motivo = ('nessun cliente collegato' if not c else 'il cliente non ha un cellulare' if not cellulare(c)
                  else 'manca l’indirizzo' if not (luogo.get('indirizzo') or luogo.get('nome') or c.get('indirizzo')) else '')
        if motivo:
            out.append({'voceId': v['id'], 'titolo': v.get('t', ''), 'ora': v['ora'], 'giorno': data_lunga(giorno),
                        'clienteId': (c or {}).get('id', ''), 'cliente': (c or {}).get('nome', ''), 'motivo': motivo})
    return out


# ---- v1.133.0 — programmazione: per OGNI incontro/sopralluogo/appuntamento in agenda, i messaggi WhatsApp
# con la loro data di invio, sempre preparati (anche senza cliente o cellulare: allora con l'avviso del perche').
MOMENTI_PROGRAMMATI = ('conferma', 'r3', 'r24', 'sera', 'r0', 'dopo')


def e_appuntamento(v):
    t = (v.get('t') or '').strip()
    if v.get('confermaDal') and v.get('tipo') == 'una' and v.get('ora') and (v.get('clienteId') or v.get('partecipanti')):
        return True        # v1.167.1: confermato con «chiedi la conferma» (anche pranzi, persone della rubrica)
    return v.get('tipo') == 'una' and bool(v.get('ora')) and tipo_evento(v) != 'impegno' \
        and not re.match(r'^(blocco|telefonat|albert|recupero)', t.lower())


def nome_dal_titolo(t):
    t = re.sub(r'^(appuntamento|incontro|sopralluogo|riunione|preventivo|consegna preventivo)\s*(con|presso|da|—|-|:)?\s*',
               '', (t or '').strip(), flags=re.I)
    return t.strip(' —-:')


def programmazione(voci, clienti, luoghi, adesso, cade, imp=None, registro=None, giorni_avanti=45):
    """-> elenco di messaggi programmati, uno per appuntamento e momento acceso, con:
    chiave, quando (invio), stato (programmato | da_inviare | inviato | saltato), testo, destinatario, problema."""
    imp = impostazioni(imp)
    registro = registro or {}
    per_c = dict((c.get('id'), c) for c in clienti)
    per_l = dict((l.get('id'), l) for l in luoghi)
    out = []
    for v in voci:
        if not e_appuntamento(v):
            continue
        for off in range(-2, giorni_avanti + 1):
            g = adesso.date() + datetime.timedelta(days=off)
            if not cade(v, g):
                continue
            try:
                h, m = [int(x) for x in v['ora'].split(':')[:2]]
            except (ValueError, AttributeError):
                continue
            inizio = datetime.datetime.combine(g, datetime.time(h, m))
            fine = inizio + datetime.timedelta(minutes=int(v.get('durata') or 60))
            c = per_c.get(cliente_id(v)) or {}
            luogo = per_l.get(v.get('luogo')) or {}
            indirizzo = pulisci_indirizzo(luogo.get('indirizzo') or luogo.get('nome') or c.get('indirizzo') or '')
            istanti = dict((k, istante(k, inizio, fine, imp) if imp[k].get('attivo') and k != 'conferma' else None) for k in MOMENTI_PROGRAMMATI)
            if imp['conferma'].get('attivo') and v.get('confermaDal'):        # v1.166.0: solo per gli appuntamenti confermati da ora in poi
                try:
                    istanti['conferma'] = min(datetime.datetime.fromisoformat(v['confermaDal'][:16]), inizio - datetime.timedelta(minutes=30))
                except ValueError:
                    pass
            # destinatari: il cliente collegato + gli altri partecipanti (rubrica), ognuno con il suo tono
            nome_c = c.get('nome') or nome_dal_titolo(v.get('t'))
            dest = [{'sfx': '', 'nome': nome_c, 'saluto': titoli.come_rivolgersi(c) if c else titoli.come_rivolgersi(None, nome_c), 'cell': cellulare(c) if c else '', 'tono': c.get('tono') or '',
                     'clienteId': c.get('id', ''), 'senza': 'nessun cliente collegato' if not c else 'il cliente non ha un cellulare'}]
            for i, p in enumerate(v.get('partecipanti') or []):
                dest.append({'sfx': '|p' + (p.get('id') or str(i)), 'nome': p.get('nome', ''), 'saluto': titoli.come_rivolgersi(p) if p.get('ruolo') or p.get('comeRivolgersi') else titoli.come_rivolgersi(None, p.get('nome', '')), 'cell': cellulare(p), 'tono': p.get('tono') or '',
                             'clienteId': p.get('clienteId', ''), 'modo': p.get('modo') or 'partecipa', 'senza': '%s non ha un cellulare' % p.get('nome', '')})
            vis = v.get('ccVisibili', True)
            cal = link_calendario(v.get('t') or 'Appuntamento', inizio, fine, indirizzo, 'Con Arch. Vincenzo Vignola — Realized S.r.l.' +
                                  (' · ' + luogo['maps'] if luogo.get('maps') else ''))
            for d in dest:
                if d['sfx'] == '' and not c and v.get('partecipanti'):
                    continue                                   # niente cliente collegato ma ci sono partecipanti: scrivo a loro
                problema = '' if d['cell'] and indirizzo else (d['senza'] if not d['cell'] else 'manca l’indirizzo')
                altri = [x['nome'] for x in dest if x is not d and x['nome'] and (x['sfx'] == '' and c or x['sfx'] and (vis or x.get('modo') != 'copia'))]
                dati = {'nome': d.get('saluto') or d['nome'], 'nomeTu': _tu(d['nome']), 'tipo': tipo_evento(v), 'giorno': data_lunga(g), 'ora': v['ora'], 'indirizzo': indirizzo,
                        'mappa': luogo.get('maps') or '', 'prossimo': prossimo_passo(c) if c and d['sfx'] == '' else '',
                        'calendario': cal, 'altri': altri, 'tono': d['tono'], 'copia': d.get('modo') == 'copia'}
                for k in MOMENTI_PROGRAMMATI:
                    q = istanti[k]
                    if q is None:
                        continue
                    if k == 'dopo' and d['sfx']:
                        continue                               # il grazie va solo al cliente
                    if k == 'r3' and istanti['sera'] and q >= istanti['sera']:
                        continue          # appuntamento vicino: basta il promemoria della sera
                    if k == 'r3' and istanti['conferma'] and q <= istanti['conferma']:
                        continue          # fissato a meno di 3 giorni: la conferma basta
                    if k == 'r24' and istanti['sera'] and abs((istanti['sera'] - q).total_seconds()) < 6 * 3600:
                        continue
                    chiave = '%s|%s|%s|whatsapp%s' % (v['id'], g.isoformat(), k, d['sfx'])
                    reg = registro.get(chiave) or {}
                    if reg.get('stato') in ('inviato', 'saltato'):
                        stato = reg['stato']
                    elif k != 'dopo' and adesso >= inizio:
                        stato = 'scaduto'     # l'appuntamento e' iniziato: non serve piu'
                    elif k == 'dopo' and adesso > fine + datetime.timedelta(days=2):
                        stato = 'scaduto'
                    else:
                        stato = 'da_inviare' if adesso >= q else 'programmato'
                    if stato == 'scaduto' and q < adesso - datetime.timedelta(days=2):
                        continue
                    out.append({'chiave': chiave, 'momento': k, 'nomeMomento': NOMI_MOMENTI.get(k, k) + (' · ' + d['nome'] + (' (in copia)' if d.get('modo') == 'copia' else '') if d['sfx'] else ''),
                                'quando': q.isoformat(timespec='minutes'), 'stato': stato,
                                'testo': reg.get('testo') or testo(k, 'whatsapp', dati),
                                'destinatario': d['cell'], 'clienteId': d['clienteId'], 'cliente': d['nome'],
                                'partecipante': bool(d['sfx']), 'problema': problema, 'voceId': v['id'],
                                'evento': {'chiave': '%s|%s' % (v['id'], g.isoformat()), 'titolo': v.get('t', ''), 'giorno': dati['giorno'], 'ora': v['ora'],
                                           'inizio': inizio.isoformat(timespec='minutes'), 'indirizzo': indirizzo}})
    out.sort(key=lambda x: x['quando'])
    return out
