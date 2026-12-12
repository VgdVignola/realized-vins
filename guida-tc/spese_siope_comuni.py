"""VinS Realized · SPESA DEI COMUNI per natura (SIOPE, pagamenti) — ultimi 2 anni completi + anno in corso parziale (21/11/2026).
Per ogni Comune e anno: pagamenti per gruppo del piano dei conti (D.Lgs. 118/2011: personale, beni e servizi, trasferimenti, interessi, investimenti, rimborso prestiti…)
e voci chiave: energia elettrica, utenze, manutenzioni, investimenti in fabbricati/infrastrutture. Fonte: zip SIOPE in iCloud/Realized/fonti/siope.
È il dato strutturato per Comune più vicino al bilancio (cassa, non competenza). Scrive dati/spese-siope-comuni.json {ipa: {anno: {gruppo: euro}}}.
Uso: python3 spese_siope_comuni.py"""
import csv, io, json, os, sys, zipfile, glob, datetime, collections
csv.field_size_limit(10**9)
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
SD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized') + '/fonti/siope')
ANNI = [str(datetime.date.today().year - 2), str(datetime.date.today().year - 1), str(datetime.date.today().year)]
R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']; CF = {c['cf'].zfill(11): c['ipa'] for c in R}
GRUPPI = {'1.01': 'Personale', '1.02': 'Imposte e tasse a carico dell’ente', '1.03': 'Acquisto di beni e servizi', '1.04': 'Trasferimenti correnti', '1.05': 'Trasferimenti di tributi', '1.07': 'Interessi passivi',
          '1.08': 'Altre spese per redditi da capitale', '1.09': 'Rimborsi e poste correttive', '1.10': 'Altre spese correnti', '2.01': 'Tributi in conto capitale', '2.02': 'Investimenti fissi lordi', '2.03': 'Contributi agli investimenti',
          '2.04': 'Altri trasferimenti in conto capitale', '2.05': 'Altre spese in conto capitale', '3.01': 'Acquisizioni di attività finanziarie', '3.02': 'Concessione crediti', '4.00': 'Rimborso prestiti', '5.01': 'Chiusura anticipazioni', '7.01': 'Uscite per conto terzi e partite di giro'}
CHIAVE = {'1.03.02.05': 'di cui utenze e canoni', '1.03.02.05.004': 'di cui energia elettrica', '1.03.02.09': 'di cui manutenzione ordinaria e riparazioni', '2.02.01.09': 'di cui beni immobili (fabbricati, infrastrutture)',
          '2.02.01.09.012': 'di cui infrastrutture stradali', '2.02.01.09.014': 'di cui opere per la sistemazione del suolo', '2.02.01.09.999': 'di cui altri beni immobili', '2.02.01.04': 'di cui mezzi di trasporto', '2.02.03': 'di cui beni immateriali'}
z = zipfile.ZipFile(os.path.join(SD, 'SIOPE_ANAGRAFICHE.zip')); ente = {}
for r in csv.reader(io.TextIOWrapper(z.open([n for n in z.namelist() if n.startswith('ANAG_ENTI_SIOPE')][0]), 'latin-1')):
    if r[3] in CF: ente[r[0]] = CF[r[3]]
out = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float))); ultimo = {}
for a in ANNI:
    p = os.path.join(SD, f'SIOPE_USCITE.{a}.zip')
    if not os.path.exists(p): continue
    print('SIOPE uscite', a, flush=True); zz = zipfile.ZipFile(p)
    for r in csv.reader(io.TextIOWrapper(zz.open(zz.namelist()[0]), 'latin-1')):
        i = ente.get(r[0])
        if not i: continue
        cod = r[3]; v = int(r[4]) / 100; g = '.'.join(cod.split('.')[:2]); o = out[i][r[1]]
        o[g] += v; o['TOT'] += v
        for k in CHIAVE:
            if cod == k or cod.startswith(k + '.'): o[k] += v
        ultimo[a] = max(ultimo.get(a, ''), r[2])
res = {i: {a: {k: round(v, 2) for k, v in d.items()} for a, d in anni.items()} for i, anni in out.items()}
json.dump({'letto': datetime.date.today().isoformat(), 'fonte': 'SIOPE · uscite (pagamenti) per codice gestionale', 'anni': ANNI, 'ultimoMese': ultimo, 'gruppi': GRUPPI, 'chiave': CHIAVE, 'comuni': res}, open(os.path.join(DATI, 'spese-siope-comuni.json'), 'w'), ensure_ascii=False)
print(len(res), 'Comuni ·', ultimo)
