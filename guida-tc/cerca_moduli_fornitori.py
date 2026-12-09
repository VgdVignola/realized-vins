"""VinS Realized · Cerca i moduli PDF pubblici sui siti UFFICIALI dei fornitori di energia (27/11/2026).
Visita le pagine di assistenza/modulistica indicate e i link interni di primo livello, raccoglie solo i PDF
ospitati sul dominio del fornitore (niente siti di terze parti), con pause tra le richieste e rispetto di robots.txt.
Nessun modello linguistico: solo richieste HTTP e lettura HTML.

Uso: python3 cerca_moduli_fornitori.py [FORNITORE ...]   → scrive dati/moduli-fornitori-trovati.json
"""
import json, os, re, sys, time
from urllib.parse import urljoin, urlparse
from urllib import robotparser
import requests
from bs4 import BeautifulSoup

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(QUI, 'dati', 'moduli-fornitori-trovati.json')
H = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-moduli/1.0; +https://www.realizedpa.it)'}
PAUSA = 1.5

SEMI = {
    'HERA': ['https://heracomm.gruppohera.it/business/assistenza', 'https://heracomm.gruppohera.it/casa/assistenza/il-contratto'],
    'ENGIE': ['https://casa.engie.it/assistenza', 'https://impresa.engie.it/assistenza'],
    'AXPO': ['https://www.axpo.com/it/it/assistenza/moduli.html', 'https://www.axpo.com/it/it/assistenza.html'],
    'ENEL': ['https://www.enel.it/it-it/supporto', 'https://www.enel.it/it-it/business/supporto'],
    'EDISON': ['https://www.edisonenergia.it/edison/assistenza', 'https://www.edisonenergia.it/edison/business'],
    'IREN': ['https://www.irenlucegas.it/assistenza', 'https://www.irenlucegas.it/business/assistenza'],
    'ACEA': ['https://www.acea.it/assistenza/modulistica', 'https://www.acea.it/assistenza'],
    'SORGENIA': ['https://www.sorgenia.it/assistenza/moduli', 'https://www.sorgenia.it/assistenza'],
    'ESTRA': ['https://www.estra.it/assistenza/modulistica', 'https://www.estra.it/assistenza'],
    'AGSM AIM': ['https://www.agsmaim.it/assistenza', 'https://www.agsmaimenergia.it/assistenza'],
}
PAROLE = re.compile(r'modul|reclam|voltur|subentr|recess|disdett|catast|accis|iva|delega|attivaz|variaz|potenz|ripensament|conciliaz', re.I)
_robots = {}


def _ok_robots(url):
    p = urlparse(url); base = f'{p.scheme}://{p.netloc}'
    if base not in _robots:
        rp = robotparser.RobotFileParser(); rp.set_url(base + '/robots.txt')
        try: rp.read()
        except Exception: rp = None
        _robots[base] = rp
    rp = _robots[base]
    return True if rp is None else rp.can_fetch(H['User-Agent'], url)


def _get(url):
    if not _ok_robots(url):
        return None, 'robots.txt lo esclude'
    time.sleep(PAUSA)
    try:
        r = requests.get(url, headers=H, timeout=20, allow_redirects=True)
        return (r, None) if r.status_code == 200 and 'html' in r.headers.get('content-type', '') else (None, f'HTTP {r.status_code}')
    except Exception as e:
        return None, str(e)[:80]


def cerca(nome, semi):
    dominio = urlparse(semi[0]).netloc.split('.', 1)[-1]   # es. gruppohera.it, engie.it
    pdf, visitate, note = {}, set(), []
    coda = list(semi)
    for livello in (0, 1):
        prossimi = []
        for u in coda:
            if u in visitate or len(visitate) > 25:
                continue
            visitate.add(u)
            r, err = _get(u)
            if not r:
                note.append(f'{u}: {err}'); continue
            for a in BeautifulSoup(r.text, 'html.parser').find_all('a', href=True):
                h = urljoin(r.url, a['href']).split('#')[0]; t = a.get_text(' ', strip=True)
                if dominio not in urlparse(h).netloc:
                    continue
                if re.search(r'\.pdf($|\?)', h, re.I) or '/documents/' in h:
                    if PAROLE.search(h + ' ' + t):
                        pdf[h] = t[:80]
                elif livello == 0 and PAROLE.search(h + ' ' + t):
                    prossimi.append(h)
        coda = prossimi
    return {'fornitore': nome, 'pdf': [{'url': k, 'testo': v} for k, v in sorted(pdf.items())], 'pagine_visitate': len(visitate), 'note': note[:5]}


def main(nomi):
    esiti = {}
    for n in nomi:
        e = cerca(n, SEMI[n]); esiti[n] = e
        print(f"{n:9} pagine={e['pagine_visitate']:2}  PDF trovati={len(e['pdf'])}")
    prec = json.load(open(OUT)) if os.path.exists(OUT) else {}
    prec.update(esiti); json.dump(prec, open(OUT, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main([a.upper() for a in sys.argv[1:]] or list(SEMI))
