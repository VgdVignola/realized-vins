"""Scraper per sezione Amministrazione Trasparente + crawler link di 1° livello dai siti comunali."""
import re
import urllib.parse
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; VinSRealized/1.0)'}
PERCORSI_AT = (
    '/amministrazione-trasparente/provvedimenti/provvedimenti-dirigenti-amministrativi',
    '/amministrazione-trasparente/provvedimenti/provvedimenti-organi-indirizzo-politico',
    '/amministrazione-trasparente/provvedimenti',
    '/amministrazione-trasparente/bandi-di-gara-e-contratti',
    '/trasparenza/provvedimenti',
)
LINK_KW = re.compile(r'albo|trasparent|provvediment|determin|deliber|bandi|atti', re.I)


def _get(url, timeout=5):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def cerca(base_url):
    if not base_url:
        return [], 'at_url_mancante'
    base = base_url.rstrip('/')
    if not base.startswith('http'):
        base = 'https://' + base
    righe = []
    visti = set()
    urls_da_leggere = [base + p for p in PERCORSI_AT]
    # Crawler 1° livello sulla homepage per trovare i link reali di Albo / Amministrazione Trasparente
    try:
        home_html = _get(base)
        for m in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', home_html, re.S | re.I):
            href, testo = m.group(1).strip(), re.sub(r'<[^>]+>', '', m.group(2)).strip()
            if href.startswith(('javascript:', 'mailto:', 'tel:', '#')):
                continue
            if LINK_KW.search(href) or LINK_KW.search(testo):
                full = urllib.parse.urljoin(base + '/', href)
                if full not in urls_da_leggere and len(urls_da_leggere) < 7:
                    urls_da_leggere.append(full)
    except Exception:
        pass

    for full_url in urls_da_leggere:
        try:
            html = _get(full_url)
            for m in re.finditer(r'<(?:tr|li|article|p)[^>]*>(.*?)</(?:tr|li|article|p)>', html, re.S | re.I):
                txt = re.sub(r'<[^>]+>', ' ', m.group(1))
                txt = re.sub(r'\s+', ' ', txt).strip()
                if 20 <= len(txt) <= 600 and txt not in visti:
                    visti.add(txt)
                    dt_m = re.search(r'\b(\d{2}[/-]\d{2}[/-]20\d{2})\b', txt)
                    dt = dt_m.group(1).replace('-', '/') if dt_m else ''
                    righe.append({
                        'anno': int(dt[-4:]) if dt else None,
                        'numero': '',
                        'data': dt,
                        'oggetto': txt,
                        'ufficio': 'Amministrazione Trasparente',
                        'url_elenco': full_url,
                    })
        except Exception:
            pass
    if righe:
        return righe, f'amm_trasparente:{len(righe)}'
    return [], 'at_nessun_risultato'
