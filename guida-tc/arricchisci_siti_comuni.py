"""VinS Realized · Dati dai siti ufficiali dei Comuni (SOLO su richiesta, Comune per Comune).
Legge il sito istituzionale indicato dall'Indice PA, segue solo le pagine utili dello stesso dominio
(contatti, uffici, organigramma, orari, giunta, amministrazione trasparente) e ne estrae:
  centralino, telefoni con il loro contesto, interni, mail/PEC, orari di apertura, Sindaco/Vicesindaco/assessori e deleghe.
Ogni dato porta la pagina di provenienza e la data di lettura. Nessun motore di ricerca, nessun servizio a pagamento.
Uso: python3 arricchisci_siti_comuni.py "Marano di Napoli"   |   python3 arricchisci_siti_comuni.py --provincia AV"""
import json, os, re, sys, html, time, datetime, urllib.request, urllib.parse, ssl, concurrent.futures as cf

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OUT = os.path.join(DATI, 'rubrica-siti')
UA = 'Mozilla/5.0 (Macintosh) VinS-Realized/1.0 (lettura pagine pubbliche istituzionali)'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE   # molti siti comunali hanno certificati scaduti
UTILI = r'contatt|uffic|organigramm|orari|telefon|rubrica|giunta|sindaco|assessor|politic|organi[-_ ]di[-_ ]|struttura|articolazione|personale|aree[-_ ]amministrative|settor|urp|dove[-_ ]siamo|/amministrazione/?$'
FORTI = r'uffic|contatt|giunta|sindaco|politic|organi[-_ ]di[-_ ]|telefon|orari|articolazione|organigramm|settor'
SEMI = ['/amministrazione/uffici/', '/amministrazione/politici/', '/amministrazione/organi-di-governo/', '/amministrazione/aree-amministrative/', '/contatti/', '/amministrazione/']
MAX_PAGINE = 35

def scarica(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'it'})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            if 'html' not in (r.headers.get('Content-Type') or 'html'): return '', url
            return r.read(1_500_000).decode(r.headers.get_content_charset() or 'utf-8', 'ignore'), r.geturl()
    except Exception:
        return '', url

def testo(s):
    s = re.sub(r'<(script|style|noscript)[^>]*>.*?</\1>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<br\s*/?>|</(p|div|li|tr|h\d|td|th)>', '\n', s, flags=re.I)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    return '\n'.join(x.strip() for x in re.sub(r'[ \t\xa0]+', ' ', s).split('\n') if x.strip())

def link(s, base, dom):
    out = []
    for h, t in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', s, re.S | re.I):
        u = urllib.parse.urljoin(base, html.unescape(h))
        if urllib.parse.urlparse(u).netloc.replace('www.', '') != dom or re.search(r'\.(pdf|jpe?g|png|zip|docx?|xlsx?)$', u, re.I): continue
        lab = re.sub(r'<[^>]+>|\s+', ' ', t).strip()
        if re.search(UTILI, u + ' ' + lab, re.I): out.append((u.split('?')[0] if 'trasparente' not in u else u, lab[:80]))
    return out

TEL = re.compile(r'(?<!\d)(?:\+39[\s.]?)?0\d{1,4}[\s./-]?\d{2,4}[\s./-]?\d{2,5}(?!\d)|(?<!\d)(?:\+39[\s.]?)?3\d{2}[\s./-]?\d{3}[\s./-]?\d{3,4}(?!\d)')
MAIL = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+')
ORARI = re.compile(r'(?:luned|marted|mercoled|gioved|venerd|sabato)[^\n]{0,80}?\d{1,2}[.:]\d{2}[^\n]{0,60}', re.I)
INTERNO = re.compile(r'(?:int(?:erno)?\.?\s*)(\d{2,4})', re.I)
CARICHE = re.compile(r'(sindac[oa]|vice\s?-?sindac[oa]|assessor[ea]|consigliere delegat[oa]|commissari[oa])', re.I)
DELEGHE = re.compile(r'bilancio|finanz|tribut|patrimonio|lavori pubblic|energi|illuminazione|manutenz|ambiente|utenze|economato|provveditor|personale|affari general', re.I)

