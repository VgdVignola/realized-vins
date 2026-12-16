"""VinS Realized · INDICATORE DI TEMPESTIVITÀ DEI PAGAMENTI dei Comuni (v2.28.0, 16/12/2026). Nessun modello di linguaggio.

Fonte PRINCIPALE: Ragioneria Generale dello Stato (MEF), «Dati per singola amministrazione», dati della Piattaforma dei Crediti
Commerciali (PCC), art. 1 c. 869 lett. a) L. 145/2018. Un file Excel per periodo (trimestre, semestre, nove mesi, anno) con TUTTE
le PA, Comuni compresi, e per ognuna: n. fatture, importi, tempo medio ponderato di pagamento e TEMPO MEDIO PONDERATO DI RITARDO
(è l'indicatore di tempestività: negativo = paga prima della scadenza, positivo = giorni di ritardo medi).
Fonte di RISERVA: sito del Comune (Amministrazione trasparente › Pagamenti dell'amministrazione › Indicatore di tempestività),
letta da trasparenza_pagamenti.py, che salva il valore trovato in dati/rubrica-pagamenti/<ipa>.json (voce «tempestivita»).

Dati: dati/tempestivita-pcc.json  {periodi: {chiave: {titolo, osservazione, url, letto}}, comuni: {ipa: {chiave: {...}}}}
      I periodi si AGGIUNGONO: un periodo già letto non si cancella mai (si aggiorna solo se il MEF ripubblica lo stesso file).
Uso:
  python3 tempestivita.py aggiorna            legge la pagina RGS e scarica solo i file dei periodi nuovi (sentinella, ogni giorno)
  python3 tempestivita.py aggiorna --tutti    riscarica tutti i periodi pubblicati
  python3 tempestivita.py importa <file.xlsx> [url]   se il sito RGS rifiuta lo scaricamento automatico: file scaricato a mano
  python3 tempestivita.py vedi <ipa>          quello che la scheda mostrerà per il Comune
"""
import os, re, sys, io, json, html, datetime, urllib.request, urllib.parse, ssl, subprocess, fcntl

QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
FILE = os.path.join(D, 'tempestivita-pcc.json')
PAGINA = ('https://www.rgs.mef.gov.it/VERSIONE-I/tempi_di_pagamento_e_debiti_commerciali_delle_pubbliche_amministrazioni/'
          'monitoraggio/dati_per_singola_amministrazione/')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
