"""VinS Realized · Dati compatti per la mappa dei Comuni: posizione, caratteristiche, punteggio, assegnazione, ultima nota e ultima azione."""
import canale_acquisto as CA
import stato_acquisto as SA
import potenziale_epc as PE
import json, os
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
REG_DI = {'TO': 'Piemonte', 'VC': 'Piemonte', 'NO': 'Piemonte', 'CN': 'Piemonte', 'AT': 'Piemonte', 'AL': 'Piemonte', 'BI': 'Piemonte', 'VB': 'Piemonte', 'AO': 'Valle d’Aosta', 'VA': 'Lombardia', 'CO': 'Lombardia', 'SO': 'Lombardia', 'MI': 'Lombardia', 'BG': 'Lombardia', 'BS': 'Lombardia', 'PV': 'Lombardia', 'CR': 'Lombardia', 'MN': 'Lombardia', 'LC': 'Lombardia', 'LO': 'Lombardia', 'MB': 'Lombardia', 'BZ': 'Trentino-Alto Adige', 'TN': 'Trentino-Alto Adige', 'VR': 'Veneto', 'VI': 'Veneto', 'BL': 'Veneto', 'TV': 'Veneto', 'VE': 'Veneto', 'PD': 'Veneto', 'RO': 'Veneto', 'UD': 'Friuli-Venezia Giulia', 'GO': 'Friuli-Venezia Giulia', 'TS': 'Friuli-Venezia Giulia', 'PN': 'Friuli-Venezia Giulia', 'IM': 'Liguria', 'SV': 'Liguria', 'GE': 'Liguria', 'SP': 'Liguria', 'TP': 'Sicilia', 'PA': 'Sicilia', 'ME': 'Sicilia', 'AG': 'Sicilia', 'CL': 'Sicilia', 'EN': 'Sicilia', 'CT': 'Sicilia', 'RG': 'Sicilia', 'SR': 'Sicilia', 'SS': 'Sardegna', 'OT': 'Sardegna', 'NU': 'Sardegna', 'OR': 'Sardegna', 'OG': 'Sardegna', 'VS': 'Sardegna', 'CA': 'Sardegna', 'CI': 'Sardegna', 'MS': 'Toscana', 'LU': 'Toscana', 'PT': 'Toscana', 'FI': 'Toscana', 'LI': 'Toscana', 'PI': 'Toscana', 'AR': 'Toscana', 'SI': 'Toscana', 'GR': 'Toscana', 'PO': 'Toscana', 'PC': 'Emilia-Romagna', 'PR': 'Emilia-Romagna', 'RE': 'Emilia-Romagna', 'MO': 'Emilia-Romagna', 'BO': 'Emilia-Romagna', 'FE': 'Emilia-Romagna', 'RA': 'Emilia-Romagna', 'FC': 'Emilia-Romagna', 'RN': 'Emilia-Romagna', 'PU': 'Marche', 'AN': 'Marche', 'MC': 'Marche', 'AP': 'Marche', 'FM': 'Marche', 'PG': 'Umbria', 'TR': 'Umbria', 'NA': 'Campania', 'SA': 'Campania', 'CE': 'Campania', 'AV': 'Campania', 'BN': 'Campania', 'PZ': 'Basilicata', 'MT': 'Basilicata', 'CB': 'Molise', 'IS': 'Molise', 'CS': 'Calabria', 'CZ': 'Calabria', 'RC': 'Calabria', 'KR': 'Calabria', 'VV': 'Calabria', 'BA': 'Puglia', 'BT': 'Puglia', 'BR': 'Puglia', 'FG': 'Puglia', 'LE': 'Puglia', 'TA': 'Puglia', 'VT': 'Lazio', 'RI': 'Lazio', 'RM': 'Lazio', 'LT': 'Lazio', 'FR': 'Lazio', 'AQ': 'Abruzzo', 'TE': 'Abruzzo', 'PE': 'Abruzzo', 'CH': 'Abruzzo'}

