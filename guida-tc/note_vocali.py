"""Note vocali — appunti parlati di sopralluoghi, incontri, appuntamenti e telefonate.

Parte "pura": nomi dei file audio, testi delle richieste al modello e lettura della
sua risposta. Il server (server.py) salva l'audio, chiama il modello in un thread e
tiene l'elenco in dati/note-vocali.json.

Due passaggi separati, cosi' l'analisi si puo' rifare sul testo corretto a mano
senza ritrascrivere l'audio:
  1. trascrizione: audio -> testo fedele, parola per parola
  2. analisi: testo -> sintesi, punti, cose da ricordare, dati tecnici, impegni
"""
import json, re, datetime

TIPI = {'sopralluogo': 'Sopralluogo', 'incontro': 'Incontro', 'appuntamento': 'Appuntamento',
        'telefonata': 'Telefonata', 'promemoria': 'Promemoria', 'recap': 'Recap della giornata',
        'vins': 'Miglioramento VinS',
        # v1.134.0 (02/10/2026): note anche fuori dal lavoro sui clienti
        'evento': 'Evento (fiera, aperitivo, formazione, riunione)', 'persona': 'Persona conosciuta',
        'vins_bug': 'Bug di VinS', 'vins_idea': 'Idea per VinS', 'auto': 'Da riconoscere'}
#: tipi che il modello puo' proporre quando la nota e' registrata come «auto»
TIPI_SCEGLIBILI = [k for k in TIPI if k not in ('auto', 'vins')]

# terzo passaggio (v1.109.0): la CODIFICA in azioni. Il modello e' quello scelto in
# Impostazioni; le azioni restano proposte finche' Vincenzo non le applica dalla scheda.
AZIONI = ('appuntamento', 'appinc', 'incontro', 'azione', 'cliente', 'prospetto', 'info', 'vins', 'conferma')

# formati accettati dal browser o dal registratore del telefono -> estensione del file
AUDIO = {'audio/webm': 'webm', 'audio/ogg': 'ogg', 'audio/mp4': 'm4a', 'audio/x-m4a': 'm4a',
         'audio/m4a': 'm4a', 'audio/aac': 'aac', 'audio/mpeg': 'mp3', 'audio/mp3': 'mp3',
         'audio/wav': 'wav', 'audio/x-wav': 'wav', 'audio/wave': 'wav', 'audio/3gpp': '3gp',
         'audio/amr': 'amr', 'audio/flac': 'flac', 'audio/opus': 'ogg', 'video/webm': 'webm',
         'video/mp4': 'm4a'}

# Gemini accetta questi direttamente; gli altri si convertono prima con ffmpeg
GEMINI_OK = {'wav': 'audio/wav', 'mp3': 'audio/mp3', 'aac': 'audio/aac', 'ogg': 'audio/ogg',
             'flac': 'audio/flac', 'm4a': 'audio/mp4'}

LIMITE_INLINE = 14 * 1024 * 1024   # oltre, la richiesta a Gemini supera i 20 MB in base64


def mime_base(m):
    return (m or '').split(';')[0].strip().lower()


def estensione(mime, nome=''):
    e = AUDIO.get(mime_base(mime))
    if e:
        return e
    m = re.search(r'\.([a-z0-9]{2,4})$', (nome or '').lower())
    return {'opus': 'ogg', 'oga': 'ogg', 'mpga': 'mp3'}.get(m.group(1), m.group(1)) if m else 'webm'


def slug(s, n=40):
    s = re.sub(r'[^A-Za-z0-9]+', '-', (s or '').strip()).strip('-')
    return s[:n].strip('-')


def nome_file(data, ora, tipo, cliente, nid, ext):
    """AAAA-MM-GG_HHMM_tipo_cliente_id.ext — si legge in ordine di data anche fuori
    dalla dashboard, e l'id finale lo rende unico."""
    parti = [data or '0000-00-00', (ora or '0000').replace(':', ''), tipo or 'nota']
    if cliente:
        parti.append(slug(cliente))
    parti.append(nid[-6:])
    return '_'.join(p for p in parti if p) + '.' + ext


