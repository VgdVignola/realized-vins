"""Livello A delle scadenze: legge la determina collegata al CIG (pagina e allegati PDF) e cerca la durata del contratto.
v1.82.0 (07/12/2026). Cache in dati/scadenze-determine.json (per CIG). Poi rilanciare radar_scadenze.py, che usa la cache.
Si salva sempre la frase letta: senza frase non c'è livello A.
Uso: python3 determine_scadenze.py [REGIONE=Campania] [--forza]"""
import os, re, sys, json, datetime, threading
from concurrent.futures import ThreadPoolExecutor
import requests
import radar_atti as RA

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
CACHE = os.path.join(DATI, 'scadenze-determine.json')
REG = next((a for a in sys.argv[1:] if not a.startswith('--')), 'Campania'); FORZA = '--forza' in sys.argv
D = RA.D
NUM = {'sei': 6, 'dodici': 12, 'diciotto': 18, 'ventiquattro': 24, 'trentasei': 36, 'uno': 1, 'un': 1, 'due': 2, 'tre': 3, 'quattro': 4, 'cinque': 5}
CHIAVE = r'(?:contratt|fornitur|servizi|affidament|durata|periodo|decorren|somministrazion)'


def piu_mesi(d, m):
    mm = d.month - 1 + m
    return datetime.date(d.year + mm // 12, mm % 12 + 1, min(d.day, 28))


def durata(t, sott):
    """(scadenza ISO, frase) dal testo, oppure None"""
    t = re.sub(r'\s+', ' ', t or '')
    try: s0 = datetime.date.fromisoformat(sott)
    except Exception: return None
    ok = lambda d: d and s0 - datetime.timedelta(days=200) <= datetime.date.fromisoformat(d) <= piu_mesi(s0, 72)
    for m in re.finditer(r'(?:dal|da)\s+' + D + r'\s+(?:al|fino al|sino al|a tutto il)\s+' + D, t, re.I):
        fine = RA.iso(m.group(2))
        ctx = t[max(0, m.start() - 160):m.end() + 40]
        if ok(fine) and re.search(CHIAVE, ctx, re.I): return fine, ctx.strip()
    for m in re.finditer(r'(?:fino al|sino al|con scadenza (?:al|il)|scadenza del contratto[^0-9]{0,20})\s*' + D, t, re.I):
        fine = RA.iso(m.group(1)); ctx = t[max(0, m.start() - 160):m.end() + 20]
        if ok(fine) and re.search(CHIAVE, ctx, re.I): return fine, ctx.strip()
    for m in re.finditer(r'(?:durata|per (?:un periodo di|la durata di)?|periodo di)\s*(?:di\s*)?(?:n\.\s*)?(\d{1,2}|' + '|'.join(NUM) + r')\s*(?:\(\w+\)\s*)?(mesi|anni|anno|mese)', t, re.I):
        n = m.group(1).lower(); n = int(n) if n.isdigit() else NUM[n]
        mesi = n * 12 if m.group(2).lower().startswith('ann') else n
        ctx = t[max(0, m.start() - 160):m.end() + 40]
        if 1 <= mesi <= 72 and re.search(CHIAVE, ctx, re.I): return piu_mesi(s0, mesi).isoformat(), ctx.strip()
    return None


def leggi(v):
    a = v['atto']; s = requests.Session(); s.headers.update(RA.UA)
    x = {'id': 'cig:' + v['cig'], 'link': a.get('elenco') or '', 'titolo': a.get('oggetto') or '', 'pubblicato': a.get('data') or ''}
    oggi = datetime.date.today().isoformat()
    try: u = RA.atto(x) or x['link']
    except Exception: u = x['link']
    testi = [('oggetto della determina', a.get('oggetto') or '')]
    try:
        r = s.get(u, timeout=40); t = r.text
        if u != x['link'] and '/csv' not in u: testi.append(('pagina dell\'atto', re.sub(r'\s+', ' ', RA.H.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style).*?</\1>', ' ', t))))))
        for al in RA.allegati_link(u, t):
            try: testi.append(('allegato PDF', RA._pdf_testo(s.get(al, timeout=60).content)))
            except Exception: pass
    except Exception:
        return {'esito': 'non raggiungibile', 'atto': u, 'quando': oggi}
    for fonte, t in testi:
        b = durata(t, v['dataSottoscrizione'])
        if b: return {'esito': 'durata trovata', 'scadenza': b[0], 'frase': b[1][:350], 'fonte': fonte, 'atto': u, 'quando': oggi}
    return {'esito': 'durata non trovata', 'letti': len(testi), 'atto': u, 'quando': oggi}


if __name__ == '__main__':
    try: C = json.load(open(CACHE))
    except Exception: C = {}
    V = [v for v in json.load(open(os.path.join(DATI, 'radar-scadenze.json')))['voci']
         if v['regione'] == REG and v['categoria'] in ('elettrica', 'gas') and v.get('atto') and (FORZA or v['cig'] not in C)]
    print(len(V), 'determine da leggere in', REG, flush=True)
    L = threading.Lock(); n = [0]

    def uno(v):
        r = leggi(v)
        with L:
            C[v['cig']] = r; n[0] += 1
            if n[0] % 25 == 0:
                json.dump(C, open(CACHE, 'w'), ensure_ascii=False); print(n[0], 'letti', flush=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(uno, V))
    json.dump(C, open(CACHE, 'w'), ensure_ascii=False)
    import collections
    print('FINE', collections.Counter(r['esito'] for r in C.values()))
