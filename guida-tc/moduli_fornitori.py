"""v1.15.0 — Moduli dei fornitori di energia: archivio, mappatura automatica dei campi PDF, compilazione singola e in serie.
Solo Python (regole fisse, nessun modello di linguaggio). Dati personali: solo quelli già in VinS (IndicePA, Interno); i campi mancanti restano vuoti.
Archivio: companybrain/08_Materiale/modulistica-fornitori/<FORNITORE>/<gestione>/ + dati/moduli-fornitori.json
"""
import base64, csv, io, json, os, re, time, zipfile

from pypdf import PdfReader, PdfWriter

B = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(B, 'dati', 'moduli-fornitori.json')
ARCH = os.path.join(os.path.dirname(B), 'companybrain', '08_Materiale', 'modulistica-fornitori')
USCITA = os.path.join(os.path.dirname(B), 'companybrain', '08_Materiale', 'uscita', 'moduli-compilati')
GESTIONI = ['01_Attivazione-subentro', '02_Voltura', '03_Variazioni-tecniche-POD', '04_Dati-catastali', '05_Reclami', '06_Qualita-commerciale', '07_Fiscale-IVA', '08_Recesso-disdetta', '09_Altro']

# dati VinS disponibili per la compilazione (chiave -> descrizione)
DATI = {
    'ente_ragione': 'Denominazione Ente (Comune di …)', 'ente_cf': 'Codice fiscale Ente', 'ente_piva': 'Partita IVA Ente',
    'ente_codice_univoco': 'Codice univoco fatturazione (IPA)', 'ente_pec': 'PEC Ente', 'ente_mail': 'E-mail Ente', 'ente_tel': 'Telefono Ente',
    'ente_indirizzo': 'Indirizzo sede', 'ente_civico': 'N. civico sede', 'ente_cap': 'CAP sede', 'ente_comune': 'Comune sede', 'ente_prov': 'Provincia sede',
    'firm_nome': 'Firmatario: nome e cognome', 'firm_qualita': 'Firmatario: in qualità di', 'firm_cf': 'Firmatario: codice fiscale',
    'firm_nascita_luogo': 'Firmatario: luogo di nascita', 'firm_nascita_data': 'Firmatario: data di nascita',
    'pod': 'POD', 'pdr': 'PDR', 'codice_cliente': 'Codice cliente', 'forn_indirizzo': 'Indirizzo fornitura', 'forn_civico': 'N. civico fornitura',
    'forn_cap': 'CAP fornitura', 'forn_comune': 'Comune fornitura', 'forn_prov': 'Provincia fornitura',
    'potenza_impegnata': 'Potenza impegnata (kW)', 'potenza_disponibile': 'Potenza disponibile (kW)', 'tensione': 'Tensione', 'consumo_annuo': 'Consumo annuo (kWh)',
    'data': 'Data di oggi', 'note': 'Note / motivazione',
}
# regole: parola nel nome del campo PDF -> chiave VinS (la prima che combacia)
REGOLE = [
    (r'^COD\.? ?FISCALE$', 'firm_cf'), (r'^CAP_3$', 'forn_cap'), (r'^COMUNE_3$', 'forn_comune'), (r'^PROV_3$', 'forn_prov'), (r'^N_3$', 'forn_civico'),
    (r'^CAP_2$', 'ente_cap'), (r'^COMUNE_2$', 'ente_comune'), (r'^PROV_2$', 'ente_prov'), (r'^N_2$', 'ente_civico'),
    (r'RAGIONE SOCIALE|DENOMINAZIONE|DELLA SOCIET', 'ente_ragione'), (r'CODICE DESTINATARIO|COD.*UNIVOCO|SDI', 'ente_codice_univoco'),
    (r'PARTITA IVA|P\.? ?IVA', 'ente_piva'), (r'^PEC', 'ente_pec'), (r'E-?MAIL', 'ente_mail'),
    (r'SEDE LEGALE|CON SEDE LEGALE IN VIA', 'ente_indirizzo'), (r'LEGALE RAPPRESENTANTE|NOME E COGNOME|SOTTOSCRITTO', 'firm_nome'),
    (r'IN QUALIT', 'firm_qualita'), (r'LUOGO DI NASCITA|COMUNE DI NASCITA', 'firm_nascita_luogo'), (r'DATA DI NASC', 'firm_nascita_data'),
    (r'COD(ICE)?\.? ?FISCALE', 'ente_cf'), (r'TELEFONO|CELLULARE', 'ente_tel'), (r'^POD', 'pod'), (r'^PDR', 'pdr'), (r'CODICE CLIENTE', 'codice_cliente'),
    (r'INDIRIZZO FORNITURA', 'forn_indirizzo'), (r'POTENZA IMPEGNATA', 'potenza_impegnata'), (r'POTENZA DISPONIBILE', 'potenza_disponibile'),
    (r'TENSIONE', 'tensione'), (r'CONSUMO', 'consumo_annuo'), (r'^DATA$|^DATA FIRMA', 'data'),
    (r'^CAP$', 'ente_cap'), (r'^COMUNE$', 'ente_comune'), (r'^PROV', 'ente_prov'), (r'^N$', 'ente_civico'),
]


def _reg():
    if os.path.exists(REG):
        return json.load(open(REG))
    return {'fornitori': {}, 'modelli': []}


def _salva_reg(r):
    os.makedirs(os.path.dirname(REG), exist_ok=True)
    json.dump(r, open(REG, 'w'), ensure_ascii=False, indent=1)


def _slug(s):
    return re.sub(r'[^A-Za-z0-9]+', '-', s or '').strip('-')[:60] or 'x'


PREFERITI = ['ECOENERGIA', 'AUDAX']   # sempre primi due, in quest'ordine (decisione di Vincenzo, 27/11/2026)


def _ordine_fornitori(f):
    pref = [k for k in PREFERITI if k in f]
    altri = sorted(k for k in f if k not in PREFERITI)
    return {k: {**f[k], 'preferito': (PREFERITI.index(k) + 1) if k in PREFERITI else None} for k in pref + altri}


def elenco():
    r = _reg()
    return {'fornitori': _ordine_fornitori(r['fornitori']), 'preferiti': PREFERITI, 'modelli': [{k: v for k, v in m.items() if k != 'campi'} | {'nCampi': len(m.get('campi', []))} for m in r['modelli']],
            'gestioni': GESTIONI, 'dati': DATI}


def fornitore(d):
    r = _reg(); fid = _slug(d.get('nome', '')).upper()
    if not d.get('nome'):
        return {'errore': 'nome del fornitore mancante'}
    r['fornitori'][fid] = {**r['fornitori'].get(fid, {}), **{k: (d.get(k) or '').strip() for k in ('nome', 'piva', 'email', 'pec', 'fax', 'telefono', 'sito', 'costo_pratica', 'note')}}
    os.makedirs(os.path.join(ARCH, fid), exist_ok=True)
    _salva_reg(r); return {'ok': True, 'id': fid}


