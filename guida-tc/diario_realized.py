"""VinS Realized · DIARIO GIORNALIERO e ARCHIVIO DELLE ATTIVITÀ (v1.0.0, 21/11/2026).
Appunti (vocali o scritti) → trascrizione → intento (domanda o nota) → analisi con Nemotron (tipo, Comune, persone, azioni, eventi, dati nuovi, spostamenti)
→ salvataggio in dati/diario-realized.json → proposte che Vincenzo CONFERMA (azioni, eventi in calendario, dati nuovi del Comune).
Regole scelte da Vincenzo (21/11/2026): un solo bot per domande e appunti · ogni vocale è una nota salvo «chiedi/dimmi/chi…» · agenda 07:30 e recap 18:30 ·
calendario SEMPRE con conferma, in una sezione separata chiamata «Realized» · l'audio si cancella SEMPRE, resta la trascrizione · il recap della giornata ricostruisce
dove siamo stati, gli spostamenti e le call to action presso i Comuni e a venire.
Il modello per i testi è quello scelto: testi_realized.MODELLI (base super-vl 120B, secondo ultra 550B). Niente audio su disco."""
import json, os, re, math, time, datetime, uuid, urllib.request
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); FILE = os.path.join(DATI, 'diario-realized.json'); MAN = os.path.join(DATI, 'realized-manuali.json')
GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']; MESI_IT = ['', 'gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
TIPI = {'telefonata': 'Telefonata', 'incontro': 'Incontro', 'messaggio': 'Messaggio inviato', 'mail': 'Mail', 'spostamento': 'Spostamento', 'nota_comune': 'Nota sul Comune', 'azione': 'Azione / promemoria',
        'recap': 'Recap della giornata', 'idea_vins': 'Idea o bug di VinS', 'persona_evento': 'Persona o evento'}
ICONE = {'telefonata': '📞', 'incontro': '🤝', 'messaggio': '💬', 'mail': '✉️', 'spostamento': '🚗', 'nota_comune': '📝', 'azione': '📌', 'recap': '🗓', 'idea_vins': '💡', 'persona_evento': '👤', 'posizione': '📍'}
DOMANDA = re.compile(r'^\s*(chiedi|chiedimi|dimmi|dimmelo|chi |chi\'|quanto|quanti|quando|come |dove|qual[ei]? |cerca|mostra|mostrami|manda|mandami|invia|inviami|scheda|vicin|10 vicini|quali|cos[\'’a]|che cos|perch[eé]|spiegami|elenca|ricordami la norma)', re.I)

def _j(p, d):
    try: return json.load(open(p))
    except Exception: return d
def carica(): return _j(FILE, [])

# v2.35.0 — diario a prova di guasto. Prima: il file si riscriveva per intero, da più thread insieme (bot, dashboard, giri),
# e una nota salvata da un thread poteva sparire sotto la scrittura di un altro. Ora: un lucchetto per le scritture,
# scrittura su file temporaneo e poi scambio (mai un file a metà), le note presenti su disco e assenti dalla lista
# si rimettono (tranne quelle tolte apposta con scarta/correzione), e una copia per giorno in dati/diario-realized-copie/.
import threading
_LUCCHETTO = threading.RLock()
_RIMOSSI = set()            # id tolti apposta in questo processo (scarta, correzione): non vanno rimessi
COPIE = os.path.join(DATI, 'diario-realized-copie')

def _copia_del_giorno():
    """prima scrittura del giorno: copia del file com'era (le copie si aggiungono, non si cancellano)"""
    if not os.path.exists(FILE): return
    os.makedirs(COPIE, exist_ok=True)
    dest = os.path.join(COPIE, datetime.date.today().isoformat() + '.json')
    if not os.path.exists(dest):
        import shutil; shutil.copy2(FILE, dest)

def unisci(lista, su_disco, rimossi):
    """funzione pura: le note su disco che mancano nella lista (scritte da un altro thread nel frattempo) si rimettono, in ordine di ora"""
    ids = {x.get('id') for x in lista}
    persi = [x for x in su_disco if x.get('id') not in ids and x.get('id') not in rimossi]
    if not persi: return lista
    return sorted(lista + persi, key=lambda x: x.get('ts') or '')

def salva(lista):
    with _LUCCHETTO:
        try: _copia_del_giorno()
        except Exception as e: print('[diario] copia del giorno non riuscita:', e)
        tutto = unisci(list(lista), carica(), _RIMOSSI)
        tmp = FILE + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(tutto, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, FILE)
def ora_it(): return datetime.datetime.now()

# ------------------------------------------------------------- Comuni
_CC = {'m': 0, 'v': []}
def _comuni():
    p = os.path.join(DATI, 'rubrica-comuni.json'); m = os.path.getmtime(p)
    if _CC['m'] != m:
        R = json.load(open(p))['comuni']; G = _j(os.path.join(DATI, 'geo-comuni.json'), {})
        _CC['v'] = [{'ipa': c['ipa'], 'nome': c['nome'], 'prov': c['provincia'], 'regione': c.get('regione') or 'Campania', 'lat': ((G.get(c['ipa']) or {}).get('municipio') or {}).get('lat'), 'lng': ((G.get(c['ipa']) or {}).get('municipio') or {}).get('lng'), 'id': c['id']} for c in R]; _CC['m'] = m
    return _CC['v']
