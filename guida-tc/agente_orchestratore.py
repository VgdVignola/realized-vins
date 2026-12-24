"""VinS Realized · Agente orchestratore (passo 1: ricerca ed estrazione xlsx).
Vincenzo scrive o detta una richiesta; il modello (MODELLO) sceglie gli strumenti, VinS li esegue sui dati veri, l'agente risponde.
Regole (24/11/2026): solo lettura e creazione di file senza conferma; scritture (note, calendario) e invii SOLO con conferma esplicita
(non ancora previste in questo passo); nessun invio ai Comuni; ogni dato con fonte; dove manca lo dice; registro di ogni operazione.
Non legge mai config.json."""
import json, os, re, sys, tempfile, threading, time, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
REGISTRO = os.path.join(DATI, 'agente-registro.json')
USCITA = os.path.abspath(os.path.join(QUI, '..', 'companybrain', '08_Materiale', 'uscita', 'agente'))
MODELLO = ('gemini', 'gemini-3.5-flash-lite')      # v2.68.0: agenda e Storia contengono dati personali, i termini di prova NVIDIA li vietano
RISERVA = ('gemini', 'gemini-3.5-flash')
COLONNE = {'nome': 'Comune', 'prov': 'Prov.', 'regione': 'Regione', 'abitanti': 'Abitanti', 'punteggio': 'Punteggio', 'spesa24': 'Spesa energia 2024 €',
           'fornitore': 'Fornitore', 'canaleNome': 'Come compra', 'stato': 'Stato acquisto', 'dati': 'Dati', 'sindaco': 'Sindaco', 'centralino': 'Centralino',
           'pec': 'PEC', 'pun_min': 'PUN: in più 2026 (quota 40%) €', 'pun_c': 'PUN: in più 2026 (quota 50%) €', 'pun_max': 'PUN: in più 2026 (quota 60%) €', 'pun_reale': 'Variazione reale SIOPE gen–ult. mese %', 'pun_verdetto': 'Controprova PUN', 'tecnico': 'Responsabile tecnico', 'tel_tecnico': 'Tel. tecnico', 'fatture': 'Ufficio fatture', 'fase': 'Fase', 'perche': 'Perché il punteggio', 'finanziario': 'Stato finanziario', 'fin_anno': 'Crisi dal', 'sp25': 'Spesa energia 2025 €', 'sp26': 'Spesa energia 2026 (a oggi) €', 'commissariato': 'Commissariato', 'fine_copertura': 'Ultimo contratto luce fino a'}
STATI = {'consip': 'Consip (attuale o passato)', 'consip_attuale': 'Consip attuale', 'consip_passato': 'Consip passato', 'salvaguardia': 'Salvaguardia (confermata o probabile)',
         'salvaguardia_confermata': 'Salvaguardia confermata', 'salvaguardia_probabile': 'Salvaguardia probabile', 'libero': 'Né Consip né salvaguardia', 'parziale': 'Dati parziali (*)'}

def _n(t):
    t = unicodedata.normalize('NFD', str(t or '').lower())
    return re.sub(r'[^a-z0-9 ]', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).strip()

def _comuni():
    import importlib, mappa_realized as MP; importlib.reload(MP)
    L = MP.mappa()['comuni']
    try: V = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'verifica-acquisto.json')))
    except Exception: V = {}
    for c in L:                                                     # 26/11/2026: lo stato di salvaguardia viene dalla verifica aggiornata (verifica_acquisto.py)
        v = V.get(str(c.get('ipa') or '').lower()) or {}
        a = dict(c.get('stAcq') or {}); st = v.get('stato', '')
        if st == 'salv_confermata': a['salv'] = 'confermata'
        elif st.startswith('salv_'): a['salv'] = 'probabile'
        elif st and a.get('salv') in ('confermata', 'probabile'): a['salv'] = 'no'
        if st in ('consip',): a['consip'] = 'attuale'
        elif st == 'uscito_consip': a['consip'] = 'passato'
        if st: a['parziale'] = st == 'dati_insufficienti'; a['libero'] = st in ('proprio', 'regionale', 'convenzione', 'uscito_convenzione')
        a['verifica'] = st; a['fineCopertura'] = v.get('fineCopertura', ''); c['stAcq'] = a
    return L

def _stato_txt(c):
    a = c.get('stAcq') or {}; p = []
    if a.get('consip') in ('attuale', 'passato'): p.append('Consip ' + a['consip'])
    if a.get('salv') == 'confermata': p.append('Salvaguardia confermata')
    elif a.get('salv') == 'probabile': p.append('Salvaguardia probabile')
    return ' + '.join(p) or 'Né Consip né salvaguardia'

PROV = {'napoli': 'NA', 'salerno': 'SA', 'caserta': 'CE', 'avellino': 'AV', 'benevento': 'BN', 'potenza': 'PZ', 'matera': 'MT', 'campobasso': 'CB', 'isernia': 'IS',
        'cosenza': 'CS', 'catanzaro': 'CZ', 'reggio calabria': 'RC', 'crotone': 'KR', 'vibo valentia': 'VV', 'bari': 'BA', 'barletta andria trani': 'BT', 'brindisi': 'BR',
        'foggia': 'FG', 'lecce': 'LE', 'taranto': 'TA', 'viterbo': 'VT', 'rieti': 'RI', 'roma': 'RM', 'latina': 'LT', 'frosinone': 'FR', 'l aquila': 'AQ', 'teramo': 'TE', 'pescara': 'PE', 'chieti': 'CH', 'ancona': 'AN', 'pesaro': 'PU', 'urbino': 'PU', 'pesaro e urbino': 'PU', 'macerata': 'MC', 'ascoli piceno': 'AP', 'ascoli': 'AP', 'fermo': 'FM', 'perugia': 'PG', 'terni': 'TR', 'perugino': 'PG', 'ternano': 'TR', 'massa carrara': 'MS', 'lucca': 'LU', 'pistoia': 'PT', 'firenze': 'FI', 'livorno': 'LI', 'pisa': 'PI', 'arezzo': 'AR', 'siena': 'SI', 'grosseto': 'GR', 'prato': 'PO', 'piacenza': 'PC', 'parma': 'PR', 'reggio emilia': 'RE', 'modena': 'MO', 'bologna': 'BO', 'ferrara': 'FE', 'ravenna': 'RA', 'forlì cesena': 'FC', 'rimini': 'RN', 'reggio emilia': 'RE', 'forli': 'FC', 'cesena': 'FC', 'forlì': 'FC', 'massa': 'MS', 'carrara': 'MS', 'fiorentino': 'FI', 'torino': 'TO', 'vercelli': 'VC', 'novara': 'NO', 'cuneo': 'CN', 'asti': 'AT', 'alessandria': 'AL', 'biella': 'BI', 'verbano cusio ossola': 'VB', 'aosta': 'AO', 'varese': 'VA', 'como': 'CO', 'sondrio': 'SO', 'milano': 'MI', 'bergamo': 'BG', 'brescia': 'BS', 'pavia': 'PV', 'cremona': 'CR', 'mantova': 'MN', 'lecco': 'LC', 'lodi': 'LO', 'monza e brianza': 'MB', 'bolzano': 'BZ', 'trento': 'TN', 'verona': 'VR', 'vicenza': 'VI', 'belluno': 'BL', 'treviso': 'TV', 'venezia': 'VE', 'padova': 'PD', 'rovigo': 'RO', 'udine': 'UD', 'gorizia': 'GO', 'trieste': 'TS', 'pordenone': 'PN', 'imperia': 'IM', 'savona': 'SV', 'genova': 'GE', 'la spezia': 'SP', 'trapani': 'TP', 'palermo': 'PA', 'messina': 'ME', 'agrigento': 'AG', 'caltanissetta': 'CL', 'enna': 'EN', 'catania': 'CT', 'ragusa': 'RG', 'siracusa': 'SR', 'sassari': 'SS', 'gallura nord est sardegna': 'OT', 'nuoro': 'NU', 'oristano': 'OR', 'ogliastra': 'OG', 'medio campidano': 'VS', 'cagliari': 'CA', 'sulcis iglesiente': 'CI', 'milanese': 'MI', 'torinese': 'TO', 'veneziano': 'VE', 'genovese': 'GE', 'palermitano': 'PA', 'catanese': 'CT', 'brianza': 'MB', 'monza': 'MB', 'aosta': 'AO', 'alto adige': 'BZ', 'senese': 'SI', 'bolognese': 'BO', 'modenese': 'MO',
        'salernitano': 'SA', 'napoletano': 'NA', 'casertano': 'CE', 'avellinese': 'AV', 'irpinia': 'AV', 'sannio': 'BN', 'beneventano': 'BN', 'cilento': 'SA'}

