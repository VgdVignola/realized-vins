"""VinS Realized · registro delle DATE di estrazione per Comune e per fonte (21/11/2026).
Per ogni Comune e fonte: «dato al» (fino a quando arriva il dato) e «letto il» (quando è stato estratto).
Le date di base si ricavano dai file (siti, pagamenti, rubrica, energia); dati/date-estrazione.json conserva quelle scritte esplicitamente
dall'aggiornamento di un singolo Comune (che quindi ha date più recenti degli altri) o dall'aggiornamento mensile.
Uso da codice: leggi() → {ipa: {fonte: {'datoAl', 'lettoIl'}}} · imposta([ipa…], fonte, dato_al, letto_il)."""
import json, os, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati') + '/'
FONTI = [('ipa', 'Indice PA (ente e uffici)'), ('ammcom', 'Ministero dell’Interno (amministratori)'), ('istat', 'ISTAT (abitanti)'), ('siope', 'SIOPE (spesa energia)'), ('anac', 'ANAC (CIG e SmartCIG)'),
          ('qualifica', 'ANAC (qualificazione)'), ('opencup', 'OpenCUP (progetti)'), ('opere', 'Opere (OpenCUP + ANAC lavori)'), ('speseSiope', 'SIOPE (spesa per natura)'), ('sito', 'Sito del Comune'), ('pagamenti', 'Pagamenti (trasparenza)'), ('punteggio', 'Punteggio «buon Comune»'),
         ('albo', 'Albo pretorio (atti energia)'), ('durate', 'Determine (durata dei contratti)'), ('gare', 'Gare sui siti del Comune'), ('consip', 'Verifica Consip'), ('totale', 'Aggiornamento totale del Comune')]   # v1.96.0
def _j(n, d=None):
    try: return json.load(open(D + n))
    except ValueError: return __import__('archivio_sicuro').rovinato(D + n, d)
    except Exception: return d
def leggi():
    R = (_j('rubrica-comuni.json', {'comuni': []}))['comuni']; RJ = _j('rubrica-comuni.json', {}); E = _j('energia-comuni.json', {}); QJ = _j('anac-qualificazione.json', {}); OJ = _j('opencup-comuni.json', {})
    esp = _j('date-estrazione.json', {}); OPJ = _j('opere-comuni.json', {}) or {}; SNJ = _j('spese-siope-comuni.json', {}) or {}
    out = {}
    for c in R:
        i = c['ipa']; f = c.get('fonti') or []
        letto = lambda k: next((x.get('letto') for x in f if k in x.get('nome', '')), '') or ''
        try: S = _j(f'rubrica-siti/{i}.json', {}) or {}
        except Exception: S = {}
        TP = _j(f'rubrica-pagamenti/{i}.json', {}) or {}
        base = {'ipa': {'datoAl': c.get('aggiornatoIPA') or '', 'lettoIl': letto('Indice PA')},
                'ammcom': {'datoAl': (RJ.get('aggiornamenti') or {}).get('ammcom') or '', 'lettoIl': letto('Ministero')},
                'istat': {'datoAl': '2025-01-01', 'lettoIl': letto('ISTAT')},
                'siope': {'datoAl': E.get('siopeFinoA') or '', 'lettoIl': (E.get('creato') or '')[:10]},
                'anac': {'datoAl': '2025-12', 'lettoIl': (E.get('creato') or '')[:10]},
                'qualifica': {'datoAl': QJ.get('letto') or '', 'lettoIl': QJ.get('letto') or ''},
                'opencup': {'datoAl': OJ.get('letto') or '', 'lettoIl': OJ.get('letto') or ''},
                'opere': {'datoAl': OPJ.get('letto') or '', 'lettoIl': OPJ.get('letto') or ''},
                'speseSiope': {'datoAl': E.get('siopeFinoA') or '', 'lettoIl': SNJ.get('letto') or ''},
                'sito': {'datoAl': (S.get('letto') or '')[:10], 'lettoIl': (S.get('letto') or '')[:10]},
                'pagamenti': {'datoAl': (TP.get('letto') or '')[:10], 'lettoIl': (TP.get('letto') or '')[:10]},
                'punteggio': {'datoAl': (c.get('buonComune') or {}).get('calcolato') or '', 'lettoIl': (c.get('buonComune') or {}).get('calcolato') or ''}}
        for k, v in (esp.get(i) or {}).items():
            if v.get('lettoIl', '') >= (base.get(k, {}).get('lettoIl') or ''): base[k] = {'datoAl': v.get('datoAl') or base.get(k, {}).get('datoAl', ''), 'lettoIl': v['lettoIl']}
        out[i] = base
    return out
import threading; _LK = threading.Lock()
def imposta(ipas, fonte, dato_al=None, letto_il=None):      # dato_al=None: resta quello ricavato dai file
  with _LK:
    esp = _j('date-estrazione.json', {}); l = letto_il or datetime.date.today().isoformat()
    for i in ipas: esp.setdefault(i, {})[fonte] = {'datoAl': dato_al, 'lettoIl': l}
    json.dump(esp, open(D + 'date-estrazione.json', 'w'), ensure_ascii=False)
def esplicite():
    """solo le date scritte esplicitamente (aggiornamenti mirati e mensili): {ipa: {fonte: {datoAl, lettoIl}}}"""
    return _j('date-estrazione.json', {}) or {}
if __name__ == '__main__':
    import sys
    if len(sys.argv) > 3 and sys.argv[1] == 'tutti':       # python3 registro_date.py tutti <fonte> <dato_al>
        imposta([c['ipa'] for c in _j('rubrica-comuni.json')['comuni']], sys.argv[2], sys.argv[3]); print('ok')
    else: print(len(leggi()), 'Comuni nel registro')