def campi_pdf(path):
    rd = PdfReader(path); out = []
    for pi, pg in enumerate(rd.pages):
        for a in pg.get('/Annots') or []:
            a = a.get_object()
            if a.get('/Subtype') != '/Widget':
                continue
            par = a.get('/Parent'); nome = a.get('/T') or (par.get_object().get('/T') if par else None)
            if not nome:
                continue
            ft = a.get('/FT') or (par.get_object().get('/FT') if par else None)
            stati = [str(k) for k in ((a.get('/AP') or {}).get('/N') or {}).keys() if str(k) != '/Off'] if ft == '/Btn' else []
            out.append({'nome': str(nome), 'tipo': 'casella' if ft == '/Btn' else 'testo', 'pagina': pi + 1, 'stati': stati})
    vist, L = set(), []
    for c in out:
        if c['nome'] not in vist:
            vist.add(c['nome']); L.append(c)
    return L


def mappa_auto(campi):
    m = {}
    for c in campi:
        n = c['nome'].upper().replace('À', 'A')
        if c['tipo'] == 'casella':
            m[c['nome']] = ''; continue
        m[c['nome']] = next((k for rx, k in REGOLE if re.search(rx, n)), '')
        if re.search(r'DATA|LETTURA|MESE|ANNO|GIORNO', n) and m[c['nome']] in ('pod', 'pdr'): m[c['nome']] = ''   # es. POD_dataLettura_giorno (Iren)
    return m


def carica_modello(fid, gestione, nome_file, b64, titolo='', versione=''):
    r = _reg()
    if fid not in r['fornitori']:
        return {'errore': 'fornitore sconosciuto: aggiungilo prima'}
    dati = base64.b64decode(b64.split(',')[-1])
    if not dati.startswith(b'%PDF'):
        return {'errore': 'il file non è un PDF'}
    cart = os.path.join(ARCH, fid, gestione if gestione in GESTIONI else '09_Altro'); os.makedirs(cart, exist_ok=True)
    tmp = os.path.join(cart, '_tmp.pdf'); open(tmp, 'wb').write(dati)
    try:
        info = PdfReader(tmp).metadata or {}
        v = versione or str(info.get('/ModDate') or info.get('/CreationDate') or '')[2:10]
        v = f'{v[:4]}-{v[4:6]}-{v[6:8]}' if re.match(r'^\d{8}$', v) else (v or time.strftime('%Y-%m-%d'))
        campi = campi_pdf(tmp)
    except Exception as e:
        os.remove(tmp); return {'errore': 'PDF non leggibile: %s' % e}
    base = _slug(titolo or os.path.splitext(nome_file)[0]).lower()
    dest = os.path.join(cart, f"{time.strftime('%Y-%m-%d')}_{fid.lower()}_{base}_v{v}.pdf"); os.replace(tmp, dest)
    mid = f'{fid}:{base}:v{v}'
    for m in r['modelli']:                                    # versione precedente dello stesso modello: superata, e ne eredito la mappatura
        if m['fornitore'] == fid and m['base'] == base and m['versione'] != v and m.get('stato') == 'attivo':
            m['stato'] = 'superato'; prec = m.get('mappa', {})
            break
    else:
        prec = {}
    auto = mappa_auto(campi)
    mappa = {k: prec.get(k, auto.get(k, '')) for k in auto}
    nuovi = [k for k in auto if k not in prec] if prec else []
    r['modelli'] = [m for m in r['modelli'] if m['id'] != mid] + [{'id': mid, 'fornitore': fid, 'gestione': gestione, 'base': base, 'titolo': titolo or base,
        'versione': v, 'file': os.path.relpath(dest, ARCH), 'campi': campi, 'mappa': mappa, 'convalidato': False, 'stato': 'attivo',
        'senzaCampi': not campi, 'caricato': time.strftime('%Y-%m-%dT%H:%M')}]
    _salva_reg(r)
    return {'ok': True, 'id': mid, 'nCampi': len(campi), 'senzaCampi': not campi, 'campiNuovi': nuovi}


def modello(mid):
    return next((m for m in _reg()['modelli'] if m['id'] == mid), None)


def salva_mappa(mid, mappa, costanti=None):
    r = _reg()
    for m in r['modelli']:
        if m['id'] == mid:
            m['mappa'] = mappa; m['costanti'] = costanti or {}; m['convalidato'] = True; m['convalidatoIl'] = time.strftime('%Y-%m-%dT%H:%M')
            _salva_reg(r); return {'ok': True}
    return {'errore': 'modello non trovato'}


def dati_comune(q):
    R = json.load(open(os.path.join(B, 'dati', 'rubrica-comuni.json')))['comuni']
    q = (q or '').strip().lower()
    c = next((x for x in R if x.get('ipa', '').lower() == q), None) or next((x for x in R if x['nome'].lower() == q), None)
    if not c:
        return {}
    ind = c.get('indirizzo', ''); mm = re.match(r'^(.*?)[, ]+(\d+\w?)$', ind)
    sind = next((o['nome'] for o in c.get('organi', []) if o.get('carica') == 'Sindaco'), '') or (c.get('responsabileIPA') or {}).get('nome', '')
    return {'ipa': c['ipa'], 'ente_ragione': (c.get('denominazione') or 'Comune di ' + c['nome']).upper(), 'ente_cf': c.get('cf', ''),
            'ente_piva': c.get('piva', '') or c.get('cf', ''), 'ente_codice_univoco': c.get('codiceUnivoco', '') or c.get('cuf', ''),
            'ente_pec': c.get('pec', ''), 'ente_mail': c.get('mail', ''), 'ente_tel': c.get('telefono', ''),
            'ente_indirizzo': mm.group(1) if mm else ind, 'ente_civico': mm.group(2) if mm else '', 'ente_cap': c.get('cap', ''),
            'ente_comune': c['nome'], 'ente_prov': c.get('provincia', ''), 'firm_nome': sind, 'firm_qualita': 'Sindaco pro tempore / legale rappresentante' if sind else '',
            'forn_comune': c['nome'], 'forn_prov': c.get('provincia', ''), 'data': time.strftime('%d/%m/%Y')}


# ---------------- materiale da elaborare (testo incollato, file trascinati): solo regole Python ----------------
RX = {'pod': r'\bIT\d{3}E\d{7,9}\w?\b', 'pdr': r'\b\d{14}\b', 'ente_cf': r'\b\d{11}\b', 'firm_cf': r'\b[A-Z]{6}\d{2}[A-EHLMPRST]\d{2}[A-Z]\d{3}[A-Z]\b',
      'ente_pec': r'[\w.\-]+@(?:pec|legalmail|cert|postacert)[\w.\-]*\.\w+', 'ente_mail': r'[\w.\-]+@[\w\-]+\.[\w.\-]+',
      'potenza_impegnata': r'(?i)potenza\s+impegnata(?:\s*\(?kw\)?)?[\s:=]{0,5}(\d[\d.,]*)', 'potenza_disponibile': r'(?i)potenza\s+disponibile(?:\s*\(?kw\)?)?[\s:=]{0,5}(\d[\d.,]*)',
      'tensione': r'(?i)\b(BT|MT|AT)\b(?:\s*(monofase|trifase))?', 'consumo_annuo': r'(?i)consumo\s+annuo(?:\s*\(?kw\)?)?[\s:=]{0,5}(\d[\d.,]*)',
      'ente_codice_univoco': r'(?i)codice\s+(?:univoco|destinatario)\W{0,5}([A-Z0-9]{6,7})\b', 'codice_cliente': r'(?i)codice\s+cliente\W{0,5}(\w{5,15})'}


