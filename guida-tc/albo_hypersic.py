"""Adattatore generico per albi pretori HyperSIC."""
import re
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-hypersic/1.0; +https://www.realizedpa.it)'}


def _get(url, timeout=8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def url_consultazione(link):
    """v2.18.0: da un link qualunque del portale (…hypersicapp.net/cms<comune>/…) alla pagina «Documenti all'albo»"""
    m = re.match(r'(https?://[^/]*hypersicapp\.net/cms[^/]+)/', link or '', re.I)
    return m.group(1) + '/portale/albopretorio/albopretorioconsultazione.aspx?P=400' if m else None


def in_corso(link, timeout=30):
    """v2.18.0: pubblicazioni in corso (prima pagina, le più recenti). Colonne: n. registro, data atto, n. atto, oggetto, categoria,
    ufficio, inizio e fine pubblicazione. Restituisce (righe, nota); nota inizia con «403» se il sito ci rifiuta."""
    import html as H
    import urllib.error
    url = url_consultazione(link)
    if not url: return [], 'link Hypersic senza /cms<comune>/'
    try: t = _get(url, timeout)
    except urllib.error.HTTPError as e: return [], f'{e.code} {url}'
    i = t.find('Numero registro')
    righe = []
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t[i:] if i >= 0 else '', re.S | re.I):
        c = [H.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x))).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S | re.I)]
        if len(c) < 9 or not re.match(r'\d{2}/\d{2}/\d{4}$', c[2] or ''): continue
        righe.append({'anno': int(c[2][-4:]), 'numero': c[3] or c[1], 'data': c[2], 'oggetto': c[5], 'ufficio': c[7] or c[6], 'responsabile': '',
                      'url_elenco': url, 'categoria': c[6], 'pubblicato_dal': c[8], 'pubblicato_al': c[9] if len(c) > 9 else ''})
    return righe, f'hypersic in corso:{len(righe)}'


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
