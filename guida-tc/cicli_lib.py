"""Libreria dei cicli operativi nel companybrain (v1.159.0, 03/10/2026).

Un file .md per ciclo in <companybrain>/24_LIBRERIA_TECNICA/Cicli/, leggibile anche in Obsidian:

    ---
    titolo: IMPERMEABILIZZAZIONE CORNICIONE A FREDDO
    versione: 3
    aggiornato: 2026-10-03
    macro: Impermeabilizzazioni
    sotto: Cornicioni
    gruppo: Cornicioni            (v3.84: tipologia di intervento; i cicli con lo stesso gruppo si scelgono da un'unica scheda)
    variante: Messa in sicurezza con ferri e boiacca
    unita: ml
    stato: da verificare | verificato
    offerte_albert: 12
    ---
    # Impermeabilizzazione cornicione a freddo
    ## Fasi
    - [x] testo della fase (tipo: accesa di base)  {materiale: Bioscud BT; consumo: 2 kg/mq; resa: 30 ml/g}
    - [ ] variante (si accende se serve)
    ## Note
    testo libero

Ogni salvataggio da VinS alza la versione e conserva la precedente in Cicli/_versioni/<file>_v<N>.md.
Modulo puro: niente rete; legge REGOLE.json per sapere dov'è il companybrain.
"""
import json, os, re, shutil, time

QUI = os.path.dirname(os.path.abspath(__file__))


def cartella():
    try:
        with open(os.path.join(QUI, 'REGOLE.json'), encoding='utf-8') as fh:
            r = (json.load(fh).get('companybrain') or {}).get('radice')
    except (OSError, ValueError):
        r = ''
    r = r or os.path.abspath(os.path.join(QUI, '..', 'companybrain'))
    return os.path.join(r, '24_LIBRERIA_TECNICA', 'Cicli')


def slug(t):
    t = (t or '').lower()
    for a, b in (('à', 'a'), ('è', 'e'), ('é', 'e'), ('ì', 'i'), ('ò', 'o'), ('ù', 'u'), ('’', ''), ("'", '')):
        t = t.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:80] or 'ciclo'


def _attributi(t):
    m = re.search(r'\s*\{([^{}]*)\}\s*$', t)
    if not m:
        return t.strip(), {}
    att = {}
    for p in m.group(1).split(';'):
        if ':' in p:
            k, v = p.split(':', 1)
            att[k.strip().lower()] = v.strip()
    return t[:m.start()].strip(), att


def leggi_file(p):
    with open(p, encoding='utf-8') as fh:
        testo = fh.read()
    meta, corpo = {}, testo
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', testo, re.S)
    if m:
        for r in m.group(1).splitlines():
            if ':' in r:
                k, v = r.split(':', 1)
                meta[k.strip()] = v.strip()
        corpo = testo[m.end():]
    fasi, note, sez = [], [], ''
    for r in corpo.splitlines():
        if r.startswith('## '):
            sez = r[3:].strip().lower(); continue
        if sez.startswith('fasi'):
            mm = re.match(r'^\s*-\s*\[( |x|X)\]\s*(.+)$', r)
            if mm:
                t, att = _attributi(mm.group(2))
                fasi.append(dict(att, testo=t, tipo=mm.group(1).lower() == 'x'))
        elif sez.startswith('note'):
            note.append(r)
    return {'titolo': meta.get('titolo') or os.path.basename(p)[:-3], 'versione': int(meta.get('versione') or 1),
            'aggiornato': meta.get('aggiornato', ''), 'macro': meta.get('macro', ''), 'sotto': meta.get('sotto', ''),
            'gruppo': meta.get('gruppo', ''), 'variante': meta.get('variante', ''),
            'unita': meta.get('unita', ''), 'stato': meta.get('stato', 'da verificare'),
            'offerteAlbert': int(meta.get('offerte_albert') or 0), 'fasi': fasi, 'note': '\n'.join(note).strip(),
            'file': os.path.basename(p)}


def tutti():
    d = cartella()
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith('.md') and not f.startswith(('_', '.')):
            try:
                out.append(leggi_file(os.path.join(d, f)))
            except OSError:
                pass
    return out


