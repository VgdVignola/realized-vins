"""VinS Realized · Second brain MePA: scarica le pagine del wiki Consip «Acquisti in rete PA» come fonti (v2.34.0, 17/12/2026).
Fonte: https://wiki.acquistinretepa.it (MediaWiki di Consip, licenza CC BY-NC-SA 4.0: solo uso interno, sempre con il link alla pagina).

Uso:  python3 wiki_acquisti_in_rete.py            giro settimanale (se l'ultimo giro completo ha meno di 6 giorni non fa nulla)
      python3 wiki_acquisti_in_rete.py --forza    giro subito
      python3 wiki_acquisti_in_rete.py stato      riassunto dell'ultimo giro
      python3 wiki_acquisti_in_rete.py prova      classifica i titoli noti senza andare in rete

Cosa fa:
1. legge l'elenco di tutte le pagine (API di MediaWiki; se l'API non risponde, la pagina Speciale:TutteLePagine)
2. per ogni pagina prende il testo (wikitesto), le categorie del wiki e la data dell'ultima modifica
3. la mette in companybrain/11_Appalti/MePA-acquisti-in-rete/<procedura>/<tecnica>/<pagina>.md
4. scrive _indice.csv, _GUIDA.md (la guida /guida-mepa della 9904) e _stato.json con tempi e ritmo
Rispetto del sito: robots.txt (se è un vero file di testo), una richiesta ogni 3 secondi, pagine invariate non riscaricate.
I dati si aggiungono: se una pagina cambia, la versione vecchia va in _versioni-precedenti/ (non si cancella nulla)."""
import os, re, sys, csv, json, time, shutil, datetime, urllib.request, urllib.parse, urllib.robotparser, html as H

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.dirname(QUI)
DEST = os.path.join(RADICE, 'companybrain', '11_Appalti', 'MePA-acquisti-in-rete')
SITO = 'https://wiki.acquistinretepa.it'
API = SITO + '/api.php'
INDEX = SITO + '/index.php'
UA = {'User-Agent': 'VinS-Realized-fonti/1.0 (lettura per uso interno, una pagina ogni 3 secondi)'}
PAUSA = 3.0
GIORNI = 6
LICENZA = 'Contenuto © Consip S.p.A., licenza CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/): solo uso interno, citare sempre la pagina.'

