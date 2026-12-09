"""Ricorrenze dei clienti: compleanni, onomastici e altre date da ricordare.

Funzioni pure (niente file, niente rete). Gli onomastici seguono il calendario piu'
diffuso in Italia, con le feste sentite in Campania; dove un nome ha piu' santi
c'e' la data principale e le alternative, e ogni persona puo' avere la sua data
scritta a mano. Gli auguri non partono mai da soli: li manda l'utente."""
import datetime, re, unicodedata

# nome -> (MM-GG, come si dice nel messaggio: "oggi e' {santo}")
ONOMASTICI = {
    # --- maschili
    'achille': ('05-12', 'Sant’Achille'), 'agostino': ('08-28', 'Sant’Agostino'),
    'alberto': ('11-15', 'Sant’Alberto Magno'), 'alessandro': ('08-26', 'Sant’Alessandro'),
    'alessio': ('07-17', 'Sant’Alessio'), 'alfonso': ('08-01', 'Sant’Alfonso Maria de’ Liguori'),
    'andrea': ('11-30', 'Sant’Andrea apostolo'), 'angelo': ('10-02', 'la festa degli Angeli custodi'),
    'aniello': ('12-14', 'Sant’Aniello'), 'antonio': ('06-13', 'Sant’Antonio di Padova'),
    'benedetto': ('07-11', 'San Benedetto'), 'bernardo': ('08-20', 'San Bernardo'),
    'biagio': ('02-03', 'San Biagio'), 'bruno': ('10-06', 'San Bruno'),
    'camillo': ('07-14', 'San Camillo de Lellis'), 'carlo': ('11-04', 'San Carlo Borromeo'),
    'carmine': ('07-16', 'la Madonna del Carmine'), 'carmelo': ('07-16', 'la Madonna del Carmine'),
    'ciro': ('01-31', 'San Ciro'), 'cosimo': ('09-26', 'la festa dei Santi Cosma e Damiano'),
    'cosma': ('09-26', 'la festa dei Santi Cosma e Damiano'),
    'damiano': ('09-26', 'la festa dei Santi Cosma e Damiano'),
    'daniele': ('07-21', 'San Daniele profeta'), 'davide': ('12-29', 'San Davide'),
    'domenico': ('08-08', 'San Domenico'), 'donato': ('08-07', 'San Donato'),
    'edoardo': ('10-13', 'Sant’Edoardo'), 'egidio': ('09-01', 'Sant’Egidio'),
    'elia': ('07-20', 'Sant’Elia profeta'), 'enrico': ('07-13', 'Sant’Enrico'),
    'federico': ('07-18', 'San Federico'), 'filippo': ('05-26', 'San Filippo Neri'),
    'francesco': ('10-04', 'San Francesco d’Assisi'), 'gabriele': ('09-29', 'San Gabriele arcangelo'),
    'gaetano': ('08-07', 'San Gaetano'), 'gennaro': ('09-19', 'San Gennaro'),
    'gerardo': ('10-16', 'San Gerardo Maiella'), 'giacomo': ('07-25', 'San Giacomo apostolo'),
    'gioacchino': ('07-26', 'San Gioacchino'), 'giorgio': ('04-23', 'San Giorgio'),
    'giovanni': ('06-24', 'San Giovanni Battista'), 'girolamo': ('09-30', 'San Girolamo'),
    'giulio': ('04-12', 'San Giulio'), 'giuseppe': ('03-19', 'San Giuseppe'),
    'gregorio': ('09-03', 'San Gregorio Magno'), 'ignazio': ('07-31', 'Sant’Ignazio di Loyola'),
    'leonardo': ('11-06', 'San Leonardo'), 'lorenzo': ('08-10', 'San Lorenzo'),
    'luca': ('10-18', 'San Luca evangelista'), 'luciano': ('01-07', 'San Luciano'),
    'luigi': ('06-21', 'San Luigi Gonzaga'), 'marcello': ('01-16', 'San Marcello'),
    'marco': ('04-25', 'San Marco evangelista'), 'mario': ('01-19', 'San Mario'),
    'martino': ('11-11', 'San Martino'), 'matteo': ('09-21', 'San Matteo'),
    'mattia': ('05-14', 'San Mattia apostolo'), 'mauro': ('01-15', 'San Mauro'),
    'michele': ('09-29', 'San Michele arcangelo'), 'nazario': ('07-28', 'San Nazario'),
    'nicola': ('12-06', 'San Nicola'), 'nunzio': ('03-25', 'l’Annunciazione'),
    'paolo': ('06-29', 'la festa dei Santi Pietro e Paolo'), 'pasquale': ('05-17', 'San Pasquale Baylón'),
    'patrizio': ('03-17', 'San Patrizio'), 'pietro': ('06-29', 'la festa dei Santi Pietro e Paolo'),
    'raffaele': ('09-29', 'San Raffaele arcangelo'), 'raimondo': ('01-07', 'San Raimondo'),
    'riccardo': ('04-03', 'San Riccardo'), 'roberto': ('09-17', 'San Roberto Bellarmino'),
    'rocco': ('08-16', 'San Rocco'), 'rosario': ('10-07', 'la Madonna del Rosario'),
    'salvatore': ('03-18', 'San Salvatore da Horta'), 'samuele': ('08-20', 'San Samuele'),
    'saverio': ('12-03', 'San Francesco Saverio'), 'sebastiano': ('01-20', 'San Sebastiano'),
    'silvestro': ('12-31', 'San Silvestro'), 'simone': ('10-28', 'San Simone apostolo'),
    'sossio': ('09-23', 'San Sossio'), 'stefano': ('12-26', 'Santo Stefano'),
    'tommaso': ('07-03', 'San Tommaso apostolo'), 'ugo': ('04-01', 'Sant’Ugo'),
    'valentino': ('02-14', 'San Valentino'), 'vincenzo': ('01-22', 'San Vincenzo'),
    'vito': ('06-15', 'San Vito'),
    # --- femminili
    'addolorata': ('09-15', 'la Madonna Addolorata'), 'agata': ('02-05', 'Sant’Agata'),
    'agnese': ('01-21', 'Sant’Agnese'), 'angela': ('01-27', 'Sant’Angela Merici'),
    'anna': ('07-26', 'Sant’Anna'), 'annunziata': ('03-25', 'l’Annunciazione'),
    'antonella': ('06-13', 'Sant’Antonio di Padova'), 'antonia': ('06-13', 'Sant’Antonio di Padova'),
    'antonietta': ('06-13', 'Sant’Antonio di Padova'), 'assunta': ('08-15', 'l’Assunta'),
    'barbara': ('12-04', 'Santa Barbara'), 'beatrice': ('07-29', 'Santa Beatrice'),
    'carla': ('11-04', 'San Carlo Borromeo'), 'carmela': ('07-16', 'la Madonna del Carmine'),
    'caterina': ('04-29', 'Santa Caterina da Siena'), 'cecilia': ('11-22', 'Santa Cecilia'),
    'chiara': ('08-11', 'Santa Chiara'), 'concetta': ('12-08', 'l’Immacolata'),
    'cristina': ('07-24', 'Santa Cristina'), 'daniela': ('07-21', 'San Daniele profeta'),
    'elena': ('08-18', 'Sant’Elena'), 'elisabetta': ('11-17', 'Sant’Elisabetta d’Ungheria'),
    'federica': ('07-18', 'San Federico'), 'filomena': ('08-11', 'Santa Filomena'),
    'francesca': ('03-09', 'Santa Francesca Romana'), 'gabriella': ('09-29', 'San Gabriele arcangelo'),
    'gemma': ('04-11', 'Santa Gemma Galgani'), 'giovanna': ('05-30', 'Santa Giovanna d’Arco'),
    'giulia': ('05-22', 'Santa Giulia'), 'giuseppina': ('03-19', 'San Giuseppe'),
    'grazia': ('07-02', 'la Madonna delle Grazie'), 'immacolata': ('12-08', 'l’Immacolata'),
    'laura': ('10-19', 'Santa Laura'), 'lidia': ('08-03', 'Santa Lidia'),
    'lucia': ('12-13', 'Santa Lucia'), 'luisa': ('03-15', 'Santa Luisa de Marillac'),
    'margherita': ('11-16', 'Santa Margherita di Scozia'), 'maria': ('09-12', 'il Santissimo Nome di Maria'),
    'marta': ('07-29', 'Santa Marta'), 'martina': ('01-30', 'Santa Martina'),
    'matilde': ('03-14', 'Santa Matilde'), 'michela': ('09-29', 'San Michele arcangelo'),
    'monica': ('08-27', 'Santa Monica'), 'nicoletta': ('12-06', 'San Nicola'),
    'nunzia': ('03-25', 'l’Annunciazione'), 'paola': ('01-26', 'Santa Paola'),
    'pasqualina': ('05-17', 'San Pasquale Baylón'), 'patrizia': ('08-25', 'Santa Patrizia'),
    'raffaella': ('09-29', 'San Raffaele arcangelo'), 'rita': ('05-22', 'Santa Rita da Cascia'),
    'roberta': ('09-17', 'San Roberto Bellarmino'), 'rosa': ('08-23', 'Santa Rosa da Lima'),
    'rosaria': ('10-07', 'la Madonna del Rosario'), 'serena': ('08-16', 'Santa Serena'),
    'silvia': ('11-03', 'Santa Silvia'), 'simona': ('10-28', 'San Simone apostolo'),
    'stefania': ('12-26', 'Santo Stefano'), 'teresa': ('10-15', 'Santa Teresa d’Avila'),
    'valentina': ('02-14', 'San Valentino'), 'veronica': ('07-09', 'Santa Veronica'),
    'vincenza': ('01-22', 'San Vincenzo'), 'viviana': ('12-02', 'Santa Viviana'),
}

