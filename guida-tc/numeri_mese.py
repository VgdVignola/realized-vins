"""VinS Realized · NUMERI DEL MESE (v2.61.0, 23/12/2026). Solo lettura.
Per ogni mese quanti Comuni passano da chiamata a risposta, incontro, bollette, offerta e firma, e perché si fermano.
Si contano i COMUNI, una volta per mese e per passo: la stessa telefonata scritta in due archivi vale uno.
Fonti: Storia del Comune, «＋ Attività», pratica, Comuni del mese, note del Diario. API: /api/numeri-mese"""
import datetime, os
PASSI = [('chiamati', 'Chiamati'), ('risposto', 'Hanno risposto'), ('incontri', 'Incontrati'), ('bollette', 'Bollette ricevute'), ('offerte', 'Analisi presentata'), ('firme', 'Firmati')]
DA_FASE = {'incontro': None, 'documenti': 'bollette', 'analisi': 'offerte', 'atto': None, 'attivo': 'firme'}      # «incontro» vuol dire anche solo fissato: si conta quando è avvenuto
NO = ('non_risponde', 'numero_errato', 'segreteria')


def passi_di(att, righe, pratica, mesi, note, ipa):
    """funzione pura: {(mese, passo)} e {mese: motivo dello stop} di un Comune"""
    S, stop = set(), {}
    def metti(data, *p):
        if data and data <= datetime.date.today().isoformat(): S.update((data[:7], x) for x in p)
    def azione(data, tipo, esito=''):
        t = str(tipo or '').lower()
        if 'telefonata' in t: metti(data, 'chiamati', *(() if not esito or esito in NO else ('risposto',)))
        elif 'incontro' in t or 'sopralluogo' in t: metti(data, 'incontri')
        elif 'documenti' in t: metti(data, 'bollette')
        elif 'analisi' in t: metti(data, 'offerte')
    for e in att or []: azione(e.get('data'), e.get('tipo'), e.get('esito'))
    for r in righe:
        if r.get('campo') == 'fase':
            if DA_FASE.get(r.get('a')): metti(r.get('data'), DA_FASE[r['a']])
        elif r.get('origine') != 'fonti': azione(r.get('data'), r.get('tipo'), r.get('esito'))
    for a in (pratica or {}).get('attivita') or []:
        if a.get('fatto') is not False: azione(a.get('data'), a.get('tipo'))
    for s in (pratica or {}).get('storia') or []:
        if DA_FASE.get(s.get('a')): metti(s.get('data'), DA_FASE[s['a']])
    for n in note: azione(n.get('data'), n.get('tipo'))
    for M in mesi.values():
        r = (M.get('comuni') or {}).get(ipa) or {}
        for s in r.get('storia') or []:
            ev = str(s.get('evento') or '')
            if ev.startswith('fase 3 chiusa'): metti(s.get('data'), 'incontri')
            if ev.startswith('fase 4 chiusa'): metti(s.get('data'), 'firme')
            if ev.startswith('stop'): stop[str(s.get('data'))[:7]] = s.get('esito') or 'senza motivo'
    return S, stop


def calcola(clienti, quanti=6):
    import comuni_mese as CM, diario_realized as DR, oggi_comuni as OC, storia_comune as ST
    A = OC._attivita(clienti); P = ST._j('realized-pipeline.json', {}) or {}; mesi = CM._carica()['mesi']; N = {}
    for n in DR.carica():
        for i in n.get('comuni') or []: N.setdefault(i, []).append(n)
    file = [f[:-6] for f in os.listdir(ST.DIR) if f.endswith('.jsonl')] if os.path.isdir(ST.DIR) else []
    tutti = set(A) | set(N) | set(file) | {k[7:] for k in P if k.startswith('pr-ipa-')} | {i for M in mesi.values() for i in M.get('comuni') or {}}
    oggi = datetime.date.today(); L = []; a, m = oggi.year, oggi.month
    for _ in range(quanti): L.append('%d-%02d' % (a, m)); a, m = (a - 1, 12) if m == 1 else (a, m - 1)
    out = {x: {'mese': x, 'stop': {}, **{k: 0 for k, _ in PASSI}} for x in L}
    for ipa in tutti:
        S, stop = passi_di((A.get(ipa) or {}).get('eventi'), ST.righe(ipa), P.get('pr-ipa-' + ipa), mesi, N.get(ipa, []), ipa)
        for M, k in S:
            if M in out: out[M][k] += 1
        for M, t in stop.items():
            if M in out: out[M]['stop'][t] = out[M]['stop'].get(t, 0) + 1
    return {'passi': PASSI, 'mesi': [out[x] for x in L]}
