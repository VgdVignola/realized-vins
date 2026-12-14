"""VinS Realized · Estrazione APPROFONDITA degli atti su energia elettrica/gas dagli albi pretori (27/11/2026).
Per ogni Comune: TUTTI gli atti 2023→anno corrente (determine e delibere) che parlano di fornitura elettrica, corrente,
POD/PDR, bollette e loro pagamento, nuovi contratti, Consip/MEPA, salvaguardia/ultima istanza, debiti fuori bilancio.
Ogni atto viene classificato per tipo e se ne ricavano fornitore (regex), CIG, POD/PDR citati.
Solo Python (regex + richieste HTTP lente), nessun modello linguistico.

Uso:  python3 estrai_atti_energia.py [PROV ...]   (default: Campania)   [--rifai] [--mai-letti: solo i Comuni mai letti]
Ogni lettura si registra in dati/albo-letture.json (quando, piattaforma, n. atti, esito) — v1.95.0
Aggiunge all'archivio unico dati/atti-albo/<ipa>.json tramite archivio_atti.aggiungi() (mai sostituzioni); riepilogo in dati/atti-energia/_riepilogo*.json
"""
import json, os, re, sys, time, datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import albo_halley as AH
import albo_veneres as AV
import albo_tinnvision as AT
import albo_asmenet as AASM
import albo_openweb as AO
import albo_jcitygov as AJ
import albo_smartpa as AS
import albo_wordpress as AW
import albo_hypersic as AHYP
import albo_generico as AGEN
import albo_fvg as AFVG
import albo_trentino as ATN
import albo_trasparenza as AAT
import archivio_atti

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'atti-energia'); os.makedirs(OUT, exist_ok=True)
CAMPANIA = ('NA', 'SA', 'CE', 'AV', 'BN')
ANNI = list(range(2023, datetime.date.today().year + 1))

# un atto è pertinente se cita ENERGIA/GAS in modo esplicito; le parole generiche (Consip, MEPA, salvaguardia,
# voltura, accise…) da sole NON bastano: «salvaguardia degli equilibri di bilancio» o «Consip buoni pasto» non sono energia
FORTE = re.compile(
    r"energia elettrica|fornitura (di )?energia|corrente elettrica|fornitur[ae] elettric|utenz[ae] elettric|elettricit|"
    r"\bpod\b|\bpdr\b|punti? di prelievo|punti? di riconsegna|illuminazione pubblica|pubblica illuminazione|"
    r"gas naturale|gas metano|fornitura (di )?gas|utenz[ae] (del )?gas|\bmetano\b|e-distribuzione|enel distribuzione|"
    r"bollett[ae] (della |dell'|di )?(luce|energia|gas|enel)|servizio luce|servizio energia", re.I)
FORNITORE_ENERGIA = re.compile(r"\b(enel energia|enel sole|servizio elettrico nazionale|hera comm|a2a energia|edison energia|optima italia|"
                               r"iren mercato|acea energia|audax|ecoenergia|nova aeg|agsm aim|e.dienergia|acantho|unica s\.?p\.?a|"
                               r"alperia|cva energie|bluenergy|duferco|illumia|sorgenia|axpo|repower|dolomiti energia|wekiwi|enegan|"
                               r"estra|pulsee|octopus energy|simecom|vivi energia|unoenergy|etruria luce|fontel|egea)\b", re.I)


def pertinente(o):
    return bool(FORTE.search(o) or FORNITORE_ENERGIA.search(o))


PERTINENTE = None  # sostituito da pertinente()

