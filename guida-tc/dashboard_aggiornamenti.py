"""VinS Realized · Dashboard di controllo degli aggiornamenti (v2.0.0, 08/12/2026). Pagina 9903 /aggiornamenti.
Sezioni: In corso · Programma (regioni con spunta, calendario, fasce, limiti per sito) · Storico · Errori · Log · Salute delle fonti.
API: GET /aggiornamenti/api/<stato|programma|storico|errori|log|salute>  ·  POST /aggiornamenti/api/<comando|programma|avvia|errore|coda>"""
import os, json, glob, re, datetime, subprocess, collections, html
import pianificatore_aggiornamenti as PA
QUI = PA.QUI; D = PA.D; PY = PA.PY


def _durata(a, b):
    try: return (datetime.datetime.fromisoformat(b) - datetime.datetime.fromisoformat(a)).total_seconds()
    except Exception: return None


def conteggi_regioni():
    n = collections.Counter()
    for c in PA.nomi_comuni().values():
        r = c.get('regione') or {'AV': 'Campania', 'BN': 'Campania', 'CE': 'Campania', 'NA': 'Campania', 'SA': 'Campania'}.get(c.get('provincia'))
        if r: n[r] += 1
    return n


def ritmo_medio():   # Comuni al minuto degli ultimi giri a 20 in parallelo (per le stime)
    v = [x['ritmo'] for x in storico()[:12] if x.get('ritmo') and x['comuni'] >= 50]
    return round(sum(v) / len(v), 1) if v else 12.0


def stato():
    S = PA.j(os.path.join(D, 'aggiorna-gruppo-stato.json'), {}) or {}; g = PA.gconf(); q = PA.j(PA.CODA, {}) or {}
    fatti = len(S.get('fatti', [])) if isinstance(S.get('fatti'), list) else 0
    s = {'giro': {'in_corso': bool(S.get('in_corso')) and PA.attivo(), 'etichetta': S.get('etichetta'), 'totale': S.get('totale'), 'fatti': fatti,
                  'ultimo': S.get('ultimo'), 'inizio': S.get('inizio'), 'fine': S.get('fine'), 'esito': S.get('esito'), 'report': S.get('report'), 'log': S.get('log')},
         'pausa': bool(g.get('pausa')), 'pausaDa': g.get('pausaDa'), 'ferma': bool(g.get('ferma')), 'paralleli': g.get('paralleli', 20),
         'ripresa': sum(len(w.get('ipa', [])) for w in (PA.j(os.path.join(D, 'aggiorna-gruppo-ripresa.json'), []) or [])),
         'coda': {**q, 'attiva': PA.coda_attiva()}, 'ora': PA.ora()}
    G = s['giro']
    if G['in_corso'] and G['inizio'] and fatti:
        sec = _durata(G['inizio'], PA.ora()); G['ritmo'] = round(fatti / (sec / 60), 1) if sec else None
        if G['ritmo']: G['fineStimata'] = (datetime.datetime.now() + datetime.timedelta(minutes=(G['totale'] - fatti) / G['ritmo'])).strftime('%H:%M')
    n = conteggi_regioni(); rm = ritmo_medio(); resto = [r for r in q.get('regioni', []) if r not in {f['regione'] for f in q.get('fatte', [])} and r != q.get('corrente')]
    s['coda']['resto'] = [{'regione': r, 'comuni': n.get(r, 0), 'minuti': round(n.get(r, 0) / rm)} for r in resto]
    s['coda']['fineStimata'] = (datetime.datetime.now() + datetime.timedelta(minutes=sum(x['minuti'] for x in s['coda']['resto']) +
                                ((G['totale'] - fatti) / G['ritmo'] if G.get('ritmo') else 0))).strftime('%d/%m %H:%M') if q.get('in_corso') else None
    return s


def programma():
    c = PA.conf(); n = conteggi_regioni(); rm = ritmo_medio()
    return {'conf': c, 'regioni': [{'regione': r, 'comuni': n.get(r, 0), 'minuti': round(n.get(r, 0) / rm), 'spuntata': r in c['regioni']} for r in c['ordine']],
            'ritmo': rm, 'launchd': os.path.exists(os.path.expanduser('~/Library/LaunchAgents/it.vins.aggiornamenti.plist'))}


