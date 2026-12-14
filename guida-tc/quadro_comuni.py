"""VinS Realized · Quadro dei Comuni (v2.16.0, 14/12/2026; v2.22.0 adesioni lette sull'albo): soggetto aggregatore, abitanti, spesa elettrica per abitante,
contratto attuale con date, convenzione con date, segnali di rischio, prezzo da battere, referente e benchmark.

Decisioni di Vincenzo (14/12/2026): tre stati del soggetto aggregatore (aderisce / potrebbe aderire / nessuno) in scheda e in mappa;
abitanti ISTAT; spesa elettrica in € per abitante e in % della spesa corrente; date di inizio e fine di contratti e convenzioni;
elenco di tutti i Comuni con la scadenza, convenzionati e no, e «dato mancante» scritto quando il dato non c'è (mai un Comune omesso).

Fonti (nessun dato inventato, ogni valore porta la sua affidabilità):
- abitanti: ISTAT POSAS (popolazione residente al 1° gennaio), scaricato in fonti-locali/istat se manca;
- spesa corrente ed energia elettrica: SIOPE uscite (pagamenti di cassa, lordi IVA), codici 1.* e 1.03.02.05.004;
- contratti e convenzioni: dati/radar-scadenze.json (CIG ANAC, livelli A-D) e dati/cig-madri.json (CIG madre, centrale, aggiudicatari);
- soggetti aggregatori: tabella AGGREGATORI qui sotto (ricerca del 14/12/2026, file Consorzi_energia_per_regione.xlsx);
- segnali di rischio e referente: dati/atti-albo/<ipa>.json.
Uscita: dati/quadro-comuni.json. Uso: python3 quadro_comuni.py
"""
import os, re, io, csv, json, glob, zipfile, datetime, statistics, collections, subprocess, time

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); BASE = os.path.dirname(QUI)
OUT = os.path.join(DATI, 'quadro-comuni.json')
OGGI = datetime.date.today()
MANCA = 'dato mancante'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'

# --------------------------------------------------------------------------------------------- soggetti aggregatori
# re = come si riconosce la centrale nel CIG madre ANAC; dove = regioni/province in cui il Comune PUÒ aderire (vuoto = solo «aderisce» se lo troviamo nei CIG)
# offerta = convenzione energia elettrica disponibile oggi, con affidabilità [Certo]/[Probabile]/[Ipotesi]
AGGREGATORI = [
    {'id': 'scr', 'nome': 'SCR Piemonte', 're': r'COMMITTENZA REGIONE PIEMONTE|S\.C\.R\. ?- ?PIEMONTE', 'regioni': ['Piemonte'], 'prov': [],
     'offerta': 'Fornitura Energia Elettrica 17 (anno 2026): NOVA AEG, PUN + 1,76 €/MWh (verde +1,50), attivata 29/10/2025, scade 31/12/2026',
     'inizio': '2025-10-29', 'fine': '2026-12-31', 'spread': 'PUN + 1,76 €/MWh', 'aff': '[Certo] gara e prezzo; [Probabile] aperta ai Comuni',
     'fonte': 'https://www.scr.piemonte.it/it/convenzioni/fornitura-di-energia-elettrica-17-anno-2026'},
    {'id': 'inva', 'nome': 'IN.VA (Valle d’Aosta)', 're': r'\bINVA\b|IN\.VA', 'regioni': ['Valle d’Aosta', "Valle d'Aosta"], 'prov': [],
     'offerta': 'Gara energia elettrica verde per le PA valdostane (36,2 M€, offerte entro 5/8/2026): aggiudicatario non trovato, fornitura probabile dal 2027',
     'inizio': '', 'fine': '', 'spread': '', 'aff': '[Certo] gara; [Probabile] Comuni inclusi',
     'fonte': 'https://www.qualenergia.it/pro/documenti/fornitura-energia-elettrica-per-pubbliche-amministrazioni-in-valle-daosta/'},
    {'id': 'apac', 'nome': 'APAC Trento', 're': r'PROVINCIA AUTONOMA DI TRENTO', 'regioni': [], 'prov': ['TN'],
     'offerta': 'Convenzione energia elettrica + opzione verde, lotto unico 89,4 M€, 24+6 mesi (offerte entro 11/6/2026): aggiudicatario non trovato',
     'inizio': '', 'fine': '', 'spread': '', 'aff': '[Certo] gara; [Probabile] Comuni inclusi', 'fonte': 'https://ted.europa.eu/en/notice/300244-2026/html'},
    {'id': 'acp', 'nome': 'ACP Bolzano', 're': r'AGENZIA (PER I )?CONTRATTI PUBBLICI', 'regioni': [], 'prov': ['BZ'],
     'offerta': 'Convenzione «Energy» (aggiudicata nel 2020); edizione attuale non trovata', 'inizio': '', 'fine': '', 'spread': '', 'aff': '[Probabile]',
     'fonte': 'https://acp.provincia.bz.it/downloads/2020.01.15_Prot_2653_Decreto_aggiudicazione_Energy.pdf'},
    {'id': 'intercent', 'nome': 'Intercent-ER', 're': r'INTERCENT', 'regioni': ['Emilia-Romagna'], 'prov': [],
     'offerta': 'Energia Elettrica 20, lotto 2 (tutte le PA dell’Emilia-Romagna in BT/MT): Alperia Smart Services; ordini fino al 20/11/2026 per partire l’1/1/2027, ordini fino al 31/12/2027',
     'inizio': '2027-01-01', 'fine': '2027-12-31', 'spread': '', 'aff': '[Certo]',
     'fonte': 'https://intercenter.regione.emilia-romagna.it/bandi-e-strumenti-di-acquisto/strumenti-di-acquisto/convenzioni/convenzioni-attive/2026/energia-elettrica-20'},
    {'id': 'toscana', 'nome': 'Regione Toscana / CET', 're': r'REGIONE TOSCANA|ENERGIA TOSCANA', 'regioni': ['Toscana'], 'prov': [],
     'offerta': 'AQ «Energia elettrica 2026»: lotto 2 BT altri usi NOVA AEG, lotto 3 illuminazione pubblica A2A Energia; fornitura 1/1–31/12/2026',
     'inizio': '2026-01-01', 'fine': '2026-12-31', 'spread': '', 'aff': '[Certo] lotti 2 e 3; [Ipotesi] edizione 2027',
     'fonte': 'https://ancitoscana.it/wp-content/uploads/2025/10/Anna-Maria-Alberghina-Il-ruolo-della-Societa-Consortile-Energia-Toscana-Scrl.pdf'},
    {'id': 'sel', 'nome': 'SEL Basilicata', 're': r'ENERGETICA LUCANA', 'regioni': ['Basilicata'], 'prov': [],
     'offerta': 'Convenzione SEL EE12, lotto 1 enti PA della Basilicata: NOVA AEG, PUN + 1,74 €/MWh; adesioni dal 30/09/2026 al 30/04/2027, fornitura 12 mesi',
     'inizio': '2026-09-30', 'fine': '2027-04-30', 'spread': 'PUN + 1,74 €/MWh', 'aff': '[Certo] gara e prezzo; [Probabile] Comuni inclusi',
     'fonte': 'https://societaenergeticalucana.it/convenzione-sel-ee12/'},
    # trovati nei CIG ma non aperti oggi a tutti i Comuni della zona: contano solo come «aderisce»
    {'id': 'cel', 'nome': 'Consorzio Energia Liguria', 're': r'CONSORZIO ENERGIA LIGURIA', 'regioni': [], 'prov': [], 'offerta': '', 'inizio': '', 'fine': '', 'spread': '', 'aff': '[Probabile]', 'fonte': ''},
    {'id': 'cev', 'nome': 'CEV Consorzio Energia Veneto', 're': r'CONSORZIO ENERGIA VENETO', 'regioni': [], 'prov': [],
     'offerta': 'AQ 2021–2023 scaduto; gare successive non trovate', 'inizio': '', 'fine': '2023-12-31', 'spread': '', 'aff': '[Certo] gara 2021; [Ipotesi] attività attuale', 'fonte': ''},
    {'id': 'brescia', 'nome': 'CUC Area Vasta Brescia', 're': r'AREA VASTA BRESCIA', 'regioni': [], 'prov': [], 'offerta': 'Gare aggregate storiche (2018–2020)', 'inizio': '', 'fine': '', 'spread': '', 'aff': '[Ipotesi]', 'fonte': ''},
]
CONSIP_RE = re.compile(r'CONSIP', re.I)
for a in AGGREGATORI: a['_re'] = re.compile(a['re'], re.I)