# Categoria = tipologia di procedura (o area), sottocategoria = tecnica. Le regole si leggono in ordine: vince la prima che trova il titolo.
CATEGORIE = [
    ('01_Registrazione-e-abilitazione', 'Registrazione e abilitazione', [
        ('01_Registrazione-e-accesso', r'registrazion|autenticaz|accesso al|spid|credenziali'),
        ('02_Abilitazioni', r'abilitazion'),
        ('03_Profili-e-ruoli', r'\bpo\b|\bpi\b|\brup\b|\brdp\b|ruol|profil|collaborator|punto ordinante|punto istruttore|delega')]),
    ('02_Affidamento-diretto', 'Affidamento diretto', [
        ('01_MePALight', r'mepa ?light'),
        ('02_Trattativa-diretta', r'trattativ[ae] dirett'),
        ('03_Confronto-di-preventivi', r'confronto (di|tra|dei|fra) (i )?preventiv'),
        ('04_Ordine-diretto-da-catalogo', r'catalog|ordine diretto|carrello|\boda\b')]),
    ('03_Procedura-negoziata-RdO-MePA', 'Procedura negoziata e RdO sul MePA', [
        ('02_RdO-semplice', r'rdo semplice'),
        ('03_RdO-evoluta', r'rdo evolut'),
        ('06_Formule-di-punteggio', r'formul|lineare|concava|proporzionalit|interdipendent|punteggio|non lineare|bilineare|quadratic'),
        ('05_Esame-offerte-e-aggiudicazione', r'esame|valutazion|aggiudicaz|autorizzazion|graduatori|sorteggi|anomal|soccorso istruttorio'),
        ('01_Avvisi-di-indagine', r'avvis|indagin'),
        ('04_Risposta-e-partecipazione', r'rispost|partecipazion|offert'),
        ('00_Panoramica', r'\brdo\b|negoziazion|mercato elettronico|\bmepa\b')]),
    ('04_Convenzioni', 'Convenzioni', [
        ('01_Adesione-e-ordinativi', r'convenzion|ordinativ|adesion')]),
    ('06_Sistema-dinamico-SDAPA', 'Sistema dinamico di acquisizione (SDAPA)', [
        ('01_Appalti-specifici-SDA', r'(appalt[io] specific).*\bsda\b|\bsda\b.*appalt[io] specific'),
        ('00_Panoramica', r'\bsda\b|sdapa|sistema dinamico')]),
    ('05_Accordi-quadro', 'Accordi quadro', [
        ('01_Appalti-specifici', r'appalt[io] specific'),
        ('00_Panoramica', r'accord[io] quadro|\baq\b')]),
    ('07_Gare-in-ASP-e-procedure-aperte', 'Gare in ASP e procedure aperte', [
        ('00_Panoramica', r'gar[ae]\b|\basp\b|procedura aperta|procedura ristretta|bando')]),
    ('08_Iniziative-dedicate', 'Iniziative dedicate', [
        ('00_Panoramica', r'iniziativ')]),
    ('09_Esecuzione-e-pagamenti', 'Esecuzione del contratto e pagamenti', [
        ('02_Ordini-NSO-e-fatture', r'\bnso\b|nodo smistamento|fattur|pagament'),
        ('01_Esecuzione-e-modifiche', r'esecuzion|modific|revision|variant|subappalt|recesso|penal|collaudo|verifica di conformit')]),
    ('10_CIG-DGUE-e-fascicoli', 'CIG, DGUE, eForm e fascicoli', [
        ('02_DGUE-e-eForm', r'dgue|edgue|documento di gara unico|e-?form'),
        ('03_Fascicoli', r'fascicol|fvoe'),
        ('01_CIG-PCP-e-preinformativa', r'\bcig\b|piattaforma contratti|\bpcp\b|anac|informativ')]),
    ('11_Codice-e-normativa', 'Codice e normativa', [
        ('00_Panoramica', r'codice|normativ|decreto|regole del sistema')]),
    ('12_Supporto', 'Supporto e problemi', [
        ('00_Panoramica', r'glossari|problem|faq|assistenz|browser|firma digitale|pagina principale|avvertenz|informazion')]),
]
# se il titolo non dice niente, decide la categoria del wiki
DA_CATEGORIA_WIKI = [('mepalight', '02_Affidamento-diretto', '01_MePALight'), ('convenzioni', '04_Convenzioni', '01_Adesione-e-ordinativi'),
                     ('sda', '06_Sistema-dinamico-SDAPA', '00_Panoramica'), ('aq', '05_Accordi-quadro', '00_Panoramica'),
                     ('altribandi', '07_Gare-in-ASP-e-procedure-aperte', '00_Panoramica'), ('mepa', '03_Procedura-negoziata-RdO-MePA', '00_Panoramica')]
ALTRO = ('99_Da-classificare', 'Da classificare', '00_Altro')
NOMI = {c: n for c, n, _ in CATEGORIE}; NOMI[ALTRO[0]] = ALTRO[1]


# pagine panoramiche che citano più tecniche nel titolo, e ordine di lettura delle regole (DGUE e fascicoli prima di «gara»)
PRIMA = [(r'^le negoziazioni|^mercato elettronico', '03_Procedura-negoziata-RdO-MePA', '00_Panoramica')]
ORDINE = ['01', '02', '03', '04', '06', '05', '10', '07', '08', '09', '11', '12']


def classifica(titolo, categorie_wiki=()):
    t = titolo.lower().replace('_', ' ')
    for rx, cat, s in PRIMA:
        if re.search(rx, t): return cat, s
    for cat, _, sotto in sorted(CATEGORIE, key=lambda c: ORDINE.index(c[0][:2])):
        for s, rx in sotto:
            if re.search(rx, t): return cat, s
    cw = {c.lower() for c in categorie_wiki}
    for k, cat, s in DA_CATEGORIA_WIKI:
        if k in cw: return cat, s
    return ALTRO[0], ALTRO[2]


def lato(titolo, categorie_wiki=()):
    cw = {c.lower() for c in categorie_wiki}; t = titolo.lower()
    if 'impresa' in cw and 'pa' not in cw: return 'Impresa'
    if 'pa' in cw and 'impresa' not in cw: return 'PA'
    if re.search(r'rispost|partecipazion|gestione offert|articoli|fornitore|operatore economico|ricezione', t): return 'Impresa'
    return 'PA e Impresa' if cw & {'pa', 'impresa'} else ''


# ---------------- wikitesto -> markdown (semplice, basta per leggere e cercare) ----------------
def _url_pagina(t):
    return INDEX + '/' + urllib.parse.quote(t.replace(' ', '_'), safe="/:(),'!")


