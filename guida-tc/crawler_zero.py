"""Crawler 1° livello + Amministrazione Trasparente con monitoraggio live %, velocità 1x-100x e pausa/riprendi."""
import datetime
import json
import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait

import estrai_atti_energia as E
import estrazione_regioni as ER
import archivia_atti_energia as ARCH

socket.setdefaulttimeout(8)


def main():
    with open(ER.PID_PATH, 'w') as f:
        f.write(str(os.getpid()))

    tutti = json.load(open(os.path.join(ER.DATI, 'albo-piattaforme.json')))
    # Target: tutti i comuni con piattaforma non nativa (nessuna/generico/wordpress/hypersic/ecc.)
    da_fare = [c for c in tutti if (c.get('piattaforma') or '').lower() not in ('halley', 'veneres', 'tinnvision', 'openweb', 'jcitygov', 'smartpa') and (c.get('sito') or c.get('links'))]

    stato = json.load(open(ER.STATO_PATH)) if os.path.exists(ER.STATO_PATH) else ER.calcola_stato_iniziale(tutti)
    stato['attivo'] = True
    stato['regione_corrente'] = f'Crawler + Trasparenza ({len(da_fare)} comuni)'
    stato['recupero_saltati'] = {'totali': len(da_fare), 'elaborati': 0, 'recuperati': 0, 'errori': 0, 'pct': 0.0}
    ER._salva_stato(stato)

    t_start = time.time()
    fatti = 0
    ok = 0
    err = 0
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
                    fatti += 1
                    stato['ultimo_comune'] = f"{c['nome']} ({c['provincia']}) [{fatti}/{len(da_fare)}]"
                    try:
                        ris = fut.result()
                        if ris is not None and ris.get('n_atti', 0) > 0:
                            ok += 1
                        elif ris is None:
                            err += 1
                    except Exception:
                        err += 1

                tot_r = max(len(da_fare), 1)
                stato['recupero_saltati'] = {
                    'totali': len(da_fare),
                    'elaborati': fatti,
                    'recuperati': ok,
                    'errori': err,
                    'pct': round((fatti / tot_r) * 100, 1),
                }
                elapsed_min = max((time.time() - t_start) / 60.0, 0.01)
                stato['comuni_min'] = round(fatti / elapsed_min, 1)
                stato['aggiornato'] = datetime.datetime.now().isoformat(timespec='seconds')
                ER._salva_stato(stato)
    finally:
        ARCH.main()
        for c in da_fare:
            p = os.path.join(ER.OUT, c['ipa'] + '.json')
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
        stato['attivo'] = False
        stato['pausa'] = False
        stato['regione_corrente'] = None
        ER._salva_stato(stato)
        if os.path.exists(ER.PID_PATH):
            try:
                os.remove(ER.PID_PATH)
            except OSError:
                pass


if __name__ == '__main__':
    main()
