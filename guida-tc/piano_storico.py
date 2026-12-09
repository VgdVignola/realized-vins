"""v3.81.0 — Piano di battaglia e report del lunedì come strumenti, con storico.

  * leggi_xlsm / importa: porta nello stato di VinS il PianoTC revisionato a mano (celle di testo e numeri),
    così i testi scritti a mano non si perdono e rigenerando l'xlsm non vengono sovrascritti;
  * proponi_testi: bozza dei testi del piano nel formato del 29/10/2026 (resoconto = solo fatto per cliente con data
    + nota complessiva; piano = previsti, già in agenda, da riprogrammare, da fare, come, note e miglioramenti);
  * controlla_testi: avvisi prima dell'invio (niente VinS, niente periodo, telefonate = totale);
  * relazione / testo_md / docx_bytes: la relazione del lunedì (bimestre/mese, previsto-fatto per settimana,
    pratiche una per una con valutazione passa/non passa, fattibilità dei numeri obbligatori con i tassi reali, richieste);
  * storico: per ogni settimana i piani generati/importati/inviati e le relazioni, con numeri previsti/fatti e note dette.
Funzioni pure: il server legge e scrive i file. Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import datetime
import hashlib
import io
import math
import re
import zipfile

import piano_tc as PTC

BLOCCHI = PTC.BLOCCHI
OFFSET = PTC.OFFSET
CONDIZIONI = {'ALLARME': 'Allarme', 'RISCHIO': 'Rischio', 'INVISIBILITÀ': 'Invisibilità', 'INVISIBILITA': 'Invisibilità',
              'RITMO DESIDERATO': 'Ritmo desiderato', 'ABBONDANZA': 'Abbondanza'}
CONTRATTO = ('appuntamenti', 'incontri', 'richieste', 'sopralluoghi', 'preventivi')
NOMI = {'telefonate': 'Telefonate', 'appuntamenti': 'Appuntamenti', 'incontri': 'Incontri', 'richieste': 'Richieste',
        'sopralluoghi': 'Sopralluoghi', 'preventivi': 'Preventivi', 'delibere': 'Delibere', 'venduto': 'Venduto', 'incassato': 'Incassato'}
MARGINE_TEL = 1.15      # istruzioni del 29/10: +15% di telefonate per influenza, assemblee e rinvii


# ------------------------------------------------------------------ lettura dell'xlsm
def _valori_foglio(dati):
    """{ref: valore} del primo foglio (testi inline, stringhe condivise, numeri); le formule restano senza valore"""
    from lxml import etree
    z = zipfile.ZipFile(io.BytesIO(dati))
    cond = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in etree.fromstring(z.read('xl/sharedStrings.xml')).findall(PTC.N + 'si'):
            cond.append(''.join(t.text or '' for t in si.iter(PTC.N + 't')))
    out = {}
    for c in etree.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(PTC.N + 'c'):
        t = c.get('t')
        if t == 'inlineStr':
            v = ''.join(x.text or '' for x in c.iter(PTC.N + 't'))
        else:
            ve = c.find(PTC.N + 'v')
            if ve is None or ve.text is None:
                continue
            if t == 's':
                v = cond[int(ve.text)]
            elif t in ('str', 'e'):
                v = ve.text
            else:
                try:
                    f = float(ve.text)
                    v = int(f) if f == int(f) else f
                except ValueError:
                    v = ve.text
        out[c.get('r')] = v
    return out


def leggi_xlsm(dati):
    """contenuto del PianoTC: intestazione e, per ogni blocco, obiettivo, consuntivi/previsioni delle 5 righe, condizione, resoconto, piano"""
    v = _valori_foglio(dati)
    info = {'numIso': v.get('C2'), 'data': v.get('E2'), 'area': v.get('H2'), 'blocchi': {}}
    for b in BLOCCHI:
        o = OFFSET[b]
        info['blocchi'][b] = {
            'obiettivo': v.get('A%d' % (18 + o)),
            'consuntivo': [v.get('J%d' % (17 + o + i)) for i in range(5)],
            'previsione': [v.get('K%d' % (17 + o + i)) for i in range(5)],
            'condizione': CONDIZIONI.get(str(v.get('D%d' % (23 + o)) or '').strip().upper(), str(v.get('D%d' % (23 + o)) or '').strip().capitalize()),
            'resoconto': str(v.get('D%d' % (24 + o)) or ''),
            'piano': str(v.get('D%d' % (25 + o)) or '')}
    return info


def _data_iso(s):
    s = str(s or '')
    m = re.match(r'(\d{1,2})[./](\d{1,2})[./](\d{4})', s)
    if m:
        return '%s-%02d-%02d' % (m.group(3), int(m.group(2)), int(m.group(1)))
    return s[:10] if re.match(r'\d{4}-\d{2}-\d{2}', s) else ''


def trova_settimana(lunedi_iso):
    """(mese, n) del calendario del Piano T.C. che contiene quel lunedì (cerca nel mese del lunedì e nei due vicini)"""
    d = datetime.date.fromisoformat(lunedi_iso)
    for dm in (0, 1, -1):
        a, m = d.year, d.month + dm
        if m == 13: a, m = a + 1, 1
        if m == 0: a, m = a - 1, 12
        mese = '%d-%02d' % (a, m)
        for s in PTC.settimane_mese(mese):
            if s['lunedi'] == lunedi_iso or s.get('dalPieno') == lunedi_iso or s['dal'] <= lunedi_iso <= s['al'] and s['lunedi'] <= lunedi_iso:
                return mese, s['n']
    return None, None


def impronta(w):
    """firma dei testi della settimana: per accorgersi se cambiano dopo l'import"""
    t = '\n'.join((w.get('resoconto') or {}).get(b, '') + '|' + (w.get('piano') or {}).get(b, '') + '|' + (w.get('condizione') or {}).get(b, '') for b in BLOCCHI)
    return hashlib.sha1(t.encode('utf-8')).hexdigest()[:12]


