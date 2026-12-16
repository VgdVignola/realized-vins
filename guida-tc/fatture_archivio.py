"""VinS Realized · Archivio delle fatture di energia elettrica e compilazione del modulo EE.xlsx per Comune (server 9003).

Nella cartella fatture (vedi fatture_estrai.cartella_fatture):
  raw/                      fatture caricate, così come arrivano (mai cancellate)
  archivio/Comune/Anno/Fornitore/AAAA-MM-GG_Fornitore_POD_Numero.pdf     copie rinominate e ordinate
  archivio/_da_classificare/   fornitore non riconosciuto
  indice.json               una voce per fattura (impronta sha256 -> dati estratti)
  correzioni.json           correzioni fatte a mano dalla dashboard (vincono sui dati estratti)
  lotti/<id>.json           ogni gruppo di fatture caricato, con tempi e risultati
  uscita/Comparazione_<Comune>_<gestore>_<data fattura>_pod<N>.xlsx   moduli compilati (uno nuovo a ogni download, i vecchi restano)
Nulla viene cancellato: i dati si aggiungono."""
import os, re, shutil, threading, time
from copy import copy
import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import PatternFill
import fatture_estrai as FE
import fatture_analisi as FA

GIALLO = PatternFill('solid', fgColor='FFF2A8')
BLOCCO = threading.Lock()
RIGA_PRIMA, RIGHE_MODELLO = 8, 41          # nel modulo EE i POD vanno dalla riga 8 alla 48


def percorsi(cart):
    return {k: os.path.join(cart, v) for k, v in (('raw', 'raw'), ('archivio', 'archivio'), ('indice', 'indice.json'), ('correzioni', 'correzioni.json'),
                                                    ('lotti', 'lotti'), ('uscita', 'uscita'), ('modelli', 'modelli'))}


def indice(cart): return FE.leggi_json(percorsi(cart)['indice'], {}) or {}
def correzioni(cart): return FE.leggi_json(percorsi(cart)['correzioni'], {}) or {}


def con_correzioni(v, corr):
    c = corr.get(v['sha'], {})
    if not c: return v
    d = dict(v['dati']) | {k: x['valore'] for k, x in c.items()}
    return v | {'dati': d, 'corretti': sorted(c)}


def nuovo_lotto(cart, nota=''):
    lid = time.strftime('%Y%m%d-%H%M%S')
    p = os.path.join(percorsi(cart)['lotti'], lid + '.json')
    while os.path.exists(p): lid += 'b'; p = os.path.join(percorsi(cart)['lotti'], lid + '.json')
    FE.scrivi_json(p, {'id': lid, 'inizio': time.strftime('%Y-%m-%d %H:%M:%S'), 't0': time.time(), 'nota': nota, 'voci': []})
    return lid


def lotto(cart, lid): return FE.leggi_json(os.path.join(percorsi(cart)['lotti'], lid + '.json'))


def lotti(cart):
    d = percorsi(cart)['lotti']
    L = [FE.leggi_json(os.path.join(d, f)) for f in sorted(os.listdir(d), reverse=True)] if os.path.isdir(d) else []
    return [l for l in L if l]


def _nome_libero(p):
    if not os.path.exists(p): return p
    b, e = os.path.splitext(p); i = 2
    while os.path.exists(f'{b}_{i}{e}'): i += 1
    return f'{b}_{i}{e}'


def elabora_file(cart, percorso_raw, nome_originale, lid, M=None, imp=None):
    """legge una fattura già salvata in raw/, la archivia e la mette nell'indice. Ritorna la voce (con 'esito')."""
    P = percorsi(cart); M = M or FE.modelli(cart); imp = imp or FE.impostazioni(cart)
    t0 = time.time(); sha = FE.impronta(percorso_raw)
    with BLOCCO:
        I = indice(cart)
        if sha in I:
            voce = {'sha': sha, 'nome_originale': nome_originale, 'esito': 'doppione', 'stato': 'rosso', 'raw': os.path.relpath(percorso_raw, cart),
                    'note': [f"file già caricato il {I[sha].get('caricato', '')} (lotto {I[sha].get('lotto', '')})"], 'dati': I[sha]['dati']}
            elenco = [voce]
        else:
            testo = FE.testo_pdf(percorso_raw)
            parti = FE.estrai_tutti(testo, M, imp)     # una voce per POD: di solito una sola, tante se il PDF ha più utenze
            elenco, dest = [], None
            for i, d in enumerate(parti):
                k = chiave_parte(sha, i)
                gemella = next((v for v in I.values() if d.get('pod') and v['dati'].get('pod') == d.get('pod')
                                and v['dati'].get('numero_fattura') and v['dati'].get('numero_fattura') == d.get('numero_fattura')), None)
                if gemella:
                    voce = {'sha': k, 'nome_originale': nome_originale, 'esito': 'doppione', 'stato': 'rosso', 'dati': d, 'raw': os.path.relpath(percorso_raw, cart),
                            'note': [f"stessa fattura ({d.get('numero_fattura')}, POD {d.get('pod')}) già in archivio come {gemella.get('nome_archivio')}"]}
                else:
                    if dest is None:     # il PDF si copia in archivio una volta sola, anche se ha tanti POD
                        dest = copia_in_archivio(cart, percorso_raw, d, len(parti))
                    voce = {'sha': k, 'nome_originale': nome_originale, 'raw': os.path.relpath(percorso_raw, cart),
                            'archivio': os.path.relpath(dest, cart), 'nome_archivio': os.path.basename(dest), 'lotto': lid,
                            'caricato': time.strftime('%Y-%m-%d %H:%M'), 'stato': d['stato'], 'note': d['note'], 'dati': d,
                            'esito': 'riconosciuta' if d.get('fornitore') else 'non riconosciuta'}
                    I[k] = voce
                elenco.append(voce)
            FE.scrivi_json(P['indice'], I)
            voce = elenco[0]
        sec = round(time.time() - t0, 2)
        for v in elenco: v['secondi'] = sec
        if lid:
            pl = os.path.join(P['lotti'], lid + '.json'); L = FE.leggi_json(pl) or {'id': lid, 'voci': []}
            for v in elenco:
                L['voci'].append({k: v.get(k) for k in ('sha', 'nome_originale', 'esito', 'stato', 'note', 'secondi', 'nome_archivio', 'raw')})
            L['fine'] = time.strftime('%Y-%m-%d %H:%M:%S'); L['durata'] = round(time.time() - L.get('t0', time.time()), 1)
            FE.scrivi_json(pl, L)
    if len(elenco) > 1: voce = voce | {'parti': len(elenco)}
    return voce


