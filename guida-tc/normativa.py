"""VinS Realized · Sezione «Normativa» (v1.70.0, 05/12/2026).
Un unico indice di tutte le fonti normative del progetto, una ricerca a brani con riferimento preciso (fonte, articolo, comma, pagina)
e un motore di interpretazione che risponde SOLO sui brani trovati, con citazioni controllate in Python, per preparare il confronto
con studi legali e avvocati.

Basi collegate (nessuna copia, si leggono dove sono):
- second-brain-energia/10_Normativa ... 60_*      schede curate (.md)
- second-brain-energia/90_Fonti/testi/*.txt         testi delle fonti ufficiali (FONTE/URL/LETTA in testa)
- companybrain/03_Formazione/fonti-normative/       elenco-fonti-normative.csv, elenco-interpretazioni.csv, archivio/ (html, pdf)
- companybrain/03_Formazione/*FORMAZIONE*.md        documenti di formazione
I testi di archivio/ si convertono in fonti-normative/testi/<id>.txt (solo Python: html ripulito, pdf con PyMuPDF, una riga [pag. N] per pagina)."""
import os, re, csv, glob, json, math, html, time, datetime

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.dirname(QUI)
SB = os.path.join(RADICE, 'second-brain-energia')
FN = os.path.join(RADICE, 'companybrain', '03_Formazione', 'fonti-normative')
FORM = os.path.join(RADICE, 'companybrain', '03_Formazione')
TESTI_FN = os.path.join(FN, 'testi')
REGISTRO = os.path.join(FN, 'registro-domande.jsonl')
RADICI_FILE = (SB, FN, FORM)      # unici percorsi da cui il server può restituire file

STOP = set(('il lo la i gli le un una uno di da in con su per tra fra a e o che chi cosa come quando quale quali del della dei delle al alla ai '
            'alle dal dalla nel nella sul sulla non si è sono ha hanno può possono deve devono ad ed se anche più dello degli nei nelle questo questa').split())

CATEGORIE = ['legge', 'delibera', 'sentenza', 'parere/interpello', 'prassi/guida', 'interpretazione', 'scheda', 'formazione', 'altro']


def _tok(t):
    return [w for w in re.findall(r'[a-zà-ù0-9][a-zà-ù0-9\-./]*[a-zà-ù0-9]|[a-zà-ù0-9]', t.lower()) if w not in STOP and len(w) > 1]


CAT_CSV = {'legge/decreto': 'legge', 'legge': 'legge', 'decreto': 'legge', 'delibera arera': 'delibera', 'delibera': 'delibera',
           'sentenza': 'sentenza', 'giurisprudenza': 'sentenza', 'parere': 'parere/interpello', 'interpello': 'parere/interpello',
           'quesito': 'parere/interpello', 'prassi anac': 'prassi/guida', 'prassi consip': 'prassi/guida', 'prassi': 'prassi/guida',
           'portale': 'prassi/guida', 'guida': 'prassi/guida', 'linee guida': 'prassi/guida', 'interpretazione': 'interpretazione',
           'commento': 'interpretazione', 'dottrina': 'interpretazione', 'parere/interpello': 'parere/interpello',
           'regolamento ue': 'legge', 'decreto ministeriale': 'legge'}


def categoria_da_nome(nome, area=''):
    n = (nome or '').lower()
    if re.search(r'^i\d{2}\b|interpretazion|commento|ifel|anci|diritto\.it', n): return 'interpretazione'
    if re.search(r'relazione|gestione|referto|deliberazione.*controllo', n) and 'corte dei conti' in n: return 'prassi/guida'
    if re.search(r'consip', n) and re.search(r'chiariment|capitolat|guida|disciplinare|convenzion', n): return 'prassi/guida'
    if re.search(r'sentenz|\btar\b|consiglio di stato|corte dei conti|cassazione|corte costituzionale|giurisprud', n): return 'sentenza'
    if re.search(r'parere|interpell|quesit|\bfaq\b|risposta a|chiariment', n): return 'parere/interpello'
    if re.search(r'arera|delibera|determinazion|\bdco\b|\btiv\b|\btiqv\b|testo integrato', n): return 'delibera'
    if re.search(r'd\.?\s?lgs|\bd\.?l\.?\s|\bdl\b|\blegge\b|\bl\.\s?\d|\bdpr\b|\bdpcm\b|\bd\.p\.r|decreto|\btuel\b|codice|regolamento|gazzetta|normattiva|direttiva|\bdm\b', n): return 'legge'
    if re.search(r'anac|consip|\bmit\b|linee guida|guida|vademecum|manuale|circolare|bando|agid|mef|gse|enea|ministero|agenzia', n): return 'prassi/guida'
    return 'altro'


