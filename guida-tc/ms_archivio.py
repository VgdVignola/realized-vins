#!/usr/bin/env python3
"""«Sola messa in sicurezza» del cornicione = ciò che si vede nelle pratiche in archivio.

Nelle pratiche dove il cornicione ha UNA SOLA voce, «BATTITURA MANUALE INTONACO CON TRATTAMENTO FERRI (Front + S.Corn.)», quella voce porta
tutta la messa in sicurezza (controllo con calate e picchettatura, demolizione delle parti pericolanti, spazzolatura e passivazione dei ferri con Kerakoll Geolite,
boiacca, pulizia e smaltimento) e vale 100-190 €/mq per 13-35 mq: totale tipico 2,5-3,4 mila €. Quando invece la stessa voce è solo una delle tante
di un ripristino completo, costa 10-50 €/mq. Questo script legge l'archivio (pratica.json) e scrive dati/prezzario/ms-archivio.json con la curva prezzo/quantità.

Uso:  python3 ms_archivio.py [cartella-archivio]      (default ~/Hermes/archivio-leggero; con iCloud: ~/Library/Mobile Documents/com~apple~CloudDocs/Documents/Realized S.r.l. archivio)

Log versioni (VgdV_Log)
  1.0.0  2026-10-30  Aggiunto  Prima versione: curva prezzo/quantità della sola messa in sicurezza dalle pratiche archiviate.
"""
import glob, json, math, os, statistics as st, sys, time

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/Hermes/archivio-leggero')
TESTO = ('Messa in sicurezza completa: controllo di stabilità con calate verticali e picchettatura; demolizione delle porzioni pericolanti; spazzolatura dei ferri di armatura '
         'e passivazione con Kerakoll tipo Geolite (o Kerabuild Eco Steel P); applicazione di boiacca Geolite nel contorno delle porzioni distaccate; pulizia e smaltimento dei materiali di risulta.')


def main():
    P = []
    for f in glob.glob(os.path.join(RADICE, '*', 'pratica.json')):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        cs = [c for c in d.get('commesse', []) if c.get('isLast')] or d.get('commesse', [])[-1:]
        for c in cs:
            R = c.get('OrdersOrderRowsRel', [])
            corn = [r for r in R if (r.get('descMacroPhase') or '').upper().startswith('CORNICIONE RIPRISTINO')]
            ph = [p for r in corn for p in r['OrderRowsOrderPhasesRel']]
            if not ph or not all('TRATTAMENTO FERRI' in (p.get('descPhase') or '').upper() for p in ph):
                continue
            fer = [p for p in ph if 'FRONT + S' in (p.get('descPhase') or '').upper()]
            if not fer:
                continue
            q = sum(float(p.get('qtToProduct') or 0) for p in fer); net = sum(float(p.get('priceNet') or 0) for p in fer)
            if q > 0 and net > 0:
                P.append({'pratica': d['codice'], 'mq': q, 'voce': round(net), 'euMq': round(net / q, 1)})
    if len(P) < 3:
        print('Troppe poche pratiche:', len(P)); return
    x = [math.log(p['mq']) for p in P]; y = [math.log(p['euMq']) for p in P]; mx, my = st.mean(x), st.mean(y)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sum((a - mx) ** 2 for a in x); a = my - b * mx
    u = [p['euMq'] for p in P]; t = [p['voce'] for p in P]
    out = {'creato': time.strftime('%Y-%m-%dT%H:%M:%S'), 'fonte': RADICE, 'n': len(P), 'a': round(math.exp(a), 2), 'b': round(b, 3), 'mqMin': min(p['mq'] for p in P), 'mqMax': max(p['mq'] for p in P),
           'euMqMediana': round(st.median(u), 1), 'euMqMedia': round(st.mean(u), 1), 'totaleMedio': round(st.mean(t)), 'totaleMin': min(t), 'totaleMax': max(t),
           'voce': 'BATTITURA MANUALE INTONACO CON TRATTAMENTO FERRI (Front + S.Corn.)', 'testo': TESTO, 'pratiche': sorted(P, key=lambda p: p['mq'])}
    with open(os.path.join(QUI, 'dati', 'prezzario', 'ms-archivio.json'), 'w') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('n=%d  prezzo(q) = %.1f × q^%.2f   mediana %.1f €/mq   totale %d–%d €' % (len(P), math.exp(a), b, st.median(u), min(t), max(t)))


if __name__ == '__main__':
    main()
