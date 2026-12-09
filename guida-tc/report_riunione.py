"""v3.8.0 — Report per la riunione del lunedì 9:00 (piano di battaglia discusso in gruppo).

Mette insieme in un documento di 2–3 pagine:
  1. numeri del mese e della settimana chiusa (Piano T.C.), con condizione operativa;
  2. resoconto e piano di battaglia scritti da Vincenzo;
  3. programmazione della settimana nuova: obiettivi, recupero, capacità dell'agenda (blocchi liberi
     meno sovrapposizioni), agenda giorno per giorno;
  4. previsionale venduto (preventivi aperti) e fatture da incassare;
  5. numeri da confermare e domande per RA/RC.
Funzioni pure: il server passa i dati letti dai file e salva il .docx nell'archivio del Piano T.C.
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import datetime
import io
import math
import re

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

import piano_tc as PTC

BLOCCHI = ['telefonate', 'appuntamenti', 'incontri', 'richieste', 'sopralluoghi', 'preventivi', 'delibere', 'venduto', 'incassato']
NOMI = {'telefonate': 'Telefonate', 'appuntamenti': 'Appuntamenti', 'incontri': 'Incontri', 'richieste': 'Richieste',
        'sopralluoghi': 'Sopralluoghi', 'preventivi': 'Preventivi', 'delibere': 'Delibere', 'venduto': 'Venduto', 'incassato': 'Incassato'}
# v3.9.0 — i sottoprodotti del contratto (Allegato 2, fisso mensile): sono loro l'obiettivo del mese (consiglio dell'RC, 11/10/2026)
CONTRATTO = ('appuntamenti', 'incontri', 'richieste', 'sopralluoghi', 'preventivi')
# cosa fare quando un sottoprodotto è sotto il passo del mese (mansionario e regole d'area)
AZIONI = {
    'telefonate': 'Sessioni mar e gio 9:00–11:00 (mai il lunedì), ogni chiamata su Albert sul momento; aggiungere ven 9:00–10:00 se la resa cala.',
    'appuntamenti': 'Servono circa {tel} telefonate per {n} appuntamenti (resa della settimana chiusa: {resa}). A ogni appuntamento chiedere 2–5 nominativi.',
    'incontri': 'Confermare ogni appuntamento il giorno prima (promemoria WhatsApp); riempire i blocchi incontri partendo da chi è già in contatto.',
    'richieste': 'In ogni incontro proporre il sopralluogo gratuito e farselo chiedere: 1 richiesta ogni 2 incontri.',
    'sopralluoghi': 'Fissare il sopralluogo entro 48 ore dalla richiesta, raggruppati per zona; invitare l’amministratore o un consigliere.',
    'preventivi': 'Preventivo entro 2 giorni dal sopralluogo (privati), consegna a mano e telefonata dopo 2 giorni.',
    'delibere': 'Seguire i preventivi aperti fino all’assemblea: chiedere sempre la data della decisione.',
    'venduto': 'Priorità ai preventivi con assemblea in calendario; proporre le offerte del mese ai clienti attivi.',
    'incassato': 'Ogni giorno scadenze e fatture su Albert; telefonata, incontro, mail; rinegoziare le scadute a 4 settimane.',
}
EURO = ('venduto', 'incassato')
GIORNI = ['Lunedì', 'Martedì', 'Mercoledì', 'Giovedì', 'Venerdì', 'Sabato', 'Domenica']
# blocchi dell'agenda tipo che danno capacità: parola chiave nel titolo -> sottoprodotto
CAPACITA = [('blocco incontri', 'incontri'), ('blocco sopralluoghi', 'sopralluoghi'), ('preventiv', 'preventivi'),
            ('telefonate', 'telefonate')]
TEL_PER_ORA = 10          # telefonate per ora nelle sessioni del mar/gio (40 in 2 sessioni da 2 ore)
ROUTINE = ('controllo fatture', 'nota vocale', 'albert: inserimento', 'slot mail')
BLU = RGBColor(0x1E, 0x3A, 0x8A)
GRIGIO = RGBColor(0x5B, 0x68, 0x80)


def euro(v):
    try:
        v = float(v or 0)
    except (TypeError, ValueError):
        return str(v)
    s = '{:,.2f}'.format(v).replace(',', 'X').replace('.', ',').replace('X', '.')
    return '€ ' + (s[:-3] if s.endswith(',00') else s)


def fmt(b, v):
    if v in (None, ''):
        return '—'
    if b in EURO:
        return euro(v)
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(round(f, 1)).replace('.', ',')
    except (TypeError, ValueError):
        return str(v)


def _min(ora):
    try:
        h, m = str(ora or '0:0').split(':')[:2]
        return int(h) * 60 + int(m)
    except ValueError:
        return 0


def voci_del_giorno(agenda, g):
    """voci singole e ricorrenti di quel giorno (come _nv_giornata del server), con natura e durata"""
    gs, js = g.isoformat(), (g.weekday() + 1) % 7
    dis = agenda.get('disattivate') or {}
    out = []
    for v in agenda.get('voci', []):
        if v.get('attiva') is False or ('%s|%s' % (v.get('id'), gs)) in dis:
            continue
        if v.get('tipo') == 'una':
            ok = v.get('data') == gs
        elif v.get('tipo') == 'settimanale':
            ok = js in (v.get('giorni') or []) and (not v.get('dal') or v['dal'] <= gs) and (not v.get('al') or v['al'] >= gs)
        else:
            ok = False
        if ok:
            ini = _min(v.get('ora'))
            out.append({'ora': v.get('ora', ''), 'ini': ini, 'fine': ini + int(v.get('durata') or 30), 't': v.get('t', ''),
                        'fascia': v.get('natura') == 'fascia', 'una': v.get('tipo') == 'una', 'id': v.get('id')})
    return sorted(out, key=lambda x: x['ini'])


def capacita_settimana(agenda, giorni):
    """per ogni giorno: blocchi utili (fasce dell'agenda tipo) e quelli coperti da un impegno singolo che si sovrappone"""
    cap = {b: 0 for _, b in CAPACITA}
    persi, righe = [], []
    for g in giorni:
        voci = voci_del_giorno(agenda, g)
        impegni = [v for v in voci if not v['fascia'] and not any(r in v['t'].lower() for r in ROUTINE)]
        for v in voci:
            if not v['fascia']:
                continue
            b = next((b for k, b in CAPACITA if k in v['t'].lower()), None)
            if not b:
                continue
            m = re.search(r'\((\d+)\)', v['t'])
            n = int(m.group(1)) if m else (round((v['fine'] - v['ini']) / 60 * TEL_PER_ORA) if b == 'telefonate' else 1)
            urto = next((i for i in impegni if i['ini'] < v['fine'] and i['fine'] > v['ini']
                         and not i['t'].lower().startswith(('rispondere', 'inviare', 'mandare'))), None)
            if urto:
                persi.append('%s %s: «%s» si sovrappone a «%s»' % (GIORNI[g.weekday()], v['ora'], v['t'], urto['t']))
            else:
                cap[b] += n
        righe.append((g, voci))
    return cap, persi, righe


def previsionale(offerte, manuale):
    """preventivi aperti: ultima versione per cliente e indirizzo, più le righe scritte a mano nel Piano T.C."""
    visti, out = set(), []
    for r in manuale or []:
        out.append(dict(r, fonte='piano'))
        visti.add((r.get('indirizzo') or '').lower()[:25])
    for o in sorted(offerte or [], key=lambda x: x.get('generata') or x.get('data') or '', reverse=True):
        k = (o.get('indirizzo') or '').lower()[:25]
        if k in visti:
            continue
        visti.add(k)
        out.append({'cliente': o.get('cliente', ''), 'indirizzo': o.get('indirizzo', ''), 'data': o.get('data', ''),
                    'importo': o.get('totale'), 'consegna': '', 'assemblea': '', 'probabilita': '', 'fonte': 'offerte'})
    return out


def genera(piano, agenda, offerte, sopralluoghi, mese, n, oggi=None):
    """dati del report per la settimana n del mese (la settimana da programmare); la chiusa è n-1"""
    oggi = oggi or datetime.date.today()
    m = (piano.get('mesi') or {}).get(mese) or {}
    cal = PTC.settimane_mese(mese)
    s = next((x for x in cal if x['n'] == n), cal[-1])
    ws = m.get('settimane') or {}
    chiusa = ws.get(str(n - 1)) or {}
    nuova = ws.get(str(n)) or {}
    ob = m.get('obiettivi') or {}
    fatto = {b: sum(float(((ws.get(str(x['n'])) or {}).get('consuntivo') or {}).get(b) or 0) for x in cal if x['n'] < n) for b in BLOCCHI}
    prev_chiusa = chiusa.get('previsione') or {}
    contratto = (((piano.get('impostazioni') or {}).get('contratto') or {}).get('mesi') or {}).get(mese) or {}
    chiuse, restano = n - 1, max(1, len(cal) - n + 1)
    numeri = []
    for b in BLOCCHI:
        o = ob.get(b)
        c = (chiusa.get('consuntivo') or {}).get(b)
        recupero = max(0.0, float(prev_chiusa.get(b) or 0) - float(c or 0)) if prev_chiusa.get(b) not in (None, '') else 0
        pv = (nuova.get('previsione') or {}).get(b)
        # v3.9.0 — passo del mese: dove dovresti essere oggi e quanto serve a settimana per chiudere il mese
        atteso = round(float(o) * chiuse / len(cal), 1) if o else None
        manca = max(0.0, float(o) - fatto[b]) if o else None
        numeri.append({'b': b, 'obiettivo': o, 'contratto': contratto.get(b), 'fatto': fatto[b],
                       'pct': round(100 * fatto[b] / float(o)) if o else None,
                       'prevChiusa': prev_chiusa.get(b), 'consChiusa': c, 'condizione': (chiusa.get('condizione') or {}).get(b, ''),
                       'stima': ((chiusa.get('stime') or {}).get(b) or ''),
                       'previsione': pv, 'recupero': recupero,
                       'conRecupero': (float(pv) + recupero) if pv not in (None, '') else None,
                       'atteso': atteso, 'scarto': (fatto[b] - atteso) if atteso is not None else None,
                       'manca': manca, 'serveSett': (None if manca is None else
                                                     round(manca / restano) if b in EURO else math.ceil(manca / restano - 1e-9))})
    dal = datetime.date.fromisoformat(s.get('dalPieno') or s['dal'])
    giorni = [dal + datetime.timedelta(days=i) for i in range(5) if (dal + datetime.timedelta(days=i)).isoformat() <= s['al']]
    cap, persi, righe = capacita_settimana(agenda, giorni)
    # azioni per allinearsi: solo per i sottoprodotti sotto il passo del mese
    cons_c = chiusa.get('consuntivo') or {}
    resa = (float(cons_c.get('appuntamenti') or cons_c.get('incontri') or 0) / float(cons_c['telefonate'])) if cons_c.get('telefonate') else 0.2
    resa = min(max(resa, 0.1), 0.35)                     # prudenza: fra 1 su 10 e 1 su 3
    azioni = []
    for x in numeri:
        if x['scarto'] is None or x['scarto'] >= 0 or x['b'] not in AZIONI:
            continue
        nn = x['previsione'] or x['serveSett'] or 0
        testo = AZIONI[x['b']].format(tel=int(round(float(nn) / resa)), n=fmt(x['b'], nn),
                                      resa='1 su %d' % round(1 / resa))
        azioni.append({'b': x['b'], 'scarto': x['scarto'], 'testo': testo, 'contratto': x['b'] in CONTRATTO})
    azioni.sort(key=lambda a: (not a['contratto'], BLOCCHI.index(a['b'])))
    a_rischio = [NOMI[x['b']] for x in numeri if x['b'] in CONTRATTO and x['contratto'] and x['serveSett'] is not None
                 and cap.get(x['b']) is not None and x['serveSett'] > cap[x['b']]]
    sp_chiusa = [x for x in sopralluoghi or [] if (cal[n - 2]['dal'] if n > 1 else s['dal']) <= (x.get('data') or '') <= (cal[n - 2]['al'] if n > 1 else s['al'])]
    return {'mese': mese, 'n': n, 'settimana': s, 'chiusa': (cal[n - 2] if n > 1 else None), 'oggi': oggi.isoformat(),
            'numeri': numeri, 'resoconto': chiusa.get('resoconto') or {}, 'piano': chiusa.get('piano') or {},
            'perche': {k[7:]: v for k, v in (chiusa.get('risposte') or {}).items() if k.startswith('perche_')},
            'capacita': cap, 'persi': persi, 'agenda': righe, 'azioni': azioni, 'aRischio': a_rischio,
            'contratto': contratto, 'fisso': ((piano.get('impostazioni') or {}).get('contratto') or {}).get('fisso'),
            'obiettiviNota': m.get('obiettiviNota', ''), 'restano': restano,
            'previsionale': previsionale(offerte, m.get('previsionale')),
            'credito': piano.get('credito') or {}, 'sopralluoghiChiusa': sp_chiusa,
            'daVerificare': (nuova.get('consuntivoDaVerificare') or {}),
            'note': m.get('noteRiunione') or [], 'area': (piano.get('impostazioni') or {}).get('area', 'NAPOLI 1')}


# ------------------------------------------------------------------ documento Word

def _sfondo(cella, colore):
    tcPr = cella._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), colore)
    tcPr.append(sh)