def _fornitori(e, ipa, _cache={}):
    """tutti i fornitori di energia elettrica del Comune, con i riferimenti (CIG ANAC o atto trovato)"""
    if 'op' not in _cache:
        import glob as _g
        op = {}
        for f in _g.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'estrazione-opus', 'esito2_*.json')):
            try: op.update(json.load(open(f)))
            except Exception: pass
        _cache['op'] = op
    L, visti = [], {}
    for y in sorted(e.get('contratti') or [], key=lambda y: y.get('data') or '', reverse=True):
        n = (y.get('fornitore') or '').strip()
        cat, ogg = y.get('categoria'), (y.get('oggetto') or '').upper()
        if not n or 'DISTRIBUZIONE' in n.upper(): continue
        if not (cat == 'Fornitura energia elettrica' or (cat == 'Illuminazione pubblica / servizio luce' and any(w in ogg for w in ('SERVIZIO LUCE', 'FORNITURA DI ENERGIA', 'FORNITURA ENERGIA', 'COMPRENSIV')))): continue
        k = n.upper().replace('.', ' ').split()[0]
        if k in visti: visti[k]['rif'].append(y.get('cig', '')); continue
        visti[k] = {'nome': n, 'fonte': 'ANAC', 'tipo': y.get('categoria'), 'consip': bool(y.get('consip')), 'dal': y.get('data', ''), 'fine': y.get('scadenzaStimata', ''), 'rif': [y.get('cig', '')], 'url': ''}
        L.append(visti[k])
    o = _cache['op'].get(ipa) or {}
    if o.get('fornitore') and o.get('fiducia') in ('alta', 'media') and o['fornitore'].upper().replace('.', ' ').split()[0] not in visti:
        L.append({'nome': o['fornitore'], 'fonte': 'atto del Comune', 'tipo': o.get('stato_proposto', ''), 'consip': o.get('stato_proposto') == 'consip', 'dal': o.get('dal', ''), 'fine': o.get('fine', ''), 'rif': [o.get('prove', '')], 'url': (o.get('fonti') or [''])[0]})
    return L


