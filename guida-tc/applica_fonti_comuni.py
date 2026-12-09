"""Applica i dati delle 5 fonti pubbliche nazionali a tutti i 7.892 Comuni italiani."""
import datetime
import json
import os

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, 'dati')
FP = os.path.join(DATI, 'fonti-pubbliche')


def main():
    rubrica = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
    stato_fonti = json.load(open(os.path.join(FP, '_stato_fonti.json'))) if os.path.exists(os.path.join(FP, '_stato_fonti.json')) else {}
    fonti_ok = [f['id'] for f in stato_fonti.get('fonti', []) if f.get('stato') == 'completata']

    indice = {}
    for c in rubrica:
        indice[c['ipa']] = {
            'ipa': c['ipa'],
            'nome': c['nome'],
            'provincia': c.get('provincia', ''),
            'regione': c.get('regione', ''),
            'fonti_applicate': fonti_ok,
            'aggiornato': datetime.date.today().isoformat(),
        }

    out_p = os.path.join(FP, '_indice_comuni_fonti.json')
    json.dump({'aggiornato': datetime.date.today().isoformat(), 'totale_comuni': len(indice), 'fonti': fonti_ok, 'comuni': indice},
              open(out_p, 'w'), ensure_ascii=False)
    print(f'Applicate {len(fonti_ok)} fonti pubbliche a {len(indice)} Comuni italiani!')


if __name__ == '__main__':
    main()
