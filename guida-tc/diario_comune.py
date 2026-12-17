"""VinS Realized · DIARIO DI OGNI COMUNE (v2.37.0, 17/12/2026).
Una cronologia per Comune, costruita a ogni richiesta (nessun archivio nuovo, nulla si riscrive) da:
- note del diario (vocali e testi, anche da confermare) e attività della pratica (realized-pipeline.json);
- azioni fatte, cose da fare e call to action ancora aperte (= prossimi passi, «in attesa del Comune»);
- mail e WhatsApp in entrata e in uscita già salvati dal 9903 (conversazioni.json), abbinati al Comune
  dai recapiti della rubrica (mail, PEC, dominio del Comune, telefoni) e dai telefoni delle persone citate nelle note;
- persone incontrate (rubrica automatica: nome, ruolo, telefono, quando citate la prima e l'ultima volta).
Le telefonate NON si leggono da sole (iPhone non dà il registro chiamate): entrano solo se dettate in una nota.
Pagina: /diario-comune/<ipa> sul 9903 · Telegram: /diario <Comune>."""
import json, os, re, datetime, unicodedata, html as H
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
GENERICI = {'gmail.com', 'libero.it', 'hotmail.it', 'hotmail.com', 'yahoo.it', 'yahoo.com', 'outlook.it', 'outlook.com', 'virgilio.it', 'alice.it', 'tiscali.it',
            'icloud.com', 'live.it', 'pec.it', 'legalmail.it', 'arubapec.it', 'postecert.it', 'pec.libero.it', 'cert.legalmail.it', 'pec.comune.it', 'asmepec.it', 'pecveneto.it'}
RX_MAIL = re.compile(r'[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+')
RX_TEL = re.compile(r'(?:\+?39[\s.\-]?)?(?:0\d|3\d\d)[\d\s.\-/]{5,12}\d')


def _j(nome, d):
    try: return json.load(open(os.path.join(DATI, nome), encoding='utf-8'))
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


def costruisci(ipa, note, pipeline_voce, conversazioni, voce_rubrica):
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
    legate = {n.get('id') for n in mie}
    for a in (pipeline_voce or {}).get('attivita') or []:
        if a.get('idNota') in legate: continue
        ev.append({'data': a.get('data', ''), 'ora': a.get('ora', ''), 'canale': 'pratica', 'tipo': a.get('tipo', ''), 'testo': (a.get('esito') or '')[:400]})
    canali = {'email': 'mail', 'whatsapp': 'whatsapp', 'sms': 'sms'}
    for cv in conversazioni:
        if cv.get('canale') not in canali or not abbina(cv, R): continue
        for m in cv.get('messaggi') or []:
            d, o = _quando(m.get('quando'))
            entrata = m.get('da') == 'cliente'
            ev.append({'data': d, 'ora': o, 'canale': canali[cv['canale']], 'tipo': 'entrata' if entrata else 'uscita',
                       'testo': ('⬅️ da ' if entrata else '➡️ a ') + str(cv.get('nomeContatto') or cv.get('contatto') or '') + ': ' +
                                ((m.get('oggetto') + ' · ') if m.get('oggetto') else '') + re.sub(r'\s+', ' ', str(m.get('testo') or ''))[:200]})
    ev.sort(key=lambda e: (e['data'], e['ora']), reverse=True)
    aperte = []
    for n in mie:
        for a in n.get('azioni') or []:
            if a.get('stato') in ('proposta', 'confermata'): aperte.append(dict(a, nota=n.get('id')))
    aperte.sort(key=lambda a: a.get('scadenza') or '9999')
    pv = pipeline_voce or {}
    return {'ipa': ipa, 'fase': pv.get('fase', ''), 'prossima': pv.get('prossima', ''), 'eventi': ev, 'persone': gente,
            'da_fare': [a for a in aperte if a.get('tipo') != 'call_to_action'], 'in_attesa': [a for a in aperte if a.get('tipo') == 'call_to_action'],
            'recapiti': {'mail': len(R['mail']), 'domini': sorted(R['domini']), 'telefoni': len(R['tel'])},
            'ultimo_contatto': next((e['data'] for e in ev if e['canale'] in ('nota', 'mail', 'whatsapp', 'pratica')), '')}


def carica(ipa):
    import diario_realized as DR
    voce = next((c for c in _j('rubrica-comuni.json', {'comuni': []}).get('comuni', []) if c.get('ipa') == ipa), {})
    P = _j('realized-pipeline.json', {}); pv = P.get('pr-ipa-' + ipa) or P.get(voce.get('id', '')) or {}
    D = costruisci(ipa, DR.carica(), pv, _j('conversazioni.json', []), voce)
    D['nome'] = DR.nome_comune(ipa); return D


def _scad(a): return (' · entro %s/%s' % (a['scadenza'][8:], a['scadenza'][5:7])) if a.get('scadenza') else ' · da destinarsi'


