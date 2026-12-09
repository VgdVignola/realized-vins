"""VinS Realized · Vicini e GIRO GIORNALIERO (21–22/11/2026).
1) tabella(): i N Comuni più vicini a un Comune «prescelto», con km di strada (Google Routes, cache per coppia), minuti e punteggi;
   filtri = quelli della legenda (stato unico con la mappa); i Comuni oltre il confine regionale entrano sempre.
2) giro(): da 1–4 Comuni «ancora» sceglie altri 1–5 (massimo 6 in tutto) che minimizzano la deviazione, spiega il perché di ogni scelta,
   ordina le tappe (percorso più breve) e propone alternative; si può escludere un Comune o chiederne altri vicini a uno dato.
Distanze: matrice Google Routes TRAFFIC_UNAWARE (stabile, cache 30 giorni in dati/cache-percorsi.json, chiavi «r:da>a»)."""
import json, os, math, time, itertools, urllib.request, sys
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); CACHE = os.path.join(DATI, 'cache-percorsi.json')
MAX_TAPPE = 6; GIORNI_CACHE = 30
def _km(a, b):
    r = math.radians; dl = r(b[0] - a[0]); dg = r(b[1] - a[1])
    return 2 * 6371 * math.asin(math.sqrt(math.sin(dl / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(dg / 2) ** 2))
def _carica():
    try: return json.load(open(CACHE))
    except Exception: return {}
def _comuni():
    import mappa_realized as MP
    return [c for c in MP.mappa()['comuni'] if c.get('lat')]
def _partenza():
    import mappa_realized as MP
    return MP.mappa().get('partenza') or {'nome': 'Centro Direzionale Isola G8', 'lat': 40.8597, 'lng': 14.2822}
# ---------------------------------------------------------------- filtri (stessi codici della legenda)
def _chiaveQ(c): q = c.get('qualif') or {}; return q.get('livelloSF') or ('L' if q.get('qualificato') else 'no')
def _decina(c): return min(9, max(0, int((c.get('punteggio') or 0) // 10)))
def _trend(c):
    v = (c.get('var') or [None, None]); x = v[1] if len(v) > 1 else None
    return '' if x is None else ('su' if x > 5 else 'giu' if x < -5 else 'uguale')
def passa(c, off):
    off = set(off or [])
    return not (('c:' + str(c.get('canale'))) in off or ('k:' + ('si' if c.get('consip') else 'no')) in off or ('q:' + _chiaveQ(c)) in off or ('d:' + str(_decina(c))) in off or ('t:' + (_trend(c) or 'nd')) in off)
# ---------------------------------------------------------------- distanze di strada
def _chiave_g():
    S = sys.modules['__main__']; return S.config().get('google_maps', {}).get('server', '')
def _matrice(punti, chiave):
    """punti [(lat,lng)] → {(i,j): (sec, m)} per tutte le coppie (max 25×25)"""
    wp = lambda p: {'waypoint': {'location': {'latLng': {'latitude': p[0], 'longitude': p[1]}}}}
    body = json.dumps({'origins': [wp(p) for p in punti], 'destinations': [wp(p) for p in punti], 'travelMode': 'DRIVE', 'routingPreference': 'TRAFFIC_UNAWARE'}).encode()
    req = urllib.request.Request('https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix', data=body, method='POST', headers={'Content-Type': 'application/json', 'X-Goog-Api-Key': chiave, 'X-Goog-FieldMask': 'originIndex,destinationIndex,duration,distanceMeters,condition'})
    out = {}
    with urllib.request.urlopen(req, timeout=60) as r:
        for el in json.loads(r.read().decode()):
            if el.get('condition') == 'ROUTE_EXISTS': out[(el['originIndex'], el['destinationIndex'])] = (int(str(el.get('duration', '0s')).rstrip('s')), el.get('distanceMeters', 0))
    return out
def _distanze(nodi):
    """nodi [{'k':chiave,'lat','lng'}] → d[(i,j)] = (km, min); cache per coppia; stima in linea d'aria ×1,3 solo se Google non risponde"""
    ca = _carica(); ora = time.time(); n = len(nodi); d = {}; manca = False; chiave = _chiave_g()
    for i in range(n):
        for j in range(n):
            if i == j: d[(i, j)] = (0, 0); continue
            e = ca.get('r:%s>%s' % (nodi[i]['k'], nodi[j]['k']))
            if e and ora - e['t'] < GIORNI_CACHE * 86400: d[(i, j)] = (e['m'] / 1000, e['s'] / 60)
            else: manca = True
    stima = False
    if manca and chiave and n <= 25:
        try:
            for (i, j), (s, m) in _matrice([(x['lat'], x['lng']) for x in nodi], chiave).items():
                ca['r:%s>%s' % (nodi[i]['k'], nodi[j]['k'])] = {'s': s, 'm': m, 't': ora}; d[(i, j)] = (m / 1000, s / 60)
            json.dump(ca, open(CACHE, 'w'))
        except Exception as e: print('[vicini_giro] Routes:', e)
    for i in range(n):
        for j in range(n):
            if (i, j) not in d:
                k = _km((nodi[i]['lat'], nodi[i]['lng']), (nodi[j]['lat'], nodi[j]['lng'])) * 1.3; d[(i, j)] = (k, k / 0.75); stima = True      # ≈45 km/h medi
    return d, stima
# ---------------------------------------------------------------- tabella dei vicini
def tabella(da_ipa, n=10, filtri=None, regioni=None):
    """i n Comuni più vicini a da_ipa (km di strada). regioni=None → TUTTE (anche oltre il confine regionale)."""
    C = _comuni(); o = next((c for c in C if c['ipa'] == da_ipa), None)
    if not o: return {'errore': 'Comune di partenza senza posizione'}
    n = max(1, min(60, int(n or 10))); orig = (o['lat'], o['lng'])
    pool = [c for c in C if c['ipa'] != da_ipa and passa(c, filtri) and (not regioni or c['regione'] in regioni)]
    pool.sort(key=lambda c: _km(orig, (c['lat'], c['lng']))); cand = pool[:min(len(pool), max(n + 8, int(n * 1.5)), 24)]
    nodi = [{'k': o['ipa'], 'lat': o['lat'], 'lng': o['lng']}] + [{'k': c['ipa'], 'lat': c['lat'], 'lng': c['lng']} for c in cand]
    # matrice 1×N invece di N×N: si usa la sola riga dell'origine (cache) con richiesta dedicata
    ca = _carica(); ora = time.time(); chiave = _chiave_g(); stima = False; righe = []
    manca = [c for c in cand if not ('r:%s>%s' % (da_ipa, c['ipa']) in ca and ora - ca['r:%s>%s' % (da_ipa, c['ipa'])]['t'] < GIORNI_CACHE * 86400)]
    if manca and chiave:
        try:
            wp = lambda p: {'waypoint': {'location': {'latLng': {'latitude': p[0], 'longitude': p[1]}}}}
            body = json.dumps({'origins': [wp(orig)], 'destinations': [wp((c['lat'], c['lng'])) for c in manca], 'travelMode': 'DRIVE', 'routingPreference': 'TRAFFIC_UNAWARE'}).encode()
            req = urllib.request.Request('https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix', data=body, method='POST', headers={'Content-Type': 'application/json', 'X-Goog-Api-Key': chiave, 'X-Goog-FieldMask': 'originIndex,destinationIndex,duration,distanceMeters,condition'})
            with urllib.request.urlopen(req, timeout=40) as r:
                for el in json.loads(r.read().decode()):
                    if el.get('condition') == 'ROUTE_EXISTS': ca['r:%s>%s' % (da_ipa, manca[el['destinationIndex']]['ipa'])] = {'s': int(str(el.get('duration', '0s')).rstrip('s')), 'm': el.get('distanceMeters', 0), 't': ora}
            json.dump(ca, open(CACHE, 'w'))
        except Exception as e: print('[vicini_giro] tabella:', e)
    for c in cand:
        e = ca.get('r:%s>%s' % (da_ipa, c['ipa'])); aria = _km(orig, (c['lat'], c['lng']))
        if e: km, mi, st = e['m'] / 1000, e['s'] / 60, False
        else: km, mi, st = aria * 1.3, aria * 1.3 / 0.75, True; stima = True
        righe.append({'ipa': c['ipa'], 'id': c['id'], 'nome': c['nome'], 'prov': c['prov'], 'regione': c['regione'], 'km': round(km, 1), 'minuti': round(mi), 'kmAria': round(aria, 1), 'stimato': st,
                      'punteggio': c['punteggio'], 'spesa2025': (c.get('spese') or {}).get('2025'), 'canale': c.get('canale'), 'canaleNome': c.get('canaleNome'), 'consip': bool(c.get('consip')), 'anac': _chiaveQ(c), 'trend': _trend(c),
                      'commissariato': bool(c.get('commissariato')), 'stabile': bool(c.get('stabile')), 'fase': c.get('fase', ''), 'abitanti': c.get('abitanti'), 'lat': c['lat'], 'lng': c['lng'],
                      'fuoriRegione': c['regione'] != o['regione']})
    righe.sort(key=lambda x: x['km'])
    return {'da': {'ipa': o['ipa'], 'nome': o['nome'], 'prov': o['prov'], 'regione': o['regione'], 'punteggio': o['punteggio'], 'lat': o['lat'], 'lng': o['lng']}, 'comuni': righe[:n], 'richiesti': n, 'disponibili': len(pool),
            'fonte': 'Google Routes API (senza traffico)' + (' · alcune distanze stimate' if stima else ''), 'calcolato': time.strftime('%d/%m/%Y %H:%M'), 'stima': stima}
# ---------------------------------------------------------------- giro giornaliero
def _costo_ordine(ordine, d, inizio, fine):
    """ordine = lista indici; inizio e fine sono indici (fine=None → senza ritorno)"""
    t = 0; prec = inizio
    for x in ordine: t += d[(prec, x)][0]; prec = x
    if fine is not None: t += d[(prec, fine)][0]
    return t
def _migliore(indici, d, inizio, fine):
    best = None
    for p in itertools.permutations(indici):
        c = _costo_ordine(p, d, inizio, fine)
        if best is None or c < best[0]: best = (c, list(p))
    return best
def _perche(c, extra_km, extra_min, aria_ancora, punt_max):
    r = [('quasi sulla strada tra le tappe (deviazione trascurabile)' if extra_km < 0.5 else '+%s km (+%d min) sul percorso' % (('%.1f' % extra_km).replace('.', ','), round(extra_min))), 'punteggio %s' % (round(c['punteggio'])) + (' (tra i più alti del giro)' if c['punteggio'] >= punt_max * 0.85 else '')]
    sp = (c.get('spese') or {}).get('2025')
    if sp and sp >= 300000: r.append('spesa energia 2025 alta (%s k€)' % round(sp / 1000))
    if c.get('canale') == 'nessuno': r.append('nessun CIG sull’energia nei dati ANAC')
    if c.get('commissariato'): r.append('Comune commissariato')
    if c.get('consip'): r.append('già in Consip')
    if aria_ancora is not None and aria_ancora <= 15: r.append('a %d km da una tappa già scelta' % round(aria_ancora))
    return r
def giro(ancore, n_extra=2, partenza=None, ritorno=True, peso=0.5, filtri=None, escludi=None, vicino_a=None, ordine_fisso=False):
    C = _comuni(); mp = {c['ipa']: c for c in C}; escludi = set(escludi or [])
    A = [mp[i] for i in (ancore or []) if i in mp and i not in escludi][:4]
    if not A: return {'errore': 'Scegli almeno un Comune di partenza per il giro'}
    n_extra = max(0, min(MAX_TAPPE - len(A), int(n_extra or 0))); peso = max(0.0, min(1.0, float(peso if peso is not None else 0.5)))
    P = partenza or _partenza(); base = (P['lat'], P['lng'])
    # candidati: deviazione stimata minima rispetto al percorso tra le ancore (ordine del più vicino)
    pts = [base] + [(a['lat'], a['lng']) for a in A] + ([base] if ritorno else [])
    def dev_stima(c):
        p = (c['lat'], c['lng']); return min(_km(pts[i], p) + _km(p, pts[i + 1]) - _km(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) * 1.3
    centro = mp.get(vicino_a)
    pool = [c for c in C if c['ipa'] not in escludi and c['ipa'] not in [a['ipa'] for a in A] and passa(c, filtri)]
    if centro: pool = [c for c in pool if _km((centro['lat'], centro['lng']), (c['lat'], c['lng'])) <= 45]; pool.sort(key=lambda c: _km((centro['lat'], centro['lng']), (c['lat'], c['lng'])))
    else: pool.sort(key=dev_stima)
    pool = pool[:14]
    nodi = [{'k': 'base', 'lat': base[0], 'lng': base[1]}] + [{'k': a['ipa'], 'lat': a['lat'], 'lng': a['lng']} for a in A] + [{'k': c['ipa'], 'lat': c['lat'], 'lng': c['lng']} for c in pool]
    d, stima = _distanze(nodi); iA = list(range(1, 1 + len(A))); iP = {pool[k]['ipa']: 1 + len(A) + k for k in range(len(pool))}
    fine = 0 if ritorno else None; scelti = []; punt_max = max([c['punteggio'] for c in pool] + [1]); sc_max = max(punt_max, 40)
    base_cost, ordine = _migliore(iA, d, 0, fine); spiegazioni = {}
    for _ in range(n_extra):
        miglior = None
        for c in pool:
            if c['ipa'] in scelti: continue
            idx = iP[c['ipa']]; costo, ord_ = _migliore(iA + [iP[s] for s in scelti] + [idx], d, 0, fine); det = costo - (_migliore(iA + [iP[s] for s in scelti], d, 0, fine)[0])
            J = peso * (c['punteggio'] / sc_max) - (1 - peso) * (det / 25.0)
            if miglior is None or J > miglior[0]: miglior = (J, c, det, ord_)
        if not miglior: break
        scelti.append(miglior[1]['ipa'])
    tutti = iA + [iP[s] for s in scelti]; costo_tot, ordine = _migliore(tutti, d, 0, fine)
    # percorso con tempi per tratta
    tappe = []; prec = 0; km_tot = 0; min_tot = 0
    for x in ordine:
        km, mi = d[(prec, x)]; km_tot += km; min_tot += mi; nodo = nodi[x]; c = mp[nodo['k']]
        tappe.append({'ipa': c['ipa'], 'id': c['id'], 'nome': c['nome'], 'prov': c['prov'], 'regione': c['regione'], 'punteggio': c['punteggio'], 'lat': c['lat'], 'lng': c['lng'], 'tratta_km': round(km, 1), 'tratta_min': round(mi), 'ancora': c['ipa'] in [a['ipa'] for a in A], 'fuoriRegione': c['regione'] != A[0]['regione']}); prec = x
    if fine is not None: km, mi = d[(prec, 0)]; km_tot += km; min_tot += mi
    # perché: deviazione reale = costo con − costo senza quel Comune
    for t in tappe:
        if t['ancora']: t['perche'] = ['scelto da te (ancora del giro)']; continue
        senza = [i for i in tutti if nodi[i]['k'] != t['ipa']]; c_senza = _migliore(senza, d, 0, fine)[0]; i_t = [i for i in tutti if nodi[i]['k'] == t['ipa']][0]
        extra_km = max(0.0, costo_tot - c_senza); extra_min = (extra_km / max(0.1, costo_tot)) * min_tot if costo_tot else 0
        aria = min((_km((mp[t['ipa']]['lat'], mp[t['ipa']]['lng']), (a['lat'], a['lng'])) for a in A), default=None)
        t['perche'] = _perche(mp[t['ipa']], extra_km, extra_min, aria, sc_max); t['deviazione_km'] = round(extra_km, 1)
    # alternative: i migliori non scelti, con la loro deviazione rispetto al giro finale
    alt = []
    for c in pool:
        if c['ipa'] in scelti: continue
        idx = iP[c['ipa']]; costo, _o = _migliore(tutti + [idx], d, 0, fine) if len(tutti) < MAX_TAPPE else (None, None)
        if costo is None: costo = _migliore([i for i in tutti[:-1]] + [idx], d, 0, fine)[0]
        det = max(0.0, costo - costo_tot); alt.append({'ipa': c['ipa'], 'nome': c['nome'], 'prov': c['prov'], 'regione': c['regione'], 'punteggio': c['punteggio'], 'deviazione_km': round(det, 1), 'J': peso * (c['punteggio'] / sc_max) - (1 - peso) * (det / 25.0)})
    alt.sort(key=lambda x: -x['J'])
    pt = [(P['lat'], P['lng'])] + [(t['lat'], t['lng']) for t in tappe]
    link = 'https://www.google.com/maps/dir/?api=1&origin=%s,%s&destination=%s,%s&travelmode=driving' % ((pt[0][0], pt[0][1]) + ((pt[0][0], pt[0][1]) if ritorno else (pt[-1][0], pt[-1][1])))
    wps = '|'.join('%s,%s' % p for p in (pt[1:] if ritorno else pt[1:-1]))
    if wps: link += '&waypoints=' + wps
    return {'partenza': P, 'ritorno': bool(ritorno), 'tappe': tappe, 'km_totali': round(km_tot, 1), 'minuti_guida': round(min_tot), 'link': link, 'peso': peso, 'stima': stima,
            'alternative': [{k: v for k, v in a.items() if k != 'J'} for a in alt[:5]], 'fonte': 'Google Routes API (senza traffico)' + (' · alcune distanze stimate' if stima else ''),
            'nota': 'Ordine delle tappe = percorso più breve tra quelle scelte. Con 45 minuti a incontro la giornata copre circa %d ore di guida e incontri.' % round((min_tot + 45 * len(tappe)) / 60)}
def testo_giro(r, con_link=True):
    if r.get('errore'): return r['errore']
    L = ['🚗 Giro proposto · partenza %s%s' % (r['partenza']['nome'], ' e ritorno' if r['ritorno'] else '')]
    for i, t in enumerate(r['tappe'], 1):
        L.append('%d. %s (%s) · %s km, %s min · punteggio %s%s' % (i, t['nome'], t['prov'], str(t['tratta_km']).replace('.', ','), t['tratta_min'], round(t['punteggio']), ' · oltre il confine regionale' if t.get('fuoriRegione') else ''))
        if not t['ancora']: L.append('   perché: ' + '; '.join(t['perche']))
    L.append('Totale: %s km · %d min di guida' % (str(r['km_totali']).replace('.', ','), r['minuti_guida']))
    if r['alternative']: L.append('Alternative: ' + ', '.join('%s (+%s km)' % (a['nome'], str(a['deviazione_km']).replace('.', ',')) for a in r['alternative'][:3]))
    if con_link: L.append(r['link'])
    return '\n'.join(L)