def _testo_file(nome, dati):
    n = nome.lower()
    try:
        if n.endswith('.pdf'):
            return '\n'.join((p.extract_text() or '') for p in PdfReader(io.BytesIO(dati)).pages[:20]), None
        if n.endswith(('.xlsx', '.xlsm')):
            import openpyxl
            ws = openpyxl.load_workbook(io.BytesIO(dati), data_only=True, read_only=True).worksheets[0]
            righe = [[('' if v is None else str(v)) for v in r] for r in ws.iter_rows(values_only=True)]
            return '\n'.join('\t'.join(r) for r in righe), righe
        if n.endswith(('.csv', '.txt', '.tsv')):
            t = dati.decode('utf-8-sig', 'ignore')
            if n.endswith(('.csv', '.tsv')):
                sep = '\t' if n.endswith('.tsv') or t.count('\t') > t.count(';') else (';' if t.count(';') >= t.count(',') else ',')
                return t, list(csv.reader(io.StringIO(t), delimiter=sep))
            return t, None
        if n.endswith('.docx'):
            import docx
            return '\n'.join(p.text for p in docx.Document(io.BytesIO(dati)).paragraphs), None
        if n.endswith('.eml'):
            import email
            m = email.message_from_bytes(dati); parti = [p.get_payload(decode=True) or b'' for p in m.walk() if p.get_content_type() == 'text/plain']
            return b'\n'.join(parti).decode('utf-8', 'ignore'), None
    except Exception as e:
        return 'ERRORE lettura %s: %s' % (nome, e), None
    return '', None


def _da_testo(t):
    out = {}
    for k, rx in RX.items():
        L = []
        for m in re.finditer(rx, t):
            v = (m.group(1) if m.groups() and m.group(1) else m.group(0)).strip()
            if k == 'tensione':
                v = ' '.join(x for x in m.groups() if x).upper()
            if k == 'ente_mail' and re.search(RX['ente_pec'], v):
                continue
            if v not in L:
                L.append(v)
        if L:
            out[k] = L
    return out


def _intest(h):
    h = h.strip().upper()
    for k, d in DATI.items():
        if h == k.upper() or h == d.upper():
            return k
    for rx, k in [(r'POD', 'pod'), (r'PDR', 'pdr'), (r'INDIRIZZO', 'forn_indirizzo'), (r'CIVICO|^N\.?$', 'forn_civico'), (r'CAP', 'forn_cap'),
                  (r'COMUNE|LOCALIT', 'forn_comune'), (r'PROV', 'forn_prov'), (r'IMPEGNATA|POTENZA', 'potenza_impegnata'), (r'DISPONIBILE', 'potenza_disponibile'),
                  (r'TENSIONE', 'tensione'), (r'CONSUMO|KWH', 'consumo_annuo'), (r'CLIENTE', 'codice_cliente'), (r'NOTE|MOTIV', 'note')]:
        if re.search(rx, h):
            return k
    return None


def materiale(testo='', files=None):
    """testo incollato e/o file (nome, base64): dati trovati e righe per la compilazione in serie (una per POD)"""
    tutto, righe, letti = [testo or ''], [], []
    for f in files or []:
        dati = base64.b64decode((f.get('b64') or '').split(',')[-1])
        t, tab = _testo_file(f.get('nome', ''), dati); tutto.append(t); letti.append({'nome': f.get('nome'), 'caratteri': len(t), 'righe': len(tab or [])})
        if tab and len(tab) > 1:
            col = [_intest(h) for h in tab[0]]
            if any(col):
                for r in tab[1:]:
                    d = {col[i]: r[i].strip() for i in range(min(len(col), len(r))) if col[i] and r[i].strip()}
                    if d:
                        righe.append(d)
    # testo incollato a tabella (copiato da Excel: colonne separate da tabulazione)
    if testo and '\t' in testo:
        L = [x.split('\t') for x in testo.strip().splitlines()]
        col = [_intest(h) for h in L[0]]
        if any(col):
            for r in L[1:]:
                d = {col[i]: r[i].strip() for i in range(min(len(col), len(r))) if col[i] and r[i].strip()}
                if d:
                    righe.append(d)
    trovati = _da_testo('\n'.join(tutto))
    if not righe and trovati.get('pod'):
        righe = [{'pod': p} for p in trovati['pod']]
    return {'trovati': trovati, 'righe': righe, 'file': letti, 'nota': 'Estratto con regole fisse (nessun modello AI): controllare prima di compilare.'}


# ---------------- compilazione ----------------
def _valori(m, dati):
    v = {}
    for campo, chiave in (m.get('mappa') or {}).items():
        if chiave and dati.get(chiave) not in (None, ''):
            v[campo] = str(dati[chiave])
    for campo, cost in (m.get('costanti') or {}).items():
        if cost not in (None, ''):
            v[campo] = str(cost)
    return v


