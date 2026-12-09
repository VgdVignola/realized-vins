"""VinS Realized · Analisi per la SCHEDA PRELIMINARE del Comune (v1.31.0, 30/11/2026). Solo regole Python, ogni esito con le prove.
Decisioni di Vincenzo 30/11:
 - «sopra i parametri di salvaguardia»: confronto con la salvaguardia (PUN + parametro Ω dell'esercente, Acquirente Unico) E con il prezzo Consip;
 - semaforo pagamenti SIOPE: 🔴 meno di 6 mesi pagati su 12 oppure picchi oltre 3 volte la media;
 - rifasamento: LED, pompaggi, depuratori, fotovoltaico, edifici nuovi/pompe di calore, colonnine di ricarica (e simili) come segnali;
 - lo studio pre-incontro sta DENTRO la scheda.
I risultati sono indizi da verificare con il Comune: mai presentati come fatti."""
import json, os, re, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
PAR_F = os.path.join(D, 'parametri-salvaguardia.json')
PAR_BASE = {
    '_fonte': 'Acquirente Unico, esito procedure salvaguardia (fonti-ufficiali/salvaguardia-acquirente-unico/): 2025-2026 pubblicato il 25/11/2024, 2027-2028 il 25/11/2026',
    'bienni': {
        '2025-2026': {'Liguria, Piemonte, Valle d’Aosta': ['ENEL Energia', 11.89], 'Lombardia, Trentino-Alto Adige': ['HERA COMM', 9.73], 'Veneto, Emilia-Romagna, Friuli-Venezia Giulia': ['HERA COMM', 11.71],
                      'Marche, Toscana, Sardegna': ['HERA COMM', 9.42], 'Lazio, Umbria': ['HERA COMM', 8.86], 'Campania, Abruzzo': ['HERA COMM', 11.26], 'Puglia, Molise, Basilicata': ['ENEL Energia', 20.09],
                      'Calabria': ['HERA COMM', 16.82], 'Sicilia': ['', 12.36]},
        '2027-2028': {'Liguria, Piemonte, Valle d’Aosta': ['A2A Energia', 9.86], 'Lombardia, Trentino-Alto Adige': ['HERA COMM', 8.59], 'Veneto, Emilia-Romagna, Friuli-Venezia Giulia': ['HERA COMM', 9.51],
                      'Marche, Toscana, Sardegna': ['HERA COMM', 9.29], 'Lazio, Umbria': ['HERA COMM', 7.11], 'Campania, Abruzzo': ['HERA COMM', 8.68], 'Puglia, Molise, Basilicata': ['A2A Energia', 19.87],
                      'Calabria': ['', 18.94], 'Sicilia': ['', 11.40]}},
    'consip_spread_eur_mwh': None,          # [DA INSERIRE] spread/maggiorazione della convenzione Consip EE in vigore per il lotto: senza, il confronto Consip non si calcola
    'prezzo_medio_eur_kwh': [0.22, 0.32],   # [IPOTESI] costo medio totale €/kWh per stimare i kWh dalla spesa SIOPE (range)
}
RIF_RX = re.compile(r'\bLED\b|illuminazione pubblica|relamping|fotovoltaic|pompaggi|stazion\w* di sollevamento|pompa|depurat|piscin|impiant\w* sportiv|palestr|pompe? di calore|'
                    r'colonnin|ricarica|nuov\w* (scuola|edificio|plesso)|efficientament|cabina|trasformator|rifasament|energia reattiva|comunit\w* energetic|\bCER\b', re.I)
OBIEZIONI = {'consip': ('«Siamo già in Consip»', 'Bene, è il punto di partenza: verifichiamo che bollette e condizioni siano coerenti con la convenzione e seguiamo la scadenza.'),
             'budget': ('«Non abbiamo budget»', 'Per l’incarico di affiancamento non c’è un costo diretto per l’Ente.'),
             'gia': ('«Abbiamo già chi ci segue»', 'Lavoriamo affiancando gli uffici: un controllo indipendente delle bollette di solito trova voci da correggere (potenze, reattiva, IVA).'),
             'tempo': ('«Non abbiamo tempo»', 'Ci serve solo una bolletta per tipo di utenza e l’elenco POD: il resto lo facciamo noi.')}


def parametri():
    try: P = json.load(open(PAR_F))
    except Exception:
        P = PAR_BASE; json.dump(P, open(PAR_F, 'w'), ensure_ascii=False, indent=1)
    return P


def omega(regione, anno=None):
    anno = anno or datetime.date.today().year; b = '2025-2026' if anno <= 2026 else '2027-2028'
    r = (regione or '').lower().replace('’', "'")
    for area, (soc, om) in parametri()['bienni'][b].items():
        if any(x.strip().lower().replace('’', "'")[:6] in r for x in area.split(',')) and r: return {'biennio': b, 'area': area, 'esercente': soc, 'omega': om}
    return None


