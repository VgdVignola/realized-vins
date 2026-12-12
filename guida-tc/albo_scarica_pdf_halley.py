"""VinS Realized · Scarica i PDF di determine e delibere pertinenti all'energia dall'albo Halley dei Comuni di una provincia
e li archivia nel fascicolo iCloud del Comune (02_Energia/albo-pretorio/atti-pdf/AAAA/). Si aggiunge, non si sostituisce.
Solo regole Python, nessun modello di linguaggio. Si ferma se lo spazio libero sul disco scende sotto SOGLIA_GB.
Uso: python3 albo_scarica_pdf_halley.py AV [anno_da] [IPA ...]"""
import os, re, sys, json, time, shutil, datetime, hashlib, urllib.parse
import requests

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized') + '/comuni')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
PAROLE = ('energia elettrica', 'energia', 'gas', 'metano', 'illuminazione', 'consip', 'luce', 'utenze', 'enel', 'edison', 'hera', 'a2a', 'plenitude', 'engie')
TIPI = ('determine', 'delibere')
SOGLIA_GB = float(os.environ.get('SOGLIA_GB', '5'))
PAUSA = 0.6
STATO = os.path.join(DATI, 'albo-pdf-stato.json')
PAGINE_MAX = 60


def libero_gb():
    return shutil.disk_usage(os.path.expanduser('~')).free / 1e9


def base_comune(ipa):
    """ricava https://www.halleyweb.com/cNNNNNN o https://<dom> dalla url_elenco già salvata negli atti del Comune."""
    for cart in ('atti-albo', 'atti-energia'):
        p = os.path.join(DATI, cart, ipa + '.json')
        if not os.path.exists(p): continue
        try: d = json.load(open(p))
        except Exception: continue
        for a in d.get('atti', []):
            m = re.match(r'(https?://[^?]*?)/zf/index\.php/atti-amministrativi/', a.get('url_elenco') or '')
            if m: return m.group(1)
    return None


def cartella(c, anno):
    d = os.path.join(ICLOUD, c.get('regione') or 'Campania', c.get('nomeProvincia') or 'Avellino', c['nome'], '02_Energia', 'albo-pretorio', 'atti-pdf', str(anno))
    os.makedirs(d, exist_ok=True); return d


def pulisci(s, n=60):
    return re.sub(r'[^A-Za-z0-9._-]+', '_', s).strip('_')[:n]


def righe(html):
    out = []
    for m in re.finditer(r"<tr data-href='([^']+)'.*?</tr>", html, re.S):
        blocco = m.group(0)
        celle = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', blocco, re.S)]
        ogg = re.findall(r"truncate-ellipsis'><span>(.*?)</span>", blocco, re.S)
        out.append({'href': m.group(1), 'celle': celle[:5], 'oggetto': re.sub(r'<[^>]+>', '', ogg[0]).strip() if ogg else ''})
    return out


def cerca(s, base, tipo, anno, parola):
    """tutte le righe dell'elenco filtrato per parola (ricerca nell'oggetto), con paginazione."""
    url = f'{base}/zf/index.php/atti-amministrativi/{tipo}/index/anno/{anno}'
    r = s.post(url, data={'oggetto': parola, 'ricerca': '1'}, timeout=40)
    if r.status_code != 200: return []
    tot = righe(r.text); n = 1
    while n < PAGINE_MAX:
        n += 1; time.sleep(PAUSA)
        r = s.get(f'{url}/table-determine-public-page/{n}' if tipo == 'determine' else f'{url}/table-delibere-public-page/{n}', timeout=40)
        rr = righe(r.text) if r.status_code == 200 else []
        if not rr or rr[0]['href'] in {x['href'] for x in tot}: break
        tot += rr
    return tot


