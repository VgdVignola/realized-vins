"""Fotografia settimanale degli albi Urbi della Campania (v1.84.0, 07/12/2026; decisione di Vincenzo 07/12/2026).
Urbi non lascia cercare lo storico senza SPID: ogni settimana si leggono le pubblicazioni IN CORSO (durano ~15 giorni)
e gli atti su energia/gas/illuminazione si aggiungono all'archivio unico dati/atti-albo/<ipa>.json (solo aggiunte).
Con un giro a settimana nessun atto si perde. Uso: python3 albo_urbi_settimana.py [--tutti-gli-atti]"""
import json, os, re, sys, datetime
from concurrent.futures import ThreadPoolExecutor
import albo_urbi as U
import estrai_atti_energia as E
import archivio_atti

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
LOG = os.path.join(DATI, 'albo-urbi-settimana.json')
# v1.86.0: con --italia tutti i Comuni Urbi d'Italia (293 al 07/12/2026)
P = [p for p in json.load(open(os.path.join(DATI, 'albo-piattaforme.json'))) if '--italia' in sys.argv or p.get('provincia') in E.CAMPANIA]


def link_urbi(p):
    return next((l for l in (p.get('link_albo') or []) if '/urbi/progs/urp/' in l and 'DB_NAME=' in l), '')


def uno(p):
    l = link_urbi(p)
    try: righe, note = U.in_corso(l)
    except Exception as e: return p['nome'], 0, 0, 'errore: ' + str(e)[:80]
    atti = [E.analizza_atto({'fonte': 'urbi', 'anno': int(a['data'][-4:]) if a['data'][-4:].isdigit() else None, 'numero': a['numero'], 'data': a['data'],
                             'oggetto': a['oggetto'], 'ufficio': a['tipo'], 'responsabile': '', 'url_elenco': l, 'url_atto': a['url_atto']})
            for a in righe if '--tutti-gli-atti' in sys.argv or E.pertinente(E._norm(a['oggetto']))]
    ris = E._riepiloga({'ipa': p['ipa'], 'nome': p['nome'], 'provincia': p['provincia'], 'piattaforma': 'urbi', 'atti': atti})
    nuovi = archivio_atti.aggiungi(ris, fonte='albo-urbi') if atti else 0
    return p['nome'], len(righe), nuovi, '; '.join(note)


if __name__ == '__main__':
    L = [p for p in P if link_urbi(p)]
    print(len(L), 'Comuni Urbi', flush=True)
    with ThreadPoolExecutor(6) as ex: R = list(ex.map(uno, L))
    try: S = json.load(open(LOG))
    except ValueError: S = __import__('archivio_sicuro').rovinato(LOG, [])
    except Exception: S = []
    S.append({'quando': datetime.datetime.now().isoformat(timespec='minutes'), 'comuni': [{'nome': n, 'in_corso': a, 'nuovi_energia': b, 'note': c} for n, a, b, c in R]})
    json.dump(S, open(LOG, 'w'), ensure_ascii=False, indent=1)
    for r in R: print(*r, flush=True)
    print('FINE: atti in corso', sum(r[1] for r in R), '· nuovi su energia', sum(r[2] for r in R))