def storico(giorni=60):
    out = []; lim = (datetime.date.today() - datetime.timedelta(days=giorni)).isoformat()
    for f in sorted(glob.glob(os.path.join(PA.GIRI, '20*.json')), reverse=True):
        b = os.path.basename(f)[:-5]
        if b[:10] < lim: continue
        r = PA.j(f, {}) or {}
        if not r: continue
        comuni = [p for p in r.get('passi', []) if re.match(r'^[a-z]_', p.get('chiave', ''))]
        sec = _durata(r.get('inizio', ''), r.get('fine', ''))
        md = os.path.join(PA.REP, b + '.md')
        out.append({'file': b, 'giro': r.get('giro'), 'data': r.get('data'), 'inizio': r.get('inizio'), 'fine': r.get('fine'), 'esito': r.get('esito'),
                    'comuni': len(comuni), 'conErrori': sum(1 for p in comuni if p.get('anomalie')), 'anomalie': len(r.get('anomalieTot', [])),
                    'minuti': round(sec / 60) if sec else None, 'ritmo': round(len(comuni) / (sec / 60), 1) if sec and comuni else None,
                    'md': b + '.md' if os.path.exists(md) else None, 'corretto': os.path.exists(md) and '## Correzioni' in open(md).read()})
    return out


def file_log():
    L = []
    for f in glob.glob(os.path.join(PA.LOGD, '*.log')) + [os.path.join(D, 'aggiornamento-notte.log')] + glob.glob('/tmp/aggiorna-*.log'):
        if os.path.exists(f): L.append({'nome': os.path.basename(f), 'percorso': f, 'modificato': datetime.datetime.fromtimestamp(os.path.getmtime(f)).isoformat(timespec='minutes'), 'kb': round(os.path.getsize(f) / 1024)})
    return sorted(L, key=lambda x: x['modificato'], reverse=True)


def leggi_log(nome, filtro='', livello='', righe=400):
    f = next((x['percorso'] for x in file_log() if x['nome'] == nome), None)
    if not f: return {'errore': 'log non trovato'}
    with open(f, errors='replace') as h: t = h.read()[-3_000_000:].splitlines()
    if livello == 'errore': t = [r for r in t if re.search(r'ERRORE|errore|Error|Traceback', r)]
    if filtro: t = [r for r in t if filtro.lower() in r.lower()]
    return {'nome': nome, 'righe': t[-righe:], 'totale': len(t)}


def azioni(n=200):
    try: R = open(PA.AZ).read().splitlines()[-n:]
    except Exception: R = []
    return [json.loads(r) for r in reversed(R) if r.strip()]


def salute(giorni=14):
    P = {p['ipa']: p for p in (PA.j(os.path.join(D, 'albo-piattaforme.json'), []) or [])}
    lim = (datetime.date.today() - datetime.timedelta(days=giorni)).isoformat(); ult = {}
    for f in sorted(glob.glob(os.path.join(PA.GIRI, '20*_comuni-*.json'))):
        if os.path.basename(f)[:10] < lim: continue
        r = PA.j(f, {}) or {}
        for p in r.get('passi', []):
            for s in p.get('sotto', []):
                if s.get('rc') is not None and s['cmd'] in ('albo', 'pagamenti', 'anagrafica', 'durate'): ult[(p['chiave'], s['cmd'])] = (s['rc'] == 0, r.get('fine', ''))
    T = collections.defaultdict(lambda: {'ok': 0, 'err': 0, 'ultimoOk': ''})
    for (ipa, area), (ok, q) in ult.items():
        k = (area, (P.get(ipa) or {}).get('piattaforma') or 'sconosciuta') if area == 'albo' else (area, '—')
        t = T[k]; t['ok' if ok else 'err'] += 1
        if ok: t['ultimoOk'] = max(t['ultimoOk'], q)
    piatt = sorted([{'area': a, 'piattaforma': p, **v, 'pct': round(100 * v['err'] / max(1, v['ok'] + v['err']), 1)} for (a, p), v in T.items()], key=lambda x: (-x['pct'], -x['err']))
    N = PA.j(os.path.join(D, 'aggiornamento-notte.json'), {}) or {}
    nott = [{'passo': k, **v, 'vecchio': (datetime.datetime.now() - datetime.datetime.fromisoformat(v['quando'])).days if v.get('quando') else None}
            for k, v in N.get('passi', {}).items() if k != '_']
    return {'piattaforme': piatt, 'notte': nott, 'giorni': giorni}


# ───────────────────────── comandi ─────────────────────────
def _bg(args):
    os.makedirs(PA.LOGD, exist_ok=True)
    subprocess.Popen([PY] + args, cwd=QUI, start_new_session=True, stdout=open(os.path.join(PA.LOGD, 'pianificatore.log'), 'a'), stderr=subprocess.STDOUT)


