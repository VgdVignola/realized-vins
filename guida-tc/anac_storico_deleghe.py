"""VinS Realized · CIG ANAC storici (2019–2022) dei Comuni e acquisti fatti PER CONTO dei Comuni (deleghe a CUC/Unioni, 2019–oggi).
Op. 1–2 della verifica dati insufficienti (25/11/2026). Nessun modello di linguaggio: solo download e filtri.
Tiene le righe dei file CIG nazionali se: (anno ≤ 2022 e cf_amministrazione_appaltante è un Comune) oppure CF_SA_DELEGANTE è un Comune.
SmartCIG 2019–2022: righe dei Comuni. Uscita: <base>/fonti/anac/storico/*.zip (stesso formato dei file regionali).
Uso: python3 anac_storico_deleghe.py <base-iCloud-Realized> [anno_da] [anno_a]"""
import csv, io, os, sys, json, zipfile, subprocess, datetime
csv.field_size_limit(10**9)
C = sys.argv[1]; A0 = int(sys.argv[2]) if len(sys.argv) > 2 else 2019; A1 = int(sys.argv[3]) if len(sys.argv) > 3 else datetime.date.today().year
QUI = os.path.dirname(os.path.abspath(__file__)); OUTD = os.path.join(C, 'fonti', 'anac', 'storico'); os.makedirs(OUTD, exist_ok=True); TMP = os.path.join(OUTD, '_tmp.zip')
CF = {c['cf'] for c in json.load(open(os.path.join(QUI, 'dati', 'rubrica-comuni.json')))['comuni'] if c.get('cf')}
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'; BASE = 'https://dati.anticorruzione.it/opendata/download/dataset/'
print(len(CF), 'Comuni', flush=True)
def riduci(src, dst, filtro):
    zi = zipfile.ZipFile(src); nome = zi.namelist()[0]; n = 0
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo, zo.open(nome, 'w') as fo:
        w = io.TextIOWrapper(fo, 'utf-8', newline=''); rd = csv.reader(io.TextIOWrapper(zi.open(nome), 'utf-8', errors='ignore'), delimiter=';')
        wr = csv.writer(w, delimiter=';', quoting=csv.QUOTE_ALL, lineterminator='\n'); h = next(rd); wr.writerow(h); I = {k: i for i, k in enumerate(h)}
        for r in rd:
            if len(r) == len(h) and filtro(r, I): wr.writerow(r); n += 1
        w.flush()
    return n
oggi = datetime.date.today()
for a in range(A0, A1 + 1):
    for m in range(1, 13):
        if a == oggi.year and m > oggi.month: continue
        for t in ('cig', 'smartcig'):
            if t == 'smartcig' and a > 2022: continue
            nome = f'{t}_csv_{a}_{m:02d}.zip'; dst = os.path.join(OUTD, nome)
            if os.path.exists(dst): continue
            ok = subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', '900', f'{BASE}{t}-{a}/filesystem/{nome}', '-o', TMP]).returncode == 0 and os.path.getsize(TMP) > 1000
            if not ok: print('non disponibile', nome, flush=True); continue
            def f(r, I, a=a):
                cfa = r[I['cf_amministrazione_appaltante']].strip()
                dele = r[I['CF_SA_DELEGANTE']].strip() if 'CF_SA_DELEGANTE' in I else ''
                return (a <= 2022 and cfa in CF) or (dele in CF and dele != cfa)
            try: print(nome, riduci(TMP, dst, f), 'righe', flush=True)
            except Exception as e: print('errore', nome, e, flush=True)
            os.remove(TMP)
print('fatto')
