"""VinS Realized · RICETTE per i Comuni senza scadenza del contratto di energia elettrica (v2.17.0, 14/12/2026).
Solo Python, nessun modello linguistico, zero crediti Claude: gira da solo nel giro notturno (passo «ricette» di aggiorna_notte.sh).

Bersaglio: i Comuni che nel quadro (quadro-comuni.json) hanno l'energia elettrica a «dato mancante» (nessun contratto nel radar ANAC),
più quelli già recuperati da una ricetta (per tenerli aggiornati).

Catalogo di ricette, provate IN ORDINE per ogni Comune; la ricetta che riesce si ricorda per Comune e la volta dopo si prova per prima.
  Rete (lente e dichiarate, una richiesta alla volta per sito, stop di un'ora dopo un 403 o una connessione chiusa: niente aggiramenti)
    albo-dai-link       (v2.18.0) fotografia ogni 3 giorni delle pubblicazioni in corso Urbi e Hypersic, seguendo i link d'albo
                        (spesso la home è WordPress o Halley ma l'albo vero è su un'altra piattaforma)
    veneres-settimana   (v2.18.0) fotografia settimanale di VenereWeb, che non mostra lo storico: lo storico si costruisce da qui
    albo-rileggi        rilegge l'albo con il lettore della piattaforma (estrai_atti_energia): mai letti, letti da più di 30 giorni,
                        o falliti per errori di rete (non per blocchi)
    trasparenza         Amministrazione Trasparente › Provvedimenti / Bandi (percorso alternativo all'albo)
    wordpress-ricerca   ricerca nativa di WordPress (/wp-json/wp/v2/search) su pagine, articoli e tipi personalizzati
  Senza rete (leggono gli atti già nell'archivio dati/atti-albo e i file ANAC già scaricati)
    cig-anac            CIG citato negli atti → file ANAC della regione, QUALSIASI codice CPV (il radar guarda solo i CPV energia)
    periodo-atto        periodo scritto nell'oggetto dell'atto: «dal … al …», «periodo febbraio 2026/gennaio 2027», «anno 2026», «per 12 mesi»
    convenzione-citata  adesione a una convenzione citata (Consip EE2x, lotto N) → fornitore del lotto
    fornitore-bollette  fornitore delle bollette liquidate negli ultimi 9 mesi (solo fornitore, senza data)
    titoli-atti         (v2.21.0) solo i titoli degli atti degli ultimi 4 anni, anche senza «energia elettrica» nel titolo se c'è il fornitore:
                        date con il mese in lettere, intervalli, bienni; fornitore il più citato negli ultimi 18 mesi. Niente PDF.

Uscite (si aggiunge, non si sostituisce: il risultato vecchio passa nella «storia» del Comune):
  dati/ricette-comuni.json   per Comune: tentativi per ricetta (quando, esito, nota), ricetta riuscita, risultato; giri con i tempi
  quadro_comuni.py legge il risultato quando il radar non ha contratti (colonna Affidabilità: «ricetta <nome>»).

Uso:
  python3 ricette_comuni.py                  # giro completo: rete (al massimo RICETTE_ORE, default 2) poi senza rete
  python3 ricette_comuni.py --senza-rete     # solo le ricette che non usano la rete (pochi secondi)
  python3 ricette_comuni.py piattaforme      # conta le piattaforme dei Comuni bersaglio e perché l'albo non ha dato la scadenza
  python3 ricette_comuni.py stato            # quanti Comuni ha recuperato ogni ricetta
  python3 ricette_comuni.py prova <ipa>      # prova tutte le ricette su un Comune e stampa cosa trova (non salva)
  python3 ricette_comuni.py --solo c_a001,c_b002   # giro solo su alcuni Comuni (prove)
"""
import json, os, re, sys, time, datetime, glob, io, csv, zipfile, collections, threading, calendar
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
OUT = os.environ.get('RICETTE_OUT') or os.path.join(D, 'ricette-comuni.json')   # RICETTE_OUT: file diverso per le prove
C = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))
ANAC = os.path.join(C, 'fonti', 'anac')
OGGI = datetime.date.today(); O = OGGI.isoformat()
MANCA = 'dato mancante'
AGENTE = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-ricette/1.0; +https://www.realizedpa.it)'}   # dichiarato, mai travestito
ORE = float(os.environ.get('RICETTE_ORE', '2'))
PARALLELI = int(os.environ.get('RICETTE_PARALLELI', '6'))   # siti diversi in parallelo; lo stesso sito sempre uno alla volta
# ogni quanti giorni si riprova una ricetta di rete: dopo un fallimento, dopo un blocco del sito (403), dopo un successo
RIPROVA = {'fallita': 7, 'bloccato': 30, 'riuscita': 30}

EE = re.compile(r'energia elettrica|fornitur[ae] (di )?energia|fornitur[ae] elettric|utenz[ae] elettric|elettricit|servizio luce|'
                r'\bee ?\d{2}\b|energia elettrica \d{2}', re.I)
NON_FORNITURA = re.compile(r'manutenzion|riparazion|lavori|progettazion|impianto fotovoltaico|colonnin|ricarica|efficientamento|relamping|'
                           r'\bled\b|project financing|telefon|gas naturale|metano', re.I)
ESCLUDI = re.compile(r'benchmonitor|monitoraggio|consulenz|diagnosi|audit energetic|paesaggistic|urbanistic|fotovoltaic|colonnin|ricarica|'
                     r'comunit[aà] energetic|connession|allacci|spostamento|cabina|gruppo elettrogeno', re.I)
FORNITURA_ANAC = re.compile(r'energia elettrica|elettricit|fornitura elettrica|\bee ?\d{2}\b', re.I)
SERVIZIO_LUCE = re.compile(r'servizio luce|\bsl ?\d\b|gestione|concessione|manutenzion|lavori|contatore|subentro|allaccio|progettazion|realizzazion', re.I)
MESI = {'gennaio': 1, 'febbraio': 2, 'marzo': 3, 'aprile': 4, 'maggio': 5, 'giugno': 6, 'luglio': 7, 'agosto': 8,
        'settembre': 9, 'ottobre': 10, 'novembre': 11, 'dicembre': 12}
NUM = {'dodici': 12, 'diciotto': 18, 'ventiquattro': 24, 'trentasei': 36}
D_RX = r'(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d{2})'
RX_DAL_AL = re.compile(r'\bdal(?:l[\'’]| )?\s*' + D_RX + r'\s*(?:al|fino al|sino al|a tutto il)\s*' + D_RX, re.I)
RX_FINO = re.compile(r'\b(?:fino al|sino al|con scadenza (?:al|il)|scadenza)\s*' + D_RX, re.I)
RX_PERIODO_MESI = re.compile(r'\b(' + '|'.join(MESI) + r')\s*(20\d{2})\s*(?:/|-|–|al|a|fino a)\s*(' + '|'.join(MESI) + r')\s*(20\d{2})', re.I)
RX_ANNO = re.compile(r'\b(?:anno|annualit[aà]|esercizio)\s*(20\d{2})\b', re.I)
RX_N_MESI = re.compile(r'\b(?:per|durata(?: di)?|periodo di)\s*(\d{1,2}|dodici|diciotto|ventiquattro|trentasei)\s*mesi\b', re.I)
RX_CONV = re.compile(r'\b(?:ee|energia elettrica)\s?(\d{2})\b', re.I)
RX_LOTTO = re.compile(r'\blotto\s*(?:n\.?\s*)?(\d{1,2})\b', re.I)
LOCK = threading.Lock()


