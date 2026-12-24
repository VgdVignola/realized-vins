"""VinS Realized · VgdV, l'assistente per le trasferte (Telegram, testo e vocali; anche da VinS).
Risponde SOLO con i dati di VinS: Comuni (referenti, telefoni, PEC, ufficio fatture, spesa SIOPE, contratti ANAC, come compra,
qualificazione ANAC, punteggio, fase), Lista di lavoro, second brain (norme e procedure), 10 Comuni vicini in auto.
Azioni: scheda PDF e percorso nel canale da cui arriva la domanda; invii WhatsApp ad altri SOLO dopo «sì» esplicito.
Motore: solo Gemini (v2.68.0: le schede contengono nomi e telefoni, che i termini di prova NVIDIA vietano); anche i vocali li trascrive Gemini."""
import json, os, re, sys, time, base64, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
STATO = os.path.join(DATI, 'vgdv-stato.json')
NUMERO_MIO = '393779610657'

SISTEMA = ('Sei VgdV, l’assistente di Vincenzo, tecnico commerciale di Realized (gestione energetica per i Comuni). '
           'Rispondi in italiano usando SOLO i DATI forniti (schede dei Comuni, tabella dei Comuni, second brain, risultati di calcolo). '
           'Non inventare nomi, numeri, importi o norme: se un dato manca dillo e indica dove trovarlo. '
           'Risposte COMPLETE e pratiche: scrivi sempre i numeri di telefono in formato +39…, le mail e le PEC per esteso, '
           'i link (navigatore Google Maps, sito, fonti) per esteso, il punteggio e il mese di aggiornamento dei dati. '
           'Testo semplice adatto a Telegram/WhatsApp: niente tabelle e niente asterischi o markdown, usa elenchi con trattini ed emoji sobrie (☎ ✉ 🗺 📄). '
           'Se la domanda chiede un\'azione di invio ad altri, descrivi cosa invieresti e chiedi conferma con «sì».')


def _n(t):
    t = unicodedata.normalize('NFD', str(t or '').lower())
    return re.sub(r'[^a-z0-9 ]', ' ', ''.join(ch for ch in t if unicodedata.category(ch) != 'Mn')).replace('  ', ' ').strip()


def _stato():
    try: return json.load(open(STATO))
    except Exception: return {}


def _salva_stato(s):
    json.dump(s, open(STATO, 'w'), ensure_ascii=False)


def _dati():
    import mappa_realized as MP
    M = MP.mappa()
    R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))
    R = R if isinstance(R, list) else R.get('comuni', R)
    E = json.load(open(os.path.join(DATI, 'energia-comuni.json'))).get('comuni', {})
    return M, {c['ipa']: c for c in R}, E


def trova_comuni(testo, comuni):
    """Comuni citati nel testo (nome intero, il più lungo vince)."""
    t = ' ' + _n(testo) + ' '
    trovati = []
    for c in sorted(comuni, key=lambda c: -len(c['nome'])):
        k = ' ' + _n(c['nome']) + ' '
        if k.strip() and k in t:
            trovati.append(c); t = t.replace(k, ' ')
    return trovati


