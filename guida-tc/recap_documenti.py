"""VinS Realized · Documenti di recap (Word, BOZZA) costruiti SOLO dalle note del diario: nessun testo inventato dal modello.
Tre tipi: giorno, settimana, Comune. Sezioni: attività per Comune · azioni nuove · chiuse · ancora da fare (da destinarsi) · eventi · note d'ufficio e generiche."""
import os, re, time, datetime
QUI = os.path.dirname(os.path.abspath(__file__))
USCITA = os.path.abspath(os.path.join(QUI, '..', 'companybrain', '08_Materiale', 'uscita', 'agente'))
GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']

def _it(d):
    try: x = datetime.date.fromisoformat(d); return '%s %02d/%02d/%d' % (GIORNI[x.weekday()], x.day, x.month, x.year)
    except Exception: return d or ''

def _doc(titolo, sotto):
    import docx
    d = docx.Document(); d.add_heading(titolo, 0)
    d.add_paragraph('BOZZA generata da VinS il %s dalle note del diario: nessun dato aggiunto, verificare prima dell’uso.' % time.strftime('%d/%m/%Y')).runs[0].italic = True
    if sotto: d.add_paragraph(sotto)
    return d

def _salva(d, nome):
    os.makedirs(USCITA, exist_ok=True); f = os.path.join(USCITA, nome); i = 2
    while os.path.exists(f): f = os.path.join(USCITA, re.sub(r'(\.docx)$', r'-%d\1' % i, nome)); i += 1
    d.save(f); return os.path.basename(f)

def _righe_azioni(d, azioni, DR, mostra_comune=True):
    for a in azioni:
        t = ('[URGENTE] ' if a.get('priorita') == 'alta' else '') + ('[Call to action] ' if a.get('tipo') == 'call_to_action' else '') + a['testo']
        if mostra_comune and a.get('comune'): t += ' · ' + DR.nome_comune(a['comune'])
        t += ' · entro %s' % _it(a['scadenza']) if a.get('scadenza') else ' · da destinarsi'
        d.add_paragraph(t, style='List Bullet')

def _attivita(d, note, DR):
    per = {}
    for r in note:
        for i in (r.get('comuni') or ['']): per.setdefault(i, []).append(r)
    for i, rr in per.items():
        d.add_heading(DR.nome_comune(i) if i else 'Senza Comune (ufficio / generale)', 2)
        for r in rr:
            d.add_paragraph('%s %s · %s' % (r.get('ora', ''), DR.TIPI.get(r.get('tipo'), r.get('tipo', '')), r.get('riassunto', '')), style='List Bullet')
            for f in r.get('fatti', []): d.add_paragraph('Fatto: ' + f['testo'], style='List Bullet 2')
            for p in r.get('persone', []): d.add_paragraph('Persona: %s%s' % (p['nome'], (' (' + p['ruolo'] + ')') if p.get('ruolo') else ''), style='List Bullet 2')
            for g in r.get('generiche', []): d.add_paragraph('Nota: ' + g['testo'], style='List Bullet 2')

def recap_giorno(data=None):
    import diario_realized as DR
    data = data or datetime.date.today().isoformat(); G = [r for r in DR.giornata(data) if r['tipo'] != 'recap']
    d = _doc('Recap della giornata · ' + _it(data), '%d note registrate.' % len(G))
    d.add_heading('Attività', 1); _attivita(d, G, DR) if G else d.add_paragraph('Nessuna nota registrata.')
    nuove = [dict(a, nota=r['id']) for r in G for a in r.get('azioni', []) if a['stato'] != 'scartata']
    d.add_heading('Azioni nate oggi', 1); _righe_azioni(d, nuove, DR) if nuove else d.add_paragraph('Nessuna.')
    chiuse = [a for r in DR.carica() for a in r.get('azioni', []) if a.get('stato') == 'fatta' and (a.get('chiusa') or '') == data]
    if chiuse: d.add_heading('Azioni chiuse oggi', 1); _righe_azioni(d, chiuse, DR)
    ap = DR.azioni_aperte(data); senza = [a for a in ap if not a['scadenza']]; con = [a for a in ap if a['scadenza']]
    d.add_heading('Con scadenza', 1); _righe_azioni(d, con, DR) if con else d.add_paragraph('Nessuna.')
    d.add_heading('Ancora da fare (da destinarsi)', 1); _righe_azioni(d, senza, DR) if senza else d.add_paragraph('Nessuna.')
    ev = [e for r in DR.carica() for e in r.get('eventi', []) if e['data'] >= data and e['stato'] != 'scartato']
    if ev:
        d.add_heading('Prossimi eventi', 1)
        for e in sorted(ev, key=lambda e: (e['data'], e['ora']))[:15]: d.add_paragraph('%s %s · %s' % (_it(e['data']), e['ora'] or '', e['titolo']), style='List Bullet')
    return _salva(d, '%s_agente_recap-giorno.docx' % data)

def recap_settimana(data=None):
    import diario_realized as DR
    o = datetime.date.fromisoformat(data) if data else datetime.date.today(); lun = o - datetime.timedelta(days=o.weekday()); giorni = [(lun + datetime.timedelta(days=i)).isoformat() for i in range(7)]
    d = _doc('Recap della settimana · dal %s' % _it(giorni[0]), '')
    tot = 0
    for g in giorni:
        G = [r for r in DR.giornata(g) if r['tipo'] != 'recap']
        if not G: continue
        tot += len(G); d.add_heading(_it(g), 1); _attivita(d, G, DR)
    if not tot: d.add_paragraph('Nessuna nota nella settimana.')
    ap = DR.azioni_aperte(); d.add_heading('Ancora aperte a fine settimana', 1); _righe_azioni(d, ap, DR) if ap else d.add_paragraph('Nessuna.')
    return _salva(d, '%s_agente_recap-settimana.docx' % lun.isoformat())

def recap_comune(nome):
    import diario_realized as DR
    c = DR.comune_da_nome(nome)
    if not c: return None
    note = sorted([r for r in DR.carica() if c['ipa'] in (r.get('comuni') or []) and r['tipo'] != 'recap'], key=lambda r: (r['data'], r['ora']))
    d = _doc('Cronologia · %s (%s)' % (c['nome'], c['prov']), '%d note.' % len(note))
    for r in note:
        d.add_heading(_it(r['data']) + ' ' + r.get('ora', ''), 2); d.add_paragraph('%s · %s' % (DR.TIPI.get(r['tipo'], r['tipo']), r['riassunto']))
        for f in r.get('fatti', []): d.add_paragraph('Fatto: ' + f['testo'], style='List Bullet')
        _righe_azioni(d, r.get('azioni', []), DR, False)
    if not note: d.add_paragraph('Nessuna nota su questo Comune.')
    ap = [a for a in DR.azioni_aperte() if a.get('comune') == c['ipa']]
    d.add_heading('Ancora aperte', 1); _righe_azioni(d, ap, DR, False) if ap else d.add_paragraph('Nessuna.')
    return _salva(d, '%s_agente_recap-%s.docx' % (time.strftime('%Y-%m-%d'), re.sub(r'[^a-z0-9]+', '-', c['nome'].lower()).strip('-')))
