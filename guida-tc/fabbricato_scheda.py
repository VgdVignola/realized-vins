"""Scheda tecnica del fabbricato: parti pure (senza rete né file) usate da server.py.

La scheda vive accanto alle foto in dati/fabbricati.json, una voce per luogo:
- dati:          anno di costruzione, piani, unità, altezza, struttura, vincoli, catasto, accesso in quota;
- gestione:      amministratore dal (anno), amministratori precedenti, referente, note;
- parti:         per ogni parte dell'edificio materiale, stato da 1 a 5, note, data del rilievo;
- criticita:     problema, urgenza (sicurezza / da programmare / migliorativo), intervento, stima;
- lavori:        lavori già fatti (da noi o da altri), con garanzia e manutenzione che rinnovano;
- manutenzioni:  cosa va rifatto periodicamente, ultima volta, cadenza -> prossima scadenza.

Le cadenze sono indicative e modificabili fabbricato per fabbricato.
"""
import datetime
import re
import time
import uuid

# Parti dell'edificio e materiali più comuni (il materiale resta comunque testo libero)
PARTI = {
    'facciata':      ('Facciata', ['Intonaco civile tinteggiato', 'Tonachino / graffiato', 'Klinker / cortina',
                                   'Pietra / piperno', 'Tufo a vista', 'Marmo', 'Cappotto termico']),
    'frontalini':    ('Frontalini e balconi', ['CLS intonacato', 'Marmo', 'Pietra', 'Rivestito in lamiera']),
    'cornicioni':    ('Cornicioni e marcapiani', ['CLS intonacato', 'Muratura', 'Piperno', 'Stucco decorato']),
    'copertura':     ('Copertura', ['Lastrico solare', 'Terrazza praticabile', 'Tetto a falde in tegole', 'Tetto in lamiera']),
    'guaina':        ('Impermeabilizzazione', ['Guaina bituminosa ardesiata', 'Guaina liscia con vernice protettiva',
                                               'Membrana liquida', 'Pavimento su guaina']),
    'lattonerie':    ('Grondaie, pluviali, scossaline', ['Rame', 'Lamiera zincata', 'PVC', 'Ghisa']),
    'parapetti':     ('Parapetti e ringhiere', ['Ferro verniciato', 'Muratura', 'Alluminio', 'Vetro']),
    'cortile':       ('Cortile, chiostrina, retro', ['Intonaco civile tinteggiato', 'Muratura a vista']),
    'reti':          ('Reti (anti-volatili, protezione)', ['Rete anti-volatili', 'Rete di protezione anticaduta materiale']),
    'ancoraggi':     ('Linea vita e ancoraggi', ['Linea vita certificata', 'Ganci singoli', 'Assenti']),
}

STATI = {1: 'Pessimo', 2: 'Scarso', 3: 'Discreto', 4: 'Buono', 5: 'Ottimo'}

URGENZE = {
    'sicurezza':   'Sicurezza: rischio di caduta di materiale, da fare subito',
    'programmare': 'Da programmare',
    'migliorativo': 'Migliorativo',
}

STATI_CRITICITA = ('aperta', 'proposta', 'chiusa')

