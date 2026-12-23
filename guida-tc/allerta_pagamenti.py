"""VinS Realized · Allerta ritardi/anomalie di pagamento energia (23/11/2026, v2 — meno rumore, solo problemi attuali).
Incrocia i pagamenti SIOPE mese per mese (già in dati/energia-comuni.json) con i contratti ANAC/albo pretorio
per segnalare un possibile problema di pagamento ANCORA APERTO, non ogni buco storico già risolto.
Nessuna fonte nuova, nessun modello linguistico: solo aritmetica sui dati già scaricati.

Scelte per tenere il segnale utile (poche allerta, mirate):
- gli ULTIMI 2 MESI della serie SIOPE si scartano sempre: spesso sono solo dati non ancora rendicontati, non
  un vero mancato pagamento (altrimenti ogni Comune risulterebbe sempre "in allerta" negli ultimi mesi);
- si guarda SOLO se il problema è nei 3 mesi più recenti ancora disponibili dopo quel taglio, non in un
  qualunque mese del passato: un buco del 2023 già tornato alla normalità non è più un'allerta oggi;
- un'allerta per Comune/categoria (energia elettrica, gas), non una per ogni contratto trovato nella stessa
  categoria, perché SIOPE non si legge per fornitore ma per il flusso totale di spesa del Comune.

LIMITE ONESTO: SIOPE dà la spesa TOTALE energia del Comune, non per singolo fornitore. Un'allerta dice che il
flusso di pagamento dell'energia del Comune ha oggi un buco o un calo anomalo — non è la prova che un
fornitore specifico non sia pagato: va verificato al telefono, non trattato come certezza (vedi
companybrain/00_Progetto/2026-11-23_BRAINSTORMING-fornitori-multipli-albo-pretorio-e-schede-clienti.md § 7bis).

Uso:
  python3 allerta_pagamenti.py [provincia...]     # default: tutte
Scrive dati/allerta-pagamenti.json e stampa un riepilogo (severità alta/media/bassa).
"""
import json, os, sys, datetime
from collections import OrderedDict

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'allerta-pagamenti.json')
MESI = [f'{m:02d}' for m in range(1, 13)]
MESI_SCARTATI_FINALI = 2   # ultimi N mesi SIOPE esclusi: spesso non ancora rendicontati