def compila(mid, dati, cartella=None):
    m = modello(mid)
    if not m:
        return {'errore': 'modello non trovato'}
    val = _valori(m, dati)
    if m.get('coordinate'):                                      # v1.20.0: PDF senza campi → testo scritto sulle coordinate delle etichette
        cart = cartella or os.path.join(USCITA, time.strftime('%Y-%m-%d')); os.makedirs(cart, exist_ok=True)
        nome = f"{time.strftime('%Y-%m-%d')}_{m['fornitore'].lower()}_{_slug(m['gestione'])[3:]}-{_slug(m.get('base') or '')[:40]}_{_slug(dati.get('ente_comune') or dati.get('forn_comune') or 'ente')}_{_slug(dati.get('pod') or dati.get('pdr') or '')}.pdf".replace('__', '_')
        out = os.path.join(cart, nome); _compila_coordinate(m, val, out)
        mancanti = [c for c, k in (m.get('mappa') or {}).items() if k and not dati.get(k)]
        _registra(m, dati, out); return {'ok': True, 'file': out, 'compilati': sum(1 for x in val.values() if str(x).strip()), 'mancanti': mancanti, 'coordinate': True}
    if m.get('editabileDa'):                                    # v1.21.0: nostra versione editabile → compilo con PyMuPDF (aspetto dei campi generato)
        import fitz
        cart = cartella or os.path.join(USCITA, time.strftime('%Y-%m-%d')); os.makedirs(cart, exist_ok=True)
        nome = f"{time.strftime('%Y-%m-%d')}_{m['fornitore'].lower()}_{_slug(m['gestione'])[3:]}-{_slug(m.get('base') or '')[:40]}_{_slug(dati.get('ente_comune') or dati.get('forn_comune') or 'ente')}_{_slug(dati.get('pod') or dati.get('pdr') or '')}.pdf".replace('__', '_')
        out = os.path.join(cart, nome); doc = fitz.open(os.path.join(ARCH, m['file'])); n_ = 0
        for pg in doc:
            for w in pg.widgets() or []:
                v = val.get(w.field_name)
                if v is None or not str(v).strip(): continue
                if w.field_type == fitz.PDF_WIDGET_TYPE_CHECKBOX: w.field_value = str(v).lower() in ('1', 'si', 'sì', 'x', 'true', 'on', 'yes')
                elif (m.get('mappa') or {}).get(w.field_name) in CODICI and _a_caselle(pg, w, str(v)):
                    w.field_value = ''; w.update(); n_ += 1; continue      # v1.24.0: P.IVA, CF, POD, PDR scritti una cifra per casella
                else: w.field_value = str(v); w.text_fontsize = max(5.5, min(9, (w.rect.width - 2) / (0.52 * max(len(str(v)), 1)), w.rect.height - 2))
                w.update(); n_ += 1
        doc.save(out, garbage=3, deflate=True); doc.close()
        mancanti = [c for c, k in (m.get('mappa') or {}).items() if k and not dati.get(k)]
        _registra(m, dati, out); return {'ok': True, 'file': out, 'compilati': n_, 'mancanti': mancanti}
    if m.get('senzaCampi'):
        return {'errore': 'Il modello è un PDF senza campi compilabili e non ha ancora le posizioni: va preparato (prepara_coordinate).'}
    rd = PdfReader(os.path.join(ARCH, m['file'])); w = PdfWriter(); w.append(rd)
    caselle = {c['nome']: c for c in m['campi'] if c['tipo'] == 'casella'}
    testo = {k: x for k, x in val.items() if k not in caselle}
    for pg in w.pages:
        try:
            w.update_page_form_field_values(pg, testo, auto_regenerate=False)
        except Exception:
            pass
        for a in pg.get('/Annots') or []:                    # caselle: valore = stato «on» se la costante è vera
            a = a.get_object(); n = str(a.get('/T') or (a.get('/Parent').get_object().get('/T') if a.get('/Parent') else ''))
            if n in caselle and str(val.get(n, '')).lower() in ('1', 'si', 'sì', 'x', 'true', 'on', 'yes') and caselle[n]['stati']:
                from pypdf.generic import NameObject
                st = NameObject(caselle[n]['stati'][0]); a[NameObject('/V')] = st; a[NameObject('/AS')] = st
    w.set_need_appearances_writer(True)
    cart = cartella or os.path.join(USCITA, time.strftime('%Y-%m-%d')); os.makedirs(cart, exist_ok=True)
    nome = f"{time.strftime('%Y-%m-%d')}_{m['fornitore'].lower()}_{_slug(m['gestione'])[3:]}-{_slug(m.get('base') or '')[:40]}_{_slug(dati.get('ente_comune') or dati.get('forn_comune') or 'ente')}_{_slug(dati.get('pod') or dati.get('pdr') or '')}.pdf".replace('__', '_')
    out = os.path.join(cart, nome); w.write(out)
    mancanti = [c for c, k in (m.get('mappa') or {}).items() if k and not dati.get(k)]
    _registra(m, dati, out)
    return {'ok': True, 'file': out, 'compilati': len(val), 'mancanti': mancanti}


def serie(mid, comune, righe, comuni_dati=None):
    base = dati_comune(comune) if comune else {}
    if comuni_dati:
        base.update({k: v for k, v in comuni_dati.items() if v})
    cart = os.path.join(USCITA, time.strftime('%Y-%m-%d') + '_serie_' + _slug(base.get('ente_comune') or 'serie') + time.strftime('_%H%M%S'))
    esiti = []
    for i, r in enumerate(righe, 1):
        e = compila(mid, {**base, **{k: v for k, v in r.items() if v}}, cart); e['riga'] = i; e['pod'] = r.get('pod', ''); esiti.append(e)
    zp = cart + '.zip'
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for e in esiti:
            if e.get('file'):
                z.write(e['file'], os.path.basename(e['file']))
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Riepilogo'
    ws.append(['Riga', 'POD', 'File', 'Campi compilati', 'Campi mancanti'])
    for e in esiti:
        ws.append([e['riga'], e['pod'], os.path.basename(e.get('file', '')), e.get('compilati', 0), ', '.join(e.get('mancanti', []))])
    wb.save(cart + '_riepilogo.xlsx')
    return {'ok': True, 'n': len(esiti), 'cartella': cart, 'zip': zp, 'riepilogo': cart + '_riepilogo.xlsx', 'esiti': esiti}


def _registra(m, dati, out):
    f = os.path.join(B, 'dati', 'moduli-pratiche.json')
    L = json.load(open(f)) if os.path.exists(f) else []
    L.append({'quando': time.strftime('%Y-%m-%dT%H:%M'), 'modello': m['id'], 'gestione': m['gestione'], 'comune': dati.get('ente_comune', ''),
              'ipa': dati.get('ipa', ''), 'pod': dati.get('pod', ''), 'file': out, 'stato': 'bozza'})
    json.dump(L, open(f, 'w'), ensure_ascii=False, indent=1)


def pratiche():
    f = os.path.join(B, 'dati', 'moduli-pratiche.json')
    return json.load(open(f)) if os.path.exists(f) else []


def stato_pratica(i, stato):
    L = pratiche()
    if 0 <= i < len(L) and stato in ('bozza', 'firmata', 'inviata', 'evasa', 'annullata'):
        L[i]['stato'] = stato; L[i]['statoIl'] = time.strftime('%Y-%m-%dT%H:%M')
        json.dump(L, open(os.path.join(B, 'dati', 'moduli-pratiche.json'), 'w'), ensure_ascii=False, indent=1); return {'ok': True}
    return {'errore': 'pratica o stato non valido'}


def importa_ecoenergia():
    """primo caricamento: i moduli ECOENERGIA già scaricati in _originali"""
    fornitore({'nome': 'ECOENERGIA', 'piva': '09118690966', 'email': 'clienti@ecoenergia.com', 'fax': '02 87183553', 'telefono': '02 80886873',
               'sito': 'https://www.ecoenergia.com/documentazione/', 'costo_pratica': '45,45 € + IVA a pratica tecnica', 'note': 'ECOENERGIA S.r.l., via San Raffaele 1, 20121 Milano'})
    o = os.path.join(ARCH, 'ECOENERGIA', '_originali')
    M = [('EE-Subentro-Altri-Usi.pdf', '01_Attivazione-subentro', 'subentro-luce-altri-usi'), ('EE-Subentro-Altri-usi-gas.pdf', '01_Attivazione-subentro', 'subentro-gas-altri-usi'),
         ('EE-Voltura-Altri-usi.pdf', '02_Voltura', 'voltura-luce-gas-altri-usi'), ('EE-Modulo-variazioni-tecniche.pdf', '03_Variazioni-tecniche-POD', 'variazioni-tecniche'),
         ('EE-02_02_modulo-dati-catastali.pdf', '04_Dati-catastali', 'dati-catastali-luce'), ('Modulo-di-Reclamo.pdf', '05_Reclami', 'modulo-reclamo'),
         ('IVARidottaEE.pdf', '07_Fiscale-IVA', 'iva-ridotta-luce')]
    esiti = []
    for f, g, t in M:
        p = os.path.join(o, f)
        if os.path.exists(p):
            esiti.append(carica_modello('ECOENERGIA', g, f, base64.b64encode(open(p, 'rb').read()).decode(), t))
    return esiti


