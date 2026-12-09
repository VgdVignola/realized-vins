"""Relazioni e obiettivi — v3.16.0 (13/10/2026, richiesta di Vincenzo).

Tre cose in un posto solo:
  1. OBIETTIVI DEL CONTRATTO (Allegato 2): per il periodo in corso quanto è fatto, quanto manca, quanti giorni
     lavorativi restano e il ritmo necessario a settimana; ogni numero diviso fra già caricato su Albert e da caricare.
  2. RELAZIONE (metà settimana: da venerdì a oggi, confrontata con lo stesso tratto della settimana prima;
     oppure settimana intera): riassunto tecnico e numerico in Markdown, pronto per l'RC / RA.
  3. INCONTRI IN PROGRAMMA: per ogni appuntamento in agenda della settimana una scheda di preparazione
     (chi è, recapiti, storia dei contatti, cose promesse, obiettivo dell'incontro) e, su richiesta, un brief AI.

I dati vengono da VinS (sottoprodotti_raccolti, clienti, agenda, conversazioni): Albert e Delta restano la fonte
ufficiale. Le funzioni del server arrivano con imposta() per non creare import circolari.
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import datetime
import json
import os
import re

S = {}   # funzioni e percorsi del server: sottoprodotti_raccolti, leggi_json, llm_genera, DATI

# Contratto di consulenza TC Junior 07/09–31/12/2026, Allegato 2 (vedi AGENTS.md §4)
PERIODI = [
    {'nome': 'Primo bimestre', 'dal': '2026-09-07', 'al': '2026-11-06',
     'obiettivi': {'appuntamenti': 26, 'incontri': 26, 'richieste': 15, 'sopralluoghi': 14, 'preventivi': 14}},
    {'nome': 'Mese 3', 'dal': '2026-11-07', 'al': '2026-12-06',
     'obiettivi': {'appuntamenti': 24, 'incontri': 24, 'richieste': 20, 'sopralluoghi': 20, 'preventivi': 20}},
    {'nome': 'Mese 4', 'dal': '2026-12-07', 'al': '2026-12-31',
     'obiettivi': {'appuntamenti': 24, 'incontri': 24, 'richieste': 22, 'sopralluoghi': 22, 'preventivi': 22}},
]
NOMI = {'appuntamenti': 'Appuntamenti', 'incontri': 'Incontri fatti', 'richieste': 'Richieste ottenute',
        'sopralluoghi': 'Sopralluoghi', 'preventivi': 'Preventivi'}
# sottoprodotti di VinS → voce del contratto
SP_CONTRATTO = {'appuntamentiNuovi': 'appuntamenti', 'incontriNuovi': 'incontri', 'incontriClienti': 'incontri',
                'richieste': 'richieste', 'ispezioni': 'sopralluoghi', 'preventivi': 'preventivi'}
RX_INCONTRO = re.compile(r'appuntament|incontr|sopralluog|riunione con|assemblea|visita', re.I)
RX_NO = re.compile(r'^(fissare|richiamare|telefonare|inviare|mandare|rispondere|confermare|organizzare|inserire|preparare|chiedere|verificare|controllare)', re.I)


def imposta(**k):
    S.update(k)


def _d(s):
    return datetime.date.fromisoformat(s[:10])


def giorni_lavorativi(dal, al):
    a, b = _d(dal), _d(al)
    n = 0
    while a <= b:
        n += a.weekday() < 5
        a += datetime.timedelta(days=1)
    return n


def _eventi(dal, al):
    return S['sottoprodotti_raccolti'](dal, al).get('eventi', [])


def _clienti():
    c = S['leggi_json'](os.path.join(S['DATI'], 'clienti.json'), [])
    return (c.get('clienti') if isinstance(c, dict) else c) or []


def _primo_contatto():
    """data del primo appunto di ogni cliente: un contatto è «nuovo» il giorno del primo appunto"""
    r = {}
    for c in _clienti():
        date = sorted(s.get('data') or '' for s in c.get('seguiti') or [] if s.get('data'))
        if date:
            r[c.get('id')] = date[0]
    return r


def numeri(dal, al):
    """conteggi del periodo: attività per tipo (totale, verso nuovi, caricate su Albert) e voci del contratto"""
    primo = _primo_contatto()
    ev = _eventi(dal, al)
    att = {}

    def conta(k, e):
        x = att.setdefault(k, {'totale': 0, 'nuovi': 0, 'caricati': 0, 'contatti': set()})
        x['totale'] += 1
        x['contatti'].add(e.get('soggettoId') or e.get('soggetto'))
        if primo.get(e.get('soggettoId'), e['data']) >= e['data']:
            x['nuovi'] += 1
        if e.get('caricato'):
            x['caricati'] += 1
    contr, visti = {k: {'fatti': 0, 'caricati': 0, 'nomi': []} for k in NOMI}, set()
    for e in ev:
        t = (e.get('tipoNota') or '').lower()
        if e.get('fonte') == 'Messaggi inviati':
            conta('messaggi', e)
        elif t in ('telefonata', 'incontro', 'sopralluogo', 'whatsapp', 'mail', 'sms'):
            conta(t, e)
        elif 'telefonateNuovi' in (e.get('sottoprodotti') or []):
            conta('telefonata', e)
        voci = [SP_CONTRATTO.get(sp) for sp in e.get('sottoprodotti') or []]
        if t == 'incontro' and e.get('fonte') == 'Clienti':     # incontro registrato senza sottoprodotto: conta lo stesso
            voci.append('incontri')
        if t == 'sopralluogo' and e.get('fonte') == 'Clienti':
            voci.append('sopralluoghi')
        for v in voci:
            chiave = (e.get('soggettoId') or e.get('soggetto'), e['data'], v)
            if not v or chiave in visti:      # una nota doppia (es. nota vocale + appunto) conta una volta
                continue
            visti.add(chiave)
            contr[v]['fatti'] += 1
            contr[v]['caricati'] += bool(e.get('caricato'))
            contr[v]['nomi'].append({'data': e['data'], 'contatto': e.get('soggetto') or '', 'clienteId': e.get('soggettoId') or '',
                                     'caricato': bool(e.get('caricato'))})     # v3.63.4: con chi
    # messaggi uno per uno dal collegamento WhatsApp / mail di VinS (non quelli scritti a mano dal telefono)
    canali = {}
    for cv in S['leggi_json'](os.path.join(S['DATI'], 'conversazioni.json'), []) or []:
        for m in cv.get('messaggi') or []:
            q = (m.get('quando') or '')[:10]
            if dal <= q <= al and m.get('da') == 'io' and not m.get('automatico'):
                x = canali.setdefault(cv.get('canale') or 'whatsapp', {'messaggi': 0, 'contatti': set()})
                x['messaggi'] += 1
                x['contatti'].add(cv.get('contatto'))
    for x in list(att.values()) + list(canali.values()):
        x['contatti'] = len(x['contatti'])
    return {'dal': dal, 'al': al, 'attivita': att, 'canali': canali, 'contratto': contr,
            'eventi': len(ev), 'daCaricare': sum(1 for e in ev if not e.get('caricato'))}


def obiettivi(oggi=None):
    """periodo del contratto in corso: fatto / obiettivo / mancante / ritmo necessario a settimana"""
    oggi = oggi or datetime.date.today().isoformat()
    per = next((p for p in PERIODI if p['dal'] <= oggi <= p['al']), PERIODI[-1] if oggi > PERIODI[-1]['al'] else PERIODI[0])
    n = numeri(per['dal'], min(oggi, per['al']))
    domani = (_d(oggi) + datetime.timedelta(days=1)).isoformat()
    restano = giorni_lavorativi(domani, per['al']) if domani <= per['al'] else 0
    passati = giorni_lavorativi(per['dal'], min(oggi, per['al']))
    totali = giorni_lavorativi(per['dal'], per['al'])
    # v3.16.1 — rettifiche di Vincenzo (numeri veri quando VinS non ha tutte le note) e regola:
    # ogni incontro fatto ha avuto il suo appuntamento, quindi appuntamenti ≥ incontri
    rett = (S['leggi_json'](os.path.join(S['DATI'], 'obiettivi-rettifiche.json'), {}) or {}).get(per['nome']) or {}
    if n['contratto']['appuntamenti']['fatti'] < n['contratto']['incontri']['fatti']:
        n['contratto']['appuntamenti']['fatti'] = n['contratto']['incontri']['fatti']
    voci = []
    for k, ob in per['obiettivi'].items():
        vins = n['contratto'][k]['fatti']
        f = int(rett[k]['valore']) if k in rett else vins
        manca = max(0, ob - f)
        atteso = ob * passati / totali if totali else ob
        voci.append({'voce': k, 'nome': NOMI[k], 'obiettivo': ob, 'fatti': f, 'caricati': n['contratto'][k]['caricati'],
                     'daCaricare': max(0, vins - n['contratto'][k]['caricati']), 'manca': manca, 'vins': vins,
                     'rettifica': rett.get(k), 'nomi': sorted(n['contratto'][k]['nomi'], key=lambda x: x['data']),
                     'attesoAOggi': round(atteso, 1),
                     'ritmoSett': round(manca / restano * 5, 1) if restano else (0 if not manca else None),
                     'ritmoGiorno': round(manca / restano, 2) if restano else None,
                     'stato': 'raggiunto' if not manca else ('in linea' if f >= atteso else ('in ritardo' if f >= atteso * .7 else 'allarme'))})
    return {'periodo': per['nome'], 'dal': per['dal'], 'al': per['al'], 'oggi': oggi, 'giorniPassati': passati,
            'giorniRestanti': restano, 'giorniTotali': totali, 'voci': voci, 'tutti': all(v['stato'] in ('raggiunto', 'in linea') for v in voci),
            'regola': 'Il fisso di 1.000 € lordi spetta solo se TUTTI gli obiettivi del periodo sono raggiunti (contratto, Allegato 2).',
            'daCaricare': n['daCaricare'], 'eventi': n['eventi']}


def rettifica(periodo_nome, voce, valore, nota=''):
    p = os.path.join(S['DATI'], 'obiettivi-rettifiche.json')
    r = S['leggi_json'](p, {}) or {}
    x = r.setdefault(periodo_nome, {})
    if valore in (None, ''):
        x.pop(voce, None)
    else:
        x[voce] = {'valore': int(valore), 'nota': nota, 'il': datetime.date.today().isoformat()}
    S['scrivi_json'](p, r)
    return {'ok': True}


def _cliente_da_voce(v, clienti, per_nome):
    cid = (v.get('origine') or {}).get('clienteId') or v.get('clienteId')
    c = next((x for x in clienti if x.get('id') == cid), None) if cid else None
    if not c:
        t = (v.get('t') or '').lower()
        c = next((x for n, x in per_nome if n and len(n) > 5 and n in t), None)
    return c


def incontri_programmati(dal, al):
    """appuntamenti in agenda nel periodo, con la scheda di preparazione di ciascuno"""
    ag = S['leggi_json'](os.path.join(S['DATI'], 'agenda.json'), {}) or {}
    clienti = _clienti()
    per_nome = [((c.get('nome') or '').lower(), c) for c in clienti]
    per_nome.sort(key=lambda x: -len(x[0]))
    r = []
    for v in ag.get('voci') or []:
        d = (v.get('data') or '')[:10]
        if v.get('tipo') != 'una' or not (dal <= d <= al):
            continue
        t = v.get('t') or ''
        if not RX_INCONTRO.search(t + ' ' + (v.get('nota') or '')) or RX_NO.search(t.strip()):
            continue
        c = _cliente_da_voce(v, clienti, per_nome)
        if not c or 'vignola' in (c.get('nome') or '').lower():   # solo appuntamenti con un cliente vero (non le prove)
            continue
        r.append(dict(scheda(c) if c else {}, id=v.get('id'), data=d, ora=v.get('ora') or '', titolo=t,
                      luogo=v.get('luogo') or (c or {}).get('indirizzo') or '', nota=v.get('nota') or ''))
    r.sort(key=lambda x: (x['data'], x['ora']))
    return r


def appuntamenti_non_in_agenda(dal, al):
    """note recenti che parlano di un appuntamento con data, ma il cliente non ha un appuntamento in agenda:
       da controllare (es. «vederci ore 16.00 via cervantes 55 20 ott»)"""
    ag = S['leggi_json'](os.path.join(S['DATI'], 'agenda.json'), {}) or {}
    in_agenda = set()
    for v in ag.get('voci') or []:
        if RX_INCONTRO.search(v.get('t') or '') and not RX_NO.search((v.get('t') or '').strip()):
            in_agenda.add((v.get('origine') or {}).get('clienteId'))
            in_agenda.add((v.get('t') or '').lower())
    rx = re.compile(r'(vederci|appuntamento|incontro|sopralluogo)[^.]{0,80}?(\d{1,2}[ /.-](ott|nov|dic|\d{1,2})|lunedì|martedì|mercoledì|giovedì|venerdì)', re.I)
    r = []
    for c in _clienti():
        for s in c.get('seguiti') or []:
            if (s.get('data') or '') < dal or (s.get('data') or '') > al:
                continue
            if s.get('tipo') in ('incontro', 'sopralluogo'):     # è il resoconto di un incontro già fatto
                continue
            m = rx.search(s.get('testo') or '')
            if m and c.get('id') not in in_agenda and not re.search(r'richiamar|telefonata per', m.group(0), re.I):
                r.append({'clienteId': c.get('id'), 'cliente': c.get('nome'), 'data': s.get('data'), 'testo': (s.get('testo') or '')[:200]})
    return r


def scheda(c):
    """scheda di preparazione di un incontro: dati, storia, promesse aperte, obiettivo suggerito"""
    seg = sorted(c.get('seguiti') or [], key=lambda s: (s.get('data') or '', s.get('ora') or ''))
    aperte = [dict(a, daNota=s.get('data')) for s in seg for a in s.get('azioni') or [] if not a.get('fatto')]
    storia = [{'data': s.get('data'), 'tipo': s.get('tipo'), 'esito': s.get('esito') or '',
               'testo': re.sub(r'\s+', ' ', s.get('testo') or '')[:400]} for s in seg[-6:]]
    nuovo = len([s for s in seg if s.get('tipo') == 'incontro']) == 0
    tutto = ' '.join(s['testo'] for s in storia).lower()
    temi = [t for t, rx in (('prezzo («siete cari»): portare finanziamenti a rate/tasso zero e il confronto col ponteggio', r'\bcar[io]\b|costos|prezz'),
                            ('urgenza / messa in sicurezza', r'urgen|pericol|sicurezza|distacc'),
                            ('finanziamento', r'finanziam|rate|tasso'),
                            ('beni culturali / vincoli', r'beni culturali|vincol|soprintend'),
                            ('materiale promesso da consegnare', r'inviare|materiale|informativ|mailing'))
            if re.search(rx, tutto)]
    return {'clienteId': c.get('id'), 'cliente': c.get('nome'), 'ruolo': c.get('ruolo') or '', 'studio': c.get('studio') or '',
            'telefono': c.get('telefono') or '', 'email': c.get('email') or '', 'indirizzo': c.get('indirizzo') or '',
            'livello': c.get('livello') or c.get('livelloEA') or '', 'statoCrm': c.get('statoCrm') or '',
            'nuovo': nuovo, 'contatti': len(seg), 'storia': storia,
            'promesse': [{'testo': a.get('testo'), 'data': a.get('data')} for a in aperte],
            'temi': temi,
            'obiettivo': ('Primo incontro (piramide): presentarmi, capire stabili e problemi, chiedere un sopralluogo e 2–5 nominativi di colleghi.'
                          if nuovo else 'Cliente già incontrato: portare avanti la pratica aperta (sopralluogo, preventivo o delibera) e fissare il passo successivo con una data.')}


def brief_ai(cid):
    """brief di preparazione scritto dall'AI dalla scheda: solo fatti presenti nelle note"""
    c = next((x for x in _clienti() if x.get('id') == cid), None)
    if not c:
        return {'errore': 'Cliente non trovato'}
    sc = scheda(c)
    sistema = ('Sei l\'assistente di un tecnico commerciale di Realized S.r.l. (lavori edili su fune, Napoli). '
               'Prepara un brief per l\'incontro in italiano, massimo 12 righe, con: 1) chi è e cosa sappiamo; 2) cosa abbiamo promesso; '
               '3) obiettivo dell\'incontro e richiesta da fare (sopralluogo, preventivo, delibera, nominativi); 4) obiezioni probabili e come rispondere. '
               'Usa SOLO i fatti presenti nei dati: non inventare nomi, cifre, date o lavori.')
    for prov in ('gemini', 'groq', 'nvidia'):
        try:
            x = (S['llm_genera'](prov, '', json.dumps(sc, ensure_ascii=False), sistema, 0.3, 700).get('testo') or '').strip()
        except Exception:
            continue
        if x:
            return {'testo': x, 'modo': 'AI (%s)' % prov}
    return {'errore': 'AI non disponibile: usa la scheda'}


