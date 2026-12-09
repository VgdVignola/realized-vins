"""VgdV con la voce (v1.161.0, 04/10/2026).

Entrata: Whisper large-v3 su Groq (riserva: Gemini che ascolta l'audio).
Cervello: un modello con endpoint gratuito NVIDIA (riserve: Gemini, Groq Llama), via API.
Uscita: edge-tts (voci neurali Microsoft, senza chiave) oppure Gemini TTS.
Canali: bot Telegram privato (solo l'account abbinato) e VinS in ufficio (/api/voce-vgdv/chiedi).

Regola che non si tocca: VgdV legge e prepara. Non invia mai niente ai clienti:
il bot scrive solo a Vincenzo, le bozze si inviano da VinS con un tocco.

Il modulo non legge config.json da sé: riceve il server (S) che espone config(), llm_genera(), ecc.
"""
import asyncio, base64, datetime, json, os, random, re, subprocess, tempfile, threading, time, urllib.request, uuid

S = None   # modulo server, assegnato da server.py all'avvio

VOCI_EDGE = [{'id': 'it-IT-ElsaNeural', 'nome': 'Elsa (femminile, calda)'},
             {'id': 'it-IT-IsabellaNeural', 'nome': 'Isabella (femminile, brillante)'},
             {'id': 'it-IT-DiegoNeural', 'nome': 'Diego (maschile)'},
             {'id': 'it-IT-GiuseppeMultilingualNeural', 'nome': 'Giuseppe (maschile, multilingue)'}]
VOCI_GEMINI_FEMMINILI = ['Kore', 'Aoede', 'Leda', 'Callirrhoe', 'Despina', 'Erinome', 'Laomedeia', 'Pulcherrima', 'Achernar', 'Sulafat']

PREDEFINITO = {
    'cervello': {'provider': 'nvidia', 'modello': 'nvidia/nemotron-3.5-lightning-30b-a3b',
                 'riserve': [{'provider': 'gemini', 'modello': ''}, {'provider': 'groq', 'modello': 'llama-3.3-70b-versatile'}]},
    'ascolto': {'motore': 'groq', 'modello': 'whisper-large-v3'},
    'voce': {'motore': 'edge', 'edge': 'it-IT-ElsaNeural', 'gemini': 'Kore', 'velocita': 1.1, 'tono': 0, 'stile': 'calda e motivante'},
    'risposte': {'maxSecondi': 45, 'tono': 'incoraggiante', 'testoInsieme': True},
    'recap': {'durataMinuti': 2, 'sezioni': {'impegni': True, 'obiettivi': True, 'arretrati': True, 'comunicazioni': True,
                                              'bozze': True, 'ricorrenze': True, 'consiglio': True}},
    'letture': {'mail': True, 'whatsapp': True, 'giorni': 2, 'soloDaRispondere': False, 'maxMessaggi': 15},
    'telegram': {'attivo': False, 'chatId': '', 'risposteVocali': True,
                 'momenti': {'buongiorno': '07:30', 'meta': '12:30', 'chiusura': '18:00'}, 'momentiAttivi': True,
                 'giorni': [1, 2, 3, 4, 5]},
}
TONI = {'incoraggiante': 'Sei incoraggiante e positiva: riconosci i progressi e dai energia.',
        'diretto': 'Sei diretta ed esigente: vai al punto, chiedi impegno, niente giri di parole.',
        'sobrio': 'Sei sobria e calma: informi con chiarezza, senza enfasi.'}
STATO = {'proposte': {}, 'scritto': 0, 'luoghi': {}, 'attesa': {}, 'chiusura': {}, 'cta': {}, 'codice': '', 'ultimo': {}, 'storia': {}, 'errore': '', 'avviato': False, 'offset': 0}


# ------------------------------------------------------------------ profilo e chiavi
def _file():
    return os.path.join(S.DATI, 'voce-vgdv.json')


def _unisci(base, nuovo):
    out = dict(base)
    for k, v in (nuovo or {}).items():
        out[k] = _unisci(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def profilo():
    return _unisci(PREDEFINITO, S.leggi_json(_file(), {}))


def salva_profilo(d):
    p = _unisci(profilo(), d.get('profilo') or {})
    p['telegram']['chatId'] = profilo()['telegram']['chatId']        # l'abbinamento si fa solo dal bot
    S.scrivi_json(_file(), p)
    ch = d.get('chiavi') or {}
    if ch:
        c = S.config()
        for nome in ('groq', 'telegram'):
            v = (ch.get(nome) or '').strip()
            if v and '•' not in v:
                c.setdefault(nome, {})['chiave'] = v
        S.scrivi_json(S.CONFIG, c, privato=True)
    avvia()
    return {'ok': True}


def _chiave(nome):
    return (S.config().get(nome) or {}).get('chiave') or ''


def stato():
    p = profilo()
    if not p['telegram']['chatId'] and not STATO['codice']:
        STATO['codice'] = '%06d' % random.randint(0, 999999)
    c = S.config()
    return {'profilo': p, 'vociEdge': VOCI_EDGE, 'vociGemini': VOCI_GEMINI_FEMMINILI, 'toni': list(TONI),
            'modelli': [m for m in S.modelli_ammessi() if m['provider'] in ('nvidia', 'gemini', 'groq')],
            'chiavi': dict((k, bool((c.get(k) or {}).get('chiave'))) for k in ('gemini', 'nvidia', 'groq', 'telegram')),
            'chiaviMascherate': dict((k, S.maschera((c.get(k) or {}).get('chiave') or '')) for k in ('groq', 'telegram')),
            'telegram': {'collegato': bool(p['telegram']['chatId']), 'codice': STATO['codice'], 'errore': STATO['errore'],
                         'inAscolto': STATO['avviato'], 'ultimi': STATO['ultimo']}}


# ------------------------------------------------------------------ orecchie
def _multipart(campi, file_nome, file_dati, mime):
    conf = uuid.uuid4().hex
    corpo = b''
    for k, v in campi.items():
        corpo += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (conf, k, v)).encode()
    corpo += ('--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\nContent-Type: %s\r\n\r\n'
              % (conf, file_nome, mime)).encode() + file_dati + ('\r\n--%s--\r\n' % conf).encode()
    return corpo, 'multipart/form-data; boundary=' + conf


