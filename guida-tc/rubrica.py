"""Rubrica di VinS con l'origine di ogni contatto (v1.165.0, 04/10/2026).

Origini: «EA» (contatti e pacchetti di Realized S.r.l.) e «VgdV» (rubrica personale di Vincenzo).
Importazione in due tempi: anteprima (cosa entra, cosa si unisce, cosa è già in rubrica o in VinS,
conflitti di origine) e conferma. Vale per la rubrica Google (CSV) e per i pacchetti clienti
EA in CSV o Excel. Esporta .vcf con la sigla davanti al nome, per il telefono.

Decisioni di Vincenzo (04/10/2026): contatti con etichetta «Realized S.r.l.» = EA; sigla anche sul
telefono; colore VgdV arancio; doppioni uniti; un contatto già presente non si duplica; compleanni tutti
in Ricorrenze. Modulo puro: niente rete.
"""
import csv, io, re, time, uuid

ORIGINI = ('EA', 'VgdV')


# ------------------------------------------------------------------ normalizzazione
def numero(t):
    t = str(t or '').strip()
    if not t:
        return ''
    piu = t.startswith('+') or t.startswith('00')
    c = re.sub(r'\D', '', t)
    if t.startswith('00'):
        c = c[2:]
    if not piu:
        if c.startswith('39') and len(c) >= 11:
            pass
        elif c[:1] in ('3', '0') and 6 <= len(c) <= 11:
            c = '39' + c
    if len(c) < 6:
        return ''
    if c.startswith('39'):
        r = c[2:]
        if r.startswith('3') and len(r) == 10:
            return '+39 %s %s %s' % (r[:3], r[3:6], r[6:])
        return '+39 ' + r
    return '+' + c


def chiave_tel(t):
    return re.sub(r'\D', '', numero(t))


