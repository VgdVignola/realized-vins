"""VinS Realized · 📘 Mansionario (v1.71.0, fase 1): legge e scrive i file md di companybrain/00_Progetto/mansionario-TC.
I file md restano la fonte unica; ogni sezione ha un'intestazione YAML semplice (chiave: valore, liste [a, b]).
Scrive solo dentro mansionario-TC; prima di ogni salvataggio fa una copia in 99_versioni/_backup/."""
import os, re, datetime, shutil, subprocess, sys, json

QUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(QUI, '..', 'companybrain', '00_Progetto', 'mansionario-TC'))
CARTELLE = {'sezione': '01_sezioni', 'esempio': '02_esempi', 'scheda-operazione': '01_sezioni'}
STATI = ['da-scrivere', 'bozza', 'in-revisione', 'completa', 'sospesa']
LISTE = ('livelli', 'comuni', 'operazioni', 'fonti', 'decisioni_aperte')
ORDINE_CHIAVI = ['id', 'titolo', 'tipo', 'ordine', 'stato', 'livelli', 'comuni', 'operazioni', 'fonti', 'decisioni_aperte', 'aggiornato', 'versione']


def leggi_fm(testo):
    m = re.match(r'^---\n(.*?)\n---\n?', testo, re.S)
    if not m: return {}, testo
    meta = {}
    for r in m.group(1).split('\n'):
        if ':' not in r: continue
        k, v = r.split(':', 1); k = k.strip(); v = v.split(' #')[0].strip()
        if v.startswith('[') and v.endswith(']'): v = [x.strip() for x in v[1:-1].split(',') if x.strip()]
        meta[k] = v
    return meta, testo[m.end():]


def scrivi_fm(meta, corpo):
    righe = []
    for k in ORDINE_CHIAVI + [k for k in meta if k not in ORDINE_CHIAVI]:
        if k not in meta: continue
        v = meta[k]
        righe.append(f'{k}: [{", ".join(v)}]' if isinstance(v, list) else f'{k}: {v}')
    return '---\n' + '\n'.join(righe) + '\n---\n\n' + corpo.lstrip('\n')


def _file():
    out = []
    for c in ('01_sezioni', '02_esempi'):
        d = os.path.join(BASE, c)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f.endswith('.md') and not f.startswith('_'): out.append(os.path.join(d, f))
    return out


def _conta(corpo):
    return {'da_verificare': len(re.findall(r'\[DA VERIFICARE', corpo)), 'da_decidere': len(re.findall(r'\[DA DECIDERE', corpo)),
            'verificato': len(re.findall(r'\[VERIFICATO', corpo)), 'parole': len(re.findall(r'\w+', corpo))}


def elenco():
    voci = []
    for p in _file():
        meta, corpo = leggi_fm(open(p, encoding='utf-8').read())
        voci.append({**meta, 'file': os.path.relpath(p, BASE), **_conta(corpo), 'copertura': copertura(corpo), 'faq': _n_faq(meta.get('id') or os.path.basename(p).split('_')[0]),
                     'titolo': meta.get('titolo') or os.path.basename(p)[:-3], 'id': meta.get('id') or os.path.basename(p).split('_')[0],
                     'stato': meta.get('stato') or 'bozza', 'ordine': int(meta.get('ordine') or 999)})
    voci.sort(key=lambda v: (0 if v.get('tipo', 'sezione') != 'esempio' else 1, v['ordine'], v['id']))
    altri = {k: os.path.relpath(os.path.join(BASE, v), BASE) for k, v in
             {'blueprint': '00_BLUEPRINT-mansionario-TC-Realized.md', 'glossario': '03_termini-tecnici/glossario.md',
              'riferimenti': '04_riferimenti-normativi/riferimenti.md'}.items()}
    bs = sorted(f for f in os.listdir(os.path.join(BASE, '05_brainstorming')) if f.endswith('.md'))
    return {'voci': voci, 'stati': STATI, 'altri': altri, 'brainstorming': ['05_brainstorming/' + f for f in bs],
            'versioni': sorted(f for f in os.listdir(os.path.join(BASE, '99_versioni')) if not f.startswith('_'))}


def _n_faq(id_):
    f = os.path.join(BASE, '01_sezioni', '_faq', id_ + '.md')
    return len(re.findall(r'^## F\d+ · ', open(f, encoding='utf-8').read(), re.M)) if os.path.exists(f) else 0


def _trova(id_):
    for p in _file():
        meta, _ = leggi_fm(open(p, encoding='utf-8').read())
        if (meta.get('id') or os.path.basename(p).split('_')[0]) == id_: return p
    return None


def percorso_sicuro(rel):
    p = os.path.normpath(os.path.join(BASE, rel or ''))
    return p if p.startswith(BASE + os.sep) and p.endswith('.md') and os.path.exists(p) else None


def sezione(id_):
    p = _trova(id_)
    if not p: return {'errore': 'Sezione non trovata'}
    t = open(p, encoding='utf-8').read(); meta, corpo = leggi_fm(t)
    return {'id': id_, 'meta': meta, 'corpo': corpo, 'file': os.path.relpath(p, BASE), **_conta(corpo), 'copertura': copertura(corpo), 'modello_livelli': modello_livelli()}


