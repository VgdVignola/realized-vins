"""Recupero mirato dei comuni saltati/errori (WordPress, HyperSIC e retry piattaforme supportate) con monitor live."""
import datetime
import json
import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait

socket.setdefaulttimeout(10)

import estrai_atti_energia as E
import estrazione_regioni as ER
import report_saltati as RS

TARGET_CAUSE = {
    'PIATTAFORMA_SUPP_MA_FALLITA',
    'NESSUN_ADATTATORE:wordpress',
    'NESSUN_ADATTATORE:hypersic',
}


def main():
    with open(ER.PID_PATH, 'w') as f:
        f.write(str(os.getpid()))

    tutti = {c['ipa']: c for c in json.load(open(os.path.join(ER.DATI, 'albo-piattaforme.json')))}
    det = json.load(open(os.path.join(ER.OUT, '_saltati_dettaglio.json')))
    da_fare = [tutti[s['ipa']] for s in det['comuni'] if s['causa'] != 'NON_PUBBLICATO_NO_URL' and s['ipa'] in tutti]

    stato = json.load(open(ER.STATO_PATH)) if os.path.exists(ER.STATO_PATH) else ER.calcola_stato_iniziale(list(tutti.values()))
    stato['attivo'] = True
    stato['regione_corrente'] = f'Recupero Saltati ({len(da_fare)} comuni)'
    stato['recupero_saltati'] = {'totali': len(da_fare), 'elaborati': 0, 'recuperati': 0, 'errori': 0, 'pct': 0.0}
    ER._salva_stato(stato)

    t_start = time.time()
    fatti_sessione = 0
    recuperati_ok = 0
    errori_ancora = 0
    idx = 0
    in_volo = {}

    try:
        with ThreadPoolExecutor(max_workers=100) as ex:
            while idx < len(da_fare) or in_volo:
                ctrl = ER._leggi_ctrl()
                stato['velocita'] = ctrl['velocita']
                stato['pausa'] = bool(ctrl.get('pausa'))
                if ctrl.get('stop'):
                    for fut in in_volo:
                        fut.cancel()
                    break
                if stato['pausa']:
                    ER._salva_stato(stato)
                    time.sleep(0.8)
                    continue

                max_w = ctrl['velocita']
                while idx < len(da_fare) and len(in_volo) < max_w:
                    c = da_fare[idx]
                    idx += 1
                    in_volo[ex.submit(E.estrai, c)] = c

                if not in_volo:
                    break

                done, _ = wait(in_volo.keys(), timeout=1.0, return_when=FIRST_COMPLETED)
                for fut in done:
                    c = in_volo.pop(fut)
                    fatti_sessione += 1
                    stato['ultimo_comune'] = f"{c['nome']} ({c['provincia']}) [{fatti_sessione}/{len(da_fare)}]"
                    try:
                        ris = fut.result()
                        if ris is not None:
                            recuperati_ok += 1
                        else:
                            errori_ancora += 1
                    except Exception:
                        errori_ancora += 1

                tot_r = max(len(da_fare), 1)
                stato['recupero_saltati'] = {
                    'totali': len(da_fare),
                    'elaborati': fatti_sessione,
                    'recuperati': recuperati_ok,
                    'errori': errori_ancora,
                    'pct': round((fatti_sessione / tot_r) * 100, 1),
                }
                elapsed_min = max((time.time() - t_start) / 60.0, 0.01)
                stato['comuni_min'] = round(fatti_sessione / elapsed_min, 1)
                stato['aggiornato'] = datetime.datetime.now().isoformat(timespec='seconds')
                ER._salva_stato(stato)
    finally:
        stato['attivo'] = False
        stato['pausa'] = False
        stato['regione_corrente'] = None
        ER._salva_stato(stato)
        if os.path.exists(ER.PID_PATH):
            try:
                os.remove(ER.PID_PATH)
            except OSError:
                pass
        RS.main()


if __name__ == '__main__':
    main()
