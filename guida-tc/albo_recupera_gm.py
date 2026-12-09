"""Recupero albi dei Comuni campani G e M rimasti senza atti (v1.83.0, 07/12/2026).
Fase 2 del piano: piattaforme riconosciute da riconoscimento host (es. *.soluzionipa.it = OpenWeb).
Aggiunge il link giusto in testa a link_albo (non toglie nulla) e lancia estrai_atti_energia.estrai().
Uso: python3 albo_recupera_gm.py openweb"""
import json, os, sys, re
from concurrent.futures import ThreadPoolExecutor
import estrai_atti_energia as E
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
PIATT = sys.argv[1] if len(sys.argv) > 1 else 'openweb'
SC = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else []
F = os.path.join(DATI, 'albo-piattaforme.json'); P = json.load(open(F)); IDX = {p['ipa']: p for p in P}
lavoro = []
for s in SC:
    h = next((x for x in s['host'] if x.endswith('.soluzionipa.it')), None)
    if PIATT == 'openweb' and h and s['ipa'] in IDX:
        p = IDX[s['ipa']]; u = f'https://{h}/openweb/albo/albo_pretorio.php'
        p['link_albo'] = [u] + [l for l in (p.get('link_albo') or []) if l != u]; p['piattaforma'] = 'openweb'
        p['nota_recupero'] = 'host soluzionipa riconosciuto il 07/12/2026'; lavoro.append(p)
json.dump(P, open(F, 'w'), ensure_ascii=False, indent=1)
print(len(lavoro), 'Comuni', [p['nome'] for p in lavoro], flush=True)
def uno(p):
    try: r = E.estrai(p); print(p['nome'], r['n_atti'] if r else None, flush=True)
    except Exception as e: print(p['nome'], 'errore', str(e)[:80], flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(uno, lavoro))
print('FINE', flush=True)