ALTERNATIVE = {
    'vincenzo': [('04-05', 'San Vincenzo Ferrer'), ('09-27', 'San Vincenzo de’ Paoli')],
    'vincenza': [('04-05', 'San Vincenzo Ferrer'), ('09-27', 'San Vincenzo de’ Paoli')],
    'antonio': [('01-17', 'Sant’Antonio abate')],
    'maria': [('08-15', 'l’Assunta'), ('12-08', 'l’Immacolata')],
    'giovanni': [('12-27', 'San Giovanni evangelista'), ('01-31', 'San Giovanni Bosco')],
    'francesco': [('04-02', 'San Francesco di Paola'), ('12-03', 'San Francesco Saverio')],
    'giuseppe': [('05-01', 'San Giuseppe lavoratore')],
    'teresa': [('10-01', 'Santa Teresa di Lisieux')],
    'salvatore': [('08-06', 'la Trasfigurazione del Signore')],
    'rosa': [('09-04', 'Santa Rosa da Viterbo')],
    'caterina': [('11-25', 'Santa Caterina d’Alessandria')],
    'angelo': [('05-05', 'Sant’Angelo martire')],
}

DIMINUTIVI = {
    'enzo': 'vincenzo', 'enza': 'vincenza', 'peppe': 'giuseppe', 'peppino': 'giuseppe',
    'pino': 'giuseppe', 'beppe': 'giuseppe', 'pina': 'giuseppina', 'peppina': 'giuseppina',
    'gigi': 'luigi', 'gino': 'luigi', 'toto': 'salvatore', 'tore': 'salvatore', 'turi': 'salvatore',
    'franco': 'francesco', 'checco': 'francesco', 'ciccio': 'francesco', 'franca': 'francesca',
    'gianni': 'giovanni', 'nanni': 'giovanni', 'sandro': 'alessandro', 'lello': 'raffaele',
    'lella': 'raffaella', 'mimmo': 'domenico', 'tonino': 'antonio', 'antonello': 'antonio',
    'totonno': 'antonio', 'rosy': 'rosa', 'rosetta': 'rosa', 'rosina': 'rosa', 'nicolo': 'nicola',
    'niccolo': 'nicola', 'jacopo': 'giacomo', 'carmen': 'carmela', 'piero': 'pietro',
    'mena': 'filomena', 'titina': 'concetta', 'nunziata': 'annunziata', 'pasqualino': 'pasquale',
}

