"""VinS Realized · Pagamenti per energia elettrica pubblicati dal Comune in «Amministrazione trasparente» (SOLO su richiesta).
Dal sito del Comune trova la sezione Amministrazione trasparente › Pagamenti dell'amministrazione (dati sui pagamenti,
indicatore di tempestività, elenco debiti/pagamenti), scarica i file pubblicati (PDF, XLS, XLSX, CSV, ODS) nella cartella del Comune
sul disco Crucial X9 e cerca le righe che riguardano l'energia elettrica (fornitori, «energia elettrica», «utenze», POD).
Uso: python3 trasparenza_pagamenti.py <file-json-con-elenco-comuni> <cartella-base-crucial>"""
import json, os, re, sys, html, time, datetime, subprocess, urllib.request, urllib.parse, ssl, zipfile, io
import tempestivita as TEMP

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
UA = 'Mozilla/5.0 (Macintosh) VinS-Realized/1.0 (lettura pagine pubbliche istituzionali)'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
TRASP = r'trasparen'
PAGAM = r'pagament|tempestivit|debiti|indicatore'
ENERGIA = re.compile(r'energia elettrica|energia\b|elettric|utenz|illuminazione|\bpod\b|enel|edison|a2a|hera\b|iren|acea|engie|sorgenia|duferco|axpo|e\.on|eon energia|gala|green network|agsm|dolomiti energia|estra|repower|servizio elettrico|consip|soenergy|gas e luce', re.I)
DOC = r'\.(pdf|xlsx?|csv|ods|zip)(\?|$)'

def get(url, binario=False, maxb=25_000_000):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'it'})
        with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
            b = r.read(maxb)
            return (b if binario else b.decode(r.headers.get_content_charset() or 'utf-8', 'ignore')), r.geturl(), r.headers.get('Content-Type', '')
    except Exception as e:
        return None, url, str(e)

def links(s, base):
    for h, t in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', s, re.S | re.I):
        yield urllib.parse.urljoin(base, html.unescape(h)), re.sub(r'<[^>]+>|\s+', ' ', html.unescape(t)).strip()[:120]

def testo_file(percorso):
    p = percorso.lower()
    try:
        if p.endswith('.pdf'): return subprocess.run(['pdftotext', '-layout', percorso, '-'], capture_output=True, text=True, timeout=120).stdout
        if p.endswith(('.xlsx', '.xls', '.ods')):
            import openpyxl
            if p.endswith('.xlsx'):
                wb = openpyxl.load_workbook(percorso, read_only=True, data_only=True)
                return '\n'.join(' | '.join(str(c) for c in r if c is not None) for ws in wb for r in ws.iter_rows(values_only=True))
            return subprocess.run(['textutil', '-convert', 'txt', '-stdout', percorso], capture_output=True, text=True, timeout=120).stdout
        if p.endswith('.csv'): return open(percorso, encoding='utf-8', errors='ignore').read()
    except Exception as e:
        return ''
    return ''

