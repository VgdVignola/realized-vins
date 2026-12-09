"""VinS Realized · Completa la lettura degli albi dei Comuni ancora senza atti in alcune regioni (08/12/2026).
Usa estrai_atti_energia.estrai() (tutti gli adattatori: Halley, asmenet, jcitygov, openweb, veneres, smartpa, wordpress, hypersic,
generico, amministrazione trasparente). Registra ogni lettura in dati/albo-letture.json e i tempi in dati/completa-regioni.json.
Uso: python3 completa_regioni.py [Regione ...]   (default: Campania Basilicata Molise Calabria Puglia)"""
import os, sys, json, time, datetime, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import estrai_atti_energia as E, archivio_atti, radar_gare as G

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
REG = sys.argv[1:] or ['Campania', 'Basilicata', 'Molise', 'Calabria', 'Puglia']


def ha_atti(ipa):
    try: return bool(json.load(open(os.path.join(archivio_atti.DIR, ipa + '.json'))).get('atti'))
    except Exception: return False


def main():
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    P = json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))
    da_fare = [p for p in P if G.regione(R.get(p.get('ipa'), {})) in REG and not ha_atti(p['ipa'])]
    LET = os.path.join(DATI, 'albo-letture.json')
    try: letture = json.load(open(LET))
    except Exception: letture = {}
    t0 = time.time(); blocco = threading.Lock(); esiti = {}
    print(f'{len(da_fare)} Comuni senza atti in {", ".join(REG)}', flush=True)
    with ThreadPoolExecutor(max_workers=8) as ex:
        fut = {ex.submit(E.estrai, r): r for r in da_fare}
        for i, f in enumerate(as_completed(fut), 1):
            r = fut[f]
            try: e = f.result(); err = ''
            except Exception as x: e = None; err = 'errore: ' + str(x)[:80]
            reg = G.regione(R.get(r['ipa'], {}))
            with blocco:
                letture[r['ipa']] = {'quando': datetime.date.today().isoformat(), 'piattaforma': (e or {}).get('piattaforma') or r.get('piattaforma'),
                                     'n_atti': (e or {}).get('n_atti', 0), 'esito': 'letto' if e else (err or 'nessun adattatore'), 'note': str((e or {}).get('note') or '')[:200]}
                d = esiti.setdefault(reg, {'da_fare': 0, 'con_atti': 0, 'letti_vuoti': 0, 'non_letti': 0})
                d['da_fare'] += 1
                if e and e.get('n_atti'): d['con_atti'] += 1
                elif e: d['letti_vuoti'] += 1
                else: d['non_letti'] += 1
                if i % 10 == 0 or i == len(da_fare):
                    json.dump(letture, open(LET, 'w'), ensure_ascii=False)
                    el = time.time() - t0
                    print(f'{i}/{len(da_fare)} · {round(el / 60, 1)} min · {round(el / i, 1)} s/Comune · stima fine {round(el / i * (len(da_fare) - i) / 60)} min · ultimo {r["nome"]} ({reg}) {(e or {}).get("n_atti", err or "nessun adattatore")}', flush=True)
                    json.dump({'avvio': datetime.datetime.fromtimestamp(t0).isoformat(timespec='minutes'), 'fatti': i, 'totale': len(da_fare),
                               'minuti': round(el / 60, 1), 'per_regione': esiti}, open(os.path.join(DATI, 'completa-regioni.json'), 'w'), ensure_ascii=False, indent=1)
    print('FINE', round((time.time() - t0) / 60, 1), 'min', json.dumps(esiti, ensure_ascii=False), flush=True)


if __name__ == '__main__': main()
