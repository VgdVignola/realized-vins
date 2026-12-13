"""VinS Realized · Libreria atti livello 2: scarica i PDF (determine e delibere, parole utili) dall albo Halley dei Comuni di una provincia in iCloud Realized/libreria-atti/PROV/Comune/anno/pdf. Sotto 12 GB liberi libera la copia locale dei file già su iCloud (libreria_atti.py guardia), sotto 6 GB si ferma.
e li archivia nel fascicolo iCloud del Comune (02_Energia/albo-pretorio/atti-pdf/AAAA/). Si aggiunge, non si sostituisce.
Solo regole Python, nessun modello di linguaggio. Si ferma se lo spazio libero sul disco scende sotto SOGLIA_GB.
Uso: python3 albo_scarica_pdf_halley.py AV [anno_da] [IPA ...]"""
import os, re, sys, json, time, shutil, datetime, hashlib, subprocess, urllib.parse
import libreria_termini as T
import requests

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
from percorso_libreria import libreria_base
ICLOUD = libreria_base()   # 10/12/2026: C:\\Realized\\library sul server Windows
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
PAROLE = ('energia', 'gas', 'metano', 'illuminazione', 'consip', 'utenze', 'fornitura', 'gara', 'appalto', 'affidamento', 'servizio', 'lavori', 'impianto', 'efficientamento', 'contratto')
TIPI = ('determine', 'delibere')
SOGLIA_GB = float(os.environ.get('SOGLIA_GB', '6'))
PAUSA = 0.6; WORKERS = int(os.environ.get('WORKERS', '6'))
STATO = os.path.join(DATI, 'albo-pdf-stato.json'); PROV_G = 'NA'; SOGLIA_GUARDIA = 12
PAGINE_MAX = 60


CFG = T.carica()
CTRL = os.path.join(DATI, 'libreria-controllo.json'); PROG = os.path.join(DATI, 'libreria-progresso.json')
P_ST = {'inizio': time.time(), 'comuni_totali': 0, 'comuni_fatti': 0, 'comune': '', 'fase': 'avvio', 'anno': '', 'ricerche_fatte': 0, 'ricerche_totali': 0,
        'atti_trovati': 0, 'atti_fatti': 0, 'pdf': 0, 'mb': 0.0, 'doppioni': 0, 'errori': 0, 'bloccati': 0, 'stato': 'avvio', 'sito_fermo_fino': 0}


def controllo():
    try: return json.load(open(CTRL))
    except Exception: return {'pausa': False, 'velocita': 1}


def salva_prog(**kw):
    if 'fase' in kw and kw['fase'] != P_ST.get('fase'): P_ST['fase_inizio'] = time.time()
    P_ST.update(kw); P_ST['aggiornato'] = time.time(); P_ST['libero_gb'] = round(libero_gb(), 1)
    try:
        json.dump(P_ST, open(PROG + '.tmp', 'w')); os.replace(PROG + '.tmp', PROG)
    except Exception: pass


def attesa():
    """pausa tra richieste divisa per il moltiplicatore (1-100); in pausa aspetta il via dalla dashboard."""
    while controllo().get('pausa'):
        salva_prog(stato='in pausa'); time.sleep(1)
    if P_ST.get('stato') == 'in pausa': P_ST['stato'] = 'in corso'
    v = max(1, min(100, float(controllo().get('velocita', 1))))
    time.sleep(PAUSA / v)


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
    d = os.path.join(ICLOUD, PROV_G, re.sub(r'[^A-Za-z0-9_-]+', '_', c['nome']) + ('_tutto' if CFG['tutti'] else ''), str(anno), 'pdf')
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
        n += 1; attesa()
        r = s.get(f'{url}/table-determine-public-page/{n}' if tipo == 'determine' else f'{url}/table-delibere-public-page/{n}', timeout=40)
        rr = righe(r.text) if r.status_code == 200 else []
        if not rr or rr[0]['href'] in {x['href'] for x in tot}: break
        tot += rr
    return tot