# nomi composti: il prefisso vale solo se il resto e' anch'esso un nome (evita "mariano")
PREFISSI = (('gian', 'giovanni'), ('pier', 'pietro'), ('maria', 'maria'), ('anna', 'anna'))
RESTI_COMPOSTI = {'pia', 'battista', 'rosa', 'grazia', 'teresa', 'luisa', 'rita', 'elena',
                  'chiara', 'angela', 'lucia', 'carmela', 'concetta', 'assunta', 'antonietta'}

TITOLI = {'dott', 'dottssa', 'dottore', 'dottoressa', 'dr', 'avv', 'avvocato', 'ing', 'ingegnere',
          'arch', 'architetto', 'geom', 'geometra', 'sig', 'sigra', 'signor', 'signora', 'signore',
          'sigg', 'amm', 'amministratore', 'rag', 'ragioniere', 'prof', 'profssa', 'don', 'mons',
          'cav', 'comm', 'on', 'egr', 'gent', 'gentile', 'egregio', 'spett'}
NON_PERSONA = {'cond', 'condominio', 'condomini', 'studio', 'srl', 'srls', 'spa', 'snc', 'sas',
               'societa', 'impresa', 'ditta', 'parco', 'residence', 'comune', 'agenzia', 'hotel',
               'amministrazione', 'amministrazioni', 'associazione', 'ufficio', 'gruppo',
               'edilizia', 'realized-service', 'supercondominio', 'consorzio', 'coop', 'cooperativa'}