# Manutenzioni periodiche: (nome, parte, cadenza indicativa in mesi, obbligo o fonte)
MANUTENZIONI = {
    'linea_vita':          ('Verifica linea vita e ancoraggi', 'ancoraggi', 12,
                            'Ispezione periodica prevista dalla UNI 11560 e dal manuale del produttore'),
    'reti_controllo':      ('Controllo reti (tensione, strappi, fissaggi)', 'reti', 12, ''),
    'reti_sostituzione':   ('Sostituzione reti', 'reti', 60, 'Durata indicata dal produttore della rete'),
    'pulizia_lattonerie':  ('Pulizia grondaie e pluviali', 'lattonerie', 12, ''),
    'pulizia_lastrico':    ('Pulizia lastrico, bocchettoni e scarichi', 'copertura', 6, ''),
    'pittura_guaina':      ('Pitturazione protettiva della guaina', 'guaina', 36, ''),
    'ispezione_guaina':    ('Ispezione della guaina (bolle, giunti, risvolti)', 'guaina', 12, ''),
    'rifacimento_guaina':  ('Rifacimento dell’impermeabilizzazione', 'guaina', 180, 'Vita utile tipica 15 anni'),
    'controllo_frontalini': ('Controllo frontalini, cornicioni e balconi', 'frontalini', 12,
                             'Responsabilità dell’amministratore sulle parti comuni (art. 1130 c.c.)'),
    'sigillature':         ('Sigillature e scossaline', 'lattonerie', 60, ''),
    'ringhiere':           ('Verniciatura ringhiere e parapetti', 'parapetti', 60, ''),
    'tinteggiatura':       ('Tinteggiatura della facciata', 'facciata', 120, ''),
}

GIORNI_AVVISO = 60


def nuovo_id(prefisso):
    return prefisso + '-' + uuid.uuid4().hex[:8]


def _testo(v, n=400):
    return re.sub(r'\s+', ' ', str(v or '')).strip()[:n]


def _numero(v):
    try:
        x = float(str(v).replace(',', '.'))
    except (TypeError, ValueError):
        return ''
    return int(x) if x == int(x) else round(x, 2)


def _data(v):
    """Accetta AAAA, AAAA-MM o AAAA-MM-GG; restituisce la stessa forma o ''."""
    v = _testo(v, 10)
    return v if re.fullmatch(r'\d{4}(-\d{2}(-\d{2})?)?', v) else ''


def _giorno(v):
    """Data parziale -> datetime.date (AAAA -> 1 gennaio, AAAA-MM -> giorno 1)."""
    v = _data(v)
    if not v:
        return None
    p = [int(x) for x in v.split('-')] + [1, 1]
    try:
        return datetime.date(p[0], p[1] or 1, p[2] or 1)
    except ValueError:
        return None


def piu_mesi(g, mesi):
    m = g.month - 1 + int(mesi)
    anno, mese = g.year + m // 12, m % 12 + 1
    giorni = [31, 29 if anno % 4 == 0 and (anno % 100 or anno % 400 == 0) else 28,
              31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mese - 1]
    return datetime.date(anno, mese, min(g.day, giorni))


def vuota():
    return {'intervento': {'titolo': '', 'descrizione': ''}, 'dati': {}, 'gestione': {'precedenti': []}, 'parti': [], 'criticita': [], 'lavori': [],
            'manutenzioni': [{'id': nuovo_id('mn'), 'tipo': k, 'ultima': '', 'cadenza': v[2], 'note': ''}
                             for k, v in MANUTENZIONI.items()]}


CAMPI_DATI = ('annoCostruzione', 'piani', 'unita', 'altezza', 'struttura', 'vincoli', 'codiceFiscale',
              'catasto', 'accessoTetto', 'ancoraggi', 'metodo', 'note')


