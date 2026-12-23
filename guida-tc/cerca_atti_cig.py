"""VinS Realized · Cerca gli ATTI che citano il CIG per le righe delle scadenze senza determina in archivio (v1.97.0, 08/12/2026).
Regola di Vincenzo: niente ricerca su Google; per ogni riga il link all'atto usato. Se ci sono più link, una colonna per tipo.
Tipi di link:  albo (atto dell'albo pretorio) · trasparenza (Amministrazione trasparente / bandi e contratti) ·
               pdf (documento allegato che cita il CIG) · sito (altra pagina del sito del Comune che cita il CIG)
Ordine di ricerca per Comune: 1) archivio locale degli atti (senza rete)  2) pagine «bandi di gara e contratti» e
«provvedimenti» dell'Amministrazione trasparente  3) ricerca interna del sito (?s=CIG, /ricerca?q=, /search?q=).
Un link si salva SOLO se la pagina contiene davvero il CIG. I dati si AGGIUNGONO: dati/atti-cig.json (per CIG).
Tempi: per ogni giro salva inizio, fine, durata, secondi per Comune e scrive il report in studi/report-giri/.
Uso: python3 cerca_atti_cig.py [--tutti] [--regione Campania] [--max N] [--forza]
     (predefinito: solo righe arancio «entro 6 mesi»; --forza ricerca anche i CIG già cercati)"""
import os, sys, json, re, glob, time, datetime, threading, html
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, quote
import requests, urllib3
urllib3.disable_warnings()

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'atti-cig.json'); REP = os.path.join(QUI, '..', 'studi', 'report-giri')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
PERCORSI = ('/amministrazione-trasparente/bandi-di-gara-e-contratti', '/amministrazione-trasparente/provvedimenti/provvedimenti-dirigenti-amministrativi',
            '/amministrazione-trasparente/provvedimenti', '/trasparenza/bandi-di-gara-e-contratti')
RICERCHE = ('/?s={q}', '/ricerca?q={q}', '/search?q={q}', '/it/search?search_api_fulltext={q}')
TIPI = ('albo', 'trasparenza', 'pdf', 'sito')
L = threading.Lock(); args = sys.argv[1:]


def val(f, d=None): return args[args.index(f) + 1] if f in args and args.index(f) + 1 < len(args) else d


def get(url):
    try:
        r = requests.get(url, headers=UA, timeout=8, verify=False, allow_redirects=True)
        if r.status_code == 200 and 'html' in r.headers.get('content-type', 'html'): return r.url, r.text[:3_000_000]
    except Exception: pass
    return None, ''


def tipo(u, pagina=''):
    l = (u or '').lower()
    if l.split('?')[0].endswith('.pdf') or 'download' in l or 'allegat' in l: return 'pdf'
    if 'albo' in l or 'halleyweb' in l or 'jcity' in l: return 'albo'
    if 'trasparen' in l or 'bandi' in l or 'provvediment' in l: return 'trasparenza'
    return tipo(pagina) if pagina else 'sito'


