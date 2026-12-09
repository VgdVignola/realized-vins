"""VinS Realized · Divide i file ANAC raccolti insieme (cartella nordisole) in una cartella per regione (piemonte, lombardia, …),
filtrando per codice fiscale dei Comuni. Nessun modello di linguaggio. Uso: python3 dividi_anac_regioni.py <cartella-anac> [cartella-sorgente]"""
import csv, io, os, sys, json, zipfile
csv.field_size_limit(10**9)
A = sys.argv[1]; SRC = sys.argv[2] if len(sys.argv) > 2 else os.path.join(A, 'nordisole'); QUI = os.path.dirname(os.path.abspath(__file__))
KEY = {'Piemonte': 'piemonte', 'Valle d’Aosta': 'valledaosta', 'Lombardia': 'lombardia', 'Trentino-Alto Adige': 'trentino', 'Veneto': 'veneto',
       'Friuli-Venezia Giulia': 'friuli', 'Liguria': 'liguria', 'Sicilia': 'sicilia', 'Sardegna': 'sardegna'}
CF = {c['cf']: KEY[c['regione']] for c in json.load(open(os.path.join(QUI, 'dati', 'rubrica-comuni.json')))['comuni'] if c.get('regione') in KEY}
cig_reg = {}
def dividi(nome, chiave):
    zi = zipfile.ZipFile(os.path.join(SRC, nome)); interno = zi.namelist()[0]
    rd = csv.reader(io.TextIOWrapper(zi.open(interno), 'utf-8', errors='ignore'), delimiter=';'); h = next(rd); I = {k: i for i, k in enumerate(h)}
    out = {}; n = {}
    for r in rd:
        if len(r) != len(h): continue
        reg = chiave(r, I)
        if not reg: continue
        if reg not in out:
            os.makedirs(os.path.join(A, reg), exist_ok=True)
            z = zipfile.ZipFile(os.path.join(A, reg, nome), 'w', zipfile.ZIP_DEFLATED); f = z.open(interno, 'w'); w = io.TextIOWrapper(f, 'utf-8', newline='')
            wr = csv.writer(w, delimiter=';', quoting=csv.QUOTE_ALL, lineterminator='\n'); wr.writerow(h); out[reg] = (z, f, w, wr); n[reg] = 0
        out[reg][3].writerow(r); n[reg] += 1
    for z, f, w, wr in out.values(): w.flush(); w.close(); z.close()
    return n
for nome in sorted(os.listdir(SRC)):
    if not nome.endswith('.zip') or nome.startswith('_') or nome == 'aggiudicatari_csv.zip': continue
    def k(r, I):
        reg = CF.get(r[I['cf_amministrazione_appaltante']].strip())
        if reg: cig_reg[r[I['cig']]] = reg
        return reg
    print(nome, dividi(nome, k), flush=True)
if os.path.exists(os.path.join(SRC, 'aggiudicatari_csv.zip')):
    print('aggiudicatari', dividi('aggiudicatari_csv.zip', lambda r, I: cig_reg.get(r[I['cig']])))
print('fatto')