def testo_tg(D, n=15):
    L = ['📒 Diario di %s' % D['nome']]
    if D['fase'] or D['prossima']: L.append('Fase: %s%s' % (D['fase'].replace('_', ' ') or '—', (' · prossimo passo: ' + D['prossima']) if D['prossima'] else ''))
    if D['ultimo_contatto']: L.append('Ultimo contatto: %s/%s/%s' % (D['ultimo_contatto'][8:], D['ultimo_contatto'][5:7], D['ultimo_contatto'][:4]))
    if D['da_fare']: L += ['', '📌 Da fare:'] + ['- ' + a.get('testo', '') + _scad(a) for a in D['da_fare'][:8]]
    if D['in_attesa']: L += ['', '📣 Call to action / in attesa del Comune:'] + ['- ' + a.get('testo', '') + _scad(a) for a in D['in_attesa'][:8]]
    if D['persone']: L += ['', '👤 Persone:'] + ['- %s%s%s' % (p['nome'], (' · ' + p['ruolo']) if p['ruolo'] else '', (' · ☎ ' + p['telefono']) if p['telefono'] else '') for p in D['persone'][:8]]
    IC = {'nota': '📝', 'fatto': '✔️', 'pratica': '🗂', 'mail': '✉️', 'whatsapp': '💬', 'sms': '💬'}
    if D['eventi']:
        L += ['', '🕰 Ultimi eventi:'] + ['%s %s/%s %s' % (IC.get(e['canale'], '•'), e['data'][8:], e['data'][5:7], e['testo'][:160]) for e in D['eventi'][:n]]
    else: L += ['', 'Nessun evento ancora: dopo un incontro o una telefonata manda un vocale col nome del Comune.']
    return '\n'.join(L)


def pagina(D):
    e = lambda x: H.escape(str(x or ''))
    IC = {'nota': '📝 Nota', 'fatto': '✔️ Fatto', 'pratica': '🗂 Pratica', 'mail': '✉️ Mail', 'whatsapp': '💬 WhatsApp', 'sms': '💬 SMS'}
    righe = ''.join('<tr><td>%s/%s/%s %s</td><td>%s</td><td>%s</td></tr>' % (e(x['data'][8:]), e(x['data'][5:7]), e(x['data'][:4]), e(x['ora']), IC.get(x['canale'], e(x['canale'])), e(x['testo'])) for x in D['eventi'])
    li = lambda L: ('<ul>' + ''.join('<li>%s%s</li>' % (e(a.get('testo')), e(_scad(a))) for a in L) + '</ul>') if L else '<p class="v">Niente.</p>'
    pers = ''.join('<li><b>%s</b>%s%s · citata %d volte, l’ultima il %s</li>' % (e(p['nome']), (' · ' + e(p['ruolo'])) if p['ruolo'] else '', (' · ☎ ' + e(p['telefono'])) if p['telefono'] else '', p['volte'], e(p['ultima'])) for p in D['persone'])
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Diario di %s</title>'
            '<style>body{font:15px/1.5 system-ui,sans-serif;background:#f7f7f5;color:#1d1d1b;max-width:960px;margin:auto;padding:14px}h1{font-size:22px}h2{font-size:17px;margin-top:20px}'
            'table{border-collapse:collapse;width:100%%;background:#fff}td{border-bottom:1px solid #e3e3e3;padding:6px;vertical-align:top}td:first-child{white-space:nowrap}.v{color:#555}'
            '.box{background:#fff;border:1px solid #ddd;border-radius:10px;padding:10px 14px}</style></head><body>'
            '<h1>📒 Diario di %s</h1><div class="box">Fase: <b>%s</b>%s · ultimo contatto: %s<br><span class="v">Recapiti usati per abbinare mail e WhatsApp: %d mail, %d telefoni%s. '
            'Le telefonate entrano solo se le detti in una nota.</span></div>'
            '<h2>📌 Da fare</h2>%s<h2>📣 Call to action / in attesa del Comune</h2>%s<h2>👤 Persone</h2>%s<h2>🕰 Cronologia (%d)</h2>%s</body></html>'
            % (e(D['nome']), e(D['nome']), e(D['fase'].replace('_', ' ') or '—'), (' · prossimo passo: ' + e(D['prossima'])) if D['prossima'] else '', e(D['ultimo_contatto'] or '—'),
               D['recapiti']['mail'], D['recapiti']['telefoni'], (' · domini ' + e(', '.join(D['recapiti']['domini']))) if D['recapiti']['domini'] else '',
               li(D['da_fare']), li(D['in_attesa']), ('<ul>' + pers + '</ul>') if pers else '<p class="v">Nessuna persona ancora.</p>', len(D['eventi']),
               ('<table>' + righe + '</table>') if righe else '<p class="v">Nessun evento.</p>'))
