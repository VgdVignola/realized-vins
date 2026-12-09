"""VinS Realized · Coordinate dei Comuni (municipio) e delle sedi degli uffici, per mappa e percorsi.
Provider: Google Maps tramite Composio (preferito; serve `composio login`) → se non disponibile, OpenStreetMap Nominatim (gratuito, 1 richiesta/s).
Salva dati/geo-comuni.json e scrive lat/lng anche nei Comuni di prospetti.json (così funziona il giro ottimizzato esistente).
Uso: python3 geocodifica_comuni.py [--uffici] [--solo-google] [--rifai]"""
import json, os, re, sys, time, subprocess, urllib.request, urllib.parse, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); GEO = os.path.join(DATI, 'geo-comuni.json')
COMPOSIO = os.path.expanduser('~/.composio/composio'); OGGI = datetime.date.today().isoformat()
R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
try: G = json.load(open(GEO))
except Exception: G = {}
google_ok = None

def google(q):
    global google_ok
    if google_ok is False: return None
    try:
        r = subprocess.run([COMPOSIO, 'execute', 'GOOGLE_MAPS_GEOCODE_ADDRESS', '-d', json.dumps({'address': q})], capture_output=True, timeout=40)
        d = json.loads((r.stdout or b'{}').decode('utf-8', 'ignore') or '{}'); d = d.get('data', d)
        res = (d.get('results') or [])
        if not res: google_ok = google_ok or (True if d else False); return None
        google_ok = True; x = res[0]; l = x['geometry']['location']
        return {'lat': l['lat'], 'lng': l['lng'], 'fonte': 'Google Maps', 'precisione': x['geometry'].get('location_type', ''), 'indirizzoTrovato': x.get('formatted_address', '')}
    except Exception:
        google_ok = False; return None

def osm(q, comune, prov, regione='Campania'):
    for qq in [q, f'{comune}, {prov}, {regione}, Italia']:
        u = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode({'q': qq, 'format': 'json', 'limit': 1, 'countrycodes': 'it'})
        try:
            req = urllib.request.Request(u, headers={'User-Agent': 'VinS-Realized/1.0 (mappa comuni)'})
            d = json.load(urllib.request.urlopen(req, timeout=25)); time.sleep(1.1)
            if d: return {'lat': float(d[0]['lat']), 'lng': float(d[0]['lon']), 'fonte': 'OpenStreetMap', 'precisione': 'indirizzo' if qq == q else 'centro del Comune', 'indirizzoTrovato': d[0].get('display_name', '')[:160]}
        except Exception: time.sleep(2)
    return None

def trova(q, c):
    return (None if '--solo-osm' in sys.argv else google(q)) or (None if '--solo-google' in sys.argv else osm(q, c['nome'], c['provincia'], c.get('regione') or 'Campania'))

rifai = '--rifai' in sys.argv; n = 0
for c in R:
    g = G.setdefault(c['ipa'], {'uffici': {}})
    q = f"{c['indirizzo']}, {c['cap']} {c['nome']} {c['provincia']}, Italia"
    if rifai or not g.get('municipio') or (google_ok and g['municipio'].get('fonte') != 'Google Maps' and '--migliora' in sys.argv):
        r = trova(q, c)
        if r: g['municipio'] = dict(r, query=q, data=OGGI); n += 1
    if '--uffici' in sys.argv:
        for u in c['uffici']:
            ind = (u.get('indirizzo') or '').strip()
            if not ind or re.sub(r'\W', '', ind.lower()) == re.sub(r'\W', '', c['indirizzo'].lower()) or u['codice'] in g['uffici']: continue
            r = trova(f"{ind}, {u.get('cap') or c['cap']} {c['nome']} {c['provincia']}, Italia", c)
            if r: g['uffici'][u['codice']] = dict(r, ufficio=u['nome'], data=OGGI)
    if n % 25 == 0: json.dump(G, open(GEO, 'w'), ensure_ascii=False)
json.dump(G, open(GEO, 'w'), ensure_ascii=False, indent=1)
# lat/lng nei Comuni di prospetti.json → il giro ottimizzato (/api/itinerario) li accetta come tappe
P = json.load(open(os.path.join(DATI, 'prospetti.json')))
for p in P['prospetti']:
    m = G.get(p['id'].replace('pr-ipa-', ''), {}).get('municipio')
    if m: p['lat'], p['lng'], p['indirizzoGoogle'] = m['lat'], m['lng'], m.get('indirizzoTrovato', '')
json.dump(P, open(os.path.join(DATI, 'prospetti.json'), 'w'), ensure_ascii=False, indent=1)
print('localizzati', sum(1 for v in G.values() if v.get('municipio')), '· Google', sum(1 for v in G.values() if (v.get('municipio') or {}).get('fonte') == 'Google Maps'),
      '· uffici', sum(len(v.get('uffici', {})) for v in G.values()), '· Google disponibile:', google_ok)