_RUB = None
def comune(c, base):
    global _RUB
    if '_RUB' not in globals() or _RUB is None: _RUB = {c2['ipa']: c2 for c2 in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}   # 26/11/2026: una sola lettura
    R = _RUB
    e = R[c['ipa']]; cart = os.path.join(base, 'comuni', e.get('regione') or 'Campania', re.sub(r'[\\/:*?"<>|\u2019\']', '-', e['nomeProvincia']), re.sub(r'[\\/:*?"<>|\u2019\']', '-', e['nome']), '04_Pagamenti-trasparenza', datetime.date.today().isoformat()); os.makedirs(cart, exist_ok=True)
    if not os.environ.get('FORZA'):                                    # già letto oggi: si riprende dagli altri (26/11/2026: prima la copia locale)
        try:
            loc = json.load(open(os.path.join(DATI, 'rubrica-pagamenti', c['ipa'] + '.json')))
            if str(loc.get('letto', ''))[:10] == datetime.date.today().isoformat(): return loc
        except Exception: pass
        rp = os.path.join(cart, 'riepilogo.json')
        try:
            st_ = os.stat(rp)
            if not (getattr(st_, 'st_flags', 0) & 0x40000000): return json.load(open(rp))   # 0x40000000 = solo su iCloud: non lo apro (blocca)
        except Exception: pass
    totale = 0
    dom = urllib.parse.urlparse(e['sito']).netloc.replace('www.', '')
    s, u, _ = get(e['sito']); trovate, visit, docs = [], set(), []
    coda = [(u, 'home')] if s else []
    # 1) trova la sezione trasparenza (anche su portali esterni) e poi le pagine sui pagamenti
    while coda and len(visit) < 40:
        url, lab = coda.pop(0)
        if url in visit: continue
        visit.add(url); s, fin, ct = get(url)
        if not s or 'html' not in (ct or 'html'): continue
        trovate.append({'url': fin, 'etichetta': lab})
        for l, t in links(s, fin):
            if re.search(DOC, l, re.I) and re.search(PAGAM + r'|energia|utenz', l + ' ' + t, re.I): docs.append((l, t, fin)); continue
            ext = urllib.parse.urlparse(l).netloc.replace('www.', '')
            if re.search(TRASP, l + ' ' + t, re.I) and len(visit) < 6: coda.insert(0, (l, t))
            elif re.search(PAGAM, l + ' ' + t, re.I) and (ext == dom or re.search(TRASP, l, re.I)): coda.insert(0, (l, t))
        time.sleep(0.3)
    # 2) scarica i documenti e cerca le righe sull'energia
    righe, scaricati, itp = [], [], []
    for l, t, da in list(dict.fromkeys(docs))[:40]:
        b, fin, ct = get(l, binario=True)
        if not b: continue
        nome = re.sub(r'[^\w.-]+', '_', urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(fin).path)) or 'file')[:120]
        totale += len(b)
        if totale > 60_000_000: break      # tetto per Comune: 60 MB
        p = os.path.join(cart, nome); open(p, 'wb').write(b); scaricati.append({'file': nome, 'url': fin, 'titolo': t, 'pagina': da})
        tx = testo_file(p)
        if re.search(r'tempestiv', f'{t} {nome} {fin}', re.I):          # v2.28.0: valore dell'indicatore di tempestività
            v_, per_ = TEMP.da_testo(tx)
            if v_ is not None: itp.append({'valore': v_, 'periodo': per_ or t[:60], 'url': fin, 'file': nome})
        for r in tx.splitlines():
            if ENERGIA.search(r) and len(r.strip()) > 8: righe.append({'riga': re.sub(r'\s+', ' ', r).strip()[:300], 'file': nome, 'url': fin})
    out = {'comune': e['nome'], 'ipa': e['ipa'], 'letto': datetime.datetime.now().isoformat(timespec='minutes'), 'pagine': trovate[:40],
           'documenti': scaricati, 'righeEnergia': righe[:400], 'cartella': cart,
           'tempestivita': max(itp, key=lambda x: (re.findall(r'20\d\d', x['periodo'] + ' ' + x['file']) or ['0'])[-1]) if itp else None,
           'note': ([] if trovate else ['⚠ Sito non raggiungibile']) + ([] if docs else ['ℹ Nessun file sui pagamenti trovato automaticamente: la sezione può essere su un portale esterno o in pagine dinamiche; aprire Amministrazione trasparente › Pagamenti dell’amministrazione a mano.']),
           'avviso': 'Estratto automatico da documenti pubblici del Comune: da verificare.'}
    json.dump(out, open(os.path.join(cart, 'riepilogo.json'), 'w'), ensure_ascii=False, indent=1)
    md = [f'# {e["denominazione"]} — pagamenti dalla trasparenza', f'*Letto il {datetime.date.today().strftime("%d/%m/%Y")} · estratto automatico da documenti pubblici del Comune: da verificare*', '', '## Pagine trovate'] + [f'- {x["etichetta"]}: {x["url"]}' for x in trovate[:15]]
    md += ['', '## Documenti scaricati'] + [f'- {x["titolo"] or x["file"]} ({x["file"]}) — {x["url"]}' for x in scaricati] + ['', f'## Righe sull\'energia elettrica ({len(righe)})'] + [f'- {r["riga"]}  ·  _{r["file"]}_' for r in righe[:80]] + [''] + [f'> {n}' for n in out['note']]
    open(os.path.join(cart, f'{datetime.date.today().isoformat()}_Pagamenti-trasparenza.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    os.makedirs(os.path.join(DATI, 'rubrica-pagamenti'), exist_ok=True)
    json.dump(out, open(os.path.join(DATI, 'rubrica-pagamenti', e['ipa'] + '.json'), 'w'), ensure_ascii=False, indent=1)
    return out

if __name__ == '__main__':
    if sys.argv[1] == '--regione':      # python3 trasparenza_pagamenti.py --regione Campania [--provincia NA] <base iCloud Realized>
        reg = sys.argv[2]; prov = sys.argv[4] if len(sys.argv) > 5 and sys.argv[3] == '--provincia' else ''
        elenco = [{'ipa': x['ipa']} for x in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni'] if (x.get('regione') or 'Campania') == reg and (not prov or x['provincia'] == prov)]
        base = sys.argv[-1]
    elif sys.argv[1] == '--ipa': elenco = [{'ipa': sys.argv[2]}]; base = sys.argv[-1]      # un solo Comune
    else: elenco = json.load(open(sys.argv[1])); base = sys.argv[2]
    RP = os.path.join(DATI, 'rubrica-pagamenti'); salta = '--tutti' not in sys.argv and len(elenco) > 1
    for c in elenco:
        f_ = os.path.join(RP, c['ipa'] + '.json')            # ripresa: salta i Comuni letti negli ultimi 7 giorni
        if salta and os.path.exists(f_) and time.time() - os.path.getmtime(f_) < 7 * 86400: continue
        r = comune(c, base)
        print(f"{r['comune']}: {len(r['pagine'])} pagine · {len(r['documenti'])} documenti · {len(r['righeEnergia'])} righe energia", flush=True)
