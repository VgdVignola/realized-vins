"""VinS Realized · ANAGRAFE UNICA DEI COMUNI ITALIANI: per ogni Comune quali dati abbiamo, se completi, perché mancano e cosa fare (v1.95.0, 07/12/2026).
Solo Python, nessun modello di linguaggio. Legge i dati già presenti, non scarica nulla e non modifica le altre fonti.

Per ogni Comune e per ogni area:  ✅ completo · 🟡 parziale · ❌ assente · ⚪ non applicabile
Aree (peso nel punteggio 0-100): albo pretorio 25, contratti luce ANAC 20, spesa SIOPE 15, durate dei contratti 15, verifica Consip 10,
pagamenti in trasparenza 10, anagrafica (sito, PEC, abitanti) 5.
Per ogni area mancante: MOTIVO (perché manca) e AZIONE (come si recupera: script, nuovo lettore, a mano, lettura assistita, fonte indiretta).
Priorità per il lavoro a mano: abitanti, spesa per la luce, gruppo salvaguardia, regioni prioritarie (Campania, Basilicata, Molise).

Scrive: dati/anagrafe-comuni.json (letto da mappa, scheda, giri) e studi/AAAA-MM-GG_Anagrafe-Comuni-Italia.xlsx
         dati/anagrafe-storico.json (un riepilogo a ogni calcolo: così si vede quanti Comuni migliorano)
Uso: python3 anagrafe_comuni.py [--senza-xlsx]"""
import json, os, glob, sys, datetime, collections

QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); STUDI = os.path.join(os.path.dirname(QUI), 'studi')
OGGI = datetime.date.today()
PESI = {'albo': 25, 'contratti': 20, 'siope': 15, 'durate': 15, 'consip': 10, 'pagamenti': 10, 'anagrafica': 5}
NOMI = {'albo': 'Albo pretorio (atti energia)', 'contratti': 'Contratti luce (ANAC)', 'siope': 'Spesa luce (SIOPE)', 'durate': 'Durata dei contratti',
        'consip': 'Verifica Consip', 'pagamenti': 'Pagamenti in trasparenza', 'anagrafica': 'Anagrafica (sito, PEC, abitanti)'}
VAL = {'ok': 1.0, 'parziale': 0.5, 'assente': 0.0}
CON_LETTORE = {'halley', 'veneres', 'openweb', 'jcitygov', 'wordpress', 'hypersic', 'smartpa', 'tinnvision', 'urbi'}
SENZA_LETTORE = {'asmenet', 'apkappa', 'studiok', 'egov-hbl'}
PRIORITARIE = {'Campania': 3, 'Basilicata': 2, 'Molise': 2}


