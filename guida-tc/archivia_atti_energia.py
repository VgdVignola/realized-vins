"""VinS Realized · Copia gli atti su energia (dati/atti-energia/<ipa>.json) nel fascicolo iCloud di ogni Comune,
con un riepilogo leggibile .md, e aggiorna l'elenco dei Comuni rimasti senza adattatore per regione.
Uso: python3 archivia_atti_energia.py [PROV ...]   (senza argomenti: tutti i file presenti)"""
import json, os, glob, sys, datetime
import albo_archivia_icloud as A

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
TIT = {'pagamento_bollette': 'Pagamenti/liquidazioni bollette', 'nuovo_contratto': 'Nuovi contratti / affidamenti', 'consip': 'Consip / convenzioni / MEPA',
       'salvaguardia': 'Salvaguardia / ultima istanza', 'debito_fuori_bilancio': 'Debiti fuori bilancio', 'contenzioso': 'Contenzioso / transazioni',
       'pod_tecnico': 'POD/PDR, volture, allacci', 'illuminazione_efficienza': 'Illuminazione / efficientamento', 'altro_energia': 'Altro su energia'}


def main(prov=None):
    oggi = datetime.date.today().isoformat()
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    n = 0
    for f in glob.glob(os.path.join(DATI, 'atti-energia', '*.json')):
        if os.path.basename(f).startswith('_'):
            continue
        x = json.load(open(f)); c = R.get(x['ipa'])
        if not c or (prov and x['provincia'] not in prov):
            continue
        d = os.path.join(A._cartella_comune(c.get('regione') or A.REGIONE_DI_PROV.get(x['provincia'], ''), c.get('nomeProvincia') or x['provincia'], x['nome']), '02_Energia', 'albo-pretorio')
        os.makedirs(d, exist_ok=True)
        json.dump(x, open(os.path.join(d, f'{oggi}_atti-energia.json'), 'w'), ensure_ascii=False, indent=1)
        L = [f"# Atti su energia elettrica e gas — {x['nome']} ({x['provincia']})", '',
             f"Letti il {x['controllato']} dall'albo pretorio ({x['piattaforma']}). **{x['n_atti']} atti pertinenti.**", '',
             '**Segnali:** ' + (', '.join(k.replace('_', ' ') for k, v in x['segnali'].items() if v) or 'nessuno'), '']
        if x['fornitori_citati']:
            L += ['| Fornitore citato | Atti | Ultimo atto |', '|---|---:|---|'] + [f"| {k} | {v['n_atti']} | {v['ultimo']} |" for k, v in sorted(x['fornitori_citati'].items(), key=lambda i: -i[1]['n_atti'])] + ['']
        L += ['| Tipo di atto | Numero |', '|---|---:|'] + [f"| {TIT.get(k, k)} | {v} |" for k, v in sorted(x['per_tipo'].items(), key=lambda i: -i[1])] + ['']
        if x['pod']:
            L.append('**POD citati:** ' + ', '.join(x['pod'][:30]))
        if x['cig']:
            L.append('**CIG citati:** ' + ', '.join(x['cig'][:30]))
        L += ['', '## Ultimi 40 atti', '', '| Data | Tipo | Oggetto |', '|---|---|---|'] + [f"| {a['data']} | {TIT.get(a['tipo'], a['tipo'])} | {a['oggetto'][:160].replace('|', '/')} |" for a in x['atti'][:40]]
        open(os.path.join(d, f'{oggi}_atti-energia.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n'); n += 1
    print('archiviati', n, flush=True)


if __name__ == '__main__':
    main(tuple(a.upper() for a in sys.argv[1:]) or None)