# tipo dell'atto (il primo che combacia)
TIPI = [
    ('consip', r'consip|convenzione (energia|gas)|\bee ?\d{2}\b|lotto \d+'),
    ('salvaguardia', r'(salvaguardia|ultima istanza|servizio di default|fornitore di default)(?!.{0,30}equilibri)'),
    ('debito_fuori_bilancio', r'debit[oi] fuori bilancio|riconoscimento.{0,20}debit|art\.? ?194'),
    ('contenzioso', r'decreto ingiuntivo|contenzios|transazion|atto di precetto|pignoramento|accordo transattivo'),
    ('nuovo_contratto', r'determina a contrarre|affidament|aggiudicazion|adesione|stipula|nuovo contratto|trattativa diretta|\bmepa\b|\brdo\b'),
    ('pagamento_bollette', r'liquidazion|pagament|impegno di spesa|impegno e liquidazion|fattur|bollett|saldo'),
    ('pod_tecnico', r'\bpod\b|\bpdr\b|voltura|subentro|allaccio|spostamento contatore|potenza|cessazione|disattivazion|attivazion'),
    ('illuminazione_efficienza', r'illuminazione|efficientamento|led|relamping|servizio luce|project financing'),
]
CIG_RE = re.compile(r'\bCIG[\s:.\-n°]*([A-Z0-9]{10})\b', re.I)
POD_RE = re.compile(r'\bIT\d{3}E\d{7,9}\w?\b', re.I)
PDR_RE = re.compile(r'\bPDR[\s:.\-n°]*(\d{14})\b', re.I)
FORN_NOTI = re.compile(r"\b(a2a(?: energia)?|enel energia|enel sole|servizio elettrico nazionale|hera comm|edison(?: energia)?|optima italia|"
                       r"iren(?: mercato)?|acea energia|eni plenitude|engie|audax|ecoenergia|nova aeg|agsm aim|global power|e[’']?-?dienergia|"
                       r"acantho|\+ ?energia|axpo|sorgenia|estra|fontel|energie s\.?r\.?l|cip lombardia|green network|gala|repower|dolomiti energia|"
                       r"e\.?on|duferco|illumia|tecniconsul|chiurlo|unica s\.?p\.?a|ecogreen|nets energia|egea|enegan|wekiwi)\b", re.I)


def _norm(t):
    return (t or '').replace('’', "'")


def _iso(d):
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', d or '')
    return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}' if m else (d or '')


def classifica(oggetto):
    o = _norm(oggetto)
    for tipo, rx in TIPI:
        if re.search(rx, o, re.I):
            return tipo
    return 'altro_energia'


def analizza_atto(a):
    o = _norm(a['oggetto'])
    return dict(a, data_iso=_iso(a['data']), tipo=classifica(o), cig=sorted(set(m.upper() for m in CIG_RE.findall(o))),
                pod=sorted(set(m.upper() for m in POD_RE.findall(o))), pdr=sorted(set(PDR_RE.findall(o))),
                fornitori_citati=sorted(set(m.strip().upper() for m in FORN_NOTI.findall(o))))


def atti_halley(base):
    out, errori = [], []
    for tipo_atto in ('determine', 'delibere'):
        for anno in ANNI:
            time.sleep(0.8)
            try:
                righe = _csv_halley(base, tipo_atto, anno)
            except Exception as e:
                errori.append(f'{tipo_atto} {anno}: {str(e)[:60]}'); continue
            for r in righe:
                if pertinente(_norm(r['oggetto'])):
                    out.append({'fonte': f'halley-{tipo_atto}', 'anno': anno, 'numero': r['numero'], 'data': r['data'],
                                'oggetto': r['oggetto'], 'ufficio': r.get('ufficio', ''), 'responsabile': r.get('responsabile', ''), 'url_elenco': r['fonte_csv']})
    return out, errori


