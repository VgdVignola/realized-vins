"""VinS Realized · Monitoraggio delle fonti e dei DATI MANCANTI per ogni Comune.
Usato dal server (/api/realized/monitoraggio, /api/realized/mancanti) e da aggiorna_tutto.sh (registro novità).
I valori trovati a mano si salvano in dati/realized-manuali.json e tolgono il Comune dall'elenco dei mancanti."""
import json, os, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')

def _j(n, d):
    try: return json.load(open(os.path.join(DATI, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, n), d)
    except Exception: return d

FONTI_CICLO = {'ipa': ('Indice PA · enti e uffici', 31), 'ammcom': ('Ministero dell’Interno · amministratori', 31), 'siope': ('SIOPE · pagamenti energia', 31),
               'anac': ('ANAC · contratti (CIG, SmartCIG, aggiudicatari)', 31), 'opencup': ('OpenCUP · progetti', 92), 'istat': ('ISTAT · popolazione', 366),
               'siti': ('Siti dei Comuni', 183), 'studi': ('Studi di provincia e punteggio', 31)}

# Ogni controllo: codice, etichetta, gruppo, funzione(comune, energia, sito, manuali) -> True se MANCA
def _sito_ok(s): return bool(s and s.get('pagine'))
CONTROLLI = [
    ('sindaco', 'Sindaco / commissari', 'Persone', lambda c, e, s, m: not c['ruoliChiave']['sindaco'] and not c['ruoliChiave']['commissari']),
    ('vicesindaco', 'Vicesindaco', 'Persone', lambda c, e, s, m: not c['ruoliChiave']['vicesindaco'] and not c['ruoliChiave']['commissari']),
    ('deleghe', 'Assessore con delega bilancio/energia', 'Persone', lambda c, e, s, m: not any(x.get('deleghe') for x in (s or {}).get('cariche', []))),
    ('tecnico', 'Ufficio tecnico', 'Uffici', lambda c, e, s, m: not c['ruoliChiave']['tecnico']),
    ('tel_tecnico', 'Telefono dell’Ufficio tecnico', 'Uffici', lambda c, e, s, m: not any(u['telefono'] or u['telResponsabile'] for u in c['ruoliChiave']['tecnico'])),
    ('tesoreria', 'Ragioneria / tesoreria', 'Uffici', lambda c, e, s, m: not c['ruoliChiave']['tesoreria']),
    ('segreteria', 'Segreteria / AA.GG.', 'Uffici', lambda c, e, s, m: not c['ruoliChiave']['segreteria']),
    ('centralino', 'Centralino', 'Contatti', lambda c, e, s, m: not (s or {}).get('centralino')),
    ('orari', 'Orari degli uffici', 'Contatti', lambda c, e, s, m: not (s or {}).get('orari')),
    ('sito_letto', 'Sito del Comune letto', 'Contatti', lambda c, e, s, m: not s),
    ('sito_ko', 'Sito non raggiungibile', 'Contatti', lambda c, e, s, m: bool(s) and not _sito_ok(s)),
    ('siope', 'Pagamenti energia in SIOPE', 'Energia', lambda c, e, s, m: not (e or {}).get('totali')),
    ('contratto', 'Contratto fornitura energia (ANAC)', 'Energia', lambda c, e, s, m: not (e or {}).get('nContrattiEE')),
    ('fornitore', 'Fornitore attuale', 'Energia', lambda c, e, s, m: not (e or {}).get('fornitoreUltimo')),
    ('scadenza', 'Scadenza del contratto', 'Energia', lambda c, e, s, m: not (e or {}).get('prossimaScadenza')),
    ('pod', 'Elenco utenze (POD) e fatture', 'Pratica', lambda c, e, s, m: not os.path.exists(os.path.join(DATI, 'pratiche', c['ipa'] + '.json'))),
]
COME = {'sindaco': 'Sito › Amministrazione › Sindaco; oppure telefonare alla Segreteria', 'vicesindaco': 'Sito › Giunta (decreto di nomina)',
        'deleghe': 'Sito › Giunta: decreti di attribuzione delle deleghe; chiedere chi firma la spesa per le utenze',
        'tecnico': 'Amministrazione trasparente › Organizzazione › Articolazione degli uffici', 'tel_tecnico': 'Centralino → chiedere l’interno dell’Ufficio tecnico',
        'tesoreria': 'Amministrazione trasparente › Articolazione degli uffici (Settore finanziario)', 'segreteria': 'Sito › Uffici › Segreteria / Affari generali',
        'centralino': 'Piè di pagina del sito, pagina Contatti o URP', 'orari': 'Pagina dell’ufficio o URP', 'sito_letto': 'Fascicolo › «Leggi ora il sito»',
        'sito_ko': 'Aprire il sito a mano; cercare il nuovo indirizzo su Indice PA', 'siope': 'Chiedere alla Ragioneria come paga le bollette (partecipata, servizio luce, altro codice)',
        'contratto': 'Albo pretorio: determine «energia elettrica»; chiedere all’Ufficio tecnico', 'fornitore': 'Ultima fattura o determina di adesione',
        'scadenza': 'Determina di adesione/affidamento; chiedere all’Ufficio tecnico', 'pod': 'Richiesta documenti (PEC) o incontro'}

def mancanti(prov=''):
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']; E = _j('energia-comuni.json', {}).get('comuni', {})
    man = _j('realized-manuali.json', {}); out = []
    for c in R:
        if prov and c['provincia'] != prov: continue
        s = _j(os.path.join('rubrica-siti', c['ipa'] + '.json'), None); e = E.get(c['ipa'])
        mm = man.get(c['ipa'], {}); voci = []
        for cod, et, gr, f in CONTROLLI:
            if cod in mm: continue                               # completato a mano
            try:
                if f(c, e, s, mm): voci.append({'codice': cod, 'voce': et, 'gruppo': gr, 'come': COME.get(cod, '')})
            except Exception: pass
        out.append({'ipa': c['ipa'], 'id': c['id'], 'nome': c['nome'], 'provincia': c['provincia'], 'abitanti': c['abitanti'],
                    'punteggio': (c.get('buonComune') or {}).get('punteggio', 0), 'mancanti': voci, 'manuali': mm})
    return out

def monitoraggio():
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']; F = _j('realized-fonti.json', {}); oggi = datetime.date.today()
    fonti = []
    for k, (nome, giorni) in FONTI_CICLO.items():
        f = F.get(k, {}); agg = f.get('aggiornato', ''); prossimo = ''
        if agg:
            d = datetime.date.fromisoformat(agg[:10]); prossimo = (d + datetime.timedelta(days=giorni)).isoformat()
            stato = 'rosso' if f.get('errore') else ('giallo' if oggi.isoformat() > prossimo else 'verde')
        else: stato = 'giallo'
        fonti.append({'codice': k, 'nome': nome, 'datiAl': f.get('datiAl', ''), 'aggiornato': agg, 'prossimo': prossimo, 'stato': stato, 'errore': f.get('errore', '')})
    M = mancanti(); cop = {}
    for p in ['NA', 'SA', 'CE', 'AV', 'BN', 'PZ', 'MT', 'CB', 'IS', 'CS', 'CZ', 'RC', 'KR', 'VV', 'BA', 'BT', 'BR', 'FG', 'LE', 'TA', 'VT', 'RI', 'RM', 'LT', 'FR', 'AQ', 'TE', 'PE', 'CH', 'PG', 'TR', 'PU', 'AN', 'MC', 'AP', 'FM', 'MS', 'LU', 'PT', 'FI', 'LI', 'PI', 'AR', 'SI', 'GR', 'PO', 'PC', 'PR', 'RE', 'MO', 'BO', 'FE', 'RA', 'FC', 'RN', 'TO', 'VC', 'NO', 'CN', 'AT', 'AL', 'BI', 'VB', 'AO', 'VA', 'CO', 'SO', 'MI', 'BG', 'BS', 'PV', 'CR', 'MN', 'LC', 'LO', 'MB', 'BZ', 'TN', 'VR', 'VI', 'BL', 'TV', 'VE', 'PD', 'RO', 'UD', 'GO', 'TS', 'PN', 'IM', 'SV', 'GE', 'SP', 'TP', 'PA', 'ME', 'AG', 'CL', 'EN', 'CT', 'RG', 'SR', 'SS', 'OT', 'NU', 'OR', 'OG', 'VS', 'CA', 'CI']:
        L = [x for x in M if x['provincia'] == p]; cont = {}
        for x in L:
            for v in x['mancanti']: cont[v['codice']] = cont.get(v['codice'], 0) + 1
        cop[p] = {'comuni': len(L), 'mancanti': cont}
    return {'oggi': oggi.isoformat(), 'fonti': fonti, 'copertura': cop, 'controlli': [{'codice': c, 'voce': v, 'gruppo': g} for c, v, g, _ in CONTROLLI],
            'novita': _j('realized-novita.json', [])[-300:][::-1], 'registro': _j('realized-registro-aggiornamenti.json', [])[-50:][::-1]}
