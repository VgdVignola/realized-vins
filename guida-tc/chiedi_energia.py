"""VinS Realized · «Chiedi» al second brain energia PA.
Cerca nelle schede (second-brain-energia/10..50) e nei testi delle fonti ufficiali (90_Fonti/testi), poi fa rispondere Gemini
o Nemotron SOLO su quei materiali, con fonti citate, versione tecnica e versione semplice per il telefono."""
import os, re, json, math, glob, datetime
QUI = os.path.dirname(os.path.abspath(__file__))
SB = os.path.join(os.path.dirname(QUI), 'second-brain-energia')
STOP = set('il lo la i gli le un una uno di da in con su per tra fra a e o che chi cosa come quando quale quali del della dei delle al alla ai alle dal dalla nel nella sul sulla non si è sono ha hanno può possono deve devono comune comuni'.split())

def _tok(t): return [w for w in re.findall(r'[a-zà-ù0-9\-]{2,}', t.lower()) if w not in STOP]

def _documenti():
    docs = []
    for p in sorted(glob.glob(os.path.join(SB, '[1-6]0_*', '*.md'))):
        t = open(p, encoding='utf-8').read(); m = re.search(r'^titolo:\s*(.+)$', t, re.M)
        docs.append({'tipo': 'scheda', 'titolo': m.group(1) if m else os.path.basename(p), 'file': os.path.relpath(p, SB), 'testo': t})
    for p in sorted(glob.glob(os.path.join(SB, '90_Fonti', 'testi', '*.txt'))):
        t = open(p, encoding='utf-8', errors='ignore').read()
        fonte = (re.search(r'^FONTE: (.+)$', t, re.M) or [None, os.path.basename(p)])[1]; url = (re.search(r'^URL: (.+)$', t, re.M) or [None, ''])[1]
        # le fonti lunghe si spezzano in brani da ~1500 caratteri
        for i in range(0, len(t), 1500):
            docs.append({'tipo': 'fonte', 'titolo': fonte, 'url': url, 'file': os.path.relpath(p, SB), 'testo': t[max(0, i - 200):i + 1500]})
    return docs

def cerca(domanda, n_schede=6, n_brani=6):
    q = _tok(domanda); docs = _documenti(); N = len(docs) or 1
    df = {w: sum(1 for d in docs if w in d['testo'].lower()) for w in set(q)}
    for d in docs:
        tl = d['testo'].lower(); L = len(tl) / 1500 + 1
        d['punti'] = sum(math.log(1 + N / (1 + df[w])) * (1 + math.log(1 + tl.count(w))) for w in set(q) if w in tl) / math.sqrt(L)
        if d['tipo'] == 'scheda' and any(w in d['titolo'].lower() for w in q): d['punti'] *= 1.6
    sch = sorted([d for d in docs if d['tipo'] == 'scheda' and d['punti'] > 0], key=lambda d: -d['punti'])[:n_schede]
    fon = sorted([d for d in docs if d['tipo'] == 'fonte' and d['punti'] > 0], key=lambda d: -d['punti'])[:n_brani]
    return sch, fon

SISTEMA = ('Sei l’esperto di contratti di energia elettrica, gas e illuminazione pubblica nelle pubbliche amministrazioni italiane '
           'al servizio di Vincenzo, tecnico commerciale di Realized in Campania, Basilicata, Molise, Calabria e Puglia. Rispondi in italiano SOLO usando i materiali forniti '
           '(schede del second brain e brani di fonti ufficiali). Se i materiali non bastano dillo chiaramente e indica quale fonte '
           'ufficiale consultare e quale scheda andrebbe creata: non inventare norme, articoli, cifre o date. Se una scheda e un testo '
           'di legge si contraddicono, prevale il testo di legge e segnalalo. Struttura la risposta così:\n'
           '## Risposta\n(tecnica e motivata, con norma e articolo)\n## Al telefono con il Comune\n(2-4 frasi semplici)\n'
           '## Cosa fare\n(passi operativi, se pertinenti)\n## Affidabilità\n(VERIFICATO / DA VERIFICARE / IPOTESI e perché)\n'
           '## Fonti\n(elenco: [n] titolo — link)')