TIPI = ('compleanno', 'onomastico', 'ricorrenza')
SEGNAPOSTO = ('nome', 'cognome', 'santo', 'titolo', 'anni')
MODELLI_DEFAULT = {
    'compleanno': 'Buongiorno {nome}, oggi è il suo compleanno: tanti auguri di cuore da parte mia '
                  'e di tutta Realized S.r.l.! Le auguro una splendida giornata.',
    'onomastico': 'Buongiorno {nome}, oggi è {santo}: tanti auguri di buon onomastico! Un caro saluto.',
    'ricorrenza': 'Buongiorno {nome}, oggi ricorre {titolo}: un pensiero e un caro saluto da parte mia.',
    'oggetto': 'Tanti auguri, {nome}!',
}

# ------------------------------------------------------------------- nomi

def norm(s):
    s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z\s\-]', '', s).strip()

def _pulito(parola):
    return re.sub(r'[^a-z]', '', norm(parola))

def _parole(testo):
    """Le parole del nome senza i titoli in testa (Dott., Sig.ra, Amm., …)."""
    out = []
    for w in re.split(r'\s+', str(testo or '').strip()):
        w = w.strip(' .,;:()')
        if not w:
            continue
        if not out and _pulito(w) in TITOLI:
            continue
        out.append(w)
    return out

def e_persona(testo):
    parole = [_pulito(w) for w in re.split(r'[\s.]+', str(testo or '')) if _pulito(w)]
    return bool(parole) and not any(p in NON_PERSONA for p in parole)

def _maiuscola(w):
    return w if (w != w.lower() and w != w.upper()) else w[:1].upper() + w[1:].lower()

def dividi_nome(testo):
    parole = _parole(testo)
    if not parole or not re.match(r"^[A-Za-zÀ-ÿ'’\-]+$", parole[0]):
        return '', ''
    return _maiuscola(parole[0]), ' '.join(_maiuscola(w) for w in parole[1:])

def onomastico(nome):
    parti = [p for p in re.split(r'[\s\-]+', norm(nome)) if p]
    if not parti:
        return None
    primo = parti[0]
    chiave = primo if primo in ONOMASTICI else DIMINUTIVI.get(primo)
    if not chiave:
        for pref, dest in PREFISSI:
            resto = primo[len(pref):]
            if primo.startswith(pref) and resto and (resto in ONOMASTICI or resto in DIMINUTIVI
                                                     or resto in RESTI_COMPOSTI):
                chiave = dest
                break
    if chiave not in ONOMASTICI:
        return None
    data, santo = ONOMASTICI[chiave]
    return {'data': data, 'santo': santo, 'nomeBase': chiave,
            'alternative': [{'data': d, 'santo': s} for d, s in ALTERNATIVE.get(chiave, [])]}

