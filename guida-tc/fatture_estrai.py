"""VinS Realized · Estrazione dati dalle fatture di energia elettrica (motore usato dal server 9003, fatture_server.py).

Ogni fornitore ha un MODELLO (file .json): come riconoscerlo e dove trovare ogni campo nel testo del PDF.
- Modelli di base: guida-tc/fatture_modelli/*.json (nel repository).
- Modelli creati o modificati dalla dashboard: <cartella fatture>/modelli/*.json (vincono su quelli di base con lo stesso nome);
  le versioni precedenti restano in <cartella fatture>/modelli/storico/.
Un campo del modello può essere:
  - una espressione regolare con un gruppo:  "Potenza impegnata\\s+([\\d,]+)\\s*kW"
  - oppure, più semplice:  {"dopo": "Potenza impegnata", "tipo": "numero"}   (tipi: numero, data, pod, piva, email, testo)
  - un campo che finisce con _2 si aggiunge in coda al campo senza _2 (es. indirizzo su due righe).
Il testo si legge con pdftotext -layout (pacchetto poppler-utils); se manca si usa PyMuPDF (meno preciso con le colonne).
Uso da riga di comando, per prova:  python3 fatture_estrai.py file1.pdf [file2.pdf ...]"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time

QUI = os.path.dirname(os.path.abspath(__file__))
MODELLI_BASE = os.path.join(QUI, 'fatture_modelli')
TOPONIMI = r"VIA|VIALE|PIAZZA|PIAZZALE|CORSO|CONTRADA|C\.DA|LOCALITA'?|LOCALITÀ|LOC\.|VICOLO|LARGO|STRADA|FRAZIONE|TRAVERSA|SALITA|RIONE|VICO|BORGO|PIAZZETTA"
TIPI = {'numero': r'([\d\.]*\d(?:,\d+)?)', 'data': r'(\d{2}/\d{2}/\d{4})', 'pod': r'(IT\d{3}E\d{8})', 'piva': r'(\d{11})',
        'email': r'(\S+@\S+)', 'testo': r'(.+?)(?:\s{2,}|$)'}
IMPOSTAZIONI_BASE = {'soglia_kw_bt': 30, 'oltre_soglia': 'BTA 6', 'tensione_mt_v': 1000, 'pot_disp_percento': 10, 'stima_consumo_parziale': True}
CAMPI_SPECIALI = ('consumo_mensile',)   # regola con 4 gruppi (mese, F1, F2, F3): si sommano gli ultimi 12 mesi
CAMPI_CORREGGIBILI = ('comune', 'pod', 'kwh', 'kw_imp', 'kw_disp', 'tensione', 'fase', 'classe', 'iva', 'toponimo', 'via', 'civico', 'citta', 'cap', 'prov',
                      'numero_fattura', 'data_fattura', 'piva_cliente', 'pec')


# ---------- cartelle ----------
def cartella_fatture():
    """FATTURE_DIR (da vins.env) > C:\\Realized\\Libreria\\Fatture visto da WSL > guida-tc/dati/fatture"""
    for c in (os.environ.get('FATTURE_DIR'), '/mnt/c/Realized/Libreria/Fatture'):
        if c and os.path.isdir(c): return c
    return os.path.join(QUI, 'dati', 'fatture')


def leggi_json(p, base=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except Exception: return base


def scrivi_json(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(x, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def impostazioni(cart):
    return IMPOSTAZIONI_BASE | (leggi_json(os.path.join(cart, 'impostazioni.json'), {}) or {})


# ---------- modelli ----------
def modelli(cart):
    """dict nome -> modello; quelli salvati dalla dashboard vincono su quelli di base"""
    M = {}
    for d, origine in ((MODELLI_BASE, 'base'), (os.path.join(cart, 'modelli'), 'tuo')):
        for f in sorted(glob.glob(os.path.join(d, '*.json'))):
            m = leggi_json(f)
            if isinstance(m, dict) and m.get('riconosci') and m.get('campi'):
                n = os.path.splitext(os.path.basename(f))[0]
                M[n] = m | {'_nome': n, '_origine': origine}
    return M


def salva_modello(cart, nome, m):
    nome = re.sub(r'[^a-z0-9_-]', '_', nome.lower()).strip('_') or 'nuovo'
    d = os.path.join(cart, 'modelli'); p = os.path.join(d, nome + '.json')
    prec = leggi_json(p) or leggi_json(os.path.join(MODELLI_BASE, nome + '.json'))
    if prec:   # la versione di prima non si perde
        scrivi_json(os.path.join(d, 'storico', f"{nome}_v{prec.get('versione', 1)}_{time.strftime('%Y%m%d-%H%M%S')}.json"), prec)
        m['versione'] = int(prec.get('versione', 1)) + 1
    m = {k: v for k, v in m.items() if not k.startswith('_')}
    m['salvato'] = time.strftime('%Y-%m-%d %H:%M')
    scrivi_json(p, m)
    return nome


def regex_campo(spec):
    if isinstance(spec, str): return spec
    if isinstance(spec, dict):
        if spec.get('regex'): return spec['regex']
        if spec.get('dopo'):
            return re.escape(spec['dopo']).replace(r'\ ', r'\s+') + r'[\s:]*' + TIPI.get(spec.get('tipo') or 'testo', TIPI['testo'])
    return None


def riconosci(testo, M):
    for m in M.values():
        try:
            if all(re.search(x, testo) for x in m['riconosci']): return m
        except re.error: continue
    return None


# ---------- lettura ----------
def testo_pdf(pdf):
    if shutil.which('pdftotext'):
        r = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, timeout=120)
        if r.returncode == 0: return r.stdout
    try:
        import fitz
        with fitz.open(pdf) as doc: return '\n'.join(p.get_text('text') for p in doc)
    except Exception as e:
        return ''


def impronta(pdf):
    h = hashlib.sha256()
    with open(pdf, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def num(s):
    if s is None: return None
    s = str(s).strip().replace(' ', '')
    if ',' in s: s = s.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', s): s = s.replace('.', '')
    try: return float(s)
    except ValueError: return None


def indirizzo(s):
    """'VIA ROMA,SN - 00100, ESEMPIO (RM)' -> toponimo VIA, via ROMA, civico SN, citta Esempio, cap 00100, prov RM"""
    r = dict(toponimo='', via='', civico='', citta='', cap='', prov='')
    if not s: return r
    s = ' '.join(str(s).split())
    m = re.search(r'\b(\d{5})\b', s)
    if m:
        r['cap'] = m.group(1); prima, dopo = s[:m.start()], s[m.end():].strip(' ,-')
        p = re.search(r'\(?\b([A-Z]{2})\)?\s*$', dopo)
        if p: r['prov'] = p.group(1); dopo = dopo[:p.start()]
        r['citta'] = dopo.strip(' ,-').title()
    else: prima = s
    prima = prima.strip(' ,-')
    c = re.search(r'[\s,]+(SNC|SN|S\.N\.C\.?|S\.N\.|\d+\s?[A-Z]?(?:/\w+)?)\s*$', prima, re.I)
    if c: r['civico'] = c.group(1).upper(); prima = prima[:c.start()]
    prima = prima.strip(' ,-')
    t = re.match(rf'({TOPONIMI})\s+', prima, re.I)
    if t: r['toponimo'] = t.group(1).upper(); prima = prima[t.end():]
    r['via'] = prima.strip().upper()
    return r


def classe(kw, tensione, tipologia, imp):
    """classe utenza del modulo EE: BTA 1-6 dalla potenza impegnata, BTIP per illuminazione pubblica, MEDIA TENSIONE dalla tensione"""
    if tensione and tensione >= imp['tensione_mt_v']: return 'MEDIA TENSIONE'
    if tipologia and re.search(r'illumin', tipologia, re.I): return 'BTIP'
    if kw is None: return ''
    if kw > imp['soglia_kw_bt']: return imp['oltre_soglia']
    for lim, c in ((1.5, 'BTA 1'), (3, 'BTA 2'), (6, 'BTA 3'), (10, 'BTA 4'), (15, 'BTA 5')):
        if kw <= lim + 1e-9: return c
    return 'BTA 6'


def nome_comune(cliente):
    c = re.sub(r'(?i)\s+ente morale$', '', re.sub(r'(?i)^\s*comune\s+di\s+', '', cliente or '')).strip()
    return ' '.join(w.capitalize() if len(w) > 2 or i == 0 else w.lower() for i, w in enumerate(c.split())) if c else ''


def applica_campi(t, m):
    d, err = {}, []
    for k, spec in m['campi'].items():
        if k in CAMPI_SPECIALI: continue
        rx = regex_campo(spec)
        if not rx: continue
        try: g = re.search(rx, t, re.M)
        except re.error as e: err.append(f'{k}: regola non valida ({e})'); continue
        d[k] = (g.group(1) if g.groups() else g.group(0)).strip() if g else None
    for k in [k for k in d if k.endswith('_2')]:
        if d[k]: d[k[:-2]] = ((d.get(k[:-2]) or '') + ' ' + d[k]).strip()
    return d, err


def estrai_testo(t, M, imp, modello=None):
    """dal testo di una fattura ai dati per il modulo EE (M = tutti i modelli, oppure modello = uno solo da usare).
    Ritorna dict con 'stato' verde/giallo/rosso, 'note', 'verifica'."""
    m = modello or riconosci(t, M)
    if not t.strip(): return {'stato': 'rosso', 'note': ['PDF senza testo (scansione?): serve OCR'], 'verifica': []}
    if not m: return {'stato': 'rosso', 'note': ['fornitore non riconosciuto: crea un modello'], 'verifica': [],
                      'pods_nel_file': sorted(set(re.findall(r'IT\d{3}E\d{8}', t)))}
    d, err = applica_campi(t, m)
    note, ver = list(err), set()
    d.update(modello=m['_nome'] if '_nome' in m else m.get('fornitore'), modello_versione=m.get('versione', 1), fornitore=m['fornitore'])
    d['pods_nel_file'] = sorted(set(re.findall(r'IT\d{3}E\d{8}', t)))
    if len(d['pods_nel_file']) > 1: note.append('più POD nel file: ' + ', '.join(d['pods_nel_file']))
    d['kw_imp'] = num(d.get('potenza_impegnata')); d['kw_disp'] = num(d.get('potenza_disponibile'))
    d['tensione'] = int(num(d['tensione'])) if num(d.get('tensione')) else None
    if d['kw_disp'] is None and d['kw_imp'] is not None:
        if d['kw_imp'] <= imp['soglia_kw_bt']:
            d['kw_disp'] = round(d['kw_imp'] * (1 + imp['pot_disp_percento'] / 100), 2)
            note.append(f"potenza disponibile stimata: impegnata +{imp['pot_disp_percento']}%")
        else: note.append('potenza disponibile non indicata in fattura')
        ver.add('kw_disp')
    d['kwh'] = num(d.get('consumo_annuo'))
    if d['kwh'] is None and d.get('consumo_da_inizio') and imp['stima_consumo_parziale']:
        per = re.findall(r'(\d{2})/(\d{2})/(\d{4})', d.get('periodo_consumo_annuo') or '')
        if len(per) == 2:
            mesi = (int(per[1][2]) - int(per[0][2])) * 12 + int(per[1][1]) - int(per[0][1]) + 1
            if mesi > 0:
                d['kwh'] = num(d['consumo_da_inizio']) * 12 / mesi; ver.add('kwh')
                note.append(f"consumo annuo stimato: {d['consumo_da_inizio']} kWh in {mesi} mesi riportati a 12")
    if d['kwh'] is not None: d['kwh'] = int(round(d['kwh']))
    rx = regex_campo(m['campi'].get('consumo_mensile'))
    if rx:     # tabella mese per mese: somma F1+F2+F3 degli ultimi 12 mesi (i più recenti, senza ripetizioni)
        mesi = {}
        try:
            for g in re.finditer(rx, t, re.M):
                if g.group(1) not in mesi and len(mesi) < 12: mesi[' '.join(g.group(1).split())] = [num(g.group(i)) or 0 for i in (2, 3, 4)]
        except (re.error, IndexError) as e: note.append(f'consumo_mensile: regola non valida ({e})')
        if len(mesi) == 12:
            d['f1'], d['f2'], d['f3'] = (int(round(sum(v[i] for v in mesi.values()))) for i in range(3))
            d['kwh_12_mesi'] = d['f1'] + d['f2'] + d['f3']
            if d['kwh'] is None: d['kwh'] = d['kwh_12_mesi']; note.append('consumo annuo = somma degli ultimi 12 mesi della tabella mensile')
            elif abs(d['kwh_12_mesi'] - d['kwh']) / max(d['kwh_12_mesi'], d['kwh'], 1) > 0.05:
                ver.add('kwh'); note.append(f"consumo annuo {d['kwh']} kWh diverso dalla somma degli ultimi 12 mesi ({d['kwh_12_mesi']} kWh)")
        elif mesi: note.append(f'tabella mensile con solo {len(mesi)} mesi: controllo del consumo annuo non possibile')
    k2 = num(d.get('consumo_annuo_controllo'))
    if k2 and d['kwh'] and abs(k2 - d['kwh']) / max(k2, d['kwh']) > 0.05:
        ver.add('kwh'); note.append(f"due consumi annui diversi in fattura: {d['kwh']} e {int(k2)} kWh (usato il primo)")
    v = d['tensione']
    d['fase'] = '' if not v else 'MONOFASE' if v < 300 else 'TRIFASE' if v < imp['tensione_mt_v'] else 'MEDIA TENSIONE'
    d['classe'] = classe(d['kw_imp'], v, d.get('tipologia'), imp)
    if d['kw_imp'] and d['kw_imp'] > imp['soglia_kw_bt'] and d['classe'] != 'MEDIA TENSIONE':
        ver.add('classe'); note.append(f"oltre {imp['soglia_kw_bt']} kW in bassa tensione: classe da confermare")
    d['iva'] = int(num(d['iva'])) if num(d.get('iva')) else None
    d['comune'] = nome_comune(d.get('cliente'))
    d.update(indirizzo(d.get('indirizzo_fornitura')))
    if not d['citta'] and d['comune']: d['citta'] = d['comune']; note.append('città presa dal nome del Comune')
    g = re.search(r'(\d{2})/(\d{2})/(\d{4})', d.get('data_fattura') or '')
    d['data_iso'] = f'{g.group(3)}-{g.group(2)}-{g.group(1)}' if g else ''
    for k, et in (('pod', 'POD'), ('kwh', 'consumo annuo'), ('kw_imp', 'potenza impegnata'), ('tensione', 'tensione'),
                  ('numero_fattura', 'numero fattura'), ('data_iso', 'data fattura'), ('comune', 'Comune'), ('piva_cliente', 'P.IVA del Comune')):
        if d.get(k) in (None, ''): ver.add(k); note.append(f'manca {et}')
    d['note'], d['verifica'] = note, sorted(ver)
    d['stato'] = 'rosso' if not d.get('pod') or not d['comune'] else 'giallo' if ver else 'verde'
    return d


def nome_archivio(d):
    f = re.sub(r'[^\w]', '', (d.get('fornitore') or 'Fornitore').split()[0])
    n = re.sub(r'[^\w-]', '-', d.get('numero_fattura') or 'senza-numero')
    return f"{d.get('data_iso') or '0000-00-00'}_{f}_{d.get('pod') or 'senza-POD'}_{n}.pdf"


def cartella_archivio(d):
    c = re.sub(r'[\\/:*?"<>|]', '', d.get('comune') or '') or '_senza_comune'
    return os.path.join(c, (d.get('data_iso') or '0000')[:4], re.sub(r'[^\w]', '', (d.get('fornitore') or 'Fornitore').split()[0]))


if __name__ == '__main__':
    cart = cartella_fatture(); M = modelli(cart); imp = impostazioni(cart); t0 = time.time()
    for f in sys.argv[1:]:
        d = estrai_testo(testo_pdf(f), M, imp)
        print(f"{d['stato']:6} {os.path.basename(f)[:40]:40} {d.get('comune','')[:14]:14} {d.get('pod')} kWh={d.get('kwh')} kW={d.get('kw_imp')}/{d.get('kw_disp')} "
              f"{d.get('tensione')}V {d.get('classe')} IVA={d.get('iva')} | {'; '.join(d['note'])}")
    n = len(sys.argv) - 1
    print(f'{n} file in {time.time()-t0:.1f}s ({n/max(time.time()-t0, 0.01):.1f} file/s)')