def _filtra(f):
    f = dict(f or {}); r = []
    for k_ in ('comune', 'comuni', 'nome_comune', 'citta'):                # alias del nome
        if f.get(k_) and not f.get('nome'): f['nome'] = f.pop(k_) if isinstance(f.get(k_), str) else ''
    for k_ in ('filtri', 'filtro', 'filters'):                        # 26/11/2026: filtri annidati dal modello
        if isinstance(f.get(k_), dict): f = dict(f.pop(k_), **{k: v for k, v in f.items() if k not in ('filtri', 'filtro', 'filters')})
    # il modello a volte mette una provincia in «regione» o il nome per esteso in «prov»: normalizzo
    pr = [f['prov']] if isinstance(f.get('prov'), str) else list(f.get('prov') or [])
    for k in ('regione', 'provincia'):
        if f.get(k) and _n(f[k]) in PROV: pr.append(PROV[_n(f[k])]); f[k] = ''
    pr = [PROV.get(_n(x), str(x).strip().upper()) for x in pr if x]
    f['prov'] = pr; f['regione'] = f.get('regione') or ''
    prov = set(f['prov'])
    st = f.get('stato') or ''
    if st not in STATI and st not in ('dissesto', 'riequilibrio', 'crisi'): st = ''
    fin_ = str(f.get('finanziario') or '').lower().strip()
    if st in ('dissesto', 'riequilibrio', 'crisi'): fin_ = fin_ or st; st = ''
    if fin_ not in ('dissesto', 'riequilibrio', 'crisi'): fin_ = ''
    reg = _n(f.get('regione')); nome = _n(f.get('nome'))
    for c in _comuni():
        a = c.get('stAcq') or {}
        if prov and c['prov'] not in prov: continue
        if reg and _n(c.get('regione')) != reg: continue
        if nome and nome not in _n(c['nome']): continue
        if f.get('punteggio_min') and (c.get('punteggio') or 0) < float(f['punteggio_min']): continue
        if f.get('abitanti_min') and (c.get('abitanti') or 0) < int(f['abitanti_min']): continue
        if f.get('abitanti_max') and (c.get('abitanti') or 0) > int(f['abitanti_max']): continue
        if f.get('spesa_min') and (c.get('spesa24') or 0) < float(f['spesa_min']): continue
        if f.get('commissariato') is True and not c.get('commissariato'): continue
        fs = (c.get('fin') or {}).get('stato', 'normale')
        if fin_ and not (fs in ('dissesto', 'riequilibrio') if fin_ == 'crisi' else fs == fin_): continue
        ok = {'': True, 'consip': a.get('consip') in ('attuale', 'passato'), 'consip_attuale': a.get('consip') == 'attuale', 'consip_passato': a.get('consip') == 'passato',
              'salvaguardia': a.get('salv') in ('confermata', 'probabile'), 'salvaguardia_confermata': a.get('salv') == 'confermata',
              'salvaguardia_probabile': a.get('salv') == 'probabile', 'libero': bool(a.get('libero')), 'parziale': bool(a.get('parziale'))}.get(st, True)
        if ok: r.append(c)
    chiave = f.get('ordina') or 'punteggio'
    if chiave not in ('punteggio', 'abitanti', 'spesa24', 'nome'): chiave = 'punteggio'
    r.sort(key=(lambda c: c['nome']) if chiave == 'nome' else (lambda c: -(c.get(chiave) or 0)))
    return r

_EN = {}
def _sim(c):
    import pun_simulazione as PS
    if not _EN:
        try: _EN.update(json.load(open(os.path.join(DATI, 'energia-comuni.json'))).get('comuni') or {})
        except Exception: pass
    return PS.simula(_EN.get(c['ipa']))

def _riga(c, col):
    sm = _sim(c) if any(k.startswith('pun_') for k in col) else None
    import pun_simulazione as PS
    v = {'pun_min': round(sm['anno'][0.4]) if sm else '', 'pun_c': round(sm['anno'][0.5]) if sm else '', 'pun_max': round(sm['anno'][0.6]) if sm else '',
         'pun_reale': sm['realeSiopePct'] if sm else '', 'pun_verdetto': PS.etichetta_contratto(sm) if sm else 'dati insufficienti', 'stato': _stato_txt(c), 'dati': 'parziali *' if (c.get('stAcq') or {}).get('parziale') else 'ok', 'tecnico': (c.get('tecnico') or {}).get('resp', ''),
         'tel_tecnico': (c.get('tecnico') or {}).get('tel', ''), 'fatture': (c.get('fatture') or {}).get('nome', ''), 'perche': ' · '.join((c.get('perche') or [])[:3]),
         'finanziario': {'dissesto': 'Dissesto', 'riequilibrio': 'Riequilibrio (predissesto)'}.get((c.get('fin') or {}).get('stato'), 'Normale'), 'fin_anno': (c.get('fin') or {}).get('anno') or '',
         'sp25': round(+((c.get('spese') or {}).get('2025') or 0)) or '', 'sp26': round(+((c.get('sp26') or {}).get('tot') or 0)) or '', 'commissariato': 'sì' if c.get('commissariato') else '', 'fine_copertura': (c.get('stAcq') or {}).get('fineCopertura') or (c.get('va') or {}).get('fine', '')}
    return [v[k] if k in v else c.get(k, '') for k in col]

# ---------------- strumenti
def t_cerca(a):
    L = _filtra(a); lim = min(int(a.get('limite') or 15), 40)
    col = ['nome', 'prov', 'abitanti', 'punteggio', 'spesa24', 'stato', 'dati']
    return {'trovati': len(L), 'mostrati': min(lim, len(L)), 'colonne': [COLONNE[k] for k in col], 'righe': [_riga(c, col) for c in L[:lim]],
            'fonte': 'VinS: SIOPE/ANAC/Indice PA (stato di acquisto: * = dati parziali)'}

def t_scheda(a):
    L = _filtra({'nome': a.get('nome')})
    if not L: return {'errore': 'Nessun Comune trovato con questo nome'}
    c = next((x for x in L if _n(x['nome']) == _n(a.get('nome'))), L[0])
    return {'comune': c['nome'], 'prov': c['prov'], 'abitanti': c['abitanti'], 'punteggio': c['punteggio'], 'spesa24': c['spesa24'], 'fornitore': c['fornitore'],
            'come_compra': c['canaleNome'], 'stato_acquisto': _stato_txt(c), 'note_stato': (c.get('stAcq') or {}).get('perche'), 'sindaco': c['sindaco'], 'centralino': c['centralino'],
            'pec': c['pec'], 'tecnico': c['tecnico'], 'ufficio_fatture': c['fatture'], 'scadenza_stimata': c['scadenza'], 'perche_punteggio': (c.get('perche') or [])[:4]}

