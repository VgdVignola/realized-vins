"""Piano T.C. settimanale (v1.195.0, 08/10/2026).

Obiettivi del mese, previsione del lunedì, consuntivo settimana per settimana e
fabbisogno per recuperare; compila il modello aziendale PianoTC (.xlsm) scrivendo
solo nelle celle, cosi' grafici e macro restano intatti. Funzioni pure: il server
legge, scrive e serve il file."""
import datetime, io, re, zipfile
from lxml import etree

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
N = '{%s}' % NS
BLOCCHI = ['incontri', 'sopralluoghi', 'preventivi', 'venduto', 'incassato']
OFFSET = {'incontri': 0, 'sopralluoghi': 23, 'preventivi': 46, 'venduto': 69, 'incassato': 92}
SEZIONI_CREDITO = {'acconti': (4, 40), 'regolari': (44, 80), 'scadute': (84, 105), 'rinegoziate': (109, 113)}
COL_CREDITO = ['tc', 'commessa', 'scadenza', 'fattura', 'importo', 'incassato', 'azione', 'note']


def settimane_mese(mese):
    """Settimane lavorative (lun-ven) con almeno un giorno nel mese: [{n, dal, al, iso}]"""
    a, m = map(int, mese.split('-'))
    g = datetime.date(a, m, 1)
    g -= datetime.timedelta(days=g.weekday())
    out = []
    while True:
        ven = g + datetime.timedelta(days=4)
        giorni = [g + datetime.timedelta(days=i) for i in range(5)]
        if any(x.month == m and x.year == a for x in giorni):
            dentro = [x for x in giorni if x.month == m]
            iso = g.isocalendar()
            out.append({'n': len(out) + 1, 'dal': dentro[0].isoformat(), 'al': dentro[-1].isoformat(),
                        'lunedi': g.isoformat(), 'iso': '%d-W%02d' % (iso[0], iso[1]), 'numIso': iso[1]})
        elif out:
            break
        g += datetime.timedelta(days=7)
        if g > datetime.date(a, m, 28) + datetime.timedelta(days=10):
            break
    return _unisci_parziali(out)


def _giorni_lavorativi(s):
    d, al, n = datetime.date.fromisoformat(s['dal']), datetime.date.fromisoformat(s['al']), 0
    while d <= al:
        n += d.weekday() < 5
        d += datetime.timedelta(days=1)
    return n


def _unisci_parziali(out):
    """v3.8.0 — come il Piano T.C. aziendale (file di Vincenzo «W40_41 sett1», 11/10/2026): una settimana di
    inizio o fine mese con meno di 3 giorni lavorativi nel mese si unisce alla settimana vicina
    (ottobre 2026: 1–2/10 + 5–9/10 = settimana 1, 'iso' 2026-W40_41; le settimane sono 4)."""
    if len(out) > 1 and _giorni_lavorativi(out[0]) < 3:
        p, s = out.pop(0), out[0]
        s.update(dal=p['dal'], lunedi=p['lunedi'], iso='%s_%02d' % (p['iso'], s['numIso']), numIso=p['numIso'], dalPieno=s['dal'])
    if len(out) > 1 and _giorni_lavorativi(out[-1]) < 3:
        u, s = out.pop(), out[-1]
        s.update(al=u['al'], iso='%s_%02d' % (s['iso'], u['numIso']))
    for i, s in enumerate(out):
        s['n'] = i + 1
    return out


def _col_num(ref):
    lettere = re.match(r'[A-Z]+', ref).group(0)
    n = 0
    for ch in lettere:
        n = n * 26 + ord(ch) - 64
    return n


def _cella(sheet, ref):
    riga = int(re.search(r'\d+', ref).group(0))
    sd = sheet.find(N + 'sheetData')
    row = None
    for r in sd.findall(N + 'row'):
        rn = int(r.get('r'))
        if rn == riga:
            row = r
            break
        if rn > riga:
            row = etree.Element(N + 'row', r=str(riga))
            r.addprevious(row)
            break
    if row is None:
        row = etree.SubElement(sd, N + 'row', r=str(riga))
    for c in row.findall(N + 'c'):
        if c.get('r') == ref:
            return c
        if _col_num(c.get('r')) > _col_num(ref):
            nuova = etree.Element(N + 'c', r=ref)
            c.addprevious(nuova)
            return nuova
    return etree.SubElement(row, N + 'c', r=ref)


def _scrivi(sheet, ref, valore, formula=None):
    c = _cella(sheet, ref)
    for x in list(c):
        c.remove(x)
    if 't' in c.attrib:
        del c.attrib['t']
    if formula:
        etree.SubElement(c, N + 'f').text = formula
        return
    if valore is None or valore == '':
        return
    if isinstance(valore, (int, float)) and not isinstance(valore, bool):
        etree.SubElement(c, N + 'v').text = repr(round(float(valore), 2)).rstrip('0').rstrip('.') if float(valore) != int(valore) else str(int(valore))
    else:
        c.set('t', 'inlineStr')
        is_ = etree.SubElement(c, N + 'is')
        t = etree.SubElement(is_, N + 't')
        t.text = str(valore)
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')


