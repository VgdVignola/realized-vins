"""Adattatore per il Portale Unico Regionale Friuli-Venezia Giulia (albopretorio.regione.fvg.it)."""
import json
import re
import urllib.parse
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; VinSRealized/1.0)'}


def _slug(nome):
    return re.sub(r'[^a-z0-9]', '', nome.lower())


def cerca(nome_comune):
    slug = _slug(nome_comune)
    righe = []
    # Endpoint Open Data / API portale regionale FVG
    urls = [
        f'https://albopretorio.regione.fvg.it/api/atto/ricerca?ente={urllib.parse.quote(slug)}',
        f'https://backoffice8-comuni.regione.fvg.it/api/atto/ricerca?ente={urllib.parse.quote(slug)}',
    ]
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read().decode('utf-8', errors='replace'))
                items = data if isinstance(data, list) else (data.get('atti') or data.get('content') or data.get('items') or [])
                for a in items:
                    ogg = a.get('oggetto') or a.get('titolo') or ''
                    dt = (a.get('dataPubblicazione') or a.get('data') or '')[:10]
                    if ogg:
                        righe.append({
                            'anno': int(dt[:4]) if dt[:4].isdigit() else None,
                            'numero': str(a.get('numero') or a.get('id') or ''),
                            'data': dt,
                            'oggetto': ogg,
                            'ufficio': a.get('ufficio') or '',
                            'url_elenco': f'https://albopretorio.regione.fvg.it/ap/{slug}',
                        })
                if righe:
                    return righe, f'fvg:{len(righe)}'
        except Exception:
            pass
    return [], 'fvg_nessun_risultato'