def importa(stato, info, nome, mese=None, n=None, ora=None):
    """scrive nello stato i testi e i numeri dell'xlsm revisionato. Ritorna (mese, n, riepilogo).
    Ogni cella di testo non vuota sostituisce quella dello stato (e la precedente resta nello storico); i numeri
    delle 5 righe del blocco si importano solo dove l'xlsm ha un valore; gli altri numeri dello stato non si toccano."""
    ora = ora or datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    if not (mese and n):
        lun = _data_iso(info.get('data'))
        if not lun:
            raise ValueError('data della settimana non leggibile nell’xlsm (cella E2)')
        mese, n = trova_settimana(lun)
        if not mese:
            raise ValueError('settimana %s non trovata nel calendario' % lun)
    m = stato.setdefault('mesi', {}).setdefault(mese, {'obiettivi': {}, 'mesePrecedente': {}, 'settimane': {}})
    ws = m.setdefault('settimane', {})
    w = ws.setdefault(str(n), {'previsione': {}, 'consuntivo': {}, 'condizione': {}, 'resoconto': {}, 'piano': {}, 'risposte': {}})
    for k in ('previsione', 'consuntivo', 'condizione', 'resoconto', 'piano'):
        w.setdefault(k, {})
    prima = {k: dict(w[k]) for k in ('condizione', 'resoconto', 'piano')}
    cambi = []
    for b, x in info['blocchi'].items():
        if x['obiettivo'] not in (None, '') and isinstance(x['obiettivo'], (int, float)) and not (m.setdefault('obiettivi', {}).get(b)):
            m['obiettivi'][b] = x['obiettivo']
        for i in range(5):
            if i + 1 > n:
                continue
            if isinstance(x['consuntivo'][i], (int, float)):
                wi = ws.setdefault(str(i + 1), {'previsione': {}, 'consuntivo': {}, 'condizione': {}, 'resoconto': {}, 'piano': {}, 'risposte': {}})
                if wi.setdefault('consuntivo', {}).get(b) != x['consuntivo'][i]:
                    cambi.append('%s settimana %d: %s → %s' % (NOMI.get(b, b), i + 1, wi['consuntivo'].get(b), x['consuntivo'][i]))
                    wi['consuntivo'][b] = x['consuntivo'][i]
        if isinstance(x['previsione'][n - 1], (int, float)):
            w['previsione'][b] = x['previsione'][n - 1]
        for k in ('condizione', 'resoconto', 'piano'):
            nuovo = x[k].strip() if isinstance(x[k], str) else ''
            if nuovo and nuovo != (w[k].get(b) or ''):
                w[k][b] = nuovo
                cambi.append('%s %s' % (NOMI.get(b, b) if b in NOMI else b.capitalize(), k))
    w['manuale'] = {'il': ora, 'file': nome, 'impronta': impronta(w)}
    w.setdefault('storicoTesti', []).append({'il': ora, 'evento': 'prima dell’import di ' + nome, 'testi': prima})
    return mese, n, {'cambi': cambi, 'celle': sum(1 for b in BLOCCHI for k in ('resoconto', 'piano') if w[k].get(b))}