# ---------------------------------------------------------------------------------------------------------- utilità
def j(p, d=None):
    try: return json.load(open(p))
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d


def iso(g, m, a):
    try: return datetime.date(int(a), int(m), int(g)).isoformat()
    except ValueError: return ''


def fine_mese(a, m): return datetime.date(int(a), int(m), calendar.monthrange(int(a), int(m))[1]).isoformat()


def piu_mesi(d, n):
    try: x = datetime.date.fromisoformat(d[:10])
    except Exception: return ''
    m = x.month - 1 + n; a = x.year + m // 12; m = m % 12 + 1
    return (datetime.date(a, m, min(x.day, calendar.monthrange(a, m)[1])) - datetime.timedelta(days=1)).isoformat()


def piu_giorni(d, n):
    try: return (datetime.date.fromisoformat(d[:10]) + datetime.timedelta(days=int(n))).isoformat()
    except Exception: return ''


def host_di(u):
    try: return urlparse(u if '//' in u else 'https://' + u).netloc.lower()
    except Exception: return ''


def stato_da_fine(fine):
    if not fine: return 'scadenza non nota'
    return 'in corso' if fine >= O else 'scaduto'


# ---------------------------------------------------------------------------------------------------------- dati
class Contesto:
    """tutto quello che serve alle ricette, letto una volta sola"""
    def __init__(self):
        t0 = time.time()
        self.Q = (j(os.path.join(D, 'quadro-comuni.json'), {}) or {}).get('comuni', {})
        self.P = {x['ipa']: x for x in j(os.path.join(D, 'albo-piattaforme.json'), []) or []}
        self.LET = j(os.path.join(D, 'albo-letture.json'), {}) or {}
        self.R = {c['ipa']: c for c in (j(os.path.join(D, 'rubrica-comuni.json'), {'comuni': []}) or {}).get('comuni', [])}
        self.MADRI = (j(os.path.join(D, 'cig-madri.json'), {}) or {}).get('madri', {})
        self.TAB = (j(os.path.join(QUI, 'convenzioni_fornitori.json'), {}) or {}).get('lotti', {})
        self.S = j(OUT, {}) or {}
        self.S.setdefault('comuni', {}); self.S.setdefault('giri', [])
        self._anac = None
        self.t_lettura = time.time() - t0

    def bersaglio(self):
        out = []
        for ipa, q in self.Q.items():
            e = q.get('elettrica') or {}
            if e.get('stato') == MANCA or e.get('ricetta'):   # quando arriva un contratto ANAC nel radar il Comune esce dal bersaglio
                out.append(ipa)
        return sorted(out)

    def atti(self, ipa):
        A = j(os.path.join(D, 'atti-albo', ipa + '.json'), {}) or {}
        return A.get('atti') or []

    def regione(self, ipa):
        return (self.Q.get(ipa) or {}).get('regione') or (self.R.get(ipa) or {}).get('regione') or ''

    # indice ANAC: si legge una volta sola, per i CIG citati negli atti energia di TUTTI i Comuni bersaglio
    def anac(self):
        if self._anac is not None: return self._anac
        t0 = time.time(); hit, agg = {}, collections.defaultdict(list)
        cig_cercati = {c.upper() for i in self.bersaglio() for a in atti_ee(self, i) for c in a.get('cig') or []}
        for z in sorted(glob.glob(os.path.join(ANAC, '*', 'cig_csv_*.zip'))):
            try: Z = zipfile.ZipFile(z)
            except Exception: continue
            for n in Z.namelist():
                with Z.open(n) as fh:
                    r = csv.reader(io.TextIOWrapper(fh, 'utf-8', errors='replace'), delimiter=';'); h = next(r, None) or []
                    if 'cig' not in h: continue
                    ic = h.index('cig')
                    for row in r:
                        if len(row) > ic and row[ic].upper() in cig_cercati: hit[row[ic].upper()] = dict(zip(h, row))
        for z in glob.glob(os.path.join(ANAC, '*', 'aggiudicatari_csv.zip')) + glob.glob(os.path.join(ANAC, 'aggiudicatari_csv.zip')):
            try: Z = zipfile.ZipFile(z)
            except Exception: continue
            for n in Z.namelist():
                with Z.open(n) as fh:
                    r = csv.reader(io.TextIOWrapper(fh, 'utf-8', errors='replace'), delimiter=';'); h = next(r, None) or []
                    if 'cig' not in h or 'denominazione' not in h: continue
                    ic, idn = h.index('cig'), h.index('denominazione')
                    for row in r:
                        if len(row) > idn and row[ic].upper() in hit and row[idn] not in agg[row[ic].upper()]: agg[row[ic].upper()].append(row[idn])
        self._anac = (hit, agg); self.t_anac = time.time() - t0
        return self._anac


def atti_ee(ctx, ipa, giorni=900):
    """atti su fornitura di energia elettrica degli ultimi ~2,5 anni, dal più recente"""
    lim = (OGGI - datetime.timedelta(days=giorni)).isoformat()
    return [a for a in ctx.atti(ipa) if (a.get('data_iso') or '') >= lim and EE.search(a.get('oggetto') or '') and not ESCLUDI.search(a.get('oggetto') or '')
            and not (NON_FORNITURA.search(a.get('oggetto') or '') and not re.search(r'fornitura|consumi|bollett|liquidazion', a.get('oggetto') or '', re.I))]


def risultato(ricetta, aff, livello, fine='', inizio='', fornitore='', cig='', oggetto='', convenzione=None, fonte='', prova=''):
    return {'ricetta': ricetta, 'quando': O, 'fine': fine, 'inizio': inizio, 'fornitore': fornitore, 'cig': cig, 'oggetto': (oggetto or '')[:220],
            'convenzione': convenzione, 'livello': livello, 'aff': aff, 'fonte': fonte, 'prova': (prova or '')[:240], 'stato': stato_da_fine(fine)}


