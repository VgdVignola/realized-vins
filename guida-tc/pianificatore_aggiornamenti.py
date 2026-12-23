"""VinS Realized · Pianificatore degli aggiornamenti dei Comuni (v2.0.0, 08/12/2026). Nessun modello di linguaggio.
Configurazione: dati/pianificazione-aggiornamenti.json (si cambia dalla dashboard 9903 /aggiornamenti).
Coda in corso:  dati/coda-aggiornamenti.json · Azioni: dati/log-aggiornamenti/azioni.jsonl · Errori: dati/errori-gruppi.json

Uso:
  python3 pianificatore_aggiornamenti.py avvia [Regione …]   coda delle regioni (senza nomi: quelle spuntate), una alla volta
  python3 pianificatore_aggiornamenti.py tick                ogni 15 min: regime giorno/notte, giro continuo, avvio programmato e fasce orarie
  python3 pianificatore_aggiornamenti.py regime              mostra regime, Comuni insieme e risorse del server
  python3 pianificatore_aggiornamenti.py rileggi <gruppo>    rilegge solo i Comuni di un gruppo di errori e corregge i report
"""
import os, sys, json, re, glob, time, hashlib, datetime, subprocess
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); PY = sys.executable
CONF = os.path.join(D, 'pianificazione-aggiornamenti.json'); CODA = os.path.join(D, 'coda-aggiornamenti.json')
LOGD = os.path.join(D, 'log-aggiornamenti'); AZ = os.path.join(LOGD, 'azioni.jsonl')
GIRI = os.path.join(D, 'giri'); REP = os.path.join(os.path.dirname(QUI), 'studi', 'report-giri')
ERR = os.path.join(D, 'errori-gruppi.json'); GCONF = os.path.join(D, 'aggiorna-gruppo-config.json')
REGIONI = ['Campania', 'Basilicata', 'Molise', 'Calabria', 'Puglia', 'Sicilia', 'Lazio', 'Abruzzo', 'Umbria', 'Marche', 'Toscana', 'Sardegna',
           'Emilia-Romagna', 'Liguria', 'Valle d’Aosta', 'Piemonte', 'Lombardia', 'Trentino-Alto Adige', 'Veneto', 'Friuli-Venezia Giulia']
BASE = {'regioni': REGIONI, 'ordine': REGIONI, 'paralleli': 20,
        'completo': {'attivo': False, 'giorni': [7], 'ora': '08:00'},
        'fasce': {'attiva': False, 'da': '20:00', 'a': '07:30', 'weekend': True},
        'limitiHost': {'www.servizipubblicaamministrazione.it': 3}, 'pausaHost': {'www.servizipubblicaamministrazione.it': 8},
        'giri': {'notte': True, 'settimanale': True, 'quindicinale': True},
        # v2.11.0: due regimi. Di giorno meno Comuni insieme, di notte (19:00-07:00, e tutto il weekend se weekendNotte) di più.
        # Il limite vero non è la RAM del server ma i siti dei Comuni: limiteHostBase = massimo di Comuni insieme sullo stesso sito
        # (piattaforme condivise come Halley o Urbi ospitano centinaia di albi), oltre ai limiti per sito di limitiHost.
        'regimi': {'attivo': True, 'giorno': {'paralleli': 8}, 'notte': {'paralleli': 24, 'da': '19:00', 'a': '07:00'}, 'weekendNotte': True},
        'limiteHostBase': 5,
        # v2.11.0: giro continuo: appena il server è libero rilegge le regioni lette da più di ogniOre
        # v2.13.0: priorità per scadenza: i Comuni con un contratto luce/gas in scadenza entro prioritariGiorni (o scaduto da meno di 90 giorni)
        # si rileggono ogni prioritariOre; tutti gli altri, regione per regione, ogni ogniOre (una settimana)
        'continuo': {'attivo': True, 'ogniOre': 168, 'prioritariOre': 24, 'prioritariGiorni': 183},
        # v2.11.0: freno automatico: con carico della CPU sopra carico×core o meno di ramLiberaGB di RAM libera, Comuni insieme dimezzati
        'freno': {'carico': 1.5, 'ramLiberaGB': 3}}
