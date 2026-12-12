"""VinS Realized · Aggiornamento continuo A ROTAZIONE (mensile), Campania per prima e poi le altre regioni. Nessun modello di linguaggio.
Ogni mese si riparte da capo; a ogni avvio (notte o accensione del Mac) si eseguono le voci in coda finché c'è tempo (ROTAZIONE_ORE, default 3).
Voci per regione: verifica Consip/salvaguardia → cartelle dei Comuni (archivio) → pagamenti in trasparenza.
Gli errori vanno nel registro (registro_errori.py) con il comando per riprovare. Stato in dati/rotazione.json (barra in alto a destra)."""
import json, os, sys, time, datetime, subprocess
import registro_errori as RE
QUI = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(QUI, 'dati', 'rotazione.json')
C = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized'))
ORDINE = [('campania', 'Campania'), ('basilicata', 'Basilicata'), ('molise', 'Molise'), ('calabria', 'Calabria'), ('puglia', 'Puglia'), ('lazio', 'Lazio'), ('abruzzo', 'Abruzzo'),
          ('sicilia', 'Sicilia'), ('sardegna', 'Sardegna'), ('umbria', 'Umbria'), ('marche', 'Marche'), ('toscana', 'Toscana'), ('emilia', 'Emilia-Romagna'), ('liguria', 'Liguria'),
          ('piemonte', 'Piemonte'), ('valledaosta', 'Valle d’Aosta'), ('lombardia', 'Lombardia'), ('trentino', 'Trentino-Alto Adige'), ('veneto', 'Veneto'), ('friuli', 'Friuli-Venezia Giulia')]
VOCI = [('verifica', 'Verifica Consip/salvaguardia', lambda k, n: f'REGIONE={k} python3 verifica_acquisto.py "{C}"'),
        ('archivio', 'Cartelle dei Comuni', lambda k, n: f'REGIONE={k} python3 archivio_comuni.py --senza-pdf'),
        ('pagamenti', 'Pagamenti in trasparenza', lambda k, n: f'python3 trasparenza_pagamenti.py --regione "{n}" "{C}"'),
        ('atti', 'Atti albo + storico mensile (aggiunge, non sostituisce)', lambda k, n: f'python3 aggiorna_comuni.py --regione "{n}"')]
LOCK = os.path.join(QUI, 'dati', '.rotazione.lock')
try:
    _p = int(open(LOCK).read()); os.kill(_p, 0); print('rotazione già in corso', _p); sys.exit(0)
except (FileNotFoundError, ValueError, ProcessLookupError, PermissionError): pass
open(LOCK, 'w').write(str(os.getpid()))
import atexit; atexit.register(lambda: os.path.exists(LOCK) and os.remove(LOCK))
MESE = datetime.date.today().strftime('%Y-%m')
try: S = json.load(open(F))
except Exception: S = {}
if S.get('mese') != MESE:
    S = {'mese': MESE, 'coda': [{'regione': n, 'chiave': k, 'voce': v, 'nome': t, 'stato': 'da fare'} for k, n in ORDINE for v, t, _ in VOCI]}
def salva(): json.dump(S, open(F, 'w'), ensure_ascii=False, indent=1)
fine = time.time() + float(os.environ.get('ROTAZIONE_ORE', '3')) * 3600
PAUSA = os.path.join(QUI, 'dati', '.aggiornamenti-pausa')
FVEL = os.path.join(QUI, 'dati', 'aggiornamenti-velocita.json')
def vel():   # letta di continuo: la velocità scelta a mano nella barra vale SUBITO, mai cambiata da orari
    try: return max(1, min(100, int(json.load(open(FVEL)).get('x', 1))))
    except Exception: return 1
ATTIVI = [0]
import threading
from concurrent.futures import ThreadPoolExecutor
LK = threading.Lock()
def salva_l():
    with LK: salva()
CMD = dict((v, f) for v, _, f in VOCI)
def regione(voci):   # le voci di una regione vanno in ordine; regioni diverse in parallelo (velocità x1–x10)
    for x in voci:
        if x['stato'] == 'fatto': continue
        while True:   # aspetta la pausa e un posto libero secondo la velocità attuale
            while os.path.exists(PAUSA): time.sleep(30)
            with LK:
                if ATTIVI[0] < vel(): ATTIVI[0] += 1; break
            time.sleep(10)
        if time.time() > fine:
            with LK: ATTIVI[0] -= 1
            return
        cmd = CMD[x['voce']](x['chiave'], x['regione'])
        x['stato'] = 'in corso'; x['inizio'] = datetime.datetime.now().isoformat(timespec='minutes'); salva_l()
        try: r = subprocess.run(cmd, shell=True, cwd=QUI, capture_output=True, text=True, timeout=(12 if x['voce'] == 'pagamenti' else 4) * 3600); ok = r.returncode == 0; msg = (r.stdout + r.stderr)[-400:]
        except Exception as e: ok, msg = False, str(e)
        x['stato'] = 'fatto' if ok else 'errore'; x['fine'] = datetime.datetime.now().isoformat(timespec='minutes')
        if not ok: RE.segna('rotazione', f"{x['nome']} · {x['regione']}", msg or 'errore', cmd)
        with LK: ATTIVI[0] -= 1
        S['velocita'] = vel(); salva_l(); print(x['regione'], x['voce'], x['stato'], flush=True)
for x in S['coda']:
    if x['stato'] == 'in corso': x['stato'] = 'da fare'   # ripresa dopo un'interruzione
gruppi = {}
for x in S['coda']: gruppi.setdefault(x['regione'], []).append(x)
with ThreadPoolExecutor(10) as ex: list(ex.map(regione, gruppi.values()))   # l'ordine resta: Campania parte per prima
fatti = sum(1 for x in S['coda'] if x['stato'] == 'fatto'); S['pct'] = round(100 * fatti / len(S['coda'])); salva()
print('rotazione', S['mese'], S['pct'], '%')
