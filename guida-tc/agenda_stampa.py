"""Agenda del mese da stampare — v3.39.0 (16/10/2026, decisioni di Vincenzo): A4 VERTICALE fronte/retro.
Fronte: il mese (lun–ven, sab/dom stretti) con gli impegni presi (ora · icona · nome), macchina e scadenze fisse.
Retro: i dettagli — incontri/sopralluoghi (indirizzo, telefono, perché ci vado, ultimo contatto, esito) e telefonate
(numero, cosa chiedere, ☐ fatto, esito P/NR/NE/A) con un codice per riga, che serve a rileggere la foto del foglio.
Escluse le routine (voci ricorrenti e fasce). Parte pura: riceve gli impegni già preparati dal server.
"""
import calendar, datetime, html, re

import corner as CR   # stesso stile, logo e QR della scheda corner

MESI = ['', 'Gennaio', 'Febbraio', 'Marzo', 'Aprile', 'Maggio', 'Giugno', 'Luglio', 'Agosto', 'Settembre', 'Ottobre', 'Novembre', 'Dicembre']
GG = ['Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab', 'Dom']


def tipo(t):
    t = (t or '').lower().strip()
    if t.startswith('🤝') or re.match(r'^(incontro|appuntamento in|appuntamento presso)', t): return 'incontro'
    if t.startswith('🏢') or re.match(r'^(sopralluogo|effettuare il sopralluogo)', t): return 'sopralluogo'
    if re.search(r'^📞|telefon|richiam|recall|chiamar|contattar|fissare appuntamento', t): return 'telefonata'
    if re.search(r'incontr', t): return 'incontro'
    if re.search(r'sopralluog', t): return 'sopralluogo'
    if re.search(r'preventiv|offert|📄', t): return 'preventivo'
    if re.search(r'riunion|corso|verifica dati|piano di battaglia|report', t): return 'riunione'
    return 'altro'


ICO = {'incontro': '🤝', 'sopralluogo': '🏢', 'telefonata': '📞', 'preventivo': '📄', 'riunione': '⭐', 'altro': '•'}


