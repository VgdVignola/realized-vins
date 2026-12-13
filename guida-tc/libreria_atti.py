"""VinS Realized · Libreria atti dei Comuni (albo e archivi).
Livello 1 (senza rete): per ogni Comune della provincia crea le SCHEDE degli atti dal 01/2025 con tutte le indicazioni
(titolo, numero, data, ufficio, responsabile, CIG/POD/PDR, fornitori, link) leggendo dati/atti-albo e dati/atti-energia. Si AGGIUNGE.
Schede in dati/libreria-atti/<PROV>/<Comune>/<anno>.jsonl + indice unico indice.csv, e copia nella libreria iCloud.
Guardia spazio: se il disco libero scende sotto SOGLIA_GB (12) -> controlla che i file della libreria siano su iCloud
(brctl evict: riesce solo se già caricati), libera la copia locale e poi ripartire. Solo regole Python.
Uso: python3 libreria_atti.py schede [PROV=NA] [anno_da=2025]  |  python3 libreria_atti.py guardia"""
import os, sys, re, csv, json, shutil, subprocess
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
from percorso_libreria import libreria_base
ICL = libreria_base()   # 10/12/2026: C:\\Realized\\library sul server Windows
LOC = os.path.join(DATI, 'libreria-atti')
SOGLIA_GB = float(os.environ.get('SOGLIA_GB', '12'))
CAMPI = ['ipa', 'comune', 'anno', 'numero', 'data_iso', 'tipo', 'ufficio', 'responsabile', 'oggetto', 'cig', 'pod', 'pdr', 'fornitori', 'spesa', 'fonte', 'link', 'file_pdf']


def libero_gb():
    return shutil.disk_usage(os.path.expanduser('~')).free / 1e9


def pul(s):
    return re.sub(r'[^A-Za-z0-9_-]+', '_', s or '').strip('_')


def schede(prov, anno_da):
    P = [c for c in json.load(open(os.path.join(DATI, 'albo-piattaforme.json'))) if c.get('provincia') == prov]
    righe = []; per = {}
    for c in P:
        visti = set()
        for cart in ('atti-albo', 'atti-energia'):
            p = os.path.join(DATI, cart, c['ipa'] + '.json')
            if not os.path.exists(p): continue
            try: atti = json.load(open(p)).get('atti', [])
            except Exception: continue
            for a in atti:
                di = a.get('data_iso') or ''
                if di < f'{anno_da}-01-01': continue
                k = (a.get('fonte'), a.get('anno'), a.get('numero'), a.get('tipo') or a.get('ufficio'), (a.get('oggetto') or '')[:60])
                if k in visti: continue
                visti.add(k)
                r = {'ipa': c['ipa'], 'comune': c['nome'], 'anno': a.get('anno') or di[:4], 'numero': a.get('numero'), 'data_iso': di, 'tipo': a.get('tipo') or a.get('ufficio'),
                     'ufficio': a.get('ufficio'), 'responsabile': a.get('responsabile'), 'oggetto': a.get('oggetto'), 'cig': a.get('cig'), 'pod': a.get('pod'), 'pdr': a.get('pdr'),
                     'fornitori': a.get('fornitori_citati'), 'spesa': a.get('spesa'), 'fonte': a.get('fonte'), 'link': a.get('url_elenco'), 'file_pdf': ''}
                righe.append(r); per.setdefault((c['nome'], str(r['anno'])), []).append(r)
    for base in (LOC, ICL):
        d = os.path.join(base, prov); os.makedirs(d, exist_ok=True)
        for (nome, anno), rr in per.items():
            cd = os.path.join(d, pul(nome)); os.makedirs(cd, exist_ok=True)
            with open(os.path.join(cd, f'{anno}.jsonl'), 'w') as f:
                for r in sorted(rr, key=lambda x: (x['data_iso'], str(x['numero']))): f.write(json.dumps(r, ensure_ascii=False) + '\n')
        with open(os.path.join(d, 'indice.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, CAMPI); w.writeheader()
            for r in sorted(righe, key=lambda x: (x['comune'], x['data_iso'])): w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
    print(f'{prov}: {len(righe)} schede, {len(per)} comune-anno, {len(P)} Comuni -> {LOC}/{prov} e {ICL}/{prov}')


def guardia():
    prima = libero_gb()
    if prima >= SOGLIA_GB: print(f'spazio ok: {prima:.1f} GB liberi (soglia {SOGLIA_GB})'); return 0
    ok = fail = 0
    for dp, dn, fn in os.walk(ICL):
        for n in fn:
            p = os.path.join(dp, n)
            try: dataless = 'dataless' in subprocess.run(['ls', '-lO', p], capture_output=True, text=True).stdout
            except Exception: dataless = False
            if dataless: continue
            r = subprocess.run(['brctl', 'evict', p], capture_output=True, text=True)
            if r.returncode == 0 and 'evicted' in r.stdout: ok += 1
            else: fail += 1
    dopo = libero_gb()
    print(f'guardia: {prima:.1f} -> {dopo:.1f} GB liberi; {ok} file liberati da iCloud, {fail} non ancora caricati (restano)')
    return 0 if dopo >= SOGLIA_GB else 2


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'schede'
    if cmd == 'schede': schede(sys.argv[2] if len(sys.argv) > 2 else 'NA', int(sys.argv[3]) if len(sys.argv) > 3 else 2025)
    elif cmd == 'guardia': sys.exit(guardia())