def compila(modello, stato, mese, n_sett):
    """bytes del .xlsm compilato per la settimana n_sett del mese"""
    m = (stato.get('mesi') or {}).get(mese) or {}
    sett = settimane_mese(mese)
    corrente = next((s for s in sett if s['n'] == n_sett), sett[-1])
    imp = stato.get('impostazioni') or {}
    zin = zipfile.ZipFile(modello)
    fogli = {}
    for nome in ('xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml'):
        fogli[nome] = etree.fromstring(zin.read(nome))
    s1 = fogli['xl/worksheets/sheet1.xml']
    _scrivi(s1, 'C2', corrente['numIso'])
    _scrivi(s1, 'E2', datetime.date.fromisoformat(corrente.get('dalPieno') or corrente['dal']).strftime('%d.%m.%Y'))
    _scrivi(s1, 'H2', imp.get('area') or 'NAPOLI 1')
    ob, prec = m.get('obiettivi') or {}, m.get('mesePrecedente') or {}
    ws = m.get('settimane') or {}
    fab = fabbisogno(m, mese, n_sett)
    for b in BLOCCHI:
        o = OFFSET[b]
        _scrivi(s1, 'A%d' % (18 + o), ob.get(b))
        _scrivi(s1, 'J%d' % (16 + o), prec.get(b))
        for i in range(5):
            w = ws.get(str(i + 1)) or {}
            v = (w.get('consuntivo') or {}).get(b)
            _scrivi(s1, 'J%d' % (17 + o + i), v if (i + 1) <= n_sett else None)
            prev = (w.get('previsione') or {}).get(b)
            _scrivi(s1, 'K%d' % (17 + o + i), prev if prev not in (None, '') else
                    (fab['perSettimana'].get(b) if n_sett < i + 1 <= len(sett) else None))   # v3.8.0: niente 5a riga se il mese ha 4 settimane
        _scrivi(s1, 'D%d' % (18 + o), None, formula='SUM(J%d:J%d)' % (17 + o, 21 + o))   # il modello sommava due volte la 5a settimana
        w = ws.get(str(n_sett)) or {}
        _scrivi(s1, 'D%d' % (23 + o), ((w.get('condizione') or {}).get(b) or '').upper())
        _scrivi(s1, 'D%d' % (24 + o), (w.get('resoconto') or {}).get(b) or '')
        _scrivi(s1, 'D%d' % (25 + o), (w.get('piano') or {}).get(b) or '')
    s2 = fogli['xl/worksheets/sheet2.xml']
    cred = stato.get('credito') or {}
    for sez, (da, a) in SEZIONI_CREDITO.items():
        for i, r in enumerate((cred.get(sez) or [])[:a - da + 1]):
            for j, k in enumerate(COL_CREDITO):
                v = r.get(k)
                if k in ('importo', 'incassato'):
                    try:
                        v = float(v) if v not in (None, '') else None
                    except ValueError:
                        pass
                _scrivi(s2, '%s%d' % ('ABCDEFGH'[j], da + i), v)
    out = io.BytesIO()
    zout = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        if it.filename == 'xl/calcChain.xml':
            continue                                   # si ricostruisce da sola all'apertura
        dati = zin.read(it.filename)
        if it.filename in fogli:
            dati = etree.tostring(fogli[it.filename], xml_declaration=True, encoding='UTF-8', standalone=True)
        elif it.filename == 'xl/workbook.xml':
            dati = re.sub(rb'<calcPr([^>]*)/>', lambda mm: b'<calcPr' + mm.group(1).replace(b' fullCalcOnLoad="1"', b'') + b' fullCalcOnLoad="1"/>', dati)
        elif it.filename == '[Content_Types].xml':
            dati = dati.replace(b'<Override PartName="/xl/calcChain.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.calcChain+xml"/>', b'')
        elif it.filename == 'xl/_rels/workbook.xml.rels':
            dati = re.sub(rb'<Relationship [^>]*calcChain[^>]*/>', b'', dati)
        zout.writestr(it, dati)
    zout.close()
    return out.getvalue()


def fabbisogno(m, mese, n_sett):
    """quanto manca a fine mese e quanto serve per ognuna delle settimane dopo n_sett"""
    sett = settimane_mese(mese)
    ob = m.get('obiettivi') or {}
    ws = m.get('settimane') or {}
    fatto = {b: sum(float(((ws.get(str(s['n'])) or {}).get('consuntivo') or {}).get(b) or 0) for s in sett if s['n'] <= n_sett) for b in BLOCCHI}
    restano = max(0, len(sett) - n_sett)
    manca = {b: max(0.0, float(ob.get(b) or 0) - fatto[b]) for b in BLOCCHI}
    per = {b: (round(manca[b] / restano, 1) if restano else manca[b]) for b in BLOCCHI}
    return {'fatto': fatto, 'manca': manca, 'restano': restano, 'perSettimana': per}