ULTIMI = os.path.join(D, 'ultimo-giro-regioni.json'); SCADENZE = '_scadenze'   # voce della coda: Comuni con contratti in scadenza
RISORSE = os.path.join(LOGD, 'risorse.jsonl')
ora = lambda: datetime.datetime.now().isoformat(timespec='seconds')


def j(p, d=None):
    try: return json.load(open(p))
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d


def scrivi(p, x):
    t = p + '.tmp'; json.dump(x, open(t, 'w'), ensure_ascii=False, indent=1); os.replace(t, p)


def conf(**k):
    c = {**BASE, **(j(CONF, {}) or {})}
    if k: c.update(k); c['cambiato'] = ora(); scrivi(CONF, c)
    return c


def azione(testo, **x):
    os.makedirs(LOGD, exist_ok=True)
    with open(AZ, 'a') as f: f.write(json.dumps({'quando': ora(), 'testo': testo, **x}, ensure_ascii=False) + '\n')


def gconf(**k):
    c = j(GCONF, {}) or {}
    if k: c.update(k); c['cambiato'] = ora(); json.dump(c, open(GCONF, 'w'), ensure_ascii=False)
    return c


def attivo():   # c'è un giro dei Comuni in corso?
    return subprocess.run(['pgrep', '-f', 'aggiorna_gruppo_comuni.py'], capture_output=True).returncode == 0


def riletture():
    return subprocess.run(['pgrep', '-f', 'pianificatore_aggiornamenti.py rileggi'], capture_output=True).returncode == 0


def coda_attiva():
    q = j(CODA, {}) or {}
    return bool(q.get('in_corso') and q.get('pid') and subprocess.run(['kill', '-0', str(q['pid'])], capture_output=True).returncode == 0)


# ───────────────────────── coda delle regioni ─────────────────────────
def avvia(regioni, motivo='a mano'):
    if coda_attiva(): print('coda già in corso'); return
    c = conf(); ordine = [r for r in c['ordine'] if r in regioni] + [r for r in regioni if r not in c['ordine']]
    q = {'in_corso': True, 'pid': os.getpid(), 'inizio': ora(), 'motivo': motivo, 'regioni': ordine, 'fatte': [], 'corrente': None}
    gconf(ferma=False); scrivi(CODA, q); azione(f'avvio coda ({motivo}): {", ".join(ordine)}')
    for r in ordine:
        q = j(CODA, q)
        if r not in q['regioni']: continue          # tolta dalla coda nella dashboard
        while attivo() or riletture(): time.sleep(20)   # aspetta un giro in corso; le riletture degli errori passano avanti
        if gconf().get('ferma'): q['fermata'] = ora(); break
        q['corrente'] = r; q['inizioCorrente'] = ora(); scrivi(CODA, q)
        if r == SCADENZE:
            ipas = prioritari(conf())
            if not ipas: q = j(CODA, q); q['corrente'] = None; scrivi(CODA, q); continue
            chi = ['--etichetta', 'scadenze-entro-6-mesi', '--ipa'] + ipas
        else: chi = ['--regione', r]
        x = subprocess.run([PY, 'aggiorna_gruppo_comuni.py'] + chi + ['--paralleli', str(paralleli_regime(conf())[0])], cwd=QUI, capture_output=True, text=True)
        rep = re.search(r'report: (\S.*?) · esito (\w+)', x.stdout or '')
        q = j(CODA, q); q['fatte'].append({'regione': r, 'inizio': q.get('inizioCorrente'), 'fine': ora(), 'rc': x.returncode,
                                           'report': rep.group(1) if rep else '', 'esito': rep.group(2) if rep else ('fermato' if x.returncode == 3 else 'errore')})
        q['corrente'] = None; scrivi(CODA, q); azione(f'fine {r}: ' + (q['fatte'][-1]['esito']))
        if x.returncode != 3: U = j(ULTIMI, {}) or {}; U[r] = {'fine': ora(), 'esito': q['fatte'][-1]['esito']}; scrivi(ULTIMI, U)
        if x.returncode == 3: q['fermata'] = ora(); break
    q = j(CODA, q); q.update(in_corso=False, fine=ora()); scrivi(CODA, q); azione('fine coda')