def post(nome, d):
    if nome == 'comando':
        a = d.get('azione')
        if a == 'pausa': PA.gconf(pausa=True, pausaDa='dashboard')
        elif a == 'riprendi': PA.gconf(pausa=False, pausaDa=None, ferma=False)
        elif a == 'ferma': PA.gconf(ferma=True)
        elif a == 'paralleli':
            n = max(1, min(20, int(d.get('n', 20)))); PA.gconf(paralleli=n); PA.conf(paralleli=n)
        elif a == 'riparti':
            if PA.attivo(): return {'errore': 'C\'è un giro in corso: aspetta che finisca o fermalo.'}
            PA.gconf(ferma=False, pausa=False); _bg(['aggiorna_gruppo_comuni.py', '--riprendi'])
        else: return {'errore': 'azione sconosciuta'}
        PA.azione(f'comando {a}' + (f' {d.get("n")}' if a == 'paralleli' else '')); return {'ok': True, 'stato': stato()}
    if nome == 'programma':
        c = PA.conf(); x = d.get('conf', {})
        for k in ('regioni', 'ordine', 'completo', 'fasce', 'limitiHost', 'giri', 'paralleli', 'pausaHost'):
            if k in x: c[k] = x[k]
        c['regioni'] = [r for r in c['regioni'] if r in PA.REGIONI]; PA.conf(**{k: c[k] for k in ('regioni', 'ordine', 'completo', 'fasce', 'limitiHost', 'giri', 'paralleli', 'pausaHost') if k in c})
        PA.azione('programma salvato', regioni=len(c['regioni'])); return {'ok': True, 'programma': programma()}
    if nome == 'avvia':
        R = [r for r in d.get('regioni', []) if r in PA.REGIONI]
        if not R: return {'errore': 'Nessuna regione scelta'}
        if PA.coda_attiva():   # coda già in corso: le regioni si aggiungono in fondo
            q = PA.j(PA.CODA, {}); q['regioni'] += [r for r in R if r not in q['regioni']]; PA.scrivi(PA.CODA, q); PA.azione('aggiunte alla coda: ' + ', '.join(R))
            return {'ok': True, 'aggiunte': True}
        _bg(['pianificatore_aggiornamenti.py', 'avvia'] + R); return {'ok': True}
    if nome == 'coda':
        q = PA.j(PA.CODA, {}) or {}
        if d.get('togli'): q['regioni'] = [r for r in q.get('regioni', []) if r != d['togli']]; PA.azione('tolta dalla coda: ' + d['togli'])
        if d.get('ordine'): fatte = [r for r in q.get('regioni', []) if r not in d['ordine']]; q['regioni'] = fatte + [r for r in d['ordine'] if r in q.get('regioni', [])]
        PA.scrivi(PA.CODA, q); return {'ok': True}
    if nome == 'errore':
        a = d.get('azione'); gid = d.get('id', '')
        R = [r for r in d.get('regioni') or [] if r in PA.REGIONI]
        if a == 'rileggi': _bg(['pianificatore_aggiornamenti.py', 'rileggi', gid, str(max(1, min(20, int(d.get('paralleli', 3)))))] + (['--regioni', ','.join(R)] if R else []))
        elif a == 'programma':   # rilettura a una data e ora
            L = PA.j(os.path.join(D, 'riletture-programmate.json'), []) or []; L.append({'id': gid, 'quando': d['quando'][:16], 'paralleli': int(d.get('paralleli', 1)), 'regioni': R})
            PA.scrivi(os.path.join(D, 'riletture-programmate.json'), L); PA.azione(f'rilettura programmata {gid} per {d["quando"][:16]} {R or ""}')
        elif a in ('risolto', 'ignorato', 'aperto'): PA.segna(gid, a, motivo=d.get('motivo', ''))
        elif a == 'nota': PA.segna(gid, nota=d.get('nota', ''))
        elif a == 'limite':   # limite per il sito del gruppo
            c = PA.conf(); c['limitiHost'][d['host']] = int(d.get('n', 3)); PA.conf(limitiHost=c['limitiHost']); PA.azione(f'limite {d["host"]} = {d.get("n", 3)}')
        else: return {'errore': 'azione sconosciuta'}
        return {'ok': True}
    return {'errore': 'sconosciuto'}


def get(nome, q):
    if nome == 'stato': return stato()
    if nome == 'programma': return programma()
    if nome == 'storico': return {'giri': storico(int(q.get('giorni', 60)))}
    if nome == 'errori':
        import ritmo_siti as RS
        return {'gruppi': PA.errori(int(q.get('giorni', 30))), 'programmate': PA.j(os.path.join(D, 'riletture-programmate.json'), []) or [], 'siti': RS.stato()}
    if nome == 'log':
        if q.get('nome'): return leggi_log(q['nome'], q.get('filtro', ''), q.get('livello', ''))
        return {'file': file_log(), 'azioni': azioni()}
    if nome == 'salute': return salute()
    return {'errore': 'sconosciuto'}


def pagina():
    return open(os.path.join(QUI, 'dashboard_aggiornamenti.html'), encoding='utf-8').read()
