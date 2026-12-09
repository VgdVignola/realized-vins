"""Aggiornamento mensile unificato di tutte le fonti (Albi Pretori, Open Data FVG, SIOPE+ energia.sqlite) con archiviazione su iCloud."""
import datetime
import json
import os
import subprocess
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(QUI, 'dati', 'atti-energia')
LOG_PATH = os.path.join(OUT, '_aggiornamento_mensile.log')


def esegui_step(nome, cmd):
    print(f'[{datetime.datetime.now().isoformat(timespec="seconds")}] Avvio: {nome}', flush=True)
    res = subprocess.run(cmd, cwd=QUI)
    print(f'[{datetime.datetime.now().isoformat(timespec="seconds")}] Fine {nome} (exit={res.returncode})', flush=True)
    return res.returncode


def main():
    os.makedirs(OUT, exist_ok=True)
    # 1. Estrazione regioni (albi pretori + trasparenza) con archiviazione iCloud
    esegui_step('Estrazione 20 Regioni', [sys.executable, 'estrazione_regioni.py'])
    # 2. Open Data FVG
    esegui_step('Open Data FVG', [sys.executable, 'fvg_opendata.py'])
    # 3. SIOPE+ / energia.sqlite
    esegui_step('SIOPE+ energia.sqlite', [sys.executable, 'popola_da_sqlite.py'])
    # 4. Fonti Pubbliche Nazionali (IndicePA, ANAC, OpenBDAP, ARERA/GME, GSE)
    esegui_step('Fonti Pubbliche Nazionali', [sys.executable, 'estrai_fonti_pubbliche.py'])
    esegui_step('Applica Fonti a 7892 Comuni', [sys.executable, 'applica_fonti_comuni.py'])
    # 5. Report finale
    esegui_step('Report Saltati', [sys.executable, 'report_saltati.py'])

    st_p = os.path.join(OUT, '_stato_estrazione.json')
    if os.path.exists(st_p):
        st = json.load(open(st_p))
        st['ultimo_ciclo_mensile'] = datetime.date.today().isoformat()
        st['a_mese'] = datetime.date.today().strftime('%m/%Y')
        json.dump(st, open(st_p, 'w'), ensure_ascii=False, indent=1)
    print('Ciclo mensile completato con successo!', flush=True)


if __name__ == '__main__':
    main()