def chiave_parte(sha, i):
    """chiave nell'indice: l'impronta del PDF per il primo POD, impronta-p002, -p003… per gli altri POD dello stesso PDF"""
    return sha if i == 0 else f'{sha}-p{i + 1:03d}'


def copia_in_archivio(cart, src, d, n_pod=1):
    """copia il PDF in archivio/Comune/Anno/Fornitore/ (o _da_classificare) e ritorna il percorso; con più POD il nome dice quanti"""
    P = percorsi(cart)
    if d.get('fornitore') and d.get('pod'):
        dest_dir = os.path.join(P['archivio'], FE.cartella_archivio(d))
        nome = FE.nome_archivio(d if n_pod == 1 else d | {'pod': f'{n_pod}POD'})
    else:
        dest_dir = os.path.join(P['archivio'], '_da_classificare'); nome = os.path.basename(src)
    os.makedirs(dest_dir, exist_ok=True)
    dest = _nome_libero(os.path.join(dest_dir, nome)); shutil.copy2(src, dest)
    return dest


def salva_caricato(cart, lid, nome, dati):
    """salva i byte arrivati dal browser in raw/<lotto>/ e li elabora"""
    nome = re.sub(r'[\\/:*?"<>|]', '_', os.path.basename(nome or 'fattura.pdf')) or 'fattura.pdf'
    d = os.path.join(percorsi(cart)['raw'], lid); os.makedirs(d, exist_ok=True)
    p = _nome_libero(os.path.join(d, nome))
    with open(p, 'wb') as f: f.write(dati)
    return elabora_file(cart, p, nome, lid)


def leggi_cartella_raw(cart):
    """elabora i PDF messi a mano in raw/ (anche nelle sottocartelle) che non sono ancora nell'indice"""
    P = percorsi(cart); I = indice(cart); noti = {v.get('raw') for v in I.values()} | {v.get('raw') for l in lotti(cart) for v in l.get('voci', [])}
    nuovi = []
    for radice, _, files in os.walk(P['raw']):
        for f in sorted(files):
            if f.lower().endswith('.pdf') and os.path.relpath(os.path.join(radice, f), cart) not in noti: nuovi.append(os.path.join(radice, f))
    if not nuovi: return None, 0
    lid = nuovo_lotto(cart, 'letti dalla cartella raw'); M = FE.modelli(cart); imp = FE.impostazioni(cart)
    for p in nuovi: elabora_file(cart, p, os.path.basename(p), lid, M, imp)
    return lid, len(nuovi)


def rielabora(cart, solo_non_riconosciute=True):
    """rilegge le fatture in archivio con i modelli di adesso (dopo aver creato o corretto un modello).
    Le non riconosciute riconosciute ora vengono copiate anche nella cartella giusta (la copia in _da_classificare resta)."""
    P = percorsi(cart); M = FE.modelli(cart); imp = FE.impostazioni(cart); n = 0; t0 = time.time()
    with BLOCCO:
        I = indice(cart)
        for sha in [k for k in I if '-p' not in k]:     # un PDF alla volta (le voci -p002… sono gli altri POD dello stesso PDF)
            v = I[sha]
            if solo_non_riconosciute and v['dati'].get('fornitore'): continue
            src = os.path.join(cart, v.get('archivio') or v.get('raw') or '')
            if not os.path.isfile(src): continue
            parti = FE.estrai_tutti(FE.testo_pdf(src), M, imp)
            archivio = v.get('archivio') or ''
            if parti[0].get('fornitore') and parti[0].get('pod') and '_da_classificare' in archivio:
                archivio = os.path.relpath(copia_in_archivio(cart, src, parti[0], len(parti)), cart)     # la copia in _da_classificare resta
            for i, d in enumerate(parti):
                k = chiave_parte(sha, i)
                w = I.get(k) or {x: v.get(x) for x in ('nome_originale', 'raw', 'lotto', 'caricato')} | {'sha': k}
                if archivio: w.update(archivio=archivio, nome_archivio=os.path.basename(archivio))
                w.update(dati=d, stato=d['stato'], note=d['note'],
                         esito='riconosciuta' if d.get('fornitore') else 'non riconosciuta', rielaborata=time.strftime('%Y-%m-%d %H:%M'))
                I[k] = w; n += 1
        FE.scrivi_json(P['indice'], I)
    return n, round(time.time() - t0, 1)


def correggi(cart, sha, campo, valore):
    if campo not in FE.CAMPI_CORREGGIBILI: raise ValueError('campo non correggibile: ' + campo)
    if campo in ('kwh', 'tensione', 'iva'): valore = None if valore in ('', None) else int(round(FE.num(valore) or 0))
    elif campo in ('kw_imp', 'kw_disp'): valore = None if valore in ('', None) else FE.num(valore)
    with BLOCCO:
        C = correzioni(cart); C.setdefault(sha, {})[campo] = {'valore': valore, 'quando': time.strftime('%Y-%m-%d %H:%M')}
        FE.scrivi_json(percorsi(cart)['correzioni'], C)