# ---------------------------------------------------------------- catalogo

def _leggi_csv(p):
    try:
        return list(csv.DictReader(open(p, encoding='utf-8-sig')))
    except Exception:
        return []


def catalogo():
    """tutte le fonti con categoria, link, file locale (se c'è) e base di provenienza."""
    out = []
    for r in _leggi_csv(os.path.join(FN, 'elenco-fonti-normative.csv')):
        cat = {'legge/decreto': 'legge', 'regolamento UE': 'legge', 'decreto ministeriale': 'legge', 'delibera ARERA': 'delibera',
               'sentenza': 'sentenza', 'parere/interpello': 'parere/interpello'}.get(r.get('categoria'), 'prassi/guida')
        loc = ''
        m = re.search(r'(archivio/\S+)', r.get('stato_archivio') or '')
        if m and os.path.exists(os.path.join(FN, m.group(1))): loc = os.path.relpath(os.path.join(FN, m.group(1)), RADICE)
        out.append({'id': r['id'], 'categoria': cat, 'tipo': r.get('categoria'), 'titolo': r.get('titolo'), 'ente': r.get('ente_emittente'),
                    'anno': r.get('anno'), 'numero': r.get('numero'), 'argomento': r.get('argomento'), 'url': r.get('url'),
                    'file': loc, 'base': 'fonti-normative', 'da_verificare': r.get('da_verificare'), 'scaricato': bool(loc)})
    for r in _leggi_csv(os.path.join(FN, 'elenco-interpretazioni.csv')):
        out.append({'id': r['id'], 'categoria': 'interpretazione', 'tipo': r.get('tipo'), 'titolo': r.get('titolo'), 'ente': r.get('autore_ente'),
                    'anno': '', 'numero': '', 'argomento': r.get('argomento'), 'url': r.get('url'), 'file': '', 'base': 'fonti-normative',
                    'da_verificare': r.get('affidabilita'), 'collegata': r.get('fonte_collegata'), 'scaricato': False})
    for p in sorted(glob.glob(os.path.join(SB, '90_Fonti', 'testi', '*.txt'))):
        try: testa = open(p, encoding='utf-8', errors='ignore').read(600)
        except Exception: continue
        nome = (re.search(r'^FONTE: (.+)$', testa, re.M) or [None, os.path.basename(p)])[1]
        url = (re.search(r'^URL: (.+)$', testa, re.M) or [None, ''])[1]
        letta = (re.search(r'^LETTA: (.+)$', testa, re.M) or [None, ''])[1]
        out.append({'id': 'SB-' + os.path.basename(p)[:-4], 'categoria': categoria_da_nome(nome + ' ' + url), 'tipo': 'testo fonte ufficiale',
                    'titolo': nome, 'ente': nome.split('·')[0].strip(), 'anno': letta[:4], 'numero': '', 'argomento': '', 'url': url,
                    'file': os.path.relpath(p, RADICE), 'base': 'second-brain-energia', 'da_verificare': '', 'scaricato': True})
    for p in sorted(glob.glob(os.path.join(SB, '[1-6]0_*', '*.md'))):
        t = open(p, encoding='utf-8', errors='ignore').read(1500)
        g = lambda k: (re.search(rf'^{k}:\s*(.+)$', t, re.M) or [None, ''])[1]
        out.append({'id': 'SK-' + os.path.basename(p)[:-3][:50], 'categoria': 'scheda', 'tipo': os.path.basename(os.path.dirname(p)),
                    'titolo': g('titolo') or os.path.basename(p), 'ente': 'second brain', 'anno': '', 'numero': '', 'argomento': g('area'),
                    'url': '', 'file': os.path.relpath(p, RADICE), 'base': 'second-brain-energia', 'da_verificare': g('stato'), 'scaricato': True})
    for p in sorted(glob.glob(os.path.join(FORM, '*FORMAZIONE*.md'))):
        t = open(p, encoding='utf-8', errors='ignore').read(800)
        tit = (re.search(r'^titolo:\s*(.+)$', t, re.M) or [None, os.path.basename(p)])[1]
        out.append({'id': 'FO-' + os.path.basename(p)[:10], 'categoria': 'formazione', 'tipo': 'documento di formazione', 'titolo': tit,
                    'ente': 'VinS Realized', 'anno': os.path.basename(p)[:4], 'numero': '', 'argomento': '', 'url': '',
                    'file': os.path.relpath(p, RADICE), 'base': 'companybrain', 'da_verificare': '', 'scaricato': True})
    conta = {}
    for x in out: conta[x['categoria']] = conta.get(x['categoria'], 0) + 1
    return {'fonti': out, 'conteggi': conta, 'totale': len(out), 'categorie': CATEGORIE,
            'basi': {'second-brain-energia': os.path.relpath(SB, RADICE), 'fonti-normative': os.path.relpath(FN, RADICE)}}