def _settimana_prima(dal, al):
    a, b = _d(dal) - datetime.timedelta(days=7), _d(al) - datetime.timedelta(days=7)
    return a.isoformat(), b.isoformat()


def periodo(tipo, oggi=None):
    """metà settimana: dal venerdì precedente a oggi · settimana: lunedì–domenica in corso"""
    o = _d(oggi or datetime.date.today().isoformat())
    if tipo == 'settimana':
        lun = o - datetime.timedelta(days=o.weekday())
        return lun.isoformat(), (lun + datetime.timedelta(days=6)).isoformat()
    ven = o - datetime.timedelta(days=(o.weekday() - 4) % 7)
    if ven == o and o.weekday() == 4:
        ven = o - datetime.timedelta(days=7)
    return ven.isoformat(), o.isoformat()


def relazione(tipo='meta', oggi=None):
    dal, al = periodo(tipo, oggi)
    pdal, pal = _settimana_prima(dal, al)
    a, p = numeri(dal, al), numeri(pdal, pal)
    ob = obiettivi(al)
    fine = (_d(al) + datetime.timedelta(days=1)).isoformat()
    lun_fine = (_d(al) + datetime.timedelta(days=(6 - _d(al).weekday()))).isoformat()
    inc = incontri_programmati(fine, (_d(lun_fine) + datetime.timedelta(days=7)).isoformat())
    manca = appuntamenti_non_in_agenda(dal, al)
    return {'tipo': tipo, 'dal': dal, 'al': al, 'prec': {'dal': pdal, 'al': pal}, 'attuale': a, 'precedente': p,
            'obiettivi': ob, 'incontri': inc, 'nonInAgenda': manca,
            'markdown': markdown(tipo, dal, al, pdal, pal, a, p, ob, inc, manca)}