def t_esporta(a):
    if re.search(r'rubrica|android|importa(re|bili|nti)? .*contatt|contatti del telefono', _RICH[0], re.I) and str(a.get('formato') or 'csv').lower() != 'xlsx': return t_file(dict(a, formato='rubrica'))   # 26/11/2026
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    L = _filtra(a); col_ = a.get('colonne')
    if isinstance(col_, str): col_ = [x.strip() for x in re.split(r'[,;\s]+', col_) if x.strip()]
    col = [k for k in (col_ or ['nome', 'prov', 'abitanti', 'punteggio', 'spesa24', 'fornitore', 'stato', 'dati', 'sindaco', 'centralino', 'pec']) if k in COLONNE]
    if not L: return {'errore': 'Nessun Comune corrisponde ai filtri: file non creato'}
    if not col and re.search(r'contatt|referent|telefon|recapit', _RICH[0], re.I): col = ['nome', 'prov', 'abitanti', 'sindaco', 'centralino', 'pec', 'tecnico', 'tel_tecnico', 'fatture', 'fornitore', 'stato', 'fase']
    if not col: col = ['nome', 'prov', 'abitanti', 'punteggio', 'spesa24', 'fornitore', 'stato', 'finanziario', 'dati', 'sindaco', 'centralino', 'pec']
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Comuni'
    ws.append([COLONNE[k] for k in col])
    for cell in ws[1]: cell.font = Font(bold=True, color='FFFFFF'); cell.fill = PatternFill('solid', fgColor='0B1FD6')
    for c in L: ws.append(_riga(c, col))
    for i, k in enumerate(col, 1): ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = 14 if k in ('prov', 'abitanti', 'punteggio', 'dati') else 28
    import datetime as _dt
    EUR = ('spesa24', 'sp25', 'sp26', 'pun_min', 'pun_c', 'pun_max')
    for j, k in enumerate(col, 1):                                   # 26/11/2026: migliaia, euro e date (preferenze di Vincenzo)
        for r_ in range(2, ws.max_row + 1):
            cel = ws.cell(r_, j); v_ = cel.value
            if isinstance(v_, str):
                m_ = re.fullmatch(r'(\d{4})-(\d{2})(?:-(\d{2}))?', v_.strip())
                if m_:
                    cel.value = _dt.date(int(m_.group(1)), int(m_.group(2)), int(m_.group(3) or 1)); cel.number_format = 'DD/MM/YYYY' if m_.group(3) else 'MM/YYYY'; continue
                try:
                    if k in EUR or k in ('abitanti', 'punteggio', 'pun_reale'): v_ = float(v_.replace(',', '.')) if v_.strip() else None; cel.value = v_
                except Exception: pass
            if isinstance(v_, (int, float)) and not isinstance(v_, bool):
                cel.number_format = '#,##0 "€"' if k in EUR else ('0.0"%"' if k == 'pun_reale' else ('0' if k in ('fin_anno',) else '#,##0'))
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
    nota = wb.create_sheet('Note'); nota.append(['Creato da', 'Agente VinS Realized']); nota.append(['Data', time.strftime('%d/%m/%Y %H:%M')])
    nota.append(['Filtri', json.dumps({k: v for k, v in a.items() if k != 'colonne'}, ensure_ascii=False)])
    nota.append(['Dati', 'SIOPE, ANAC, Indice PA; lo stato di acquisto con * ha dati parziali (albo/archivio non letti a sufficienza)'])
    os.makedirs(USCITA, exist_ok=True)
    slug = re.sub(r'[^a-z0-9]+', '-', _n(a.get('titolo') or 'estrazione'))[:40].strip('-') or 'estrazione'
    nome = '%s_agente_%s.xlsx' % (time.strftime('%Y-%m-%d'), slug); p = os.path.join(USCITA, nome)
    i = 2
    while os.path.exists(p): p = os.path.join(USCITA, nome.replace('.xlsx', '-%d.xlsx' % i)); i += 1
    wb.save(p)
    if str(a.get('formato') or '').lower() == 'csv' or re.search(r'\bcsv\b', _RICH[0], re.I):   # 26/11/2026: CSV vero (separatore ; per Excel italiano, UTF-8 con BOM)
        import csv
        pc = p[:-5] + '.csv'
        with open(pc, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f, delimiter=';'); w.writerow([COLONNE[k] for k in col])
            for c in L: w.writerow(['' if x is None else x for x in _riga(c, col)])
        os.remove(p); p = pc
    return {'file': os.path.basename(p), 'formato': p.rsplit('.', 1)[-1], 'righe': len(L), 'colonne': [COLONNE[k] for k in col], 'di_cui_dati_parziali': sum(1 for c in L if (c.get('stAcq') or {}).get('parziale')),
            'comuni': [c['nome'] for c in L[:30]]}

# ---------------- documenti (senza conferma: creano solo file) e operazioni (CON conferma)
PENDENTI_FILE = os.path.join(DATI, 'agente-conferme.json'); CHAT_FILE = os.path.join(DATI, 'agente-chat.json')      # v2.68.0: prima stavano solo in memoria e un riavvio le perdeva
GIORNI_CONFERMA = 7; _L = threading.RLock()

def _leggi(f):
    try:
        with open(f, encoding='utf-8') as h: d = json.load(h)
        return d if isinstance(d, dict) else {}
    except FileNotFoundError: return {}
    except ValueError: return __import__('archivio_sicuro').rovinato(f, {})

def _salva(f, d):
    os.makedirs(DATI, exist_ok=True); fd, tmp = tempfile.mkstemp(prefix=os.path.basename(f) + '.', suffix='.tmp', dir=DATI)
    with os.fdopen(fd, 'w', encoding='utf-8') as h: json.dump(d, h, ensure_ascii=False, indent=1); h.flush(); os.fsync(h.fileno())
    os.replace(tmp, f)

def _valide(d):
    lim = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time() - GIORNI_CONFERMA * 86400))
    return {k: v for k, v in d.items() if v.get('creato', '') >= lim}

def storia_chat(chat): return (_leggi(CHAT_FILE).get(str(chat)) or [])[-8:]

def ricorda_scambio(chat, domanda, risposta):
    """ultimi 4 scambi di ogni chat, per capire «e il suo numero?» anche dopo un riavvio"""
    with _L:
        d = _leggi(CHAT_FILE); d[str(chat)] = ((d.get(str(chat)) or []) + [{'r': 'u', 't': domanda[:600]}, {'r': 'a', 't': risposta[:600]}])[-8:]; _salva(CHAT_FILE, d)
def _ipa(nome):
    L = _filtra({'nome': nome}); 
    if not L: return None
    return (next((x for x in L if _n(x['nome']) == _n(nome)), L[0]))

def _salva_in_uscita(src, nome):
    import shutil
    os.makedirs(USCITA, exist_ok=True); dst = os.path.join(USCITA, nome); i = 2
    while os.path.exists(dst): dst = os.path.join(USCITA, re.sub(r'(\.[a-z]+)$', r'-%d\1' % i, nome)); i += 1
    shutil.copy2(src, dst); return os.path.basename(dst)