def in_fascia(c, adesso=None):
    f = c['fasce']; a = adesso or datetime.datetime.now()
    if not f.get('attiva'): return True
    if f.get('weekend') and a.isoweekday() >= 6: return True
    hm = a.strftime('%H:%M')
    return (f['da'] <= hm or hm < f['a']) if f['da'] > f['a'] else (f['da'] <= hm < f['a'])


def notte(c, adesso=None):
    r = c.get('regimi') or {}; a = adesso or datetime.datetime.now(); n = r.get('notte') or {}
    if r.get('weekendNotte') and a.isoweekday() >= 6: return True
    da, fino, hm = n.get('da', '19:00'), n.get('a', '07:00'), a.strftime('%H:%M')
    return (da <= hm or hm < fino) if da > fino else (da <= hm < fino)


def risorse():
    """carico medio della CPU (5 minuti), numero di core e RAM disponibile in GB (Linux; altrove None)"""
    try: carico = os.getloadavg()[1]
    except Exception: carico = None
    ram = None
    try:
        for r in open('/proc/meminfo'):
            if r.startswith('MemAvailable:'): ram = round(int(r.split()[1]) / 1048576, 1)
    except Exception: pass
    return carico, os.cpu_count() or 1, ram


def paralleli_regime(c, adesso=None):
    """(Comuni insieme, motivo) secondo il regime giorno/notte e il freno automatico"""
    r = c.get('regimi') or {}
    if not r.get('attivo'): return int(c.get('paralleli', 20)), 'regimi spenti'
    nt = notte(c, adesso); n = int((r.get('notte' if nt else 'giorno') or {}).get('paralleli', 24 if nt else 8)); motivo = 'notte' if nt else 'giorno'
    f = c.get('freno') or {}; carico, core, ram = risorse()
    if carico is not None and carico > f.get('carico', 1.5) * core: n = max(1, n // 2); motivo += f' · freno: carico {carico:.1f} su {core} core'
    elif ram is not None and ram < f.get('ramLiberaGB', 3): n = max(1, n // 2); motivo += f' · freno: {ram} GB di RAM libera'
    return n, motivo


def applica_regime(c):
    """a ogni tick: porta i Comuni insieme al valore del regime. Se qualcuno li ha cambiati a mano (9905), si rispetta
    la scelta fino al prossimo cambio di regime."""
    n, motivo = paralleli_regime(c); g = gconf(); reg = motivo.split(' ·')[0]
    attuale = g.get('paralleli'); messo = g.get('regimeParalleli')
    if messo is not None and attuale != messo and g.get('regime') == reg: return   # cambiato a mano: resta fino al cambio di regime
    if attuale != n or g.get('regime') != reg:
        gconf(paralleli=n, regimeParalleli=n, regime=reg); azione(f'Comuni insieme: {n} ({motivo})')


def prioritari(c):
    """codici IPA dei Comuni con un contratto luce/gas in scadenza entro prioritariGiorni, o scaduto da meno di 90 giorni (radar scadenze)"""
    g = (c.get('continuo') or {}).get('prioritariGiorni', 183); out = set()
    for v in (j(os.path.join(D, 'radar-scadenze.json'), {}) or {}).get('voci', []):
        x = v.get('giorniAllaScadenza')
        if v.get('ipa') and isinstance(x, (int, float)) and -90 <= x <= g: out.add(v['ipa'])
    return sorted(out)


def continuo(c):
    """giro continuo: se nessun giro è in corso, avvia la coda delle regioni lette da più di ogniOre (le più vecchie prima)"""
    k = c.get('continuo') or {}
    if not k.get('attivo') or coda_attiva() or attivo() or riletture() or gconf().get('ferma') or not in_fascia(c): return
    U = j(ULTIMI, {}) or {}; lim = (datetime.datetime.now() - datetime.timedelta(hours=k.get('ogniOre', 24))).isoformat(timespec='seconds')
    vecchie = sorted((r for r in c['regioni'] if (U.get(r) or {}).get('fine', '') < lim), key=lambda r: (U.get(r) or {}).get('fine', ''))
    limp = (datetime.datetime.now() - datetime.timedelta(hours=k.get('prioritariOre', 24))).isoformat(timespec='seconds')
    if (U.get(SCADENZE) or {}).get('fine', '') < limp and prioritari(c): vecchie = [SCADENZE] + vecchie   # prima i Comuni in scadenza
    if vecchie:
        azione(f'giro continuo: avvio coda di {len(vecchie)} voci' + (f' (prima {len(prioritari(c))} Comuni con contratti in scadenza)' if vecchie[0] == SCADENZE else ''))
        subprocess.Popen([PY, __file__, 'avvia', '--motivo', 'continuo'] + vecchie, cwd=QUI, start_new_session=True,
                         stdout=open(os.path.join(LOGD, 'pianificatore.log'), 'a'), stderr=subprocess.STDOUT)


def tick():
    c = conf(); a = datetime.datetime.now(); g = gconf()
    os.makedirs(LOGD, exist_ok=True)
    carico, core, ram = risorse()   # v2.11.0: misura delle risorse ogni 15 minuti (per regolare i regimi sui dati veri)
    with open(RISORSE, 'a') as f: f.write(json.dumps({'quando': ora(), 'carico5': carico, 'core': core, 'ramLiberaGB': ram, 'giro': attivo(), 'paralleli': g.get('paralleli'), 'notte': notte(c)}) + '\n')
    applica_regime(c)
    try: subprocess.run([PY, os.path.join(QUI, 'sentinella_fonti.py'), 'tick'], cwd=QUI, timeout=120)   # v2.12.0: giri per fonte 24/7
    except Exception as e: azione(f'sentinella: tick non riuscito ({e})')
    # fasce orarie: fuori fascia il giro va in pausa (solo se l'ha messa il pianificatore)
    if c['fasce'].get('attiva') and attivo():
        if not in_fascia(c) and not g.get('pausa'): gconf(pausa=True, pausaDa='fascia'); azione('pausa: fuori fascia oraria')
        elif in_fascia(c) and g.get('pausa') and g.get('pausaDa') == 'fascia': gconf(pausa=False, pausaDa=None); azione('ripresa: dentro la fascia oraria')
    PR = j(os.path.join(D, 'riletture-programmate.json'), []) or []; resto = []
    for r in PR:
        if r['quando'] <= a.isoformat(timespec='minutes') and not riletture():
            subprocess.Popen([PY, __file__, 'rileggi', r['id'], str(r.get('paralleli', 1))] + (['--regioni', ','.join(r['regioni'])] if r.get('regioni') else []),
                             cwd=QUI, start_new_session=True, stdout=open(os.path.join(LOGD, 'pianificatore.log'), 'a'), stderr=subprocess.STDOUT)
            azione(f'rilettura programmata avviata: {r["id"]} {r.get("regioni") or ""}')
        else: resto.append(r)
    if len(resto) != len(PR): scrivi(os.path.join(D, 'riletture-programmate.json'), resto)
    k = c['completo']
    if k.get('attivo') and a.isoweekday() in k.get('giorni', []) and a.strftime('%H:%M') >= k.get('ora', '00:00') and in_fascia(c):
        if (j(CODA, {}) or {}).get('inizio', '')[:10] != a.date().isoformat() and not coda_attiva() and not attivo():
            subprocess.Popen([PY, __file__, 'avvia', '--motivo', 'programmato'] + c['regioni'], cwd=QUI, start_new_session=True,
                             stdout=open(os.path.join(LOGD, 'pianificatore.log'), 'a'), stderr=subprocess.STDOUT)
            return
    continuo(c)


# ───────────────────────── errori raggruppati per causa ─────────────────────────
DIAGNOSI = [
    (r'HTTP ?\w* ?403|403 Client Error', 'il sito blocca le letture automatiche (troppe richieste insieme)', 'rileggere con 2-3 Comuni insieme e impostare un limite per questo sito'),
    (r'404', 'pagina spostata o albo cambiato', 'ricontrollare il link dell\'albo nella rubrica dei Comuni'),
    (r'Max retries|Connection|NameResolution|getaddrinfo', 'sito non raggiungibile in quel momento', 'rileggere più tardi; se si ripete controllare l\'indirizzo'),
    (r'timed out|Timeout', 'sito lento', 'rileggere con meno Comuni in parallelo'),
    (r'SSL|certificate', 'certificato del sito non valido', 'segnalare: serve una lettura che tolleri il certificato'),
    (r'50[0-9]', 'errore del server del Comune', 'rileggere più tardi'),
    (r'Resource deadlock', 'file su iCloud non scaricato sul Mac', 'in Finder: tasto destro sulla cartella Realized/fonti → «Mantieni scaricato»'),
    (r'KeyError|TypeError|AttributeError|IndexError', 'errore nel programma', 'da correggere nel codice: segnalalo a Claude con il log'),
    (r'JSONDecode', 'file di dati rovinato', 'ripristinare dalla copia .bak'),
]


def causa(testo):
    area = testo.split(':', 1)[0].strip()
    m = re.search(r"(\d{3}) (?:Client|Server) Error.*?url: https?://([^/\s'\"]+)", testo) or re.search(r'HTTP Error (\d{3}).*?https?://([^/\s\'"]+)', testo)
    if m: chiave = f'{area} · HTTP {m.group(1)} · {m.group(2)}'
    else:
        h = re.search(r'https?://([^/\s\'"]+)', testo); t = re.sub(r'https?://\S+', '', testo.split(':', 1)[-1])
        t = re.sub(r'\d+', 'N', re.sub(r'\s+', ' ', t)).strip()[:70]
        chiave = f'{area} · {t}' + (f' · {h.group(1)}' if h else '')
    d = next(((c, r) for p, c, r in DIAGNOSI if re.search(p, testo)), ('da capire', 'aprire il log del giro e guardare il Comune'))
    return chiave, area, d


def nomi_comuni():
    R = (j(os.path.join(D, 'rubrica-comuni.json'), {}) or {}).get('comuni', [])
    return {c['ipa']: c for c in R}


def errori(giorni=30):
    G = {}; lim = (datetime.date.today() - datetime.timedelta(days=giorni)).isoformat(); N = nomi_comuni(); stato = j(ERR, {}) or {}
    try: righe = open(os.path.join(GIRI, 'anomalie.jsonl')).read().splitlines()
    except Exception: righe = []
    for r in righe:
        try: a = json.loads(r)
        except Exception: continue
        if a.get('quando', '') < lim or a.get('livello') != 'errore': continue
        chiave, area, (cz, rim) = causa(a.get('testo', ''))
        if not re.match(r'^c_|^[a-z]_', a.get('passo') or ''): area = a.get('passo') or area; chiave = f"{a['giro'].split('_')[0]} · {area} · {cz}" 
        gid = hashlib.md5(chiave.encode()).hexdigest()[:10]
        g = G.setdefault(gid, {'id': gid, 'chiave': chiave, 'area': area, 'causa': cz, 'rimedio': rim, 'comuni': {}, 'giri': set(), 'regioni': set(), 'primo': a['quando'], 'ultimo': a['quando'], 'esempio': a['testo'][:300]})
        c = N.get(a.get('passo'), {}); reg = c.get('regione') or {'AV': 'Campania', 'BN': 'Campania', 'CE': 'Campania', 'NA': 'Campania', 'SA': 'Campania'}.get(c.get('provincia'), '')
        if c: g['comuni'][a['passo']] = {'nome': c.get('nome'), 'provincia': c.get('provincia'), 'regione': reg, 'quando': a['quando'], 'giro': a['giro']}
        else: g['comuni'][a.get('passo')] = {'nome': a.get('passo'), 'quando': a['quando'], 'giro': a['giro']}
        g['giri'].add(a['giro']); g['regioni'].add(reg); g['primo'] = min(g['primo'], a['quando']); g['ultimo'] = max(g['ultimo'], a['quando'])
    out = []
    for g in G.values():
        s = stato.get(g['id'], {}); corr = s.get('corretti', {})
        for ipa, x in g['comuni'].items():
            if ipa in corr and corr[ipa] >= x['quando']: x['corretto'] = corr[ipa]
        aperti = [i for i, x in g['comuni'].items() if not x.get('corretto')]
        st = s.get('stato') or ('risolto' if not aperti else 'aperto')
        if st == 'risolto' and aperti and s.get('risoltoIl', '') < max(g['comuni'][i]['quando'] for i in aperti): st = 'riaperto'
        out.append({**g, 'giri': sorted(g['giri']), 'regioni': sorted(x for x in g['regioni'] if x), 'n': len(g['comuni']), 'aperti': len(aperti),
                    'stato': st, 'nota': s.get('nota', ''), 'storico': s.get('storico', []), 'rilettura': s.get('rilettura')})
    return sorted(out, key=lambda g: (g['stato'] in ('risolto', 'ignorato'), -g['aperti'], g['chiave']))


def segna(gid, stato=None, nota=None, motivo=''):
    S = j(ERR, {}) or {}; s = S.setdefault(gid, {})
    if stato: s['stato'] = stato; s[stato + 'Il'] = ora(); s.setdefault('storico', []).append({'quando': ora(), 'testo': f'{stato}' + (f': {motivo}' if motivo else '')})
    if nota is not None: s['nota'] = nota; s.setdefault('storico', []).append({'quando': ora(), 'testo': 'nota aggiornata'})
    scrivi(ERR, S); azione(f'errori {gid}: {stato or "nota"} {motivo}'.strip())


def rileggi(gid, paralleli=3, regioni=None, giri=None):
    g = next((x for x in errori(60) if x['id'] == gid), None)
    if not g: print('gruppo non trovato'); return
    ipas = [i for i, x in g['comuni'].items() if not x.get('corretto') and (not regioni or x.get('regione') in regioni) and (not giri or x.get('giro') in giri)]
    if not ipas: print('nulla da rileggere'); return
    if regioni or giri: g = {**g, 'giri': sorted({g['comuni'][i]['giro'] for i in ipas})}
    S = j(ERR, {}) or {}; S.setdefault(gid, {})['rilettura'] = {'in_corso': True, 'inizio': ora(), 'comuni': len(ipas), 'paralleli': paralleli}; scrivi(ERR, S)
    azione(f'rilettura {g["chiave"]}: {len(ipas)} Comuni a {paralleli} insieme' + (f' · regioni {", ".join(regioni)}' if regioni else ''))
    while attivo(): time.sleep(20)
    vecchi = gconf().get('paralleli', 20)
    gconf(paralleli=paralleli)
    try: x = subprocess.run([PY, 'aggiorna_gruppo_comuni.py', '--etichetta', f'correzione-{gid}', '--ipa'] + ipas, cwd=QUI, capture_output=True, text=True)
    finally: gconf(paralleli=vecchi)
    m = re.search(r'report: (\S.*?\.md)', x.stdout or ''); nuovo = m.group(1) if m else ''
    ok = {}
    if nuovo:
        rj = j(os.path.join(GIRI, os.path.basename(nuovo)[:-3] + '.json'), {}) or {}
        for p in rj.get('passi', []):
            for s_ in p.get('sotto', []):
                if s_['cmd'] == g['area'] and s_.get('rc') == 0: ok[p['chiave']] = ora()
    S = j(ERR, {}) or {}; s = S.setdefault(gid, {}); s.setdefault('corretti', {}).update(ok)
    s['rilettura'] = {'in_corso': False, 'inizio': s.get('rilettura', {}).get('inizio'), 'fine': ora(), 'comuni': len(ipas), 'corretti': len(ok), 'report': nuovo}
    s.setdefault('storico', []).append({'quando': ora(), 'testo': f'riletti {len(ipas)} Comuni: corretti {len(ok)}, ancora in errore {len(ipas) - len(ok)}'})
    scrivi(ERR, S); azione(f'rilettura {gid} finita: corretti {len(ok)}/{len(ipas)}')
    correggi_report(g, ok, nuovo)


def correggi_report(g, ok, nuovo):
    """Aggiunge la correzione ai report originali: la cella 🔴 diventa 🔴→🟢 e in fondo una sezione «Correzioni» (nulla si cancella)."""
    N = nomi_comuni(); quando = datetime.datetime.now().strftime('%d/%m/%Y %H:%M')
    for giro in g['giri']:
        for md in glob.glob(os.path.join(REP, f'*_{giro}_*.md')):
            s = open(md).read(); righe = s.split('\n'); col = None; cambi = []
            for i, r in enumerate(righe):
                if r.startswith('| Comune |') and col is None:
                    h = [x.strip() for x in r.strip('|').split('|')]; col = h.index(g['area']) if g['area'] in h else None; continue
                if col is None or not r.startswith('| '): continue
                for ipa in ok:
                    c = N.get(ipa) or {}
                    if r.startswith(f'| {c.get("nome")} ({c.get("provincia")}) |'):
                        cel = r.strip().strip('|').split('|')
                        if col < len(cel) and cel[col].strip() == '🔴':
                            cel[col] = ' 🔴→🟢 '; righe[i] = '|' + '|'.join(cel) + '|'; cambi.append(c.get('nome'))
                if r.startswith('## ') and col is not None and not r.startswith('## Cosa'): col = None if 'Data' in r else col
            if not cambi: continue
            agg = f'\n\n## Correzioni\n' if '## Correzioni' not in s else '\n'
            agg += f'- {quando} · **{g["area"]}** ({g["causa"]}) riletto e corretto: {", ".join(sorted(set(cambi)))}' + (f' · report rilettura `{os.path.basename(nuovo)}`' if nuovo else '')
            open(md, 'w').write('\n'.join(righe).rstrip('\n') + agg + '\n')


if __name__ == '__main__':
    a = sys.argv[1:] or ['?']
    if a[0] == 'avvia':
        mot = 'a mano'
        if '--motivo' in a: i = a.index('--motivo'); mot = a[i + 1]; a = a[:i] + a[i + 2:]
        avvia(a[1:] or conf()['regioni'], mot)
    elif a[0] == 'tick': tick()
    elif a[0] == 'regime':
        c = conf(); n, m = paralleli_regime(c); carico, core, ram = risorse(); U = j(ULTIMI, {}) or {}
        print(f'regime: {m} · Comuni insieme: {n} · per sito al massimo {c.get("limiteHostBase")} · carico {carico} su {core} core · RAM libera {ram} GB')
        print(f'  Comuni con contratti in scadenza: {len(prioritari(c))} · ultimo giro {(U.get(SCADENZE) or {}).get("fine", "mai")} (ogni {c["continuo"].get("prioritariOre")} ore)')
        for r in c['regioni']: print(f'  {r}: ultimo giro {(U.get(r) or {}).get("fine", "mai")} {(U.get(r) or {}).get("esito", "")} (ogni {c["continuo"].get("ogniOre")} ore)')
    elif a[0] == 'rileggi':   # rileggi <gruppo> [paralleli] [--regioni A,B] [--giri x,y]
        opz = lambda f: a[a.index(f) + 1].split(',') if f in a else None
        rileggi(a[1], int(a[2]) if len(a) > 2 and a[2].isdigit() else 3, opz('--regioni'), opz('--giri'))
    elif a[0] == 'errori': print(json.dumps(errori(), ensure_ascii=False, indent=1, default=list)[:4000])
    else: print(__doc__)
