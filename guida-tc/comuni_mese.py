"""VinS Realized · Comuni assegnati del mese (v1.18.0, 27/11/2026). Solo regole Python, nessun modello di linguaggio.
Ogni mese un elenco di Comuni; ogni Comune percorre 4 fasi:
  1 Indagine · 2 Contatto (telefonata, soggetto, appuntamento) · 3 Incontro (illustrazione consulenza) · 4 Chiusura (contratto/avvio oppure stop con motivo).
Al passaggio di fase si crea la prossima azione (call to action / recall) con scadenza. I Comuni non chiusi passano al mese dopo.
File: dati/comuni-mese.json"""
import json, os, datetime, re, shutil, threading
_LUCCHETTO = globals().get('_LUCCHETTO') or threading.RLock()      # il 9903 ricarica il modulo a ogni richiesta: il lucchetto resta lo stesso
QUI = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(QUI, 'dati', 'comuni-mese.json')
FASI = {1: 'Indagine', 2: 'Contatto · telefonata, soggetto, appuntamento', 3: 'Incontro · illustrazione consulenza', 4: 'Chiusura · contratto e avvio'}
ESITI_INDAGINE = ['interessante', 'da approfondire', 'non interessante']
ESITI_INCONTRO = ['interessato', 'da richiamare', 'non interessato']
MOTIVI_STOP = ['già in Consip / convenzione attiva', 'nessun referente', 'non interessati', 'delibera rinviata', 'contratto con altro fornitore', 'altro']
SOGLIA_FERMO = {1: 5, 2: 7, 3: 10, 4: 15}          # giorni oltre i quali il Comune è segnalato «fermo»
PROSSIMA = {1: ('telefonata', 'Telefonare al Comune: individuare il soggetto e fissare l’appuntamento', 2),
            2: ('call_to_action', 'Preparare l’incontro: scheda del Comune e materiale della consulenza', 1),
            3: ('call_to_action', 'Inviare proposta / riepilogo della consulenza dopo l’incontro', 3)}


def _oggi(): return datetime.date.today()
def mese_corrente(): return _oggi().strftime('%Y-%m')
def _carica():
    try: return json.load(open(FILE))
    except FileNotFoundError: return {'mesi': {}}
    except ValueError:                               # v2.57.0: file rovinato = copia da parte e stop, mai ripartire da vuoto
        shutil.copy2(FILE, FILE + '.rovinato-' + _oggi().isoformat())
        raise RuntimeError('comuni-mese.json è rovinato: non lo riscrivo, recuperalo dal backup')
def _salva(d):
    tmp = FILE + '.tmp'; json.dump(d, open(tmp, 'w'), ensure_ascii=False, indent=1); os.replace(tmp, FILE)


def _comune(q):
    import diario_realized as DR
    q = (q or '').strip()
    c = next((k for k in DR._comuni() if k['ipa'].lower() == q.lower()), None)
    if c: return c
    t = list(DR.trova_comuni(q)) or list(DR.trova_comuni('comune di ' + q))
    return t[0] if t else None


def _nuovo(ipa, nome, origine=''):
    return {'ipa': ipa, 'nome': nome, 'fase': 1, 'stato': 'attivo', 'esito': '', 'soggetto': {}, 'stop': {}, 'azioni': [],
            'storia': [{'data': _oggi().isoformat(), 'evento': 'assegnato' + (' (' + origine + ')' if origine else '')}],
            'faseDal': _oggi().isoformat()}


def assegna(nomi, mese=None, origine='manuale'):
    """nomi: elenco di nomi/IPA (anche testo con virgole o a capo). Restituisce aggiunti e non trovati."""
    mese = mese or mese_corrente()
    if isinstance(nomi, str): nomi = [x.strip() for x in re.split(r'[\n,;\t]+', nomi) if x.strip()]
    d = _carica(); M = d['mesi'].setdefault(mese, {'comuni': {}, 'creato': _oggi().isoformat()})
    ok, no = [], []
    for n in nomi:
        c = _comune(n)
        if not c: no.append(n); continue
        if c['ipa'] not in M['comuni']:
            M['comuni'][c['ipa']] = _nuovo(c['ipa'], '%s (%s)' % (c['nome'], c.get('prov', '')), origine); ok.append(c['nome'])
            _azione(M['comuni'][c['ipa']], 'indagine', 'Indagine sul Comune: scheda, Consip/salvaguardia, fornitori, spesa', 3)
    _salva(d); return {'mese': mese, 'aggiunti': ok, 'nonTrovati': no, 'totale': len(M['comuni'])}