# ---------------------------------------------------------------- testi dell'archivio (solo Python)

def _html_testo(raw):
    s = re.sub(r'<(script|style|nav|header|footer|noscript)[^>]*>.*?</\1>', ' ', raw, flags=re.S | re.I)
    s = re.sub(r'<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>', '\n', s, flags=re.I)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    righe = [re.sub(r'[ \t\xa0]+', ' ', r).strip() for r in s.split('\n')]
    return '\n'.join(r for r in righe if len(r) > 2)


def prepara_testi(forza=False):
    """converte archivio/*.html|pdf in testi/<id>.txt. Restituisce l'elenco dei file prodotti."""
    os.makedirs(TESTI_FN, exist_ok=True)
    righe = {r['id']: r for f in ('elenco-fonti-normative.csv', 'elenco-interpretazioni.csv') for r in _leggi_csv(os.path.join(FN, f))}
    fatti = []
    for p in sorted(glob.glob(os.path.join(FN, 'archivio', '*'))):
        fid = os.path.basename(p).split('_')[0]
        dest = os.path.join(TESTI_FN, fid + '.txt')
        if not forza and os.path.exists(dest) and os.path.getmtime(dest) >= os.path.getmtime(p): continue
        r = righe.get(fid, {})
        try:
            if p.lower().endswith('.pdf'):
                import fitz
                doc = fitz.open(p)
                corpo = '\n'.join(f'[pag. {i + 1}]\n' + pg.get_text() for i, pg in enumerate(doc))
            else:
                raw = open(p, 'rb').read()
                try: raw = raw.decode('utf-8')
                except UnicodeDecodeError: raw = raw.decode('latin-1')
                corpo = _html_testo(raw)
        except Exception as e:
            corpo = f'(testo non estratto: {e})'
        testa = (f"FONTE: {r.get('titolo') or os.path.basename(p)}\nURL: {r.get('url', '')}\nID: {fid}\nCATEGORIA: {r.get('categoria') or ('interpretazione' if fid.startswith('I') else '')}\n"
                 f"ESTRATTO: {datetime.date.today().isoformat()} da {os.path.basename(p)}\n"
                 + ('NOTA: pagina web di un sito di commento: oltre al testo di legge contiene sentenze e commenti del sito\n'
                    if p.endswith('.html') and 'normattiva' not in (r.get('url') or '') else '') + '\n')
        open(dest, 'w', encoding='utf-8').write(testa + corpo)
        fatti.append(os.path.basename(dest))
    return {'ok': True, 'prodotti': fatti, 'cartella': os.path.relpath(TESTI_FN, RADICE)}


