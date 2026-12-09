"""v1.181.0 — Livello del cliente da 1 a 6 (6 sfumature di blu EA), decisione di Vincenzo 06/10/2026.

Migliori clienti = chi chiede più preventivi E fa deliberare. Punteggio 0–100 (pesi decisi):
  delibere 35% · tasso di delibera 20% · richieste 20% · condomini 15% · pagamenti 10%
  × freschezza (ultimo contatto oltre 12 mesi ×0,85, oltre 24 mesi ×0,7).
Livelli relativi al portafoglio (quantili), con regole di buon senso:
  1 Freddo: nessun preventivo · 2 Tiepido / 3 Collezionista: preventivi ma nessuna delibera (sotto / sopra la mediana)
  4 Promettente / 5 Fedele / 6 Partner: con delibere, per punteggio (6 = 15% migliore, 5 = 35% successivo, 4 = il resto).
Esclusi (livello 0, grigio): niente informative, chiuso – non contattare, fuori target.
Si ricalcola a ogni lista importata. Modulo puro: riceve e restituisce i clienti.
"""
import datetime
import re

NOMI = {0: 'Escluso', 1: 'Freddo', 2: 'Tiepido', 3: 'Collezionista', 4: 'Promettente', 5: 'Fedele', 6: 'Partner'}
COLORI = {0: '#C9CED8', 1: '#E3EAF8', 2: '#A9BEEA', 3: '#6E8FD6', 4: '#3D63B8', 5: '#1D3F8F', 6: '#0B1F4D'}
AZIONI = {1: 'qualificare: telefonata e nominativi', 2: 'stimolare: informativa ogni 15 giorni',
          3: 'capire perché non delibera (prezzo, assemblea, concorrenza)', 4: 'lavorare i preventivi aperti, incontro per le delibere',
          5: 'sentirlo ogni settimana', 6: 'visita mensile, prima scelta per le novità'}


def _num(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _condomini(c):
    for k in ('condominiAmministrati', 'condominiAlbert'):
        if _num(c.get(k)) > 0:
            return _num(c.get(k))
    m = re.match(r'^(\d+)\s*-\s*(\d+)$', str(c.get('fasciaCondomini') or ''))      # «01-10» -> 5
    return (int(m.group(1)) + int(m.group(2))) / 2 if m else 0


def _pratiche(c):
    m = re.search(r'(\d+)\s+pratiche', c.get('note') or '')
    return int(m.group(1)) if m else 0


def _ultimo(c):
    date = [s.get('data') for s in c.get('seguiti') or [] if s.get('data')] + [c.get('dataCrm') or '']
    date += [d.get('data') for d in c.get('delibere') or [] if d.get('data')]
    date = [d for d in date if re.match(r'^\d{4}-\d{2}-\d{2}', str(d))]
    return max(date)[:10] if date else ''


def _percentile(valori):
    """valore -> percentile 0..1 tra i valori positivi (0 resta 0)"""
    pos = sorted(v for v in valori if v > 0)
    if not pos:
        return lambda v: 0.0
    import bisect
    return lambda v: 0.0 if v <= 0 else bisect.bisect_right(pos, v) / len(pos)


def escluso(c):
    return bool((c.get('nienteInformative') or {}).get('attivo') or c.get('fuoriTarget')
                or 'chiuso' in str(c.get('statoCrm') or '').lower())


def dati(c):
    v = list(c.get('valoriCrm') or []) + [0, 0, 0, 0]
    prev, delib, fatt, inc = (_num(x) for x in v[:4])
    delib = max(delib, sum(_num(d.get('importo')) for d in c.get('delibere') or []))
    return {'prev': prev, 'delib': delib, 'fatt': fatt, 'inc': inc, 'pratiche': _pratiche(c),
            'ndelibere': len(c.get('delibere') or []), 'condomini': _condomini(c), 'ultimo': _ultimo(c)}


def calcola(clienti, oggi=None):
    oggi = oggi or datetime.date.today()
    D = {c['id']: dati(c) for c in clienti}
    p_del = _percentile([d['delib'] for d in D.values()])
    p_prev = _percentile([d['prev'] for d in D.values()])
    p_prat = _percentile([d['pratiche'] for d in D.values()])
    p_cond = _percentile([d['condomini'] for d in D.values()])
    punti = {}
    for c in clienti:
        d = D[c['id']]
        tasso = d['delib'] / d['prev'] if d['prev'] >= 3000 else (1.0 if d['delib'] > 0 else 0.0)
        richieste = max(p_prev(d['prev']), p_prat(d['pratiche']))
        pag = 0.5 if d['fatt'] <= 0 else min(1.0, d['inc'] / d['fatt']) * (1 if d['inc'] / d['fatt'] >= 0.9 else 0.6)
        s = 35 * min(1.0, p_del(d['delib']) + 0.05 * max(0, d['ndelibere'] - 1)) + 20 * min(1.0, tasso) + 20 * richieste \
            + 15 * p_cond(d['condomini']) + 10 * pag
        if d['ultimo']:
            mesi = (oggi - datetime.date.fromisoformat(d['ultimo'])).days / 30.4
            s *= 0.7 if mesi > 24 else 0.85 if mesi > 12 else 1
        punti[c['id']] = round(s, 1)
    con_prev = sorted(D[c['id']]['prev'] for c in clienti if D[c['id']]['prev'] > 0 and D[c['id']]['delib'] <= 0)
    mediana = con_prev[len(con_prev) // 2] if con_prev else 0
    deliberanti = sorted((punti[c['id']] for c in clienti if D[c['id']]['delib'] > 0 and not escluso(c)), reverse=True)
    soglia6 = deliberanti[max(0, int(len(deliberanti) * 0.15) - 1)] if deliberanti else 101
    soglia5 = deliberanti[max(0, int(len(deliberanti) * 0.50) - 1)] if deliberanti else 101
    adesso = oggi.isoformat()
    for c in clienti:
        d, s = D[c['id']], punti[c['id']]
        if escluso(c):
            n = 0
        elif d['prev'] <= 0 and d['delib'] <= 0:
            n = 1
        elif d['delib'] <= 0:
            n = 3 if d['prev'] > mediana else 2
        else:
            n = 6 if s >= soglia6 else 5 if s >= soglia5 else 4
        prima = (c.get('livelloEA') or {}).get('n')
        perche = ', '.join(x for x in (
            ('%d preventivi' % d['pratiche']) if d['pratiche'] else '',
            ('preventivato %s €' % format(int(d['prev']), ',').replace(',', '.')) if d['prev'] else 'nessun preventivo',
            ('deliberato %s € (%d%%)' % (format(int(d['delib']), ',').replace(',', '.'), round(100 * d['delib'] / d['prev']) if d['prev'] else 100)) if d['delib'] else 'nessuna delibera',
            ('%g condomini' % d['condomini']) if d['condomini'] else '',
            ('paga il %d%%' % round(100 * d['inc'] / d['fatt'])) if d['fatt'] else '',
            ('ultimo contatto %s' % d['ultimo']) if d['ultimo'] else '') if x)
        c['livelloEA'] = {'n': n, 'nome': NOMI[n], 'punteggio': s, 'perche': perche, 'azione': AZIONI.get(n, 'escluso dalle comunicazioni'),
                          'calcolato': adesso, 'prima': prima}                    # livello del calcolo precedente: la freccia ↑ ↓
    conti = {NOMI[k]: sum(1 for c in clienti if c['livelloEA']['n'] == k) for k in NOMI}
    return conti