def _azione(r, tipo, testo, giorni, ora=''):
    a = {'id': '%s-%d' % (r['ipa'], len(r['azioni']) + 1), 'tipo': tipo, 'testo': testo, 'fase': r['fase'],
         'scadenza': (_oggi() + datetime.timedelta(days=giorni)).isoformat(), 'ora': ora, 'stato': 'da fare', 'creata': _oggi().isoformat()}
    r['azioni'].append(a); return a


def avanza(ipa, esito='', nota='', mese=None, soggetto=None, appuntamento=None):
    """chiude la fase attuale con un esito e passa alla successiva; crea la prossima azione.
    appuntamento = {'data': 'AAAA-MM-GG', 'ora': 'HH:MM', 'luogo': ''} per la fase 2 → 3"""
    mese = mese or mese_corrente(); d = _carica(); r = d['mesi'].get(mese, {}).get('comuni', {}).get(ipa)
    if not r: return {'errore': 'Comune non assegnato nel mese ' + mese}
    if r['stato'] != 'attivo': return {'errore': 'Comune già chiuso (' + r['stato'] + ')'}
    if soggetto: r['soggetto'].update({k: v for k, v in soggetto.items() if v})
    f = r['fase']
    for a in r['azioni']:
        if a['fase'] == f and a['stato'] == 'da fare': a['stato'] = 'fatta'; a['chiusa'] = _oggi().isoformat()
    r['storia'].append({'data': _oggi().isoformat(), 'evento': 'fase %d chiusa · %s' % (f, FASI[f]), 'esito': esito, 'nota': nota})
    nuova = None
    if f == 1 and esito == 'non interessante':
        return stop(ipa, 'non interessati', nota or 'esito indagine: non interessante', mese, _d=d)
    if f == 4:
        r['stato'] = 'contratto'; r['esito'] = esito or 'contrattualizzato'
    else:
        r['fase'] = f + 1; r['faseDal'] = _oggi().isoformat(); r['esito'] = esito
        if f == 2 and appuntamento and appuntamento.get('data'):
            nuova = {'id': '%s-%d' % (ipa, len(r['azioni']) + 1), 'tipo': 'appuntamento', 'testo': 'Incontro in Comune: illustrazione della consulenza' + ((' con ' + r['soggetto'].get('nome', '')) if r['soggetto'].get('nome') else ''),
                     'fase': 3, 'scadenza': appuntamento['data'], 'ora': appuntamento.get('ora', ''), 'luogo': appuntamento.get('luogo', ''), 'stato': 'da fare', 'creata': _oggi().isoformat()}
            r['azioni'].append(nuova)
        elif f in PROSSIMA:
            t, testo, g = PROSSIMA[f]; nuova = _azione(r, t, testo, g)
    _salva(d); return {'ok': True, 'comune': r, 'nuovaAzione': nuova}


def stop(ipa, motivo, nota='', mese=None, rientro='', _d=None):
    mese = mese or mese_corrente(); d = _d or _carica(); r = d['mesi'].get(mese, {}).get('comuni', {}).get(ipa)
    if not r: return {'errore': 'Comune non assegnato nel mese ' + mese}
    if not motivo: return {'errore': 'Lo stop richiede un motivo'}
    if not rientro:                                  # rientro predefinito: 6 mesi
        rientro = (_oggi() + datetime.timedelta(days=182)).isoformat()
    r['stato'] = 'stop'; r['stop'] = {'motivo': motivo, 'nota': nota, 'data': _oggi().isoformat(), 'rientro': rientro, 'fase': r['fase']}
    for a in r['azioni']:
        if a['stato'] == 'da fare': a['stato'] = 'annullata'
    r['storia'].append({'data': _oggi().isoformat(), 'evento': 'stop attività', 'esito': motivo, 'nota': nota})
    _azione(r, 'recall', 'Ricontattare il Comune (stop: %s)' % motivo, (datetime.date.fromisoformat(rientro) - _oggi()).days)
    _salva(d); return {'ok': True, 'comune': r}


ESITI_TEL = {'non_risponde': 'non risponde', 'segreteria': 'segreteria / collaboratore', 'numero_errato': 'numero errato',
             'parlato': 'parlato, da richiamare', 'appuntamento': 'appuntamento preso', 'non_interessato': 'non interessati'}
