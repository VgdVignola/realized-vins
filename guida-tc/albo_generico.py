"""Adattatore generico/fallback per egov-hbl, asmenet, apkappa, studiok e siti con piattaforma non rilevata."""
import re
import urllib.parse
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; VinSRealized/1.0)'}
PERCORSI_ALBO = ('/albo-pretorio', '/albo', '/albopretorio', '/trasparenza', '/pubblicazioni', '')


def _get(url, timeout=8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def cerca(base_url, piatt=''):
    if not base_url:
        return [], 'url_mancante'
    base = base_url.rstrip('/')
    if not base.startswith('http'):
        base = 'https://' + base
    righe = []
    for path in PERCORSI_ALBO:
        try:
            html = _get(base + path)
            # Cerca righe di tabella o liste/articoli
            for m in re.finditer(r'<(?:tr|li|article)[^>]*>(.*?)</(?:tr|li|article)>', html, re.S | re.I):
                txt = re.sub(r'<[^>]+>', ' ', m.group(1))
                txt = re.sub(r'\s+', ' ', txt).strip()
                if 20 <= len(txt) <= 600:
                    dt_m = re.search(r'\b(\d{2}[/-]\d{2}[/-]20\d{2})\b', txt)
                    dt = dt_m.group(1).replace('-', '/') if dt_m else ''
                    righe.append({
                        'anno': int(dt[-4:]) if dt else None,
                        'numero': '',
                        'data': dt,
                        'oggetto': txt,
                        'ufficio': '',
                        'url_elenco': base + path,
                    })
            if righe:
                return righe, f'{piatt or "generico"}:{len(righe)}'
        except Exception:
            pass
    return [], f'{piatt or "generico"}_nessun_risultato'