# ---------------------------------------------------------------------------------------------------------- ricette senza rete
def r_cig_anac(ctx, ipa):
    atti = atti_ee(ctx, ipa)
    cigs = [(c.upper(), a) for a in atti for c in a.get('cig') or []]
    if not cigs: return None, 'nessun CIG negli atti energia'
    hit, agg = ctx.anac()
    migliori = []
    for c, a in cigs:
        h = hit.get(c)
        if not h: continue
        ogg = ((h.get('oggetto_lotto') or '') + ' ' + (h.get('oggetto_gara') or '')).strip()
        aq = (h.get('cig_accordo_quadro') or '').upper(); m = ctx.MADRI.get(aq) if aq else None
        madre_ee = bool(m and re.search(r'energia elettrica', (m.get('oggetto_gara') or '') + (m.get('oggetto_lotto') or ''), re.I))
        if not (madre_ee or (FORNITURA_ANAC.search(ogg) and not SERVIZIO_LUCE.search(ogg))): continue
        ini = (h.get('DATA_ULTIMO_PERFEZIONAMENTO') or h.get('data_pubblicazione') or '')[:10]
        try: dur = float(h.get('DURATA_PREVISTA') or 0)
        except ValueError: dur = 0
        fine, liv, aff = '', 'C', ''
        p = _periodo(ogg, ini, contratto=True)
        if p and p[0]: fine, liv, aff = p[0], 'B' if p[2] == 'A' else 'C', p[3].replace('nell\'atto', 'nell\'oggetto del CIG ANAC')
        if not fine and ini and dur > 0: fine, liv, aff = piu_giorni(ini, dur * 365 if dur <= 10 else dur), 'B', '[Probabile] CIG ANAC: perfezionamento + durata prevista'
        if not fine and ini: fine, aff = piu_mesi(ini, 12), '[Ipotesi] CIG ANAC senza durata: 12 mesi dalla data del CIG'
        forn = (agg.get(c) or [''])[0] or (a.get('fornitori_citati') or [''])[0]
        conv = None
        if m:
            conv = {'cig': aq, 'centrale': m.get('denominazione_amministrazione_appaltante') or '', 'gara': (m.get('oggetto_gara') or '')[:160]}
            if not forn: forn = ((m.get('aggiudicatari') or [{}])[0].get('denominazione') or (ctx.TAB.get(aq) or {}).get('fornitore') or '')
        migliori.append(risultato('cig-anac', aff, liv, fine, ini, forn, c, ogg.strip(), conv,
                                  f'https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig={c}', f'CIG {c} citato nell\'atto del {a.get("data_iso")}'))
    if not migliori: return None, f'{len(set(c for c, _ in cigs))} CIG negli atti, nessuno è una fornitura di energia nei file ANAC'
    return max(migliori, key=lambda x: (x['fine'], x['livello'] == 'B')), 'ok'


RX_SEMESTRE = re.compile(r'\b(primo|secondo|i|ii)\s+semestre\s*(20\d{2})\b', re.I)
RX_CONTRATTO = re.compile(r'affidament|adesion|determina a contrarre|aggiudica|contratt|stipul|convenzion|trattativa|\brdo\b|\bmepa\b|impegno', re.I)


def _giorni(a, b):
    try: return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days
    except Exception: return 0


def _periodo(testo, data_atto, contratto=False):
    """(fine, inizio, livello, affidabilità) dal testo, oppure None.
    contratto=False (es. liquidazione di bollette): vale solo un periodo lungo almeno 5 mesi, perché «periodo dicembre/gennaio»
    in una liquidazione è il mese della bolletta, non la durata del contratto."""
    breve = lambda i, f: not contratto and _giorni(i, f) < 150
    m = RX_DAL_AL.search(testo)
    if m:
        f, i = iso(*m.group(4, 5, 6)), iso(*m.group(1, 2, 3))
        if f and not breve(i, f): return f, i, 'A', '[Certo] periodo «dal … al …» scritto nell\'atto'
    m = RX_PERIODO_MESI.search(testo)
    if m:
        f, i = fine_mese(m.group(4), MESI[m.group(3).lower()]), f'{m.group(2)}-{MESI[m.group(1).lower()]:02d}-01'
        if not breve(i, f): return f, i, 'A', '[Certo] periodo «mese anno / mese anno» scritto nell\'atto'
    if not contratto: return None
    m = RX_FINO.search(testo)
    if m and iso(*m.group(1, 2, 3)): return iso(*m.group(1, 2, 3)), '', 'A', '[Probabile] «fino al …» scritto nell\'atto'
    m = RX_SEMESTRE.search(testo)
    if m:
        sec = m.group(1).lower() in ('secondo', 'ii'); a = m.group(2)
        return ((f'{a}-12-31', f'{a}-07-01') if sec else (f'{a}-06-30', f'{a}-01-01')) + ('C', '[Probabile] semestre di fornitura scritto nell\'atto')
    m = RX_N_MESI.search(testo)
    if m and data_atto:
        n = NUM.get(m.group(1).lower()) or int(m.group(1))
        if 3 <= n <= 48: return piu_mesi(data_atto, n), data_atto, 'C', f'[Ipotesi] {n} mesi dalla data dell\'atto'
    m = RX_ANNO.search(testo)
    if m and not re.search(r'liquidazion', testo, re.I):
        return f'{m.group(1)}-12-31', f'{m.group(1)}-01-01', 'C', '[Ipotesi] anno di fornitura scritto nell\'atto'
    return None


def r_periodo_atto(ctx, ipa):
    trovati = []
    for a in atti_ee(ctx, ipa):
        if a.get('tipo') not in ('consip', 'nuovo_contratto', 'pagamento_bollette', 'altro_energia', 'salvaguardia'): continue
        o = a.get('oggetto') or ''
        p = _periodo(o, a.get('data_iso') or '', contratto=a.get('tipo') in ('consip', 'nuovo_contratto') or (bool(RX_CONTRATTO.search(o)) and not re.search(r'liquidazion', o, re.I)))
        if not p or not p[0]: continue
        fine, ini, liv, aff = p
        if fine < '2022-01-01' or fine > piu_giorni(O, 365 * 4): continue
        forn = (a.get('fornitori_citati') or [''])[0]
        trovati.append(risultato('periodo-atto', aff, liv, fine, ini, forn, (a.get('cig') or [''])[0], a.get('oggetto'), None,
                                 a.get('url_elenco') or '', f'atto n. {a.get("numero") or "?"} del {a.get("data_iso")}'))
    if not trovati: return None, 'nessun periodo di fornitura scritto negli atti'
    return max(trovati, key=lambda x: (x['fine'], x['livello'] == 'A')), 'ok'


def _lotto_tab(ctx, num_conv, lotto):
    for cig, v in ctx.TAB.items():
        if f'Elettrica {num_conv}' in (v.get('convenzione') or '') and (lotto is None or v.get('lotto') == lotto): return cig, v
    return None, None


