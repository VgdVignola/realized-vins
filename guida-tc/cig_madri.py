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
except ValueError: R = __import__('archivio_sicuro').rovinato(OUT, {'madri': {}, 'letti': []})
except Exception: R = {'madri': {}, 'letti': []}
for a in range(A0, A1 + 1):
    for m in range(1, 13):
        nome = f'cig_csv_{a}_{m:02d}.zip'
        if nome in R['letti'] or (a == datetime.date.today().year and m > datetime.date.today().month): continue
        # v2.15.1: prima l'annuale (cig-AAAA), poi il mensile del dataset «cig» (AAAAMM01-cig_csv.zip, come scarica_anac_regione dalla v2.11.3)
        ok = False
        for url in (f'{BASE}cig-{a}/filesystem/{nome}', f'{BASE}cig/filesystem/{a}{m:02d}01-cig_csv.zip'):
            ok = subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', '900', url, '-o', TMP]).returncode == 0 and os.path.getsize(TMP) > 1000
            if ok: break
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
# v2.15.0: chi ha vinto ogni CIG madre (fornitore della convenzione/accordo quadro), dal file nazionale aggiudicatari ANAC.
# Serve ai Comuni in Consip o in convenzione regionale per i quali l'ANAC non dà il fornitore sul CIG derivato. Si aggiunge, non si toglie.
t0 = datetime.datetime.now()
if R['madri'] and subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', '1800', f'{BASE}aggiudicatari/filesystem/aggiudicatari_csv.zip', '-o', TMP]).returncode == 0 and os.path.getsize(TMP) > 1000:
    try:
        n = 0
        for r in righe(TMP):
            c = (r.get('cig') or '').strip().upper()
            if c not in R['madri']: continue
            v = {k: (r.get(k) or '').strip() for k in ('denominazione', 'codice_fiscale', 'ruolo', 'tipo_soggetto')}
            L = R['madri'][c].setdefault('aggiudicatari', [])
            if v['denominazione'] and v not in L: L.append(v); n += 1
        json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1)
        print('aggiudicatari dei CIG madre:', n, 'nuovi ·', sum(1 for m in R['madri'].values() if m.get('aggiudicatari')), 'madri con fornitore su', len(R['madri']),
              '· durata', str(datetime.datetime.now() - t0).split('.')[0], flush=True)
    except Exception as e: print('errore aggiudicatari', e, flush=True)
    os.path.exists(TMP) and os.remove(TMP)
else: print('aggiudicatari non disponibili', flush=True)
# v2.15.2: dove l'ANAC non ha ancora l'aggiudicatario, si usa la tabella dei lotti pubblicata nei bandi (convenzioni_fornitori.json)
try:
    TAB = json.load(open(os.path.join(QUI, 'convenzioni_fornitori.json')))['lotti']; n = 0
    for c, v in TAB.items():
        m = R['madri'].setdefault(c, {'oggetto_lotto': f"{v['convenzione']} lotto {v['lotto']} {v['area']}"})
        if not m.get('aggiudicatari'):
            m['aggiudicatari'] = [{'denominazione': v['fornitore'], 'codice_fiscale': '', 'ruolo': 'da bando', 'tipo_soggetto': '', 'fonte': v['fonte']}]; n += 1
    json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1); print('fornitori dalla tabella delle convenzioni:', n, 'madri completati', flush=True)
except Exception as e: print('tabella convenzioni non letta', e, flush=True)
print('fatto', len(R['madri']), 'su', len(MADRI))
