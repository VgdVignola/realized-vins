"""VinS Realized · Estrazione dati dalle fatture di energia elettrica (motore usato dal server 9003, fatture_server.py).

Ogni fornitore ha un MODELLO (file .json): come riconoscerlo e dove trovare ogni campo nel testo del PDF.
- Modelli di base: guida-tc/fatture_modelli/*.json (nel repository).
- Modelli creati o modificati dalla dashboard: <cartella fatture>/modelli/*.json (vincono su quelli di base con lo stesso nome);
  le versioni precedenti restano in <cartella fatture>/modelli/storico/.
Un campo del modello può essere:
  - una espressione regolare con un gruppo:  "Potenza impegnata\\s+([\\d,]+)\\s*kW"
  - oppure, più semplice:  {"dopo": "Potenza impegnata", "tipo": "numero"}   (tipi: numero, data, pod, piva, email, testo)
  - un campo che finisce con _2 si aggiunge in coda al campo senza _2 (es. indirizzo su due righe).
  - un campo 'fornitore' (modelli generici, es. copia della fattura elettronica) sostituisce il fornitore scritto nel modello.
Chiave facoltativa del modello 'dividi_per_pod': regola della riga dove comincia ogni utenza, per i PDF con tanti POD
(es. Audax, Cip Lombardia, Unica per tanti siti): ogni utenza diventa una riga a sé (estrai_tutti).
Se più modelli riconoscono la stessa fattura vince quello che trova più campi principali.
Il testo si legge con pdftotext -layout (pacchetto poppler-utils); se manca si usa PyMuPDF (meno preciso con le colonne).
Uso da riga di comando, per prova:  python3 fatture_estrai.py file1.pdf [file2.pdf ...]"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time

QUI = os.path.dirname(os.path.abspath(__file__))
MODELLI_BASE = os.path.join(QUI, 'fatture_modelli')
TOPONIMI = r"VIA|VIALE|PIAZZA|PIAZZALE|CORSO|CONTRADA|C\.DA|LOCALITA'?|LOCALITÀ|LOC\.|VICOLO|LARGO|STRADA|FRAZIONE|TRAVERSA|SALITA|RIONE|VICO|BORGO|PIAZZETTA"
TIPI = {'numero': r'([\d\.]*\d(?:,\d+)?)', 'data': r'(\d{2}/\d{2}/\d{4})', 'pod': r'(IT\d{3}E\d{8})', 'piva': r'(\d{11})',
        'email': r'(\S+@\S+)', 'testo': r'(.+?)(?:\s{2,}|$)'}
IMPOSTAZIONI_BASE = {'soglia_kw_bt': 30, 'oltre_soglia': 'BTA 6', 'tensione_mt_v': 1000, 'pot_disp_percento': 10, 'stima_consumo_parziale': True,
                     'iva_attesa': 22, 'iva_attesa_pod': {}}     # aliquota IVA attesa (%) per tutti i POD e per i singoli POD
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


CAMPI_PUNTEGGIO = ('pod', 'numero_fattura', 'data_fattura', 'cliente', 'potenza_impegnata', 'consumo_annuo', 'tensione', 'indirizzo_fornitura')


def riconosci(testo, M):
    """il modello che riconosce la fattura; se più modelli la riconoscono (es. bolletta 2026 e bolletta 2023 dello stesso fornitore,
    oppure la copia della fattura elettronica) vince quello che trova più campi principali (a parità, il primo come prima)"""
    trovati = []
    for m in M.values():
        try:
            if all(re.search(x, testo) for x in m['riconosci']): trovati.append(m)
        except re.error: continue
    if len(trovati) <= 1: return trovati[0] if trovati else None
    punti = lambda m: sum(1 for k, v in applica_campi(testo, m)[0].items() if v and k in CAMPI_PUNTEGGIO)
    return max(trovati, key=punti)


def dividi_per_pod(t, m):
    """fatture con più POD nello stesso PDF: il modello indica con 'dividi_per_pod' la riga dove comincia ogni POD.
    Ogni parte è il testo di quel POD seguito dalla prima pagina (numero, data, cliente valgono per tutti)."""
    rx = m.get('dividi_per_pod')
    if isinstance(rx, dict): rx = rx.get('inizio')
    if not rx: return [t]
    try: pos = [g.start() for g in re.finditer(rx, t, re.M)]
    except re.error: return [t]
    if len(pos) < 2: return [t]
    testa = t[:pos[0]]
    return [t[a:b] + '\n' + testa for a, b in zip(pos, pos[1:] + [len(t)])]


def estrai_tutti(t, M, imp, modello=None):
    """come estrai_testo, ma ritorna una lista: un elemento per ogni POD della fattura (di solito uno solo)"""
    m = modello or riconosci(t, M)
    parti = dividi_per_pod(t, m) if m and t.strip() else [t]
    if len(parti) == 1: return [estrai_testo(t, M, imp, modello=m)]
    R, visti = [], set()
    for p in parti:
        d = estrai_testo(p, M, imp, modello=m)
        if d.get('pod') and d['pod'] in visti: continue
        visti.add(d.get('pod')); R.append(d)
    for i, d in enumerate(R, 1):
        d['parte'], d['parti'] = i, len(R)
        d['note'].insert(0, f'fattura con {len(R)} POD: questo è il {i}°')
    return R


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
    s = str(s).strip().replace(' ', '').strip('.,;:')
    if ',' in s: s = s.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', s): s = s.replace('.', '')
    try: return float(s)
    except ValueError: return None


def indirizzo(s):
    """'VIA ROMA,SN - 00100, ESEMPIO (RM)' -> toponimo VIA, via ROMA, civico SN, citta Esempio, cap 00100, prov RM"""
    r = dict(toponimo='', via='', civico='', citta='', cap='', prov='')
    if not s: return r
    s = re.sub(r'\b99999\b', 'SNC', ' '.join(str(s).split()))     # alcuni fornitori scrivono 99999 al posto di «senza numero civico»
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


def data_iso(s):
    """'12/10/2026', '03.10.2025', '30-06-2026', '2025-07-03' -> '2026-10-12' ('' se non si capisce)"""
    s = str(s or '')
    g = re.search(r'\b(\d{4})-(\d{2})-(\d{2})\b', s)
    if g: return f'{g.group(1)}-{g.group(2)}-{g.group(3)}'
    g = re.search(r'\b(\d{2})[/.-](\d{2})[/.-](\d{4})\b', s)
    return f'{g.group(3)}-{g.group(2)}-{g.group(1)}' if g else ''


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
    # il fornitore è quello del modello; un modello generico (copia della fattura elettronica) può leggerlo dal testo con il campo 'fornitore'
    d.update(modello=m['_nome'] if '_nome' in m else m.get('fornitore'), modello_versione=m.get('versione', 1), fornitore=d.get('fornitore') or m['fornitore'])
    d['pods_nel_file'] = sorted(set(re.findall(r'IT\d{3}E\d{8}', t)))
    if len(d['pods_nel_file']) > 1: note.append('più POD nel file: ' + ', '.join(d['pods_nel_file']))
    d['kw_imp'] = num(d.get('potenza_impegnata')); d['kw_disp'] = num(d.get('potenza_disponibile'))
    tens_testo = d.get('tensione') or ''
    d['tensione'] = int(num(tens_testo)) if num(tens_testo) else None
    if d['tensione'] is None and tens_testo:     # «Bassa tensione Trifase», «Monofase», «Media tensione»: si usa il valore tipico
        for rx, v in ((r'media', 15000), (r'trifase', 380), (r'monofase', 220)):
            if re.search(rx, tens_testo, re.I): d['tensione'] = v; note.append(f'tensione {v} V dedotta da «{tens_testo.strip()}»'); break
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
    d['analisi'] = A = estrai_analisi(t, m)
    note += A.pop('_errori', [])
    fa = A.get('fasce_annue') or []
    if d['kwh'] is None and len(fa) == 3 and all(x is not None for x in fa):     # fattura che dà il consumo annuo solo per fasce
        d['kwh'] = int(round(sum(fa))); note.append('consumo annuo = somma F1+F2+F3 del consumo annuo in fattura')
    mens = A.get('mensile') or {}
    if mens:     # tabella mese per mese: somma F1+F2+F3 degli ultimi 12 mesi
        ult = sorted(mens)[-12:]
        tot = int(round(sum(sum(mens[k]['f'][:3]) for k in ult)))
        if len(ult) == 12:
            d['kwh_12_mesi'] = tot
            if d['kwh'] is None: d['kwh'] = tot; note.append('consumo annuo = somma degli ultimi 12 mesi della tabella mensile')
            elif abs(tot - d['kwh']) / max(tot, d['kwh'], 1) > 0.05:
                ver.add('kwh'); note.append(f"consumo annuo {d['kwh']} kWh diverso dalla somma degli ultimi 12 mesi ({tot} kWh)")
        elif d['kwh'] is None and imp['stima_consumo_parziale']:
            d['kwh'] = int(round(tot * 12 / len(ult))); ver.add('kwh')
            note.append(f'consumo annuo stimato: {tot} kWh in {len(ult)} mesi riportati a 12')
    k2 = num(d.get('consumo_annuo_controllo'))
    if k2 and d['kwh'] and abs(k2 - d['kwh']) / max(k2, d['kwh']) > 0.05:
        ver.add('kwh'); note.append(f"due consumi annui diversi in fattura: {d['kwh']} e {int(k2)} kWh (usato il primo)")
    v = d['tensione']
    d['fase'] = '' if not v else 'MONOFASE' if v < 300 else 'TRIFASE' if v < imp['tensione_mt_v'] else 'MEDIA TENSIONE'
    d['classe'] = classe(d['kw_imp'], v, d.get('tipologia'), imp)
    if d['kw_imp'] and d['kw_imp'] > imp['soglia_kw_bt'] and d['classe'] != 'MEDIA TENSIONE':
        ver.add('classe'); note.append(f"oltre {imp['soglia_kw_bt']} kW in bassa tensione: classe da confermare")
    d['iva'] = int(num(d['iva'])) if num(d.get('iva')) else None
    if not d.get('piva_cliente') and d.get('cf_cliente'):     # molti Comuni hanno solo il codice fiscale (numerico, 11 cifre)
        d['piva_cliente'] = d['cf_cliente']; ver.add('piva_cliente'); note.append('P.IVA del Comune non in fattura: usato il codice fiscale')
    d['comune'] = nome_comune(d.get('cliente'))
    d.update(indirizzo(d.get('indirizzo_fornitura')))
    if not d['citta'] and d['comune']: d['citta'] = d['comune']; note.append('città presa dal nome del Comune')
    d['data_iso'] = data_iso(d.get('data_fattura'))
    for k, et in (('pod', 'POD'), ('kwh', 'consumo annuo'), ('kw_imp', 'potenza impegnata'), ('tensione', 'tensione'),
                  ('numero_fattura', 'numero fattura'), ('data_iso', 'data fattura'), ('comune', 'Comune'), ('piva_cliente', 'P.IVA del Comune')):
        if d.get(k) in (None, ''): ver.add(k); note.append(f'manca {et}')
    d['note'], d['verifica'] = note, sorted(ver)
    d['stato'] = 'rosso' if not d.get('pod') or not d['comune'] else 'giallo' if ver else 'verde'
    return d


MESI_IT = {'gen': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'mag': 5, 'giu': 6, 'lug': 7, 'ago': 8, 'set': 9, 'ott': 10, 'nov': 11, 'dic': 12}


def mese_iso(s):
    """'Settembre 26', 'ottobre/2026', 'Ott. 2026', 'GIU. 2026', 'apr-26', 'Aprile 2026' -> '2026-09' (None se non si capisce)"""
    g = re.search(r'([A-Za-zÀ-ú]{3})[A-Za-zÀ-ú]*\.?\s*[-/ ]\s*(\d{4}|\d{2})\b', str(s or ''))
    if not g or g.group(1).lower() not in MESI_IT: return None
    a = int(g.group(2)); a = a + 2000 if a < 100 else a
    return f'{a}-{MESI_IT[g.group(1).lower()]:02d}'


def _trova(rx, t, tutti=False):
    """valore (o lista di valori) di una regola: stringa, {'regex':..}, {'valore':..}"""
    if isinstance(rx, dict) and 'valore' in rx: return rx['valore']
    r = rx.get('regex') if isinstance(rx, dict) else rx
    if not r: return None
    if tutti: return [g.group(1) for g in re.finditer(r, t, re.M)]
    g = re.search(r, t, re.M)
    return g.group(1) if g else None


def estrai_analisi(t, m):
    """dati per il foglio delle migliorie e la simulazione: consumi e potenze mese per mese, reattiva, parametri del prezzo"""
    a = m.get('analisi') or {}; R = {'_errori': []}
    try:
        if a.get('mensile'):
            M = {}
            for g in re.finditer(a['mensile'], t, re.M):
                k = mese_iso(g.group('mese'))
                if not k or k in M: continue
                gd = g.groupdict()
                M[k] = {'f': [num(gd.get(x)) or 0 for x in ('f1', 'f2', 'f3')], 'r': [num(gd.get(x)) or 0 for x in ('r1', 'r2', 'r3')] if gd.get('r1') is not None else None,
                        'pmax': num(gd.get('pmax')), 'stimato': bool(re.match(r'stim', gd.get('tipo') or '', re.I))}
            R['mensile'] = M
        if a.get('potenza_mensile'):
            P = {}
            for g in re.finditer(a['potenza_mensile'], t, re.M):
                k = mese_iso(g.group('mese'))
                if k and k not in P: P[k] = num(g.group('pmax'))
            R['pmax_mensile'] = P
        pm = [v['pmax'] for k, v in sorted((R.get('mensile') or {}).items())[-12:] if v.get('pmax') is not None]
        pm += list((R.get('pmax_mensile') or {}).values())[:12]
        if a.get('potenza_lista'):
            x = _trova(a['potenza_lista'], t)
            if x: pm += [num(v) for v in re.findall(r'\d+(?:,\d+)?', x)][-12:]
        if pm:
            R['pmax_12'] = max(pm); R['pmax_n'] = len(pm)
            if max(pm) <= 1: R['_errori'].append('potenza massima prelevata ≤ 1 kW (arrotondata in fattura): non utile per la taratura')
        if a.get('fasce_annue'):
            g = re.search(a['fasce_annue'], t, re.M)
            if g: R['fasce_annue'] = [num(g.group(i)) for i in (1, 2, 3)]
        if a.get('cosfi_lista'):
            v = [num(x) for g in re.finditer(a['cosfi_lista'], t, re.M) for x in g.groups() if x and x != '-']
            v = [x for x in v if x and 0 < x <= 1]
            if v: R['cosfi'] = round(sum(v) / len(v), 3)
        if a.get('iva_importi'):      # IVA in euro e imponibile del riepilogo IVA: aliquota effettiva = IVA / imponibile
            G = list(re.finditer(a['iva_importi'], t, re.M | re.I))
            imp, iva = sum(num(g.group('imp')) or 0 for g in G), sum(num(g.group('iva')) or 0 for g in G)
            if G and imp:
                R['iva_imponibile'], R['iva_euro'], R['iva_effettiva'] = round(imp, 2), round(iva, 2), round(iva / imp * 100, 1)
        for k in ('reattiva_euro', 'reattiva_immessa_kvarh', 'reattiva_periodo_kvarh', 'kwh_periodo', 'prezzo_medio_vendita'):
            if a.get(k): R[k] = num(_trova(a[k], t))
        if a.get('periodo_fattura'):
            p = _trova(a['periodo_fattura'], t) or ''
            R['mesi_fattura'] = sorted({x for x in (mese_iso(y) for y in re.split(r'\s*[-/]\s*(?=[A-Za-z])', p)) if x})
            R['periodo_fattura'] = p
        if a.get('non_pagato'):
            x = _trova(a['non_pagato'], t)
            if x: R['non_pagato'] = num(x) if re.search(r'\d', x) else x
        if R.get('reattiva_periodo_kvarh') is not None and R.get('kwh_periodo'):
            R['cosfi'] = round(R['kwh_periodo'] / ((R['kwh_periodo'] ** 2 + R['reattiva_periodo_kvarh'] ** 2) ** 0.5), 3)
        mens = R.get('mensile') or {}
        if 'cosfi' not in R and mens and all(v.get('r') for v in mens.values()):
            ult = sorted(mens)[-12:]; P_ = sum(sum(mens[k]['f']) for k in ult); Q_ = sum(sum(mens[k]['r']) for k in ult)
            if P_: R['cosfi'] = round(P_ / ((P_ ** 2 + Q_ ** 2) ** 0.5), 3); R['reattiva_12_kvarh'] = Q_
        pz = a.get('prezzo') or {}
        if pz:
            Z = {'componenti': {}}
            tp = _trova(pz.get('tipo_prezzo'), t) or ''
            Z['tipo'] = 'MONORARIO' if re.search(r'monorar|F0', tp, re.I) else 'FASCE'
            Z['tipo_letto'] = tp
            mo = pz.get('moltiplicatore') or {'valore': 1}
            v = num(_trova(mo, t)) if not isinstance(_trova(mo, t), (int, float)) else _trova(mo, t)
            if v is not None:
                if isinstance(mo, dict) and mo.get('percento'): v = 1 + v / 100
                elif isinstance(mo, dict) and mo.get('piu_uno'): v = 1 + v
            Z['moltiplicatore'] = v
            al = pz.get('alfa')
            Z['alfa'] = (num(_trova(al, t)) or 0) if al else 0
            for nome, rx in (pz.get('componenti') or {}).items():
                if isinstance(rx, dict) and rx.get('somma_blocco'):
                    b = _trova(rx, t); Z['componenti'][nome] = round(sum(num(x) for x in re.findall(r'(?<![\d,])\d+,\d{6}(?!\d)', b or '')), 6) if b else None
                else:
                    # più mesi in fattura: vale l'ultimo valore (quello in corso); se i valori sono molto diversi si segnala
                    vs = [num(x) for x in _trova(rx, t, tutti=True) or [] if num(x) is not None]
                    Z['componenti'][nome] = vs[-1] if vs else None
                    if len(vs) > 1 and min(vs) > 0 and max(vs) / min(vs) > 5:
                        R['_errori'].append(f"{nome}: valori molto diversi tra i mesi della fattura ({', '.join(str(x) for x in vs)}), usato l'ultimo ({vs[-1]})")
            Z['quota_fissa_mese'] = num(_trova(pz.get('quota_fissa_mese'), t))
            Z['quota_potenza_rete'] = num(_trova(pz.get('quota_potenza_rete'), t))
            R['prezzo'] = Z
            manc = [k for k, x in Z['componenti'].items() if x is None] + [k for k in ('moltiplicatore', 'quota_fissa_mese') if Z.get(k) is None]
            if manc: R['_errori'].append('parametri del prezzo non trovati: ' + ', '.join(manc))
    except (re.error, IndexError, KeyError) as e:
        R['_errori'].append(f'regola di analisi non valida ({e})')
    return R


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
      for d in estrai_tutti(testo_pdf(f), M, imp):
        print(f"{d['stato']:6} {os.path.basename(f)[:40]:40} {d.get('comune','')[:14]:14} {d.get('pod')} kWh={d.get('kwh')} kW={d.get('kw_imp')}/{d.get('kw_disp')} "
              f"{d.get('tensione')}V {d.get('classe')} IVA={d.get('iva')} | {'; '.join(d['note'])}")
    n = len(sys.argv) - 1
    print(f'{n} file in {time.time()-t0:.1f}s ({n/max(time.time()-t0, 0.01):.1f} file/s)')
