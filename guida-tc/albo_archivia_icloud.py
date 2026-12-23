"""VinS Realized · Archivia i risultati dell'estrazione albo pretorio nel fascicolo iCloud del Comune (23/11/2026).
Copia dati/pilota-fornitori/<ipa>.json (o la cartella generale di estrazione) dentro
iCloud Drive/Realized/comuni/<Regione>/<Provincia>/<Comune>/02_Energia/albo-pretorio/, secondo la struttura
decisa in companybrain/00_Progetto/2026-11-23_BRAINSTORMING-fornitori-multipli-albo-pretorio-e-schede-clienti.md § 5.
Nessuna fonte nuova, nessun modello linguistico: solo copia di file già prodotti.

Uso: python3 albo_archivia_icloud.py
"""
import json, os, shutil, datetime

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
PILOTA = os.path.join(DATI, 'pilota-fornitori')
ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati') + '/comuni')
REGIONE_DI_PROV = {'NA': 'Campania', 'SA': 'Campania', 'CE': 'Campania', 'AV': 'Campania', 'BN': 'Campania'}


def _j(n, d):
    try: return json.load(open(os.path.join(DATI, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, n), d)
    except Exception: return d


def _cartella_comune(regione, provincia_nome, nome_comune):
    base = os.path.join(ICLOUD, regione, provincia_nome, nome_comune)
    os.makedirs(os.path.join(base, '02_Energia', 'albo-pretorio'), exist_ok=True)
    return base


def archivia(ipa, nome, provincia, risultato):
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']
    reale = next((c for c in R if c['ipa'] == ipa), None)
    nome_provincia = reale.get('nomeProvincia') if reale else provincia
    regione = (reale.get('regione') if reale else None) or REGIONE_DI_PROV.get(provincia, provincia)
    if not nome_provincia:
        return None, 'provincia sconosciuta, non archiviato'

    cartella = _cartella_comune(regione, nome_provincia, nome)
    dest = os.path.join(cartella, '02_Energia', 'albo-pretorio')
    oggi = datetime.date.today().isoformat()

    json.dump(risultato, open(os.path.join(dest, f'{oggi}_fornitori-estratti.json'), 'w'), ensure_ascii=False, indent=1)

    righe = []
    for cat, L in risultato.get('fornitori', {}).items():
        for f in L:
            righe.append(f"- **{f['fornitore']}** ({cat.replace('_', ' ')}) — dal {f.get('dal') or '—'}, fonte {f['fonte']}, "
                         f"{f['stato']}{' — ' + (f.get('atto') or {}).get('oggetto', '')[:100] if f.get('atto') else ''}")
    nota = (f"# Fornitori energia — {nome} ({provincia})\n\n"
            f"Estratto il {oggi} dall'albo pretorio ({risultato.get('dominio_halley', '—')}), incrociato con ANAC.\n\n"
            + ('\n'.join(righe) if righe else '_Nessun fornitore letto in questo giro._')
            + f"\n\nAtti letti: {risultato.get('n_atti_letti', 0)}. Fonte: `guida-tc/dati/pilota-fornitori/{ipa}.json`.\n")
    open(os.path.join(dest, f'{oggi}_fonte.md'), 'w', encoding='utf-8').write(nota)

    return cartella, 'ok'


def main():
    if not os.path.isdir(PILOTA):
        print('Nessuna cartella', PILOTA); return
    fatti = []
    for fn in sorted(os.listdir(PILOTA)):
        if not fn.endswith('.json') or fn.startswith('_'):
            continue
        r = json.load(open(os.path.join(PILOTA, fn)))
        cartella, esito = archivia(r['ipa'], r['nome'], r['provincia'], r)
        print(f"{r['nome']} ({r['provincia']}): {esito}" + (f' → {cartella}' if cartella else ''))
        fatti.append({'nome': r['nome'], 'provincia': r['provincia'], 'esito': esito, 'cartella': cartella})
    print(f'\n{len(fatti)} Comuni archiviati su iCloud.')


if __name__ == '__main__':
    main()