def scheda_testo(c, R, E):
    """Scheda compatta di un Comune per il modello: tutti i riferimenti e i dati."""
    r = R.get(c['ipa'], {}); e = E.get(c['ipa'], {}); k = r.get('ruoliChiave', {})
    nav = f"https://www.google.com/maps/dir/?api=1&destination={c['lat']},{c['lng']}&travelmode=driving&dir_action=navigate" if c.get('lat') else ''
    righe = [f"COMUNE: {r.get('denominazione', c['nome'])} ({c['prov']}) · IPA {c['ipa']} · CF {r.get('cf', '')} · {c.get('abitanti', '')} abitanti",
             f"Indirizzo: {c.get('indirizzo', '')} · navigatore: {nav}",
             f"Sito: {r.get('sito', '')} · PEC: {r.get('pec', '')} · centralino: {c.get('centralino') or 'non trovato'}",
             f"Punteggio {c.get('punteggio')} · fase {c.get('fase')} · assegnato {c.get('assegnato') or '—'} · motivi: {'; '.join(c.get('perche') or [])}",
             f"Come compra (ANAC CIG 2023–25): {c.get('canaleNome', '')} · {c.get('comeRivolgersi', '')}",
             f"Qualificazione ANAC: {(c.get('qualif') or {}).get('testo', '')}",
             f"Spesa energia elettrica SIOPE (lordo IVA 22%): " + ', '.join(f"{a}: {round(v):,} €".replace(',', '.') for a, v in sorted((e.get('totali') or {}).items())) + f" · ultimo mese {e.get('ultimoMese', '')}",
             f"Fornitore ultimo CIG: {e.get('fornitoreUltimo') or 'n.d.'} · Consip: {'sì' if e.get('consip') else 'no'} · note: {' | '.join(e.get('note') or [])}"]
    if k.get('sindaco'): righe.append(f"Sindaco: {k['sindaco']['nome']} (in carica dal {k['sindaco'].get('inCarica', '')})")
    for x in k.get('commissari') or []: righe.append(f"{x.get('carica')}: {x['nome']} (dal {x.get('inCarica', '')})")
    if k.get('vicesindaco'): righe.append(f"Vicesindaco: {k['vicesindaco']['nome']}")
    for u in r.get('uffici', []):
        ruoli = ','.join(u.get('ruoli') or [])
        righe.append(f"Ufficio «{u['nome']}»{' [' + ruoli + ']' if ruoli else ''}: resp. {u.get('responsabile', '')} · tel {u.get('telefono') or '—'}"
                     f"{' · tel resp ' + u['telResponsabile'] if u.get('telResponsabile') else ''} · mail {u.get('mailResponsabile') or u.get('mail') or '—'} · PEC {u.get('pec') or '—'}")
    for x in sorted(e.get('contratti') or [], key=lambda x: x.get('data', ''), reverse=True)[:6]:
        righe.append(f"Contratto {x.get('data')} {x.get('tipo')} {x.get('cig')} · {x.get('categoria')} · {x.get('oggetto', '')[:90]} · {x.get('importo')} € · {x.get('procedura')} · {x.get('fornitore') or ''}")
    righe.append(f"Scheda PDF: {__import__('piattaforma').base(9903)}/api/realized/scheda-pdf?ipa={c['ipa']} (via Tailscale)")
    return '\n'.join(righe)


def tabella(M):
    """Una riga per Comune, per domande su elenchi e classifiche."""
    return '\n'.join(f"{c['nome']} ({c['prov']}) | punt {c.get('punteggio')} | spesa24 {round(c.get('spesa24') or 0)} € | {c.get('canaleNome', '')} | ANAC {(c.get('qualif') or {}).get('livelloSF') or ('L' if (c.get('qualif') or {}).get('qualificato') else 'no')}"
                     f" | {'commissariato' if c.get('commissariato') else ''} | fase {c.get('fase')} | centralino {c.get('centralino') or '-'}" for c in M['comuni'])


