"""VinS Realized · Adattatore per l'albo pretorio VenereWeb/SaturnWeb (Siscom) (27/11/2026).
Pagina HTML con tabella di pubblicazioni (N° Albo, Periodo, Atto, Richiedenti). Zero crediti Claude: solo
richieste HTTP e lettura HTML con BeautifulSoup. Le pagine di questo fornitore sono spesso lente: timeout alto.

Uso:
  python3 albo_veneres.py elenco <url-pubblicazioni> [parola chiave...]
"""
import re, sys
import requests
from bs4 import BeautifulSoup

AGENTE = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-veneres/1.0; +https://www.realizedpa.it)'}
TIMEOUT = 25  # questo fornitore risponde spesso lentamente: non abbassare
PAROLE_ENERGIA = ('energia elettrica', 'energia', 'gas', 'metano', 'pubblica illuminazione', 'illuminazione',
                   'consip', 'mepa', 'fornitura')


def url_pubblicazioni_da(link_qualunque):
    """da un link trovato sul sito del Comune (Home.aspx?Ce=X, venereweb/default.asp?codente=X, ecc.)
    ricava l'URL della pagina Pubblicazioni di SaturnWeb, che è quella scriptabile."""
    m = re.search(r'[?&](?:ce|codente)=([a-z0-9]+)', link_qualunque, re.I)
    if not m:
        return None
    return f'https://www.servizipubblicaamministrazione.it/servizi/saturnweb/Pubblicazioni.aspx?RicCro=1&CE={m.group(1)}'


def elenco_pubblicazioni(url, parole=None):
    """Legge la tabella 'N° Albo / Periodo / Atto / Richiedenti' e filtra per parola chiave nell'Atto.
    Restituisce righe: {'numero_albo', 'periodo', 'atto', 'richiedenti'}."""
    parole = [p.lower() for p in (parole or PAROLE_ENERGIA)]
    import ritmo_siti as RS, urllib.parse as UP   # v2.1.0: pausa tra le richieste e stop di 1 ora dopo un 403
    host = UP.urlparse(url).netloc.lower(); RS.aspetta(host)
    r = requests.get(url, headers=AGENTE, timeout=TIMEOUT)
    if r.status_code == 403: RS.segna_403(host)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, 'html.parser')

    migliore = None
    for t in soup.find_all('table'):
        righe = t.find_all('tr')
        if len(righe) < 2:
            continue
        intestazione = [c.get_text(strip=True).lower() for c in righe[0].find_all(['td', 'th'])]
        if any('atto' in h for h in intestazione) and any('albo' in h for h in intestazione):
            migliore = (intestazione, righe[1:])
            break
    if not migliore:
        return []
    intestazione, corpo = migliore

    def idx(*candidati):
        for i, h in enumerate(intestazione):
            if any(c in h for c in candidati):
                return i
        return None

    i_num = idx('albo'); i_per = idx('periodo'); i_atto = idx('atto'); i_rich = idx('richiedent')

    out = []
    for riga in corpo:
        celle = [c.get_text(strip=True) for c in riga.find_all(['td', 'th'])]
        if not celle:
            continue
        atto = celle[i_atto] if i_atto is not None and i_atto < len(celle) else ' '.join(celle)
        if parole and not any(p in atto.lower() for p in parole):
            continue
        out.append({
            'numero_albo': celle[i_num] if i_num is not None and i_num < len(celle) else '',
            'periodo': celle[i_per] if i_per is not None and i_per < len(celle) else '',
            'atto': atto,
            'richiedenti': celle[i_rich] if i_rich is not None and i_rich < len(celle) else '',
            'fonte_url': url,
        })
    return out


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] != 'elenco':
        print(__doc__); sys.exit(1)
    url = sys.argv[2]
    parole = sys.argv[3:] or None
    righe = elenco_pubblicazioni(url, parole)
    print(f'{len(righe)} pubblicazioni trovate' + (f' (parole: {parole})' if parole else ''))
    for r in righe:
        print(f"  {r['numero_albo']} · {r['richiedenti'][:35]} · {r['atto'][:90]}")