def r_convenzione_citata(ctx, ipa):
    import quadro_comuni as QC
    q = ctx.Q.get(ipa) or {}
    for a in atti_ee(ctx, ipa):
        o = a.get('oggetto') or ''
        if not (re.search(r'consip|convenzion|\bee ?\d{2}\b', o, re.I) and re.search(r'energia elettrica|\bee ?\d{2}\b|fornitur[ae] elettric', o, re.I)): continue
        if SERVIZIO_LUCE.search(o) or re.search(r'paesaggistic|urbanistic|ediliz|fotovoltaic|comunit[aà] energetic', o, re.I): continue
        mc = RX_CONV.search(o); ml = RX_LOTTO.search(o)
        num = mc.group(1) if mc else ''
        lotto = int(ml.group(1)) if ml else QC.lotto_consip(q.get('regione') or '', q.get('prov') or '')
        cig, v = _lotto_tab(ctx, num, lotto) if num else (None, None)
        forn = (a.get('fornitori_citati') or [''])[0] or (v or {}).get('fornitore', '')
        p = _periodo(o, a.get('data_iso') or '', contratto=a.get('tipo') in ('consip', 'nuovo_contratto'))
        if p and p[0]: fine, ini, liv, aff = p
        elif a.get('tipo') in ('consip', 'nuovo_contratto'): fine, ini, liv, aff = piu_mesi(a.get('data_iso'), 12), a.get('data_iso'), 'C', '[Ipotesi] adesione alla convenzione: 12 mesi dalla data dell\'atto'
        else: continue
        conv = {'cig': cig or '', 'centrale': 'Consip' if re.search('consip', o, re.I) else 'da verificare', 'gara': (v or {}).get('convenzione') or (f'Energia Elettrica {num}' if num else ''),
                'lotto': f'lotto {lotto}' if lotto else ''}
        return risultato('convenzione-citata', aff + ('; fornitore del lotto da convenzioni_fornitori.json' if v and not a.get('fornitori_citati') else ''), liv, fine, ini, forn,
                         (a.get('cig') or [''])[0], o, conv, a.get('url_elenco') or '', f'atto n. {a.get("numero") or "?"} del {a.get("data_iso")}'), 'ok'
    return None, 'nessuna adesione a convenzione negli atti'


def r_contratto_atto(ctx, ipa):
    """ultimo affidamento della fornitura (determina a contrarre, affidamento diretto, MePA, adesione): 12 mesi dalla data dell'atto"""
    for a in atti_ee(ctx, ipa):
        o = a.get('oggetto') or ''
        if a.get('tipo') not in ('nuovo_contratto', 'consip') or SERVIZIO_LUCE.search(o) or re.search(r'liquidazion|paesaggistic|fotovoltaic', o, re.I): continue
        if not (re.search(r'fornitur|somministraz', o, re.I) and re.search(r'affidament|determina a contrarre|aggiudica|adesion|trattativa|\bmepa\b|\brdo\b|stipul', o, re.I)): continue
        d = a.get('data_iso') or ''
        if not d: continue
        return risultato('contratto-atto', '[Ipotesi] affidamento della fornitura letto sull\'albo: durata non scritta, 12 mesi dalla data dell\'atto', 'C',
                         piu_mesi(d, 12), d, (a.get('fornitori_citati') or [''])[0], (a.get('cig') or [''])[0], o, None, a.get('url_elenco') or '',
                         f'atto n. {a.get("numero") or "?"} del {d}'), 'ok'
    return None, 'nessun affidamento della fornitura negli atti'


def r_fornitore_bollette(ctx, ipa):
    lim = (OGGI - datetime.timedelta(days=270)).isoformat()
    cont = collections.Counter(); ultimo = {}
    for a in atti_ee(ctx, ipa, 270):
        if a.get('tipo') != 'pagamento_bollette' or (a.get('data_iso') or '') < lim: continue
        for f in a.get('fornitori_citati') or []:
            if re.search(r'distribuzion|e-distribuzione', f, re.I): continue
            cont[f] += 1; ultimo[f] = max(ultimo.get(f, ''), a.get('data_iso') or '')
    if not cont: return None, 'nessuna bolletta liquidata con il fornitore negli ultimi 9 mesi'
    f, n = max(cont.items(), key=lambda kv: (kv[1], ultimo[kv[0]]))
    return risultato('fornitore-bollette', f'[Probabile] fornitore di {n} liquidazioni di bollette negli ultimi 9 mesi (ultima {ultimo[f]}); scadenza non scritta', 'D',
                     '', '', f, '', '', None, '', f'{n} atti di liquidazione'), 'ok'


# ---------------------------------------------------------------------------------------------------------- v2.21.0: titoli degli atti
# Solo l'OGGETTO degli atti già in archivio, senza PDF e senza rete. Guarda più indietro (4 anni) e più largo delle altre ricette:
# titoli con il solo nome del fornitore («Liquidazione fattura ENEL ENERGIA»), date con il mese in lettere («fino al 31 dicembre 2026»),
# intervalli senza «dal» («01.01.2026-31.12.2026»), bienni e trienni («biennio 2025/2026»).
_MESI_RX = '|'.join(MESI)
DM_RX = r'(\d{1,2})(?:°|º|o)?\s+(' + _MESI_RX + r')\s+(20\d{2})'
RX_DAL_AL_M = re.compile(r'\bdal(?:l[\'’]| )?\s*' + DM_RX + r'\s*(?:al|fino al|sino al|a tutto il)\s*' + DM_RX, re.I)
RX_FINO_M = re.compile(r'\b(?:fino al|sino al|con scadenza (?:al|il)|scadenza(?: al)?|a tutto il)\s*' + DM_RX, re.I)
RX_RANGE_NUM = re.compile(D_RX + r'\s*(?:-|–|/|al|a)\s*' + D_RX)
RX_PLURI = re.compile(r'\b(?:biennio|triennio|anni|annualit[aà]|periodo|esercizi)\s*(20\d{2})\s*(?:-|–|/|e|al)\s*(20\d{2})\b', re.I)
GAS = re.compile(r'\bgas\b|metano|gasolio|riscaldament|servizio calore|teleriscaldament', re.I)
ELETTRICO = re.compile(r'elettric|\bluce\b|servizio elettrico nazionale', re.I)
NON_EE_TIT = re.compile(r'enel sole|e-?distribuzione|enel distribuzione|enel x\b|incarico legale|giudizi|\bavv\.|ricors|decreto ingiuntivo|precetto|'
                        r'manutenzion|lavori|pali\b|punti luce|\bled\b|relamping|telefon|\bacqua\b|idric|rifiuti|\btari\b|allacci|potenza|'
                        r'spostamento|preventiv|connession|fotovoltaic|colonnin|ricarica|cabina|comunit[aà] energetic|consulenz|diagnosi|'
                        r'riparaz|guast|ripristin|contator|installaz|\bposa\b|materiale|component|incaric|assistenz|cessazion|disdett|denominazione|voltur|subentr|verifica|ottimizzaz|locazion|\bpal[oi]\b', re.I)
FORNITURA_EE = re.compile(r'energia elettrica|energia\b|servizio luce|fornitur[ae] elettric|utenz[ae] elettric|\bluce\b|elettricit', re.I)
RX_SEM_N = re.compile(r'\b([12])\s*(?:\^|°|º)?\s*semestre\s*(20\d{2})\b', re.I)
ACQUISTO = re.compile(r'fornitur|somministraz|utenz|consum|bollett|fattur|liquidaz|impegno|energia', re.I)
FORN_NO = re.compile(r'enel sole|e-?distribuzione|enel distribuzione|global power|tecniconsul|chiurlo', re.I)


def _fornitori(a):
    return [f for f in (a.get('fornitori_citati') or []) if not FORN_NO.search(f)]


