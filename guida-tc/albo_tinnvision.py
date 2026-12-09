"""VinS Realized · Adattatore per l'albo pretorio Tinnvision (27/11/2026).
Pagina HTML con tabella di pubblicazioni (no export CSV come Halley, ma tabella pulita e leggibile).
Zero crediti Claude: solo richieste HTTP e lettura HTML con BeautifulSoup.

Uso:
  python3 albo_tinnvision.py elenco <url-con-?ente=CODICEFISCALE> [parola chiave...]
"""
import re, sys
import requests
from bs4 import BeautifulSoup

AGENTE = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-tinnvision/1.0; +https://www.realizedpa.it)'}
TIMEOUT = 15
PAROLE_ENERGIA = ('energia elettrica', 'energia', 'gas', 'metano', 'pubblica illuminazione', 'illuminazione',
                   'consip', 'mepa', 'fornitura')


def elenco_pubblicazioni(url, parole=None):
    """Legge la tabella di pubblicazioni e filtra per parola chiave nell'oggetto.
    Restituisce righe: {'pubblicazione', 'provenienza', 'tipologia', 'oggetto', 'num_reg_gen', 'periodo'}."""
    parole = [p.lower() for p in (parole or PAROLE_ENERGIA)]
    r = requests.get(url, headers=AGENTE, timeout=TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, 'html.parser')

    migliore = None
    for t in soup.find_all('table'):
        righe = t.find_all('tr')
        if len(righe) < 2:
            continue
        intestazione = [c.get_text(strip=True).lower() for c in righe[0].find_all(['td', 'th'])]
        if any('oggetto' in h for h in intestazione):  # più specifico di 'pubblicazione', che compare anche in righe modello/placeholder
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

    i_pub = idx('pubblicazione'); i_prov = idx('provenienza'); i_tipo = idx('tipologia')
    i_ogg = idx('oggetto'); i_num = idx('reg. gen', 'reg gen', 'num. reg. gen'); i_per = idx('periodo')

    out = []
    for riga in corpo:
        celle = [c.get_text(strip=True) for c in riga.find_all(['td', 'th'])]
        if not celle:
            continue
        oggetto = celle[i_ogg] if i_ogg is not None and i_ogg < len(celle) else ' '.join(celle)
        if parole and not any(p in oggetto.lower() for p in parole):
            continue
        out.append({
            'pubblicazione': celle[i_pub] if i_pub is not None and i_pub < len(celle) else '',
            'provenienza': celle[i_prov] if i_prov is not None and i_prov < len(celle) else '',
            'tipologia': celle[i_tipo] if i_tipo is not None and i_tipo < len(celle) else '',
            'oggetto': oggetto,
            'num_reg_gen': celle[i_num] if i_num is not None and i_num < len(celle) else '',
            'periodo': celle[i_per] if i_per is not None and i_per < len(celle) else '',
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
        print(f"  {r['pubblicazione']} · {r['provenienza'][:35]} · {r['oggetto'][:90]}")