def voci(cart):
    C = correzioni(cart)
    return [con_correzioni(v, C) for v in indice(cart).values()]


def per_comune(cart):
    """Comune -> {POD -> voce più recente} (solo fatture lette, non i doppioni né le non riconosciute)"""
    R = {}
    for v in voci(cart):
        d = v['dati']
        if not d.get('fornitore') or not d.get('pod') or not d.get('comune'): continue
        prec = R.setdefault(d['comune'], {}).get(d['pod'])
        if prec is None or (d.get('data_iso') or '') > (prec['dati'].get('data_iso') or ''): R[d['comune']][d['pod']] = v
    return R


def modello_xlsx(cart):
    p = os.path.join(cart, 'EE.xlsx')
    return p if os.path.isfile(p) else os.path.join(FE.MODELLI_BASE, 'EE.xlsx')


def nome_comparazione(cart, comune, righe):
    """Comparazione_<Comune>_<gestore>_<data fattura più recente aaaa-mm-gg>_pod<N>.xlsx; se esiste già aggiunge _2, _3 (non sovrascrive)"""
    pulito = lambda t: re.sub(r'[^A-Za-z0-9]+', '-', str(t)).strip('-')
    gest = []
    for v in righe:
        g = pulito(re.sub(r'(?i)\b(s\.?p\.?a|s\.?r\.?l|energia elettrica)\b\.?', '', v['dati'].get('fornitore') or '?'))
        if g and g not in gest: gest.append(g)
    date = sorted(v['dati'].get('data_iso') for v in righe if v['dati'].get('data_iso'))
    base = f"Comparazione_{pulito(comune)}_{'-'.join(gest) or 'gestore'}_{date[-1] if date else time.strftime('%Y-%m-%d')}_pod{len(righe)}"
    d = percorsi(cart)['uscita']; out = os.path.join(d, base + '.xlsx'); i = 2
    while os.path.exists(out): out = os.path.join(d, f'{base}_{i}.xlsx'); i += 1
    return out


def compila_xlsx(cart, comune, offerta=None):
    """compila il modulo EE per un Comune: una riga per POD (la fattura più recente), righe aggiunte oltre le 41 del modello"""
    t0 = time.time(); tutti = per_comune(cart).get(comune)
    if not tutti: raise ValueError('nessuna fattura letta per ' + comune)
    righe = sorted(tutti.values(), key=lambda v: v['dati']['pod'])
    wb = openpyxl.load_workbook(modello_xlsx(cart)); ws = wb['LUCE'] if 'LUCE' in wb.sheetnames else wb.active
    extra = len(righe) - RIGHE_MODELLO
    if extra > 0:     # aggiunge righe prima della legenda, con lo stesso stile dell'ultima riga POD
        ultima = RIGA_PRIMA + RIGHE_MODELLO - 1
        ws.insert_rows(ultima + 1, extra)
        for r in range(ultima + 1, ultima + 1 + extra):
            ws.row_dimensions[r].height = ws.row_dimensions[ultima].height
            for c in range(2, 21):
                s, t = ws.cell(ultima, c), ws.cell(r, c)
                if s.has_style: t._style = copy(s._style)
            ws.cell(r, 2).value = r - RIGA_PRIMA + 1
    d0 = righe[0]['dati']
    sede = FE.indirizzo(' '.join(x for x in (d0.get('sede'), d0.get('sede_2')) if x))
    ws['E3'] = 'COMUNE DI ' + comune.upper(); ws['G3'] = d0.get('piva_cliente') or ''
    ws['E4'] = d0.get('cf_cliente') or d0.get('piva_cliente') or ''
    ws['G4'] = next((v['dati'].get('pec') for v in righe if v['dati'].get('pec')), '') or next((v['dati'].get('email') for v in righe if v['dati'].get('email')), '')
    ws['E5'] = ' '.join(x for x in (sede['toponimo'], sede['via']) if x); ws['G5'] = sede['civico']
    ws['J5'] = sede['citta']; ws['M5'] = sede['cap']; ws['O5'] = sede['prov']
    col = {'C': 'pod', 'D': 'kwh', 'G': 'iva', 'H': 'toponimo', 'I': 'via', 'J': 'civico', 'K': 'citta', 'L': 'cap', 'M': 'prov',
           'N': 'fornitore', 'O': 'kw_imp', 'P': 'kw_disp', 'Q': 'fase', 'R': 'classe'}
    for i, v in enumerate(righe):
        r, d = RIGA_PRIMA + i, v['dati']
        for c, k in col.items():
            x = d.get(k)
            if k == 'iva' and x is not None: x = x / 100; ws[f'{c}{r}'].number_format = '0%'
            ws[f'{c}{r}'] = x
            if k in d.get('verifica', []) and k not in v.get('corretti', []): ws[f'{c}{r}'].fill = GIALLO
        ws[f'F{r}'] = ws[f'F{r}'].value or 'SWITCH'; ws[f'S{r}'] = ws[f'S{r}'].value or 'BONIFICO BANCARIO'
        nota = list(d.get('note') or []) + ([f"corretto a mano: {', '.join(v['corretti'])}"] if v.get('corretti') else [])
        if nota: ws[f'C{r}'].comment = Comment('\n'.join(nota), 'Realized')
    c = wb.create_sheet('CONTROLLO')
    c.append(['POD', 'Fornitore', 'N. fattura', 'Data fattura', 'Periodo consumo annuo', 'File caricato', 'File in archivio', 'Modello', 'Corretti a mano', 'Note'])
    for v in righe:
        d = v['dati']
        c.append([d.get('pod'), d.get('fornitore'), d.get('numero_fattura'), d.get('data_fattura'), d.get('periodo_consumo_annuo'), v.get('nome_originale'),
                  v.get('archivio'), f"{d.get('modello')} v{d.get('modello_versione')}", ', '.join(v.get('corretti', [])), '; '.join(d.get('note') or [])])
    for k, w in zip('ABCDEFGHIJ', (17, 22, 16, 12, 30, 40, 60, 14, 18, 70)): c.column_dimensions[k].width = w
    for v in righe:     # fatture lette prima dell'analisi: si rilegge il PDF archiviato
        pdf = os.path.join(cart, v.get('archivio') or '')
        if ('analisi' not in v['dati'] or 'iva_euro' not in v['dati']['analisi']) and v.get('archivio') and os.path.isfile(pdf) \
                and (v['dati'].get('parti') or 1) == 1:     # un PDF con più POD non si rilegge intero: mescolerebbe i dati dei POD
            m = FE.modelli(cart).get(v['dati'].get('modello'))
            if m: v['dati']['analisi'] = FE.estrai_analisi(FE.testo_pdf(pdf), m)
    try:
        anom, finestra = FA.aggiungi_fogli(wb, comune, righe, cart, offerta)
    except Exception as e:      # i fogli di analisi non devono bloccare il modulo EE
        anom, finestra = {'-': [f'fogli di analisi non creati: {e}']}, []
    wb.move_sheet('CONTROLLO', offset=len(wb.sheetnames))
    try: FA.impagina(wb, comune)
    except Exception: pass      # la stampa non deve bloccare il modulo
    os.makedirs(percorsi(cart)['uscita'], exist_ok=True)
    out = nome_comparazione(cart, comune, righe)
    wb.save(out)
    calc = ricalcola(out)
    if calc:     # report PDF per il Comune, accanto all'xlsx (serve il file calcolato da LibreOffice)
        try:
            import fatture_report
            imp = FE.impostazioni(cart); ivp = imp.get('iva_attesa_pod') or {}
            fatture_report.crea_report(calc, comune, out[:-5] + '.pdf', righe, offerta, anom,
                                       {v['dati']['pod']: float(ivp.get(v['dati']['pod'], imp.get('iva_attesa', 22))) for v in righe})
        except Exception as e:
            print('report PDF non creato:', e)
    log, salute = log_xlsx(cart, comune, righe, out, max(extra, 0), time.time() - t0, anom, finestra, offerta)
    registra_attivita(cart, comune, righe, out, log, salute, anom, finestra, offerta, calc, time.time() - t0)
    return out, len(righe), log


