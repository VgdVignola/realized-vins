"""VinS Realized · Radar avvisi per il NUOVO FORNITORE di energia elettrica (Italia).
Costruisce dati/radar-gare.json unendo: (1) gli atti degli albi/archivi già estratti (dati/atti-albo, dati/atti-energia) classificati per procedura
(manifestazione di interesse, avviso, indagine di mercato, procedura negoziata, RdO/trattativa MePA, gara/bando, determina a contrarre, Consip);
(2) le segnalazioni dei siti dei Comuni e di TED (dati/gare-energia.json). Ogni voce ha posizione, link, date, importo, CIG e stato
(attiva = scadenza futura; recente = pubblicata da meno di 60 giorni senza scadenza letta; storica). Solo regole Python, nessun modello di linguaggio.
Uso: python3 radar_gare.py [giorni_storico=240]"""
import os, re, sys, json, glob, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OUT = os.path.join(DATI, 'radar-gare.json')
OGGI = datetime.date.today()
CAMPANIA = {'NA', 'SA', 'AV', 'BN', 'CE'}


def regione(c):
    return c.get('regione') or ('Campania' if c.get('provincia') in CAMPANIA else '')
FORTI = [('Manifestazione di interesse', r'manifestazion\w* (?:di )?interesse'), ('Avviso pubblico', r'avviso (?:pubblico|esplorativo)|avviso di (?:indagine|gara)'),
         ('Indagine di mercato', r'indagine (?:di )?mercato'), ('Procedura negoziata', r'procedura negoziata'),
         ('RdO / Trattativa MePA', r'\brdo\b|richiesta di offerta|trattativa (?:diretta|mepa)|\bmepa\b'), ('Gara / Bando', r'\bgara\b|bando|procedura aperta|lettera di invito'),
         ('Determina a contrarre', r'a contrarre'), ('Adesione convenzione Consip', r'adesione (?:alla )?convenzione|convenzione consip.{0,40}(?:adesione|attivazione|nuova)|nuova convenzione')]
DEBOLI = [('Consip (menzione)', r'consip'), ('Affidamento', r'affidamento|aggiudicazione|nomina del fornitore|nuovo fornitore')]
EE = re.compile(r'energia elettrica|fornitura (?:di )?(?:energia|elettric)|fornitore (?:di )?energia|utenze elettriche|\bpod\b|punti di prelievo|somministrazione (?:di )?energia|illuminazione pubblica.*fornitura', re.I)
NO = re.compile(r'liquidazion|pagament|fattur|contatore|bonus|contributo|rimborso|integrazione dell.impegno|attivazione n|sospension|interruzion|guasti|volture?\b|subentro', re.I)
EURO = re.compile(r'(?:€|euro|eur)\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{1,2})?)|([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{1,2})?)\s*(?:€|euro)', re.I)
CIG = re.compile(r'\bCIG[\s:.nN°-]*([0-9A-Z]{10})\b'); SCAD = re.compile(r'(?:scadenz\w*|entro (?:il|le ore)|termine)[^0-9]{0,40}(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})', re.I)


def tipo_di(t):
    for n, rx in FORTI:
        if re.search(rx, t, re.I): return n, True
    for n, rx in DEBOLI:
        if re.search(rx, t, re.I): return n, False
    return None, False


def importo(t):
    v = []
    for m in EURO.finditer(t or ''):
        try: v.append(float((m.group(1) or m.group(2)).replace('.', '').replace(',', '.')))
        except Exception: pass
    v = [x for x in v if x >= 1000]
    return max(v) if v else None


def data_it(t):
    m = re.search(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})', t or '')
    if not m: return ''
    a = int(m.group(3)); a = a + 2000 if a < 100 else a
    try: return datetime.date(a, int(m.group(2)), int(m.group(1))).isoformat()
    except Exception: return ''


def stato_di(scad, pub):
    if scad: return 'attiva' if scad >= OGGI.isoformat() else 'scaduta'
    if pub and (OGGI - datetime.date.fromisoformat(pub)).days <= 60: return 'recente'
    return 'storica'


