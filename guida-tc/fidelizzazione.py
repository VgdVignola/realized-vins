"""Fidelizzazione — v1.111.0. Comunicazioni ricorrenti ai clienti con la spunta «fidelizzato».

Le occasioni (1-2 al mese, niente compleanni e onomastici) e i testi stanno in
Hermes/Realized S.r.l./Tools/comunicazioni-clienti/fidelizzazione/CALENDARIO-FIDELIZZAZIONE-AMMINISTRATORI.md e -PRIVATI.md (due rami),
che Vincenzo modifica e fa approvare. Qui: lettura del file, date della prossima uscita,
bozze per cliente e biglietti SVG di bozza. Nulla si invia da qui: le bozze vanno in
«Da inviare» e partono con l'ok di Vincenzo.
"""
import os, re, datetime, html, subprocess, tempfile, shutil

CARTELLA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'comunicazioni-clienti', 'fidelizzazione'))
# v1.126.0: due rami con calendari separati (amministratori: tecnico; privati: manutenzione)
RAMI = {'amministratori': 'Amministratori', 'privati': 'Privati'}
CALENDARI = {'amministratori': os.path.join(CARTELLA, 'CALENDARIO-FIDELIZZAZIONE-AMMINISTRATORI.md'),
             'privati': os.path.join(CARTELLA, 'CALENDARIO-FIDELIZZAZIONE-PRIVATI.md')}
CALENDARIO = CALENDARI['amministratori']
BIGLIETTI = os.path.join(CARTELLA, 'biglietti')
SCONTI = os.path.join(CARTELLA, 'SCONTI-DEL-MESE.md')   # v1.130.0: uno sconto del 10% al mese per ramo
def _perc_sconto():
    try:
        import json as _j
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'REGOLE.json'), encoding='utf-8') as _f:
            return int(_j.load(_f).get('sconto_mese_percentuale', 10))
    except Exception:
        return 10
PERC_SCONTO = _perc_sconto()   # v2: da REGOLE.json
MESI_IT = ('gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre')
GIORNI_PRIMA = 3          # le bozze automatiche si preparano 3 giorni prima dell'invio
STATI = ('da approvare', 'approvato', 'sospeso')


def leggi_calendario(percorso=CALENDARIO):
    """-> (versione, [occasioni]); ogni occasione: id, titolo, invio (MM-GG), servizio, biglietto, stato, wa, mail, oggetto"""
    try:
        with open(percorso, encoding='utf-8') as f:
            t = f.read()
    except OSError:
        return '', []
    ver = (re.search(r'^versione:\s*(.+)$', t, re.M) or [None, ''])[1].strip()
    corpo = t.split('\n---', 1)[1] if t.startswith('---') else t   # solo il front matter iniziale
    out = []
    for blocco in re.split(r'^## ', corpo, flags=re.M)[1:]:
        titolo, _, resto = blocco.partition('\n')
        campi = dict((k.strip().lower(), v.strip()) for k, v in re.findall(r'^- ([^:\n]+):\s*(.*)$', resto.split('###')[0], re.M))
        wa = re.search(r'^### WhatsApp\s*\n(.*?)(?=^### |\Z)', resto, re.M | re.S)
        ml = re.search(r'^### Mail\s*\n(.*?)(?=^### |^## |\Z)', resto, re.M | re.S)
        mail = (ml.group(1).strip() if ml else '')
        ogg = re.match(r'oggetto:\s*(.+)\n', mail)
        if ogg:
            mail = mail[ogg.end():].strip()
        inv = campi.get('invio', '')
        if not (re.fullmatch(r'\d{2}-\d{2}', inv) or re.fullmatch(r'pasqua[+-]\d{1,2}', inv)) or not campi.get('id'):
            continue
        stato = campi.get('stato', 'da approvare').lower()
        out.append({'id': campi['id'], 'titolo': titolo.strip(), 'invio': inv, 'servizio': campi.get('servizio', ''),
                    'biglietto': campi.get('biglietto', ''), 'stato': stato if stato in STATI else 'da approvare',
                    'wa': wa.group(1).strip() if wa else '', 'mail': mail, 'oggetto': ogg.group(1).strip() if ogg else titolo.strip(),
                    'tema': campi.get('tema', ''), 'immagine': campi.get('immagine', ''),
                    'slogan': campi.get('slogan', ''), 'occhiello': campi.get('occhiello', ''),
                    'sottotitolo': campi.get('sottotitolo', ''), 'inquadratura': campi.get('inquadratura', ''),
                    'evidenza': campi.get('evidenza', '')})
    return ver, out


def leggi_sconti(percorso=SCONTI):
    """-> (versione, {mese 1-12: {'amministratori': categoria, 'privati': categoria, 'stato': ...}})"""
    try:
        with open(percorso, encoding='utf-8') as f:
            t = f.read()
    except OSError:
        return '', {}
    ver = (re.search(r'^versione:\s*(.+)$', t, re.M) or [None, ''])[1].strip()
    corpo = t.split('\n---', 1)[1] if t.startswith('---') else t
    out = {}
    for blocco in re.split(r'^## ', corpo, flags=re.M)[1:]:
        campi = dict((k.strip().lower(), v.strip()) for k, v in re.findall(r'^- ([^:\n]+):\s*(.*)$', blocco, re.M))
        try:
            m = int(campi.get('mese', ''))
        except ValueError:
            continue
        if 1 <= m <= 12:
            stato = campi.get('stato', 'da approvare').lower()
            out[m] = {'amministratori': campi.get('amministratori', ''), 'privati': campi.get('privati', ''),
                      'breve-amministratori': campi.get('breve-amministratori', ''), 'breve-privati': campi.get('breve-privati', ''),
                      'stato': stato if stato in STATI else 'da approvare'}
    return ver, out


