"""VinS Realized · ANAC (CIG, SmartCIG e aggiudicatari) ridotti ai soli Comuni di una regione, per non riempire il disco.
Scarica ogni file mensile dal portale ANAC, tiene le righe delle stazioni appaltanti indicate e riscrive uno zip con lo stesso nome
(letto poi da analisi_energia.py). Uso: REGIONE=basilicata python3 scarica_anac_regione.py <cartella-fonti-ipa> <cartella-uscita-anac> [anno_da] [anno_a]"""
import csv, io, os, sys, zipfile, subprocess, datetime
csv.field_size_limit(10**9)
F, OUTD = sys.argv[1:3]; A0 = int(sys.argv[3]) if len(sys.argv) > 3 else 2023; A1 = int(sys.argv[4]) if len(sys.argv) > 4 else datetime.date.today().year
PREFISSI = {'campania': ('061', '062', '063', '064', '065'), 'basilicata': ('076', '077'), 'molise': ('070', '094'), 'calabria': ('078', '079', '080', '101', '102'), 'puglia': ('071', '072', '073', '074', '075', '110'), 'lazio': ('056', '057', '058', '059', '060'), 'abruzzo': ('066', '067', '068', '069'), 'umbria': ('054', '055'), 'marche': ('041', '042', '043', '044', '109'), 'toscana': ('045', '046', '047', '048', '049', '050', '051', '052', '053', '100'), 'emilia': ('033', '034', '035', '036', '037', '038', '039', '040', '099'), 'piemonte': ('001', '002', '003', '004', '005', '006', '096', '103'), 'valledaosta': ('007'), 'lombardia': ('012', '013', '014', '015', '016', '017', '018', '019', '020', '097', '098', '108'), 'trentino': ('021', '022'), 'veneto': ('023', '024', '025', '026', '027', '028', '029'), 'friuli': ('030', '031', '032', '093'), 'liguria': ('008', '009', '010', '011'), 'sicilia': ('081', '082', '083', '084', '085', '086', '087', '088', '089'), 'sardegna': ('112', '113', '114', '115', '116', '117', '118', '119'),
             'nordisole': ('001', '002', '003', '004', '005', '006', '096', '103', '007', '012', '013', '014', '015', '016', '017', '018', '019', '020', '097', '098', '108', '021', '022', '023', '024', '025', '026', '027', '028', '029', '030', '031', '032', '093', '008', '009', '010', '011', '081', '082', '083', '084', '085', '086', '087', '088', '089', '112', '113', '114', '115', '116', '117', '118', '119'),
             'tutte': ('061', '062', '063', '064', '065', '076', '077', '070', '094', '078', '079', '080', '101', '102', '071', '072', '073', '074', '075', '110', '056', '057', '058', '059', '060', '066', '067', '068', '069', '054', '055', '041', '042', '043', '044', '109', '045', '046', '047', '048', '049', '050', '051', '052', '053', '100', '033', '034', '035', '036', '037', '038', '039', '040', '099', '001', '002', '003', '004', '005', '006', '096', '103', '007', '012', '013', '014', '015', '016', '017', '018', '019', '020', '097', '098', '108', '021', '022', '023', '024', '025', '026', '027', '028', '029', '030', '031', '032', '093', '008', '009', '010', '011', '081', '082', '083', '084', '085', '086', '087', '088', '089', '112', '113', '114', '115', '116', '117', '118', '119')}[os.environ.get('REGIONE', 'basilicata').lower()]
CF = set()
for r in csv.DictReader(open(os.path.join(F, 'enti.csv'), encoding='utf-8')):
    if r['Codice_Categoria'] == 'L6' and (r['Codice_comune_ISTAT'] or '')[:3] in PREFISSI and (r['Denominazione_ente'].lower().startswith('comune') or r['Denominazione_ente'].lower() == 'roma capitale'): CF.add(r['Codice_fiscale_ente'].strip())
if os.environ.get('SOLO_CF'): CF = {os.environ['SOLO_CF'].strip()}
ULTIMI = int(os.environ.get('ULTIMI_MESI', '0'))      # se > 0: solo gli ultimi N mesi (aggiornamento di un singolo Comune)
print(len(CF), 'Comuni', flush=True); os.makedirs(OUTD, exist_ok=True)
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'
BASE = 'https://dati.anticorruzione.it/opendata/download/dataset/'
def scarica(url, dest):
    return subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', '900', url, '-o', dest]).returncode == 0 and os.path.getsize(dest) > 1000
def riduci(src, dst, filtro, sep=';'):
    zi = zipfile.ZipFile(src); nome = zi.namelist()[0]; tenuti = set(); n = 0
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo, zo.open(nome, 'w') as fo:
        fi = io.TextIOWrapper(zi.open(nome), 'utf-8', errors='ignore'); w = io.TextIOWrapper(fo, 'utf-8', newline='')
        rd = csv.reader(fi, delimiter=sep); wr = csv.writer(w, delimiter=sep, quoting=csv.QUOTE_ALL, lineterminator='\n')
        h = next(rd); wr.writerow(h); I = {k: i for i, k in enumerate(h)}
        for r in rd:
            if len(r) == len(h) and filtro(r, I): wr.writerow(r); n += 1; tenuti.add(r[I.get('cig', 0)])
        w.flush()
    return n, tenuti
CIG = set(); tmp = os.path.join(OUTD, '_tmp.zip')
for a in range(A0, A1 + 1):
    for m in range(1, 13):
        for t in ('cig', 'smartcig'):
            nome = f'{t}_csv_{a}_{m:02d}.zip'; dst = os.path.join(OUTD, nome)
            if os.path.exists(dst): continue
            if a == datetime.date.today().year and m > datetime.date.today().month: continue
            if ULTIMI and (datetime.date.today().year * 12 + datetime.date.today().month) - (a * 12 + m) >= ULTIMI: continue
            # v2.11.3: dal 2026 ANAC non pubblica più il dataset annuale (cig-2026 dà 404) ma i dataset «aggiornamenti» cig e smartcig,
            # un file al mese: <dataset>/filesystem/AAAAMM01-<tipo>_csv.zip (il primo, 20260401, copre i mesi prima di aprile).
            # Si prova prima l'annuale, poi il mensile; il file ridotto si salva con il nome di sempre, così gli altri script lo leggono.
            if not scarica(f'{BASE}{t}-{a}/filesystem/{nome}', tmp) and not scarica(f'{BASE}{t}/filesystem/{a}{m:02d}01-{t}_csv.zip', tmp):
                print('non disponibile', nome, flush=True); continue
            try:
                n, c = riduci(tmp, dst, lambda r, I: r[I['cf_amministrazione_appaltante']].strip() in CF); CIG |= c; print(nome, n, 'righe', flush=True)
            except Exception as e: print('errore', nome, e, flush=True)
            os.path.exists(tmp) and os.remove(tmp)
# aggiudicatari: solo i CIG trovati
if not CIG:
    for f in os.listdir(OUTD):
        if f.endswith('.zip') and f != '_tmp.zip':
            zi = zipfile.ZipFile(os.path.join(OUTD, f)); CIG |= {r['cig'] for r in csv.DictReader(io.TextIOWrapper(zi.open(zi.namelist()[0]), 'utf-8'), delimiter=';')}
dst = os.path.join(OUTD, 'aggiudicatari_csv.zip')
if scarica(BASE + 'aggiudicatari/filesystem/aggiudicatari_csv.zip', tmp):
    n, _ = riduci(tmp, dst, lambda r, I: r[I['cig']] in CIG); print('aggiudicatari', n, 'righe'); os.remove(tmp)
print('fatto')