def _testo(c):
    fasi = []
    for f in c.get('fasi') or []:
        att = '; '.join('%s: %s' % (k, f[k]) for k in ('materiale', 'consumo', 'resa', 'sicurezza') if str(f.get(k) or '').strip())
        fasi.append('- [%s] %s%s' % ('x' if f.get('tipo') else ' ', re.sub(r'\s+', ' ', str(f.get('testo') or '')).strip(), ('  {' + att + '}') if att else ''))
    titolo = c['titolo'].strip()
    return ('---\ntitolo: %s\nversione: %d\naggiornato: %s\nmacro: %s\nsotto: %s\n%sunita: %s\nstato: %s\nofferte_albert: %d\n---\n\n'
            '# %s\n\n## Fasi\n\n%s\n\n## Note\n\n%s\n') % (
        titolo, int(c.get('versione') or 1), c.get('aggiornato') or time.strftime('%Y-%m-%d'), c.get('macro', ''), c.get('sotto', ''),
        ''.join('%s: %s\n' % (k, c[k]) for k in ('gruppo', 'variante') if str(c.get(k) or '').strip()),
        c.get('unita', ''), c.get('stato') or 'da verificare', int(c.get('offerteAlbert') or 0),
        titolo[:1] + titolo[1:].lower(), '\n'.join(fasi) or '- [x] (nessuna fase)', (c.get('note') or '').strip())


def salva(c, titolo_prima=''):
    """salva un ciclo: alza la versione e conserva la precedente in _versioni"""
    titolo = str(c.get('titolo') or '').strip().upper()[:120]
    if not titolo:
        return {'errore': 'Serve il titolo del ciclo'}
    d = cartella()
    os.makedirs(os.path.join(d, '_versioni'), exist_ok=True)
    vecchio = next((x for x in tutti() if x['titolo'] == (titolo_prima or titolo)), None)
    if vecchio:
        p0 = os.path.join(d, vecchio['file'])
        shutil.copy2(p0, os.path.join(d, '_versioni', '%s_v%d.md' % (vecchio['file'][:-3], vecchio['versione'])))
        if vecchio['titolo'] != titolo:
            os.remove(p0)
    nuovo = dict(c, titolo=titolo, versione=(vecchio['versione'] + 1) if vecchio else 1, aggiornato=time.strftime('%Y-%m-%d'),
                 offerteAlbert=(vecchio or {}).get('offerteAlbert', c.get('offerteAlbert', 0)))
    nuovo['fasi'] = [f for f in (c.get('fasi') or []) if str(f.get('testo') or '').strip()][:60]
    with open(os.path.join(d, slug(titolo) + '.md'), 'w', encoding='utf-8') as fh:
        fh.write(_testo(nuovo))
    return {'ok': True, 'versione': nuovo['versione']}


def versioni(titolo):
    d = os.path.join(cartella(), '_versioni')
    base = slug(titolo)
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(os.listdir(d)):
        m = re.match(re.escape(base) + r'_v(\d+)\.md$', f)
        if m:
            x = leggi_file(os.path.join(d, f))
            out.append({'versione': int(m.group(1)), 'aggiornato': x['aggiornato'], 'fasi': x['fasi'], 'note': x['note']})
    return sorted(out, key=lambda x: -x['versione'])


def migra(cicli_vins):
    """prima volta: un .md per ogni ciclo di VinS (offerte Albert + catalogo + aggiunti), senza sovrascrivere"""
    d = cartella()
    os.makedirs(d, exist_ok=True)
    fatti = 0
    for c in cicli_vins:
        p = os.path.join(d, slug(c['titolo']) + '.md')
        if os.path.exists(p):
            continue
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write(_testo({'titolo': c['titolo'], 'versione': 1, 'macro': c.get('macro', ''), 'sotto': c.get('sotto', ''),
                             'unita': c.get('unita', ''), 'stato': 'verificato' if (c.get('offerte') or 0) >= 3 else 'da verificare',
                             'offerteAlbert': c.get('offerte') or 0,
                             'fasi': [{'testo': f.get('testo', ''), 'tipo': bool(f.get('tipo'))} for f in c.get('fasi') or []],
                             'note': 'Migrato da VinS il %s (fonte: %s).' % (time.strftime('%d/%m/%Y'),
                                     '%d offerte Albert' % c['offerte'] if c.get('offerte') else 'catalogo delle lavorazioni / ciclo aggiunto')}))
        fatti += 1
    return fatti