def html_mese(anno, mese, impegni, auto=None, creato=''):
    """impegni: [{codice, data, ora, durata, titolo, tipo, cliente, telefono, indirizzo, nota, ultimo}]"""
    e = html.escape
    per = {}
    for x in impegni:
        per.setdefault(x['data'], []).append(x)
    for v in per.values():
        v.sort(key=lambda y: y.get('ora') or '99')
    cal = calendar.Calendar().monthdatescalendar(anno, mese)
    breve = lambda x: re.sub(r'^[^\w]*', '', re.sub(r'\s*[—·-]\s*', ' — ', x['titolo'])).split(' — ')[-1][:26] if x.get('cliente') else re.sub(r'^[^\w]*', '', x['titolo'])[:26]
    celle = []
    for sett in cal:
        riga = []
        for g in sett:
            fuori = g.month != mese
            ds = g.isoformat()
            voci = '' if fuori else ''.join('<div class="v %s"><b>%s</b> %s %s</div>' % (x['tipo'], e(x.get('ora') or ''), ICO[x['tipo']], e(breve(x))) for x in per.get(ds, [])[:7])
            piu = len(per.get(ds, [])) - 7
            car = (auto or {}).get(ds, '')
            riga.append('<td class="%s%s"><div class="n">%d%s</div>%s%s</td>' % (
                'fuori' if fuori else '', ' we' if g.weekday() >= 5 else '', g.day,
                ('<span class="car">🚗 %s</span>' % e(car)) if car and not fuori and g.weekday() < 5 else '',
                voci, ('<div class="v altro">+%d</div>' % piu) if piu > 0 and not fuori else ''))
        celle.append('<tr>%s</tr>' % ''.join(riga))
    oggi = datetime.date.today().isoformat()
    det = [x for x in impegni if x['data'] >= oggi] if any(x['data'] >= oggi for x in impegni) else impegni   # retro: da oggi in poi
    inc = [x for x in det if x['tipo'] in ('incontro', 'sopralluogo')]
    tel = [x for x in det if x['tipo'] == 'telefonata']
    alt = [x for x in det if x['tipo'] not in ('incontro', 'sopralluogo', 'telefonata', 'riunione')]
    gdat = lambda d: '%s %s' % (GG[datetime.date.fromisoformat(d).weekday()], d[8:10] + '/' + d[5:7])
    riga_inc = lambda x: '''<div class="inc"><div class="cod">%s</div><div><b>%s · %s%s</b> %s <b>%s</b><br>
      📍 %s · 📞 %s<br><i>%s</i>%s<div class="es">☐ fatto · esito: ____________________________ · prossimo passo: ______________</div></div></div>''' % (
        e(x['codice']), gdat(x['data']), e(x.get('ora') or ''), (' (%d\')' % x['durata']) if x.get('durata') else '', ICO[x['tipo']],
        e(x.get('cliente') or x['titolo'][:60]), e(x.get('indirizzo') or '— indirizzo da completare'), e(x.get('telefono') or '—'),
        e((x.get('nota') or x['titolo'])[:170]), ('<br><small>ultimo contatto: %s</small>' % e(x['ultimo'])) if x.get('ultimo') else '')
    riga_tel = lambda x: '<tr><td class="cod">%s</td><td>%s %s</td><td><b>%s</b><br><small>%s</small></td><td>%s</td><td><small>%s</small></td><td class="es2">☐ &nbsp;P · NR · NE · A</td></tr>' % (
        e(x['codice']), gdat(x['data']), e(x.get('ora') or ''), e(x.get('cliente') or ''), e(x['titolo'][:50]) if not x.get('cliente') else '', e(x.get('telefono') or '—'),
        e((x.get('nota') or '')[:90]))
    B, G = CR.BLU, CR.GIA
    css = """@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font-family:'Avenir Next','Helvetica Neue',Arial,sans-serif;color:#0b1b3a;font-size:8pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pag{width:210mm;height:297mm;padding:7mm 8mm 0;position:relative;overflow:hidden;break-after:page}.pag:last-child{break-after:auto}
.pag.retro{height:auto;min-height:297mm;overflow:visible;padding-bottom:12mm}.pag.retro .piede{position:static;margin:4mm -8mm 0}
@page{margin:0}
.testa{display:flex;align-items:center;justify-content:space-between;background:%(B)s;color:#fff;margin:-7mm -8mm 0;padding:4mm 8mm 3mm}
.testa img{height:9mm;background:#fff;border-radius:2mm;padding:1mm 2mm}.testa h1{margin:0;font-size:15pt;text-align:right}.testa h1 small{display:block;font-size:8pt;color:%(G)s}
.fascia{background:%(G)s;margin:0 -8mm 2.5mm;padding:1.5mm 8mm;display:flex;justify-content:space-between;font-weight:700;color:%(B)s;font-size:8pt}
table.m{width:100%%;border-collapse:collapse;table-layout:fixed}table.m th{background:%(B)s;color:#fff;font-size:8pt;padding:1mm}table.m th.we{width:9%%}
table.m td{border:.3mm solid #c9d3e6;vertical-align:top;height:41mm;padding:.8mm;overflow:hidden}table.m td.we{background:#f4f6fa}table.m td.fuori{background:#fafbfd;color:#bbb}
.n{font-weight:800;font-size:10pt;color:%(B)s;display:flex;justify-content:space-between}.car{font-size:6.2pt;font-weight:600;color:#5b6478}
.v{font-size:6.6pt;line-height:1.2;margin:.5mm 0;padding:.3mm .8mm;border-radius:1mm;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.v.incontro,.v.sopralluogo{background:#fff3a6;border-left:1mm solid %(B)s;font-weight:700}.v.telefonata{background:#eef1f6}.v.preventivo{background:#e3f6ec}.v.riunione{color:#5b6478}
.leg{display:flex;gap:4mm;font-size:7pt;margin-top:2mm;color:#3b4559}.fisse{font-size:7pt;color:#3b4559;margin-top:1.2mm}
h2{font-size:10pt;color:%(B)s;margin:2mm 0 1mm;border-bottom:.5mm solid %(G)s}
.inc{display:flex;gap:2mm;border:.3mm solid #c9d3e6;border-radius:1.5mm;padding:1mm 2mm;margin-bottom:1mm;font-size:7.3pt;line-height:1.25;break-inside:avoid}
.cod{font-weight:800;color:#fff;background:%(B)s;border-radius:1mm;padding:.5mm 1.2mm;height:fit-content;font-size:7pt}.es{margin-top:.8mm;color:#3b4559}
table.t{width:100%%;border-collapse:collapse;font-size:7.2pt}table.t td{border-bottom:.25mm solid #dfe5f1;padding:.8mm 1mm;vertical-align:top}table.t td.cod{width:8mm}.es2{white-space:nowrap;width:30mm}
.app{border:.3mm solid #c9d3e6;border-radius:1.5mm;min-height:18mm;background:repeating-linear-gradient(transparent,transparent 5mm,#e6ebf4 5mm,#e6ebf4 5.3mm)}
.piede{position:absolute;left:0;right:0;bottom:0;background:%(B)s;color:#fff;padding:1.8mm 8mm;font-size:7pt;display:flex;justify-content:space-between}""" % dict(B=B, G=G)
    testa = '<div class="testa"><img src="%s"><h1>Agenda · %s %d<small>ARCH. VINCENZO VIGNOLA · TECNICO COMMERCIALE · NAPOLI 1</small></h1></div>' % (CR._img('logo-blu.svg'), MESI[mese], anno)
    piede = '<div class="piede"><span>Stampata il %s · solo impegni presi (routine escluse)</span><span>Realized S.r.l.  · Ott 2026</span></div>' % e(creato)
    n_inc, n_tel = len(inc), len(tel)
    fronte = '''<section class="pag">%s<div class="fascia"><span>🤝 incontri e sopralluoghi: %d</span><span>📞 telefonate e recall: %d</span><span>📄 preventivi e altro: %d</span></div>
<table class="m"><tr>%s</tr>%s</table>
<div class="leg"><span>🤝 incontro</span><span>🏢 sopralluogo</span><span>📞 telefonata / recall</span><span>📄 preventivo</span><span>⭐ riunione / corso</span><span>🚗 chi ha la macchina</span></div>
<div class="fisse">Fissi ogni settimana: lun 9–11 riunione di gruppo · mer 16:30 verifica con RC Barbiero (NA1) · gio 14:30 piano di battaglia su Albert (entro le 17) · telefonate agli amministratori mar–ven 9:00–12:30.</div>%s</section>''' % (
        testa, n_inc, n_tel, len(alt), ''.join('<th class="%s">%s</th>' % ('we' if i >= 5 else '', g) for i, g in enumerate(GG)), ''.join(celle), piede)
    retro = '''<section class="pag retro">%s<div class="fascia"><span>Dettagli · %s %d · da oggi</span><span>Compila a penna, poi fotografa il foglio: VinS registra esiti e appunti</span></div>
<h2>🤝 Incontri e sopralluoghi (%d)</h2>%s
<h2>📞 Telefonate e recall (%d)</h2><table class="t">%s</table>
%s<h2>✍️ Appunti</h2><div class="app"></div>%s</section>''' % (
        testa, MESI[mese], anno, n_inc, ''.join(map(riga_inc, inc)) or '<p>Nessun incontro in agenda.</p>', n_tel, ''.join(map(riga_tel, tel)) or '<tr><td>Nessuna telefonata in agenda.</td></tr>',
        ('<h2>📄 Altro da fare (%d)</h2><table class="t">%s</table>' % (len(alt), ''.join(map(riga_tel, alt)))) if alt else '', piede)
    return '<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Agenda %s %d</title><style>%s</style></head><body>%s%s</body></html>' % (MESI[mese], anno, css, fronte, retro)


