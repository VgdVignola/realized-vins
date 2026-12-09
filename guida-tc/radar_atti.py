"""VinS Realized · Radar avvisi: (1) link al SINGOLO ATTO sugli albi Halley, OpenWeb (soluzionipa) e jcityGov;
(2) VERIFICA delle date di pubblicazione, della scadenza e dell'importo leggendo la pagina (o il PDF) dell'avviso. 04/12/2026
Cache in dati/radar-verifiche.json (si rilegge solo se più vecchia di 7 giorni o con --forza).
Uso: python3 radar_atti.py verifica [--forza]     verifica tutte le voci «sito del Comune» del radar
     python3 radar_atti.py atto <id voce>         link al singolo atto"""
import os, re, sys, json, time, datetime, subprocess, tempfile, html as H
import requests

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
RADAR = os.path.join(DATI, 'radar-gare.json'); CACHE = os.path.join(DATI, 'radar-verifiche.json')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
MESI = {m: i + 1 for i, m in enumerate('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split())}
D = r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{1,2}\s+(?:%s)\s+\d{4})' % '|'.join(MESI)


def carica():
    try: return json.load(open(CACHE))
    except Exception: return {}


def salva(c):
    json.dump(c, open(CACHE + '.tmp', 'w'), ensure_ascii=False, indent=1); os.replace(CACHE + '.tmp', CACHE)


def iso(s):
    s = (s or '').strip().lower()
    m = re.match(r'(\d{1,2})\s+([a-z]+)\s+(\d{4})', s)
    try:
        if m: return datetime.date(int(m.group(3)), MESI[m.group(2)], int(m.group(1))).isoformat()
        m = re.match(r'(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})', s)
        if m:
            a = int(m.group(3)); a = a + 2000 if a < 100 else a
            return datetime.date(a, int(m.group(2)), int(m.group(1))).isoformat()
    except Exception: pass
    return ''


def norm(t):
    import unicodedata
    return re.sub(r'[^A-Z0-9]+', '', ''.join(c for c in unicodedata.normalize('NFD', H.unescape(t or '').upper()) if unicodedata.category(c) != 'Mn'))


def uguali(a, b):
    """stesso oggetto? (tollera lettere accentate perse e spazi)"""
    import difflib
    a, b = norm(a)[:70], norm(b)[:70]; n = min(len(a), len(b))
    return n >= 15 and difflib.SequenceMatcher(None, a[:n], b[:n]).ratio() >= 0.85


# ------------------------------------------------------------------ (1) singolo atto
def _halley(x, s):
    m = re.match(r'(https?://[^/]+)(/.*?/zf/index\.php/atti-amministrativi/\w+)/csv(\?anno=(\d+))?', x.get('link') or '')
    if not m: return None
    base = m.group(1) + m.group(2); anno = m.group(4) or (x.get('pubblicato') or '')[:4]
    s.get(base + '/index', timeout=20)
    h = s.get(base + '/index', params={'oggetto': re.sub(r'\s+', ' ', x['titolo'])[:60].strip(), 'anno': anno, 'ricerca': '1'}, timeout=30).content.decode('latin-1', 'ignore')
    c = re.findall(r"href='(/[^']*/dettaglio/atto/[^']+)'[^>]*>([^<]*)<", h)
    u = next((u for u, t in c if uguali(t, x['titolo'])), '')
    return m.group(1) + u if u else base


def _openweb(x, s):
    m = re.match(r'(https?://[^?]+/openweb/albo/)', x.get('link') or '')
    if not m: return None
    b = m.group(1) + 'albo_pretorio_full.php'
    k = re.search(r"openweb_csrf\s*=\s*['\"]([0-9a-f]+)", s.get(b, timeout=30).text)
    if not k: return b
    a = (x.get('pubblicato') or '')[:4] or str(datetime.date.today().year)
    p = {'tabella_albo[page]': 1, 'tabella_albo[start]': 0, 'search_albo[DATA_ATTO_1]': a + '-01-01', 'search_albo[DATA_ATTO_2]': a + '-12-31',
         'search_albo[OGGETTO]': re.sub(r'\s+', ' ', x['titolo'])[:50].strip(), 'search_albo[TIPOATTO]': '', 'search_albo[NRATTO]': '', 'CSRF': k.group(1), 'submit': 'Cerca'}
    h = s.get(b, params=p, timeout=30).text
    c = re.findall(r"href='(/openweb/albo/albo_dettagli_full\.php\?id=\d+)'>Vai</a></td>\s*<td>([^<]*)<", h)
    u = next((u for u, t in c if uguali(t, x['titolo'])), '')
    return (re.match(r'https?://[^/]+', b).group(0) + u) if u else b


def _jcity(x, s):
    if x.get('fonte_dati') != 'jcitygov': return None
    try:
        import albo_jcitygov as J
        pl = {c.get('ipa'): c for c in json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))}
        la = (pl.get(x.get('ipa')) or {}).get('link_albo') or []
        h = next((J.host(l) for l in la if J.host(l)), None)
        if not h: return None
        f = J._pagina_ricerca(s, h, la)
        if not f: return None
        d = {i.get('name'): (i.get('value') or '') for i in f.find_all(['input', 'select']) if i.get('name')}
        n = str(x.get('numero') or '').strip(); a = (x.get('pubblicato') or '')[:4]
        if n and a:                                    # ricerca esatta per anno e numero di registro
            d.update({J.P + 'simpleSearchEnable': 'false', J.P + 'annoRegistrazioneDa': a, J.P + 'annoRegistrazioneA': a, J.P + 'numeroRegistrazioneDa': n, J.P + 'numeroRegistrazioneA': n})
        else: d[J.P + 'oggetto'] = re.sub(r'\s+', ' ', x['titolo'])[:60].strip()
        t = s.post(f['action'], data=d, timeout=40).text
        c = re.findall(r'data-id="(\d+)">.*?class="oggetto text"[^>]*>([^<]*)<.*?href="([^"]*/papca/display/\d+)', t, re.S)
        r = next((u for _, o, u in c if uguali(o, x['titolo'])), '')   # solo se l'oggetto coincide
        return r.split('?')[0] if r else None
    except Exception:
        return None


