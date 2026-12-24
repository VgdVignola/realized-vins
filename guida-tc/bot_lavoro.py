"""VinS Realized · BOT DI LAVORO (v2.66.0, 23/12/2026): quello che nel bot Telegram serve a lavorare, non solo a consultare.
1 esito di telefonata o visita in due tocchi (anche per i collaboratori, sui Comuni affidati a loro)
2 vocale dopo la visita: il bot propone Comune, appunti e prossimo impegno; si salva solo toccando l'esito
3 un solo messaggio al mattino, con i Comuni da chiamare e i pulsanti
4 notifiche ridotte a mattina, sera e urgenze (le altre si riaccendono da ⚙️ Altro › Notifiche)
5 menu a pulsanti, diverso per ruolo
6 ingresso nel bot solo dopo l'approvazione di un amministratore
7 «Annulla» dopo ogni esito, domanda dopo ogni appuntamento, scheda un'ora prima (v2.67.0, 24/12/2026)
8 pulsanti sotto l'aiuto: scheda di un Comune, Excel di tutti i Comuni, pagine di ricerca (v2.68.0); gli stessi fra i pulsanti fissi in basso (v2.69.0, 24/12/2026)
Il bot resta uno solo (server.py, porta 9903): qui non si apre nessun collegamento con Telegram, si usa S._tg del server.
Memoria: dati/bot-lavoro.json (persone, richieste di ingresso, bozze delle visite, scelte) · dati/bot-esiti.jsonl (solo in aggiunta)."""
import copy, datetime, hashlib, json, os, re, tempfile, threading, time, uuid
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
S = None                                    # modulo del server 9903, assegnato da server.py
_L = threading.RLock(); _ATTESA = {}; _USATI = set()
MINUTI_ATTESA = 20; TENTATIVI_CHAT, TENTATIVI_GIORNO = 5, 50; MAX_VOCALE = 15 * 60
MENU = 'v2'
GIORNI = ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom']
GIORNI_L = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']
MESI = ['', 'gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
# chiave del pulsante → (che cos'è, esito per comuni_mese, testo, serve il giorno?)
ESITI = {'nr': ('tel', 'non_risponde', '📵 Non risponde', False), 'sg': ('tel', 'segreteria', '🗣 Segreteria', False),
         'pa': ('tel', 'parlato', '💬 Parlato, richiamo fra 7 giorni', False), 'pg': ('tel', 'parlato', '💬 Parlato, scelgo il giorno', True),
         'ap': ('tel', 'appuntamento', '📅 Appuntamento preso', True), 'ne': ('tel', 'numero_errato', '☎️ Numero errato', False), 'no': ('tel', 'non_interessato', '⛔ Non interessati', False),
         'vi': ('vis', 'interessato', '✅ Interessati, mando la proposta', False), 'vr': ('vis', 'da_richiamare', '🔁 Da richiamare fra 7 giorni', False),
         'vg': ('vis', 'da_richiamare', '🔁 Da richiamare, scelgo il giorno', True), 'vn': ('vis', 'non_interessato', '⛔ Non interessati', False), 'ri': ('vis', 'rimandato', '📅 Rimandato, scelgo il nuovo giorno', True)}
RIGHE_ESITI = {'tel': [['nr', 'sg'], ['pa'], ['pg'], ['ap'], ['ne', 'no']], 'vis': [['vi'], ['vr'], ['vg'], ['ri'], ['vn']]}
NOTIFICHE = {'ora': '⏰ Avviso all’ora di ogni azione', 'recap14': '📋 Recap delle 14:00', 'fermi': '🧊 Elenco dei Comuni fermi il lunedì', 'notte': '🌙 Diario delle 23:59'}
REGIONI = ['Abruzzo', 'Basilicata', 'Calabria', 'Campania', 'Emilia-Romagna', 'Friuli-Venezia Giulia', 'Lazio', 'Liguria', 'Lombardia', 'Marche', 'Molise', 'Piemonte', 'Puglia', 'Sardegna', 'Sicilia', 'Toscana', 'Trentino-Alto Adige', 'Umbria', 'Valle d’Aosta', 'Veneto']
TASTI = {'☀️ Oggi': 'oggi', '🏛 Comuni': 'comuni', '✅ Esito': 'esito', '⚡ Bollette': 'bollette', '🔎 Cerca': 'cerca', '⚙️ Altro': 'altro', '❓ Aiuto': 'aiuto', '📇 Scheda': 'scheda', '📊 Excel e ricerche': 'pagine'}
COMANDI = {'/menu': 'menu', '/esito': 'esito', '/comuni': 'comuni', '/oggi': 'oggi', '/agenda': 'oggi', '/altro': 'altro', '/notifiche': 'notifiche'}
CMD_UTENTE = [('menu', 'Mostra i pulsanti'), ('oggi', 'I miei Comuni da sentire'), ('comuni', 'Comuni affidati a me'), ('esito', 'Registra telefonata o visita'), ('scheda', 'Scheda PDF di un Comune'),
              ('modello', 'Compila un modulo PDF'), ('confronto', 'Confronto bollette già fatto'), ('carica', 'Link per caricare bollette'), ('brain', 'Cerca norme e procedure'), ('aiuto', 'Come si usa')]
CMD_ADMIN = [('menu', 'Mostra i pulsanti'), ('oggi', 'Agenda, chiamate e cose da fare'), ('comuni', 'Comuni in lavorazione'), ('esito', 'Registra telefonata o visita'), ('nota', 'Nuovo appunto'), ('scheda', 'Scheda PDF di un Comune'),
             ('modello', 'Compila un modulo PDF'), ('confronto', 'Confronto bollette già fatto'), ('carica', 'Link per caricare bollette'), ('mese', 'Comuni del mese'), ('assegna', 'Metti Comuni nel mese'), ('rettifica', 'Correggi un dato della scheda'),
             ('diario', 'Diario di un Comune'), ('chiedi', 'Cerca nel diario'), ('recap', 'Recap della giornata'), ('recapword', 'Recap in Word'), ('comune', 'Contatti di un Comune'), ('impostascheda', 'Voci della scheda PDF'),
             ('collaboratori', 'Collaboratori e ingressi'), ('notifiche', 'Quali avvisi ricevere'), ('brain', 'Cerca norme e procedure'), ('fonte', 'File originale del second brain'), ('aiuto', 'Come si usa')]


# ---------------------------------------------------------------- memoria del bot
def _file(): return os.path.join(DATI, 'bot-lavoro.json')


def stato():
    """un file rovinato non si legge come vuoto: si ferma, così non si perdono persone e richieste"""
    try:
        with open(_file(), encoding='utf-8') as f: d = json.load(f)
    except FileNotFoundError: d = {}
    except ValueError: raise RuntimeError('dati/bot-lavoro.json è rovinato: recuperalo dal backup')
    for k in ('persone', 'richieste', 'bozze', 'notifiche', 'menu', 'tentativi', 'annulli', 'dopo'): d.setdefault(k, {})
    return d


def cambia(fn):
    """legge, applica fn(d) e salva sotto un solo lucchetto; ritorna quello che ritorna fn"""
    with _L:
        d = stato(); r = fn(d); os.makedirs(DATI, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix='bot-lavoro.', suffix='.tmp', dir=DATI)
        with os.fdopen(fd, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, _file()); return r


def acceso(chiave): return bool(stato()['notifiche'].get(chiave))


def _bot(): return S.config().get('telegram_bot') or {}
def _ids(k): return [str(x) for x in (_bot().get(k) or [])]
def e_admin(chat): return str(chat) in _ids('chatVgdV')
def e_utente(chat): return str(chat) in _ids('chatUtenti')


# ---------------------------------------------------------------- piccoli attrezzi
def _oggi(): return datetime.date.today()
def _it(d): return '/'.join(reversed(str(d)[:10].split('-')))
def _tasto(testo, *dati):
    d = 'bl:' + ':'.join(str(x) for x in dati)
    if len(d.encode()) > 64: raise ValueError('pulsante troppo lungo: ' + d)
    return {'text': testo[:60], 'callback_data': d}


def _manda(chat, testo, righe=None, msg=None, **altro):
    corpo = dict({'chat_id': chat, 'text': testo[:4000], 'disable_web_page_preview': True}, **altro)
    if righe is not None: corpo['reply_markup'] = {'inline_keyboard': righe}
    if msg:
        r = S._tg('editMessageText', dict(corpo, message_id=msg, reply_markup={'inline_keyboard': righe or []}))
        if r.get('ok') or 'not modified' in str(r.get('description', '')): return r
    r = S._tg('sendMessage', corpo)
    if not r.get('ok'): print('[bot-lavoro] messaggio non inviato:', str(r.get('description', ''))[:200], flush=True)
    return r


def aspetta(chat, tipo, dato=''):
    """il prossimo messaggio della chat risponde a questa domanda; le altre procedure aperte si chiudono"""
    for x in (S._SK, S._MF, S._DR_ATTESA): x.pop(str(chat), None)
    _ATTESA[str(chat)] = (tipo, dato, time.time())


def _pratiche():
    import storia_comune as ST
    return ST._j('realized-pipeline.json', {}) or {}


def _nome(ipa):
    import diario_realized as DR
    return DR.nome_comune(ipa)


def _esiste(ipa):
    import diario_realized as DR
    return any(c['ipa'] == ipa for c in DR._comuni())


def _uguale(a, b): return re.sub(r'\s+', ' ', str(a or '')).strip().lower() == re.sub(r'\s+', ' ', str(b or '')).strip().lower() != ''


def affidati(chat, P=None, d=None):
    """i Comuni affidati alla persona di questa chat (campo «Assegnato a» della mappa e della rubrica dei Comuni)"""
    n = (d or stato())['persone'].get(str(chat)) or ''
    if not n: return []
    return [k[7:] for k, v in (_pratiche() if P is None else P).items() if k.startswith('pr-ipa-') and isinstance(v, dict) and _uguale(v.get('assegnato'), n)]


def puo(chat, ipa, admin=None):
    """un collaboratore scrive solo sui Comuni affidati a lui"""
    return (e_admin(chat) if admin is None else admin) or ipa in affidati(chat)


def percorso():
    """stato più recente di ogni Comune nel Percorso (dal mese più vecchio al più nuovo)"""
    import comuni_mese as CM
    d = CM._carica(); out = {}
    for m in sorted(d['mesi']):
        if m <= CM.mese_corrente(): out.update(d['mesi'][m].get('comuni') or {})
    return out


def _aperte(r): return sorted([a for a in (r or {}).get('azioni') or [] if a['stato'] == 'da fare'], key=lambda a: (a['scadenza'], a.get('ora') or '99'))


# ---------------------------------------------------------------- 6 · ingresso con approvazione
def codice(m, cod):
    """chi scrive il codice giusto non entra: resta in attesa finché un amministratore non tocca «Approva»"""
    c_ = m.get('chat') or {}; chat = str(c_.get('id'))
    if c_.get('type') not in (None, 'private'): return S._tg_testo(chat, 'Il bot si usa solo in una chat privata, non nei gruppi.')
    S.vgdv_codice(); b = _bot(); g = _oggi().isoformat()
    ruolo = 'amministratore' if cod == b.get('codiceVgdV') else 'utente' if cod == b.get('codiceUtenti') else ''
    def tenta(d):
        t = d['tentativi']
        if t.get('giorno') != g: t.clear(); t.update(giorno=g, chat={}, tutti=0)
        if t['chat'].get(chat, 0) >= TENTATIVI_CHAT or t['tutti'] >= TENTATIVI_GIORNO: return 'fermo'
        if ruolo: return 'ok'
        t['chat'][chat] = t['chat'].get(chat, 0) + 1; t['tutti'] += 1
        return 'allarme' if t['tutti'] == TENTATIVI_GIORNO else 'sbagliato'
    x = cambia(tenta)
    if x == 'fermo': return None                                         # troppi tentativi: nessuna risposta fino a domani
    if x == 'allarme':
        for a in _ids('chatVgdV'): S._tg_testo(a, '🔐 Oggi ci sono stati %d codici sbagliati sul bot: qualcuno sta provando a entrare. Fino a domani nessun codice viene accettato.' % TENTATIVI_GIORNO)
    if not ruolo: return S._tg_testo(chat, 'Codice non valido.')
    if e_admin(chat) or (e_utente(chat) and ruolo == 'utente'): S._tg_testo(chat, 'Sei già collegato.'); return menu(chat)
    nome = ' '.join(y for y in (c_.get('first_name'), c_.get('last_name')) if y) or 'senza nome'
    def chiedi(d):
        r = d['richieste'].get(chat) or {}
        if r.get('stato') in ('attesa', 'rifiutata'): return r['stato']
        d['richieste'][chat] = {'nome': nome[:80], 'username': c_.get('username') or '', 'ruolo': ruolo, 'quando': datetime.datetime.now().isoformat(timespec='minutes'), 'stato': 'attesa'}; return ''
    gia = cambia(chiedi)
    if not _ids('chatVgdV') and ruolo == 'amministratore':                # primo collegamento del bot: non c'è ancora nessuno che possa approvare
        return decidi(chat, True)
    if gia == 'rifiutata': return S._tg_testo(chat, 'La richiesta non è stata approvata. Parlane con chi ti ha dato il codice.')
    S._tg_testo(chat, '⏳ Codice giusto. La richiesta è in attesa: entri appena l’amministratore la approva.')
    if not gia:
        for a in _ids('chatVgdV'): _manda(a, _testo_richiesta(chat, stato()['richieste'][chat]), _tasti_richiesta(chat))


def _testo_richiesta(chat, r):
    return ('🔐 Qualcuno chiede di entrare nel bot come %s\n\nNome su Telegram: %s%s\nNumero della chat: %s\n\nIl nome lo sceglie chi scrive: prima di approvare senti la persona.'
            % ('AMMINISTRATORE (vede e fa tutto)' if r['ruolo'] == 'amministratore' else 'collaboratore', r['nome'], ' · @' + r['username'] if r.get('username') else '', chat))


def _tasti_richiesta(chat): return [[_tasto('✅ Approva', 'a', chat, 'si'), _tasto('⛔ Rifiuta', 'a', chat, 'no')]]


def richieste(): return [dict(r, chat=c) for c, r in sorted(stato()['richieste'].items(), key=lambda x: x[1].get('quando') or '') if r.get('stato') in ('attesa', 'rifiutata')]


def decidi(chat, ok):
    """approva o rifiuta una richiesta (da Telegram o da Impostazioni › Collegamenti)"""
    chat = str(chat)
    with _L:
        r = stato()['richieste'].get(chat)
        if not r or r.get('stato') not in ('attesa', 'rifiutata'): return {'errore': 'Richiesta non trovata o già approvata'}
        if ok:
            c = S.leggi_json(S.CONFIG, {}); b = c.get('telegram_bot') or {}
            if not b.get('chiave'): return {'errore': 'Impostazioni del server non lette: riprova'}      # mai riscrivere config.json partendo da vuoto
            dove, altro = ('chatVgdV', 'chatUtenti') if r['ruolo'] == 'amministratore' else ('chatUtenti', 'chatVgdV')
            b[altro] = [str(x) for x in b.get(altro) or [] if str(x) != chat]; b[dove] = sorted({str(x) for x in b.get(dove) or []} | {chat})
            c['telegram_bot'] = b; S.scrivi_json(S.CONFIG, c)
        cambia(lambda d: d['richieste'][chat].update(stato='approvata' if ok else 'rifiutata', deciso=datetime.datetime.now().isoformat(timespec='minutes')))
    if ok:
        comandi(chat); S._tg_testo(chat, '✅ Ingresso approvato.'); S._tg_testo(chat, S.DR_GUIDA if r['ruolo'] == 'amministratore' else S.DR_GUIDA_UTENTE); menu(chat)
    else: S._tg_testo(chat, 'La richiesta di ingresso non è stata approvata.')
    return {'ok': True, 'nome': r['nome'], 'ruolo': r['ruolo']}


def _colleghi():
    import storia_comune as ST
    return [str(x) for x in (ST._j('realized-colleghi.json', {}) or {}).get('elenco') or []]


def _sigla(n): return hashlib.md5(n.encode()).hexdigest()[:8]


def chi_e(chat, persona, msg=None):
    """a quale nome della lista «Colleghi» corrisponde questa chat: da lì si sa quali Comuni sono i suoi"""
    nome = _nome_tg(persona)
    righe = [[_tasto('👤 ' + n, 'w', persona, _sigla(n))] for n in _colleghi()[:20]]
    if not any(_uguale(n, nome) for n in _colleghi()) and nome: righe.append([_tasto('➕ Aggiungi «%s» ai colleghi' % nome[:30], 'w', persona, '+')])
    _manda(chat, 'Chi è %s?\nScegli il nome: i Comuni affidati a quel nome diventano i suoi nel bot.' % (nome or 'questa persona'), righe + [[_tasto('Più tardi', 'x')]], msg)


def _nome_tg(chat):
    r = stato()['richieste'].get(str(chat))
    if r and r.get('nome'): return r['nome']
    x = (S._tg('getChat', {'chat_id': chat}) or {}).get('result') or {}
    return ' '.join(y for y in (x.get('first_name'), x.get('last_name')) if y)


# ---------------------------------------------------------------- 5 · menu a pulsanti e comandi per ruolo
def tastiera(admin):
    r = [['☀️ Oggi', '🏛 Comuni'], ['✅ Esito', '⚡ Bollette'], ['🔎 Cerca', '⚙️ Altro' if admin else '❓ Aiuto'],
         ['📇 Scheda', '📊 Excel e ricerche'] if admin else ['📇 Scheda']]      # i pulsanti fissi mandano solo testo: le pagine si aprono dal messaggio di risposta
    return {'keyboard': [[{'text': t} for t in x] for x in r], 'resize_keyboard': True, 'is_persistent': True}


def menu(chat, testo='👇 I pulsanti sono qui sotto. Per tornare a vederli: /menu'):
    r = S._tg('sendMessage', {'chat_id': chat, 'text': testo, 'reply_markup': tastiera(e_admin(chat))})
    if r.get('ok'): cambia(lambda d: d['menu'].update({str(chat): MENU + ('a' if e_admin(chat) else 'u')}))


def menu_se_nuovo(chat):
    """la prima volta che la persona scrive dopo l'aggiornamento (o dopo un cambio di ruolo) riceve i pulsanti; nessun messaggio parte da solo"""
    if stato()['menu'].get(str(chat)) != MENU + ('a' if e_admin(chat) else 'u'): menu(chat, '🆕 Pulsanti aggiornati: ora c’è anche 📇 Scheda%s. Per rivederli: /menu' % (' e 📊 Excel e ricerche' if e_admin(chat) else ''))


def comandi(chat=None):
    """l'elenco che appare scrivendo «/»: ognuno vede solo i comandi che può usare"""
    f = lambda L: [{'command': a, 'description': b} for a, b in L]
    if chat is None: S._tg('setMyCommands', {'commands': f([('aiuto', 'Come si usa')])})
    for c in ([str(chat)] if chat is not None else _ids('chatVgdV') + _ids('chatUtenti')):
        amb = {'type': 'chat', 'chat_id': int(c)}
        if e_admin(c) or e_utente(c): S._tg('setMyCommands', {'commands': f(CMD_ADMIN if e_admin(c) else CMD_UTENTE), 'scope': amb})
        else: S._tg('deleteMyCommands', {'scope': amb})


# pagine del server aperte dall'aiuto (solo amministratore): testo, porta, indirizzo. La ricerca negli atti della libreria (9904) è una pagina del 9903
PAGINE = [('📊 Excel di tutti i Comuni', 9906, '/'), ('🔎 Cerca nell’Excel · 9906', 9906, '/ultimo'), ('🔎 Cerca Comuni · 9903', 9903, '/#mappacomuni'),
          ('🔎 Cerca atti · 9904', 9903, '/libreria-comuni'), ('🔎 Cerca gare · 9905', 9905, '/')]


def pagine(chat, testo='📊 Excel e ricerche', prima=()):
    """i link alle pagine del server. Se Telegram li rifiuta, gli indirizzi arrivano scritti"""
    import piattaforma as PT
    t = testo + '\nLe pagine si aprono solo con Tailscale acceso sul telefono.'; prima = list(prima)
    r = _manda(chat, t, prima + [[{'text': n, 'url': PT.base_telegram(p) + u}] for n, p, u in PAGINE])
    return r if r.get('ok') else _manda(chat, t + '\n\n' + '\n'.join('%s\n%s' % (n, PT.base(p) + u) for n, p, u in PAGINE), prima)


def aiuto(chat):
    """la guida e, sotto, i pulsanti"""
    admin = e_admin(chat); S._tg_testo(chat, S.DR_GUIDA if admin else S.DR_GUIDA_UTENTE); scheda_ = [[_tasto('📇 Scheda di un Comune', 'S')]]
    return pagine(chat, '👇 Parti da qui', scheda_) if admin else _manda(chat, '👇 Parti da qui', scheda_)


def _altro(chat, msg=None):
    _manda(chat, '⚙️ Altro', [[_tasto('👥 Collaboratori', 'z', 'co'), _tasto('🔔 Notifiche', 'z', 'no')], [_tasto('📍 Regioni da chiamare', 'z', 're'), _tasto('🧊 Comuni fermi', 'z', 'fe')],
                              [_tasto('🗓 Recap di oggi', 'z', 'rc'), _tasto('📄 Compila modulo', 'z', 'mo')], [_tasto('🗂 Comuni del mese', 'z', 'me'), _tasto('❓ Aiuto', 'z', 'ai')]], msg)


def _notifiche(chat, msg=None):
    n = stato()['notifiche']
    _manda(chat, '🔔 Notifiche\nSempre accese: messaggio delle 7:30, messaggio delle 18:00, impegni in arrivo, scheda un’ora prima, «com’è andata?» dopo un incontro, guasti del server.\n\nTocca per accendere o spegnere le altre:',
           [[_tasto(('✅ ' if n.get(k) else '⬜ ') + t, 'N', k)] for k, t in NOTIFICHE.items()], msg)


def regioni():
    r = stato()['notifiche'].get('regioni')
    return r if isinstance(r, list) else ['Campania']


def _regioni(chat, msg=None):
    on = regioni(); b = [_tasto(('✅ ' if r in on else '⬜ ') + r, 'R', i) for i, r in enumerate(REGIONI)]
    _manda(chat, '📍 Regioni da cui prendo i Comuni nuovi da chiamare al mattino.\nI richiami che hai promesso arrivano sempre, da qualsiasi regione.', [b[i:i + 2] for i in range(0, len(b), 2)], msg)


# ---------------------------------------------------------------- Comuni: elenco e scheda breve
def elenco(chat, scopo='c', pag=0, msg=None):
    """scopo c = apre il Comune, e = va dritto all'esito, d<bozza> = sceglie il Comune di una bozza"""
    admin = e_admin(chat); V = percorso()
    if admin: L = [i for i, r in V.items() if r['stato'] == 'attivo']
    else: L = affidati(chat)
    def ordine(i):
        a = _aperte(V.get(i)); return (a[0]['scadenza'] if a else '9999', _nome(i))
    L = sorted(L, key=ordine); n = 8; pag = max(0, min(pag, (len(L) - 1) // n if L else 0)); righe = []; b = _oggi().isoformat()
    for i in L[pag * n:(pag + 1) * n]:
        a = _aperte(V.get(i)); t = _nome(i) + ((' · ' + ('⚠️ ' if a[0]['scadenza'] < b else '') + _it(a[0]['scadenza'])[:5]) if a else '')
        righe.append([_tasto(t, 'K', scopo[1:], i) if scopo[0] == 'd' else _tasto(t, scopo, i)])
    nav = ([_tasto('◀', 'M', pag - 1, scopo)] if pag else []) + ([_tasto('▶', 'M', pag + 1, scopo)] if (pag + 1) * n < len(L) else [])
    if nav: righe.append(nav)
    if admin: righe.append([_tasto('🔎 Un altro Comune', 'q', scopo)])
    if L: t = {'c': '🏛 %s (%d). La data è il prossimo passo.' % ('Comuni in lavorazione' if admin else 'Comuni affidati a te', len(L)), 'e': '✅ Di quale Comune registro l’esito?', 'd': '🏛 Di quale Comune parli?'}[scopo[0]]
    elif admin: t = '🏛 Nessun Comune in lavorazione. Cercane uno.'
    else: t = '🏛 Non hai ancora Comuni affidati a te. Li affida l’amministratore. Le schede puoi chiederle comunque: scrivi «scheda».'
    _manda(chat, t, righe, msg)


def _contatto(ipa):
    s = (percorso().get(ipa) or {}).get('soggetto') or {}
    if s.get('telefono'): return {'ruolo': s.get('ruolo') or 'Referente', 'nome': s.get('nome') or '', 'tel': s['telefono'], 'daVerificare': False}
    import oggi_comuni as OC
    return OC.chi_chiamare(ipa)


def telefono(t):
    """primo numero scritto nel campo, in forma internazionale"""
    x = re.sub(r'[^\d+]', '', re.split(r'[/;,]| - ', str(t or '').strip())[0])
    if x.startswith('00'): x = '+' + x[2:]
    if x and not x.startswith('+'): x = '+39' + x
    return x if re.fullmatch(r'\+\d{6,15}', x) else ''


def scheda(chat, ipa, msg=None):
    admin = e_admin(chat); mio = puo(chat, ipa, admin); r = percorso().get(ipa) or {}; P = _pratiche().get('pr-ipa-' + ipa) or {}; a = _aperte(r)
    import comuni_mese as CM
    L = ['🏛 ' + _nome(ipa)]
    if mio:
        if r: L.append('Percorso: ' + ('fase %d, %s' % (r['fase'], CM.FASI[r['fase']].split(' · ')[0].lower()) if r['stato'] == 'attivo' else r['stato']))
        if a: L.append('Prossimo passo: %s%s, %s' % (_it(a[0]['scadenza']), ' alle ' + a[0]['ora'] if a[0].get('ora') else '', a[0]['testo']))
        elif not r: L.append('Mai lavorato finora.')
    if admin: L.append('Affidato a: ' + (P.get('assegnato') or 'te'))
    righe = [[_tasto('📞 Chiama', 't', ipa), _tasto('📇 Scheda PDF', 'p', ipa)]]
    if mio: righe.append([_tasto('✅ Esito', 'e', ipa), _tasto('📝 Nota', 'n', ipa)])
    if admin: righe.append([_tasto('📖 Storia', 's', ipa), _tasto('👤 Affida a…', 'u', ipa)])
    _manda(chat, '\n'.join(L), righe, msg)


def chiama(chat, ipa):
    c = _contatto(ipa); tel = telefono((c or {}).get('tel'))
    if not tel: return _manda(chat, '📞 Per %s non ho un numero. Prova con la scheda.' % _nome(ipa), [[_tasto('📇 Scheda PDF', 'p', ipa)]])
    chi = ' '.join(x for x in (c.get('ruolo'), c.get('nome')) if x) or 'Comune'
    righe = [[_tasto('✅ Esito', 'e', ipa)]] if puo(chat, ipa) else []
    r = S._tg('sendContact', {'chat_id': chat, 'phone_number': tel, 'first_name': ('%s · %s' % (_nome(ipa), chi))[:64], 'reply_markup': {'inline_keyboard': righe}})
    if not r.get('ok') or c.get('daVerificare'): _manda(chat, '📞 %s\n%s\n%s%s' % (_nome(ipa), chi, tel, '\n⚠️ Numero da verificare.' if c.get('daVerificare') else ''), None if r.get('ok') else righe)


def _affida(chat, ipa, sigla=None, msg=None):
    if sigla is None:
        return _manda(chat, '👤 A chi affido %s?' % _nome(ipa), [[_tasto(n, 'u', ipa, _sigla(n))] for n in _colleghi()[:20]] + [[_tasto('A me', 'u', ipa, 'me')]], msg)
    n = '' if sigla == 'me' else next((x for x in _colleghi() if _sigla(x) == sigla), None)
    if n is None: return _manda(chat, 'Nome non trovato tra i colleghi.')
    S._pratica_cambia(ipa, lambda v: v.update(assegnato=n)); _manda(chat, '✅ %s affidato a %s.' % (_nome(ipa), n or 'te'), [[_tasto('🏛 Apri', 'c', ipa)]], msg)


# ---------------------------------------------------------------- 1 · esito in due tocchi
def esiti(chat, ipa, msg=None, bid='', tipo=''):
    """tipo vuoto: si vedono telefonata e visita insieme"""
    f = lambda k: _tasto(ESITI[k][2], 'E', ipa, k, '-', '-', bid)
    righe = [[f(k) for k in r] for t in (('tel', 'vis') if not tipo else (tipo,)) for r in RIGHE_ESITI[t]]
    if not tipo:
        n = len(RIGHE_ESITI['tel']); righe = [[_tasto('── 📞 TELEFONATA ──', 'x0')]] + righe[:n] + [[_tasto('── 🤝 VISITA ──', 'x0')]] + righe[n:]
    _manda(chat, '%s\nCom’è andata?' % _nome(ipa), righe + [[_tasto('Lascia stare', 'x')]], msg)


def giorni_utili(oggi, quanti=10):
    import comuni_mese as CM
    out, d = [], oggi
    while len(out) < quanti: d = CM.feriale(d + datetime.timedelta(days=1)); out.append(d)
    return out


def _giorni(chat, ipa, k, bid, msg):
    b = [_tasto('%s %02d/%02d' % (GIORNI[d.weekday()], d.day, d.month), 'E', ipa, k, d.strftime('%Y%m%d'), '-', bid) for d in giorni_utili(_oggi())]
    _manda(chat, '%s\n%s: che giorno?' % (_nome(ipa), ESITI[k][2]), [b[i:i + 3] for i in range(0, len(b), 3)] + [[_tasto('◀ Indietro', 'i', ipa, bid)]], msg)


def _ore(chat, ipa, k, g, bid, msg):
    b = [_tasto('%s:%s' % (h[:2], h[2:]), 'E', ipa, k, g, h, bid) for h in ('0900', '0930', '1000', '1030', '1100', '1130', '1200', '1230', '1500', '1530', '1600', '1630')]
    _manda(chat, '%s\nIncontro del %s/%s: a che ora?' % (_nome(ipa), g[6:], g[4:6]), [b[i:i + 4] for i in range(0, len(b), 4)] + [[_tasto('Senza ora', 'E', ipa, k, g, 'no', bid)]], msg)


def esito(chat, ipa, k, g='-', h='-', bid='', msg=None, sicuro=False):
    if k not in ESITI or not _esiste(ipa): return _manda(chat, 'Pulsante non più valido: riparti da «✅ Esito».')
    if not puo(chat, ipa): return _manda(chat, 'Questo Comune non è affidato a te: l’esito lo registra chi lo segue.')
    tipo, es, testo, serve = ESITI[k]; bz = {}
    if bid:
        bz = stato()['bozze'].get(bid) or {}
        if bz.get('chat') != str(chat): return _manda(chat, 'Questa bozza è già stata salvata o è scaduta.', msg=msg)
    data = '%s-%s-%s' % (g[:4], g[4:6], g[6:]) if re.fullmatch(r'\d{8}', g) else ''; ora = h[:2] + ':' + h[2:] if re.fullmatch(r'\d{4}', h) else ''
    if not data and bz.get('quando') and es != 'non_interessato' and k not in ('pg', 'vg', 'ri'): data, ora = bz['quando'], bz.get('ora') or ''; h = h if ora or k != 'ap' else 'no'
    if serve and not data: return _giorni(chat, ipa, k, bid, msg)
    if k in ('ap', 'ri') and not ora and h == '-': return _ore(chat, ipa, k, g, bid, msg)
    if es == 'non_interessato' and not sicuro:
        return _manda(chat, '%s\n⛔ Non interessati: il Comune si ferma e te lo ripropongo fra 6 mesi. Confermi?' % _nome(ipa), [[_tasto('⛔ Sì, fermalo', 'F', ipa, k, bid)], [_tasto('◀ Indietro', 'i', ipa, bid)]], msg)
    chiave = (str(chat), msg) if msg else None
    with _L:                                                              # due tocchi veloci sullo stesso pulsante = una registrazione sola
        if chiave in _USATI: return
        if chiave: _USATI.add(chiave)
        if len(_USATI) > 2000: _USATI.clear(); _USATI.add(chiave)
    admin = e_admin(chat); autore = '' if admin else stato()['persone'].get(str(chat), 'collaboratore')
    corpo = {'esito': es, 'testo': bz.get('nota') or '', 'chi': bz.get('chi') or '', 'quando': data, 'ora': ora, 'autore': autore, 'passo': bz.get('passo') or '', 'incontro': bool(bz.get('incontro'))}
    try:
        prima = _foto(ipa)
        r = (S.telefonata_comune if tipo == 'tel' else S.visita_comune)(ipa, corpo, solo_percorso=bool(bz.get('gia'))); dopo = _foto(ipa)
    except ValueError as ex:
        _USATI.discard(chiave); return _manda(chat, '✗ Non registrato: %s.' % ex, [[_tasto('◀ Riprova', 'i', ipa, bid)]], msg)
    except Exception as ex:                                               # può essersi salvato a metà: meglio dirlo che riprovare alla cieca
        print('[bot-lavoro] esito:', repr(ex)[:300], flush=True)
        return _manda(chat, '⚠️ Qualcosa è andato storto: %s\nPrima di riprovare apri il Comune e guarda se l’esito c’è già.' % str(ex)[:200], [[_tasto('🏛 Apri il Comune', 'c', ipa)]], msg)
    uid = segna_esito(chat, autore or 'Vincenzo', ipa, testo); lim = (_oggi() - datetime.timedelta(days=GIORNI_ANNULLA)).isoformat()
    def f(d):
        if bid: d['bozze'].pop(bid, None)
        for u in [u for u, v in d['annulli'].items() if v['il'] < lim]: d['annulli'].pop(u)
        d['annulli'][uid] = {'il': _oggi().isoformat(), 'chat': str(chat), 'ipa': ipa, 'prima': prima, 'dopo': dopo, 'evento': r.get('evento') or '', 'bid': bid, 'bozza': bz, 'esito': testo}
        if (d['dopo'].get(str(chat)) or {}).get('ipa') == ipa: d['dopo'].pop(str(chat))
    cambia(f)
    _manda(chat, '✅ %s%s' % (r['riassunto'], '\n⚠️ Calendario non aggiornato: ' + r['calendario'] if r.get('calendario') else ''), [([] if bz else [_tasto('📝 Aggiungi una nota', 'n', ipa)]) + [_tasto('🏛 Apri il Comune', 'c', ipa)], [_tasto('↩️ Annulla questo esito', 'U', uid)]], msg)


# ---------------------------------------------------------------- 7 · annulla un esito
GIORNI_ANNULLA = 7


def _pratica(ipa):
    v = _pratiche().get('pr-ipa-' + ipa) or {}
    return {'fase': v.get('fase') or 'da_contattare', 'prossima': v.get('prossima')}


def _foto(ipa):
    """tutto quello che un esito può cambiare: Percorso, fase e prossima azione della pratica, voci della Storia"""
    import comuni_mese as CM, storia_comune as ST
    return {'percorso': CM.fotografia(ipa), 'pratica': _pratica(ipa), 'storia': [x['id'] for x in ST.righe(ipa)]}


def annulla(chat, uid, msg=None):
    """rimette il Comune com'era prima dell'esito. Se dopo è cambiato qualcos'altro non tocca niente: non si perde il lavoro più recente.
    Nella Storia le voci non si cancellano: si aggiunge una riga di annullamento. Quello che si toglie resta scritto in bot-esiti.jsonl."""
    import comuni_mese as CM, storia_comune as ST
    with _L:
        x = stato()['annulli'].get(uid)
        if not x or x['chat'] != str(chat): return _manda(chat, 'Questo esito è già stato annullato, oppure sono passati più di %d giorni.' % GIORNI_ANNULLA)
        ipa, p, d_ = x['ipa'], x['prima'], x['dopo']; apri = [_tasto('🏛 Apri il Comune', 'c', ipa)]
        if _pratica(ipa) != d_['pratica'] or not CM.ripristina(ipa, p['percorso'], d_['percorso']):
            return _manda(chat, '✋ Non annullo: dopo questo esito %s è cambiato ancora. Annulla prima l’esito più recente, oppure registra quello giusto.' % _nome(ipa), [apri])
        avvisi = []
        def rimetti(w):
            w['fase'] = p['pratica']['fase']
            if p['pratica']['prossima'] is None: w.pop('prossima', None)
            else: w['prossima'] = p['pratica']['prossima']
        def prova(cosa, fn):
            try: return fn()
            except Exception as ex: print('[bot-lavoro] annulla:', cosa, repr(ex)[:200], flush=True); avvisi.append(cosa + ' non aggiornata: controllala a mano')
        prova('la pratica', lambda: S._pratica_cambia(ipa, rimetti, storia=False))
        gia = set(p['storia'])
        for i in [i for i in d_['storia'] if i not in gia]: prova('una voce della Storia', lambda i=i: ST.annulla(ipa, i))
        _scrivi_esito({'quando': datetime.datetime.now().isoformat(timespec='seconds'), 'chat': str(chat), 'ipa': ipa, 'annulla': uid, 'tolto': d_['percorso']})
        bid = x.get('bid') or ''
        def f(d):
            d['annulli'].pop(uid, None)
            if bid: d['bozze'][bid] = x['bozza']                         # il racconto torna in attesa: si sceglie un altro esito senza ridirlo
        cambia(f); _USATI.discard((str(chat), msg))
    if x.get('evento'):
        e = prova('l’agenda', lambda: S.realized_togli_evento(x['evento']))
        if e: avvisi.append('l’impegno è rimasto nel calendario: toglilo a mano')
    _manda(chat, '↩️ Annullato: %s, «%s».\nIl Comune è tornato com’era prima.%s%s' % (_nome(ipa), re.sub(r'^\W+', '', x['esito']), '\nLa nota resta nel Diario.' if x['bozza'].get('gia') else '', ''.join('\n⚠️ ' + a[:1].upper() + a[1:] + '.' for a in avvisi)),
           [[_tasto('✅ Scegli un altro esito', 'i', ipa, bid)], apri], msg)


def _scrivi_esito(r):
    with _L, open(os.path.join(DATI, 'bot-esiti.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(r, ensure_ascii=False) + '\n')


def segna_esito(chat, chi, ipa, testo):
    uid = uuid.uuid4().hex[:8]
    r = {'id': uid, 'quando': datetime.datetime.now().isoformat(timespec='seconds'), 'chat': str(chat), 'chi': chi, 'ipa': ipa, 'esito': testo}
    _scrivi_esito(r); return uid


def esiti_di(giorno):
    out, via = [], set()
    try: righe = open(os.path.join(DATI, 'bot-esiti.jsonl'), encoding='utf-8', errors='replace').read().splitlines()
    except FileNotFoundError: return out
    for x in righe:
        try: r = json.loads(x)
        except ValueError: continue
        if r.get('annulla'): via.add(r['annulla'])
        elif str(r.get('quando', ''))[:10] == giorno: out.append(r)
    return [r for r in out if r.get('id') not in via]


# ---------------------------------------------------------------- 7 · prima e dopo l'appuntamento
def impegni(giorno, miei=False):
    """impegni del giorno: quelli detti nel Diario e gli appuntamenti presi con «Esito», senza doppioni e senza quelli rimandati.
    miei = senza i Comuni affidati a un collega"""
    import diario_realized as DR
    V = percorso(); A = [(i, a) for i, r in V.items() for a in r.get('azioni') or [] if a['tipo'] == 'appuntamento' and a['scadenza'] == giorno]
    aperti = [(i, a) for i, a in A if a['stato'] == 'da fare']; vivi = {(i, a.get('ora') or '') for i, a in aperti}; via = {(i, a.get('ora') or '') for i, a in A if a['stato'] == 'annullata'} - vivi
    E = [e for e in DR.eventi_giorno(giorno) if (e.get('comune'), e.get('ora') or '') not in via]; visti = {(e.get('comune'), e.get('ora') or '') for e in E}
    E += [{'id': 'cm-%s-%s%s' % (a['id'], giorno, a.get('ora') or ''), 'titolo': a['testo'], 'data': giorno, 'ora': a.get('ora') or '', 'comune': i, 'durata_min': 60, 'luogo': a.get('luogo') or '', 'stato': 'confermato'}
          for i, a in aperti if (i, a.get('ora') or '') not in visti]
    if miei:
        P = _pratiche(); E = [e for e in E if not e.get('comune') or not (P.get('pr-ipa-' + e['comune']) or {}).get('assegnato') or _uguale(P['pr-ipa-' + e['comune']]['assegnato'], 'Vincenzo Vignola')]
    return sorted(E, key=lambda e: e['ora'] or '99')


def _gia_detto(e, esiti):
    """l'esito di questo Comune è già stato registrato dopo l'inizio dell'impegno?"""
    return any(x['ipa'] == e.get('comune') and str(x['quando'])[:16] >= '%sT%s' % (e['data'], e.get('ora') or '00:00') for x in esiti)


def chiedi_esito(chat, e):
    """dieci minuti dopo la fine: «com'è andata?». Si risponde con un vocale (il Comune si sa già) o con un tocco"""
    ipa = e.get('comune')
    if not ipa or not _esiste(ipa): return _manda(chat, '🤝 Com’è andata: %s?\nMandami un vocale: cosa è successo, cosa devi fare tu, cosa devono fare loro e entro quando.' % e['titolo'])
    if _gia_detto(e, esiti_di(e['data'])): return
    cambia(lambda d: d['dopo'].update({str(chat): {'ipa': ipa, 'quando': time.time()}}))
    _manda(chat, '🤝 Com’è andata a %s?\n%s\n\n🎙 Raccontamelo con un vocale: chi hai visto, cosa ha detto, cosa resta da fare. Il nome del Comune non serve ripeterlo.\nOppure tocca:' % (_nome(ipa), e['titolo']),
           [[_tasto(ESITI[k][2], 'E', ipa, k, '-', '-', '')] for r in RIGHE_ESITI['vis'] for k in r])


def comune_atteso(chat):
    """il Comune di cui il bot ha appena chiesto «com'è andata?» (vale 3 ore); si usa solo se il racconto non ne nomina un altro"""
    x = stato()['dopo'].get(str(chat)) or {}
    return x['ipa'] if x and time.time() - x['quando'] < 3 * 3600 else ''


def senza_esito():
    """incontri già passati per cui non si sa com'è andata: [(ipa, giorno)]"""
    b = _oggi().isoformat(); ora = datetime.datetime.now().strftime('%H:%M'); out = {}
    for i, r in percorso().items():
        for a in _aperte(r):
            if a['tipo'] == 'appuntamento' and (a['scadenza'] < b or (a['scadenza'] == b and (a.get('ora') or '00:00') <= ora)): out.setdefault(i, a['scadenza'])
    es = esiti_di(b)
    for e in impegni(b):
        if e.get('comune') and _esiste(e['comune']) and e.get('ora') and e['ora'] <= ora and not _gia_detto(e, es): out.setdefault(e['comune'], b)
    P = _pratiche(); return [(i, g) for i, g in sorted(out.items(), key=lambda x: x[1]) if not (P.get('pr-ipa-' + i) or {}).get('assegnato') or _uguale(P['pr-ipa-' + i]['assegnato'], 'Vincenzo Vignola')]


def testo_visita(e):
    """quello che serve sapere un'ora prima. Un pezzo che non si legge si dichiara e non blocca gli altri."""
    import diario_comune as DCO, quadro_comuni as QC
    ipa = e['comune']; L = ['🧭 Tra un’ora (%s): %s' % (e['ora'], _nome(ipa)), e['titolo']]
    if e.get('luogo'): L.append('📍 ' + e['luogo'])
    try:
        c = _contatto(ipa); t = telefono((c or {}).get('tel'))
        if c: L.append('👤 ' + ' '.join(x for x in (c.get('ruolo'), c.get('nome'), t, '(da verificare)' if c.get('daVerificare') else '') if x))
    except Exception as ex: print('[bot-lavoro] visita, contatto:', repr(ex)[:200]); L.append('⚠️ Referente non letto.')
    try:
        for r in [r for r in QC.righe_priorita() if r.get('ipa') == ipa]:
            if r.get('fine'): L.append('%s %s: %s, contratto fino al %s%s' % ('⚡' if r['commodity'] == 'luce' else '🔥', r['commodity'].capitalize(), r['fornitore'] if r.get('fornitore') not in (None, '', QC.MANCA) else 'fornitore non noto', _it(r['fine']), '' if r.get('solidita') == 'alta' else ' (data da verificare)'))
    except Exception as ex: print('[bot-lavoro] visita, contratti:', repr(ex)[:200]); L.append('⚠️ Contratti non letti.')
    try:
        D = DCO.carica(ipa, S.leggi_json(os.path.join(DATI, 'clienti.json'), [])); N = [x for x in D['eventi'] if x['canale'] not in ('variazione', 'percorso', 'dato')][:3]
        if N: L += ['', '🕰 Ultimi contatti e note'] + ['• %s %s' % (_it(x['data'])[:5], re.sub(r'\s+', ' ', x['testo'])[:220]) for x in N]
        else: L += ['', '🕰 Nessun contatto registrato prima d’ora.']
        F = (D['da_fare'] + D['in_attesa'])[:4]
        if F: L += ['', '📌 In sospeso'] + ['• ' + a.get('testo', '')[:140] for a in F]
    except Exception as ex: print('[bot-lavoro] visita, storia:', repr(ex)[:200]); L.append('⚠️ Note non lette.')
    return '\n'.join(L)


def prima_visita(chats, e):
    """un'ora prima: un messaggio con l'essenziale; il PDF della scheda si prepara a parte, perché può volerci qualche minuto"""
    ipa = e['comune']
    if not _esiste(ipa): return
    t = testo_visita(e)
    for ch in chats: _manda(ch, t, [[_tasto('📞 Chiama', 't', ipa), _tasto('📖 Storia', 's', ipa)]])
    threading.Thread(target=_pdf_visita, args=(list(chats), ipa), daemon=True).start()


def _pdf_visita(chats, ipa):
    try:
        import scheda_modello as SM
        f = SM.pdf_recente(ipa); r = {'ok': True, 'file': f} if f else SM.pdf(ipa, completa=False)
        if not r.get('ok'): raise RuntimeError(r.get('errore') or 'scheda non creata')
        for ch in chats:
            x = S._tg_documento(ch, r['file'], '📇 Scheda di %s per l’incontro (uso interno)' % _nome(ipa))
            if x and not x.get('ok', True): raise RuntimeError(x.get('description'))
    except Exception as ex:
        print('[bot-lavoro] visita, PDF:', repr(ex)[:200], flush=True)
        for ch in chats: _manda(ch, '⚠️ Il PDF della scheda di %s non è pronto.' % _nome(ipa), [[_tasto('📇 Riprova', 'p', ipa)]])


def _nota(chat, ipa, testo):
    import storia_comune as ST
    if not puo(chat, ipa): return _manda(chat, 'Questo Comune non è affidato a te.')
    autore = '' if e_admin(chat) else stato()['persone'].get(str(chat), 'collaboratore')
    ST.aggiungi(ipa, 'nota', testo + (' (scritta da %s, dal bot)' % autore if autore else ''))
    _manda(chat, '📝 Nota salvata nella Storia di %s.' % _nome(ipa), [[_tasto('🏛 Apri il Comune', 'c', ipa)]])


# ---------------------------------------------------------------- 2 · vocale dopo la visita
def prossimo(p, oggi):
    """funzione pura: il prossimo impegno detto nel vocale → {quando, ora, passo, incontro}"""
    ev = sorted([e for e in p.get('eventi') or [] if e.get('data') and e['data'] >= oggi], key=lambda e: (e['data'], e.get('ora') or '99'))
    if ev: return {'quando': ev[0]['data'], 'ora': ev[0].get('ora') or '', 'passo': ev[0].get('titolo') or '', 'incontro': True}
    az = sorted([a for a in p.get('azioni') or [] if a.get('scadenza') and a['scadenza'] >= oggi], key=lambda a: a['scadenza'])
    if az: return {'quando': az[0]['scadenza'], 'ora': '', 'passo': az[0]['testo'], 'incontro': False}
    return {'quando': '', 'ora': '', 'passo': ((p.get('azioni') or [{}])[0]).get('testo') or '', 'incontro': False}


def prepara(testo, trovati, analisi, miei=None):
    """funzione pura rispetto agli archivi: dal testo alla bozza. miei = Comuni ammessi (None = tutti)"""
    import diario_realized as DR
    p = DR._pulisci(analisi, testo, trovati, None) if analisi else {'tipo': 'incontro', 'comuni': [c['ipa'] for c in trovati], 'persone': [], 'riassunto': testo[:400], 'azioni': [], 'eventi': []}
    c = [i for i in p['comuni'] if miei is None or i in miei]; pr = prossimo(p, _oggi().isoformat())
    nota = p['riassunto'] + ''.join('\nDa fare: ' + a['testo'] for a in p['azioni'][:6]) + ('\nParole dette: «%s»' % testo[:1500] if testo[:400] != p['riassunto'] else '')
    return dict(pr, ipa=c[0] if len(c) == 1 else '', fuori=[i for i in p['comuni'] if i not in c], tipo='tel' if p['tipo'] == 'telefonata' else 'vis', testo=testo, nota=nota, riassunto=p['riassunto'],
                azioni=[a['testo'] for a in p['azioni'][:6]], persone=['%s%s' % (x['nome'], ' (%s)' % x['ruolo'] if x.get('ruolo') else '') for x in p['persone']], chi=(p['persone'] or [{}])[0].get('nome') or '', letto=bool(analisi))


def _salva_bozza(chat, b, bid=''):
    bid = bid or uuid.uuid4().hex[:6]; lim = (_oggi() - datetime.timedelta(days=7)).isoformat()
    def f(d):
        for k in [k for k, v in d['bozze'].items() if v.get('il', '') < lim]: d['bozze'].pop(k)      # bozze mai confermate da una settimana
        d['bozze'][bid] = dict(b, chat=str(chat), il=_oggi().isoformat())
    cambia(f); return bid


def racconto(chat, testo, bid='', ipa=''):
    """dal racconto (voce o testo) alla proposta: non si salva niente finché non si tocca l'esito"""
    import diario_realized as DR
    S._tg('sendChatAction', {'chat_id': chat, 'action': 'typing'}); miei = None if e_admin(chat) else set(affidati(chat))
    if miei is not None and not miei: return _manda(chat, 'Non hai ancora Comuni affidati a te: chiedi all’amministratore di affidartene uno, poi rimanda il messaggio.')
    trovati = DR.trova_comuni(testo.split('\nCORREZIONE:')[0]) if '\nCORREZIONE:' not in testo else DR.trova_comuni(testo)
    a, err = DR.analizza(testo, trovati)
    if not a: print('[bot-lavoro] analisi non riuscita:', err, flush=True)
    b = prepara(testo, trovati, a, miei)
    if ipa and not b['ipa'] and (miei is None or ipa in miei): b['ipa'] = ipa
    if not b['ipa'] and miei and len(miei) == 1 and not b['fuori']: b['ipa'] = next(iter(miei))
    proposta(chat, _salva_bozza(chat, b, bid))


def proposta(chat, bid, msg=None):
    b = stato()['bozze'].get(bid)
    if not b or b['chat'] != str(chat): return _manda(chat, 'Bozza scaduta: rimandami il messaggio.', msg=msg)
    if not b['ipa']:
        if b.get('fuori'): _manda(chat, '⚠️ %s non è affidato a te.' % ', '.join(_nome(i) for i in b['fuori'][:3]))
        return elenco(chat, 'd' + bid, 0, msg)
    L = ['%s · %s' % ('📞 Telefonata' if b['tipo'] == 'tel' else '🤝 Visita', _nome(b['ipa'])), '', b['riassunto'][:1200]]
    if b['persone']: L.append('👤 ' + ', '.join(b['persone'][:4]))
    L += ['📌 ' + a for a in b['azioni']]
    L.append('📅 Prossimo impegno: %s%s%s' % (_it(b['quando']), ' alle ' + b['ora'] if b['ora'] else '', ', ' + b['passo'] if b['passo'] else '') if b['quando'] else '📅 Prossimo impegno: nessuna data detta, la metto io in base all’esito')
    if not b['letto']: L.append('⚠️ Il modello non ha risposto: ho tenuto il testo così com’è.')
    L += ['', 'Non ho ancora salvato niente. Tocca com’è andata e registro tutto.']
    righe = [[_tasto(ESITI[k][2] if not (b['quando'] and k in ('vr', 'pa', 'vi')) else {'vr': '🔁 Da richiamare il ', 'pa': '💬 Parlato, richiamo il ', 'vi': '✅ Interessati, ci vediamo il ' if b.get('incontro') else '✅ Interessati, prossimo passo il '}[k] + _it(b['quando'])[:5], 'E', b['ipa'], k, '-', '-', bid) for k in r] for r in RIGHE_ESITI[b['tipo']]]
    righe += [[_tasto('✏️ Correggi', 'd', bid, 'fix'), _tasto('🏛 Altro Comune', 'd', bid, 'com')], [_tasto('🤝 Era una visita' if b['tipo'] == 'tel' else '📞 Era una telefonata', 'd', bid, 'tipo'), _tasto('🗑 Scarta', 'd', bid, 'no')]]
    _manda(chat, '\n'.join(L), righe, msg)


def _bozza_tocco(chat, bid, az, msg):
    b = stato()['bozze'].get(bid)
    if not b or b['chat'] != str(chat): return _manda(chat, 'Bozza già salvata o scaduta.', msg=msg)
    if az == 'no': cambia(lambda d: d['bozze'].pop(bid, None)); return _manda(chat, '🗑 Scartata, non ho salvato niente.', msg=msg)
    if az == 'fix': aspetta(chat, 'correggi', bid); return _manda(chat, '✏️ Dimmi cosa cambiare, a voce o scritto. Esempio: «l’incontro è martedì alle 11».')
    if az == 'com': return elenco(chat, 'd' + bid, 0)
    if az == 'tipo': cambia(lambda d: d['bozze'][bid].update(tipo='vis' if b['tipo'] == 'tel' else 'tel')); return proposta(chat, bid, msg)


def dopo_nota(chat, r):
    """nota di Vincenzo confermata: se racconta una visita o una telefonata con un solo Comune, resta da dire com'è andata.
    La nota è già nel Diario (e quindi nella Storia): qui avanza solo il Percorso, senza scriverla due volte."""
    if r.get('tipo') not in ('incontro', 'telefonata') or len(r.get('comuni') or []) != 1: return
    ipa = r['comuni'][0]; b = dict(prossimo(r, _oggi().isoformat()), ipa=ipa, tipo='tel' if r['tipo'] == 'telefonata' else 'vis', nota=(r.get('riassunto') or '')[:400], gia=True, chi=((r.get('persone') or [{}])[0]).get('nome') or '')
    esiti(chat, ipa, None, _salva_bozza(chat, b), b['tipo'])


def vocale_utente(chat, m):
    """vocale di un collaboratore: si trascrive e diventa una proposta. L'audio non si conserva."""
    import vgdv_agente as VG
    v = m.get('voice') or m.get('audio'); miei = affidati(chat)
    if not miei: return _manda(chat, 'I vocali servono a raccontare una visita, ma non hai ancora Comuni affidati a te. Chiedi all’amministratore.')
    if int(v.get('duration') or 0) > MAX_VOCALE: return _manda(chat, 'Il vocale è troppo lungo: massimo %d minuti.' % (MAX_VOCALE // 60))
    S._tg('sendChatAction', {'chat_id': chat, 'action': 'typing'}); f = S._tg('getFile', {'file_id': v['file_id']})
    if not f.get('ok'): return _manda(chat, '✗ Non riesco a scaricare il vocale, rimandalo.')
    dati = S.urllib.request.urlopen('https://api.telegram.org/file/bot%s/%s' % (_bot().get('chiave') or '', f['result']['file_path']), timeout=60).read()
    testo, err = VG.trascrivi(dati, v.get('mime_type') or 'audio/ogg', durata=int(v.get('duration') or 0), contesto=', '.join(_nome(i).split(' (')[0] for i in miei[:40]))
    if not testo: return _manda(chat, '✗ Non sono riuscito a trascrivere il vocale. Riprova o scrivilo.')
    if not in_attesa(chat, testo): racconto(chat, testo)


# ---------------------------------------------------------------- 3 e 4 · messaggio del mattino e della sera
def _riga_az(a, b): return '• %s%s%s' % (a['testo'][:110], ' · ' + _nome(a['comune']) if a.get('comune') else '', ' (era per il %s)' % _it(a['scadenza'])[:5] if a.get('scadenza') and a['scadenza'] < b else '')


def da_chiamare(oggi):
    """i 5 Comuni di «Chi chiamo oggi» (oggi_comuni.py), senza proporre quelli affidati ad altri"""
    import oggi_comuni as OC, quadro_comuni as QC
    P = _pratiche(); altri = {k[7:] for k, v in P.items() if k.startswith('pr-ipa-') and isinstance(v, dict) and v.get('assegnato') and not _uguale(v['assegnato'], 'Vincenzo Vignola')}
    righe = [r for r in QC.righe_priorita(regione=','.join(regioni())) if r.get('ipa') not in altri] if regioni() else []
    A = OC._attivita(S.leggi_json(os.path.join(DATI, 'clienti.json'), [])); L, _ = OC.da_chiamare(righe, '', oggi, A)
    return [dict(r, di=(P.get('pr-ipa-' + r['ipa']) or {}).get('assegnato') or '') for r in L]


def miei_oggi(chat, oggi):
    """per un collaboratore: passi in scadenza sui suoi Comuni, poi quelli mai sentiti"""
    V, b = percorso(), oggi.isoformat(); out, nuovi = [], []
    for i in affidati(chat):
        r = V.get(i); a = _aperte(r)
        if a and a[0]['scadenza'] <= b: out.append({'ipa': i, 'comune': _nome(i), 'scadenza': a[0]['scadenza'], 'motivo': '%s · %s' % (_it(a[0]['scadenza']), a[0]['testo'])})
        elif not r: nuovi.append({'ipa': i, 'comune': _nome(i), 'scadenza': '9', 'motivo': 'mai contattato dal bot'})
    return (sorted(out, key=lambda x: x['scadenza']) + sorted(nuovi, key=lambda x: x['comune']))[:5]


def _elenco_chiamate(L):
    R, righe = [], []
    for n, r in enumerate(L, 1):
        c = r.get('chiama') if 'chiama' in r else _contatto(r['ipa']); t = telefono((c or {}).get('tel'))
        R.append('%d. %s%s · %s' % (n, r['comune'], ' (di %s)' % r['di'] if r.get('di') else '', r['motivo'][:200]))
        R.append('    %s' % (' '.join(x for x in (c.get('ruolo'), c.get('nome'), t, '(da verificare)' if c.get('daVerificare') else '') if x) if t else 'numero non trovato'))
        righe.append([_tasto('📞 %d Chiama' % n, 't', r['ipa']), _tasto('📇 %d Scheda' % n, 'p', r['ipa']), _tasto('✅ %d Esito' % n, 'e', r['ipa'])])
    return R, righe


def testo_oggi(chat, oggi=None):
    """→ (testo, righe di pulsanti). Un pezzo che non si legge si dichiara e non blocca gli altri."""
    o = oggi or _oggi(); b = o.isoformat(); admin = e_admin(chat); R = ['☀️ %s %d %s' % (GIORNI_L[o.weekday()].capitalize(), o.day, MESI[o.month])]; righe = []
    import comuni_mese as CM, diario_realized as DR
    if not admin:
        L = miei_oggi(chat, o)
        if not L: return R[0] + '\n\nNessun Comune da sentire oggi.', []
        a, righe = _elenco_chiamate(L); return '\n'.join(R + ['', '📞 I tuoi Comuni di oggi (%d)' % len(L)] + a), righe
    try:
        ag = CM.agenda(0); I = [(e.get('ora') or '', e['titolo'] + (' · ' + _nome(e['comune']) if e.get('comune') else '')) for e in impegni(b)]
        R += ['', '📅 Impegni'] + ['• %s %s' % (x[0] or 'ora da decidere:', x[1][:130]) for x in sorted(I, key=lambda x: x[0] or '99')[:8]] if I else ['', '📅 Nessun impegno in agenda.']
    except Exception as ex: ag = []; print('[bot-lavoro] impegni:', repr(ex)[:200]); R += ['', '⚠️ Impegni non letti.']
    if CM.feriale(o) == o:
        try:
            L = da_chiamare(o)
            if L: a, righe = _elenco_chiamate(L); R += ['', '📞 Da chiamare (%d)' % len(L)] + a
            else: R += ['', '📞 Nessun Comune da chiamare oggi.']
        except Exception as ex: print('[bot-lavoro] chiamate:', repr(ex)[:200]); R += ['', '⚠️ Elenco delle chiamate non preparato.']
    try:
        az = DR.azioni_aperte(b); og = [a for a in az if a.get('scadenza') and a['scadenza'] <= b]; senza = [a for a in az if not a.get('scadenza')]; riv = DR.da_rivedere(b)
        cm = [{'testo': a['testo'], 'comune': a['ipa'], 'scadenza': a['scadenza']} for a in ag if a['tipo'] not in ('telefonata', 'recall', 'appuntamento') or (a['tipo'] == 'appuntamento' and a['scadenza'] < b)]
        if og or cm: R += ['', '📌 Da fare (%d)' % len(og + cm)] + [_riga_az(a, b) for a in (og + cm)[:6]] + (['…e altre %d' % (len(og + cm) - 6)] if len(og + cm) > 6 else [])
        if senza: R += ['', '🔁 Senza data: %d' % len(senza)]
        if og or senza: righe.append([_tasto('✔️ Segna fatte', 'f')] + ([_tasto('⏳ Da rivedere (%d)' % len(riv), 'r')] if riv else []))
    except Exception as ex: print('[bot-lavoro] azioni:', repr(ex)[:200]); R += ['', '⚠️ Cose da fare non lette.']
    if o.weekday() == 0:
        n = len(_fermi(b))
        if n: R += ['', '🧊 Comuni fermi: %d' % n]; righe.append([_tasto('🧊 Vedi i Comuni fermi', 'z', 'fe')])
    return '\n'.join(R), righe


def oggi_tg(chat):
    t, righe = testo_oggi(chat); _manda(chat, t, righe)


def _fermi(b):
    import diario_extra as DX, diario_realized as DR
    try: return DX.comuni_fermi(_pratiche(), DR.carica(), b)
    except Exception as ex: print('[bot-lavoro] fermi:', repr(ex)[:200]); return []


def _fermi_tg(chat):
    F = _fermi(_oggi().isoformat())
    _manda(chat, '🧊 Comuni fermi (%d)\n' % len(F) + '\n'.join('• %s · %s' % (_nome(x['ipa']), '; '.join(x['motivi'])) for x in F[:25]) if F else '🧊 Nessun Comune fermo.', [[_tasto(_nome(x['ipa']), 'c', x['ipa'])] for x in F[:8]])


def _fatte(chat):
    import diario_realized as DR
    L = DR.azioni_aperte()[:20]
    _manda(chat, 'Tocca quello che hai fatto:' if L else 'Niente di aperto.', [[{'text': '✔️ ' + a['testo'][:50], 'callback_data': 'dr:fatta:%s:%s' % (a['nota'], a['id'])}] for a in L])


def sera(chat):
    """un solo messaggio alle 18: recap da mandare, cosa resta, cosa hanno registrato i collaboratori"""
    import diario_realized as DR, diario_extra as DX
    b = _oggi().isoformat(); n = len([x for x in DR.giornata(b) if x['tipo'] != 'recap'])
    L = ['🌙 Com’è andata oggi? %s Mandami un vocale di recap: Comuni visti, cosa hai saputo, cosa resta da fare.' % ('Hai registrato %d appunti.' % n if n else 'Non ho ancora appunti.')]
    ap = DR.azioni_aperte(b); og = [a for a in ap if a.get('scadenza') and a['scadenza'] <= b]; dom = (_oggi() + datetime.timedelta(days=1)).isoformat(); dm = [a for a in ap if a.get('scadenza') == dom]
    if og: L += ['', '📌 Resta da fare (%d)' % len(og)] + [_riga_az(a, b) for a in og[:8]]
    if dm: L += ['', '📆 Domani (%d)' % len(dm)] + [_riga_az(a, b) for a in dm[:6]]
    try: M = senza_esito()
    except Exception as ex: M = []; print('[bot-lavoro] senza esito:', repr(ex)[:200])
    if M: L += ['', '🤝 Incontri senza esito (%d): tocca e dimmi com’è andata' % len(M)] + ['• %s, %s' % (_nome(i), 'oggi' if g == b else _it(g)[:5]) for i, g in M[:6]]
    C = [x for x in esiti_di(b) if x['chat'] != str(chat)]
    if C: L += ['', '👥 Dai collaboratori (%d)' % len(C)] + ['• %s · %s: %s' % (x['chi'], _nome(x['ipa']), re.sub(r'^\W+', '', x['esito']).split(',')[0]) for x in C[:15]]
    _manda(chat, '\n'.join(L), [[_tasto('🤝 ' + _nome(i), 'V', i)] for i, _ in M[:6]] + ([[_tasto('✔️ Segna fatte', 'f'), _tasto('✅ Esito', 'm', 0, 'e')]] if og else [[_tasto('✅ Esito di un Comune', 'm', 0, 'e')]]))


# ---------------------------------------------------------------- messaggi e pulsanti in arrivo
def in_attesa(chat, testo):
    """risposta a una domanda del bot (nota, correzione, nome del Comune); True se il messaggio è stato usato"""
    x = _ATTESA.get(str(chat))
    if not x: return False
    if time.time() - x[2] > MINUTI_ATTESA * 60 or testo.startswith('/'): _ATTESA.pop(str(chat), None); return False
    if re.fullmatch(r'\s*(sched[ae]|modello|modulo|annulla|esci)\s*', testo, re.I): _ATTESA.pop(str(chat), None); return False
    tipo, dato, _ = x; import diario_realized as DR
    if tipo in ('comune', 'conf', 'carica'):
        t = DR.trova_comuni(testo) or DR.trova_comuni('comune di ' + testo)
        if not t: _manda(chat, 'Non trovo «%s». Riscrivi il nome del Comune, oppure /annulla.' % testo[:60]); return True
        _ATTESA.pop(str(chat), None)
        if tipo != 'comune': S._confronto_tg(chat, t[0]['nome'], None, nuovo=tipo == 'carica'); return True
        if len(t) == 1: _scelto(chat, dato, t[0]['ipa']); return True
        _manda(chat, 'Quale?', [[_tasto(_nome(c['ipa']), 'K', dato[1:], c['ipa']) if dato[0] == 'd' else _tasto(_nome(c['ipa']), dato, c['ipa'])] for c in t[:8]]); return True
    _ATTESA.pop(str(chat), None)
    if tipo == 'nota': _nota(chat, dato, testo); return True
    if tipo == 'correggi':
        b = stato()['bozze'].get(dato)
        if not b: _manda(chat, 'Bozza scaduta: rimandami il messaggio.'); return True
        racconto(chat, b['testo'] + '\nCORREZIONE: ' + testo, dato, b['ipa']); return True
    return False


def _scelto(chat, scopo, ipa, msg=None):
    if scopo[0] == 'e': return esiti(chat, ipa, msg)
    if scopo[0] == 'd':
        if not puo(chat, ipa): return _manda(chat, 'Questo Comune non è affidato a te.')
        b = stato()['bozze'].get(scopo[1:])
        if not b or b['chat'] != str(chat): return _manda(chat, 'Bozza scaduta: rimandami il messaggio.')
        cambia(lambda d: d['bozze'][scopo[1:]].update(ipa=ipa)); return proposta(chat, scopo[1:], msg)
    return scheda(chat, ipa, msg)


def testo(chat, t, m=None):
    """True se il messaggio è del menu o risponde a una domanda del bot; altrimenti va avanti come prima"""
    t = (t or '').strip(); admin = e_admin(chat); cmd, _, arg = t.partition(' '); az = TASTI.get(t) or COMANDI.get(cmd.lower().split('@')[0])
    if az:
        for x in (S._SK, S._MF, S._DR_ATTESA, _ATTESA): x.pop(str(chat), None)
        if az in ('altro', 'notifiche', 'pagine') and not admin: return False
        if az in ('esito', 'comuni') and arg.strip() and t not in TASTI:
            aspetta(chat, 'comune', 'e' if az == 'esito' else 'c'); return in_attesa(chat, arg.strip())
        if az == 'menu': menu(chat)
        elif az == 'oggi': oggi_tg(chat)
        elif az in ('comuni', 'esito'): elenco(chat, 'c' if az == 'comuni' else 'e')
        elif az == 'bollette': _manda(chat, '⚡ Bollette\nLe bollette non si mandano in chat: si caricano sul server da un link.', [[_tasto('📊 Vedi un confronto già fatto', 'B', 'conf')], [_tasto('📤 Carica bollette nuove', 'B', 'carica')]])
        elif az == 'cerca': _manda(chat, '🔎 Scrivi la domanda con il nome del Comune, per esempio «Capua è in Consip?». Per il PDF scrivi «scheda di Capua». Per norme e procedure: /brain e la domanda.')
        elif az == 'altro': _altro(chat)
        elif az == 'notifiche': _notifiche(chat)
        elif az == 'aiuto': aiuto(chat)
        elif az == 'scheda': S._sk_avvia(chat)
        elif az == 'pagine': pagine(chat)
        return True
    if in_attesa(chat, t): return True
    r = None if admin else re.match(r'^\s*(?:racconto|recap|visita|incontro|telefonata|nota)\b[\s:,.-]+(.{12,})$', t, re.I | re.S)      # collaboratori: il racconto scritto vale come il vocale
    if r: racconto(chat, t); return True
    return False


SOLO_ADMIN = {'a', 'w', 'N', 'R', 's', 'u', 'z', 'f', 'r', 'q'}


def tocco(chat, dati, cb):
    """pulsanti bl:… (la risposta a Telegram l'ha già data il server)"""
    p = dati.split(':')[1:]; az, v = p[0], p[1:] + [''] * 5; msg = (cb.get('message') or {}).get('message_id'); admin = e_admin(chat)
    if az in SOLO_ADMIN and not admin: return S._tg_testo(chat, S._UT_NEGATO)
    if az in ('c', 't', 'p', 'e', 'i', 'E', 'F', 'n', 's', 'u', 'V') and not _esiste(v[0]): return _manda(chat, 'Comune non trovato.')
    if az == 'x0': return
    if az == 'x': return _manda(chat, 'Ok, non ho registrato niente.', msg=msg)
    if az in ('m', 'M') and v[0].isdigit() and v[1][:1] in ('c', 'e', 'd') and v[1]: return elenco(chat, v[1], int(v[0]), msg if az == 'M' else None)
    if az == 'c': return scheda(chat, v[0])
    if az == 'K': return _scelto(chat, 'd' + v[0], v[1], msg)
    if az == 't': return chiama(chat, v[0])
    if az == 'p': return S._scheda_tg(chat, v[0])
    if az == 'S':                                                         # scheda dall'aiuto: regione › provincia › Comune, o il nome scritto
        for x in (S._MF, S._DR_ATTESA, _ATTESA): x.pop(str(chat), None)
        return S._sk_avvia(chat)
    if az in ('e', 'i'):                                                  # e = messaggio nuovo · i = «Indietro», sullo stesso messaggio
        if not puo(chat, v[0], admin): return _manda(chat, 'Questo Comune non è affidato a te: l’esito lo registra chi lo segue.')
        b = stato()['bozze'].get(v[1]) if v[1] else None
        if b and not b.get('gia'): return proposta(chat, v[1], msg)
        return esiti(chat, v[0], msg if az == 'i' else None, v[1], (b or {}).get('tipo', ''))
    if az == 'E': return esito(chat, v[0], v[1], v[2], v[3], v[4], msg)
    if az == 'V': return esiti(chat, v[0], tipo='vis') if puo(chat, v[0], admin) else _manda(chat, 'Questo Comune non è affidato a te.')
    if az == 'U': return annulla(chat, v[0], msg)
    if az == 'F': return esito(chat, v[0], v[1], bid=v[2], msg=msg, sicuro=True)
    if az == 'n':
        if not puo(chat, v[0], admin): return _manda(chat, 'Questo Comune non è affidato a te.')
        aspetta(chat, 'nota', v[0]); return _manda(chat, '📝 Scrivi o detta la nota per %s. Per uscire: /annulla' % _nome(v[0]))
    if az == 'd': return _bozza_tocco(chat, v[0], v[1], msg)
    if az == 'B' and v[0] in ('conf', 'carica'): aspetta(chat, v[0]); return _manda(chat, 'Di quale Comune? Scrivi il nome.')
    if az == 'q': aspetta(chat, 'comune', v[0] or 'c'); return _manda(chat, 'Scrivi il nome del Comune.')
    if az == 's': return S._dr_comando(chat, '/diario ' + _nome(v[0]).split(' (')[0])
    if az == 'u': return _affida(chat, v[0], v[1] or None, msg if v[1] else None)
    if az == 'f': return _fatte(chat)
    if az == 'r': return S._dr_revisione(chat)
    if az == 'a':
        r = decidi(v[0], v[1] == 'si')
        if r.get('errore'): return _manda(chat, r['errore'], msg=msg)
        _manda(chat, ('✅ %s ora è nel bot come %s.' if v[1] == 'si' else '⛔ Richiesta di %s rifiutata.%.0s') % (r['nome'], 'amministratore' if r['ruolo'] == 'amministratore' else 'collaboratore'), msg=msg)
        if v[1] == 'si' and r['ruolo'] == 'utente': chi_e(chat, v[0])
        return
    if az == 'w':
        if not v[1]: return chi_e(chat, v[0])
        n = _nome_tg(v[0]) if v[1] == '+' else next((x for x in _colleghi() if _sigla(x) == v[1]), '')
        if not n or not (e_utente(v[0]) or e_admin(v[0])): return _manda(chat, 'Persona o nome non trovati: riapri /collaboratori.', msg=msg)
        if v[1] == '+' and n not in _colleghi(): S.scrivi_json(os.path.join(DATI, 'realized-colleghi.json'), {'elenco': _colleghi() + [n]})
        cambia(lambda d: d['persone'].update({str(v[0]): n})); q = len(affidati(v[0]))
        return _manda(chat, '✅ È %s. Comuni affidati: %d.%s' % (n, q, '' if q else '\nPer affidargliene uno: 🏛 Comuni › scegli il Comune › 👤 Affida a…'), msg=msg)
    if az == 'N' and v[0] in NOTIFICHE: cambia(lambda d: d['notifiche'].update({v[0]: not d['notifiche'].get(v[0])})); return _notifiche(chat, msg)
    if az == 'R' and v[0].isdigit() and int(v[0]) < len(REGIONI):
        r = REGIONI[int(v[0])]; on = regioni(); cambia(lambda d: d['notifiche'].update(regioni=[x for x in REGIONI if (x in on) != (x == r)])); return _regioni(chat, msg)
    if az == 'z':
        f = {'co': lambda: S._co_elenco(chat), 'no': lambda: _notifiche(chat), 're': lambda: _regioni(chat), 'fe': lambda: _fermi_tg(chat), 'rc': lambda: S._dr_comando(chat, '/recap'),
             'mo': lambda: S._mf_avvia(chat, ''), 'me': lambda: S._dr_comando(chat, '/mese'), 'ai': lambda: aiuto(chat)}.get(v[0])
        return f() if f else None
