"""VinS Realized · Adattatore albo pretorio Urbi (PA Digitale) — solo pubblicazioni IN CORSO (v1.84.0, 07/12/2026).
La ricerca negli atti storici di Urbi richiede SPID: non si usa. Si legge l'indice delle pubblicazioni in corso
(nessun accesso richiesto) categoria per categoria, ogni settimana, e si aggiunge all'archivio: lo storico si
costruisce da qui in avanti (decisione di Vincenzo 07/12/2026).
Uso: python3 albo_urbi.py <url-ur1ME00x.sto?DB_NAME=...>   (stampa gli atti in corso)"""
import re, sys, html, time
from urllib.parse import urlparse, parse_qs
import requests

H = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-urbi/1.0; +https://www.realizedpa.it)'}
CATEGORIE = re.compile(r'determin|delibera|decret|ordinanz|bandi|appalt|esiti|avvis', re.I)


def in_corso(url, pausa=0.7):
    u = urlparse(url); db = parse_qs(u.query).get('DB_NAME', [''])[0]
    base = f'{u.scheme}://{u.netloc}' + re.sub(r'/[^/]*$', '/', u.path)
    if not db: return [], ['DB_NAME mancante']
    s = requests.Session(); s.headers.update(H)
    t = s.get(base + f'ur1ME002.sto?DB_NAME={db}', timeout=30).text
    cat = re.findall(r'idTreeView1\.push\("(\d+)\|\d+\|([^|"]+\(\d+\))\|', t)
    atti, note = {}, []
    for idx, nome in cat:
        if not CATEGORIE.search(nome): continue
        dati = {'idTreeView1': 'TreeView_Id', 'OpenTree': idx, 'OpenTreeText': html.unescape(nome), 'UR1ME001BT_CHIAMANTE': 'UR1ME002',
                'DB_NAME': db, 'w3cbt': 'S', 'Stepper_Idx': '1', 'Collapse_Idx': '1', 'Contenitore_Idx': '1', 'TreeView_Idx': '1', 'Form_Idx': '1',
                'Stepper_StepAttivo': '1', 'Stepper_NextStep': '2'}
        try: r = s.post(base + f'ur1ME002.sto?StwEvent=910001&DB_NAME={db}&w3cbt=S', files={k: (None, v) for k, v in dati.items()}, timeout=40).text
        except Exception as e: note.append(f'{nome}: {str(e)[:60]}'); continue
        pag = 1; tot = max([int(x) for x in re.findall(r'pagination-item-idx="(\d+)"', r)] or [0])
        while True:
            for blocco in re.findall(r'Tipologia Atto <strong>(.*?)</strong>\s*<br><strong>(.*?)</strong>\s*<br>in pubblicazione dal (\S+) al (\S+)(?: \(reg\. ([^)]*)\))?.*?IdMePubblica=(\d+)', r, re.S):
                tipo, ogg, dal, al, reg, idp = blocco; ogg = html.unescape(re.sub(r'\s+', ' ', ogg)).strip()
                m = re.search(r'\((?:DETERMINA|DELIBERA\w*|DECRETO|ORDINANZA)/(\d{4})/(\d+)/(\d\d-\d\d-\d{4})\)', ogg)
                atti[idp] = {'id': idp, 'tipo': html.unescape(tipo).split('/')[-1], 'oggetto': ogg, 'pubblicato_dal': dal, 'pubblicato_al': al, 'registro': reg,
                             'numero': m.group(2) if m else '', 'data': m.group(3).replace('-', '/') if m else dal.replace('-', '/'),
                             'url_atto': base + f'ur1ME001.sto?StwEvent=91000302&IdMePubblica={idp}&curArchivio=&DB_NAME={db}',
                             'cig': sorted(set(re.findall(r'\bCIG[:\s.n°]*([A-Z0-9]{10})\b', ogg, re.I)))}
            pag += 1
            if pag > max(tot, 1) or pag > 60: break
            time.sleep(pausa)
            try: r = s.post(base + f'ur1ME001.sto?DB_NAME={db}&w3cbt=S&StwEvent=9100030&ElencoPubblicazioni_DimensionePagina=10&ElencoPubblicazioni_PaginaCorrente={pag}',
                            files={k: (None, v) for k, v in dict(dati, OpenTreeSel=idx, Collapse_Idx='2', Form_Idx='2', Modale_Idx='1', Form_Id='idForm2').items()}, timeout=40).text
            except Exception as e: note.append(f'{nome} pag {pag}: {str(e)[:60]}'); break
    return list(atti.values()), note


if __name__ == '__main__':
    a, n = in_corso(sys.argv[1]); print(len(a), 'atti in corso', n)
    for x in a[:8]: print(' ', x['data'], x['tipo'], x['numero'], x['cig'], x['oggetto'][:80])
