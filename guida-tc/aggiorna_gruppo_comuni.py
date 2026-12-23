"""VinS Realized · AGGIORNAMENTO TOTALE di un Comune o di un GRUPPO di Comuni, con piano, indicazioni, date e report (v1.96.0, 07/12/2026).
Solo Python, nessun modello di linguaggio. I dati si AGGIUNGONO, non si sostituiscono. Le date vanno nel registro unico registro_date.py.

Per ogni Comune e per ogni area dice cosa si fa e con quale fonte; dove un'area non si può aggiornare scrive «n/d» con il motivo.
  albo       rilettura dell'albo pretorio (lettore della piattaforma; Urbi: atti in pubblicazione)
  durate     determine dei contratti luce/gas non ancora lette (durata del contratto)
  pagamenti  sezione «Pagamenti» dell'amministrazione trasparente
  gare       avvisi di gara sul sito del Comune (in blocco per regione)
  anagrafica confronto sito/PEC con l'ultimo Indice PA scaricato
  siope, contratti (ANAC)  file nazionali: n/d nel gruppo (giro notturno per tutti); con --integrale (massimo 5 Comuni) si lancia
                           anche aggiorna_comune.py, che riscarica SIOPE, ANAC, Indice PA e sito per quel Comune
  consip     verifica per regione: n/d per il singolo Comune (rotazione mensile)
Alla fine ricalcola l'anagrafe (date per area) e scrive il report in studi/report-giri/ e dati/giri/ (visibile su 9905/giri).

Uso: python3 aggiorna_gruppo_comuni.py [--piano] [--integrale] (--ipa c_f839 … | --nome "Nola" … | --provincia NA … | --regione Basilicata …)"""
import os, sys, json, time, csv, io, glob, datetime, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
import registro_date as RD

QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); PY = sys.executable
GIRI = os.path.join(D, 'giri'); REP = os.path.join(os.path.dirname(QUI), 'studi', 'report-giri')
STATO = os.path.join(D, 'aggiorna-gruppo-stato.json')
ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))
FONTI_UFF = os.path.join(os.path.dirname(QUI), 'fonti-ufficiali')
ND = 'n/d'; L = threading.Lock(); MAX_INTEGRALE = 5
AREE = ['albo', 'durate', 'pagamenti', 'gare', 'anagrafica', 'siope', 'contratti', 'consip']
FONTE = {'albo': 'albo', 'durate': 'durate', 'pagamenti': 'pagamenti', 'gare': 'gare', 'anagrafica': 'ipa', 'siope': 'siope', 'contratti': 'anac', 'consip': 'consip'}