CTX = ssl.create_default_context()
MESI = ['', 'gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
NOME_PERIODO = {'T1': '1° trimestre', 'S1': '1° semestre', 'M9': 'primi 9 mesi', 'A': 'anno'}
ORDINE = {'T1': 1, 'S1': 2, 'M9': 3, 'A': 4}


# ------------------------------------------------------------------ lettura dei file RGS
def chiave_periodo(testo):
    """«Fatture del primo semestre del 2026 …» → ('2026-S1', '1° semestre 2026'); None se non è un file dei tempi di pagamento"""
    t = urllib.parse.unquote(testo).lower().replace('-', ' ')
    a = re.search(r'\b(20\d\d)\b', t)
    if not a: return None
    if 'trimestre' in t and 'primo' in t: p = 'T1'
    elif 'semestre' in t: p = 'S1'
    elif 'nove mesi' in t or '9 mesi' in t: p = 'M9'
    elif 'trimestre' in t: return None
    else: p = 'A'
    return f'{a[1]}-{p}', f'{NOME_PERIODO[p]} {a[1]}' if p != 'A' else f'anno {a[1]}'


def _get(url, binario=True):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9', 'Accept': '*/*', 'Referer': PAGINA})
    with urllib.request.urlopen(req, timeout=90, context=CTX) as r:
        b = r.read(60_000_000)
    return b if binario else b.decode('utf-8', 'ignore')


def file_pubblicati():
    """[(url, chiave, etichetta)] dei file «Pagamenti e relativi tempi medi ponderati di pagamento e di ritardo»"""
    s = _get(PAGINA, binario=False); out = []
    for h in re.findall(r'href=["\']([^"\']+\.xlsx)["\']', s, re.I):
        u = urllib.parse.urljoin(PAGINA, html.unescape(h))
        if '/Tempi-di-pagamento/' not in u: continue          # gli altri file sono distribuzione per scadenza e debito scaduto
        k = chiave_periodo(u.rsplit('/', 1)[-1])
        if k and all(x[1] != k[0] for x in out): out.append((u, k[0], k[1]))
    return out


def leggi_xlsx(dati_xlsx):
    """→ (intestazione, {ipa: riga}) dal foglio «tabella lettera A»"""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(dati_xlsx), read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]; righe = ws.iter_rows(values_only=True)
    titolo = ''; col = {}; out = {}
    for n, r in enumerate(righe):
        r = list(r)
        if n == 0: titolo = str(r[0] or ''); continue
        if not col:
            for i, v in enumerate(r):
                v = re.sub(r'\s+', ' ', str(v or '')).lower()
                if 'pagamento' in v and 'medio' in v: col['pag'] = i
                elif 'ritardo' in v: col['rit'] = i
                elif v.startswith('no. fatture') or v == 'n. fatture': col['n'] = i
                elif 'importo fatture' in v: col['imp'] = i
                elif 'rapporto' in v: col['rapp'] = i
                elif 'tipologia' in v: col['tipo'] = i
            if 'rit' not in col: col = {}
            continue
        m = re.search(r'\((C_[A-Z]\d{3})\)\s*$', str(r[0] or ''), re.I)      # solo i Comuni (codice IPA c_xxxx)
        if not m: continue
        num = lambda k: (round(float(r[col[k]]), 2) if k in col and isinstance(r[col[k]], (int, float)) else None)
        out[m[1].lower()] = {'ritardo': num('rit'), 'pagamento': num('pag'), 'fatture': num('n'), 'pagatoSuDovuto': num('rapp')}
    oss = re.search(r'osservazione:\s*(\d{1,2})\s+(\w+)\s+(20\d\d)', titolo, re.I)
    osserv = ''
    if oss and oss[2].lower() in MESI: osserv = f'{oss[3]}-{MESI.index(oss[2].lower()):02d}-{int(oss[1]):02d}'
    pag_al = re.search(r'pagamenti al (\d{1,2})\s+(\w+)\s+(20\d\d)', titolo, re.I)
    pagal = f'{pag_al[3]}-{MESI.index(pag_al[2].lower()):02d}-{int(pag_al[1]):02d}' if pag_al and pag_al[2].lower() in MESI else ''
    return {'titolo': re.sub(r'\s+', ' ', titolo).strip()[:400], 'osservazione': osserv, 'pagamentiAl': pagal}, out


def salva(chiave, etichetta, url, dati_xlsx):
    """aggiunge (o aggiorna) un periodo: gli altri periodi restano come sono"""
    testa, righe = leggi_xlsx(dati_xlsx)
    if len(righe) < 1000: raise ValueError(f'nel file ci sono solo {len(righe)} Comuni: formato cambiato?')
    os.makedirs(D, exist_ok=True)
    with open(FILE + '.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        tutto = _leggi() or {'periodi': {}, 'comuni': {}}
        tutto['periodi'][chiave] = dict(testa, etichetta=etichetta, url=url, letto=datetime.datetime.now().isoformat(timespec='minutes'), comuni=len(righe))
        for ipa, v in righe.items(): tutto['comuni'].setdefault(ipa, {})[chiave] = v
        tutto['aggiornato'] = datetime.datetime.now().isoformat(timespec='minutes'); tutto.pop('rifiutato', None)
        t = FILE + '.tmp'; json.dump(tutto, open(t, 'w'), ensure_ascii=False, separators=(',', ':')); os.replace(t, FILE)
    return len(righe)


def _leggi():
    try:
        with open(FILE) as f: return json.load(f)
    except Exception: return None


def aggiorna(tutti=False):
    t0 = datetime.datetime.now(); gia = (_leggi() or {}).get('periodi') or {}
    try: elenco = file_pubblicati()
    except Exception as ex:
        segna_rifiuto(f'pagina RGS non raggiungibile ({getattr(ex, "code", "") or type(ex).__name__})'); return 0
    if not elenco: segna_rifiuto('nessun file «Tempi di pagamento» trovato sulla pagina RGS (pagina cambiata?)'); return 0
    nuovi = [x for x in elenco if tutti or x[1] not in gia or gia[x[1]].get('url') != x[0]]
    print(f'{len(elenco)} periodi pubblicati · {len(nuovi)} da scaricare', flush=True)
    for u, k, et in nuovi:
        t1 = datetime.datetime.now()
        try: n = salva(k, et, u, _get(u))
        except Exception as ex:
            segna_rifiuto(f'{et}: {getattr(ex, "code", "") or ex}'); continue
        print(f'  {et}: {n} Comuni ({(datetime.datetime.now() - t1).seconds} s)', flush=True)
    print(f'fatto in {(datetime.datetime.now() - t0).seconds} s', flush=True)
    return 0


def segna_rifiuto(motivo):
    """il sito RGS può rifiutare i programmi (403): si annota, si avvisa una volta, e il giro non va in errore ogni 2 ore"""
    print('⚠ ' + motivo, flush=True)
    tutto = _leggi() or {'periodi': {}, 'comuni': {}}
    prima = tutto.get('rifiutato')
    tutto['rifiutato'] = {'quando': datetime.datetime.now().isoformat(timespec='minutes'), 'motivo': motivo[:300]}
    os.makedirs(D, exist_ok=True); t = FILE + '.tmp'; json.dump(tutto, open(t, 'w'), ensure_ascii=False, separators=(',', ':')); os.replace(t, FILE)
    if not prima:
        subprocess.run([sys.executable, os.path.join(QUI, 'avviso_giri.py'), 'segna', 'tempestivita',
                        f'Indicatore di tempestività: {motivo}. Si può scaricare il file a mano da {PAGINA} e caricarlo con: python3 tempestivita.py importa <file.xlsx>'],
                       capture_output=True)


# ------------------------------------------------------------------ cosa mostra la scheda
_CACHE = [0, None]
def _pcc():
    try: m = os.path.getmtime(FILE)
    except OSError: return None
    if _CACHE[0] != m: _CACHE[:] = [m, _leggi()]
    return _CACHE[1]


def _gg(v):
    if v is None: return ''
    s = f'{abs(v):.1f}'.replace('.', ',').replace(',0', '')
    return ('−' if v < 0 else '+' if v > 0 else '') + s + ' giorni'


def giudizio(v):
    if v is None: return ''
    return 'paga in anticipo sulla scadenza' if v < 0 else 'paga in tempo' if v == 0 else 'paga in ritardo' if v <= 30 else 'paga con forte ritardo'


def indicatore(ipa, TP=None):
    """dizionario per la scheda:
      stato: 'pcc' (dato MEF), 'sito' (dato letto sul sito del Comune), 'pubblicato' (pagina trovata, valore non letto), 'nd' (non disponibile)
      valore (giorni di ritardo, negativo = in anticipo), testo (riga breve), periodo, aggiornato (data), fonte, url, motivo (se nd)"""
    ipa_ = (ipa or '').lower(); P = _pcc() or {}
    per = (P.get('comuni') or {}).get(ipa_) or {}
    cand = sorted((k for k, v in per.items() if v.get('ritardo') is not None), key=lambda k: (k[:4], ORDINE.get(k[5:], 0)))
    if cand:
        k = cand[-1]; v = per[k]; pp = (P.get('periodi') or {}).get(k) or {}
        anno = [x for x in cand if x.endswith('-A')]
        ann = per[anno[-1]] if anno and anno[-1] != k else None
        per_t = 'fatture ' + (pp.get('etichetta') or k) + (f' pagate entro il {_data(pp["pagamentiAl"])}' if pp.get('pagamentiAl') else '')
        return {'stato': 'pcc', 'valore': v['ritardo'], 'pagamento': v.get('pagamento'), 'periodo': per_t,
                'aggiornato': pp.get('osservazione') or (pp.get('letto') or '')[:10], 'pagamentiAl': pp.get('pagamentiAl', ''),
                'fatture': v.get('fatture'), 'giudizio': giudizio(v['ritardo']),
                'annuale': ({'periodo': ((P.get('periodi') or {}).get(anno[-1]) or {}).get('etichetta') or anno[-1], 'valore': ann['ritardo']} if ann else None),
                'fonte': 'PCC · MEF-RGS', 'url': PAGINA,
                'testo': f'{_gg(v["ritardo"])} ({giudizio(v["ritardo"])})'}
    # riserva: sito del Comune (trasparenza_pagamenti.py)
    TP = TP if TP is not None else _tp(ipa)
    ts = (TP or {}).get('tempestivita') or {}
    pagine = [x for x in ((TP or {}).get('pagine') or []) + ((TP or {}).get('documenti') or [])
              if re.search(r'tempestiv', (x.get('etichetta') or x.get('titolo') or '') + ' ' + (x.get('url') or ''), re.I)]
    if ts.get('valore') is not None:
        return {'stato': 'sito', 'valore': ts['valore'], 'periodo': ts.get('periodo') or 'periodo non indicato', 'aggiornato': (TP.get('letto') or '')[:10],
                'giudizio': giudizio(ts['valore']), 'fonte': 'sito del Comune (estratto automatico, da verificare)', 'url': ts.get('url') or '',
                'testo': f'{_gg(ts["valore"])} ({giudizio(ts["valore"])})'}
    if pagine:
        return {'stato': 'pubblicato', 'valore': None, 'aggiornato': (TP.get('letto') or '')[:10], 'fonte': 'sito del Comune',
                'url': pagine[0].get('url') or '', 'testo': 'pubblicato sul sito del Comune: valore da leggere sul documento',
                'motivo': 'non nei dati PCC del MEF' if P.get('periodi') else 'dati PCC del MEF non ancora scaricati'}
    if per: motivo = 'nei file PCC del MEF il Comune non ha pagamenti con tempi calcolati'
    elif P.get('periodi'): motivo = 'il Comune non è nei file PCC del MEF'
    elif P.get('rifiutato'): motivo = 'file PCC del MEF non scaricati (sito RGS non raggiungibile)'
    else: motivo = 'file PCC del MEF non ancora scaricati'
    if not TP: motivo += '; sito del Comune non ancora letto'
    else: motivo += '; non trovato sul sito del Comune (Amministrazione trasparente)'
    return {'stato': 'nd', 'valore': None, 'testo': 'non disponibile', 'motivo': motivo, 'fonte': '', 'url': '',
            'aggiornato': (TP.get('letto') or '')[:10] if TP else ''}


def _tp(ipa):
    for n in (ipa, (ipa or '').lower(), (ipa or '').upper()):
        try:
            with open(os.path.join(D, 'rubrica-pagamenti', n + '.json')) as f: return json.load(f)
        except Exception: pass
    return None


def _data(d):
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)', str(d or ''))
    return f'{m[3]}/{m[2]}/{m[1]}' if m else ''


def riga_testo(ind):
    """una riga in testo semplice (Telegram, WhatsApp): valore, periodo, aggiornamento"""
    if ind['stato'] in ('pcc', 'sito'):
        s = f'{ind["testo"]} · {ind["periodo"]}'
        if ind.get('aggiornato'): s += f' · dati al {_data(ind["aggiornato"])}'
        return s + f' · fonte {ind["fonte"]}'
    if ind['stato'] == 'pubblicato': return ind['testo'] + (f' (letto il {_data(ind["aggiornato"])})' if ind.get('aggiornato') else '')
    return 'non disponibile (' + ind['motivo'] + ')'


# ------------------------------------------------------------------ dal sito del Comune (usato da trasparenza_pagamenti.py)
NUM = r'([-−–]?\s?\d{1,3}(?:[.,]\d{1,4})?)'
def da_testo(testo):
    """cerca nel testo di un documento «Indicatore … tempestività … <numero>» → (valore, periodo) o (None, '')"""
    t = re.sub(r'[ \t]+', ' ', testo or '')
    for m in re.finditer(r'tempestivit[àa][^\n]{0,160}', t, re.I):
        blocco = t[m.start(): m.start() + 500]
        for n in re.finditer(NUM + r'\s*(?:gg|giorni)?', blocco[12:]):
            s = n[1].replace('−', '-').replace('–', '-').replace(' ', '')
            if re.fullmatch(r'-?(19|20)\d\d', s) or not re.search(r'[.,]|^-', s): continue   # anni e numeri interi senza segno: no
            try: v = float(s.replace('.', '').replace(',', '.') if ',' in s else s)
            except ValueError: continue
            if -400 < v < 1000:
                tri = re.search(r'([IV]{1,3}|[1-4]\s*°?)\s*trimestre\s*(?:del(?:l\'anno)?\s*)?(20\d\d)?', blocco, re.I)
                anno = re.search(r'\b(20\d\d)\b', blocco)
                per = (f'{tri[1]} trimestre {tri[2] or (anno[1] if anno else "")}'.strip() if tri else ('anno ' + anno[1] if anno else ''))
                return round(v, 2), per
    return None, ''


if __name__ == '__main__':
    a = sys.argv[1:] or ['?']
    if a[0] == 'aggiorna': sys.exit(aggiorna('--tutti' in a))
    elif a[0] == 'importa' and len(a) > 1:
        k = chiave_periodo(os.path.basename(a[1])) or chiave_periodo(leggi_xlsx(open(a[1], 'rb').read())[0]['titolo'])
        if not k: sys.exit('periodo non riconosciuto dal nome del file né dal titolo')
        print(k[1], salva(k[0], k[1], a[2] if len(a) > 2 else PAGINA, open(a[1], 'rb').read()), 'Comuni')
    elif a[0] == 'vedi' and len(a) > 1:
        i = indicatore(a[1]); print(json.dumps(i, ensure_ascii=False, indent=1)); print(riga_testo(i))
    else: print(__doc__)
