"""VinS Realized · OpenCUP: progetti dei Comuni su illuminazione, efficienza energetica, fotovoltaico, CER (una sola lettura dello zip «Sud»).
Legge iCloud Drive/Realized/fonti/opencup/*OpendataCsvSud.zip, tiene le righe il cui titolare è un Comune delle 4 regioni e che parlano di energia,
e scrive dati/opencup-comuni.json {codice fiscale: [progetti]} (usato da studio_provincia.py). Uso: python3 opencup_estrai.py [file.zip]"""
import csv, io, json, os, re, sys, zipfile, glob, datetime
csv.field_size_limit(10**9)
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
IC = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized') + '/fonti/opencup')
Z = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(IC, '*OpendataCsvSud.zip')))[-1]
CF = {c['cf'] for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
KW = re.compile(r'illuminazion|pubblica illum|led\b|efficientament|efficienza energetic|fotovoltaic|comunit[aà] energetic|\bcer\b|energia rinnovabil|risparmio energetic|relamping', re.I)
out = {}; z = zipfile.ZipFile(Z); n = 0
for nome in z.namelist():
    print(nome, flush=True)
    f = io.TextIOWrapper(z.open(nome), 'utf-8', errors='ignore'); h = [x.strip().strip('"').upper() for x in f.readline().split(';')]
    for r in csv.reader(f, delimiter=';'):
        n += 1
        if len(r) < 20: continue
        d = dict(zip(h, r)); cf = (d.get('PIVA_CODFISCALE_SOG_TITOLARE') or '').strip().zfill(11)
        if cf not in CF: continue
        t = ' '.join([d.get('DESCRIZIONE_SINTETICA_CUP', ''), d.get('DESCRIZIONE_INTERVENTO', ''), d.get('CATEGORIA_INTERVENTO', ''), d.get('SOTTOSETTORE_INTERVENTO', '')])
        if KW.search(t):
            out.setdefault(cf, []).append({'cup': d.get('CUP', ''), 'titolo': (d.get('DESCRIZIONE_SINTETICA_CUP') or t)[:200], 'anno': d.get('ANNO_DECISIONE', ''), 'costo': d.get('COSTO_PROGETTO', ''),
                                           'finanziamento': d.get('FINANZIAMENTO_PROGETTO', ''), 'stato': d.get('STATO_PROGETTO', '')})
json.dump({'letto': datetime.date.today().isoformat(), 'fonte': 'OpenCUP · open data Sud · ' + os.path.basename(Z), 'righeLette': n, 'comuni': out}, open(os.path.join(DATI, 'opencup-comuni.json'), 'w'), ensure_ascii=False)
print(n, 'righe lette ·', len(out), 'Comuni con progetti ·', sum(len(v) for v in out.values()), 'progetti')