# ---------------------------------------------------------------- archivio delle attività (un elemento per ogni modulo EE creato)
def attivita(cart): return FE.leggi_json(os.path.join(cart, 'attivita.json'), []) or []


# sigla provincia -> regione (stessa tabella di mappa_realized.py)
REG_DI = {'TO': 'Piemonte', 'VC': 'Piemonte', 'NO': 'Piemonte', 'CN': 'Piemonte', 'AT': 'Piemonte', 'AL': 'Piemonte', 'BI': 'Piemonte', 'VB': 'Piemonte', 'AO': 'Valle d’Aosta', 'VA': 'Lombardia', 'CO': 'Lombardia', 'SO': 'Lombardia', 'MI': 'Lombardia', 'BG': 'Lombardia', 'BS': 'Lombardia', 'PV': 'Lombardia', 'CR': 'Lombardia', 'MN': 'Lombardia', 'LC': 'Lombardia', 'LO': 'Lombardia', 'MB': 'Lombardia', 'BZ': 'Trentino-Alto Adige', 'TN': 'Trentino-Alto Adige', 'VR': 'Veneto', 'VI': 'Veneto', 'BL': 'Veneto', 'TV': 'Veneto', 'VE': 'Veneto', 'PD': 'Veneto', 'RO': 'Veneto', 'UD': 'Friuli-Venezia Giulia', 'GO': 'Friuli-Venezia Giulia', 'TS': 'Friuli-Venezia Giulia', 'PN': 'Friuli-Venezia Giulia', 'IM': 'Liguria', 'SV': 'Liguria', 'GE': 'Liguria', 'SP': 'Liguria', 'TP': 'Sicilia', 'PA': 'Sicilia', 'ME': 'Sicilia', 'AG': 'Sicilia', 'CL': 'Sicilia', 'EN': 'Sicilia', 'CT': 'Sicilia', 'RG': 'Sicilia', 'SR': 'Sicilia', 'SS': 'Sardegna', 'OT': 'Sardegna', 'NU': 'Sardegna', 'OR': 'Sardegna', 'OG': 'Sardegna', 'VS': 'Sardegna', 'CA': 'Sardegna', 'CI': 'Sardegna', 'MS': 'Toscana', 'LU': 'Toscana', 'PT': 'Toscana', 'FI': 'Toscana', 'LI': 'Toscana', 'PI': 'Toscana', 'AR': 'Toscana', 'SI': 'Toscana', 'GR': 'Toscana', 'PO': 'Toscana', 'PC': 'Emilia-Romagna', 'PR': 'Emilia-Romagna', 'RE': 'Emilia-Romagna', 'MO': 'Emilia-Romagna', 'BO': 'Emilia-Romagna', 'FE': 'Emilia-Romagna', 'RA': 'Emilia-Romagna', 'FC': 'Emilia-Romagna', 'RN': 'Emilia-Romagna', 'PU': 'Marche', 'AN': 'Marche', 'MC': 'Marche', 'AP': 'Marche', 'FM': 'Marche', 'PG': 'Umbria', 'TR': 'Umbria', 'NA': 'Campania', 'SA': 'Campania', 'CE': 'Campania', 'AV': 'Campania', 'BN': 'Campania', 'PZ': 'Basilicata', 'MT': 'Basilicata', 'CB': 'Molise', 'IS': 'Molise', 'CS': 'Calabria', 'CZ': 'Calabria', 'RC': 'Calabria', 'KR': 'Calabria', 'VV': 'Calabria', 'BA': 'Puglia', 'BT': 'Puglia', 'BR': 'Puglia', 'FG': 'Puglia', 'LE': 'Puglia', 'TA': 'Puglia', 'VT': 'Lazio', 'RI': 'Lazio', 'RM': 'Lazio', 'LT': 'Lazio', 'FR': 'Lazio', 'AQ': 'Abruzzo', 'TE': 'Abruzzo', 'PE': 'Abruzzo', 'CH': 'Abruzzo'}