# ---------------------------------------------------------------- brani con riferimento preciso

RE_ART = re.compile(r'(?:^|\n)[ \t]*(?:Art\.|Articolo)[ \t]*(\d+(?:[\- ]?(?:bis|ter|quater|quinquies|sexies))?)[ \t]*(?:[.\-–:]|\n|$)', re.I)
RE_ART_TIT = re.compile(r'\bart(?:icolo|t)?\.?\s*(\d+(?:-(?:bis|ter))?)', re.I)
RE_COMMA = re.compile(r'(?:^|\n)\s*(\d{1,2}(?:-(?:bis|ter|quater))?)\.\s+[A-ZÀ-Ü]')
RE_PAG = re.compile(r'\[pag\. (\d+)\]')

_CACHE = {'quando': 0, 'brani': None}


def _documenti():
    """(meta, testo) per tutte le basi testuali."""
    docs = []
    for p in sorted(glob.glob(os.path.join(TESTI_FN, '*.txt'))) + sorted(glob.glob(os.path.join(SB, '90_Fonti', 'testi', '*.txt'))):
        t = open(p, encoding='utf-8', errors='ignore').read()
        g = lambda k: (re.search(rf'^{k}: (.+)$', t[:1200], re.M) or [None, ''])[1]
        nome = g('FONTE') or os.path.basename(p)
        nota = g('NOTA')
        docs.append(({'titolo': nome, 'url': g('URL'), 'file': os.path.relpath(p, RADICE), 'tipo': 'fonte',
                      'categoria': categoria_da_nome(nome + ' ' + g('URL')) if not g('CATEGORIA') else
                      CAT_CSV.get(g('CATEGORIA').lower(), 'interpretazione' if g('ID').startswith('I') else categoria_da_nome(nome)),
                      'avviso': nota}, t))
    for p in sorted(glob.glob(os.path.join(SB, '[1-6]0_*', '*.md'))) + sorted(glob.glob(os.path.join(FORM, '*FORMAZIONE*.md'))):
        t = open(p, encoding='utf-8', errors='ignore').read()
        tit = (re.search(r'^titolo:\s*(.+)$', t, re.M) or [None, os.path.basename(p)])[1]
        docs.append(({'titolo': tit, 'url': '', 'file': os.path.relpath(p, RADICE), 'tipo': 'scheda',
                      'categoria': 'formazione' if 'FORMAZIONE' in p else 'scheda', 'avviso': ''}, t))
    return docs


def brani(forza=False):
    """spezza i testi in brani di ~1.200 caratteri, ciascuno con articolo, comma e pagina più vicini prima del brano."""
    firma = sum(os.path.getmtime(p) for p in glob.glob(os.path.join(TESTI_FN, '*.txt')) + glob.glob(os.path.join(SB, '90_Fonti', 'testi', '*.txt')))
    if not forza and _CACHE['brani'] is not None and _CACHE['quando'] == firma:
        return _CACHE['brani']
    out = []
    for meta, t in _documenti():
        passo = 1200
        for i in range(0, max(len(t), 1), passo):
            pezzo = t[i:i + passo + 200]
            prima = t[max(0, i - 6000):i + 60]
            arts = RE_ART.findall(prima); com = RE_COMMA.findall(t[max(0, i - 1500):i + 60]); pag = RE_PAG.findall(t[:i + 60])
            art_tit = RE_ART_TIT.findall(meta['titolo'])
            articolo = arts[-1].strip() if arts else (art_tit[0] if len(art_tit) == 1 else '')
            out.append(dict(meta, testo=pezzo, inizio=i, articolo=articolo,
                            comma=(com[-1] if com else ''), pagina=(pag[-1] if pag else '')))
    _CACHE.update(quando=firma, brani=out)
    return out


def riferimento(b):
    parti = [b['titolo']]
    if b.get('articolo'): parti.append('art. ' + b['articolo'])
    if b.get('comma'): parti.append('c. ' + b['comma'] + ' (stimato)')
    if b.get('pagina'): parti.append('pag. ' + b['pagina'])
    return ', '.join(parti)