def estrai(t, url, titolo=''):
    righe = t.split('\n'); r = {'telefoni': [], 'mail': [], 'orari': [], 'cariche': [], 'interni': []}
    for i, x in enumerate(righe):
        ctx = ' · '.join(righe[max(0, i - 1):i + 1])[-160:]
        for m in TEL.finditer(x):
            n = re.sub(r'\D', '', m.group()); n = n[2:] if n.startswith('39') and len(n) > 10 else n
            if 9 <= len(n) <= 11 and n[0] in '03' and not re.search(r'\d{1,2}[/.]\d{1,2}[/.]\d{2,4}', m.group()) and not re.search(r'p\.?\s?iva|c\.?f\.?|codice fiscale|cap\b|fax', ctx, re.I):
                r['telefoni'].append({'numero': '+39' + n, 'pagina': titolo, 'contesto': ctx, 'centralino': bool(re.search(r'centralin|centrale|urp|informazioni', ctx, re.I)), 'url': url})
        for m in MAIL.finditer(x): r['mail'].append({'mail': m.group().rstrip('.').lower(), 'pagina': titolo, 'contesto': ctx, 'url': url})
        for m in INTERNO.finditer(x): r['interni'].append({'interno': m.group(1), 'contesto': ctx, 'url': url})
        for m in ORARI.finditer(x): r['orari'].append({'testo': m.group().strip(), 'pagina': titolo, 'contesto': ' · '.join(righe[max(0, i - 2):i])[-120:], 'url': url})
        if CARICHE.search(x) and len(x) < 260 and re.search(r'\b[A-ZÀ-Ý][a-zà-ÿ\']+\s+[A-ZÀ-Ý][A-Za-zà-ÿ\']+', re.sub(CARICHE, '', x)) and not re.search(r'organo|responsabile dell|Vai a|art\.', x):
            blocco = ' '.join(righe[i:i + 3])[:300]
            r['cariche'].append({'testo': blocco, 'pagina': titolo, 'deleghe': sorted(set(d.lower() for d in DELEGHE.findall(blocco))), 'url': url})
    return r

def leggi_comune(c):
    if not c.get('sito'): return {'errore': 'sito non indicato nell’Indice PA'}
    dom = urllib.parse.urlparse(c['sito']).netloc.replace('www.', '')
    base = c['sito'].rstrip('/')
    coda, viste, pagine, ris = [(c['sito'], 'home')] + [(base + p, 'sezione standard') for p in SEMI], set(), [], {'telefoni': [], 'mail': [], 'orari': [], 'cariche': [], 'interni': []}
    while coda and len(pagine) < MAX_PAGINE:
        u, lab = coda.pop(0)
        if u in viste: continue
        viste.add(u); s, finale = scarica(u)
        if not s: continue
        pagine.append({'url': finale, 'etichetta': lab})
        tit = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S | re.I) or re.search(r'<title>(.*?)</title>', s, re.S | re.I)
        tit = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', tit.group(1)))).strip()[:90] if tit else lab
        pagine[-1]['titolo'] = tit
        e = estrai(testo(s), finale, tit)
        for k in ris: ris[k] += e[k]
        if len(pagine) < 14:
            nuovi = [x for x in link(s, finale, dom) if x[0] not in viste]
            nuovi.sort(key=lambda x: 0 if re.search(FORTI, x[0] + ' ' + x[1], re.I) else 1)
            coda += nuovi[:30]
            coda.sort(key=lambda x: 0 if re.search(FORTI, x[0] + ' ' + x[1], re.I) else 1)
        time.sleep(0.4)
    # pulizia: niente doppioni
    for k, chiave in [('telefoni', 'numero'), ('mail', 'mail'), ('orari', 'testo'), ('cariche', 'testo'), ('interni', 'interno')]:
        vis, l = set(), []
        for x in ris[k]:
            if x[chiave] not in vis: vis.add(x[chiave]); l.append(x)
        ris[k] = l[:60]
    cen = [t for t in ris['telefoni'] if t['centralino']]
    note = []
    if not pagine: note.append('⚠ Sito non raggiungibile: riprovare o verificare l’indirizzo.')
    if pagine and not cen: note.append('ℹ Centralino non trovato con certezza: controllare i telefoni con il loro contesto.')
    if pagine and not ris['orari']: note.append('ℹ Orari non trovati nelle pagine lette.')
    return {'comune': c['nome'], 'ipa': c['ipa'], 'sito': c['sito'], 'letto': datetime.datetime.now().isoformat(timespec='minutes'),
            'pagine': pagine, 'centralino': cen[:3], **ris, 'note': note,
            'avviso': 'Dati estratti automaticamente da pagine pubbliche del Comune: da verificare prima dell’uso.'}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
    if sys.argv[1:2] == ['--provincia']: scelti = [c for c in R if c['provincia'] == sys.argv[2]]
    else:
        nomi = [x.lower() for x in sys.argv[1:]]; scelti = [c for c in R if c['nome'].lower() in nomi or c['ipa'] in sys.argv[1:]]
    print(len(scelti), 'Comuni da leggere')
    with cf.ThreadPoolExecutor(6) as ex:
        for c, r in zip(scelti, ex.map(leggi_comune, scelti)):
            json.dump(r, open(os.path.join(OUT, c['ipa'] + '.json'), 'w'), ensure_ascii=False, indent=1)
            print(f"{c['nome']}: {len(r.get('pagine', []))} pagine · {len(r.get('telefoni', []))} tel · {len(r.get('centralino', []))} centralino · {len(r.get('orari', []))} orari · {len(r.get('cariche', []))} cariche", flush=True)