RICHIAMO = {'non_risponde': 2, 'segreteria': 2, 'numero_errato': 1, 'parlato': 7}          # giorni al prossimo richiamo, se non lo scegli tu


FESTE = {(1, 1), (1, 6), (4, 25), (5, 1), (6, 2), (8, 15), (10, 4), (11, 1), (12, 8), (12, 24), (12, 25), (12, 26), (12, 31)}      # nazionali (4/10 dal 2026), più le due vigilie


def _pasquetta(a):
    """lunedì dell'Angelo (calcolo gregoriano di Gauss-Meeus)"""
    g, c = a % 19, a // 100; h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30; i = h - (h // 28) * (1 - (h // 28) * (29 // (h + 1)) * ((21 - g) // 11))
    l = i - (a + a // 4 + i + 2 - c + c // 4) % 7; m = 3 + (l + 40) // 44
    return datetime.date(a, m, l + 28 - 31 * (m // 4)) + datetime.timedelta(days=1)


def feriale(d):
    """il primo giorno in cui un Comune risponde: niente sabati, domeniche e feste"""
    while d.weekday() > 4 or (d.month, d.day) in FESTE or d == _pasquetta(d.year): d += datetime.timedelta(days=1)
    return d


def _apri(d, mese, ipa, nome, origine):
    """la voce del Comune nel mese corrente: c'è già, si riporta da un mese passato, oppure entra ora"""
    M = d['mesi'].setdefault(mese, {'comuni': {}, 'creato': _oggi().isoformat()})
    r = M['comuni'].get(ipa)
    if not r:                                    # ancora aperto in un mese passato: si riporta, altrimenti entra ora
        da = next((m for m in sorted(d['mesi'], reverse=True) if m < mese and (d['mesi'][m]['comuni'].get(ipa) or {}).get('stato') == 'attivo'), None)
        if da:
            v = d['mesi'][da]['comuni'][ipa]; r = json.loads(json.dumps(v)); r['riportatoDa'] = da; v['stato'] = 'riportato'
            r['storia'].append({'data': _oggi().isoformat(), 'evento': 'riportato da ' + da})
        else: r = _nuovo(ipa, nome, origine)
        M['comuni'][ipa] = r
    return r


def telefonata(ipa, nome, esito, nota='', soggetto=None, quando='', ora='', luogo=''):
    """v2.57.0: la telefonata fa avanzare il Comune e crea sempre la prossima azione. Una sola scrittura.
    1 Indagine → 2 Contatto (hai chiamato) · appuntamento → 3 Incontro · non interessati → stop con rientro. Dalla fase 3 in poi la fase non cambia."""
    if esito not in ESITI_TEL: raise ValueError('scegli l’esito della telefonata')
    if quando:
        try: g = datetime.date.fromisoformat(quando)
        except ValueError: raise ValueError('data non valida')
        if g < _oggi(): raise ValueError('la prossima data è già passata')
    elif esito == 'appuntamento': raise ValueError('scrivi il giorno dell’appuntamento')
    else: g = feriale(_oggi() + datetime.timedelta(days=RICHIAMO.get(esito, 182)))
    if ora and not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', ora): raise ValueError('ora non valida')
    with _LUCCHETTO:
        d = _carica(); mese = mese_corrente(); r = _apri(d, mese, ipa, nome, 'telefonata')
        if soggetto: r['soggetto'].update({k: v for k, v in soggetto.items() if v})
        prima = r['fase']; oggi = _oggi().isoformat()
        if r['stato'] == 'stop' and esito in ('parlato', 'appuntamento', 'segreteria'):
            r['stato'] = 'attivo'; r['faseDal'] = oggi; r['storia'].append({'data': oggi, 'evento': 'riaperto dopo lo stop'})
        if esito == 'non_interessato' and r['stato'] != 'contratto':
            if r['stato'] == 'stop':
                for a in r['azioni']:
                    if a['stato'] == 'da fare': a['stato'] = 'annullata'
            x = stop(ipa, 'non interessati', nota or 'telefonata', mese, g.isoformat(), _d=d)
            return {'comune': x['comune'], 'azione': x['comune']['azioni'][-1], 'fasePrima': prima}
        def fase(n):
            for a in r['azioni']:
                if a['fase'] < n and a['stato'] == 'da fare': a['stato'] = 'fatta'; a['chiusa'] = oggi
            r['storia'].append({'data': oggi, 'evento': 'fase %d chiusa · %s' % (r['fase'], FASI[r['fase']]), 'esito': 'telefonata: ' + ESITI_TEL[esito]}); r['fase'] = n; r['faseDal'] = oggi
        chiamate = [a for a in r['azioni'] if a['stato'] == 'da fare' and a['tipo'] in ('telefonata', 'recall')]
        a = None
        if esito in ('non_risponde', 'segreteria', 'numero_errato'):
            if chiamate:
                a = chiamate[0]; a.update(scadenza=g.isoformat(), ora=ora, tentativi=a.get('tentativi', 0) + 1)
                if esito == 'numero_errato': a['testo'] = 'Cercare il numero giusto e telefonare'
        else:
            for x in chiamate: x['stato'] = 'fatta'; x['chiusa'] = oggi
        if r['stato'] == 'attivo' and r['fase'] == 1: fase(2)
        if a: a['stato'] = 'da fare'; a.pop('chiusa', None); a['fase'] = r['fase']
        if esito == 'appuntamento':
            if r['stato'] == 'attivo' and r['fase'] < 3: fase(3)
            a = _azione(r, 'appuntamento', 'Incontro in Comune: illustrazione della consulenza' + ((' con ' + r['soggetto']['nome']) if r['soggetto'].get('nome') else ''), 0, ora); a.update(scadenza=g.isoformat(), luogo=luogo)
        elif not a:
            testo = {'numero_errato': 'Cercare il numero giusto e telefonare', 'parlato': 'Richiamare' + (': ' + nota[:80] if nota else ' il Comune')}.get(esito, 'Richiamare il Comune: ' + ESITI_TEL[esito])
            a = _azione(r, 'telefonata', testo, 0, ora); a['scadenza'] = g.isoformat()
            if esito != 'parlato': a['tentativi'] = 1
        _salva(d); return {'comune': r, 'azione': a, 'fasePrima': prima}


ESITI_VISITA = {'interessato': 'interessati', 'da_richiamare': 'da richiamare', 'non_interessato': 'non interessati', 'rimandato': 'incontro rimandato'}


def visita(ipa, nome, esito, passo='', soggetto=None, quando='', ora='', incontro=False):
    """v2.66.0: la visita fatta fa avanzare il Comune e crea sempre la prossima azione. Una sola scrittura.
    interessati → 4 Chiusura · da richiamare → resta in 3 Incontro · non interessati → stop con rientro. incontro: il prossimo passo è un altro incontro."""
    if esito not in ESITI_VISITA: raise ValueError('scegli com’è andata la visita')
    if quando:
        try: g = datetime.date.fromisoformat(quando)
        except ValueError: raise ValueError('data non valida')
        if g < _oggi(): raise ValueError('la prossima data è già passata')
    elif esito == 'rimandato': raise ValueError('scrivi il nuovo giorno dell’incontro')
    else: g = feriale(_oggi() + datetime.timedelta(days={'interessato': PROSSIMA[3][2], 'da_richiamare': 7}.get(esito, 182)))
    if ora and not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', ora): raise ValueError('ora non valida')
    with _LUCCHETTO:
        d = _carica(); mese = mese_corrente(); oggi = _oggi().isoformat(); r = _apri(d, mese, ipa, nome, 'visita'); prima = r['fase']
        if soggetto: r['soggetto'].update({k: v for k, v in soggetto.items() if v})
        if esito == 'rimandato':                     # v2.67.0: l'incontro non c'è stato; la fase non cambia e il vecchio appuntamento lascia il posto al nuovo
            vecchi = sorted([a for a in r['azioni'] if a['stato'] == 'da fare' and a['tipo'] == 'appuntamento'], key=lambda a: a['scadenza']); v = vecchi[0] if vecchi else {}
            if v: v['stato'] = 'annullata'; v['chiusa'] = oggi
            if r['stato'] == 'stop': r['stato'] = 'attivo'; r['faseDal'] = oggi
            a = _azione(r, 'appuntamento', v.get('testo') or passo[:120] or 'Incontro in Comune: illustrazione della consulenza', 0, ora); a.update(scadenza=g.isoformat(), luogo=v.get('luogo', ''))
            r['storia'].append({'data': oggi, 'evento': 'incontro rimandato al ' + g.isoformat()}); _salva(d); return {'comune': r, 'azione': a, 'fasePrima': prima}
        for a in r['azioni']:                        # l'incontro di oggi e i richiami in sospeso sono superati dalla visita; un incontro futuro resta
            if a['stato'] == 'da fare' and (a['tipo'] in ('telefonata', 'recall') or a['fase'] < 3 or (a['tipo'] == 'appuntamento' and a['scadenza'] <= oggi)): a['stato'] = 'fatta'; a['chiusa'] = oggi
        if esito == 'non_interessato' and r['stato'] != 'contratto':
            x = stop(ipa, 'non interessati', passo or 'visita', mese, g.isoformat(), _d=d)
            return {'comune': x['comune'], 'azione': x['comune']['azioni'][-1], 'fasePrima': prima}
        if r['stato'] == 'stop': r['stato'] = 'attivo'; r['faseDal'] = oggi; r['storia'].append({'data': oggi, 'evento': 'riaperto dopo lo stop'})
        n = max(r['fase'], 4 if esito == 'interessato' else 3); r['storia'].append({'data': oggi, 'evento': 'visita fatta', 'esito': ESITI_VISITA[esito]})
        if r['stato'] == 'attivo' and n != r['fase']: r['fase'] = n; r['faseDal'] = oggi
        r['esito'] = ESITI_VISITA[esito]
        if incontro and quando: a = _azione(r, 'appuntamento', passo[:120] or 'Nuovo incontro in Comune', 0, ora)
        elif esito == 'interessato': a = _azione(r, 'call_to_action', passo[:120] or PROSSIMA[3][1], 0, ora)
        else: a = _azione(r, 'telefonata', 'Richiamare dopo la visita' + (': ' + passo[:80] if passo else ''), 0, ora)
        a['scadenza'] = g.isoformat(); _salva(d); return {'comune': r, 'azione': a, 'fasePrima': prima}


def fotografia(ipa):
    """v2.67.0: com'è il Comune in ogni mese, per poter annullare un esito → {mese: voce}"""
    return json.loads(json.dumps({m: v['comuni'][ipa] for m, v in _carica()['mesi'].items() if ipa in (v.get('comuni') or {})}))


def ripristina(ipa, prima, dopo):
    """torna a «prima» solo se il Comune è ancora come lo aveva lasciato l'esito («dopo»); False se nel frattempo è cambiato"""
    with _LUCCHETTO:
        if fotografia(ipa) != dopo: return False
        d = _carica()
        for m in set(prima) | set(dopo):
            C = d['mesi'].setdefault(m, {'comuni': {}, 'creato': _oggi().isoformat()})['comuni']
            if m in prima: C[ipa] = json.loads(json.dumps(prima[m]))
            else: C.pop(ipa, None)
        _salva(d); return True


def azione_stato(ipa, aid, stato, mese=None, rinvio_giorni=0, nota=''):
    """stato: fatta / rinviata / non risponde (riprogramma +2 giorni, conta i tentativi)"""
    mese = mese or mese_corrente(); d = _carica(); r = d['mesi'].get(mese, {}).get('comuni', {}).get(ipa)
    a = next((x for x in (r or {}).get('azioni', []) if x['id'] == aid), None)
    if not a: return {'errore': 'azione non trovata'}
    if stato == 'non risponde':
        a['tentativi'] = a.get('tentativi', 0) + 1; rinvio_giorni = rinvio_giorni or 2; stato = 'da fare'
    if rinvio_giorni:
        a['scadenza'] = (max(_oggi(), datetime.date.fromisoformat(a['scadenza'])) + datetime.timedelta(days=int(rinvio_giorni))).isoformat()
        stato = 'da fare' if stato in ('rinviata', 'da fare') else stato
    a['stato'] = stato
    if nota: a['nota'] = nota
    r['storia'].append({'data': _oggi().isoformat(), 'evento': 'azione «%s»: %s' % (a['testo'][:60], stato + (' (+%sg)' % rinvio_giorni if rinvio_giorni else ''))})
    _salva(d); return {'ok': True, 'azione': a}


def soggetto(ipa, dati, mese=None):
    mese = mese or mese_corrente(); d = _carica(); r = d['mesi'].get(mese, {}).get('comuni', {}).get(ipa)
    if not r: return {'errore': 'Comune non assegnato'}
    r['soggetto'].update({k: v for k, v in dati.items() if k in ('nome', 'ruolo', 'telefono', 'email', 'reperibilita') and v is not None})
    _salva(d); return {'ok': True, 'soggetto': r['soggetto']}


def riporta(da, a=None):
    """i Comuni ancora attivi nel mese «da» passano al mese «a» (stessa fase e azioni aperte)"""
    a = a or mese_corrente(); d = _carica(); S = d['mesi'].get(da, {}).get('comuni', {})
    M = d['mesi'].setdefault(a, {'comuni': {}, 'creato': _oggi().isoformat()}); n = 0
    for ipa, r in S.items():
        if r['stato'] == 'attivo' and ipa not in M['comuni']:
            x = json.loads(json.dumps(r)); x['riportatoDa'] = da; x['storia'].append({'data': _oggi().isoformat(), 'evento': 'riportato da ' + da})
            M['comuni'][ipa] = x; r['stato'] = 'riportato'; n += 1
    _salva(d); return {'ok': True, 'riportati': n}


def vista(mese=None):
    mese = mese or mese_corrente(); d = _carica(); M = d['mesi'].get(mese, {'comuni': {}}); oggi = _oggi()
    L = []
    for r in M['comuni'].values():
        aperte = sorted([a for a in r['azioni'] if a['stato'] == 'da fare'], key=lambda a: (a['scadenza'], a.get('ora') or ''))
        fermo = (oggi - datetime.date.fromisoformat(r.get('faseDal') or oggi.isoformat())).days
        L.append({**r, 'prossima': aperte[0] if aperte else None, 'aperte': len(aperte), 'giorniFase': fermo,
                  'fermo': r['stato'] == 'attivo' and fermo > SOGLIA_FERMO.get(r['fase'], 7),
                  'scaduta': bool(aperte and aperte[0]['scadenza'] < oggi.isoformat())})
    L.sort(key=lambda r: (r['stato'] != 'attivo', r['fase'], (r['prossima'] or {}).get('scadenza', '9')))
    cont = {'assegnati': len(L), 'indagine': sum(1 for r in L if r['stato'] == 'attivo' and r['fase'] == 1),
            'contatto': sum(1 for r in L if r['stato'] == 'attivo' and r['fase'] == 2), 'incontro': sum(1 for r in L if r['stato'] == 'attivo' and r['fase'] == 3),
            'chiusura': sum(1 for r in L if r['stato'] == 'attivo' and r['fase'] == 4), 'contratti': sum(1 for r in L if r['stato'] == 'contratto'),
            'stop': sum(1 for r in L if r['stato'] == 'stop'), 'fermi': sum(1 for r in L if r['fermo'])}
    return {'mese': mese, 'mesi': sorted(d['mesi']), 'comuni': L, 'contatori': cont, 'fasi': FASI,
            'esitiIndagine': ESITI_INDAGINE, 'esitiIncontro': ESITI_INCONTRO, 'motiviStop': MOTIVI_STOP}


def agenda(giorni=0, mese=None):
    """azioni aperte fino a oggi+giorni (scadute incluse), per avvisi e recap"""
    lim = (_oggi() + datetime.timedelta(days=giorni)).isoformat(); out = []
    for r in vista(mese)['comuni']:
        if r['stato'] not in ('attivo', 'stop'): continue
        for a in r['azioni']:
            if a['stato'] == 'da fare' and a['scadenza'] <= lim: out.append({**a, 'ipa': r['ipa'], 'comune': r['nome'], 'soggetto': r['soggetto']})
    return sorted(out, key=lambda a: (a['scadenza'], a.get('ora') or '99'))


def testo_tg(mese=None):
    v = vista(mese); c = v['contatori']
    R = ['🗂 Comuni del mese %s · %d assegnati' % (v['mese'], c['assegnati']),
         '1 Indagine %d · 2 Contatto %d · 3 Incontro %d · 4 Chiusura %d · ✅ Contratti %d · ⛔ Stop %d%s' % (c['indagine'], c['contatto'], c['incontro'], c['chiusura'], c['contratti'], c['stop'], (' · ⚠️ fermi %d' % c['fermi']) if c['fermi'] else '')]
    for r in v['comuni'][:25]:
        if r['stato'] != 'attivo': continue
        p = r['prossima']
        R.append('%s %s · F%d%s%s' % ('⚠️' if r['fermo'] or r['scaduta'] else '•', r['nome'], r['fase'],
                                      (' · ' + p['testo'][:50] + ' entro ' + p['scadenza'][8:] + '/' + p['scadenza'][5:7]) if p else '', (' · 👤 ' + r['soggetto'].get('nome', '')) if r['soggetto'].get('nome') else ''))
    return '\n'.join(R)