def _it(s):
    return '%s/%s' % (s[8:10], s[5:7])


def markdown(tipo, dal, al, pdal, pal, a, p, ob, inc, manca):
    g = lambda n, k, c='totale': (n['attivita'].get(k) or {}).get(c, 0)
    wa = lambda n: n['canali'].get('whatsapp') or {'messaggi': 0, 'contatti': 0}
    ml = lambda n: n['canali'].get('email') or n['canali'].get('mail') or {'messaggi': 0, 'contatti': 0}
    titolo = 'Relazione di metà settimana' if tipo == 'meta' else 'Relazione della settimana'
    L = ['# %s — %s → %s' % (titolo, _it(dal), _it(al)), '',
         '**Periodo:** dal %s al %s · **Confronto:** dal %s al %s (stesso tratto della settimana prima).' % (_it(dal), _it(al), _it(pdal), _it(pal)),
         '**Fonte:** VinS. Albert e Delta restano la fonte ufficiale. Su Albert: %d attività già caricate, **%d da caricare**.' % (a['eventi'] - a['daCaricare'], a['daCaricare']), '',
         '## 1. Contatti', '', '| Attività | Settimana prima | **Questo periodo** | Verso nuovi | Già su Albert |', '|---|---:|---:|---:|---:|']
    for k, n in (('telefonata', 'Telefonate'), ('incontro', 'Incontri'), ('sopralluogo', 'Sopralluoghi'), ('messaggi', 'Messaggi (cliente/giorno)')):
        L.append('| %s | %d | **%d** (%d contatti) | %d | %d |' % (n, g(p, k), g(a, k), g(a, k, 'contatti'), g(a, k, 'nuovi'), g(a, k, 'caricati')))
    L.append('| WhatsApp, messaggi singoli | %d | **%d** (%d contatti) | — | — |' % (wa(p)['messaggi'], wa(a)['messaggi'], wa(a)['contatti']))
    L.append('| Mail inviate da VinS | %d | **%d** | — | — |' % (ml(p)['messaggi'], ml(a)['messaggi']))
    L += ['', 'Le mail e i WhatsApp scritti direttamente da Outlook o dal telefono non passano da VinS: vanno aggiunti a mano.', '',
          '## 2. Obiettivi del contratto — %s (%s → %s)' % (ob['periodo'], _it(ob['dal']), _it(ob['al'])), '',
          'Giorni lavorativi: %d passati, **%d restanti** su %d.' % (ob['giorniPassati'], ob['giorniRestanti'], ob['giorniTotali']), '',
          '| Voce | Obiettivo | Fatti | di cui su Albert | Atteso a oggi | Manca | Ritmo necessario | Stato |', '|---|---:|---:|---:|---:|---:|---:|---|']
    for v in ob['voci']:
        L.append('| %s | %d | **%d** | %d | %s | %d | %s/sett. | %s |' % (v['nome'], v['obiettivo'], v['fatti'], v['caricati'], v['attesoAOggi'],
                                                                 v['manca'], v['ritmoSett'] if v['ritmoSett'] is not None else '—', v['stato']))
    L += ['', ob['regola'], '', '## 3. Incontri in programma', '']
    if inc:
        for x in inc:
            L.append('- **%s %s** — %s%s%s' % (_it(x['data']), x['ora'], x.get('cliente') or x['titolo'],
                                               (' · ' + x['luogo']) if x.get('luogo') else '', ' · *primo incontro*' if x.get('nuovo') else ''))
    else:
        L.append('- Nessun appuntamento con un cliente in agenda.')
    if manca:
        L += ['', '**Appuntamenti scritti nelle note ma non in agenda** (da mettere in calendario):']
        L += ['- %s (%s): «%s»' % (m['cliente'], _it(m['data']), m['testo'][:140]) for m in manca]
    L += ['', '## 4. Cosa serve per restare in linea', '']
    for v in ob['voci']:
        if v['stato'] in ('in ritardo', 'allarme'):
            L.append('- **%s**: mancano %d; servono circa %s a settimana fino al %s.' % (v['nome'], v['manca'], v['ritmoSett'], _it(ob['al'])))
    if a['daCaricare']:
        L.append('- Caricare su Albert le **%d attività** ancora mancanti (registro ufficiale).' % a['daCaricare'])
    L.append('- Da completare a mano: mail inviate da Outlook, richieste a RC/RA, materiali da far approvare.')
    return '\n'.join(L) + '\n'


