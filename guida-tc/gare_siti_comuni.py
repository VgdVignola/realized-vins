"""VinS Realized · Agente gare energia, livello 2: siti dei Comuni (albo, avvisi, «Bandi di gara e contratti»).
Per ogni Comune della regione: parte dal sito, trova le pagine di bandi/avvisi/gare/trasparenza (massimo MAX_PAGINE per Comune),
legge i collegamenti e AGGIUNGE a dati/gare-energia.json quelli che parlano di energia/gas/illuminazione insieme a gara/avviso/indagine/negoziata.
Si scarica solo se la pagina è cambiata (hash in dati/gare-siti-cache.json). Solo regole Python, nessun modello di linguaggio.
Uso: python3 gare_siti_comuni.py [REGIONE=Campania] [IPA ...]"""
import os, re, sys, json, time, hashlib, datetime, urllib.parse
from html import unescape as html_unescape
from concurrent.futures import ThreadPoolExecutor
import requests

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
ARCH = os.path.join(DATI, 'gare-energia.json'); CACHE = os.path.join(DATI, 'gare-siti-cache.json')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
MAX_PAGINE = 8; TIMEOUT = 15; THREAD = int(os.environ.get("THREAD", "80"))
PAG = re.compile(r'bandi|gare|gara|avvis|contratt|trasparen|appalt|procedur|albo|determin', re.I)
ENE = re.compile(r'energia elettrica|fornitura di energia|fornitura energia|energia|luce|gas\b|metano|illuminazione|consip|pod\b|pdr\b', re.I)
GARA = re.compile(r'avviso|bando|gara\b|indagine|manifestazione|negoziata|rdo\b|trattativa|affidamento|procedura|invito|lettera di invito|aggiudicazione', re.I)
RUMORE = re.compile(r'efficientamento|pannelli|fotovoltaic|mensa|scuolabus|carburant|gasolio|rifiut|manutenzione strad|interruzion|sospension|guasti|segnalazion|bonus|contributo|distacco|disagi|e-distribuzione|votiv|piano d.azione|paes\b|archeolog|idric|acqua|nonni|rete gas|distribuzione del gas|concessione di distribuzione|sacchi|tari\b|raccolta differenziata|utenze domestiche|utenze non domestiche|piano azione|partenariato', re.I)
FORNITURA = re.compile(r'fornitura di energia|fornitura energia|energia elettrica|fornitura (?:di )?(?:gas|luce)|somministrazione|consip', re.I)
SCAD = re.compile(r'(?:scadenz\w*|entro (?:il|le ore)|termine)[^0-9]{0,40}(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})', re.I)


def scarica(url):
    r = requests.get(url, headers=UA, timeout=TIMEOUT, allow_redirects=True)
    if r.status_code != 200 or 'text/html' not in r.headers.get('content-type', ''): return None
    r.encoding = r.encoding if r.encoding and r.encoding.lower() != 'iso-8859-1' else r.apparent_encoding
    return r.text


def link(html, base):
    for m in re.finditer(r'<a\b[^>]*?href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', html, re.S | re.I):
        t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', m.group(2))).strip()
        if t: yield urllib.parse.urljoin(base, m.group(1).replace('&amp;', '&')), t


def pagina(ipa, nome, url, cache, trovati):
    h = scarica(url)
    if h is None: return []
    dig = hashlib.md5(h.encode('utf-8', 'ignore')).hexdigest()
    cambiata = cache.get(url) != dig; cache[url] = dig
    L = list(link(h, url))
    for u, t in L:
        if cambiata and ENE.search(t) and GARA.search(t) and not RUMORE.search(t):
            t = html_unescape(t); ctx = t; trovati.append({'classe': 'fornitura' if FORNITURA.search(t) else 'servizi-illuminazione', 'fonte': 'sito', 'id': hashlib.md5((ipa + u + t).encode()).hexdigest()[:12], 'ipa': ipa, 'ente': nome,
                                     'titolo': t[:200], 'link': u, 'pagina': url, 'pubblicato': '', 'scadenza_offerte': (SCAD.search(ctx) or [None, ''])[1] if SCAD.search(ctx) else ''})
    return [(u, t) for u, t in L if PAG.search(t) and urllib.parse.urlparse(u).netloc == urllib.parse.urlparse(url).netloc]


def comune(c, cache):
    ipa, nome, sito = c['ipa'], c['nome'], c.get('sito')
    if not sito: return ipa, [], 'senza-sito'
    trovati = []; visti = {sito}; coda = [sito]; n = 0; t0 = time.time()
    try:
        while coda and n < MAX_PAGINE and time.time() - t0 < 40:
            u = coda.pop(0); n += 1
            for uu, tt in pagina(ipa, nome, u, cache, trovati)[:25]:
                if uu not in visti and re.search(r'bandi|gare|avvis|contratt|trasparen|albo|appalt', tt + uu, re.I):
                    visti.add(uu); coda.append(uu)
    except Exception as e:
        return ipa, trovati, 'errore:' + str(e)[:60]
    return ipa, trovati, f'ok:{n}'


def main():
    regione = (sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('c_') else 'Campania')
    solo = set(a for a in sys.argv[1:] if a.startswith('c_'))
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    P = [c for c in json.load(open(os.path.join(DATI, 'albo-piattaforme.json'))) if (R.get(c['ipa'], {}).get('regione') or 'Campania') == regione and (not solo or c['ipa'] in solo)]
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    arch = json.load(open(ARCH)) if os.path.exists(ARCH) else {'gare': {}}
    esiti = {}; nuove = []
    with ThreadPoolExecutor(THREAD) as ex:
        for ipa, tr, es in ex.map(lambda c: comune(c, cache), P):
            esiti[ipa] = es
            for g in tr:
                k = f"sito:{g['id']}"
                if k not in arch['gare']:
                    g['primaVolta'] = datetime.datetime.now().isoformat(timespec='minutes'); arch['gare'][k] = g; nuove.append(g)
    arch['aggiornato_siti'] = datetime.datetime.now().isoformat(timespec='minutes')
    json.dump(arch, open(ARCH, 'w'), ensure_ascii=False, indent=1); json.dump(cache, open(CACHE, 'w'))
    stato = {}
    for e in esiti.values(): stato[e.split(':')[0]] = stato.get(e.split(':')[0], 0) + 1
    print(f'{len(P)} Comuni · esiti {stato} · {len(nuove)} segnalazioni nuove')
    for g in nuove[:60]: print(f"- {g['ente']} | {g['titolo'][:90]} | {g['link']}")


if __name__ == '__main__':
    main()