def atti_titoli(ctx, ipa, giorni=1461):
    """atti sulla fornitura di energia elettrica riconosciuti dal solo titolo, ultimi 4 anni, dal più recente.
    Un titolo con «gas» o «metano» vale solo se parla anche di elettricità o luce (Enel Energia, Hera Comm… vendono anche gas)."""
    lim = (OGGI - datetime.timedelta(days=giorni)).isoformat(); out = []
    for a in ctx.atti(ipa):
        o = re.sub(r'\s+', ' ', a.get('oggetto') or '')
        if (a.get('data_iso') or '') < lim or ESCLUDI.search(o) or NON_EE_TIT.search(o): continue
        if GAS.search(o) and not re.search(r'elettric', o, re.I): continue   # «Gas e Luce srl» è un nome, non una fornitura di luce
        if EE.search(o) or (ELETTRICO.search(o) and ACQUISTO.search(o)) or (_fornitori(a) and ACQUISTO.search(o)): out.append(a)
    return sorted(out, key=lambda a: a.get('data_iso') or '', reverse=True)


def _periodo_titolo(o, data_atto):
    """(fine, inizio, livello, affidabilità) per un atto di contratto, dopo le regole di _periodo"""
    p = _periodo(o, data_atto, contratto=True)
    if p and p[0] and p[2] == 'A': return p
    m = RX_DAL_AL_M.search(o)
    if m:
        f, i = iso(m.group(4), MESI[m.group(5).lower()], m.group(6)), iso(m.group(1), MESI[m.group(2).lower()], m.group(3))
        if f: return f, i, 'A', '[Certo] periodo «dal … al …» (mese in lettere) scritto nel titolo dell\'atto'
    m = RX_RANGE_NUM.search(o)
    if m:
        i, f = iso(*m.group(1, 2, 3)), iso(*m.group(4, 5, 6))
        if f and i and _giorni(i, f) >= 150: return f, i, 'A', '[Probabile] intervallo di date scritto nel titolo dell\'atto'
    m = RX_FINO_M.search(o)
    if m and iso(m.group(1), MESI[m.group(2).lower()], m.group(3)): return iso(m.group(1), MESI[m.group(2).lower()], m.group(3)), '', 'A', '[Probabile] «fino al …» scritto nel titolo dell\'atto'
    m = RX_SEM_N.search(o)
    if m:
        a = m.group(2)
        return ((f'{a}-12-31', f'{a}-07-01') if m.group(1) == '2' else (f'{a}-06-30', f'{a}-01-01')) + ('C', '[Probabile] semestre di fornitura scritto nel titolo dell\'atto')
    m = RX_PLURI.search(o)
    if m and 0 < int(m.group(2)) - int(m.group(1)) <= 4:
        return f'{m.group(2)}-12-31', f'{m.group(1)}-01-01', 'B', f'[Probabile] periodo {m.group(1)}–{m.group(2)} scritto nel titolo dell\'atto'
    return p


def r_titoli_atti(ctx, ipa):
    """fornitore e durata o scadenza dai soli titoli degli atti già letti (anche dagli albi che oggi rifiutano i PDF)"""
    atti = atti_titoli(ctx, ipa)
    if not atti: return None, 'nessun titolo sulla fornitura di energia elettrica negli ultimi 4 anni'
    trovati = []
    for a in atti:
        o = re.sub(r'\s+', ' ', a.get('oggetto') or ''); d = a.get('data_iso') or ''
        contratto = (a.get('tipo') in ('consip', 'nuovo_contratto') or bool(RX_CONTRATTO.search(o))) and not re.search(r'liquidaz|fattur|bollett', o, re.I)
        if not contratto: continue   # nelle liquidazioni le date sono il periodo della bolletta, non la durata del contratto
        p = _periodo_titolo(o, d)
        if p and p[0]: fine, ini, liv, aff = p
        elif d and FORNITURA_EE.search(o) and re.search(r'fornitur|somministraz|adesion|affidament|aggiudica|trattativa|\bmepa\b|\brdo\b|contratt|stipul', o, re.I):
            fine, ini, liv, aff = piu_mesi(d, 12), d, 'C', '[Ipotesi] contratto di fornitura nel titolo, durata non scritta: 12 mesi dalla data dell\'atto'
        else: continue
        if fine < '2022-01-01' or fine > piu_giorni(O, 365 * 5): continue
        f = _fornitori(a)
        trovati.append(risultato('titoli-atti', aff, liv, fine, ini, f[0] if f else '', (a.get('cig') or [''])[0], o, None,
                                 a.get('url_elenco') or '', f'atto n. {a.get("numero") or "?"} del {d}'))
    # fornitore: il più citato negli ultimi 18 mesi (bollette comprese), a pari citazioni il più recente
    lim = piu_giorni(O, -548); cont = collections.Counter(); ult = {}
    for a in atti:
        if (a.get('data_iso') or '') < lim: continue
        for f in _fornitori(a): cont[f] += 1; ult[f] = max(ult.get(f, ''), a.get('data_iso') or '')
    forn = max(cont, key=lambda k: (cont[k], ult[k])) if cont else ''
    if trovati:
        liv = {'A': 0, 'B': 1, 'C': 2}
        best = max(trovati, key=lambda x: (x['fine'], -liv.get(x['livello'], 3)))
        if not best['fornitore'] and forn: best['fornitore'] = forn; best['aff'] += f'; fornitore: il più citato nei titoli degli ultimi 18 mesi ({cont[forn]} atti)'
        return best, 'ok'
    if forn:
        return risultato('titoli-atti', f'[Probabile] fornitore citato in {cont[forn]} titoli di atti sull\'energia elettrica negli ultimi 18 mesi (ultimo {ult[forn]}); scadenza non scritta',
                         'D', '', '', forn, '', '', None, '', f'{cont[forn]} atti'), 'solo fornitore'
    return None, f'{len(atti)} titoli sull\'energia elettrica, senza durata né fornitore'


# ---------------------------------------------------------------------------------------------------------- ricette di rete
class Bloccato(Exception): pass


def _get(url, timeout=20):
    import requests, ritmo_siti as RS
    h = host_di(url)
    try: RS.aspetta(h)
    except RS.SitoBloccato as e: raise Bloccato(str(e))
    try: r = requests.get(url, headers=AGENTE, timeout=timeout)
    except requests.ConnectionError as e:
        RS.segna_403(h); raise Bloccato(f'{h} ha chiuso la connessione: pausa di un\'ora ({str(e)[:60]})')
    if r.status_code in (403, 429):
        RS.segna_403(h); raise Bloccato(f'{h} risponde {r.status_code}: rispettato, si riprova tra {RIPROVA["bloccato"]} giorni')
    r.raise_for_status()
    return r


def _albo_record(ctx, ipa):
    p = ctx.P.get(ipa)
    if p: return dict(p)
    c = ctx.R.get(ipa) or {}
    return {'ipa': ipa, 'nome': c.get('nome'), 'provincia': c.get('provincia'), 'sito': c.get('sito'), 'piattaforma': None, 'link_albo': []}


def da_rileggere(ctx, ipa):
    l = ctx.LET.get(ipa) or {}
    note = str(l.get('note') or '')
    if re.search(r'403|Forbidden|denied', note) and l.get('quando', '') >= piu_giorni(O, -RIPROVA['bloccato']): return False, 'albo che ci blocca (403): rispettato'
    if not l: return True, 'mai letto'
    if re.search(r'Connection|Timeout|timed out|RemoteDisconnected|500 Server', note): return True, 'ultima lettura fallita per errori di rete'
    if l.get('quando', '') < piu_giorni(O, -30): return True, 'letto più di 30 giorni fa'
    return False, 'letto da poco'


