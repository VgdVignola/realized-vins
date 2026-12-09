"""VinS Realized · Adattatore albo pretorio dei siti comunali WordPress con tema SmartPA (27/11/2026).
La pagina /albo-pretorio/ carica gli atti in JSON da «?proxy_albo=1»; l'archivio storico /storico-albo-pretorio/
risponde per anno con «?proxy_albo=1&anno=AAAA». Sono le stesse chiamate che fa la pagina pubblica.
Solo Python, richieste lente, nessun modello linguistico.

Uso: python3 albo_smartpa.py <dominio o url del sito> [anno ...]
"""
import re, sys, time, datetime
import requests

H = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-smartpa/1.0; +https://www.realizedpa.it)'}
PAUSA = 1.0


def dominio(x):
    x = re.sub(r'^https?://', '', (x or '').strip())
    return x.split('/')[0]


def _json(u):
    time.sleep(PAUSA)
    r = requests.get(u, headers=H, timeout=90)
    if r.status_code != 200 or not r.text.lstrip().startswith('['):
        return None
    return r.json()


def sonda(sito):
    """True se il sito espone l'albo SmartPA"""
    d = dominio(sito)
    if not d:
        return False
    for host in (d, d[4:] if d.startswith('www.') else 'www.' + d):
        try:
            if _json(f'https://{host}/albo-pretorio/?proxy_albo=1') is not None:
                return host
        except Exception:
            pass
    return False


def atti(host, anni=None):
    anni = anni or list(range(2023, datetime.date.today().year + 1))
    visti, note = {}, []
    fonti = [(f'https://{host}/albo-pretorio/?proxy_albo=1', None)] + [(f'https://{host}/storico-albo-pretorio/?proxy_albo=1&anno={a}', a) for a in anni]
    for u, a in fonti:
        try:
            d = _json(u)
        except Exception as e:
            note.append(f'{a or "corrente"}: {str(e)[:50]}'); continue
        if d is None:
            note.append(f'{a or "corrente"}: nessuna risposta JSON'); continue
        for x in d:
            k = x.get('id') or (x.get('anno'), x.get('progressivo'), (x.get('oggetto') or '')[:60])
            if k not in visti:
                visti[k] = {'oggetto': x.get('oggetto') or '', 'tipo_atto': x.get('tipo') or '', 'numero': str(x.get('numero') or ''),
                            'data': (x.get('data') or x.get('dataPubblicazione') or '')[:10], 'anno': x.get('anno'),
                            'ufficio': x.get('provenienza') or '', 'url_elenco': u}
    return list(visti.values()), note


if __name__ == '__main__':
    h = sonda(sys.argv[1])
    print('SmartPA:', h)
    if h:
        L, note = atti(h, [int(a) for a in sys.argv[2:]] or None)
        print(len(L), 'atti', note)
        en = [x for x in L if 'energia' in x['oggetto'].lower()]
        for x in en[:8]:
            print(' ', x['data'], x['tipo_atto'][:20], x['oggetto'][:90])