def normalizza(s, oggi=None):
    """Pulisce la scheda ricevuta dal browser; i lavori con una manutenzione collegata
    ne aggiornano la data dell'ultima volta."""
    s = s or {}
    oggi = oggi or datetime.date.today()
    d = s.get('dati') or {}
    dati = {k: _testo(d.get(k), 1000 if k == 'note' else 200) for k in CAMPI_DATI}
    for k in ('annoCostruzione', 'piani', 'unita', 'altezza'):
        dati[k] = _numero(dati[k]) if dati[k] else ''

    g = s.get('gestione') or {}
    gestione = {'amministratoreDal': _data(g.get('amministratoreDal'))[:4], 'referente': _testo(g.get('referente')),
                'note': _testo(g.get('note'), 1000),
                'precedenti': [{'nome': _testo(x.get('nome')), 'dal': _data(x.get('dal'))[:4], 'al': _data(x.get('al'))[:4]}
                               for x in g.get('precedenti') or [] if _testo(x.get('nome'))]}

    parti = []
    for x in s.get('parti') or []:
        if x.get('parte') not in PARTI:
            continue
        st = _numero(x.get('stato'))
        parti.append({'id': x.get('id') or nuovo_id('pt'), 'parte': x['parte'], 'materiale': _testo(x.get('materiale')),
                      'stato': st if st in STATI else '', 'note': _testo(x.get('note'), 1000),
                      'rilevatoIl': _data(x.get('rilevatoIl'))})

    criticita = []
    for x in s.get('criticita') or []:
        if not _testo(x.get('problema')):
            continue
        criticita.append({'id': x.get('id') or nuovo_id('cr'), 'parte': x.get('parte') if x.get('parte') in PARTI else '',
                          'problema': _testo(x.get('problema'), 1000), 'intervento': _testo(x.get('intervento')),
                          'urgenza': x.get('urgenza') if x.get('urgenza') in URGENZE else 'programmare',
                          'stima': _numero(x.get('stima')) if x.get('stima') not in (None, '') else '',
                          'stato': x.get('stato') if x.get('stato') in STATI_CRITICITA else 'aperta',
                          'data': _data(x.get('data')) or oggi.isoformat()})

    lavori = []
    for x in s.get('lavori') or []:
        if not _testo(x.get('descrizione')):
            continue
        gar = _numero(x.get('garanziaAnni'))
        lavori.append({'id': x.get('id') or nuovo_id('lv'), 'data': _data(x.get('data')),
                       'parte': x.get('parte') if x.get('parte') in PARTI else '',
                       'descrizione': _testo(x.get('descrizione'), 1000), 'impresa': _testo(x.get('impresa')),
                       'nostro': bool(x.get('nostro')), 'importo': _numero(x.get('importo')) if x.get('importo') not in (None, '') else '',
                       'garanziaAnni': gar if isinstance(gar, (int, float)) and gar > 0 else '',
                       'manutenzione': x.get('manutenzione') if x.get('manutenzione') in MANUTENZIONI else ''})

    manutenzioni, visti = [], set()
    for x in s.get('manutenzioni') or []:
        tipo = x.get('tipo')
        libera = tipo not in MANUTENZIONI
        nome = _testo(x.get('nome')) if libera else ''
        if (libera and not nome) or (not libera and tipo in visti):
            continue
        visti.add(tipo)
        cad = _numero(x.get('cadenza'))
        manutenzioni.append({'id': x.get('id') or nuovo_id('mn'), 'tipo': tipo if not libera else 'libera', 'nome': nome,
                             'ultima': _data(x.get('ultima')),
                             'cadenza': cad if isinstance(cad, (int, float)) and cad > 0 else (MANUTENZIONI[tipo][2] if not libera else 12),
                             'note': _testo(x.get('note'), 500)})
    # ogni voce del catalogo c'è sempre, anche se il browser non l'ha mandata
    for k, v in MANUTENZIONI.items():
        if k not in visti:
            manutenzioni.append({'id': nuovo_id('mn'), 'tipo': k, 'nome': '', 'ultima': '', 'cadenza': v[2], 'note': ''})
    # un lavoro fatto conta come ultima esecuzione della manutenzione collegata
    for lv in lavori:
        m = next((m for m in manutenzioni if m['tipo'] == lv['manutenzione']), None)
        if m and lv['data'] and (not m['ultima'] or _giorno(lv['data']) > _giorno(m['ultima'])):
            m['ultima'] = lv['data']

    iv = s.get('intervento') or {}
    intervento = {'titolo': _testo(iv.get('titolo'), 200), 'descrizione': str(iv.get('descrizione') or '').strip()[:6000]}
    return {'intervento': intervento, 'dati': dati, 'gestione': gestione, 'parti': parti, 'criticita': criticita,
            'lavori': lavori, 'manutenzioni': manutenzioni, 'aggiornata': time.strftime('%Y-%m-%dT%H:%M:%S')}


