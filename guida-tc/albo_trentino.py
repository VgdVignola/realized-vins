"""Adattatore per Albo Telematico del Trentino (www.albotelematico.tn.it)."""
import re
import urllib.parse
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; VinSRealized/1.0)'}


def cerca(nome_comune):
    righe = []
    q = urllib.parse.quote(nome_comune)
    url = f'https://www.albotelematico.tn.it/bacheca/{q.lower().replace("%20", "-")}'
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode('utf-8', errors='replace')
            for m in re.finditer(r'<(?:tr|li|div class="[^"]*atto[^"]*")[^>]*>(.*?)</(?:tr|li|div)>', html, re.S | re.I):
                txt = re.sub(r'<[^>]+>', ' ', m.group(1))
                txt = re.sub(r'\s+', ' ', txt).strip()
                if 20 <= len(txt) <= 600:
                    dt_m = re.search(r'\b(\d{2}/\d{2}/20\d{2})\b', txt)
                    dt = dt_m.group(1) if dt_m else ''
                    righe.append({
                        'anno': int(dt[-4:]) if dt else None,
                        'numero': '',
                        'data': dt,
                        'oggetto': txt,
                        'ufficio': '',
                        'url_elenco': url,
                    })
        if righe:
            return righe, f'trentino:{len(righe)}'
    except Exception:
        pass
    return [], 'trentino_nessun_risultato'
