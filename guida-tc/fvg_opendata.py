"""Estrae tutti gli atti su energia/gas dal dataset Open Data FVG (Socrata vny3-2fkg) e li archivia su iCloud."""
import datetime
import json
import os
import re
import urllib.request

import estrai_atti_energia as E
import archivia_atti_energia as ARCH

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'atti-energia')
URL = 'https://www.dati.friuliveneziagiulia.it/resource/vny3-2fkg.json'


def _norm_nome(s):
    s = re.sub(r'^comune di\s+', '', s.strip(), flags=re.I)
    return re.sub(r'[^a-z0-9]', '', s.lower())


def main():
    D = json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))
    fvg = {_norm_nome(c['nome']): c for c in D if c.get('provincia') in ('GO', 'PN', 'TS', 'UD')}

    per_ipa = {}
    offset = 0
    tot_letti = 0
    while True:
        u = f'{URL}?$limit=50000&$offset={offset}'
        req = urllib.request.Request(u, headers={'User-Agent': 'VinSRealized/1.0'})
        with urllib.request.urlopen(req, timeout=30) as r:
            rows = json.loads(r.read().decode('utf-8', errors='replace'))
        if not rows:
            break
        tot_letti += len(rows)
        for row in rows:
            ogg = row.get('oggetto') or ''
            if not E.pertinente(E._norm(ogg)):
                continue
            ente_k = _norm_nome(row.get('ente') or '')
            c = fvg.get(ente_k)
            if not c:
                continue
            dt = (row.get('data_inizio_pubblicazione') or '')[:10]
            atto = E.analizza_atto({
                'fonte': 'fvg_opendata',
                'anno': int(dt[:4]) if dt[:4].isdigit() else None,
                'numero': str(row.get('numero_atto') or ''),
                'data': dt,
                'oggetto': ogg,
                'ufficio': row.get('ufficio_competente') or '',
                'responsabile': '',
                'url_elenco': row.get('link_albo_comunale') or '',
            })
            per_ipa.setdefault(c['ipa'], (c, []))[1].append(atto)
        if len(rows) < 50000:
            break
        offset += 50000

    tot_atti = 0
    for ipa, (c, atti) in per_ipa.items():
        ris = {
            'ipa': ipa, 'nome': c['nome'], 'provincia': c['provincia'],
            'piattaforma': 'fvg_opendata', 'n_atti': len(atti), 'per_tipo': {},
            'segnali': {}, 'fornitori_citati': {}, 'cig': [], 'pod': [], 'pdr': [],
            'atti': sorted(atti, key=lambda a: a.get('data_iso', ''), reverse=True),
            'note': f'opendata_fvg:{len(atti)}', 'controllato': datetime.date.today().isoformat()
        }
        E._riepiloga(ris)
        tot_atti += len(atti)
        json.dump(ris, open(os.path.join(OUT, ipa + '.json'), 'w'), ensure_ascii=False, indent=1)

    ARCH.main(('GO', 'PN', 'TS', 'UD'))
    for ipa in per_ipa:
        p = os.path.join(OUT, ipa + '.json')
        if os.path.exists(p):
            os.remove(p)

    st_p = os.path.join(OUT, '_stato_estrazione.json')
    if os.path.exists(st_p):
        st = json.load(open(st_p))
        for r in st.get('regioni', []):
            if r['id'] == 'friuli':
                r['atti'] = max(r.get('atti', 0), tot_atti)
        json.dump(st, open(st_p, 'w'), ensure_ascii=False, indent=1)

    print(f'OpenData FVG: letti {tot_letti} atti totali | pertinenti: {tot_atti} su {len(per_ipa)} Comuni FVG (archiviati su iCloud)')


if __name__ == '__main__':
    main()