def elenco(s, base, tipo, anno_da):
    """TUTTI gli atti dell'archivio (senza parole di ricerca): le pagine scorrono dal più recente e l'anno nell'indirizzo non filtra; ci si ferma sotto anno_da."""
    url = f'{base}/zf/index.php/atti-amministrativi/{tipo}/index/anno/{datetime.date.today().year}'
    out = []; visti = set(); n = 0
    while n < 2000:
        n += 1
        r = s.get(url if n == 1 else f'{url}/table-{tipo}-public-page/{n}', timeout=40)
        if r.status_code in (403, 429): P_ST['errori'] += 1; break
        rr = righe(r.text) if r.status_code == 200 else []
        if not rr or rr[0]['href'] in visti: break
        stop = False
        for x in rr:
            visti.add(x['href'])
            a = int(data_iso(x['celle'][2] if len(x['celle']) > 2 else '')[:4] or 0)
            if a and a < anno_da: stop = True; continue
            out.append(x)
        P_ST['ricerche_fatte'] = n; P_ST['atti_elencati'] = P_ST.get('atti_elencati', 0) + 0; salva_prog(stato='in corso', atti_elenco_tipo=len(out))
        if stop: break
        attesa()
    return out


def elenco_termini(s, base, tipo, anno_da, termini):
    """Solo gli atti pertinenti: una ricerca per ogni termine e anno (nell'oggetto), pagine dal più recente fino a anno_da; unisce senza doppioni.
    Ricerche in parallelo (WORKERS sessioni indipendenti, 1 se la velocità è 1x) per non scorrere l'intero archivio a 5 atti per pagina."""
    from concurrent.futures import ThreadPoolExecutor
    lavori = [(an, par) for an in range(datetime.date.today().year, anno_da - 1, -1) for par in termini]
    out = {}; fatte = [0]; stop_tutto = [False]

    def una(lav):
        an, par = lav
        if stop_tutto[0]: return []
        se = requests.Session(); se.headers.update(UA)
        url = f'{base}/zf/index.php/atti-amministrativi/{tipo}/index/anno/{an}'
        rows = []
        try:
            r = se.post(url, data={'oggetto': par, 'ricerca': '1'}, timeout=40)
            if r.status_code in (403, 429): P_ST['errori'] += 1; stop_tutto[0] = True; return []
            n = 1; prima = None
            while r.status_code == 200 and n < 400:
                rr = righe(r.text)
                if not rr or rr[0]['href'] == prima: break
                prima = rr[0]['href']; stop = False
                for x in rr:
                    a = int(data_iso(x['celle'][2] if len(x['celle']) > 2 else '')[:4] or 0)
                    if a and a < anno_da: stop = True; continue
                    rows.append(x)
                if stop or len(rr) < 5: break
                n += 1; attesa()
                r = se.get(f'{url}/table-{tipo}-public-page/{n}', timeout=40)
        except Exception:
            P_ST['errori'] += 1
        fatte[0] += 1
        P_ST['ricerche_fatte'] = fatte[0]; P_ST['ricerche_totali'] = len(lavori); salva_prog(stato='in corso', fase=f'ricerca {tipo} (parallelo {WORKERS_N[0]}): {par} {an}')
        attesa()
        return rows

    WORKERS_N = [max(1, min(25, int(controllo().get('finestre', WORKERS))))]
    with ThreadPoolExecutor(WORKERS_N[0]) as ex:
        for rows in ex.map(una, lavori):
            for x in rows: out.setdefault((x['celle'][1:3] and tuple(x['celle'][:3])) or x['href'], x)
    P_ST['atti_elenco_tipo'] = len(out); salva_prog()
    return list(out.values())


def pdf_da_scheda(dest, voce, tp):
    """Quando l'atto non ha PDF: crea un PDF con il nome dell'atto e la descrizione (dalla scheda)."""
    import fitz
    d = fitz.open(); pg = d.new_page(); y = 60
    righe_t = [f"{tp.upper()} n. {voce['numero']} del {voce['data_iso']}", '', 'Ufficio: ' + (voce.get('ufficio') or '-'), '', 'Oggetto:', voce.get('oggetto') or '-', '',
               'Pagina originale: ' + voce['pagina'], '', 'Documento generato dalla scheda dell\'atto: il PDF originale non e\' disponibile sul sito.']
    rect = fitz.Rect(50, y, 545, 800)
    pg.insert_textbox(rect, '\n'.join(righe_t), fontsize=11, fontname='helv')
    d.save(dest); d.close()