def mail(m):
    m = str(m or '').strip().lower()
    return m if re.match(r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$', m) else ''


def _p(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


# ------------------------------------------------------------------ lettura dei file
def _righe_csv(testo):
    prima = testo.split('\n', 1)[0]
    if prima.count(',') >= max(prima.count(';'), prima.count('\t')):   # CSV con la virgola (Google Contatti): dialetto standard
        return list(csv.DictReader(io.StringIO(testo, newline=''), dialect=csv.excel))
    try:
        dial = csv.Sniffer().sniff(testo[:4000], delimiters=',;\t')
    except csv.Error:
        dial = csv.excel
    return list(csv.DictReader(io.StringIO(testo), dialect=dial))


def _righe_xlsx(dati):
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(dati), read_only=True, data_only=True)
    ws = wb.worksheets[0]
    righe = [[('' if c is None else str(c)) for c in r] for r in ws.iter_rows(values_only=True)]
    righe = [r for r in righe if any(x.strip() for x in r)]
    if not righe:
        return []
    testa = [h.strip() or 'col%d' % i for i, h in enumerate(righe[0])]
    return [dict(zip(testa, r)) for r in righe[1:]]


def leggi_file(nome, dati):
    if nome.lower().endswith(('.xlsx', '.xlsm')):
        return _righe_xlsx(dati)
    for cod in ('utf-8-sig', 'cp1252', 'latin-1'):
        try:
            return _righe_csv(dati.decode(cod))
        except UnicodeDecodeError:
            continue
    return []


def _trova(riga, *parole, escludi=()):
    for k, v in riga.items():
        kk = (k or '').lower()
        if any(p in kk for p in parole) and not any(e in kk for e in escludi) and _p(v):
            return _p(v)
    return ''


def da_riga(r):
    """riga Google Contatti o tabella generica -> contatto grezzo"""
    if 'First Name' in r or 'Phone 1 - Value' in r:            # export Google Contatti
        tel = []
        for i in range(1, 6):
            for n in re.split(r'\s*:::\s*', r.get('Phone %d - Value' % i) or ''):
                if numero(n):
                    tel.append({'numero': numero(n), 'tipo': _p(r.get('Phone %d - Label' % i)).lower()})
        em = [mail(m) for i in range(1, 4) for m in re.split(r'\s*:::\s*', r.get('E-mail %d - Value' % i) or '') if mail(m)]
        nome = _p(' '.join(x for x in (r.get('First Name'), r.get('Middle Name')) if x))
        return {'nome': nome, 'cognome': _p(r.get('Last Name')), 'azienda': _p(r.get('Organization Name')),
                'ruolo': _p(r.get('Organization Title')), 'telefoni': tel, 'email': em,
                'indirizzo': _p(r.get('Address 1 - Formatted') or r.get('Address 1 - Street')),
                'citta': _p(r.get('Address 1 - City')), 'compleanno': _p(r.get('Birthday')), 'note': _p(r.get('Notes')),
                'etichette': [e for e in re.split(r'\s*:::\s*', r.get('Labels') or '') if e and not e.startswith(('*', 'Importato'))]}
    tel = []
    for k, v in r.items():
        kk = (k or '').lower()
        if any(p in kk for p in ('tel', 'cell', 'mobile', 'phone', 'numero')) and not any(e in kk for e in ('fax', 'civico')):
            for n in re.split(r'[/;,]| - ', str(v or '')):
                if numero(n):
                    tel.append({'numero': numero(n), 'tipo': 'cellulare' if 'cell' in kk or 'mob' in kk else ''})
    em = [mail(m) for k, v in r.items() if any(p in (k or '').lower() for p in ('mail', 'pec')) for m in re.split(r'[;,\s]+', str(v or '')) if mail(m)]
    nome = _trova(r, 'nome', 'name', escludi=('cognome', 'last', 'azienda', 'studio', 'condomin', 'file'))
    return {'nome': nome, 'cognome': _trova(r, 'cognome', 'last name', 'surname'),
            'azienda': _trova(r, 'azienda', 'studio', 'societ', 'ragione', 'organiz', 'company', 'condominio'),
            'ruolo': _trova(r, 'ruolo', 'qualifica', 'tipo', 'title'), 'telefoni': tel, 'email': em,
            'indirizzo': _trova(r, 'indirizzo', 'via', 'address', escludi=('mail',)), 'citta': _trova(r, 'citt', 'comune', 'city'),
            'compleanno': _trova(r, 'nascita', 'compleanno', 'birthday'), 'note': _trova(r, 'note', 'notes'), 'etichette': []}


def nome_completo(c):
    return _p(' '.join(x for x in (c.get('nome'), c.get('cognome')) if x)) or c.get('azienda') or (c.get('email') or [''])[0] or c.get('indirizzo') \
        or ((c.get('telefoni') or [{}])[0].get('numero') or '(senza nome)')


# ------------------------------------------------------------------ unione
def _chiavi(c):
    return set('t' + chiave_tel(t['numero']) for t in c.get('telefoni') or [] if chiave_tel(t['numero'])) | \
        set('m' + m for m in c.get('email') or [])


def unisci(a, b):
    """completa a con b: campi vuoti, telefoni ed email in più, etichette"""
    for k in ('nome', 'cognome', 'azienda', 'ruolo', 'indirizzo', 'citta', 'compleanno'):
        if not a.get(k) and b.get(k):
            a[k] = b[k]
    if b.get('note') and b['note'] not in (a.get('note') or ''):
        a['note'] = ((a.get('note') or '') + '\n' + b['note']).strip()
    viste = set(chiave_tel(t['numero']) for t in a.get('telefoni') or [])
    for t in b.get('telefoni') or []:
        if chiave_tel(t['numero']) not in viste:
            a.setdefault('telefoni', []).append(t); viste.add(chiave_tel(t['numero']))
    for m in b.get('email') or []:
        if m not in (a.get('email') or []):
            a.setdefault('email', []).append(m)
    for e in b.get('etichette') or []:
        if e not in (a.get('etichette') or []):
            a.setdefault('etichette', []).append(e)
    return a


def raggruppa(contatti):
    """unisce i contatti del file che hanno un telefono o una mail in comune -> (uniti, n. doppioni assorbiti)"""
    out, indice, assorbiti = [], {}, 0
    for c in contatti:
        k = _chiavi(c)
        hit = next((indice[x] for x in k if x in indice), None)
        if hit is None:
            out.append(c); hit = len(out) - 1
        else:
            unisci(out[hit], c); assorbiti += 1
        for x in _chiavi(out[hit]):
            indice[x] = hit
    return out, assorbiti


def origine_auto(c, modo):
    if modo in ORIGINI:
        return modo
    return 'EA' if any('realized' in e.lower() for e in c.get('etichette') or []) else 'VgdV'


# ------------------------------------------------------------------ anteprima e importazione
def prepara(nome_file, dati, modo, rubrica, vins):
    """modo: 'auto' | 'EA' | 'VgdV'. vins: [{'tipo','id','nome','telefoni':[..],'email':[..]}] (clienti e possibili clienti)"""
    righe = leggi_file(nome_file, dati)
    grezzi = [da_riga(r) for r in righe]
    pieno = lambda c: _chiavi(c) or c['nome'] or c['cognome'] or c['azienda'] or c['indirizzo']   # anche i condomini con solo l'indirizzo
    vuoti = sum(1 for c in grezzi if not pieno(c))
    grezzi = [c for c in grezzi if pieno(c)]
    uniti, assorbiti = raggruppa(grezzi)
    in_rub = {}
    for i, c in enumerate(rubrica):
        for k in _chiavi(c):
            in_rub[k] = i
    in_vins = {}
    for v in vins:
        for t in v.get('telefoni') or []:
            if chiave_tel(t):
                in_vins['t' + chiave_tel(t)] = v
        for m in v.get('email') or []:
            if mail(m):
                in_vins['m' + mail(m)] = v
    nuovi, aggiorna, conflitti, gia_vins = [], [], [], []
    for c in uniti:
        c['origine'] = origine_auto(c, modo)
        k = _chiavi(c)
        j = next((in_rub[x] for x in k if x in in_rub), None)
        v = next((in_vins[x] for x in k if x in in_vins), None)
        if v:
            c['inVinS'] = {'tipo': v['tipo'], 'id': v['id'], 'nome': v.get('nome', '')}
            gia_vins.append(c)
        if j is None:
            nuovi.append(c)
        else:
            c['_idx'] = j
            aggiorna.append(c)
            if rubrica[j].get('origine') != c['origine']:
                conflitti.append({'nome': nome_completo(rubrica[j]), 'attuale': rubrica[j].get('origine'), 'nuova': c['origine'], '_idx': j})
    per_origine = {}
    for c in uniti:
        per_origine[c['origine']] = per_origine.get(c['origine'], 0) + 1
    return {'righe': len(righe), 'vuote': vuoti, 'contatti': len(uniti), 'doppioniUniti': assorbiti, 'perOrigine': per_origine,
            'nuovi': len(nuovi), 'giaInRubrica': len(aggiorna), 'giaInVinS': len(gia_vins), 'compleanni': sum(1 for c in uniti if c.get('compleanno')),
            'conflitti': conflitti[:200], 'esempiVinS': [{'nome': nome_completo(c), 'vins': c['inVinS']['nome'], 'tipo': c['inVinS']['tipo']} for c in gia_vins[:30]],
            '_nuovi': nuovi, '_aggiorna': aggiorna}


def applica(prep, rubrica, nome_file, nome_pacchetto, cambia_origine=False):
    ora = time.strftime('%Y-%m-%dT%H:%M:%S')
    pid = uuid.uuid4().hex[:8]
    for c in prep['_nuovi']:
        c.pop('_idx', None)
        c.update(id=uuid.uuid4().hex[:10], creato=ora, aggiornato=ora, pacchetti=[pid])
        rubrica.append(c)
    for c in prep['_aggiorna']:
        r = rubrica[c.pop('_idx')]
        nuova = c.get('origine')
        unisci(r, c)
        if cambia_origine:
            r['origine'] = nuova
        if c.get('inVinS') and not r.get('inVinS'):
            r['inVinS'] = c['inVinS']
        r['aggiornato'] = ora
        r.setdefault('pacchetti', []).append(pid)
    pacchetto = {'id': pid, 'nome': nome_pacchetto or nome_file, 'file': nome_file, 'data': ora, 'nuovi': prep['nuovi'],
                 'aggiornati': prep['giaInRubrica'], 'perOrigine': prep['perOrigine']}
    return pacchetto


# ------------------------------------------------------------------ vCard per il telefono
def _esc(s):
    return _p(s).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')


def vcf(contatti):
    out = []
    for c in contatti:
        sig = c.get('origine') or 'VgdV'
        nome, cogn = c.get('nome') or '', c.get('cognome') or ''
        if not nome and not cogn:
            nome = c.get('azienda') or nome_completo(c)
        out += ['BEGIN:VCARD', 'VERSION:3.0', 'N:%s;%s;;;' % (_esc(cogn), _esc(sig + ' ' + nome)),
                'FN:%s' % _esc('%s %s' % (sig, _p(nome + ' ' + cogn)))]
        if c.get('azienda'):
            out.append('ORG:%s' % _esc(c['azienda']))
        if c.get('ruolo'):
            out.append('TITLE:%s' % _esc(c['ruolo']))
        for t in c.get('telefoni') or []:
            out.append('TEL;TYPE=%s:%s' % ('CELL' if t.get('tipo', '').startswith(('cell', 'mob')) or t['numero'].startswith('+39 3') else 'VOICE', t['numero']))
        for m in c.get('email') or []:
            out.append('EMAIL;TYPE=INTERNET:%s' % m)
        if c.get('compleanno') and re.match(r'^\d{4}-\d{2}-\d{2}$', c['compleanno']):
            out.append('BDAY:%s' % c['compleanno'])
        out += ['CATEGORIES:%s' % sig, 'NOTE:%s' % _esc('Origine %s (VinS)%s' % (sig, (' · ' + c['note']) if c.get('note') else '')), 'END:VCARD']
    return '\r\n'.join(out) + '\r\n'