def chiedi(domanda, motore='gemini', modello=''):
    import sys; S = sys.modules['__main__']
    import time; t0 = time.time(); print('[chiedi] cerca…', flush=True)
    sch, fon = cerca(domanda, 5, 4); print(f'[chiedi] cercato in {time.time()-t0:.1f}s', flush=True)
    mat = []
    for i, d in enumerate(sch + fon, 1):
        mat.append(f"[{i}] {'SCHEDA' if d['tipo'] == 'scheda' else 'FONTE UFFICIALE'} · {d['titolo']}" + (f" · {d['url']}" if d.get('url') else f" · {d['file']}") + '\n' + d['testo'][:2500 if d['tipo'] == 'scheda' else 1500])
    prompt = f"DOMANDA: {domanda}\n\nMATERIALI:\n\n" + '\n\n---\n\n'.join(mat) if mat else f"DOMANDA: {domanda}\n\nMATERIALI: nessuno trovato."
    if motore == 'nemotron': prov, mod = 'nvidia', modello or 'nvidia/nemotron-3-ultra-550b-a55b'
    else: prov, mod = 'gemini', modello or ''
    # tempo massimo 100 s: la catena di riserve del server può restare appesa a lungo
    import concurrent.futures as CF
    ex = CF.ThreadPoolExecutor(1); fut = ex.submit(S.llm_genera, prov, mod, prompt, SISTEMA, 0.2, 1800)
    try: r = fut.result(timeout=100); print(f'[chiedi] llm in {time.time()-t0:.1f}s', r.get('errore'), flush=True)
    except CF.TimeoutError: r = {'errore': f'{prov} non ha risposto entro 100 secondi: riprova o cambia motore'}
    finally: ex.shutdown(wait=False)
    if r.get('errore') and prov != 'gemini':   # es. modello NVIDIA ritirato (410): ripiego su Gemini e lo dico
        nota = f"{mod} non disponibile ({str(r.get('errore'))[:60]}): risposta di Gemini"
        r = S.llm_genera('gemini', '', prompt, SISTEMA, 0.2, 1800); r['riserva'] = nota
    out = {'domanda': domanda, 'risposta': r.get('testo') or '', 'errore': r.get('errore'), 'motore': (r.get('provider') or ('gemini' if r.get('riserva') else prov)) + (' · ' + r['riserva'] if r.get('riserva') else ''), 'modello': r.get('modello') or mod,
           'schede': [{'titolo': d['titolo'], 'file': d['file']} for d in sch], 'fonti': [{'titolo': d['titolo'], 'url': d.get('url', '')} for d in fon]}
    try:   # registro delle domande: utile per capire quali schede mancano
        os.makedirs(os.path.join(SB, '99_Registro'), exist_ok=True)
        with open(os.path.join(SB, '99_Registro', 'domande.jsonl'), 'a') as f:
            f.write(json.dumps({'data': datetime.datetime.now().isoformat(timespec='seconds'), 'domanda': domanda, 'motore': out['motore'], 'schede': [x['file'] for x in out['schede']], 'errore': out['errore']}, ensure_ascii=False) + '\n')
    except Exception: pass
    return out

def scheda(file):
    p = os.path.normpath(os.path.join(SB, file))
    if not p.startswith(SB) or not p.endswith('.md') or not os.path.exists(p): return {'errore': 'scheda non trovata'}
    return {'file': file, 'testo': open(p, encoding='utf-8').read()}

def indice():
    out = {}
    for p in sorted(glob.glob(os.path.join(SB, '[1-6]0_*', '*.md'))):
        t = open(p, encoding='utf-8').read(); g = lambda k: (re.search(rf'^{k}:\s*(.+)$', t, re.M) or [None, ''])[1]
        out.setdefault(os.path.basename(os.path.dirname(p)), []).append({'titolo': g('titolo'), 'area': g('area'), 'stato': g('stato'), 'file': os.path.relpath(p, SB)})
    n_fonti = len(glob.glob(os.path.join(SB, '90_Fonti', 'testi', '*.txt')))
    return {'cartelle': out, 'fonti': n_fonti, 'percorso': SB}