# ------------------------------------------------------------------- date

def data_mmgg(testo):
    """'19/09', '19/9/1975', '19-09-75', '1975-09-19' -> ('09-19', 1975 o None).
    ('', None) se vuota, ValueError se sbagliata. Giorno prima del mese, come in Italia."""
    s = str(testo or '').strip()
    if not s:
        return '', None
    m = re.match(r'^(\d{4})-(\d{1,2})-(\d{1,2})$', s)
    if m:
        anno, mese, giorno = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.match(r'^(\d{1,2})[/.\-](\d{1,2})(?:[/.\-](\d{2}|\d{4}))?$', s)
        if not m:
            raise ValueError('data non valida «%s»: scrivi GG/MM o GG/MM/AAAA' % s)
        giorno, mese = int(m.group(1)), int(m.group(2))
        anno = int(m.group(3)) if m.group(3) else None
        if anno is not None and anno < 100:
            anno += 1900 if anno > datetime.date.today().year % 100 else 2000
    try:
        datetime.date(2000, mese, giorno)      # il 2000 e' bisestile: il 29/02 passa
    except ValueError:
        raise ValueError('data inesistente «%s»' % s)
    if anno is not None and not 1900 <= anno <= datetime.date.today().year:
        raise ValueError('anno non valido «%s»' % anno)
    return '%02d-%02d' % (mese, giorno), anno

def cade(mmgg, data):
    if not mmgg:
        return False
    oggi = data.strftime('%m-%d')
    if mmgg == oggi:
        return True
    bisestile = data.year % 4 == 0 and (data.year % 100 != 0 or data.year % 400 == 0)
    return mmgg == '02-29' and not bisestile and oggi == '02-28'

# ----------------------------------------------------------------- persone

def prepara_persona(grezza):
    errori = []
    p = {'id': grezza.get('id') or '',
         'nome': ' '.join(str(grezza.get('nome') or '').split()),
         'cognome': ' '.join(str(grezza.get('cognome') or '').split()),
         'telefono': str(grezza.get('telefono') or '').strip(),
         'email': str(grezza.get('email') or '').strip(),
         'note': str(grezza.get('note') or '').strip()}
    if not p['nome']:
        errori.append('Serve il nome')
    try:
        p['compleanno'], p['compleannoAnno'] = data_mmgg(grezza.get('compleanno'))
    except ValueError as e:
        errori.append('Compleanno: %s' % e)
    try:
        p['onomastico'], _ = data_mmgg(grezza.get('onomastico'))
    except ValueError as e:
        errori.append('Onomastico: %s' % e)
    altre = []
    for r in grezza.get('altre') or []:
        titolo = str(r.get('titolo') or '').strip()
        if not titolo and not r.get('data'):
            continue
        if not titolo:
            errori.append('Ogni data da ricordare ha bisogno di un titolo')
            continue
        try:
            data, anno = data_mmgg(r.get('data'))
            if not data:
                raise ValueError('manca la data')
            altre.append({'titolo': titolo, 'data': data, 'anno': anno})
        except ValueError as e:
            errori.append('%s: %s' % (titolo, e))
    p['altre'] = altre
    if p['telefono'] and len(re.sub(r'\D', '', p['telefono'])) < 8:
        errori.append('Numero di telefono non valido')
    if p['email'] and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', p['email']):
        errori.append('Email non valida')
    return p, errori

def arricchisci(p):
    auto = onomastico(p.get('nome'))
    q = dict(p)
    q['onomasticoAuto'] = not p.get('onomastico')
    q['onomasticoProposto'] = {'data': auto['data'], 'santo': auto['santo']} if auto else None
    q['alternative'] = auto['alternative'] if auto else []
    if p.get('onomastico'):
        tutte = ([q['onomasticoProposto']] if auto else []) + q['alternative']
        q['onomasticoData'] = p['onomastico']
        q['onomasticoSanto'] = next((a['santo'] for a in tutte if a['data'] == p['onomastico']), '')
    else:
        q['onomasticoData'] = auto['data'] if auto else ''
        q['onomasticoSanto'] = auto['santo'] if auto else ''
    return q

