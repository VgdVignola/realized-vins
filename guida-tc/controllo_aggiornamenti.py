"""VinS Realized · Controllo degli aggiornamenti dalla barra: chi sta lavorando, pausa/ripresa, velocità (x1–x5). Nessun modello di linguaggio."""
import os, json, signal, subprocess
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
PAUSA = os.path.join(D, '.aggiornamenti-pausa'); VEL = os.path.join(D, 'aggiornamenti-velocita.json')
SCRIPT = ['rotazione.py', 'aggiorna_notte.sh', 'verifica_acquisto.py', 'archivio_comuni.py', 'trasparenza_pagamenti.py', 'scarica_fonti.sh', 'scarica_anac_regione.py',
          'cig_madri.py', 'analisi_energia.py', 'studio_provincia.py', 'aggiorna_pun.py', 'dividi_anac_regioni.py', 'anac_storico_deleghe.py', 'sposta.sh', 'geocodifica_comuni.py']
def processi():
    out = subprocess.run(['ps', '-axo', 'pid=,stat=,command='], capture_output=True, text=True).stdout.splitlines(); L = []
    for r in out:
        p = r.split(None, 2)
        if len(p) < 3: continue
        for s in SCRIPT:
            if s in p[2] and 'grep' not in p[2]: L.append({'pid': int(p[0]), 'fermo': p[1].startswith('T'), 'script': s, 'dettaglio': p[2][-120:]}); break
    return L
def stato():
    try: v = json.load(open(VEL)).get('x', 1)
    except Exception: v = 1
    P = processi()
    return {'attivi': len(P), 'inPausa': os.path.exists(PAUSA), 'velocita': v, 'processi': P}
def pausa():
    open(PAUSA, 'w').write('pausa')
    for p in processi():
        try: os.kill(p['pid'], signal.SIGSTOP)
        except Exception: pass
    return stato()
def riprendi():
    if os.path.exists(PAUSA): os.remove(PAUSA)
    for p in processi():
        try: os.kill(p['pid'], signal.SIGCONT)
        except Exception: pass
    return stato()
def velocita(x):
    x = max(1, min(100, int(x))); json.dump({'x': x}, open(VEL, 'w')); return stato()
