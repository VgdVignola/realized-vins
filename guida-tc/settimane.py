"""v3.63.0 — 📊 Settimane: i sottoprodotti settimana per settimana (venerdì → giovedì, come il piano di battaglia),
fatti, previsti e da fissare, con contatto e referente per ogni voce (le telefonate solo come numero per giorno).
Decisioni di Vincenzo 22/10/2026: pagina in Numeri · settimana ven–gio · referente ricavato da VinS ·
nel potenziale contano anche i «da fissare» · delibere, venduto e incassato dalla Tabella Clienti di Albert."""
import datetime
import re

# v3.64.0: i 10 sottoprodotti del mansionario (cap. statistiche settimanali)
SP = ['telNuovi', 'appNuovi', 'incNuovi', 'telClienti', 'incClienti', 'richieste', 'sopralluoghi', 'preventivi', 'chiusure', 'valoreChiusure']
BASE = ['telefonate', 'appuntamenti', 'incontri', 'richieste', 'sopralluoghi', 'preventivi']   # raccolta interna, poi divisa nuovi / clienti
TUTTI = SP + [x for x in BASE if x not in SP]
NOMI = {'telNuovi': '1 · 📞 Telefonate su nuovi', 'appNuovi': '2 · 📅 Appuntamenti su nuovi', 'incNuovi': '3 · 🤝 Incontri su nuovi',
        'telClienti': '4 · 📞 Telefonate su clienti', 'incClienti': '5 · 🤝 Incontri su clienti', 'richieste': '6 · 🙋 Richieste d\'intervento',
        'sopralluoghi': '7 · 🏢 Ispezioni / Sopralluoghi', 'preventivi': '8 · 📄 Preventivi', 'chiusure': '9 · ✍️ Chiusure',
        'valoreChiusure': '10 · 💶 Valore chiusure',
        'telefonate': '📞 Telefonate', 'appuntamenti': '📅 Appuntamenti', 'incontri': '🤝 Incontri'}
# telefonata «su nuovi» o «su clienti» conta solo se si è parlato con l'interessato (non segreteria, non «non risponde»)
RX_NON_PARLATO = re.compile(r'non risponde|non rispondeva|segreteria|segretari[ao]|staccat|irraggiungibil|squilla|occupato|numero (errato|inesistente|variato)|attaccat', re.I)
DA_TIPO = {'Telefonata': 'telefonate', 'Appuntamento': 'appuntamenti', 'Incontro': 'incontri',
           'Sopralluogo': 'sopralluoghi', 'Preventivo': 'preventivi'}
RX_SEGR = re.compile(r'(?i:segretari[ao])\s+(?:(?i:sig(?:\.|ra)?)\s+)?([A-ZÀ-Ü][a-zà-ü]+)|(?i:con)\s+([A-ZÀ-Ü][a-zà-ü]+),?\s+(?i:la\s+)?(?i:segretari[ao])')
RX_REF = re.compile(r'\b(commercialista|consigliere|condomin[oa]|proprietari[oa]|ingegner[ea]|ing\.\s*[A-Z][a-z]+|geometra|figli[oa]|moglie|marito)\b', re.I)
RX_FISSARE = re.compile(r'fissa(?:re)?\s+(?:il\s+|un\s+)?(sopralluogo|incontro|appuntamento)|(sopralluogo|incontro).{0,20}da fissare', re.I)
RX_PREV = re.compile(r'preventiv', re.I)


RX_TEL = re.compile(r'^(📞|↪\d*)?\s*(chiamare|richiamare|telefonare|appuntamento telefonico|recall)', re.I)


def nome_tel(t):
    """il soggetto di una voce «📞 Chiamare — Rossi: …»"""
    t = re.sub(r'^\W*(↪\d+\s*)?', '', t or '')
    if '—' in t:
        t = t.split('—', 1)[1]
    else:
        t = re.sub(r'^(chiamare|richiamare|telefonare|recall)\s*(\(non rispondeva\))?\s*', '', t, flags=re.I)
    return re.split(r'[:·(]', t)[0].strip()


def inizio_settimana(g):
    """il venerdì che apre la settimana del giorno g (date)"""
    return g - datetime.timedelta(days=(g.weekday() - 4) % 7)