def _csv_halley(base, tipo_atto, anno):
    """come AH.elenco_determine ma per determine e delibere, senza filtro (il filtro è PERTINENTE qui sopra)"""
    import csv, io, requests
    dom = AH._dominio(base)
    url = f'https://{dom}/zf/index.php/atti-amministrativi/{tipo_atto}/csv?anno={anno}'
    import ritmo_siti as RS   # v2.17.0: ritmo per sito anche su Halley; dopo un 403 o una connessione chiusa il sito si lascia in pace per un'ora
    host = dom.split('/')[0].lower(); RS.aspetta(host)
    try: r = requests.get(url, headers=AH.AGENTE, timeout=30)
    except requests.ConnectionError: RS.segna_403(host); raise
    if r.status_code in (403, 429): RS.segna_403(host)
    r.raise_for_status()
    t = r.content.decode('utf-8-sig', errors='ignore')
    righe = list(csv.reader(io.StringIO(t), delimiter=';'))
    if not righe or len(righe[0]) < 3:
        return []
    h = [c.strip().lower() for c in righe[0]]
    def col(*c):
        return next((i for i, x in enumerate(h) if any(k in x for k in c)), None)
    i_num = col('registro generale', 'numero'); i_data = col('data'); i_ogg = col('oggetto')
    i_uff = col('ufficio', 'unit', 'assessorato'); i_resp = col('dirigente', 'segretario', 'responsabile')
    g = lambda r, i: r[i].strip() if i is not None and i < len(r) else ''
    return [{'numero': g(r, i_num), 'data': g(r, i_data), 'oggetto': g(r, i_ogg), 'ufficio': g(r, i_uff), 'responsabile': g(r, i_resp), 'fonte_csv': url}
            for r in righe[1:] if r and g(r, i_ogg)]


def atti_veneres(link):
    url = AV.url_pubblicazioni_da(link)
    if not url:
        return [], ['link VenereWeb senza codice ente']
    righe = AV.elenco_pubblicazioni(url, parole=['energia', 'elettric', 'pod', 'gas', 'bollett', 'consip', 'salvaguardia', 'illuminazione', 'fornitura'])
    return [{'fonte': 'veneres', 'anno': None, 'numero': r['numero_albo'], 'data': r['periodo'][:10], 'oggetto': r['atto'],
             'ufficio': r['richiedenti'], 'responsabile': '', 'url_elenco': url} for r in righe if pertinente(_norm(r['atto']))], \
           ['VenereWeb: solo gli atti ancora in pubblicazione (lo storico non è nella pagina)']


def atti_tinnvision(link):
    righe = AT.elenco_pubblicazioni(link, parole=['energia', 'elettric', 'pod', 'gas', 'bollett', 'consip', 'salvaguardia', 'illuminazione', 'fornitura'])
    return [{'fonte': 'tinnvision', 'anno': None, 'numero': r['num_reg_gen'], 'data': r['pubblicazione'], 'oggetto': r['oggetto'],
             'ufficio': r['provenienza'], 'responsabile': '', 'url_elenco': link} for r in righe if pertinente(_norm(r['oggetto']))], \
           ['Tinnvision: solo la prima pagina di pubblicazioni']


_ISTAT = None


