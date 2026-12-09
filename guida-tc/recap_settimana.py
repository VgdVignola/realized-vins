"""Recap della settimana: parti pure (senza rete né file) usate da server.py.

Il modello sta in recap/recap-settimana.md: intestazione con id, titolo, versione, date,
registro versioni in stile VgdV_Log e una sezione per blocco (`## Titolo · fonte`).
componi() riceve i dati grezzi della dashboard e restituisce le sezioni nell'ordine
del modello; in_markdown() scrive il file del recap con i riferimenti alle versioni.
"""
import datetime
import hashlib
import re

FONTI = {
    'sottoprodotti': 'Sottoprodotti contati nella settimana, contro l’obiettivo',
    'vendite': 'Proposte chiuse e delibere della settimana',
    'attivita-sottoprodotti': 'Impegni chiusi e note che hanno portato sottoprodotti',
    'altre-attivita': 'Impegni chiusi, note e completamenti senza sottoprodotti',
    'telefonate': 'Esiti delle telefonate ai possibili clienti',
    'comunicazioni': 'Mail e WhatsApp inviati e ricevuti',
    'clienti': 'Clienti sentiti o visti e cambi di stato',
    'fabbricati': 'Schede fabbricato, foto del sopralluogo, interviste',
    'non-fatte': 'Impegni non fatti e sottoprodotti sotto obiettivo',
    'note': 'Note scritte a mano nel recap',
}
GIORNI = ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom']


def analizza_modello(testo, nome=''):
    avvisi, meta, corpo = [], {}, testo
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', testo, re.S)
    if m:
        for r in m.group(1).splitlines():
            if ':' in r:
                k, v = r.split(':', 1)
                meta[k.strip().lower()] = v.strip()
        corpo = testo[m.end():]
    else:
        avvisi.append('Manca l’intestazione tra --- con id, versione e date')
    sezioni, registro, intro = [], [], []
    sez, in_registro = None, False
    for riga in corpo.splitlines():
        r = riga.rstrip()
        if r.startswith('## '):
            t = r[3:].strip()
            in_registro = t.lower().startswith('registro')
            sez = None
            if in_registro:
                continue
            parti = [x.strip() for x in re.split(r'\s+·\s+', t)]
            fonte = parti[1].lower() if len(parti) > 1 else ''
            if fonte not in FONTI:
                avvisi.append('Sezione «%s»: fonte «%s» sconosciuta' % (parti[0], fonte))
            sez = {'titolo': parti[0], 'fonte': fonte, 'guida': ''}
            sezioni.append(sez)
            continue
        if in_registro:
            c = [x.strip() for x in r.strip().strip('|').split('|')] if r.strip().startswith('|') else None
            if c and len(c) >= 4 and re.fullmatch(r'v?\d+\.\d+\.\d+', c[0]):
                registro.append({'versione': c[0].lstrip('v'), 'data': c[1], 'tipo': c[2], 'modifica': ' | '.join(c[3:])})
            continue
        if sez is not None:
            if r.strip():
                sez['guida'] = (sez['guida'] + ' ' + r.strip()).strip()
        elif r.strip():
            intro.append(r.strip())
    versione = meta.get('versione', '0.0.0')
    if versione not in {x['versione'] for x in registro}:
        avvisi.append('La versione %s non compare nel registro versioni' % versione)
    return {'id': meta.get('id') or nome, 'titolo': meta.get('titolo') or nome, 'versione': versione,
            'creata': meta.get('creata', ''), 'aggiornata': meta.get('aggiornata', ''),
            'sezioni': sezioni, 'registro': registro, 'avvisi': avvisi,
            'hash': hashlib.sha1(testo.encode('utf-8')).hexdigest()[:12]}


def leggi_modello(percorso):
    with open(percorso, encoding='utf-8') as f:
        return analizza_modello(f.read(), 'recap-settimana')


def periodo(settimana):
    anno, sett = settimana.split('-W')
    lun = datetime.date.fromisocalendar(int(anno), int(sett), 1)
    return lun, lun + datetime.timedelta(days=6)


def _giorno(d):
    try:
        g = datetime.date.fromisoformat((d or '')[:10])
    except ValueError:
        return d or ''
    return '%s %02d/%02d' % (GIORNI[g.weekday()], g.day, g.month)


def _euro(n):
    try:
        return '€ ' + '{:,.0f}'.format(float(n)).replace(',', '.')
    except (TypeError, ValueError):
        return ''


