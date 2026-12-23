"""VinS Realized · STORIA DEL COMUNE (v2.55.0, 23/12/2026). Solo Python.
Raccoglie quello che il Diario del Comune (diario_comune.py) non aveva ancora:
- note, telefonate, incontri e variazioni scritte dalla scheda del Comune → dati/storia-comuni/<ipa>.jsonl
- cambi di fase, assegnazione, prossima azione, note e persone della pratica, registrati a ogni salvataggio;
- rettifiche, dati trovati a mano, novità delle fonti (realized-novita.json) e istantanee mensili (storico-comuni/).
Il file .jsonl si allunga soltanto: una riga per evento, mai riscritto. Una voce sbagliata si annulla con una riga nuova.
API sul 9903: GET /api/storia-comune?ipa=…  ·  POST /api/storia-comune {ipa, tipo, testo, data, chi} oppure {ipa, annulla: id}"""
import datetime, glob, json, os, re, threading, uuid
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); DIR = os.path.join(DATI, 'storia-comuni')
TIPI = {'telefonata': '📞 Telefonata', 'incontro': '🤝 Incontro', 'nota': '📝 Nota', 'variazione': '🔁 Variazione', 'documenti': '📄 Documenti', 'altro': '• Altro'}
GRUPPI = {'attivita': 'attivita', 'pratica': 'attivita', 'fatto': 'attivita', 'nota': 'note', 'appunto': 'note', 'mail': 'messaggi', 'whatsapp': 'messaggi', 'sms': 'messaggi',
          'percorso': 'variazioni', 'variazione': 'variazioni', 'dato': 'variazioni'}
CAMPI = (('fase', 'Fase'), ('assegnato', 'Assegnato a'), ('prossima', 'Prossima azione'), ('note', 'Note della pratica'))
_LUCCHETTO = threading.Lock()


def _j(nome, d):
    try: return json.load(open(os.path.join(DATI, nome), encoding='utf-8'))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, nome), d)
    except Exception: return d


def _file(ipa):
    if not re.fullmatch(r'[A-Za-z0-9_]+', ipa or ''): raise ValueError('codice del Comune non valido')
    return os.path.join(DIR, ipa + '.jsonl')


def _scrivi(ipa, righe):
    f = _file(ipa)
    with _LUCCHETTO:
        os.makedirs(DIR, exist_ok=True)
        # se l'ultima riga è rimasta a metà (corrente andata via), si va a capo: si perde solo quella
        capo = ''
        if os.path.exists(f) and os.path.getsize(f):
            with open(f, 'rb') as h: h.seek(-1, 2); capo = '' if h.read(1) == b'\n' else '\n'
        with open(f, 'a', encoding='utf-8') as h:
            h.write(capo + ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in righe)); h.flush(); os.fsync(h.fileno())


def _riga(**campi):
    ora = datetime.datetime.now()
    return dict({'id': uuid.uuid4().hex[:12], 'scritta': ora.isoformat(timespec='seconds'), 'data': ora.date().isoformat(), 'ora': ora.strftime('%H:%M')}, **campi)


def aggiungi(ipa, tipo, testo, data='', chi='', origine='scheda', esito=''):
    testo = str(testo or '').strip()[:4000]
    if tipo not in TIPI: raise ValueError('tipo non ammesso')
    if not testo: raise ValueError('scrivi il testo')
    r = _riga(tipo=tipo, testo=testo, chi=str(chi or '').strip()[:120], origine=origine, **({'esito': esito} if esito else {}))
    if data and data != r['data']:
        datetime.date.fromisoformat(data); r['data'], r['ora'] = data, ''
    _scrivi(ipa, [r]); return r


def annulla(ipa, vid):
    if not any(r['id'] == vid for r in righe(ipa)): raise ValueError('voce non trovata')
    _scrivi(ipa, [_riga(annulla=vid)])


def righe(ipa):
    """voci scritte a mano o registrate da sole, senza quelle annullate; una riga rovinata si salta"""
    L, via = [], set()
    try: testo = open(_file(ipa), encoding='utf-8', errors='replace').read()
    except FileNotFoundError: return []
    for x in testo.splitlines():
        try: r = json.loads(x)
        except ValueError: continue
        if not isinstance(r, dict): continue
        if r.get('annulla'): via.add(r['annulla'])
        elif r.get('id'): L.append(r)
    return [r for r in L if r['id'] not in via]


