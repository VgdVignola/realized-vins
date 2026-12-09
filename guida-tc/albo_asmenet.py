"""VinS Realized · Adattatore albo pretorio ASMENET (albo<comune>.asmenet.it) (08/12/2026).
La pagina cercaArchivio.php?arch=ok accetta in POST: tipo (0 = tutti), testo, dal, al (gg/mm/aaaa) e restituisce
una tabella con N. reg, N. atto, ente, oggetto, inizio e fine pubblicazione, e il link al dettaglio allegati.php?id_doc=…
È la stessa ricerca del modulo pubblico del sito. Solo Python, richieste lente, nessun modello linguistico.

Uso: python3 albo_asmenet.py <url albo asmenet> [parola ...]
"""
import re, sys, time, datetime, html as H
import requests

UA = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-asmenet/1.0; +https://www.realizedpa.it)'}
PAROLE = ['energia', 'elettric', 'gas', 'pod', 'illuminazione', 'consip', 'bollett', 'salvaguardia', 'metano', 'fornitura']
PAUSA = 1.0


def base(url):
    m = re.match(r'(https?://[a-z0-9\-]+\.asmenet\.it)', url or '', re.I)
    return m.group(1) if m else None


def trova(links, nome=''):
    """indirizzo dell'albo ASMENET (alboXXX.asmenet.it) dai link del sito o dal nome del Comune; None se non esiste"""
    import unicodedata
    cand = []
    for l in links or []:
        m = re.match(r'https?://(?:www\.)?([a-z0-9\-]+)\.asmenet\.it', l or '', re.I)
        if m:
            h = m.group(1).lower(); cand.append(h)
            cand.append('albo' + re.sub(r'^(trasparente|rifiuti|albo|www)', '', h))
    if nome:
        n = ''.join(c for c in unicodedata.normalize('NFD', nome.lower()) if unicodedata.category(c) != 'Mn')
        cand.append('albo' + re.sub(r'[^a-z0-9]', '', n))
    for h in dict.fromkeys(c for c in cand if c.startswith('albo')):
        for sch in ('http', 'https'):
            u = f'{sch}://{h}.asmenet.it'
            try:
                r = requests.get(u + '/cercaArchivio.php', headers=UA, timeout=20)
                if r.status_code == 200 and 'cercaArchivio' in r.text: return u
            except Exception: pass
    return None


def _pulisci(x):
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()


def cerca(url, parole=None, dal='01/01/2023', al=None):
    b = base(url)
    if not b: return [], ['indirizzo asmenet non riconosciuto']
    al = al or datetime.date.today().strftime('%d/%m/%Y')
    s = requests.Session(); s.headers.update(UA); visti, note = {}, []
    for http in (b, b.replace('http://', 'https://') if b.startswith('http://') else b.replace('https://', 'http://')):
        try: s.get(http + '/', timeout=30); b = http; break
        except Exception: continue
    for p in (parole or PAROLE):
        time.sleep(PAUSA)
        try:
            r = s.post(b + '/cercaArchivio.php?arch=ok&sez=', data={'tipo': '0', 'testo': p, 'dal': dal, 'al': al, 'cerca': 'Cerca'}, timeout=60)
        except Exception as e:
            note.append(f'«{p}»: {str(e)[:50]}'); continue
        try: t = r.content.decode('utf-8')
        except UnicodeDecodeError: t = r.content.decode('latin-1', 'ignore')
        for riga in re.findall(r'(?s)<tr[^>]*>(.*?)</tr>', t):
            c = [_pulisci(x) for x in re.findall(r'(?s)<td[^>]*>(.*?)</td>', riga)]
            link = re.search(r'href\s*=\s*"(allegati\.php\?[^"]+)"', riga)
            if len(c) < 6 or not link or not re.match(r'\d{1,2}/\d{1,2}/\d{4}', c[4]): continue
            k = (c[0], c[3][:80])
            if k in visti: continue
            visti[k] = {'numero_reg': c[0], 'numero': c[1] or c[0], 'tipo_atto': c[2] if not c[2].lower().startswith('comune') else '',
                        'oggetto': c[3], 'data': c[4], 'fine': c[5], 'url': b + '/' + H.unescape(link.group(1))}
    return list(visti.values()), note


if __name__ == '__main__':
    atti, note = cerca(sys.argv[1], sys.argv[2:] or None)
    print(len(atti), 'atti', note)
    for a in atti[:15]: print(' ', a['data'], a['numero'], a['oggetto'][:90], a['url'][-50:])