def rispondi(testo, chat='web', posizione=None):
    """→ {'testo': risposta, 'azioni': [{'tipo': 'pdf'|'wa', ...}], 'comune': ipa}"""
    S = sys.modules['__main__']; t0 = time.time()
    st = _stato(); mem = st.get(str(chat), {})
    t = (testo or '').strip(); tn = _n(t)
    # conferma di un'azione in sospeso (invio WhatsApp ad altri)
    if mem.get('inSospeso') and re.fullmatch(r'(si|sì|ok|conferma|invia|vai)\W*', tn):
        a = mem.pop('inSospeso'); st[str(chat)] = mem; _salva_stato(st)
        return {'testo': '', 'azioni': [a], 'comune': mem.get('ultimo')}
    if mem.get('inSospeso') and re.fullmatch(r'(no|annulla|lascia stare)\W*', tn):
        mem.pop('inSospeso'); st[str(chat)] = mem; _salva_stato(st)
        return {'testo': 'Ok, annullato.', 'azioni': [], 'comune': mem.get('ultimo')}
    M, R, E = _dati()
    citati = trova_comuni(t, M['comuni'])
    if not citati and mem.get('ultimo'):
        citati = [c for c in M['comuni'] if c['ipa'] == mem['ultimo']]
    azioni, extra = [], []
    # 10 vicini in auto
    if re.search(r'vicin|vicino|nei dintorni|intorno|raggiung', tn):
        import vicini_auto as VA
        if posizione and not trova_comuni(t, M['comuni']):
            v = VA.vicini(None, posizione[0], posizione[1])
        elif citati:
            v = VA.vicini(citati[0]['ipa'])
        else:
            v = {'errore': 'Dimmi da quale Comune parti (o mandami la posizione da Telegram).'}
        extra.append('RISULTATO 10 COMUNI PIÙ VICINI IN AUTO (Google Routes, traffico attuale):\n' + json.dumps(v, ensure_ascii=False)[:9000])
    # scheda PDF / percorso nello stesso canale
    if citati and re.search(r'\bpdf\b|scheda', tn):
        azioni.append({'tipo': 'pdf', 'ipa': citati[0]['ipa'], 'nome': citati[0]['nome']})
    # invio WhatsApp ad altri → in sospeso fino al «sì»
    m = re.search(r'(manda|invia|inoltra)\w*.*(whatsapp|wa\b).*?(\+?\d[\d ]{8,14})?', t, re.I)
    if citati and m:
        num = re.sub(r'\D', '', m.group(3) or '') or NUMERO_MIO
        num = num if num.startswith('39') and len(num) > 10 else '39' + num
        mem['inSospeso'] = {'tipo': 'wa', 'ipa': citati[0]['ipa'], 'nome': citati[0]['nome'], 'numero': num}
        extra.append(f"AZIONE IN ATTESA DI CONFERMA: inviare percorso + scheda PDF di {citati[0]['nome']} su WhatsApp a +{num}. Chiedi a Vincenzo di rispondere «sì».")
    # second brain
    import chiedi_energia as CE
    sch, fon = CE.cerca(t, 3, 3)
    sb = [f"[{d['titolo']}] " + d['testo'][:1500] for d in sch] + [f"[FONTE {d['titolo']} {d.get('url', '')}] " + d['testo'][:900] for d in fon]
    blocchi = []
    for c in citati[:3]: blocchi.append(scheda_testo(c, R, E))
    if not citati or re.search(r'quali|elenco|classific|migliori|top|provinc|tutti|quanti', tn):
        blocchi.append('TABELLA DI TUTTI I COMUNI:\n' + tabella(M))
    prompt = (f"DOMANDA DI VINCENZO: {t}\n\nDATI DEI COMUNI:\n" + '\n\n'.join(blocchi) + ('\n\n' + '\n\n'.join(extra) if extra else '') +
              '\n\nSECOND BRAIN (norme e procedure):\n' + '\n\n'.join(sb) + f"\n\nAggiornamento dati: SIOPE e ANAC nov 2026; oggi {time.strftime('%d/%m/%Y %H:%M')}.")
    print(f'[vgdv] contesto pronto in {time.time() - t0:.1f}s, {len(prompt)} caratteri', flush=True)
    import concurrent.futures as CF
    def llm(prov, mod, sec):
        ex = CF.ThreadPoolExecutor(1); f = ex.submit(S._llm_genera_uno, prov, mod, prompt, SISTEMA, 0.2, 2500)      # senza la catena di riserva, che passa da NVIDIA
        try: return f.result(timeout=sec)
        except CF.TimeoutError: return {'errore': f'{prov} lento (oltre {sec} s)'}
        finally: ex.shutdown(wait=False)
    r = llm('gemini', 'gemini-3.5-flash-lite', 60)
    if r.get('errore'):
        r = llm('gemini', 'gemini-3.5-flash', 45)
    print(f'[vgdv] risposta in {time.time() - t0:.1f}s', r.get('errore'), flush=True)
    if citati: mem['ultimo'] = citati[0]['ipa']
    st[str(chat)] = mem; _salva_stato(st)
    return {'testo': r.get('testo') or ('Non riesco a rispondere ora: ' + str(r.get('errore'))), 'azioni': azioni, 'comune': mem.get('ultimo')}