def prov_comuni(cart):
    """Comune -> sigla provincia, presa dagli indirizzi delle fatture"""
    P = {}
    for c, pod in per_comune(cart).items():
        for v in pod.values():
            pr = (v.get('dati') or {}).get('prov')
            if pr: P[c] = str(pr).upper(); break
    return P


def attivita_complete(cart):
    """l'archivio con provincia e regione aggiunte in lettura (il file non viene riscritto)"""
    P = prov_comuni(cart); out = []
    for e in attivita(cart):
        pr = e.get('provincia') or P.get(e.get('comune'), '')
        out.append(e | {'provincia': pr, 'regione': e.get('regione') or REG_DI.get(pr, '')})
    return out


def registra_attivita(cart, comune, righe, out, log, salute, anom, finestra, offerta, calc, durata):
    """aggiunge una riga all'archivio delle attività (non cancella né riscrive le precedenti)"""
    tot = {}
    if calc:        # totali del foglio CONFRONTO, calcolati da LibreOffice
        try:
            ws = openpyxl.load_workbook(calc, data_only=True, read_only=True)['CONFRONTO']
            for r in ws.iter_rows(min_row=5, max_row=5 + len(righe) + 2, min_col=2, max_col=12, values_only=True):
                if r[0] == 'TOTALE': tot = {'kwh_12': r[2], 'costo_attuale': r[3], 'costo_offerta': r[4], 'differenza': r[5], 'differenza_iva': r[10]}
        except Exception:
            pass
    D = [v['dati'] for v in righe]; forn = {}
    for d in D: forn[d.get('fornitore') or '?'] = forn.get(d.get('fornitore') or '?', 0) + 1
    date = sorted(d.get('data_iso') for d in D if d.get('data_iso'))
    e = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'comune': comune, 'file': os.path.basename(out), 'registro': os.path.basename(log),
         'pod': len(righe), 'fornitori': ', '.join(f'{k} ({n})' for k, n in forn.items()),
         'fatture_dal': date[0] if date else '', 'fatture_al': date[-1] if date else '',
         'periodo': f'{finestra[0]} → {finestra[-1]}' if finestra else '', 'kwh_anno': round(sum(d.get('kwh') or 0 for d in D)),
         'kw_impegnati': round(sum(d.get('kw_imp') or 0 for d in D), 1), 'offerta': (offerta or {}).get('nome') or '',
         'salute': salute, 'anomalie': sum(len(a) for a in (anom or {}).values()), 'secondi': round(durata, 1),
         'provincia': next((str(d['prov']).upper() for d in D if d.get('prov')), ''),
         'non_pagato': any((d.get('analisi') or {}).get('non_pagato') for d in D)} | {k: (round(v, 2) if isinstance(v, (int, float)) else v) for k, v in tot.items()}
    e['regione'] = REG_DI.get(e['provincia'], '')
    if os.path.isfile(out[:-5] + '.pdf'): e['report'] = os.path.basename(out[:-5] + '.pdf')
    with BLOCCO:
        A = attivita(cart); A.append(e); FE.scrivi_json(os.path.join(cart, 'attivita.json'), A)
    return e


def attivita_xlsx(cart, chiavi=None):
    """l'archivio delle attività in un file xlsx (uscita/archivio_attivita_<data>.xlsx); chiavi = solo le righe filtrate (quando|file)"""
    from openpyxl.styles import Font
    A = sorted(attivita_complete(cart), key=lambda x: x['quando'], reverse=True)
    if chiavi is not None: A = [e for e in A if f"{e['quando']}|{e['file']}" in set(chiavi)]
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'ATTIVITA'
    col = [('quando', 'Creato il'), ('regione', 'Regione'), ('provincia', 'Prov.'), ('comune', 'Comune'), ('pod', 'POD'), ('fornitori', 'Fornitori'), ('fatture_dal', 'Fatture dal'), ('fatture_al', 'Fatture al'),
           ('periodo', 'Periodo simulato'), ('kwh_anno', 'kWh anno'), ('kw_impegnati', 'kW impegnati'), ('offerta', 'Offerta confrontata'),
           ('costo_attuale', 'Costo vendita attuale 12 mesi €'), ('costo_offerta', 'Costo vendita offerta 12 mesi €'), ('differenza', 'Differenza € (simulazione)'),
           ('salute', 'Stato'), ('anomalie', 'Anomalie'), ('non_pagato', 'Importi non pagati'), ('file', 'File xlsx'), ('registro', 'Registro')]
    ws.append([t for _, t in col])
    for c in ws[1]: c.font = Font(bold=True)
    for e in A: ws.append([('sì' if e.get(k) else '') if k == 'non_pagato' else e.get(k) for k, _ in col])
    for i, w in enumerate((17, 14, 6, 20, 6, 30, 11, 11, 18, 10, 10, 26, 14, 14, 14, 11, 9, 9, 40, 44)): ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = w
    ws.freeze_panes = 'E2'
    os.makedirs(percorsi(cart)['uscita'], exist_ok=True)
    out = os.path.join(percorsi(cart)['uscita'], f"archivio_attivita_{time.strftime('%Y%m%d-%H%M%S')}.xlsx")
    wb.save(out); return out