def _tabella(doc, righe, larghezze=None, intest=True):
    t = doc.add_table(rows=len(righe), cols=len(righe[0]))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, r in enumerate(righe):
        for j, v in enumerate(r):
            c = t.cell(i, j)
            c.text = ''
            run = c.paragraphs[0].add_run(str(v))
            run.font.size = Pt(9)
            if intest and i == 0:
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                _sfondo(c, '1E3A8A')
            if larghezze:
                c.width = Cm(larghezze[j])
    return t


def _titolo(doc, testo, livello=1):
    h = doc.add_heading(testo, level=livello)
    for r in h.runs:
        r.font.color.rgb = BLU
    return h


def _punto(doc, testo, grassetto=''):
    p = doc.add_paragraph(style='List Bullet')
    if grassetto:
        r = p.add_run(grassetto); r.bold = True
    p.add_run(testo)
    for r in p.runs:
        r.font.size = Pt(10)
    return p


def docx_bytes(r):
    d = docx.Document()
    st = d.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10)
    for sez in d.sections:
        sez.left_margin = sez.right_margin = Cm(1.6); sez.top_margin = sez.bottom_margin = Cm(1.4)
    s, c = r['settimana'], r['chiusa']
    lun = datetime.date.fromisoformat(s.get('dalPieno') or s['dal'])
    t = d.add_heading('Riunione di gruppo — lunedì %s, ore 9:00' % lun.strftime('%d/%m/%Y'), 0)
    for x in t.runs:
        x.font.color.rgb = BLU; x.font.size = Pt(20)
    p = d.add_paragraph()
    p.add_run('Vincenzo Vignola · Tecnico Commerciale %s · Piano T.C. %s\n' % (r['area'], r['mese'])).bold = True
    p.add_run('Settimana chiusa: %s (%s–%s) · Settimana da programmare: %s (%s–%s)' % (
        ('S%d' % c['n']) if c else '—', _d(c['dal']) if c else '', _d(c['al']) if c else '',
        'S%d' % r['n'], _d(s.get('dalPieno') or s['dal']), _d(s['al'])))
    p.runs[-1].font.color.rgb = GRIGIO

    # v3.9.0 — in apertura: obiettivi del contratto (fisso mensile), passo del mese e cosa serve a settimana
    cn = [x for x in r['numeri'] if x['b'] in CONTRATTO and x['contratto']]
    al_passo = [x for x in cn if x['scarto'] is not None and x['scarto'] >= 0]
    box = d.add_paragraph()
    box.add_run('In una riga: ').bold = True
    box.add_run('obiettivi del contratto (Allegato 2, fisso mensile%s): dopo %s sei al passo su %d sottoprodotti su %d. '
                'Per chiudere il mese servono, in ognuna delle %d settimane rimaste: %s.' % (
                    (' di ' + euro(r['fisso'])) if r.get('fisso') else '', ('S%d' % c['n']) if c else 'l’inizio del mese',
                    len(al_passo), len(cn), r['restano'],
                    ', '.join('%s %s' % (fmt(x['b'], x['serveSett']), NOMI[x['b']].lower()) for x in cn)))
    if r['aRischio']:
        box.add_run(' L’agenda della S%d non basta per: %s.' % (r['n'], ', '.join(r['aRischio']))).bold = True

    _titolo(d, '1. Obiettivi del contratto: dove sono')
    righe = [['Sottoprodotto', 'Contratto (mese)', 'Fatto', 'Dovevo essere a', 'Scarto', 'Serve a settimana', 'Condizione S%d' % (r['n'] - 1)]]
    for x in cn:
        righe.append([NOMI[x['b']] + (' *' if x['stima'] else ''), fmt(x['b'], x['contratto']), fmt(x['b'], x['fatto']),
                      fmt(x['b'], x['atteso']), _segno(x['scarto']),
                      fmt(x['b'], x['serveSett']), (x['condizione'] or '—').upper()])
    _tabella(d, righe)
    stime = [x for x in cn if x['stima']]
    if stime:
        d.add_paragraph('* ' + '; '.join('%s: %s' % (NOMI[x['b']], x['stima']) for x in stime)).runs[0].font.color.rgb = GRIGIO
    if r.get('obiettiviNota'):
        d.add_paragraph(r['obiettiviNota']).runs[0].font.color.rgb = GRIGIO
    altri = [x for x in r['numeri'] if x['b'] not in CONTRATTO and x['obiettivo']]
    if altri:
        _titolo(d, 'Altri numeri (non del contratto)', 2)
        righe = [['', 'Obiettivo mese', 'Fatto', '%', 'Previsto S%d' % (r['n'] - 1), 'Fatto S%d' % (r['n'] - 1)]]
        for x in altri:
            righe.append([NOMI[x['b']], fmt(x['b'], x['obiettivo']), fmt(x['b'], x['fatto']), ('%d%%' % x['pct']) if x['pct'] is not None else '—',
                          fmt(x['b'], x['prevChiusa']), fmt(x['b'], x['consChiusa'])])
        _tabella(d, righe)

    _titolo(d, '2. Resoconto e cause (scritti da Vincenzo)')
    for x in r['numeri']:
        res = (r['resoconto'].get(x['b']) or '').strip()
        perche = (r['perche'].get(x['b']) or '').strip()
        if res or perche:
            gia = perche and perche.lower() in res.lower()
            _punto(d, ' '.join(res.split()) + ((' — perché: ' + perche) if perche and not gia else ''), NOMI[x['b']] + ': ')

    _titolo(d, '3. Programmazione S%d (%s–%s)' % (r['n'], _d(s.get('dalPieno') or s['dal']), _d(s['al'])))
    righe = [['Sottoprodotto', 'Obiettivo S%d' % r['n'], 'Serve a settimana', 'Capacità agenda', 'Stato']]
    for x in r['numeri']:
        if x['previsione'] in (None, '') and x['serveSett'] is None:
            continue
        cap = r['capacita'].get(x['b'])
        obs = float(x['previsione'] or x['serveSett'] or 0)
        stato = '—' if cap is None else ('✓ ci sta' if cap >= obs else '⚠ mancano %s posti' % fmt(x['b'], obs - cap))
        righe.append([NOMI[x['b']], fmt(x['b'], x['previsione']), fmt(x['b'], x['serveSett']), (str(cap) if cap is not None else '—'), stato])
    _tabella(d, righe)
    q = d.add_paragraph()
    q.add_run('Capacità agenda').bold = True
    q.add_run(' = posti nei blocchi della settimana tipo (Agenda → Settimana tipo) meno quelli coperti da impegni singoli. '
              'Telefonate: %d all’ora nelle sessioni.' % TEL_PER_ORA).font.color.rgb = GRIGIO
    if r['persi']:
        _punto(d, '; '.join(r['persi']), 'Blocchi persi: ')

    _titolo(d, '4. Cosa devo fare per allinearmi')
    for a in r['azioni']:
        _punto(d, a['testo'], '%s (%s rispetto al passo): ' % (NOMI[a['b']], _segno(a['scarto'])))
    for n in r['note']:
        if n.get('tipo') == 'azione':
            _punto(d, n['testo'], (n.get('titolo') or 'Azione') + ': ')
    pb = [(x['b'], (r['piano'].get(x['b']) or '').strip()) for x in r['numeri'] if (r['piano'].get(x['b']) or '').strip()]
    if pb:
        _titolo(d, 'Il piano di battaglia scritto da Vincenzo (S%d)' % (r['n'] - 1), 2)
        for b, t in pb:
            _punto(d, ' '.join(t.split()), NOMI[b] + ': ')

    _titolo(d, '5. Agenda S%d' % r['n'], 2)
    righe = [['Giorno', 'Mattina', 'Pomeriggio']]
    for g, voci in r['agenda']:
        mat = [v for v in voci if v['ini'] < 13 * 60 and not any(k in v['t'].lower() for k in ROUTINE)]
        pom = [v for v in voci if v['ini'] >= 13 * 60 and not any(k in v['t'].lower() for k in ROUTINE)]
        f = lambda L: '\n'.join(('%s %s%s' % (v['ora'], '★ ' if v['una'] else '', v['t'])) for v in L) or '—'
        righe.append(['%s %s' % (GIORNI[g.weekday()], g.strftime('%d/%m')), f(mat), f(pom)])
    _tabella(d, righe, [3, 7.5, 7.5])
    d.add_paragraph('★ = impegno singolo (non della settimana tipo). Esclusi i blocchi di routine: fatture 8:30, mail 13:30, nota vocale 18:00, Albert 19:00.').runs[0].font.color.rgb = GRIGIO

    _titolo(d, '6. Previsionale venduto (preventivi aperti)')
    righe = [['Cliente / stabile', 'Indirizzo', 'Preventivo', 'Importo', 'Consegna', 'Assemblea / decisione', '%']]
    tot = 0.0
    for x in r['previsionale']:
        imp = x.get('importo')
        try:
            tot += float(x.get('importoPrevisto') or imp or 0)
        except (TypeError, ValueError):
            pass
        righe.append([x.get('cliente', ''), x.get('indirizzo', ''), _d(x.get('data', '')), x.get('importoTesto') or euro(imp),
                      x.get('consegna') or 'da segnare', x.get('assemblea') or 'da chiedere', x.get('probabilita') or '—'])
    _tabella(d, righe, [4, 4.2, 1.8, 2.6, 2, 2.6, 1])
    d.add_paragraph('Somma degli importi in elenco (per le alternative, quella indicata come prevista): %s.' % euro(tot)).runs[0].font.color.rgb = GRIGIO

    _titolo(d, '7. Fatture da incassare', 2)
    cr = r['credito']
    tot_f = sum(len(cr.get(k) or []) for k in ('acconti', 'regolari', 'scadute', 'rinegoziate'))
    if tot_f:
        righe = [['Tipo', 'Commessa', 'Fattura', 'Scadenza', 'Importo', 'Azione']]
        for k in ('acconti', 'regolari', 'scadute', 'rinegoziate'):
            for f in cr.get(k) or []:
                righe.append([k, f.get('commessa', ''), f.get('fattura', ''), f.get('scadenza', ''), euro(f.get('importo')), f.get('azione', '')])
        _tabella(d, righe)
    else:
        d.add_paragraph('Nessuna fattura in Analisi credito (Piano T.C.): da verificare su Albert prima della riunione.')

    if r['daVerificare'] or r['note']:
        _titolo(d, '8. Da confermare e da chiedere in riunione')
        if r['daVerificare']:
            _punto(d, r['daVerificare'].get('nota', ''), 'Numeri: ')
        for n in r['note']:
            if n.get('tipo') != 'azione':
                _punto(d, n['testo'], (n.get('titolo') or '') + (': ' if n.get('titolo') else ''))
    piede = d.add_paragraph('Generato da VinS il %s — fonti: Piano T.C. (file della settimana), Agenda, Preventivi, Sopralluoghi.' % _d(r['oggi']))
    piede.runs[0].font.size = Pt(8); piede.runs[0].font.color.rgb = GRIGIO
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


def _segno(v):
    t = ('%+.1f' % v).replace('.', ',')
    return t[:-2] if t.endswith(',0') else t


def _d(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime('%d/%m')
    except ValueError:
        return str(iso or '')