# ---------------------------------------------------------------- v3.16.2 — settimana per settimana
RX_NUMERO = re.compile(r'disattivat|inesistent|non esiste|numero (sbagliat|errat|variat|cambiat)|cambiato numero|non più attivo|fisso non', re.I)
RX_NON_CONGRUO = re.compile(r'non (gestisce|fa più|si occupa)|non è (più|piu) amministrator|(più|piu) amministrator|non vuole essere contattat|anagrafica (totalmente )?sbagliat|non pertinent|non congru|cancellar|chiuso lo studio|cessat|in pensione|deceduto|privato, già', re.I)
RX_NON_RISPONDE = re.compile(r'non rispond|nn rispond|non raggiungibil|irraggiungibil|nessuna risposta|squilla|staccat|assente|problemi? di connessione|probemi di connessione', re.I)
RX_PARLATO = re.compile(r'parlato|sentit|conosciut|riferit|conferm|disponibil|interessat|appuntament|ricontattat|chiede|vuole|organizzat|impegnat|call\b|segretari|proposto|dobbiamo vederci', re.I)
VOCI_SETT = ['appuntamenti', 'incontri', 'richieste', 'sopralluoghi', 'preventivi']


def esito_telefonata(e):
    """parlato · non_risponde · numero (variato/errato/inesistente) · non_congruo · senza_esito"""
    es, t = (e.get('esito') or '').lower(), e.get('testo') or ''
    if es == 'numero_errato' or RX_NUMERO.search(t):
        return 'numero'
    if RX_NON_CONGRUO.search(t):
        return 'non_congruo'
    if es in ('parlato', 'segreteria', 'appuntamento') or RX_PARLATO.search(t):
        return 'parlato'
    if es == 'non_risponde' or RX_NON_RISPONDE.search(t):
        return 'non_risponde'
    return 'senza_esito'