def j(n, d=None):
    try: return json.load(open(os.path.join(D, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(D, n), d)
    except Exception: return d


CONF = os.path.join(D, 'aggiorna-gruppo-config.json'); MAX_PARALLELI = 32; BASE_PARALLELI = 20   # v2.11.0: massimo 32 (regime notte del server)
RIPRESA = os.path.join(D, 'aggiorna-gruppo-ripresa.json')
def conf(**k):
    """v1.99.0: impostazioni lette a ogni Comune: paralleli, pausa (si attende), ferma (i Comuni non partiti vanno in ripresa)"""
    try: c = json.load(open(CONF))
    except Exception: c = {}
    if k: c.update(k); c['cambiato'] = ora(); json.dump(c, open(CONF, 'w'), ensure_ascii=False)
    return c


def paralleli(n=None):
    """v1.98.0: Comuni elaborati insieme: base 5, regolabile da 1 a 20 (pagina 9905/aggiorna-comuni o --paralleli N)"""
    if n is not None:
        n = max(1, min(MAX_PARALLELI, int(n))); conf(paralleli=n); return n
    try: return max(1, min(MAX_PARALLELI, int(json.load(open(CONF)).get('paralleli', BASE_PARALLELI))))
    except Exception: return BASE_PARALLELI


def ora(): return datetime.datetime.now().isoformat(timespec='seconds')


LOGD = os.path.join(D, 'log-aggiornamenti'); LOGF = [None]   # v2.0.0: log per giro in dati/log-aggiornamenti (non più in /tmp)
def log(msg, liv='info'):
    if not LOGF[0]: return
    with L, open(LOGF[0], 'a') as f: f.write(f'{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {liv.upper():6} {msg}\n')


def host_albo(P, ipa):
    p = P.get(ipa) or {}; u = (p.get('link_albo') or [p.get('sito') or ''])[0] or ''
    return u.split('//')[-1].split('/')[0].lower()


def limiti_host():   # dalla dashboard: massimo di Comuni insieme sullo stesso sito (es. 403 da servizipubblicaamministrazione.it)
    try: return {k.lower(): int(v) for k, v in json.load(open(os.path.join(D, 'pianificazione-aggiornamenti.json'))).get('limitiHost', {}).items()}
    except Exception: return {}


def limite_host_base():   # v2.11.0: per ogni altro sito al massimo N Comuni insieme (piattaforme condivise: Halley, Urbi…)
    try: return int(json.load(open(os.path.join(D, 'pianificazione-aggiornamenti.json'))).get('limiteHostBase', 5))
    except Exception: return 5


def scegli(args):
    R = j('rubrica-comuni.json', {}).get('comuni', [])
    PR = {'AV': 'Campania', 'BN': 'Campania', 'CE': 'Campania', 'NA': 'Campania', 'SA': 'Campania'}
    for c in R:
        if not c.get('regione') and c.get('provincia') in PR: c['regione'] = PR[c['provincia']]  # in rubrica la Campania ha regione vuota
    def val(flag):
        if flag not in args: return []
        i = args.index(flag) + 1; out = []
        while i < len(args) and not args[i].startswith('--'): out.append(args[i]); i += 1
        return out
    ipa, nomi = set(val('--ipa')), {n.lower() for n in val('--nome')}
    prov, reg = {p.upper() for p in val('--provincia')}, {r.lower() for r in val('--regione')}
    return [c for c in R if c['ipa'] in ipa or (c.get('nome') or '').lower() in nomi or (c.get('provincia') or '') in prov or (c.get('regione') or '').lower() in reg]


def piano(c, P, voci, AN, integrale):
    """indicazioni per area: (azione: «si fa» | n/d, come / perché n/d, data dell'ultimo aggiornamento)"""
    ipa = c['ipa']; p = P.get(ipa) or {}; a = (AN.get(ipa) or {}).get('aree', {})
    agg = lambda k: (a.get(k) or {}).get('aggiornato', ND)
    links = p.get('link_albo') or []; urbi = any('/urbi/progs/urp/' in l for l in links)
    det = [v for v in voci.get(ipa, []) if v.get('atto')]
    naz = 'si fa' if integrale else ND
    return {
        'albo': ('si fa', f'lettore {p.get("piattaforma") or "generico"}' + (' + Urbi (atti in pubblicazione)' if urbi else ''), agg('albo')) if (p.get('sito') or links or c.get('sito'))
                else (ND, 'nessun sito né link all\'albo: cercarlo a mano', agg('albo')),
        'durate': ('si fa', f'{len(det)} determine collegate ai CIG luce/gas (si leggono solo quelle senza durata)', agg('durate')) if det
                  else (ND, 'nessuna determina collegata ai CIG luce/gas', agg('durate')),
        'pagamenti': ('si fa', 'sezione Pagamenti dell\'amministrazione trasparente', agg('pagamenti')) if c.get('sito') else (ND, 'nessun sito in rubrica', agg('pagamenti')),
        'gare': ('si fa', 'pagine bandi/avvisi del sito del Comune', ((RD.esplicite().get(ipa) or {}).get('gare') or {}).get('lettoIl') or ND) if c.get('sito') else (ND, 'nessun sito in rubrica', ND),
        'anagrafica': ('si fa', 'Indice PA, amministratori e sito (aggiorna_comune.py)' if integrale else 'confronto con l\'ultimo Indice PA scaricato', agg('anagrafica')),
        'siope': (naz, 'SIOPE riscaricato per questo Comune (aggiorna_comune.py)' if integrale else f'file nazionale: si aggiorna ogni notte per tutti (integrale solo fino a {MAX_INTEGRALE} Comuni)', agg('siope')),
        'contratti': (naz, 'ANAC ultimi 3 mesi per questo Comune (aggiorna_comune.py)' if integrale else f'file nazionali ANAC: ogni notte per tutti (integrale solo fino a {MAX_INTEGRALE} Comuni)', agg('contratti')),
        'consip': (ND, 'verifica per regione nella rotazione mensile', agg('consip')),
    }


# ---------------- passi per un Comune ----------------
def p_albo(c, p):
    import estrai_atti_energia as E
    out = []
    r = dict(p) if p else {'ipa': c['ipa'], 'nome': c['nome'], 'provincia': c['provincia'], 'sito': c.get('sito'), 'piattaforma': None, 'link_albo': []}
    ok = False
    try:
        e = E.estrai(r); ok = e is not None
        out.append(f'albo {r.get("piattaforma") or "generico"}: ' + (f'{e["n_atti"]} atti su energia trovati' if e else 'nessun lettore adatto'))
        with L:
            letture = j('albo-letture.json', {})
            letture[c['ipa']] = {'quando': datetime.date.today().isoformat(), 'piattaforma': (e or {}).get('piattaforma') or r.get('piattaforma'), 'n_atti': (e or {}).get('n_atti', 0),
                                 'esito': 'letto' if e else 'nessun adattatore', 'note': str((e or {}).get('note') or '')[:200], 'mirato': True}
            json.dump(letture, open(os.path.join(D, 'albo-letture.json'), 'w'), ensure_ascii=False)
    except Exception as ex:
        out.append('albo: errore ' + repr(ex)[:150])
    if any('/urbi/progs/urp/' in l for l in (r.get('link_albo') or [])):
        try:
            import albo_urbi_settimana as AU
            _, n, nuovi, _ = AU.uno(r); out.append(f'Urbi: {n} atti in pubblicazione, {nuovi} nuovi'); ok = True
        except Exception as ex: out.append('Urbi: errore ' + repr(ex)[:150])
    return ok, out


GIORNI_PAGAMENTI = 7
def p_pagamenti(c):
    # v1.98.0: si rileggono solo se l'ultimo aggiornamento ha più di 7 giorni (i dati già presenti restano)
    try:
        with L:
            if '_E' not in _REG: _REG['_E'] = RD.esplicite()   # registro date letto una volta per giro
        u = (((_REG['_E'].get(c['ipa']) or {}).get('pagamenti') or {}).get('lettoIl') or '')[:10]
        if u and (datetime.date.today() - datetime.date.fromisoformat(u)).days < GIORNI_PAGAMENTI:
            return 'recente', [f'pagamenti: già aggiornati il {u} (meno di {GIORNI_PAGAMENTI} giorni), riletti al prossimo giro']
    except Exception: pass
    try:
        x = subprocess.run([PY, 'trasparenza_pagamenti.py', '--ipa', c['ipa'], ICLOUD], cwd=QUI, capture_output=True, text=True, timeout=900, env={**os.environ, 'FORZA': '1'})
        coda = ((x.stdout or '') + (x.stderr or '')).strip().splitlines()[-1:]
        return x.returncode == 0, ['pagamenti: ' + ((coda[0] if coda else '') or 'fatto')[:200]]
    except subprocess.TimeoutExpired: return False, ['pagamenti: tempo scaduto (15 min)']


def p_durate(c, voci):
    import determine_scadenze as DS
    det = [v for v in voci.get(c['ipa'], []) if v.get('atto')]
    C = j('scadenze-determine.json', {}); fatti = trovate = 0
    for v in det:
        if (C.get(v['cig']) or {}).get('esito') == 'durata trovata': continue
        try: r = DS.leggi(v)
        except Exception as ex: r = {'esito': 'errore ' + repr(ex)[:80], 'quando': datetime.date.today().isoformat()}
        with L:
            C = j('scadenze-determine.json', {}); C[v['cig']] = r; json.dump(C, open(os.path.join(D, 'scadenze-determine.json'), 'w'), ensure_ascii=False)
        fatti += 1; trovate += r.get('esito') == 'durata trovata'
    return True, [f'determine: {fatti} lette ora, {trovate} durate trovate, {len(det) - fatti} già con durata']


_ENTI = {}; _REG = {}
def _enti():
    """v1.98.0: Indice PA letto UNA volta per giro (prima si rileggeva l'intero enti.csv per ogni Comune)"""
    with L:
        if not _ENTI:
            prec = sorted(d for d in glob.glob(os.path.join(FONTI_UFF, '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]')) if os.path.exists(os.path.join(d, 'enti.csv')))
            _ENTI['data'] = os.path.basename(prec[-1]) if prec else None; _ENTI['righe'] = {}
            if prec:
                for x in csv.DictReader(io.StringIO(open(os.path.join(prec[-1], 'enti.csv'), encoding='utf-8-sig', errors='ignore').read())):
                    if x.get('Codice_Categoria') == 'L6' or x.get('Codice_IPA', '').startswith('c_'): _ENTI['righe'][x.get('Codice_IPA')] = {k: x.get(k, '') for k in ('Sito_istituzionale', 'Mail1')}
    return _ENTI


def p_anagrafica(c):
    E = _enti(); prec = [E['data']] if E['data'] else []
    if not prec: return False, ['anagrafica: n/d, nessun Indice PA scaricato']
    x = E['righe'].get(c['ipa'])
    if x:
            dif = [f'{k}: rubrica «{c.get(k) or ""}» → Indice PA «{v}»' for k, v in (('sito', x.get('Sito_istituzionale', '')), ('pec', x.get('Mail1', '')))
                   if v and (c.get(k) or '').rstrip('/').replace('https://', '').replace('http://', '') != v.rstrip('/').replace('https://', '').replace('http://', '')]
            return True, [f'anagrafica: Indice PA del {prec[-1]}: ' + ('; '.join(dif) + ' (da riportare in rubrica)' if dif else 'sito e PEC invariati')]
    return False, ['anagrafica: Comune non trovato nell\'Indice PA']


def p_integrale(c):
    try:
        x = subprocess.run([PY, 'aggiorna_comune.py', c['ipa']], cwd=QUI, capture_output=True, text=True, timeout=5400)
        st = j(os.path.join('aggiorna-comune', c['ipa'] + '.json'), {}) or {}
        passi = {p['passo']: p for p in st.get('passi', [])}
        ok = lambda pre: any(k.startswith(pre) and v.get('ok') for k, v in passi.items())
        return {'anagrafica': ok('1/7'), 'siope': ok('2/7 SIOPE'), 'contratti': ok('3/7')}, ['integrale: ' + (st.get('fase') or 'fatto')[:200]]
    except subprocess.TimeoutExpired: return {}, ['integrale: tempo scaduto (90 min)']


def uno(c, P, voci, AN, integrale):
    pl = piano(c, P, voci, AN, integrale); oggi = datetime.date.today().isoformat(); esiti = {}
    integ = {}
    if integrale:
        integ, r = p_integrale(c); esiti['_integrale'] = ('ok' if integ and all(integ.values()) else 'errore', ' · '.join(r))
    for k in AREE:
        fa, come, _ = pl[k]
        if fa != 'si fa': esiti[k] = (ND, come); continue
        try:
            if k == 'albo': ok, r = p_albo(c, P.get(c['ipa']))
            elif k == 'durate': ok, r = p_durate(c, voci)
            elif k == 'pagamenti': ok, r = p_pagamenti(c)
            elif k == 'gare': esiti[k] = ('in blocco', 'per regione, dopo i Comuni'); continue
            elif k == 'anagrafica':
                ok, r = p_anagrafica(c)
                if integrale: ok = ok or integ.get('anagrafica', False)
            elif k in ('siope', 'contratti'): ok, r = integ.get(k, False), [f'{k}: ' + ('riscaricato' if integ.get(k) else 'non riuscito (vedi aggiorna-comune)')]
        except Exception as ex: ok, r = False, [f'{k}: errore {repr(ex)[:150]}']
        if ok == 'recente': esiti[k] = ('recente', ' · '.join(r)); continue   # data invariata: non è stato riletto
        esiti[k] = ('ok' if ok else 'errore', ' · '.join(r))
        if ok: RD.imposta([c['ipa']], FONTE[k], None, oggi)
    RD.imposta([c['ipa']], 'totale', None, oggi)
    with L:
        S = j('aggiorna-gruppo-stato.json', {}); S.setdefault('fatti', []).append(c['nome']); S['ultimo'] = c['nome']
        json.dump(S, open(STATO, 'w'), ensure_ascii=False)
    return c, pl, esiti


TEMPI = []
def report(etichetta, ris, gare, t0, inizio, integrale):
    col = {'ok': '🟢', 'errore': '🔴', ND: '⚪', 'in blocco': '🟢', 'recente': '🔵'}
    passi = []
    for c, pl, es in ris:
        an = [('errore', f'{k}: {v[1][:200]}') for k, v in es.items() if v[0] == 'errore']
        passi.append({'chiave': c['ipa'], 'nome': f'{c["nome"]} ({c["provincia"]})', 'secondi': 0, 'esito': 'rosso' if an else 'verde', 'anomalie': an, 'nuovi': {},
                      'sotto': [{'cmd': k, 'rc': 0 if v[0] in ('ok', 'in blocco') else (None if v[0] == ND else 1), 'secondi': 0, 'coda': [f'{v[0]} · {v[1]}']} for k, v in es.items()]})
    if gare:
        passi.append({'chiave': 'gare', 'nome': 'Gare sui siti dei Comuni', 'secondi': 0, 'esito': 'verde' if all(g[1] for g in gare) else 'rosso',
                      'anomalie': [('errore', g[0] + ': ' + g[2]) for g in gare if not g[1]], 'nuovi': {}, 'sotto': [{'cmd': g[0], 'rc': 0 if g[1] else 1, 'secondi': 0, 'coda': [g[2]]} for g in gare]})
    an = [a for p in passi for a in p['anomalie']]
    oggi = datetime.date.today().isoformat(); nome = f'comuni-{etichetta}'
    rep = {'giro': nome, 'data': oggi, 'inizio': inizio, 'fine': ora(), 'passi': passi, 'anomalieTot': an, 'esito': 'rosso' if an else 'verde', 'metrichePrima': {}, 'metricheDopo': {}}
    os.makedirs(GIRI, exist_ok=True); os.makedirs(REP, exist_ok=True)
    base = f'{oggi}_{nome}_{datetime.datetime.now():%H%M}'
    json.dump(rep, open(os.path.join(GIRI, base + '.json'), 'w'), ensure_ascii=False, indent=1)
    with open(os.path.join(GIRI, 'anomalie.jsonl'), 'a') as f:
        for p in passi:
            for liv, t in p['anomalie']: f.write(json.dumps({'quando': rep['fine'], 'giro': nome, 'passo': p['chiave'], 'livello': liv, 'testo': t, 'stato': 'aperta'}, ensure_ascii=False) + '\n')
    AN = (j('anagrafe-comuni.json', {}) or {}).get('comuni', {})
    ar = ['albo', 'contratti', 'siope', 'durate', 'consip', 'pagamenti', 'anagrafica']
    Lm = [f'# Aggiornamento totale · {etichetta} · {oggi}', '',
          f'**Esito: {"🔴 CON ERRORI" if an else "🟢 OK"}** · {len(ris)} Comuni · {round((time.time() - t0) / 60)} min · {"integrale (con SIOPE/ANAC)" if integrale else "gruppo (SIOPE/ANAC n/d: giro notturno)"}', '',
          '## Tempi', '', f'- inizio {inizio[11:16]} · fine {ora()[11:16]} · durata **{int(time.time() - t0) // 3600} h {int(time.time() - t0) % 3600 // 60} min**',
          f'- ritmo **{round(len(ris) / max(time.time() - t0, 1) * 60, 1)} Comuni al minuto** · Comuni in parallelo: {paralleli()} (a fine giro)'
          + (f' · tempo medio per Comune {round(sum(t for _, t in TEMPI) / len(TEMPI))} s' if TEMPI else ''),
          ('- Comuni più lenti: ' + ', '.join(f'{n} {round(t / 60, 1)} min' for n, t in sorted(TEMPI, key=lambda x: -x[1])[:5])) if TEMPI else '', '',
          '## Cosa è stato fatto', '', '| Comune | ' + ' | '.join(AREE) + ' |', '|---|' + '---|' * len(AREE)]
    for c, pl, es in ris:
        Lm.append(f'| {c["nome"]} ({c["provincia"]}) | ' + ' | '.join(col.get((es.get(k) or (ND,))[0], '⚪') for k in AREE) + ' |')
    Lm += ['', '🟢 aggiornato ora · 🔵 aggiornato da meno di 7 giorni, non riletto · 🔴 errore · ⚪ n/d (motivo nelle indicazioni)', '', '## Data dell\'ultimo aggiornamento per area (dopo questo giro)', '',
           '| Comune | Punteggio | ' + ' | '.join(ar) + ' |', '|---|---:|' + '---|' * len(ar)]
    for c, pl, es in ris:
        x = AN.get(c['ipa']) or {}
        Lm.append(f'| {c["nome"]} | {x.get("punteggio", ND)} | ' + ' | '.join(((x.get('aree') or {}).get(k) or {}).get('aggiornato', ND) for k in ar) + ' |')
    Lm += ['', '## Indicazioni per Comune', '']
    for c, pl, es in ris:
        Lm.append(f'### {c["nome"]} ({c["provincia"]})')
        for k, (st, txt) in es.items(): Lm.append(f'- **{k}** · {st} · {txt or ND}')
        x = AN.get(c['ipa']) or {}
        Lm.append(f'- ➜ prossima azione: **{x["azionePrincipale"]}** ({x.get("areaPrincipale")}: {x.get("motivoPrincipale")})' if x.get('azionePrincipale') else '- ➜ prossima azione: n/d (nessuna area da sistemare)')
        Lm.append('')
    if gare: Lm += ['## Gare sui siti', ''] + [f'- {g[0]}: {"ok" if g[1] else "errore"} · {g[2]}' for g in gare]
    p = os.path.join(REP, base + '.md'); open(p, 'w').write('\n'.join(Lm) + '\n'); return p, rep['esito']


def carica():
    P = {p['ipa']: p for p in j('albo-piattaforme.json', [])}
    voci = {}
    for v in j('radar-scadenze.json', {}).get('voci', []):
        if v.get('categoria') in ('elettrica', 'gas'): voci.setdefault(v['ipa'], []).append(v)
    return P, voci, (j('anagrafe-comuni.json', {}) or {}).get('comuni', {})


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--riprendi' in args:   # v1.99.0: riparte dai Comuni non ancora fatti, gruppo per gruppo
        conf(ferma=False, pausa=False); lavori = j('aggiorna-gruppo-ripresa.json', []) or []
        json.dump([], open(RIPRESA, 'w'))
        for w in lavori:
            if conf().get('ferma'): R0 = j('aggiorna-gruppo-ripresa.json', []) or []; json.dump(R0 + [w], open(RIPRESA, 'w'), ensure_ascii=False); continue
            subprocess.run([PY, 'aggiorna_gruppo_comuni.py', '--etichetta', w['etichetta'], '--ipa'] + w['ipa'], cwd=QUI)
        sys.exit(0)
    C = scegli(args)
    if not C: print('Nessun Comune trovato.\n' + __doc__); sys.exit(1)
    integrale = '--integrale' in args and len(C) <= MAX_INTEGRALE
    P, voci, AN = carica()
    if '--piano' in args:
        print(json.dumps({c['ipa']: {'nome': c['nome'], 'provincia': c['provincia'], 'regione': c.get('regione'),
                                     'piano': {k: {'azione': v[0], 'come': v[1], 'ultimoAggiornamento': v[2]} for k, v in piano(c, P, voci, AN, integrale).items()}} for c in C}, ensure_ascii=False, indent=1))
        sys.exit(0)
    def lab():
        for f in ('--etichetta', '--provincia', '--regione'):
            if f in args: return args[args.index(f) + 1]
        return C[0]['nome'] if len(C) == 1 else f'{len(C)}-comuni'
    etichetta = lab().replace(' ', '-').replace("'", '')
    t0 = time.time(); inizio = ora()
    json.dump({'in_corso': True, 'etichetta': etichetta, 'totale': len(C), 'fatti': [], 'inizio': inizio, 'pid': os.getpid()}, open(STATO, 'w'), ensure_ascii=False)
    if '--paralleli' in args: paralleli(int(args[args.index('--paralleli') + 1]))
    attivi = [0]; saltati = []; per_host = {}
    os.makedirs(LOGD, exist_ok=True); LOGF[0] = os.path.join(LOGD, f'{datetime.datetime.now():%Y-%m-%d_%H%M}_{etichetta}.log')
    S0 = j('aggiorna-gruppo-stato.json', {}); S0['log'] = LOGF[0]; json.dump(S0, open(STATO, 'w'), ensure_ascii=False)
    log(f'INIZIO {etichetta}: {len(C)} Comuni · paralleli {paralleli()}')
    def salva_ripresa(ipas):
        with L:
            R0 = [w for w in (j('aggiorna-gruppo-ripresa.json', []) or []) if w.get('etichetta') != etichetta]
            json.dump(R0 + [{'etichetta': etichetta, 'ipa': ipas, 'fermato': ora()}], open(RIPRESA, 'w'), ensure_ascii=False)
    if conf().get('ferma'):   # fermato prima di partire (es. regioni in coda): tutto in ripresa
        salva_ripresa([c['ipa'] for c in C])
        json.dump({'in_corso': False, 'etichetta': etichetta, 'totale': len(C), 'fine': ora(), 'esito': 'fermato', 'fermato': True, 'daFare': len(C)}, open(STATO, 'w'), ensure_ascii=False)
        print('fermato: in ripresa', len(C), 'Comuni'); sys.exit(3)
    def a_turno(c):
        while True:   # paralleli, pausa e ferma si leggono a ogni Comune: si cambiano anche durante il giro
            k = conf()
            if k.get('ferma'):
                with L: saltati.append(c['ipa'])
                return None
            h = host_albo(P, c['ipa']); lim = limiti_host().get(h) or (limite_host_base() if h else None)
            with L:
                if not k.get('pausa') and attivi[0] < (1 if integrale else paralleli()) and (not lim or per_host.get(h, 0) < lim):
                    attivi[0] += 1; per_host[h] = per_host.get(h, 0) + 1; break
            time.sleep(2)
        t1 = time.time(); log(f'avvio {c["nome"]} ({c["provincia"]}) {c["ipa"]} · {h}')
        try:
            r = uno(c, P, voci, AN, integrale)
            if r:
                for k_, v_ in r[2].items():
                    if v_[0] == 'errore': log(f'{c["nome"]} ({c["ipa"]}) · {k_}: {v_[1][:300]}', 'errore')
            return r
        except Exception as ex: log(f'{c["nome"]} ({c["ipa"]}) eccezione {ex!r}'[:400], 'errore'); raise
        finally:
            TEMPI.append((c['nome'], round(time.time() - t1, 1))); log(f'fine {c["nome"]} in {round(time.time() - t1)} s')
            with L: attivi[0] -= 1; per_host[h] -= 1
    with ThreadPoolExecutor(MAX_PARALLELI) as ex: ris = list(ex.map(a_turno, C))
    ris = [r for r in ris if r]
    if saltati: salva_ripresa(saltati)
    C = [c for c in C if c['ipa'] not in set(saltati)]
    gare = []
    for reg in sorted({c.get('regione') for c in C if c.get('sito') and c.get('regione')}):
        ipas = [c['ipa'] for c in C if c.get('regione') == reg and c.get('sito')]
        try:
            x = subprocess.run([PY, 'gare_siti_comuni.py', reg] + ipas, cwd=QUI, capture_output=True, text=True, timeout=1800)
            out = ((x.stdout or '') + (x.stderr or '')).strip().splitlines()
            gare.append((reg, x.returncode == 0, (out[-1] if out else 'fatto')[:200]))
            if x.returncode == 0: RD.imposta(ipas, 'gare', None, datetime.date.today().isoformat())
        except subprocess.TimeoutExpired: gare.append((reg, False, 'tempo scaduto (30 min)'))
    subprocess.run([PY, 'anagrafe_comuni.py', '--senza-xlsx'], cwd=QUI, capture_output=True)
    p, es = report(etichetta, ris, gare, t0, inizio, integrale) if ris else ('', 'fermato')
    json.dump({'in_corso': False, 'etichetta': etichetta, 'totale': len(C), 'fine': ora(), 'esito': es, 'report': p, 'fermato': bool(saltati), 'daFare': len(saltati), 'log': LOGF[0]}, open(STATO, 'w'), ensure_ascii=False)
    log(f'FINE {etichetta}: esito {es} · report {p}'); print('report:', p, '· esito', es)
