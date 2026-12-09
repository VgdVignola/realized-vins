"""VinS Realized · Estrae fornitori energia/gas per TUTTI i Comuni della Campania su piattaforma Halley (23/11/2026).
Riusa pipeline_comune() già scritta e verificata in pilota_10_comuni_campania.py sui primi 10 Comuni.
Nessun crediti Claude Code: solo richieste HTTP e regex, in parallelo con un pool di thread.

Uso: python3 estrai_campania_halley.py [--rifai]   (--rifai: rielabora anche i Comuni già fatti)
Scrive dati/pilota-fornitori/<ipa>.json per ciascun Comune (come il pilota) + dati/pilota-fornitori/_riepilogo_campania.json.
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pilota_10_comuni_campania import pipeline_comune, OUTDIR, _dominio_halley_reale

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
CAMPANIA = ('NA', 'SA', 'CE', 'AV', 'BN')


def _province_da_argomenti(argv):
    if '--tutte' in argv:
        return 'TUTTE'
    prov = tuple(a.upper() for a in argv if not a.startswith('--'))
    return prov or CAMPANIA


def _j(n, d):
    """con un paio di nuovi tentativi: il file può dare un errore transitorio appena dopo essere stato scritto
    (visto più volte in questa sessione, probabile lock momentaneo di Spotlight/iCloud)"""
    ultimo_errore = None
    for tentativo in range(3):
        try:
            return json.load(open(os.path.join(DATI, n)))
        except Exception as ex:
            ultimo_errore = ex
            time.sleep(1.5)
    print(f'ATTENZIONE: non riesco a leggere {n} dopo 3 tentativi ({ultimo_errore}), uso un valore vuoto', file=sys.stderr)
    return d


def main(rifai=False, province=CAMPANIA):
    D = _j('albo-piattaforme.json', [])
    tutte = province == 'TUTTE'
    comuni = [r for r in D if (tutte or r['provincia'] in province) and r.get('piattaforma') == 'halley']
    print(f'{len(comuni)} Comuni ({"tutte le province" if tutte else ", ".join(province)}) su piattaforma Halley.')

    gia_fatti = set()
    if not rifai and os.path.isdir(OUTDIR):
        for fn in os.listdir(OUTDIR):
            if fn.endswith('.json') and not fn.startswith('_'):
                try:
                    gia_fatti.add(json.load(open(os.path.join(OUTDIR, fn)))['ipa'])
                except Exception:
                    pass

    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']
    ipa_di = {(c['nome'], c['provincia']): c['ipa'] for c in R}

    da_fare = [r for r in comuni if ipa_di.get((r['nome'], r['provincia'])) not in gia_fatti]
    print(f'{len(gia_fatti)} già fatti, {len(da_fare)} da fare ora.')

    riepilogo = []; t0 = time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {}
        for r in da_fare:
            dominio = _dominio_halley_reale(r)
            if not dominio:
                continue
            futs[ex.submit(pipeline_comune, r['nome'], r['provincia'], dominio)] = r
        fatti = 0
        for f in as_completed(futs):
            r = futs[f]
            try:
                esito = f.result()
                n_forniti = sum(len(v) for v in esito['fornitori'].values())
            except Exception as ex2:
                esito = {'nome': r['nome'], 'provincia': r['provincia'], 'errore': str(ex2)[:150]}
                n_forniti = 0
            riepilogo.append(esito)
            fatti += 1
            if fatti % 10 == 0 or fatti == len(da_fare):
                print(f'{fatti}/{len(da_fare)} ({round(time.time() - t0)}s)... ultimo: {r["nome"]} ({n_forniti} fornitori)')

    json.dump(riepilogo, open(os.path.join(OUTDIR, '_riepilogo_campania.json'), 'w'), ensure_ascii=False, indent=1)
    con_fornitori = sum(1 for r in riepilogo if sum(len(v) for v in r.get('fornitori', {}).values()) > 0)
    print(f'\nFatto. {con_fornitori}/{len(riepilogo)} Comuni con almeno un fornitore trovato in questo giro.')


if __name__ == '__main__':
    main(rifai='--rifai' in sys.argv, province=_province_da_argomenti(sys.argv[1:]))