def main():
    giorni = int(sys.argv[1]) if len(sys.argv) > 1 else 240
    da = (OGGI - datetime.timedelta(days=giorni)).isoformat()
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    G = json.load(open(os.path.join(DATI, 'geo-comuni.json')))
    def pos(ipa):
        m = (G.get(ipa) or {}).get('municipio') or {}
        return m.get('lat'), m.get('lng')
    voci = {}
    for p in glob.glob(os.path.join(DATI, 'atti-albo', '*.json')) + glob.glob(os.path.join(DATI, 'atti-energia', '*.json')):
        ipa = os.path.basename(p)[:-5]
        try: d = json.load(open(p))
        except Exception: continue
        for a in (d.get('atti', []) if isinstance(d, dict) else d):
            if not isinstance(a, dict): continue
            o = a.get('oggetto') or ''; di = a.get('data_iso') or ''
            if not (len(di) == 10 and di >= da) or not EE.search(o): continue
            tp, forte = tipo_di(o)
            if not tp or (NO.search(o) and tp not in ('Manifestazione di interesse', 'Avviso pubblico', 'Determina a contrarre', 'Indagine di mercato')) or (not forte and 'contrarre' not in o.lower() and not re.search(r'nuovo fornitore|nomina', o, re.I)): continue
            if NO.search(o) and tp in ('Affidamento', 'Consip (menzione)'): continue
            if tp == 'Consip (menzione)' and 'contrarre' not in o.lower(): continue
            c = R.get(ipa, {}); lat, lng = pos(ipa)
            m = SCAD.search(o); scad = data_it('%s/%s/%s' % m.groups()) if m else ''
            k = f"albo:{ipa}:{a.get('fonte')}:{a.get('numero')}:{di}"
            voci[k] = {'id': k, 'origine': 'albo/archivio', 'ipa': ipa, 'ente': c.get('nome') or ipa, 'regione': regione(c), 'provincia': c.get('provincia') or '', 'lat': lat, 'lng': lng,
                       'tipo': tp, 'titolo': o[:300], 'link': a.get('url_elenco') or c.get('sito') or '', 'numero': a.get('numero'), 'pubblicato': di, 'scadenza': scad,
                       'importo': importo(o) or a.get('spesa') if isinstance(a.get('spesa'), (int, float)) else importo(o), 'cig': (CIG.findall(o) or [''])[0] or ((a.get('cig') or [''])[0] if isinstance(a.get('cig'), list) and a.get('cig') else ''),
                       'stato': stato_di(scad, di), 'fonte_dati': a.get('fonte')}
    try: A = json.load(open(os.path.join(DATI, 'gare-energia.json')))['gare']
    except Exception: A = {}
    for k, g in A.items():
        if g.get('fonte') == 'sito' and not g.get('pertinente'): continue
        dt = g.get('dettaglio') or {}; ipa = g.get('ipa') or ''; c = R.get(ipa, {}); lat, lng = pos(ipa)
        t = g.get('titolo') or ''; tp, _ = tipo_di(t + ' ' + ' '.join(dt.get('procedura') or []))
        if g.get('fonte') == 'TED':
            scad = (g.get('scadenza_offerte') or '')[:10]; pub = (g.get('pubblicato') or '')[:10]; imp = g.get('valore_eur'); cg = ''
            ente = g.get('ente'); reg = ''; prov = ''; tp = tp or 'Gara europea (TED)'
        else:
            scad = dt.get('scadenza') or (data_it(g.get('scadenza_offerte')) if g.get('scadenza_offerte') else ''); pub = (g.get('primaVolta') or '')[:10]
            imps = dt.get('importi') or []; imp = max(imps) if imps else importo(t); cg = (dt.get('cig') or [''])[0]
            ente = g.get('ente') or c.get('nome'); reg = regione(c); prov = c.get('provincia') or ''; tp = tp or 'Avviso dal sito del Comune'
        voci['gara:' + k] = {'id': 'gara:' + k, 'origine': 'TED' if g.get('fonte') == 'TED' else 'sito del Comune', 'ipa': ipa, 'ente': ente, 'regione': reg, 'provincia': prov, 'lat': lat, 'lng': lng, 'tipo': tp,
                             'titolo': t[:300], 'link': g.get('link') or '', 'pubblicato': pub, 'scadenza': scad, 'importo': imp, 'cig': cg, 'stato': stato_di(scad, pub),
                             'fonte_dati': g.get('fonte')}
    try:                                                  # v1.68.0: date e importo verificati sulla pagina dell'avviso (radar_atti.py)
        import radar_atti
        radar_atti.applica(list(voci.values()))
        for x in voci.values():
            if x.get('origine') == 'sito del Comune' or x.get('nota_termine'): x['stato'] = stato_di(x.get('scadenza') or '', x.get('pubblicato') or '')
    except Exception as e: print('verifiche non applicate:', e)
    lista = sorted(voci.values(), key=lambda x: ({'attiva': 0, 'recente': 1, 'scaduta': 2, 'storica': 3}[x['stato']], x['scadenza'] or '9', x['pubblicato'] or ''), reverse=False)
    json.dump({'aggiornato': datetime.datetime.now().isoformat(timespec='minutes'), 'giorni': giorni, 'voci': lista}, open(OUT, 'w'), ensure_ascii=False)
    import collections
    print(len(lista), 'voci;', dict(collections.Counter(x['stato'] for x in lista)), '; per tipo', dict(collections.Counter(x['tipo'] for x in lista).most_common(8)))


if __name__ == '__main__':
    main()