def importa_audax():
    """AUDAX ENERGIA S.r.l. — moduli pubblici trovati su audaxenergy.it il 27/11/2026.
    NOTA: subentro/voltura/variazioni tecniche POD non risultano scaricabili pubblicamente (gestiti da operatore/app):
    verificare con il servizio clienti se servono per una pratica PA."""
    fornitore({'nome': 'AUDAX', 'piva': '10027190015', 'email': 'reclami@audaxrenewables.it', 'pec': 'audaxenergia@pec.audaxenergia.it',
               'telefono': '800 595 455', 'sito': 'https://www.audaxenergy.it', 'note': 'AUDAX ENERGIA S.r.l., Corso Enrico Tazzoli 235, 10137 Torino (TO), REA TO-1099939'})
    o = os.path.join(ARCH, 'AUDAX', '_originali')
    M = [('reclamo-richiesta-info-letture.pdf', '05_Reclami', 'reclamo-richiesta-informazioni-letture'),
         ('fornitura-non-richiesta.pdf', '05_Reclami', 'reclamo-fornitura-non-richiesta'),
         ('dati-catastali.pdf', '04_Dati-catastali', 'comunicazione-dati-catastali'),
         ('diritto-ripensamento.pdf', '08_Recesso-disdetta', 'esercizio-diritto-ripensamento')]
    esiti = []
    for f, g, t in M:
        p_ = os.path.join(o, f)
        if os.path.exists(p_):
            esiti.append(carica_modello('AUDAX', g, f, base64.b64encode(open(p_, 'rb').read()).decode(), t))
    return esiti


def importa_a2a():
    """A2A ENERGIA S.p.A. — moduli pubblici trovati su a2a.it/assistenza/modulistica il 27/11/2026.
    NOTA: il reclamo è gestito via form online (non un PDF scaricabile): non incluso. Subentro/voltura passano
    dall'Area Clienti o dal servizio clienti, non da un modulo PDF generico."""
    fornitore({'nome': 'A2A', 'piva': '12341980154', 'telefono': '800 199 955', 'sito': 'https://www.a2a.it',
               'note': 'A2A Energia S.p.A., Piazza Trento 7, Milano'})
    o = os.path.join(ARCH, 'A2A', '_originali')
    M = [('atto-notorio-uso-domestico.pdf', '01_Attivazione-subentro', 'atto-notorio-uso-domestico'),
         ('atto-notorio-usi-diversi.pdf', '01_Attivazione-subentro', 'atto-notorio-usi-diversi-pa'),
         ('atto-notorio-titolarita-occupazione.pdf', '01_Attivazione-subentro', 'atto-notorio-titolarita-occupazione-immobile'),
         ('dichiarazione-usi-tecnologici.pdf', '01_Attivazione-subentro', 'dichiarazione-sostitutiva-usi-tecnologici'),
         ('estraneita-debito.pdf', '02_Voltura', 'estraneita-del-debito'),
         ('dati-catastali.pdf', '04_Dati-catastali', 'modulo-dati-catastali'),
         ('agevolazioni-accise-ee.pdf', '07_Fiscale-IVA', 'agevolazioni-accise-energia-elettrica'),
         ('agevolazioni-accise-gas-usi-esclusi.pdf', '07_Fiscale-IVA', 'agevolazioni-accise-gas-usi-esclusi'),
         ('agevolazioni-accise-gas-usi-non-domestici.pdf', '07_Fiscale-IVA', 'agevolazioni-accise-gas-usi-non-domestici'),
         ('esenzioni-accise-iva-sedi-diplomatiche.pdf', '07_Fiscale-IVA', 'esenzioni-accise-iva-sedi-diplomatiche-consolari'),
         ('forniture-forze-armate.pdf', '07_Fiscale-IVA', 'forniture-forze-armate-nazionali')]
    esiti = []
    for f, g, t in M:
        p_ = os.path.join(o, f)
        if os.path.exists(p_):
            esiti.append(carica_modello('A2A', g, f, base64.b64encode(open(p_, 'rb').read()).decode(), t))
    return esiti


def nota_optima():
    """OPTIMA ITALIA S.p.A. — verificato il 27/11/2026: nessun modulo PDF scaricabile pubblicamente. Il reclamo si
    presenta solo tramite form online sul sito (www.optimaitalia.com/modulo-reclamo-e-richiesta-informazioni);
    subentro/voltura vengono inviati dall'operatore su richiesta, non pubblicati. Registrato solo come anagrafica,
    senza modelli, per tracciare il fornitore e il motivo dell'assenza di moduli."""
    return fornitore({'nome': 'OPTIMA', 'sito': 'https://www.optimaitalia.com',
                       'note': 'Nessun modulo PDF pubblico (verificato 27/11/2026): reclamo solo via form online; subentro/voltura su richiesta all’operatore.'})


# altri fornitori (27/11/2026): solo moduli operativi luce/gas trovati sui domini UFFICIALI da cerca_moduli_fornitori.py
ALTRI = {
    'HERA': ({'nome': 'HERA', 'piva': '02221101203', 'telefono': '800 999 700', 'sito': 'https://heracomm.gruppohera.it', 'note': 'Hera Comm S.p.A.'}, [
        ('https://heracomm.gruppohera.it/documents/83408/0/HC_Modulo+Ripensamento_23_09.pdf/0f905af3-de57-910c-5733-efbf0914cb7b', '08_Recesso-disdetta', 'diritto-ripensamento'),
        ('https://heracomm.gruppohera.it/documents/83408/289000/Modulo+non+disalimentabilit%C3%A0_EE.pdf/a54b9a4e-f2b7-bf0e-237f-50d4540f1816', '09_Altro', 'non-disalimentabilita-luce'),
        ('https://heracomm.gruppohera.it/documents/83408/289000/Modulo+non+disalimentabilit%C3%A0_GAS.pdf/decc5d58-f393-9565-0f83-c8b0b8ea3db4', '09_Altro', 'non-disalimentabilita-gas'),
        ('https://heracomm.gruppohera.it/documents/d/heracomm/modulo-iva-ee-pdf', '07_Fiscale-IVA', 'iva-luce'),
        ('https://heracomm.gruppohera.it/documents/d/heracomm/modulo-iva-gas-pdf', '07_Fiscale-IVA', 'iva-gas'),
        ('https://heracomm.gruppohera.it/documents/d/heracomm/applicazione_aliquota_ridotta_accisa_usi_non-domestici_gas-hc', '07_Fiscale-IVA', 'accisa-ridotta-gas-usi-non-domestici')]),
    'ENGIE': ({'nome': 'ENGIE', 'sito': 'https://casa.engie.it', 'note': 'ENGIE Italia S.p.A.'}, [
        ('https://casa.engie.it/documents/8116594/8338906/Modulo+eccepimento+prescrizione+importi+ENGIE.pdf/148eeefe-78d2-a718-260a-fb8b511f1280', '05_Reclami', 'eccepimento-prescrizione')]),
    'IREN': ({'nome': 'IREN', 'sito': 'https://www.irenlucegas.it', 'note': 'Iren Mercato S.p.A.'}, [
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/Modulo-Reclami-Energy-marzo-2026.pdf', '05_Reclami', 'reclamo-luce-gas'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/Modulo-richiesta-scritta-di-informazioni.pdf', '05_Reclami', 'richiesta-scritta-informazioni'),
        ('https://www.irenlucegas.it/content/dam/iren/assistenza/documenti/documenti/MODULO_Voltura_Fusione-Incorporazione_Societ%C3%A0.pdf', '02_Voltura', 'voltura-fusione-incorporazione'),
        ('https://www.irenlucegas.it/content/dam/iren/assistenza/documenti/documenti/MODULO_Verifica_Tensione_ML.pdf', '03_Variazioni-tecniche-POD', 'verifica-tensione'),
        ('https://www.irenlucegas.it/content/dam/iren/assistenza/documenti/moduli/298_EE_ALLE_ATTTEMPORANEA_13122023.pdf', '01_Attivazione-subentro', 'attivazione-temporanea-luce'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/Modulo-variazione-IVA-energia-elettrica_12.2025.pdf', '07_Fiscale-IVA', 'variazione-iva-luce'),
        ('https://www.irenlucegas.it/content/dam/iren/assistenza/documenti/documenti/MODULO_Variazioni_IVA_GAS.pdf', '07_Fiscale-IVA', 'variazione-iva-gas'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/Modulo-variazione-accise-gas_12.2025.pdf', '07_Fiscale-IVA', 'variazione-accise-gas'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/Modulo-variazione-accise-gas-fuori-campo.pdf', '07_Fiscale-IVA', 'accise-gas-fuori-campo'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/256_GAS_ACCISE_FORZEARMATE_01012026.pdf', '07_Fiscale-IVA', 'accise-gas-forze-armate'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/ENERGY_Modulo-Richiesta-Rate_Rev_30042024.pdf', '09_Altro', 'richiesta-rateizzazione'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/318_EG_ALLE_RICRIMBORSO_270525.pdf', '09_Altro', 'richiesta-rimborso'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/275_EG_ALLE_DOMICILIAZIONEBUS_05062023.pdf', '09_Altro', 'domiciliazione-business'),
        ('https://www.irenlucegas.it/content/dam/iren/documenti/moduli/Modulo_Ripensamento_ML19062026V03.pdf', '08_Recesso-disdetta', 'diritto-ripensamento')]),
}