def nome_manutenzione(m):
    return m.get('nome') or MANUTENZIONI.get(m.get('tipo'), ('',))[0]


def scadenze(s, oggi=None):
    """Manutenzioni e garanzie con data di scadenza, dalla più vicina."""
    oggi = oggi or datetime.date.today()
    out = []
    for m in (s or {}).get('manutenzioni') or []:
        u = _giorno(m.get('ultima'))
        voce = {'id': m['id'], 'tipo': 'manutenzione', 'nome': nome_manutenzione(m),
                'obbligo': MANUTENZIONI.get(m.get('tipo'), ('', '', 0, ''))[3]}
        if not u:
            out.append(dict(voce, scadenza='', giorni=None, stato='da_rilevare'))
            continue
        sc = piu_mesi(u, m.get('cadenza') or 12)
        gg = (sc - oggi).days
        out.append(dict(voce, scadenza=sc.isoformat(), giorni=gg,
                        stato='scaduta' if gg < 0 else 'vicina' if gg <= GIORNI_AVVISO else 'ok'))
    for lv in (s or {}).get('lavori') or []:
        g = _giorno(lv.get('data'))
        if not (g and lv.get('garanziaAnni')):
            continue
        sc = piu_mesi(g, int(round(lv['garanziaAnni'] * 12)))
        gg = (sc - oggi).days
        if gg >= -365:
            out.append({'id': lv['id'], 'tipo': 'garanzia', 'nome': 'Fine garanzia: ' + lv['descrizione'][:80],
                        'obbligo': '', 'scadenza': sc.isoformat(), 'giorni': gg,
                        'stato': 'scaduta' if gg < 0 else 'vicina' if gg <= GIORNI_AVVISO else 'ok'})
    ordine = {'scaduta': 0, 'vicina': 1, 'ok': 2, 'da_rilevare': 3}
    return sorted(out, key=lambda x: (ordine[x['stato']], x['giorni'] if x['giorni'] is not None else 10 ** 6))


def riepilogo(s, oggi=None):
    """Numeri per l'elenco dei fabbricati nella scheda cliente."""
    oggi = oggi or datetime.date.today()
    s = s or {}
    aperte = [c for c in s.get('criticita') or [] if c.get('stato') != 'chiusa']
    sc = scadenze(s, oggi)
    prossima = next((x for x in sc if x['stato'] in ('scaduta', 'vicina', 'ok')), None)
    dal = (s.get('gestione') or {}).get('amministratoreDal')
    compilate = sum(1 for k in CAMPI_DATI if (s.get('dati') or {}).get(k) not in ('', None))
    return {'criticitaAperte': len(aperte),
            'sicurezza': sum(1 for c in aperte if c.get('urgenza') == 'sicurezza'),
            'stima': sum(c['stima'] for c in aperte if isinstance(c.get('stima'), (int, float))),
            'scadute': sum(1 for x in sc if x['stato'] == 'scaduta'),
            'vicine': sum(1 for x in sc if x['stato'] == 'vicina'),
            'prossima': prossima,
            'anniAmministratore': oggi.year - int(dal) if dal else None,
            'lavori': len(s.get('lavori') or []),
            'parti': len(s.get('parti') or []),
            'completezza': round(100 * (compilate + min(len(s.get('parti') or []), len(PARTI))) / (len(CAMPI_DATI) + len(PARTI)))}


def catalogo():
    return {'parti': {k: {'nome': v[0], 'materiali': v[1]} for k, v in PARTI.items()},
            'stati': STATI, 'urgenze': URGENZE, 'statiCriticita': list(STATI_CRITICITA),
            'manutenzioni': {k: {'nome': v[0], 'parte': v[1], 'cadenza': v[2], 'obbligo': v[3]} for k, v in MANUTENZIONI.items()},
            'giorniAvviso': GIORNI_AVVISO}