def t_scheda_pdf(a):
    c = _ipa(a.get('nome'))
    if not c: return {'errore': 'Comune non trovato'}
    import importlib, scheda_modello as SM; importlib.reload(SM)       # v1.40.0: la scheda è UNA sola, la scheda modello (come nel browser e nello script)
    f = SM.pdf_recente(c['ipa']) or (SM.pdf(c['ipa'], completa=False) or {}).get('file')
    if not f or not os.path.exists(f): return {'errore': 'Scheda PDF non generata'}
    return {'file': _salva_in_uscita(f, '%s_Scheda-%s.pdf' % (time.strftime('%Y-%m-%d'), re.sub(r'[^A-Za-z0-9]+', '-', c['nome']).strip('-'))), 'comune': c['nome']}

def t_scheda_punteggio(a):
    c = _ipa(a.get('nome'))
    if not c: return {'errore': 'Comune non trovato'}
    import importlib, scheda_punteggio as SPG; importlib.reload(SPG)
    os.makedirs(USCITA, exist_ok=True); tmp = os.path.join(USCITA, '.tmp.html'); open(tmp, 'w', encoding='utf-8').write(SPG.html(c['ipa']))
    f = _salva_in_uscita(tmp, '%s_agente_scheda-punteggio-%s.html' % (time.strftime('%Y-%m-%d'), re.sub(r'[^a-z0-9]+', '-', _n(c['nome'])).strip('-'))); os.remove(tmp)
    return {'file': f, 'comune': c['nome'], 'nota': 'HTML: aprilo e stampa/salva in PDF dal browser'}

def t_documento(a):
    import docx
    from docx.shared import Pt
    testo = str(a.get('testo') or '').strip()
    if len(testo) < 20: return {'errore': 'Testo troppo breve'}
    d = docx.Document(); d.add_heading(str(a.get('titolo') or 'Documento'), 0)
    d.add_paragraph('BOZZA generata dall’agente VinS il %s: verificare i dati prima dell’uso. Nessuna promessa di risparmio.' % time.strftime('%d/%m/%Y')).runs[0].italic = True
    for r in testo.split('\n'):
        r = r.rstrip()
        if not r: continue
        if r.startswith('### '): d.add_heading(r[4:], 3)
        elif r.startswith('## '): d.add_heading(r[3:], 2)
        elif r.startswith('# '): d.add_heading(r[2:], 1)
        elif r.lstrip().startswith(('- ', '* ')): d.add_paragraph(r.lstrip()[2:], style='List Bullet')
        else: d.add_paragraph(r)
    os.makedirs(USCITA, exist_ok=True); tmp = os.path.join(USCITA, '.tmp.docx'); d.save(tmp)
    f = _salva_in_uscita(tmp, '%s_agente_%s.docx' % (time.strftime('%Y-%m-%d'), re.sub(r'[^a-z0-9]+', '-', _n(a.get('titolo') or 'documento'))[:40].strip('-') or 'documento')); os.remove(tmp)
    return {'file': f}

def _pendente(tipo, desc, dati):
    import uuid
    i = uuid.uuid4().hex[:8]
    with _L: d = _valide(_leggi(PENDENTI_FILE)); d[i] = {'tipo': tipo, 'descrizione': desc, 'dati': dati, 'creato': time.strftime('%Y-%m-%dT%H:%M:%S')}; _salva(PENDENTI_FILE, d)
    return {'in_attesa_di_conferma': True, 'id': i, 'nota': 'NON ancora eseguito: Vincenzo deve confermare con il pulsante'}

def t_nota(a):
    c = _ipa(a.get('nome')); testo = str(a.get('testo') or '').strip()
    if not c or len(testo) < 3: return {'errore': 'Servono un Comune esistente e il testo della nota'}
    return _pendente('nota', 'Nota nel diario su %s: «%s»' % (c['nome'], testo[:200]), {'ipa': c['ipa'], 'testo': testo})

def t_evento(a):
    try: time.strptime(str(a.get('data')), '%Y-%m-%d')
    except Exception: return {'errore': 'data non valida (serve AAAA-MM-GG)'}
    titolo = str(a.get('titolo') or '').strip()
    if not titolo: return {'errore': 'manca il titolo'}
    return _pendente('evento', 'Evento nel calendario «Realized»: %s il %s alle %s (%s min)' % (titolo, a['data'], a.get('ora') or '09:00', a.get('durata_min') or 60),
                     {'titolo': titolo, 'data': a['data'], 'ora': a.get('ora') or '', 'durata_min': a.get('durata_min') or 60, 'luogo': a.get('luogo') or '', 'descrizione': a.get('descrizione') or ''})