def importa_altri(nomi=None):
    """scarica (pausa tra le richieste), verifica che sia davvero un PDF e carica nel registro"""
    import requests
    esiti = []
    for fid, (anag, voci) in ALTRI.items():
        if nomi and fid not in nomi:
            continue
        fornitore(anag)
        orig = os.path.join(ARCH, fid, '_originali'); os.makedirs(orig, exist_ok=True)
        for url, gest, titolo in voci:
            time.sleep(1.5)
            try:
                b = requests.get(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-moduli/1.0)'}, timeout=30).content
            except Exception as e:
                esiti.append({'fornitore': fid, 'modello': titolo, 'errore': str(e)[:80]}); continue
            if not b.startswith(b'%PDF'):
                esiti.append({'fornitore': fid, 'modello': titolo, 'errore': 'non è un PDF (pagina di blocco o rimosso)'}); continue
            nome = titolo + '.pdf'; open(os.path.join(orig, nome), 'wb').write(b)
            e = carica_modello(fid, gest, nome, base64.b64encode(b).decode(), titolo); e['fornitore'] = fid; e['modello'] = titolo
            esiti.append(e)
    return esiti


if __name__ == '__main__':
    for e in importa_ecoenergia():
        print(e)
    for e in importa_audax():
        print(e)
    for e in importa_a2a():
        print(e)
    print(nota_optima())


# ---------------- v1.20.0 (27/11/2026) — PDF SENZA campi compilabili: ancore sulle etichette stampate (solo Python) ----------------
# Il testo del modulo si legge con pdfplumber: ogni etichetta riconosciuta dalle REGOLE diventa un «campo a coordinate».
# Il valore si scrive SOPRA l'etichetta se lì c'è spazio libero (moduli tipo Audax: riga di scrittura sopra la didascalia),
# altrimenti a DESTRA dell'etichetta. Le posizioni si possono correggere a mano (x, y) nella mappatura.
def _frasi(pg):
    W = sorted(pg.extract_words(keep_blank_chars=False, use_text_flow=False), key=lambda w: (round(w['top']), w['x0']))
    F, cur = [], None
    for w in W:
        if cur and abs(w['top'] - cur['top']) < 2 and w['x0'] - cur['x1'] < 6:
            cur['text'] += ' ' + w['text']; cur['x1'] = w['x1']; cur['bottom'] = max(cur['bottom'], w['bottom'])
        else:
            cur = dict(text=w['text'], x0=w['x0'], x1=w['x1'], top=w['top'], bottom=w['bottom']); F.append(cur)
    return F, W


def ancore_pdf(path):
    import pdfplumber
    out, visti = [], {}
    with pdfplumber.open(path) as pdf:
        for pi, pg in enumerate(pdf.pages):
            F, W = _frasi(pg); sez_forn = False
            for f in sorted(F, key=lambda f: (round(f['top']), f['x0'])):
                if re.search(r'(?i)DATI (DI )?FORNITURA|DATI TECNICI|PUNTO DI PRELIEVO|INDIRIZZO FORNITURA', f['text']): sez_forn = True
                if re.search(r'(?i)DATI CLIENTE|INTESTATARIO|RECAPIT', f['text']) and not re.search(r'(?i)FORNITURA', f['text']): sez_forn = False
                if '@' in f['text'] or any('@' in w['text'] for w in W if abs(w['top'] - f['top']) < 3 and f['x1'] < w['x0'] < f['x1'] + 160): continue   # recapito già stampato (del fornitore)
                t = re.sub(r'[*:.]+$', '', f['text']).strip(); n = t.upper().replace('À', 'A').replace('’', "'")
                if len(t) > 60 or len(t) < 2: continue
                if f['top'] < 95 and re.search(r'(?i)e-?mail|pec|tel|fax|sede|numero verde', t): continue   # intestazione del fornitore (suoi recapiti)
                k = next((kk for rx, kk in REGOLE if re.search(rx, n.rstrip('* '))), '')
                if 'RAPPRESENTANTE' in n or 'LEGALE RAPPR' in n: k = 'firm_cf' if 'FISCALE' in n else 'firm_nome'
                if 'SOTTOSCRITT' in n and k == 'firm_nome': continue          # titoli e frasi («IL SOTTOSCRITTO», «del sottoscrittore…»): non sono righe da scrivere
                if 'SEDE' in n and n.startswith('INDIRIZZO'): k = 'ente_indirizzo'
                if not k and not re.match(r'^(INDIRIZZO|CITT|N\.?$|N\. CIVICO|CAP|PROV|LOCALIT|FIRMA|LUOGO E DATA)', n): continue
                if not k and n.startswith('INDIRIZZO'): k = 'forn_indirizzo' if sez_forn else 'ente_indirizzo'
                if not k and n.startswith('CITT'): k = 'forn_comune' if sez_forn else 'ente_comune'
                if k == 'forn_indirizzo' and not sez_forn and 'FORNITURA' not in n: k = 'ente_indirizzo'
                libero_sopra = not any(w['bottom'] > f['top'] - 11 and w['top'] < f['top'] - 1 and w['x1'] > f['x0'] and w['x0'] < f['x0'] + 120 for w in W)
                libero_destra = not any(abs(w['top'] - f['top']) < 3 and f['x1'] + 2 < w['x0'] < f['x1'] + 70 for w in W)
                if libero_sopra: x, y = f['x0'] + 1, f['top'] - 2.5
                elif libero_destra: x, y = f['x1'] + 4, f['bottom'] - 1.5
                else: continue
                nome = t; visti[nome] = visti.get(nome, 0) + 1
                if visti[nome] > 1: nome = '%s_%d' % (t, visti[nome])
                out.append({'nome': nome, 'tipo': 'coord', 'pagina': pi + 1, 'x': round(x, 1), 'y': round(y, 1), 'chiave': k})
    return out