# Consip Energia Elettrica 23 (ID 2880): lotto per area (convenzioni_fornitori.json)
def lotto_consip(regione, prov):
    if regione in ('Piemonte', 'Valle d’Aosta', "Valle d'Aosta"): return 1
    if regione == 'Lombardia': return 2 if prov in ('MI', 'LO') else 3
    if regione in ('Trentino-Alto Adige', 'Friuli-Venezia Giulia'): return 4
    return {'Veneto': 5, 'Emilia-Romagna': 6, 'Sardegna': 7, 'Liguria': 7, 'Toscana': 8, 'Umbria': 9, 'Marche': 9, 'Abruzzo': 12, 'Molise': 12,
            'Campania': 13, 'Puglia': 14, 'Basilicata': 14, 'Calabria': 15, 'Sicilia': 16}.get(regione) or ((10 if prov == 'RM' else 11) if regione == 'Lazio' else None)


def j(n, d):
    try: return json.load(open(os.path.join(DATI, n)))
    except Exception: return d


def norm(s): return re.sub(r'[^a-z]', '', (s or '').lower().replace('à', 'a').replace('è', 'e').replace('é', 'e').replace('ì', 'i').replace('ò', 'o').replace('ù', 'u'))


# --------------------------------------------------------------------------------------------- 1. abitanti ISTAT
def istat():
    """{codice ISTAT: residenti}, {nome normalizzato: [codici]}, anno. Scarica POSAS dell'anno (o dell'anno prima) se non c'è."""
    cart = os.path.join(BASE, 'fonti-locali', 'istat'); os.makedirs(cart, exist_ok=True)
    for anno in (OGGI.year, OGGI.year - 1):
        f = os.path.join(cart, f'POSAS_{anno}_it_Comuni.zip')
        if not os.path.exists(f):
            tmp = f + '.part'
            ok = subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', '600', f'https://demo.istat.it/data/posas/POSAS_{anno}_it_Comuni.zip', '-o', tmp]).returncode == 0
            if ok and os.path.getsize(tmp) > 100000: os.replace(tmp, f)
            else:
                if os.path.exists(tmp): os.remove(tmp)
                continue
        pop, nomi = collections.Counter(), {}
        z = zipfile.ZipFile(f)
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), 'utf-8-sig'), delimiter=';'):
            if len(r) < 6 or not r[0].isdigit() or r[2] == '999': continue
            try: pop[r[0]] += int(r[-1])
            except ValueError: continue
            nomi.setdefault(norm(r[1]), set()).add(r[0])
        return pop, nomi, anno
    return {}, {}, None


# --------------------------------------------------------------------------------------------- 2. SIOPE: spesa corrente ed energia elettrica
def siope(cf_ipa):
    """{ipa: {anno: {'corrente': €, 'energia': €, 'mesi': n}}} dai file SIOPE nazionali; risultato in cache finché i file non cambiano."""
    cart = next((c for c in (os.path.join(BASE, 'realized-dati', 'fonti', 'siope'), os.path.join(BASE, 'fonti-locali', 'siope')) if os.path.exists(os.path.join(c, 'SIOPE_ANAGRAFICHE.zip'))), None)
    if not cart: return {}, {}
    anni = [str(a) for a in range(OGGI.year - 2, OGGI.year + 1)]
    file_ = {a: os.path.join(cart, f'SIOPE_USCITE.{a}.zip') for a in anni if os.path.exists(os.path.join(cart, f'SIOPE_USCITE.{a}.zip'))}
    firma = {a: [os.path.getsize(p), int(os.path.getmtime(p))] for a, p in file_.items()}
    cache_f = os.path.join(DATI, 'quadro-siope-cache.json')
    try: cache = json.load(open(cache_f))
    except Exception: cache = {}
    z = zipfile.ZipFile(os.path.join(cart, 'SIOPE_ANAGRAFICHE.zip')); ente = {}
    for r in csv.reader(io.TextIOWrapper(z.open([n for n in z.namelist() if n.startswith('ANAG_ENTI_SIOPE')][0]), 'latin-1')):
        if len(r) > 3 and r[3].zfill(11) in cf_ipa: ente[r[0]] = cf_ipa[r[3].zfill(11)]
    res = cache.get('comuni') or {}; ultimo = cache.get('ultimoMese') or {}
    for a, p in file_.items():
        if (cache.get('firma') or {}).get(a) == firma[a]: continue
        t0 = time.time(); print('SIOPE', a, 'lettura…', flush=True)
        acc = collections.defaultdict(lambda: [0, 0, set()])
        zz = zipfile.ZipFile(p)
        with zz.open(zz.namelist()[0]) as fh:
            for riga in io.TextIOWrapper(fh, 'latin-1'):
                x = riga.rstrip('\r\n').strip('"').split('","')
                if len(x) < 5: continue
                i = ente.get(x[0])
                if not i or not x[3].startswith('1.'): continue
                try: v = int(x[4])
                except ValueError: continue
                o = acc[i]; o[0] += v; o[2].add(x[2])
                if x[3].startswith('1.03.02.05.004'): o[1] += v
                if x[2] > ultimo.get(a, ''): ultimo[a] = x[2]
        for i, (cor, ene, mesi) in acc.items():
            res.setdefault(i, {})[a] = {'corrente': round(cor / 100, 2), 'energia': round(ene / 100, 2), 'mesi': len(mesi)}
        print('SIOPE', a, len(acc), 'Comuni ·', round(time.time() - t0), 's', flush=True)
    json.dump({'firma': firma, 'ultimoMese': ultimo, 'comuni': res}, open(cache_f, 'w'), ensure_ascii=False)
    return res, ultimo


# --------------------------------------------------------------------------------------------- utilità date
def piu_giorni(d, gg):
    try: return (datetime.date.fromisoformat(d[:10]) + datetime.timedelta(days=int(gg))).isoformat()
    except Exception: return ''


