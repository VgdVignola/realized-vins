"""VinS Realized · I 10 Comuni più vicini IN AUTO (Google Routes API, computeRouteMatrix), da un Comune o da una posizione GPS.
Pre-seleziona i 25 municipi più vicini in linea d'aria, chiede i tempi di guida in UNA richiesta e li conserva in cache
(dati/cache-percorsi.json, 7 giorni) per non pagare due volte lo stesso tragitto."""
import json, os, math, time, urllib.request, sys
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); CACHE = os.path.join(DATI, 'cache-percorsi.json')
def _km(a, b):
    r = math.radians; dl = r(b[0] - a[0]); dg = r(b[1] - a[1])
    return 2 * 6371 * math.asin(math.sqrt(math.sin(dl / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(dg / 2) ** 2))
def _cache():
    try: return json.load(open(CACHE))
    except Exception: return {}
def matrice(origine, destinazioni, chiave, traffico=True):
    """origine (lat,lng), destinazioni [(lat,lng)] → [{'sec','m'} | None] nello stesso ordine."""
    body = json.dumps({'origins': [{'waypoint': {'location': {'latLng': {'latitude': origine[0], 'longitude': origine[1]}}}}],
                       'destinations': [{'waypoint': {'location': {'latLng': {'latitude': d[0], 'longitude': d[1]}}}} for d in destinazioni],
                       'travelMode': 'DRIVE', 'routingPreference': 'TRAFFIC_AWARE' if traffico else 'TRAFFIC_UNAWARE'}).encode()
    req = urllib.request.Request('https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix', data=body, method='POST',
                                 headers={'Content-Type': 'application/json', 'X-Goog-Api-Key': chiave,
                                          'X-Goog-FieldMask': 'originIndex,destinationIndex,duration,distanceMeters,condition'})
    out = [None] * len(destinazioni)
    with urllib.request.urlopen(req, timeout=30) as r:
        for el in json.loads(r.read().decode()):
            if el.get('condition') == 'ROUTE_EXISTS':
                out[el['destinationIndex']] = {'sec': int(str(el.get('duration', '0s')).rstrip('s')), 'm': el.get('distanceMeters', 0)}
    return out
def vicini(da_ipa=None, lat=None, lng=None, n=10, candidati=25, province=None):
    S = sys.modules['__main__']; chiave = S.config().get('google_maps', {}).get('server', '')
    if not chiave: return {'errore': 'Chiave Google Maps per il server non impostata (Impostazioni)'}
    import mappa_realized as MP
    C = [c for c in MP.mappa()['comuni'] if c.get('lat')]
    if province: C = [c for c in C if c['prov'] in province or c['ipa'] == da_ipa]   # solo le province accese nel filtro Territorio
    if da_ipa:
        o = next((c for c in C if c['ipa'] == da_ipa), None)
        if not o: return {'errore': 'Comune di partenza senza posizione'}
        orig, nome = (o['lat'], o['lng']), o['nome']
    else:
        orig, nome = (float(lat), float(lng)), 'la tua posizione'
    altri = sorted([c for c in C if c['ipa'] != da_ipa], key=lambda c: _km(orig, (c['lat'], c['lng'])))[:candidati]
    ca = _cache(); ora = time.time(); chiave_c = lambda c: f"{da_ipa or '%.3f,%.3f' % orig}>{c['ipa']}"
    manca = [c for c in altri if not (da_ipa and chiave_c(c) in ca and ora - ca[chiave_c(c)]['t'] < 7 * 86400)]
    if manca:
        try: res = matrice(orig, [(c['lat'], c['lng']) for c in manca], chiave)
        except Exception as e: return {'errore': f'Google Routes: {str(e)[:150]}'}
        for c, r in zip(manca, res):
            if r: ca[chiave_c(c)] = dict(r, t=ora)
        if da_ipa: json.dump(ca, open(CACHE, 'w'))
    righe = []
    for c in altri:
        r = ca.get(chiave_c(c))
        if not r: continue
        righe.append({'ipa': c['ipa'], 'id': c['id'], 'nome': c['nome'], 'prov': c['prov'], 'minuti': round(r['sec'] / 60), 'km': round(r['m'] / 1000, 1),
                      'kmAria': round(_km(orig, (c['lat'], c['lng'])), 1), 'punteggio': c['punteggio'], 'canale': c.get('canaleNome', ''),
                      'anac': (c.get('qualif') or {}).get('livelloSF') or ('L' if (c.get('qualif') or {}).get('qualificato') else '✕'),
                      'fase': c.get('fase', ''), 'tecnico': c.get('tecnico', {}), 'centralino': c.get('centralino', ''), 'fatture': c.get('fatture', {}), 'lat': c['lat'], 'lng': c['lng'],
                      'spesa25': (c.get('spese') or {}).get('2025') or 0, 'sp26': c.get('sp26') or {},
                      'naviga': f"https://www.google.com/maps/dir/?api=1&origin={orig[0]},{orig[1]}&destination={c['lat']},{c['lng']}&travelmode=driving"})
    righe.sort(key=lambda x: x['minuti'])
    return {'da': nome, 'origine': {'lat': orig[0], 'lng': orig[1]}, 'comuni': righe[:n], 'fonte': 'Google Routes API · traffico attuale', 'calcolato': time.strftime('%d/%m/%Y %H:%M')}