SIGLE_LAVORO = ('Consip, MePA, POD, PDR, PUN, SIOPE, ANAC, CIG, CUP, RUP, PEC, IPA, determina, delibera, giunta, consiglio comunale, '
                'ragioneria, ufficio tecnico, responsabile del servizio, bolletta, fattura, kWh, kW, F1 F2 F3, Econenergia, Realized')
PEZZO_SECONDI = 8 * 60          # v2.35.0: oltre 8 minuti il vocale si divide in pezzi e si trascrive un pezzo alla volta


def prompt_trascrizione(contesto=''):
    """funzione pura: istruzioni per la trascrizione con il dizionario del lavoro (nomi dei Comuni e delle persone già incontrate)"""
    return ('Trascrivi fedelmente in italiano, parola per parola, questo messaggio vocale di Vincenzo, tecnico commerciale di Realized '
            '(energia per i Comuni). Non riassumere e non aggiungere nulla. Punteggiatura e a capo tra un argomento e l\'altro; '
            'numeri, date, orari, importi e telefoni in cifre; le parole incomprensibili scrivile [incomprensibile].\n'
            'Parole del lavoro da scrivere giuste: ' + SIGLE_LAVORO + '.' +
            (('\nNomi probabili (Comuni e persone): ' + contesto[:1500] + '.') if contesto else '') +
            '\nRispondi solo con la trascrizione, senza introduzioni.')


def _pezzi_audio(dati_audio, mime, durata):
    """vocale lungo -> pezzi da PEZZO_SECONDI (ffmpeg, senza ricodificare); se ffmpeg manca o fallisce, un pezzo solo"""
    if not durata or durata <= PEZZO_SECONDI + 30:
        return [(dati_audio, mime)]
    import subprocess, tempfile, glob
    ext = 'ogg' if 'ogg' in (mime or '') else ((mime or 'audio/ogg').split('/')[-1][:5] or 'ogg')
    try:
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, 'tutto.' + ext); open(src, 'wb').write(dati_audio)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-f', 'segment', '-segment_time', str(PEZZO_SECONDI),
                            '-c', 'copy', os.path.join(d, 'pezzo%03d.' + ext)], timeout=120, check=True)
            out = [(open(f, 'rb').read(), mime) for f in sorted(glob.glob(os.path.join(d, 'pezzo*.' + ext)))]
            return out or [(dati_audio, mime)]
    except Exception as e:
        print('[vgdv] divisione del vocale non riuscita, lo mando intero:', e, flush=True)
        return [(dati_audio, mime)]


def trascrivi(dati_audio, mime='audio/ogg', durata=0, contesto=''):
    """v2.35.0: prima il limite era 800 token (circa 3-4 minuti di parlato): i vocali lunghi perdevano la fine.
    Ora 8192 token per pezzo e i vocali oltre 8 minuti si dividono in pezzi."""
    S = sys.modules['__main__']
    pezzi = _pezzi_audio(dati_audio, mime, durata); testi = []; t0 = time.time()
    for k, (a, m) in enumerate(pezzi):
        r = S.llm_genera('gemini', '', prompt_trascrizione(contesto) + (('\n(Parte %d di %d del vocale.)' % (k + 1, len(pezzi))) if len(pezzi) > 1 else ''),
                         '', 0, 8192, immagini=[{'tipo': m, 'dati': base64.b64encode(a).decode('ascii')}])
        t = (r.get('testo') or '').strip()
        if not t:
            if not testi: return '', r.get('errore')
            testi.append('[parte %d non trascritta: %s]' % (k + 1, str(r.get('errore') or '')[:80])); continue
        testi.append(t)
    print('[vgdv] trascrizione: %d pezzi, %ds di audio, %.1fs' % (len(pezzi), durata or 0, time.time() - t0), flush=True)
    return '\n\n'.join(testi), None