def durata_madre(m):
    """fine della convenzione: perfezionamento (o pubblicazione) + DURATA_PREVISTA ANAC (≤10 = anni, altrimenti giorni)."""
    ini = (m.get('DATA_ULTIMO_PERFEZIONAMENTO') or m.get('data_pubblicazione') or '')[:10]
    try: d = float(m.get('DURATA_PREVISTA') or 0)
    except ValueError: d = 0
    if not ini or d <= 0: return ini, ''
    return ini, piu_giorni(ini, d * 365 if d <= 10 else d)


def centrale_di(nome):
    nome = nome or ''
    if CONSIP_RE.search(nome): return 'consip', 'Consip'
    for a in AGGREGATORI:
        if a['_re'].search(nome): return 'aggregatore', a['nome']
    return ('altro', nome.title()) if nome else ('', '')


FASCE = [(0, 999, 'meno di 1.000'), (1000, 2999, '1.000–2.999'), (3000, 4999, '3.000–4.999'), (5000, 9999, '5.000–9.999'), (10000, 19999, '10.000–19.999'),
         (20000, 59999, '20.000–59.999'), (60000, 249999, '60.000–249.999'), (250000, 10**9, '250.000 e oltre')]
def fascia(ab): return next((f for a, b, f in FASCE if a <= (ab or 0) <= b), '') if ab else ''


TIPI_RISCHIO = {'salvaguardia': 'Salvaguardia / ultima istanza', 'contenzioso': 'Contenzioso', 'debito_fuori_bilancio': 'Debiti fuori bilancio'}
TIPI_RUP = ('nuovo_contratto', 'consip', 'salvaguardia', 'pagamento_bollette')


_ALBO = {}
def atti_albo(ipa):
    if ipa not in _ALBO:
        try: _ALBO[ipa] = json.load(open(os.path.join(DATI, 'atti-albo', ipa + '.json')))
        except Exception: _ALBO[ipa] = None
        if len(_ALBO) > 64: _ALBO.pop(next(iter(_ALBO)))
    return _ALBO[ipa]


# v2.22.0: adesioni recenti lette sull'albo quando il CIG non è ancora in ANAC (es. Montesarchio, atto 1620 del 07/12/2026)
MESI = {m: i + 1 for i, m in enumerate(('gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre'))}
_RM = '(' + '|'.join(MESI) + ')'
RE_PER_MESI = re.compile(_RM + r'\s+(20\d\d)\s*(?:/|-|–|al|a)\s*' + _RM + r'\s+(20\d\d)', re.I)
RE_PER_ANNI = re.compile(r'\b(20\d\d)\s*[/\-–]\s*(20\d\d)\b')
RE_DURATA = re.compile(r'(\d{1,2})\s*mesi', re.I)
RE_CONV = re.compile(r'(Energia\s+Elettrica\s*(?:\(?\s*ID\s*)?\d+\)?|Gas\s+Naturale\s*\d+\s*(?:bis)?(?:\s*[,\-–]?\s*Lotto\s*\d+)?|\bEE\s?\d+)', re.I)
RE_ESCL = re.compile(r'integrazion|liquidaz|pagament|rettific|annullament|revoca|rimborso|\bmese di\b|presa d.atto|trasferiment|voltur|subentr|colonnin|accertament|videosorveglianz', re.I)
RE_AMPIO = re.compile(r'immobili|utenze comunali|tutte le utenze|edifici comunali|pubblica illuminazione', re.I)


def _fine_mese(y, m):
    return (datetime.date(y + (m == 12), m % 12 + 1, 1) - datetime.timedelta(days=1)).isoformat()


def _piu_mesi(d, n):
    d = datetime.date.fromisoformat(d[:10]); y, m = divmod(d.month - 1 + n, 12)
    try: return datetime.date(d.year + y, m + 1, d.day).isoformat()
    except ValueError: return _fine_mese(d.year + y, m + 1)


def adesione_albo(ipa, cat, regione, prov, fine_prec, TAB):
    """ultima adesione/affidamento energia letta sull'albo negli ultimi 18 mesi, con periodo o durata nell'oggetto.
    Ritorna None se l'albo non dice nulla di utile. Affidabilità: [Probabile], va confermata col CIG ANAC quando esce."""
    d = atti_albo(ipa)
    if not d: return None
    lim = (OGGI - datetime.timedelta(days=540)).isoformat(); cand = []
    for a in d.get('atti') or []:
        ogg = a.get('oggetto') or ''; da = a.get('data_iso') or ''
        if a.get('tipo') not in ('consip', 'nuovo_contratto') or da < lim or RE_ESCL.search(ogg): continue
        gas, ee = bool(re.search(r'\bgas\b', ogg, re.I)), bool(re.search(r'energia elettrica|\bEE\s?\d', ogg, re.I))
        if (cat == 'gas' and not gas) or (cat == 'elettrica' and not ee): continue
        m1, m2, du = RE_PER_MESI.search(ogg), RE_PER_ANNI.search(ogg), RE_DURATA.search(ogg)
        if m1:
            ini = datetime.date(int(m1.group(2)), MESI[m1.group(1).lower()], 1).isoformat()
            fine = _fine_mese(int(m1.group(4)), MESI[m1.group(3).lower()]) if (m1.group(3).lower(), m1.group(4)) != (m1.group(1).lower(), m1.group(2)) else _piu_mesi(ini, 12)
            if MESI[m1.group(3).lower()] == MESI[m1.group(1).lower()] and m1.group(4) > m1.group(2): fine = (datetime.date.fromisoformat(_piu_mesi(ini, (int(m1.group(4)) - int(m1.group(2))) * 12)) - datetime.timedelta(days=1)).isoformat()
            come, liv = 'periodo scritto nell\'oggetto dell\'atto', 'A'
        elif du:
            n = int(du.group(1))
            # inizio: subito dopo il contratto precedente se scade vicino all'atto, altrimenti l'anno scritto nell'oggetto o la data dell'atto
            if fine_prec and piu_giorni(da, -60) <= fine_prec <= piu_giorni(da, 400): ini = fine_prec
            elif m2 and int(m2.group(1)) > int(da[:4]): ini = m2.group(1) + '-01-01'
            else: ini = da
            fine = _piu_mesi(ini, n); come, liv = f'durata {n} mesi scritta nell\'atto, inizio stimato', 'B'
        elif m2:
            if not RE_AMPIO.search(ogg) or (fine_prec and fine_prec >= OGGI.isoformat()): continue   # solo anni: troppo vago se non riguarda tutti gli immobili o se c'è già un contratto in corso
            ini, fine = m2.group(1) + '-01-01', m2.group(2) + '-12-31'; come, liv = 'anni scritti nell\'oggetto, date stimate', 'C'
        else: continue
        cand.append((bool(RE_AMPIO.search(ogg)), fine, da, a, ini, come, liv))
    if not cand: return None
    _, fine, da, a, ini, come, liv = max(cand, key=lambda x: (x[0], x[1], x[2]))
    ogg = a.get('oggetto') or ''; mc = RE_CONV.search(ogg); conv = re.sub(r'\s+', ' ', mc.group(1)).strip() if mc else ''
    forn, cig_madre, conv_nome = '', '', conv
    if cat == 'elettrica' and re.search(r'CONSIP', ogg, re.I) and conv:
        n = re.search(r'(\d+)', conv).group(1); ed = '23' if n == '2880' else n
        lt = re.search(r'Lotto\s*(\d+)', ogg, re.I); lt = int(lt.group(1)) if lt else lotto_consip(regione, prov)
        k = next((k for k, v in TAB.items() if v.get('lotto') == lt and ('Elettrica %s' % ed) in v.get('convenzione', '')), None)
        if k: forn, cig_madre, conv_nome = TAB[k]['fornitore'], k, TAB[k]['convenzione'] + ' · lotto %d' % lt
    return {'numero': a.get('numero') or '', 'data': da, 'oggetto': ogg[:220], 'url': a.get('url_elenco') or a.get('url') or '',
            'centrale': 'Consip' if re.search(r'CONSIP', ogg, re.I) else '', 'convenzione': conv_nome, 'cigMadre': cig_madre, 'fornitore': forn,
            'inizio': ini, 'fine': fine, 'livello': liv, 'come': come,
            'aff': '[Probabile] letto sull\'atto d\'albo n. %s del %s: CIG non ancora in ANAC' % (a.get('numero') or '?', '/'.join(reversed(da.split('-'))))}