def r_albo_rileggi(ctx, ipa):
    ok, perche = da_rileggere(ctx, ipa)
    if not ok: return None, 'saltata: ' + perche   # None = non provata (non conta come tentativo)
    import estrai_atti_energia as E
    e = E.estrai(_albo_record(ctx, ipa))
    with LOCK:
        L = j(os.path.join(D, 'albo-letture.json'), {}) or {}
        L[ipa] = {'quando': O, 'piattaforma': (e or {}).get('piattaforma'), 'n_atti': (e or {}).get('n_atti', 0), 'esito': 'letto' if e else 'nessun adattatore',
                  'note': str((e or {}).get('note') or '')[:200], 'ricette': True}
        json.dump(L, open(os.path.join(D, 'albo-letture.json'), 'w'), ensure_ascii=False); ctx.LET[ipa] = L[ipa]
    if not e: return 0, 'nessun lettore adatto alla piattaforma'
    note = str(e.get('note') or '')
    if not e.get('n_atti') and re.search(r'403|Forbidden|in pausa dopo un 403|chiuso la connessione', note): raise Bloccato(note[:160])
    return e.get('n_atti', 0), f'{perche}: {e.get("n_atti", 0)} atti energia letti ({e.get("piattaforma") or "generico"})'   # data e fornitore li ricavano le ricette senza rete


def r_trasparenza(ctx, ipa):
    import albo_trasparenza as AAT, estrai_atti_energia as E, archivio_atti
    sito = (ctx.R.get(ipa) or {}).get('sito') or (ctx.P.get(ipa) or {}).get('sito')
    if not sito: return None, 'saltata: nessun sito'
    if (ctx.LET.get(ipa) or {}).get('n_atti'): return None, 'saltata: l\'albo dà già atti'   # percorso alternativo solo se l'albo non basta
    _get(sito)   # passa dal ritmo del sito e rispetta un eventuale blocco prima di leggere le pagine
    righe, nota = AAT.cerca(sito)
    atti = [E.analizza_atto({'fonte': 'amm_trasparente', 'anno': a['anno'], 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                             'ufficio': a['ufficio'], 'responsabile': '', 'url_elenco': a['url_elenco']}) for a in righe if E.pertinente(E._norm(a['oggetto']))]
    if atti: archivio_atti.aggiungi({'ipa': ipa, 'nome': (ctx.R.get(ipa) or {}).get('nome'), 'atti': atti, 'cig': sorted({c for a in atti for c in a['cig']})}, 'ricetta-trasparenza')
    return len(atti), f'{len(atti)} atti energia in Amministrazione Trasparente ({nota})'


def r_wordpress(ctx, ipa):
    import estrai_atti_energia as E, archivio_atti
    sito = (ctx.R.get(ipa) or {}).get('sito') or (ctx.P.get(ipa) or {}).get('sito')
    if not sito or (ctx.P.get(ipa) or {}).get('piattaforma') != 'wordpress': return None, 'saltata: non è WordPress'
    base = sito.rstrip('/'); atti = []
    for t in ('energia elettrica', 'fornitura energia', 'consip energia'):
        try: data = _get(f'{base}/wp-json/wp/v2/search?search={t.replace(" ", "%20")}&per_page=50').json()
        except Bloccato: raise
        except Exception: break
        for x in data if isinstance(data, list) else []:
            tit = re.sub(r'<[^>]+>', ' ', x.get('title') or '').strip()
            if tit and E.pertinente(E._norm(tit)):
                atti.append(E.analizza_atto({'fonte': 'wordpress-ricerca', 'anno': None, 'numero': str(x.get('id', '')), 'data': '', 'oggetto': tit, 'ufficio': x.get('subtype') or '',
                                             'responsabile': '', 'url_elenco': x.get('url') or base}))
    if atti: archivio_atti.aggiungi({'ipa': ipa, 'nome': (ctx.R.get(ipa) or {}).get('nome'), 'atti': atti}, 'ricetta-wordpress')
    return len(atti), f'{len(atti)} risultati energia dalla ricerca di WordPress'


# v2.18.0: fotografie degli albi che mostrano solo le pubblicazioni in corso (Urbi, Hypersic, Veneres): ogni 3 giorni
# si salvano gli atti su energia, e lo storico si costruisce da qui in avanti (le pubblicazioni durano ~15 giorni)
def link_di(ctx, ipa, rx):
    return [l for l in ((ctx.P.get(ipa) or {}).get('link_albo') or []) if re.search(rx, l, re.I)]


def _in_archivio(ctx, ipa, atti, fonte):
    import estrai_atti_energia as E, archivio_atti
    if not atti: return 0
    atti = [E.analizza_atto(a) for a in atti]
    ris = E._riepiloga({'ipa': ipa, 'nome': (ctx.R.get(ipa) or {}).get('nome'), 'provincia': (ctx.R.get(ipa) or {}).get('provincia'), 'atti': atti})
    return archivio_atti.aggiungi(ris, fonte)


def r_albo_dai_link(ctx, ipa):
    """il lettore giusto è quello del link d'albo, non quello della home: Urbi e Hypersic linkati da siti WordPress, Halley o non riconosciuti"""
    import ritmo_siti as RS, estrai_atti_energia as E, albo_urbi as U, albo_hypersic as AHYP
    urbi = [l for l in link_di(ctx, ipa, r'/urbi/progs/urp/') if 'DB_NAME=' in l]
    hyp = link_di(ctx, ipa, r'hypersicapp\.net/cms')
    if not urbi and not hyp: return None, 'saltata: nessun link Urbi o Hypersic'
    atti, note, letti = [], [], 0
    for l in urbi[:1]:
        h = host_di(l)
        try: RS.aspetta(h)
        except RS.SitoBloccato as e: raise Bloccato(str(e))
        righe, n = U.in_corso(l); letti += len(righe); note += n
        atti += [{'fonte': 'urbi', 'anno': int(a['data'][-4:]) if a['data'][-4:].isdigit() else None, 'numero': a['numero'], 'data': a['data'], 'oggetto': a['oggetto'],
                  'ufficio': a['tipo'], 'responsabile': '', 'url_elenco': l, 'url_atto': a['url_atto']} for a in righe if E.pertinente(E._norm(a['oggetto']))]
    for l in hyp[:1]:
        h = host_di(l)
        try: RS.aspetta(h)
        except RS.SitoBloccato as e: raise Bloccato(str(e))
        righe, n = AHYP.in_corso(l)
        if n.startswith('403'): RS.segna_403(h); raise Bloccato(f'{h} risponde 403: rispettato')
        letti += len(righe); note.append(n)
        atti += [dict(a, fonte='hypersic') for a in righe if E.pertinente(E._norm(a['oggetto']))]
    nuovi = _in_archivio(ctx, ipa, atti, 'ricetta-albo-dai-link')
    return len(atti), f'{letti} pubblicazioni in corso lette, {len(atti)} su energia ({nuovi} nuove in archivio)' + (f'; {"; ".join(note)[:80]}' if note else '')


