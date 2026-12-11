"""VinS Realized · Archivio delle fatture di energia elettrica e compilazione del modulo EE.xlsx per Comune (server 9003).

Nella cartella fatture (vedi fatture_estrai.cartella_fatture):
  raw/                      fatture caricate, così come arrivano (mai cancellate)
  archivio/Comune/Anno/Fornitore/AAAA-MM-GG_Fornitore_POD_Numero.pdf     copie rinominate e ordinate
  archivio/_da_classificare/   fornitore non riconosciuto
  indice.json               una voce per fattura (impronta sha256 -> dati estratti)
  correzioni.json           correzioni fatte a mano dalla dashboard (vincono sui dati estratti)
  lotti/<id>.json           ogni gruppo di fatture caricato, con tempi e risultati
  uscita/EE_<Comune>_<data>.xlsx   moduli compilati (uno nuovo a ogni download, i vecchi restano)
Nulla viene cancellato: i dati si aggiungono."""
import os, re, shutil, threading, time
from copy import copy
import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import PatternFill
import fatture_estrai as FE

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
        else:
            testo = FE.testo_pdf(percorso_raw)
            d = FE.estrai_testo(testo, M, imp)
            gemella = next((v for v in I.values() if d.get('pod') and v['dati'].get('pod') == d.get('pod')
                            and v['dati'].get('numero_fattura') and v['dati'].get('numero_fattura') == d.get('numero_fattura')), None)
            if gemella:
                voce = {'sha': sha, 'nome_originale': nome_originale, 'esito': 'doppione', 'stato': 'rosso', 'dati': d, 'raw': os.path.relpath(percorso_raw, cart),
                        'note': [f"stessa fattura ({d.get('numero_fattura')}, POD {d.get('pod')}) già in archivio come {gemella.get('nome_archivio')}"]}
            else:
                if d.get('fornitore') and d.get('pod'):
                    dest_dir = os.path.join(P['archivio'], FE.cartella_archivio(d)); nome = FE.nome_archivio(d)
                else:
                    dest_dir = os.path.join(P['archivio'], '_da_classificare'); nome = os.path.basename(percorso_raw)
                os.makedirs(dest_dir, exist_ok=True)
                dest = _nome_libero(os.path.join(dest_dir, nome)); shutil.copy2(percorso_raw, dest)
                voce = {'sha': sha, 'nome_originale': nome_originale, 'raw': os.path.relpath(percorso_raw, cart),
                        'archivio': os.path.relpath(dest, cart), 'nome_archivio': os.path.basename(dest), 'lotto': lid,
                        'caricato': time.strftime('%Y-%m-%d %H:%M'), 'stato': d['stato'], 'note': d['note'], 'dati': d,
                        'esito': 'riconosciuta' if d.get('fornitore') else 'non riconosciuta'}
                I[sha] = voce; FE.scrivi_json(P['indice'], I)
        voce['secondi'] = round(time.time() - t0, 2)
        if lid:
            pl = os.path.join(P['lotti'], lid + '.json'); L = FE.leggi_json(pl) or {'id': lid, 'voci': []}
            L['voci'].append({k: voce.get(k) for k in ('sha', 'nome_originale', 'esito', 'stato', 'note', 'secondi', 'nome_archivio', 'raw')})
            L['fine'] = time.strftime('%Y-%m-%d %H:%M:%S'); L['durata'] = round(time.time() - L.get('t0', time.time()), 1)
            FE.scrivi_json(pl, L)
    return voce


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
        for sha, v in I.items():
            if solo_non_riconosciute and v['dati'].get('fornitore'): continue
            src = os.path.join(cart, v.get('archivio') or v.get('raw') or '')
            if not os.path.isfile(src): continue
            d = FE.estrai_testo(FE.testo_pdf(src), M, imp)
            if d.get('fornitore') and d.get('pod') and '_da_classificare' in (v.get('archivio') or ''):
                dest_dir = os.path.join(P['archivio'], FE.cartella_archivio(d)); os.makedirs(dest_dir, exist_ok=True)
                dest = _nome_libero(os.path.join(dest_dir, FE.nome_archivio(d))); shutil.copy2(src, dest)
                v['archivio'] = os.path.relpath(dest, cart); v['nome_archivio'] = os.path.basename(dest)
            v.update(dati=d, stato=d['stato'], note=d['note'], esito='riconosciuta' if d.get('fornitore') else 'non riconosciuta',
                     rielaborata=time.strftime('%Y-%m-%d %H:%M')); n += 1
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


def compila_xlsx(cart, comune):
    """compila il modulo EE per un Comune: una riga per POD (la fattura più recente), righe aggiunte oltre le 41 del modello"""
    tutti = per_comune(cart).get(comune)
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
    os.makedirs(percorsi(cart)['uscita'], exist_ok=True)
    out = os.path.join(percorsi(cart)['uscita'], f"EE_{re.sub(r'[^A-Za-z0-9]+', '_', comune)}_{time.strftime('%Y%m%d-%H%M%S')}.xlsx")
    wb.save(out)
    return out, len(righe)
