"""VinS Realized · indice di ricerca del second brain (companybrain) per il bot Telegram e l'agente. 03/12/2026
Uso:  python3 brain_indice.py            ricostruisce l'indice (md, pdf, docx, txt, html)
      python3 brain_indice.py cerca "domanda"
L'indice è un SQLite FTS5 locale in dati/brain.sqlite: nessun servizio esterno."""
import os, re, sys, sqlite3, subprocess, unicodedata, html as H

QUI = os.path.dirname(os.path.abspath(__file__))
BRAIN = os.path.abspath(os.path.join(QUI, '..', 'companybrain'))
DB = os.path.join(QUI, 'dati', 'brain.sqlite')
SALTA = ('08_Materiale/uscita', '11_Appalti/MePA-acquisti-in-rete/_versioni-precedenti')   # file generati dall'agente e vecchie versioni del wiki Consip: non sono fonti
EST = ('.md', '.pdf', '.docx', '.txt', '.html')
PAROLE_VUOTE = set('il lo la i gli le un una uno di a da in con su per tra fra e o ma che chi cosa come quale quali quanto quando dove del della dei delle degli al alla ai alle allo dal dalla nel nella nei nelle sul sulla è sono ci si non mi ti vi ne se anche più dopo prima'.split())

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')

def testo_file(p):
    e = os.path.splitext(p)[1].lower()
    try:
        if e in ('.md', '.txt'): return open(p, encoding='utf-8', errors='ignore').read()
        if e == '.html': return H.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style).*?</\1>', ' ', open(p, encoding='utf-8', errors='ignore').read())))
        if e == '.pdf': return subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True, timeout=120).stdout
        if e == '.docx': return subprocess.run(['textutil', '-convert', 'txt', '-stdout', p], capture_output=True, text=True, timeout=120).stdout
    except Exception as x:
        print('  salto', os.path.basename(p), x)
    return ''

def brani(t, md):
    """divide per titoli (md) e poi in pezzi di circa 1.200 caratteri; restituisce (sezione, testo)"""
    if md:
        parti, sez, buf = [], '', []
        for r in t.splitlines():
            if re.match(r'#{1,4} ', r):
                if ''.join(buf).strip(): parti.append((sez, '\n'.join(buf)))
                sez, buf = r.lstrip('#').strip(), [r]
            else: buf.append(r)
        if ''.join(buf).strip(): parti.append((sez, '\n'.join(buf)))
    else:
        parti = [('', t)]
    out = []
    for sez, x in parti:
        x = re.sub(r'[ \t]+', ' ', x).strip()
        while x:
            if len(x) <= 1500: out.append((sez, x)); break
            k = x.rfind('\n', 800, 1300); k = k if k > 0 else 1200
            out.append((sez, x[:k])); x = x[k:].strip()
    return out

def marcatore(t):
    for m in ('VERIFICATO', 'DA VERIFICARE', 'IPOTESI', 'LETTO IN PARTE', 'BOZZA'):
        if '[' + m + ']' in t or '[' + m + ',' in t: return m
    return ''

def costruisci():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    tmp = DB + '.nuovo'
    if os.path.exists(tmp): os.remove(tmp)
    c = sqlite3.connect(tmp)
    c.execute("CREATE VIRTUAL TABLE b USING fts5(file UNINDEXED, sezione, testo, chiave, marcatore UNINDEXED, tokenize='unicode61 remove_diacritics 2')")
    nf = nb = 0
    for rad, dirs, files in os.walk(BRAIN):
        rel = os.path.relpath(rad, BRAIN)
        if any(rel.startswith(s) for s in SALTA) or '/.' in '/' + rel: continue
        for f in sorted(files):
            if f.startswith('.') or not f.lower().endswith(EST): continue
            p = os.path.join(rad, f); t = testo_file(p)
            if len(t.strip()) < 40: continue
            r = os.path.relpath(p, BRAIN); nf += 1
            for sez, x in brani(t, f.endswith('.md')):
                c.execute('INSERT INTO b VALUES (?,?,?,?,?)', (r, sez, x, norm(r.replace('_', ' ') + ' ' + sez), marcatore(x)))
                nb += 1
    c.commit(); c.close(); os.replace(tmp, DB)
    print('indice brain: %d file, %d brani → %s' % (nf, nb, DB))
    return nf, nb

def cerca(domanda, n=8):
    """brani migliori per la domanda: [{file, sezione, testo, marcatore}]"""
    if not os.path.exists(DB): costruisci()
    termini = [w for w in re.findall(r'\w+', norm(domanda)) if len(w) > 1 and w not in PAROLE_VUOTE]
    if not termini: return []
    c = sqlite3.connect(DB)
    def q(op):
        espr = (' %s ' % op).join('"%s"*' % w if len(w) > 3 else '"%s"' % w for w in termini)
        return c.execute('SELECT file, sezione, testo, marcatore FROM b WHERE b MATCH ? ORDER BY bm25(b, 0, 3, 1, 2) LIMIT ?', (espr, n * 3)).fetchall()
    try: righe = q('AND') or q('OR')
    except sqlite3.OperationalError: righe = []
    c.close(); out, visti = [], set()
    for f, s, t, m in righe:                          # stesso brano in più file (docx e md gemelli): uno solo
        k = re.sub(r'\W+', '', norm(t))[:300]
        if k in visti: continue
        visti.add(k); out.append({'file': f, 'sezione': s, 'testo': t, 'marcatore': m})
    return out[:n]

def percorso(nome):
    """percorso assoluto di un file del brain dal nome (o parte del nome)"""
    nome = os.path.basename(nome.strip())
    for rad, _, files in os.walk(BRAIN):
        for f in files:
            if f == nome: return os.path.join(rad, f)
    for rad, _, files in os.walk(BRAIN):
        for f in files:
            if norm(nome) in norm(f): return os.path.join(rad, f)
    return ''

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'cerca':
        for r in cerca(' '.join(sys.argv[2:])): print('—', r['file'], '·', r['sezione'], '[%s]' % r['marcatore'] if r['marcatore'] else '', '\n ', r['testo'][:200].replace('\n', ' '))
    else: costruisci()