def r_veneres_settimana(ctx, ipa):
    """VenereWeb mostra solo gli atti in pubblicazione: la fotografia ripetuta ogni 3 giorni costruisce lo storico"""
    import estrai_atti_energia as E, albo_veneres as AV, ritmo_siti as RS
    l = next(iter(link_di(ctx, ipa, r'[?&](ce|codente)=')), '')
    if not l: return None, 'saltata: nessun albo VenereWeb'
    try: atti, _ = E.atti_veneres(l)
    except RS.SitoBloccato as e: raise Bloccato(str(e))
    except Exception as e:
        if '403' in str(e): raise Bloccato('servizipubblicaamministrazione.it risponde 403: rispettato, pausa di un\'ora')
        raise
    nuovi = _in_archivio(ctx, ipa, atti, 'ricetta-veneres')
    return len(atti), f'{len(atti)} atti su energia in pubblicazione ({nuovi} nuovi in archivio)'


# ordine del catalogo: prima la rete (porta atti nuovi), poi le ricette senza rete che li leggono
# fotografie: Urbi/Hypersic ogni 3 giorni (6 s a Comune); Veneres ogni 7 (un sito solo, 8 s tra le richieste: ~35 s a Comune, ~2 ore per tutti)
RIPROVA_RICETTA = {'albo-dai-link': 3, 'veneres-settimana': 7}
RICETTE = [
    ('albo-dai-link', True, r_albo_dai_link),
    ('veneres-settimana', True, r_veneres_settimana),
    ('albo-rileggi', True, r_albo_rileggi),
    ('trasparenza', True, r_trasparenza),
    ('wordpress-ricerca', True, r_wordpress),
    ('cig-anac', False, r_cig_anac),
    ('periodo-atto', False, r_periodo_atto),
    ('convenzione-citata', False, r_convenzione_citata),
    ('contratto-atto', False, r_contratto_atto),
    ('fornitore-bollette', False, r_fornitore_bollette),
    ('titoli-atti', False, r_titoli_atti),   # v2.21.0
]
SENZA_RETE = [x for x in RICETTE if not x[1]]


# ---------------------------------------------------------------------------------------------------------- giro
def tocca_rete(st, nome):
    t = (st.get('tentativi') or {}).get(nome)
    if not t: return True
    giorni = RIPROVA['bloccato'] if t.get('esito') == 'bloccato' else RIPROVA_RICETTA.get(nome, RIPROVA.get(t.get('esito'), 7))
    return t.get('quando', '') <= piu_giorni(O, -giorni)


def prova_rete(ctx, ipa, st, scadenza):
    for nome, rete, fn in RICETTE:
        if not rete or time.time() > scadenza or not tocca_rete(st, nome): continue
        t0 = time.time()
        try:
            n, nota = fn(ctx, ipa)
            esito = 'saltata' if n is None else ('riuscita' if n > 0 else 'fallita')
        except Bloccato as e: esito, nota = 'bloccato', str(e)[:200]
        except Exception as e: esito, nota = 'fallita', ('errore: ' + repr(e))[:200]
        if esito == 'saltata': continue
        with LOCK: st.setdefault('tentativi', {})[nome] = {'quando': O, 'esito': esito, 'nota': nota, 'sec': round(time.time() - t0, 1)}
        # un sito che ci blocca non ferma le altre ricette: lavorano su siti diversi e ognuna rispetta il ritmo del suo sito


def prova_senza_rete(ctx, ipa, st):
    """si provano tutte (costano pochi millisecondi): vince la data di fine più recente (il contratto più nuovo trovato),
    a pari data la più affidabile (A letta sull'atto, B ANAC, C stima). Senza date si tiene il fornitore."""
    parziale = None; validi = []
    for nome, _, fn in SENZA_RETE:
        try: ris, nota = fn(ctx, ipa)
        except Exception as e: ris, nota = None, ('errore: ' + repr(e))[:200]
        st.setdefault('tentativi', {})[nome] = {'quando': O, 'esito': 'riuscita' if ris and ris.get('fine') else ('solo fornitore' if ris else 'fallita'), 'nota': nota}
        if ris and ris.get('fine'): validi.append(ris)
        elif ris and not parziale: parziale = ris
    liv = {'A': 0, 'B': 1, 'C': 2, 'D': 3}
    migliore = max(validi, key=lambda x: (x['fine'], -liv.get(x['livello'], 4))) if validi else None
    nuovo = migliore or parziale
    if migliore and not migliore.get('fornitore'):   # data trovata ma senza fornitore: completo con il fornitore delle bollette, se c'è
        try:
            fb, _ = r_fornitore_bollette(ctx, ipa)
            if fb: migliore['fornitore'] = fb['fornitore']; migliore['aff'] += '; fornitore dalle bollette liquidate'
        except Exception: pass
    if not nuovo: return False
    vecchio = st.get('risultato')
    if vecchio and {k: v for k, v in vecchio.items() if k != 'quando'} != {k: v for k, v in nuovo.items() if k != 'quando'}:
        st.setdefault('storia', []).append(vecchio)
    if not vecchio or vecchio != nuovo: st['risultato'] = nuovo
    st['riuscita'] = nuovo['ricetta'] if nuovo.get('fine') else st.get('riuscita')
    return bool(nuovo.get('fine'))


def salva(ctx):
    with LOCK:
        ctx.S['aggiornato'] = datetime.datetime.now().isoformat(timespec='minutes')
        tmp = OUT + '.tmp'; json.dump(ctx.S, open(tmp, 'w'), ensure_ascii=False, indent=1); os.replace(tmp, OUT)