def stato(VA, contr):
    """Consip e Salvaguardia: SÌ / NO / FORSE con prove"""
    st = VA.get('stato', '') or 'dati_insufficienti'; prove = list((VA.get('passi') or [])[:3])
    cons_attivi = [x for x in contr if x.get('consip') and (x.get('scadenzaStimata') or '9') >= datetime.date.today().isoformat()[:7]]
    C = {'consip': 'SÌ', 'regionale': 'NO (centrale regionale)', 'convenzione': 'SÌ', 'uscito_consip': 'FORSE (uscito, rinnovo non trovato)', 'uscito_convenzione': 'FORSE',
         'proprio': 'NO', 'salv_confermata': 'NO', 'salv_probabile': 'FORSE', 'salv_molto_probabile': 'NO (probabile)', 'energia_canone': 'NO (energia nel canone)', 'dati_insufficienti': 'FORSE'}.get(st, 'FORSE')
    S = {'salv_confermata': 'SÌ', 'salv_molto_probabile': 'FORSE (molto probabile)', 'salv_probabile': 'FORSE', 'uscito_consip': 'FORSE', 'uscito_convenzione': 'FORSE',
         'consip': 'NO', 'convenzione': 'NO', 'regionale': 'NO', 'proprio': 'NO', 'energia_canone': 'NO', 'dati_insufficienti': 'FORSE'}.get(st, 'FORSE')
    if cons_attivi and C.startswith('FORSE'): C = 'SÌ'; prove.append('CIG Consip in corso: ' + ', '.join(x.get('cig', '') for x in cons_attivi[:3]))
    return {'consip': C, 'salvaguardia': S, 'statoVerifica': st, 'fine': VA.get('fine', ''), 'prove': prove}


def regolarita(S):
    """pagamenti SIOPE luce degli ultimi 12 mesi: mesi pagati, picchi, segnali di salvaguardia"""
    oggi = datetime.date.today(); mesi = []
    y, m = oggi.year, oggi.month
    for _ in range(12):
        m -= 1
        if m == 0: m, y = 12, y - 1
        mesi.append('%d-%02d' % (y, m))
    mesi = sorted(mesi); val = [float((S.get(k) or {}).get('luce', 0) or 0) for k in mesi]
    pagati = sum(1 for v in val if v > 0); media = (sum(val) / pagati) if pagati else 0; picco = max(val) if val else 0
    zeri_poi_picco = sum(1 for i in range(1, len(val)) if val[i - 1] == 0 and media and val[i] > 2 * media)
    sem = '🔴' if (pagati < 6 or (media and picco > 3 * media)) else ('🟡' if (pagati < 10 or zeri_poi_picco) else '🟢')
    note = []
    if pagati < 6: note.append('solo %d mesi pagati su 12' % pagati)
    if media and picco > 3 * media: note.append('picco di € %.0f (oltre 3 volte la media)' % picco)
    if zeri_poi_picco: note.append('%d volte mesi a zero seguiti da un pagamento grosso (più fatture insieme)' % zeri_poi_picco)
    if not any(val): note = ['nessun pagamento luce SIOPE negli ultimi 12 mesi (dato mancante o pagamenti tramite altro ente)']; sem = '⚪'
    return {'semaforo': sem, 'mesiPagati': pagati, 'media': media, 'picco': picco, 'note': note, 'mesi': mesi, 'valori': val,
            'indizioSalvaguardia': sem == '🔴' or zeri_poi_picco > 0}


def sopra_parametri(S, regione, salv):
    """stima a RANGE di quanto si paga in più in salvaguardia: vs PUN (parametro Ω) e vs Consip (se lo spread è inserito)"""
    o = omega(regione); P = parametri()
    spesa12 = sum(float((v or {}).get('luce', 0) or 0) for k, v in sorted(S.items())[-12:] if isinstance(v, dict))
    if not o or not spesa12: return {'applicabile': False, 'nota': 'mancano regione o spesa SIOPE'}
    lo, hi = P['prezzo_medio_eur_kwh']; mwh = (spesa12 / hi / 1000, spesa12 / lo / 1000)
    r = {'applicabile': salv.startswith(('SÌ', 'FORSE')), 'spesa12': spesa12, 'mwh': mwh, 'omega': o,
         'extraPUN': (mwh[0] * o['omega'], mwh[1] * o['omega'])}
    sp = P.get('consip_spread_eur_mwh')
    r['extraConsip'] = (mwh[0] * (o['omega'] - sp), mwh[1] * (o['omega'] - sp)) if sp is not None else None
    r['semaforo'] = '🔴' if r['applicabile'] and salv.startswith('SÌ') else ('🟡' if r['applicabile'] else '🟢')
    return r