def _veneres(x, s):
    u = x.get('link') or ''
    if 'saturnweb/Pubblicazioni.aspx' not in u: return None
    b = u.split('Pubblicazioni.aspx')[0]
    t = s.get(u, timeout=60).text
    for tr in re.findall(r'(?is)<tr[^>]*>.*?</tr>', t):
        m = re.search(r'href="(Dettaglio\.aspx\?[^"]+)"', tr)
        if not m: continue
        testo = re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', tr)))
        if any(uguali(testo[i:i + 300], x['titolo']) for i in range(0, max(1, len(testo) - 40), 20)):
            return b + H.unescape(m.group(1))
    return u


def _fvg(x, s):
    m = re.match(r'https?://albopretorio\.regione\.fvg\.it/(?:ap|it)/([a-z0-9]+)', x.get('link') or '')
    if not m: return None
    n = re.match(r'\d+', str(x.get('numero') or '')); p = x.get('pubblicato') or ''
    if not n or not p: return None
    d = datetime.date.fromisoformat(p); da = (d - datetime.timedelta(days=20)).isoformat(); a = min(d + datetime.timedelta(days=40), datetime.date.today()).isoformat()
    return ('https://albopretorio.regione.fvg.it/it/%s?ente=%s&testo=&tipo_ricerca=Richiesta_ricerca_atti_storico&tipologia=&numeroAtto=%s&dataA=%s&dataDa=%s&ricercaatti='
            % (m.group(1), m.group(1), n.group(0), a, da))


def _smartpa(x, s):
    u = x.get('link') or ''
    if 'proxy_albo=1' not in u: return None
    b = u.split('?')[0]; a = (x.get('pubblicato') or '')[:4]
    for anno in (a, ''):
        try: L = s.get(b + '?proxy_albo=1' + ('&anno=' + anno if anno else ''), timeout=40).json()
        except Exception: continue
        for r in (L if isinstance(L, list) else []):
            if str(r.get('numero')) == str(x.get('numero')) and uguali(r.get('oggetto'), x['titolo']):
                return b + '?dettaglio_id=%s' % r.get('id')
    return b


def atto(x, cache=None):
    """link al singolo atto per una voce del radar (o il link originale se non si può)"""
    c = cache if cache is not None else carica(); k = 'atto:' + x['id']
    if c.get(k): return c[k]
    s = requests.Session(); s.headers.update(UA); u = None
    for f in (_halley, _openweb, _jcity, _veneres, _fvg, _smartpa):
        try: u = f(x, s)
        except Exception: u = None
        if u: break
    if u:
        c[k] = u
        if cache is None: salva(c)
    return u or x.get('link') or ''