def _backup(p):
    d = os.path.join(BASE, '99_versioni', '_backup'); os.makedirs(d, exist_ok=True)
    shutil.copy2(p, os.path.join(d, datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S_') + os.path.basename(p)))


def _dopo():
    try: subprocess.run([sys.executable, os.path.join(QUI, 'mansionario_riferimenti.py')], timeout=60, capture_output=True)
    except Exception: pass


def salva(id_, corpo=None, meta_nuovi=None):
    p = _trova(id_)
    if not p: return {'errore': 'Sezione non trovata'}
    meta, vecchio = leggi_fm(open(p, encoding='utf-8').read())
    for k, v in (meta_nuovi or {}).items():
        if k == 'id': continue
        if k in LISTE and isinstance(v, str): v = [x.strip() for x in v.split(',') if x.strip()]
        if k == 'stato' and v not in STATI: return {'errore': 'Stato non valido'}
        meta[k] = v
    meta['aggiornato'] = datetime.date.today().isoformat()
    _backup(p)
    open(p, 'w', encoding='utf-8').write(scrivi_fm(meta, vecchio if corpo is None else corpo))
    _dopo()
    return {'ok': True, **sezione(id_)}


def nuova(titolo, tipo='sezione', livelli='', comuni='P, M, G'):
    titolo = (titolo or '').strip()
    if not titolo: return {'errore': 'Scrivi il titolo'}
    if tipo not in CARTELLE: tipo = 'sezione'
    pref = {'sezione': 'P', 'esempio': 'E', 'scheda-operazione': 'O'}[tipo]
    usati = [v['id'] for v in elenco()['voci']]
    n = 1
    while f'{pref}{n:02d}' in usati or (pref == 'P' and f'P{n}' in usati): n += 1
    id_ = f'{pref}{n}' if pref == 'P' else f'{pref}{n:02d}'
    nome = re.sub(r'[^a-z0-9]+', '-', titolo.lower()).strip('-')[:50]
    p = os.path.join(BASE, CARTELLE[tipo], f'{id_}_{nome}.md')
    ordini = [v['ordine'] for v in elenco()['voci'] if v.get('tipo', 'sezione') == tipo] or [0]
    meta = {'id': id_, 'titolo': titolo, 'tipo': tipo, 'ordine': str(max(o for o in ordini if o < 999) + 10 if any(o < 999 for o in ordini) else 10),
            'stato': 'da-scrivere', 'livelli': [x.strip() for x in livelli.split(',') if x.strip()],
            'comuni': [x.strip() for x in comuni.split(',') if x.strip()], 'operazioni': [], 'fonti': [], 'decisioni_aperte': [],
            'aggiornato': datetime.date.today().isoformat(), 'versione': '0.3'}
    corpo = (f'# {titolo.upper()}\n\n## Contenuti previsti\n- \n\n' + modello_livelli(titolo) + '\n## Varianti\n| Livello | Piccolo | Medio | Grande |\n|---|---|---|---|\n'
             '| 🟢 Junior | | | |\n| 🔵 Senior | | | |\n| 🟣 Responsabile | | | |\n')
    open(p, 'w', encoding='utf-8').write(scrivi_fm(meta, corpo))
    return {'ok': True, 'id': id_, 'file': os.path.relpath(p, BASE)}


def ordina(ids):
    for i, id_ in enumerate(ids):
        p = _trova(id_)
        if not p: continue
        meta, corpo = leggi_fm(open(p, encoding='utf-8').read())
        if str(meta.get('ordine')) == str((i + 1) * 10): continue
        meta['ordine'] = str((i + 1) * 10)
        open(p, 'w', encoding='utf-8').write(scrivi_fm(meta, corpo))
    return {'ok': True}


# ---------------------------------------------------------------- fase 2: appunti, cestino idee, fonti, glossario (v1.72.0)
import csv
APP = os.path.join(BASE, '01_sezioni', '_appunti')
INBOX = os.path.join(BASE, '05_brainstorming', '_inbox.md')
FN = os.path.normpath(os.path.join(BASE, '..', '..', '03_Formazione', 'fonti-normative'))
GLOS = os.path.join(BASE, '03_termini-tecnici', 'glossario.md')
STATI_APP = ('nuovo', 'integrato', 'scartato')


def _file_app(sez):
    if sez in ('', 'inbox', None): return INBOX
    if not re.match(r'^[A-Z]\d{1,2}$', sez): return None
    os.makedirs(APP, exist_ok=True); return os.path.join(APP, sez + '.md')


def _leggi_app(f):
    if not os.path.exists(f): return []
    out = []
    for b in re.split(r'\n(?=## A-)', open(f, encoding='utf-8').read()):
        m = re.match(r'## (A-[\d-]+)\n', b)
        if not m: continue
        r = {'id': m.group(1)}; resto = b[m.end():].split('\n'); i = 0
        while i < len(resto) and resto[i].startswith('- ') and ':' in resto[i]:
            k, v = resto[i][2:].split(':', 1); r[k.strip()] = v.strip(); i += 1
        r['testo'] = '\n'.join(resto[i:]).strip(); out.append(r)
    return out


def _scrivi_app(f, voci, titolo):
    t = f'# {titolo}\n\nAppunti gestiti da VinS → 📘 Mansionario. Stati: nuovo · integrato · scartato.\n\n'
    for r in voci:
        t += f"## {r['id']}\n" + ''.join(f"- {k}: {r.get(k, '')}\n" for k in ('data', 'autore', 'stato', 'paragrafo', 'integrato_in')) + '\n' + r['testo'].strip() + '\n\n'
    open(f, 'w', encoding='utf-8').write(t)


def _tit_app(sez): return 'Cestino delle idee del mansionario' if sez in ('', 'inbox', None) else f'Appunti della sezione {sez}'


def appunti(sez=None):
    """sez=None → tutti; 'inbox' → cestino; ID → quelli della sezione."""
    if sez:
        f = _file_app(sez)
        return {'voci': [{**r, 'sezione': sez} for r in _leggi_app(f)] if f else []}
    tutti = [{**r, 'sezione': 'inbox'} for r in _leggi_app(INBOX)]
    if os.path.isdir(APP):
        for f in sorted(os.listdir(APP)):
            if f.endswith('.md'): tutti += [{**r, 'sezione': f[:-3]} for r in _leggi_app(os.path.join(APP, f))]
    return {'voci': sorted(tutti, key=lambda r: r.get('data', ''), reverse=True)}


def appunto_nuovo(sez, testo, paragrafo='', autore='Vincenzo'):
    testo = (testo or '').strip()
    if not testo: return {'errore': 'Scrivi l’appunto'}
    f = _file_app(sez)
    if not f: return {'errore': 'Sezione non valida'}
    voci = _leggi_app(f); ora = datetime.datetime.now()
    aid = 'A-' + ora.strftime('%Y%m%d-%H%M%S')
    voci.append({'id': aid, 'data': ora.strftime('%Y-%m-%d %H:%M'), 'autore': (autore or 'Vincenzo').strip()[:40], 'stato': 'nuovo',
                 'paragrafo': (paragrafo or '').replace('\n', ' ')[:120], 'integrato_in': '', 'testo': testo[:5000]})
    _scrivi_app(f, voci, _tit_app(sez)); return {'ok': True, 'id': aid}


def appunto_stato(sez, aid, stato):
    if stato not in STATI_APP: return {'errore': 'Stato non valido'}
    f = _file_app(sez); voci = _leggi_app(f) if f else []
    for r in voci:
        if r['id'] == aid: r['stato'] = stato
    _scrivi_app(f, voci, _tit_app(sez)); return {'ok': True}


def appunto_sposta(da, aid, a):
    fd, fa = _file_app(da), _file_app(a)
    if not fd or not fa: return {'errore': 'Sezione non valida'}
    vd = _leggi_app(fd); r = next((x for x in vd if x['id'] == aid), None)
    if not r: return {'errore': 'Appunto non trovato'}
    _scrivi_app(fd, [x for x in vd if x['id'] != aid], _tit_app(da))
    va = _leggi_app(fa); va.append(r); _scrivi_app(fa, va, _tit_app(a)); return {'ok': True}


def appunto_integra(sez, aid, dest=None):
    """inserisce il testo dell'appunto nella sezione (sotto il paragrafo indicato, se lo trova, altrimenti in fondo) e lo segna integrato."""
    f = _file_app(sez); voci = _leggi_app(f) if f else []
    r = next((x for x in voci if x['id'] == aid), None)
    if not r: return {'errore': 'Appunto non trovato'}
    dest = dest or (sez if sez != 'inbox' else None)
    p = _trova(dest) if dest else None
    if not p: return {'errore': 'Scegli la sezione in cui integrarlo'}
    meta, corpo = leggi_fm(open(p, encoding='utf-8').read())
    blocco = f"\n> 📝 Appunto {r.get('data', '')}: " + r['testo'].replace('\n', '\n> ') + '\n'
    par = (r.get('paragrafo') or '').strip(); pos = -1
    if par:
        m = re.search(r'^#{1,4} .*' + re.escape(par[:40]) + r'.*$', corpo, re.M)
        if m:
            nxt = re.search(r'^#{1,4} ', corpo[m.end():], re.M); pos = m.end() + (nxt.start() if nxt else len(corpo) - m.end())
    corpo = (corpo.rstrip() + '\n' + blocco) if pos < 0 else corpo[:pos].rstrip() + '\n' + blocco + '\n' + corpo[pos:]
    meta['aggiornato'] = datetime.date.today().isoformat(); _backup(p)
    open(p, 'w', encoding='utf-8').write(scrivi_fm(meta, corpo))
    r['stato'] = 'integrato'; r['integrato_in'] = f"{dest} v{meta.get('versione', '')} {datetime.date.today().isoformat()}"
    _scrivi_app(f, voci, _tit_app(sez)); _dopo()
    return {'ok': True, 'sezione': dest}


def fonti():
    righe = []
    for nome, tipo in (('elenco-fonti-normative.csv', 'fonte'), ('elenco-interpretazioni.csv', 'interpretazione')):
        p = os.path.join(FN, nome)
        if os.path.exists(p):
            for x in csv.DictReader(open(p, encoding='utf-8-sig')):
                righe.append({'id': x['id'], 'titolo': x['titolo'], 'categoria': x.get('categoria') or x.get('tipo', ''), 'tipo': tipo,
                              'in_archivio': 'scaricato' in (x.get('stato_archivio') or ''), 'testo': os.path.exists(os.path.join(FN, 'testi', x['id'] + '.txt'))})
    testi = {}
    for p in _file():
        meta, corpo = leggi_fm(open(p, encoding='utf-8').read()); testi[meta.get('id') or os.path.basename(p)] = (corpo, meta.get('fonti') or [])
    for r in righe:
        i = r['id']
        r['citata_in'] = [k for k, (c, fm) in testi.items() if i in fm or re.search(r'[\[ ,]' + re.escape(i) + r'[\],– ]', c)]
    return {'fonti': righe, 'citate': sum(1 for r in righe if r['citata_in']), 'totale': len(righe)}


_GLOS_AGG = []


def glossario_aggiorna():
    """v2.40.0: aggiunge in testa la sezione «Termini da usare nella presentazione» (glossario_presentazione.json), vi sposta le voci
    elencate e corregge le definizioni superate SOLO se sono ancora uguali al testo vecchio. Una volta sola (marcatore), con copia."""
    if not os.path.exists(GLOS): return {'fatto': False, 'motivo': 'glossario assente'}
    cfg = json.load(open(os.path.join(QUI, 'glossario_presentazione.json'), encoding='utf-8'))
    testo = open(GLOS, encoding='utf-8').read()
    if cfg['marcatore'] in testo: return {'fatto': False, 'motivo': 'già applicato'}
    riga_t = lambda r: (re.match(r'^\|\s*\*\*(.+?)\*\*\s*\|', r) or [None, None])[1]
    sposta = {t.lower() for t in cfg['sposta']}; nuovi = {t[0].lower() for t in cfg['termini']}
    corr = {c[0].lower(): c for c in cfg['correggi']}
    righe, tolti, corretti = [], [], []
    for r in testo.split('\n'):
        t = (riga_t(r) or '').strip()
        if t and (t.lower() in sposta or t.lower() in nuovi): tolti.append(t); continue
        if t and t.lower() in corr:
            c = corr[t.lower()]; m = re.match(r'^(\|[^|]*\|[^|]*\|)\s*(.*?)\s*\|\s*$', r)
            if m and m.group(2) == c[1]: r = f"{m.group(1)} {c[2].replace('|', '/')} |"; corretti.append(t)
        righe.append(r)
    i = next((k for k, r in enumerate(righe) if r.startswith('## ')), len(righe))
    blocco = [cfg['marcatore'], '## ' + cfg['sezione'], '', cfg['intro'], '', '| Termine | Livello | Definizione |', '|---|---|---|']
    blocco += [f"| **{t}** | {liv} | {d.replace('|', '/')} |" for t, liv, d in cfg['termini']] + ['']
    righe[i:i] = blocco
    d = os.path.join(BASE, '99_versioni', '_backup'); os.makedirs(d, exist_ok=True)
    shutil.copy2(GLOS, os.path.join(d, datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S_') + 'glossario.md'))
    open(GLOS, 'w', encoding='utf-8').write('\n'.join(righe))
    return {'fatto': True, 'spostati': tolti, 'corretti': corretti, 'nuovi': len(cfg['termini'])}


def glossario():
    if not os.path.exists(GLOS): return {'sezioni': [], 'termini': [], 'senza_definizione': 0}
    if not _GLOS_AGG:
        _GLOS_AGG.append(1)
        try: glossario_aggiorna()
        except Exception as e: print('glossario_aggiorna:', e, file=sys.stderr)
    sez, cur, out = [], '', []
    for r in open(GLOS, encoding='utf-8').read().split('\n'):
        if r.startswith('## '): cur = r[3:].strip(); sez.append(cur); continue
        m = re.match(r'^\|\s*\*\*(.+?)\*\*\s*\|\s*([^|]*)\|\s*([^|]*?)\s*\|\s*$', r)
        if m: out.append({'termine': m.group(1).strip(), 'livello': m.group(2).strip(), 'definizione': m.group(3).strip(), 'sezione': cur})
    for t in out: t['manca'] = len(t['definizione']) < 15 or t['definizione'].lower() in ('presentazione', 'da fare', '-', '…')
    return {'sezioni': sez, 'termini': out, 'senza_definizione': sum(1 for t in out if t['manca'])}


def glossario_aggiungi(sezione, termine, livello, definizione):
    termine, definizione = (termine or '').strip(), (definizione or '').strip()
    if not termine or not definizione: return {'errore': 'Termine e definizione obbligatori'}
    if any(t['termine'].lower() == termine.lower() for t in glossario()['termini']): return {'errore': 'Termine già presente'}
    righe = open(GLOS, encoding='utf-8').read().split('\n'); i_sez = next((i for i, r in enumerate(righe) if r.startswith('## ') and r[3:].strip() == sezione), None)
    if i_sez is None: return {'errore': 'Sezione del glossario non trovata'}
    j = i_sez + 1
    while j < len(righe) and not righe[j].startswith('## '): j += 1
    k = j - 1
    while k > i_sez and not righe[k].startswith('|'): k -= 1
    d = os.path.join(BASE, '99_versioni', '_backup'); os.makedirs(d, exist_ok=True)
    shutil.copy2(GLOS, os.path.join(d, datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S_') + 'glossario.md'))
    righe.insert(k + 1, f"| **{termine.replace('|', '/')}** | {livello or '🟢'} | {definizione.replace('|', '/')} |")
    open(GLOS, 'w', encoding='utf-8').write('\n'.join(righe)); return {'ok': True}


# ---------------------------------------------------------------- fase 3: livelli di approfondimento, versioni, confronto, Word (v1.73.0)
import difflib
VERS = os.path.join(BASE, '99_versioni')
LIV_APPR = [('racconto', '🟢 Racconto', 'Servizi e problemi raccontati in modo semplice: cosa succede al Comune, cosa proponiamo'),
            ('operativo', '🔵 Operativo', 'Cosa fa il tecnico: passi, dati da chiedere, cosa dire, errori da evitare'),
            ('tecnico', '⚙️ Tecnico', 'Come funziona davvero: componenti, calcoli, parametri, pratiche'),
            ('normativo', '⚖ Normativo', 'Per professionisti (segretari, RUP, legali): articoli, commi, delibere con ID fonte e marcatore')]


def copertura(corpo):
    """quali dei 4 livelli di approfondimento sono presenti e scritti (titolo ### con il simbolo e almeno 15 parole sotto)."""
    out = {}
    for k, tit, _ in LIV_APPR:
        simb = tit.split()[0]
        blocchi = re.findall(r'^#{2,4} [^\n]*' + re.escape(simb) + r'[^\n]*\n(.*?)(?=^#{2,4} |\Z)', corpo, re.M | re.S)
        parole = sum(len(re.findall(r'\w+', b)) for b in blocchi)
        out[k] = 'scritto' if parole >= 15 else ('vuoto' if blocchi else 'manca')
    return out


def modello_livelli(titolo_paragrafo='Argomento'):
    return '\n'.join(f'### {tit} — {titolo_paragrafo}\n<!-- {desc} -->\n' for _, tit, desc in LIV_APPR)


def _attive():
    voci = [v for v in elenco()['voci'] if v['stato'] != 'sospesa']
    return voci


def congela(versione, nota=''):
    versione = (versione or '').strip().lstrip('v')
    if not re.match(r'^\d+\.\d+$', versione): return {'errore': 'Versione nel formato 0.4'}
    oggi = datetime.date.today().isoformat()
    nome = f'Mansionario-TC-Realized_v{versione}_{oggi}.md'
    if os.path.exists(os.path.join(VERS, nome)): return {'errore': 'Versione già congelata oggi'}
    parti = [f'# MANSIONARIO DEL TECNICO COMMERCIALE REALIZED — v{versione} BOZZA\n\nData: {oggi}' + (f' · {nota}' if nota else '') +
             '\n\nDocumento interno. Livelli di approfondimento: 🟢 Racconto · 🔵 Operativo · ⚙️ Tecnico · ⚖ Normativo.\n\n## Indice\n']
    voci = _attive()
    parti[0] += '\n'.join(f"- {v['id']} · {v['titolo']} ({v['stato']})" for v in voci) + '\n'
    for v in voci:
        _, corpo = leggi_fm(open(os.path.join(BASE, v['file']), encoding='utf-8').read())
        corpo = re.sub(r'<!--.*?-->\n?', '', corpo, flags=re.S)
        parti.append(f"\n---\n\n<!-- sezione {v['id']} · stato {v['stato']} -->\n" + corpo.strip() + '\n')
    faq_parti = []
    for v in voci:   # allegato FAQ: tutte le FAQ delle sezioni attive
        f = _faq_file(v['id'])
        if f and os.path.exists(f):
            tf = open(f, encoding='utf-8').read()
            tf = re.sub(r'^### ', '#### ', tf, flags=re.M); tf = re.sub(r'^## ', '### ', tf, flags=re.M); tf = re.sub(r'^# ', '## ', tf, flags=re.M)
            faq_parti.append(tf.strip())
    if faq_parti: parti.append('\n---\n\n# ALLEGATO · FAQ per sezione\n\nStato di ogni domanda indicato sotto la domanda (da-rivedere / approvata).\n\n' + '\n\n'.join(faq_parti) + '\n')
    for rel, tit in (('03_termini-tecnici/glossario.md', 'Glossario'), ('04_riferimenti-normativi/riferimenti.md', 'Riferimenti normativi')):
        p = os.path.join(BASE, rel)
        if os.path.exists(p): parti.append(f'\n---\n\n# ALLEGATO · {tit}\n\n' + re.sub(r'^# .*\n', '', open(p, encoding='utf-8').read(), count=1))
    open(os.path.join(VERS, nome), 'w', encoding='utf-8').write('\n'.join(parti))
    for v in voci:   # la versione corrente sulle sezioni
        p = os.path.join(BASE, v['file']); meta, corpo = leggi_fm(open(p, encoding='utf-8').read()); meta['versione'] = versione
        open(p, 'w', encoding='utf-8').write(scrivi_fm(meta, corpo))
    return {'ok': True, 'file': nome, 'sezioni': len(voci), 'escluse_sospese': sum(1 for v in elenco()['voci'] if v['stato'] == 'sospesa')}


def confronta(a, b):
    pa, pb = os.path.join(VERS, os.path.basename(a or '')), os.path.join(VERS, os.path.basename(b or ''))
    if not (os.path.exists(pa) and os.path.exists(pb)): return {'errore': 'Versioni non trovate'}
    la, lb = open(pa, encoding='utf-8').read().split('\n'), open(pb, encoding='utf-8').read().split('\n')
    d = list(difflib.unified_diff(la, lb, os.path.basename(pa), os.path.basename(pb), n=2, lineterm=''))
    return {'diff': d[:4000], 'aggiunte': sum(1 for x in d if x.startswith('+') and not x.startswith('+++')),
            'tolte': sum(1 for x in d if x.startswith('-') and not x.startswith('---'))}


def word(nome):
    p = os.path.join(VERS, os.path.basename(nome or ''))
    if not (os.path.exists(p) and p.endswith('.md')): return {'errore': 'Versione non trovata'}
    out = p[:-3] + '_BOZZA.docx'
    testo = re.sub(r'<!--.*?-->', '', open(p, encoding='utf-8').read(), flags=re.S)
    tmp = p[:-3] + '_tmp.md'; open(tmp, 'w', encoding='utf-8').write(testo)
    try:
        r = subprocess.run(['/opt/homebrew/bin/pandoc', tmp, '-o', out, '--toc', '--toc-depth=2', '-M', 'toc-title=Indice'], capture_output=True, text=True, timeout=120)
        if r.returncode: return {'errore': 'pandoc: ' + r.stderr[:300]}
    finally:
        os.remove(tmp)
    try:
        import docx
        from docx.shared import Pt, RGBColor
        doc = docx.Document(out)
        for st in doc.styles:
            try:
                if st.type == 1: st.font.name = 'Arial'
            except Exception: pass
        for s in doc.sections:
            h = s.header.paragraphs[0] if s.header.paragraphs else s.header.add_paragraph()
            h.text = ''; run = h.add_run('BOZZA · Mansionario TC Realized · documento interno, non distribuire')
            run.font.size = Pt(9); run.font.bold = True; run.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            f = s.footer.paragraphs[0] if s.footer.paragraphs else s.footer.add_paragraph()
            f.text = os.path.basename(p)[:-3]
        doc.save(out)
    except Exception as e:
        return {'ok': True, 'file': os.path.basename(out), 'avviso': 'intestazione non applicata: ' + str(e)[:100]}
    return {'ok': True, 'file': os.path.basename(out)}


def file_versione(nome):
    p = os.path.join(VERS, os.path.basename(nome or ''))
    return p if os.path.exists(p) and p.endswith(('.md', '.docx')) else None


# ---------------------------------------------------------------- fase 4: riscrittura assistita e FAQ per sezione (v1.74.0)
import json, time
FAQ_DIR = os.path.join(BASE, '01_sezioni', '_faq')
FAQ_OBIETTIVO = 50
LIV_K = [k for k, _, _ in LIV_APPR]
LIV_TIT = {k: t for k, t, _ in LIV_APPR}
LIV_DESC = {k: d for k, _, d in LIV_APPR}
REGOLE = ('Scrivi in italiano semplice e preciso, per il personale commerciale di Realized che lavora con i Comuni sulle utenze elettriche. '
          'Regole: (1) usa SOLO i brani forniti per le affermazioni normative e tecniche; se un dato non c\'è scrivi [DA VERIFICARE]; '
          '(2) ogni affermazione presa da un brano porta l\'ID della fonte tra parentesi quadre, es. [D06]; (3) le citazioni testuali tra «» vanno copiate '
          'esattamente dal brano; (4) non promettere mai cifre di risparmio; non dire mai che Realized è una ESCO; (5) le scelte aziendali non note sono [DA DECIDERE]; '
          '(6) marca [VERIFICATO] solo ciò che è letto nei brani.')


def _id_fonte(b):
    m = re.search(r'fonti-normative/testi/([A-Z]\d{2})\.txt$', b.get('file') or '')
    return m.group(1) if m else (os.path.basename(b.get('file') or '')[:40] or 'scheda')


def _brani_per(q, n=8):
    import importlib, normativa as NV; importlib.reload(NV)
    r0 = NV.cerca(q, '', n=30); tutti = NV.brani()
    out, visti = [], set()
    ordinati = [x for x in r0['risultati'] if x['tipo'] == 'fonte'][:n - 2] + [x for x in r0['risultati'] if x['tipo'] != 'fonte'][:2]
    for x in ordinati:
        b = next((b for b in tutti if b['file'] == x['file'] and x['estratto'][:60] in b['testo'].replace('\n', ' ')), None)
        if not b or (b['file'], b['inizio']) in visti: continue
        visti.add((b['file'], b['inizio'])); out.append(b)
    return NV, out


def _blocchi(NV, materiali):
    return '\n\n---\n\n'.join(f"[{_id_fonte(b)}] {b['categoria'].upper()} · {NV.riferimento(b)}\n{b['testo'][:1300]}" for b in materiali)


def _llm(prompt, sistema, max_tok=3500, motore='nemotron'):
    S = sys.modules.get('__main__')
    if not S or not hasattr(S, 'llm_genera'): return {'errore': 'motore disponibile solo dentro il server'}
    import concurrent.futures as CF
    prov, mod = ('gemini', '') if motore == 'gemini' else ('nvidia', 'nvidia/nemotron-3-ultra-550b-a55b')
    ex = CF.ThreadPoolExecutor(1); fut = ex.submit(S.llm_genera, prov, mod, prompt, sistema, 0.2, max_tok)
    try: r = fut.result(timeout=170)
    except CF.TimeoutError: r = {'errore': f'{prov} non ha risposto entro 170 secondi'}
    finally: ex.shutdown(wait=False)
    if r.get('errore') and prov != 'gemini':
        r2 = S.llm_genera('gemini', '', prompt, sistema, 0.2, max_tok); r2['nota'] = f"Nemotron non disponibile ({str(r.get('errore'))[:60]}): testo di Gemini"; return r2
    return r


def _verifica(NV, testo, materiali, sez=None):
    """controlla citazioni, numeri e ID sui brani usati; accetta anche il testo già scritto della sezione e le fonti dichiarate nella sua intestazione."""
    extra = [{'testo': sez['corpo']}] if sez and sez.get('corpo') else []
    c = NV.controlla(testo, materiali + extra)
    ids = set(_id_fonte(b) for b in materiali) | set((sez or {}).get('meta', {}).get('fonti') or [])
    citati = set(re.findall(r'\[([A-Z]\d{2})\]', testo))
    c['id_non_nei_brani'] = sorted(citati - ids)
    c.pop('rimandi_inesistenti', None)
    return c


def proponi(id_, livello='tutti', argomento='', istruzioni='', motore='nemotron'):
    s = sezione(id_)
    if s.get('errore'): return s
    t0 = time.time()
    tit = s['meta'].get('titolo', id_); arg = (argomento or tit).strip()
    NV, mat = _brani_per(arg + ' ' + tit)
    app = [a for a in appunti(id_)['voci'] if a.get('stato') == 'nuovo']
    livelli = LIV_K if livello in ('', 'tutti') else [livello]
    schema = '\n'.join(f'### {LIV_TIT[k]} — {arg}\n({LIV_DESC[k]})' for k in livelli)
    prompt = (f'SEZIONE {id_} «{tit}» del mansionario. ARGOMENTO DA SCRIVERE: {arg}\n'
              + (f'ISTRUZIONI DI VINCENZO: {istruzioni}\n' if istruzioni else '')
              + f'\nSCRIVI SOLO QUESTI BLOCCHI, in markdown, con esattamente questi titoli:\n{schema}\n'
              + 'Il livello Racconto non contiene riferimenti di legge; il livello Normativo elenca articoli/commi/delibere con [ID] e citazioni «» brevi.\n'
              + (f'\nAPPUNTI DA CONSIDERARE:\n' + '\n'.join('- ' + a['testo'][:500] for a in app[:10]) + '\n' if app else '')
              + f'\nTESTO ATTUALE DELLA SEZIONE (per coerenza, non ripeterlo):\n{s["corpo"][:5000]}\n\nBRANI DELLE FONTI:\n\n{_blocchi(NV, mat)}')
    r = _llm(prompt, REGOLE, 3500, motore)
    testo = (r.get('testo') or '').strip()
    return {'proposta': testo, 'errore': r.get('errore') if not testo else None, 'nota': r.get('nota', ''), 'secondi': round(time.time() - t0, 1),
            'fonti_usate': [{'id': _id_fonte(b), 'riferimento': NV.riferimento(b)} for b in mat],
            'controllo': _verifica(NV, testo, mat, s) if testo else None, 'appunti_usati': len(app[:10])}


# ---------- FAQ: file 01_sezioni/_faq/<ID>.md, una domanda con 4 risposte (una per livello)

def _faq_file(id_):
    if not re.match(r'^[A-Z]\d{1,2}$', id_ or ''): return None
    os.makedirs(FAQ_DIR, exist_ok=True); return os.path.join(FAQ_DIR, id_ + '.md')


def faq(id_):
    f = _faq_file(id_)
    if not f: return {'errore': 'Sezione non valida'}
    voci = []
    if os.path.exists(f):
        for b in re.split(r'\n(?=## F\d+ · )', open(f, encoding='utf-8').read()):
            m = re.match(r'## (F\d+) · (.+)\n', b)
            if not m: continue
            v = {'id': m.group(1), 'domanda': m.group(2).strip(), 'risposte': {}}
            for k, val in re.findall(r'^- (\w+): (.*)$', b.split('\n### ')[0], re.M): v[k] = val.strip()
            for blocco in b.split('\n### ')[1:]:
                tit, _, corpo = blocco.partition('\n')
                k = next((k for k in LIV_K if LIV_TIT[k].split()[1] in tit), None)
                if k: v['risposte'][k] = corpo.strip()
            voci.append(v)
    return {'id': id_, 'voci': voci, 'obiettivo': FAQ_OBIETTIVO}


def faq_salva(id_, voci):
    f = _faq_file(id_)
    if not f: return {'errore': 'Sezione non valida'}
    if os.path.exists(f):
        d = os.path.join(BASE, '99_versioni', '_backup'); os.makedirs(d, exist_ok=True)
        shutil.copy2(f, os.path.join(d, datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S_') + 'faq_' + id_ + '.md'))
    s = sezione(id_); tit = s.get('meta', {}).get('titolo', id_) if not s.get('errore') else id_
    t = (f'# FAQ · {id_} {tit}\n\nDomande che possono fare i tecnici e gli amministrativi del Comune, con la risposta su 4 livelli '
         f'(🟢 Racconto · 🔵 Operativo · ⚙️ Tecnico · ⚖ Normativo). Obiettivo: {FAQ_OBIETTIVO} domande. Gestito da VinS → 📘 Mansionario.\n\n')
    for i, v in enumerate(voci, 1):
        dom = re.sub(r'\s+', ' ', str(v.get('domanda') or '')).strip()
        if not dom: continue
        t += f'## F{i:02d} · {dom}\n'
        for k in ('comune', 'stato', 'origine'): t += f"- {k}: {v.get(k) or {'comune': 'P, M, G', 'stato': 'bozza', 'origine': 'scritta'}[k]}\n"
        for k in LIV_K: t += f"\n### {LIV_TIT[k]}\n{(v.get('risposte') or {}).get(k, '').strip()}\n"
        t += '\n'
    open(f, 'w', encoding='utf-8').write(t)
    return {'ok': True, **faq(id_)}


def faq_genera(id_, n=10, motore='nemotron'):
    s = sezione(id_)
    if s.get('errore'): return s
    t0 = time.time(); n = max(1, min(int(n or 10), 15))
    att = faq(id_)['voci']
    tit = s['meta'].get('titolo', id_)
    NV, mat = _brani_per(tit + ' ' + ' '.join(re.findall(r'^#{2,3} (.+)$', s['corpo'], re.M))[:300], 8)
    sistema = REGOLE + ' Rispondi SOLO con JSON valido, senza testo prima o dopo.'
    TEMI = ['scadenze, proroghe e ricaduta in salvaguardia', 'lettura della bolletta e voci di costo', 'POD, potenze e pratiche con il distributore',
            'procedure di acquisto: affidamento diretto, MePA, negoziata, CUC', 'Consip: lotti, ordinativo, convenzione esaurita', 'energia reattiva e rifasamento',
            'illuminazione pubblica, LED e PNRR', 'ruolo e compenso di Realized, cosa fa e cosa non fa', 'controlli della ragioneria, impegno di spesa, CIG',
            'responsabilità del RUP e del segretario, danno erariale', 'tutele graduali e requisiti dei POD', 'prezzo fisso o variabile, PUN e spread']
    TEMI += ['domande del ragioniere: bilancio, residui, pagamento fatture, split payment', 'domande del segretario: atti, trasparenza, conflitto di interessi',
             'domande della giunta e del sindaco: costi, tempi, rischi politici', 'Comune piccolo senza ufficio tecnico, un solo dipendente',
             'Comune grande con CUC, molti POD e uffici separati', 'obiezioni: abbiamo già un consulente, siamo in Consip, non abbiamo tempo',
             'diffidenza verso i privati, gratuità, chi paga Realized', 'dati e privacy: fatture, deleghe, accesso ai portali',
             'primo contatto: centralino, chi è il referente, richiamare', 'appuntamento: durata, chi deve esserci, documenti da preparare',
             'dopo l\'incontro: tempi della relazione, follow-up, verbale', 'casi difficili: funzionario ostile, contratto appena firmato, contenzioso col venditore']
    import random
    tema = ', '.join(random.sample(TEMI, 3))
    prompt = (f'TEMI DA PRIVILEGIARE IN QUESTO BLOCCO: {tema}.\n'
              f'Prepara {n} NUOVE domande frequenti (FAQ) che un tecnico, un RUP, un ragioniere o un segretario di un Comune potrebbe fare a un consulente '
              f'Realized sull\'argomento della sezione {id_} «{tit}». Varia i Comuni (P piccolo, M medio, G grande) e i temi; evita queste domande già presenti:\n'
              + '\n'.join('- ' + v['domanda'] for v in att[:60])
              + '\n\nPer ogni domanda scrivi 4 risposte: racconto (2-3 frasi semplici, nessun riferimento di legge), operativo (cosa fa/dice il tecnico Realized), '
              'tecnico (come funziona, numeri solo se nei brani), normativo (articoli/delibere con [ID] e citazioni «» brevi, oppure [DA VERIFICARE]).\n'
              'Formato: [{"domanda": "...", "comune": "P, M" , "risposte": {"racconto": "...", "operativo": "...", "tecnico": "...", "normativo": "..."}}]\n\n'
              f'TESTO DELLA SEZIONE:\n{s["corpo"][:4000]}\n\nBRANI DELLE FONTI:\n\n{_blocchi(NV, mat)}')
    r = _llm(prompt, sistema, 7000, motore)
    testo = (r.get('testo') or '').strip()
    m = re.search(r'\[.*\]', testo, re.S)
    try: nuove = json.loads(m.group(0)) if m else []
    except Exception: nuove = []
    if not nuove: return {'errore': r.get('errore') or 'Il motore non ha restituito un elenco valido: riprova', 'grezzo': testo[:800]}
    gia = {_norm_dom(v['domanda']) for v in att}; aggiunte = []; doppie = 0
    for x in nuove:
        d = str(x.get('domanda') or '').strip()
        if not d or _norm_dom(d) in gia: doppie += 1; continue
        gia.add(_norm_dom(d))
        aggiunte.append({'domanda': d, 'comune': str(x.get('comune') or 'P, M, G'), 'stato': 'da-rivedere',
                         'origine': f'generata {datetime.date.today().isoformat()} ({"Gemini" if r.get("nota") or motore == "gemini" else "Nemotron"})',
                         'risposte': {k: str((x.get('risposte') or {}).get(k) or '') for k in LIV_K}})
    tutto_txt = ' '.join(' '.join(a['risposte'].values()) for a in aggiunte)
    ctrl = _verifica(NV, tutto_txt, mat, s)
    res = faq_salva(id_, att + aggiunte)
    return {**res, 'aggiunte': len(aggiunte), 'ricevute': len(nuove), 'doppie': doppie, 'controllo': ctrl, 'secondi': round(time.time() - t0, 1), 'nota': r.get('nota', '')}


def _norm_dom(s): return re.sub(r'[^a-z0-9]', '', s.lower())[:120]


def quiz(scrivi=True):
    """Quiz per livello dalle sole FAQ approvate (decisione 37): Junior = risposte 🟢/🔵, Senior = ⚙️/⚖."""
    righe = ['# QUIZ PER LIVELLO — dalle FAQ approvate\n', f'Generato il {datetime.date.today().isoformat()}. Si aggiorna da solo: ogni FAQ approvata entra nel quiz.\n']
    tot = 0
    for liv, chiavi in (('Junior', ('racconto', 'operativo')), ('Senior', ('tecnico', 'normativo'))):
        righe.append(f'\n## {liv}\n')
        for v in elenco()['voci']:
            f = faq(v['id'])
            for x in f.get('voci', []):
                if x.get('stato') != 'approvata': continue
                tot += 1
                righe.append(f"**{v['id']}·{x['id']}** — {x['domanda']}\n")
                righe.append('<details><summary>Risposta attesa</summary>\n\n' + '\n\n'.join(x['risposte'].get(k, '') for k in chiavi) + '\n</details>\n')
    if scrivi:
        d = os.path.join(BASE, '06_quiz'); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'quiz-per-livello.md'), 'w', encoding='utf-8').write('\n'.join(righe))
    return {'ok': True, 'domande': tot // 2 if tot else 0}