SALUTE = {'ok': 'BUONA: nessun errore, nessun dato da controllare', 'attenzione': 'DA CONTROLLARE: ci sono dati stimati, mancanti o doppioni',
          'errori': 'CON ERRORI: alcune fatture non sono entrate nel modulo'}


def _fmt(n, dec=0):
    if n is None: return '-'
    return f'{n:,.{dec}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def log_xlsx(cart, comune, righe, out, extra, durata, anom=None, finestra=None, offerta=None):
    """registro dell'estrazione accanto al file xlsx: stato di salute, numeri, errori, criticità, dettaglio per POD"""
    V = [v for v in voci(cart) if (v['dati'].get('comune') or '') == comune]
    usate = {v['sha'] for v in righe}
    vecchie = [v for v in V if v['sha'] not in usate and v['dati'].get('pod')]
    doppioni = [x for l in lotti(cart) for x in l.get('voci', []) if x.get('esito') == 'doppione' and (indice(cart).get(x['sha'], {}).get('dati', {}).get('comune') == comune)]
    errori = [v for v in V if v.get('stato') == 'rosso' and v['sha'] not in usate]
    crit = []
    for v in righe:
        d = v['dati']; aperte = [k for k in d.get('verifica', []) if k not in v.get('corretti', [])]
        if aperte:
            chiave = {'kw_disp': 'potenza disponibile', 'kwh': 'consumo', 'classe': 'classe', 'pod': 'POD', 'tensione': 'tensione'}
            fatte = [chiave.get(k, k) for k in v.get('corretti', [])]
            crit.append((d.get('pod'), [n for n in d.get('note', []) if not any(f.lower() in n.lower() for f in fatte)] or aperte))
    mancanti = {}
    for etichetta, k in (('PEC/e-mail del Comune', 'pec'), ('Potenza disponibile', 'kw_disp'), ('Tensione', 'tensione'), ('Consumo annuo', 'kwh'), ('IVA', 'iva'), ('Civico', 'civico')):
        n = sum(1 for v in righe if v['dati'].get(k) in (None, '') and not (k == 'pec' and v['dati'].get('email')))
        if n: mancanti[etichetta] = n
    d0 = righe[0]['dati']
    if not (d0.get('sede') or d0.get('sede_2')): mancanti['Sede legale del Comune'] = 1
    salute = 'errori' if errori else 'attenzione' if crit or mancanti else 'ok'
    date = sorted(v['dati'].get('data_iso') for v in righe if v['dati'].get('data_iso'))
    forn = {}
    for v in righe: forn[v['dati'].get('fornitore')] = forn.get(v['dati'].get('fornitore'), 0) + 1
    L = [f'REGISTRO ESTRAZIONE · modulo EE · Comune di {comune}', '=' * 70,
         f'Creato il {time.strftime("%d/%m/%Y alle %H:%M:%S")} · compilazione in {durata:.1f} s', f'File: {os.path.basename(out)}', '',
         f'STATO DI SALUTE: {SALUTE[salute]}', '',
         'RIEPILOGO',
         f'  POD nel modulo ............ {len(righe)}' + (f' (aggiunte {extra} righe oltre le 41 del modello)' if extra else ''),
         f'  Fatture del Comune lette .. {len(V)} (usata la più recente per ogni POD; {len(vecchie)} più vecchie non usate)',
         f'  Fornitori ................. ' + ', '.join(f'{k} ({n} POD)' for k, n in forn.items()),
         f'  Date delle fatture usate .. ' + (f'{date[0]} → {date[-1]}' if date else '-'),
         f'  Consumo annuo totale ...... {_fmt(sum(v["dati"].get("kwh") or 0 for v in righe))} kWh',
         f'  Potenza impegnata totale .. {_fmt(sum(v["dati"].get("kw_imp") or 0 for v in righe), 1)} kW',
         f'  Righe verdi / gialle ...... {len(righe) - len(crit)} / {len(crit)}',
         f'  Correzioni a mano ......... {sum(len(v.get("corretti", [])) for v in righe)}', '']
    L.append(f'ERRORI ({len(errori)})')
    L += [f'  - {v.get("nome_originale")}: ' + '; '.join(v.get('note') or ['non letta']) for v in errori] or ['  nessuno']
    L += ['', f'DOPPIONI SCARTATI ({len(doppioni)})'] + ([f'  - {x.get("nome_originale")}: {"; ".join(x.get("note") or [])}' for x in doppioni] or ['  nessuno'])
    L += ['', f'CRITICITÀ DA CONTROLLARE ({len(crit)} POD)'] + ([f'  - {p}: ' + '; '.join(n) for p, n in crit] or ['  nessuna'])
    L += ['', 'DATI CHE MANCANO NEL MODULO'] + ([f'  - {k}: {n} righe' for k, n in mancanti.items()] or ['  nessuno']) + ['  - CIG: non è nelle fatture, va inserito a mano']
    corr = [(v['dati'].get('pod'), k, v['dati'].get(k)) for v in righe for k in v.get('corretti', [])]
    L += ['', 'CORREZIONI A MANO'] + ([f'  - {p}: {k} = {x}' for p, k, x in corr] or ['  nessuna'])
    na = sum(len(a) for a in (anom or {}).values())
    L += ['', f'FOGLI DI ANALISI (LEGENDA, MIGLIORIE, ATTUALE, ECONENERGIA, CONFRONTO, RELAZIONI, CALCOLI)',
          f'  Periodo simulato .......... ' + (f'{finestra[0]} → {finestra[-1]} (12 mesi)' if finestra else 'non creato'),
          f'  Offerta confrontata ....... ' + ((offerta or {}).get('nome') or 'nessuna: ECONENERGIA è copia del fornitore attuale'),
          f'  Mesi di consumo stimati ... ' + str(sum(1 for v in righe for m in FA.mesi_pod(v['dati'], finestra or []).values() if m[2])) + f' su {len(righe) * len(finestra or [])}',
          f'  Anomalie .................. {na}'] + [f'  - {p}: {a}' for p, A in (anom or {}).items() for a in A]
    L += ['', 'FATTURE PIÙ VECCHIE NON USATE'] + ([f'  - {v["dati"].get("pod")}: {v.get("nome_originale")} del {v["dati"].get("data_fattura")}' for v in vecchie] or ['  nessuna'])
    L += ['', 'DETTAGLIO PER POD', f'  {"POD":15} {"stato":7} {"fornitore":22} {"n. fattura":16} {"data":10} {"kWh anno":>9} {"kW imp":>7} {"classe":14} file in archivio']
    for v in righe:
        d = v['dati']; st = 'giallo' if any(k not in v.get('corretti', []) for k in d.get('verifica', [])) else 'verde'
        L.append(f'  {d.get("pod") or "":15} {st:7} {(d.get("fornitore") or "")[:22]:22} {(d.get("numero_fattura") or "")[:16]:16} {d.get("data_fattura") or "":10} '
                 f'{_fmt(d.get("kwh")):>9} {_fmt(d.get("kw_imp"), 1):>7} {d.get("classe") or "":14} {v.get("archivio")}')
    p = out[:-5] + '_registro.txt'
    with open(p, 'w', encoding='utf-8') as f: f.write('\n'.join(L) + '\n')
    return p, salute


