"""VinS Realized · Adattatore albo pretorio jcityGov (trasparenza-valutazione-merito.it) (27/11/2026).
Il dettaglio dei singoli atti è bloccato, ma la pagina pubblicazioni (papca-sa) ha una ricerca per oggetto e
l'«Esporta in OpenFormat» dà un CSV con oggetto, dirigente, spesa prevista, contenuto e data dell'atto.
Usiamo solo queste funzioni pubbliche del sito. Richieste lente, nessun modello linguistico.

Uso: python3 albo_jcitygov.py <sottodominio o url> [parola ...]
"""
import csv, io, re, sys, time
import requests
from bs4 import BeautifulSoup

H = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-jcitygov/1.0; +https://www.realizedpa.it)'}
PAROLE = ['energia', 'elettric', 'gas', 'pod', 'illuminazione', 'consip', 'bollett', 'metano']
PAUSA = 1.2
P = '_jcitygovalbopubblicazioni_WAR_jcitygovalbiportlet_'


def host(x):
    m = re.search(r'([a-z0-9\-]+\.trasparenza-valutazione-merito\.it)', x)
    return m.group(1) if m else None


def _pagina_ricerca(s, h, link_extra=()):
    prove = [f'https://{h}/web/trasparenza/papca-sa', f'https://{h}/web/trasparenza/papca-ap', f'https://{h}/web/trasparenza/albo-pretorio']
    prove += [l for l in link_extra if '/papca/' in l]
    for u in prove:
        try:
            time.sleep(PAUSA)
            r = s.get(u, headers=H, timeout=30)
        except Exception:
            continue
        if r.status_code != 200:
            continue
        sp = BeautifulSoup(r.text, 'html.parser')
        for f in sp.find_all('form'):
            if f.find('input', attrs={'name': P + 'oggetto'}):
                return f
    return None


def cerca(sito_o_link, parole=None, link_extra=()):
    h = host(sito_o_link)
    if not h:
        return [], ['indirizzo jcityGov non riconosciuto']
    s = requests.Session()
    form = _pagina_ricerca(s, h, link_extra)
    if not form:
        return [], ['pagina di ricerca pubblicazioni non trovata']
    base = {i.get('name'): (i.get('value') or '') for i in form.find_all(['input', 'select']) if i.get('name')}
    visti, note = {}, []
    for p in (parole or PAROLE):
        data = dict(base); data[P + 'oggetto'] = p
        try:
            time.sleep(PAUSA)
            sp = BeautifulSoup(s.post(form['action'], data=data, headers=H, timeout=40).text, 'html.parser')
            href = next((a['href'] for a in sp.find_all('a', href=True) if 'Esporta' in a.get_text()), None)
            if not href:
                continue
            time.sleep(PAUSA)
            t = s.get(href, headers=H, timeout=90).content.decode('utf-8-sig', 'ignore')
        except Exception as e:
            note.append(f'«{p}»: {str(e)[:60]}'); continue
        righe = list(csv.reader(io.StringIO(t), delimiter=(';' if t[:300].count(';') > t[:300].count(',') else ',')))
        if len(righe) < 2:
            continue
        hd = righe[0]; ix = {n: i for i, n in enumerate(hd)}
        g = lambda r, n: r[ix[n]].strip() if n in ix and ix[n] < len(r) else ''
        for r in righe[1:]:
            k = (g(r, 'Anno registrazione'), g(r, 'Numero registrazione'), g(r, 'Oggetto')[:60])
            if k in visti:
                continue
            visti[k] = {'oggetto': g(r, 'Oggetto'), 'anno': g(r, 'Anno registrazione') or g(r, 'Anno'),
                        'numero': g(r, 'Numero registrazione') or g(r, 'Numero'), 'data': g(r, 'Data atto') or g(r, 'Data documento'),
                        'tipo_atto': g(r, 'Titolo categoria') or g(r, 'Classifica descrizione'), 'dirigente': g(r, 'Dirigente descrizione'),
                        'ufficio': g(r, 'Proponente descrizione'), 'spesa': g(r, 'Spesa prevista'), 'contenuto': g(r, 'Contenuto')[:500]}
    return list(visti.values()), note


if __name__ == '__main__':
    atti, note = cerca(sys.argv[1], sys.argv[2:] or None)
    print(len(atti), 'atti', note)
    for a in atti[:10]:
        print(' ', a['data'], a['dirigente'][:25], a['spesa'], a['oggetto'][:80])
