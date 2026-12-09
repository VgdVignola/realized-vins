"""Genera il report dettagliato caso per caso dei comuni non estratti (saltati/errori vs non pubblicati)."""
import json
import os
from collections import Counter

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'atti-energia')

SUPPORTATE = {'halley', 'veneres', 'tinnvision', 'openweb', 'jcitygov', 'smartpa'}


def main():
    tutti = json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))
    arch_path = os.path.join(OUT, '_archiviati_icloud.json')
    arch = set(json.load(open(arch_path))) if os.path.exists(arch_path) else set()
    locali = {f[:-5] for f in os.listdir(OUT) if f.endswith('.json') and not f.startswith('_')}
    estratti = arch | locali

    saltati = []
    per_causa = Counter()
    per_piatt = Counter()

    for c in tutti:
        if c['ipa'] in estratti:
            continue
        piatt = (c.get('piattaforma') or '').strip().lower()
        links = c.get('links') or []
        if piatt in SUPPORTATE or any('albo.tinnvision' in l for l in links):
            causa = 'PIATTAFORMA_SUPP_MA_FALLITA'
        elif piatt and piatt not in ('nessuna', 'sconosciuta', 'none'):
            causa = f'NESSUN_ADATTATORE:{piatt}'
        elif not links and not c.get('sito'):
            causa = 'NON_PUBBLICATO_NO_URL'
        else:
            causa = 'PIATTAFORMA_NON_RILEVATA'

        per_causa[causa] += 1
        per_piatt[piatt or 'nessuna'] += 1
        saltati.append({
            'ipa': c['ipa'],
            'nome': c['nome'],
            'provincia': c.get('provincia', ''),
            'piattaforma': piatt or 'nessuna',
            'causa': causa,
            'sito': c.get('sito') or '',
            'links': links[:3],
        })

    non_pubblicati = [s for s in saltati if s['causa'] == 'NON_PUBBLICATO_NO_URL']
    recuperabili = [s for s in saltati if s['causa'] != 'NON_PUBBLICATO_NO_URL']

    dettaglio_path = os.path.join(OUT, '_saltati_dettaglio.json')
    with open(dettaglio_path, 'w') as f:
        json.dump({
            'totale_comuni': len(tutti),
            'estratti': len(estratti),
            'saltati_recuperabili': len(recuperabili),
            'non_pubblicati': len(non_pubblicati),
            'per_causa': dict(per_causa.most_common()),
            'per_piattaforma': dict(per_piatt.most_common()),
            'comuni': saltati,
        }, f, ensure_ascii=False, indent=1)

    md_lines = [
        '# Report Comuni Saltati / Esclusi',
        '',
        f'- **Totale comuni in anagrafica**: {len(tutti)}',
        f'- **Estratti e archiviati su iCloud**: {len(estratti)}',
        f'- **Saltati / Errori (recuperabili)**: {len(recuperabili)}',
        f'- **Non pubblicati (nessun URL albo)**: {len(non_pubblicati)}',
        '',
        '## Riepilogo per causa',
        '| Causa | Comuni |',
        '|---|---:|',
    ]
    for k, v in per_causa.most_common():
        md_lines.append(f'| `{k}` | {v} |')

    md_lines += ['', '## Riepilogo per piattaforma rilevata', '| Piattaforma | Comuni |', '|---|---:|']
    for k, v in per_piatt.most_common(30):
        md_lines.append(f'| `{k}` | {v} |')

    md_path = os.path.join(OUT, '_report_saltati.md')
    with open(md_path, 'w') as f:
        f.write('\n'.join(md_lines) + '\n')

    print(f'Totale: {len(tutti)} | Estratti: {len(estratti)} | Saltati recuperabili: {len(recuperabili)} | Non pubblicati: {len(non_pubblicati)}')


if __name__ == '__main__':
    main()