def wiki_md(w):
    w = re.sub(r'(?s)<!--.*?-->', '', w)
    for _ in range(6):                                                    # template annidati
        w2 = re.sub(r'\{\{[^{}]*\}\}', '', w)
        if w2 == w: break
        w = w2
    w = re.sub(r'__[A-Z]+__', '', w)
    w = re.sub(r'\[\[(?:File|Immagine|Image|Categoria|Category|Media):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]', '', w, flags=re.I)
    w = re.sub(r'\[\[([^\]|#]*)(#[^\]|]*)?\|([^\]]+)\]\]', lambda m: '[%s](%s)' % (m.group(3), _url_pagina(m.group(1)) + (m.group(2) or '')) if m.group(1) else m.group(3), w)
    w = re.sub(r'\[\[([^\]|]+)\]\]', lambda m: '[%s](%s)' % (m.group(1), _url_pagina(m.group(1))), w)
    w = re.sub(r'\[(https?://[^\s\]]+) ([^\]]+)\]', r'[\2](\1)', w)
    w = re.sub(r'\[(https?://[^\s\]]+)\]', r'<\1>', w)
    w = re.sub(r"'''(.+?)'''", r'**\1**', w); w = re.sub(r"''(.+?)''", r'*\1*', w)
    w = re.sub(r'(?i)<br\s*/?>', '\n', w)
    out, in_tab, riga, nr = [], False, [], 0

    def emetti():
        nonlocal nr
        if not riga: return
        out.append('| ' + ' | '.join(riga) + ' |'); nr += 1
        if nr == 1: out.append('|' + '---|' * len(riga))
    for r in w.splitlines():
        s = r.strip()
        if s.startswith('{|'): in_tab = True; riga = []; nr = 0; out.append(''); continue
        if in_tab:
            if s.startswith('|}'):
                emetti(); in_tab = False; out.append(''); continue
            if s.startswith('|-'):
                emetti(); riga = []; continue
            if s.startswith('|+'): out.append('**' + s[2:].strip() + '**'); continue
            if s[:1] in '|!':
                for c in re.split(r'\|\||!!', s[1:]):
                    c = c.split('|', 1)[1] if '|' in c and '=' in c.split('|', 1)[0] else c
                    riga.append(c.strip().replace('\n', ' '))
            elif riga: riga[-1] += ' ' + s
            continue
        m = re.match(r'^(=+)\s*(.*?)\s*\1\s*$', s)
        if m: out.append('\n' + '#' * min(len(m.group(1)), 4) + ' ' + m.group(2)); continue
        m = re.match(r'^([*#:;]+)\s*(.*)$', s)
        if m and s[0] in '*#':
            n = len(m.group(1)); out.append('  ' * (n - 1) + ('1. ' if m.group(1)[-1] == '#' else '- ') + m.group(2)); continue
        out.append(r)
    t = '\n'.join(out)
    t = re.sub(r'(?s)<(gallery|ref|references|div class="?toc).*?(</\1>|/>)', '', t)
    t = re.sub(r'</?[a-zA-Z][^>]*>', '', t)
    t = H.unescape(t)
    return re.sub(r'\n{3,}', '\n\n', t).strip() + '\n'


def nome_file(titolo):
    s = re.sub(r'[^\w\-]+', '_', titolo, flags=re.U).strip('_')
    return (s[:110] or 'pagina') + '.md'


# ---------------- rete ----------------
class Rete:
    def __init__(self):
        self.n = 0; self.ultimo = 0.0; self.robots = None
        try:
            r = urllib.request.urlopen(urllib.request.Request(SITO + '/robots.txt', headers=UA), timeout=30)
            if 'text/plain' in (r.headers.get('Content-Type') or ''):
                rp = urllib.robotparser.RobotFileParser(); rp.parse(r.read().decode('utf-8', 'ignore').splitlines()); self.robots = rp
        except Exception:
            pass   # nessun robots.txt valido: il sito non pone limiti, il ritmo lento resta

    def get(self, url, tentativi=3):
        if self.robots and not self.robots.can_fetch(UA['User-Agent'], url):
            raise PermissionError('vietato da robots.txt: ' + url)
        for k in range(tentativi):
            attesa = self.ultimo + PAUSA - time.time()
            if attesa > 0: time.sleep(attesa)
            self.ultimo = time.time(); self.n += 1
            try:
                return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode('utf-8', 'ignore')
            except urllib.error.HTTPError as e:
                if e.code in (429, 503): time.sleep(60 * (k + 1)); continue
                raise
            except Exception:
                if k == tentativi - 1: raise
                time.sleep(20 * (k + 1))

    def api(self, **p):
        p.update(format='json', formatversion='2')
        return json.loads(self.get(API + '?' + urllib.parse.urlencode(p)))