def _n(t):
    import unicodedata
    t = unicodedata.normalize('NFD', (t or '').lower().replace('’', ' ').replace("'", ' ')); t = ''.join(ch for ch in t if unicodedata.category(ch) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', t)).strip()
# nomi di Comune che sono anche parole italiane comuni (es. «albi pretori», «noci» di noce, «un ponte»):
# da soli non bastano a riconoscere il Comune, serve un contesto esplicito («comune di albi», sigla provincia tra parentesi)
_FALSI_POSITIVI = {'albi', 'noci', 'ponte'}
def trova_comuni(testo):
    t = ' ' + _n(testo) + ' '; out = []
    for c in sorted(_comuni(), key=lambda c: -len(c['nome'])):
        k = ' ' + _n(c['nome']) + ' '
        if len(k.strip()) >= 4 and k in t:
            # _n() toglie la punteggiatura: le parentesi della sigla provincia («Albi (CZ)») spariscono, resta solo il token
            if _n(c['nome']) in _FALSI_POSITIVI and not re.search(r'comune di ' + re.escape(_n(c['nome'])) + r'\b|\b' + re.escape(_n(c['nome'])) + r' ' + re.escape(c['prov'].lower()) + r'\b', t):
                continue
            out.append(c); t = t.replace(k, ' ')
    return out
def comune_da_nome(nome):
    k = _n(nome); r = [c for c in _comuni() if _n(c['nome']) == k]
    return r[0] if r else None
def km(a, b):
    if not (a.get('lat') and b.get('lat')): return None
    r = math.radians; dl = r(b['lat'] - a['lat']); dg = r(b['lng'] - a['lng'])
    return round(2 * 6371 * math.asin(math.sqrt(math.sin(dl / 2) ** 2 + math.cos(r(a['lat'])) * math.cos(r(b['lat'])) * math.sin(dg / 2) ** 2)) * 1.3)      # strada ≈ 1,3 × linea d'aria
def comune_piu_vicino(lat, lng, entro_km=3):
    best = None
    for c in _comuni():
        if not c['lat']: continue
        d = km({'lat': lat, 'lng': lng}, c) / 1.3
        if best is None or d < best[0]: best = (d, c)
    return best[1] if best and best[0] <= entro_km else None

# ------------------------------------------------------------- intento e analisi
VERBI_DOMANDA = re.compile(r'^\s*(leggi|controlla|guarda|trova|cerca|vedi|fammi sapere|facci sapere|fammi vedere|mostra|elenca|dimmi|sapere|ricordami la norma|e se|che|quale|quali|qual è|cos[\'’a]|chi|come|dove|quando|quanto|quanti|perch[eé]|esiste|c\'è|ci sono|è|sono|ha|hanno)\b', re.I)
SEGNALI_DATO = re.compile(r'\b(consip|convenzion\w*|spende|spesa|spese|rup|responsabile|tecnico|ragioneria|fornitore|scadenza|telefono|numero|centralino|mail|pec|punteggio|abitanti|sindaco|commissari\w*|qualificat\w*|cig|contratt\w*|bolletta|bollette|pod|siope|anac)\b', re.I)
SEGNALI_NOTA = re.compile(r'\b(ho|abbiamo|ero|sono stato|siamo stati|devo|dobbiamo|dovrei|da fare|ricordarmi|ricorda(?:mi|re)? di|richiamare|chiamare|mandare|inviare|preparare|fissare|appuntamento|incontro|domani|dopodomani|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|oggi)\b', re.I)

def _classifica_llm(testo):
    """ripiego per i casi ambigui: domanda | nota | comando (risposta del modello, mai oltre 3 secondi di attesa utile)"""
    try:
        import testi_realized as TR
        p = ('Classifica il messaggio di Vincenzo (tecnico commerciale che lavora con i Comuni). Rispondi con UNA sola parola: «domanda» se chiede un’informazione che si trova nei dati dei Comuni '
             '(esempio: «Mondragone è in Consip?»), «nota» se racconta qualcosa che ha fatto o deve fare (esempio: «ho chiamato il tecnico, richiamare giovedì»).\n\nMessaggio: «' + testo + '»')
        t, err = TR._chiama(TR.MODELLI[0], p, 'Rispondi solo con la parola richiesta.', 12)
        t = (t or '').lower()
        if 'domanda' in t: return 'domanda'
        if 'nota' in t: return 'nota'
    except Exception: pass
    return 'ambiguo'

def intento(testo):
    """comando | saluto | nota | domanda | ambiguo (il bot chiede con i bottoni)"""
    t = (testo or '').strip()
    if t.startswith('/'): return 'comando'
    if re.fullmatch(r'(ciao|salve|buongiorno|buonasera|buonanotte|grazie|ok|okay|test|prova|hey|ehi|👍)\W*', t, re.I) or len(t) < 3: return 'saluto'
    if t.startswith('?'): return 'domanda'                                                  # prefisso esplicito
    if re.match(r'^\s*(nota|appunto|promemoria|recap)\b', t, re.I): return 'nota'          # prefisso esplicito
    if DOMANDA.match(t) or t.endswith('?'): return 'domanda'
    if re.match(r'^\s*a che punto\b', t, re.I): return 'domanda'                          # v2.68.0: «a che punto siamo con Volla»
    if re.search(r"\b(ricorda(ti|lo)?|d['’ ]?ora in (poi|avanti)|per la prossima volta|formatta|formattare|csv)\b", t, re.I): return 'domanda'   # 26/11/2026: preferenze e formati → agente
    if re.match(r'^\s*(elenc[oa]|lista|crea(mi|re)?|creiamo|prepara(mi)?|esporta|estrai|fammi|mandami|inviami|mostrami|trova(mi)?|cerca|quant[ie]|qual[ie]|scheda|excel|xlsx|pdf)\b', t, re.I) or re.search(r'\b(xlsx|excel|elenco|lista)\b', t, re.I): return 'domanda'   # 26/11/2026: richieste di elenchi/file
    dom = bool(VERBI_DOMANDA.match(t)) or (bool(SEGNALI_DATO.search(t)) and len(t.split()) <= 12)
    nota = bool(SEGNALI_NOTA.search(t)) or len(t.split()) > 25
    if nota and not dom: return 'nota'
    if dom and not nota: return 'domanda'
    return _classifica_llm(t)

def dizionario(ultimo=None, giorni=30):
    """v2.35.0 — nomi per la trascrizione: ultimo Comune, Comuni e persone delle note degli ultimi giorni (solo dal diario sul server)"""
    lim = (datetime.date.today() - datetime.timedelta(days=giorni)).isoformat(); comuni, persone = [], []
    if ultimo: comuni.append(str(ultimo))
    for r in reversed(carica()):
        if (r.get('data') or '') < lim: continue
        for i in r.get('comuni') or []:
            n = nome_comune(i).split(' (')[0]
            if n not in comuni: comuni.append(n)
        for p in r.get('persone') or []:
            n = (p.get('nome') or '').strip()
            if n and n not in persone: persone.append(n)
    return ', '.join(comuni[:30] + persone[:30])

def _calendario_prossimi(g=16):
    o = datetime.date.today(); return '; '.join(f'{GIORNI[(o + datetime.timedelta(days=i)).weekday()]} {(o + datetime.timedelta(days=i)).isoformat()}' for i in range(g))

def _estrai_json(t):
    m = re.search(r'\{.*\}', t or '', re.S)
    if not m: return None
    s = re.sub(r',\s*([}\]])', r'\1', m.group(0))
    try: return json.loads(s)
    except Exception: return None

def analizza(testo, comuni_trovati, ultimo=None):
    import testi_realized as TR
    oggi = datetime.date.today()
    sist = ('Sei l’assistente di Vincenzo, tecnico commerciale di Realized (energia per i Comuni). Trasformi un suo appunto in dati strutturati. Rispondi SOLO con un oggetto JSON valido, senza altro testo. '
            'Non inventare nulla: se un’informazione non è nel testo, lascia il campo vuoto. Scrivi in italiano.')
    prompt = (f'Oggi è {GIORNI[oggi.weekday()]} {oggi.isoformat()}. Prossimi giorni: {_calendario_prossimi()}.\nComuni riconosciuti nel testo: {", ".join(c["nome"] for c in comuni_trovati) or "nessuno"}. Ultimo Comune in contesto: {ultimo or "nessuno"}.\n\n'
              f'APPUNTO:\n«{testo}»\n\nJSON richiesto: {{"tipo": "telefonata|incontro|messaggio|mail|spostamento|nota_comune|azione|recap|idea_vins|persona_evento", "comuni": ["nome Comune"], "persone": [{{"nome": "", "ruolo": "", "comune": ""}}], '
              '"riassunto": "max 40 parole", "fatti": [{"testo": "cosa è stato fatto o è successo (passato)", "comune": ""}], "azioni": [{"testo": "cosa fare", "tipo": "da_fare|call_to_action", "dove": "ufficio|telefonata|sul_campo|online|altro", "scadenza": "YYYY-MM-DD, oppure vuoto se Vincenzo non l\u2019ha detta (= da destinarsi)", "priorita": "alta|normale|bassa (alta solo se dice urgente/importante)", "comune": ""}], "eventi": [{"titolo": "", "data": "YYYY-MM-DD", "ora": "HH:MM o vuoto", "durata_min": 60, "luogo": "", "comune": ""}], "dati_nuovi": [{"comune": "", "campo": "centralino|referente|telefono|mail|orari|altro", "valore": ""}], "spostamenti": [{"da": "", "a": ""}]}. '
              'Aggiungi la chiave "note_generiche": [{"testo": ""}] per idee e appunti che non sono né fatti né azioni né legati a un Comune. Se l’appunto contiene più azioni, separale. '
              'Regole: «fatti» = ciò che Vincenzo ha già fatto o che è accaduto; «da_fare» = compito suo; «call_to_action» = qualcosa da chiedere, sollecitare o richiamare a una persona/ufficio; dove: ufficio (lavoro al computer o in sede), telefonata, sul_campo (spostamento presso un Comune), online (mail, messaggi, portali). Se nel testo c’è «CORREZIONE:» applicala e sostituisci ciò che contraddice. Le date relative (domani, giovedì, tra due giorni) vanno risolte con il calendario dato; un impegno con data e ora è un evento; un «da fare» senza ora è un’azione; i numeri di telefono vanno in dati_nuovi solo se detti chiaramente.')
    ultimo_err = ''
    for m in TR.MODELLI:
        try: t, err = TR._chiama(m, prompt, sist, 900 if len(testo) < 1500 else 3000)     # v2.35.0: vocale lungo = più azioni, il JSON non deve troncarsi
        except Exception as ex: t, err = '', str(ex)[:80]
        a = _estrai_json(t)
        if a and isinstance(a, dict): a['_modello'] = m; return a, ''
        ultimo_err = err or 'risposta non in JSON'
    return None, ultimo_err

def _pulisci(a, testo, comuni_trovati, ultimo):
    oggi = datetime.date.today().isoformat(); ok = lambda d: bool(re.fullmatch(r'\d{4}-\d\d-\d\d', d or ''))
    tipo = a.get('tipo') if a.get('tipo') in TIPI else 'nota_comune'
    ipa = [c['ipa'] for c in comuni_trovati]
    for n in a.get('comuni') or []:
        c = comune_da_nome(n)
        if c and c['ipa'] not in ipa: ipa.append(c['ipa'])
    if not ipa and ultimo:
        c = comune_da_nome(ultimo)
        if c: ipa = [c['ipa']]
    def com(n):
        c = comune_da_nome(n or '') if n else None
        return c['ipa'] if c else (ipa[0] if len(ipa) == 1 else '')
    DOVE = ('ufficio', 'telefonata', 'sul_campo', 'online', 'altro')
    ft = [{'testo': (x.get('testo') or '')[:200], 'comune': com(x.get('comune'))} for x in (a.get('fatti') or []) if isinstance(x, dict) and (x.get('testo') or '').strip()]
    az = [{'id': uuid.uuid4().hex[:6], 'tipo': 'call_to_action' if x.get('tipo') == 'call_to_action' else 'da_fare', 'dove': x.get('dove') if x.get('dove') in DOVE else 'altro', 'testo': (x.get('testo') or '')[:200], 'scadenza': x.get('scadenza') if ok(x.get('scadenza')) and x['scadenza'] >= oggi else '', 'priorita': x.get('priorita') if x.get('priorita') in ('alta', 'bassa') else 'normale', 'creata': oggi, 'comune': com(x.get('comune')), 'stato': 'proposta'} for x in (a.get('azioni') or []) if (x.get('testo') or '').strip()]
    az = [x for x in az if not _simile(x['testo'], testo)]                 # una domanda ripetuta non diventa un’azione
    ev = [{'id': uuid.uuid4().hex[:6], 'titolo': (x.get('titolo') or '')[:120], 'data': x['data'], 'ora': x.get('ora') if re.fullmatch(r'\d\d:\d\d', x.get('ora') or '') else '', 'durata_min': int(x.get('durata_min') or 60) if str(x.get('durata_min') or '60').isdigit() else 60,
           'luogo': (x.get('luogo') or '')[:120], 'comune': com(x.get('comune')), 'stato': 'proposto'} for x in (a.get('eventi') or []) if ok(x.get('data')) and (x.get('titolo') or '').strip() and x['data'] >= oggi]
    dn = [{'id': uuid.uuid4().hex[:6], 'comune': com(x.get('comune')), 'campo': x.get('campo') or 'altro', 'valore': (x.get('valore') or '')[:200], 'stato': 'proposto'} for x in (a.get('dati_nuovi') or []) if (x.get('valore') or '').strip()]
    sp = [{'da': (x.get('da') or '')[:60], 'a': (x.get('a') or '')[:60]} for x in (a.get('spostamenti') or []) if x.get('a')]
    return {'tipo': tipo, 'comuni': ipa, 'persone': [p for p in (a.get('persone') or []) if isinstance(p, dict) and p.get('nome')][:6], 'riassunto': (a.get('riassunto') or testo)[:400], 'fatti': ft, 'generiche': [{'id': uuid.uuid4().hex[:6], 'testo': (g.get('testo') or '')[:300]} for g in (a.get('note_generiche') or []) if isinstance(g, dict) and (g.get('testo') or '').strip()][:6], 'azioni': az, 'eventi': ev, 'dati_nuovi': dn, 'spostamenti': sp, 'modello': a.get('_modello', '')}

def elabora_nota(testo, chat='', fonte='telegram', ultimo_comune=None, quando=None, audio=None):
    """crea e salva la nota; restituisce il record (stato da_confermare)"""
    q = quando or ora_it(); trovati = trova_comuni(testo)
    a, err = analizza(testo, trovati, ultimo_comune)
    rec = {'id': uuid.uuid4().hex[:8], 'ts': q.isoformat(timespec='seconds'), 'data': q.date().isoformat(), 'ora': q.strftime('%H:%M'), 'fonte': fonte, 'chat': str(chat), 'testo': testo, 'audio': (audio or 'cancellato') if 'voce' in fonte else '', 'stato': 'da_confermare'}
    if a: rec.update(_pulisci(a, testo, trovati, ultimo_comune))
    else: rec.update({'tipo': 'nota_comune', 'comuni': [c['ipa'] for c in trovati], 'persone': [], 'riassunto': testo[:300], 'azioni': [], 'eventi': [], 'dati_nuovi': [], 'spostamenti': [], 'modello': '', 'errore': err})
    with _LUCCHETTO: L = carica(); L.append(rec); salva(L)
    return rec

def registra_attivita(tipo, comuni, riassunto, fonte='vins', extra=None, quando=None):
    """attività automatiche (messaggi WhatsApp inviati da VinS, aggiornamenti, giri…): già confermate"""
    q = quando or ora_it(); rec = {'id': uuid.uuid4().hex[:8], 'ts': q.isoformat(timespec='seconds'), 'data': q.date().isoformat(), 'ora': q.strftime('%H:%M'), 'fonte': fonte, 'tipo': tipo, 'comuni': comuni, 'persone': [], 'riassunto': riassunto,
                                  'azioni': [], 'eventi': [], 'dati_nuovi': [], 'spostamenti': [], 'stato': 'confermata', 'testo': '', **(extra or {})}
    with _LUCCHETTO: L = carica(); L.append(rec); salva(L)
    return rec

def registra_posizione(lat, lng, chat='', quando=None):
    q = quando or ora_it(); c = comune_piu_vicino(lat, lng)
    rec = {'id': uuid.uuid4().hex[:8], 'ts': q.isoformat(timespec='seconds'), 'data': q.date().isoformat(), 'ora': q.strftime('%H:%M'), 'fonte': 'telegram-posizione', 'tipo': 'spostamento', 'comuni': [c['ipa']] if c else [], 'persone': [],
           'riassunto': f'Posizione inviata: {"vicino a " + c["nome"] + " (" + c["prov"] + ")" if c else "fuori dai Comuni noti"}', 'posizione': {'lat': lat, 'lng': lng}, 'azioni': [], 'eventi': [], 'dati_nuovi': [], 'spostamenti': [], 'stato': 'confermata', 'testo': ''}
    with _LUCCHETTO: L = carica(); L.append(rec); salva(L)
    return rec, c

# ------------------------------------------------------------- conferme
def trova(idn):
    L = carica(); r = next((x for x in L if x['id'] == idn), None); return L, r

def conferma(idn, azioni=None, eventi=None, dati=None, tutto=False):
    """conferma la nota e, per le voci scelte (o tutte), azioni, dati nuovi (scritti sul Comune con fonte e data) e attività nel diario del Comune"""
    L, r = trova(idn)
    if not r: return {'errore': 'Nota non trovata'}
    for x in r['azioni']:
        if tutto or (azioni and x['id'] in azioni): x['stato'] = 'confermata'
    for x in r['eventi']:
        if tutto or (eventi and x['id'] in eventi):
            if x['stato'] == 'proposto': x['stato'] = 'confermato'
    man = _j(MAN, {}); applicati = 0
    for x in r['dati_nuovi']:
        if x['stato'] == 'proposto' and (tutto or (dati and x['id'] in dati)) and x['comune']:
            c = next((k for k in _comuni() if k['ipa'] == x['comune']), None)
            if c: man.setdefault(x['comune'], {})[x['campo']] = {'valore': x['valore'], 'fonte': 'nota vocale · diario VinS', 'data': datetime.date.today().isoformat()}; x['stato'] = 'applicato'; applicati += 1
    if applicati: json.dump(man, open(MAN, 'w'), ensure_ascii=False, indent=1)
    r['stato'] = 'confermata'; salva(L)
    _pipeline(r)
    return {'ok': True, 'dati_applicati': applicati}

def _pipeline(r):
    """la nota confermata entra nel diario del Comune (cronostoria della scheda)"""
    p = os.path.join(DATI, 'realized-pipeline.json')
    with LUCCHETTO_PRATICHE: _pipeline_scrivi(p, r)

LUCCHETTO_PRATICHE = globals().get('LUCCHETTO_PRATICHE') or threading.RLock()      # il 9903 ci mette il suo (server._PRATICHE)
def _pipeline_scrivi(p, r):
    try: P = json.load(open(p, encoding='utf-8'))
    except FileNotFoundError: P = {}
    except ValueError: raise RuntimeError('l’archivio delle pratiche è rovinato: la nota è salva nel Diario, ma recupera il file dal backup')
    mod = False
    for i in r.get('comuni', []):
        idc = 'pr-ipa-' + i; ent = P.setdefault(idc, {'fase': 'da_contattare', 'persone': [], 'note': '', 'prossima': '', 'attivita': []})
        if any(a.get('idNota') == r['id'] for a in ent.get('attivita', [])): continue
        ent.setdefault('attivita', []).append({'data': r['data'], 'ora': r['ora'], 'tipo': TIPI.get(r['tipo'], r['tipo']), 'esito': r['riassunto'][:160], 'chi': 'Vincenzo', 'fatto': True, 'idNota': r['id']}); mod = True
    if mod:                                  # v2.66.0: file temporaneo e scambio, mai un archivio a metà
        tmp = p + '.diario.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(P, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p)

def scarta(idn):
    L, r = trova(idn)
    if not r: return {'errore': 'Nota non trovata'}
    _RIMOSSI.add(idn); L = [x for x in L if x['id'] != idn]; salva(L); return {'ok': True}

def aggiorna_testo(idn, testo):
    """corregge il testo e rifà l'analisi (i vecchi elementi non confermati vengono sostituiti)"""
    L, r = trova(idn)
    if not r: return {'errore': 'Nota non trovata'}
    q = datetime.datetime.fromisoformat(r['ts']); _RIMOSSI.add(idn); L = [x for x in L if x['id'] != idn]; salva(L)
    n = elabora_nota(testo, r.get('chat', ''), r.get('fonte', 'manuale'), None, q); n['corretta'] = True
    L2 = carica(); [x.update(n) for x in L2 if x['id'] == n['id']]; salva(L2); return n

def imposta_stato(idn, tipo, voce_id, stato):
    L, r = trova(idn)
    if not r: return {'errore': 'Nota non trovata'}
    for x in r.get(tipo, []):
        if x['id'] == voce_id:
            x['stato'] = stato
            if stato in ('fatta', 'archiviata'): x['chiusa'] = datetime.date.today().isoformat()
    salva(L); return {'ok': True}

# ------------------------------------------------------------- viste: giornata, agenda, recap
def giornata(data):
    return sorted([x for x in carica() if x['data'] == data], key=lambda x: x['ora'])

def azioni_aperte(oggi=None):
    oggi = oggi or datetime.date.today().isoformat(); out = []
    for r in carica():
        for a in r.get('azioni', []):
            if a['stato'] in ('proposta', 'confermata'): out.append(dict(a, nota=r['id'], data_nota=r['data']))
    return dedupe(sorted(out, key=lambda a: (a['scadenza'] or '9999', a['data_nota'])))

def eventi_giorno(data):
    return sorted([dict(e, nota=r['id']) for r in carica() for e in r.get('eventi', []) if e['data'] == data and e['stato'] != 'scartato'], key=lambda e: e['ora'] or '99')

def nome_comune(ipa):
    c = next((k for k in _comuni() if k['ipa'] == ipa), None); return f'{c["nome"]} ({c["prov"]})' if c else ipa

def eta_giorni(a, oggi):
    try: return (datetime.date.fromisoformat(oggi) - datetime.date.fromisoformat(a.get('creata') or a['data_nota'])).days
    except Exception: return 0

def da_rivedere(oggi=None, dopo=7):
    """azioni da destinarsi aperte da almeno 7 giorni e non riviste negli ultimi 7: si chiede se spostarle, lasciarle o archiviarle"""
    oggi = oggi or datetime.date.today().isoformat(); out = []
    for a in azioni_aperte(oggi):
        if a['scadenza']: continue
        ult = a.get('rivista') or a.get('creata') or a['data_nota']
        try:
            if (datetime.date.fromisoformat(oggi) - datetime.date.fromisoformat(ult)).days >= dopo: out.append(a)
        except Exception: pass
    return out

def segna_rivista(idn, aid, data=None):
    L, r = trova(idn)
    if not r: return {'errore': 'Nota non trovata'}
    for x in r.get('azioni', []):
        if x['id'] == aid: x['rivista'] = data or datetime.date.today().isoformat(); x['da_destinarsi'] = True
    salva(L); return {'ok': True}

def agenda_mattina(data=None):
    d = data or datetime.date.today().isoformat(); o = datetime.date.fromisoformat(d)
    R = [f'☀️ Buongiorno! {GIORNI[o.weekday()].capitalize()} {o.day} {MESI_IT[o.month]}.']
    ev = eventi_giorno(d)
    R.append('📅 In agenda oggi:' if ev else '📅 Nessun impegno in agenda oggi.')
    for e in ev: R.append(f'  • {e["ora"] or "—"} {e["titolo"]}' + (f' · {nome_comune(e["comune"])}' if e['comune'] else '') + (f' · {e["luogo"]}' if e['luogo'] else ''))
    az = azioni_aperte(d); scad = [a for a in az if a['scadenza'] and a['scadenza'] < d]; oggi_ = [a for a in az if a['scadenza'] == d]; senza = [a for a in az if not a['scadenza']]
    DV = {'ufficio': '🏢 In ufficio', 'telefonata': '📞 Telefonate (9:00–12:30)', 'sul_campo': '🚗 Sul campo', 'online': '💻 Online / mail', 'altro': '🗒 Altro'}
    if scad:
        R.append('⚠️ Scadute:')
        for a in scad[:6]: R.append(f'  • {a["testo"]}' + (f' · {nome_comune(a["comune"])}' if a['comune'] else '') + f' (era entro {a["scadenza"][8:]}/{a["scadenza"][5:7]})')
    oggi_ = [a for a in az if a['scadenza'] == d]; futuro = [a for a in az if a['scadenza'] and a['scadenza'] > d][:5]
    for k, tit in DV.items():
        L = [a for a in oggi_ if a.get('dove', 'altro') == k]
        if L:
            R.append(tit + ' — oggi:')
            for a in L[:6]: R.append(f'  • {"📣 " if a.get("tipo") == "call_to_action" else ""}{a["testo"]}' + (f' · {nome_comune(a["comune"])}' if a['comune'] else ''))
    if futuro:
        R.append('📆 Nei prossimi giorni:')
        for a in futuro: R.append(f'  • {a["testo"]} (entro {a["scadenza"][8:]}/{a["scadenza"][5:7]})')
    if senza:
        R.append(f'🔁 Ancora da fare, da destinarsi ({len(senza)}) — tornano ogni giorno finché non sono fatte:')
        for a in sorted(senza, key=lambda a: ({'alta': 0, 'normale': 1, 'bassa': 2}.get(a.get('priorita'), 1), a['data_nota']))[:12]:
            gg = eta_giorni(a, d)
            R.append(f'  • {"🔴 " if a.get("priorita") == "alta" else ""}{"📣 " if a.get("tipo") == "call_to_action" else ""}{a["testo"]}' + (f' · {nome_comune(a["comune"])}' if a['comune'] else '') + (f' · aperta da {gg} gg' if gg >= 1 else '') + (' ⏳' if gg >= 7 else ''))
        if len(senza) > 12: R.append(f'  …e altre {len(senza) - 12} nel Diario.')
    ieri = (o - datetime.timedelta(days=1)).isoformat(); n_ieri = [x for x in giornata(ieri) if x['tipo'] != 'spostamento']
    if n_ieri: R.append(f'📝 Ieri hai registrato {len(n_ieri)} appunti: apri il Diario per rileggerli (/oggi o VinS › Diario).')
    R.append('A fine giornata (ore 18:00) ti chiedo il recap. Per un appunto manda un vocale; per i Comuni vicini, la posizione. /aiuto per i comandi.')
    return '\n'.join(R)

def invito_sera(data=None):
    d = data or datetime.date.today().isoformat(); n = [x for x in giornata(d) if x['tipo'] != 'recap']
    return (f'🌙 Com’è andata oggi? Hai registrato {len(n)} appunti. Mandami un vocale di recap (o scrivi «recap …»): ricostruisco i Comuni toccati, gli spostamenti e le azioni per domani. Hai rettifiche o note sulle schede? Dì «rettifica Comune: …».'
            if n else '🌙 Com’è andata oggi? Non ho appunti: mandami un vocale di recap e li trasformo in attività e azioni.')

def fatti_recap(data):
    """dati strutturati della giornata per il recap: Comuni toccati, spostamenti, azioni presso i Comuni e a venire"""
    G = [x for x in giornata(data) if x['tipo'] != 'recap']; passi = []; visti = []
    for x in G:
        for i in x.get('comuni', []):
            if not visti or visti[-1] != i: visti.append(i)
    L = []; cm = {c['ipa']: c for c in _comuni()}
    for a, b in zip(visti, visti[1:]):
        k = km(cm.get(a, {}), cm.get(b, {})); passi.append((a, b, k))
    per_comune = {}
    for x in G:
        for i in (x.get('comuni') or ['']): per_comune.setdefault(i, []).append(x)
    oggi = data
    future = [e for r in carica() for e in r.get('eventi', []) if e['data'] > oggi and e['stato'] != 'scartato']
    azioni = [a for a in azioni_aperte(oggi)]
    return {'data': data, 'attivita': G, 'visti': visti, 'passi': passi, 'per_comune': per_comune, 'future': sorted(future, key=lambda e: (e['data'], e['ora'])), 'azioni': azioni}

def recap(data=None, usa_modello=True):
    d = data or datetime.date.today().isoformat(); F = fatti_recap(d); o = datetime.date.fromisoformat(d)
    L = [f'Giornata di {GIORNI[o.weekday()]} {o.day} {MESI_IT[o.month]} {o.year}.']
    if not F['attivita']: L.append('Nessuna attività registrata.')
    for i in F['visti']:
        parti = dedupe([{'testo': x['riassunto'][:110], 'comune': i, 'ora': x['ora']} for x in F['per_comune'].get(i, [])])
        L.append(f'{nome_comune(i)} (dalle {parti[0]["ora"]}): ' + '; '.join(y['testo'] for y in parti))
    if F['passi']: L.append('Spostamenti: ' + '; '.join(f'{nome_comune(a)} → {nome_comune(b)}' + (f' (circa {k} km)' if k else '') for a, b, k in F['passi']) + '.')
    pres = [a for a in F['azioni'] if a['comune']];
    if pres: L.append('Call to action presso i Comuni: ' + '; '.join(f'{nome_comune(a["comune"])}: {a["testo"]}' + (f' (entro {a["scadenza"][8:]}/{a["scadenza"][5:7]})' if a['scadenza'] else '') for a in pres[:8]) + '.')
    altre = [a for a in F['azioni'] if not a['comune']]
    if altre: L.append('Altre azioni: ' + '; '.join(a['testo'] for a in altre[:5]) + '.')
    if F['future']: L.append('A venire: ' + '; '.join(f'{e["data"][8:]}/{e["data"][5:7]} {e["ora"] or ""} {e["titolo"]}' + (f' · {nome_comune(e["comune"])}' if e['comune'] else '') for e in F['future'][:8]) + '.')
    base = '\n'.join(L); testo = base; modello = ''
    if usa_modello and F['attivita']:
        try:
            import testi_realized as TR
            prompt = ('Riscrivi in modo chiaro e scorrevole, in massimo 8 righe, senza elenchi con trattini né markdown, questo recap della giornata di lavoro di Vincenzo: dove è stato, cosa è successo, gli spostamenti, le call to action '
                      'presso i Comuni e gli impegni a venire. Usa SOLO i fatti dati, non inventare nulla, numeri in cifre.\n\nFATTI:\n' + base)
            for m in TR.MODELLI:
                t, err = TR._chiama(m, prompt, TR.SISTEMA, 800)
                if t and not TR.controlla(t, base): testo = t; modello = m; break
        except Exception: pass
    return {'data': d, 'testo': testo, 'schema': base, 'modello': modello, 'comuni': F['visti'], 'passi': [(a, b, k) for a, b, k in F['passi']], 'azioni': len(F['azioni']), 'future': len(F['future'])}


# ------------------------------------------------------------- scadenze, chiusure, fusione
def imposta_scadenza(idn, aid, data):
    L, r = trova(idn)
    if not r: return {'errore': 'Nota non trovata'}
    for x in r.get('azioni', []):
        if x['id'] == aid: x['scadenza'] = data
    salva(L); return {'ok': True}

def senza_scadenza(r): return [a for a in r.get('azioni', []) if not a.get('scadenza')]

def _parole(t): return {w for w in re.findall(r'[a-zàèéìòù]{4,}', (t or '').lower())} - {'della', 'dello', 'degli', 'delle', 'sono', 'stato', 'fatto', 'molto', 'anche', 'oggi', 'comune'}

def possibili_chiusure(r):
    """azioni aperte (di altre note) che sembrano già fatte secondo i «fatti» della nota r: si propongono, non si chiudono da sole"""
    fatti = [f['testo'] for f in r.get('fatti', [])] + [r.get('riassunto', '')]; pf = set().union(*[_parole(f) for f in fatti]); out = []
    for a in azioni_aperte():
        if a['nota'] == r['id']: continue
        if a['comune'] and r.get('comuni') and a['comune'] not in r['comuni']: continue
        if len(_parole(a['testo']) & pf) >= 2: out.append(a)
    return out[:4]

def _simile(a, b):
    import difflib; return difflib.SequenceMatcher(None, (a or '').lower(), (b or '').lower()).ratio() > 0.72

def dedupe(lista, chiave=lambda x: x['testo']):
    out = []
    for x in lista:
        if not any(_simile(chiave(x), chiave(y)) and x.get('comune') == y.get('comune') for y in out): out.append(x)
    return out


# ------------------------------------------------------------- archivio dei vocali (24/11/2026: si conservano 30 giorni sul Mac, poi si cancellano; la trascrizione resta)
AUDIO = os.path.join(DATI, 'note-vocali')
GIORNI_AUDIO = 30

def archivia_audio(dati, mime='audio/ogg'):
    """salva il vocale in note-vocali/AAAA-MM-GG/HHMMSS.ext e restituisce il percorso relativo a dati/"""
    q = ora_it(); ext = 'ogg' if 'ogg' in (mime or '') else (mime.split('/')[-1] if '/' in (mime or '') else 'ogg')
    cart = os.path.join(AUDIO, q.date().isoformat()); os.makedirs(cart, exist_ok=True)
    f = os.path.join(cart, q.strftime('%H%M%S') + '.' + re.sub(r'[^a-z0-9]', '', ext.lower())[:5]); open(f, 'wb').write(dati)
    return os.path.relpath(f, DATI)

def pulisci_audio(giorni=GIORNI_AUDIO):
    """cancella i vocali più vecchi di `giorni`; nelle note l'audio diventa «cancellato» (resta la trascrizione)"""
    if not os.path.isdir(AUDIO): return 0
    limite = datetime.date.today() - datetime.timedelta(days=giorni); n = 0; vecchi = set()
    for d in os.listdir(AUDIO):
        try: dd = datetime.date.fromisoformat(d)
        except ValueError: continue
        if dd < limite:
            import shutil; vecchi.add(d); n += len(os.listdir(os.path.join(AUDIO, d))); shutil.rmtree(os.path.join(AUDIO, d), ignore_errors=True)
    if vecchi:
        L = carica()
        for r in L:
            if str(r.get('audio', '')).startswith('note-vocali/') and r['audio'].split('/')[1] in vecchi: r['audio'] = 'cancellato'
        salva(L)
    return n