def albo(ipa):
    d = atti_albo(ipa)
    if not d: return None
    risc = {}
    for a in d.get('atti') or []:
        t = a.get('tipo')
        if t in TIPI_RISCHIO:
            r = risc.setdefault(t, {'tipo': TIPI_RISCHIO[t], 'n': 0, 'ultimo': '', 'oggetto': '', 'url': ''})
            r['n'] += 1
            if (a.get('data_iso') or '') >= r['ultimo']: r.update(ultimo=a.get('data_iso') or '', oggetto=(a.get('oggetto') or '')[:200], url=a.get('url_elenco') or '')
    # referente: chi firma più spesso gli atti energia degli ultimi 2 anni (prima contratti e Consip, poi bollette)
    lim = (OGGI - datetime.timedelta(days=730)).isoformat(); cont = collections.Counter(); info = {}
    for a in d.get('atti') or []:
        rs = (a.get('responsabile') or '').strip()
        if not rs or a.get('tipo') not in TIPI_RUP or (a.get('data_iso') or '') < lim: continue
        k = rs.upper(); cont[k] += 3 if a.get('tipo') in ('nuovo_contratto', 'consip') else 1
        if (a.get('data_iso') or '') >= info.get(k, {}).get('ultimo', ''): info[k] = {'nome': rs, 'ufficio': a.get('ufficio') or '', 'ultimo': a.get('data_iso') or '', 'oggetto': (a.get('oggetto') or '')[:160]}
    rup = None
    if cont:
        k, _ = cont.most_common(1)[0]
        rup = dict(info[k], nAtti=sum(1 for a in d.get('atti') or [] if (a.get('responsabile') or '').strip().upper() == k), aff='[Ipotesi] chi firma più spesso gli atti energia; verificare il ruolo di RUP')
    return {'segnali': d.get('segnali') or {}, 'rischi': list(risc.values()), 'rup': rup, 'nAtti': d.get('n_atti') or len(d.get('atti') or []), 'aggiornato': d.get('aggiornato') or ''}