def link_vicini(base, testo, cig, pagina_valida=True):
    """link all'atto che cita il CIG: gli <a> più vicini al CIG (prima quelli che lo contengono), e si tiene un link
    SOLO se la pagina di arrivo contiene davvero il CIG (i PDF si tengono se il link è accanto al CIG).
    Se nessun link è verificato si tiene la pagina stessa solo quando è una pagina vera (non home né risultati di ricerca)."""
    out = {}; cand = []
    for m in re.finditer(re.escape(cig), testo, re.I):
        for a in re.finditer(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', testo[max(0, m.start() - 800): m.end() + 800], re.I | re.S):
            u = urljoin(base, html.unescape(a.group(1))); lu = u.lower()
            if any(x in lu for x in ('?s=', 'search', 'ricerca', 'javascript:', 'mailto:', 'facebook', 'twitter', 'whatsapp', 'linkedin')): continue
            if u.rstrip('/') == base.rstrip('/') or re.fullmatch(r'https?://[^/]+/?', u): continue
            d = abs(a.start() - 800); cand.append((0 if cig.lower() in (a.group(0) + lu).lower() else 1, d, u))
        if len(cand) > 20: break
    for _, _, u in sorted(cand)[:4]:
        t = tipo(u, base)
        if t in out: continue
        if t == 'pdf': out[t] = u; continue
        uu, tt = get(u)
        if tt and cig in tt.upper(): out[t] = uu or u
        if out: break
    if not out and pagina_valida and not re.fullmatch(r'https?://[^/]+/?', base): out[tipo(base)] = base
    return out


def archivio(ipa, cigs):
    """1) senza rete: atti già in archivio che citano il CIG nel testo ma non nel campo cig"""
    tro = {}
    for f in (os.path.join(DATI, 'atti-albo', ipa + '.json'), os.path.join(DATI, 'atti-energia', ipa + '.json')):
        try: d = json.load(open(f))
        except Exception: continue
        for a in d.get('atti', []):
            s = json.dumps(a, ensure_ascii=False).upper()
            for g in cigs:
                if g in s and g not in tro:
                    u = a.get('url') or a.get('link') or a.get('url_atto') or a.get('url_elenco')
                    try:
                        import radar_atti; u = radar_atti.atto({'id': 'cig:' + g, 'link': u, 'titolo': a.get('oggetto') or '', 'pubblicato': a.get('data_iso') or ''}) or u
                    except Exception: pass
                    if u: tro[g] = {'albo': u, 'atto': {'numero': a.get('numero'), 'data': a.get('data_iso') or a.get('data'), 'oggetto': (a.get('oggetto') or '')[:200]}}
    return tro


def halley(ipa, cigs, anni):
    """1b) archivio annuale delle determine Halley (CSV per anno, CIG nell'oggetto) -> link al singolo atto"""
    import estrai_atti_energia as EA, radar_atti
    base = None
    try:
        for a in json.load(open(os.path.join(DATI, 'atti-albo', ipa + '.json'))).get('atti', []):
            m = re.search(r'https://([^/]*halley[^/]*/c\d+)', a.get('url_elenco') or '')
            if m: base = m.group(1); break
    except Exception: pass
    base = base or EA.sonda_halley_istat(ipa)
    if not base: return {}, 0
    tro, n = {}, 0
    for tipo_atto in ('determine', 'delibere'):
        for anno in anni:
            if all(g in tro for g in cigs): return tro, n
            try: righe = EA._csv_halley(base, tipo_atto, anno); n += 1
            except Exception: continue
            for r in righe:
                o = (r.get('oggetto') or '').upper()
                for g in cigs:
                    if g in o and g not in tro:
                        try: u = radar_atti.atto({'id': 'cig:' + g, 'link': r['fonte_csv'], 'titolo': r['oggetto'], 'pubblicato': r['data']}) or r['fonte_csv']
                        except Exception: u = r['fonte_csv']
                        tro[g] = {'link': {'albo': u}, 'atto': {'numero': r['numero'], 'data': r['data'], 'oggetto': r['oggetto'][:200]}, 'dove': 'Halley ' + tipo_atto}
    return tro, n


def uno(ipa, righe, R):
    t0 = time.time(); cigs = sorted({r['cig'].upper() for r in righe}); c = R.get(ipa, {}); sito = (c.get('sito') or '').rstrip('/')
    tro = {g: {'link': dict({k: v for k, v in x.items() if k in TIPI}), 'atto': x.get('atto'), 'dove': 'archivio'} for g, x in archivio(ipa, cigs).items()}
    pagine = 0; errori = 0
    if not all(g in tro for g in cigs):
        anni = sorted({int((r.get('dataSottoscrizione') or '2025')[:4]) + k for r in righe for k in (-1, 0)} | {datetime.date.today().year}, reverse=True)
        h, n = halley(ipa, [g for g in cigs if g not in tro], [y for y in anni if 2019 <= y <= datetime.date.today().year])
        tro.update(h); pagine += n
    if sito and not sito.startswith('http'): sito = 'https://' + sito
    if sito:
        for p in PERCORSI:                                   # 2) Amministrazione trasparente
            if all(g in tro for g in cigs): break
            u, t = get(sito + p); pagine += 1
            if not t: errori += 1; continue
            T = t.upper()
            for g in cigs:
                if g not in tro and g in T: tro[g] = {'link': link_vicini(u, t, g), 'dove': 'trasparenza'}
        for g in cigs:                                       # 3) ricerca interna del sito, CIG per CIG
            if g in tro: continue
            for q in RICERCHE:
                u, t = get(sito + q.format(q=quote(g))); pagine += 1
                if t and g in t.upper().replace(u.upper(), ''):
                    l = link_vicini(u, t, g, pagina_valida=False)
                    if l: tro[g] = {'link': l, 'dove': 'ricerca sito'}
                    break
    oggi = datetime.date.today().isoformat(); sec = round(time.time() - t0, 1)
    with L:
        for g in cigs:
            x = DB.setdefault(g, {'ipa': ipa, 'comune': c.get('nome'), 'link': {}, 'storico': []})
            if g in tro:
                for k, v in tro[g]['link'].items(): x['link'].setdefault(k, v)   # si aggiunge, non si sostituisce
                if tro[g].get('atto'): x.setdefault('atto', tro[g]['atto'])
            x['cercato'] = oggi; x['esito'] = 'trovato' if x['link'] else 'non trovato'
            x['storico'].append({'quando': oggi, 'esito': 'trovato' if g in tro else 'non trovato', 'dove': (tro.get(g) or {}).get('dove'), 'secondi': sec})
        STAT.append({'ipa': ipa, 'comune': c.get('nome'), 'regione': c.get('regione'), 'cig': len(cigs), 'trovati': sum(g in tro for g in cigs), 'pagine': pagine, 'errori': errori, 'secondi': sec, 'senzaSito': not sito})
        if len(STAT) % 25 == 0:
            json.dump(DB, open(OUT, 'w'), ensure_ascii=False); print(f'{len(STAT)} Comuni · {round(time.time() - T0)} s', flush=True)


if __name__ == '__main__':
    T0 = time.time(); inizio = datetime.datetime.now().isoformat(timespec='seconds')
    try: DB = json.load(open(OUT))
    except ValueError: DB = __import__('archivio_sicuro').rovinato(OUT, {})
    except Exception: DB = {}
    STAT = []
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    PRC = {'AV', 'BN', 'CE', 'NA', 'SA'}
    for c in R.values():
        if not c.get('regione') and c.get('provincia') in PRC: c['regione'] = 'Campania'
    V = json.load(open(os.path.join(DATI, 'radar-scadenze.json')))['voci']
    reg = (val('--regione') or '').lower()
    righe = [v for v in V if not v.get('atto') and v.get('cig') and ('--tutti' in args or v.get('finestra') == 'entro 6 mesi')
             and (not reg or (v.get('regione') or R.get(v['ipa'], {}).get('regione') or '').lower() == reg)
             and ('--forza' in args or v['cig'].upper() not in DB)]
    per = {}
    for v in righe: per.setdefault(v['ipa'], []).append(v)
    ipas = sorted(per, key=lambda i: min(v.get('giorniAllaScadenza') or 9999 for v in per[i]))[:int(val('--max', 100000))]
    print(f'{len(righe)} righe · {len(ipas)} Comuni da cercare', flush=True)
    with ThreadPoolExecutor(12) as ex: list(ex.map(lambda i: uno(i, per[i], R), ipas))
    json.dump(DB, open(OUT, 'w'), ensure_ascii=False)
    fine = datetime.datetime.now().isoformat(timespec='seconds'); dur = round(time.time() - T0)
    tc = sum(s['cig'] for s in STAT); tt = sum(s['trovati'] for s in STAT)
    os.makedirs(REP, exist_ok=True); et = (val('--regione') or ('tutte' if '--tutti' in args else 'arancio')).replace(' ', '-')
    f = os.path.join(REP, f'{inizio[:10]}_atti-cig-{et}.md')
    per_tipo = {k: sum(1 for g in DB.values() if k in g['link'] and g.get('cercato') == inizio[:10]) for k in TIPI}
    sec = sorted(STAT, key=lambda s: -s['secondi'])
    righe_md = [f'# Ricerca atti per CIG · {et} · {inizio[:10]}', '',
                f'**Esito:** {tt} CIG su {tc} con almeno un link all\'atto ({round(100 * tt / tc) if tc else 0}%) · {len(STAT)} Comuni', '',
                '## Tempi', '', f'- inizio {inizio[11:]} · fine {fine[11:]} · durata **{dur // 60} min {dur % 60} s**',
                f'- media **{round(sum(s["secondi"] for s in STAT) / len(STAT), 1) if STAT else 0} s per Comune** (12 in parallelo) · ritmo {round(len(STAT) / max(dur, 1) * 60, 1)} Comuni al minuto',
                f'- pagine lette {sum(s["pagine"] for s in STAT)} · pagine non raggiungibili {sum(s["errori"] for s in STAT)} · Comuni senza sito {sum(s["senzaSito"] for s in STAT)}',
                '- Comuni più lenti: ' + ', '.join(f'{s["comune"]} {s["secondi"]} s' for s in sec[:5]), '',
                '## Link trovati per tipo', '', '| albo | trasparenza | pdf | sito |', '|---:|---:|---:|---:|',
                '| ' + ' | '.join(str(per_tipo[k]) for k in TIPI) + ' |', '',
                '## Per regione', '', '| Regione | Comuni | CIG | trovati | secondi medi |', '|---|---:|---:|---:|---:|']
    rg = {}
    for s in STAT: rg.setdefault(s['regione'] or '?', []).append(s)
    for k, l in sorted(rg.items()): righe_md.append(f'| {k} | {len(l)} | {sum(s["cig"] for s in l)} | {sum(s["trovati"] for s in l)} | {round(sum(s["secondi"] for s in l) / len(l), 1)} |')
    righe_md += ['', 'Un link si salva solo se la pagina contiene davvero il CIG. «Non trovato» = il CIG non è sulle pagine pubbliche lette: resta il record ANAC.']
    open(f, 'w').write('\n'.join(righe_md) + '\n'); print('report', f); print('\n'.join(righe_md[2:10]))