def _d(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def referente(c, testo=''):
    """chi c'è dietro il numero: dal testo (segretaria, commercialista, consigliere…), dallo studio o dalla lista girata"""
    t = testo or ''
    m = RX_SEGR.search(t)
    if m:
        return 'segretaria ' + (m.group(1) or m.group(2)).capitalize()
    if re.search(r'segretari', t, re.I):
        return 'segretaria'
    m = RX_REF.search(t)
    if m:
        return m.group(1).lower()
    if c.get('studio'):
        return c['studio']
    p = c.get('proprieta') or ''
    if p.startswith('girato:'):
        return 'lista ' + p.split(':', 1)[1]
    if c.get('ruolo') and c.get('ruolo') != 'amministratore':
        return c['ruolo']
    return ''


def calcola(clienti, eventi, agenda, sopralluoghi, piano, offerte=None, corr=None, oggi=None, settimane_prima=8, settimane_dopo=4):
    oggi = oggi or datetime.date.today()
    s0 = inizio_settimana(oggi)
    chiavi = [s0 + datetime.timedelta(days=7 * i) for i in range(-settimane_prima, settimane_dopo + 1)]
    per_cl = dict((c.get('id'), c) for c in clienti)
    W = {}
    for k in chiavi:
        W[k.isoformat()] = {'dal': k.isoformat(), 'al': (k + datetime.timedelta(days=6)).isoformat(),
                            'corrente': k == s0, 'futura': k > s0,
                            'fatti': dict((x, []) for x in TUTTI), 'previsti': dict((x, []) for x in TUTTI),
                            'telPerGiorno': {}, 'telPreviste': 0, 'telCaricate': 0}
    da_fissare = dict((x, []) for x in TUTTI)

    def sett(data):
        g = _d(data)
        if not g:
            return None
        return W.get(inizio_settimana(g).isoformat())

    def voce(cid, nome, data, ora, testo, stato, extra=None):
        c = per_cl.get(cid) or {}
        v = {'data': data, 'ora': ora or '', 'contatto': c.get('nome') or nome or '', 'clienteId': cid or '',
             'ruolo': c.get('ruolo') or '', 'referente': referente(c, testo), 'luogo': '', 'stato': stato,
             'testo': re.sub(r'\s+', ' ', testo or '')[:140]}
        v.update(extra or {})
        return v

    # 1) fatti: tutto quello che va (o è andato) su Albert, escluse le scartate
    visti = set()
    for e in eventi:
        if e.get('scartata'):
            continue
        for t in e.get('tipiAlbert') or []:
            k = DA_TIPO.get(t)
            w = sett(e.get('data'))
            if not k or not w:
                continue
            if k == 'telefonate':
                if RX_NON_PARLATO.search(e.get('testo') or '') or e.get('esito') in ('non_risponde', 'segreteria'):
                    continue                               # mansionario: solo le telefonate in cui si parla con l'interessato
                w['telPerGiorno'][e['data']] = w['telPerGiorno'].get(e['data'], 0) + 1
                w['fatti']['telefonate'].append(voce(e.get('soggettoId'), e.get('soggetto'), e['data'], e.get('ora'), e.get('testo'),
                                                     'su Albert' if e.get('caricato') else 'da caricare', {'albert': bool(e.get('caricato'))}))
                if e.get('caricato'):
                    w['telCaricate'] += 1
                continue
            firma = (k, e.get('soggettoId') or e.get('soggetto'), e.get('data'))
            if firma in visti:          # lo stesso incontro registrato più volte conta una volta
                continue
            visti.add(firma)
            w['fatti'][k].append(voce(e.get('soggettoId'), e.get('soggetto'), e['data'], e.get('ora'), e.get('testo'),
                                      'su Albert' if e.get('caricato') else 'da caricare', {'albert': bool(e.get('caricato'))}))
    # v3.63.2: richieste ottenute (sottoprodotto «richieste» nelle note e su Albert)
    for e in eventi:
        if e.get('scartata') or 'richieste' not in (e.get('sottoprodotti') or []):
            continue
        w = sett(e.get('data'))
        firma = ('richieste', e.get('soggettoId') or e.get('soggetto'), e.get('data'))
        if w and firma not in visti:
            visti.add(firma)
            w['fatti']['richieste'].append(voce(e.get('soggettoId'), e.get('soggetto'), e['data'], e.get('ora'), e.get('testo'),
                                                'su Albert' if e.get('caricato') else 'da caricare', {'albert': bool(e.get('caricato'))}))
    # v3.63.8: correzioni di Vincenzo (dati/settimane-correzioni.json): verbali non suoi, verbali che sono solo bozze
    # (sopralluogo ancora da fare), stato dei preventivi (consegnato / da consegnare), voci da fissare aggiunte a mano
    corr = corr or {}
    escludi = set(corr.get('escludiSopralluoghi') or [])
    bozze = set(corr.get('sopralluoghiDaFare') or [])
    st_prev = corr.get('preventivi') or {}
    sopralluoghi = [x for x in sopralluoghi if x.get('numero') not in escludi]
    sopralluoghi = [x for x in sopralluoghi if x.get('numero') not in bozze]
    for k, lst in (corr.get('daFissare') or {}).items():
        for x in lst:
            if not any(y.get('clienteId') == x.get('clienteId') and x.get('clienteId') for y in da_fissare.setdefault(k, [])):
                da_fissare[k].append(voce(x.get('clienteId'), x.get('contatto'), '', '', x.get('testo') or '', 'da fissare'))

    # v3.63.5: preventivi preparati in VinS (offerte dal verbale): uno per sopralluogo, alla data della prima versione
    sp_cl = dict((x.get('numero'), x.get('clienteId')) for x in sopralluoghi)
    con_prev = set()
    for o in sorted(offerte or [], key=lambda o: o.get('data') or ''):
        sid = o.get('sopralluogoId') or o.get('id')
        if sid in con_prev or not o.get('data') or sid in escludi or (sid in bozze and sid not in st_prev):
            continue
        con_prev.add(sid)
        w = sett(o['data'])
        cl0, de = o.get('cliente') or {}, o.get('destinatario') or {}
        cid = sp_cl.get(sid) or ''
        if not w:
            continue
        stp = st_prev.get(sid, '')
        if stp != 'consegnato':                      # solo i consegnati sono fatti; gli altri sono previsti (da consegnare)
            w = sett(oggi.isoformat())
        (w['fatti'] if stp == 'consegnato' else w['previsti'])['preventivi'].append(voce(cid, de.get('nome') or cl0.get('nome') or '', o['data'], '', 'offerta ' + (o.get('protocollo') or sid or ''),
                                             stp or 'preparato, da consegnare', {'referente': de.get('co') or cl0.get('amministratore') or referente(per_cl.get(cid) or {}),
                                                                   'luogo': cl0.get('indirizzo') or '', 'sopralluogo': sid}))
    cl_con_prev = set(sp_cl.get(x) for x in con_prev)

    # sopralluoghi dai verbali M-COM-2 (anche se non ancora su Albert)
    for s in sopralluoghi:
        w = sett(s.get('data'))
        firma = ('sopralluoghi', s.get('clienteId'), s.get('data'))
        g0 = _d(s.get('data'))
        if g0 and any(f[0] == 'sopralluoghi' and f[1] == s.get('clienteId') and _d(f[2]) and abs((_d(f[2]) - g0).days) <= 3 for f in visti):
            if w and not any(x.get('clienteId') == s.get('clienteId') for ww in W.values() for x in ww['fatti']['richieste']):
                w['fatti']['richieste'].append(voce(s.get('clienteId'), '', s['data'], s.get('ora'), 'richiesta di sopralluogo (dal verbale)', 'dal sopralluogo'))
            continue                                 # lo stesso sopralluogo già contato da Albert (data vicina)
        if not w or firma in visti:
            continue
        visti.add(firma)
        oggi_s = (s.get('data') or '') <= oggi.isoformat()
        if oggi_s and not any(x.get('clienteId') == s.get('clienteId') for x in w['fatti']['richieste']):
            w['fatti']['richieste'].append(voce(s.get('clienteId'), '', s['data'], s.get('ora'), 'richiesta di sopralluogo (dal verbale)', 'dal sopralluogo'))
        (w['fatti'] if oggi_s else w['previsti'])['sopralluoghi'].append(
            voce(s.get('clienteId'), '', s['data'], s.get('ora'), (s.get('referente') or '') + ' ' + (s.get('note') or '')[:200],
                 'verbale' if oggi_s else 'in agenda', {'referente': s.get('referente') or referente(per_cl.get(s.get('clienteId')) or {}, s.get('note') or '')}))
        # preventivo atteso: 2 giorni per i privati, 7 per gli amministratori
        if oggi_s and s.get('numero') not in con_prev and s.get('clienteId') not in cl_con_prev:
            c = per_cl.get(s.get('clienteId')) or {}
            g = _d(s['data']) + datetime.timedelta(days=2 if c.get('ruolo') == 'privato' else 7)
            ritardo = g < oggi
            if ritardo:
                g = oggi
            wp = sett(g.isoformat())
            if wp:
                wp['previsti']['preventivi'].append(voce(s.get('clienteId'), '', g.isoformat(), '', 'dal sopralluogo del ' + s['data'][8:10] + '/' + s['data'][5:7], 'in ritardo' if ritardo else 'da consegnare'))

    # 1b) incontri già fatti che stanno solo in agenda (non ancora in una nota né su Albert)
    voci0 = agenda.get('voci') or []
    if isinstance(voci0, dict):
        voci0 = list(voci0.values())
    gia = set((x['data'], (x['contatto'] or '').split()[-1].lower() if x['contatto'] else '') for ww in W.values() for x in ww['fatti']['incontri'])
    for v in voci0:
        data, t = v.get('data') or '', v.get('t') or ''
        app = v.get('appuntamento') or {}
        if (v.get('tipo') or 'una') != 'una' or not data or data > oggi.isoformat() or app.get('stato') in ('saltato', 'spostato'):
            continue
        if not (t.startswith('🤝') or app.get('tipo') == 'incontro' or re.match(r'(incontro|appuntamento)\s+(con\s+)?(dott|avv|ing|amm)?\.?\s*[A-Z]', t, re.I)) \
                or re.search(r'telefonic|confermare|verificare|vignola', t, re.I):
            continue
        w = sett(data)
        if not w:
            continue
        nome = re.split(r'\s[—·]\s', re.sub(r'^\W*\s*(Incontro|Appuntamento)\s*(con\s+)?(—\s*)?(Dott(ore|or)?\.?\s*|Avv\.?\s*)?', '', t, flags=re.I))[0].strip()
        k = (data, nome.split()[-1].lower() if nome else '')
        if k in gia:
            continue
        gia.add(k)
        cid = v.get('clienteId') or (v.get('origine') or {}).get('clienteId') or ''
        if not cid and nome:                 # dal cognome: il cliente sentito più di recente con quel nome
            cand = [c for c in clienti if all(t.lower() in (c.get('nome') or '').lower().split() for t in nome.split()) and c.get('ruolo') != 'condominio']
            cand.sort(key=lambda c: max([n.get('data') or '' for n in c.get('seguiti') or []] or ['']), reverse=True)
            if cand:
                cid, nome = cand[0]['id'], cand[0].get('nome') or nome
        w['fatti']['incontri'].append(voce(cid, nome, data, v.get('ora'), t + ' ' + (v.get('nota') or ''), 'in agenda, da registrare', {'luogo': v.get('indirizzo') or ''}))

    # 2) previsti dall'agenda: incontri presi o confermati, sopralluoghi in calendario, telefonate in programma
    voci = agenda.get('voci') or []
    if isinstance(voci, dict):
        voci = list(voci.values())
    fatte = agenda.get('fatte') or {}
    for v in voci:
        data = v.get('data') or ''
        t = v.get('t') or ''
        if (v.get('tipo') or 'una') != 'una' or fatte.get('%s|%s' % (v.get('id'), data)):
            continue
        if data < oggi.isoformat():
            # v3.64.1: telefonate in agenda rimaste indietro (ultimi 30 giorni) → potenziali da intercettare
            if data >= (oggi - datetime.timedelta(days=30)).isoformat() and (RX_TEL.match(re.sub(r'^\W+(?=↪)', '', t)) or t.startswith('📞')):
                cid0 = v.get('clienteId') or (v.get('origine') or {}).get('clienteId') or ''
                if not any((cid0 and x.get('clienteId') == cid0) or x.get('contatto') == nome_tel(t) for x in da_fissare['telefonate']):
                    da_fissare['telefonate'].append(voce(cid0, nome_tel(t), data, v.get('ora'), t, 'non ancora chiamato · era per il ' + data[8:10] + '/' + data[5:7]))
            continue
        w = sett(data)
        app = v.get('appuntamento') or {}
        cid = v.get('clienteId') or (v.get('origine') or {}).get('clienteId') or ''
        m = RX_FISSARE.search(t)
        if m:
            k = 'sopralluoghi' if 'sopralluog' in (m.group(1) or m.group(2) or '').lower() else 'incontri'
            if not (cid and any(x.get('clienteId') == cid for x in da_fissare[k])):
                da_fissare[k].append(voce(cid, '', data, v.get('ora'), t + ' · ' + (v.get('nota') or ''), 'da fissare'))
            if w and t.startswith('📞'):
                w['telPreviste'] += 1
                w['previsti']['telefonate'].append(voce(cid, nome_tel(t), data, v.get('ora'), t, 'pianificata'))
            continue
        if not w:
            continue
        nome = re.split(r'\s[—·-]\s', re.sub(r'^\W+\s*(Incontro|Sopralluogo)\s*[—-]\s*', '', t))[0]
        if t.startswith('🏢') or (app.get('tipo') == 'sopralluogo'):
            w['previsti']['sopralluoghi'].append(voce(cid, nome, data, v.get('ora'), t + ' ' + (v.get('nota') or ''), app.get('stato') or 'in agenda', {'luogo': v.get('indirizzo') or '', 'presoIl': app.get('presoIl') or ''}))
        elif (data, nome.split()[-1].lower() if nome else '') in gia:
            pass                                    # già contato tra i fatti di oggi
        elif t.startswith('🤝') or app.get('tipo') == 'incontro' or re.match(r'(incontro|appuntamento)\b', t, re.I) and 'telefonic' not in t.lower():
            w['previsti']['incontri'].append(voce(cid, nome, data, v.get('ora'), t + ' ' + (v.get('nota') or ''), app.get('stato') or 'in agenda', {'luogo': v.get('indirizzo') or '', 'presoIl': app.get('presoIl') or ''}))
        elif re.match(r'(📞|↪\d*\s*)?\s*(chiamare|richiamare|telefonare|appuntamento telefonico)', re.sub(r'^\W+', '', t), re.I) or t.startswith('📞'):
            w['telPreviste'] += 1
            w['previsti']['telefonate'].append(voce(cid, nome_tel(t), data, v.get('ora'), t + ' · ' + (v.get('nota') or ''), 'pianificata'))
        elif RX_PREV.search(t) and re.search(r'consegn|prepar|preventivo —', t, re.I):
            w['previsti']['preventivi'].append(voce(cid, '', data, v.get('ora'), t, 'in agenda'))

    # 3) da fissare: azioni aperte nelle note dei clienti («fissare il sopralluogo…»)
    for c in clienti:
        for n in c.get('seguiti') or []:
            for a in n.get('azioni') or []:
                if a.get('fatto'):
                    continue
                m = RX_FISSARE.search(a.get('testo') or '')
                if not m:
                    continue
                k = 'sopralluoghi' if 'sopralluog' in (m.group(1) or m.group(2) or '').lower() else 'incontri'
                if any(x.get('clienteId') == c.get('id') for x in da_fissare[k]):
                    continue
                da_fissare[k].append(voce(c.get('id'), '', a.get('data') or '', a.get('ora'), a.get('testo') + ' · ' + (n.get('testo') or '')[:120], 'da fissare'))

    # v3.63.10: correzioni a mano sui fatti (togliere) e sui previsti (aggiungere nella prossima settimana)
    for x in corr.get('togliFatti') or []:
        for w in W.values():
            w['fatti'][x['voce']] = [y for y in w['fatti'][x['voce']] if not (isinstance(y, dict) and y.get('clienteId') == x.get('clienteId') and (not x.get('data') or y.get('data') == x['data']))]
    for k, lst in (corr.get('aggiungiFatti') or {}).items():
        for x in lst:
            w = sett(x.get('data'))
            if w and not any(isinstance(y, dict) and y.get('clienteId') == x.get('clienteId') for y in w['fatti'][k]):
                w['fatti'][k].append(voce(x.get('clienteId'), x.get('contatto'), x['data'], '', x.get('testo') or '', x.get('stato') or 'da caricare'))
    prossima = next((w for w in W.values() if w['futura']), None)
    for k, lst in (corr.get('previsti') or {}).items():
        for x in lst:
            w = sett(x['data']) if x.get('data') else prossima
            if w and not any(y.get('clienteId') == x.get('clienteId') for y in w['previsti'][k]):
                w['previsti'][k].append(voce(x.get('clienteId'), x.get('contatto'), x.get('data') or '', '', x.get('testo') or '', x.get('stato') or 'da prendere'))

    # v3.63.13: l'appuntamento è la fase tra telefonata e incontro. Appuntamento FATTO = preso (anche se l'incontro
    # deve ancora avvenire o poi salta); incontro FATTO = avvenuto. Pianificato = ha una data; potenziale = da prendere / da fissare.
    gia_app = set()
    for w in W.values():
        w['fatti']['appuntamenti'] = [dict(x) for x in w['fatti']['incontri']]
        gia_app.update(x.get('clienteId') or x.get('contatto') for x in w['fatti']['incontri'])
    for w in list(W.values()):
        unione, ids = [], set()
        for x in w['previsti']['incontri'] + w['previsti']['appuntamenti']:
            k = x.get('clienteId') or x.get('contatto')
            if k not in ids:
                ids.add(k); unione.append(x)
        # v3.63.14: appuntamenti presi e da prendere (Scinto, Cesello, Polizzy…) sono PIANIFICATI, non fatti né potenziali
        w['previsti']['incontri'] = unione
        w['previsti']['appuntamenti'] = [dict(x) for x in unione]
    pianif = set(x.get('clienteId') for w in W.values() for x in w['previsti']['incontri'] if x.get('clienteId'))
    lim = (oggi - datetime.timedelta(days=14)).isoformat()
    recenti = set(x.get('clienteId') for w in W.values() for x in w['fatti']['incontri'] if x.get('clienteId') and (x.get('data') or '') >= lim)
    vis, df = set(), []
    for x in da_fissare['incontri']:
        k = x.get('clienteId') or x.get('contatto')
        if k not in pianif and k not in vis and k not in recenti:
            vis.add(k); df.append(x)
    da_fissare['incontri'] = df
    da_fissare['appuntamenti'] = [dict(x) for x in df]
    # v3.63.15: i sopralluoghi da fare indicati da Vincenzo sono PIANIFICATI (prossima settimana), con il loro preventivo
    if prossima:
        for x in da_fissare['sopralluoghi']:
            prossima['previsti']['sopralluoghi'].append(dict(x, stato='pianificato · ' + (x.get('testo') or '')))
            prossima['previsti']['preventivi'].append(dict(x, stato='dopo il sopralluogo · ' + (x.get('testo') or '')))
        da_fissare['sopralluoghi'] = []
    da_fissare['preventivi'] = []
    # v3.64.3: richieste = sopralluoghi (ogni sopralluogo nasce da una richiesta d'intervento): stesse liste
    for w in W.values():
        w['fatti']['richieste'] = [dict(x) for x in w['fatti']['sopralluoghi']]
        w['previsti']['richieste'] = [dict(x) for x in w['previsti']['sopralluoghi']]
    da_fissare['richieste'] = [dict(x) for x in da_fissare['sopralluoghi']]
    # richieste già ottenute il cui sopralluogo è ancora da fare (es. Filosa): fatte, non solo pianificate
    for x in corr.get('richiesteFatte') or []:
        w = sett(x['data'])
        if w:
            w['fatti']['richieste'].append(voce(x.get('clienteId'), x.get('contatto'), x['data'], '', x.get('testo') or '', 'richiesta ottenuta · sopralluogo da fare'))
            w['previsti']['richieste'] = [y for y in w['previsti']['richieste'] if y.get('clienteId') != x.get('clienteId')]
        for ww in W.values():
            ww['previsti']['richieste'] = [y for y in ww['previsti']['richieste'] if y.get('clienteId') != x.get('clienteId')]

    # v3.63.8: un preventivo già fatto (consegnato) non è più previsto
    fatti_prev = set(x.get('clienteId') for w in W.values() for x in w['fatti']['preventivi'] if x.get('clienteId'))
    for w in W.values():
        w['previsti']['preventivi'] = [x for x in w['previsti']['preventivi'] if not x.get('clienteId') or x['clienteId'] not in fatti_prev]

    # v3.64.0: divisione su nuovi / su clienti (cliente = ha deliberato almeno una volta: Tabella Clienti di Albert o delibere in VinS)
    def acquisito(cid):
        c = per_cl.get(cid) or {}
        return bool((c.get('datiAlbert') or {}).get('deliberato') or c.get('delibere'))
    for w in list(W.values()) + [None]:
        for dove in (('fatti', 'previsti') if w else ()):
            d0 = w[dove]
            d0['telNuovi'] = [x for x in d0['telefonate'] if not acquisito(x.get('clienteId'))]
            d0['telClienti'] = [x for x in d0['telefonate'] if acquisito(x.get('clienteId'))]
            d0['appNuovi'] = [x for x in d0['appuntamenti'] if not acquisito(x.get('clienteId'))]
            d0['incNuovi'] = [x for x in d0['incontri'] if not acquisito(x.get('clienteId'))]
            d0['incClienti'] = [x for x in d0['incontri'] if acquisito(x.get('clienteId'))]
    def fonte(cid):                                  # 6: classificazione per fonte (mansionario)
        f = ((per_cl.get(cid) or {}).get('fonte') or '').lower()
        for rx, nome in ((r'referral|indott|passaparola|segnala', 'Indotto / Referral'), (r'cantier', 'Cantiere'),
                         (r'event|fiera|stand|congress', 'Eventi'), (r'point|ufficio', 'Point'),
                         (r'web|sito|social|pubblicit|app|google|qr|corner|campagn', 'Pubblicità e Web')):
            if re.search(rx, f):
                return nome
        return 'da classificare' + (' (' + f + ')' if f else '')
    for w in W.values():
        for x in w['fatti']['richieste'] + w['previsti']['richieste']:
            x['fonte'] = fonte(x.get('clienteId'))
            x['stato'] = 'fonte: ' + x['fonte'] + ((' · ' + x['stato']) if x.get('stato') else '')
    # v3.64.1: pulizia delle telefonate pianificate: una per soggetto, niente prove su sé stessi, le liste di gruppo per nome
    for w in W.values():
        out, vis = [], set()
        for x in w['previsti']['telefonate']:
            nomi = [x['contatto']]
            m = re.search(r'lista [\d/]+:\s*(.+)', x.get('testo') or '')
            if m:
                nomi = [n.strip() for n in re.split(r',|\se\s', m.group(1).split('·')[0]) if n.strip()]
            for n in nomi:
                y = dict(x, contatto=n) if len(nomi) > 1 else x
                k = y.get('clienteId') if len(nomi) == 1 and y.get('clienteId') else n.lower()
                if k in vis or re.search(r'vignola|🧪|test', n, re.I):
                    continue
                vis.add(k); out.append(y)
        w['previsti']['telefonate'] = out
    # potenziali anche dalle azioni aperte delle note («richiamare…» senza data o già scadute)
    for c in clienti:
        for n in c.get('seguiti') or []:
            for az in n.get('azioni') or []:
                if az.get('fatto') or not re.search(r'chiamar|richiam|telefon|ricontatt', az.get('testo') or '', re.I):
                    continue
                if az.get('data') and az['data'] >= oggi.isoformat():
                    continue
                if (az.get('data') or '') < (oggi - datetime.timedelta(days=30)).isoformat() and az.get('data'):
                    continue
                if not any(x.get('clienteId') == c.get('id') for x in da_fissare['telefonate']):
                    da_fissare['telefonate'].append(voce(c.get('id'), '', az.get('data') or '', az.get('ora'), az.get('testo'), 'da intercettare'))
    da_fissare['telefonate'] = [x for x in da_fissare['telefonate'] if x.get('clienteId') or (x.get('contatto') or ' ')[0].isupper()]
    # v3.64.2: da intercettare, lista per lista: Capasso e Papa meno chi è già stato chiamato o anche solo provato,
    # più la lista personale (ricerca diretta e contatti «miei» fuori da altre liste) mai chiamata
    for x in da_fissare['telefonate']:
        x['lista'] = '⏰ Chiamate rimaste indietro'
    gia_tel = set(x.get('clienteId') for x in da_fissare['telefonate'])
    def provato(c):
        return any(n.get('tipo') == 'telefonata' or n.get('esito') in ('depennato', 'non_risponde') for n in c.get('seguiti') or [])
    def gruppo(c):
        ll = ' | '.join(c.get('listeLavoro') or [])
        if re.search(r'capasso', ll, re.I):
            return 'Lista Capasso'
        if re.search(r'papa', ll, re.I):
            return 'Lista Papa'
        if re.search(r'ricerca diretta', ll, re.I) or (c.get('proprieta') == 'mio' and not ll):
            return 'Lista personale (ricerca diretta)'
        return None
    ordine = {'Lista Capasso': 1, 'Lista Papa': 2, 'Lista personale (ricerca diretta)': 3}
    cand = []
    for c in clienti:
        g = gruppo(c)
        if not g or c.get('id') in gia_tel or c.get('cestino') or c.get('fuoriTarget') or c.get('palazzo') or c.get('prova') or provato(c):
            continue
        if '🗑' in ' '.join(c.get('listeLavoro') or []):
            continue
        cand.append((ordine[g], -((c.get('livelloEA') or {}).get('punteggio') or 0), g, c))
    cand.sort(key=lambda t: t[:2])
    for _, _, g, c in cand:
        le = c.get('livelloEA') or {}
        altre = [l for l in c.get('listeLavoro') or [] if not re.search(r'capasso|papa|ricerca diretta', l, re.I)]
        da_fissare['telefonate'].append(voce(c.get('id'), '', '', '', '', 'mai chiamato' + (' · ' + le['nome'] if le.get('nome') else '')
                                             + (' · anche in: ' + ', '.join(altre) if altre else ''), {'lista': g}))
    # i pianificati non sono anche potenziali
    pian_tel = set(x.get('clienteId') or x.get('contatto') for w in W.values() for x in w['previsti']['telefonate'])
    da_fissare['telefonate'] = [x for x in da_fissare['telefonate'] if (x.get('clienteId') or x.get('contatto')) not in pian_tel]
    for k0, k1, k2 in (('telefonate', 'telNuovi', 'telClienti'), ('appuntamenti', 'appNuovi', None), ('incontri', 'incNuovi', 'incClienti')):
        da_fissare[k1] = [x for x in da_fissare.get(k0, []) if not acquisito(x.get('clienteId'))]
        if k2:
            da_fissare[k2] = [x for x in da_fissare.get(k0, []) if acquisito(x.get('clienteId'))]
    # 4) obiettivi: dal Piano T.C. (previsione della settimana, se c'è) o mese / 4
    for k, w in W.items():
        g = _d(w['al'])                         # il giovedì decide mese e numero della settimana del piano
        mese = (piano.get('mesi') or {}).get(g.strftime('%Y-%m')) or {}
        n = str((g.day - 1) // 7)
        prev = ((mese.get('settimane') or {}).get(n) or {}).get('previsione') or {}
        cons = ((mese.get('settimane') or {}).get(n) or {}).get('consuntivo') or {}
        ob = mese.get('obiettivi') or {}
        w['piano'] = n if prev else ''
        mappa = {'telNuovi': 'telefonate', 'appNuovi': 'appuntamenti', 'incNuovi': 'incontri', 'richieste': 'richieste',
                 'sopralluoghi': 'sopralluoghi', 'preventivi': 'preventivi', 'chiusure': 'delibere', 'valoreChiusure': 'venduto'}
        w['obiettivi'] = dict((x, (prev.get(mappa[x]) if prev.get(mappa[x]) is not None else (round((ob.get(mappa[x]) or 0) / 4) if ob.get(mappa[x]) else None)) if x in mappa else None) for x in SP)
        w['consuntivoPiano'] = dict((x, cons.get(x)) for x in SP if cons.get(x) is not None)
        w['conti'] = dict((x, {'fatto': len(w['fatti'][x]), 'previsto': len(w['previsti'][x]),
                             'caricato': sum(1 for v in w['fatti'][x] if isinstance(v, dict) and v.get('albert'))}) for x in TUTTI)
        w['conti']['telNuovi']['previsto'] = w['telPreviste']
        w['conti']['telNuovi']['caricato'] = sum(1 for v in w['fatti']['telNuovi'] if v.get('albert'))
        w['conti']['telClienti']['caricato'] = sum(1 for v in w['fatti']['telClienti'] if v.get('albert'))
        # 9-10: chiusure e valore non si ricavano dalle note: consuntivo del Piano T.C. (delibere, venduto)
        if cons.get('delibere') is not None:
            w['conti']['chiusure']['fatto'] = cons['delibere']
        if cons.get('venduto') is not None:
            w['conti']['valoreChiusure']['fatto'] = cons['venduto']

    # 5) Albert: delibere, venduto, incassato dalla Tabella Clienti (cumulativi, solo i clienti con numeri)
    albert = []
    for c in clienti:
        da = c.get('datiAlbert') or {}
        lavorato = any((n.get('data') or '') >= '2026-09-07' and n.get('tipo') in ('telefonata', 'incontro', 'sopralluogo') for n in c.get('seguiti') or [])
        if lavorato and ((da.get('deliberato') or 0) > 0 or (da.get('incassato') or 0) > 0):
            albert.append({'contatto': c.get('nome'), 'clienteId': c.get('id'), 'referente': referente(c),
                           'responsabile': da.get('responsabile') or '', 'preventivato': da.get('preventivato') or 0,
                           'deliberato': da.get('deliberato') or 0, 'fatturato': da.get('fatturato') or 0,
                           'incassato': da.get('incassato') or 0, 'fonte': da.get('fonte') or ''})
    albert.sort(key=lambda x: -x['deliberato'])
    fonte = next((a['fonte'] for a in albert if a['fonte']), '')
    return {'settimane': [W[k.isoformat()] for k in chiavi], 'daFissare': da_fissare, 'nomi': NOMI, 'sp': SP,
            'albert': albert, 'albertFonte': fonte, 'oggi': oggi.isoformat()}
