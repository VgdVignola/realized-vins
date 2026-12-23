"""VinS Realized · ARCHIVIO UNICO degli atti dei Comuni (v1.27.0, 30/11/2026). Solo Python.
Regola di Vincenzo (30/11): i dati si AGGIUNGONO sempre, mese per mese, a quelli già presenti; non si sostituisce mai nulla.
File: dati/atti-albo/<ipa>.json  (stesso formato degli atti-energia: ipa, nome, provincia, piattaforma, segnali, fornitori_citati, cig, pod, pdr, atti[])
Ogni atto ha in più: «primaVolta» (data in cui VinS l'ha visto per la prima volta) e «fonti» (da dove è arrivato).
Le righe SIOPE non entrano qui (stanno nell'archivio SIOPE ufficiale e in dati/siope-energia/)."""
import json, os, datetime, glob
QUI = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(QUI, 'dati', 'atti-albo'); os.makedirs(DIR, exist_ok=True)


def _chiave(a):
    return '|'.join([str(a.get('numero') or ''), str(a.get('data_iso') or a.get('data') or ''), (a.get('oggetto') or '')[:80].strip().lower()])


def carica(ipa):
    try: A = json.load(open(os.path.join(DIR, ipa + '.json')))
    except ValueError: A = __import__('archivio_sicuro').rovinato(os.path.join(DIR, ipa + '.json'), {})
    except Exception: A = {}
    A.setdefault('ipa', ipa)
    for k, v in (('atti', []), ('segnali', {}), ('fornitori_citati', {}), ('cig', []), ('pod', []), ('pdr', []), ('storia', [])):
        if not isinstance(A.get(k), type(v)): A[k] = v
    return A


def aggiungi(d_nuovo, fonte):
    """unisce un blocco (formato atti-energia) nell'archivio del Comune: solo aggiunte, mai cancellazioni. Restituisce il n. di atti nuovi"""
    ipa = d_nuovo.get('ipa')
    if not ipa: return 0
    oggi = datetime.date.today().isoformat(); A = carica(ipa)
    for k in ('nome', 'provincia'):
        A[k] = A.get(k) or d_nuovo.get(k)
    if d_nuovo.get('piattaforma') and d_nuovo['piattaforma'] != 'siope_sqlite': A['piattaforma'] = d_nuovo['piattaforma']
    for k, v in (d_nuovo.get('segnali') or {}).items(): A['segnali'][k] = bool(A['segnali'].get(k) or v)
    _n = lambda v: v if isinstance(v, int) else (v.get('n_atti', 1) if isinstance(v, dict) else 1)   # accetta sia il conteggio sia {n_atti, ultimo}
    for k, v in (d_nuovo.get('fornitori_citati') or {}).items(): A['fornitori_citati'][k] = max(_n(A['fornitori_citati'].get(k, 0)), _n(v))
    for k in ('cig', 'pod', 'pdr'): A[k] = sorted(set(A.get(k) or []) | set(d_nuovo.get(k) or []))
    idx = {_chiave(a): a for a in A['atti']}; nuovi = 0
    for a in d_nuovo.get('atti') or []:
        if str(a.get('fonte', '')).startswith('siope'): continue
        k = _chiave(a)
        if k in idx:                                   # già presente: completo i campi vuoti, non sovrascrivo quelli pieni
            x = idx[k]
            for kk, vv in a.items():
                if vv and not x.get(kk): x[kk] = vv
            if fonte not in x.setdefault('fonti', []): x['fonti'].append(fonte)
        else:
            a = dict(a); a['primaVolta'] = oggi; a['fonti'] = [fonte]; A['atti'].append(a); idx[k] = a; nuovi += 1
    A['atti'].sort(key=lambda a: a.get('data_iso') or a.get('data') or '', reverse=True)
    A['n_atti'] = len(A['atti']); A['ultimoAtto'] = (A['atti'][0].get('data_iso') or A['atti'][0].get('data')) if A['atti'] else ''
    A['aggiornato'] = oggi
    if nuovi: A.setdefault('storia', []).append({'data': oggi, 'fonte': fonte, 'nuovi': nuovi})
    tmp = os.path.join(DIR, ipa + '.json.tmp'); json.dump(A, open(tmp, 'w'), ensure_ascii=False, indent=1); os.replace(tmp, os.path.join(DIR, ipa + '.json'))
    return nuovi