def trascrivi(audio, mime='audio/ogg', nome='voce.ogg'):
    p = profilo()['ascolto']
    errori = []
    if p['motore'] == 'groq' and _chiave('groq'):
        corpo, ct = _multipart({'model': p.get('modello') or 'whisper-large-v3', 'language': 'it', 'response_format': 'json'}, nome, audio, mime)
        req = urllib.request.Request('https://api.groq.com/openai/v1/audio/transcriptions', data=corpo, method='POST',
                                     headers={'Authorization': 'Bearer ' + _chiave('groq'), 'Content-Type': ct, 'User-Agent': 'VinS/1.0'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return {'testo': json.loads(r.read().decode()).get('text', '').strip(), 'motore': 'Whisper (Groq)'}
        except Exception as e:
            errori.append('Groq: %s' % (e.read().decode()[:200] if hasattr(e, 'read') else e))
    r = S.llm_genera('gemini', '', 'Trascrivi parola per parola questo messaggio vocale in italiano. Rispondi solo con il testo.',
                     temperatura=0, max_token=800, immagini=[{'tipo': mime.split(';')[0], 'dati': base64.b64encode(audio).decode()}])
    if r.get('testo'):
        return {'testo': r['testo'].strip(), 'motore': 'Gemini'}
    errori.append('Gemini: %s' % r.get('errore'))
    return {'errore': 'Non riesco a trascrivere: ' + '; '.join(errori)}


# ------------------------------------------------------------------ bocca
def _pulisci_parlato(t):
    t = re.sub(r'[*_#`>|]+', '', t or '')
    t = re.sub(r'[\U0001F000-\U0001FFFF☀-➿]', '', t)
    return re.sub(r'\n{2,}', '\n', t).strip()


def parla(testo, formato='mp3'):
    """-> {'audio': bytes, 'mime'} ; formato 'ogg' per i vocali di Telegram"""
    v = profilo()['voce']
    testo = _pulisci_parlato(testo)[:5000]
    if not testo:
        return {'errore': 'Testo vuoto'}
    vel = float(v.get('velocita') or 1)
    if vel > 4:                       # vecchio formato in percentuale (+10 = 1,1×)
        vel = 1 + vel / 100.0
    vel = max(0.5, min(3.5, vel))     # v1.162.0: fino a 3,5×, accelerato con ffmpeg (atempo) senza cambiare il timbro
    out = None
    if v['motore'] == 'gemini':
        r = S.genera_voce_gemini(testo, v.get('gemini') or 'Kore', v.get('stile') or '')
        if r.get('audio'):
            out = (base64.b64decode(r['audio']), 'wav')
    if out is None:
        try:
            import edge_tts
            f = tempfile.NamedTemporaryFile(suffix='.mp3', delete=False).name
            ton = int(v.get('tono') or 0)

            async def _g():
                await edge_tts.Communicate(testo, v.get('edge') or 'it-IT-ElsaNeural', pitch='%+dHz' % ton).save(f)
            asyncio.run(_g())
            with open(f, 'rb') as fh:
                out = (fh.read(), 'mp3')
            os.remove(f)
        except Exception as e:
            return {'errore': 'Voce non disponibile: %s' % e}
    dati, est = out
    if formato == 'ogg' or est == 'wav' or abs(vel - 1) > 0.01:
        dest = 'ogg' if formato == 'ogg' else 'mp3'
        a = tempfile.NamedTemporaryFile(suffix='.' + est, delete=False).name
        b = a + '.' + dest
        with open(a, 'wb') as fh:
            fh.write(dati)
        cod = ['-c:a', 'libopus', '-b:a', '32k'] if dest == 'ogg' else ['-b:a', '64k']
        filtri, r = [], vel
        while r > 2.0:
            filtri.append('atempo=2.0'); r /= 2.0
        while r < 0.5:
            filtri.append('atempo=0.5'); r /= 0.5
        filtri.append('atempo=%.3f' % r)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', a, '-filter:a', ','.join(filtri)] + cod + [b], timeout=90)
        with open(b, 'rb') as fh:
            dati = fh.read()
        os.remove(a); os.remove(b)
        est = dest
    return {'audio': dati, 'mime': {'mp3': 'audio/mpeg', 'ogg': 'audio/ogg', 'wav': 'audio/wav'}[est]}


# ------------------------------------------------------------------ cosa sa (dati veri)
def _conversazioni(canale, giorni, solo_da_rispondere, massimo):
    limite = (datetime.datetime.now() - datetime.timedelta(days=giorni)).strftime('%Y-%m-%dT%H:%M:%S')
    righe = []
    for c in S._leggi_conversazioni():
        if c.get('ignorato') or (('email' if c.get('canale') == 'email' else 'whatsapp') != canale):
            continue
        msg = c.get('messaggi') or []
        if solo_da_rispondere and (not msg or msg[-1].get('da') == 'io'):
            continue
        chi = c.get('nomeContatto') or c.get('contatto') or 'sconosciuto'
        for m in msg:
            if (m.get('quando') or '')[:19] >= limite and m.get('da') != 'io':
                righe.append((m.get('quando') or '', '- %s · da %s%s: %s' % ((m.get('quando') or '')[:16].replace('T', ' '), chi,
                              (' · oggetto «%s»' % m['oggetto']) if m.get('oggetto') else '', re.sub(r'\s+', ' ', m.get('testo') or '')[:700])))
    righe.sort(reverse=True)
    nome = 'MAIL' if canale == 'email' else 'WHATSAPP'
    return '%s RICEVUTI negli ultimi %d giorni (%d, i più recenti per primi):\n%s' % (
        nome, giorni, len(righe), '\n'.join(r for _, r in righe[:massimo]) or '- nessuno')


def _sezione(nome):
    f = {'impegni': lambda: S._formatta_agenda_oggi_domani(0) + '\n\nDOMANI:\n' + S._formatta_agenda_oggi_domani(1),
         'obiettivi': S._formatta_obiettivi, 'arretrati': S._formatta_arretrati,
         'comunicazioni': lambda: S._formatta_comunicazioni(1), 'bozze': S._formatta_bozze_promemoria,
         'ricorrenze': lambda: S._formatta_ricorrenze(3), 'consiglio': S._formatta_sottoprodotti,
         'giornata': S._formatta_giornata}[nome]
    try:
        return f()
    except Exception as e:
        return '(%s non disponibile: %s)' % (nome, e)


def contesto(domanda, momento=''):
    p = profilo()
    d = (domanda or '').lower()
    ora = datetime.datetime.now()
    giorno = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica'][ora.weekday()]
    parti = ['OGGI È %s %s, ore %s.%s' % (giorno, ora.strftime('%d/%m/%Y'), ora.strftime('%H:%M'),
             ' Giorno non lavorativo: niente telefonate agli amministratori.' if ora.weekday() >= 5 else '')]
    if momento or re.search(r'recap|buongiorno|giornata|cosa (devo|c.è da) fare|programma', d):
        for k, on in p['recap']['sezioni'].items():
            if on:
                parti.append(_sezione(k))
    else:
        parti.append(_sezione('giornata'))
        parti.append(_sezione('impegni'))
    L = p['letture']
    if L['mail'] and re.search(r'mail|posta|pec', d):
        parti.append(_conversazioni('email', L['giorni'], L['soloDaRispondere'], L['maxMessaggi']))
    if L['whatsapp'] and re.search(r'whatsapp|wa\b|messagg|chat', d):
        parti.append(_conversazioni('whatsapp', L['giorni'], L['soloDaRispondere'], L['maxMessaggi']))
    if re.search(r'miglior|consigl|obiettiv|come sto|andamento|motiva', d) and not momento:
        parti += [_sezione('obiettivi'), _sezione('consiglio')]
    return '\n\n'.join(parti)


def _sistema(momento=''):
    p = profilo()
    sec = int(p['risposte']['maxSecondi'] or 45)
    parole = int((p['recap']['durataMinuti'] or 2) * 150) if momento else int(sec * 2.5)
    base = S.ISTRUZIONI_ASSISTENTE.split('=== MANSIONARIO ===')[0]
    return (base + '\n=== MODALITÀ VOCE ===\nSei la voce femminile di VgdV, segretaria particolare di Vincenzo. '
            'Le tue risposte vengono LETTE AD ALTA VOCE mentre guida o cammina: frasi brevi, parlate, niente elenchi '
            'puntati, tabelle, simboli, emoji o link. Numeri e orari detti per esteso in modo naturale ("alle tre del '
            'pomeriggio"). Al massimo circa %d parole. Chiudi con una domanda breve o il prossimo passo. %s\n'
            'Se chiede di leggere mail o messaggi: per ognuno di\' chi scrive, quando e la sostanza in una frase; '
            'poi chiedi se vuole che prepari una risposta. Le risposte sono SEMPRE bozze: non dire mai di aver inviato.\n'
            'NON puoi scrivere in agenda né salvare note da solo: non dire MAI «inserito», «salvato», «fatto». '
            'Gli appuntamenti e le note li registra VinS solo dopo che Vincenzo preme Conferma.\n'
            'Usa SOLO i dati qui sotto per impegni, numeri, nomi e messaggi; se un dato manca, dillo.' % (parole, TONI.get(p['risposte']['tono'], '')))


def rispondi(domanda, chi='vins', momento=''):
    p = profilo()
    storia = STATO['storia'].setdefault(chi, [])
    prompt = '%s\n\n=== DATI VERI DI VINS ===\n%s' % (domanda or ('Fammi il recap: %s' % momento), contesto(domanda, momento))
    catena = [p['cervello']] + list(p['cervello'].get('riserve') or [])
    errori = []
    for m in catena:
        r = S.llm_genera(m.get('provider'), m.get('modello') or '', prompt, _sistema(momento), 0.6, 1500, storia=storia[-8:])
        if r.get('testo'):
            testo = re.sub(r'<think>.*?</think>', '', r['testo'], flags=re.S).strip()
            storia += [{'ruolo': 'user', 'testo': domanda or momento}, {'ruolo': 'model', 'testo': testo}]
            del storia[:-16]
            return {'testo': testo, 'modello': '%s · %s' % (r.get('provider'), r.get('modello'))}
        errori.append('%s: %s' % (m.get('provider'), r.get('errore')))
    return {'errore': 'Nessun motore ha risposto (' + '; '.join(errori)[:400] + ')'}


# ------------------------------------------------------------------ azioni (v1.163.0): appuntamenti e note, sempre con conferma
AZIONE = re.compile(r'inseris|fiss|segn|mett|aggiung|appuntament|impegn|\bnota\b|annot|ricordam|promemoria|pranzo|cena|riunion|incontr.*(alle|ore)', re.I)
SISTEMA_AZIONE = """Estrai un'azione per l'agenda o per le note di un tecnico commerciale. Rispondi SOLO con un oggetto JSON, senza testo intorno:
{"azione": "impegno" | "nota_cliente" | "nota" | "nessuna",
 "titolo": "titolo breve dell'impegno (es. Pranzo con Eliseo Saggese)",
 "data": "AAAA-MM-GG", "ora": "HH:MM", "durata": minuti (predefinito 60 per pranzi e incontri, 30 per telefonate),
 "luogo": "", "cliente": "nome e cognome della persona o dello studio, se c'è",
 "testo": "il testo della nota, riscritto pulito, se è una nota",
 "persone": [{"nome": "altre persone da invitare citate nella frase", "copia": true se «in copia»}]}
- impegno: appuntamenti, incontri, pranzi, telefonate o attività da fare in un giorno/ora.
- nota_cliente: un'informazione da annotare su un cliente o amministratore preciso.
- nota: un appunto generico da conservare.
- nessuna: domande, richieste di lettura, recap, consigli, e le frasi che SPIEGANO come deve funzionare VinS o danno istruzioni
  generali (es. «inserire un appuntamento significa anche preparare un messaggio…»): non sono impegni.
Date relative («domani», «lunedì») calcolate da OGGI; se il giorno non è detto, è OGGI. Se l'ora manca lasciala vuota.
«dalla Mattonella», «presso lo studio», «in piazza Bovio» = luogo (con l'iniziale maiuscola sui nomi propri)."""


GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']


def _correggi_giorno(testo, data, oggi):
    """v1.175.0 — «martedì prossimo» deve cadere di martedì: se il modello sbaglia, vince il giorno scritto nella frase"""
    t = (testo or '').lower().replace('lunedi', 'lunedì').replace('martedi', 'martedì').replace('mercoledi', 'mercoledì') \
        .replace('giovedi', 'giovedì').replace('venerdi', 'venerdì')
    if re.search(r'dopodomani', t):
        return (oggi + datetime.timedelta(days=2)).isoformat()
    if re.search(r'\bdomani\b', t):
        return (oggi + datetime.timedelta(days=1)).isoformat()
    trovati = [i for i, n in enumerate(GIORNI) if re.search(r'\b' + n, t)]
    if len(trovati) != 1:
        return data
    w = trovati[0]
    try:
        g = datetime.date.fromisoformat(data)
        if g.weekday() == w and g > oggi:
            return data
    except ValueError:
        pass
    avanti = (w - oggi.weekday()) % 7 or 7
    if re.search(r'(settimana|la) prossima|prossima settimana', t) and avanti < 7 and oggi.weekday() < 5 and w > oggi.weekday():
        avanti += 7
    return (oggi + datetime.timedelta(days=avanti)).isoformat()


def _slot_tastiera(pid, a):
    """v1.175.0 — orari liberi sul giorno proposto e sul giorno lavorativo dopo, da scegliere con un tocco"""
    try:
        g = datetime.date.fromisoformat(a.get('data') or '')
    except ValueError:
        return None
    dur = int(a.get('durata') or 60)
    righe, d2, giri = [], g, 0
    for g1 in (g, None):
        if g1 is None:
            d2 = g + datetime.timedelta(days=1)
            while d2.weekday() > 4 and giri < 5:
                d2 += datetime.timedelta(days=1); giri += 1
            g1 = d2
        sl = S.slot_giorno(g1, dur, 6)
        if not sl:
            continue
        et = GIORNI[g1.weekday()][:3] + ' ' + g1.strftime('%d/%m')
        bt = [{'text': (et + ' · ' + h) if i == 0 else h, 'callback_data': 'ora:%s:%s:%s' % (pid, g1.strftime('%m%d'), h.replace(':', ''))}
              for i, h in enumerate(sl)]
        righe += [bt[i:i + 3] for i in range(0, len(bt), 3)]
    righe.append([{'text': '⏳ Senza ora', 'callback_data': 'ok:' + pid}, {'text': '❌ Annulla', 'callback_data': 'no:' + pid}])
    return righe


def estrai_azione(testo):
    if not AZIONE.search(testo or ''):
        return None
    ora = datetime.datetime.now()
    giorno = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica'][ora.weekday()]
    p = profilo()['cervello']
    for m in [p] + list(p.get('riserve') or []):
        cal = '; '.join('%s %s' % (GIORNI[(ora + datetime.timedelta(days=i)).weekday()], (ora + datetime.timedelta(days=i)).strftime('%Y-%m-%d')) for i in range(1, 15))
        r = S.llm_genera(m.get('provider'), m.get('modello') or '', 'OGGI è %s %s.\nProssimi giorni: %s.\nRichiesta: %s' % (giorno, ora.strftime('%Y-%m-%d'), cal, testo),
                         SISTEMA_AZIONE, 0, 400)
        if r.get('testo'):
            j = re.search(r'\{.*\}', r['testo'], re.S)
            try:
                a = json.loads(j.group(0)) if j else {}
            except ValueError:
                a = {}
            if a.get('azione') in ('impegno', 'nota_cliente', 'nota'):
                if a['azione'] == 'impegno':
                    a['data'] = _correggi_giorno(testo, a.get('data') or '', ora.date())
                pid = uuid.uuid4().hex[:8]
                STATO['proposte'][pid] = a
                return dict(a, id=pid)
            return None
    return None


def descrivi(a):
    if a['azione'] == 'impegno':
        try:
            g = datetime.datetime.strptime(a.get('data') or '', '%Y-%m-%d')
            quando = ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom'][g.weekday()] + ' ' + g.strftime('%d/%m')
        except ValueError:
            quando = 'data da indicare'
        return '📅 Nuovo impegno in agenda:\n%s\n%s%s · %s min%s' % (a.get('titolo') or '', quando, (' ore ' + a['ora']) if a.get('ora') else ' (senza ora)',
                                                                  a.get('durata') or 60, ('\n📍 ' + a['luogo']) if a.get('luogo') else '') + \
            (('\n👥 ' + ', '.join(p.get('nome', '') + (' (in copia)' if p.get('copia') else '') for p in a['persone'])) if a.get('persone') else '')
    if a['azione'] == 'nota_cliente':
        return '📝 Nota sul cliente %s:\n%s' % (a.get('cliente') or '?', a.get('testo') or '')
    return '🗒 Nota (va nel companybrain, da classificare):\n%s' % (a.get('testo') or '')


def avviso_foto(percorso, didascalia, pulsanti=None):
    """v1.178.0 — avviso con la scheda grafica (sendPhoto); se non riesce, solo testo"""
    p = profilo()['telegram']
    if not (p.get('attivo') and p.get('chatId') and _chiave('telegram')):
        return False
    try:
        with open(percorso, 'rb') as f:
            dati = f.read()
        corpo = {'chat_id': p['chatId'], 'caption': didascalia[:1000]}
        if pulsanti:
            corpo['reply_markup'] = json.dumps({'inline_keyboard': [[{'text': t, 'callback_data': d[:64]}] for t, d in pulsanti]})
        r = _tg('sendPhoto', corpo, file=('scheda.png', dati, 'image/png', 'photo'))
        if r.get('ok'):
            return True
    except Exception as e:
        print('[vgdv] scheda Telegram non inviata:', e)
    return avviso(didascalia, pulsanti)


def documento(percorso, didascalia=''):
    """v3.5 — manda un documento a Vincenzo su Telegram (sendDocument)"""
    p = profilo()['telegram']
    if not (p.get('attivo') and p.get('chatId') and _chiave('telegram')):
        return {'errore': 'Telegram non collegato'}
    try:
        with open(percorso, 'rb') as f:
            dati = f.read()
        import mimetypes as _m
        r = _tg('sendDocument', {'chat_id': p['chatId'], 'caption': (didascalia or '')[:1000]},
                file=(os.path.basename(percorso), dati, _m.guess_type(percorso)[0] or 'application/octet-stream', 'document'), timeout=120)
        return {'ok': True} if r.get('ok') else {'errore': str(r)[:200]}
    except Exception as e:
        return {'errore': str(e)}


def avviso(testo, pulsanti=None):
    """avviso a Vincenzo (urgente o no) con pulsanti «testo|dato»"""
    p = profilo()['telegram']
    if not (p.get('attivo') and p.get('chatId') and _chiave('telegram')):
        return False
    corpo = {'chat_id': p['chatId'], 'text': testo[:4000]}
    if pulsanti:
        corpo['reply_markup'] = {'inline_keyboard': [[{'text': t, 'callback_data': d[:64]}] for t, d in pulsanti]}
    _tg('sendMessage', corpo)
    return True


def trova_persone(testo):
    """«Gennaro in copia, geom. Rossi» -> partecipanti dalla rubrica e dai clienti"""
    import rubrica as R
    contatti = S.rubrica_leggi()['contatti']
    clienti = S.leggi_json(os.path.join(S.DATI, 'clienti.json'), [])
    out, non = [], []
    for pezzo in re.split(r',|\be\b|;|\n', testo or ''):
        copia = bool(re.search(r'in copia|\bcc\b|per conoscenza', pezzo, re.I))
        nome = re.sub(r'in copia|\bcc\b|per conoscenza|aggiungi|anche|invita', '', pezzo, flags=re.I).strip(' .:')
        if len(nome) < 3:
            continue
        pz = [x for x in re.split(r'\s+', nome.lower()) if len(x) > 2]
        trovato = None
        for c in clienti:
            t = ' '.join(str(c.get(k) or '') for k in ('nome', 'studio')).lower()
            if pz and all(x in t for x in pz):
                trovato = {'id': 'c' + str(c.get('id')), 'clienteId': c.get('id'), 'nome': c.get('nome', ''), 'telefono': R.numero(c.get('telefono') or ''),
                           'telefoni': c.get('telefoni') or [], 'email': c.get('email', ''), 'tono': c.get('tono', ''), 'origine': 'EA'}
                break
        if not trovato:
            for c in contatti:
                t = (R.nome_completo(c) + ' ' + (c.get('azienda') or '')).lower()
                if pz and all(x in t for x in pz):
                    trovato = {'id': 'r' + c['id'], 'nome': R.nome_completo(c), 'telefono': ((c.get('telefoni') or [{}])[0]).get('numero', ''),
                               'telefoni': c.get('telefoni') or [], 'email': (c.get('email') or [''])[0], 'origine': c.get('origine'),
                               'tono': 'tu' if c.get('origine') == 'VgdV' else ''}
                    break
        if trovato:
            trovato['modo'] = 'copia' if copia else 'partecipa'
            out.append(trovato)
        else:
            non.append(nome)
    return out, non


def _aggiungi_persone(vid, persone):
    with S._SYNC_LOCK:
        d = S._agenda_dati()
        v = next((x for x in d.get('voci', []) if x.get('id') == vid), None)
        if not v:
            return None
        gia = set(p.get('id') for p in v.get('partecipanti') or [])
        v.setdefault('partecipanti', []).extend(p for p in persone if p.get('id') not in gia)
        v.setdefault('ccVisibili', True)
        S._agenda_salva(d)
    STATO['scritto'] = time.time()
    return v


def _dopo_impegno(chat, v, a):
    """dopo la conferma di un impegno: scelta del luogo su Maps, poi «altre persone?» (e il consiglio del mansionario)"""
    if a.get('luogo'):
        try:
            r = S.cerca_luoghi(a['luogo'] + ('' if re.search(r'napoli|\(\w\w\)', a['luogo'], re.I) else ' Napoli'))
        except Exception as e:
            r = {'errore': str(e)}
        ris = (r.get('luoghi') or [])[:4]
        if ris:
            STATO['luoghi'][v['id']] = ris
            return _tg('sendMessage', {'chat_id': chat, 'text': '📍 Dove si trova «%s»? Scegli il luogo su Google Maps:' % a['luogo'],
                                       'reply_markup': {'inline_keyboard': [[{'text': (x['nome'] + ' · ' + x['indirizzo'])[:60], 'callback_data': 'lg:%s:%d' % (v['id'], i)}] for i, x in enumerate(ris)]
                                                        + [[{'text': '✏️ Nessuno di questi', 'callback_data': 'lg:%s:-1' % v['id']}]]}})
        _tg('sendMessage', {'chat_id': chat, 'text': '📍 Non trovo «%s» su Google Maps: aggiungilo dall’agenda in VinS.' % a['luogo']})
    _chiedi_persone(chat, v)


def _conferma_cta(chiave, pr):
    """conferma il prossimo passo: CTA registrata, recap al cliente tra i messaggi da inviare, impegno in agenda se c'è la data"""
    cli = next((c for c in S.leggi_json(os.path.join(S.DATI, 'clienti.json'), []) if c.get('id') == pr.get('clienteId')), {})
    imp_id = ''
    if pr.get('data') and re.match(r'^\d{4}-\d{2}-\d{2}$', pr['data']):
        imp_id = 'cta-' + uuid.uuid4().hex[:8]
        with S._SYNC_LOCK:
            d = S._agenda_dati()
            d.setdefault('voci', []).append({'id': imp_id, 't': pr.get('azione') or 'Prossimo passo', 'area': 'Commerciale', 'q': 1, 'tipo': 'una',
                                             'data': pr['data'], 'ora': pr.get('ora') or '', 'durata': 30, 'avviso': 30, 'clienteId': pr.get('clienteId') or None,
                                             'nota': 'Prossimo passo dall’incontro del %s (VgdV)' % chiave.split('|')[-1]})
            S._agenda_salva(d)
        STATO['scritto'] = time.time()
    S.conferma_cta({'chiave': chiave, 'gradino': pr.get('gradino'), 'azione': pr.get('azione'), 'data': pr.get('data'), 'ora': pr.get('ora'),
                    'messaggio': pr.get('messaggio'), 'impegnoId': imp_id, 'clienteId': pr.get('clienteId'), 'cliente': pr.get('cliente'),
                    'destinatario': S.recap_clienti.cellulare(cli) if cli else '', 'titolo': pr.get('titolo') or ''})
    return '✅ Incontro chiuso.%s Recap pronto in Comunicazioni.' % (' Prossimo passo in agenda il %s.' % pr['data'] if imp_id else ' Cliente da stimolare.')


def _chiedi_persone(chat, v):
    STATO['attesa'][chat] = {'vid': v['id'], 'quando': time.time()}
    extra = ''
    if re.search(r'sopralluog', v.get('t') or '', re.I):
        extra = '\n💡 Mansionario: al sopralluogo conviene invitare l’amministratore o un consigliere di peso. È il caso?'
    _tg('sendMessage', {'chat_id': chat, 'text': '👥 Vuoi aggiungere altre persone? Tocca un ⭐ preferito per metterlo in copia, oppure scrivi i nomi (es. «Gennaro in copia, geom. Rossi»).%s' % extra,
                        'reply_markup': {'inline_keyboard': _preferiti_tastiera(v['id']) + [[{'text': 'No, va bene così', 'callback_data': 'pers:no:' + v['id']}]]}})


def _preferiti_tastiera(vid):
    """v1.175.0 — i ⭐ preferiti della rubrica, un tocco = in copia"""
    import rubrica as R
    pref = [c for c in S.rubrica_leggi()['contatti'] if c.get('copiaPreferito')][:8]
    bt = [{'text': '⭐ ' + R.nome_completo(c)[:28] + ' (cc)', 'callback_data': ('pc:%s:%s' % (vid, c['id']))[:64]} for c in pref]
    return [bt[i:i + 2] for i in range(0, len(bt), 2)]


def _trova_cliente(nome):
    nome = (nome or '').strip().lower()
    if len(nome) < 3:
        return None
    clienti = S.leggi_json(os.path.join(S.DATI, 'clienti.json'), [])
    pezzi = [p for p in re.split(r'\s+', nome) if len(p) > 2]
    for c in clienti:
        t = ' '.join(str(c.get(k) or '') for k in ('nome', 'studio', 'cognome')).lower()
        if nome in t or (pezzi and all(p in t for p in pezzi)):
            return c
    return None


def applica(pid):
    a = STATO['proposte'].pop(pid, None)
    if not a:
        return {'errore': 'Proposta scaduta: ripeti la richiesta'}
    ora = datetime.datetime.now()
    if a['azione'] == 'impegno':
        if not re.match(r'\d{4}-\d{2}-\d{2}$', a.get('data') or ''):
            return {'errore': 'Manca la data: ripeti dicendo il giorno'}
        cli = _trova_cliente(a.get('cliente'))
        v = {'id': 'tg-' + uuid.uuid4().hex[:8], 't': a.get('titolo') or 'Impegno', 'area': 'Commerciale', 'q': 2, 'tipo': 'una',
             'data': a['data'], 'ora': a.get('ora') or '', 'durata': int(a.get('durata') or 60), 'avviso': 30,
             'nota': ' · '.join(x for x in (a.get('luogo'), a.get('testo') if a.get('testo') and a.get('testo') != a.get('titolo') else '',
                                            'inserito da VgdV (Telegram)') if x)}
        if cli:
            v['clienteId'] = cli.get('id')
            v['confermaDal'] = ora.isoformat(timespec='minutes')     # v1.166.0: parte la conferma al cliente
        pers, _ = trova_persone(', '.join(('%s in copia' % p.get('nome')) if p.get('copia') else p.get('nome', '') for p in a.get('persone') or []))
        if pers:
            v['partecipanti'], v['ccVisibili'] = pers, True
        with S._SYNC_LOCK:
            d = S._agenda_dati()
            d.setdefault('voci', []).append(v)
            S._agenda_salva(d)
        STATO['scritto'] = time.time()
        return {'ok': True, 'voce': v, 'azione': a,
                'testo': '✅ Fatto, è in agenda%s%s.' % (' e collegato a ' + cli.get('nome', '') if cli else '',
                                                       ' · conferma per il cliente pronta in Comunicazioni' if cli else '')
                         + ((' · partecipanti: ' + ', '.join(p['nome'] + (' (cc)' if p['modo'] == 'copia' else '') for p in pers)) if pers else '')}
    if a['azione'] == 'nota_cliente':
        f = os.path.join(S.DATI, 'clienti.json')
        with S._SYNC_LOCK:
            clienti = S.leggi_json(f, [])
            cli = _trova_cliente(a.get('cliente'))
            c = next((x for x in clienti if cli and x.get('id') == cli.get('id')), None)
            if c:
                c.setdefault('seguiti', []).append({'id': uuid.uuid4().hex[:12], 'creato': ora.isoformat(), 'data': ora.strftime('%Y-%m-%d'),
                                                    'ora': ora.strftime('%H:%M'), 'tipo': 'Nota', 'esito': '', 'argomenti': [],
                                                    'testo': (a.get('testo') or '') + ' (da VgdV, Telegram)', 'azioni': [],
                                                    'modificato': ora.isoformat()})
                S.scrivi_json(f, clienti)
        if c:
            STATO['scritto'] = time.time()
            return {'ok': True, 'testo': '✅ Nota salvata nel diario di %s.' % c.get('nome', '')}
        a['azione'] = 'nota'
        a['testo'] = 'Cliente: %s\n%s' % (a.get('cliente') or '?', a.get('testo') or '')
    cart = S.brain_ingresso()
    os.makedirs(cart, exist_ok=True)
    nome = '%s_NOT_vgdv-telegram_%s.md' % (ora.strftime('%Y-%m-%d'), ora.strftime('%H%M%S'))
    with open(os.path.join(cart, nome), 'w', encoding='utf-8') as fh:
        fh.write('---\ntitolo: Nota da VgdV (Telegram)\ndata: %s\nfonte: messaggio di Vincenzo a VgdV\n---\n\n%s\n' % (ora.strftime('%Y-%m-%d %H:%M'), a.get('testo') or ''))
    return {'ok': True, 'testo': '✅ Nota salvata nel companybrain (da classificare).'}


def chiedi(testo='', audio_b64='', mime='audio/webm', chi='vins', con_voce=True):
    """usato da VinS in ufficio: testo o audio -> risposta testo + audio mp3"""
    sentito = ''
    if audio_b64 and not testo:
        t = trascrivi(base64.b64decode(audio_b64), mime, 'voce.' + mime.split('/')[-1].split(';')[0])
        if t.get('errore'):
            return t
        testo = sentito = t['testo']
    az = estrai_azione(testo)
    if az:
        r = {'testo': descrivi(az) + '\n\nConfermi?', 'proposta': az, 'sentito': sentito}
        if con_voce:
            v = parla(descrivi(az) + '. Confermi?')
            if v.get('audio'):
                r.update(audio=base64.b64encode(v['audio']).decode(), mime=v['mime'])
        return r
    r = rispondi(testo, chi)
    if r.get('errore'):
        return r
    if con_voce:
        a = parla(r['testo'])
        if a.get('audio'):
            r['audio'] = base64.b64encode(a['audio']).decode()
            r['mime'] = a['mime']
    r['sentito'] = sentito
    return r


MOMENTI = {'buongiorno': 'il BUONGIORNO: cosa c\'è da fare oggi, gli obiettivi del giorno, cosa ci portiamo da ieri, gli impegni e i messaggi da preparare; chiudi con una frase che dia energia',
           'meta': 'il PUNTO DI METÀ GIORNATA: cosa è fatto e cosa manca, cosa fare nel pomeriggio, una spinta',
           'chiusura': 'la CHIUSURA DELLA GIORNATA: cosa è stato fatto, cosa slitta a domani, i recap da inviare, l\'anteprima di domani'}


def recap(momento='buongiorno', chi='vins'):
    return rispondi('Fammi %s.' % MOMENTI.get(momento, momento), chi, momento)


# ------------------------------------------------------------------ Telegram
def _tg(metodo, dati=None, file=None, timeout=70):
    url = 'https://api.telegram.org/bot%s/%s' % (_chiave('telegram'), metodo)
    if file:
        corpo, ct = _multipart(dict((k, str(v)) for k, v in (dati or {}).items()), file[0], file[1], file[2])
        corpo = corpo.replace(b'name="file"', ('name="%s"' % file[3]).encode(), 1)
        req = urllib.request.Request(url, data=corpo, method='POST', headers={'Content-Type': ct})
    else:
        req = urllib.request.Request(url, data=json.dumps(dati or {}).encode(), method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _invia(chat, testo, voce=True):
    p = profilo()
    if p['risposte'].get('testoInsieme', True) or not voce:
        _tg('sendMessage', {'chat_id': chat, 'text': re.sub(r'\*\*|__|`', '', testo)[:4000]})
    if voce and p['telegram'].get('risposteVocali', True):
        a = parla(testo, 'ogg')
        if a.get('audio'):
            _tg('sendVoice', {'chat_id': chat}, file=('vgdv.ogg', a['audio'], 'audio/ogg', 'voice'))


# v3.50.0 — NOTE DAL TELEFONO VIA TELEGRAM, anche con il Mac spento.
# Telegram tiene i messaggi (fino a 24 ore per il bot) e VinS li legge alla riaccensione.
# Una nota è: un messaggio che comincia con #tipo (es. «#incontro Saggese: …»), oppure un vocale/testo arrivato
# mentre VinS era spento (più vecchio di 3 minuti). Un «#tipo Cliente» da solo vale per il vocale che segue (entro 15 minuti).
NOTE_TIPI = {'incontro': 'incontro', 'sopralluogo': 'sopralluogo', 'telefonata': 'telefonata', 'chiamata': 'telefonata',
             'cta': 'promemoria', 'azione': 'promemoria', 'promemoria': 'promemoria', 'appuntamento': 'appuntamento',
             'idea': 'vins_idea', 'recap': 'recap', 'persona': 'persona', 'evento': 'evento', 'nota': 'auto'}
NOTE_ETICHETTE = {'incontro': '🤝 Incontro', 'sopralluogo': '🏢 Sopralluogo', 'telefonata': '📞 Telefonata', 'promemoria': '🎯 Call to action / promemoria',
                  'appuntamento': '📅 Appuntamento', 'vins_idea': '💡 Idea', 'recap': '🌙 Recap', 'persona': '👤 Persona', 'evento': '🎉 Evento', 'auto': '✨ Da riconoscere'}


def _cliente_esatto(parole):
    """cliente le cui parole del nome contengono TUTTE le parole date, intere (niente «app» → «Cappiello»); se più d'uno, nessuno"""
    pz = [re.sub(r'[^\wàèéìòù]', '', p.lower()) for p in parole]
    pz = [p for p in pz if len(p) >= 3]
    if not pz:
        return None
    trovati = []
    for c in S.leggi_json(os.path.join(S.DATI, 'clienti.json'), []):
        nomi = set(re.findall(r'[\wàèéìòù]+', ' '.join(str(c.get(k) or '') for k in ('nome', 'studio', 'cognome')).lower()))
        if all(p in nomi for p in pz):
            trovati.append(c)
    return trovati[0] if len(trovati) == 1 else None


def _nota_intestazione(testo):
    """«#incontro Saggese: resto» → ('incontro', cliente|None, 'resto'); senza #tipo → (None, None, testo)"""
    mt = re.match(r'^\s*#(\w+)[ \t]*(.*)$', testo or '', re.S)
    if not mt or mt.group(1).lower() not in NOTE_TIPI:
        return None, None, testo
    tipo, resto = NOTE_TIPI[mt.group(1).lower()], mt.group(2).strip()
    if ':' in resto.split('\n', 1)[0]:
        testa, corpo = [x.strip() for x in resto.split(':', 1)]
    else:
        righe = resto.split('\n', 1); testa, corpo = righe[0].strip(), (righe[1].strip() if len(righe) > 1 else '')
    parole = testa.split()
    if tipo in ('vins_idea', 'recap', 'evento'):          # note senza cliente
        return tipo, None, resto
    for n in range(min(4, len(parole)), 0, -1):          # il cliente: le prime 1–4 parole dopo il #tipo
        c = _cliente_esatto(parole[:n])
        if c:
            return tipo, c, (' '.join(parole[n:]) + ('\n' if corpo and parole[n:] else '') + corpo).strip()
    return tipo, None, resto


def _nota_da_telegram(chat, m, voce):
    """salva il messaggio come nota vocale/scritta in VinS (Note vocali) e conferma sul telefono; None se non è una nota"""
    testo = (m.get('text') or m.get('caption') or '').strip()
    vecchio = time.time() - float(m.get('date') or time.time()) > 180
    tipo, cliente, corpo = _nota_intestazione(testo)
    att = STATO.setdefault('nota_attesa', {}).get(chat)
    if voce and not tipo and att and float(m.get('date') or 0) - att['quando'] < 900:
        tipo, cliente = att['tipo'], att['cliente']; STATO['nota_attesa'].pop(chat, None)
    if not (tipo or vecchio):
        return None
    tipo = tipo or 'auto'
    if tipo and not voce and not corpo:                  # solo «#incontro Saggese»: aspetto il vocale
        STATO['nota_attesa'][chat] = {'tipo': tipo, 'cliente': cliente, 'quando': float(m.get('date') or time.time())}
        _tg('sendMessage', {'chat_id': chat, 'text': '%s%s · ora mandami il vocale (o scrivi il testo).' % (NOTE_ETICHETTE.get(tipo, tipo), (' · ' + cliente['nome']) if cliente else '')})
        return True
    quando = datetime.datetime.fromtimestamp(float(m.get('date') or time.time()))
    d = {'id': 'nv-tg%s' % m.get('message_id'), 'tipo': tipo, 'data': quando.strftime('%Y-%m-%d'), 'ora': quando.strftime('%H:%M'),
         'clienteId': (cliente or {}).get('id', ''), 'titolo': ''}
    if voce:
        f = _tg('getFile', {'file_id': (m.get('voice') or m.get('audio'))['file_id']})['result']['file_path']
        audio = urllib.request.urlopen('https://api.telegram.org/file/bot%s/%s' % (_chiave('telegram'), f), timeout=60).read()
        d.update(audio=base64.b64encode(audio).decode(), mime='audio/ogg', nomeFile='telegram_%s.ogg' % m.get('message_id'), trascrivi=True)
    else:
        d['testo'] = corpo or testo
    if any(x.get('id') == d['id'] for x in S._nv_tutte()):
        return True                                       # già importata: niente doppioni
    r = S.salva_nota_vocale(d)
    if r.get('errore'):
        _tg('sendMessage', {'chat_id': chat, 'text': '⚠️ Nota non salvata: ' + r['errore']})
        return True
    if not voce:
        try: S.avvia_lavoro_nota_vocale(d['id'], 'analizza')
        except Exception: pass
    _tg('sendMessage', {'chat_id': chat, 'text': '✅ Nota salvata in VinS · %s%s · %s %s%s\n%s' % (
        NOTE_ETICHETTE.get(tipo, tipo), (' · ' + cliente['nome']) if cliente else ' · cliente da scegliere in VinS', quando.strftime('%d/%m'), quando.strftime('%H:%M'),
        ' (arrivata mentre VinS era spento)' if vecchio else '', '🎙 la trascrivo e propongo le azioni in Note vocali' if voce else '📝 la analizzo e propongo le azioni in Note vocali')})
    return True


NOTA_RESOCONTO = re.compile(r"\b(incontro|sopralluogo|appuntamento|telefonata|chiamata|riunione)\b[^.?!]{0,40}\b(effettuat|fatt|svolt|andat|conclus|tenut)"
                            r"|\bho (incontrato|effettuato|fatto|ricevuto|parlato|sentito|visto)\b|\bsiamo rimasti\b|\babbiamo (concordato|parlato)\b", re.I)


def _sembra_nota(testo):
    """v3.96.0 — resoconto scritto o dettato senza #tipo: è una nota da salvare, non una domanda per l'assistente"""
    t = (testo or '').strip()
    if not t or t.startswith('/') or t.endswith('?'):
        return False
    return bool(NOTA_RESOCONTO.search(t)) or len(t) >= 200


def _cliente_nel_testo(testo):
    """il cliente citato per nome intero o cognome; se i candidati sono più d'uno resta da scegliere in VinS"""
    t = ' %s ' % re.sub(r'\W+', ' ', (testo or '').lower())
    trovati = {}
    for c in S.leggi_json(os.path.join(S.DATI, 'clienti.json'), []):
        parole = re.sub(r'\W+', ' ', str(c.get('nome') or '').lower()).split()
        coda = parole[-2:] if len(parole) > 1 and len(parole[-2]) <= 3 else parole[-1:]   # «Di Carluccio», «Fusco»
        if parole and len(' '.join(coda)) >= 5 and ' %s ' % ' '.join(coda) in t:
            trovati[c.get('id')] = c
    return next(iter(trovati.values())) if len(trovati) == 1 else None


def _salva_nota_libera(chat, m, testo):
    quando = datetime.datetime.fromtimestamp(float(m.get('date') or time.time()))
    cliente = _cliente_nel_testo(testo)
    d = {'id': 'nv-tg%s' % m.get('message_id'), 'tipo': 'auto', 'data': quando.strftime('%Y-%m-%d'), 'ora': quando.strftime('%H:%M'),
         'clienteId': (cliente or {}).get('id', ''), 'titolo': '', 'testo': testo}
    if any(x.get('id') == d['id'] for x in S._nv_tutte()):
        return True
    r = S.salva_nota_vocale(d)
    if r.get('errore'):
        _tg('sendMessage', {'chat_id': chat, 'text': '⚠️ Nota non salvata: ' + r['errore']})
        return True
    try: S.avvia_lavoro_nota_vocale(d['id'], 'analizza')
    except Exception: pass
    _tg('sendMessage', {'chat_id': chat, 'text': '✅ Nota salvata in VinS · %s · %s\n📝 la analizzo e propongo le azioni in Note vocali' % (
        cliente['nome'] if cliente else 'cliente da scegliere in VinS', quando.strftime('%d/%m %H:%M'))})
    return True


def _gestisci(m):
    p = profilo()
    chat = str(m['chat']['id'])
    testo = (m.get('text') or '').strip()
    if not p['telegram']['chatId']:
        if STATO['codice'] and STATO['codice'] in testo:
            pr = S.leggi_json(_file(), {})
            pr.setdefault('telegram', {})['chatId'] = chat
            S.scrivi_json(_file(), pr)
            STATO['codice'] = ''
            _tg('sendMessage', {'chat_id': chat, 'text': 'Collegato. Sono VgdV: mandami un vocale o scrivimi. Comandi: /recap /mail /wa /consiglio'})
        else:
            _tg('sendMessage', {'chat_id': chat, 'text': 'Per collegarmi scrivi il codice che vedi in VinS → Voce di VgdV.'})
        return
    if chat != p['telegram']['chatId']:
        return                                    # chiunque altro: silenzio
    voce = bool(m.get('voice') or m.get('audio'))
    if _nota_da_telegram(chat, m, voce):                 # v3.50.0: note dal telefono
        return
    if voce:
        f = _tg('getFile', {'file_id': (m.get('voice') or m.get('audio'))['file_id']})['result']['file_path']
        audio = urllib.request.urlopen('https://api.telegram.org/file/bot%s/%s' % (_chiave('telegram'), f), timeout=60).read()
        t = trascrivi(audio, 'audio/ogg', 'voce.ogg')
        if t.get('errore'):
            return _tg('sendMessage', {'chat_id': chat, 'text': t['errore']})
        testo = t['testo']
        _tg('sendMessage', {'chat_id': chat, 'text': '🎙 «%s»' % testo[:500]})
    comandi = {'/recap': 'Fammi il recap della giornata.', '/mail': 'Leggimi le mail arrivate.',
               '/wa': 'Leggimi i messaggi WhatsApp arrivati.', '/consiglio': 'Come posso migliorare la giornata, cosa faccio adesso?',
               '/start': 'Presentati in due frasi e dimmi cosa sai fare.'}
    testo = comandi.get(testo.split(' ')[0].split('@')[0], testo)
    if testo.lower() in ('/voce', 'voce'):
        pr = S.leggi_json(_file(), {})
        pr.setdefault('telegram', {})['risposteVocali'] = not p['telegram'].get('risposteVocali', True)
        S.scrivi_json(_file(), pr)
        return _tg('sendMessage', {'chat_id': chat, 'text': 'Risposte vocali ' + ('attive' if pr['telegram']['risposteVocali'] else 'spente')})
    ch = STATO['chiusura'].get(chat)
    if ch and time.time() - ch['quando'] < 1800 and not testo.startswith('/'):
        STATO['chiusura'].pop(chat, None)
        _tg('sendChatAction', {'chat_id': chat, 'action': 'typing'})
        pr = S.chiudi_incontro(ch['chiave'], testo)
        if pr.get('errore'):
            return _tg('sendMessage', {'chat_id': chat, 'text': '⚠️ ' + pr['errore']})
        STATO['cta'][ch['chiave']] = pr
        quando = (' — %s%s' % (pr['data'], (' ore ' + pr['ora']) if pr.get('ora') else '')) if pr.get('data') else ' — senza data: diventa «da stimolare» (informativa ogni 15 giorni)'
        return _tg('sendMessage', {'chat_id': chat, 'text': ('📝 Nota salvata.\n\n➡️ Prossimo passo: %s%s\n\n💬 Recap per %s (lo invii tu da Comunicazioni):\n%s'
                                                            % (pr.get('azione', ''), quando, pr.get('cliente', ''), pr.get('messaggio', '')))[:4000],
                                   'reply_markup': {'inline_keyboard': [[{'text': '✅ Conferma prossimo passo e recap', 'callback_data': ('ctaok:' + ch['chiave'])[:64]}],
                                                                        [{'text': '✏️ Lo sistemo in VinS', 'callback_data': ('ctano:' + ch['chiave'])[:64]}]]}})
    att = STATO['attesa'].get(chat)
    if att and time.time() - att['quando'] < 900 and not testo.startswith('/'):
        STATO['attesa'].pop(chat, None)
        if re.match(r'^\s*(no|nessuno|basta|va bene)\b', testo, re.I):
            return _tg('sendMessage', {'chat_id': chat, 'text': '👍 Va bene così.'})
        pers, non = trova_persone(testo)
        if pers:
            _aggiungi_persone(att['vid'], pers)
        return _tg('sendMessage', {'chat_id': chat, 'text': ('👥 Aggiunti: ' + ', '.join(p['nome'] + (' (in copia)' if p['modo'] == 'copia' else '') for p in pers) if pers else '')
                                   + (('\n❓ Non trovo in rubrica: ' + ', '.join(non)) if non else '') + ('\nI loro messaggi sono pronti in Comunicazioni.' if pers else '')})
    if _sembra_nota(testo):                              # v3.96.0: i resoconti senza #tipo non finiscono più nella chat
        return _salva_nota_libera(chat, m, testo)
    _tg('sendChatAction', {'chat_id': chat, 'action': 'record_voice' if voce else 'typing'})
    az = estrai_azione(testo)
    if az and az['azione'] == 'impegno' and not az.get('ora'):
        righe = _slot_tastiera(az['id'], az)
        if righe and len(righe) > 1:
            return _tg('sendMessage', {'chat_id': chat, 'text': descrivi(az) + '\n\n🕘 Orari liberi: scegline uno (giorno proposto e quello dopo).',
                                       'reply_markup': {'inline_keyboard': righe}})
    if az:
        return _tg('sendMessage', {'chat_id': chat, 'text': descrivi(az) + '\n\nConfermi?',
                                   'reply_markup': {'inline_keyboard': [[{'text': '✅ Conferma', 'callback_data': 'ok:' + az['id']},
                                                                         {'text': '❌ Annulla', 'callback_data': 'no:' + az['id']}]]}})
    r = rispondi(testo, 'tg' + chat)
    _invia(chat, r.get('testo') or r.get('errore') or 'Non ho una risposta.', voce=True)
    STATO['ultimo'] = {'quando': time.strftime('%H:%M'), 'domanda': testo[:80]}


def _pulsante(q):
    p = profilo()['telegram']
    chat = str(q['message']['chat']['id'])
    if chat != p['chatId']:
        return
    cosa, pid = (q.get('data') or ':').split(':', 1)
    seguito = None
    if cosa == 'app':                                              # avvisi degli appuntamenti (conferme, spostamenti, disdette)
        az, ch = pid.split(':', 1)
        r = S.app_azione(az, ch)
        esito = r.get('testo') or '⚠️ ' + r.get('errore', '')
    elif cosa == 'lg':                                             # luogo scelto su Maps
        vid, i = pid.rsplit(':', 1)
        ris = STATO['luoghi'].pop(vid, [])
        esito = '✏️ Ok, il luogo lo sistemi dall’agenda.'
        if int(i) >= 0 and int(i) < len(ris):
            x = ris[int(i)]
            with S._SYNC_LOCK:
                d = S._agenda_dati()
                gia = next((l for l in d.get('luoghi', []) if x.get('placeId') and l.get('placeId') == x['placeId']), None)
                lid = gia['id'] if gia else 'pl-' + (x.get('placeId') or uuid.uuid4().hex)[-12:]
                if not gia:
                    d.setdefault('luoghi', []).append({'id': lid, 'nome': x['nome'], 'tipo': 'luogo', 'indirizzo': x['indirizzo'],
                                                       'lat': x.get('lat'), 'lng': x.get('lng'), 'placeId': x.get('placeId'), 'maps': x.get('maps')})
                v = next((y for y in d.get('voci', []) if y.get('id') == vid), None)
                if v:
                    v['luogo'] = lid
                S._agenda_salva(d)
            STATO['scritto'] = time.time()
            esito = '📍 %s — %s' % (x['nome'], x['indirizzo'])
        seguito = vid
    elif cosa == 'chiudi':                                         # v1.169.0: chiudere un incontro con la nota
        STATO['chiusura'][chat] = {'chiave': pid, 'quando': time.time()}
        esito = '🎙 Mandami ora la nota vocale (o scritta): punti trattati, decisioni, cosa fare e quando.'
    elif cosa == 'ctaok':
        pr = STATO['cta'].pop(pid, None)
        if not pr:
            esito = '⚠️ Proposta scaduta: riapri da VinS → Dopo l’incontro.'
        else:
            esito = _conferma_cta(pid, pr)
    elif cosa == 'ctano':
        STATO['cta'].pop(pid, None)
        esito = '✏️ Ok: la completi da VinS → Dopo l’incontro.'
    elif cosa == 'din':
        az, cid = pid.split(':', 1)
        if az == 'si':
            S.diniego_imposta(cid, True, 'messaggio', 'WhatsApp', 'confermato da Vincenzo su Telegram')
            esito = '❌ Segnato: niente informative.'
        else:
            esito = 'Ignorato.'
    elif cosa == 'ora':                                            # v1.175.0: orario scelto fra quelli liberi
        pid2, md, hm = pid.split(':')
        a = STATO['proposte'].get(pid2)
        if not a:
            esito = '⚠️ Proposta scaduta: ripeti la richiesta'
        else:
            anno = datetime.date.today().year
            g = datetime.date(anno, int(md[:2]), int(md[2:]))
            if g < datetime.date.today():
                g = g.replace(year=anno + 1)
            a['data'], a['ora'] = g.isoformat(), hm[:2] + ':' + hm[2:]
            r = applica(pid2)
            esito = r.get('testo') or '⚠️ ' + r.get('errore', '')
            if r.get('voce'):
                _tg('answerCallbackQuery', {'callback_query_id': q['id']})
                _tg('editMessageText', {'chat_id': chat, 'message_id': q['message']['message_id'], 'text': descrivi(dict(a, azione='impegno')) + '\n\n' + esito})
                return _dopo_impegno(chat, r['voce'], a)
    elif cosa == 'pc':                                             # v1.175.0: preferito aggiunto in copia
        vid, rid = pid.split(':', 1)
        c = next((x for x in S.rubrica_leggi()['contatti'] if x.get('id') == rid), None)
        if c:
            import rubrica as R
            p1 = {'id': 'r' + c['id'], 'nome': R.nome_completo(c), 'telefono': ((c.get('telefoni') or [{}])[0]).get('numero', ''),
                  'telefoni': c.get('telefoni') or [], 'email': (c.get('email') or [''])[0], 'origine': c.get('origine'),
                  'tono': 'tu' if c.get('origine') == 'VgdV' else '', 'modo': 'copia'}
            _aggiungi_persone(vid, [p1])
            _tg('answerCallbackQuery', {'callback_query_id': q['id'], 'text': '👥 %s in copia' % p1['nome']})
            return _tg('sendMessage', {'chat_id': chat, 'text': '👥 Aggiunto in copia: %s. Il suo messaggio è pronto in Comunicazioni.' % p1['nome']})
        esito = '⚠️ Contatto non trovato'
    elif cosa == 'pers':
        STATO['attesa'].pop(chat, None)
        esito = '👍 Va bene così.'
    elif cosa == 'ok':
        r = applica(pid)
        esito = r.get('testo') or '⚠️ ' + r.get('errore', '')
        if r.get('voce') and r['voce'].get('tipo') == 'una':
            _tg('answerCallbackQuery', {'callback_query_id': q['id']})
            _tg('editMessageText', {'chat_id': chat, 'message_id': q['message']['message_id'], 'text': q['message'].get('text', '') + '\n\n' + esito})
            return _dopo_impegno(chat, r['voce'], r.get('azione') or {})
    else:
        STATO['proposte'].pop(pid, None)
        esito = '❌ Annullato.'
    _tg('answerCallbackQuery', {'callback_query_id': q['id']})
    _tg('editMessageText', {'chat_id': chat, 'message_id': q['message']['message_id'], 'text': q['message'].get('text', '') + '\n\n' + esito})
    if seguito:
        _chiedi_persone(chat, {'id': seguito, 't': next((y.get('t', '') for y in S._agenda_dati().get('voci', []) if y.get('id') == seguito), '')})


def _momenti():
    p = profilo()['telegram']
    if not (p['attivo'] and p['chatId'] and p.get('momentiAttivi')):
        return
    ora = datetime.datetime.now()
    if ora.isoweekday() not in (p.get('giorni') or []):
        return
    fatti = S.leggi_json(os.path.join(S.DATI, 'voce-vgdv-momenti.json'), {})
    for nome, hhmm in (p.get('momenti') or {}).items():
        chiave = '%s:%s' % (ora.strftime('%Y-%m-%d'), nome)
        if hhmm and ora.strftime('%H:%M') >= hhmm and chiave not in fatti and ora.strftime('%H:%M') < (hhmm[:2] + ':59'):
            fatti[chiave] = time.strftime('%H:%M')
            S.scrivi_json(os.path.join(S.DATI, 'voce-vgdv-momenti.json'), dict(list(fatti.items())[-60:]))
            r = recap(nome, 'tg' + p['chatId'])
            _invia(p['chatId'], r.get('testo') or r.get('errore'), voce=True)


def _poller():
    STATO['avviato'] = True
    try:
        while True:
            p = profilo()['telegram']
            if not (p['attivo'] and _chiave('telegram')):
                break
            try:
                _momenti()
                r = _tg('getUpdates', {'offset': STATO['offset'], 'timeout': 50})
                STATO['errore'] = ''
                for u in r.get('result', []):
                    STATO['offset'] = u['update_id'] + 1
                    if u.get('callback_query'):
                        try:
                            _pulsante(u['callback_query'])
                        except Exception as e:
                            STATO['errore'] = str(e)[:200]
                    if u.get('message'):
                        try:
                            _gestisci(u['message'])
                        except Exception as e:
                            STATO['errore'] = str(e)[:200]
            except Exception as e:
                STATO['errore'] = str(e)[:200]
                time.sleep(15)
    finally:
        STATO['avviato'] = False


def avvia():
    if not STATO['avviato'] and profilo()['telegram']['attivo'] and _chiave('telegram'):
        threading.Thread(target=_poller, daemon=True).start()


def prova_telegram(momento='buongiorno'):
    p = profilo()['telegram']
    if not p['chatId']:
        return {'errore': 'Bot non ancora collegato: scrivigli il codice'}
    r = recap(momento, 'tg' + p['chatId'])
    _invia(p['chatId'], r.get('testo') or r.get('errore'), voce=True)
    return {'ok': True, 'testo': r.get('testo') or r.get('errore')}
