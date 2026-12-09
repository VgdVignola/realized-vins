"""Schede-intervista scritte in Markdown (cartella schede/): parti pure usate da server.py.

Formato di un file (vedi schede/LEGGIMI.md):

    ---
    id: sopralluogo-fabbricato
    titolo: Sopralluogo del fabbricato
    versione: 1.0.0
    creata: 2026-09-15
    aggiornata: 2026-09-15
    per: fabbricato            (fabbricato | cliente | entrambi)
    ---
    Testo introduttivo.

    ## Registro versioni
    | Versione | Data | Tipo | Modifica |
    |---|---|---|---|
    | 1.0.0 | 2026-09-15 | Aggiunto | Prima stesura |

    ## Accesso e logistica
    ### ascensore · sino
    C'è l'ascensore per portare su i materiali?
    > Suggerimento per chi fa la domanda.
    - opzione (solo per i tipi scelta e multipla)

Le risposte salvate portano con sé id, testo della domanda e versione della scheda:
restano leggibili anche quando le domande cambiano.
"""
import hashlib
import os
import re

TIPI = ('testo', 'sino', 'scelta', 'multipla', 'numero', 'voto', 'data')
SINONIMI = {'sì/no': 'sino', 'si/no': 'sino', 'si-no': 'sino', 'scelta multipla': 'multipla', '1-5': 'voto'}


def analizza(testo, nome=''):
    avvisi, meta, corpo = [], {}, testo
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', testo, re.S)
    if m:
        for r in m.group(1).splitlines():
            if ':' in r:
                k, v = r.split(':', 1)
                meta[k.strip().lower()] = v.strip()
        corpo = testo[m.end():]
    else:
        avvisi.append('Manca l’intestazione tra --- con id, versione e date')

    sezioni, registro, intro = [], [], []
    sez = dom = None
    in_registro = False
    for riga in corpo.splitlines():
        r = riga.rstrip()
        if r.startswith('## '):
            titolo, dom = r[3:].strip(), None
            in_registro = titolo.lower().startswith('registro')
            if not in_registro:
                sez = {'titolo': titolo, 'domande': []}
                sezioni.append(sez)
            continue
        if in_registro:
            c = [x.strip() for x in r.strip().strip('|').split('|')] if r.strip().startswith('|') else None
            if c and len(c) >= 4 and re.fullmatch(r'v?\d+\.\d+\.\d+', c[0]):
                registro.append({'versione': c[0].lstrip('v'), 'data': c[1], 'tipo': c[2], 'modifica': ' | '.join(c[3:])})
            continue
        if r.startswith('### '):
            if sez is None:
                sez = {'titolo': 'Domande', 'domande': []}
                sezioni.append(sez)
            parti = [x.strip() for x in re.split(r'\s+·\s+|\s+\|\s+', r[4:].strip())]
            qid = re.sub(r'[^a-z0-9_-]', '', parti[0].lower())
            tipo = parti[1].lower() if len(parti) > 1 else 'testo'
            tipo = SINONIMI.get(tipo, tipo)
            if tipo not in TIPI:
                avvisi.append('%s: tipo «%s» sconosciuto, la tratto come testo' % (qid, tipo))
                tipo = 'testo'
            dom = {'id': qid, 'tipo': tipo, 'testo': '', 'aiuto': '', 'opzioni': []}
            sez['domande'].append(dom)
            continue
        if dom is None:
            if sez is None and r.strip() and not r.startswith('#'):
                intro.append(r.strip())
            continue
        if r.lstrip().startswith('>'):
            dom['aiuto'] = (dom['aiuto'] + ' ' + r.lstrip()[1:].strip()).strip()
        elif re.match(r'^\s*[-*]\s+', r):
            dom['opzioni'].append(re.sub(r'^\s*[-*]\s+', '', r).strip())
        elif r.strip():
            dom['testo'] = (dom['testo'] + ' ' + r.strip()).strip()

    ids = [d['id'] for s in sezioni for d in s['domande']]
    for d in sorted({x for x in ids if ids.count(x) > 1}):
        avvisi.append('Id ripetuto: %s (le risposte si confonderebbero)' % d)
    for s in sezioni:
        for d in s['domande']:
            if not d['id']:
                avvisi.append('Una domanda in «%s» non ha l’id' % s['titolo'])
            if not d['testo']:
                avvisi.append('%s: manca il testo della domanda' % d['id'])
            if d['tipo'] in ('scelta', 'multipla') and not d['opzioni']:
                avvisi.append('%s: tipo %s senza opzioni' % (d['id'], d['tipo']))
    versione = meta.get('versione', '0.0.0')
    if not re.fullmatch(r'\d+\.\d+\.\d+', versione):
        avvisi.append('Versione «%s» non valida: usa MAGGIORE.MINORE.CORREZIONE' % versione)
    if versione not in {x['versione'] for x in registro}:
        avvisi.append('La versione %s non compare nel registro versioni' % versione)
    return {'id': meta.get('id') or nome, 'titolo': meta.get('titolo') or nome, 'versione': versione,
            'creata': meta.get('creata', ''), 'aggiornata': meta.get('aggiornata', ''),
            'per': meta.get('per', 'cliente'), 'descrizione': ' '.join(intro), 'sezioni': sezioni,
            'registro': registro, 'avvisi': avvisi, 'totale': len(ids), 'file': nome + '.md',
            'hash': hashlib.sha1(testo.encode('utf-8')).hexdigest()[:12]}


def leggi(percorso):
    with open(percorso, encoding='utf-8') as f:
        return analizza(f.read(), os.path.basename(percorso)[:-3])