def _istat(ipa):
    global _ISTAT
    if _ISTAT is None:
        _ISTAT = {c['ipa']: str(c.get('istat') or '').zfill(6) for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    return _ISTAT.get(ipa, '')


def halley_da_home(sito):
    """v1.101.0: base Halley (host + eventuale percorso) dai link della home del Comune"""
    import requests
    if not sito: return None
    try: t = requests.get(sito, headers=AH.AGENTE, timeout=25).text
    except Exception: return None
    for u in re.findall(r'https?://[^"\'\s<>]*halley[^"\'\s<>]*/zf/', t):
        return re.sub(r'^https?://', '', u.split('/zf/')[0])
    return None


def sonda_halley_istat(ipa):
    """molti Comuni non riconosciuti sono su Halley all'indirizzo standard halleyweb.com/c<ISTAT> o asmez.halley.it/c<ISTAT>"""
    import requests
    ist = _istat(ipa)
    if not ist.strip('0'):
        return None
    for host in ('www.halleyweb.com', 'asmez.halley.it'):
        base = f'{host}/c{ist}'
        try:
            time.sleep(0.8)
            r = requests.get(f'https://{base}/zf/index.php/atti-amministrativi/determine/csv?anno={ANNI[-1]}', headers=AH.AGENTE, timeout=20)
            if r.status_code == 200 and 'oggetto' in r.content[:400].decode('utf-8', 'ignore').lower():
                return base
        except Exception:
            pass
    return None


RX_ALBO = r'https?://[^"\'\s<>]*(?:/openweb/+albo/|trasparenza-valutazione-merito\.it|\.asmenet\.it|halley[^"\'\s<>]*/zf/|hypersicapp|/albo-pretorio|albopretorio)[^"\'\s<>]*'


def link_da_home(sito):
    """v1.101.0: link d'albo presenti nella home del Comune (spesso mancano in albo-piattaforme.json)"""
    import requests
    if not sito: return []
    try: t = requests.get(sito, headers=AH.AGENTE, timeout=25).text
    except Exception: return []
    return list(dict.fromkeys(re.sub(r'(?<!:)//+', '/', u.replace('&amp;', '&')) for u in re.findall(RX_ALBO, t)))[:12]


def estrai(r):
    links = [re.sub(r'(?<!:)//+', '/', l) for l in (r.get('link_albo') or [])]
    links = links + [l for l in link_da_home(r.get('sito')) if l not in links]
    r = dict(r, link_albo=links)
    piatt0 = r.get('piattaforma')
    if piatt0 in ('openweb', 'jcitygov', None, '', 'wordpress', 'egov-hbl', 'asmenet', 'hypersic'):     # piattaforma riconosciuta dai link
        if any('/openweb/albo/' in l for l in links) and not any('/openweb/albo/' in l for l in (r.get('link_albo_orig') or [])): r = dict(r, piattaforma='openweb')
        elif any('trasparenza-valutazione-merito' in l for l in links): r = dict(r, piattaforma='jcitygov')
        elif any('halley' in l and '/zf/' in l for l in links): r = dict(r, piattaforma='halley')
    piatt = r.get('piattaforma')
    if piatt not in ('halley', 'veneres', 'openweb', 'jcitygov') and not any('albo.tinnvision' in l for l in links):
        base = sonda_halley_istat(r['ipa'])
        if base:
            piatt = 'halley'; links = [base] + list(links); r = dict(r, piattaforma='halley', link_albo=links, halley_da_istat=True)
        else:
            host = AS.sonda(r.get('sito') or '')
            if host:
                piatt = 'smartpa'; r = dict(r, piattaforma='smartpa', smartpa_host=host)
    if (piatt == 'asmenet' or any(AASM.base(l) for l in links)) and piatt not in ('halley', 'jcitygov', 'openweb', 'veneres'):   # v1.70.0: albo ASMENET
        u_asm = AASM.trova(links, r.get('nome', ''))
        if u_asm: piatt = 'asmenet'; r = dict(r, piattaforma='asmenet', asmenet=u_asm)
        elif piatt == 'asmenet': piatt = None; r = dict(r, piattaforma=None)
    elif piatt in ('asmenet', 'apkappa', 'studiok', 'egov-hbl', None, '') and any('hypersicapp' in l for l in links):   # v1.95.0: albo Hypersic linkato da portali senza lettore
        piatt = 'hypersic'; r = dict(r, sito=next(l for l in links if 'hypersicapp' in l))
    if piatt == 'halley':
        base = next((l for l in links if 'halley' in l and '/zf/' in l), '') or next((l for l in links if 'halley' in l), '') or halley_da_home(r.get('sito')) or r.get('sito') or ''
        atti, note = atti_halley(base)
        if not atti and not r.get('halley_da_istat'):          # albo vuoto: spesso il link del sito punta a un'istanza sbagliata
            alt = sonda_halley_istat(r['ipa'])
            if alt and AH._dominio(alt) != AH._dominio(base):
                atti, note = atti_halley(alt); note = note + [f'albo letto via ISTAT ({alt}), il link del sito era vuoto']
                r = dict(r, halley_da_istat=True)
    elif piatt == 'asmenet':
        righe, note = AASM.cerca(r['asmenet'])
        atti = [{'fonte': 'asmenet', 'anno': int(a['data'][-4:]) if a['data'][-4:].isdigit() else None, 'numero': a['numero'], 'data': a['data'],
                 'oggetto': a['oggetto'], 'ufficio': a['tipo_atto'], 'responsabile': '', 'url_elenco': a['url']}
                for a in righe if pertinente(_norm(a['oggetto']))]
    elif piatt == 'veneres':
        link = next((l for l in links if re.search(r'ce=|codente=', l, re.I)), '')
        atti, note = atti_veneres(link)
    elif piatt == 'smartpa':
        righe, note = AS.atti(r['smartpa_host'], ANNI)
        atti = [{'fonte': 'smartpa', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                 'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']} for a in righe if pertinente(_norm(a['oggetto']))]
    elif piatt == 'jcitygov':
        righe, note = AJ.cerca(next((l for l in links if 'trasparenza-valutazione-merito' in l), r.get('sito') or ''), link_extra=links)
        atti = [{'fonte': 'jcitygov', 'anno': int(a['anno']) if a['anno'].isdigit() else None, 'numero': a['numero'], 'data': a['data'],
                 'oggetto': a['oggetto'], 'ufficio': a['ufficio'], 'responsabile': a['dirigente'], 'spesa': a['spesa'], 'url_elenco': ''}
                for a in righe if pertinente(_norm(a['oggetto'] + ' ' + a['contenuto']))]
    elif piatt == 'openweb':
        link = next((l for l in links if '/openweb/albo/' in l), '')
        righe, note = AO.cerca(link)
        atti = [{'fonte': 'openweb', 'anno': int(a['data'][-4:]) if a['data'][-4:].isdigit() else None, 'numero': a['numero'], 'data': a['data'],
                 'oggetto': a['oggetto'], 'ufficio': a['tipo_atto'], 'responsabile': '', 'url_elenco': AO.base_full(link)}
                for a in righe if pertinente(_norm(a['oggetto']))]
    elif any('albo.tinnvision' in l for l in links):
        atti, note = atti_tinnvision(next(l for l in links if 'albo.tinnvision' in l))
    elif piatt == 'wordpress':
        righe, note = AW.cerca(r.get('sito') or (links[0] if links else ''))
        atti = [{'fonte': 'wordpress', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                 'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']} for a in righe if pertinente(_norm(a['oggetto']))]
    elif piatt == 'hypersic':
        righe, note = AHYP.cerca(r.get('sito') or (links[0] if links else ''))
        atti = [{'fonte': 'hypersic', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                 'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']} for a in righe if pertinente(_norm(a['oggetto']))]
    elif r.get('provincia') in ('GO', 'PN', 'TS', 'UD') and piatt in ('', 'nessuna', 'sconosciuta', 'none'):
        righe, note = AFVG.cerca(r['nome'])
        atti = [{'fonte': 'fvg_regionale', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                 'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']} for a in righe if pertinente(_norm(a['oggetto']))]
    elif r.get('provincia') in ('BZ', 'TN') and piatt in ('', 'nessuna', 'sconosciuta', 'none'):
        righe, note = ATN.cerca(r['nome'])
        atti = [{'fonte': 'trentino_regionale', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                 'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']} for a in righe if pertinente(_norm(a['oggetto']))]
    elif r.get('sito') or links:
        base_u = r.get('sito') or (links[0] if links else '')
        righe, note = AGEN.cerca(base_u, piatt=piatt)
        atti = [{'fonte': piatt or 'generico', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                 'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']} for a in righe if pertinente(_norm(a['oggetto']))]
        if not atti:
            righe_at, note_at = AAT.cerca(base_u)
            atti_at = [{'fonte': 'amm_trasparente', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                        'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']} for a in righe_at if pertinente(_norm(a['oggetto']))]
            if atti_at:
                atti, note = atti_at, note_at
    else:
        return None
    atti = [analizza_atto(a) for a in atti]
    tipi = {}
    for a in atti:
        tipi[a['tipo']] = tipi.get(a['tipo'], 0) + 1
    fornitori = {}
    for a in atti:
        for f in a['fornitori_citati']:
            fornitori.setdefault(f, []).append(a['data_iso'])
    ris = {'ipa': r['ipa'], 'nome': r['nome'], 'provincia': r['provincia'], 'piattaforma': piatt, 'halley_da_istat': bool(r.get('halley_da_istat')), 'anni': ANNI if piatt == 'halley' else None,
           'n_atti': len(atti), 'per_tipo': tipi,
           'segnali': {'consip': tipi.get('consip', 0) > 0, 'salvaguardia': tipi.get('salvaguardia', 0) > 0,
                       'debiti_fuori_bilancio': tipi.get('debito_fuori_bilancio', 0) > 0, 'contenzioso': tipi.get('contenzioso', 0) > 0},
           'fornitori_citati': {f: {'n_atti': len(d), 'ultimo': max(d)} for f, d in fornitori.items()},
           'cig': sorted({c for a in atti for c in a['cig']}), 'pod': sorted({p for a in atti for p in a['pod']}), 'pdr': sorted({p for a in atti for p in a['pdr']}),
           'atti': sorted(atti, key=lambda a: a['data_iso'], reverse=True), 'note': note, 'controllato': datetime.date.today().isoformat()}
    archivio_atti.aggiungi(ris, fonte=f'albo-{piatt}')   # archivio unico: solo aggiunte (regola 30/11)
    return ris


