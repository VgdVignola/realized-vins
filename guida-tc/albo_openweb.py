"""VinS Realized · Adattatore albo pretorio OpenWeb (Dedagroup) — archivio storico con ricerca per oggetto (27/11/2026).
La pagina albo_pretorio_full.php accetta una ricerca per oggetto e intervallo di date; il token CSRF si legge dalla
pagina stessa (variabile openweb_csrf), come fa il modulo del sito. Risultati a pagine di 15 (tabella_albo[start]).
Solo Python, richieste lente, nessun modello linguistico.

Uso: python3 albo_openweb.py <url-albo_pretorio.php> [parola ...]
"""
import re, sys, time
from urllib.parse import quote
import requests
from bs4 import BeautifulSoup

H = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-openweb/1.0; +https://www.realizedpa.it)'}
PAROLE = ['energia', 'elettric', 'gas', 'pod', 'illuminazione', 'consip', 'bollett', 'salvaguardia', 'metano']
PAUSA = 1.0
MAX_PAGINE = 40   # 600 atti per parola: oltre è quasi sempre rumore


def base_full(url):
    m = re.match(r'(https?://[^?]+/openweb/albo/)', url)
    return (m.group(1) + 'albo_pretorio_full.php') if m else None


def cerca(url_albo, parole=None, dal='2023-01-01', al='2026-12-31'):
    base = base_full(url_albo)
    if not base:
        return [], ['link OpenWeb non riconosciuto']
    s = requests.Session()
    t = s.get(base, headers=H, timeout=30).text
    m = re.search(r"openweb_csrf\s*=\s*['\"]([0-9a-f]+)", t)
    if not m:
        return [], ['token del modulo non trovato nella pagina']
    csrf = m.group(1); visti = {}; note = []
    for p in (parole or PAROLE):
        for pag in range(MAX_PAGINE):
            q = (f'tabella_albo%5Bpage%5D=1&tabella_albo%5Bstart%5D={pag * 15}&search_albo%5BDATA_ATTO_1%5D={dal}'
                 f'&search_albo%5BDATA_ATTO_2%5D={al}&search_albo%5BOGGETTO%5D={quote(p)}&search_albo%5BTIPOATTO%5D='
                 f'&search_albo%5BNRATTO%5D=&CSRF={csrf}&submit=Cerca')
            time.sleep(PAUSA)
            try:
                r = s.get(base + '?' + q, headers=H, timeout=30)
            except Exception as e:
                note.append(f'{p} pag {pag}: {str(e)[:50]}'); break
            tab = BeautifulSoup(r.text, 'html.parser').find('table')
            righe = tab.find_all('tr')[1:] if tab else []
            nuovi = 0
            for riga in righe:
                c = [x.get_text(' ', strip=True) for x in riga.find_all(['td', 'th'])]
                if len(c) < 5:
                    continue
                k = (c[2], c[3], c[4], c[1][:60])
                if k not in visti:
                    visti[k] = {'oggetto': c[1], 'tipo_atto': c[2], 'numero': c[3], 'data': c[4]}; nuovi += 1
            if len(righe) < 15 or nuovi == 0:
                break
        else:
            note.append(f'«{p}»: raggiunto il limite di {MAX_PAGINE} pagine')
    return list(visti.values()), note


if __name__ == '__main__':
    atti, note = cerca(sys.argv[1], sys.argv[2:] or None)
    print(len(atti), 'atti', note)
    for a in atti[:15]:
        print(' ', a['data'], a['tipo_atto'], a['numero'], a['oggetto'][:90])