def j(n, d=None):
    try: return json.load(open(os.path.join(D, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(D, n), d)
    except Exception: return d


def mesi_fa(ym):
    try: y, m = map(int, ym[:7].split('-')); return (OGGI.year - y) * 12 + OGGI.month - m
    except Exception: return 999


def carica():
    R = j('rubrica-comuni.json', {}).get('comuni', [])
    P = {p['ipa']: p for p in j('albo-piattaforme.json', [])}
    E = j('energia-comuni.json', {}).get('comuni', {})
    V = j('verifica-acquisto.json', {})
    S = j('salvaguardia-comuni.json', {}).get('comuni', {})
    voci = collections.defaultdict(list)
    for v in j('radar-scadenze.json', {}).get('voci', []):
        if v.get('categoria') == 'elettrica': voci[v['ipa']].append(v)
    mano = j('anagrafe-a-mano.json', {})            # inserimenti e verifiche fatti a mano (pagina 9905/coda)
    return R, P, E, V, S, voci, mano


LETTURE = j('albo-letture.json', {})
ND = 'n/d'
DET = j('scadenze-determine.json', {})
_E0 = j('energia-comuni.json', {}) or {}
_SA = (j('stato-aggiornamenti.json', {}) or {}).get('fonti', [])
ANAC_AL = next((f.get('datiAl') for f in _SA if f.get('chiave') == 'anac'), None) or ND
import registro_date as RD
_AREA_FONTE = {'anagrafica': 'ipa', 'siope': 'siope', 'contratti': 'anac', 'pagamenti': 'pagamenti', 'albo': 'albo', 'durate': 'durate', 'consip': 'consip', 'gare': 'gare', '_totale': 'totale'}
AGG_COMUNI = {i: {a: (v.get(f) or {}).get('lettoIl') for a, f in _AREA_FONTE.items() if v.get(f)} for i, v in RD.esplicite().items()}   # date dal registro unico (registro_date.py)


def d10(x): return (x or '')[:10] or ND


def piu_recente(*xs):
    xs = [x for x in xs if x and x != ND]
    return max(xs)[:10] if xs else ND


ALBO_AGG = {}


def albo(ipa, p):
    f = os.path.join(D, 'atti-albo', ipa + '.json'); n, ultimo = 0, ''
    try:
        d = json.load(open(f)); atti = d.get('atti', []); n = len(atti)
        ultimo = max((a.get('data_iso') or '' for a in atti), default='')
        ALBO_AGG[ipa] = max((a.get('primaVolta') or '' for a in atti), default='')
    except Exception: pass
    piatt = (p or {}).get('piattaforma'); links = (p or {}).get('link_albo') or []
    urbi = any('/urbi/progs/urp/' in l for l in links)
    if n:
        vecchio = mesi_fa(ultimo) > 6
        return ('parziale' if vecchio else 'ok', n, ultimo,
                f'ultimo atto energia del {ultimo[:10]}: albo da rileggere' if vecchio else '',
                'rilettura nel giro del mercoledì/sabato' if vecchio else '', 'script')
    es = (p or {}).get('esito') or ''
    if not p: return ('assente', 0, '', 'Comune non presente nell\'elenco delle piattaforme', 'cercare il sito e l\'albo (rilevamento piattaforma)', 'script')
    if urbi: return ('assente', 0, '', 'albo Urbi: lo storico richiede SPID, si leggono solo gli atti in pubblicazione', 'attendere i giri del mercoledì/sabato (atti nuovi)', 'script')
    if piatt in SENZA_LETTORE: return ('assente', 0, '', f'piattaforma {piatt} riconosciuta ma senza lettore', f'scrivere il lettore {piatt}', 'nuovo lettore')
    let = LETTURE.get(ipa)
    if let and let.get('esito') == 'letto': return ('assente', 0, '', f'albo {piatt or let.get("piattaforma") or "generico"} letto il {let["quando"]}: nessun atto su energia trovato', 'verificare a mano (filtro troppo stretto, albo con pochi atti o solo atti in pubblicazione)', 'a mano')
    if let: return ('assente', 0, '', f'lettura non riuscita il {let["quando"]}: {let.get("esito", "")[:80]}', 'correggere il lettore o leggere a mano', 'a mano')
    if piatt in CON_LETTORE: return ('assente', 0, '', f'albo {piatt} riconosciuto ma non ancora letto', 'lettura automatica nei giri del mercoledì/sabato (Comuni mai letti)', 'script')
    if 'sito irraggiungibile' in es: return ('assente', 0, '', 'sito del Comune irraggiungibile', 'riprovare; se persiste, cercare il nuovo sito nell\'Indice PA', 'script')
    if 'senza sito' in es: return ('assente', 0, '', 'nessun sito in rubrica', 'prendere il sito dall\'Indice PA', 'script')
    if 'nessun link' in es: return ('assente', 0, '', 'albo pretorio non trovato sul sito', 'cercare a mano il link dell\'albo', 'a mano')
    if 'piattaforma non riconosciuta' in es: return ('assente', 0, '', 'albo trovato, piattaforma non riconosciuta', 'riconoscere la piattaforma o lettura assistita della pagina', 'lettura assistita')
    return ('assente', 0, '', 'albo non ancora letto', 'leggere nel prossimo giro', 'script')


def scheda(c, P, E, V, S, voci, mano):
    ipa = c['ipa']; e = E.get(ipa) or {}; aree = {}
    # anagrafica
    manca = [k for k in ('sito', 'pec', 'abitanti') if not c.get(k)]
    aree['anagrafica'] = ('ok' if not manca else ('parziale' if len(manca) < 3 else 'assente'), 'manca: ' + ', '.join(manca) if manca else '', 'Indice PA (giro quindicinale)' if manca else '', 'script')
    # SIOPE
    um = e.get('ultimoMese') or ''
    if not e.get('siope'): aree['siope'] = ('assente', 'nessun pagamento luce in SIOPE (codice 1.03.02.05.004)', 'controllare se paga tramite unione/consorzio o con altro codice', 'a mano')
    elif mesi_fa(um) > 4: aree['siope'] = ('parziale', f'ultimo mese SIOPE {um}', 'giro notturno SIOPE', 'script')
    else: aree['siope'] = ('ok', '', '', 'script')
    # contratti ANAC
    vv = voci.get(ipa, [])
    recenti = [v for v in vv if (v.get('dataSottoscrizione') or '') >= '2023']
    if recenti: aree['contratti'] = ('ok', '', '', 'script')
    elif vv: aree['contratti'] = ('parziale', 'contratti luce solo prima del 2023', 'possibile salvaguardia: vedi gruppo salvaguardia e determine di liquidazione', 'fonte indiretta')
    else: aree['contratti'] = ('assente', 'nessun CIG luce in ANAC', 'fonti indirette: SIOPE + determine di liquidazione (Comuni non censiti)', 'fonte indiretta')
    # durate
    if not vv: aree['durate'] = ('non applicabile', '', '', '')
    elif any(v.get('livello') == 'A' for v in vv): aree['durate'] = ('ok', '', '', 'script')
    else: aree['durate'] = ('parziale', 'durata stimata (Consip/cadenza), non letta nella determina', 'determine nuove nel giro; se manca il link all\'atto, cercarlo nell\'albo', 'script')
    # Consip
    aree['consip'] = ('ok', '', '', 'script') if ipa in V else ('assente', 'verifica Consip non ancora fatta', 'rotazione mensile (verifica_acquisto.py)', 'script')
    # pagamenti in trasparenza
    try: rp = json.load(open(os.path.join(D, 'rubrica-pagamenti', ipa + '.json')))
    except Exception: rp = None
    if not rp: aree['pagamenti'] = ('assente', 'pagamenti in trasparenza non letti', 'rotazione mensile (trasparenza_pagamenti.py)', 'script')
    elif rp.get('righeEnergia'): aree['pagamenti'] = ('ok', '', '', 'script')
    elif rp.get('documenti'): aree['pagamenti'] = ('parziale', 'documenti trovati, nessuna riga su energia', 'lettura assistita dei documenti', 'lettura assistita')
    else: aree['pagamenti'] = ('assente', 'sezione pagamenti non trovata (portale esterno o pagine dinamiche)', 'migliorare il lettore dei pagamenti (portali esterni e pagine dinamiche); a mano solo per i Comuni prioritari', 'lettore da migliorare')
    # albo
    st, n, ultimo, mot, az, met = albo(ipa, P.get(ipa))
    aree['albo'] = (st, mot, az, met)
    # v1.96.0: data dell'ultimo aggiornamento di ogni area (n/d se non c'è) e periodo coperto dai dati
    mir = AGG_COMUNI.get(ipa, {})
    date = {
        'anagrafica': (piu_recente(c.get('aggiornatoIPA'), mir.get('anagrafica')), d10(c.get('aggiornatoIPA'))),
        'siope': (piu_recente(_E0.get('creato'), mir.get('siope')) if e.get('siope') else ND, um or ND),
        'contratti': (piu_recente(_E0.get('creato'), mir.get('contratti')) if ipa in E else ND, ANAC_AL),
        'durate': (piu_recente(*[(DET.get(v['cig']) or {}).get('quando') for v in vv], mir.get('durate')) if vv else ND,
                   max((v.get('dataScadenza') or '' for v in vv if v.get('livello') == 'A'), default='') or ND),
        'consip': (piu_recente(V.get('_creato'), mir.get('consip')) if ipa in V else ND, ND),
        'pagamenti': (piu_recente((rp or {}).get('letto'), mir.get('pagamenti')), ND),
        'albo': (piu_recente((LETTURE.get(ipa) or {}).get('quando'), ALBO_AGG.get(ipa), mir.get('albo')), (ultimo or '')[:10] or ND),
    }
    # inserimenti a mano: prevalgono sullo stato calcolato, ma restano segnati come «a mano»
    for k, m in (mano.get(ipa) or {}).items():
        if k in aree and m.get('stato'):
            aree[k] = (m['stato'], m.get('nota', ''), '', 'a mano (' + m.get('quando', '')[:10] + ')')
            date[k] = (piu_recente(date[k][0], m.get('quando')), date[k][1])
    pt = sum(PESI[k] * VAL.get(aree[k][0], 0) for k in PESI if aree[k][0] != 'non applicabile')
    tot = sum(PESI[k] for k in PESI if aree[k][0] != 'non applicabile')
    punteggio = round(100 * pt / tot) if tot else 0
    sg = (S.get(ipa) or {}).get('gruppo')
    spesa = 0
    for anno, mesi in (e.get('siope') or {}).items():
        if isinstance(mesi, dict):
            for mese, x in mesi.items():
                if mesi_fa(f'{anno}-{str(mese).zfill(2)}') <= 12: spesa += x if isinstance(x, (int, float)) else 0
    ab = c.get('abitanti') or 0
    prio = round(min(ab, 200000) / 2000 + min(spesa, 5e6) / 50000 + {'A': 40, 'B': 25, 'C': 15}.get(sg, 0) + 10 * PRIORITARIE.get(c.get('regione'), 0) + (100 - punteggio) / 4)
    mancanti = [k for k in sorted(PESI, key=lambda k: -PESI[k]) if aree[k][0] in ('assente', 'parziale')]
    prima = mancanti[0] if mancanti else ''
    return {'ipa': ipa, 'istat': c.get('istat'), 'nome': c.get('nome'), 'provincia': c.get('provincia'), 'regione': c.get('regione'), 'abitanti': ab,
            'sito': c.get('sito'), 'piattaforma': (P.get(ipa) or {}).get('piattaforma'), 'attiAlbo': n, 'ultimoAtto': ultimo[:10],
            'spesaLuce12m': round(spesa), 'salvaguardia': sg, 'punteggio': punteggio,
            'livello': 'completo' if punteggio >= 85 else ('buono' if punteggio >= 65 else ('parziale' if punteggio >= 40 else 'scarso')),
            'aree': {k: {'stato': a[0], 'motivo': a[1], 'azione': a[2], 'metodo': a[3], 'aggiornato': date[k][0], 'datiAl': date[k][1]} for k, a in aree.items()},
            'ultimoAggiornamentoTotale': (AGG_COMUNI.get(ipa) or {}).get('_totale', ND),
            'motivoPrincipale': aree[prima][1] if prima else '', 'azionePrincipale': aree[prima][2] if prima else '',
            'metodoPrincipale': aree[prima][3] if prima else '', 'areaPrincipale': NOMI.get(prima, ''), 'priorita': prio}


def xlsx(out, rie):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    COL = {'ok': 'DCFCE7', 'parziale': 'FEF9C3', 'assente': 'FEE2E2', 'non applicabile': 'F3F4F6'}
    SIM = {'ok': '✅', 'parziale': '🟡', 'assente': '❌', 'non applicabile': '⚪'}
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Anagrafe'
    ar = sorted(PESI, key=lambda k: -PESI[k])
    H = ['Regione', 'Prov.', 'Comune', 'IPA', 'Abitanti', 'Punteggio', 'Livello', 'Salvaguardia', 'Spesa luce 12 mesi €', 'Piattaforma albo', 'Atti energia'] + \
        [NOMI[k] for k in ar] + ['Area da sistemare', 'Motivo', 'Azione', 'Metodo', 'Priorità']
    ws.append(H)
    righe = sorted(out, key=lambda x: (x['regione'] or '', x['provincia'] or '', x['nome'] or ''))
    for x in righe:
        ws.append([x['regione'], x['provincia'], x['nome'], x['ipa'], x['abitanti'], x['punteggio'], x['livello'], x['salvaguardia'] or '', x['spesaLuce12m'],
                   x['piattaforma'] or '', x['attiAlbo']] + [SIM[x['aree'][k]['stato']] for k in ar] +
                  [x['areaPrincipale'], x['motivoPrincipale'], x['azionePrincipale'], x['metodoPrincipale'], x['priorita']])
        r = ws.max_row
        for i, k in enumerate(ar):
            ws.cell(r, 12 + i).fill = PatternFill('solid', fgColor=COL[x['aree'][k]['stato']]); ws.cell(r, 12 + i).alignment = Alignment(horizontal='center')
    for i, w in enumerate([14, 6, 26, 10, 10, 10, 10, 12, 16, 14, 10] + [12] * len(ar) + [24, 50, 50, 16, 9], 1): ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]: c.font = Font(bold=True); c.fill = PatternFill('solid', fgColor='E5E7EB'); c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.freeze_panes = 'D2'; ws.auto_filter.ref = ws.dimensions
    # date dell'ultimo aggiornamento per area
    dt = wb.create_sheet('Date aggiornamento'); dt.append(['Regione', 'Prov.', 'Comune', 'IPA'] + [f'{NOMI[k]} · aggiornato' for k in ar] + [f'{NOMI[k]} · dati al' for k in ar] + ['Aggiornamento totale'])
    for x in righe:
        dt.append([x['regione'], x['provincia'], x['nome'], x['ipa']] + [x['aree'][k]['aggiornato'] for k in ar] + [x['aree'][k]['datiAl'] for k in ar] + [x['ultimoAggiornamentoTotale']])
    for i in range(1, 5 + 2 * len(ar) + 1): dt.column_dimensions[get_column_letter(i)].width = 14 if i > 4 else (26 if i == 3 else 10)
    for c in dt[1]: c.font = Font(bold=True); c.alignment = Alignment(wrap_text=True, vertical='top')
    dt.freeze_panes = 'E2'; dt.auto_filter.ref = dt.dimensions
    # motivi
    m = wb.create_sheet('Motivi'); m.append(['Area', 'Motivo', 'Comuni', 'Azione', 'Metodo'])
    cnt = collections.Counter((k, x['aree'][k]['motivo'], x['aree'][k]['azione'], x['aree'][k]['metodo']) for x in out for k in PESI if x['aree'][k]['stato'] in ('assente', 'parziale'))
    for (k, mo, az, me), n in cnt.most_common(): m.append([NOMI[k], mo, n, az, me])
    for i, w in enumerate([28, 60, 10, 60, 18], 1): m.column_dimensions[get_column_letter(i)].width = w
    for c in m[1]: c.font = Font(bold=True)
    # coda a mano
    q = wb.create_sheet('Coda a mano'); q.append(['Priorità', 'Regione', 'Prov.', 'Comune', 'IPA', 'Abitanti', 'Salvaguardia', 'Area', 'Motivo', 'Azione', 'Sito', 'Fatto'])
    for x in coda(out)[:500]: q.append([x['priorita'], x['regione'], x['provincia'], x['nome'], x['ipa'], x['abitanti'], x['salvaguardia'] or '', x['area'], x['motivo'], x['azione'], x['sito'] or '', ''])
    for i, w in enumerate([9, 14, 6, 26, 10, 10, 11, 26, 50, 50, 36, 8], 1): q.column_dimensions[get_column_letter(i)].width = w
    for c in q[1]: c.font = Font(bold=True)
    # riepilogo
    s = wb.create_sheet('Riepilogo', 0)
    s.append([f'Anagrafe unica dei Comuni italiani · {OGGI.strftime("%d/%m/%Y")}']); s['A1'].font = Font(bold=True, size=14)
    s.append(['Fonte: dati già raccolti da VinS Realized (SIOPE, ANAC, Consip, albi pretori, trasparenza, Indice PA). Nessun dato inventato: dove manca è scritto il motivo.'])
    s.append([]); s.append(['Comuni', rie['comuni']]); s.append(['Punteggio medio', rie['punteggioMedio']])
    for k, v in rie['livelli'].items(): s.append(['Livello ' + k, v])
    s.append([]); s.append(['Area', 'Completo', 'Parziale', 'Assente', 'Non applicabile'])
    for k in ar: s.append([NOMI[k]] + [rie['aree'][k].get(t, 0) for t in ('ok', 'parziale', 'assente', 'non applicabile')])
    s.append([]); s.append(['Metodo per recuperare', 'Comuni-area'])
    for k, v in rie['metodi'].items(): s.append([k, v])
    s.append([]); s.append(['Resa dei lettori d\'albo (Comuni letti / con atti energia)', 'Letti', 'Con atti', 'Resa %'])
    for k, v in rie.get('resaPiattaforme', {}).items(): s.append([k, v['letti'], v['conAtti'], v['resa%']])
    s.column_dimensions['A'].width = 40
    for c in ('B', 'C', 'D', 'E'): s.column_dimensions[c].width = 14
    os.makedirs(STUDI, exist_ok=True)
    p = os.path.join(STUDI, f'{OGGI}_Anagrafe-Comuni-Italia.xlsx'); wb.save(p); return p


def coda(out):
    """lavoro a mano o assistito, in ordine di priorità: una riga per area da sistemare"""
    q = []
    for x in out:
        for k in PESI:
            a = x['aree'][k]
            if a['stato'] in ('assente', 'parziale') and (a['metodo'] in ('a mano', 'lettura assistita')):
                q.append({**{f: x[f] for f in ('ipa', 'nome', 'provincia', 'regione', 'abitanti', 'salvaguardia', 'sito', 'priorita')}, 'chiave': k, 'area': NOMI[k], 'motivo': a['motivo'], 'azione': a['azione'], 'metodo': a['metodo']})
    return sorted(q, key=lambda r: -r['priorita'])


if __name__ == '__main__':
    R, P, E, V, S, voci, mano = carica()
    out = [scheda(c, P, E, V, S, voci, mano) for c in R if c.get('ipa')]
    rie = {'comuni': len(out), 'punteggioMedio': round(sum(x['punteggio'] for x in out) / max(1, len(out)), 1),
           'livelli': dict(collections.Counter(x['livello'] for x in out)),
           'aree': {k: dict(collections.Counter(x['aree'][k]['stato'] for x in out)) for k in PESI},
           'metodi': dict(collections.Counter(x['aree'][k]['metodo'] for x in out for k in PESI if x['aree'][k]['stato'] in ('assente', 'parziale'))),
           'resaPiattaforme': {str(k): {'letti': v[0], 'conAtti': v[1], 'resa%': round(100 * v[1] / v[0]) if v[0] else 0} for k, v in sorted(
               ((pl, [sum(1 for x in LETTURE.values() if x.get('piattaforma') == pl), sum(1 for x in LETTURE.values() if x.get('piattaforma') == pl and x.get('n_atti'))])
                for pl in {x.get('piattaforma') for x in LETTURE.values()}), key=lambda t: -t[1][0])},
           'piattaformeSenzaLettore': dict(collections.Counter(x['piattaforma'] for x in out if x['aree']['albo']['metodo'] == 'nuovo lettore'))}
    json.dump({'creato': datetime.datetime.now().isoformat(timespec='minutes'), 'pesi': PESI, 'nomi': NOMI, 'riepilogo': rie,
               'comuni': {x['ipa']: x for x in out}, 'coda': coda(out)[:2000]}, open(os.path.join(D, 'anagrafe-comuni.json'), 'w'), ensure_ascii=False)
    st = j('anagrafe-storico.json', [])
    st.append({'quando': datetime.datetime.now().isoformat(timespec='minutes'), **{k: rie[k] for k in ('comuni', 'punteggioMedio', 'livelli')},
               'albo_ok': rie['aree']['albo'].get('ok', 0)})
    json.dump(st[-200:], open(os.path.join(D, 'anagrafe-storico.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(rie, ensure_ascii=False, indent=1))
    if '--senza-xlsx' not in sys.argv: print('xlsx:', xlsx(out, rie))
