"""VinS Realized · INDICATORE DI TEMPESTIVITÀ DEI PAGAMENTI dei Comuni (v2.28.0 · v2.29.0 16/12/2026). Nessun modello di linguaggio.

FONTE PRINCIPALE (v2.29.0, decisione di Vincenzo): il SITO DEL COMUNE, Amministrazione trasparente › Pagamenti dell'amministrazione ›
Indicatore di tempestività. cerca_sito() trova la pagina, legge il valore nella pagina o nei file (PDF, Excel, CSV) e tiene il periodo
più recente. Dati: dati/tempestivita-siti/<ipa>.json (con la storia dei valori già letti).
SECONDA FONTE, per confronto: Ragioneria Generale dello Stato (MEF), «Dati per singola amministrazione», Piattaforma dei Crediti
Commerciali (PCC): un Excel per periodo con tutte le PA e il tempo medio ponderato di ritardo. Dati: dati/tempestivita-pcc.json.
Dalla stessa fonte PCC (v2.31.0, sì di Vincenzo 16/12/2026): tempo medio di pagamento, quota pagata sul dovuto, importi, e il DEBITO
COMMERCIALE SCADUTO E NON PAGATO (file «Debito scaduto al …»): pcc(ipa) li dà alla scheda e all'Excel unico; sono sotto l'indicatore.
Colori (Vincenzo, 16/12/2026): fino a 0 giorni verde, da 1 a 30 giallo, oltre 30 rosso. Se il dato non si trova: «dato non presente».

Uso:
  python3 tempestivita.py sito <ipa>                     legge il sito di un Comune
  python3 tempestivita.py siti [--max 200] [--regione R] [--provincia NA] [--giorni 30] mai letti o letti da oltre 30 giorni: prima Campania, Basilicata, Calabria, Puglia, poi le altre (sentinella, ogni 3 ore)
  python3 tempestivita.py aggiorna [--tutti]             file PCC-MEF (tempi e debito scaduto): scarica solo i periodi nuovi (sentinella, ogni giorno)
  python3 tempestivita.py importa <file.xlsx> [url]      file PCC-MEF scaricato a mano (se il sito RGS rifiuta i programmi)
  python3 tempestivita.py vedi <ipa>                     quello che la scheda mostrerà per il Comune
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
                elif 'commerciale dovuto' in v: col['dov'] = i
                elif 'commerciale pagato' in v: col['pagato'] = i
                elif 'rapporto' in v: col['rapp'] = i
                elif 'tipologia' in v: col['tipo'] = i
            if 'rit' not in col: col = {}
            continue
        m = re.search(r'\((C_[A-Z]\d{3})\)\s*$', str(r[0] or ''), re.I)      # solo i Comuni (codice IPA c_xxxx)
        if not m: continue
        num = lambda k: (round(float(r[col[k]]), 2) if k in col and isinstance(r[col[k]], (int, float)) else None)
        out[m[1].lower()] = {'ritardo': num('rit'), 'pagamento': num('pag'), 'fatture': num('n'), 'pagatoSuDovuto': num('rapp'),
                             'importo': num('imp'), 'dovuto': num('dov'), 'pagato': num('pagato')}      # importi in euro (v2.31.0)
    oss = re.search(r'osservazione:\s*(\d{1,2})\s+(\w+)\s+(20\d\d)', titolo, re.I)
    osserv = ''
    if oss and oss[2].lower() in MESI: osserv = f'{oss[3]}-{MESI.index(oss[2].lower()):02d}-{int(oss[1]):02d}'
    pag_al = re.search(r'pagamenti al (\d{1,2})\s+(\w+)\s+(20\d\d)', titolo, re.I)
    pagal = f'{pag_al[3]}-{MESI.index(pag_al[2].lower()):02d}-{int(pag_al[1]):02d}' if pag_al and pag_al[2].lower() in MESI else ''
    return {'titolo': re.sub(r'\s+', ' ', titolo).strip()[:400], 'osservazione': osserv, 'pagamentiAl': pagal}, out


FORMATO = 2          # v2.31.0: anche importo fatture, dovuto e pagato (i periodi letti prima si riscaricano una volta)


def salva(chiave, etichetta, url, dati_xlsx):
    """aggiunge (o aggiorna) un periodo: gli altri periodi restano come sono"""
    testa, righe = leggi_xlsx(dati_xlsx)
    if len(righe) < 1000: raise ValueError(f'nel file ci sono solo {len(righe)} Comuni: formato cambiato?')
    os.makedirs(D, exist_ok=True)
    with open(FILE + '.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        tutto = _leggi() or {'periodi': {}, 'comuni': {}}
        tutto['periodi'][chiave] = dict(testa, etichetta=etichetta, url=url, letto=datetime.datetime.now().isoformat(timespec='minutes'), comuni=len(righe), formato=FORMATO)
        for ipa, v in righe.items(): tutto['comuni'].setdefault(ipa, {})[chiave] = v
        tutto['aggiornato'] = datetime.datetime.now().isoformat(timespec='minutes'); tutto.pop('rifiutato', None)
        t = FILE + '.tmp'; json.dump(tutto, open(t, 'w'), ensure_ascii=False, separators=(',', ':')); os.replace(t, FILE)
    return len(righe)


# ------------------------------------------------------------------ debito commerciale scaduto e non pagato (v2.31.0)
def chiave_debito(testo):
    """«Debito-scaduto-al-30-giugno-2026.xlsx» → ('2026-06-30', '30/06/2026')"""
    t = urllib.parse.unquote(testo).lower().replace('-', ' ')
    m = re.search(r'\bal\s+(\d{1,2})\s+([a-z]+)\s+(20\d\d)', t)
    if not m or m[2] not in MESI: return None
    k = f'{m[3]}-{MESI.index(m[2]):02d}-{int(m[1]):02d}'
    return k, _data(k)


def file_debito():
    """[(url, chiave, etichetta)] dei file «Debito scaduto al …» (solo Excel: i più vecchi in PDF si saltano)"""
    s = _get(PAGINA, binario=False); out = []
    for h in re.findall(r'href=["\']([^"\']+\.xlsx)["\']', s, re.I):
        u = urllib.parse.urljoin(PAGINA, html.unescape(h))
        if '/Debito/' not in u: continue
        k = chiave_debito(u.rsplit('/', 1)[-1])
        if k and all(x[1] != k[0] for x in out): out.append((u, k[0], k[1]))
    return out


def leggi_debito(dati_xlsx):
    """→ {ipa: {'importo': euro, 'nota': 'Importo calcolato dalla PCC' | 'Importo comunicato dall'ente'}} solo Comuni"""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(dati_xlsx), read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]; out = {}; col = {}
    for r in ws.iter_rows(values_only=True):
        r = list(r)
        if not col:
            for i, v in enumerate(r):
                v = re.sub(r'\s+', ' ', str(v or '')).lower()
                if v.startswith('codice'): col['cod'] = i
                elif 'importo debito' in v: col['imp'] = i
                elif v.startswith('note'): col['nota'] = i
            if not {'cod', 'imp'} <= set(col): col = {}
            continue
        cod = str(r[col['cod']] or '').strip()
        if not re.fullmatch(r'C_[A-Z]\d{3}', cod, re.I): continue
        v = r[col['imp']]
        if not isinstance(v, (int, float)): continue
        out[cod.lower()] = {'importo': round(float(v), 2), 'nota': str(r[col['nota']] or '').strip()[:80] if 'nota' in col else ''}
    return out


def salva_debito(chiave, etichetta, url, dati_xlsx):
    righe = leggi_debito(dati_xlsx)
    if len(righe) < 1000: raise ValueError(f'nel file del debito ci sono solo {len(righe)} Comuni: formato cambiato?')
    os.makedirs(D, exist_ok=True)
    with open(FILE + '.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        tutto = _leggi() or {'periodi': {}, 'comuni': {}}
        tutto.setdefault('debitoPeriodi', {})[chiave] = {'etichetta': etichetta, 'url': url, 'comuni': len(righe),
                                                         'letto': datetime.datetime.now().isoformat(timespec='minutes')}
        deb = tutto.setdefault('debito', {})
        for ipa, v in righe.items(): deb.setdefault(ipa, {})[chiave] = v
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
    nuovi = [x for x in elenco if tutti or x[1] not in gia or gia[x[1]].get('url') != x[0] or gia[x[1]].get('formato') != FORMATO]
    print(f'{len(elenco)} periodi pubblicati · {len(nuovi)} da scaricare', flush=True)
    for u, k, et in nuovi:
        t1 = datetime.datetime.now()
        try: n = salva(k, et, u, _get(u))
        except Exception as ex:
            segna_rifiuto(f'{et}: {getattr(ex, "code", "") or ex}'); continue
        print(f'  {et}: {n} Comuni ({(datetime.datetime.now() - t1).seconds} s)', flush=True)
    gd = (_leggi() or {}).get('debitoPeriodi') or {}
    try: ed = file_debito()
    except Exception as ex: ed = []; print('⚠ elenco debito scaduto non letto:', ex, flush=True)
    nd = [x for x in ed if tutti or x[1] not in gd or gd[x[1]].get('url') != x[0]]
    print(f'debito scaduto: {len(ed)} date pubblicate · {len(nd)} da scaricare', flush=True)
    for u, k, et in nd:
        t1 = datetime.datetime.now()
        try: n = salva_debito(k, et, u, _get(u))
        except Exception as ex: print(f'  ⚠ debito al {et}: {getattr(ex, "code", "") or ex}', flush=True); continue
        print(f'  debito al {et}: {n} Comuni ({(datetime.datetime.now() - t1).seconds} s)', flush=True)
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
    s = f'{abs(v):.2f}'.rstrip('0').rstrip('.').replace('.', ',')
    return ('−' if v < 0 else '+' if v > 0 else '') + s + ' giorni'


def giudizio(v):
    if v is None: return ''
    return 'paga in anticipo sulla scadenza' if v < 0 else 'paga in tempo' if v == 0 else 'paga in ritardo' if v <= 30 else 'paga con forte ritardo'


COLORI = {'verde': ('#dcfce7', '#14532d', '🟢'), 'giallo': ('#fef9c3', '#713f12', '🟡'), 'rosso': ('#fee2e2', '#7f1d1d', '🔴'), 'grigio': ('#f1f5f9', '#334155', '⚪')}


def colore(v):
    """soglie decise da Vincenzo il 16/12/2026: fino a 0 giorni verde, da 1 a 30 giallo, oltre 30 rosso"""
    if v is None: return 'grigio'
    return 'verde' if v <= 0 else 'giallo' if v <= 30 else 'rosso'


def _mef(ipa_):
    """dato PCC-MEF del periodo più recente (seconda fonte, per confronto)"""
    P = _pcc() or {}; per = (P.get('comuni') or {}).get(ipa_) or {}
    cand = sorted((k for k, v in per.items() if v.get('ritardo') is not None), key=lambda k: (k[:4], ORDINE.get(k[5:], 0)))
    if not cand: return None, P, per
    k = cand[-1]; v = per[k]; pp = (P.get('periodi') or {}).get(k) or {}
    per_t = 'fatture ' + (pp.get('etichetta') or k) + (f' pagate entro il {_data(pp["pagamentiAl"])}' if pp.get('pagamentiAl') else '')
    return {'valore': v['ritardo'], 'periodo': per_t, 'aggiornato': pp.get('osservazione') or (pp.get('letto') or '')[:10],
            'url': pp.get('url') or PAGINA, 'fonte': 'PCC · MEF-RGS', 'colore': colore(v['ritardo']), 'testo': _gg(v['ritardo'])}, P, per


def _euro(v):
    return '' if v is None else f'{v:,.0f}'.replace(',', '.') + ' €'


def pcc(ipa):
    """altri dati della Piattaforma Crediti Commerciali (MEF-RGS) per scheda ed Excel (v2.31.0, approvato da Vincenzo il 16/12/2026):
      pagamenti: periodo più recente con tempo medio di pagamento (giorni), quota pagata (% pagato/dovuto), fatture, importi
      debito: debito commerciale scaduto e non pagato alla data più recente. None se il Comune non c'è nei file."""
    ipa_ = (ipa or '').lower(); P = _pcc() or {}; out = {}
    per = (P.get('comuni') or {}).get(ipa_) or {}
    cand = sorted((k for k, v in per.items() if isinstance(v, dict) and (v.get('pagamento') is not None or v.get('pagatoSuDovuto') is not None)),
                  key=lambda k: (k[:4], ORDINE.get(k[5:], 0)))
    if cand:
        k = cand[-1]; v = per[k]; pp = (P.get('periodi') or {}).get(k) or {}
        q = v.get('pagatoSuDovuto')
        out['pagamenti'] = {'chiave': k, 'periodo': 'fatture ' + (pp.get('etichetta') or k) + (f' pagate entro il {_data(pp["pagamentiAl"])}' if pp.get('pagamentiAl') else ''),
                            'tempoMedio': v.get('pagamento'), 'ritardo': v.get('ritardo'), 'quotaPagata': round(q * 100, 1) if q is not None else None,
                            'fatture': v.get('fatture'), 'importo': v.get('importo'), 'dovuto': v.get('dovuto'), 'pagato': v.get('pagato'),
                            'url': pp.get('url') or PAGINA, 'aggiornato': pp.get('osservazione') or (pp.get('letto') or '')[:10]}
    deb = (P.get('debito') or {}).get(ipa_) or {}
    if deb:
        k = max(deb); dp = (P.get('debitoPeriodi') or {}).get(k) or {}
        out['debito'] = dict(deb[k], al=k, url=dp.get('url') or PAGINA)
    if out: out['fonte'] = 'Piattaforma Crediti Commerciali · MEF-RGS'
    return out or None


def pcc_testo(p, esc=html.escape, link=True):
    """«tempo medio di pagamento 25,5 gg · pagato 93% del dovuto · debito scaduto al 30/06/2026: 13.881.751 €» (HTML, numeri cliccabili)"""
    if not p: return ''
    a = (lambda u, t: f'<a href="{esc(u)}" target="_blank" style="color:inherit">{t}</a>') if link else (lambda u, t: t)
    pz = []; g = p.get('pagamenti') or {}
    if g.get('tempoMedio') is not None:
        pz.append('tempo medio di pagamento ' + a(g['url'], '<b>' + f'{g["tempoMedio"]:.1f}'.replace('.', ',') + ' giorni</b>'))
    if g.get('quotaPagata') is not None:
        pz.append('pagato ' + a(g['url'], f'<b>{g["quotaPagata"]:.0f}%</b>') + ' del dovuto'
                  + (f' ({_euro(g["pagato"])} su {_euro(g["dovuto"])})' if g.get('pagato') is not None and g.get('dovuto') else ''))
    if g: pz[-1:] = [pz[-1] + f' · {esc(g["periodo"])}'] if pz else []
    d = p.get('debito')
    if d: pz.append('debito scaduto non pagato al ' + _data(d['al']) + ': ' + a(d['url'], f'<b>{_euro(d["importo"])}</b>')
                    + (f' ({esc(d["nota"][:1].lower() + d["nota"][1:])})' if d.get('nota') else ''))
    return ' · '.join(pz)


def indicatore(ipa, TP=None):
    """dizionario per la scheda (v2.29.0: FONTE PRINCIPALE = sito del Comune, come chiesto da Vincenzo il 16/12/2026):
      stato: 'sito' (valore letto sul sito del Comune), 'pubblicato' (pagina trovata, valore non letto), 'nd' (dato non presente)
      valore (giorni, negativo = paga in anticipo), colore (verde/giallo/rosso/grigio), testo, periodo (data di riferimento),
      aggiornato (quando l'abbiamo letto), fonte, url (pagina o file da aprire cliccando sul numero), motivo (se nd),
      mef: stesso indicatore dalla Piattaforma Crediti Commerciali (confronto), o None"""
    ipa_ = (ipa or '').lower(); ind = _indicatore(ipa_, TP); ind['pcc'] = pcc(ipa_); return ind


def _indicatore(ipa_, TP=None):
    M, P, per = _mef(ipa_)
    S = leggi_sito(ipa_) or {}
    TP = TP if TP is not None else _tp(ipa_)
    ts = (TP or {}).get('tempestivita') or {}
    if S.get('valore') is not None or ts.get('valore') is not None:
        x = S if S.get('valore') is not None else dict(ts, letto=(TP or {}).get('letto'))
        v = x['valore']
        return {'stato': 'sito', 'valore': v, 'colore': colore(v), 'testo': _gg(v), 'giudizio': giudizio(v),
                'periodo': x.get('periodo') or 'periodo non indicato', 'aggiornato': (x.get('lettoValore') or x.get('letto') or '')[:10],
                'fonte': 'sito del Comune', 'url': x.get('url') or S.get('sito') or '', 'mef': M,
                'nota': 'letto in automatico dalla pagina o dal file del Comune: da verificare cliccando sul numero'}
    pag = [y for y in (S.get('pagine') or []) + (S.get('documenti') or []) + ((TP or {}).get('pagine') or []) + ((TP or {}).get('documenti') or [])
           if re.search(r'tempestiv', (y.get('etichetta') or y.get('titolo') or '') + ' ' + (y.get('url') or ''), re.I)]
    up = S.get('ultimoPubblicato') or {}
    if pag or up:
        return {'stato': 'pubblicato', 'valore': None, 'colore': 'grigio', 'aggiornato': (S.get('letto') or (TP or {}).get('letto') or '')[:10],
                'periodo': up.get('periodo') or '', 'fonte': 'sito del Comune', 'url': up.get('url') or (pag[0].get('url') if pag else '') or S.get('url') or '',
                'testo': 'n/d', 'motivo': 'pubblicato sul sito del Comune ma non leggibile in automatico (es. scansione)', 'mef': M}   # «n/d»: Vincenzo 16/12/2026, niente OCR
    if S: motivo = {'sito del Comune non noto': 'sito del Comune non noto', 'sito del Comune non raggiungibile': 'sito del Comune non raggiungibile il ' + _data(S.get('letto'))}.get(
        S.get('esito'), 'non trovato sul sito del Comune il ' + _data(S.get('letto')))
    elif TP: motivo = 'non trovato nella sezione Pagamenti del sito del Comune (letta il ' + _data(TP.get('letto')) + ')'
    else: motivo = 'sito del Comune non ancora letto'
    return {'stato': 'nd', 'valore': None, 'colore': 'grigio', 'testo': 'dato non presente', 'motivo': motivo, 'fonte': '',
            'url': S.get('sito') or '', 'aggiornato': (S.get('letto') or (TP or {}).get('letto') or '')[:10], 'mef': M}


def html_riga(ind, esc=html.escape):
    """riga in testa alla scheda (web, stampa, PDF): sfondo verde/giallo/rosso, testo scuro, numero cliccabile verso la fonte"""
    sf, tx, _ = COLORI[ind.get('colore') or 'grigio']; u = esc(ind.get('url') or '')
    lnk = lambda t: f'<a href="{u}" target="_blank" style="color:{tx};font-weight:800">{t}</a>' if u else f'<b>{t}</b>'
    if ind['stato'] == 'sito':
        corpo = (f'{lnk(esc(ind["testo"]))} <span>({esc(ind["giudizio"])})</span> · riferito a: <b>{esc(ind["periodo"])}</b>'
                 + (f' · letto il {_data(ind["aggiornato"])}' if ind.get('aggiornato') else '') + ' · fonte: sito del Comune')
    elif ind['stato'] == 'pubblicato':
        corpo = lnk('n/d') + ' <span style="font-size:.9em">(pubblicato sul sito del Comune, non leggibile in automatico: apri il documento)</span>' + (f' · ultimo periodo pubblicato: <b>{esc(ind["periodo"])}</b>' if ind.get('periodo') else '')
    else: corpo = '<b>dato non presente</b> <span style="font-size:.9em">(' + esc(ind.get('motivo') or '') + ')</span>'
    m = ind.get('mef')
    if m: corpo += (f'<br><span style="font-size:.88em">Confronto MEF (Piattaforma Crediti Commerciali): ritardo <a href="{esc(m["url"])}" target="_blank" '
                    f'style="color:{tx}">{esc(m["testo"])}</a> · {esc(m["periodo"])}' + (f' · dati al {_data(m["aggiornato"])}' if m.get('aggiornato') else '') + '</span>')
    pt = pcc_testo(ind.get('pcc'), esc)
    if pt: corpo += f'<br><span style="font-size:.88em">Dati MEF-PCC: {pt}</span>'
    return (f'<div class="itp" style="background:{sf};color:{tx};border-radius:8px;padding:6px 10px;margin-top:8px;font-size:13px;line-height:1.4;'
            f'-webkit-print-color-adjust:exact;print-color-adjust:exact">⏱ Indicatore di tempestività dei pagamenti: {corpo}</div>')


def tg_riga(ind, esc=html.escape):
    """riga per Telegram (HTML di Telegram: niente sfondi, il colore è il pallino)"""
    em = COLORI[ind.get('colore') or 'grigio'][2]; u = esc(ind.get('url') or '')
    lnk = lambda t: f'<a href="{u}">{t}</a>' if u else t
    if ind['stato'] == 'sito':
        s = f'{em} Tempestività pagamenti: <b>{lnk(esc(ind["testo"]))}</b> ({esc(ind["giudizio"])})\n   riferito a: {esc(ind["periodo"])}' + (f' · letto il {_data(ind["aggiornato"])}' if ind.get('aggiornato') else '') + ' · sito del Comune'
    elif ind['stato'] == 'pubblicato': s = f'{em} Tempestività pagamenti: <b>{lnk("n/d")}</b> (pubblicato sul sito del Comune, non leggibile in automatico' + (f'; ultimo periodo: {esc(ind["periodo"])}' if ind.get('periodo') else '') + ')'
    else: s = f'{em} Tempestività pagamenti: <b>dato non presente</b> ({esc(ind.get("motivo") or "")})'
    m = ind.get('mef')
    if m: s += f'\n   confronto MEF: ritardo <a href="{esc(m["url"])}">{esc(m["testo"])}</a> ({esc(m["periodo"])})'
    pt = pcc_testo(ind.get('pcc'), esc)
    if pt: s += '\n   MEF-PCC: ' + re.sub(r'<a href="([^"]*)"[^>]*>', r'<a href="\1">', pt)      # Telegram non accetta target/style
    return s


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
    """una riga in testo semplice (WhatsApp, terminale)"""
    em = COLORI[ind.get('colore') or 'grigio'][2]
    if ind['stato'] == 'sito': s = f'{em} {ind["testo"]} · riferito a: {ind["periodo"]} · letto il {_data(ind["aggiornato"])} · fonte {ind["fonte"]} {ind["url"]}'
    elif ind['stato'] == 'pubblicato': s = f'{em} n/d ({ind["motivo"]}) · {ind["url"]}'
    else: s = f'{em} dato non presente ({ind["motivo"]})'
    m = ind.get('mef')
    if m: s += f' · MEF: {m["testo"]} ({m["periodo"]})'
    pt = pcc_testo(ind.get('pcc'), lambda x: x, link=False)
    if pt: s += ' · ' + re.sub(r'<[^>]+>', '', pt)
    return s


# ------------------------------------------------------------------ dal sito del Comune
NUM = r'([-−–]?\d{1,4}(?:[.,]\d{1,4})?)'
ROM = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4, 'primo': 1, 'secondo': 2, 'terzo': 3, 'quarto': 4, '1': 1, '2': 2, '3': 3, '4': 4}
RX_TRI = re.compile(r'\b(iv|iii|ii|i|primo|secondo|terzo|quarto|[1-4])\s*°?\s*trimestre(?:\s*(?:dell\'anno|del|anno|-|/)?\s*(20\d\d))?'
                    r'|trimestre\s*(?:n\.?\s*)?([1-4]|iv|iii|ii|i)\b(?:\s*(?:dell\'anno|del|anno|-|/)?\s*(20\d\d))?', re.I)
RX_ANNO = re.compile(r'\b(?:anno|annuale|esercizio)\s*(20\d\d)\b|\b(20\d\d)\b', re.I)


def _periodo(blocco):
    """→ (chiave ordinabile, testo) del periodo citato nel blocco: (2026, 3) «3° trimestre 2026», (2025, 5) «anno 2025»"""
    m = RX_TRI.search(blocco)
    anni = [int(x) for x in re.findall(r'\b(20[12]\d)\b', blocco)]
    m2 = re.search(r'\b(20[12]\d)\s*-\s*([1-4])\b(?!\s*[-/]\s*\d)', blocco)          # «2026-3» (Consultazione ITP della PCC)
    if m2: return (int(m2[1]), int(m2[2])), f'{m2[2]}° trimestre {m2[1]}'
    if re.match(r'\s*(20[12]\d)\s+[-–]\s+[-−]?\d', blocco): return (int(re.match(r'\s*(20[12]\d)', blocco)[1]), 5), 'anno ' + re.match(r'\s*(20[12]\d)', blocco)[1]
    if m:
        q = ROM.get((m[1] or m[3] or '').lower()); a = int(m[2] or m[4] or (max(anni) if anni else 0))
        if q and a: return (a, q), f'{q}° trimestre {a}'
    if re.search(r'annual|anno\s+20\d\d|esercizio', blocco, re.I) and anni: return (max(anni), 5), f'anno {max(anni)}'
    if anni: return (max(anni), 0), f'{max(anni)}'
    return (0, 0), ''


def candidati(testo):
    """tutti i valori «indicatore di tempestività … numero» del testo, con il periodo a cui si riferiscono"""
    t = re.sub(r'[ \t\xa0]+', ' ', html.unescape(testo or ''))
    righe = t.splitlines(); out = []
    if not re.search(r'tempestivit', t, re.I): return out
    testa = _periodo(t[:1500])                                    # periodo nel titolo del documento (es. «III° TRIMESTRE 2026»)
    for i, r in enumerate(righe):
        sopra = [x for x in righe[max(0, i - 12): i] if x.strip()][-4:]           # le 4 righe non vuote sopra
        intorno = ' '.join(sopra + [r])
        if not re.search(r'tempestivit|indicatore|giorni|\bgg\b|trimestre|annual|\bITP\b', intorno, re.I): continue
        for n in re.finditer(NUM + r'\s*(gg|giorni)?', r):
            pre, dopo = r[max(0, n.start() - 1): n.start()], r[n.end(1): n.end(1) + 2]
            if re.match(r'[\d/.,]', pre) or re.match(r'[-/.]\d', dopo) or re.search(r'\d[-–]$', r[:n.start() + 1]): continue   # date (22-09-2014), codici
            s_ = n[1].replace('−', '-').replace('–', '-').replace(' ', '')
            if not s_.startswith('-') and re.search(r'(pari a|:|=|giorni)\s*[-−–]\s$', r[max(0, n.start() - 20): n.start()], re.I): s_ = '-' + s_   # «pari a giorni - 3,10»
            if re.fullmatch(r'-?(19|20)\d\d', s_): continue                               # anni
            if not (re.search(r'[.,]', s_) or s_.startswith('-') or n[2]): continue        # interi senza segno né «giorni»: no
            if re.search(r'[.,]\d{3}$', s_) and not s_.startswith('-'): continue          # 1.234 = importo, non giorni
            ctx = r[max(0, n.start() - 25): n.end() + 10]
            if re.search(r'€|euro|importo|n\.\s*$|fattur', ctx, re.I) and not n[2]: continue
            try: v = float(s_.replace(',', '.'))
            except ValueError: continue
            if not -365 <= v <= 1000: continue
            k, per = (0, 0), ''
            for blk in [r] + sopra[::-1]:                              # prima la riga stessa, poi le righe sopra, dalla più vicina
                k2, p2 = _periodo(blk)
                if k2[1]: k, per = k2, p2; break
                if k2[0] and not k[0]: k, per = k2, p2
            if not k[1] and testa[0][1]: k, per = testa

            forte = bool(re.search(r'tempestiv|indicatore|valore|giorni|\bgg\b', r, re.I))
            out.append({'valore': round(v, 2), 'periodo': per, 'chiave': list(k), 'forte': forte})
    # anno in corso senza 4° trimestre: è un valore parziale, conta meno dei trimestri dello stesso anno
    for x in out:
        a, q = x['chiave']
        if q == 5 and not any(y['chiave'] == [a, 4] for y in out) and a >= datetime.date.today().year:
            x.update(chiave=[a, 0], periodo=f'anno {a} (parziale)')
    return out


def migliore(cands):
    c = [x for x in cands if x.get('periodo')] or cands
    return max(c, key=lambda x: (tuple(x.get('chiave') or (0, 0)), bool(x.get('forte')))) if c else None


def da_testo(testo):
    """compatibilità (trasparenza_pagamenti.py): (valore, periodo) del periodo più recente, o (None, '')"""
    b = migliore(candidati(testo))
    return (b['valore'], b['periodo']) if b else (None, '')


SITI = os.path.join(D, 'tempestivita-siti')
PAG = re.compile(r'pagament|tempestiv|trasparen|indicator', re.I)


def leggi_sito(ipa):
    try:
        with open(os.path.join(SITI, ipa.lower() + '.json')) as f: return json.load(f)
    except Exception: return None


DOCX = re.compile(r'\.(pdf|xlsx?|csv|ods|p7m)(\?|$)|doc\.php|download|allegat|getfile|file\.php|scarica|attachment|[?&](file|doc)id=', re.I)
DETT = re.compile(r'dett|dettaglio|registri|pagina|document|atto|scheda|view|show|item|content', re.I)
TEMPI = re.compile(r'tempestiv|tempi medi|tempi di pagamento|indicatore', re.I)


def _halley(x):
    """portali Halley (EG0/EGDOCVISJS.HBL): POST dei parametri → {"K":"DOWNLOAD","PATH":"<url del file>"} → GET del file"""
    import trasparenza_pagamenti as TPm
    prog, par = x.split('|', 1)
    try:
        req = urllib.request.Request(prog, data=par.encode(), headers={'User-Agent': TPm.UA, 'Content-Type': 'application/x-www-form-urlencoded'})
        with urllib.request.urlopen(req, timeout=30, context=TPm.CTX) as r: j = json.loads(r.read(200_000).decode('utf-8', 'ignore'))
        u = j.get('PATH') or ''
        if not u: return None, ''
        if not urllib.parse.urlparse(u).netloc:                                   # a volte il portale risponde «http:///halley//ht/…»
            pp = urllib.parse.urlparse(prog); u = f'{pp.scheme}://{pp.netloc}/' + re.sub(r'^https?:/+', '', u).lstrip('/')
        b, fin, ct = TPm.get(u, binario=True, maxb=15_000_000)
        return b, fin
    except Exception: return None, ''


def _stesso_sito(u, dom):
    h = urllib.parse.urlparse(u).netloc.lower().replace('www.', '')
    return h == dom or h.endswith('.' + dom) or dom.endswith('.' + h)


def cerca_sito(c):
    """cerca l'indicatore sul sito del Comune: Amministrazione trasparente › Pagamenti dell'amministrazione › Indicatore di tempestività.
    Legge le pagine e i documenti (PDF, Excel, CSV) che parlano di tempestività o tempi medi di pagamento e tiene il periodo più recente.
    Se il valore non si legge (PDF scansionato, sito che non risponde) conserva il link e il periodo dell'ultimo documento pubblicato.
    Nessun modello di linguaggio."""
    import trasparenza_pagamenti as TPm, tempfile
    t0 = datetime.datetime.now(); sito = (c.get('sito') or '').strip()
    if sito and not sito.startswith('http'): sito = 'https://' + sito
    out = {'ipa': c['ipa'].lower(), 'comune': c.get('nome'), 'sito': sito, 'letto': t0.isoformat(timespec='minutes'), 'pagine': [], 'documenti': [], 'candidati': []}
    if not sito: out['esito'] = 'sito del Comune non noto'; return out
    dom = urllib.parse.urlparse(sito).netloc.lower().replace('www.', '')
    coda = [(sito, 'home', 0)]; visti = set(); docs = []; cands = []; pubblicati = []; letti = 0
    while coda and len(visti) < 45 and (datetime.datetime.now() - t0).seconds < 240:
        coda.sort(key=lambda x: -x[2]); url, lab, pr0 = coda.pop(0)
        if url in visti: continue
        visti.add(url); s_, fin, ct = TPm.get(url)
        if not s_ or 'html' not in (ct or 'html'): continue
        letti += 1
        pagina_itp = bool(re.search(r'tempestiv', lab + ' ' + fin, re.I)) or pr0 >= 3
        if pagina_itp:
            out['pagine'].append({'url': fin, 'etichetta': lab[:120]})
            testo = re.sub(r'<(br|/p|/tr|/li|/div|/h\d|/td|/th)[^>]*>', '\n', s_, flags=re.I)
            testo = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', testo, flags=re.S | re.I)))
            for x in candidati(testo): cands.append(dict(x, url=fin, dove='pagina'))
            for r in testo.splitlines():                                 # periodi pubblicati (elenco atti, titoli dei documenti)
                if TEMPI.search(r) or re.search(r'trimestr|annual', r, re.I):
                    k_, p_ = _periodo(r)
                    if k_[1]: pubblicati.append({'chiave': list(k_), 'periodo': p_, 'url': fin})
        n_dett = 0
        for mh in re.finditer(r'<a[^>]+href="javascript:\s*SCHIOCCIOLA\(\'([^\']+)\'\s*,\s*\'([^\']+)\'\)"[^>]*>(.*?)</a>', s_, re.S | re.I):
            t = re.sub(r'<[^>]+>|\s+', ' ', html.unescape(mh[3])).strip()[:120]      # siti Halley (EG0): il file si chiede con un POST
            if TEMPI.search(t) or pagina_itp:
                docs.append(('halley:' + urllib.parse.urljoin(fin, '/' + mh[2].lstrip('/')) + '|' + html.unescape(mh[1]), (t + ' · ' + lab).strip(' ·'), fin))
        for l, t in TPm.links(s_, fin):
            if not l.startswith('http') or l in visti: continue
            tl = l + ' ' + t; stesso = _stesso_sito(l, dom)
            if DOCX.search(l) and re.search(r'\.html?(\?|$)', urllib.parse.urlparse(l).path + '?', re.I) and stesso and TEMPI.search(tl):
                k8 = _periodo(t)[0]; coda.append((l, t, 2.8 + (k8[0] * 10 + k8[1]) / 1e6)); continue                          # scheda del documento (es. allegato_184.html): si apre come pagina
            if DOCX.search(l) and (TEMPI.search(tl) or (pagina_itp and stesso)):
                docs.append((l, t, fin)); continue
            if pagina_itp and stesso and DETT.search(l) and n_dett < 8 and not re.search(r'#', l):   # «Vai», «Dettaglio» negli elenchi degli atti
                n_dett += 1; coda.append((l, t or lab, 2.5 if TEMPI.search(tl) else 2.2)); continue
            if not PAG.search(tl): continue
            if not stesso and not re.search(r'trasparen', tl, re.I): continue
            pr = 3 if re.search(r'tempestiv', tl, re.I) else 2 if re.search(r'pagament', tl, re.I) else 1
            coda.append((l, t, pr))
    docs = sorted(dict.fromkeys(docs), key=lambda x: _periodo(x[1] + ' ' + urllib.parse.unquote(x[0]))[0], reverse=True)   # i più recenti prima
    for l, t, da in docs[:12]:
        k_ = _periodo(t + ' ' + urllib.parse.unquote(l))                  # il titolo del documento dice spesso il periodo
        if k_[0][1] and TEMPI.search(t + ' ' + l): pubblicati.append({'chiave': list(k_[0]), 'periodo': k_[1], 'url': l})
        if (datetime.datetime.now() - t0).seconds > 300: break
        if l.startswith('halley:'): b, fin = _halley(l[7:]); l = fin = da          # il file Halley è temporaneo: si linka la scheda del documento
        else: b, fin, ct = TPm.get(l, binario=True, maxb=15_000_000)
        if not b: continue
        if b[:4] == b'%PDF': est = '.pdf'
        elif b[:2] == b'PK': est = '.ods' if b'opendocument' in b[:200] else '.xlsx'
        elif b[:200].lstrip().lower().startswith((b'<!doctype', b'<html')): continue
        else: est = os.path.splitext(urllib.parse.urlparse(fin).path)[1].lower() or '.csv'
        with tempfile.NamedTemporaryFile(suffix=est, delete=False) as f: f.write(b); tmp = f.name
        try: tx = TPm.testo_file(tmp)
        finally: os.unlink(tmp)
        out['documenti'].append({'url': fin, 'titolo': t[:120], 'caratteri': len(tx or '')})
        for x in candidati(tx):
            if not x['periodo'] and k_[1]: x.update(periodo=k_[1], chiave=list(k_[0]))
            cands.append(dict(x, url=fin, dove='documento'))
    out['candidati'] = cands[:30]; b = migliore(cands)
    ult = max(pubblicati, key=lambda x: tuple(x['chiave'])) if pubblicati else None
    if ult: out['ultimoPubblicato'] = ult
    if b: out.update(esito='trovato', valore=b['valore'], periodo=b['periodo'] or 'periodo non indicato', url=b['url'])
    elif out['pagine'] or out['documenti'] or ult:
        out.update(esito='pubblicato, valore non letto', url=(ult or (out['pagine'] or out['documenti'])[0])['url'])
    elif letti == 0: out['esito'] = 'sito del Comune non raggiungibile'
    else: out['esito'] = 'non trovato sul sito del Comune'
    out['secondi'] = (datetime.datetime.now() - t0).seconds
    return out


def salva_sito(r):
    """scrive dati/tempestivita-siti/<ipa>.json conservando la storia dei valori già letti (si aggiunge, non si cancella)"""
    os.makedirs(SITI, exist_ok=True); p = os.path.join(SITI, r['ipa'] + '.json'); vec = leggi_sito(r['ipa']) or {}
    st = vec.get('storico') or []
    if vec.get('valore') is not None: st.append({k: vec.get(k) for k in ('valore', 'periodo', 'url', 'letto')})
    if r.get('valore') is None and vec.get('valore') is not None:        # oggi non trovato: si tiene l'ultimo valore letto, segnato come tale
        r.update(valore=vec['valore'], periodo=vec.get('periodo'), url=vec.get('url'), esito='trovato in una lettura precedente',
                 lettoValore=vec.get('lettoValore') or vec.get('letto'))
    elif r.get('valore') is not None: r['lettoValore'] = r['letto']
    seen = set(); r['storico'] = [x for x in st if not ((x['valore'], x['periodo']) in seen or seen.add((x['valore'], x['periodo'])))][-40:]
    t = p + '.tmp'; json.dump(r, open(t, 'w'), ensure_ascii=False, indent=1); os.replace(t, p)
    return r


def _rubrica():
    with open(os.path.join(D, 'rubrica-comuni.json')) as f: return json.load(f)['comuni']


ORDINE_REGIONI = ['campania', 'basilicata', 'calabria', 'puglia']


PRIMA_PROVINCIA = ['NA']            # Vincenzo 16/12/2026: si parte dai Comuni della provincia di Napoli


def giro_siti(quanti=200, regione='', giorni=30, provincia=''):
    """legge i Comuni mai letti o letti da più di «giorni» giorni, i più vecchi prima"""
    t0 = datetime.datetime.now(); R = [c for c in _rubrica() if (not regione or (c.get('regione') or 'Campania').lower() == regione.lower())
                                      and (not provincia or (c.get('provincia') or '').upper() == provincia.upper())]
    def eta(c):
        v = leggi_sito(c['ipa']) or {}; return v.get('letto', '')
    lim = (datetime.datetime.now() - datetime.timedelta(days=giorni)).isoformat()
    # ordine deciso da Vincenzo il 16/12/2026: prima tutta la Campania, poi Basilicata, Calabria, Puglia, poi le altre regioni
    reg = lambda c: (c.get('regione') or 'Campania').lower()
    prima = {r: i for i, r in enumerate(ORDINE_REGIONI)}
    da = sorted([c for c in R if eta(c) < lim], key=lambda c: (eta(c)[:10] if eta(c) else '', prima.get(reg(c), len(prima)), reg(c),
                                                                       0 if (c.get('provincia') or '').upper() in PRIMA_PROVINCIA else 1, c.get('provincia') or '', c.get('nome', '')))[:quanti]
    print(f'{len(da)} Comuni da leggere su {len(R)} (tetto {quanti})', flush=True); es = {}
    for i, c in enumerate(da, 1):
        try: r = salva_sito(cerca_sito(c))
        except Exception as ex: print(f'  {c["nome"]}: errore {type(ex).__name__}', flush=True); continue
        es[r['esito']] = es.get(r['esito'], 0) + 1
        dt = (datetime.datetime.now() - t0).seconds
        print(f'  [{i}/{len(da)}] {c["nome"]}: {r["esito"]}' + (f' {r["valore"]} ({r.get("periodo")})' if r.get('valore') is not None else '')
              + f' · {r.get("secondi", 0)} s · media {dt / i:.0f} s/Comune · fine stimata tra {dt / i * (len(da) - i) / 60:.0f} min', flush=True)
    print(f'fatto in {(datetime.datetime.now() - t0).seconds // 60} min · ' + ' · '.join(f'{k}: {v}' for k, v in es.items()), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:] or ['?']
    if a[0] == 'aggiorna': sys.exit(aggiorna('--tutti' in a))
    elif a[0] == 'importa' and len(a) > 1:
        k = chiave_periodo(os.path.basename(a[1])) or chiave_periodo(leggi_xlsx(open(a[1], 'rb').read())[0]['titolo'])
        if not k: sys.exit('periodo non riconosciuto dal nome del file né dal titolo')
        print(k[1], salva(k[0], k[1], a[2] if len(a) > 2 else PAGINA, open(a[1], 'rb').read()), 'Comuni')
    elif a[0] == 'sito' and len(a) > 1:
        c = next((x for x in _rubrica() if x['ipa'].lower() == a[1].lower()), None)
        if not c: sys.exit('Comune non trovato nella rubrica: ' + a[1])
        r = salva_sito(cerca_sito(c)); print(json.dumps({k: r.get(k) for k in ('esito', 'valore', 'periodo', 'url', 'secondi')}, ensure_ascii=False))
    elif a[0] == 'siti':
        giro_siti(int(a[a.index('--max') + 1]) if '--max' in a else 200, a[a.index('--regione') + 1] if '--regione' in a else '',
                  giorni=int(a[a.index('--giorni') + 1]) if '--giorni' in a else 30,        # --giorni 0: rilegge anche quelli letti oggi
                  provincia=a[a.index('--provincia') + 1] if '--provincia' in a else '')
    elif a[0] == 'vedi' and len(a) > 1:
        i = indicatore(a[1]); print(json.dumps(i, ensure_ascii=False, indent=1)); print(riga_testo(i))
    else: print(__doc__)