def rifasamento(op, atti):
    segn = []
    for o in op:
        if RIF_RX.search(o.get('titolo') or ''): segn.append(('CUP ' + o.get('id', ''), (o.get('titolo') or '')[:120], o.get('anno', '')))
    for a in atti:
        if RIF_RX.search(a.get('oggetto') or ''): segn.append(('atto n. %s' % (a.get('numero') or 's.n.'), (a.get('oggetto') or '')[:120], a.get('data_iso') or a.get('data') or ''))
    reattiva = [s for s in segn if re.search(r'rifasament|reattiva', s[1], re.I)]
    return {'esito': 'PRESENTE NEGLI ATTI' if reattiva else ('PROBABILE (da verificare in bolletta)' if segn else '—'), 'segnali': segn[:15]}


def ganci(st, reg, sopra, rif, meta, var, fine):
    """ganci in ordine di forza: (titolo, prova, domanda)"""
    G = []
    if st['salvaguardia'].startswith('SÌ'): G.append((9, 'In salvaguardia: regime più caro del mercato', 'verifica acquisto + pagamenti', 'Da quando siete serviti in salvaguardia? Avete in programma l’adesione a una convenzione?'))
    if meta.get('segnali', {}).get('debiti_fuori_bilancio'): G.append((8, 'Debiti fuori bilancio per energia negli atti', 'albo pretorio', 'Le fatture energia arrivano in ritardo o con conguagli? Chi le controlla prima del pagamento?'))
    if reg['indizioSalvaguardia']: G.append((7, 'Pagamenti SIOPE irregolari (%s)' % '; '.join(reg['note']), 'SIOPE+', 'Ci sono state difficoltà nei pagamenti o cambi di fornitore nell’ultimo anno?'))
    if st['salvaguardia'].startswith('FORSE'): G.append((6, 'Possibile salvaguardia (nessun contratto di fornitura trovato)', 'verifica acquisto', 'Come acquistate oggi l’energia elettrica: Consip, contratto vostro o salvaguardia?'))
    if fine and fine <= (datetime.date.today() + datetime.timedelta(days=365)).isoformat()[:7]: G.append((6, 'Contratto/convenzione in scadenza (%s)' % fine, 'ANAC / atti', 'Avete già pensato al rinnovo? Chi segue la procedura?'))
    if var is not None and var > 15: G.append((5, 'Spesa 2026 in aumento del %+.0f%% sul 2025' % var, 'SIOPE+', 'Avete notato l’aumento delle bollette? Sapete da quali utenze arriva?'))
    if rif['segnali']: G.append((4, 'Progetti che richiedono verifica di rifasamento / energia reattiva (%d)' % len(rif['segnali']), 'OpenCUP / atti', 'Dopo i lavori (LED, pompe, fotovoltaico) avete controllato in bolletta le penali di energia reattiva?'))
    if meta.get('segnali', {}).get('contenzioso'): G.append((4, 'Contenzioso con fornitori di energia negli atti', 'albo pretorio', 'Il contenzioso con il fornitore è chiuso? Possiamo aiutarvi a verificare gli importi?'))
    if st['consip'].startswith('SÌ'): G.append((3, 'In Consip: controllo di coerenza delle bollette con la convenzione', 'ANAC', 'Chi verifica che le bollette applichino davvero le condizioni Consip?'))
    G.append((1, 'Controllo bollette e potenze (bill audit)', 'brochure', 'Ci può far avere una bolletta di luce e una di gas e l’elenco dei POD?'))
    G.sort(key=lambda g: -g[0]); return [g[1:] for g in G]


_REG = {}
def regione_di(c):
    """regione del Comune: dalla rubrica o dal codice ISTAT della provincia (tabella prefissi di scarica_anac_regione.py)"""
    if c.get('regione'): return c['regione']
    if not _REG:
        import ast
        t = open(os.path.join(QUI, 'scarica_anac_regione.py')).read(); i = t.index('PREFISSI = {') + len('PREFISSI = '); j = t.index('}', i) + 1
        P = ast.literal_eval(t[i:j]); NOMI = {'campania': 'Campania', 'basilicata': 'Basilicata', 'molise': 'Molise', 'calabria': 'Calabria', 'puglia': 'Puglia', 'lazio': 'Lazio', 'abruzzo': 'Abruzzo',
                                              'umbria': 'Umbria', 'marche': 'Marche', 'toscana': 'Toscana', 'emilia': 'Emilia-Romagna', 'piemonte': 'Piemonte', 'valledaosta': 'Valle d’Aosta', 'lombardia': 'Lombardia',
                                              'trentino': 'Trentino-Alto Adige', 'veneto': 'Veneto', 'friuli': 'Friuli-Venezia Giulia', 'liguria': 'Liguria', 'sicilia': 'Sicilia', 'sardegna': 'Sardegna'}
        for k, v in P.items():
            if k in NOMI:
                for p in ((v,) if isinstance(v, str) else v): _REG[p] = NOMI[k]
    return _REG.get(str(c.get('istat') or '').zfill(6)[:3], '')