def prepara_coordinate(mid=None):
    """per i modelli senza campi: calcola le ancore e la mappatura automatica (non tocca le mappature già convalidate)"""
    r = _reg(); fatti = []
    for m in r['modelli']:
        if (mid and m['id'] != mid) or not m.get('senzaCampi') or m.get('convalidato'): continue
        try: A = ancore_pdf(os.path.join(ARCH, m['file']))
        except Exception as e: m['erroreCoord'] = str(e)[:120]; continue
        m['campi'] = [{k: v for k, v in a.items() if k != 'chiave'} for a in A]
        m['mappa'] = {a['nome']: a['chiave'] for a in A}; m['coordinate'] = True
        fatti.append((m['id'], len(A), sum(1 for a in A if a['chiave'])))
    _salva_reg(r); return fatti


def _compila_coordinate(m, val, out):
    import fitz
    doc = fitz.open(os.path.join(ARCH, m['file'])); pos = {c['nome']: c for c in m['campi']}
    for nome, testo in val.items():
        c = pos.get(nome)
        if not c or not str(testo).strip(): continue
        pg = doc[c['pagina'] - 1]; s = str(testo)
        fs = 8 if len(s) < 45 else 6.5
        pg.insert_text((c['x'], c['y']), s, fontsize=fs, fontname='helv', color=(0, 0, 0.55))
    doc.save(out); doc.close()


# ---------------- v1.21.0 (27/11/2026) — «nostra versione EDITABILE»: PDF originale + campi compilabili veri (AcroForm) ----------------
# Decisione di Vincenzo 27/11: metodo A per tutti i modelli senza campi (anche quelli prima compilati sulle etichette).
# Spazi da compilare = righe di puntini «……», «....», trattini bassi «____» (≥4) e caselle ☐; nome = parole che precedono.
# Se il modulo non ha puntini (righe di scrittura grafiche), si usano le ancore sulle etichette (ancore_pdf) per posizionare i campi.
REGOLE_DICH = [(r'DATA DI NASC', 'firm_nascita_data'), (r'COGNOME|SOTTOSCRITT', 'firm_nome'), (r'NATO|NATA|LUOGO DI NASCITA', 'firm_nascita_luogo'), (r'IN QUALIT', 'firm_qualita'),
               (r"DELL.?ENTE|INTESTAT|DENOMINAZIONE|RAGIONE SOCIALE|SOCIETA|DITTA", 'ente_ragione'), (r'LUOGO E DATA|^DATA|^LI\b|^LÌ', 'data'),
               (r'^COMUNE DI$|^COMUNE$|^CITT', 'ente_comune'), (r'SEDE', 'ente_indirizzo')]
_PUNTI = set('.…_')


def _chiave_etichetta(lab, prec=''):
    n = lab.upper().replace('À', 'A').replace('Ì', 'I').replace('’', "'").strip(' :*')
    if not n: return ''
    if re.fullmatch(r'IL', n) and prec == 'firm_nascita_luogo': return 'firm_nascita_data'
    if re.fullmatch(r'NOME', n): return ''
    if 'RAPPRESENTANTE' in n: return 'firm_cf' if 'FISCALE' in n else 'firm_nome'
    if re.search(r'RESIDENTE|IN VIA|^VIA$', n): return ''
    return next((k for rx, k in REGOLE_DICH + REGOLE if re.search(rx, n)), '')


def spazi_pdf(path):
    """righe di puntini/trattini e caselle ☐ con nome e chiave proposta"""
    import pdfplumber
    out = []
    with pdfplumber.open(path) as pdf:
        for pi, pg in enumerate(pdf.pages):
            C = sorted(pg.chars, key=lambda c: (round(c['top']), c['x0'])); i = 0; prec = ''
            while i < len(C):
                c = C[i]
                if c['text'] in ('☐', '□', '❑'):
                    out.append({'pagina': pi + 1, 'tipo': 'casella', 'rect': (c['x0'], c['top'], c['x1'], c['bottom']), 'etichetta': _dopo(C, i), 'chiave': ''}); i += 1; continue
                if c['text'] in _PUNTI:
                    j = i
                    while j + 1 < len(C) and C[j + 1]['text'] in _PUNTI and abs(C[j + 1]['top'] - c['top']) < 2 and C[j + 1]['x0'] - C[j]['x1'] < 3: j += 1
                    larg = C[j]['x1'] - c['x0']
                    if j - i >= 3 and larg >= 14:
                        lab = _prima(C, i); k = _chiave_etichetta(lab, prec)
                        if k == 'ente_cf' and prec.startswith('firm_'): k = 'firm_cf'
                        prec = k or prec
                        out.append({'pagina': pi + 1, 'tipo': 'testo', 'rect': (c['x0'], c['bottom'] - 11, C[j]['x1'], c['bottom'] + 1), 'etichetta': lab, 'chiave': k})
                    i = j + 1; continue
                i += 1
    return out


def _prima(C, i):
    """fino a 4 parole prima dello spazio, sulla stessa riga, fermandosi a un altro spazio o alla punteggiatura forte"""
    s, k = '', i - 1
    while k >= 0 and abs(C[k]['top'] - C[i]['top']) < 2 and C[k]['text'] not in _PUNTI and len(s) < 40:
        s = C[k]['text'] + s; k -= 1
    s = re.split(r'[;!?]|\)\s', s)[-1].strip(' :,/-')
    return ' '.join(s.split()[-4:])


def _dopo(C, i):
    s, k = '', i + 1
    while k < len(C) and abs(C[k]['top'] - C[i]['top']) < 2 and C[k]['text'] not in ('☐', '□', '❑') and len(s) < 30:
        s += C[k]['text']; k += 1
    return s.strip()[:30]