def _settimane_periodo(per):
    a = _d(per['dal'])
    a -= datetime.timedelta(days=a.weekday())
    r = []
    while a.isoformat() <= per['al']:
        b = a + datetime.timedelta(days=6)
        r.append({'sett': 'W%02d' % a.isocalendar()[1], 'dal': max(a.isoformat(), per['dal']), 'al': min(b.isoformat(), per['al'])})
        a = b + datetime.timedelta(days=1)
    return r


def settimane(oggi=None):
    """tabella settimana per settimana del periodo del contratto in corso: sottoprodotti, esiti delle telefonate,
       messaggi per canale, obiettivo «virtuale» della settimana (piano iniziale e piano di recupero) e proiezione"""
    oggi = oggi or datetime.date.today().isoformat()
    ob = obiettivi(oggi)
    per = next(p for p in PERIODI if p['nome'] == ob['periodo'])
    manuali = (S['leggi_json'](os.path.join(S['DATI'], 'obiettivi-settimane.json'), {}) or {}).get(per['nome']) or {}
    tot_giorni = giorni_lavorativi(per['dal'], per['al'])
    righe = []
    for w in _settimane_periodo(per):
        al = min(w['al'], oggi)
        r = dict(w, futura=w['dal'] > oggi, inCorso=w['dal'] <= oggi <= w['al'],
                 giorni=giorni_lavorativi(w['dal'], w['al']), giorniFatti=giorni_lavorativi(w['dal'], al) if w['dal'] <= oggi else 0)
        if not r['futura']:
            n = numeri(w['dal'], al)
            r['fatti'] = {k: n['contratto'][k]['fatti'] for k in VOCI_SETT}
            if r['fatti']['appuntamenti'] < r['fatti']['incontri']:
                r['fatti']['appuntamenti'] = r['fatti']['incontri']
            for k, v in (manuali.get(w['sett']) or {}).items():      # numeri messi a mano per la settimana
                r['fatti'][k] = v
            tel = {'totale': 0, 'parlato': 0, 'non_risponde': 0, 'numero': 0, 'non_congruo': 0, 'senza_esito': 0}
            for e in _eventi(w['dal'], al):
                if (e.get('tipoNota') or '') == 'telefonata' or 'telefonateNuovi' in (e.get('sottoprodotti') or []):
                    tel['totale'] += 1
                    tel[esito_telefonata(e)] += 1
            r['telefonate'] = tel
            msg = {'whatsapp': 0, 'sms': 0, 'mail': 0}
            for cv in S['leggi_json'](os.path.join(S['DATI'], 'conversazioni.json'), []) or []:
                ch = (cv.get('canale') or 'whatsapp').lower()
                ch = 'mail' if ch in ('email', 'mail', 'gmail') else ('sms' if ch == 'sms' else 'whatsapp')
                for m in cv.get('messaggi') or []:
                    q = (m.get('quando') or '')[:10]
                    if w['dal'] <= q <= al and m.get('da') == 'io' and not m.get('automatico'):
                        msg[ch] += 1
            for e in _eventi(w['dal'], al):                          # mail e sms registrati negli appunti
                t = (e.get('tipoNota') or '').lower()
                if e.get('fonte') == 'Clienti' and t in ('mail', 'sms'):
                    msg[t] += 1
            r['messaggi'] = msg
        righe.append(r)
    # obiettivo virtuale: piano iniziale (in proporzione ai giorni) e, da oggi, piano di recupero sui giorni restanti
    for k in VOCI_SETT:
        obk = per['obiettivi'][k]
        fatto = next(v['fatti'] for v in ob['voci'] if v['voce'] == k)
        manca = max(0, obk - fatto)
        restano = ob['giorniRestanti']
        for r in righe:
            r.setdefault('pianoIniziale', {})[k] = round(obk * r['giorni'] / tot_giorni, 1)
            if r['futura']:
                gg = r['giorni']
            elif r['inCorso']:
                gg = r['giorni'] - r['giorniFatti']
            else:
                gg = 0
            r.setdefault('daFare', {})[k] = round(manca * gg / restano, 1) if restano else 0
    # totale fatto per voce = quello degli obiettivi (comprese le rettifiche); differenza = «senza settimana»
    tot = {v['voce']: v['fatti'] for v in ob['voci']}
    senza = {k: max(0, tot[k] - sum((r.get('fatti') or {}).get(k, 0) for r in righe)) for k in VOCI_SETT}
    passati, totg = ob['giorniPassati'], ob['giorniTotali']
    proiezione = {k: round(tot[k] / passati * totg, 1) if passati else 0 for k in VOCI_SETT}
    return {'periodo': per['nome'], 'dal': per['dal'], 'al': per['al'], 'obiettivi': per['obiettivi'], 'righe': righe,
            'totali': tot, 'senzaSettimana': senza, 'proiezione': proiezione,
            'giorniPassati': passati, 'giorniRestanti': ob['giorniRestanti'], 'giorniTotali': totg}