def allegati(s, base, href):
    r = s.get(urllib.parse.urljoin(base + '/zf/', href), timeout=40)
    if r.status_code != 200: return []
    out = []
    for h in re.findall(r'href=["\']([^"\']*attachment\.php[^"\']*)["\']', r.text):
        out.append(urllib.parse.urljoin(base + '/zf/', h.replace('&amp;', '&')))
    return list(dict.fromkeys(out))


def data_iso(t):
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', t or '')
    return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}' if m else '0000-00-00'


def pdf_valido(b):
    if not b.startswith(b'%PDF') or len(b) < 1024: return 0
    try:
        import fitz
        with fitz.open(stream=b, filetype='pdf') as d: return len(d)
    except Exception:
        return 0


def ottimizza(p):
    """qpdf sempre; Ghostscript /ebook se oltre 5 MB; si tiene la versione nuova solo se più piccola di almeno il 10 %. Ritorna (stato, mb)."""
    o = os.path.getsize(p); best = p; tmp = p + '.ott.pdf'
    try:
        subprocess.run(['qpdf', '--object-streams=generate', '--compress-streams=y', '--recompress-flate', p, tmp], capture_output=True, timeout=120)
        if os.path.exists(tmp) and os.path.getsize(tmp) < o * 0.9: os.replace(tmp, p)
        elif os.path.exists(tmp): os.remove(tmp)
        if os.path.getsize(p) > 5e6:
            subprocess.run(['gs', '-sDEVICE=pdfwrite', '-dPDFSETTINGS=/ebook', '-dNOPAUSE', '-dBATCH', '-dQUIET', f'-sOutputFile={tmp}', p], capture_output=True, timeout=300)
            if os.path.exists(tmp) and 1024 < os.path.getsize(tmp) < os.path.getsize(p) * 0.9: os.replace(tmp, p)
            elif os.path.exists(tmp): os.remove(tmp)
    except Exception:
        if os.path.exists(tmp): os.remove(tmp)
    n = os.path.getsize(p)
    return ('ottimizzato' if n < o else 'scaricato'), round(n / 1e6, 2)


def testo(p, dest):
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        subprocess.run(['pdftotext', '-layout', p, dest], capture_output=True, timeout=60)
    except Exception: pass