# ------------------------------------------------------------------ (2) verifica di date e importo
NO_IMP = re.compile(r'fatturat|capitale sociale|polizz|garanzia|cauzion|assicura|massimale|patrimonio|ricavi', re.I)
SI_IMP = re.compile(r'valore|importo|base d.asta|stimat|ammonta|spesa|corrispettivo', re.I)


def testo_pagina(u):
    r = requests.get(u, headers=UA, timeout=40)
    if r.content[:4] == b'%PDF' or u.lower().endswith('.pdf'):
        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
            f.write(r.content); f.flush()
            return subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True, timeout=60).stdout, 'pdf'
    t = r.text; meta = re.search(r'(?:article:published_time|datePublished)["\'][^>]*?content=["\'](\d{4}-\d\d-\d\d)|"datePublished"\s*:\s*"(\d{4}-\d\d-\d\d)', t)
    t = re.sub(r'(?is)<(script|style|nav|footer).*?</\1>', ' ', t)
    t = re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', t)))
    if meta: t = 'META_PUBBLICATO ' + (meta.group(1) or meta.group(2)) + ' ' + t
    return t, 'html'


CHROME = __import__('piattaforma').CHROME


def testo_chrome(u):
    """pagine che caricano i dati con JavaScript: le legge Chrome headless"""
    r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--virtual-time-budget=12000', '--dump-dom', u], capture_output=True, text=True, timeout=60)
    t = re.sub(r'(?is)<(script|style|nav|footer).*?</\1>', ' ', r.stdout)
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', t)))


def estrai(t):
    """dal testo della pagina: pubblicato, scadenza, importo, con la frase da cui vengono"""
    out = {}
    for rx in (r'META_PUBBLICATO (\d{4}-\d\d-\d\d)', r'Data(?: di)? pubblicazione\s*:?\s*' + D, r'[Pp]ubblicat[oa] (?:il|in data)\s*:?\s*' + D,
               r'Data\s*:\s*' + D, r'Data di inizio pubblicazione\s*:?\s*' + D, r'Data atto\s*:?\s*' + D, r'Ultimo aggiornamento\s*:?\s*' + D):
        m = re.search(rx, t, re.I)
        if m:
            v = m.group(1); out['pubblicato'] = v if re.match(r'\d{4}-', v) else iso(v); out['frase_pubblicato'] = t[max(0, m.start() - 20):m.end() + 20]; break
    for rx in (r'(?:entro|non oltre|scadenza|termine)[^.;]{0,90}?' + D, r'Data(?: di)? (?:scadenza|fine pubblicazione)\s*:?\s*' + D):
        m = re.search(rx, t, re.I)
        if m:
            out['scadenza'] = iso(m.group(1)); out['frase_scadenza'] = t[max(0, m.start() - 20):m.end() + 10]; break
    cand = []
    for m in re.finditer(r'(?:€|euro|eur)\s*([0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]{2})?|[0-9]{4,}(?:,[0-9]{2})?)|([0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]{2})?)\s*(?:€|euro)', t, re.I):
        ctx = t[max(0, m.start() - 90):m.start()]
        if NO_IMP.search(ctx): continue
        try: v = float((m.group(1) or m.group(2)).replace('.', '').replace(',', '.'))
        except Exception: continue
        if v >= 1000: cand.append((1 if SI_IMP.search(ctx) else 0, v, t[max(0, m.start() - 60):m.end() + 10]))
    m2 = re.search(r'([0-9]{1,3}(?:[.\s][0-9]{3})+)\s*euro', t, re.I)
    if cand:
        cand.sort(key=lambda z: (-z[0],))  # prima quelli vicini a «valore/importo/stimato»
        out['importo'] = cand[0][1]; out['frase_importo'] = cand[0][2]
    if out.get('pubblicato') and out.get('scadenza') and out['scadenza'] < out['pubblicato']: out.pop('scadenza'); out.pop('frase_scadenza', None)
    return out


def verifica_voce(x):
    u = x.get('link') or ''
    if not u.startswith('http'): return {'esito': 'nessun link'}
    try: t, tipo = testo_pagina(u)
    except Exception as e: return {'esito': 'pagina non raggiungibile: %s' % str(e)[:60], 'quando': datetime.date.today().isoformat()}
    r = estrai(t)
    tr = termine_risposta(t, r.get('pubblicato') or '')
    if tr: r['scadenza'], r['frase_scadenza'] = tr
    if tipo == 'html' and not r.get('pubblicato'):
        try:
            r2 = estrai(testo_chrome(u))
            if r2.get('pubblicato'): r = r2; tipo = 'html (Chrome)'
        except Exception: pass
    r.update({'esito': 'verificato' if r.get('pubblicato') else 'data non trovata sulla pagina', 'tipo': tipo, 'quando': datetime.date.today().isoformat()})
    return r