def _riepiloga(ris):
    atti = ris['atti']; tipi = {}; forn = {}
    for a in atti:
        tipi[a['tipo']] = tipi.get(a['tipo'], 0) + 1
        for f in a['fornitori_citati']:
            forn.setdefault(f, []).append(a['data_iso'])
    ris.update(n_atti=len(atti), per_tipo=tipi,
               segnali={'consip': tipi.get('consip', 0) > 0, 'salvaguardia': tipi.get('salvaguardia', 0) > 0,
                        'debiti_fuori_bilancio': tipi.get('debito_fuori_bilancio', 0) > 0, 'contenzioso': tipi.get('contenzioso', 0) > 0},
               fornitori_citati={f: {'n_atti': len(d), 'ultimo': max(d)} for f, d in forn.items()},
               cig=sorted({c for a in atti for c in a['cig']}), pod=sorted({p for a in atti for p in a['pod']}), pdr=sorted({p for a in atti for p in a['pdr']}))
    return ris


def rifiltra():
    """DISATTIVATA (30/11/2026): toglieva atti riscrivendo i file, contro la regola «si aggiunge, non si sostituisce».
    Il filtro severo è già applicato in estrazione; per correggere la classificazione si aggiunge un campo, non si cancella."""
    print('rifiltra() disattivata: regola di Vincenzo del 30/11, i dati si aggiungono e non si sostituiscono'); return
    """(vecchio codice, non più eseguito)"""
    n0 = n1 = 0
    for f in os.listdir(OUT):
        if not f.endswith('.json') or f.startswith('_'):
            continue
        p = os.path.join(OUT, f); ris = json.load(open(p)); n0 += ris['n_atti']
        ris['atti'] = [analizza_atto({k: v for k, v in a.items() if k not in ('tipo', 'cig', 'pod', 'pdr', 'fornitori_citati', 'data_iso')})
                       for a in ris['atti'] if pertinente(_norm(a['oggetto']))]
        _riepiloga(ris); n1 += ris['n_atti']
        json.dump(ris, open(p, 'w'), ensure_ascii=False, indent=1)
    print(f'atti prima {n0}, dopo il filtro più severo {n1}')


