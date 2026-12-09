"""Adattatore generico per albi pretori basati su WordPress (REST API / pagine albo)."""
import json
import re
import urllib.parse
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
    # 1. Tentativo via WP REST API (posts/albo)
    for ep in ('/wp-json/wp/v2/posts?per_page=50&search=energia',
               '/wp-json/wp/v2/posts?per_page=50&search=elettrica',
               '/wp-json/wp/v2/albo?per_page=50'):
        try:
            data = json.loads(_get(base + ep))
            if isinstance(data, list):
                for item in data:
                    tit = re.sub(r'<[^>]+>', ' ', (item.get('title') or {}).get('rendered', '')).strip()
                    dt = (item.get('date') or '')[:10]
                    if tit:
                        righe.append({
                            'anno': int(dt[:4]) if dt[:4].isdigit() else None,
                            'numero': str(item.get('id', '')),
                            'data': dt,
                            'oggetto': tit,
                            'ufficio': '',
                            'url_elenco': item.get('link') or base,
                        })
        except Exception:
            pass
    if righe:
        return righe, f'wp-json:{len(righe)}'
    return [], 'wp_nessun_risultato'