# --------------------------------------------------------------------------------------------- calcolo
def calcola():
    t0 = time.time(); fasi = []
    import mappa_realized as MR
    R = j('rubrica-comuni.json', {'comuni': []})['comuni']
    E = (j('energia-comuni.json', {}) or {}).get('comuni', {})
    RAD = (j('radar-scadenze.json', {}) or {}).get('voci', [])
    MADRI = (j('cig-madri.json', {}) or {}).get('madri', {})
    try: TAB = json.load(open(os.path.join(QUI, 'convenzioni_fornitori.json')))['lotti']
    except Exception: TAB = {}
    RIC = (j('ricette-comuni.json', {}) or {}).get('comuni', {})   # v2.17.0: Comuni senza contratti nel radar recuperati dalle ricette
    fasi.append(('lettura dati', time.time() - t0))
    # abitanti
    pop, nomi, anno_pop = istat()
    usati = {c['istat'] for c in R if c.get('istat') in pop}
    liberi = {k: {x for x in v if x not in usati} for k, v in nomi.items()}
    fasi.append(('ISTAT', time.time() - t0))
    # SIOPE
    cf_ipa = {(c.get('cf') or '').zfill(11): c['ipa'] for c in R if c.get('cf')}
    SI, ultimo_siope = siope(cf_ipa)
    fasi.append(('SIOPE', time.time() - t0))
    # fornitore per CIG (energia-comuni) e voci radar per Comune
    forn_cig = {}
    for ipa, e in E.items():
        for y in e.get('contratti') or []:
            if y.get('fornitore'): forn_cig[(y.get('cig') or '').upper()] = y['fornitore']
    PER = collections.defaultdict(list)
    for v in RAD: PER[v['ipa']].append(v)

    def contratto_anac(ipa, cat):
        L = [v for v in PER.get(ipa, []) if v['categoria'] == cat and v.get('natura') == 'contratto']
        salv = [v for v in PER.get(ipa, []) if v['categoria'] == cat and v.get('natura') == 'salvaguardia']
        if not L:
            rr = (RIC.get(ipa) or {}).get('risultato') if cat == 'elettrica' else None   # v2.17.0: dato ricavato dalle ricette (ricette_comuni.py)
            if not rr: return {'stato': MANCA, 'salvaguardia': bool(salv)}
            cv = rr.get('convenzione') or None
            g = (datetime.date.fromisoformat(rr['fine']) - OGGI).days if rr.get('fine') else None
            return {'stato': rr.get('stato') or 'scadenza non nota', 'tipo': ('Convenzione: ' + (cv.get('centrale') or 'da verificare')) if cv else 'Da verificare (dato dalle ricette)',
                    'convenzionato': bool(cv), 'centraleTipo': 'convenzione' if cv else 'proprio', 'cig': rr.get('cig') or '', 'oggetto': rr.get('oggetto') or '',
                    'procedura': '', 'importo': '', 'fornitore': rr.get('fornitore') or MANCA, 'fonteFornitore': ('ricetta ' + rr['ricetta']) if rr.get('fornitore') else '',
                    'inizio': rr.get('inizio') or MANCA, 'inizioStimato': rr.get('livello') != 'A', 'fine': rr.get('fine') or MANCA, 'livello': rr.get('livello') or 'D',
                    'comeFine': f"ricetta {rr['ricetta']}: {rr.get('aff') or ''}"[:160], 'giorni': g, 'finestra': '', 'primoContatto': '', 'linkAnac': rr.get('fonte') or '',
                    'convenzione': ({'cig': cv.get('cig') or '', 'centrale': cv.get('centrale') or MANCA, 'gara': cv.get('gara') or MANCA, 'lotto': cv.get('lotto') or '',
                                     'inizio': MANCA, 'fine': MANCA, 'aff': 'citata nell\'atto del Comune'} if cv else None),
                    'nContratti': 0, 'salvaguardia': bool(salv), 'ricetta': rr['ricetta'], 'prova': rr.get('prova') or ''}
        attivi = [v for v in L if v.get('dataScadenza') and v['dataScadenza'] >= OGGI.isoformat()]
        # contratto principale: fra quelli in corso e quelli firmati nei 13 mesi prima dell'ultimo, il più grande per importo
        # (evita che un piccolo affidamento per una sola utenza nasconda l'adesione alla convenzione)
        ult = max((v.get('dataSottoscrizione') or '') for v in L)
        lim = piu_giorni(ult, -400) if ult else ''
        pool = attivi + [v for v in L if v not in attivi and (v.get('dataSottoscrizione') or '') >= lim] or L
        def imp(v):
            try: return float(v.get('importo') or 0)
            except ValueError: return 0
        liv = {'A': 0, 'B': 1, 'C': 2, 'C~': 3, 'D': 4}
        scelto = max(pool, key=lambda v: (imp(v), v.get('dataSottoscrizione') or '', -liv.get(v.get('livello'), 5)))
        aq = (scelto.get('accordoQuadro') or '').upper(); m = MADRI.get(aq) if aq else None
        tipo, centrale = centrale_di((m or {}).get('denominazione_amministrazione_appaltante') or (scelto.get('convenzione') or {}).get('centrale'))
        if not tipo and 'ADESIONE' in (scelto.get('procedura') or '').upper(): tipo, centrale = 'convenzione', 'centrale da verificare'
        forn, ffonte = forn_cig.get((scelto.get('cig') or '').upper()), 'CIG ANAC'
        if not forn and m:
            ag = m.get('aggiudicatari') or []
            if not ag and aq in TAB: ag = [{'denominazione': TAB[aq]['fornitore']}]
            if ag: forn, ffonte = ag[0].get('denominazione'), 'vincitore del lotto della convenzione'
        conv = None
        if m or aq:
            ini_c, fine_c = durata_madre(m or {}); aff_c = '[Probabile] perfezionamento + durata prevista del CIG madre (ANAC)' if fine_c else 'durata della convenzione non pubblicata nel CIG madre'
            if not fine_c and 'Elettrica 22' in (TAB.get(aq) or {}).get('convenzione', ''):
                fine_c, aff_c = '2026-12-31', '[Probabile] Consip EE22: forniture fino al 31/12/2026 (ricerca del 14/12/2026)'
            conv = {'cig': aq, 'centrale': centrale or MANCA, 'gara': ((m or {}).get('oggetto_gara') or (TAB.get(aq) or {}).get('convenzione') or MANCA)[:160],
                    'lotto': ((m or {}).get('oggetto_lotto') or '')[:120], 'inizio': ini_c or MANCA, 'fine': fine_c or MANCA,
                    'aff': aff_c}
        g = scelto.get('giorniAllaScadenza')
        if scelto.get('dataScadenza') and scelto.get('dataSottoscrizione') and scelto['dataScadenza'] < scelto['dataSottoscrizione']:
            scelto = dict(scelto, dataScadenza='', unitaDurata='data incoerente nel radar (fine prima dell’inizio): da leggere sull’atto', finestra='', livello='D'); g = None
        return {'stato': 'in corso' if scelto.get('dataScadenza') and scelto['dataScadenza'] >= OGGI.isoformat() else ('scaduto' if scelto.get('dataScadenza') else 'scadenza non nota'),
                'tipo': {'consip': 'Consip', 'aggregatore': 'Aggregatore: ' + centrale, 'altro': 'Accordo quadro di ' + centrale, 'convenzione': 'Convenzione (centrale da verificare)'}.get(tipo, 'Non convenzionato (contratto proprio)'),
                'convenzionato': tipo in ('consip', 'aggregatore', 'convenzione', 'altro'), 'centraleTipo': tipo or 'proprio',
                'cig': scelto.get('cig'), 'oggetto': (scelto.get('oggetto') or '')[:200], 'procedura': scelto.get('procedura') or '', 'importo': scelto.get('importo') or '',
                'fornitore': forn or MANCA, 'fonteFornitore': ffonte if forn else '',
                'inizio': scelto.get('dataSottoscrizione') or MANCA, 'inizioStimato': bool(scelto.get('sottoscrizioneStimata')),
                'fine': scelto.get('dataScadenza') or MANCA, 'livello': scelto.get('livello') or 'D', 'comeFine': scelto.get('unitaDurata') or '',
                'giorni': g if scelto.get('dataScadenza') else None, 'finestra': scelto.get('finestra') or '', 'primoContatto': scelto.get('primoContatto') or '',
                'linkAnac': scelto.get('linkAnac') or '', 'convenzione': conv, 'nContratti': len(L), 'salvaguardia': bool(salv)}

    def contratto(ipa, cat, reg, prov):
        r = contratto_anac(ipa, cat)
        fp = r.get('fine') if r.get('fine') not in (None, MANCA) else ''
        a = adesione_albo(ipa, cat, reg, prov, fp, TAB)
        if not a: return r
        r['albo'] = a
        ip = r.get('inizio') if r.get('inizio') not in (None, MANCA) else ''
        # l'atto d'albo è più recente del contratto ANAC e copre un periodo successivo: diventa il contratto attuale (quello ANAC resta come «precedente»)
        if a['fine'] > fp and a['data'] > ip and a['fine'] >= OGGI.isoformat():
            r['precedente'] = {k: r.get(k) for k in ('stato', 'tipo', 'cig', 'fornitore', 'inizio', 'fine', 'livello', 'comeFine', 'oggetto', 'linkAnac')}
            g = (datetime.date.fromisoformat(a['fine']) - OGGI).days
            r.update(stato='in corso' if a['inizio'] <= OGGI.isoformat() else 'in partenza', cig=MANCA + ' (non ancora in ANAC)', oggetto=a['oggetto'], procedura='',
                     importo='', fornitore=a['fornitore'] or MANCA, fonteFornitore=('vincitore del lotto della convenzione' if a['fornitore'] else ''),
                     inizio=a['inizio'], inizioStimato=a['livello'] != 'A', fine=a['fine'], livello=a['livello'],
                     comeFine='atto d\'albo n. %s del %s · %s' % (a['numero'], '/'.join(reversed(a['data'].split('-'))), a['come']),
                     giorni=g, finestra='', primoContatto=piu_giorni(a['fine'], -180), linkAnac='', fonte='albo')
            if a['centrale'] == 'Consip':
                r.update(tipo='Consip', convenzionato=True, centraleTipo='consip')
                if a['cigMadre']:
                    ini_c, fine_c = durata_madre(MADRI.get(a['cigMadre']) or {})
                    r['convenzione'] = {'cig': a['cigMadre'], 'centrale': 'Consip', 'gara': a['convenzione'], 'lotto': '', 'inizio': ini_c or MANCA, 'fine': fine_c or MANCA,
                                        'aff': '[Probabile] perfezionamento + durata prevista del CIG madre (ANAC)' if fine_c else 'durata della convenzione non pubblicata nel CIG madre'}
                elif a['convenzione']:
                    r['convenzione'] = {'cig': '', 'centrale': 'Consip', 'gara': a['convenzione'], 'lotto': '', 'inizio': MANCA, 'fine': MANCA, 'aff': 'citata nell\'atto d\'albo'}
        return r

    def aderenze(ipa):
        """tutte le adesioni a Consip e agli aggregatori trovate nei CIG (energia e gas), con l'ultima data e la copertura stimata"""
        out = {}
        for v in PER.get(ipa, []):
            if v['categoria'] == 'illuminazione' or v.get('natura') != 'contratto': continue
            aq = (v.get('accordoQuadro') or '').upper(); m = MADRI.get(aq)
            if not m: continue
            tipo, nome = centrale_di(m.get('denominazione_amministrazione_appaltante'))
            if tipo not in ('consip', 'aggregatore'): continue
            o = out.setdefault(nome, {'nome': nome, 'tipo': tipo, 'ultimo': '', 'fine': '', 'cig': '', 'categorie': set(), 'n': 0})
            o['n'] += 1; o['categorie'].add(v['categoria'])
            if (v.get('dataSottoscrizione') or '') >= o['ultimo']: o.update(ultimo=v.get('dataSottoscrizione') or '', cig=v.get('cig') or '')
            if (v.get('dataScadenza') or '') > o['fine']: o['fine'] = v.get('dataScadenza') or ''
        for o in out.values():
            o['categorie'] = sorted(o['categorie'])
            o['attuale'] = bool(o['fine'] and o['fine'] >= OGGI.isoformat()) or bool(o['ultimo'] and o['ultimo'] >= (OGGI - datetime.timedelta(days=540)).isoformat())
        return sorted(out.values(), key=lambda o: o['ultimo'], reverse=True)

    comuni = {}
    for c in R:
        ipa = c['ipa']; reg = c.get('regione') or MR.REG_DI.get(c.get('provincia'), ''); prov = c.get('provincia') or ''
        # abitanti
        ab, fab = 0, ''
        if c.get('istat') in pop: ab, fab = pop[c['istat']], f'ISTAT 1/1/{anno_pop}'
        else:
            cand = liberi.get(norm(c.get('nome'))) or set()
            if len(cand) == 1: ab, fab = pop[next(iter(cand))], f'ISTAT 1/1/{anno_pop} (abbinato per nome: codice ISTAT cambiato)'
        if not ab and c.get('abitanti'): ab, fab = int(c['abitanti']), 'ISTAT 1/1/2025 (rubrica)'
        # spesa
        s = SI.get(ipa, {}); anni_pieni = sorted(a for a, x in s.items() if x.get('mesi') == 12 and int(a) < OGGI.year)   # l'anno in corso non è mai completo
        ar = anni_pieni[-1] if anni_pieni else ''
        x = s.get(ar, {}) if ar else {}
        ene = x.get('energia') or 0; cor = x.get('corrente') or 0
        if not ene:
            tt = (E.get(ipa, {}).get('totali') or {})
            ar_e = next((a for a in (str(OGGI.year - 1), str(OGGI.year - 2)) if tt.get(a)), '')
            if ar_e: ene, ar = tt[ar_e], ar or ar_e
        spesa = {'anno': ar or MANCA, 'energia': round(ene, 2) if ene else None, 'corrente': round(cor, 2) if cor else None,
                 'euroAb': round(ene / ab, 2) if ene and ab else None, 'pctCorrente': round(ene / cor * 100, 2) if ene and cor else None,
                 'serie': {a: {'energia': v.get('energia'), 'corrente': v.get('corrente'), 'mesi': v.get('mesi')} for a, v in sorted(s.items())}}
        # aggregatore
        ade = aderenze(ipa)
        pot = [a for a in AGGREGATORI if reg in a['regioni'] or prov in a['prov']]
        agg_att = [o for o in ade if o['tipo'] == 'aggregatore' and o['attuale']]
        agg_pas = [o for o in ade if o['tipo'] == 'aggregatore' and not o['attuale']]
        consip_att = [o for o in ade if o['tipo'] == 'consip' and o['attuale']]
        if agg_att: stato, ente = 'aderisce', agg_att[0]['nome']
        elif pot: stato, ente = 'potrebbe', pot[0]['nome']
        else: stato, ente = 'nessuno', ''
        info_pot = pot[0] if pot else None
        if stato == 'aderisce': info_pot = next((a for a in AGGREGATORI if a['nome'] == ente), info_pot)
        lc = lotto_consip(reg, prov)
        consip_lotto = next(({'cig': k, **v} for k, v in TAB.items() if v.get('lotto') == lc and 'Elettrica 23' in v.get('convenzione', '')), None) if lc else None
        aggregatore = {'stato': stato, 'ente': ente, 'aderenze': ade, 'passate': [o['nome'] for o in agg_pas], 'consip': bool(consip_att),
                       'consipPassato': bool([o for o in ade if o['tipo'] == 'consip']) and not consip_att,
                       'potenziale': ({k: info_pot[k] for k in ('nome', 'offerta', 'inizio', 'fine', 'spread', 'aff', 'fonte')} if info_pot else None),
                       'consipLotto': consip_lotto,
                       'aff': '[Certo] adesione letta nei CIG ANAC' if stato == 'aderisce' else ('[Probabile] aggregatore che fa gare energia nella regione' if stato == 'potrebbe' else '[Probabile] nessun aggregatore regionale che fa energia: solo Consip o gare proprie')}
        comuni[ipa] = {'nome': c.get('nome'), 'prov': prov, 'regione': reg, 'abitanti': ab or None, 'fonteAbitanti': fab or MANCA, 'fascia': fascia(ab),
                       'spesa': spesa, 'aggregatore': aggregatore,
                       'elettrica': contratto(ipa, 'elettrica', reg, prov), 'gas': contratto(ipa, 'gas', reg, prov), 'albo': albo(ipa)}
    fasi.append(('contratti, aggregatori, albo', time.time() - t0))
    # benchmark €/abitante: mediana della stessa fascia di popolazione, nella regione e in Italia
    grp_r, grp_i = collections.defaultdict(list), collections.defaultdict(list)
    for q in comuni.values():
        v = q['spesa']['euroAb']
        if v and q['fascia'] and 0 < v < 2000: grp_r[(q['regione'], q['fascia'])].append(v); grp_i[q['fascia']].append(v)
    for q in comuni.values():
        v = q['spesa']['euroAb']; Lr = grp_r.get((q['regione'], q['fascia']), []); Li = grp_i.get(q['fascia'], [])
        b = {'fascia': q['fascia'] or MANCA, 'medianaRegione': round(statistics.median(Lr), 2) if len(Lr) >= 5 else None, 'nRegione': len(Lr),
             'medianaItalia': round(statistics.median(Li), 2) if len(Li) >= 5 else None, 'nItalia': len(Li)}
        if v and len(Lr) >= 5:
            b['posizione'] = round(sum(1 for x in Lr if x < v) / len(Lr) * 100)
            b['scarto'] = round((v / b['medianaRegione'] - 1) * 100, 1)
        q['benchmark'] = b
    fasi.append(('benchmark', time.time() - t0))
    out = {'creato': OGGI.isoformat(), 'anniSiope': ultimo_siope, 'annoIstat': anno_pop,
           'aggregatori': [{k: v for k, v in a.items() if not k.startswith('_')} for a in AGGREGATORI], 'comuni': comuni,
           'fonti': {'abitanti': 'ISTAT POSAS, popolazione residente al 1° gennaio', 'spesa': 'SIOPE uscite (pagamenti di cassa lordi IVA): codici 1.* = spesa corrente, 1.03.02.05.004 = energia elettrica',
                     'contratti': 'radar-scadenze.json (CIG ANAC; livelli A letta sull’atto, B perfezionamento + durata, C stima, C~ stima dalla cadenza dei rinnovi, D senza durata) e, se più recenti, le adesioni lette sugli atti d’albo (CIG non ancora in ANAC)',
                     'convenzioni': 'cig-madri.json (CIG madre ANAC: centrale, perfezionamento, durata prevista, aggiudicatari) e convenzioni_fornitori.json',
                     'aggregatori': 'ricerca del 14/12/2026 (Consorzi_energia_per_regione.xlsx) e CIG madre ANAC', 'albo': 'atti-albo (atti letti dagli albi pretori)'}}
    tmp = OUT + '.tmp'; json.dump(out, open(tmp, 'w'), ensure_ascii=False); os.replace(tmp, OUT)
    dur = time.time() - t0
    st = collections.Counter(q['aggregatore']['stato'] for q in comuni.values())
    print(f"quadro-comuni.json: {len(comuni)} Comuni · aggregatore {dict(st)} · abitanti {sum(1 for q in comuni.values() if q['abitanti'])} · €/ab {sum(1 for q in comuni.values() if q['spesa']['euroAb'])} · % spesa corrente {sum(1 for q in comuni.values() if q['spesa']['pctCorrente'])}")
    print('durata', f'{dur:.0f} s', '· fasi:', ' · '.join(f'{n} {t:.0f}s' for n, t in fasi), '· ritmo', f'{len(comuni) / max(dur, 1):.0f} Comuni/s')
    return out