def applica(voci, cache=None):
    """corregge le voci del radar con le verifiche in cache; segna quelle non verificate"""
    c = cache if cache is not None else carica()
    for x in voci:
        v = c.get('ver:' + x['id'])
        tm = c.get('term:' + x['id'])
        if x.get('origine') == 'albo/archivio' and tm:
            x['termine'] = 'allegati non letti' if (not tm.get('scadenza') and not tm.get('allegati')) else tm.get('esito')
            if tm.get('scadenza') and not x.get('scadenza'): x['scadenza'] = tm['scadenza']; x['nota_termine'] = tm.get('frase', '')
        if x.get('origine') != 'sito del Comune': continue
        x['verifica'] = (v or {}).get('esito') or 'da verificare'
        if not v: continue
        if v.get('pubblicato'): x['pubblicato'] = v['pubblicato']
        elif v.get('scadenza') and v['scadenza'] < (x.get('pubblicato') or ''): x['pubblicato'] = ''   # la data «trovato il» non è la pubblicazione
        if v.get('scadenza'): x['scadenza'] = v['scadenza']
        if v.get('esito') == 'verificato': x['importo'] = v.get('importo')
        x['nota_verifica'] = ' · '.join(v[k] for k in ('frase_pubblicato', 'frase_scadenza', 'frase_importo') if v.get(k))[:400]
    return voci


def verifica_tutte(forza=False):
    c = carica(); voci = json.load(open(RADAR))['voci']; n = 0; oggi = datetime.date.today()
    for x in voci:
        if x.get('origine') != 'sito del Comune': continue
        v = c.get('ver:' + x['id'])
        if v and not forza and (oggi - datetime.date.fromisoformat(v.get('quando', '2000-01-01'))).days < 7: continue
        c['ver:' + x['id']] = verifica_voce(x); n += 1
        print('·', x['ente'], '→', c['ver:' + x['id']].get('pubblicato'), c['ver:' + x['id']].get('scadenza'), c['ver:' + x['id']].get('importo'), c['ver:' + x['id']]['esito'])
        if n % 5 == 0: salva(c)
        time.sleep(1)
    salva(c); return n


# ------------------------------------------------------------------ (3) termini per rispondere (tutti i tipi di atto) · v1.69.0
RISP = r'(?:offert|istanz|domand|candidatur|manifestazion[ei] di interesse|preventiv|rispost|partecipazion|osservazion|quotazion)'
RX_TERM = [re.compile(RISP + r'[^.;]{0,160}?(?:entro|non oltre|fino al|termine|scadenza)[^.;]{0,60}?' + D, re.I),
           re.compile(r'(?:termine|scadenza)[^.;]{0,50}?(?:presentazion|ricezion|invio|trasmission|present)[^.;]{0,90}?' + D, re.I),
           re.compile(r'(?:entro e non oltre|entro il termine perentorio)[^.;]{0,60}?' + D, re.I)]


def termine_risposta(t, dal=''):
    """termine entro cui rispondere (offerte, istanze, manifestazioni, preventivi…); mai la fine della pubblicazione o i pagamenti"""
    best = None
    for rx in RX_TERM:
        for m in rx.finditer(t or ''):
            ctx = t[max(0, m.start() - 60):m.end()]
            if re.search(r'(?i)pagament|fattur|liquidaz|pubblicazione all.albo|fine pubblicazione|esecutiv|periodo dal|dal \d', ctx[-120:]) and not re.search(r'(?i)offert|istanz|manifestaz|candidatur', ctx): continue
            if re.search(r'(?i)contratt|in scadenza|scadenza (?:del|dell|della) (?:contratt|fornitur|convenzion)|ordinativo|adesion|pubblicat|albo pretorio|esposta|sport|notizi|leggi di pi|valid[oaie] fino|validit', ctx) or (re.search(r'(?i)convenzion', ctx) and not re.search(r'(?i)offert|istanz|manifestaz|candidatur', ctx)): continue
            d = iso(m.group(1))
            if not d or (dal and d < dal) or d > '2030': continue
            if not best: best = (d, re.sub(r'\s+', ' ', t[max(0, m.start() - 30):m.end() + 15]))
        if best: break
    return best