# ---------------- pratica dei Comuni (realized-pipeline.json) ----------------
def _testo(v): return re.sub(r'\s+', ' ', str(v or '')).strip()


def _persone(v): return sorted({' · '.join(x for x in (_testo(p.get('nome')), _testo(p.get('ruolo')), _testo(p.get('tel')), _testo(p.get('mail'))) if x) for p in (v or {}).get('persone') or [] if isinstance(p, dict)} - {''})


def variazioni(prima, dopo):
    """funzione pura: cosa cambia nella pratica di un Comune → [(campo, testo, da, a)]"""
    out = []
    for k, t in CAMPI:
        a, b = _testo((prima or {}).get(k)), _testo((dopo or {}).get(k))
        if k == 'fase': a, b = a or 'da_contattare', b or 'da_contattare'
        if a != b: out.append((k, '%s: %s → %s' % (t, (a or '—').replace('_', ' ') if k == 'fase' else a or '—', (b or '—').replace('_', ' ') if k == 'fase' else b or '—'), a, b))
    a, b = _persone(prima), _persone(dopo)
    for x in b:
        if x not in a: out.append(('persone', 'Persona aggiunta o modificata: ' + x, '', x))
    for x in a:
        if x not in b: out.append(('persone', 'Persona tolta o modificata, prima era: ' + x, x, ''))
    return out


def unisci_pratica(prima, dopo):
    """funzione pura: la pagina riscrive tutto l'archivio; le attività e i passaggi già salvati non devono sparire
    (pagina aperta da ieri, salvataggio da un altro dispositivo). Un campo che la pagina non manda resta com'era."""
    out = dict(dopo)
    for ipa, v in (prima or {}).items():
        if not isinstance(v, dict): out.setdefault(ipa, v); continue
        n = out.get(ipa)
        if not isinstance(n, dict): out[ipa] = v; continue
        n = dict(v, **n); out[ipa] = n
        for campo, chiave in (('attivita', lambda x: x.get('id') or json.dumps(x, sort_keys=True)), ('storia', lambda x: json.dumps(x, sort_keys=True))):
            nuove = [x for x in n.get(campo) or [] if isinstance(x, dict)]; ci = {chiave(x) for x in nuove}
            mancano = [x for x in v.get(campo) or [] if isinstance(x, dict) and chiave(x) not in ci]
            if mancano: n[campo] = sorted(mancano + nuove, key=lambda x: str(x.get('data') or ''))
    return out


def registra_pratica(prima, dopo, salta=()):
    """scrive nella storia di ogni Comune i cambi tra i due archivi; un errore qui non deve bloccare il salvataggio"""
    n = 0
    for cid, v in dopo.items():
        p = (prima or {}).get(cid)
        if p == v or not str(cid).startswith('pr-ipa-') or not isinstance(v, dict): continue
        L = [_riga(tipo='variazione', testo=t, campo=k, da=a, a=b, origine='pratica') for k, t, a, b in variazioni(p, v) if k not in salta]
        if not L: continue
        try: _scrivi(str(cid)[7:], L); n += len(L)
        except (OSError, ValueError) as ex: print('[storia-comune]', cid, repr(ex)[:120])
    return n


# ---------------- eventi per il Diario ----------------
def _istantanee(ipa, quante=7):
    """cosa cambia da un mese all'altro nelle istantanee dei dati pubblici"""
    ev, prima = [], None
    for f in sorted(glob.glob(os.path.join(DATI, 'storico-comuni', '????-??.json')))[-quante:]:
        x = (_j(os.path.join('storico-comuni', os.path.basename(f)), {}) or {}).get(ipa)
        if not x: continue
        if prima:
            c = ['+%d %s' % (x.get(k, 0) - prima.get(k, 0), t) for k, t in (('atti', 'atti sull’energia'), ('contrattiANAC', 'contratti ANAC'), ('pod', 'POD'), ('pdr', 'PDR')) if (x.get(k) or 0) > (prima.get(k) or 0)]
            nf = sorted(set(filter(None, x.get('fornitori') or [])) - set(prima.get('fornitori') or []))
            if nf: c.append('fornitori comparsi: ' + ', '.join(nf))
            if (prima.get('statoAcquisto') or '') != (x.get('statoAcquisto') or ''): c.append('stato acquisto: %s → %s' % (prima.get('statoAcquisto') or '—', x.get('statoAcquisto') or '—'))
            if c: ev.append({'data': x.get('data') or os.path.basename(f)[:7] + '-01', 'ora': '', 'canale': 'dato', 'tipo': 'dati pubblici', 'testo': 'Dati pubblici: ' + ' · '.join(c)})
        prima = x
    return ev


