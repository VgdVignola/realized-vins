"""VinS Realized · NOVITÀ DELLE FONTI nella Storia del Comune (v2.59.0, 23/12/2026). Solo Python, passo «novita» del giro notturno.
Confronta sindaco, commissari, responsabili (tecnico e ragioneria), fornitore e scadenze con la notte prima e scrive ogni cambio nella
Storia del Comune (storia_comune.py). Prima volta: prende solo la fotografia. Un dato che sparisce non è un cambio: resta il valore noto.
Se in una notte cambia più di un quinto dei Comuni per la stessa voce è quasi certamente la fonte ad essersi guastata: non si scrive niente e parte un avviso.
Fotografia: dati/novita-stato.json · Uso: python3 novita_fonti.py"""
import json, os, tempfile, time
import storia_comune as ST
FILE = os.path.join(ST.DATI, 'novita-stato.json'); QUOTA = 0.2; MINIMO = 50
VOCI = {'sindaco': 'Sindaco', 'commissari': 'Commissariamento', 'tecnico': 'Responsabile ufficio tecnico', 'tesoreria': 'Responsabile ragioneria',
        'fornLuce': 'Fornitore luce', 'fineLuce': 'Scadenza contratto luce', 'fornGas': 'Fornitore gas', 'fineGas': 'Scadenza contratto gas'}


def foto(rubrica, quadro):
    """funzione pura: {ipa: {voce: testo}}; le voci senza dato non ci sono"""
    out = {}
    for c in rubrica:
        k = c.get('ruoliChiave') or {}; q = quadro.get(c['ipa']) or {}
        v = {'sindaco': (k.get('sindaco') or {}).get('nome'), 'commissari': 'commissariato' if k.get('commissari') else 'gestione ordinaria' if k.get('sindaco') else ''}
        for r in ('tecnico', 'tesoreria'): v[r] = ', '.join(sorted({ST._testo(u.get('responsabile')) for u in k.get(r) or []} - {''}))
        for cat, n in (('elettrica', 'Luce'), ('gas', 'Gas')):
            x = q.get(cat) or {}; v['forn' + n] = x.get('fornitore'); v['fine' + n] = str(x.get('fine') or '')[:10]
        out[c['ipa']] = {a: ST._testo(b) for a, b in v.items() if ST._testo(b) and 'dato mancante'[:10] not in str(b)}
    return out


def confronta(prima, dopo):
    """funzione pura: (cambi per Comune, fotografia da salvare, voci sospette)"""
    cambi, conta, noti = {}, {}, {}
    for ipa, n in dopo.items():
        v = prima.get(ipa)
        if v is None: continue
        for k, b in n.items():
            if k not in v: continue                       # dato appena trovato: si annota nella fotografia, non è una variazione
            noti[k] = noti.get(k, 0) + 1
            if v[k].casefold() != b.casefold(): cambi.setdefault(ipa, []).append((k, v[k], b)); conta[k] = conta.get(k, 0) + 1
    sospette = {k for k, n in conta.items() if n >= MINIMO and n > noti[k] * QUOTA}
    cambi = {i: [x for x in L if x[0] not in sospette] for i, L in cambi.items()}; cambi = {i: L for i, L in cambi.items() if L}
    stato = {i: dict(v) for i, v in prima.items()}
    for ipa, n in dopo.items():
        s = stato.setdefault(ipa, {})
        for k, b in n.items():
            if k not in sospette or k not in s: s[k] = b
    return cambi, stato, sospette


def _it(k, v): return '/'.join(reversed(v.split('-'))) if k.startswith('fine') and v[4:5] == '-' else v


def main():
    t0 = time.time(); leggi = lambda n: json.load(open(os.path.join(ST.DATI, n), encoding='utf-8'))      # una fonte illeggibile ferma il passo: meglio un avviso che cambi inventati
    dopo = foto(leggi('rubrica-comuni.json')['comuni'], leggi('quadro-comuni.json').get('comuni') or {})
    prima = leggi('novita-stato.json') if os.path.exists(FILE) else {}
    cambi, stato, sospette = confronta(prima, dopo)
    fd, tmp = tempfile.mkstemp(dir=ST.DATI, suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f: json.dump(stato, f, ensure_ascii=False)
    for ipa, L in cambi.items(): ST._scrivi(ipa, [ST._riga(tipo='variazione', campo='fonte-' + k, da=a, a=b, origine='fonti', testo='%s: %s → %s' % (VOCI[k], _it(k, a), _it(k, b))) for k, a, b in L])
    os.replace(tmp, FILE)
    if sospette:
        import avviso_giri as AV; AV.segna('novità delle fonti', 'Troppi cambi in una notte per: %s. Non li ho scritti: controllare la fonte.' % ', '.join(VOCI[k] for k in sorted(sospette)))
    print('novità delle fonti: %d Comuni letti, %d con cambi, %d cambi%s · %.0f s' % (len(dopo), len(cambi), sum(map(len, cambi.values())), ' · prima fotografia' if not prima else '', time.time() - t0))


if __name__ == '__main__': main()