def giro(senza_rete=False, solo=None):
    t0 = time.time(); fasi = []
    ctx = Contesto(); B = ctx.bersaglio(); fasi.append(('lettura dati', time.time() - t0))
    if solo: B = [i for i in B if i in solo]   # prova su pochi Comuni
    print(f'Comuni bersaglio: {len(B)} (energia elettrica «dato mancante» nel quadro + già recuperati)', flush=True)
    for ipa in B:
        st = ctx.S['comuni'].setdefault(ipa, {})
        st.update(nome=(ctx.Q.get(ipa) or {}).get('nome'), prov=(ctx.Q.get(ipa) or {}).get('prov'), piattaforma=(ctx.P.get(ipa) or {}).get('piattaforma'))
    n_rete = 0
    if not senza_rete:
        scadenza = t0 + ORE * 3600
        per_host = collections.defaultdict(list)   # un sito alla volta: i Comuni dello stesso sito (es. halleyweb.com) uno dopo l'altro
        for ipa in B:
            p = ctx.P.get(ipa) or {}
            per_host[host_di((p.get('link_albo') or [''])[0] or p.get('sito') or (ctx.R.get(ipa) or {}).get('sito') or '') or ipa].append(ipa)
        # i moduli di rete si importano qui, nel filo principale: importarli insieme da più fili blocca Python (import circolari di requests)
        import requests, ritmo_siti, estrai_atti_energia, albo_trasparenza, archivio_atti, quadro_comuni  # noqa: F401
        ultimo = [time.time()]
        def coda(lista):
            n = 0
            for ipa in lista:
                if time.time() > scadenza: break
                prova_rete(ctx, ipa, ctx.S['comuni'][ipa], scadenza); n += 1
                if time.time() - ultimo[0] > 60: ultimo[0] = time.time(); salva(ctx)   # salvataggio al massimo ogni minuto: un arresto non perde il lavoro
            return n
        with ThreadPoolExecutor(max_workers=PARALLELI) as ex:
            n_rete = sum(ex.map(coda, sorted(per_host.values(), key=len, reverse=True)))
        salva(ctx); fasi.append(('ricette di rete', time.time() - t0))
    rec = parz = 0
    for ipa in B:
        st = ctx.S['comuni'][ipa]
        if prova_senza_rete(ctx, ipa, st): rec += 1
        elif st.get('risultato'): parz += 1
    fasi.append(('ricette senza rete', time.time() - t0))
    dur = time.time() - t0
    per_ricetta = collections.Counter(st['risultato']['ricetta'] for st in ctx.S['comuni'].values() if st.get('risultato') and st['risultato'].get('fine'))
    rete = collections.Counter((n, t.get('esito')) for st in ctx.S['comuni'].values() for n, t in (st.get('tentativi') or {}).items() if t.get('quando') == O and n in {x[0] for x in RICETTE if x[1]})
    rep = {'quando': datetime.datetime.now().isoformat(timespec='minutes'), 'bersaglio': len(B), 'conScadenza': rec, 'soloFornitore': parz, 'senzaNulla': len(B) - rec - parz,
           'perRicetta': dict(per_ricetta), 'reteOggi': {f'{n} {e}': v for (n, e), v in rete.items()}, 'comuniProvatiInRete': n_rete,
           'durataSec': round(dur), 'fasi': [(n, round(t)) for n, t in fasi], 'ritmo': f'{len(B) / max(dur, 1):.1f} Comuni/s',
           'letturaAnacSec': round(getattr(ctx, 't_anac', 0))}
    ctx.S['giri'] = (ctx.S.get('giri') or [])[-29:] + [rep]
    salva(ctx)
    print(f"Ricette: {len(B)} Comuni · con scadenza {rec} · solo fornitore {parz} · ancora senza nulla {len(B) - rec - parz}")
    print('per ricetta:', ', '.join(f'{k} {v}' for k, v in per_ricetta.most_common()) or 'nessuna')
    if rete: print('rete oggi:', ', '.join(f'{n} {e} {v}' for (n, e), v in sorted(rete.items())))
    print(f'durata {dur:.0f} s · fasi: ' + ' · '.join(f'{n} {t:.0f}s' for n, t in fasi) + f' · ritmo {rep["ritmo"]} · ANAC letto in {rep["letturaAnacSec"]} s', flush=True)
    return rep


# ---------------------------------------------------------------------------------------------------------- piattaforme
FAMIGLIE = [('halley', r'halley'), ('veneres', r'servizipubblicaamministrazione|venereweb|saturnweb'), ('jcitygov', r'trasparenza-valutazione-merito'),
            ('urbi', r'urbi\.it|/urbi/'), ('hypersic', r'hypersicapp'), ('asmenet', r'asmenet'), ('openweb', r'soluzionipa|/openweb/'),
            ('apkappa', r'apkappa'), ('studiok', r'studiok'), ('tinnvision', r'tinnvision'), ('trasparenzatari', r'trasparenzatari'),
            ('gazzetta-amm', r'gazzettaamministrativa'), ('albotelematico-tn', r'albotelematico'), ('parsec', r'parsec326'), ('comuneweb', r'comuneweb')]


def famiglia_dai_link(p):
    for l in p.get('link_albo') or []:
        for f, rx in FAMIGLIE:
            if re.search(rx, l, re.I): return f
    return None


def causa(ctx, ipa):
    l = ctx.LET.get(ipa); n = str((l or {}).get('note') or '')
    if not l: return 'albo mai letto'
    if (ctx.P.get(ipa) or {}).get('piattaforma') == 'egov-hbl': return 'portale Halley (determine nel modulo .php rifiutato dal firewall di Halley)'   # v2.18.0, verificato su 2 Comuni
    if re.search(r'403|Forbidden|denied', n): return 'il sito ci blocca (403)'
    if re.search(r'Connection|RemoteDisconnected|Timeout|timed out', n): return 'connessione chiusa o lenta'
    if 'solo gli atti ancora in pubblicazione' in n: return 'solo atti in pubblicazione (niente storico)'
    if re.search(r'nessun_risultato|non trovata|non riconosciut|senza codice', n): return 'lettore senza risultati'
    if (l.get('n_atti') or 0) > 0: return 'atti letti, ma senza CIG/data'
    return 'letto, 0 atti energia'


def piattaforme():
    ctx = Contesto(); B = [i for i in ctx.bersaglio() if ((ctx.Q.get(i) or {}).get('elettrica') or {}).get('stato') == MANCA]
    tab = collections.defaultdict(collections.Counter); reali = collections.Counter()
    for i in B:
        p = ctx.P.get(i) or {}; fam = p.get('piattaforma') or '(non rilevata)'; fl = famiglia_dai_link(p)
        if fl and fl != p.get('piattaforma'): reali[f'{fam} → link {fl}'] += 1
        tab[fam][causa(ctx, i)] += 1
    print(f'Comuni con energia elettrica «dato mancante»: {len(B)}\n')
    for fam, c in sorted(tab.items(), key=lambda kv: -sum(kv[1].values())):
        print(f'{fam:18} {sum(c.values()):5}   ' + ' · '.join(f'{k} {v}' for k, v in c.most_common()))
    print('\nPiattaforma della home diversa da quella dei link d\'albo (il lettore giusto è quello del link):')
    for k, v in reali.most_common(15): print(f'  {k}: {v}')
    with_atti = sum(1 for i in B if ctx.atti(i))
    print(f'\nCon atti già in archivio: {with_atti} su {len(B)} (le ricette senza rete lavorano su questi)')


def stato():
    S = j(OUT, {}) or {}
    for g in (S.get('giri') or [])[-5:]: print(json.dumps(g, ensure_ascii=False))
    print('per ricetta (totale):', collections.Counter((st.get('risultato') or {}).get('ricetta') for st in (S.get('comuni') or {}).values() if (st.get('risultato') or {}).get('fine')))


def prova(ipa):
    ctx = Contesto()
    for nome, rete, fn in RICETTE:
        if rete: print(f'{nome:20} (rete: non eseguita in prova)'); continue
        ris, nota = fn(ctx, ipa); print(f'{nome:20} {nota}'); ris and print('   ', json.dumps(ris, ensure_ascii=False))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['piattaforme']: piattaforme()
    elif a[:1] == ['stato']: stato()
    elif a[:1] == ['prova'] and len(a) > 1: prova(a[1])
    else: giro(senza_rete='--senza-rete' in a, solo=set(a[a.index('--solo') + 1].split(',')) if '--solo' in a else None)