def _j(n, d):
    try: return json.load(open(os.path.join(DATI, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, n), d)
    except Exception: return d


def _serie_mensile(siope):
    out = []
    for anno in sorted(siope or {}):
        for m in MESI:
            if m in siope[anno]:
                out.append((f'{anno}-{m}', siope[anno][m]))
    return out


def _media(valori):
    v = [x for x in valori if x is not None]
    return sum(v) / len(v) if v else 0.0


def allerta_comune(ipa, nome, e):
    """un'allerta al massimo per problema attuale (non una per ogni contratto storico)."""
    serie_completa = _serie_mensile((e or {}).get('siope'))
    if len(serie_completa) < 9:
        return []
    serie = serie_completa[:-MESI_SCARTATI_FINALI] if len(serie_completa) > MESI_SCARTATI_FINALI else serie_completa
    if len(serie) < 9:
        return []

    ultimi3 = serie[-3:]
    prima6 = serie[-9:-3]
    media_prima = _media([v for _, v in prima6])
    media_ultimi = _media([v for _, v in ultimi3])
    mesi_zero = [m for m, v in ultimi3 if (v or 0) == 0]

    contratti = sorted(
        [c for c in (e or {}).get('contratti', []) if c.get('categoria', '').startswith('Fornitura') and c.get('data')],
        key=lambda c: c['data'], reverse=True)
    ultimo = contratti[0] if contratti else None
    contesto_fornitore = (ultimo.get('fornitore') or 'non indicato') if ultimo else 'nessun contratto energia noto'
    contesto_atto = {'cig': ultimo.get('cig'), 'data': ultimo.get('data'), 'oggetto': (ultimo.get('oggetto') or '')[:150]} if ultimo else None

    allerta = []
    mesi_testo = ', '.join(m for m, _ in ultimi3)

    if len(mesi_zero) >= 2 and media_prima > 0:
        allerta.append({
            'ipa': ipa, 'nome': nome, 'categoria': 'Fornitura energia elettrica', 'fornitore_piu_recente_noto': contesto_fornitore,
            'tipo': 'buco_pagamento_attuale', 'severita': 'alta',
            'dettaglio': f'{len(mesi_zero)} dei 3 mesi più recenti disponibili ({mesi_testo}) senza pagamenti energia, '
                         f'contro una media di {media_prima:.0f} €/mese nei 6 mesi precedenti',
            'ultimo_contratto_noto': contesto_atto,
        })
    elif media_prima > 0 and media_ultimi < 0.3 * media_prima:
        allerta.append({
            'ipa': ipa, 'nome': nome, 'categoria': 'Fornitura energia elettrica', 'fornitore_piu_recente_noto': contesto_fornitore,
            'tipo': 'calo_attuale', 'severita': 'media',
            'dettaglio': f'media degli ultimi 3 mesi disponibili ({mesi_testo}: {media_ultimi:.0f} €/mese) sotto il 30% '
                         f'della media dei 6 mesi precedenti ({media_prima:.0f} €/mese)',
            'ultimo_contratto_noto': contesto_atto,
        })

    if ultimo:
        dal = (ultimo.get('data') or '')[:7]
        if len(dal) == 7:
            oggi = datetime.date.today()
            mesi_da_inizio = (oggi.year - int(dal[:4])) * 12 + (oggi.month - int(dal[5:7]))
            if 0 <= mesi_da_inizio < 3 and not any(m >= dal for m, _ in serie):
                allerta.append({
                    'ipa': ipa, 'nome': nome, 'categoria': 'Fornitura energia elettrica', 'fornitore_piu_recente_noto': contesto_fornitore,
                    'tipo': 'troppo_presto', 'severita': 'bassa',
                    'dettaglio': f'contratto avviato il {ultimo.get("data")}, ancora nessun pagamento SIOPE successivo registrato (forse solo questione di tempo)',
                    'ultimo_contratto_noto': contesto_atto,
                })

    return allerta


SOGLIA_PATTERN_SISTEMA = 0.08   # se una finestra di 3 mesi ricorre in più dell'8% dei Comuni controllati,
                                 # è più probabile un rallentamento stagionale/di sistema (es. uffici in agosto,
                                 # recupero a fine anno) che una crisi di pagamento specifica di ciascun Comune


def _finestra(dettaglio):
    """estrae solo i 3 mesi AAAA-MM citati nel dettaglio, ignorando il resto del testo (es. l'importo medio)"""
    import re
    mesi = re.findall(r'\d{4}-\d{2}', dettaglio)
    return ', '.join(mesi[:3]) if mesi else None


def main(province=None):
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']
    E = _j('energia-comuni.json', {}).get('comuni', {})
    if province:
        R = [c for c in R if c['provincia'] in province]

    tutte = []
    for c in R:
        tutte += allerta_comune(c['ipa'], c['nome'], E.get(c['ipa']))

    # individua finestre condivise da troppi Comuni: probabile pattern stagionale/di sistema, non del singolo Comune
    conteggio_finestra = {}
    for a in tutte:
        if a['tipo'] in ('buco_pagamento_attuale', 'calo_attuale'):
            f = _finestra(a['dettaglio'])
            if f: conteggio_finestra[f] = conteggio_finestra.get(f, 0) + 1
    soglia_n = max(1, round(SOGLIA_PATTERN_SISTEMA * max(1, len(R))))
    finestre_di_sistema = {f for f, n in conteggio_finestra.items() if n >= soglia_n}

    for a in tutte:
        if a['tipo'] in ('buco_pagamento_attuale', 'calo_attuale'):
            f = _finestra(a['dettaglio'])
            if f in finestre_di_sistema:
                a['severita'] = 'bassa'
                a['tipo'] += '_pattern_di_sistema'
                a['dettaglio'] += (f' — ATTENZIONE: la stessa finestra di mesi ricorre in {conteggio_finestra[f]} Comuni su {len(R)} controllati, '
                                    'probabile rallentamento stagionale/di sistema (es. uffici in agosto, recupero a fine anno), non necessariamente un problema specifico di questo Comune: verificare comunque, ma con priorità più bassa')

    ordine = {'alta': 0, 'media': 1, 'bassa': 2}
    tutte.sort(key=lambda a: (ordine.get(a['severita'], 9), a['nome']))
    json.dump(tutte, open(OUT, 'w'), ensure_ascii=False, indent=1)

    cont = OrderedDict()
    for a in tutte:
        cont[a['severita']] = cont.get(a['severita'], 0) + 1
    print(f'{len(R)} Comuni controllati, {len(tutte)} allerta attuali trovate: ' + (', '.join(f'{k} {v}' for k, v in cont.items()) or 'nessuna'))
    for a in tutte[:40]:
        print(f"  [{a['severita']}] {a['nome']} · {a['fornitore_piu_recente_noto']} — {a['dettaglio']}")
    if len(tutte) > 40:
        print(f'  … e altre {len(tutte) - 40} in {OUT}')


if __name__ == '__main__':
    prov = tuple(a.upper() for a in sys.argv[1:]) or None
    main(prov)
