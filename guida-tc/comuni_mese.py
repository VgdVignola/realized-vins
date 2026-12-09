"""VinS Realized · Comuni assegnati del mese (v1.18.0, 27/11/2026). Solo regole Python, nessun modello di linguaggio.
Ogni mese un elenco di Comuni; ogni Comune percorre 4 fasi:
  1 Indagine · 2 Contatto (telefonata, soggetto, appuntamento) · 3 Incontro (illustrazione consulenza) · 4 Chiusura (contratto/avvio oppure stop con motivo).
Al passaggio di fase si crea la prossima azione (call to action / recall) con scadenza. I Comuni non chiusi passano al mese dopo.
File: dati/comuni-mese.json"""
import json, os, datetime, re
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
    except Exception: return {'mesi': {}}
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