def main():
    prov = (sys.argv[1] if len(sys.argv) > 1 else 'NA').upper()
    global PROV_G; PROV_G = prov
    anno_da = int(sys.argv[2]) if len(sys.argv) > 2 else 2025
    solo = set(a.lower() for a in sys.argv[3:])
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    P = [c for c in json.load(open(os.path.join(DATI, 'albo-piattaforme.json'))) if c.get('provincia') == prov]
    st = json.load(open(STATO)) if os.path.exists(STATO) else {}
    st.setdefault(prov, {})
    P = [c for c in P if not solo or c['ipa'].lower() in solo]
    salva_prog(comuni_totali=len(P), comuni_fatti=0, stato='in corso', inizio=time.time())
    for c in P:
        ipa = c['ipa']
        if solo and ipa.lower() not in solo: continue
        if st[prov].get(ipa, {}).get('stato') == 'completato' and st[prov][ipa].get('v') == 2: continue
        base = base_comune(ipa)
        if not base:
            st[prov][ipa] = {'stato': 'senza-base', 'nome': c['nome'], 'v': 2}; continue
        cc = dict(R.get(ipa, {})); cc['nome'] = cc.get('nome') or c['nome']
        salva_prog(comune=c['nome'], fase='controllo sito', anno=''); t_com = time.time(); P_ST['comune_inizio'] = t_com; fasi_t = {}
        s = requests.Session(); s.headers.update(UA)
        n_pdf = 0; byte = 0; errori = 0; dop = 0; voci = {}
        try:
            test = s.get(f'{base}/zf/index.php/atti-amministrativi/determine/index/anno/{anno_da}', timeout=30)
            if test.status_code in (403, 429):
                P_ST['bloccati'] += 1; P_ST['comuni_fatti'] += 1; salva_prog(); st[prov][ipa] = {'stato': 'bloccato', 'nome': c['nome'], 'http': test.status_code, 'v': 2}; json.dump(st, open(STATO, 'w'), ensure_ascii=False, indent=1)
                print(c['nome'], 'bloccato', test.status_code, flush=True); continue
            tutti = {}
            for tipo in TIPI:
                salva_prog(fase='elenco atti ' + tipo, anno='', ricerche_fatte=0, ricerche_totali=0)
                tutti[tipo] = elenco(s, base, tipo, anno_da) if CFG['tutti'] else elenco_termini(s, base, tipo, anno_da, CFG['termini'])
            for anno in range(anno_da, datetime.date.today().year + 1):
                visti = {}; hashes = {}
                dcart = cartella(cc, anno); os.makedirs(dcart, exist_ok=True)
                ind_p = os.path.join(os.path.dirname(dcart), '_atti-pdf.json')
                voci[anno] = json.load(open(ind_p)) if os.path.exists(ind_p) else {}
                for f in voci[anno].values():
                    for x in f.get('file', []):
                        if x.get('sha256'): hashes[x['sha256']] = x['nome']
                for tipo in TIPI:
                    for r in tutti[tipo]:
                        if data_iso(r['celle'][2] if len(r['celle']) > 2 else '')[:4] == str(anno):
                            visti.setdefault((tipo, r['href']), r)
                P_ST['atti_trovati'] += len(visti); salva_prog(fase='scarico PDF')
                import threading
                from concurrent.futures import ThreadPoolExecutor
                blocco = threading.Lock(); fermo = [False]

                def elabora(chiave):
                    nonlocal n_pdf, byte, errori, dop
                    (tipo, href), r = chiave
                    kid = f"{tipo}|{(r['celle'][1] if len(r['celle']) > 1 else '')}|{(r['celle'][2] if len(r['celle']) > 2 else '')}|{(r['celle'][0] if r['celle'] else '')}"
                    if fermo[0]: return
                    if kid in voci[anno] and voci[anno][kid].get('stato') == 'fatto': P_ST['atti_fatti'] += 1; return
                    if libero_gb() < SOGLIA_GUARDIA:
                        with blocco: subprocess.run(['python3', os.path.join(QUI, 'libreria_atti.py'), 'guardia'])
                    if libero_gb() < SOGLIA_GB: fermo[0] = True; return
                    attesa()
                    if not CFG['tutti'] and not T.trovati(r['oggetto'], CFG['termini']):
                        P_ST['atti_fatti'] += 1; P_ST['esclusi'] = P_ST.get('esclusi', 0) + 1; return
                    se = requests.Session(); se.headers.update(UA)
                    try: links = allegati(se, base, href)
                    except Exception: errori += 1; return
                    numero = re.sub(r'[^0-9A-Za-z-]+', '-', (r['celle'][1] if len(r['celle']) > 1 else '')).strip('-') or hashlib.md5(href.encode()).hexdigest()[:6]
                    dt = data_iso(r['celle'][2] if len(r['celle']) > 2 else '')
                    voce = {'termini_trovati': T.trovati(r['oggetto'], CFG['termini']), 'tipo': tipo, 'anno': anno, 'numero': numero, 'data_iso': dt, 'ufficio': r['celle'][0] if r['celle'] else '', 'oggetto': r['oggetto'],
                            'pagina': urllib.parse.urljoin(base + '/zf/', href), 'file': [], 'stato': 'fatto'}
                    tp = 'determina' if tipo == 'determine' else 'delibera'
                    for i, l in enumerate(links, 1):
                        nome = f'{dt}_{ipa}_{tp}-{numero}_{i}.pdf'; dest = os.path.join(dcart, nome)
                        if os.path.exists(dest) and os.path.getsize(dest) > 1024:
                            voce['file'].append({'nome': nome, 'stato': 'presente'}); continue
                        try: rr = se.get(l, timeout=90)
                        except Exception: errori += 1; voce['stato'] = 'da_scaricare'; continue
                        attesa()
                        if rr.status_code in (403, 429):
                            voce['stato'] = 'da_scaricare'; errori += 1; P_ST['errori'] += 1
                            json.dump({'pausa': False, 'velocita': 1, 'finestre': 1}, open(CTRL, 'w')); time.sleep(30); continue  # freno automatico: velocità e finestre a 1
                        pag = pdf_valido(rr.content)
                        if not pag: errori += 1; voce['file'].append({'nome': nome, 'stato': 'errore'}); voce['stato'] = 'da_scaricare'; continue
                        h = hashlib.sha256(rr.content).hexdigest()
                        with blocco:
                            gia = hashes.get(h)
                            if not gia: hashes[h] = nome
                        if gia:
                            dop += 1; P_ST['doppioni'] += 1; voce['file'].append({'nome': gia, 'stato': 'doppione', 'sha256': h}); continue
                        open(dest, 'wb').write(rr.content)
                        stato_f, mb = ottimizza(dest)
                        testo(dest, os.path.join(dcart, 'testo', nome[:-4] + '.txt'))
                        n_pdf += 1; byte += os.path.getsize(dest); P_ST['pdf'] += 1; P_ST['mb'] = round(P_ST['mb'] + os.path.getsize(dest) / 1e6, 2)
                        voce['file'].append({'nome': nome, 'stato': stato_f, 'mb': mb, 'pagine': pag, 'sha256': h})
                    if not links:
                        nome = f'{dt}_{ipa}_{tp}-{numero}_scheda.pdf'; dest = os.path.join(dcart, nome)
                        try:
                            if not os.path.exists(dest): pdf_da_scheda(dest, voce, tp)
                            voce['file'].append({'nome': nome, 'stato': 'generato', 'mb': round(os.path.getsize(dest) / 1e6, 3)}); voce['stato'] = 'fatto'
                        except Exception: errori += 1
                    voci[anno][kid] = voce; P_ST['atti_fatti'] += 1; salva_prog()

                nf = max(1, min(25, int(controllo().get('finestre', WORKERS))))
                with ThreadPoolExecutor(nf) as ex: list(ex.map(elabora, list(visti.items())))
                if fermo[0]:
                    st[prov][ipa] = {'stato': 'fermato-spazio', 'nome': c['nome'], 'pdf': n_pdf, 'v': 2}; json.dump(st, open(STATO, 'w'), ensure_ascii=False, indent=1)
                    json.dump(voci[anno], open(ind_p, 'w'), ensure_ascii=False, indent=1)
                    print('STOP: spazio libero sotto', SOGLIA_GB, 'GB', flush=True); return
                json.dump(voci[anno], open(ind_p, 'w'), ensure_ascii=False, indent=1)
            st[prov][ipa] = {'stato': 'completato', 'nome': c['nome'], 'atti': sum(len(v) for v in voci.values()), 'pdf': n_pdf, 'mb': round(byte / 1e6, 1), 'doppioni': dop, 'errori': errori, 'v': 2}
        except Exception as e:
            st[prov][ipa] = {'stato': 'errore', 'nome': c['nome'], 'msg': str(e)[:150], 'pdf': n_pdf, 'v': 2}
        json.dump(st, open(STATO, 'w'), ensure_ascii=False, indent=1)
        P_ST['comuni_fatti'] += 1; P_ST.setdefault('tempi', []).append({'comune': c['nome'], 'secondi': round(time.time() - t_com), 'atti': st[prov][ipa].get('atti', 0), 'pdf': st[prov][ipa].get('pdf', 0), 'mb': st[prov][ipa].get('mb', 0), 'stato': st[prov][ipa].get('stato')}); salva_prog()
        print(c['nome'], st[prov][ipa], flush=True)

    salva_prog(stato='finito', fase='', comune='')


if __name__ == '__main__':
    # v2.14.0: un solo scaricatore alla volta (il giro della libreria e un lancio a mano non si sovrappongono)
    import fcntl
    _lk = open(os.path.join(DATI, '.libreria-pdf.lock'), 'w')
    try: fcntl.flock(_lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print('scarico PDF della libreria già in corso: esco senza fare nulla', flush=True); sys.exit(0)
    main()
