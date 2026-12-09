"""Orchestratore multi-regione per estrai_atti_energia.py con velocità dinamica 1x-20x e pausa/riprendi."""
import datetime
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait

import estrai_atti_energia as E

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'atti-energia')
os.makedirs(OUT, exist_ok=True)

STATO_PATH = os.path.join(OUT, '_stato_estrazione.json')
CTRL_PATH = os.path.join(OUT, '_controllo_estrazione.json')
PID_PATH = os.path.join(OUT, '_estrazione.pid')
ARCH_PATH = os.path.join(OUT, '_archiviati_icloud.json')


def _leggi_archiviati():
    if not os.path.exists(ARCH_PATH):
        return set()
    try:
        return set(json.load(open(ARCH_PATH)))
    except Exception:
        return set()


def _archivia_regione_icloud(reg):
    """Copia su iCloud i dati della regione completata e libera spazio locale."""
    try:
        import archivia_atti_energia as ARCH
        provs = tuple(reg['province'])
        ARCH.main(provs)
        arch = _leggi_archiviati()
        tutti = json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))
        for c in tutti:
            if c.get('provincia') in provs:
                p = os.path.join(OUT, c['ipa'] + '.json')
                if os.path.exists(p):
                    arch.add(c['ipa'])
                    os.remove(p)
        with open(ARCH_PATH, 'w') as f:
            json.dump(sorted(arch), f)
    except Exception:
        pass

REGIONI = [
    ('campania', 'Campania', ('NA', 'SA', 'CE', 'AV', 'BN')),
    ('basilicata', 'Basilicata', ('PZ', 'MT')),
    ('puglia', 'Puglia', ('BA', 'BAT', 'BT', 'BR', 'FG', 'LE', 'TA')),
    ('calabria', 'Calabria', ('CZ', 'CS', 'KR', 'RC', 'VV')),
    ('sicilia', 'Sicilia', ('AG', 'CL', 'CT', 'EN', 'ME', 'PA', 'RG', 'SR', 'TP')),
    ('lazio', 'Lazio', ('FR', 'LT', 'RI', 'RM', 'VT')),
    ('molise', 'Molise', ('CB', 'IS')),
    ('umbria', 'Umbria', ('PG', 'TR')),
    ('marche', 'Marche', ('AN', 'AP', 'FM', 'MC', 'PU')),
    ('toscana', 'Toscana', ('AR', 'FI', 'GR', 'LI', 'LU', 'MS', 'PI', 'PT', 'PO', 'SI')),
    ('emiliaromagna', 'Emilia-Romagna', ('BO', 'FC', 'FE', 'MO', 'PC', 'PR', 'RA', 'RE', 'RN')),
    ('liguria', 'Liguria', ('GE', 'IM', 'SP', 'SV')),
    ('veneto', 'Veneto', ('BL', 'PD', 'RO', 'TV', 'VE', 'VI', 'VR')),
    ('valledaosta', "Valle d'Aosta", ('AO',)),
    ('sardegna', 'Sardegna', ('CA', 'NU', 'OR', 'SS', 'SU')),
    ('piemonte', 'Piemonte', ('AL', 'AT', 'BI', 'CN', 'NO', 'TO', 'VB', 'VC')),
    ('lombardia', 'Lombardia', ('BG', 'BS', 'CO', 'CR', 'LC', 'LO', 'MB', 'MI', 'MN', 'PV', 'SO', 'VA')),
    ('friuli', 'Friuli-Venezia Giulia', ('GO', 'PN', 'TS', 'UD')),
    ('abruzzo', 'Abruzzo', ('AQ', 'CH', 'PE', 'TE')),
    ('trentino', 'Trentino-Alto Adige', ('BZ', 'TN')),
]


def _leggi_ctrl():
    default = {'pausa': False, 'velocita': 50, 'stop': False}
    if not os.path.exists(CTRL_PATH):
        return default
    try:
        d = json.load(open(CTRL_PATH))
        default.update(d)
        default['velocita'] = max(1, min(100, int(default.get('velocita', 50))))
        return default
    except Exception:
        return default


def _salva_stato(stato):
    tmp = f'{STATO_PATH}.{os.getpid()}.tmp'
    with open(tmp, 'w') as f:
        json.dump(stato, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATO_PATH)