def elenco_pagine(R):
    titoli, cont = [], {}
    try:
        while True:
            d = R.api(action='query', list='allpages', apnamespace=0, apfilterredir='nonredirects', aplimit=500, **cont)
            titoli += [p['title'] for p in d.get('query', {}).get('allpages', [])]
            if 'continue' not in d: break
            cont = {k: v for k, v in d['continue'].items() if k != 'continue'}
        return titoli, 'api'
    except Exception as e:
        print('API non disponibile (%s): uso Speciale:TutteLePagine' % e)
    url = INDEX + '?title=Speciale:TutteLePagine&hideredirects=1'
    while url:
        h = R.get(url)
        blocco = re.search(r'(?s)<ul class="mw-allpages-chunk">(.*?)</ul>', h)
        titoli += [H.unescape(t) for t in re.findall(r'<a href="[^"]+" title="([^"]+)"', blocco.group(1))] if blocco else []
        m = re.search(r'<a href="([^"]+)"[^>]*>Pagina successiva', h)
        url = SITO + H.unescape(m.group(1)) if m else None
    return titoli, 'html'


def leggi_pagine(R, titoli, modo):
    """restituisce {titolo: {testo, revid, quando, categorie}} (gruppi di 20 con l'API, una per volta altrimenti)"""
    out = {}
    if modo == 'api':
        for i in range(0, len(titoli), 20):
            d = R.api(action='query', prop='revisions|categories', rvprop='ids|timestamp|content', rvslots='main', cllimit='max', titles='|'.join(titoli[i:i + 20]))
            for p in d.get('query', {}).get('pages', []):
                rv = (p.get('revisions') or [{}])[0]
                testo = (rv.get('slots', {}).get('main', {}) or {}).get('content', rv.get('content', ''))
                out[p['title']] = {'testo': testo or '', 'revid': rv.get('revid', ''), 'quando': rv.get('timestamp', ''),
                                   'categorie': [c['title'].split(':', 1)[-1] for c in p.get('categories', [])]}
            print('  lette %d/%d pagine' % (min(i + 20, len(titoli)), len(titoli)), flush=True)
        return out
    for i, t in enumerate(titoli):
        try:
            w = R.get(INDEX + '?' + urllib.parse.urlencode({'title': t, 'action': 'raw'}))
        except Exception as e:
            print('  salto', t, e); continue
        out[t] = {'testo': w, 'revid': '', 'quando': '', 'categorie': re.findall(r'\[\[Categoria:([^\]|]+)', w)}
        if i % 10 == 9: print('  lette %d/%d pagine' % (i + 1, len(titoli)), flush=True)
    return out


# ---------------- scrittura ----------------
def testa(titolo, p, cat, sotto, oggi):
    return ('# %s\n\nFONTE: %s\nLETTA: %s\nULTIMA MODIFICA SUL WIKI: %s (revisione %s)\nPROCEDURA: %s · TECNICA: %s\nCATEGORIE DEL WIKI: %s\nLATO: %s\n%s\n\n---\n\n'
            % (titolo, _url_pagina(titolo), oggi, p.get('quando') or 'non indicata', p.get('revid') or '-', NOMI.get(cat, cat),
               sotto.split('_', 1)[-1].replace('-', ' '), ', '.join(p.get('categorie') or []) or '-', lato(titolo, p.get('categorie') or []) or '-', LICENZA))