def prompt_trascrizione(tipo, cliente, luogo):
    ctx = ', '.join(x for x in [TIPI.get(tipo, ''), cliente, luogo] if x)
    return ("Trascrivi in italiano, parola per parola, questa registrazione di un tecnico commerciale "
            "di Realized PA (energia elettrica per i Comuni, con consulenza tecnica e finanziaria) (facciate, coperture, balconi, frontalini, cornicioni, "
            "impermeabilizzazioni)" + (' — contesto: ' + ctx if ctx else '') + ".\n"
            "Regole:\n"
            "- testo fedele: non riassumere, non correggere il senso, non aggiungere nulla;\n"
            "- punteggiatura e a capo tra un argomento e l'altro;\n"
            "- numeri, misure, date, orari e numeri di telefono in cifre (es. 3,5 m; 12 metri quadri; 14:30);\n"
            "- se parlano piu' persone e si capisce, metti all'inizio della battuta «Io:» per chi registra "
            "e «Cliente:» (o il ruolo, es. «Amministratore:», «Portiere:») per gli altri;\n"
            "- le parole incomprensibili scrivile [incomprensibile]; ignora i rumori;\n"
            "- se non c'e' parlato scrivi soltanto [nessun parlato].\n"
            "Rispondi solo con la trascrizione, senza introduzioni.")


def _giorni_settimana(oggi):
    nomi = ['lunedi', 'martedi', 'mercoledi', 'giovedi', 'venerdi', 'sabato', 'domenica']
    righe = []
    for k in range(0, 15):
        d = oggi + datetime.timedelta(days=k)
        righe.append('%s %s' % (nomi[d.weekday()], d.isoformat()))
    return '; '.join(righe)


def prompt_analisi(testo, tipo, data, ora, cliente, luogo):
    try:
        g = datetime.date.fromisoformat(data)
    except (TypeError, ValueError):
        g = datetime.date.today()
    return ("Sei l'assistente di un tecnico commerciale di Realized PA (energia elettrica per i Comuni, con consulenza tecnica e finanziaria). "
            "Qui sotto c'e' la trascrizione di una sua nota vocale.\n"
            "Tipo: %s. Registrata il %s alle %s.%s%s\n"
            "Calendario per risolvere le date relative («giovedi», «la settimana prossima», «domani»): %s.\n\n"
            "Restituisci SOLO un oggetto JSON, senza testo attorno, con queste chiavi:\n"
            '{"titolo": "max 8 parole",\n'
            ' "sintesi": "3-5 frasi: cosa e\' successo, cosa si e\' deciso",\n'
            ' "punti": ["fatti emersi, uno per voce"],\n'
            ' "da_ricordare": ["dettagli da non dimenticare: persone, accessi, chiavi, orari, preferenze, obiezioni"],\n'
            ' "dati_tecnici": ["misure, materiali, stato delle parti, criticita\', accessi alla copertura, ancoraggi, interferenze"],\n'
            ' "persone": [{"nome": "", "ruolo": "", "telefono": ""}],\n'
            ' "tipo_suggerito": "uno tra: sopralluogo | incontro | appuntamento | telefonata | promemoria | recap | evento | persona | vins_bug | vins_idea",\n'
            ' "impegni": [{"cosa": "azione da fare, all\'infinito (es. Mandare il preventivo del cornicione)", '
            '"data": "AAAA-MM-GG o vuoto", "ora": "HH:MM o vuoto", "chi": "io / cliente / altro", '
            '"tipo": "appuntamento | richiamo | invio | sopralluogo | altro"}]}\n'
            "Regole: usa solo quello che c'e' nel testo, non inventare nulla; se una data o un'ora non "
            "sono dette, lasciale vuote; liste vuote se non c'e' niente; niente markdown.\n\n"
            "TRASCRIZIONE:\n%s"
            % (TIPI.get(tipo, 'nota'), data or g.isoformat(), ora or '—',
               (' Cliente: ' + cliente + '.') if cliente else '', (' Luogo: ' + luogo + '.') if luogo else '',
               _giorni_settimana(g), testo))


def _lista(v, n=40):
    if not isinstance(v, list):
        return []
    return [str(x).strip()[:600] for x in v if str(x).strip()][:n]