def log_lotto(cart, lid):
    """registro di un gruppo di fatture caricato: tempi, ritmo, esiti, errori"""
    l = lotto(cart, lid)
    if not l: return None
    V = l.get('voci', []); I = indice(cart)
    cont = {}
    for v in V: cont[v.get('stato')] = cont.get(v.get('stato'), 0) + 1
    es = {}
    for v in V: es[v.get('esito')] = es.get(v.get('esito'), 0) + 1
    com = {}
    for v in V:
        c = I.get(v['sha'], {}).get('dati', {}).get('comune')
        if c and v.get('esito') != 'doppione': com[c] = com.get(c, 0) + 1
    pods = {I.get(v['sha'], {}).get('dati', {}).get('pod') for v in V if v.get('esito') == 'riconosciuta'} - {None}
    sec = sum(v.get('secondi') or 0 for v in V); n = len(V)
    gravi = [v for v in V if v.get('stato') == 'rosso' and v.get('esito') != 'doppione']
    salute = 'errori' if gravi else 'attenzione' if cont.get('giallo') or es.get('doppione') else 'ok'
    L = [f'REGISTRO CARICAMENTO · gruppo {lid}', '=' * 70, f'Iniziato il {l.get("inizio")} · ultimo file alle {l.get("fine", "-")}' + (f' · {l["nota"]}' if l.get('nota') else ''),
         f'Durata complessiva {l.get("durata", 0)} s (invio dal browser compreso) · lettura e archiviazione {sec:.1f} s · ritmo {n / max(sec, 0.01):.1f} fatture al secondo', '',
         f'STATO DI SALUTE: {SALUTE[salute]}', '',
         f'  Fatture caricate .......... {n}', f'  Lette bene (verdi) ........ {cont.get("verde", 0)}', f'  Da controllare (gialle) ... {cont.get("giallo", 0)}',
         f'  Errori (rosse) ............ {cont.get("rosso", 0)}  ·  doppioni {es.get("doppione", 0)}, fornitore non riconosciuto {es.get("non riconosciuta", 0)}',
         f'  POD diversi ............... {len(pods)}', f'  Comuni .................... ' + (', '.join(f'{c} ({k})' for c, k in sorted(com.items())) or '-'), '',
         'ERRORI'] + ([f'  - {v.get("nome_originale")}: {"; ".join(v.get("note") or [])}' for v in gravi] or ['  nessuno'])
    L += ['', 'DOPPIONI (non archiviati di nuovo)'] + ([f'  - {v.get("nome_originale")}: {"; ".join(v.get("note") or [])}' for v in V if v.get('esito') == 'doppione'] or ['  nessuno'])
    L += ['', 'DA CONTROLLARE'] + ([f'  - {v.get("nome_originale")}: {"; ".join(v.get("note") or [])}' for v in V if v.get('stato') == 'giallo'] or ['  niente'])
    L += ['', 'FILE PER FILE'] + [f'  {v.get("stato") or "":7} {v.get("secondi") or 0:5.2f}s  {v.get("nome_originale")}  →  {v.get("nome_archivio") or v.get("esito")}' for v in V]
    os.makedirs(percorsi(cart)['uscita'], exist_ok=True)
    p = os.path.join(percorsi(cart)['uscita'], f'caricamento_{lid}_registro.txt')
    with open(p, 'w', encoding='utf-8') as f: f.write('\n'.join(L) + '\n')
    return p


