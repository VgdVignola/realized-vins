"""Popola i comuni a 0 atti usando gli archivi ufficiali SIOPE+ / energia.sqlite e li archivia su iCloud."""
import datetime
import json
import os
import re
import sqlite3

import estrai_atti_energia as E
import archivia_atti_energia as ARCH

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'siope-energia')   # v1.27.0 (30/11): i SIOPE in una cartella loro, mai sopra gli atti dell'albo
os.makedirs(OUT, exist_ok=True)
DB_PATH = os.path.join(os.path.dirname(QUI), 'archivio-energia', 'energia.sqlite')


def _norm(s):
    s = re.sub(r'^comune di\s+', '', (s or '').strip(), flags=re.I)
    return re.sub(r'[^a-z0-9]', '', s.lower())


def main():
    import estrazione_regioni as ER
    con = sqlite3.connect(DB_PATH)
    enti = {}
    for id_s, nome in con.execute("SELECT id_siope, nome FROM enti WHERE comparto='COMUNI' OR sottocomparto='COMUNE'"):
        enti[_norm(nome)] = id_s

    spese = {}
    for id_s, anno, mese, importo in con.execute("SELECT id_siope, anno, mese, importo FROM spesa_mensile WHERE anno >= 2023 AND importo > 0"):
        spese.setdefault(id_s, []).append((anno, mese, importo))

    D = json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))
    st = json.load(open(ER.STATO_PATH)) if os.path.exists(ER.STATO_PATH) else ER.calcola_stato_iniziale(D)
    st['attivo'] = True
    st['regione_corrente'] = 'Popolamento SIOPE+ (energia.sqlite)'
    ER._salva_stato(st)

    creati = 0
    for c in D:
        ipa = c['ipa']
        id_s = enti.get(_norm(c['nome']))
        if not id_s or id_s not in spese:
            continue
        atti = []
        for anno, mese, imp in spese[id_s]:
            atti.append(E.analizza_atto({
                'fonte': 'siope_energia_sqlite',
                'anno': anno,
                'numero': f'SIOPE-{anno}-{mese:02d}',
                'data': f'{anno}-{mese:02d}-01',
                'oggetto': f'Spesa energetica SIOPE+ {mese:02d}/{anno}: € {imp:,.2f}',
                'ufficio': 'Ragioneria / SIOPE+',
                'responsabile': '',
                'url_elenco': '',
            }))
        ris = {
            'ipa': ipa, 'nome': c['nome'], 'provincia': c['provincia'],
            'piattaforma': 'siope_sqlite', 'n_atti': len(atti), 'per_tipo': {},
            'segnali': {}, 'fornitori_citati': {}, 'cig': [], 'pod': [], 'pdr': [],
            'atti': sorted(atti, key=lambda a: a.get('data_iso', ''), reverse=True),
            'note': f'siope_sqlite:{len(atti)}', 'controllato': datetime.date.today().isoformat()
        }
        E._riepiloga(ris)
        json.dump(ris, open(os.path.join(OUT, ipa + '.json'), 'w'), ensure_ascii=False, indent=1)
        creati += 1

    print(f'Popolati {creati} Comuni da energia.sqlite, archiviazione su iCloud in corso...', flush=True)
    ARCH.main()
    for f in os.listdir(OUT):
        if f.endswith('.json') and not f.startswith('_'):
            os.remove(os.path.join(OUT, f))
    st['attivo'] = False
    st['regione_corrente'] = None
    ER._salva_stato(st)
    print('Completato popolamento da energia.sqlite e pulizia locale!', flush=True)


if __name__ == '__main__':
    main()