def salva(pagine, oggi):
    vecchio = {}
    pi = os.path.join(DEST, '_indice.csv')
    if os.path.exists(pi):
        for r in csv.DictReader(open(pi, encoding='utf-8-sig')): vecchio[r['titolo']] = r
    righe, nuove, cambiate, uguali = [], 0, 0, 0
    for titolo in sorted(pagine):
        p = pagine[titolo]; cat, sotto = classifica(titolo, p['categorie'])
        rel = os.path.join(cat, sotto, nome_file(titolo)); f = os.path.join(DEST, rel)
        v = vecchio.get(titolo)
        if v and str(v.get('revid')) == str(p['revid']) and p['revid'] and os.path.exists(os.path.join(DEST, v['file'])):
            uguali += 1; rel = v['file']
        else:
            if v and os.path.exists(os.path.join(DEST, v['file'])):           # pagina cambiata (o spostata di categoria): la vecchia si conserva
                arch = os.path.join(DEST, '_versioni-precedenti', os.path.splitext(os.path.basename(v['file']))[0] + '__rev%s.md' % (v.get('revid') or v.get('letta', 'x')))
                os.makedirs(os.path.dirname(arch), exist_ok=True)
                if not os.path.exists(arch): shutil.move(os.path.join(DEST, v['file']), arch)
                cambiate += 1
            else:
                nuove += 1
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, 'w', encoding='utf-8').write(testa(titolo, p, cat, sotto, oggi) + wiki_md(p['testo']))
        righe.append({'titolo': titolo, 'url': _url_pagina(titolo), 'categoria': cat, 'sottocategoria': sotto, 'lato': lato(titolo, p['categorie']),
                      'categorie_wiki': ', '.join(p['categorie']), 'revid': p['revid'], 'modificata_wiki': p['quando'],
                      'letta': oggi if not (v and rel == v.get('file') and str(v.get('revid')) == str(p['revid'])) else v.get('letta', oggi),
                      'caratteri': len(p['testo']), 'file': rel})
    for t, v in vecchio.items():                                             # pagina sparita dal wiki: resta in elenco, segnata
        if t not in pagine: v['lato'] = v.get('lato', ''); v['categorie_wiki'] = (v.get('categorie_wiki') or '') + ' [non più sul wiki]'; righe.append(v)
    campi = ['titolo', 'url', 'categoria', 'sottocategoria', 'lato', 'categorie_wiki', 'revid', 'modificata_wiki', 'letta', 'caratteri', 'file']
    with open(pi, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, campi, extrasaction='ignore'); w.writeheader(); w.writerows(righe)
    return righe, nuove, cambiate, uguali