def ricalcola(out):
    """copia con i valori delle formule calcolati da LibreOffice (serve solo alla pagina /vedi; il file da scaricare resta quello con le formule)"""
    so = shutil.which('soffice') or shutil.which('libreoffice')
    if not so: return None
    d = os.path.join(os.path.dirname(out), '.calcolati'); os.makedirs(d, exist_ok=True)
    try:
        import subprocess, tempfile
        with tempfile.TemporaryDirectory() as prof:
            subprocess.run([so, f'-env:UserInstallation=file://{prof}', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', d, out],
                           capture_output=True, timeout=180)
        p = os.path.join(d, os.path.basename(out))
        return p if os.path.isfile(p) else None
    except Exception:
        return None


# ---------------------------------------------------------------- offerte dei fornitori da proporre
CAMPI_OFFERTA = ('nome', 'fornitore', 'tipo', 'moltiplicatore', 'alfa', 'componenti', 'passanti', 'quota_fissa', 'valida_dal', 'note', 'riferimento')


def offerte(cart):
    """fornitori di riferimento del repository + offerte salvate (queste vincono, così ogni valore resta modificabile)"""
    R = {k: dict(v) for k, v in (FE.leggi_json(os.path.join(FE.MODELLI_BASE, 'fornitori_riferimento.json'), {}) or {}).items() if not k.startswith('_')}
    R.update(FE.leggi_json(os.path.join(cart, 'offerte.json'), {}) or {})
    return R


def salva_offerta(cart, o):
    """aggiunge o aggiorna un'offerta; la versione precedente resta in offerte_storico.json (i dati si aggiungono)"""
    o = {k: o.get(k) for k in CAMPI_OFFERTA}
    if not (o.get('nome') or '').strip(): raise ValueError('manca il nome dell\'offerta')
    for k in ('moltiplicatore', 'alfa', 'componenti', 'passanti', 'quota_fissa'):
        x = o.get(k); x = FE.num(x) if isinstance(x, str) else x
        if x is None and k not in ('alfa', 'quota_fissa', 'passanti'): raise ValueError(f'valore non valido: {k}')
        o[k] = x or 0
    if o['moltiplicatore'] <= 0: raise ValueError('il moltiplicatore deve essere maggiore di 0 (es. 1 oppure 1,1)')
    o['tipo'] = 'MONORARIO' if str(o.get('tipo') or '').upper().startswith('MONO') else 'FASCE'
    oid = re.sub(r'[^a-z0-9]+', '-', o['nome'].lower()).strip('-')[:40]
    if o.get('riferimento'): o['riferimento'] = True
    with BLOCCO:
        T = offerte(cart)
        if oid in T or oid in offerte(cart):
            st = FE.leggi_json(os.path.join(cart, 'offerte_storico.json'), []) or []
            st.append({**(T.get(oid) or offerte(cart)[oid]), 'id': oid, 'sostituita_il': time.strftime('%Y-%m-%d %H:%M:%S')})
            FE.scrivi_json(os.path.join(cart, 'offerte_storico.json'), st)
        o['aggiornata'] = time.strftime('%Y-%m-%d %H:%M:%S'); T[oid] = o
        FE.scrivi_json(os.path.join(cart, 'offerte.json'), T)
    return oid


def file_uscita(cart):
    """xlsx e registri creati, dal più recente"""
    d = percorsi(cart)['uscita']
    if not os.path.isdir(d): return []
    R = []
    for f in os.listdir(d):
        if not f.endswith(('.xlsx', '_registro.txt')) or f.startswith('archivio_attivita_'): continue
        st = os.stat(os.path.join(d, f))
        R.append({'nome': f, 'tipo': 'xlsx' if f.endswith('.xlsx') else 'registro', 'quando': time.strftime('%d/%m/%Y %H:%M', time.localtime(st.st_mtime)),
                  'kb': round(st.st_size / 1024), 't': st.st_mtime,
                  'registro': (f[:-5] + '_registro.txt') if f.endswith('.xlsx') and os.path.exists(os.path.join(d, f[:-5] + '_registro.txt')) else ''})
    return sorted(R, key=lambda x: -x['t'])


def percorso_uscita(cart, nome):
    d = os.path.realpath(percorsi(cart)['uscita']); p = os.path.realpath(os.path.join(d, os.path.basename(nome or '')))
    if not p.startswith(d + os.sep) or not os.path.isfile(p): raise ValueError('file non trovato')
    return p


def xlsx_html(p):
    """il file xlsx come tabelle HTML (un foglio per tabella), con celle gialle e commenti"""
    import html
    calc = os.path.join(os.path.dirname(p), '.calcolati', os.path.basename(p))
    ok = os.path.isfile(calc) and os.path.getmtime(calc) >= os.path.getmtime(p) - 5
    wb = openpyxl.load_workbook(calc if ok else p, data_only=ok); out = []
    out.append('<p class=ind>Fogli: ' + ' · '.join(f'<a href="#f{i}">{html.escape(w.title)}</a>' for i, w in enumerate(wb.worksheets)) + '</p>')
    if not ok: out.append('<p class=avv>LibreOffice non è installato sul server: qui si vedono le formule, non i risultati. Scarica il file e aprilo con Excel.</p>')
    out.append('<p class=ind>I grafici si vedono aprendo il file con Excel.</p>')
    for i, ws in enumerate(wb.worksheets):
        righe = []
        for r in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
            if ws.title == 'LUCE' and all(c.value in (None, '') for c in r if c.column != 2): continue     # righe vuote del modulo (solo il numero progressivo)
            if all(c.value in (None, '') for c in r): continue
            celle = []
            for c in r:
                v = c.value
                if isinstance(v, (int, float)) and not isinstance(v, bool) and c.number_format.endswith('%'): v = f'{v * 100:.1f}%'.replace('.', ',')
                elif isinstance(v, float): v = (f'{v:,.2f}' if abs(v) >= 100 else f'{v:.6g}').replace(',', 'X').replace('.', ',').replace('X', '.')
                col = c.fill.fgColor.rgb if c.fill and c.fill.fill_type == 'solid' and isinstance(c.fill.fgColor.rgb, str) else ''
                st = f' style="background:#{col[-6:]}"' if col and col[-6:] not in ('000000', 'FFFFFF') else ''
                tit = f' title="{html.escape(c.comment.text)}" class=nota' if c.comment else ''
                lg = ' class=lungo' if isinstance(v, str) and len(v) > 90 and not tit else ''
                celle.append(f'<td{st}{tit}{lg}>{html.escape("" if v is None else str(v))}</td>')
            righe.append(f'<tr><th>{r[0].row}</th>' + ''.join(celle) + '</tr>')
        out.append(f'<h3 id="f{i}">Foglio {html.escape(ws.title)}</h3><div class=sc><table class=x>' + ''.join(righe) + '</table></div>')
    return ''.join(out)