# ------------------------------------------------------------------ controlli prima dell'invio
def controlla_testi(w):
    """avvisi sulle celle di testo del piano, secondo le regole fisse del 29/10/2026"""
    avv = []
    for b in BLOCCHI:
        for k, nome in (('resoconto', 'resoconto'), ('piano', 'piano')):
            t = (w.get(k) or {}).get(b) or ''
            if re.search(r'vins', t, re.I):
                avv.append('%s, %s: cita VinS — il testo va al capo, tolgo il riferimento' % (b.capitalize(), nome))
            if re.search(r'^\s*(periodo|settimana\s+\d+|dal\s+\d{1,2}/\d{1,2}\s+al\b)|\bdal\s+\d{1,2}/\d{1,2}\s+al\s+\d{1,2}/\d{1,2}', t, re.I | re.M):
                avv.append('%s, %s: scrive il periodo; non va nelle celle' % (b.capitalize(), nome))
            if len(t.splitlines()) > 26:
                avv.append('%s, %s: %d righe, nel file non si legge (massimo 15–20 di elenco + 4–6 descrittive)' % (b.capitalize(), nome, len(t.splitlines())))
    return avv


# ------------------------------------------------------------------ bozza dei testi
def _lun(sett):
    return datetime.date.fromisoformat(sett.get('lunedi') or sett.get('dalPieno') or sett['dal'])


def finestre(mese, n):
    """periodo del resoconto (giovedì dell'invio precedente → mercoledì) e del piano (giovedì dell'invio → mercoledì dopo)"""
    s = next(x for x in PTC.settimane_mese(mese) if x['n'] == n)
    l = _lun(s)
    return {'invio': (l + datetime.timedelta(days=3)).isoformat(),
            'resoconto': ((l - datetime.timedelta(days=4)).isoformat(), (l + datetime.timedelta(days=2)).isoformat()),
            'piano': ((l + datetime.timedelta(days=3)).isoformat(), (l + datetime.timedelta(days=9)).isoformat())}