def conferma(idn, ok):
    S = _server()
    with _L:                                                         # si toglie dal file prima di eseguire: due tocchi non creano due eventi
        d = _valide(_leggi(PENDENTI_FILE)); p = d.pop(idn, None)
        if p: _salva(PENDENTI_FILE, d)
    if not p: return {'errore': 'Operazione non trovata, già gestita o più vecchia di %d giorni' % GIORNI_CONFERMA}
    if ok and p['tipo'] == 'evento' and p['dati']['data'] < time.strftime('%Y-%m-%d'): return {'errore': 'La data dell’evento è già passata: non l’ho creato'}
    if not ok: esito = 'annullata'; r = {}
    elif p['tipo'] == 'nota':
        import diario_realized as DR; DR.registra_attivita('nota_comune', [p['dati']['ipa']], p['dati']['testo'], fonte='agente'); esito = 'eseguita'; r = {'ok': True}
    elif p['tipo'] == 'evento':
        r = S.realized_crea_evento(p['dati']); esito = 'eseguita' if r.get('ok') else 'errore: ' + str(r.get('errore'))
    else: return {'errore': 'tipo sconosciuto'}
    _registra({'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'richiesta': 'CONFERMA: ' + p['descrizione'], 'passi': [{'strumento': p['tipo'], 'args': p['dati'], 'esito': esito}], 'file': [], 'risposta': esito})
    return {'esito': esito, 'descrizione': p['descrizione']}

def t_recap(a):
    import recap_documenti as RD
    k = str(a.get('tipo') or 'giorno').lower()
    try:
        if k.startswith('sett'): return {'file': RD.recap_settimana(a.get('data'))}
        if k.startswith('comune'):
            f = RD.recap_comune(a.get('nome') or '')
            return {'file': f} if f else {'errore': 'Comune non trovato'}
        return {'file': RD.recap_giorno(a.get('data'))}
    except Exception as e: return {'errore': 'recap non creato: %s' % e}

def t_pun(a):
    """simulazione PUN per i Comuni che corrispondono ai filtri: in più nel 2026 a consumi invariati (range 40-60%)"""
    import pun_simulazione as PS
    L = _filtra(a); righe = []
    for c in L:
        r = _sim(c)
        if r: righe.append((r['anno'][0.5], c['nome'], c['prov'], r))
    righe.sort(reverse=True); lim = min(int(a.get('limite') or 10), 25)
    return {'comuni_con_dati': len(righe), 'su': len(L), 'totale_in_piu_2026_quota50': round(sum(x[0] for x in righe)), 'pun_medio': {str(k): v for k, v in PS.medie_annue().items()},
            'maggiori': [{'comune': n, 'prov': p, 'in_piu_min': round(r['anno'][0.4]), 'in_piu_centrale': round(r['anno'][0.5]), 'in_piu_max': round(r['anno'][0.6]), 'variazione_reale_siope_pct': r['realeSiopePct'], 'controprova': PS.etichetta_contratto(r)} for _, n, p, r in righe[:lim]],
            'avvertenza': 'STIMA a consumi invariati, vale solo con contratto indicizzato al PUN; quota materia energia 40-60% ipotizzata; PUN Index GME baseload; nessuna promessa'}

STRUMENTI = {'simula_pun': t_pun, 'crea_recap': t_recap, 'cerca_comuni': t_cerca, 'scheda_comune': t_scheda, 'esporta_xlsx': t_esporta, 'crea_scheda_pdf': t_scheda_pdf, 'crea_scheda_punteggio': t_scheda_punteggio,
             'crea_documento': t_documento, 'nota_comune': t_nota, 'evento_calendario': t_evento}
SISTEMA = ('Sei l’agente orchestratore di VinS Realized e aiuti Vincenzo (tecnico commerciale, gestione energetica per i Comuni). '
 'Nei testi per i Comuni (mail, lettere, documenti) Vincenzo si presenta come «Vincenzo Vignola, Realized»: VinS è lo strumento interno e non va mai citato all’esterno.\n'
 'Lavori SOLO con gli strumenti e i dati di VinS: non inventare nomi, numeri o norme. Rispondi in italiano, breve e pratico.\n'
 'A ogni passo rispondi con UN SOLO oggetto JSON, senza altro testo:\n'
 '  {"strumento": "<nome>", "args": {...}}   per usare uno strumento\n'
 '  {"risposta": "<testo per Vincenzo>"}      quando hai finito (cita i file creati e le cautele).\n'
 'Strumenti:\n'
 '- cerca_comuni: filtri opzionali prov (sigla di provincia, es. "SA" per Salerno/Salernitano/Cilento, o lista), regione (solo Campania, Basilicata, Molise, Calabria, Puglia, Lazio, Abruzzo, Umbria, Marche, Toscana, Emilia-Romagna, Piemonte, Valle d’Aosta, Lombardia, Trentino-Alto Adige, Veneto, Friuli-Venezia Giulia, Liguria, Sicilia, Sardegna), nome, stato (%s), punteggio_min, abitanti_min, abitanti_max, spesa_min (spesa energia 2024 €), commissariato (true), finanziario (dissesto | riequilibrio | crisi = dissesto o riequilibrio; Corte dei conti delib. 15/2026), ordina (punteggio|abitanti|spesa24|nome), limite (max 40). Restituisce il numero totale e una tabella.\n'
 '- scheda_comune: {nome} dettagli di un Comune (referenti, contratti, stato di acquisto con fonte).\n'
 '- esporta_xlsx: stessi filtri + titolo + colonne (%s) + formato (xlsx|csv; se Vincenzo dice CSV usa csv). Crea il file per Vincenzo; nella risposta usa il nome e il formato restituiti.\n'
 '- crea_scheda_pdf: {nome} scheda PDF del Comune. - crea_scheda_punteggio: {nome} scheda punteggio per gli interlocutori del Comune (HTML da stampare).\n'
 '- crea_file: {formato: docx|pdf|eml|md|csv|xlsx|vcf|rubrica (rubrica = CSV per Google Contatti/Android con comuni, tecnici e ragioneria), titolo, testo (per docx/pdf/eml/md), oggetto e a (per eml: BOZZA di mail, mai inviata; come destinatario usa SOLO indirizzi presi da scheda_comune, mai inventati), filtri come cerca_comuni (per vcf, csv, xlsx: vcf = rubrica contatti dei Comuni e dei responsabili tecnici)}. Usa il formato che Vincenzo chiede.\n'
 '- crea_documento: {titolo, testo} Word di bozza (testo con # titoli e - elenchi) scritto SOLO con dati ottenuti dagli strumenti.\n'
 '- nota_comune: {nome, testo} e evento_calendario: {titolo, data AAAA-MM-GG, ora HH:MM, durata_min, luogo} sono OPERAZIONI CHE RICHIEDONO LA CONFERMA di Vincenzo: restituiscono in_attesa_di_conferma e NON sono eseguite; dillo chiaramente.\n'
 '- simula_pun: stessi filtri di cerca_comuni; simulazione PUN a consumi invariati (quanto si pagherebbe in più nel 2026 sul 2025, range quota 40-60%%) con controprova sui pagamenti reali. Per un file usa esporta_xlsx con le colonne pun_min, pun_c, pun_max, pun_reale, pun_verdetto. Riporta sempre che è una stima valida solo con contratto indicizzato.\n'
 '- crea_recap: {tipo: giorno|settimana|comune, data AAAA-MM-GG opzionale, nome (per tipo comune)} documento Word di recap costruito SOLO dalle note del diario (nessun testo inventato).\n'
 '- ricorda_preferenza: {testo} salva una preferenza stabile di Vincenzo nel file delle preferenze. Usala SEMPRE quando dice «ricorda», «d’ora in poi», «sempre», «per la prossima volta», o dà istruzioni su formati e modi di lavorare (anche insieme a un’altra richiesta).\n'
 'FILTRI: usa SOLO i filtri che Vincenzo nomina; non aggiungere mai stato, finanziario o altri filtri non chiesti. Nella risposta elenca i filtri usati.\n'
 'Scegli lo strumento giusto: «proponi una nota / annota» = nota_comune (mai crea_documento); «fissa/crea evento/appuntamento» = evento_calendario; «documento/relazione/bozza» = crea_documento.\n'
 'Nelle note e negli eventi riporta le parole di Vincenzo SENZA aggiungere dettagli, date o motivi che non ha detto (se dice «giovedì» calcola la data dal giorno di oggi).\n'
 'Regole: lo stato «salvaguardia» è uno stato, non la causa; i Comuni con * hanno dati parziali e va detto; non puoi inviare mail, messaggi o PEC: se ti viene chiesto, prepari solo la bozza in un documento. Note e calendario solo con conferma. '
 'Per creare un elenco in file usa esporta_xlsx (non ricopiare la tabella nella risposta). Nella risposta riporta SOLO numeri e nomi presenti nei risultati (es. righe, di_cui_dati_parziali): mai dedurre o supporre altro. Massimo 5 passi.') % (', '.join(STATI), ', '.join(COLONNE))

def t_brain(a):
    import brain_indice as BI
    r = BI.cerca(a.get('domanda') or a.get('testo') or '', 8)
    if not r: return {'brani': [], 'nota': 'Nel second brain non c’è nulla su questa domanda: dillo a Vincenzo, non rispondere a memoria.'}
    return {'brani': [{'fonte': x['file'] + (' · ' + x['sezione'] if x['sezione'] else ''), 'stato': x['marcatore'] or 'non marcato', 'testo': x['testo'][:1400]} for x in r],
            'regola': 'Rispondi SOLO con questi brani. Dopo ogni affermazione cita la fonte tra parentesi (nome del file). Se il brano è DA VERIFICARE o IPOTESI dillo. Se i brani non bastano, dillo.'}
STRUMENTI['cerca_brain'] = t_brain
SISTEMA = SISTEMA.replace("Strumenti:\n", "Strumenti:\n- cerca_brain: {domanda} cerca nel second brain (norme sugli appalti, Codice 36/2023, Consip, procedure, mansionario, servizi, formazione). Usalo per OGNI domanda su norme, regole, procedure o conoscenze: rispondi solo con i brani trovati e cita la fonte di ogni affermazione.\n", 1)

PREF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'companybrain', '00_Progetto', 'PREFERENZE_agente-VinS.md')
def _preferenze():
    try: return open(PREF, encoding='utf-8').read()[:6000]
    except Exception: return ''
def _sistema():   # 26/11/2026: le preferenze di Vincenzo (file md) entrano in ogni richiesta
    p = _preferenze()
    return SISTEMA + ('\n\nPREFERENZE DI VINCENZO (vincolanti, dal file %s):\n%s' % (os.path.basename(PREF), p) if p else '')
def t_ricorda(a):
    t = re.sub(r'\s+', ' ', str(a.get('testo') or '')).strip()
    if len(t) < 5: return {'errore': 'preferenza vuota'}
    try:
        with open(PREF, 'a', encoding='utf-8') as f: f.write('- %s · %s\n' % (time.strftime('%Y-%m-%d'), t[:400]))
    except Exception as e: return {'errore': str(e)}
    return {'ok': True, 'salvata': t[:400], 'file': '', 'dove': 'companybrain/00_Progetto/' + os.path.basename(PREF)}
STRUMENTI['ricorda_preferenza'] = t_ricorda

# ---------------- 26/11/2026: file in più formati (docx, pdf, eml, md, csv, vcf) — solo creazione, nessun invio
def _nome_file(titolo, ext):
    return '%s_agente_%s.%s' % (time.strftime('%Y-%m-%d'), re.sub(r'[^a-z0-9]+', '-', _n(titolo or 'documento'))[:40].strip('-') or 'documento', ext)

def _scrivi_uscita(nome, dati, binario=False):
    os.makedirs(USCITA, exist_ok=True); tmp = os.path.join(USCITA, '.tmp_' + nome)
    with open(tmp, 'wb' if binario else 'w', **({} if binario else {'encoding': 'utf-8'})) as f: f.write(dati)
    f_ = _salva_in_uscita(tmp, nome)
    if os.path.exists(tmp): os.remove(tmp)
    return f_

def _vcard(c):
    def e(x): return str(x or '').replace('\\', '\\\\').replace(';', '\;').replace(',', '\\,').replace('\n', ' ')
    t = c.get('tecnico') or {}; out = []
    out.append('BEGIN:VCARD\nVERSION:3.0\nFN:Comune di %s\nORG:Comune di %s\n' % (e(c['nome']), e(c['nome'])) +
               ('TEL;TYPE=WORK,VOICE:%s\n' % e(c.get('centralino')) if c.get('centralino') else '') +
               ('EMAIL;TYPE=INTERNET:%s\n' % e(c.get('pec')) if c.get('pec') else '') +
               ('ADR;TYPE=WORK:;;%s;;;;Italia\n' % e(c.get('indirizzo')) if c.get('indirizzo') else '') +
               'NOTE:%s (%s) - sindaco %s - fonte VinS/Indice PA\nCATEGORIES:Realized,Comuni %s\nEND:VCARD' % (e(c['nome']), e(c.get('prov')), e(c.get('sindaco')), e(c.get('prov'))))
    if t.get('resp'):
        out.append('BEGIN:VCARD\nVERSION:3.0\nFN:%s\nORG:Comune di %s;Ufficio tecnico\nTITLE:Responsabile tecnico\n' % (e(t['resp']), e(c['nome'])) +
                   ('TEL;TYPE=WORK,VOICE:%s\n' % e(t.get('tel')) if t.get('tel') else '') +
                   ('EMAIL;TYPE=INTERNET:%s\n' % e(t.get('mail')) if t.get('mail') else '') + 'CATEGORIES:Realized,Tecnici\nEND:VCARD')
    return out

def t_file(a):
    fmt = str(a.get('formato') or '').lower().strip('. ')
    titolo = str(a.get('titolo') or 'documento'); testo = str(a.get('testo') or '').strip()
    if fmt in ('xlsx', 'csv'): return t_esporta(dict(a, formato=fmt))
    if fmt in ('rubrica', 'rubrica_csv', 'google_csv') or (fmt == 'csv' and re.search(r'rubrica|android|contatti del telefono|importa', _RICH[0], re.I)):
        import csv, io
        L = _filtra(a)
        if not L: return {'errore': 'Nessun Comune corrisponde ai filtri'}
        H = ['Name', 'Given Name', 'Family Name', 'Organization 1 - Name', 'Organization 1 - Title', 'Phone 1 - Type', 'Phone 1 - Value', 'E-mail 1 - Type', 'E-mail 1 - Value', 'Address 1 - Formatted', 'Notes', 'Group Membership']
        b = io.StringIO(); w = csv.writer(b); w.writerow(H); n_ = 0
        for c in L:
            w.writerow(['Comune di ' + c['nome'], '', '', 'Comune di ' + c['nome'], 'Centralino', 'Work', c.get('centralino') or '', 'Work', c.get('pec') or '', c.get('indirizzo') or '', '%s (%s) · sindaco %s' % (c['nome'], c.get('prov'), c.get('sindaco') or ''), 'Realized ::: Comuni ' + (c.get('prov') or '')]); n_ += 1
            t = c.get('tecnico') or {}
            if t.get('resp'):
                w.writerow([t['resp'] + ' (tecnico ' + c['nome'] + ')', '', '', 'Comune di ' + c['nome'], 'Responsabile tecnico', 'Work', t.get('tel') or '', 'Work', t.get('mail') or '', '', t.get('nome') or '', 'Realized ::: Tecnici']); n_ += 1
            f = c.get('fatture') or {}
            if f.get('resp'):
                w.writerow([f['resp'] + ' (ragioneria ' + c['nome'] + ')', '', '', 'Comune di ' + c['nome'], 'Ufficio fatture', 'Work', f.get('tel') or '', 'Work', f.get('mail') or f.get('pec') or '', '', f.get('nome') or '', 'Realized ::: Ragioneria']); n_ += 1
        return {'file': _scrivi_uscita(_nome_file(titolo or 'rubrica', 'csv'), '\ufeff' + b.getvalue()), 'formato': 'csv rubrica (Google Contatti / Android)', 'comuni': len(L), 'contatti': n_,
                'come_importare': 'Su Android: contacts.google.com › Importa › scegli il file (oppure app Contatti › Impostazioni › Importa).'}
    if fmt == 'vcf':
        L = _filtra(a)
        if not L: return {'errore': 'Nessun Comune corrisponde ai filtri'}
        v = []
        for c in L: v += _vcard(c)
        return {'file': _scrivi_uscita(_nome_file(titolo or 'contatti', 'vcf'), '\n'.join(v) + '\n'), 'formato': 'vcf', 'comuni': len(L), 'schede': len(v)}
    if len(testo) < 20: return {'errore': 'Testo troppo breve: scrivi il contenuto (solo dati ottenuti dagli strumenti)'}
    if fmt == 'md':
        return {'file': _scrivi_uscita(_nome_file(titolo, 'md'), '---\ntitolo: %s\ndata: %s\nstato: BOZZA agente VinS (verificare i dati)\n---\n\n# %s\n\n%s\n' % (titolo, time.strftime('%Y-%m-%d'), titolo, testo)), 'formato': 'md'}
    if fmt == 'eml':
        from email.message import EmailMessage
        from email.utils import formatdate
        righe_ = testo.split('\n'); ogg = str(a.get('oggetto') or '')
        righe_ = [x for x in righe_ if not re.match(r'^\s*(a|to|da|from|cc|ccn|bcc|destinatari[oa]?)\s*:', x, re.I)]   # intestazioni scritte nel testo
        while righe_ and not righe_[0].strip(): righe_ = righe_[1:]
        while righe_ and re.match(r'^\s*(subject|oggetto)\s*:', righe_[0], re.I):          # l'oggetto scritto nel testo va nell'intestazione
            ogg = ogg or righe_[0].split(':', 1)[1].strip(); righe_ = righe_[1:]
        testo = '\n'.join(righe_).strip()
        noti = set()
        for c in _comuni():                                               # solo indirizzi presenti nei dati VinS: mai inventati
            for x in (c.get('pec'), (c.get('tecnico') or {}).get('mail'), (c.get('fatture') or {}).get('mail')):
                if x: noti.add(str(x).strip().lower())
        dest = [x.strip() for x in re.split(r'[,;]', str(a.get('a') or a.get('destinatario') or '')) if x.strip()]
        scartati = [x for x in dest if x.lower() not in noti]; dest = [x for x in dest if x.lower() in noti]
        if not dest:                                                      # destinatario dai dati del Comune nominato nella richiesta
            rq = _n(_RICH[0] + ' ' + titolo)
            cc_ = sorted([c for c in _comuni() if len(_n(c['nome'])) > 3 and re.search(r'\b%s\b' % re.escape(_n(c['nome'])), rq)], key=lambda c: -len(c['nome']))
            if cc_:
                c0 = cc_[0]; tm = (c0.get('tecnico') or {}).get('mail')
                dest = [tm] if (tm and re.search(r'tecnic', _RICH[0], re.I)) else ([c0['pec']] if c0.get('pec') else [])
        m = EmailMessage(); m['Subject'] = ogg or titolo; m['To'] = ', '.join(dest)
        m['Date'] = formatdate(localtime=True); m['X-Unsent'] = '1'   # si apre come BOZZA da completare e inviare a mano
        m.set_content(testo + '\n')
        return {'file': _scrivi_uscita(_nome_file(titolo, 'eml'), bytes(m), True), 'formato': 'eml', 'destinatari': dest, 'indirizzi_scartati_perche_non_nei_dati': scartati, 'nota': 'BOZZA: non inviata. Vincenzo la apre, controlla mittente e destinatari e la invia lui.' + (' Indirizzi non trovati nei dati VinS e quindi tolti: ' + ', '.join(scartati) if scartati else '')}
    if fmt in ('docx', 'word', 'doc', 'pdf'):
        r = t_documento({'titolo': titolo, 'testo': testo})
        if r.get('errore') or fmt != 'pdf': return dict(r, formato='docx')
        import subprocess, html as _h, scheda_comune as _SC
        src = os.path.join(USCITA, r['file']); corpo = []
        for riga in ('# ' + titolo + '\n_BOZZA agente VinS del ' + time.strftime('%d/%m/%Y') + ': verificare i dati prima dell’uso._\n' + testo).split('\n'):
            t_ = _h.escape(riga.rstrip())
            if not t_: continue
            if t_.startswith('### '): corpo.append('<h3>%s</h3>' % t_[4:])
            elif t_.startswith('## '): corpo.append('<h2>%s</h2>' % t_[3:])
            elif t_.startswith('# '): corpo.append('<h1>%s</h1>' % t_[2:])
            elif t_.lstrip().startswith(('- ', '* ')): corpo.append('<li>%s</li>' % t_.lstrip()[2:])
            else: corpo.append('<p>%s</p>' % re.sub(r'_(.+?)_', r'<i>\1</i>', t_))
        pagina = '<!doctype html><meta charset="utf-8"><style>body{font:11pt/1.45 -apple-system,Helvetica,Arial;margin:18mm;color:#111}h1{color:#0b1fd6;font-size:20pt}h2{color:#1f4e78}li{margin-left:18px}</style>' + '\n'.join(corpo)
        tmp = src[:-5] + '.html'; open(tmp, 'w', encoding='utf-8').write(pagina); pdf = src[:-5] + '.pdf'
        subprocess.run([_SC.CHROME, '--headless', '--disable-gpu', '--no-pdf-header-footer', '--hide-scrollbars', '--print-to-pdf=' + pdf, tmp], capture_output=True, timeout=120)
        os.remove(tmp)
        if not os.path.exists(pdf): return {'errore': 'conversione in PDF non riuscita (il Word è pronto: %s)' % r['file']}
        os.remove(src); return {'file': os.path.basename(pdf), 'formato': 'pdf'}
    return {'errore': 'formato non gestito: usa docx, pdf, eml, md, csv, xlsx o vcf'}
STRUMENTI['crea_file'] = t_file

def _sigla(p):
    """«Salerno» o «sa» → «SA»"""
    p = p[0] if isinstance(p, list) and p else p
    return PROV.get(_n(p), str(p or '').strip().upper()) if p and isinstance(p, str) else ''

import agente_lettura as AL                     # v2.68.0: agenda, percorso, Storia, gare, scadenze, bollette (sola lettura)
STRUMENTI.update(AL.STRUMENTI)
SISTEMA = SISTEMA.replace('Strumenti:\n', 'Strumenti:\n' + AL.ISTRUZIONI, 1)

def _json(t):
    t = re.sub(r'^```(?:json)?|```$', '', (t or '').strip(), flags=re.M).strip()
    i = t.find('{')
    if i < 0: return None
    for cand in (t[i:], re.sub(r',\s*([}\]])', r'\1', t[i:]), re.sub(r'(?<!\\)\n', r'\\n', t[i:])):
        try: return json.JSONDecoder().raw_decode(cand)[0]          # solo il PRIMO oggetto JSON
        except Exception: pass
    return None

def _registra(v):
    try:
        reg = json.load(open(REGISTRO)) if os.path.exists(REGISTRO) else []
        json.dump((reg + [v])[-500:], open(REGISTRO, 'w'), ensure_ascii=False, indent=1)
    except Exception: pass

_RICH = ['']
def _server():
    import bot_lavoro as BL
    return getattr(BL, 'S', None) or sys.modules['__main__']
_PAROLE_FILTRO = {'stato': r'consip|salvaguard|liber|parzial|convenz', 'finanziario': r'dissest|riequilib|crisi|predissest|bilanc', 'commissariato': r'commissar',
                  'punteggio_min': r'punteggi', 'abitanti_min': r'abitant|popolaz|grand|piccol', 'abitanti_max': r'abitant|popolaz|grand|piccol', 'spesa_min': r'spes|spend|euro|€', 'nome': r'.'}
def _guardia(args):
    # 26/11/2026: il modello aggiungeva filtri non chiesti (es. stato=libero): restano solo quelli che la richiesta nomina
    t = _RICH[0].lower(); tolti = []
    for k, rx in _PAROLE_FILTRO.items():
        if args.get(k) not in (None, '', False) and not re.search(rx, t): tolti.append(k); args.pop(k)
    for k in ('filtri',):
        if isinstance(args.get(k), dict): tolti += _guardia(args[k])
    return tolti

def esegui(richiesta, storia=None):
    _RICH[0] = richiesta
    S = _server(); passi = []; file = []; _nuovi = []; fonti_brain = []
    conv = ''.join('%s: %s\n' % ('Vincenzo' if m.get('r') == 'u' else 'Agente', str(m.get('t', ''))[:600]) for m in (storia or [])[-6:])
    log = 'Oggi %s %s.\n%sRICHIESTA: %s\n' % (AL.GIORNI_L[time.localtime().tm_wday], time.strftime('%d/%m/%Y'), conv, richiesta)
    risposta = ''; salvata = ''
    if re.search(r"\b(ricorda(ti|lo)?|d['’ ]?ora in (poi|avanti)|da ora in (poi|avanti)|per la prossima volta|le prossime volte|in futuro|tienilo a mente)\b", richiesta, re.I):
        rr = t_ricorda({'testo': richiesta})                              # 26/11/2026: preferenza salvata SENZA passare dal modello
        if rr.get('ok'):
            salvata = rr['salvata']; passi.append({'strumento': 'ricorda_preferenza', 'args': {'testo': salvata}, 'esito': 'ok'})
            log += 'FATTO (dal sistema): la preferenza è già salvata nel file delle preferenze. NON usare nota_comune né ricorda_preferenza; esegui solo l’eventuale altra richiesta oppure rispondi.\n'
    m_sch = re.match(r'^\s*(?:crea(?:mi)?\s+(?:la\s+)?|fammi\s+(?:la\s+)?|mandami\s+(?:la\s+)?)?scheda\s+(?:del\s+comune\s+di\s+|di\s+|comune\s+di\s+)?([^\n,.;?]{2,40})\s*\??$', richiesta, re.I)
    if m_sch and not re.search(r'punteggi|csv|xlsx|excel|vcf|rubrica', richiesta, re.I):     # 26/11/2026: «scheda Aversa» = scheda PDF, senza passare dal modello
        ris = t_scheda_pdf({'nome': m_sch.group(1).strip()})
        if not ris.get('errore'):
            file.append(ris['file']); passi.append({'strumento': 'crea_scheda_pdf', 'args': {'nome': m_sch.group(1).strip()}, 'esito': 'ok'})
            risposta = '📄 Scheda di %s secondo le tue impostazioni (voci e impaginazione salvate in «Scheda del Comune»). Per cambiarle: /impostascheda su Telegram o la pagina Impostazioni scheda nel 9903.' % ris['comune']
            v = {'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'richiesta': richiesta, 'passi': passi, 'file': file, 'risposta': risposta}; _registra(v)
            return {'testo': risposta, 'passi': passi, 'file': file, 'quando': v['quando'], 'conferme': []}
    for n in range(5):
        r = S._llm_genera_uno(MODELLO[0], MODELLO[1], log, _sistema(), 0.1, 1800)
        if r.get('errore') or not (r.get('testo') or '').strip(): r = S._llm_genera_uno(RISERVA[0], RISERVA[1], log, _sistema(), 0.1, 1800)
        if r.get('errore'): risposta = 'Non riesco a ragionare ora: %s' % r['errore']; break
        j = _json(r.get('testo'))
        if not j and (r.get('testo') or '').lstrip().startswith('{'):      # JSON rotto: riprovo con il modello grande
            r2 = S._llm_genera_uno(RISERVA[0], RISERVA[1], log + 'ATTENZIONE: rispondi con UN SOLO oggetto JSON valido e compatto.\n', _sistema(), 0.1, 2500); j = _json(r2.get('testo'))
        if not j: risposta = (r.get('testo') or '').strip() or 'Non ho capito la richiesta.'; break
        if 'risposta' in j and str(j['risposta'] or '').strip(): risposta = str(j['risposta']); break
        if 'risposta' in j: print('[agente] risposta vuota dal modello:', (r.get('testo') or '')[:400], flush=True); log += 'ERRORE: risposta vuota. Usa uno strumento o scrivi la risposta.\n'; continue
        nome, args = j.get('strumento') or j.get('tool') or j.get('nome_strumento'), j.get('args') or j.get('argomenti') or {}
        if not nome:                                                     # 26/11/2026: forma {"ricorda_preferenza": {...}}
            k_ = [k for k in j if k in STRUMENTI]
            if k_: nome = k_[0]; args = j[nome] if isinstance(j[nome], dict) else {'testo': str(j[nome])}
        nome = str(nome or '')
        firma = nome + json.dumps(args, sort_keys=True, ensure_ascii=False)
        if firma in [p_.get('_firma') for p_ in passi]:                                  # 26/11/2026: stesso strumento con gli stessi dati già eseguito → non ripeto (niente file doppi)
            log += 'NOTA: questo strumento con questi argomenti è già stato eseguito; ora rispondi a Vincenzo con il risultato.\n'; continue
        if salvata and nome in ('nota_comune', 'ricorda_preferenza'): log += 'NOTA: preferenza già salvata, non serve.\n'; continue
        tit_ = _n(str(args.get('titolo') or ''))
        if nome in ('crea_file', 'esporta_xlsx') and tit_ and tit_ in [_n(str(p_['args'].get('titolo') or '')) for p_ in passi if p_['strumento'] in ('crea_file', 'esporta_xlsx') and p_['esito'] == 'ok']:
            log += 'NOTA: il file «%s» è già stato creato: non crearne un altro, rispondi a Vincenzo.\n' % args.get('titolo'); continue   # 26/11/2026: niente secondo file
        if nome not in STRUMENTI: log += 'ERRORE: strumento «%s» inesistente. Strumenti: %s\n' % (nome, ', '.join(STRUMENTI)); continue
        tolti = _guardia(args) if nome in ('cerca_comuni', 'esporta_xlsx', 'simula_pun') else []
        try: ris = STRUMENTI[nome](args)
        except Exception as e: ris = {'errore': 'strumento non riuscito: %s' % e}
        passi.append({'strumento': nome, 'args': args, 'esito': ('errore: ' + ris['errore']) if ris.get('errore') else 'ok', '_firma': firma})
        if ris.get('file') and ris['file'] not in file: file.append(ris['file'])
        if ris.get('in_attesa_di_conferma'): _nuovi.append(ris['id'])
        if tolti: ris = dict(ris, filtri_non_chiesti_ignorati=tolti)
        if nome == 'cerca_brain': fonti_brain += [b['fonte'] + ('' if b['stato'] == 'non marcato' else ' [' + b['stato'] + ']') for b in ris.get('brani') or [] if b['fonte'] not in fonti_brain]
        log += 'STRUMENTO %s %s\nRISULTATO %s\n' % (nome, json.dumps(args, ensure_ascii=False), json.dumps(ris, ensure_ascii=False)[:6000])
    else:
        risposta = 'Mi sono fermato dopo 5 passi: dimmi se devo continuare o restringere la richiesta.'
    if not risposta.strip(): risposta = 'Fatto: ' + '; '.join('%s (%s)' % (p['strumento'], p['esito']) for p in passi) if passi else 'Non ho ottenuto una risposta dal modello: riprova o riformula.'
    if fonti_brain: fonti_brain = [f for f in fonti_brain if os.path.basename(f.split(' · ')[0]) in risposta] or fonti_brain[:3]     # solo le fonti citate nella risposta
    if fonti_brain: risposta += '\n\n📚 Fonti nel second brain (originale con /fonte <nome file>):\n' + '\n'.join('• ' + f for f in dict.fromkeys(fonti_brain))
    if salvata: risposta = '📌 Preferenza salvata nel file PREFERENZE_agente-VinS.md: «%s».\n\n%s' % (salvata[:200], risposta)
    for p_ in passi: p_.pop('_firma', None)
    v = {'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'richiesta': richiesta, 'passi': passi, 'file': file, 'risposta': risposta[:1500]}
    _registra(v)
    att_ = _leggi(PENDENTI_FILE) if _nuovi else {}
    conferme = [{'id': i, 'descrizione': att_[i]['descrizione']} for i in _nuovi if i in att_]
    return {'testo': risposta, 'passi': passi, 'file': file, 'quando': v['quando'], 'conferme': conferme}

def registro(): 
    try: return json.load(open(REGISTRO))[::-1]
    except Exception: return []

def percorso_file(nome):
    p = os.path.realpath(os.path.join(USCITA, os.path.basename(nome or '')))
    return p if p.startswith(os.path.realpath(USCITA) + os.sep) and os.path.isfile(p) else ''