# --------------------------------------------------------------------------------------------- elenco scadenze (pagina e xlsx)
_CACHE = {}
def quadro():
    try: m = os.path.getmtime(OUT)
    except OSError: return {'comuni': {}}
    if _CACHE.get('m') != m: _CACHE.update(m=m, q=json.load(open(OUT)))
    return _CACHE['q']


def per_comune(ipa): return quadro().get('comuni', {}).get(ipa)


def righe_scadenze(categoria='elettrica', regione='', prov=''):
    """una riga per OGNI Comune (anche senza dati, con «dato mancante»), ordinate per scadenza"""
    out = []
    for ipa, q in quadro().get('comuni', {}).items():
        if regione and q['regione'] != regione: continue
        if prov and q['prov'] != prov: continue
        k = q.get(categoria) or {}; a = q['aggregatore']; cv = k.get('convenzione') or {}
        if k.get('stato') == MANCA: tipo = MANCA
        else: tipo = k.get('tipo') or MANCA
        conv = 'convenzionato' if k.get('convenzionato') else ('non convenzionato' if k.get('stato') not in (None, MANCA) else MANCA)
        out.append({'ipa': ipa, 'comune': q['nome'], 'prov': q['prov'], 'regione': q['regione'] or MANCA, 'abitanti': q['abitanti'] or MANCA,
                    'convenzionato': conv, 'tipo': tipo, 'fornitore': k.get('fornitore') or MANCA, 'cig': k.get('cig') or MANCA,
                    'inizio': k.get('inizio') or MANCA, 'fine': k.get('fine') or MANCA, 'stato': k.get('stato') or MANCA,
                    'giorni': k.get('giorni') if k.get('giorni') is not None else MANCA, 'finestra': k.get('finestra') or MANCA,
                    'affidabilita': (k.get('livello') + (' · ' + k['comeFine'] if k.get('comeFine') else '')) if k.get('livello') else MANCA,
                    'convenzione': (cv.get('gara') or MANCA) if cv else ('—' if conv == 'non convenzionato' else MANCA),
                    'inizioConvenzione': cv.get('inizio', MANCA) if cv else ('—' if conv == 'non convenzionato' else MANCA),
                    'fineConvenzione': cv.get('fine', MANCA) if cv else ('—' if conv == 'non convenzionato' else MANCA),
                    'aggregatore': {'aderisce': 'aderisce: ', 'potrebbe': 'potrebbe aderire: ', 'nessuno': 'nessuno (solo Consip)'}[a['stato']] + (a['ente'] or ''),
                    'salvaguardia': 'sì' if k.get('salvaguardia') else '', 'euroAb': q['spesa']['euroAb'] if q['spesa']['euroAb'] is not None else MANCA,
                    'pctCorrente': q['spesa']['pctCorrente'] if q['spesa']['pctCorrente'] is not None else MANCA})
    # prima i contratti in corso (dalla scadenza più vicina), poi gli scaduti (dal più recente), infine «dato mancante»
    o_ = OGGI.isoformat()
    out.sort(key=lambda r: ((0, r['fine']) if r['fine'] != MANCA and r['fine'] >= o_ else (1, ''.join(chr(255 - ord(ch)) for ch in r['fine'])) if r['fine'] != MANCA else (2, ''), r['comune']))
    return out


