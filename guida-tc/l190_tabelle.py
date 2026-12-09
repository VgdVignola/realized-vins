"""Tabelle L. 190/2012 art. 1 c. 32 (dataset XML «Bandi di gara e contratti» dell'Amministrazione trasparente). v1.82.0, 07/12/2026.

Ogni Comune pubblicava ogni anno un XML con, per ogni CIG: oggetto, aggiudicatario, importo e
<tempiCompletamento><dataInizio>…</dataInizio><dataUltimazione>…</dataUltimazione>: la data di fine del contratto.
Obbligo abrogato dall'art. 226 c. 3 lett. d) d.lgs. 36/2023: dal 2024 i dati vanno in BDNCP. Quindi le tabelle coprono
i contratti fino al 2023 (file «2023» pubblicato a inizio 2024), utili per i contratti pluriennali ancora in corso.

Ricerca del file: dal sito istituzionale (rubrica) si seguono i link «amministrazione trasparente» → «bandi di gara»
e si raccolgono i link .xml che contengono 190/avcp/anac/dataset; gli indici (<indice>) rimandano ad altri XML.
Cache: dati/l190-tabelle.json  {ipa: {'url': [...], 'cig': {CIG: {dataInizio, dataUltimazione, oggetto, aggiudicatario, importo, file}}, 'esito', 'quando'}}
Uso: python3 l190_tabelle.py [REGIONE=Campania] [--forza] [--solo-energia]"""
import os, re, sys, json, datetime, threading, urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import requests

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
CACHE = os.path.join(DATI, 'l190-tabelle.json')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
PAG = re.compile(r'amministrazione[-_ ]?trasparente|trasparenza|bandi[-_ ]di[-_ ]gara|bandi-gara|contratti|190|avcp|anac', re.I)
XML = re.compile(r'\.xml(\?|$)|format=xml|l190|legge190|avcp|dataset', re.I)


def tag(e): return e.tag.split('}')[-1]


def leggi_xml(b, url):
    """→ (lotti {CIG: {...}}, link ad altri dataset se è un indice)"""
    try: r = ET.fromstring(b)
    except Exception: return {}, []
    lotti, altri = {}, []
    for e in r.iter():
        t = tag(e)
        if t == 'dataset':                                   # file indice
            for c in e.iter():
                if tag(c) == 'linkDataset' and (c.text or '').strip(): altri.append(urllib.parse.urljoin(url, c.text.strip()))
        if t != 'lotto': continue
        d = {tag(c): c for c in e.iter()}
        cig = (d.get('cig').text or '').strip().upper() if d.get('cig') is not None else ''
        if not cig: continue
        agg = [x.text for x in e.iter() if tag(x) == 'ragioneSociale' and x.text]
        lotti[cig] = {'oggetto': (d['oggetto'].text or '')[:200] if 'oggetto' in d else '',
                      'dataInizio': (d['dataInizio'].text or '')[:10] if 'dataInizio' in d else '',
                      'dataUltimazione': (d['dataUltimazione'].text or '')[:10] if 'dataUltimazione' in d else '',
                      'aggiudicatario': agg[-1] if agg else '', 'importo': (d['importoAggiudicazione'].text or '') if 'importoAggiudicazione' in d else '', 'file': url}
    return lotti, altri


def trova(sito, s, prof=2):
    """link candidati a XML L.190 partendo dal sito del Comune (visita al massimo ~12 pagine)"""
    if not sito: return []
    if not sito.startswith('http'): sito = 'https://' + sito
    viste, coda, xml = set(), [(sito, 0)], []
    while coda and len(viste) < 12:
        u, p = coda.pop(0)
        if u in viste: continue
        viste.add(u)
        try: r = s.get(u, timeout=20)
        except Exception: continue
        if r.content[:200].lstrip().startswith(b'<?xml') or b'<legge190' in r.content[:500]:
            xml.append(u); continue
        for h, txt in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', r.text, re.I | re.S):
            v = urllib.parse.urljoin(u, h); txt = re.sub(r'<[^>]+>', ' ', txt)
            if XML.search(v) and (re.search(r'190|avcp|anac|dataset|xml', v + txt, re.I)): xml.append(v)
            elif p < prof and PAG.search(v + ' ' + txt) and urllib.parse.urlparse(v).netloc == urllib.parse.urlparse(u).netloc: coda.append((v, p + 1))
    return list(dict.fromkeys(xml))[:20]


def comune(c):
    s = requests.Session(); s.headers.update(UA); oggi = datetime.date.today().isoformat()
    urls = trova(c.get('sito'), s); out = {}; letti = []
    coda = list(urls)
    while coda and len(letti) < 30:
        u = coda.pop(0)
        if u in letti: continue
        letti.append(u)
        try: b = s.get(u, timeout=40).content
        except Exception: continue
        l, altri = leggi_xml(b, u); out.update(l); coda += [a for a in altri if a not in letti]
    return {'url': letti, 'cig': out, 'esito': ('tabelle lette' if out else ('xml non valido' if letti else 'tabelle non trovate')), 'quando': oggi}


if __name__ == '__main__':
    REG = next((a for a in sys.argv[1:] if not a.startswith('--')), 'Campania'); FORZA = '--forza' in sys.argv
    try: C = json.load(open(CACHE))
    except Exception: C = {}
    R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
    if '--solo-energia' in sys.argv:
        ipa = {v['ipa'] for v in json.load(open(os.path.join(DATI, 'radar-scadenze.json')))['voci'] if v['regione'] == REG and v['categoria'] in ('elettrica', 'gas')}
        R = [c for c in R if c['ipa'] in ipa]
    V = [c for c in R if (c.get('regione') == REG or c['ipa'] in {v['ipa'] for v in []}) or REG == 'Campania' and c.get('provincia') in ('NA', 'SA', 'CE', 'AV', 'BN')]
    V = [c for c in V if FORZA or c['ipa'] not in C]
    print(len(V), 'Comuni da leggere', flush=True)
    L = threading.Lock(); n = [0]
    def uno(c):
        r = comune(c)
        with L:
            C[c['ipa']] = r; n[0] += 1
            if n[0] % 20 == 0: json.dump(C, open(CACHE, 'w'), ensure_ascii=False); print(n[0], 'Comuni', flush=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(uno, V))
    json.dump(C, open(CACHE, 'w'), ensure_ascii=False)
    import collections
    print('FINE', collections.Counter(r['esito'] for r in C.values()), sum(len(r['cig']) for r in C.values()), 'CIG')