def _pdf_testo(b):
    if b[:4] != b'%PDF':                                   # .p7m firmato: si estrae il PDF interno
        with tempfile.NamedTemporaryFile(suffix='.p7m') as f, tempfile.NamedTemporaryFile(suffix='.pdf') as g:
            f.write(b); f.flush()
            subprocess.run(['openssl', 'smime', '-verify', '-noverify', '-inform', 'DER', '-in', f.name, '-out', g.name], capture_output=True, timeout=60)
            b = open(g.name, 'rb').read()
            if b[:4] != b'%PDF': return ''
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(b); f.flush()
        return subprocess.run(['pdftotext', '-l', '12', f.name, '-'], capture_output=True, text=True, timeout=60).stdout


def allegati_link(u, t):
    import base64, urllib.parse
    t = t.replace('&amp;', '&'); out = []
    for h in re.findall(r'href=["\']([^"\']*(?:attachment\.php|getDoc\.php\?f=[^"\'&]+|DettaglioFile\.aspx\?[^"\']*D=true|\.pdf)[^"\']*)["\']', t):
        if not h.endswith('&info'): out.append(urllib.parse.urljoin(u, h))
    for b in re.findall(r"atob\('([A-Za-z0-9+/=]+)'\)", t):
        try:
            v = base64.b64decode(b).decode()
            if 'downloadSigned=false' in v: out.append(v)
        except Exception: pass
    return list(dict.fromkeys(out))[:3]


def termini_atto(x):
    s = requests.Session(); s.headers.update(UA)
    u = None
    for f in (_halley, _openweb, _jcity, _veneres, _smartpa):
        try: u = f(x, s)
        except Exception: u = None
        if u: break
    u = u or x.get('link') or ''
    testi = [('oggetto', x.get('titolo') or '')]
    try:
        r = s.get(u, timeout=40); t = r.text
        if 'halleyweb' not in u and 'trasparenza-valutazione' not in u: testi.append(('pagina', re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style).*?</\1>', ' ', t))))))
        for a in allegati_link(u, t):
            try: testi.append(('allegato', _pdf_testo(s.get(a, timeout=60).content)))
            except Exception: pass
    except Exception as e:
        return {'esito': 'non raggiungibile', 'quando': datetime.date.today().isoformat(), 'atto': u}
    for fonte, t in testi:
        b = termine_risposta(t, x.get('pubblicato') or '')
        if b: return {'scadenza': b[0], 'frase': b[1][:300], 'fonte': fonte, 'esito': 'termine trovato', 'allegati': len(testi) - 2, 'quando': datetime.date.today().isoformat(), 'atto': u}
    return {'esito': 'nessun termine per rispondere', 'allegati': len(testi) - 2, 'quando': datetime.date.today().isoformat(), 'atto': u}


def termini_tutti(giorni=120, forza=False, lavoratori=8):
    import threading
    from concurrent.futures import ThreadPoolExecutor
    c = carica(); voci = json.load(open(RADAR))['voci']; da = (datetime.date.today() - datetime.timedelta(days=giorni)).isoformat()
    da_fare = [x for x in voci if x.get('origine') == 'albo/archivio' and (x.get('pubblicato') or '') >= da and (forza or not c.get('term:' + x['id']))]
    blocco = threading.Lock(); fatti = [0]
    def uno(x):
        try: r = termini_atto(x)
        except Exception as e: r = {'esito': 'errore: %s' % str(e)[:60], 'quando': datetime.date.today().isoformat()}
        with blocco:
            c['term:' + x['id']] = r
            if r.get('atto'): c.setdefault('atto:' + x['id'], r['atto'])
            fatti[0] += 1
            print('·', fatti[0], '/', len(da_fare), x['ente'][:22], x['pubblicato'], '→', r.get('scadenza') or '-', r['esito'], r.get('fonte', ''), flush=True)
            if fatti[0] % 20 == 0: salva(c)
    with ThreadPoolExecutor(lavoratori) as ex: list(ex.map(uno, da_fare))
    salva(c); return len(da_fare)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'termini': print(termini_tutti(int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 120, '--forza' in sys.argv), 'atti letti')
    elif len(sys.argv) > 1 and sys.argv[1] == 'verifica': print(verifica_tutte('--forza' in sys.argv), 'pagine verificate')
    elif len(sys.argv) > 2 and sys.argv[1] == 'atto':
        V = {x['id']: x for x in json.load(open(RADAR))['voci']}; print(atto(V[sys.argv[2]]))