COLONNE = [('comune', 'Comune', 26), ('prov', 'Prov.', 6), ('regione', 'Regione', 16), ('abitanti', 'Abitanti', 10), ('convenzionato', 'Convenzionato?', 16),
           ('tipo', 'Come compra', 30), ('fornitore', 'Fornitore', 28), ('cig', 'CIG', 12), ('inizio', 'Inizio contratto', 14), ('fine', 'Fine contratto', 14),
           ('stato', 'Stato', 16), ('giorni', 'Giorni alla scadenza', 10), ('finestra', 'Finestra', 14), ('affidabilita', 'Affidabilità della data', 34),
           ('convenzione', 'Convenzione', 40), ('inizioConvenzione', 'Inizio convenzione', 14), ('fineConvenzione', 'Fine convenzione', 14),
           ('aggregatore', 'Soggetto aggregatore', 30), ('salvaguardia', 'Salvaguardia', 8), ('euroAb', '€ energia per abitante', 10), ('pctCorrente', '% su spesa corrente', 10)]


def xlsx(regione='', prov=''):
    """Excel (scrittura veloce, in cache finché il quadro non cambia): fogli Energia elettrica, Gas, Legenda"""
    quadro(); chiave = (_CACHE.get('m'), regione, prov)
    if _CACHE.get('xk') == chiave: return _CACHE['xb']
    import openpyxl
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = openpyxl.Workbook(write_only=True); rosso = Font(color='B91C1C', italic=True)
    for nome, cat in (('Energia elettrica', 'elettrica'), ('Gas', 'gas')):
        ws = wb.create_sheet(nome); ws.freeze_panes = 'B2'
        for i, (_, _, w) in enumerate(COLONNE, 1): ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
        tt = []
        for _, t, _ in COLONNE:
            c = WriteOnlyCell(ws, value=t); c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0B1FD6'); tt.append(c)
        ws.append(tt); n = 1
        for r in righe_scadenze(cat, regione, prov):
            riga = []
            for k, _, _ in COLONNE:
                v = r[k]
                if v == MANCA: c = WriteOnlyCell(ws, value=v); c.font = rosso; riga.append(c)
                else: riga.append(v)
            ws.append(riga); n += 1
        ws.auto_filter.ref = f'A1:{openpyxl.utils.get_column_letter(len(COLONNE))}{n}'
    lg = wb.create_sheet('Legenda'); lg.column_dimensions['A'].width = 160
    q = quadro()
    for t in ['Elenco di TUTTI i Comuni con la scadenza del contratto di energia elettrica e gas. Dove il dato non c’è è scritto «dato mancante»: il Comune non viene mai tolto.',
              'Convenzionato = il CIG del contratto è collegato a una convenzione (Consip o soggetto aggregatore regionale) o a un accordo quadro di un altro ente.',
              'Affidabilità della data: A = letta sull’atto · B = perfezionamento ANAC + durata · C = stima (convenzione, anno nell’oggetto) · C~ = stima dalla cadenza dei rinnovi (±2–4 mesi) · D = senza durata.',
              'Fine convenzione = perfezionamento del CIG madre + durata prevista ANAC: [Probabile], da confermare sulla guida alla convenzione.',
              'Soggetto aggregatore: «aderisce» = adesione trovata nei CIG; «potrebbe aderire» = l’aggregatore della regione fa gare energia per i Comuni; «nessuno» = solo Consip o gare proprie.',
              '€ per abitante e % su spesa corrente: SIOPE (pagamenti di cassa lordi IVA) dell’ultimo anno completo; abitanti ISTAT.',
              f'Dati del {q.get("creato", "")} · fonti: ' + '; '.join(f'{k}: {v}' for k, v in (q.get('fonti') or {}).items())]:
        c = WriteOnlyCell(lg, value=t); c.alignment = Alignment(wrap_text=True, vertical='top'); lg.append([c])
    b = io.BytesIO(); wb.save(b); _CACHE.update(xk=chiave, xb=b.getvalue()); return _CACHE['xb']


