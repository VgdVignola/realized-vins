"""VinS Realized · CIG madre (convenzioni / accordi quadro) dei contratti energia dei Comuni: chi li ha banditi (Consip, centrali regionali, altri).
Legge i cig_accordo_quadro dai file ANAC ridotti per regione, scansiona i file CIG nazionali ANAC (anno_da–anno_a) e tiene solo quelle righe.
Nessun modello di linguaggio. Uscita: dati/cig-madri.json. Uso: python3 cig_madri.py <base-iCloud-Realized> [anno_da] [anno_a]"""
import csv, io, os, sys, glob, json, zipfile, subprocess, datetime
csv.field_size_limit(10**9)
C = sys.argv[1]; A0 = int(sys.argv[2]) if len(sys.argv) > 2 else 2019; A1 = int(sys.argv[3]) if len(sys.argv) > 3 else datetime.date.today().year
QUI = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(QUI, 'dati', 'cig-madri.json'); TMP = os.path.join(QUI, 'dati', '_madri_tmp.zip')
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'; BASE = 'https://dati.anticorruzione.it/opendata/download/dataset/'
def righe(f):
    z = zipfile.ZipFile(f); return csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), 'utf-8', errors='ignore'), delimiter=';')
MADRI = set()
for f in glob.glob(os.path.join(C, 'fonti', 'anac', '*', 'cig_csv_*.zip')):
    for r in righe(f):
        q = (r.get('cig_accordo_quadro') or '').strip().upper()
        if len(q) == 10 and q != '0000000000': MADRI.add(q)
print(len(MADRI), 'CIG madre da cercare', flush=True)
try: R = json.load(open(OUT))
except Exception: R = {'madri': {}, 'letti': []}
for a in range(A0, A1 + 1):
    for m in range(1, 13):
        nome = f'cig_csv_{a}_{m:02d}.zip'
        if nome in R['letti'] or (a == datetime.date.today().year and m > datetime.date.today().month): continue
        ok = subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', '900', f'{BASE}cig-{a}/filesystem/{nome}', '-o', TMP]).returncode == 0 and os.path.getsize(TMP) > 1000
        if not ok: print('non disponibile', nome, flush=True); continue
        n = 0
        try:
            for r in righe(TMP):
                c = (r.get('cig') or '').strip().upper()
                if c in MADRI:
                    R['madri'][c] = {k: r.get(k, '') for k in ('cf_amministrazione_appaltante', 'denominazione_amministrazione_appaltante', 'oggetto_gara', 'oggetto_lotto', 'data_pubblicazione', 'DATA_ULTIMO_PERFEZIONAMENTO', 'DURATA_PREVISTA', 'importo_lotto', 'tipo_scelta_contraente')}; n += 1
            R['letti'].append(nome)
        except Exception as e: print('errore', nome, e, flush=True)
        os.remove(TMP); json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1); print(nome, n, 'madri trovate', flush=True)
print('fatto', len(R['madri']), 'su', len(MADRI))