def guida(righe, oggi):
    """_GUIDA.md: indice per procedura e tecnica con il link alla pagina del wiki (si legge su /guida-mepa della 9904)"""
    L = ['# Guida MePA e Acquisti in rete PA', '',
         'Fonti: tutte le pagine del wiki ufficiale Consip (%s), scaricate il %s e divise per **procedura** e **tecnica**. ' % (SITO, oggi) +
         'Il testo completo di ogni pagina è nel second brain (cartella `companybrain/11_Appalti/MePA-acquisti-in-rete/`) e si cerca dal bot.', '',
         '**Attenzione per l’energia elettrica:** i Comuni devono aderire alle convenzioni Consip o della centrale regionale, oppure comprare a prezzi almeno del 2% più bassi '
         '(art. 1 c. 7 DL 95/2012, contratti nulli se no: c. 8). Il MePA serve soprattutto per i servizi intorno all’energia (analisi fatture, consulenza).', '',
         LICENZA, '']
    per = {}
    for r in righe:
        per.setdefault(r['categoria'], {}).setdefault(r['sottocategoria'], []).append(r)
    L.append('| Procedura | Tecniche | Pagine |'); L.append('|---|---|---|')
    for c in sorted(per):
        L.append('| %s | %s | %d |' % (NOMI.get(c, c), ', '.join(s.split('_', 1)[-1].replace('-', ' ') for s in sorted(per[c])), sum(len(v) for v in per[c].values())))
    for c in sorted(per):
        L += ['', '## ' + NOMI.get(c, c)]
        for s in sorted(per[c]):
            L += ['', '### ' + s.split('_', 1)[-1].replace('-', ' '), '']
            for r in sorted(per[c][s], key=lambda x: x['titolo']):
                L.append('- [%s](%s)%s%s' % (r['titolo'], r['url'], (' · ' + r['lato']) if r.get('lato') else '',
                                              ' · non più sul wiki' if 'non più sul wiki' in (r.get('categorie_wiki') or '') else ''))
    open(os.path.join(DEST, '_GUIDA.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def giro(forza=False):
    os.makedirs(DEST, exist_ok=True); ps = os.path.join(DEST, '_stato.json')
    try: st = json.load(open(ps))
    except Exception: st = {}
    if not forza and st.get('esito') == 'ok' and st.get('fine'):
        if (datetime.datetime.now() - datetime.datetime.fromisoformat(st['fine'])).days < GIORNI:
            print('Giro del wiki già fatto il %s: il prossimo tra %d giorni (usa --forza per rifarlo).' % (st['fine'][:16], GIORNI)); return 0
    t0 = time.time(); oggi = datetime.date.today().isoformat(); fasi = {}
    R = Rete()
    titoli, modo = elenco_pagine(R); fasi['elenco'] = round(time.time() - t0)
    print('Pagine trovate sul wiki: %d (lette via %s)' % (len(titoli), modo), flush=True)
    if not titoli: raise SystemExit('Nessuna pagina trovata: il sito non risponde o è cambiato.')
    t1 = time.time(); pagine = leggi_pagine(R, titoli, modo); fasi['lettura'] = round(time.time() - t1)
    t2 = time.time(); righe, nuove, cambiate, uguali = salva(pagine, oggi); guida(righe, oggi); fasi['scrittura'] = round(time.time() - t2)
    durata = round(time.time() - t0)
    st = {'esito': 'ok', 'inizio': datetime.datetime.fromtimestamp(t0).isoformat(timespec='seconds'), 'fine': datetime.datetime.now().isoformat(timespec='seconds'),
          'durata_s': durata, 'fasi_s': fasi, 'richieste': R.n, 'ritmo_s_per_richiesta': round(durata / max(R.n, 1), 1), 'modo': modo,
          'pagine': len(pagine), 'nuove': nuove, 'cambiate': cambiate, 'uguali': uguali,
          'per_categoria': {NOMI.get(c, c): sum(1 for r in righe if r['categoria'] == c) for c in sorted({r['categoria'] for r in righe})},
          'stima_prossimo_giro_min': round(R.n * PAUSA / 60 + 1)}
    json.dump(st, open(ps, 'w'), ensure_ascii=False, indent=1)
    print('Fatto in %d min %d s · %d richieste (%.1f s l\'una) · pagine %d: %d nuove, %d cambiate, %d uguali' %
          (durata // 60, durata % 60, R.n, st['ritmo_s_per_richiesta'], len(pagine), nuove, cambiate, uguali))
    for k, v in st['per_categoria'].items(): print('  %-45s %d' % (k, v))
    return 0


TITOLI_NOTI = ['Abilitazione ai Mercati Telematici', 'Avvisi di indagine', 'Collaboratore', 'Compilazione eForm', 'Concava alla Migliore Offerta Interdipendente',
               'Confronto di Preventivi', 'Documento di Gara Unico Europeo', 'Esecuzione contrattuale',
               'Evoluzione di Acquisti in rete e integrazione con la Piattaforma Contratti Pubblici', 'Fascicolo di Gara', 'Fascicolo Virtuale Operatore Economico',
               'Formule della Piattaforma', 'Gestione autorizzazioni propedeutiche all’esame delle offerte RdO MePA', 'Gestione codici NSO Fornitore',
               'Gestione codici NSO PA', 'Gestione iniziative dedicate', 'Gestione Offerte a Catalogo', 'Gestione ordini iniziative dedicate',
               "Guida all'acquisto a catalogo NSO", 'Il nuovo Codice degli Appalti',
               'Le Negoziazioni MePA: trattativa diretta, confronto di preventivi, RdO Semplice ed RdO Evoluta', 'Lineare Min-Max Interdipendente',
               'Mercato Elettronico - MePA', 'Modificare e cancellare articoli dal catalogo', 'NSO - Nodo Smistamento Ordini', 'Ordini iniziative dedicate',
               'Partecipazione agli Avvisi di indagine', 'Partecipazione multipla a una RdO', 'PO, PI, RdP e RUP - permessi, autorizzazioni e limiti',
               'Procedura di acquisto da Catalogo (ordine diretto)', 'Proporzionalità Inversa Interdipendente', 'RdO Evoluta', 'RdO Semplice',
               'Ricezione di un acquisto a catalogo', 'Risposta RdO MePA', 'Trattativa Diretta', 'Affidamento diretto MePALight',
               'Risposta Affidamento diretto MePALight', 'Registrazione e autenticazione', 'Glossario', 'Risoluzione di problemi', 'Pagina principale']


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['stato']:
        try: print(json.dumps(json.load(open(os.path.join(DEST, '_stato.json'))), ensure_ascii=False, indent=1))
        except Exception: print('Nessun giro ancora fatto.')
    elif a[:1] == ['prova']:
        for t in TITOLI_NOTI: print('%-34s %-34s %s' % (*classifica(t), t))
    else:
        sys.exit(giro('--forza' in a))
