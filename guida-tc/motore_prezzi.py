"""Motore dei prezzi unico (v3.88.0, 29/10/2026).

Un solo file, dati/prezzario/motore.json, per tutte le schermate del preventivatore (Costi e resa, Dimensiona,
Dimensionatore, Preventivo come Albert). Per ogni fase del catalogo Albert (macrofase + fase):

  media       prezzo unitario (€/u) MEDIO delle offerte PRESENTATE: ultima versione di ogni commessa, ultimi 18 mesi,
              quantità e prezzo > 0 (decisione di Vincenzo 29/10/2026: «media dalle pratiche che sono state presentate»)
  mediaPotata   la stessa media senza il 10% di valori estremi per lato (n >= 5): per controllare le medie «gonfiate»
  scostaMediana vero se media > 1,5 × mediana: i dati hanno valori anomali, da guardare prima di fidarsi della media
  mediana, p25, p75, min, max, n        la forbice delle stesse offerte
  deliberate  {n, media}                le stesse righe, solo se poi deliberate; tassoDelibera = deliberate / presentate
  albertEu    €/u con la formula di Albert (resa e materiale del catalogo, squadra, costo orario, MLC), se la fase le ha
  prezzo      il prezzo da USARE: la media delle presentate (anche con 1-2 casi, segnata); nessuna pratica = nessun prezzo
              (la formula di Albert non entra: resta solo albertEu come riferimento)
  fonte       'media presentate' | 'media (1 caso / 2 casi)' | 'nessuna pratica: prezzo da inserire a mano'
  affidabilita  verde n >= 5 · giallo 3-4 · rosso meno di 3
  qtaTipica   quantità mediana per riga

Sola lettura: legge righe.json, catalogo.json e casi-studio.json già prodotti da prezzario_estrai.py e casi_studio.py.
Uso:  python3 motore_prezzi.py        (ricalcola e scrive dati/prezzario/motore.json)
"""
import os, json, statistics, time, datetime

QUI = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(QUI, 'dati', 'prezzario')
MESI = 18
sp = lambda t: ' '.join(str(t or '').split())


def _pct(v, p):
    if not v:
        return None
    v = sorted(v); k = (len(v) - 1) * p; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def costruisci():
    with open(os.path.join(DIR, 'righe.json'), encoding='utf-8') as f:
        righe = json.load(f)
    with open(os.path.join(DIR, 'catalogo.json'), encoding='utf-8') as f:
        cat = json.load(f)
    try:
        with open(os.path.join(DIR, 'casi-studio.json'), encoding='utf-8') as f:
            F = json.load(f).get('formula') or {}
    except OSError:
        F = {}
    squadra, ora, mlc = float(F.get('squadra') or 2), float(F.get('costoOra') or 30), float(F.get('mlc') or 0.55)
    soglia = (datetime.date.today() - datetime.timedelta(days=int(MESI * 30.5))).isoformat()
    per = {}
    for r in righe:
        if not (r.get('ultima') and (r.get('qta') or 0) > 0 and (r.get('prezzo') or 0) > 0 and r.get('data', '') >= soglia and r.get('fase')):
            continue
        per.setdefault((sp(r['macrofase']), sp(r['fase'])), []).append(r)
    out = {}
    for x in cat['fasi']:
        if not x.get('fase'):
            continue
        k = (sp(x['macrofase']), sp(x['fase']))
        rr = per.get(k, [])
        pu = [r['prezzo'] / r['qta'] for r in rr]
        cu = [r['costo'] / r['qta'] for r in rr if (r.get('costo') or 0) > 0]
        de = [r['prezzo'] / r['qta'] for r in rr if r.get('deliberata')]
        resa, mat = x.get('resaAlbert') or 0, x.get('materialeAlbert') or 0
        alb = round(((1 / resa * squadra * 1.0 * ora) + mat) / (1 - mlc), 2) if resa else None
        n = len(pu)
        media = round(statistics.mean(pu), 2) if pu else None
        # 29/10/2026: i prezzi vengono dalla media delle pratiche presentate, NON dalla formula di Albert (che resta solo come riferimento)
        if n >= 3:
            prezzo, fonte = media, 'media presentate'
        elif n >= 1:
            prezzo, fonte = media, 'media (%d caso%s)' % (n, '' if n == 1 else 'i')
        else:
            prezzo, fonte = None, 'nessuna pratica: prezzo da inserire a mano'
        s = sorted(pu); taglio = max(1, int(len(s) * .1)) if len(s) >= 5 else 0
        potata = round(statistics.mean(s[taglio:len(s) - taglio]), 2) if len(s) >= 5 else None      # senza il 10% estremo per lato
        out['%s › %s' % k] = {
            'categoria': x.get('categoria', ''), 'macrofase': k[0], 'fase': k[1], 'um': x.get('um') or '',
            'n': n, 'media': media, 'mediaPotata': potata, 'costoMedio': round(statistics.mean(cu), 2) if cu else None,
            'scostaMediana': bool(media and pu and statistics.median(pu) and media / statistics.median(pu) > 1.5), 'mediana': round(statistics.median(pu), 2) if pu else None,
            'p25': round(_pct(pu, .25), 2) if pu else None, 'p75': round(_pct(pu, .75), 2) if pu else None,
            'min': round(min(pu), 2) if pu else None, 'max': round(max(pu), 2) if pu else None,
            'deliberate': {'n': len(de), 'media': round(statistics.mean(de), 2) if de else None},
            'tassoDelibera': round(len(de) / n, 2) if n else None,
            'albertEu': alb, 'prezzo': prezzo, 'fonte': fonte,
            'forbiceLarga': bool(pu and n >= 3 and _pct(pu, .75) > 3 * max(_pct(pu, .25), .01)),
            'affidabilita': 'verde' if n >= 5 else 'giallo' if n >= 3 else 'rosso',
            'qtaTipica': round(statistics.median([r['qta'] for r in rr]), 2) if rr else None,
        }
    doc = {'creato': time.strftime('%Y-%m-%dT%H:%M:%S'), 'versione': '1.0.0', 'mesi': MESI, 'dal': soglia,
           'formula': {'squadra': squadra, 'costoOra': ora, 'mlc': mlc},
           'regola': 'prezzo = media €/u delle pratiche presentate; mai la formula di Albert',
           'righeUsate': sum(len(v) for v in per.values()), 'fasi': out}
    with open(os.path.join(DIR, 'motore.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    return doc


def prezzo(macrofase, fase, doc=None):
    """€/u da usare per una fase (None se non c'è dato)"""
    if doc is None:
        with open(os.path.join(DIR, 'motore.json'), encoding='utf-8') as f:
            doc = json.load(f)
    x = doc['fasi'].get('%s › %s' % (sp(macrofase), sp(fase)))
    return x['prezzo'] if x else None


if __name__ == '__main__':
    d = costruisci()
    f = list(d['fasi'].values())
    print('motore.json: %d fasi · %d righe usate · dal %s' % (len(f), d['righeUsate'], d['dal']))
    for col in ('verde', 'giallo', 'rosso'):
        print(col, sum(1 for x in f if x['affidabilita'] == col))
    print('con prezzo:', sum(1 for x in f if x['prezzo'] is not None), '· forbice larga:', sum(1 for x in f if x['forbiceLarga']),
          '· media > 1,5×mediana:', sum(1 for x in f if x['scostaMediana']))
