"""Report giornaliero: tutto quello che e' stato fatto o inserito in un giorno.

Nessuna fonte nuova: legge i dati che la dashboard gia' scrive (note sui clienti,
esiti sui possibili clienti, recap pianificati, messaggi, agenda, domande all'assistente)
e li mette in ordine. Salva in dati/report-giornalieri/AAAA-MM-GG.md (+ .json).
"""
import os, re, json, datetime

REGISTRO_VERSIONE = 1
TIPI_NOTA = {'telefonata': 'Telefonata', 'incontro': 'Incontro', 'sopralluogo': 'Sopralluogo',
             'mail': 'Mail', 'whatsapp': 'WhatsApp', 'nota': 'Nota'}


def _leggi(percorso, default):
    try:
        with open(percorso, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def _giorno_locale(iso):
    """Data locale (AAAA-MM-GG) di un timestamp ISO; i 'Z' sono UTC e vanno convertiti."""
    if not iso:
        return ''
    try:
        if iso.endswith('Z') or re.search(r'[+-]\d\d:\d\d$', iso):
            d = datetime.datetime.fromisoformat(iso.replace('Z', '+00:00'))
            return d.astimezone().strftime('%Y-%m-%d')
        return iso[:10]
    except Exception:
        return iso[:10]


def _ora_locale(iso):
    try:
        if iso.endswith('Z') or re.search(r'[+-]\d\d:\d\d$', iso):
            return datetime.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone().strftime('%H:%M')
        return iso[11:16]
    except Exception:
        return ''


def raccogli(dati_dir, giorno):
    R = lambda f, d: _leggi(os.path.join(dati_dir, f), d)
    clienti = R('clienti.json', [])
    clienti = clienti.get('clienti', []) if isinstance(clienti, dict) else clienti
    per_id = {c.get('id'): c for c in clienti}
    out = {'giorno': giorno, 'contatti': [], 'esitiProspetti': [], 'azioniProgrammate': [],
           'recapProgrammati': [], 'messaggiInviati': [], 'messaggiRicevuti': [],
           'agendaChiusa': [], 'clientiNuovi': [], 'domandeAssistente': []}

    # note sui clienti: chiamate, incontri, ecc. inseriti quel giorno
    for c in clienti:
        for n in c.get('seguiti') or []:
            inserita = _giorno_locale(n.get('creato', ''))
            if inserita != giorno:
                continue
            out['contatti'].append({
                'cliente': c.get('nome', ''), 'tipo': TIPI_NOTA.get(n.get('tipo'), n.get('tipo') or 'Nota'),
                'quando': (n.get('data') or '') + (' ' + n['ora'] if n.get('ora') else ''),
                'ore': _ora_locale(n.get('creato', '')), 'esito': n.get('esito') or '',
                'testo': (n.get('testo') or '').strip(), 'sottoprodotti': n.get('sottoprodotti') or [],
                'fase': n.get('fasePiramide') or ''})
            for a in n.get('azioni') or []:
                out['azioniProgrammate'].append({'cliente': c.get('nome', ''), 'testo': a.get('testo', ''),
                                                 'data': a.get('data', ''), 'ora': a.get('ora', '')})
        if _giorno_locale(c.get('creato', '')) == giorno:
            out['clientiNuovi'].append({'nome': c.get('nome', ''), 'ruolo': c.get('ruolo', '')})

    # esiti sui possibili clienti (telefonate a freddo)
    pr = R('prospetti.json', {})
    for p in (pr.get('prospetti') if isinstance(pr, dict) else pr) or []:
        for s in p.get('storia') or []:
            if (s.get('data') or '')[:10] == giorno:
                out['esitiProspetti'].append({'nome': p.get('nome', ''), 'esito': s.get('esito', ''),
                                              'nota': s.get('nota', '')})

    # recap / comunicazioni programmate quel giorno
    for r in R('comunicazioni_pianificate.json', []):
        if _giorno_locale(r.get('creata', '')) == giorno:
            out['recapProgrammati'].append({'titolo': r.get('titolo', ''), 'perIl': r.get('quando', ''),
                                            'urgenza': r.get('urgenza', ''), 'fatto': bool(r.get('fatto'))})

    # messaggi WhatsApp e mail
    for conv in R('conversazioni.json', []):
        nome = conv.get('nomeContatto') or (per_id.get(conv.get('clienteId')) or {}).get('nome') or conv.get('contatto', '')
        for m in conv.get('messaggi') or []:
            if _giorno_locale(m.get('quando', '')) != giorno:
                continue
            voce = {'contatto': nome, 'canale': conv.get('canale', ''), 'ore': _ora_locale(m.get('quando', '')),
                    'oggetto': m.get('oggetto', ''), 'testo': (m.get('testo') or '').strip()[:140]}
            (out['messaggiInviati'] if m.get('da') == 'io' else out['messaggiRicevuti']).append(voce)

    # agenda: impegni chiusi in giornata
    ag = R('agenda.json', {})
    titoli = {v.get('id'): v.get('t', '') for v in ag.get('voci') or []}
    for chiave, il in (ag.get('fatte') or {}).items():
        if il == giorno:
            out['agendaChiusa'].append({'titolo': titoli.get(chiave.split('|')[0], chiave), 'esito': 'fatto'})
    for chiave, ch in (ag.get('chiusure') or {}).items():
        if isinstance(ch, dict) and (ch.get('il') or '')[:10] == giorno:
            out['agendaChiusa'].append({'titolo': titoli.get(chiave.split('|')[0], chiave),
                                        'esito': ch.get('esito', ''), 'nota': ch.get('nota', '')})

    # domande fatte all'assistente
    for d in R('domande.json', []):
        if (d.get('quando') or '')[:10] == giorno and not (d.get('domanda') or '').startswith('['):
            out['domandeAssistente'].append((d.get('domanda') or '')[:120])
    return out


def _data_it(g):
    return datetime.date.fromisoformat(g).strftime('%d/%m/%Y')


def testo_md(rep):
    g = rep['giorno']
    tot = sum(len(v) for k, v in rep.items() if isinstance(v, list))
    L = ['# Report attività · %s' % _data_it(g), '']
    if not tot:
        return '\n'.join(L + ['Nessuna attività registrata in dashboard per questo giorno.', ''])
    ct = rep['contatti']
    tel = sum(1 for x in ct if x['tipo'] == 'Telefonata')
    L += ['**In sintesi:** %d chiamate/contatti inseriti (di cui %d telefonate), %d esiti su possibili clienti, '
          '%d azioni programmate, %d recap programmati, %d messaggi inviati e %d ricevuti, %d impegni chiusi.'
          % (len(ct), tel, len(rep['esitiProspetti']), len(rep['azioniProgrammate']), len(rep['recapProgrammati']),
             len(rep['messaggiInviati']), len(rep['messaggiRicevuti']), len(rep['agendaChiusa'])), '']

    def sez(titolo, righe):
        if righe:
            L.extend(['## %s (%d)' % (titolo, len(righe))] + righe + [''])

    sez('Chiamate e contatti inseriti', [
        '- %s **%s** — %s%s%s%s' % (x['ore'] or '', x['tipo'], x['cliente'],
                                     (' · ' + x['esito']) if x['esito'] else '',
                                     (' — ' + x['testo'][:160]) if x['testo'] else '',
                                     (' [' + ', '.join(x['sottoprodotti']) + ']') if x['sottoprodotti'] else '')
        for x in sorted(ct, key=lambda x: x['ore'])])
    sez('Esiti sui possibili clienti', ['- %s — %s%s' % (x['nome'], x['esito'], (' · ' + x['nota']) if x['nota'] else '')
                                       for x in rep['esitiProspetti']])
    sez('Azioni programmate (da fare)', ['- %s — %s%s' % (x['cliente'], x['testo'] or 'seguito',
                                                         (' · per il ' + x['data'] + (' ' + x['ora'] if x['ora'] else '')) if x['data'] else '')
                                        for x in rep['azioniProgrammate']])
    sez('Recap e comunicazioni programmate', ['- %s · per il %s%s%s' % (x['titolo'], x['perIl'],
                                                                       (' · ' + x['urgenza']) if x['urgenza'] else '',
                                                                       ' · fatto' if x['fatto'] else '')
                                             for x in rep['recapProgrammati']])
    sez('Messaggi inviati', ['- %s %s → %s%s' % (x['ore'], x['canale'], x['contatto'],
                                                (' · ' + x['oggetto']) if x['oggetto'] else '') for x in rep['messaggiInviati']])
    sez('Messaggi ricevuti', ['- %s %s da %s%s' % (x['ore'], x['canale'], x['contatto'],
                                                  (' · ' + x['oggetto']) if x['oggetto'] else '') for x in rep['messaggiRicevuti']])
    sez('Impegni d’agenda chiusi', ['- %s (%s)%s' % (x['titolo'], x['esito'], (' · ' + x['nota']) if x.get('nota') else '')
                                   for x in rep['agendaChiusa']])
    sez('Nuovi clienti in anagrafica', ['- %s (%s)' % (x['nome'], x['ruolo']) for x in rep['clientiNuovi']])
    sez('Domande all’assistente', ['- ' + q for q in rep['domandeAssistente']])
    return '\n'.join(L)


def genera(dati_dir, giorno=None, salva=False):
    giorno = giorno or datetime.date.today().isoformat()
    rep = raccogli(dati_dir, giorno)
    md = testo_md(rep)
    if salva:
        cart = os.path.join(dati_dir, 'report-giornalieri')
        os.makedirs(cart, exist_ok=True)
        with open(os.path.join(cart, giorno + '.md'), 'w', encoding='utf-8') as f:
            f.write(md + '\n')
        with open(os.path.join(cart, giorno + '.json'), 'w', encoding='utf-8') as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    return {'giorno': giorno, 'report': rep, 'testo': md}


def giorno_chiesto(domanda):
    """Riconosce «elenca le attività svolte oggi / ieri / report giornaliero» e ne ricava il giorno.
    Restituisce la data ISO oppure None se la domanda è un'altra."""
    d = (domanda or '').lower()
    if re.search(r'devo fare|da fare|dovr|prossim|programma(re|mi)|pianific', d):
        return None
    passato = r'svolt|fatt[eoai]\b|eseguit|inserit|registrat|report giornalier|resoconto|cosa ho fatto|che ho fatto|riepilogo'
    if not (re.search(passato, d) and re.search(r'attivit|chiamate|telefonate|report|riepilogo|resoconto|cosa ho|che ho|giornata|lavoro', d)):
        return None
    oggi = datetime.date.today()
    if 'ieri' in d:
        return (oggi - datetime.timedelta(days=1)).isoformat()
    m = re.search(r'(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?', d)
    if m:
        a = int(m.group(3) or oggi.year); a += 2000 if a < 100 else 0
        try:
            return datetime.date(a, int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None
    return oggi.isoformat()
