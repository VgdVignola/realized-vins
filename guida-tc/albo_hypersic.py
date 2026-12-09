"""Adattatore generico per albi pretori HyperSIC."""
import re
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; VinSRealized/1.0)'}


def _get(url, timeout=8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def cerca(base_url):
    if not base_url:
        return [], 'url_mancante'
    base = base_url.rstrip('/')
    if not base.startswith('http'):
        base = 'https://' + base
    righe = []
    for path in ('/AlboPretorio/AlboPretorio.aspx', '/albo-pretorio', ''):
        try:
            html = _get(base + path)
            for m in re.finditer(r'<tr[^>]*>(.*?)</tr>', html, re.S | re.I):
                cols = [re.sub(r'<[^>]+>', ' ', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', m.group(1), re.S | re.I)]
                cols = [re.sub(r'\s+', ' ', c) for c in cols if c]
                if len(cols) >= 2:
                    ogg = max(cols, key=len)
                    if len(ogg) > 15:
                        dt_m = re.search(r'\b(\d{2}/\d{2}/20\d{2})\b', ' '.join(cols))
                        dt = dt_m.group(1) if dt_m else ''
                        righe.append({
                            'anno': int(dt[-4:]) if dt else None,
                            'numero': cols[0][:20],
                            'data': dt,
                            'oggetto': ogg,
                            'ufficio': '',
                            'url_elenco': base + path,
                        })
            if righe:
                return righe, f'hypersic:{len(righe)}'
        except Exception:
            pass
    return [], 'hypersic_nessun_risultato'