# ------------------------------------------------------------------ v3.40.0 · due settimane per facciata
# Richiesta di Vincenzo (16/10/2026): A4 verticale fronte/retro, ogni facciata divisa in due (alto/basso);
# in ogni metà una settimana come il calendario di VinS: giorni in colonna, orari in riga, fasce dei sottoprodotti
# (blocco incontri, sopralluoghi, telefonate, preventivi) come sfondo e sopra gli impegni.
H0, H1 = 8.0, 19.5          # ore stampate
COL = {'incontro': ('#fff3a6', '#002D72'), 'sopralluogo': ('#ffe08a', '#002D72'), 'telefonata': ('#dbe6ff', '#1d3f8f'),
       'preventivo': ('#d9f2e3', '#127a4b'), 'riunione': ('#f6d5d2', '#a33a2f'), 'altro': ('#eef1f6', '#3b4559')}
FASCE_COL = {'incontri': '#fff8d6', 'sopralluog': '#fff1c9', 'telefonat': '#e8efff', 'preventiv': '#e6f6ed'}


def _min(o):
    try: h, m = (o or '').split(':')[:2]; return int(h) * 60 + int(m)
    except Exception: return None


def html_settimane(anno, mese, eventi, auto=None, creato=''):
    """eventi: [{data, ora, durata, titolo, tipo, fascia(bool), cliente}] già esplosi per giorno"""
    e = html.escape
    lun = datetime.date(anno, mese, 1); lun -= datetime.timedelta(days=lun.weekday())
    fine = datetime.date(anno, mese, calendar.monthrange(anno, mese)[1])
    sett = []
    while lun <= fine:
        # v3.40.1: la settimana è del mese se almeno 3 giorni lavorativi su 5 cadono nel mese (ott 2026: dal 5/10; nov: fino al 27/11)
        if sum(1 for i in range(5) if (lun + datetime.timedelta(days=i)).month == mese) >= 3:
            sett.append(lun)
        lun += datetime.timedelta(days=7)
    per = {}
    for x in eventi:
        per.setdefault(x['data'], []).append(x)
    ALT = 112.0                                  # mm dell'area oraria di ogni metà
    mm = lambda minuti: (minuti - H0 * 60) / ((H1 - H0) * 60) * ALT
    def settimana(l0):
        giorni = [l0 + datetime.timedelta(days=i) for i in range(5)]
        ore = ''.join('<div class="ora" style="top:%.1fmm">%02d:00</div><div class="riga" style="top:%.1fmm"></div>' % (mm(h * 60), h, mm(h * 60)) for h in range(int(H0), int(H1) + 1))
        cols = []
        for g in giorni:
            ds = g.isoformat(); voci = per.get(ds, []); fuori = g.month != mese
            fas = ''.join('<div class="fa" style="top:%.1fmm;height:%.1fmm;background:%s"><span>%s</span></div>' % (
                mm(_min(x['ora'])), max(mm(_min(x['ora']) + (x['durata'] or 30)) - mm(_min(x['ora'])), 2), next((c for k, c in FASCE_COL.items() if k in x['titolo'].lower()), '#f3f5f9'),
                e(re.sub(r'\s*\(\d\)', '', x['titolo'])[:22])) for x in voci if x.get('fascia') and _min(x['ora']) is not None)
            imp = sorted([x for x in voci if not x.get('fascia') and _min(x['ora']) is not None], key=lambda x: _min(x['ora']))
            # sovrapposizioni: affianca in colonne
            corsie, blocchi = [], []
            for x in imp:
                a = _min(x['ora']); b = a + max(x['durata'] or 15, 15)
                k = next((i for i, f in enumerate(corsie) if f <= a), None)
                if k is None: corsie.append(b); k = len(corsie) - 1
                else: corsie[k] = b
                blocchi.append((x, a, b, k))
            n = max(len(corsie), 1)
            bl = ''.join('<div class="ev" style="top:%.1fmm;height:%.1fmm;left:%.1f%%;width:%.1f%%;background:%s;border-left-color:%s"><b>%s</b> %s %s</div>' % (
                mm(max(a, H0 * 60)), max(mm(min(b, H1 * 60)) - mm(max(a, H0 * 60)), 2.6), 100.0 * k / n, 100.0 / n - 1, COL[x['tipo']][0], COL[x['tipo']][1],
                e(x['ora']), ICO.get(x['tipo'], ''), e((x.get('cliente') or re.sub(r'^[^\w]*', '', x['titolo']))[:60])) for x, a, b, k in blocchi)
            senza = [x for x in voci if not x.get('fascia') and _min(x['ora']) is None]
            car = (auto or {}).get(ds, '')
            cols.append('<div class="g%s"><div class="gt"><b>%s %d</b>%s%s</div><div class="area">%s%s</div></div>' % (
                ' fuori' if fuori else '', GG[g.weekday()], g.day, ('<span>🚗 %s</span>' % e(car)) if car else '',
                ('<div class="sz">%s</div>' % ' · '.join(e(x['titolo'][:30]) for x in senza)) if senza else '', fas, bl))
        n_inc = sum(1 for g in giorni for x in per.get(g.isoformat(), []) if x['tipo'] in ('incontro', 'sopralluogo') and not x.get('fascia'))
        n_tel = sum(1 for g in giorni for x in per.get(g.isoformat(), []) if x['tipo'] == 'telefonata' and not x.get('fascia'))
        return '''<div class="meta"><div class="mt"><b>Settimana %s – %s</b><span>🤝 %d incontri/sopralluoghi · 📞 %d telefonate</span></div>
          <div class="cal"><div class="ore">%s</div>%s</div></div>''' % (giorni[0].strftime('%d/%m'), giorni[-1].strftime('%d/%m'), n_inc, n_tel, ore, ''.join(cols))
    B, G = CR.BLU, CR.GIA
    css = """@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font-family:'Avenir Next','Helvetica Neue',Arial,sans-serif;color:#0b1b3a;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pag{width:210mm;height:297mm;padding:5mm 6mm 0;position:relative;overflow:hidden;break-after:page}.pag:last-child{break-after:auto}
.testa{display:flex;align-items:center;justify-content:space-between;background:%(B)s;color:#fff;margin:-5mm -6mm 2mm;padding:2.5mm 6mm 2mm;border-bottom:1.2mm solid %(G)s}
.testa img{height:7mm;background:#fff;border-radius:1.5mm;padding:.8mm 1.5mm}.testa h1{margin:0;font-size:12pt;text-align:right}.testa h1 small{display:block;font-size:7pt;color:%(G)s}
.meta{height:136mm;border:.35mm solid #c9d3e6;border-radius:2mm;padding:1.5mm 2mm;margin-bottom:2mm;overflow:hidden}
.mt{display:flex;justify-content:space-between;font-size:8pt;color:%(B)s;margin-bottom:1mm}.mt span{color:#3b4559}
.cal{display:flex;position:relative}.ore{width:9mm;position:relative;height:118mm;margin-top:6mm}
.ora{position:absolute;left:0;font-size:6pt;color:#5b6478;transform:translateY(-1.5mm)}.riga{position:absolute;left:9mm;width:186mm;border-top:.2mm solid #e3e7ef}
.g{flex:1;border-left:.25mm solid #dfe5f1;position:relative}.g.fuori{opacity:.45}
.gt{height:6mm;font-size:7.5pt;color:%(B)s;display:flex;justify-content:space-between;align-items:center;padding:0 1mm;background:#f2f4f8;border-radius:1mm}
.gt span{font-size:5.6pt;color:#5b6478}.area{position:relative;height:112mm}
.fa{position:absolute;left:0;right:0;border-left:.6mm dashed #8a96ad}.fa span{position:absolute;right:.5mm;top:.3mm;font-size:5pt;color:#7a8496}
.ev{position:absolute;border-left:.9mm solid;border-radius:.8mm;padding:.2mm .6mm;font-size:5.6pt;line-height:1.15;overflow:hidden;box-shadow:0 0 0 .15mm #fff}
.ev b{font-size:5.6pt}.sz{position:absolute;top:-.5mm;left:0;right:0;font-size:5pt;color:#5b6478;white-space:nowrap;overflow:hidden}
.leg{font-size:6.5pt;color:#3b4559;display:flex;gap:3mm;flex-wrap:wrap}""" % dict(B=B, G=G)
    testa = lambda i, n: '<div class="testa"><img src="%s"><h1>Agenda · %s %d · foglio %d/%d<small>ARCH. VINCENZO VIGNOLA · NAPOLI 1 · stampata il %s</small></h1></div>' % (CR._img('logo-blu.svg'), MESI[mese], anno, i, n, e(creato))
    leg = '<div class="leg"><span>🤝 incontro</span><span>🏢 sopralluogo</span><span>📞 telefonata/recall</span><span>📄 preventivo</span><span>⭐ riunione/corso</span><span>▒ fascia riservata (sottoprodotti)</span><span>🚗 macchina</span></div>'
    pag = []
    for i in range(0, len(sett), 2):
        pag.append('<section class="pag">%s%s%s%s</section>' % (testa(i // 2 + 1, (len(sett) + 1) // 2), settimana(sett[i]), settimana(sett[i + 1]) if i + 1 < len(sett) else '', leg))
    return '<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Agenda %s %d</title><style>%s</style></head><body>%s</body></html>' % (MESI[mese], anno, css, ''.join(pag))