def cerca(q, categoria='', n=20):
    qt = list(dict.fromkeys(_tok(q)))
    if not qt: return {'domanda': q, 'risultati': []}
    tutti = brani()
    sel = [b for b in tutti if not categoria or b['categoria'] == categoria]
    N = len(sel) or 1
    df = {w: sum(1 for b in sel if w in b['testo'].lower()) for w in qt}
    frase = q.lower().strip()
    ris = []
    for b in sel:
        tl = b['testo'].lower()
        pres = [w for w in qt if w in tl]
        if not pres: continue
        s = sum(math.log(1 + N / (1 + df[w])) * (1 + math.log(1 + tl.count(w))) for w in pres)
        s *= (len(pres) / len(qt)) ** 1.5
        if len(frase) > 6 and frase in tl: s *= 2
        if b['tipo'] == 'fonte' and b['categoria'] in ('legge', 'delibera', 'sentenza', 'parere/interpello'): s *= 1.25
        ris.append((s, b))
    ris.sort(key=lambda x: -x[0])
    out, visti = [], set()
    for s, b in ris:
        k = (b['file'], b['inizio'] // 2400)
        if k in visti: continue
        visti.add(k)
        tl = b['testo']; pos = min([tl.lower().find(w) for w in qt if w in tl.lower()] or [0])
        estratto = tl[max(0, pos - 220):pos + 520].replace('\n', ' ')
        out.append({'punti': round(s, 2), 'riferimento': riferimento(b), 'titolo': b['titolo'], 'categoria': b['categoria'], 'url': b['url'],
                    'file': b['file'], 'articolo': b['articolo'], 'comma': b['comma'], 'pagina': b['pagina'], 'estratto': estratto,
                    'avviso': b.get('avviso', ''), 'tipo': b['tipo']})
        if len(out) >= n: break
    return {'domanda': q, 'categoria': categoria, 'risultati': out, 'parole': qt}


# ---------------------------------------------------------------- interpretazione con citazioni controllate

SISTEMA = ('Sei un assistente giuridico-tecnico per contratti pubblici di energia elettrica, gas e servizi energetici dei Comuni italiani, al servizio di '
           'Vincenzo Vignola (Realized). Devi preparare materiale preciso da portare a uno studio legale. Rispondi in italiano usando SOLO i brani numerati forniti. '
           'Regole: (1) non inventare norme, articoli, commi, numeri di sentenza, date o importi: se non sono nei brani scrivi «non presente nelle fonti caricate»; '
           '(2) ogni affermazione porta il numero del brano tra parentesi quadre, es. [3]; (3) le citazioni testuali vanno tra «» e devono essere COPIATE ESATTAMENTE '
           'dal brano (massimo 40 parole ciascuna); (4) distingui sempre il TESTO DI LEGGE dalle INTERPRETAZIONI (commenti, schede, siti di commento, sentenze); '
           '(5) se le fonti si contraddicono dillo; (6) non dare consulenza legale definitiva. Struttura obbligatoria:\n'
           '## Sintesi\n(3-6 righe)\n## Cosa dice il testo normativo\n(punti con [n] e citazioni «…»)\n## Interpretazioni e giurisprudenza\n(punti con [n]; se assenti dillo)\n'
           '## Riferimenti precisi\n(elenco: [n] fonte — articolo/comma/pagina — citazione «…»)\n## Domande da porre allo studio legale\n(3-6 domande puntuali)\n'
           '## Lacune\n(cosa manca nelle fonti caricate e dove cercarlo)\n## Affidabilità\n(VERIFICATO sul testo / DA VERIFICARE / IPOTESI e perché)')


def _norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[«»"“”‘’\'`]', '', s)).strip().lower()


def controlla(risposta, materiali):
    """verifica in Python che le citazioni «…» siano nei brani e che i numeri usati compaiano nei materiali."""
    tutto = _norm(' '.join(m['testo'] for m in materiali))
    cit = []
    for c in re.findall(r'«([^»]{12,600})»', risposta):
        cn = _norm(c)
        ok = cn in tutto
        if not ok:   # tollera puntini di sospensione: tutte le parti lunghe devono esserci
            parti = [x.strip() for x in re.split(r'\.\.\.|…', cn) if len(x.strip()) > 12]
            ok = bool(parti) and all(x in tutto for x in parti)
        cit.append({'citazione': c[:300], 'trovata': ok})
    numeri = set(re.findall(r'\b\d{1,3}(?:\.\d{3})+(?:,\d+)?\b|\b\d+(?:,\d+)?\s?%|\b\d{2,4}/\d{2,4}\b', risposta))
    mancanti = [n for n in sorted(numeri) if _norm(n) not in tutto and _norm(n).replace('.', '') not in tutto.replace('.', '')]
    rif = [int(x) for x in re.findall(r'\[(\d{1,2})\]', risposta)]
    fuori = sorted(set(x for x in rif if x < 1 or x > len(materiali)))
    return {'citazioni': cit, 'citazioni_non_trovate': sum(1 for c in cit if not c['trovata']), 'numeri_non_nei_materiali': mancanti,
            'rimandi_inesistenti': fuori}


def chiedi(domanda, motore='nemotron', modello='', categoria='', n_brani=10):
    import sys
    S = sys.modules.get('__main__')
    t0 = time.time()
    r0 = cerca(domanda, categoria, n=40)
    tutti = brani()
    idx = {(b['file'], b['inizio']): b for b in tutti}
    materiali, visti = [], set()
    # prima i testi delle fonti ufficiali (max 6), poi schede e commenti (max 4): la legge non deve sparire dietro le schede
    ordinati = [x for x in r0['risultati'] if x['tipo'] == 'fonte'][:6] + [x for x in r0['risultati'] if x['tipo'] != 'fonte'][:4]
    for x in ordinati:
        if len(materiali) >= n_brani: break
        cand = [b for (f, i), b in idx.items() if f == x['file'] and x['estratto'][:80].strip() and x['estratto'][:60] in b['testo'].replace('\n', ' ')]
        b = cand[0] if cand else None
        if not b or (b['file'], b['inizio']) in visti: continue
        visti.add((b['file'], b['inizio'])); materiali.append(b)
    if not materiali:
        return {'domanda': domanda, 'risposta': '', 'errore': 'Nessun brano trovato nelle fonti caricate: prova altre parole o aggiungi la fonte.', 'brani': []}
    blocchi = []
    for i, b in enumerate(materiali, 1):
        if b['tipo'] == 'scheda': tipo = 'SCHEDA DEL SECOND BRAIN (riassunto/interpretazione, NON testo di legge)'
        elif b.get('avviso'): tipo = 'PAGINA DI COMMENTO CHE RIPORTA IL TESTO (verificare che il brano sia testo di legge e non commento)'
        elif b['categoria'] in ('legge', 'delibera'): tipo = 'TESTO DI LEGGE/ATTO UFFICIALE'
        elif b['categoria'] == 'sentenza': tipo = 'SENTENZA'
        elif b['categoria'] == 'parere/interpello': tipo = 'PARERE/INTERPELLO'
        else: tipo = 'PRASSI/GUIDA/ALTRO'
        blocchi.append(f"[{i}] {tipo} · {riferimento(b)} · {b['url'] or b['file']}" + (f"\n(avviso: {b['avviso']})" if b.get('avviso') else '') + '\n' + b['testo'][:1400])
    prompt = f"DOMANDA: {domanda}\n\nBRANI:\n\n" + '\n\n---\n\n'.join(blocchi)
    if motore == 'gemini': prov, mod = 'gemini', modello or ''
    else: prov, mod = 'nvidia', modello or 'nvidia/nemotron-3-ultra-550b-a55b'
    if not S or not hasattr(S, 'llm_genera'):
        return {'domanda': domanda, 'errore': 'motore non disponibile fuori dal server', 'brani': _brani_out(materiali)}
    import concurrent.futures as CF
    ex = CF.ThreadPoolExecutor(1); fut = ex.submit(S.llm_genera, prov, mod, prompt, SISTEMA, 0.1, 2600)
    try: r = fut.result(timeout=150)
    except CF.TimeoutError: r = {'errore': f'{prov} non ha risposto entro 150 secondi'}
    finally: ex.shutdown(wait=False)
    nota = ''
    if r.get('errore') and prov != 'gemini':
        nota = f"{mod} non disponibile ({str(r.get('errore'))[:60]}): risposta di Gemini"
        r = S.llm_genera('gemini', '', prompt, SISTEMA, 0.1, 2600)
    testo = r.get('testo') or ''
    out = {'domanda': domanda, 'risposta': testo, 'errore': r.get('errore'), 'motore': (r.get('provider') or prov) + (' · ' + nota if nota else ''),
           'modello': r.get('modello') or mod, 'secondi': round(time.time() - t0, 1), 'brani': _brani_out(materiali),
           'controllo': controlla(testo, materiali) if testo else None}
    out['dossier'] = dossier(out)
    try:
        with open(REGISTRO, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'data': datetime.datetime.now().isoformat(timespec='seconds'), 'domanda': domanda, 'motore': out['motore'],
                                'brani': [b['riferimento'] for b in out['brani']], 'controllo': out['controllo']}, ensure_ascii=False) + '\n')
    except Exception:
        pass
    return out