def crea_editabile(mid):
    """crea il PDF EDITABILE dal modello originale e lo registra come modello attivo (l'originale resta come «fonte»)"""
    import fitz
    r = _reg(); m = next((x for x in r['modelli'] if x['id'] == mid), None)
    if not m: return {'errore': 'modello non trovato'}
    src = os.path.join(ARCH, m['file']); S = spazi_pdf(src)
    if True:                                                             # anche le righe grafiche: ancore delle etichette dove non c'è già un campo
        try: A = ancore_pdf(src)
        except Exception: A = []
        if A:
            import pdfplumber
            with pdfplumber.open(src) as pdf:
                for a in A:
                    pg = pdf.pages[a['pagina'] - 1]
                    destra = [w['x0'] for w in pg.extract_words() if a['y'] - 9 < w['bottom'] < a['y'] + 3 and w['x0'] > a['x'] + 8]
                    x1 = min([d - 3 for d in destra] + [a['x'] + 220, pg.width - 20])
                    R_ = (a['x'] - 1, a['y'] - 9, max(x1, a['x'] + 40), a['y'] + 2)
                    sov = [t for t in S if t['pagina'] == a['pagina'] and not (R_[2] < t['rect'][0] or R_[0] > t['rect'][2] or R_[3] < t['rect'][1] or R_[1] > t['rect'][3])]
                    if sov:
                        for t in sov:
                            if not t.get('chiave') and t['tipo'] == 'testo': t['chiave'] = a['chiave']; break
                        continue
                    S.append({'pagina': a['pagina'], 'tipo': 'testo', 'rect': R_, 'etichetta': a['nome'], 'chiave': a['chiave']})
    if not S: return {'errore': 'nessuno spazio da compilare trovato: modulo informativo o scansione (ricostruzione Word)'}
    doc = fitz.open(src); nomi = {}; mappa = {}
    for s in S:
        base = re.sub(r'[^\w ]+', '', s['etichetta']).strip()[:40] or ('casella' if s['tipo'] == 'casella' else 'campo')
        nomi[base] = nomi.get(base, 0) + 1; nome = base if nomi[base] == 1 else '%s_%d' % (base, nomi[base])
        w = fitz.Widget(); w.field_name = nome; w.rect = fitz.Rect(*s['rect'])
        if s['tipo'] == 'casella': w.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX; w.field_value = False
        else: w.field_type = fitz.PDF_WIDGET_TYPE_TEXT; w.text_fontsize = 0; w.text_font = 'Helv'; w.text_color = (0, 0, 0.55)
        w.border_width = 0
        doc[s['pagina'] - 1].add_widget(w); mappa[nome] = s.get('chiave', '')
    base_m = m['base'] + '-editabile'; dest = os.path.join(os.path.dirname(src), f"{time.strftime('%Y-%m-%d')}_{m['fornitore'].lower()}_{base_m}_v{m['versione']}.pdf")
    doc.save(dest, garbage=3, deflate=True); doc.close()
    nid = f"{m['fornitore']}:{base_m}:v{m['versione']}"
    prec = next((x.get('mappa', {}) for x in r['modelli'] if x['id'] == nid and x.get('convalidato')), {})
    nuovo = {'id': nid, 'fornitore': m['fornitore'], 'gestione': m['gestione'], 'base': base_m, 'titolo': m['titolo'], 'versione': m['versione'],
             'file': os.path.relpath(dest, ARCH), 'campi': campi_pdf(dest), 'mappa': {**mappa, **prec}, 'convalidato': bool(prec), 'stato': 'attivo',
             'senzaCampi': False, 'caricato': time.strftime('%Y-%m-%dT%H:%M'), 'editabileDa': m['id']}
    m['stato'] = 'fonte'; m['editabile'] = nid
    r['modelli'] = [x for x in r['modelli'] if x['id'] != nid] + [nuovo]; _salva_reg(r)
    return {'ok': True, 'id': nid, 'file': dest, 'campi': len(nuovo['campi']), 'mappati': sum(1 for v in nuovo['mappa'].values() if v)}


def crea_editabili_tutti():
    return [(m['id'], crea_editabile(m['id'])) for m in list(_reg()['modelli']) if m.get('senzaCampi') and m.get('stato') in ('attivo', 'fonte')]


# ---------------- v1.24.0 (27/11/2026) — codici in caselle (P.IVA, CF, POD, PDR): un carattere per casella ----------------
# Richiesta di Vincenzo: massima attenzione a P.IVA, CF, POD e PDR. Se sul modulo c'è una griglia di caselle sulla riga del campo,
# ogni carattere va nella sua casella; le lettere già stampate (es. «I T … E» del POD) si saltano se coincidono.
CODICI = {'ente_piva', 'ente_cf', 'firm_cf', 'pod', 'pdr', 'ente_codice_univoco', 'codice_cliente'}
LUNGHEZZE = {'ente_piva': (11,), 'ente_cf': (11, 16), 'firm_cf': (16,), 'pod': (14, 15), 'pdr': (14,), 'ente_codice_univoco': (6, 7)}


def _fila(C, x_min):
    C = sorted(C, key=lambda r: r.x0); G = []
    for r in C:
        if G and (r.x0 - G[-1].x1 > 6 or abs(r.y0 - G[-1].y0) > 3):
            if len(G) >= 6: break
            G = []
        if not G or r.x0 - G[-1].x0 > 2: G.append(r)
    return G if len(G) >= 6 and G[0].x0 <= x_min + 160 else []


def _a_caselle(pg, w, valore):
    import fitz
    v = re.sub(r'\s+', '', valore).upper()
    G = _fila(_griglia(pg, fitz.Rect(w.rect.x0 - 4, w.rect.y0 - 8, pg.rect.width, w.rect.y1 + 8), w, True), w.rect.x0) \
        or _fila(_griglia(pg, fitz.Rect(max(0, w.rect.x0 - 130), w.rect.y0 - 20, pg.rect.width, w.rect.y1 + 4), w, True), w.rect.x0)   # griglia sopra/prima dell'etichetta
    if not G: return False
    i = 0
    for r in G:
        if i >= len(v): break
        stamp = re.sub(r'\s+', '', pg.get_textbox(r)).upper()
        if stamp:                                                  # lettera prestampata: la salto se coincide
            if stamp == v[i]: i += 1
            continue
        fs = min(9, r.height - 2.5)
        pg.insert_text((r.x0 + (r.width - fitz.get_text_length(v[i], 'helv', fs)) / 2, r.y1 - (r.height - fs) / 2 - 1), v[i], fontsize=fs, fontname='helv', color=(0, 0, .55))
        i += 1
    if i < len(v):                                                 # caselle insufficienti: scrivo il resto subito dopo, segnalato
        pg.insert_text((G[-1].x1 + 3, G[-1].y1 - 2), v[i:], fontsize=7, fontname='helv', color=(.8, 0, 0))
    return True


def controlla_codice(k, v):
    """controllo formale (non dice se il dato è vero): lunghezza e formato di P.IVA, CF, POD, PDR"""
    v = re.sub(r'\s+', '', str(v or '')).upper()
    if not v: return ''
    if k == 'pod' and not re.fullmatch(r'IT\d{3}E\d{8,9}', v): return 'POD con formato non valido (atteso IT###E########)'
    if k == 'pdr' and not re.fullmatch(r'\d{14}', v): return 'PDR non di 14 cifre'
    if k == 'ente_piva' and not re.fullmatch(r'\d{11}', v): return 'P.IVA non di 11 cifre'
    if k == 'ente_cf' and not re.fullmatch(r'\d{11}|[A-Z0-9]{16}', v): return 'CF ente non di 11 cifre'
    if k == 'firm_cf' and not re.fullmatch(r'[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]', v): return 'CF firmatario con formato non valido'
    if k in ('ente_piva',) or (k == 'ente_cf' and len(v) == 11):
        s_ = sum(int(c) if i % 2 == 0 else (int(c) * 2 - 9 if int(c) * 2 > 9 else int(c) * 2) for i, c in enumerate(v[:10]))
        if (10 - s_ % 10) % 10 != int(v[10]): return 'cifra di controllo errata (%s)' % k
    return ''


def _griglia(pg, banda, w, tutte=False):
    import fitz
    C = []
    for d in pg.get_drawings():
        for it in d.get('items', []):
            r = it[1] if it[0] == 're' else (it[1].rect if it[0] == 'qu' else None)
            if r is not None and 5 <= r.width <= 18 and 7 <= r.height <= 22 and banda.contains(r): C.append(fitz.Rect(r))
    return C if tutte else len(C) >= 6