def leggi_analisi(risposta):
    """JSON del modello -> dizionario pulito. Tollera i ``` attorno e il testo in piu'."""
    t = (risposta or '').strip()
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', t)
    a, b = t.find('{'), t.rfind('}')
    if a < 0 or b <= a:
        raise ValueError('Il modello non ha restituito JSON')
    d = json.loads(t[a:b + 1])
    impegni = []
    for x in d.get('impegni') or []:
        if not isinstance(x, dict) or not str(x.get('cosa', '')).strip():
            continue
        data = str(x.get('data') or '').strip()
        ora = str(x.get('ora') or '').strip()
        impegni.append({'cosa': str(x['cosa']).strip()[:300],
                        'data': data if re.fullmatch(r'\d{4}-\d{2}-\d{2}', data) else '',
                        'ora': ora if re.fullmatch(r'\d{1,2}:\d{2}', ora) else '',
                        'chi': str(x.get('chi') or '').strip()[:60],
                        'tipo': str(x.get('tipo') or 'altro').strip()[:30]})
    persone = [{'nome': str(p.get('nome') or '')[:80], 'ruolo': str(p.get('ruolo') or '')[:80],
                'telefono': str(p.get('telefono') or '')[:40]}
               for p in (d.get('persone') or []) if isinstance(p, dict) and (p.get('nome') or p.get('telefono'))]
    ts = str(d.get('tipo_suggerito') or '').strip().lower()
    return {'tipo_suggerito': ts if ts in TIPI_SCEGLIBILI else '',
            'titolo': str(d.get('titolo') or '').strip()[:120],
            'sintesi': str(d.get('sintesi') or '').strip()[:3000],
            'punti': _lista(d.get('punti')), 'da_ricordare': _lista(d.get('da_ricordare')),
            'dati_tecnici': _lista(d.get('dati_tecnici')), 'persone': persone[:20], 'impegni': impegni[:30]}


def prompt_codifica(testo, analisi, tipo, data, ora, cliente, candidati, giornata):
    """candidati: [(id, nome, indirizzo)] clienti che il testo potrebbe citare;
    giornata: righe dell'agenda del giorno (solo per il recap)."""
    try:
        g = datetime.date.fromisoformat(data)
    except (TypeError, ValueError):
        g = datetime.date.today()
    cand = '\n'.join('- %s | %s | %s' % c for c in candidati) or '(nessuno)'
    rec = ''
    if tipo == 'recap':
        rec = ("\nE' il RECAP DI FINE GIORNATA. Agenda del giorno:\n%s\n"
               "Per ogni attivita' dell'agenda che la nota dice fatta (o non fatta) crea un'azione "
               "\"conferma\" con titolo = attivita', dettaglio = fatta / non fatta / spostata e perche'.\n"
               % ('\n'.join('- ' + r for r in giornata) or '(vuota)'))
    if tipo == 'vins_bug':
        rec = ("\nE' la segnalazione di un ERRORE del software VinS (la dashboard): crea azioni \"vins\" con categoria "
               "\"errore\": dove succede (pagina), cosa ci si aspettava, cosa e' successo, come riprodurlo, quanto e' grave.\n")
    if tipo == 'vins_idea':
        rec = ("\nE' un'IDEA per il software VinS (la dashboard): crea azioni \"vins\" con categoria \"miglioramento\": "
               "il bisogno, la soluzione proposta, la priorita'.\n")
    if tipo == 'evento':
        rec = ("\nE' la nota di un EVENTO (fiera, aperitivo, formazione, riunione): per ogni persona incontrata crea "
               "\"cliente\" se e' in anagrafica, \"info\" se e' un collega o un contatto di lavoro che non diventera' cliente, altrimenti "
               "\"prospetto\" (nome, ruolo, recapiti, dove vi siete conosciuti); "
               "ogni cosa promessa (inviare materiale, richiamare, fissare un incontro) diventa \"azione\" o \"appuntamento\".\n")
    if tipo == 'persona':
        rec = ("\nE' la nota su una PERSONA conosciuta (collega, fornitore, conoscente utile): se e' in anagrafica crea "
               "\"cliente\"; se e' un collega, un referente aziendale o un contatto utile che non e' un possibile cliente crea \"info\"; altrimenti "
               "\"prospetto\" con nome, ruolo, recapiti e contesto; il modo di ricontattarla "
               "diventa \"azione\" con data se detta.\n")
    if tipo == 'vins':
        rec = ("\nE' una nota sul SOFTWARE VinS (la dashboard): crea azioni \"vins\", categoria "
               "\"errore\" (cosa succede, dove, come riprodurlo) o \"miglioramento\" (cosa si vuole e perche').\n")
    return ("Sei l'assistente di un tecnico commerciale (Realized PA: energia elettrica per i Comuni, con consulenza tecnica e finanziaria; interlocutori sindaci, assessori, ragioneria e ufficio tecnico dei Comuni). "
            "Trasforma la sua nota vocale in AZIONI concrete. Tipo nota: %s. Registrata il %s alle %s.%s\n"
            "Calendario: %s.\n"
            "Clienti in anagrafica che il testo potrebbe citare (id | nome | indirizzo):\n%s\n%s\n"
            "Restituisci SOLO JSON: {\"azioni\": [ ... ]}. Ogni azione:\n"
            '{"tipo": "appuntamento | appinc | incontro | azione | cliente | prospetto | info | vins | conferma",\n'
            ' "titolo": "breve, all\'infinito o come evento (es. Sopralluogo copertura Via Roma 5)",\n'
            ' "data": "AAAA-MM-GG o vuoto", "ora": "HH:MM o vuoto", "durata": minuti (numero),\n'
            ' "quadrante": 1-4 (1 urgente e importante, 2 importante, 3 urgente non importante, 4 nessuno dei due),\n'
            ' "cliente": "nome del cliente citato o vuoto", "clienteId": "id dall\'elenco sopra se sei sicuro, altrimenti vuoto",\n'
            ' "sicurezza": 0-100 (quanto sei sicuro del cliente), "categoria": "solo per vins: errore | miglioramento",\n'
            ' "dettaglio": "cosa esattamente, con i dati utili (telefono, indirizzo, misure, obiezioni)"}\n'
            "Significato dei tipi: appuntamento = incontro/sopralluogo/call fissato con data, ancora da fare; incontro = incontro con un cliente GIA' SVOLTO (data e ora in cui e' avvenuto); appinc = appuntamento preso e incontro svolto nella stessa occasione; azione = cosa da fare "
            "(richiamare, inviare preventivo, preparare documenti) con data se detta o dedotta; cliente = cosa scrivere "
            "nella SCHEDA del cliente (una per ogni cliente citato: sintesi di cosa e' emerso su di lui, recapiti nuovi, "
            "decisioni, obiezioni); prospetto = persona o condominio nuovo non in anagrafica da aggiungere ai possibili "
            "clienti (metti nome, ruolo e recapiti nel dettaglio); info = informazione generale di lavoro da ricordare che NON e' un cliente "
            "ne' un possibile cliente: colleghi e responsabili Realized S.r.l., referenti di sede, fornitori, conoscenti utili, regole, "
            "uffici e contatti (titolo = nome e ruolo o argomento; dettaglio = chi e', azienda/ruolo, recapiti, dove/quando conosciuto); "
            "vins = errore o miglioramento del software; conferma = "
            "solo nel recap.\n"
            "Regole del lavoro: telefonate agli amministratori mar-ven 9:00-12:30, mai il lunedi'; privati da web "
            "richiamati in giornata; preventivo al massimo 2 giorni dopo il sopralluogo; non fissare nulla lunedi' 9-11 "
            "(riunione) ne' mercoledi' 16:30-18 (verifica di meta' settimana). Non inventare: usa solo il testo; "
            "se una data non si deduce lasciala vuota. Niente markdown.\n\n"
            "SINTESI GIA' FATTA: %s\n\nTESTO DELLA NOTA:\n%s"
            % (TIPI.get(tipo, 'nota'), data or g.isoformat(), ora or '-',
               (' Cliente collegato: ' + cliente + '.') if cliente else '', _giorni_settimana(g), cand, rec,
               (analisi or {}).get('sintesi', ''), testo))


