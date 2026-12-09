"""VinS Realized · SIOPE «energia elettrica» (cod. 1.03.02.05.004) per i Comuni di una regione → siope_energia.json (stesso formato usato da rubrica_comuni.py).
Uso: REGIONE=basilicata python3 siope_energia_regione.py <cartella-fonti-ipa> <cartella-siope> <file-uscita.json>
(la cartella siope contiene SIOPE_ANAGRAFICHE.zip e SIOPE_USCITE.<anno>.zip scaricati da siope.it)"""
import csv, io, json, os, sys, zipfile, glob, collections
csv.field_size_limit(10**9)
F, SD, OUT = sys.argv[1:4]
PREFISSI = {'campania': ('061', '062', '063', '064', '065'), 'basilicata': ('076', '077'), 'molise': ('070', '094'), 'calabria': ('078', '079', '080', '101', '102'), 'puglia': ('071', '072', '073', '074', '075', '110'), 'lazio': ('056', '057', '058', '059', '060'), 'abruzzo': ('066', '067', '068', '069'), 'umbria': ('054', '055'), 'marche': ('041', '042', '043', '044', '109'), 'toscana': ('045', '046', '047', '048', '049', '050', '051', '052', '053', '100'), 'emilia': ('033', '034', '035', '036', '037', '038', '039', '040', '099'), 'piemonte': ('001', '002', '003', '004', '005', '006', '096', '103'), 'valledaosta': ('007'), 'lombardia': ('012', '013', '014', '015', '016', '017', '018', '019', '020', '097', '098', '108'), 'trentino': ('021', '022'), 'veneto': ('023', '024', '025', '026', '027', '028', '029'), 'friuli': ('030', '031', '032', '093'), 'liguria': ('008', '009', '010', '011'), 'sicilia': ('081', '082', '083', '084', '085', '086', '087', '088', '089'), 'sardegna': ('112', '113', '114', '115', '116', '117', '118', '119')}[os.environ.get('REGIONE', 'basilicata').lower()]
cf2ipa = {}
for r in csv.DictReader(open(os.path.join(F, 'enti.csv'), encoding='utf-8')):
    if r['Codice_Categoria'] == 'L6' and (r['Codice_comune_ISTAT'] or '')[:3] in PREFISSI and (r['Denominazione_ente'].lower().startswith('comune') or r['Denominazione_ente'].lower() == 'roma capitale'):
        cf2ipa[r['Codice_fiscale_ente'].strip()] = r['Codice_IPA']
if os.environ.get('SOLO_IPA'): cf2ipa = {k: v for k, v in cf2ipa.items() if v == os.environ['SOLO_IPA']}
z = zipfile.ZipFile(os.path.join(SD, 'SIOPE_ANAGRAFICHE.zip')); ente = {}
for r in csv.reader(io.TextIOWrapper(z.open([n for n in z.namelist() if n.startswith('ANAG_ENTI_SIOPE')][0]), 'latin-1')):
    if r[3] in cf2ipa: ente[r[0]] = cf2ipa[r[3]]
tot = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float)))
for p in sorted(x for x in glob.glob(os.path.join(SD, 'SIOPE_USCITE.*.zip')) if __import__('re').match(r'SIOPE_USCITE\.\d{4}\.zip$', os.path.basename(x))):   # v1.34.0: niente copie «… 2.zip»
    zz = zipfile.ZipFile(p)
    for r in csv.reader(io.TextIOWrapper(zz.open(zz.namelist()[0]), 'latin-1')):
        if r[3] == '1.03.02.05.004' and r[0] in ente: tot[ente[r[0]]][r[1]][r[2]] += int(r[4]) / 100
out = {ipa: {a: {'totale': round(sum(m.values()), 2), 'mesi': sorted(m)} for a, m in an.items()} for ipa, an in tot.items()}
json.dump(out, open(OUT, 'w'), ensure_ascii=False)
print(len(cf2ipa), 'Comuni in IPA ·', len(ente), 'enti SIOPE ·', len(out), 'con spesa energia')
