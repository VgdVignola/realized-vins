"""VinS Realized · DIARIO DI OGNI COMUNE (v2.37.0, 17/12/2026).
Una cronologia per Comune, costruita a ogni richiesta (nessun archivio nuovo, nulla si riscrive) da:
- note del diario (vocali e testi, anche da confermare) e attività della pratica (realized-pipeline.json);
- azioni fatte, cose da fare e call to action ancora aperte (= prossimi passi, «in attesa del Comune»);
- mail e WhatsApp in entrata e in uscita già salvati dal 9903 (conversazioni.json), abbinati al Comune
  dai recapiti della rubrica (mail, PEC, dominio del Comune, telefoni) e dai telefoni delle persone citate nelle note;
- attività registrate con «＋ Attività» (clienti.json, passate dal 9903) e storia di «Comuni del mese» (comuni-mese.json), dalla v2.53.0;
- persone incontrate (rubrica automatica: nome, ruolo, telefono, quando citate la prima e l'ultima volta).
Le telefonate NON si leggono da sole (iPhone non dà il registro chiamate): entrano se registrate con «＋ Attività» o dettate in una nota.
Pagina: /diario-comune/<ipa> sul 9903 · Telegram: /diario <Comune>."""
import json, os, re, datetime, unicodedata, html as H
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
GENERICI = {'gmail.com', 'libero.it', 'hotmail.it', 'hotmail.com', 'yahoo.it', 'yahoo.com', 'outlook.it', 'outlook.com', 'virgilio.it', 'alice.it', 'tiscali.it',
            'icloud.com', 'live.it', 'pec.it', 'legalmail.it', 'arubapec.it', 'postecert.it', 'pec.libero.it', 'cert.legalmail.it', 'pec.comune.it', 'asmepec.it', 'pecveneto.it'}
RX_MAIL = re.compile(r'[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+')
RX_TEL = re.compile(r'(?:\+?39[\s.\-]?)?(?:0\d|3\d\d)[\d\s.\-/]{5,12}\d')


def _j(nome, d):
    try: return json.load(open(os.path.join(DATI, nome), encoding='utf-8'))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, nome), d)
    except Exception: return d