def _cognome(nome):
    """cognome da «Nome Cognome» di Albert; se il nome è ripetuto («Fusco Santoro Fusco Santoro») è già il cognome"""
    p = [x for x in re.split(r'\s+', (nome or '').strip()) if x]
    if len(p) >= 2 and len(p) % 2 == 0 and p[:len(p) // 2] == p[len(p) // 2:]:
        p = p[:len(p) // 2]
        p = [x for x in p if x.lower() != 'studio'] or p
        return ' '.join(p)
    p = [x for x in p if x.lower() not in ('studio', 'avv.', 'ing.', 'arch.', 'dott.', 'amm.')] or p
    if not p:
        return '?'
    i = len(p) - 1
    while i > 0 and p[i - 1].lower() in ('de', 'di', 'del', 'della', 'lo', 'la', 'da', 'dal', 'dello'):
        i -= 1
    return ' '.join(p[i:])


def _data_evento(x):
    """data dell'attività: in Albert spesso è il giorno della registrazione; se la nota dice «il 20 10» si usa quella (±10 giorni)"""
    return _data_evento2(x)[0]


def _data_evento2(x):
    """(data, ricavata_dalla_nota)"""
    d = datetime.date.fromisoformat(x['data'])
    for g, mm in re.findall(r'(?<!\d)(\d{1,2})[ /.](\d{1,2})(?!\d)', x.get('note') or ''):
        try:
            c = datetime.date(d.year, int(mm), int(g))
        except ValueError:
            continue
        if abs((c - d).days) <= 10:
            return c.isoformat(), True
    return x['data'], False


def _gm(iso):
    return datetime.date.fromisoformat(iso).strftime('%d/%m')


def proponi_testi(stato, mese, n, attivita, agenda_voci, offerte=None, con_giovedi=False):
    """{blocco: {'resoconto': str, 'piano': str}} secondo le istruzioni del 29/10. Parte dai dati verificabili (attività di Albert,
    agenda, offerte): ciò che non si sa resta come segnaposto da completare a mano (mai inventato)."""
    m = (stato.get('mesi') or {}).get(mese) or {}
    ws = m.get('settimane') or {}
    w = ws.get(str(n)) or {}
    ob = m.get('obiettivi') or {}
    fin = finestre(mese, n)
    da, a = fin['resoconto']
    if con_giovedi:
        a = fin['invio']
    cons = w.get('consuntivo') or {}
    prev = w.get('previsione') or {}
    fatte = {'incontri': {}, 'sopralluoghi': {}}
    tutte = {}
    for x in attivita or []:
        k = {'Incontro': 'incontri', 'Sopralluogo': 'sopralluoghi'}.get(x.get('tipo'))
        if not k or not x.get('data'):
            continue
        d, ricavata = _data_evento2(x)
        tutte.setdefault((_cognome(x.get('soggetto')), k), []).append((d, ricavata, x))
    for (c, k), lst in tutte.items():
        certe = [t for t in lst if t[1]]
        scelte = certe or lst
        dentro = [t for t in scelte if da <= t[0] <= a]
        if not dentro or (not certe and any(t[1] and not (da <= t[0] <= a) for t in lst)):
            continue
        fatte[k][(c, k)] = (min(t[0] for t in dentro), dentro[0][2])
    righe = {k: ['%s — %s — %s' % (c, 'incontro fatto' if k == 'incontri' else 'sopralluogo fatto', _gm(d)) for (c, _), (d, _x) in sorted(v.items(), key=lambda t: t[1][0])]
             for k, v in fatte.items()}
    righe['preventivi'] = []
    for o in offerte or []:
        d = (o.get('data') or o.get('generata') or '')[:10]
        if da <= d <= a:
            tot = o.get('totale')
            righe['preventivi'].append('%s — offerta %s — %s%s' % (_cognome((o.get('cliente') or '').split('—')[-1]) if o.get('cliente') else '?', 'compilata', _gm(d),
                                                              (' (%s €)' % format(int(round(float(tot))), ',').replace(',', '.')) if tot else ''))
    nuovo = _mese_dopo(mese)
    pa, pb = fin['piano']
    agenda = []
    for v in agenda_voci or []:
        d = v.get('data') or ''
        t = (v.get('t') or '')
        if pa <= d <= pb and re.search(r'incontro|sopralluogo|appuntamento|consegna|preventiv', t, re.I) and not re.search(r'richiamare|inviare', t, re.I):
            agenda.append((d, v.get('ora') or '', t))
    agenda.sort()
    riga_agenda = {'incontri': [], 'sopralluoghi': [], 'preventivi': []}
    for d, ora, t in agenda:
        k = 'sopralluoghi' if re.search(r'sopralluogo', t, re.I) else 'preventivi' if re.search(r'consegna|preventiv', t, re.I) else 'incontri'
        riga_agenda[k].append('%s %s%s' % (t.split(' — ')[-1] if ' — ' in t else t, _gm(d), (' ore ' + ora) if ora else ''))
    tel = cons.get('telefonate')
    nota = {}
    for b in ('incontri', 'sopralluoghi', 'preventivi'):
        mese_fatto = sum(float((((ws.get(str(i)) or {}).get('consuntivo')) or {}).get(b) or 0) for i in range(1, n + 1))
        p = ('%d%%' % round(100 * mese_fatto / float(ob[b]))) if ob.get(b) else '—'
        nota[b] = 'NOTA COMPLESSIVA: %s %s%s, mese %s su %s (%s).' % (b, _num(cons.get(b)), (' su %s previsti' % _num(prev.get(b))) if prev.get(b) not in (None, '') else '', _num(mese_fatto), _num(ob.get(b)), p)
    if tel not in (None, ''):
        nota['incontri'] += ' Telefonate %s, comprese le richiamate sullo stesso soggetto e quelle senza risposta; appuntamenti fissati %s.' % (_num(tel), _num(cons.get('appuntamenti')))
    nota['incontri'] += ' Causa: [da scrivere].'
    out = {}
    for b in ('incontri', 'sopralluoghi', 'preventivi'):
        res = '\n'.join(righe[b] or ['[nessuna attività registrata su Albert nel periodo]']) + '\n' + nota[b]
        pia = ('Traguardo %s: %s (da %s).\nPREVISTI: %s.\nGIÀ IN AGENDA: %s\nDA RIPROGRAMMARE: [saltati e motivo]\nDA FARE: [con chi e entro quando]\n'
               'COME: [telefonate, sessioni, tassi]\nNOTE E MIGLIORAMENTI: [casi della settimana]') % (
            nuovo['nome'], _num(nuovo['contratto'].get(b)) or '[da definire con l’RC]', 'contratto',
            _num(prev.get(b)) or '[numero]', '; '.join(riga_agenda[b]) or 'nessuna attività fissata')
        out[b] = {'resoconto': res, 'piano': pia}
    for b in ('venduto', 'incassato'):
        verbo = 'delibere' if b == 'venduto' else 'incassi'
        res = ('Nessuna %s nel periodo.' % ('delibera' if b == 'venduto' else 'incasso')) if not cons.get(b) else '[elenco per cliente con importo e data]'
        res += '\nNOTA COMPLESSIVA: %s %s € su %s € previsti, mese %s € su %s €.' % (b, _num(cons.get(b)), _num(prev.get(b)),
                                                                            _num(sum(float((((ws.get(str(i)) or {}).get('consuntivo')) or {}).get(b) or 0) for i in range(1, n + 1))), _num(ob.get(b)))
        out[b] = {'resoconto': res, 'piano': 'GIÀ IN AGENDA: [richiami e attese con importo]\nDA FARE: [azioni]\nCOME: ogni giorno scadenze e fatture su Albert; telefonata, incontro, mail.\nNOTE E MIGLIORAMENTI: [casi della settimana]'}
    return out


def _num(v):
    if v in (None, ''):
        return ''
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(round(f, 1)).replace('.', ',')
    except (TypeError, ValueError):
        return str(v)


def _mese_dopo(mese):
    a, m = map(int, mese.split('-'))
    a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    k = '%d-%02d' % (a, m)
    nomi = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
    return {'mese': k, 'nome': nomi[m - 1], 'contratto': {}}


# ------------------------------------------------------------------ relazione del lunedì
def _contratto_mese(stato, mese):
    return (((stato.get('impostazioni') or {}).get('contratto') or {}).get('mesi') or {}).get(mese) or {}


def tassi(stato, mese, n):
    """tassi reali del mese fino alla settimana n (somme dei consuntivi) e della sola settimana n"""
    ws = ((stato.get('mesi') or {}).get(mese) or {}).get('settimane') or {}

    def somma(da, a):
        return {b: sum(float(((ws.get(str(i)) or {}).get('consuntivo') or {}).get(b) or 0) for i in range(da, a + 1)) for b in ('telefonate', 'appuntamenti', 'incontri', 'richieste', 'sopralluoghi', 'preventivi')}
    out = []
    for etichetta, c in (('mese', somma(1, n)), ('settimana', somma(n, n))):
        r = {}
        for k, (da, a) in {'tel_app': ('telefonate', 'appuntamenti'), 'app_inc': ('appuntamenti', 'incontri'), 'inc_sop': ('incontri', 'sopralluoghi'), 'sop_prev': ('sopralluoghi', 'preventivi')}.items():
            r[k] = {'su': c[da], 'fatti': c[a], 'tasso': (c[a] / c[da]) if c[da] else None}
        out.append((etichetta, r))
    return dict(out)


def fattibilita(stato, mese_target, tassi_reali):
    """quanti incontri, appuntamenti e telefonate servono per i numeri obbligatori del mese_target con i tassi reali"""
    T = _contratto_mese(stato, mese_target)
    if not T:
        return None
    r = tassi_reali

    def inv(k, fallback):
        t = r[k]['tasso']
        return t if t else fallback
    t_ta, t_ai, t_is, t_sp = inv('tel_app', 0.25), inv('app_inc', 0.75), inv('inc_sop', 0.69), inv('sop_prev', 0.55)
    inc_per_sop = (T.get('sopralluoghi') or 0) / t_is
    sop_per_prev = (T.get('preventivi') or 0) / t_sp
    inc_per_prev = sop_per_prev / t_is
    inc = max(T.get('incontri') or 0, inc_per_sop, inc_per_prev)
    app = max(T.get('appuntamenti') or 0, inc / t_ai)
    tel = app / t_ta
    sett = PTC.settimane_mese(mese_target)
    return {'mese': mese_target, 'obiettivi': {k: T.get(k) for k in CONTRATTO}, 'periodo': T.get('periodo', ''),
            'conIncontriObbligatori': {'sopralluoghi': round((T.get('incontri') or 0) * t_is, 1), 'preventivi': round((T.get('incontri') or 0) * t_is * t_sp, 1)},
            'incontriNecessari': math.ceil(inc - 1e-9), 'appuntamentiNecessari': math.ceil(app - 1e-9),
            'telefonateNecessarie': math.ceil(tel - 1e-9), 'telefonateConMargine': math.ceil(tel * MARGINE_TEL - 1e-9),
            'telefonateSettimana': math.ceil(tel * MARGINE_TEL / max(1, len(sett)) - 1e-9), 'settimane': len(sett),
            'tassiUsati': {'tel_app': t_ta, 'app_inc': t_ai, 'inc_sop': t_is, 'sop_prev': t_sp},
            'pochiCasi': any((r[k]['su'] or 0) < 10 for k in r)}


def trova_mese_bimestre(mese):
    return mese


def relazione(stato, mese, n, offerte=None, oggi=None):
    """dati della relazione per la riunione del lunedì che segue la settimana n del mese. Parti automatiche dai numeri del Piano T.C.;
    parti scritte a mano (stato['relazioni'][mese|n]['bozza']): sintesi, bimestre «fatto su Albert», pratiche, richieste, note dette"""
    cal = PTC.settimane_mese(mese)
    s = next((x for x in cal if x['n'] == n), cal[-1])
    m = (stato.get('mesi') or {}).get(mese) or {}
    ws = m.get('settimane') or {}
    chiave = '%s|%d' % (mese, n)
    rel = (stato.get('relazioni') or {}).get(chiave) or {}
    bozza = rel.get('bozza') or {}
    lun = _lun(s)
    riunione = (lun + datetime.timedelta(days=7)).isoformat()
    con = _contratto_mese(stato, mese)
    # bimestre: «fatto» da Albert (scritto a mano) oppure i consuntivi del mese
    fatto_mese = {b: sum(float(((ws.get(str(i)) or {}).get('consuntivo') or {}).get(b) or 0) for i in range(1, n + 1)) for b in CONTRATTO}
    albert = bozza.get('bimestreAlbert') or {}
    bim = []
    for b in CONTRATTO:
        o = con.get(b)
        f = albert.get(b)
        bim.append({'b': b, 'obiettivo': o, 'fatto': f if f not in (None, '') else fatto_mese[b], 'daAlbert': f not in (None, ''),
                    'mancano': max(0, (o or 0) - float(f if f not in (None, '') else fatto_mese[b])), 'porto': (bozza.get('porto') or {}).get(b, '')})
    tab = []
    for sx in cal:
        if sx['n'] > n:
            break
        w = ws.get(str(sx['n'])) or {}
        tab.append({'n': sx['n'], 'iso': sx['iso'], 'dal': sx['dal'], 'al': sx['al'],
                    'previsto': {b: (w.get('previsione') or {}).get(b) for b in ('telefonate', 'incontri', 'sopralluoghi', 'preventivi', 'venduto')},
                    'fatto': {b: (w.get('consuntivo') or {}).get(b) for b in ('telefonate', 'incontri', 'sopralluoghi', 'preventivi', 'venduto')}})
    tr = tassi(stato, mese, n)
    base = bozza.get('baseTassi') if bozza.get('baseTassi') in ('mese', 'settimana') else 'mese'
    ultimo_mese = cal[-1]['n'] == n
    target = _mese_dopo(mese)['mese']
    pratiche = bozza.get('pratiche')
    if pratiche is None:
        pratiche = [{'nome': (o.get('cliente') or '').split('—')[0].strip() or o.get('nome', ''), 'stato': 'Offerta %s%s' % (o.get('protocollo') or '', (' · ' + format(int(round(float(o['totale']))), ',').replace(',', '.') + ' €') if o.get('totale') else ''),
                      'valutazione': 'da valutare', 'passo': ''} for o in (offerte or [])[:15]]
    return {'mese': mese, 'n': n, 'iso': s['iso'], 'settimana': s, 'riunione': riunione, 'area': (stato.get('impostazioni') or {}).get('area', 'NAPOLI 1'),
            'periodo': con.get('periodo', ''), 'bimestre': bim, 'settimane': tab, 'tassi': tr,
            'fattibilita': fattibilita(stato, target, tr[base]), 'baseTassi': base, 'target': target, 'ultimoMese': ultimo_mese,
            'sintesi': bozza.get('sintesi') or [], 'pratiche': pratiche, 'richieste': bozza.get('richieste') or [],
            'noteDette': bozza.get('noteDette', ''), 'noteRisposte': bozza.get('noteRisposte', ''),
            'versioni': rel.get('versioni') or []}


def _pct(x):
    return '—' if x is None else '%d%%' % round(100 * x)


def testo_md(r):
    """la relazione in testo (Markdown): è il documento che si legge e si porta in riunione"""
    L = []
    rid = datetime.date.fromisoformat(r['riunione']).strftime('%d/%m/%Y')
    L += ['# Relazione per la riunione di lunedì %s' % rid, '',
          'Settimana %d (%s) · %s%s' % (r['n'], r['iso'], r['area'], (' · ' + r['periodo']) if r['periodo'] else ''), '']
    if r['sintesi']:
        L += ['## 1. In sintesi'] + ['- ' + x for x in r['sintesi']] + ['']
    L += ['## 2. Dove sono (%s)' % (r['periodo'] or r['mese']), '', '| Sottoprodotto | Obiettivo | Fatto | Mancano | Cosa porto |', '|---|---:|---:|---:|---|']
    for x in r['bimestre']:
        L.append('| %s | %s | %s%s | %s | %s |' % (NOMI[x['b']], _num(x['obiettivo']), _num(x['fatto']), '' if x['daAlbert'] else '*', _num(x['mancano']), x['porto'] or ''))
    if any(not x['daAlbert'] for x in r['bimestre']):
        L += ['', '*numero del Piano T.C. del mese, non ancora allineato con Albert.']
    L += ['', '## 3. Settimana per settimana (previsto / fatto)', '', '| Settimana | Telefonate | Incontri | Sopralluoghi | Preventivi | Venduto |', '|---|---|---|---|---|---|']
    for t in r['settimane']:
        L.append('| %d | %s |' % (t['n'], ' | '.join('%s / %s' % (_num(t['previsto'][b]) or '—', _num(t['fatto'][b]) or '—') for b in ('telefonate', 'incontri', 'sopralluoghi', 'preventivi', 'venduto'))))
    L += ['', '## 4. Pratiche una per una', '', '| Pratica | Stato | Valutazione | Prossimo passo |', '|---|---|---|---|']
    for p in r['pratiche']:
        L.append('| **%s** | %s | **%s** | %s |' % (p.get('nome', ''), p.get('stato', ''), p.get('valutazione', ''), p.get('passo', '')))
    f = r['fattibilita']
    if f:
        t = r['tassi'][r['baseTassi']]
        L += ['', '## 5. %s: i numeri obbligatori e come li raggiungo' % r['target'], '',
              'Obbligatori (%s): ' % (f['periodo'] or r['target']) + ', '.join('%s %s' % (NOMI[k].lower(), _num(v)) for k, v in f['obiettivi'].items()) + '.', '',
              '**Fattibilità con i miei tassi reali (%s):**' % ('mese fino a questa settimana' if r['baseTassi'] == 'mese' else 'solo questa settimana')]
        for k, tx in (('tel_app', 'Da telefonata ad appuntamento'), ('app_inc', 'Da appuntamento a incontro'), ('inc_sop', 'Da incontro a sopralluogo'), ('sop_prev', 'Da sopralluogo a preventivo')):
            L.append('- %s: %s su %s (%s).' % (tx, _num(t[k]['fatti']), _num(t[k]['su']), _pct(t[k]['tasso'])))
        L += ['', 'Con %s incontri ottengo circa %s sopralluoghi e circa %s preventivi nuovi. Per arrivare ai numeri obbligatori servono circa **%d incontri**, **%d appuntamenti** e **%d telefonate** nel mese '
              '(con il margine del 15%% per influenza, assemblee e rinvii: %d, cioè circa %d a settimana su %d settimane).' % (
                  _num(f['obiettivi']['incontri']), _num(f['conIncontriObbligatori']['sopralluoghi']), _num(f['conIncontriObbligatori']['preventivi']),
                  f['incontriNecessari'], f['appuntamentiNecessari'], f['telefonateNecessarie'], f['telefonateConMargine'], f['telefonateSettimana'], f['settimane'])]
        if f['pochiCasi']:
            L.append('')
            L.append('Alcuni tassi si basano su meno di 10 casi: sono un’indicazione, non un dato.')
    if r['richieste']:
        L += ['', '## 6. Richieste alla riunione'] + ['%d. %s' % (i + 1, x) for i, x in enumerate(r['richieste'])]
    if r['noteDette']:
        L += ['', '## Note dette in riunione', r['noteDette']]
    if r['noteRisposte']:
        L += ['', '## Risposte e decisioni', r['noteRisposte']]
    return '\n'.join(L) + '\n'


def docx_bytes(r):
    """stesso contenuto del testo, in Word (tabelle vere)"""
    import docx
    from docx.shared import Pt, Cm
    import report_riunione as RR
    d = docx.Document()
    d.styles['Normal'].font.name = 'Calibri'; d.styles['Normal'].font.size = Pt(10)
    for sez in d.sections:
        sez.left_margin = sez.right_margin = Cm(1.8); sez.top_margin = sez.bottom_margin = Cm(1.5)
    riga = [l for l in testo_md(r).splitlines()]
    i = 0
    while i < len(riga):
        l = riga[i]
        if l.startswith('# '):
            d.add_heading(l[2:], 0)
        elif l.startswith('## '):
            RR._titolo(d, l[3:], 1)
        elif l.startswith('|'):
            blocco = []
            while i < len(riga) and riga[i].startswith('|'):
                if not re.match(r'^\|[-:| ]+\|$', riga[i]):
                    blocco.append([c.strip().replace('**', '') for c in riga[i].strip('|').split('|')])
                i += 1
            RR._tabella(d, blocco)
            continue
        elif l.startswith('- '):
            p = d.add_paragraph(l[2:].replace('**', ''), style='List Bullet')
        elif l.strip():
            p = d.add_paragraph()
            for j, parte in enumerate(l.split('**')):
                run = p.add_run(parte); run.bold = j % 2 == 1
        i += 1
    out = io.BytesIO(); d.save(out)
    return out.getvalue()


# ------------------------------------------------------------------ storico
def storico(stato):
    """le settimane in ordine dalla più recente: piani (generati, importati, inviati), relazioni, numeri e note"""
    per = {}
    for v in stato.get('archivio') or []:
        k = (v['mese'], v['n'])
        per.setdefault(k, {'piani': [], 'relazioni': []})['piani'].append(dict(v, evento=v.get('evento') or ('inviato' if '_INVIATO_' in v.get('file', '') else 'generato')))
    for k, rel in (stato.get('relazioni') or {}).items():
        mese, n = k.split('|')
        per.setdefault((mese, int(n)), {'piani': [], 'relazioni': []})['relazioni'] += rel.get('versioni') or []
    for v in stato.get('report') or []:
        if v.get('tipo') == 'riunione-lunedi':
            per.setdefault((v['mese'], v['n']), {'piani': [], 'relazioni': []})['relazioni'].append(dict(v, evento='report Word', stato='generato'))
    out = []
    for (mese, n), x in per.items():
        sett = next((s for s in PTC.settimane_mese(mese) if s['n'] == n), {})
        w = (((stato.get('mesi') or {}).get(mese) or {}).get('settimane') or {}).get(str(n)) or {}
        x['piani'].sort(key=lambda v: v.get('il', ''))
        x['relazioni'].sort(key=lambda v: v.get('il', ''))
        for i, v in enumerate(x['piani']):
            v['versione'] = i + 1
        for i, v in enumerate(x['relazioni']):
            v['versione'] = i + 1
        out.append(dict(x, mese=mese, n=n, iso=sett.get('iso', ''), dal=sett.get('dal', ''), al=sett.get('al', ''),
                        inviato=w.get('inviato'), manuale=w.get('manuale'), noteInvio=w.get('noteInvio', ''),
                        consuntivo=w.get('consuntivo') or {}, previsione=w.get('previsione') or {}))
    out.sort(key=lambda s: (s['mese'], s['n']), reverse=True)
    return out