def _brani_out(materiali):
    return [{'n': i, 'riferimento': riferimento(b), 'categoria': b['categoria'], 'url': b['url'], 'file': b['file'],
             'testo': b['testo'][:1400], 'avviso': b.get('avviso', '')} for i, b in enumerate(materiali, 1)]


def dossier(o):
    """scheda in markdown da inviare o portare allo studio legale: domanda, risposta, controllo, brani integrali con link."""
    c = o.get('controllo') or {}
    righe = [f"# Dossier normativo — {o['domanda'][:120]}", '',
             f"Preparato con VinS Realized il {datetime.date.today().strftime('%d/%m/%Y')} da Vincenzo Arch. Vignola. Motore: {o.get('motore')} ({o.get('modello')}).",
             'Documento di lavoro, non è un parere legale: le citazioni vanno verificate sul testo ufficiale.', '',
             '## Domanda', o['domanda'], '', o.get('risposta') or '(nessuna risposta)', '',
             '## Controllo automatico delle citazioni',
             f"- Citazioni non trovate nei brani: {c.get('citazioni_non_trovate', 'n.d.')}",
             f"- Numeri non presenti nei materiali: {', '.join(c.get('numeri_non_nei_materiali') or []) or 'nessuno'}",
             f"- Rimandi a brani inesistenti: {', '.join(map(str, c.get('rimandi_inesistenti') or [])) or 'nessuno'}", '',
             '## Brani usati (testo integrale)']
    for b in o.get('brani', []):
        righe += ['', f"### [{b['n']}] {b['riferimento']}", f"Categoria: {b['categoria']} · Fonte: {b['url'] or b['file']}" + (f" · {b['avviso']}" if b.get('avviso') else ''), '',
                  '> ' + b['testo'].replace('\n', '\n> ')]
    return '\n'.join(righe) + '\n'


def file_sicuro(rel):
    p = os.path.normpath(os.path.join(RADICE, rel or ''))
    if not any(p.startswith(r + os.sep) for r in RADICI_FILE) or not os.path.isfile(p): return None
    return p


if __name__ == '__main__':
    import sys
    print(json.dumps(prepara_testi('--forza' in sys.argv), ensure_ascii=False))
    c = catalogo(); print(c['totale'], c['conteggi'])
    print(len(brani(True)), 'brani')
    for x in cerca(' '.join(a for a in sys.argv[1:] if not a.startswith('--')) or 'procedura negoziata cinque operatori')['risultati'][:5]:
        print(round(x['punti'], 1), '|', x['riferimento'], '|', x['estratto'][:140])