def calcola_stato_iniziale(tutti_comuni):
    fatti = {f[:-5] for f in os.listdir(OUT) if f.endswith('.json') and not f.startswith('_')} | _leggi_archiviati()
    stato_prec = {}
    if os.path.exists(STATO_PATH):
        try:
            stato_prec = json.load(open(STATO_PATH))
        except Exception:
            stato_prec = {}

    regioni_stato = []
    for rid, nome, provs in REGIONI:
        comuni_reg = [c for c in tutti_comuni if c.get('provincia') in provs]
        tot = len(comuni_reg)
        gia_fatti = sum(1 for c in comuni_reg if c['ipa'] in fatti)
        prev_r = next((r for r in stato_prec.get('regioni', []) if r['id'] == rid), {})
        regioni_stato.append({
            'id': rid,
            'nome': nome,
            'province': list(provs),
            'totali': tot,
            'completati': gia_fatti,
            'atti': prev_r.get('atti', 0),
            'saltati': prev_r.get('saltati', 0),
            'errori': prev_r.get('errori', 0),
            'stato': 'completata' if (tot > 0 and gia_fatti >= tot) else 'in_coda',
        })
    return {
        'attivo': True,
        'pausa': False,
        'velocita': _leggi_ctrl()['velocita'],
        'regione_corrente': None,
        'ultimo_comune': '',
        'comuni_min': 0.0,
        'aggiornato': datetime.datetime.now().isoformat(timespec='seconds'),
        'regioni': regioni_stato,
    }


def main():
    with open(PID_PATH, 'w') as f:
        f.write(str(os.getpid()))

    tutti_comuni = json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))
    stato = calcola_stato_iniziale(tutti_comuni)
    _salva_stato(stato)

    t_start = time.time()
    fatti_sessione = 0

    try:
        with ThreadPoolExecutor(max_workers=100) as ex:
            for reg in stato['regioni']:
                ctrl = _leggi_ctrl()
                if ctrl.get('stop'):
                    break

                provs = set(reg['province'])
                comuni_reg = [c for c in tutti_comuni if c.get('provincia') in provs]
                fatti = {f[:-5] for f in os.listdir(OUT) if f.endswith('.json') and not f.startswith('_')} | _leggi_archiviati()
                da_fare = [c for c in comuni_reg if c['ipa'] not in fatti]

                if not da_fare:
                    reg['stato'] = 'completata'
                    reg['completati'] = len(comuni_reg)
                    _salva_stato(stato)
                    continue

                reg['stato'] = 'in_corso'
                stato['regione_corrente'] = reg['nome']
                _salva_stato(stato)

                idx = 0
                in_volo = {}

                while idx < len(da_fare) or in_volo:
                    ctrl = _leggi_ctrl()
                    stato['velocita'] = ctrl['velocita']
                    stato['pausa'] = bool(ctrl.get('pausa'))

                    if ctrl.get('stop'):
                        for fut in in_volo:
                            fut.cancel()
                        break

                    if stato['pausa']:
                        reg['stato'] = 'in_pausa'
                        _salva_stato(stato)
                        time.sleep(0.8)
                        continue

                    reg['stato'] = 'in_corso'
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
                        reg['completati'] += 1
                        stato['ultimo_comune'] = f"{c['nome']} ({c['provincia']})"
                        try:
                            ris = fut.result()
                            if ris is None:
                                reg['saltati'] += 1
                            else:
                                reg['atti'] += ris.get('n_atti', 0)
                        except Exception:
                            reg['errori'] += 1

                    elapsed_min = max((time.time() - t_start) / 60.0, 0.01)
                    stato['comuni_min'] = round(fatti_sessione / elapsed_min, 1)
                    stato['aggiornato'] = datetime.datetime.now().isoformat(timespec='seconds')
                    _salva_stato(stato)

                if not _leggi_ctrl().get('stop'):
                    reg['stato'] = 'completata'
                    _salva_stato(stato)
                    _archivia_regione_icloud(reg)
    finally:
        stato['attivo'] = False
        stato['pausa'] = False
        stato['regione_corrente'] = None
        stato['aggiornato'] = datetime.datetime.now().isoformat(timespec='seconds')
        _salva_stato(stato)
        if os.path.exists(PID_PATH):
            try:
                os.remove(PID_PATH)
            except OSError:
                pass


if __name__ == '__main__':
    main()