def _j(n, d):
    try: return json.load(open(os.path.join(DATI, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, n), d)
    except Exception: return d

def mappa():
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']; G = _j('geo-comuni.json', {}); E = _j('energia-comuni.json', {}).get('comuni', {})
    P = _j('realized-pipeline.json', {}); man = _j('realized-manuali.json', {})
    st = {}
    for pr in ['NA', 'SA', 'CE', 'AV', 'BN', 'PZ', 'MT', 'CB', 'IS', 'CS', 'CZ', 'RC', 'KR', 'VV', 'BA', 'BT', 'BR', 'FG', 'LE', 'TA', 'VT', 'RI', 'RM', 'LT', 'FR', 'AQ', 'TE', 'PE', 'CH', 'PG', 'TR', 'PU', 'AN', 'MC', 'AP', 'FM', 'MS', 'LU', 'PT', 'FI', 'LI', 'PI', 'AR', 'SI', 'GR', 'PO', 'PC', 'PR', 'RE', 'MO', 'BO', 'FE', 'RA', 'FC', 'RN', 'TO', 'VC', 'NO', 'CN', 'AT', 'AL', 'BI', 'VB', 'AO', 'VA', 'CO', 'SO', 'MI', 'BG', 'BS', 'PV', 'CR', 'MN', 'LC', 'LO', 'MB', 'BZ', 'TN', 'VR', 'VI', 'BL', 'TV', 'VE', 'PD', 'RO', 'UD', 'GO', 'TS', 'PN', 'IM', 'SV', 'GE', 'SP', 'TP', 'PA', 'ME', 'AG', 'CL', 'EN', 'CT', 'RG', 'SR', 'SS', 'OT', 'NU', 'OR', 'OG', 'VS', 'CA', 'CI']:
        for r in _j(f'studio-{pr}.json', {'righe': []})['righe']: st[(pr, r['Comune'])] = r
    import monitoraggio_realized as MR
    manc = {x['ipa']: len(x['mancanti']) for x in MR.mancanti()}
    out = []
    for c in R:
        g = G.get(c['ipa'], {}); m = g.get('municipio')
        e = E.get(c['ipa'], {}); s = st.get((c['provincia'], c['nome']), {}); p = P.get(c['id'], {}); k = c['ruoliChiave']
        att = sorted(p.get('attivita', []), key=lambda a: (a.get('data', ''), a.get('ora', '')))
        fatte = [a for a in att if a.get('fatto')]; dafare = [a for a in att if not a.get('fatto')]
        try: cen = (json.load(open(os.path.join(DATI, 'rubrica-siti', c['ipa'] + '.json'))).get('centralino') or [{}])[0].get('numero', '')
        except Exception: cen = ''
        cen = (man.get(c['ipa'], {}).get('centralino') or {}).get('valore') or cen
        tec = next((u for u in k['tecnico'] if u['telefono']), (k['tecnico'] or [{}])[0])
        tt = e.get('totali') or {}
        sp = {an: (tt.get(an) or (c['energia']['siope2024'] if an == '2024' else c['energia']['siope2025'] if an == '2025' else None) or 0) for an in ('2023', '2024', '2025')}
        pc = lambda x, y: round((y / x - 1) * 100, 1) if x and y else None      # variazione % da x a y
        varia = [pc(sp['2023'], sp['2024']), pc(sp['2024'], sp['2025'])]
        vals = [sp[an] for an in ('2023', '2024', '2025')]
        s26 = (e.get('siope') or {}).get('2026') or {}; s25 = (e.get('siope') or {}).get('2025') or {}
        m26 = sorted(m for m, v in s26.items() if v); tot26 = round(sum(s26[m] for m in m26), 2) if m26 else 0
        same25 = round(sum(s25.get(m, 0) for m in m26), 2)            # 2025 negli stessi mesi del 2026, per un confronto onesto
        var26 = pc(same25, tot26) if m26 else None
        stabile = all(v > 0 for v in vals) and (max(vals) - min(vals)) / min(vals) <= 0.10      # spesa 2023-25 entro il 10% tra minimo e massimo
        out.append({'ipa': c['ipa'], 'id': c['id'], 'nome': c['nome'], 'prov': c['provincia'], 'regione': c.get('regione') or REG_DI.get(c['provincia'], ''), 'lat': (m or {}).get('lat'), 'lng': (m or {}).get('lng'),
                    'geoFonte': (m or {}).get('fonte', ''), 'indirizzo': f"{c['indirizzo']}, {c['cap']} {c['nome']}",
                    'uffici': [{'nome': v.get('ufficio', ''), 'lat': v['lat'], 'lng': v['lng']} for v in g.get('uffici', {}).values()],
                    'punteggio': (c.get('buonComune') or {}).get('punteggio', 0), 'perche': (c.get('buonComune') or {}).get('perche', []),
                    'spese': sp, 'var': varia, 'sp26': {'tot': tot26, 'mesi': len(m26), 'fino': (m26[-1] if m26 else ''), 'var': var26, 'stessiMesi25': same25}, 'stabile': stabile, 'abitanti': c['abitanti'], 'spesa24': (e.get('totali') or {}).get('2024') or c['energia']['siope2024'] or 0, 'euroAb': s.get('€/abitante 2024') or 0,
                    'fornitore': e.get('fornitoreUltimo', ''), 'fornitori': _fornitori(e, c['ipa']), 'consip': bool(e.get('consip')), 'scadenza': e.get('prossimaScadenza', ''), 'nContratti': e.get('nContrattiEE', 0), 'qualif': CA.qualifica(c['cf']), 'stAcq': SA.stato(e, c['ipa'], CA.profilo(e)['canale']), **{x: CA.profilo(e)[x] for x in ('canale', 'canaleNome', 'comeRivolgersi', 'nAffDiretti', 'maxAffDiretto', 'nConvenzioni', 'nGare', 'cuc')},
                    'commissariato': bool(k['commissari']), 'sindaco': (k['sindaco'] or (k['commissari'] or [{}])[0]).get('nome', ''),
                    'vicesindaco': (k['vicesindaco'] or {}).get('nome', ''), 'centralino': cen, 'pec': c['pec'],
                    'tecnico': {'resp': tec.get('responsabile', ''), 'tel': tec.get('telefono', ''), 'nome': tec.get('nome', '')},
                    'fatture': (lambda u: {'nome': u.get('nome', ''), 'resp': u.get('responsabile', ''), 'tel': u.get('telefono') or u.get('telResponsabile') or '',
                                           'mail': u.get('mailResponsabile') or u.get('mail') or '', 'pec': u.get('pec', '')})(
                        next((u for u in (k.get('fatture') or []) + (k.get('tesoreria') or []) if u.get('telefono') or u.get('telResponsabile')), None)
                        or ((k.get('fatture') or []) + (k.get('tesoreria') or []) or [{}])[0]),
                    'mancanti': manc.get(c['ipa'], 0), 'fase': p.get('fase', 'da_contattare'), 'assegnato': p.get('assegnato', ''),
                    'prossima': p.get('prossima', ''), 'nota': p.get('note', ''),
                    'ultimaAzione': fatte[-1] if fatte else None, 'prossimaAzione': dafare[0] if dafare else None})
    VA = _j('verifica-acquisto.json', {})
    for x in out:
        v = VA.get(x['ipa'])
        if v: x['va'] = {'stato': v['stato'], 'fine': v.get('fineCopertura', ''), 'passi': v.get('passi', [])[:4]}
    # 26/11/2026 — stAcq (colori, filtri, elenco, agente) allineato alla verifica aggiornata (verifica_acquisto.py)
    for x in out:
        st = (x.get('va') or {}).get('stato', '')
        if not st: continue
        a = dict(x.get('stAcq') or {})
        if st == 'salv_confermata': a['salv'] = 'confermata'
        elif st.startswith('salv_'): a['salv'] = 'probabile'
        elif a.get('salv') in ('confermata', 'probabile'): a['salv'] = 'no'
        if st == 'consip': a['consip'] = 'attuale'
        elif st == 'uscito_consip': a['consip'] = 'passato'
        a['parziale'] = st == 'dati_insufficienti'
        a['libero'] = st in ('proprio', 'regionale', 'convenzione', 'uscito_convenzione', 'energia_canone')
        a['verifica'] = st; x['stAcq'] = a
    # 26/11/2026 — stato finanziario (Corte dei conti, delib. 15/2026, dati al 31/12/2025): dissesto / riequilibrio / normale
    import dissesto_comuni as DC
    SF = _j('stato-finanziario-comuni.json', {})
    for x in out:
        f = SF.get((x['regione'] or '') + '|' + DC.norm(x['nome']))
        x['fin'] = {'stato': f['stato'], 'anno': f.get('anno'), 'patto': f.get('patto', False)} if f else {'stato': 'normale'}
    for x in out: x['epc'] = PE.valuta(x)
    MESI = ['', 'gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic']
    mm = lambda d: (MESI[int(str(d)[5:7])] + ' ' + str(d)[:4]) if d and len(str(d)) >= 7 else '—'
    EJ = _j('energia-comuni.json', {}); QJ = _j('anac-qualificazione.json', {}); RJ = _j('rubrica-comuni.json', {})
    agg = [{'dato': 'Spesa energia (SIOPE)', 'mese': mm(EJ.get('siopeFinoA')), 'nota': 'pagamenti fino a'},
           {'dato': 'Contratti / come compra (ANAC CIG)', 'mese': mm(EJ.get('creato')), 'nota': 'CIG 2023–2025, letti'},
           {'dato': 'Qualificazione ANAC', 'mese': mm(QJ.get('letto')), 'nota': 'elenco SA qualificate, scaricato'},
           {'dato': 'Uffici e referenti (Indice PA)', 'mese': mm(RJ.get('creato') or RJ.get('aggiornato') or max((c.get('aggiornatoIPA') or '' for c in R), default='')), 'nota': ''},
           {'dato': 'Sindaci e commissari (Min. Interno)', 'mese': mm(max(((c.get('organi') or [{}])[0].get('inCarica') or '' for c in R), default='')), 'nota': 'ultimo insediamento'}]
    # v1.93.0: salvaguardia A/B/C (dati/salvaguardia-comuni.json, aggiornato il lunedì e il giovedì)
    _SG = (_j('salvaguardia-comuni.json', {}) or {}).get('comuni') or {}
    for o in out:
        x = _SG.get(o['ipa'])
        if x: o['sgv'] = {'g': x['gruppo'], 'ev': x['evidenza'], 'e': x.get('esercente2025_26'), 'e27': x.get('esercente2027_28'), 'cambia': x.get('cambia2027'), 'att': (x.get('atto') or {}).get('link')}
    # v1.95.0: completezza dei dati (dati/anagrafe-comuni.json)
    _AN = (_j('anagrafe-comuni.json', {}) or {}).get('comuni') or {}
    for o in out:
        x = _AN.get(o['ipa'])
        if x: o['cmp'] = {'p': x['punteggio'], 'l': x['livello'], 'm': x['motivoPrincipale'], 'a': x['azionePrincipale'], 'ar': x['areaPrincipale'], 'me': x['metodoPrincipale']}
    # v2.16.0: soggetto aggregatore, € per abitante e contratto elettrico con le date (quadro_comuni.py → dati/quadro-comuni.json)
    try:
        import quadro_comuni as QC
        for o in out:
            q = QC.per_comune(o['ipa'])
            if not q: continue
            k = q.get('elettrica') or {}; a_ = q['aggregatore']
            o['agg'] = {'s': a_['stato'], 'n': a_['ente'], 'cs': a_['consip'], 'conv': bool(k.get('convenzionato')), 'tipo': k.get('tipo') or 'dato mancante',
                        'forn': k.get('fornitore') or 'dato mancante', 'ini': k.get('inizio') or 'dato mancante', 'fine': k.get('fine') or 'dato mancante', 'g': k.get('giorni'), 'liv': k.get('livello') or ''}
            o['eurAbQ'] = q['spesa']['euroAb'] or 0; o['pctCorr'] = q['spesa']['pctCorrente']
            if not o.get('abitanti') and q.get('abitanti'): o['abitanti'] = q['abitanti']
    except Exception as ex:
        print('quadro dei Comuni non letto:', ex)
    return {'aggiornamenti': agg, 'comuni': out, 'colleghi': _j('realized-colleghi.json', {}).get('elenco', []), 'partenza': {'nome': 'Realized · Centro Direzionale Isola G8', 'lat': 40.8597, 'lng': 14.2822}}