def sconto_del_mese(sconti, ramo, anno, mese):
    """lo sconto di quel mese per quel ramo, con codice, scadenza (ultimo giorno del mese) e frase per le bozze"""
    s = sconti.get(mese) or {}
    cat = s.get(ramo, '')
    if not cat:
        return None
    fine = (datetime.date(anno + mese // 12, mese % 12 + 1, 1) - datetime.timedelta(days=1))
    nome_mese = MESI_IT[mese - 1]
    frase = ('Solo per %s: sconto del %d%% su %s, per i preventivi accettati entro il %s. '
             'Non cumulabile con altre promozioni.' % (nome_mese, PERC_SCONTO, cat, fine.strftime('%d/%m/%Y')))
    if ramo == 'amministratori':
        frase = frase[:-1] + '; vale per gli interventi ordinari, senza delibera assembleare.'
    return {'mese': '%04d-%02d' % (anno, mese), 'ramo': ramo, 'categoria': cat, 'percentuale': PERC_SCONTO,
            'scadenza': fine.isoformat(), 'stato': s.get('stato', 'da approvare'),
            'codice': 'SC-%02d%02d-%s' % (anno % 100, mese, 'AMM' if ramo == 'amministratori' else 'PRI'), 'frase': frase,
            'breve': s.get('breve-' + ramo, '')}


def salva_sconto(mese, ramo, categoria, stato, percorso=SCONTI, breve=None):
    """v1.131.0 — editor: riscrive categoria del ramo e stato (comune ai due rami) nella sezione di quel mese"""
    if ramo not in RAMI:
        return {'errore': 'Ramo sconosciuto'}
    if not (isinstance(mese, int) and 1 <= mese <= 12):
        return {'errore': 'Mese non valido'}
    if stato not in STATI:
        return {'errore': 'Stato non valido'}
    categoria = ' '.join((categoria or '').split())
    with open(percorso, encoding='utf-8') as f:
        t = f.read()
    blocchi = list(re.finditer(r'^## .*?(?=^## |^---\s*$|\Z)', t, re.M | re.S))
    b = next((x for x in blocchi if re.search(r'^- mese:\s*%d\s*$' % mese, x.group(0), re.M)), None)
    if b:
        sez = b.group(0)
        for k, v in ((ramo, categoria), ('stato', stato)) + ((('breve-' + ramo, ' '.join(breve.split())),) if breve is not None else ()):
            if re.search(r'^- %s:.*$' % k, sez, re.M):
                sez = re.sub(r'^- %s:.*$' % k, lambda _: '- %s: %s' % (k, v), sez, count=1, flags=re.M)
            else:
                sez = sez.rstrip('\n') + '\n- %s: %s\n' % (k, v)
        t = t[:b.start()] + sez + t[b.end():]
    else:
        altro = [r for r in RAMI if r != ramo][0]
        t = t.rstrip() + '\n\n## %s\n- mese: %d\n- %s: %s\n- %s: \n- stato: %s\n' % (
            MESI_IT[mese - 1].capitalize(), mese, ramo, categoria, altro, stato)
    with open(percorso + '.tmp', 'w', encoding='utf-8') as f:
        f.write(t)
    os.replace(percorso + '.tmp', percorso)
    return {'ok': True}


def con_sconto(testo, sconto, wa=False):
    """aggiunge la frase dello sconto (solo se approvato) prima della firma; su WhatsApp l'argomento in *grassetto* (v1.180.0)"""
    if not testo or not sconto or sconto['stato'] != 'approvato':
        return testo
    frase = sconto['frase'].replace(sconto['categoria'], '*%s*' % sconto['categoria'], 1) if wa else sconto['frase']
    if '{firma}' in testo:
        return testo.replace('{firma}', frase + '\n{firma}', 1)
    return testo.rstrip() + '\n' + frase


def grassetto_wa(testo, occ):
    """v1.180.0 — nel messaggio WhatsApp l'argomento (servizio ricordato) in *grassetto*, se non spento dal pannello"""
    if not testo or occ.get('evidenza') == 'nessuna' or re.search(r'\*[^*\n]+\*', testo):
        return testo
    for arg in sorted([x.strip() for x in re.split(r'[,;]| e ', occ.get('servizio') or '') if len(x.strip()) > 5], key=len, reverse=True):
        k = testo.lower().find(arg.lower())
        if k >= 0:
            return testo[:k] + '*' + testo[k:k + len(arg)] + '*' + testo[k + len(arg):]
    return testo


def leggi_tutti():
    """-> ({ramo: versione}, [occasioni di tutti i rami, ognuna con «ramo»])"""
    versioni, tutte = {}, []
    for ramo, percorso in CALENDARI.items():
        ver, occ = leggi_calendario(percorso)
        versioni[ramo] = ver
        for o in occ:
            o['ramo'] = ramo
        tutte += occ
    return versioni, tutte


def ramo_di(c):
    """scelta a mano nella scheda (fidelizzazione.ramo), altrimenti dal ruolo: i privati al ramo privati,
    tutti gli altri (amministratori, condomini, aziende, tecnici…) al ramo tecnico degli amministratori"""
    r = (c.get('fidelizzazione') or {}).get('ramo')
    if r in RAMI:
        return r
    tipo = (c.get('tipoSoggetto') or c.get('ruolo') or '').lower()
    return 'privati' if tipo == 'privato' else 'amministratori'


def pasqua(anno):
    """domenica di Pasqua (calendario gregoriano, algoritmo di Meeus/Jones/Butcher)"""
    a, b, c = anno % 19, anno // 100, anno % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mese = (h + l - 7 * m + 114) // 31
    giorno = (h + l - 7 * m + 114) % 31 + 1
    return datetime.date(anno, mese, giorno)


def data_invio(occ, anno):
    """invio: «MM-GG» fisso, oppure «pasqua-4» / «pasqua+1» per le feste mobili (Carnevale, Pasqua, Pasquetta)"""
    inv = occ['invio']
    if inv.startswith('pasqua'):
        return pasqua(anno) + datetime.timedelta(days=int(inv[6:]))
    m, g = map(int, inv.split('-'))
    try:
        return datetime.date(anno, m, g)
    except ValueError:
        return None


def prossima_data(occ, oggi=None):
    """la prossima data d'invio (oggi compreso)"""
    oggi = oggi or datetime.date.today()
    for anno in (oggi.year, oggi.year + 1):
        d = data_invio(occ, anno)
        if d and d >= oggi:
            return d
    return None


def fidelizzati(clienti):
    """solo i clienti con la spunta; il canale lo sceglie Vincenzo nella scheda"""
    out = []
    for c in clienti:
        f = c.get('fidelizzazione') or {}
        if not f.get('attiva') or (c.get('nienteInformative') or {}).get('attivo'):
            continue                     # v1.169.0: chi ha detto no alle informative non riceve nulla
        canale = f.get('canale') or ('whatsapp' if c.get('telefono') else 'email')
        rec = f.get('recapiti') or {}
        # v3.15.3 — liste: canali con consenso e non in pausa, ciascuno col recapito scelto (Telegram: a mano)
        liste = [k for k in ('whatsapp', 'email', 'telegram') if (f.get('canali') or {}).get(k)
                 and (f.get('consensi') or {}).get(k) and not (f.get('pausa') or {}).get(k)]
        out.append({'id': c['id'], 'nome': c.get('nome', ''), 'telefono': rec.get('whatsapp') or c.get('telefono', ''),
                    'email': rec.get('email') or c.get('email', ''), 'telegram': rec.get('telegram', ''), 'liste': liste,
                    'canale': canale, 'ruolo': c.get('ruolo', ''), 'ramo': ramo_di(c)})
    return out


def componi(testo, nome, firma):
    return (testo or '').replace('{nome}', nome or '').replace('{firma}', firma or '').strip()


def bozze_occasione(occ, clienti_fid, firma, data_invio, esistenti, sconto=None):
    """una bozza per cliente e canale; salta quelle gia' preparate per la stessa occasione e anno.
    sconto: quello del mese d'invio per il ramo (entra nel testo solo se approvato)"""
    anno, nuove, saltati = data_invio.year, [], []
    for c in clienti_fid:
        if occ.get('ramo') and c.get('ramo') and c['ramo'] != occ['ramo']:
            continue                     # ogni ramo riceve solo le occasioni del suo calendario
        canali = c.get('liste') or (['whatsapp', 'email'] if c['canale'] == 'entrambi' else [c['canale']])
        for k in canali:
            if k == 'telegram':          # nessun invio automatico su Telegram: lo segnalo
                saltati.append('%s: Telegram %s da inviare a mano' % (c['nome'], c.get('telegram') or ''))
                continue
            dest = c['telefono'] if k == 'whatsapp' else c['email']
            if not dest:
                saltati.append('%s: manca %s' % (c['nome'], 'il telefono' if k == 'whatsapp' else 'la mail'))
                continue
            bid = 'fid|%s|%d|%s|%s' % (occ['id'], anno, c['id'], k)
            if bid in esistenti:
                continue
            nuove.append({'id': bid, 'tipo': 'fidelizzazione', 'occasione': occ['id'],
                          'nomeMomento': '%s · %s%s' % (occ['titolo'], data_invio.strftime('%d/%m'),
                                                       '' if occ['stato'] == 'approvato' else ' · testo da approvare'),
                          'canale': k, 'clienteId': c['id'], 'cliente': c['nome'], 'destinatario': dest,
                          'oggetto': occ['oggetto'] if k == 'email' else '',
                          'testo': componi(con_sconto(grassetto_wa(occ['wa'], occ) if k == 'whatsapp' else occ['mail'], sconto, k == 'whatsapp'), c['nome'], firma)
                                   + '\n\nSe non desidera ricevere queste informazioni, risponda NO.',   # v1.169.0
                          'dovutoIl': data_invio.isoformat() + 'T09:30', 'stato': 'da_approvare',
                          'biglietto': occ.get('biglietto', ''), 'ramo': occ.get('ramo', '')})
    return nuove, saltati


# ---- biglietti (v1.127.0): layout base in due parti, sul modello del «Design System »
# ┌──────────────── 1080 ────────────────┐
# │ PARTE ALTA 1080×1380 (v1.128.0):      │  sfondo del tema (scuro = blu, chiaro = bianco),
# │ logo·foto·occhiello·slogan·sottotitolo│  si personalizza per occasione (immagine + testi)
# ├───────────────────┬───────────────────┤
# │ SEDE Santa Lucia  │ riferimento TC    │  PARTE BASSA fissa 1080×300, uguale in tutti i biglietti
# └───────────────────┴───────────────────┘
# Asset in biglietti/asset/: logo.png, ritratto-vignola.png, foto/<id>.jpg (per i privati «p-<id>» usa la foto dell'id senza «p-»).
import base64
ASSET = os.path.join(BIGLIETTI, 'asset')
W, QUADRO, FASCIA = 1080, 1380, 300      # v1.128.0: parte alta più alta (1080×1380) per il sottotitolo
TEMI = {  # colori dal Design System: blu #001F52, giallo #F5E84B
    'scuro': {'fondo': '#001F52', 'testo': '#FFFFFF', 'occhiello': '#F5E84B', 'accento': '#F5E84B', 'cerchio': '#F5E84B',
              'cornice': '#F5E84B', 'fascia': '#0A2D6B', 'fascia_testo': '#DDE5F3', 'scheda': '#FFFFFF', 'scheda_testo': '#001F52'},
    'chiaro': {'fondo': '#FFFFFF', 'testo': '#001F52', 'occhiello': '#1D3F8F', 'accento': '#F5E84B', 'cerchio': '#F5E84B',
               'cornice': '#E3E8F0', 'fascia': '#F2F4F8', 'fascia_testo': '#3B4A66', 'scheda': '#001F52', 'scheda_testo': '#FFFFFF'},
}
# tema predefinito per occasione (dal PDF: le pagine gialle diventano chiare); si cambia con «- tema:» nel calendario
TEMA_DEFAULT = {'piogge': 'chiaro', 'carnevale': 'chiaro', 'san-valentino': 'chiaro', 'san-francesco-paola': 'chiaro', 'pasqua': 'chiaro',
                'pasquetta': 'chiaro', 'liberazione': 'chiaro', 'festa-lavoro': 'chiaro', 'estate': 'chiaro', 'repubblica': 'chiaro',
                'ferragosto': 'chiaro', 'ripartenza': 'chiaro', 'san-francesco': 'chiaro', 'vacanze': 'chiaro'}
SEDE = ['in collaborazione con Realized S.r.l.', 'Via Santa Lucia, 93-95', '80132 Napoli', 'realized-service.com']
TC = {'nome': 'Vincenzo Arch. Vignola', 'ruolo': 'TECNICO COMMERCIALE · NAPOLI 1',
      'telefono': '[cellulare]', 'email': 'vgdvignola@gmail.com'}
FONT = "'Avenir Next', 'Avenir', 'Helvetica Neue', Arial, sans-serif"


# ---- v1.179.0 — testo evidenziato nel sottotitolo (decisione di Vincenzo 05/10/2026)
#   **testo**            = evidenza: grassetto + colore di evidenza del tema (giallo sullo scuro, blu sul chiaro)
#   [[testo|colore]]     = solo colore;  [[testo|colore|b]] = colore + grassetto;  [[testo||b]] = solo grassetto
COLORI_EV = {'giallo': '#F5E84B', 'blu': '#1D3F8F', 'azzurro': '#5FA8E8', 'verde': '#2BB673', 'rosso': '#E5533D', 'bianco': '#FFFFFF', 'notte': '#001F52'}
_MARCA = re.compile(r'\*\*(.+?)\*\*|\[\[(.+?)\|(\w*)(?:\|(b))?\]\]')


def evidenza_di(tema):
    return '#F5E84B' if tema == 'scuro' else '#1D3F8F'


def senza_marcatori(t):
    """il testo pulito (per mail, WhatsApp e conteggi)"""
    return _MARCA.sub(lambda m: m.group(1) or m.group(2), t or '')


def pezzi(t, tema='scuro'):
    """[(testo, grassetto, colore o None)]"""
    out, i = [], 0
    for m in _MARCA.finditer(t or ''):
        if m.start() > i:
            out.append((t[i:m.start()], False, None))
        if m.group(1):
            out.append((m.group(1), True, evidenza_di(tema)))
        else:
            c = m.group(3)
            out.append((m.group(2), bool(m.group(4)), COLORI_EV.get(c, c if re.match(r'^#[0-9a-fA-F]{6}$', '#' + (c or '')) else None) if c else None))
        i = m.end()
    if i < len(t or ''):
        out.append((t[i:], False, None))
    return out


def righe_ricche(t, n, tema='scuro'):
    """a capo per caratteri come _righe, conservando grassetto e colore: [[(parola, grassetto, colore)]]"""
    parole, spazio = [], False
    for testo, b, c in pezzi(t, tema):
        for w in re.findall(r'\s+|\S+', testo):
            if w.isspace():
                spazio = True
            else:
                parole.append((w, b, c, spazio)); spazio = False
    righe, r, lung = [], [], 0
    for w, b, c, sp in parole:
        if r and sp and lung + 1 + len(w) > n:
            righe.append(r); r, lung = [], 0
        pre = ' ' if (r and sp) else ''
        r.append((pre + w, b, c)); lung += len(pre) + len(w)
    return righe + ([r] if r else [])


def tspan(riga):
    e = html.escape
    return ''.join('<tspan%s%s>%s</tspan>' % (' font-weight="800"' if b else '', (' fill="%s"' % c) if c else '', e(w)) for w, b, c in riga)


def con_evidenza(occ):
    """regola per tutti i biglietti: l'argomento (servizio ricordato) in evidenza, se il sottotitolo non ha già marcatori"""
    s = sottotitolo_di(occ)
    if _MARCA.search(s or '') or occ.get('evidenza') == 'nessuna':     # v1.180.0: si spegne dal pannello
        return s
    for arg in sorted([x.strip() for x in re.split(r'[,;]| e ', occ.get('servizio') or '') if len(x.strip()) > 5], key=len, reverse=True):
        k = s.lower().find(arg.lower())
        if k >= 0:
            return s[:k] + '**' + s[k:k + len(arg)] + '**' + s[k + len(arg):]
    return s


def _righe(t, n=26):
    parole, righe, r = t.split(), [], ''
    for p in parole:
        if len(r) + len(p) + 1 > n:
            righe.append(r); r = p
        else:
            r = (r + ' ' + p).strip()
    return righe + ([r] if r else [])


def _dati_immagine(percorso):
    if not percorso or not os.path.isfile(percorso):
        return ''
    tipo = 'image/png' if percorso.lower().endswith('.png') else 'image/jpeg'
    with open(percorso, 'rb') as f:
        return 'data:%s;base64,%s' % (tipo, base64.b64encode(f.read()).decode())


def _base_id(oid):
    return oid[2:] if oid.startswith('p-') else oid


def foto_di(occ):
    nome = occ.get('immagine') or ''
    if nome == 'nessuna':
        return ''
    for cand in ([os.path.join(ASSET, 'foto', nome)] if nome else []) + \
            [os.path.join(ASSET, 'foto', x + '.jpg') for x in (occ['id'], _base_id(occ['id']), 'ferragosto' if _base_id(occ['id']) == 'vacanze' else '')]:
        if cand and os.path.isfile(cand):
            return cand
    return ''


def tema_di(occ):
    t = (occ.get('tema') or '').lower()
    return t if t in TEMI else TEMA_DEFAULT.get(_base_id(occ['id']), 'scuro')


SALUTI = re.compile(r'^(gentile|buongiorno|un cordiale saluto|cordiali saluti|tanti auguri|buone vacanze|buon |resto a disposizione|un caro saluto|p\.s\.|\{firma\})', re.I)


def sottotitolo_di(occ, max_car=300):
    """il campo «sottotitolo» del calendario; se manca, il corpo della mail senza saluti, firma e P.S., accorciato a frase intera"""
    if occ.get('sottotitolo'):
        return occ['sottotitolo']
    righe = [r.strip() for r in (occ.get('mail') or '').split('\n') if r.strip() and not SALUTI.match(r.strip())
             and not re.fullmatch(r'[-—–\s]+', r) and not (len(r.strip()) < 30 and r.strip().endswith(','))]
    testo = ' '.join(righe).replace('{nome}', '').strip()
    testo = testo[:1].upper() + testo[1:]
    if len(testo) <= max_car:
        return testo
    taglio = testo[:max_car]
    fine = max(taglio.rfind('. '), taglio.rfind('? '), taglio.rfind('! '))
    return taglio[:fine + 1] if fine > 80 else taglio.rsplit(' ', 1)[0] + '…'


def svg_biglietto(occ, firma_breve=''):
    """biglietto 1080×1680: parte alta 1080×1380 (personalizzata: foto, occhiello, slogan, sottotitolo) + fascia in basso (sede | TC), sempre uguale"""
    e = html.escape
    t = TEMI[tema_di(occ)]
    slogan = _righe(occ.get('slogan') or occ.get('oggetto') or occ['titolo'], 24)[:3]
    occhiello = (occ.get('occhiello') or occ['titolo']).upper()
    foto, logo, ritr = _dati_immagine(foto_di(occ)), _dati_immagine(os.path.join(ASSET, 'logo.png')), _dati_immagine(os.path.join(ASSET, 'ritratto-vignola.png'))
    fs = 66 if len(slogan) < 3 else 56
    y0 = 900
    parti = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, QUADRO + FASCIA, W, QUADRO + FASCIA),
        '<defs><clipPath id="cf"><rect x="60" y="200" width="960" height="560" rx="26"/></clipPath>'
        '<clipPath id="cr"><circle cx="%d" cy="%d" r="80"/></clipPath>'
        '<clipPath id="cq"><rect width="%d" height="%d"/></clipPath></defs>' % (W // 2 + 130, QUADRO + FASCIA // 2 + 4, W, QUADRO),
        # PARTE ALTA
        '<g clip-path="url(#cq)"><rect width="%d" height="%d" fill="%s"/>' % (W, QUADRO, t['fondo']),
        '<circle cx="1010" cy="40" r="210" fill="%s" opacity="%s"/></g>' % (t['cerchio'], '1' if tema_di(occ) == 'chiaro' else '.95'),
        ('<text x="940" y="150" text-anchor="middle" font-family="%s" font-weight="900" font-size="56" fill="#001F52">%s</text>'
         % (FONT, e(occ['badge']))) if occ.get('badge') else '',
        '<image x="60" y="56" width="400" height="103" href="%s" xlink:href="%s"/>' % (logo, logo) if logo else '',
        ('<image x="60" y="200" width="960" height="560" preserveAspectRatio="xMid%s slice" clip-path="url(#cf)" href="%s" xlink:href="%s"/>'
         % ({'alto': 'YMin', 'basso': 'YMax'}.get(occ.get('inquadratura'), 'YMid'), foto, foto))
        if foto else '<rect x="60" y="200" width="960" height="560" rx="26" fill="%s"/>' % t['fascia'],
        '<rect x="60" y="200" width="960" height="560" rx="26" fill="none" stroke="%s" stroke-width="3"/>' % t['cornice'],
        '<text x="60" y="%d" font-family="%s" font-weight="700" font-size="26" letter-spacing="5" fill="%s">%s</text>' % (y0 - 60, FONT, t['occhiello'], e(occhiello)),
    ]
    for i, r in enumerate(slogan):
        parti.append('<text x="60" y="%d" font-family="%s" font-weight="900" font-size="%d" fill="%s">%s</text>' % (y0 + 10 + i * (fs + 8), FONT, fs, t['testo'], e(r)))
    yb_bar = y0 + 10 + len(slogan) * (fs + 8) - 18
    parti.append('<rect x="60" y="%d" width="170" height="10" fill="%s"/>' % (yb_bar, t['accento']))
    # sottotitolo: la descrizione del bigliettino, sotto la barretta
    sott = righe_ricche(con_evidenza(occ), 56, tema_di(occ))
    spazio = (QUADRO - 50 - (yb_bar + 62)) // 42 + 1
    if len(sott) > spazio:
        sott = sott[:spazio]; w, b, c = sott[-1][-1]; sott[-1][-1] = (w.rstrip('.,;:') + '…', b, c)
    for i, r in enumerate(sott):
        parti.append('<text x="60" y="%d" font-family="%s" font-size="30" fill="%s" opacity=".95">%s</text>' % (yb_bar + 62 + i * 42, FONT, t['testo'], tspan(r)))
    # PARTE BASSA: fascia divisa a metà (sede | riferimento TC), identica in tutti i biglietti
    yb = QUADRO
    parti += [
        '<rect x="0" y="%d" width="%d" height="%d" fill="%s"/>' % (yb, W, FASCIA, t['fascia']),
        '<rect x="0" y="%d" width="%d" height="8" fill="#F5E84B"/>' % (yb, W),
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2" opacity=".35"/>' % (W // 2, yb + 44, W // 2, yb + FASCIA - 36, t['fascia_testo']),
        '<text x="60" y="%d" font-family="%s" font-weight="700" font-size="20" letter-spacing="4" fill="%s">LA SEDE</text>' % (yb + 78, FONT, t['occhiello'] if tema_di(occ) == 'scuro' else '#1D3F8F'),
    ]
    for i, r in enumerate(SEDE):
        parti.append('<text x="60" y="%d" font-family="%s" font-weight="%s" font-size="%d" fill="%s"%s>%s</text>' % (
            yb + 126 + i * 40, FONT, '700' if i == 0 else '400', 28 if i == 0 else 26, t['fascia_testo'],
            ' text-decoration="underline"' if i == 3 else '', e(r)))
    xc, yc = W // 2 + 130, yb + FASCIA // 2 + 4
    nome = '#FFFFFF' if tema_di(occ) == 'scuro' else '#001F52'
    tx = xc + 104
    parti += [
        '<circle cx="%d" cy="%d" r="84" fill="#F5E84B"/>' % (xc, yc),
        ('<image x="%d" y="%d" width="160" height="160" clip-path="url(#cr)" href="%s" xlink:href="%s"/>' % (xc - 80, yc - 80, ritr, ritr)) if ritr else '',
        '<text x="%d" y="%d" font-family="%s" font-weight="900" font-size="29" fill="%s">Vincenzo Arch.</text>' % (tx, yb + 92, FONT, nome),
        '<text x="%d" y="%d" font-family="%s" font-weight="900" font-size="29" fill="%s">Vignola</text>' % (tx, yb + 126, FONT, nome),
        '<text x="%d" y="%d" font-family="%s" font-weight="700" font-size="16" letter-spacing="2" fill="%s">TECNICO COMMERCIALE</text>' % (tx, yb + 160, FONT, t['occhiello'] if tema_di(occ) == 'scuro' else '#1D3F8F'),
        '<text x="%d" y="%d" font-family="%s" font-weight="700" font-size="16" letter-spacing="2" fill="%s">NAPOLI 1</text>' % (tx, yb + 182, FONT, t['occhiello'] if tema_di(occ) == 'scuro' else '#1D3F8F'),
        '<text x="%d" y="%d" font-family="%s" font-size="21" fill="%s">%s</text>' % (tx, yb + 222, FONT, t['fascia_testo'], e(TC['telefono'])),
        '<text x="%d" y="%d" font-family="%s" font-size="17" fill="%s">%s</text>' % (tx, yb + 250, FONT, t['fascia_testo'], e(TC['email'])),
        '</svg>']
    return ''.join(x for x in parti if x)


# ---- locandina dello sconto del mese (v1.132.0): stesso layout dei biglietti, un file per mese e ramo
def foto_sconto(x, occasioni=()):
    """foto: «sconto-MM.jpg» o «offerta-<mese>.jpg» se ci sono, altrimenti quella della prima occasione del mese per quel ramo"""
    mese = int(x['mese'][5:7])
    # v1.180.0 — foto per argomento: «arg-<parole>.jpg» in libreria (es. arg-grondaie-pluviali.jpg) se una parola è nella categoria
    cat = (x.get('categoria') or '').lower()
    try:
        for nome in sorted(os.listdir(os.path.join(ASSET, 'foto'))):
            if nome.startswith('arg-') and nome.lower().endswith(('.jpg', '.jpeg', '.png')) \
                    and any(len(p) > 3 and p in cat for p in re.split(r'[-_.]', nome[4:].lower())):
                return nome
    except OSError:
        pass
    for nome in ('sconto-%02d.jpg' % mese, 'offerta-%s.jpg' % MESI_IT[mese - 1]):
        if os.path.isfile(os.path.join(ASSET, 'foto', nome)) and (nome.startswith('sconto') or mese == 10):
            return nome
    pref = 'p-' if x['ramo'] == 'privati' else ''
    del_mese = [o for o in sorted(occasioni, key=lambda o: o.get('invio') or '') if (o.get('invio') or '')[:2] == '%02d' % mese]
    # prima le occasioni del ramo, poi quelle dell'altro ramo dello stesso mese
    for o in [o for o in del_mese if o['id'].startswith('p-') == bool(pref)] + del_mese:
        f = foto_di(o)
        if f:
            return os.path.basename(f)
    # mesi senza occasioni: la foto di un cantiere generico
    return 'offerta-ottobre.jpg' if os.path.isfile(os.path.join(ASSET, 'foto', 'offerta-ottobre.jpg')) else ''


def occ_sconto(x, occasioni=()):
    mese = int(x['mese'][5:7])
    nome_mese = MESI_IT[mese - 1]
    return {'id': 'sconto-%s-%s' % (x['mese'], 'amm' if x['ramo'] == 'amministratori' else 'pri'),
            'titolo': titolo_sconto(x),
            'tema': 'scuro' if mese in (10, 11, 12, 1, 2) else 'chiaro',
            'immagine': foto_sconto(x, occasioni) or 'nessuna',
            'occhiello': 'Sconto del mese',                                    # v1.179.0: solo «sconto del mese», niente codici
            'slogan': titolo_sconto(x),
            'badge': '−%d%%' % x['percentuale'],                                   # v1.180.0: nel cerchio giallo
            'sottotitolo': sottotitolo_sconto(x, 'scuro' if mese in (10, 11, 12, 1, 2) else 'chiaro')}


def sottotitolo_sconto(x, tema):
    """v1.180.0 — amministratori più tecnico, privati più vicino alla casa; argomento in evidenza, scadenza in evidenza secondaria"""
    arg = x['categoria'][:1].upper() + x['categoria'][1:]
    entro = '[[entro il %s|%s|b]]' % (datetime.date.fromisoformat(x['scadenza']).strftime('%d/%m/%Y'), 'bianco' if tema == 'scuro' else 'notte')
    if x['ramo'] == 'amministratori':
        return ('Sconto del %d%% per il condominio: **%s**. Intervento ordinario, eseguito su corda in sicurezza, senza delibera assembleare. '
                'Preventivi accettati %s. Non cumulabile.' % (x['percentuale'], arg, entro))
    return 'Sconto del %d%% per la sua casa: **%s**. Preventivi accettati %s. Non cumulabile.' % (x['percentuale'], arg, entro)


def titolo_auto(categoria):
    s = re.sub(r'\(.*?(\)|$)', '', (categoria or '').split(',')[0])                       # solo la prima voce, senza parentesi
    s = re.sub(r'\b(di|delle|dei|degli|della|del|dal|dalla)\s+', '', s, flags=re.I).strip()
    if len(s) > 38:                                                                       # il titolo deve stare in 3 righe con «−10%»
        s = s[:38].rsplit(' ', 1)[0]
        s = re.sub(r'\s+(e|per|in|a|con|il|la|le|i|gli)$', '', s)
    return s


def titolo_sconto(x):
    """v1.179.0 — «Priv. – Ottobre – Pulizia grondaie e pluviali −10%»: a chi, mese, argomento in breve, sconto"""
    breve = (x.get('breve') or '').strip() or titolo_auto(x['categoria'])
    return '%s – %s – %s −%d%%' % ('Amm.' if x['ramo'] == 'amministratori' else 'Priv.', MESI_IT[int(x['mese'][5:7]) - 1].capitalize(),
                                   breve[:1].upper() + breve[1:], x['percentuale'])


def prepara_locandina_sconto(x, occasioni=(), firma_breve=''):
    """scrive (o rifà, se SCONTI-DEL-MESE.md è più recente) la locandina; restituisce il nome del file"""
    o = occ_sconto(x, occasioni)
    nome = o['id'] + '.svg'
    p = os.path.join(BIGLIETTI, nome)
    vecchio = not os.path.exists(p) or (os.path.exists(SCONTI) and os.path.getmtime(SCONTI) > os.path.getmtime(p))
    if vecchio:
        os.makedirs(BIGLIETTI, exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(svg_biglietto(o, firma_breve))
    return nome


def prepara_biglietti(occasioni, firma_breve):
    """scrive i biglietti mancanti; non sovrascrive quelli gia' presenti (magari sostituiti con quelli aziendali)"""
    os.makedirs(BIGLIETTI, exist_ok=True)
    fatti = []
    for o in occasioni:
        nome = o.get('biglietto') or (o['id'] + '.svg')
        p = os.path.join(BIGLIETTI, nome)
        if nome.endswith('.svg') and not os.path.exists(p):
            with open(p, 'w', encoding='utf-8') as f:
                f.write(svg_biglietto(o, firma_breve))
            fatti.append(nome)
    return fatti


CHROME = __import__('piattaforma').CHROME


def _png_chrome(svg, out):
    """Chrome headless rende l'SVG a misura piena (1080×1380); spesso non esce da solo: si chiude appena il PNG è scritto"""
    import time
    with tempfile.TemporaryDirectory() as prof:
        pr = subprocess.Popen([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--user-data-dir=' + prof,
                               '--screenshot=' + out, '--window-size=%d,%d' % (W, QUADRO + FASCIA), 'file://' + svg],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fine = time.time() + 40
        while time.time() < fine and pr.poll() is None:
            if os.path.isfile(out) and os.path.getsize(out) > 0:
                time.sleep(0.5)          # lascia finire la scrittura
                break
            time.sleep(0.3)
        if pr.poll() is None:
            pr.kill()
            pr.wait(timeout=10)
    return os.path.isfile(out) and os.path.getsize(out) > 0


def png_biglietto(nome):
    """percorso di un'immagine inviabile (PNG/JPG). Gli SVG si convertono in biglietti/_png/ (Chrome headless,
    altrimenti Quick Look), e si rifanno se l'SVG e' piu' recente."""
    nome = os.path.basename(nome or '')
    p = os.path.join(BIGLIETTI, nome)
    if not nome or not os.path.isfile(p):
        return None
    if not nome.lower().endswith('.svg'):
        return p
    cache = os.path.join(BIGLIETTI, '_png')
    os.makedirs(cache, exist_ok=True)
    out = os.path.join(cache, nome[:-4] + '.png')
    if os.path.isfile(out) and os.path.getmtime(out) >= os.path.getmtime(p):
        return out
    if os.path.isfile(out):
        os.remove(out)
    if os.path.isfile(CHROME) and _png_chrome(p, out):
        return out
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['qlmanage', '-t', '-s', str(QUADRO + FASCIA), '-o', tmp, p], capture_output=True, timeout=60)
        fatto = os.path.join(tmp, nome + '.png')
        if not os.path.isfile(fatto):
            return None
        shutil.move(fatto, out)
    return out


# ---- editor (v1.128.0): scrive le occasioni nel calendario del loro ramo, senza toccare le altre sezioni
CAMPI_FACOLTATIVI = ('tema', 'immagine', 'inquadratura', 'occhiello', 'slogan', 'sottotitolo', 'evidenza')


def sezione_md(o):
    righe = ['## ' + o['titolo'].strip(), '- id: ' + o['id'], '- invio: ' + o['invio'], '- servizio: ' + (o.get('servizio') or '').strip(),
             '- biglietto: ' + (o.get('biglietto') or o['id'] + '.svg'), '- stato: ' + (o.get('stato') or 'da approvare')]
    righe += ['- %s: %s' % (k, ' '.join(str(o[k]).split())) for k in CAMPI_FACOLTATIVI if (o.get(k) or '').strip()]
    righe += ['', '### WhatsApp', (o.get('wa') or '').strip(), '', '### Mail', 'oggetto: ' + (o.get('oggetto') or o['titolo']).strip(),
              (o.get('mail') or '').strip(), '', '']
    return '\n'.join(righe)


def valida(o):
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', o.get('id') or ''):
        return 'Id non valido: solo lettere minuscole, numeri e trattini (es. festa-mamma)'
    if not (re.fullmatch(r'\d{2}-\d{2}', o.get('invio') or '') or re.fullmatch(r'pasqua[+-]\d{1,2}', o.get('invio') or '')):
        return 'Data di invio non valida: MM-GG (es. 05-08) oppure pasqua-4 / pasqua+1'
    if not (o.get('titolo') or '').strip():
        return 'Manca il titolo'
    if o.get('stato') not in STATI:
        return 'Stato non valido'
    if o.get('tema') and o['tema'] not in TEMI:
        return 'Tema non valido: scuro o chiaro'
    return ''


def salva_occasione(ramo, o, id_prima=''):
    """sostituisce la sezione con lo stesso id (o id_prima, se l'id cambia) oppure aggiunge la nuova prima del Changelog"""
    if ramo not in CALENDARI:
        return {'errore': 'Ramo sconosciuto'}
    err = valida(o)
    if err:
        return {'errore': err}
    if ramo == 'privati' and not o['id'].startswith('p-'):
        o['id'] = 'p-' + o['id']
    _, tutte = leggi_tutti()
    # nuova occasione (id_prima vuoto) o id cambiato: l'id non deve esistere già in nessun ramo
    if o['id'] != id_prima and any(x['id'] == o['id'] for x in tutte):
        return {'errore': 'Esiste già un\'occasione con id «%s»' % o['id']}
    o['biglietto'] = o['id'] + '.svg'
    with open(CALENDARI[ramo], encoding='utf-8') as f:
        t = f.read()
    cerca = id_prima or o['id']
    blocchi = list(re.finditer(r'^## .*?(?=^## |^---\s*$|\Z)', t, re.M | re.S))
    trovato = next((b for b in blocchi if re.search(r'^- id:\s*%s\s*$' % re.escape(cerca), b.group(0), re.M)), None)
    nuova = sezione_md(o)
    if trovato:
        t = t[:trovato.start()] + nuova + t[trovato.end():]
    else:
        m = re.search(r'^---\s*\n+## Changelog', t, re.M)
        t = (t[:m.start()] + nuova + t[m.start():]) if m else t.rstrip() + '\n\n' + nuova
    with open(CALENDARI[ramo] + '.tmp', 'w', encoding='utf-8') as f:
        f.write(t)
    os.replace(CALENDARI[ramo] + '.tmp', CALENDARI[ramo])
    for nome in {cerca, o['id']}:           # il biglietto si rifà con i testi nuovi
        for pth in (os.path.join(BIGLIETTI, nome + '.svg'), os.path.join(BIGLIETTI, '_png', nome + '.png')):
            if os.path.isfile(pth):
                os.remove(pth)
    return {'ok': True, 'id': o['id']}


def foto_disponibili():
    d = os.path.join(ASSET, 'foto')
    return sorted(f for f in os.listdir(d) if f.lower().endswith(('.jpg', '.jpeg', '.png'))) if os.path.isdir(d) else []


def carica_foto(nome, dati_b64, per_id=''):
    """con per_id la foto diventa «<id>.<est>» (sostituisce quella del biglietto); altrimenti va in libreria senza sovrascrivere"""
    nome = re.sub(r'[^a-z0-9._-]+', '-', os.path.basename(nome or '').lower()).strip('-')
    est = os.path.splitext(nome)[1]
    if est not in ('.jpg', '.jpeg', '.png'):
        return {'errore': 'Servono immagini .jpg o .png'}
    try:
        grezzo = base64.b64decode(str(dati_b64).split(',', 1)[-1])
    except Exception:
        return {'errore': 'Immagine non leggibile'}
    if len(grezzo) > 12 * 1024 * 1024:
        return {'errore': 'Immagine troppo grande (max 12 MB)'}
    cart = os.path.join(ASSET, 'foto')
    os.makedirs(cart, exist_ok=True)
    if per_id and re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', per_id):
        for vecchia in (per_id + '.jpg', per_id + '.jpeg', per_id + '.png'):      # una sola foto per biglietto:
            if os.path.isfile(os.path.join(cart, vecchia)):                       # la precedente va da parte, non si perde
                os.makedirs(os.path.join(cart, '_sostituite'), exist_ok=True)
                os.replace(os.path.join(cart, vecchia), os.path.join(cart, '_sostituite', time_stamp() + '_' + vecchia))
        nome = per_id + ('.jpg' if est == '.jpeg' else est)
    else:
        base, n = os.path.splitext(nome)[0], 1
        while os.path.exists(os.path.join(cart, nome)):
            n += 1; nome = '%s-%d%s' % (base, n, est)
    with open(os.path.join(cart, nome), 'wb') as f:
        f.write(grezzo)
    return {'ok': True, 'nome': nome, 'foto': foto_disponibili()}


def time_stamp():
    return datetime.datetime.now().strftime('%Y%m%d-%H%M%S')


def elimina_foto(nome):
    """toglie una foto dalla libreria (la sposta in _eliminate): solo se nessun biglietto la usa"""
    nome = os.path.basename(nome or '')
    p = os.path.join(ASSET, 'foto', nome)
    if not nome or not os.path.isfile(p):
        return {'errore': 'Foto non trovata'}
    _, tutte = leggi_tutti()
    usata = ['%s (%s)' % (o['titolo'], RAMI[o['ramo']].lower()) for o in tutte if foto_di(o) == p]
    if usata:
        return {'errore': 'La usano: ' + ', '.join(usata) + '. Cambia prima la foto di quei biglietti.'}
    os.makedirs(os.path.join(ASSET, 'foto', '_eliminate'), exist_ok=True)
    os.replace(p, os.path.join(ASSET, 'foto', '_eliminate', time_stamp() + '_' + nome))
    return {'ok': True, 'foto': foto_disponibili()}
