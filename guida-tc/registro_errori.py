"""VinS Realized · Registro degli errori da riaffrontare e lista «Da fare» (nessun modello di linguaggio).
dati/errori.json: [{id, quando, fonte, oggetto, messaggio, comando, stato: aperto|risolto|riprovato, tentativi}]
dati/da-fare.json: [{id, testo, creato, fatto}]
Uso da script: python3 registro_errori.py segna <fonte> <oggetto> <messaggio> [comando]"""
import json, os, sys, time, uuid, subprocess, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); FE = os.path.join(D, 'errori.json'); FD = os.path.join(D, 'da-fare.json')
ora = lambda: datetime.datetime.now().isoformat(timespec='minutes')
def _l(f):
    try: return json.load(open(f))
    except Exception: return []
def _s(f, x): json.dump(x, open(f, 'w'), ensure_ascii=False, indent=1)
def segna(fonte, oggetto, messaggio, comando=''):
    E = _l(FE)
    for x in E:   # stesso errore ancora aperto: aggiorno invece di duplicare
        if x['stato'] != 'risolto' and x['fonte'] == fonte and x['oggetto'] == oggetto:
            x.update(quando=ora(), messaggio=messaggio[:500], comando=comando or x.get('comando', '')); _s(FE, E); return x
    x = {'id': uuid.uuid4().hex[:8], 'quando': ora(), 'fonte': fonte, 'oggetto': oggetto, 'messaggio': messaggio[:500], 'comando': comando, 'stato': 'aperto', 'tentativi': 0}
    E.append(x); _s(FE, E); return x
def elenco(): return {'errori': _l(FE), 'daFare': _l(FD)}
def risolto(i):
    E = _l(FE)
    for x in E:
        if x['id'] == i: x['stato'] = 'risolto'; x['risoltoIl'] = ora()
    _s(FE, E); return {'ok': True}
def riprova(i):
    E = _l(FE); x = next((y for y in E if y['id'] == i), None)
    if not x or not x.get('comando'): return {'errore': 'Nessun comando per riprovare: va affrontato a mano o con uno strumento più potente.'}
    r = subprocess.run(x['comando'], shell=True, cwd=QUI, capture_output=True, text=True, timeout=3600)
    x['tentativi'] = x.get('tentativi', 0) + 1; x['ultimoTentativo'] = ora()
    x['stato'] = 'risolto' if r.returncode == 0 else 'aperto'; x['esito'] = (r.stdout + r.stderr)[-400:]
    _s(FE, E); return {'ok': r.returncode == 0, 'esito': x['esito']}
def da_fare_aggiungi(testo):
    L = _l(FD); x = {'id': uuid.uuid4().hex[:8], 'testo': testo.strip()[:300], 'creato': ora(), 'fatto': False}; L.append(x); _s(FD, L); return x
def da_fare_segna(i, fatto=True):
    L = _l(FD)
    for x in L:
        if x['id'] == i: x['fatto'] = bool(fatto); x['fattoIl'] = ora() if fatto else ''
    _s(FD, L); return {'ok': True}
if __name__ == '__main__' and len(sys.argv) > 4 and sys.argv[1] == 'segna':
    print(segna(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else ''))