def eventi_del_giorno(persone, data):
    """Persone gia' arricchite. La chiave identifica l'evento (senza l'anno): gli auguri
    fatti si contano per anno."""
    out = []

    def ev(p, tipo, i, **extra):
        e = {'chiave': '%s|%s|%d' % (p['id'], tipo, i), 'personaId': p['id'], 'tipo': tipo,
             'nome': ('%s %s' % (p.get('nome', ''), p.get('cognome', ''))).strip(),
             'santo': '', 'titolo': '', 'anni': None}
        e.update(extra)
        out.append(e)
    for p in persone:
        if cade(p.get('compleanno'), data):
            ev(p, 'compleanno', 0, anni=data.year - p['compleannoAnno'] if p.get('compleannoAnno') else None)
        if cade(p.get('onomasticoData'), data):
            ev(p, 'onomastico', 0, santo=p.get('onomasticoSanto', ''))
        for i, r in enumerate(p.get('altre') or []):
            if cade(r.get('data'), data):
                ev(p, 'ricorrenza', i, titolo=r['titolo'], anni=data.year - r['anno'] if r.get('anno') else None)
    return out

def _anni(n):
    return ' (%d %s)' % (n, 'anno' if n == 1 else 'anni') if n else ''

def descrivi(e):
    if e['tipo'] == 'compleanno':
        return 'compleanno di %s%s' % (e['nome'], _anni(e.get('anni')))
    if e['tipo'] == 'onomastico':
        return 'onomastico di %s%s' % (e['nome'], ' (%s)' % e['santo'] if e.get('santo') else '')
    return '%s — %s%s' % (e['titolo'], e['nome'], _anni(e.get('anni')))

def modelli(salvati):
    m = dict(MODELLI_DEFAULT)
    for k, v in (salvati or {}).items():
        if k in MODELLI_DEFAULT and str(v or '').strip():
            m[k] = str(v).strip()
    return m

def valida_modelli(nuovi):
    errori = []
    for k, v in (nuovi or {}).items():
        if k not in MODELLI_DEFAULT:
            errori.append('Modello sconosciuto: %s' % k)
            continue
        ignoti = set(re.findall(r'\{(\w+)\}', str(v or ''))) - set(SEGNAPOSTO)
        if ignoti:
            errori.append('%s: segnaposto sconosciuti %s' % (k, ' '.join('{%s}' % i for i in sorted(ignoti))))
    return errori

# ---------------------------------------------------- import dai contatti

def _chiavi(telefono, email, nome):
    k = set()
    cifre = re.sub(r'\D', '', telefono or '')
    if len(cifre) >= 8:
        k.add('t:' + cifre[-9:])
    if email and '@' in email:
        k.add('e:' + email.strip().lower())
    n = ' '.join(norm(nome).split())
    if n:
        k.add('n:' + n)
    return k

def candidati(grezzi, persone):
    """grezzi: (testo del nome, telefono, email, fonte). Tiene solo le persone (non
    condomini o studi), una volta sola, e non quelle gia' in elenco."""
    visti = set()
    for p in persone:
        visti |= _chiavi(p.get('telefono'), p.get('email'), '%s %s' % (p.get('nome', ''), p.get('cognome', '')))
    out = []
    for testo, telefono, email, fonte in grezzi:
        if not e_persona(testo):
            continue
        nome, cognome = dividi_nome(testo)
        if not nome:
            continue
        k = _chiavi(telefono, email, '%s %s' % (nome, cognome))
        if k & visti:
            continue
        visti |= k
        o = onomastico(nome)
        out.append({'nome': nome, 'cognome': cognome, 'telefono': telefono or '', 'email': email or '',
                    'fonte': fonte, 'onomastico': {'data': o['data'], 'santo': o['santo']} if o else None})
    return out