def eventi(ipa, pratica=None):
    """tutto ciò che si aggiunge al Diario del Comune"""
    ev = []; mie = righe(ipa); gia = {(r.get('data'), r.get('a')) for r in mie if r.get('campo') == 'fase'}
    for r in mie:
        t = r.get('tipo'); canale = {'nota': 'appunto', 'variazione': 'variazione'}.get(t, 'attivita')
        testo = (r.get('chi') + ': ' if r.get('chi') else '') + r.get('testo', '')
        ev.append({'data': r.get('data', ''), 'ora': r.get('ora', ''), 'canale': canale, 'tipo': t, 'testo': (TIPI[t] + ': ' if canale == 'attivita' and t in TIPI else '') + testo,
                   'esito': r.get('esito', ''), 'id': r['id'] if r.get('origine') == 'scheda' else ''})
    for s in (pratica or {}).get('storia') or []:                       # passaggi di fase di prima della v2.55.0
        if (s.get('data'), s.get('a')) not in gia:
            ev.append({'data': s.get('data', ''), 'ora': '', 'canale': 'variazione', 'tipo': 'fase', 'testo': 'Fase: %s → %s' % tuple(str(s.get(k) or '—').replace('_', ' ') for k in ('da', 'a'))})
    for v in (_j('rettifiche/%s.json' % ipa, {}) or {}).get('voci') or []:
        testo = v.get('testo') or '%s → %s' % (v.get('vecchio') or '—', v.get('nuovo') or '—')
        ev.append({'data': v.get('data', ''), 'ora': '', 'canale': 'appunto' if v.get('tipo') == 'nota' else 'variazione', 'tipo': v.get('tipo', ''),
                   'testo': ('Rettifica: ' if v.get('tipo') != 'nota' else '') + testo + ' (fonte: %s%s)' % (v.get('fonte') or 'a mano', ', chiusa' if v.get('stato') == 'chiusa' else '')})
    for k, v in ((_j('realized-manuali.json', {}) or {}).get(ipa) or {}).items():
        if isinstance(v, dict): ev.append({'data': v.get('data', ''), 'ora': '', 'canale': 'variazione', 'tipo': 'dato a mano', 'testo': 'Dato inserito a mano · %s: %s (fonte: %s)' % (k, v.get('valore', ''), v.get('fonte') or '—')})
    for n in _j('realized-novita.json', []) or []:
        if isinstance(n, dict) and n.get('ipa') == ipa: ev.append({'data': str(n.get('data', ''))[:10], 'ora': '', 'canale': 'dato', 'tipo': n.get('tipo', ''), 'testo': ('%s: ' % n['tipo'] if n.get('tipo') else '') + str(n.get('testo', ''))})
    return ev + _istantanee(ipa)


def per_pagina(D):
    """riduce il Diario a quello che serve alla sezione «Storia» della scheda"""
    ev = [dict({k: e.get(k, '') for k in ('data', 'ora', 'canale', 'testo', 'id')}, gruppo='attivita' if e['canale'] == 'nota' and e.get('tipo') in ('telefonata', 'incontro', 'messaggio', 'mail') else GRUPPI.get(e['canale'], 'attivita')) for e in D['eventi']]
    return {'ipa': D['ipa'], 'nome': D['nome'], 'fase': D['fase'], 'prossima': D['prossima'], 'ultimo': D['ultimo_contatto'], 'eventi': ev, 'note': D.get('note_pratica', ''),
            'daFare': [{'testo': a.get('testo', ''), 'scadenza': a.get('scadenza') or ''} for a in D['da_fare'] + D['in_attesa']], 'persone': D['persone'][:12]}