def leggi_codifica(risposta, ids_validi):
    t = (risposta or '').strip()
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', t)
    a, b = t.find('{'), t.rfind('}')
    if a < 0 or b <= a:
        raise ValueError('Il modello non ha restituito JSON')
    d = json.loads(t[a:b + 1])
    out = []
    for k, x in enumerate(d.get('azioni') or []):
        if not isinstance(x, dict) or not str(x.get('titolo', '')).strip():
            continue
        tipo = str(x.get('tipo') or 'azione').strip().lower()
        data = str(x.get('data') or '').strip()
        ora = str(x.get('ora') or '').strip()
        try: q = min(4, max(1, int(x.get('quadrante') or 2)))
        except (TypeError, ValueError): q = 2
        try: durata = min(480, max(5, int(x.get('durata') or 15)))
        except (TypeError, ValueError): durata = 15
        try: sic = min(100, max(0, int(x.get('sicurezza') or 0)))
        except (TypeError, ValueError): sic = 0
        cid = str(x.get('clienteId') or '').strip()
        out.append({'k': k, 'tipo': tipo if tipo in AZIONI else 'azione',
                    'titolo': str(x['titolo']).strip()[:200],
                    'data': data if re.fullmatch(r'\d{4}-\d{2}-\d{2}', data) else '',
                    'ora': ora if re.fullmatch(r'\d{1,2}:\d{2}', ora) else '',
                    'durata': durata, 'q': q, 'cliente': str(x.get('cliente') or '').strip()[:120],
                    'clienteId': cid if cid in ids_validi else '', 'sicurezza': sic,
                    'categoria': str(x.get('categoria') or '').strip()[:20],
                    'dettaglio': str(x.get('dettaglio') or '').strip()[:1500], 'esito': 'proposta'})
    return out[:40]