def main(province, rifai=False, solo_vuoti=False, mai_letti=False):
    D = json.load(open(os.path.join(DATI, 'albo-piattaforme.json')))
    C = [r for r in D if r['provincia'] in province]
    fatti = {f[:-5] for f in os.listdir(archivio_atti.DIR) if f.endswith('.json')} if not rifai else set()   # già nell'archivio unico
    LET = os.path.join(DATI, 'albo-letture.json')
    try: letture = json.load(open(LET))
    except Exception: letture = {}
    if mai_letti:   # v1.95.0: Comuni mai letti davvero (archivio senza atti d'albo e nessuna lettura registrata)
        def vuoto(ipa):
            try: return not json.load(open(os.path.join(archivio_atti.DIR, ipa + '.json'))).get('atti')
            except Exception: return True
        da_fare = [r for r in C if r['ipa'] not in letture and vuoto(r['ipa'])]
    elif solo_vuoti:
        vuoti = {f[:-5] for f in os.listdir(OUT) if f.endswith('.json') and not f.startswith('_') and json.load(open(os.path.join(OUT, f)))['n_atti'] == 0}
        da_fare = [r for r in C if r['ipa'] in vuoti]
    else:
        da_fare = [r for r in C if r['ipa'] not in fatti]
    print(f'{len(C)} Comuni, {len(da_fare)} da fare', flush=True)
    riep, saltati, t0 = [], [], time.time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        fut = {ex.submit(estrai, r): r for r in da_fare}
        for i, f in enumerate(as_completed(fut), 1):
            r = fut[f]
            try:
                e = f.result()
            except Exception as ex2:
                e = None; saltati.append({'nome': r['nome'], 'provincia': r['provincia'], 'motivo': 'errore: ' + str(ex2)[:80]})
            letture[r['ipa']] = {'quando': datetime.date.today().isoformat(), 'piattaforma': (e or {}).get('piattaforma') or r.get('piattaforma'),
                                 'n_atti': (e or {}).get('n_atti', 0), 'esito': 'letto' if e else (saltati[-1]['motivo'] if saltati else 'nessun adattatore'),
                                 'note': str((e or {}).get('note') or '')[:200]}
            if i % 10 == 0: json.dump(letture, open(LET, 'w'), ensure_ascii=False)
            if e is None and not any(s['nome'] == r['nome'] for s in saltati):
                saltati.append({'nome': r['nome'], 'provincia': r['provincia'], 'motivo': 'nessun adattatore per ' + str(r.get('piattaforma'))})
            elif e:
                riep.append({k: e[k] for k in ('ipa', 'nome', 'provincia', 'piattaforma', 'n_atti', 'per_tipo', 'segnali', 'fornitori_citati')})
            if i % 10 == 0 or i == len(da_fare):
                print(f'{i}/{len(da_fare)} ({round(time.time() - t0)}s) ultimo: {r["nome"]}', flush=True)
    json.dump(letture, open(LET, 'w'), ensure_ascii=False)
    json.dump({'creato': datetime.datetime.now().isoformat(timespec='minutes'), 'letti': riep, 'saltati': saltati},
              open(os.path.join(OUT, '_riepilogo_vuoti.json' if solo_vuoti else ('_riepilogo.json' if tuple(province) == CAMPANIA else '_riepilogo_' + '-'.join(province) + '.json')), 'w'), ensure_ascii=False, indent=1)
    print(f'Fatto: {len(riep)} Comuni letti, {sum(x["n_atti"] for x in riep)} atti su energia; {len(saltati)} saltati.', flush=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--rifiltra' in args:
        rifiltra(); sys.exit()
    prov = tuple(a.upper() for a in args if not a.startswith('--')) or CAMPANIA
    main(prov, rifai='--rifai' in args, solo_vuoti='--vuoti' in args, mai_letti='--mai-letti' in args)