def norm(t):
    t = unicodedata.normalize('NFD', str(t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', t)).strip()


def cifre(t):
    """ultime 9 cifre: stesso numero scritto con o senza +39, spazi o trattini"""
    d = re.sub(r'\D', '', str(t or '')); return d[-9:] if len(d) >= 8 else ''


def recapiti(voce, extra_tel=()):
    """funzione pura: tutte le mail, i domini propri del Comune e i telefoni trovati (a qualunque profondità) nella voce di rubrica"""
    mail, tel = set(), {cifre(x) for x in extra_tel if cifre(x)}

    def giro(x):
        if isinstance(x, dict): [giro(v) for v in x.values()]
        elif isinstance(x, list): [giro(v) for v in x]
        elif isinstance(x, str):
            for m in RX_MAIL.findall(x): mail.add(m.lower())
            for t in RX_TEL.findall(x):
                if cifre(t): tel.add(cifre(t))
    giro(voce)
    domini = {m.split('@', 1)[1] for m in mail} - GENERICI
    domini = {d for d in domini if not re.match(r'^(pec|cert|postacert|legalmail|arubapec)\.', d) or 'comune' in d}
    return {'mail': mail, 'domini': domini, 'tel': tel}


def abbina(conv, R):
    """funzione pura: la conversazione (mail o WhatsApp) è di questo Comune?"""
    c = str(conv.get('contatto') or '').lower()
    if '@' in c:
        return c in R['mail'] or c.split('@', 1)[1] in R['domini']
    return bool(cifre(c)) and cifre(c) in R['tel']


def _quando(q):
    """(data, ora) locali da ISO, epoch o testo"""
    try:
        if isinstance(q, (int, float)) or re.fullmatch(r'\d{10,13}', str(q or '')):
            n = float(q); t = datetime.datetime.fromtimestamp(n / 1000 if n > 1e11 else n)
        else:
            t = datetime.datetime.fromisoformat(str(q).replace('Z', '+00:00'))
            if t.tzinfo: t = t.astimezone().replace(tzinfo=None)
        return t.date().isoformat(), t.strftime('%H:%M')
    except (ValueError, TypeError, OSError):
        return (str(q or '')[:10], '')


def persone(note):
    """funzione pura: rubrica delle persone citate nelle note (senza doppioni per nome)"""
    P = {}
    for n in sorted(note, key=lambda x: x.get('ts') or x.get('data') or ''):
        for p in n.get('persone') or []:
            k = norm(p.get('nome'))
            if not k: continue
            x = P.setdefault(k, {'nome': p.get('nome', '').strip(), 'ruolo': '', 'telefono': '', 'prima': n.get('data', ''), 'ultima': n.get('data', ''), 'volte': 0})
            x['volte'] += 1; x['ultima'] = n.get('data', '') or x['ultima']
            if p.get('ruolo'): x['ruolo'] = p['ruolo']
            if p.get('telefono'): x['telefono'] = p['telefono']
    return sorted(P.values(), key=lambda x: x['ultima'], reverse=True)


TIPI_ATT = {'telefonata': '📞 Telefonata', 'incontro': '🤝 Incontro', 'whatsapp': '💬 WhatsApp', 'mail': '✉️ Mail', 'nota': '📝 Nota'}
ESITI_ATT = {'parlato': 'parlato', 'non_risponde': 'non risponde', 'segreteria': 'segreteria / collaboratore', 'numero_errato': 'numero errato'}


def comune_del_cliente(c, comuni):
    """funzione pura: ipa del Comune a cui appartiene un contatto di «＋ Attività», '' se non è certo.
    Vale il codice IPA; altrimenti il nome («Comune di X», «Comune di X (PR) - ufficio», oppure solo «X»). Omonimi senza provincia: ''."""
    cod = str((c.get('extra') or {}).get('codiceIPA') or c.get('ipa') or '').lower()
    if not cod and str(c.get('id') or '').startswith('pr-ipa-'): cod = str(c['id'])[7:].lower()
    if cod:
        return next((k['ipa'] for k in comuni if k['ipa'].lower() == cod), '')
    _n = lambda k: k.get('_n') or norm(k['nome'])
    nome = norm(c.get('nome')); m = re.search(r'\bcomune d(?:i|el|ella|ell) (.+)$', nome)
    resto = m.group(1) if m else nome
    if not resto: return ''
    if m: tr = [k for k in comuni if (resto + ' ').startswith(_n(k) + ' ')]
    else: tr = [k for k in comuni if resto in (_n(k), _n(k) + ' ' + str(k.get('prov') or '').lower())]
    if not tr: return ''
    lung = max(len(_n(k)) for k in tr); tr = [k for k in tr if len(_n(k)) == lung]      # «Marano di Napoli» prima di «Marano»
    if len(tr) > 1:
        coda = (resto[lung:] + ' ' + str(c.get('provincia') or c.get('zona') or '')).lower().split()
        tr = [k for k in tr if str(k.get('prov') or '').lower() in coda]
    return tr[0]['ipa'] if len(tr) == 1 else ''


def attivita_per_comune(clienti, comuni):
    """funzione pura: {ipa: {'eventi': [...], 'aperte': [...]}} dalle attività registrate, dalla più recente"""
    out = {}; comuni = [dict(k, _n=norm(k['nome'])) for k in comuni]      # nomi preparati una volta: i Comuni sono quasi 8.000
    for c in clienti or []:
        if not isinstance(c, dict) or not c.get('seguiti'): continue
        ipa = comune_del_cliente(c, comuni)
        if not ipa: continue
        r = out.setdefault(ipa, {'eventi': [], 'aperte': []})
        for n in c['seguiti']:
            t = n.get('tipo') or 'nota'; es = n.get('esito') or ''
            testo = ' · '.join(x for x in (ESITI_ATT.get(es, es), re.sub(r'\s+', ' ', str(n.get('testo') or ''))[:400]) if x)
            r['eventi'].append({'data': n.get('data', ''), 'ora': n.get('ora', ''), 'canale': 'attivita', 'tipo': t, 'esito': es, 'testo': TIPI_ATT.get(t, t) + (': ' + testo if testo else ''),
                                'messaggio': str((n.get('messaggio') or {}).get('testo') or (n.get('testo') if t in ('whatsapp', 'mail') else '') or '')})
            for a in n.get('azioni') or []:
                if not a.get('fatto'): r['aperte'].append({'testo': a.get('testo', ''), 'scadenza': a.get('data', ''), 'tipo': 'attivita', 'stato': 'confermata'})
    for r in out.values(): r['eventi'].sort(key=lambda e: (e['data'], e['ora']), reverse=True)
    return out


def storia_mese(mesi, ipa):
    """funzione pura: passaggi di «Comuni del mese» di un Comune (la storia riportata da un mese all'altro si conta una volta)"""
    ev, visti = [], set()
    for M in sorted(mesi or {}):
        for s in ((mesi[M].get('comuni') or {}).get(ipa) or {}).get('storia') or []:
            k = (s.get('data'), s.get('evento'), s.get('esito'), s.get('nota'))
            if k in visti: continue
            visti.add(k); ev.append({'data': s.get('data', ''), 'ora': '', 'canale': 'percorso', 'tipo': 'comuni del mese',
                                     'testo': ' · '.join(str(x) for x in (s.get('evento'), s.get('esito'), s.get('nota')) if x)[:400]})
    return ev


def costruisci(ipa, note, pipeline_voce, conversazioni, voce_rubrica, attivita=None, mesi=None, extra=None):
    """funzione pura: tutto il diario del Comune"""
    mie = [n for n in note if ipa in (n.get('comuni') or [])]
    gente = persone(mie)
    R = recapiti(voce_rubrica, [p['telefono'] for p in gente if p.get('telefono')])
    ev = []
    for n in mie:
        ev.append({'data': n.get('data', ''), 'ora': n.get('ora', ''), 'canale': 'nota', 'tipo': n.get('tipo', ''),
                   'testo': (n.get('riassunto') or '')[:400] + (' (da confermare)' if n.get('stato') == 'da_confermare' else '')})
        for a in n.get('azioni') or []:
            if a.get('stato') == 'fatta' and a.get('chiusa'):
                ev.append({'data': a['chiusa'], 'ora': '', 'canale': 'fatto', 'tipo': 'azione', 'testo': a.get('testo', '')})
    legate = {n.get('id') for n in mie}; pratica_aperte = []
    for a in (pipeline_voce or {}).get('attivita') or []:
        if a.get('idNota') in legate: continue
        testo = ' · '.join(str(x) for x in (a.get('tipo'), a.get('chi'), a.get('esito')) if x)[:400]
        if a.get('fatto') is False: pratica_aperte.append({'testo': testo, 'scadenza': a.get('data', ''), 'tipo': 'attivita', 'stato': 'confermata'}); continue      # v2.55.0: non ancora fatta
        ev.append({'data': a.get('data', ''), 'ora': a.get('ora', ''), 'canale': 'pratica', 'tipo': a.get('tipo', ''), 'testo': testo})
    canali = {'email': 'mail', 'whatsapp': 'whatsapp', 'sms': 'sms'}
    for cv in conversazioni:
        if cv.get('canale') not in canali or not abbina(cv, R): continue
        for m in cv.get('messaggi') or []:
            d, o = _quando(m.get('quando'))
            entrata = m.get('da') == 'cliente'
            ev.append({'data': d, 'ora': o, 'canale': canali[cv['canale']], 'tipo': 'entrata' if entrata else 'uscita',
                       'testo': ('⬅️ da ' if entrata else '➡️ a ') + str(cv.get('nomeContatto') or cv.get('contatto') or '') + ': ' +
                                ((m.get('oggetto') + ' · ') if m.get('oggetto') else '') + re.sub(r'\s+', ' ', str(m.get('testo') or ''))[:200]})
    att = attivita or {'eventi': [], 'aperte': []}
    for x in att['eventi']:
        # un messaggio già presente tra le conversazioni non si scrive due volte
        capo = norm(x.get('messaggio'))[:40]
        if x['tipo'] in ('whatsapp', 'mail') and capo and any(e['canale'] == x['tipo'] and e['data'] == x['data'] and capo in norm(e['testo']) for e in ev): continue
        ev.append({k: v for k, v in x.items() if k != 'messaggio'})
    ev += storia_mese(mesi, ipa) + list(extra or [])
    ev.sort(key=lambda e: (e['data'], e['ora']), reverse=True)
    aperte = list(att['aperte']) + pratica_aperte
    for n in mie:
        for a in n.get('azioni') or []:
            if a.get('stato') in ('proposta', 'confermata'): aperte.append(dict(a, nota=n.get('id')))
    aperte.sort(key=lambda a: a.get('scadenza') or '9999')
    pv = pipeline_voce or {}; fase = pv.get('fase', '')
    # la fase si legge anche dai «Comuni del mese»: si mostrano tutte e due, perché sono due archivi diversi
    ultimo = next((M for M in sorted(mesi or {}, reverse=True) if ipa in (mesi[M].get('comuni') or {})), None)
    if ultimo:
        r = mesi[ultimo]['comuni'][ipa]
        fase = ' · '.join(x for x in (fase, 'Comuni del mese %s: %s' % (ultimo, 'fase %s di 4' % r.get('fase') if r.get('stato') == 'attivo' else r.get('stato', ''))) if x)
    return {'ipa': ipa, 'fase': fase, 'prossima': pv.get('prossima', ''), 'note_pratica': pv.get('note') or '', 'eventi': ev, 'persone': gente,
            'da_fare': [a for a in aperte if a.get('tipo') != 'call_to_action'], 'in_attesa': [a for a in aperte if a.get('tipo') == 'call_to_action'],
            'recapiti': {'mail': len(R['mail']), 'domini': sorted(R['domini']), 'telefoni': len(R['tel'])},
            'ultimo_contatto': next((e['data'] for e in ev if e['canale'] in ('nota', 'mail', 'whatsapp', 'pratica', 'attivita') and e.get('esito') not in ('non_risponde', 'numero_errato')), '')}


def _solo_di(clienti, ipa, nome):
    """scarta subito i contatti che non possono essere di questo Comune: il confronto completo su 8.000 Comuni è lento"""
    n = norm(nome)
    return [c for c in clienti if isinstance(c, dict) and c.get('seguiti') and (not n or n in norm(c.get('nome')) or ipa.lower() in json.dumps([c.get('id'), c.get('ipa'), (c.get('extra') or {}).get('codiceIPA')]).lower())]


def carica(ipa, clienti=None):
    """clienti: elenco letto dal 9903 (archivio unico dei contatti); senza, il diario non ha le «＋ Attività»"""
    import diario_realized as DR, storia_comune as ST
    voce = next((c for c in _j('rubrica-comuni.json', {'comuni': []}).get('comuni', []) if c.get('ipa') == ipa), {})
    P = _j('realized-pipeline.json', {}); pv = P.get('pr-ipa-' + ipa) or P.get(voce.get('id', '')) or {}
    D = costruisci(ipa, DR.carica(), pv, _j('conversazioni.json', []), voce,
                   attivita_per_comune(_solo_di(clienti, ipa, voce.get('nome')), DR._comuni()).get(ipa) if clienti else None, _j('comuni-mese.json', {}).get('mesi'), ST.eventi(ipa, pv))
    D['nome'] = DR.nome_comune(ipa); return D


def _scad(a): return (' · entro %s/%s' % (a['scadenza'][8:], a['scadenza'][5:7])) if a.get('scadenza') else ' · da destinarsi'


def testo_tg(D, n=15):
    L = ['📒 Diario di %s' % D['nome']]
    if D['fase'] or D['prossima']: L.append('Fase: %s%s' % (D['fase'].replace('_', ' ') or '—', (' · prossimo passo: ' + D['prossima']) if D['prossima'] else ''))
    if D['ultimo_contatto']: L.append('Ultimo contatto: %s/%s/%s' % (D['ultimo_contatto'][8:], D['ultimo_contatto'][5:7], D['ultimo_contatto'][:4]))
    if D['da_fare']: L += ['', '📌 Da fare:'] + ['- ' + a.get('testo', '') + _scad(a) for a in D['da_fare'][:8]]
    if D['in_attesa']: L += ['', '📣 Call to action / in attesa del Comune:'] + ['- ' + a.get('testo', '') + _scad(a) for a in D['in_attesa'][:8]]
    if D['persone']: L += ['', '👤 Persone:'] + ['- %s%s%s' % (p['nome'], (' · ' + p['ruolo']) if p['ruolo'] else '', (' · ☎ ' + p['telefono']) if p['telefono'] else '') for p in D['persone'][:8]]
    IC = {'nota': '📝', 'fatto': '✔️', 'pratica': '🗂', 'mail': '✉️', 'whatsapp': '💬', 'sms': '💬', 'percorso': '🧭', 'attivita': '＋', 'appunto': '📝', 'variazione': '🔁', 'dato': '📊'}
    if D['eventi']:
        L += ['', '🕰 Ultimi eventi:'] + ['%s %s/%s %s' % (IC.get(e['canale'], '•'), e['data'][8:], e['data'][5:7], e['testo'][:160]) for e in D['eventi'][:n]]
    else: L += ['', 'Nessun evento ancora: dopo un incontro o una telefonata manda un vocale col nome del Comune.']
    return '\n'.join(L)


def pagina(D):
    e = lambda x: H.escape(str(x or ''))
    IC = {'nota': '📝 Nota', 'fatto': '✔️ Fatto', 'pratica': '🗂 Pratica', 'mail': '✉️ Mail', 'whatsapp': '💬 WhatsApp', 'sms': '💬 SMS', 'attivita': '＋ Attività', 'percorso': '🧭 Comuni del mese', 'appunto': '📝 Nota', 'variazione': '🔁 Variazione', 'dato': '📊 Dati pubblici'}
    righe = ''.join('<tr><td>%s/%s/%s %s</td><td>%s</td><td>%s</td></tr>' % (e(x['data'][8:]), e(x['data'][5:7]), e(x['data'][:4]), e(x['ora']), IC.get(x['canale'], e(x['canale'])), e(x['testo'])) for x in D['eventi'])
    li = lambda L: ('<ul>' + ''.join('<li>%s%s</li>' % (e(a.get('testo')), e(_scad(a))) for a in L) + '</ul>') if L else '<p class="v">Niente.</p>'
    pers = ''.join('<li><b>%s</b>%s%s · citata %d volte, l’ultima il %s</li>' % (e(p['nome']), (' · ' + e(p['ruolo'])) if p['ruolo'] else '', (' · ☎ ' + e(p['telefono'])) if p['telefono'] else '', p['volte'], e(p['ultima'])) for p in D['persone'])
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Diario di %s</title>'
            '<style>body{font:15px/1.5 system-ui,sans-serif;background:#f7f7f5;color:#1d1d1b;max-width:960px;margin:auto;padding:14px}h1{font-size:22px}h2{font-size:17px;margin-top:20px}'
            'table{border-collapse:collapse;width:100%%;background:#fff}td{border-bottom:1px solid #e3e3e3;padding:6px;vertical-align:top}td:first-child{white-space:nowrap}.v{color:#555}'
            '.box{background:#fff;border:1px solid #ddd;border-radius:10px;padding:10px 14px}</style></head><body>'
            '<h1>📒 Diario di %s</h1><div class="box">Fase: <b>%s</b>%s · ultimo contatto: %s<br><span class="v">Recapiti usati per abbinare mail e WhatsApp: %d mail, %d telefoni%s. '
            'Le telefonate entrano quando le registri con «＋ Attività» o le detti in una nota.</span></div>'
            '<h2>📌 Da fare</h2>%s<h2>📣 Call to action / in attesa del Comune</h2>%s<h2>👤 Persone</h2>%s<h2>🕰 Cronologia (%d)</h2>%s</body></html>'
            % (e(D['nome']), e(D['nome']), e(D['fase'].replace('_', ' ') or '—'), (' · prossimo passo: ' + e(D['prossima'])) if D['prossima'] else '', e(D['ultimo_contatto'] or '—'),
               D['recapiti']['mail'], D['recapiti']['telefoni'], (' · domini ' + e(', '.join(D['recapiti']['domini']))) if D['recapiti']['domini'] else '',
               li(D['da_fare']), li(D['in_attesa']), ('<ul>' + pers + '</ul>') if pers else '<p class="v">Nessuna persona ancora.</p>', len(D['eventi']),
               ('<table>' + righe + '</table>') if righe else '<p class="v">Nessun evento.</p>'))
