"""VinS Realized · Giro della libreria atti su più province (v2.14.0).
Per ogni provincia, in ordine:
  1. schede (senza rete): libreria_atti.py schede PROV 2025 -> libreria-atti/PROV/<Comune>/<anno>.jsonl + indice.csv
  2. PDF (solo albi Halley): libreria_scarica_pdf.py PROV, che riprende dai Comuni non ancora completati.
Le province si leggono da dati/libreria-province.json ({"province": ["NA", ...]}); se manca (v2.14.1) si usano
TUTTE le province d'Italia presenti in dati/albo-piattaforme.json: prima Campania, Molise, Basilicata, Puglia e Calabria, poi le altre. Si aggiunge, non si sostituisce. Un solo giro alla volta (lucchetto).
Registro con i tempi in dati/libreria-giro.log.
Uso: python3 libreria_giro.py [schede|pdf|tutto=tutto] [PROV ...]"""
import os, sys, json, time, fcntl, subprocess, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
LOG = os.path.join(DATI, 'libreria-giro.log'); CONF = os.path.join(DATI, 'libreria-province.json')
REGIONI = {'Campania': ['NA', 'AV', 'BN', 'CE', 'SA'], 'Molise': ['CB', 'IS'], 'Basilicata': ['PZ', 'MT'],
           'Puglia': ['BA', 'BT', 'BR', 'FG', 'LE', 'TA'], 'Calabria': ['CS', 'CZ', 'KR', 'RC', 'VV']}
PREDEFINITE = [p for r in REGIONI.values() for p in r]


def scrivi(t):
    riga = f"{datetime.datetime.now().isoformat(timespec='seconds')} {t}"
    print(riga, flush=True)
    os.makedirs(DATI, exist_ok=True)
    with open(LOG, 'a') as f: f.write(riga + '\n')


def conf():
    try: return json.load(open(CONF))
    except Exception: return {}


def province():
    p = conf().get('province') or []
    if p: return [x.upper() for x in p]
    try: tutte = sorted({(c.get('provincia') or '').upper() for c in json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))} - {''})
    except Exception: tutte = []
    return PREDEFINITE + [x for x in tutte if x not in PREDEFINITE]   # v2.14.1: tutta Italia, il Sud già avviato per primo


def durata(s):
    s = int(s); return f'{s // 3600}h {s % 3600 // 60}m {s % 60}s' if s >= 3600 else f'{s // 60}m {s % 60}s'


def passo(nome, cmd):
    t = time.time(); r = subprocess.run([sys.executable] + cmd, cwd=QUI, capture_output=True, text=True)
    ultima = ((r.stdout or '').strip().splitlines() or [''])[-1][:200]
    scrivi(f'  {nome}: rc={r.returncode} in {durata(time.time() - t)} · {ultima}')
    if r.returncode != 0: scrivi('  errore: ' + (r.stderr or '').strip()[-300:].replace('\n', ' | '))
    return r.returncode


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('schede', 'pdf', 'tutto') else 'tutto'
    # v2.14.2: i siti Halley chiudono la connessione (Connection reset) al nostro scarico: finché non c'è un metodo
    # lento e dichiarato, il giro automatico fa solo le schede. Per riattivare i PDF: "pdf": true in libreria-province.json
    if modo == 'tutto' and not conf().get('pdf', False): modo = 'schede'
    scelte = [a.upper() for a in sys.argv[1:] if a not in ('schede', 'pdf', 'tutto')] or province()
    lk = open(os.path.join(DATI, '.libreria-giro.lock'), 'w')
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print('giro della libreria già in corso: esco', flush=True); return 0
    t0 = time.time(); errori = 0
    scrivi(f'INIZIO giro libreria ({modo}) · {len(scelte)} province: {" ".join(scelte)}')
    if modo in ('schede', 'tutto'):   # prima tutte le schede: veloci e senza rete, così la libreria è subito completa
        for i, p in enumerate(scelte, 1):
            scrivi(f'schede {p} ({i}/{len(scelte)})'); errori += passo('schede', ['libreria_atti.py', 'schede', p, '2025']) != 0
        scrivi(f'schede finite in {durata(time.time() - t0)}')
    if modo in ('pdf', 'tutto'):
        for i, p in enumerate(scelte, 1):
            tp = time.time(); scrivi(f'PDF {p} ({i}/{len(scelte)})')
            errori += passo('PDF', ['libreria_scarica_pdf.py', p, '2025']) != 0
            fatte = time.time() - t0; scrivi(f'  ritmo: {durata(time.time() - tp)} per {p}; stima per le {len(scelte) - i} rimaste: {durata(fatte / i * (len(scelte) - i))}')
    scrivi(f'FINE giro libreria in {durata(time.time() - t0)} · {"con " + str(errori) + " errori" if errori else "senza errori"}')
    return 1 if errori else 0


if __name__ == '__main__':
    sys.exit(main())