def pagina():
    """pagina /scadenze-comuni: tabella filtrabile (dati da /api/scadenze-comuni) e scarico xlsx"""
    return '''<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Scadenze contratti dei Comuni</title>
<style>body{font:14px system-ui,sans-serif;color:#111827;background:#fff;margin:14px}h1{font-size:20px;margin:0 0 6px}.f{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:8px 0}
select,input{font:inherit;padding:3px 6px}table{border-collapse:collapse;width:100%;font-size:12.5px}th,td{border-bottom:1px solid #e5e7eb;padding:4px 6px;text-align:left;vertical-align:top}
th{background:#0b1fd6;color:#fff;position:sticky;top:0;cursor:pointer}.m{color:#b91c1c;font-style:italic}.n{text-align:right}.b{background:#0b1fd6;color:#fff;border-radius:8px;padding:5px 10px;text-decoration:none}
.nota{color:#4b5563;font-size:12px}.conv{color:#1d4ed8;font-weight:600}.nonconv{color:#374151}</style></head><body>
<h1>📅 Scadenze dei contratti di tutti i Comuni</h1>
<p class="nota">Una riga per ogni Comune. Dove la data o il fornitore non si conoscono è scritto <span class="m">dato mancante</span>. Affidabilità: A letta sull’atto · B ANAC (perfezionamento + durata) · C stima · C~ stima dalla cadenza dei rinnovi · D senza durata.</p>
<div class="f"><label>Categoria <select id="cat"><option value="elettrica">energia elettrica</option><option value="gas">gas</option></select></label>
<label>Regione <select id="reg"><option value="">tutte</option></select></label>
<label>Convenzionato <select id="conv"><option value="">tutti</option><option>convenzionato</option><option>non convenzionato</option><option>dato mancante</option></select></label>
<label>Scadenza <select id="fin"><option value="">tutte</option><option value="scaduto">scaduto</option><option value="entro 6 mesi">entro 6 mesi</option><option value="entro 12 mesi">entro 12 mesi</option><option value="oltre 12 mesi">oltre 12 mesi</option><option value="dato mancante">dato mancante</option></select></label>
<label>Aggregatore <select id="agg"><option value="">tutti</option><option value="aderisce">aderisce</option><option value="potrebbe">potrebbe aderire</option><option value="nessuno">nessuno</option></select></label>
<label>Cerca <input id="q" placeholder="Comune o fornitore"></label><a id="xl" class="b" href="/api/scadenze-comuni.xlsx">⬇ Scarica Excel</a><span id="n" class="nota"></span></div>
<table><thead><tr><th>Comune</th><th>Prov.</th><th class="n">Abitanti</th><th>Convenzionato?</th><th>Come compra</th><th>Fornitore</th><th>Inizio</th><th>Fine</th><th>Affidabilità</th><th>Convenzione (inizio → fine)</th><th>Aggregatore</th><th class="n">€/ab</th><th class="n">% sp. corr.</th></tr></thead><tbody id="t"></tbody></table>
<script>
const M='dato mancante', $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const v=x=>x===M?'<span class="m">dato mancante</span>':esc(x), dt=x=>x===M||x==='—'?v(x):esc(String(x).split('-').reverse().join('/'));
let R=[];
async function carica(){ const r=await fetch('/api/scadenze-comuni?cat='+$('cat').value); R=(await r.json()).righe;
  const regs=[...new Set(R.map(x=>x.regione))].sort(); const s=$('reg'), cur=s.value; s.innerHTML='<option value="">tutte</option>'+regs.map(x=>`<option ${x===cur?'selected':''}>${esc(x)}</option>`).join(''); disegna(); }
function disegna(){ const reg=$('reg').value, cv=$('conv').value, fi=$('fin').value, ag=$('agg').value, q=$('q').value.toLowerCase();
  const V=R.filter(x=>(!reg||x.regione===reg)&&(!cv||x.convenzionato===cv)&&(!fi||x.finestra===fi)&&(!ag||x.aggregatore.startsWith(ag==='potrebbe'?'potrebbe':ag))&&(!q||(x.comune+' '+x.fornitore).toLowerCase().includes(q)));
  $('n').textContent=V.length+' Comuni'; $('xl').href='/api/scadenze-comuni.xlsx'+(reg?'?regione='+encodeURIComponent(reg):'');
  $('t').innerHTML=V.slice(0,3000).map(x=>`<tr><td><a href="/scheda/${x.ipa}" target="_blank">${esc(x.comune)}</a></td><td>${esc(x.prov)}</td><td class="n">${x.abitanti===M?v(M):Number(x.abitanti).toLocaleString('it-IT')}</td><td class="${x.convenzionato==='convenzionato'?'conv':'nonconv'}">${v(x.convenzionato)}</td><td>${v(x.tipo)}</td><td>${v(x.fornitore)}</td><td>${dt(x.inizio)}</td><td><b>${dt(x.fine)}</b>${x.giorni!==M?`<br><small>${esc(x.finestra)}</small>`:''}</td><td><small>${v(x.affidabilita)}</small></td><td><small title="${esc(x.convenzione)}">${x.convenzione.length>90?esc(x.convenzione.slice(0,90))+'…':v(x.convenzione)}<br>${dt(x.inizioConvenzione)} → ${dt(x.fineConvenzione)}</small></td><td><small>${esc(x.aggregatore)}</small></td><td class="n">${x.euroAb===M?v(M):Number(x.euroAb).toFixed(1).replace('.',',')}</td><td class="n">${x.pctCorrente===M?v(M):Number(x.pctCorrente).toFixed(1).replace('.',',')+'%'}</td></tr>`).join('')+(V.length>3000?`<tr><td colspan=13 class="nota">… altri ${V.length-3000}: usa i filtri o scarica l’Excel (contiene tutti i Comuni).</td></tr>`:''); }
['reg','conv','fin','agg'].forEach(i=>$(i).onchange=disegna); $('q').oninput=disegna; $('cat').onchange=carica; carica();
</script></body></html>'''


if __name__ == '__main__':
    calcola()