def allegati(s, base, href):
    r = s.get(urllib.parse.urljoin(base + '/zf/', href), timeout=40)
    if r.status_code != 200: return []
    out = []
    for h in re.findall(r'href=["\']([^"\']*attachment\.php[^"\']*)["\']', r.text):
        out.append(urllib.parse.urljoin(base + '/zf/', h.replace('&amp;', '&')))
    return list(dict.fromkeys(out))


def main():
    prov = (sys.argv[1] if len(sys.argv) > 1 else 'AV').upper()
    anno_da = int(sys.argv[2]) if len(sys.argv) > 2 else 2025
    solo = set(a.lower() for a in sys.argv[3:])
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    P = [c for c in json.load(open(os.path.join(DATI, 'albo-piattaforme.json'))) if c.get('provincia') == prov and c.get('piattaforma') == 'halley']
    st = json.load(open(STATO)) if os.path.exists(STATO) else {}
    st.setdefault(prov, {})
    for c in P:
        ipa = c['ipa']
        if solo and ipa.lower() not in solo: continue
        if st[prov].get(ipa, {}).get('stato') == 'completato': continue
        base = base_comune(ipa)
        if not base:
            st[prov][ipa] = {'stato': 'senza-base', 'nome': c['nome']}; continue
        cc = dict(R.get(ipa, {})); cc['nome'] = cc.get('nome') or c['nome']
        s = requests.Session(); s.headers.update(UA)
        n_pdf = 0; byte = 0; indice = []; errori = 0
        try:
            for anno in range(anno_da, datetime.date.today().year + 1):
                visti = {}
                for tipo in TIPI:
                    for par in PAROLE[:6]:
                        for r in cerca(s, base, tipo, anno, par):
                            visti.setdefault((tipo, r['href']), r)
                        time.sleep(PAUSA)
                for (tipo, href), r in visti.items():
                    if libero_gb() < SOGLIA_GB:
                        st[prov][ipa] = {'stato': 'fermato-spazio', 'nome': c['nome'], 'pdf': n_pdf}; json.dump(st, open(STATO, 'w'), ensure_ascii=False, indent=1)
                        print('STOP: spazio libero sotto', SOGLIA_GB, 'GB', flush=True); return
                    time.sleep(PAUSA)
                    try: links = allegati(s, base, href)
                    except Exception: errori += 1; continue
                    d = cartella(cc, anno); num = pulisci('_'.join(r['celle'][1:3]) or hashlib.md5(href.encode()).hexdigest()[:8], 30)
                    voce = {'tipo': tipo, 'anno': anno, 'celle': r['celle'], 'oggetto': r['oggetto'], 'pagina': urllib.parse.urljoin(base + '/zf/', href), 'file': []}
                    for i, l in enumerate(links):
                        nome = f'{tipo}_{num}_{i + 1}.pdf'; dest = os.path.join(d, nome)
                        if os.path.exists(dest) and os.path.getsize(dest) > 200:
                            voce['file'].append(nome); continue
                        try:
                            rr = s.get(l, timeout=90)
                            if rr.status_code == 200 and len(rr.content) > 200:
                                open(dest, 'wb').write(rr.content); n_pdf += 1; byte += len(rr.content); voce['file'].append(nome)
                        except Exception: errori += 1
                        time.sleep(PAUSA)
                    indice.append(voce)
                if indice:
                    json.dump(indice, open(os.path.join(cartella(cc, anno), '_indice.json'), 'w'), ensure_ascii=False, indent=1)
            st[prov][ipa] = {'stato': 'completato', 'nome': c['nome'], 'atti': len(indice), 'pdf': n_pdf, 'mb': round(byte / 1e6, 1), 'errori': errori}
        except Exception as e:
            st[prov][ipa] = {'stato': 'errore', 'nome': c['nome'], 'msg': str(e)[:150], 'pdf': n_pdf}
        json.dump(st, open(STATO, 'w'), ensure_ascii=False, indent=1)
        print(c['nome'], st[prov][ipa], flush=True)


if __name__ == '__main__':
    main()
