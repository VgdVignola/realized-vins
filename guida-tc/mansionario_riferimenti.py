"""Rigenera mansionario-TC/04_riferimenti-normativi/riferimenti.md dai CSV delle fonti e dalle sezioni del mansionario."""
import os, csv, datetime
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'companybrain')
B = os.path.join(R, '00_Progetto', 'mansionario-TC'); FN = os.path.join(R, '03_Formazione', 'fonti-normative')
rd = lambda f: list(csv.DictReader(open(os.path.join(FN, f), encoding='utf-8-sig')))
sez = {f[:-3]: open(os.path.join(B, d, f)).read() for d in ('01_sezioni', '02_esempi') for f in sorted(os.listdir(os.path.join(B, d))) if f.endswith('.md')}
cita = lambda i: ', '.join(k for k, t in sez.items() if f'[{i}]' in t or f'[{i},' in t or f' {i}]' in t or f'{i}–' in t or f'[{i} ' in t)
r = ['# Riferimenti normativi del mansionario\n', f'Generato da `mansionario_riferimenti.py` il {datetime.date.today():%d/%m/%Y}. Testi in `03_Formazione/fonti-normative/testi/<ID>.txt` (VinS → ⚖ Normativa).\n',
     '| ID | Categoria | Titolo | Stato | Citato in |', '|---|---|---|---|---|']
for x in rd('elenco-fonti-normative.csv'):
    st = '✅ in archivio' if 'scaricato' in (x.get('stato_archivio') or '') else '⏳ ' + (x.get('stato_archivio') or '')[:50]
    r.append(f"| {x['id']} | {x['categoria']} | {x['titolo'].replace('|', '/')} | {st} | {cita(x['id'])} |")
r += ['\n## Interpretazioni (non sono fonti di legge)\n', '| ID | Tipo | Titolo | Affidabilità | Citato in |', '|---|---|---|---|---|']
for x in rd('elenco-interpretazioni.csv'):
    r.append(f"| {x['id']} | {x['tipo']} | {x['titolo'].replace('|', '/')} | {x.get('affidabilita', '')} | {cita(x['id'])} |")
open(os.path.join(B, '04_riferimenti-normativi', 'riferimenti.md'), 'w').write('\n'.join(r) + '\n')
print('ok', len(r))