def componi(modello, ing):
    """ing: settimana, settimana_sp, sp_meta, proposte, clienti, agenda, prospetti, esiti,
    conversazioni, fabbricati, interviste, luoghi, note, oggi (date, facoltativo)."""
    da, a = periodo(ing['settimana'])
    dentro = lambda d: bool(d) and da.isoformat() <= str(d)[:10] <= a.isoformat()
    nomi_sp = {k: nome for k, nome, _, _ in ing['sp_meta']}
    clienti = {c.get('id'): c for c in ing.get('clienti') or []}
    sp_testo = lambda sp: ', '.join('%s %s' % (nomi_sp.get(k, k), n) for k, n in (sp or {}).items() if n)

    agenda = ing.get('agenda') or {}
    chiusure = [dict(c, chiave=k) for k, c in (agenda.get('chiusure') or {}).items() if dentro(c.get('data') or c.get('il'))]
    note = []
    for c in clienti.values():
        for n in c.get('seguiti') or []:
            if dentro(n.get('data')):
                note.append(dict(n, cliente=c.get('nome', '')))
    voci = {v.get('id'): v for v in agenda.get('voci') or []}
    rapide = []
    for k, quando in (agenda.get('fatte') or {}).items():
        if k in (agenda.get('chiusure') or {}) or not dentro(quando if isinstance(quando, str) else ''):
            continue
        v = voci.get(re.split(r'[|@#]', k)[0]) or {}
        rapide.append({'data': quando, 'titolo': v.get('t') or v.get('titolo') or 'attività completata'})

    def f_sottoprodotti():
        s, righe = ing.get('settimana_sp') or {}, []
        for k, nome, meta, _ in ing['sp_meta']:
            n = int(s.get(k) or 0)
            righe.append('%s: **%d** / %d (%d%%)' % (nome, n, meta, round(100 * n / meta) if meta else 0))
        return righe

    def f_vendite():
        righe, tot = [], 0.0
        for p in ing.get('proposte') or []:
            if p.get('stato') == 'chiusa' and dentro(p.get('dataChiusura')):
                imp = float(p.get('importo') or 0)
                tot += imp
                righe.append('%s · proposta chiusa: %s%s · **%s**' % (_giorno(p['dataChiusura']), p.get('cliente') or '',
                             (' — ' + p['condominio']) if p.get('condominio') else '', _euro(imp)))
        for c in clienti.values():
            for d in c.get('delibere') or []:
                if dentro(d.get('data')):
                    imp = float(d.get('importo') or 0)
                    tot += imp
                    righe.append('%s · delibera %s: %s · **%s**' % (_giorno(d['data']), c.get('nome', ''), d.get('oggetto') or '', _euro(imp)))
        if righe:
            righe.append('Totale della settimana: **%s**' % _euro(tot))
        return righe

    # le righe con data si ordinano per giorno, non per testo («gio» verrebbe prima di «mer»)
    per_data = lambda coppie: [t for _, t in sorted(coppie, key=lambda x: str(x[0] or ''))]

    def f_attivita_sp():
        righe = [(c.get('data'), '%s · %s → %s%s' % (_giorno(c.get('data')), c.get('titolo') or 'Impegno', sp_testo(c['sottoprodotti']),
                                    (' — ' + c['nota'].strip()) if (c.get('nota') or '').strip() else ''))
                 for c in chiusure if c.get('esito') == 'fatto' and sp_testo(c.get('sottoprodotti'))]
        righe += [(n.get('data'), '%s · nota %s (%s) → %s' % (_giorno(n.get('data')), n['cliente'], n.get('tipo') or 'nota', sp_testo({k: 1 for k in n['sottoprodotti']})))
                  for n in note if n.get('sottoprodotti')]
        return per_data(righe)

    def f_altre():
        righe = [(c.get('data'), '%s · %s%s' % (_giorno(c.get('data')), c.get('titolo') or 'Impegno',
                                (' — ' + c['nota'].strip()) if (c.get('nota') or '').strip() else ''))
                 for c in chiusure if c.get('esito') == 'fatto' and not sp_testo(c.get('sottoprodotti'))]
        righe += [(n.get('data'), '%s · %s con %s%s' % (_giorno(n.get('data')), (n.get('tipo') or 'nota').capitalize(), n['cliente'],
                                        (': ' + n['argomenti']) if n.get('argomenti') else ''))
                  for n in note if not n.get('sottoprodotti')]
        righe += [(r['data'], '%s · %s (completata)' % (_giorno(r['data']), r['titolo'])) for r in rapide]
        return per_data(righe)

    def f_telefonate():
        conta, app = {}, []
        for p in ing.get('prospetti') or []:
            for s in p.get('storia') or []:
                if dentro(s.get('data')):
                    conta[s.get('esito')] = conta.get(s.get('esito'), 0) + 1
                    if s.get('esito') == 'appuntamento':
                        app.append('%s · appuntamento con %s' % (_giorno(s['data']), p.get('nome') or ''))
        if not conta:
            return []
        righe = ['Chiamate: **%d**' % sum(conta.values())]
        righe += ['%s: %d' % ((ing.get('esiti') or {}).get(k, k), n) for k, n in sorted(conta.items(), key=lambda t: -t[1])]
        return righe + app

    def f_comunicazioni():
        inviati, ricevuti, chi = {}, {}, set()
        for conv in ing.get('conversazioni') or []:
            can = 'mail' if conv.get('canale') == 'email' else 'WhatsApp'
            for m in conv.get('messaggi') or []:
                if not dentro(m.get('quando')):
                    continue
                dest = inviati if m.get('da') == 'io' else ricevuti
                dest[can] = dest.get(can, 0) + 1
                if conv.get('clienteId'):
                    chi.add(conv['clienteId'])
        righe = []
        if inviati:
            righe.append('Inviati: ' + ', '.join('%s %d' % (k, n) for k, n in inviati.items()))
        if ricevuti:
            righe.append('Ricevuti: ' + ', '.join('%s %d' % (k, n) for k, n in ricevuti.items()))
        if chi:
            righe.append('Clienti coinvolti: %d' % len(chi))
        return righe

    def f_clienti():
        toccati = {n['cliente'] for n in note}
        for conv in ing.get('conversazioni') or []:
            c = clienti.get(conv.get('clienteId'))
            if c and any(dentro(m.get('quando')) for m in conv.get('messaggi') or []):
                toccati.add(c.get('nome', ''))
        righe = ['Sentiti o visti: **%d** — %s' % (len(toccati), ', '.join(sorted(x for x in toccati if x)))] if toccati else []
        righe += ['%s · %s → stato %s' % (_giorno(c['statoDal']), c.get('nome', ''), c.get('statoManuale'))
                  for c in clienti.values() if c.get('statoManuale') and dentro(c.get('statoDal'))]
        return righe

    def f_fabbricati():
        righe, luoghi = [], ing.get('luoghi') or {}
        for lid, f in (ing.get('fabbricati') or {}).items():
            nome = luoghi.get(lid) or f.get('palazzo') or 'Fabbricato'
            if dentro((f.get('scheda') or {}).get('aggiornata')):
                righe.append((f['scheda']['aggiornata'], '%s · scheda aggiornata: %s' % (_giorno(f['scheda']['aggiornata']), nome)))
            foto = [x for x in f.get('foto') or [] if x.get('tipo') == 'sopralluogo' and dentro(x.get('quando'))]
            if foto:
                prima = min(x['quando'] for x in foto)
                righe.append((prima, '%s · %d foto del sopralluogo: %s' % (_giorno(prima), len(foto), nome)))
        for iv in ing.get('interviste') or []:
            if dentro(iv.get('inizio')) or dentro(iv.get('aggiornata')):
                cl = clienti.get(iv.get('clienteId')) or {}
                righe.append((iv.get('inizio'), '%s · intervista «%s» v%s%s · %d risposte' % (_giorno(iv.get('inizio')), iv.get('titolo') or '', iv.get('versione') or '',
                             (' con ' + cl['nome']) if cl.get('nome') else '', sum(1 for r in (iv.get('risposte') or {}).values() if r.get('v') or r.get('n')))))
        return per_data(righe)

    def f_non_fatte():
        righe = ['%s · %s non fatto%s' % (_giorno(c.get('data')), c.get('titolo') or 'Impegno',
                                          (' — ' + c['nota'].strip()) if (c.get('nota') or '').strip() else '')
                 for c in chiusure if c.get('esito') != 'fatto']
        s = ing.get('settimana_sp') or {}
        chiusa = (ing.get('oggi') or datetime.date.today()) > a
        for k, nome, meta, _ in ing['sp_meta']:
            n = int(s.get(k) or 0)
            if meta and n < meta / 2:
                righe.append('%s: %d su %d, %s' % (nome, n, meta, 'sotto la metà dell’obiettivo' if chiusa else 'ancora sotto la metà'))
        return righe

    fn = {'sottoprodotti': f_sottoprodotti, 'vendite': f_vendite, 'attivita-sottoprodotti': f_attivita_sp,
          'altre-attivita': f_altre, 'telefonate': f_telefonate, 'comunicazioni': f_comunicazioni,
          'clienti': f_clienti, 'fabbricati': f_fabbricati, 'non-fatte': f_non_fatte,
          'note': lambda: [x for x in (ing.get('note') or '').splitlines() if x.strip()]}
    sezioni = [dict(s, righe=fn[s['fonte']]() if s['fonte'] in fn else []) for s in modello['sezioni']]
    return {'settimana': ing['settimana'], 'da': da.isoformat(), 'a': a.isoformat(),
            'modello': {k: modello[k] for k in ('id', 'titolo', 'versione', 'creata', 'aggiornata', 'avvisi', 'registro', 'hash')},
            'sezioni': sezioni, 'note': ing.get('note') or ''}


def in_markdown(r, versione_dashboard, generato):
    m = r['modello']
    out = ['# Recap settimana %s (%s – %s)' % (r['settimana'], _giorno(r['da']), _giorno(r['a'])), '',
           '> Modello `%s` v%s (aggiornato %s) · Dashboard v%s (VgdV_Log) · generato il %s' %
           (m['id'], m['versione'], m['aggiornata'], versione_dashboard, generato.replace('T', ' ')), '']
    for s in r['sezioni']:
        out.append('## ' + s['titolo'])
        out.append('')
        out += ['- ' + x for x in s['righe']] or ['_Niente in questa settimana._']
        out.append('')
    return '\n'.join(out)
