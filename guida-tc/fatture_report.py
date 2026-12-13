"""VinS Realized · Report PDF di comparazione per i Comuni (accanto al file xlsx).

A4 verticale, da stampare fronte-retro: aprendo il fascicolo, a SINISTRA si vede la spesa di oggi,
a DESTRA la spesa stimata con l'offerta di confronto. Linguaggio semplice.
I numeri vengono dal foglio CONFRONTO già calcolato (copia di LibreOffice in uscita/.calcolati/).
È una SIMULAZIONE sui consumi passati: il testo non promette risparmi.

Prova:  python3 fatture_report.py file_calcolato.xlsx Comune uscita.pdf
"""
import datetime as dt
import sys

import openpyxl
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

W, H = A4
M = 50                                   # margine
BLU = HexColor('#1F3A93'); SCURO = HexColor('#1A1A1A'); GRIGIO = HexColor('#5A5A5A')
ROSSO = HexColor('#C0392B'); ROSA = HexColor('#FDECEA'); VERDE = HexColor('#1E8449'); VERDINO = HexColor('#E8F5E9')
LINEA = HexColor('#D5D8DC'); FILIGRANA = HexColor('#EEEEEE')
MESI = ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic']
KWH_FAMIGLIA = 2700                       # consumo annuo tipico di una famiglia (riferimento ARERA)


def euro(x, dec=0):
    if x is None: return '-'
    s = f'{abs(x):,.{dec}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return ('- ' if x < 0 else '') + '€ ' + s


def num(x): return f'{x:,.0f}'.replace(',', '.') if x is not None else '-'


def mese(m):
    try: a, n = m.split('-'); return f'{MESI[int(n) - 1]} {a[2:]}'
    except Exception: return str(m)


def leggi(calc):
    """POD, totale e mesi dal foglio CONFRONTO calcolato"""
    ws = openpyxl.load_workbook(calc, data_only=True, read_only=True)['CONFRONTO']
    R = [list(r) for r in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=2, max_col=12, values_only=True)]
    off = str(R[3][4] or '').replace('Costo vendita', '').replace('€', '').strip() or 'offerta'
    pod, tot, mesi, modo = [], None, [], 'pod'
    for r in R[4:]:
        if r[0] == 'TOTALE': tot = {'kwh': r[2], 'att': r[3], 'off': r[4], 'diff': r[5], 'perc': r[6]}; modo = 'dopo'; continue
        if modo == 'pod' and r[0] and isinstance(r[3], (int, float)):
            pod.append({'pod': r[0], 'forn': r[1], 'kwh': r[2], 'att': r[3], 'off': r[4], 'diff': r[5], 'perc': r[6], 'pk_att': r[7], 'pk_off': r[8], 'iva': r[9] if isinstance(r[9], (int, float)) else None})
        elif modo == 'dopo' and isinstance(r[0], str) and len(r[0]) == 7 and r[0][4] == '-' and isinstance(r[1], (int, float)):
            mesi.append({'mese': r[0], 'att': r[1], 'off': r[2]})
    if not tot: raise ValueError('foglio CONFRONTO senza riga TOTALE (file non ricalcolato?)')
    return off, pod, tot, mesi


def leggi_migliorie(calc):
    """POD -> potenza proposta, kW in meno, minore spesa stimata per la quota potenza e reattiva pagata (foglio MIGLIORIE)"""
    try: ws = openpyxl.load_workbook(calc, data_only=True, read_only=True)['MIGLIORIE']
    except Exception: return {}
    out = {}
    for r in ws.iter_rows(min_row=5, max_row=ws.max_row, min_col=2, max_col=19, values_only=True):
        if r[0] and r[0] != 'TOTALE':
            v = lambda x: x if isinstance(x, (int, float)) else None
            out[r[0]] = {'kw_imp': v(r[6]), 'pmax': v(r[8]), 'kw_prop': v(r[11]), 'kw_meno': v(r[12]), 'potenza': v(r[14]), 'reattiva': v(r[16])}
    return out


def guadagno(m):
    """minore spesa stimata in un anno dalle ottimizzazioni (taratura potenza + reattiva evitabile con il rifasamento)"""
    return (m.get('potenza') or 0) + (m.get('reattiva') or 0)


class Report:
    def __init__(self, out, comune, offerta, prova):
        self.c = canvas.Canvas(out, pagesize=A4); self.n = 0; self.comune = comune; self.off = offerta; self.prova = prova
        self.c.setTitle(f'Comparazione energia elettrica · Comune di {comune}'); self.c.setAuthor('Realized')

    # --- impaginazione ---
    def pagina(self, lato, titolo):
        """lato: 'sx' (spesa di oggi) o 'dx' (con l'offerta) o '' (pagine neutre)"""
        c = self.c
        if self.n: c.showPage()
        self.n += 1
        fondo = {'sx': ROSA, 'dx': VERDINO}.get(lato)
        if fondo: c.setFillColor(fondo); c.rect(0, H - 118, W, 118, stroke=0, fill=1)
        if lato == 'dx' and self.prova: self.filigrana()
        c.setFillColor(BLU); c.setFont('Helvetica-Bold', 13); c.drawString(M, H - 34, 'Realized')
        c.setFillColor(GRIGIO); c.setFont('Helvetica', 9); c.drawRightString(W - M, H - 34, f'Comune di {self.comune}')
        if lato:
            c.setFillColor(ROSSO if lato == 'sx' else VERDE); c.setFont('Helvetica-Bold', 11)
            c.drawString(M, H - 62, 'OGGI' if lato == 'sx' else f'CON {self.off.upper()} (stima)')
        c.setFillColor(SCURO); c.setFont('Helvetica-Bold', 21); c.drawString(M, H - 92, titolo[:48])
        c.setStrokeColor(LINEA); c.line(M, 46, W - M, 46)
        c.setFillColor(GRIGIO); c.setFont('Helvetica', 8)
        c.drawString(M, 32, 'Simulazione sui consumi passati, solo costo della vendita, IVA esclusa. Non è una promessa di risparmio.')
        c.drawRightString(W - M, 32, f'pagina {self.n}')

    def filigrana(self):
        c = self.c; c.saveState(); c.setFillColor(FILIGRANA); c.setFont('Helvetica-Bold', 70)
        c.translate(W / 2, H / 2); c.rotate(35); c.drawCentredString(0, 0, 'SIMULAZIONE'); c.setFont('Helvetica-Bold', 26)
        c.drawCentredString(0, -45, 'prezzi da confermare'); c.restoreState()

    def testo(self, x, y, righe, size=12, col=SCURO, font='Helvetica', interl=1.45, larg=None):
        """scrive righe andando a capo da solo; ritorna la y finale"""
        c = self.c; c.setFillColor(col); c.setFont(font, size); larg = larg or (W - M - x)
        for r in righe:
            parole, riga = r.split(' '), ''
            for p in parole:
                if c.stringWidth((riga + ' ' + p).strip(), font, size) > larg: c.drawString(x, y, riga); y -= size * interl; riga = p
                else: riga = (riga + ' ' + p).strip()
            c.drawString(x, y, riga); y -= size * interl * 1.25
        return y

    def numerone(self, y, etichetta, valore, col, sotto=''):
        c = self.c; c.setFillColor(white); c.setStrokeColor(col); c.setLineWidth(2)
        c.roundRect(M, y - 92, W - 2 * M, 92, 12, stroke=1, fill=1)
        c.setFillColor(GRIGIO); c.setFont('Helvetica', 12); c.drawString(M + 18, y - 26, etichetta)
        c.setFillColor(col); c.setFont('Helvetica-Bold', 38); c.drawString(M + 18, y - 70, valore)
        if sotto: c.setFillColor(GRIGIO); c.setFont('Helvetica', 11); c.drawRightString(W - M - 18, y - 66, sotto)
        return y - 112

    def barre(self, y, mesi, chiave, col, massimo, alto=190):
        """grafico a colonne mese per mese, stessa scala a sinistra e a destra"""
        c = self.c; x0, larg = M + 30, W - 2 * M - 30
        if not mesi or not massimo: return y
        c.setStrokeColor(LINEA); c.setLineWidth(0.5)
        for k in range(5):
            yy = y - alto + alto * k / 4; c.line(x0, yy, x0 + larg, yy)
            c.setFillColor(GRIGIO); c.setFont('Helvetica', 7); c.drawRightString(x0 - 4, yy - 2, euro(massimo * k / 4))
        b = larg / len(mesi)
        for i, m in enumerate(mesi):
            h = alto * (m[chiave] or 0) / massimo
            c.setFillColor(col); c.rect(x0 + i * b + b * 0.18, y - alto, b * 0.64, h, stroke=0, fill=1)
            c.setFillColor(SCURO); c.setFont('Helvetica', 7); c.drawCentredString(x0 + i * b + b / 2, y - alto - 11, mese(m['mese']))
            c.setFont('Helvetica', 6.5); c.drawCentredString(x0 + i * b + b / 2, y - alto + h + 3, num(m[chiave]))
        return y - alto - 30

    def barra_doppia(self, y, att, off):
        """due barre orizzontali: quanto spende oggi e quanto con l'offerta"""
        c = self.c; mx = max(att or 0, off or 0) or 1; larg = W - 2 * M - 190
        for i, (t, v, col) in enumerate((('Oggi', att, ROSSO), (self.off, off, VERDE))):
            yy = y - i * 34
            c.setFillColor(SCURO); c.setFont('Helvetica', 11); c.drawString(M, yy - 15, t[:16])
            c.setFillColor(col); c.rect(M + 110, yy - 22, larg * (v or 0) / mx, 22, stroke=0, fill=1)
            c.setFillColor(SCURO); c.setFont('Helvetica-Bold', 10); c.drawString(M + 114 + larg * (v or 0) / mx, yy - 15, euro(v))
        return y - 80

    def elenco(self, y, titolo, voci, col):
        """riquadro con un titolo e un elenco puntato (al massimo 7 voci, il resto nel file Excel)"""
        c = self.c; c.setFillColor(col); c.setFont('Helvetica-Bold', 13); c.drawString(M, y, titolo); y -= 20
        extra = len(voci) - 7
        for v in voci[:7]:
            if y < 90: break
            c.setFillColor(col); c.circle(M + 4, y + 3.5, 2.5, stroke=0, fill=1)
            y = self.testo(M + 14, y, [v[0].upper() + v[1:]], 11, SCURO, interl=1.35)
        if extra > 0 and y > 80: y = self.testo(M + 14, y, [f'…e altre {extra} voci nel file Excel.'], 10, GRIGIO)
        return y

    def salva(self):
        if self.n % 2: self.pagina('', ''); self.testo(M, H / 2, ['Pagina lasciata bianca per la stampa fronte-retro.'], 10, GRIGIO)
        self.c.save()


def leggi_pun(calc):
    """PUN per fascia dal foglio LEGENDA: {mese: (F1, F2, F3, F0)}"""
    try: ws = openpyxl.load_workbook(calc, data_only=True, read_only=True)['LEGENDA']
    except Exception: return {}
    P = {}
    for r in ws.iter_rows(min_row=30, max_row=ws.max_row, min_col=2, max_col=9, values_only=True):
        if isinstance(r[0], str) and len(r[0]) == 7 and r[0][4] == '-' and isinstance(r[1], (int, float)):
            P[r[0]] = (r[1], r[2], r[3], r[7])
    return P


def leggi_attuale(calc, pod):
    """parametri medi del fornitore di oggi (foglio ATTUALE), pesati sui kWh di ogni POD: per ricalcolarne il prezzo con il PUN di ogni mese"""
    try: ws = openpyxl.load_workbook(calc, data_only=True, read_only=True)['ATTUALE']
    except Exception: return {}
    kw = {p['pod']: p['kwh'] or 0 for p in pod}; S = {'molt': 0, 'alfa': 0, 'comp': 0}; tot = 0
    for r in ws.iter_rows(min_row=5, max_row=ws.max_row, min_col=2, max_col=7, values_only=True):
        if not r[0]: break       # fine della prima tabella (sotto ci sono i mesi)
        if r[0] in kw and all(isinstance(x, (int, float)) for x in r[3:6]):
            w = kw.pop(r[0]) or 1; tot += w
            for k, x in zip(('molt', 'alfa', 'comp'), r[3:6]): S[k] += x * w
    return {k: v / tot for k, v in S.items()} if tot else {}


def prezzo(P, par):
    """prezzo energia €/kWh con un PUN: (PUN + alfa) × moltiplicatore + componenti"""
    return (P + (par.get('alfa') or 0)) * (par.get('molt') or 1) + (par.get('comp') or 0)


def soglia_pun(att, off):
    """PUN al quale i due prezzi si equivalgono (None se le due rette sono parallele)"""
    ma, mo = att.get('molt') or 1, off.get('molt') or 1
    if abs(ma - mo) < 1e-9: return None
    return ((off.get('comp') or 0) + (off.get('alfa') or 0) * mo - (att.get('comp') or 0) - (att.get('alfa') or 0) * ma) / (ma - mo)


def leggi_offerta(calc):
    """parametri dell'offerta (riga 5 del foglio di confronto, il secondo foglio fornitore)"""
    try:
        wb = openpyxl.load_workbook(calc, data_only=True, read_only=True)
        ws = wb[wb.sheetnames[3]] if len(wb.sheetnames) > 3 else None
        r = next(ws.iter_rows(min_row=5, max_row=5, min_col=3, max_col=7, values_only=True))
        return {'tipo': r[0], 'molt': r[1] if isinstance(r[1], (int, float)) else 1, 'alfa': r[2] if isinstance(r[2], (int, float)) else 0,
                'comp': r[3] if isinstance(r[3], (int, float)) else 0, 'qf': r[4] if isinstance(r[4], (int, float)) else 0}
    except Exception:
        return {}


def linee(R, y, serie, mesi, mx, alto=170, etich=None):
    """grafico a linee semplice: serie = [(nome, valori, colore)]"""
    c = R.c; x0, larg = M + 40, W - 2 * M - 40
    c.setStrokeColor(LINEA); c.setLineWidth(0.5)
    for k in range(5):
        yy = y - alto + alto * k / 4; c.line(x0, yy, x0 + larg, yy)
        c.setFillColor(GRIGIO); c.setFont('Helvetica', 7); c.drawRightString(x0 - 4, yy - 2, f'{mx * k / 4:.2f}'.replace('.', ','))
    n = len(mesi); b = larg / max(n - 1, 1)
    for i, m in enumerate(mesi):
        if n <= 14 or i % 2 == 0: c.setFillColor(SCURO); c.setFont('Helvetica', 6.5); c.drawCentredString(x0 + i * b, y - alto - 11, mese(m))
    for j, sr in enumerate(serie):
        nome, val, col = sr[:3]; tratto = len(sr) > 3 and sr[3]
        c.setStrokeColor(col); c.setLineWidth(1.5 if tratto else 2); c.setDash(4, 3) if tratto else c.setDash()
        p = None
        for i, v in enumerate(val):
            if v is None: p = None; continue
            q = (x0 + i * b, y - alto + alto * v / mx)
            if p: c.line(*p, *q)
            p = q
        c.setDash(); c.setFillColor(col); c.rect(x0 + j * 150, y + 8, 10, 4, stroke=0, fill=1); c.setFillColor(SCURO); c.setFont('Helvetica', 8)
        c.drawString(x0 + j * 150 + 14, y + 6, nome)
    c.setDash()
    return y - alto - 34


COLORI = {'verde': (0xA9, 0xDF, 0xBF), 'rosso': (0xF5, 0xB7, 0xB1), 'giallo': (0xFC, 0xE4, 0x9C), 'blu': (0xAE, 0xD6, 0xF1)}


def sfuma(t, tono):
    """colore di fondo dal bianco (t=0) al tono pieno ma sempre chiaro (t=1): il testo resta scuro e leggibile"""
    t = max(0.0, min(1.0, t or 0)); r, g, b = COLORI[tono]
    f = lambda a: int(255 + (a - 255) * (0.15 + 0.85 * t))
    return HexColor('#%02X%02X%02X' % (f(r), f(g), f(b)))


def _righe(c, testo, font, size, larg):
    """divide il testo in righe che stanno nella larghezza"""
    out = []
    for parte in str(testo).split('\n'):
        riga = ''
        for p in parte.split(' '):
            if c.stringWidth((riga + ' ' + p).strip(), font, size) > larg and riga: out.append(riga); riga = p
            else: riga = (riga + ' ' + p).strip()
        out.append(riga)
    return out


def _larg(colonne):
    libera = W - 2 * M - sum(w for _, w in colonne if w)
    return [w or libera for _, w in colonne]


def altezze(c, colonne, righe, size=8.5):
    """altezza di ogni riga (per allineare le righe della pagina di sinistra con quelle di destra)"""
    L = _larg(colonne)
    return [max(len(_righe(c, t, 'Helvetica', size, w - 6)[:7]) for (t, _), w in zip(r, L)) * (size + 2) + 8 for r in righe]


def tabella(R, y, colonne, righe, size=8.5, hs=None):
    """tabella vera: intestazione blu, righe alterne, bordi, celle colorate (sfumature). Ritorna la y sotto la tabella."""
    c = R.c; larg = _larg(colonne); xs = [M + sum(larg[:k]) for k in range(len(larg))]
    h0 = 26; c.setFillColor(BLU); c.rect(M, y - h0, W - 2 * M, h0, stroke=0, fill=1)
    c.setFillColor(white); c.setFont('Helvetica-Bold', 8)
    for (t, _), x, w in zip(colonne, xs, larg):
        for j, r in enumerate(_righe(c, t, 'Helvetica-Bold', 8, w - 6)[:2]): c.drawString(x + 3, y - 10 - j * 9, r)
    y -= h0
    for n, riga in enumerate(righe):
        testi = [_righe(c, t, 'Helvetica-Bold' if k == 1 else 'Helvetica', size, w - 6)[:7] for k, ((t, _), w) in enumerate(zip(riga, larg))]
        h = hs[n] if hs else max(len(t) for t in testi) * (size + 2) + 8
        if y - h < 60: break
        c.setFillColor(HexColor('#F7F9FC') if n % 2 else white); c.rect(M, y - h, W - 2 * M, h, stroke=0, fill=1)
        for (t, fondo), x, w, tt in zip(riga, xs, larg, testi):
            if fondo is not None: c.setFillColor(fondo); c.rect(x, y - h, w, h, stroke=0, fill=1)
            c.setFillColor(SCURO)
            for j, r in enumerate(tt):
                c.setFont('Helvetica-Bold' if x == xs[1] and j == 0 else 'Helvetica', size); c.drawString(x + 3, y - 11 - j * (size + 2), r)
        c.setStrokeColor(LINEA); c.setLineWidth(0.5); c.rect(M, y - h, W - 2 * M, h, stroke=1, fill=0)
        for x in xs[1:]: c.line(x, y, x, y - h)
        y -= h
    return y


def legenda(R, y):
    """striscia con le sfumature usate"""
    c = R.c; c.setFont('Helvetica', 8)
    for k, (tono, t) in enumerate((('verde', 'a favore'), ('rosso', 'di più / caro'), ('blu', 'sistemando'), ('giallo', 'da controllare'))):
        x = M + k * 125
        for j in range(5): c.setFillColor(sfuma(j / 4, tono)); c.rect(x + j * 9, y - 9, 9, 9, stroke=0, fill=1)
        c.setFillColor(SCURO); c.drawString(x + 50, y - 8, t)
    return y - 20


def riga_tabella(R, y, cols, testi, size=9.5):
    """una riga di tabella con testo a capo; ritorna la y sotto la riga"""
    fondo = min(R.testo(x, y, [t], size, col, font, interl=1.3, larg=w - 8) for (x, w), (t, col, font) in zip(cols, testi))
    R.c.setStrokeColor(LINEA); R.c.setLineWidth(0.5); R.c.line(M, fondo + 4, W - M, fondo + 4)
    return fondo - 6


def crea_report(calc, comune, out, righe=None, offerta=None, anom=None, iva_attesa=None):
    """Struttura (A4, fronte-retro; a sinistra OGGI, a destra la stima con l'offerta):
    1 copertina, introduzione e inquadramento del Comune
    2-3 i contatori (POD) a confronto, con criticità e interventi da fare o da non fare (altre coppie di pagine se servono)
    poi la situazione complessiva (oggi | con l'offerta) e il PUN: come funziona e dove l'offerta conviene di più.
    La filigrana SIMULAZIONE resta finché l'offerta non ha 'confermata': true."""
    nome_off, pod, tot, mesi = leggi(calc)
    nome_off = (offerta or {}).get('nome') or nome_off
    prova = not (offerta or {}).get('confermata')
    MI = leggi_migliorie(calc); PUN = leggi_pun(calc); OF = leggi_offerta(calc); AT = leggi_attuale(calc, pod); anom = anom or {}
    try:
        import fatture_analisi as FN
    except Exception:
        FN = None
    ind, dati = {}, {}
    for v in righe or []:
        d = v.get('dati', v); dati[d.get('pod')] = d
        ind[d.get('pod')] = ' '.join(str(x) for x in (d.get('toponimo'), d.get('via'), d.get('civico')) if x).strip().title()
    prov = next((d.get('prov') for d in dati.values() if d.get('prov')), '')
    forn = sorted({p['forn'] for p in pod if p['forn']})
    R = Report(out, comune, nome_off, prova); c = R.c
    periodo = f"da {mese(mesi[0]['mese'])} a {mese(mesi[-1]['mese'])}" if mesi else 'ultimi 12 mesi'
    diff = tot['diff'] or 0; meno = diff >= 0
    gt = sum(guadagno(m) for m in MI.values())
    pod = sorted(pod, key=lambda p: -(p['att'] or 0))

    # 1 · copertina, introduzione e inquadramento del Comune
    R.pagina('', 'Energia elettrica del Comune')
    y = R.testo(M, H - 150, [f'Comune di {comune}' + (f' ({prov})' if prov else '')], 26, BLU, 'Helvetica-Bold')
    y = R.testo(M, y - 4, ['In questo fascicolo mettiamo a confronto quanto il Comune spende oggi per la luce con quanto spenderebbe con '
                           f'l\'offerta {nome_off}, e indichiamo contatore per contatore cosa conviene sistemare e cosa no. '
                           'Aprendo il fascicolo, a SINISTRA c\'è la situazione di oggi, a DESTRA la stima con la nuova offerta.'], 12.5)
    c.setFillColor(HexColor('#F3F5FB')); c.roundRect(M, y - 150, W - 2 * M, 144, 10, stroke=0, fill=1)
    voci = [('Contatori (POD)', str(len(pod))), ('Fornitore di oggi', ', '.join(forn) or '-'), ('Periodo esaminato', periodo),
            ('Corrente usata in un anno', f'{num(tot["kwh"])} kWh (come circa {num((tot["kwh"] or 0) / KWH_FAMIGLIA)} famiglie)'),
            ('Spesa di oggi per la vendita', f'{euro(tot["att"])} l\'anno'), (f'Spesa stimata con {nome_off}', f'{euro(tot["off"])} l\'anno'),
            ('Differenza stimata', f'{euro(abs(diff))} {"in meno" if meno else "in più"} ({abs(tot["perc"] or 0) * 100:.0f}%)')]
    if gt > 0: voci.append(('Sistemando i contatori, inoltre', f'circa {euro(gt)} l\'anno in meno (stima)'))
    yy = y - 24
    for k, v in voci:
        c.setFillColor(GRIGIO); c.setFont('Helvetica', 10.5); c.drawString(M + 14, yy, k)
        c.setFillColor(SCURO); c.setFont('Helvetica-Bold', 10.5); c.drawString(M + 200, yy, v[:62]); yy -= 16
    y -= 170
    y = R.testo(M, y, ['Tre parole per leggere: POD è il codice del contatore (ogni edificio ne ha uno). kWh misura la corrente usata. '
                       'Costo della vendita è la parte della bolletta che cambia con il fornitore: tasse, trasporto e oneri sono uguali per tutti '
                       'e qui non li contiamo.'], 11, GRIGIO)
    # avviso in copertina se, con il PUN più recente, l'offerta costerebbe più del fornitore di oggi (stesso PUN per tutti e due)
    if PUN and OF and AT:
        ult = max(PUN); pa, po = prezzo(PUN[ult][3], AT), prezzo(PUN[ult][3], OF)
        if po > pa:
            c.setFillColor(ROSA); c.rect(M, y - 52, W - 2 * M, 52, stroke=0, fill=1)
            y = R.testo(M + 10, y - 18, [f'IMPORTANTE: con il PUN di {mese(ult)} il prezzo dell\'energia sarebbe {euro(po, 3)} al kWh con l\'offerta '
                                         f'e {euro(pa, 3)} con il fornitore di oggi: l\'offerta costerebbe di più. Vedi «Dove conviene l\'offerta».'],
                        10.5, SCURO, 'Helvetica-Bold') - 10
    if prova:
        c.setFillColor(HexColor('#FFF4CE')); c.rect(M, y - 34, W - 2 * M, 34, stroke=0, fill=1)
        R.testo(M + 10, y - 22, ['ATTENZIONE: prezzi dell\'offerta da confermare. Tutti i numeri sono una stima.'], 11, SCURO, 'Helvetica-Bold')
    c.setFillColor(GRIGIO); c.setFont('Helvetica', 9); c.drawString(M, 60, f'Preparato da Realized il {dt.date.today().strftime("%d/%m/%Y")}')

    # 2-3 (e seguenti) · i contatori a confronto in tabella: fino a 12 per coppia di pagine
    pkm = max([p['pk_att'] or 0 for p in pod] + [0.001]); RECUPERI = []
    righe_sx, righe_dx = [], []
    for i, p in enumerate(pod, 1):
        mi = MI.get(p['pod'], {}); gg = guadagno(mi); d = p['diff'] or 0
        cr = [x for x in (anom.get(p['pod']) or []) if not x.startswith('IVA')]
        iv = [x.split(' Come:')[0].split(':')[0] for x in (FN.interventi(dati[p['pod']]) if FN and p['pod'] in dati else [])]
        iva = p.get('iva'); kwi, pmx = mi.get('kw_imp'), mi.get('pmax')
        # IVA: dichiarata in fattura, effettiva (IVA € / imponibile €) e attesa (impostazioni, per POD)
        an = (dati.get(p['pod']) or {}).get('analisi') or {}; eff = an.get('iva_effettiva')
        att_iva = (iva_attesa or {}).get(p['pod'], 22)
        dich = iva * 100 if iva is not None else eff
        dubbio = (eff is not None and dich is not None and abs(eff - dich) > 0.5) or (dich is not None and abs(dich - att_iva) > 0.5)
        if dich is not None and dich > att_iva + 0.5:
            rec = (p['att'] or 0) * (dich - att_iva) / 100; RECUPERI.append(rec)
            cr.insert(0, f'IVA {dich:.0f}% invece di {att_iva:.0f}%: forse {euro(rec)}/anno da recuperare (da verificare)')
        elif eff is not None and dich is not None and abs(eff - dich) > 0.5:
            cr.insert(0, f'IVA calcolata diversa dalla scritta: verificare la fattura')
        testo_iva = (f'{dich:.0f}%' if dich is not None else '-') + ('\ncalc. ' + f'{eff:.1f}%'.replace('.', ',') if eff is not None else '')
        sovra = kwi and (pmx or 0) > 1 and pmx * 1.2 < kwi
        righe_sx.append([(str(i), None), (f'{p["pod"]}\n{ind.get(p["pod"]) or (p["forn"] or "")}', None),
                         (f'{num(kwi) if kwi is not None else "-"} kW' + (f'\nusati {num(pmx)}' if pmx is not None and pmx > 0 else ''), sfuma(0.6, 'giallo') if sovra else None),
                         (num(p['kwh']), None),
                         (testo_iva, sfuma(0.8, 'giallo') if dubbio else None),
                         (euro(p['att']), None), (euro((p['att'] or 0) * (1 + (iva or 0))), None),
                         (euro(p['pk_att'], 3), sfuma((p['pk_att'] or 0) / pkm, 'rosso')),
                         ('; '.join(x.split(':')[0] if len(x) > 70 else x for x in cr[:3]) + (f' (+{len(cr) - 3})' if len(cr) > 3 else '') if cr else 'nessuna', sfuma(min(len(cr), 3) / 3, 'giallo') if cr else None)])
        righe_dx.append([(str(i), None), (euro(p['off']), None), (f'{euro(abs(d))} {"in meno" if d >= 0 else "in più"}', sfuma(abs(d) / (max(abs(x['diff'] or 0) for x in pod) or 1), 'verde' if d >= 0 else 'rosso')),
                         (f'{"-" if d >= 0 else "+"}{abs(p["perc"] or 0) * 100:.0f}%', sfuma(min(abs(p['perc'] or 0) / 0.5, 1), 'verde' if d >= 0 else 'rosso')),
                         (euro(p['pk_off'], 3), None),
                         (f'- {euro(gg)}' if gg > 0 else 'nessuna', sfuma(min(gg / 1500, 1), 'blu') if gg > 0 else None),
                         ('; '.join(iv[:2]) if iv else 'non serve intervenire', None if iv else sfuma(0.25, 'verde'))])
    SX = [('N.', 18), ('Contatore (POD)', 98), ('Potenza impegnata', 48), ('kWh anno', 44), ('IVA scritta e calcolata', 34), ('Spesa oggi IVA escl.', 52),
          ('Spesa oggi IVA incl.', 54), ('€/kWh oggi', 44), ('Cosa abbiamo notato', None)]
    DX = [('N.', 22), ('Spesa stimata', 62), ('Differenza €', 62), ('Diff. %', 42), ('€/kWh offerta', 58), ('Sistemando il contatore', 66), ('Interventi da fare (o no)', None)]
    PER = 12
    gruppi = [list(range(i, min(i + PER, len(pod)))) for i in range(0, len(pod), PER)] or [[]]
    for g, grp in enumerate(gruppi):
        tit = 'I contatori' + (f' ({g + 1} di {len(gruppi)})' if len(gruppi) > 1 else '')
        R.pagina('sx', tit)
        R.testo(M, H - 136, ['Quanto spende oggi ogni contatore. Più la casella €/kWh è rossa, più quel contatore paga caro ogni kWh. '
                             'Giallo = da controllare (potenza molto più alta di quella usata, IVA scritta, calcolata o attesa diverse, altre note). L\'IVA «calc.» è l\'IVA in euro divisa per l\'imponibile della fattura. '
                             'Il confronto tra fornitori è IVA esclusa: l\'IVA è uguale per tutti.'], 10, GRIGIO); y = H - 196
        hs = [max(a, b) for a, b in zip(altezze(c, SX, [righe_sx[k] for k in grp]), altezze(c, DX, [righe_dx[k] for k in grp]))]
        tabella(R, y, SX, [righe_sx[k] for k in grp], hs=hs)
        R.pagina('dx', tit)
        y = R.testo(M, H - 136, ['Stessi contatori, stessa riga, con l\'offerta. Verde più scuro = differenza più grande a favore del Comune; '
                                 'rosso = si spenderebbe di più. Blu = minore spesa stimata sistemando il contatore.'], 10, GRIGIO); y = H - 196
        y = tabella(R, y, DX, [righe_dx[k] for k in grp], hs=hs)
        legenda(R, y - 6)

    # situazione complessiva: oggi | con l'offerta
    mx = max([m['att'] or 0 for m in mesi] + [m['off'] or 0 for m in mesi] + [1])
    R.pagina('sx', 'Tutto il Comune')
    y = R.numerone(H - 140, f'Spesa per la vendita in un anno ({periodo})', euro(tot['att']), ROSSO, f'circa {euro((tot["att"] or 0) / 12)} al mese')
    pk_att = (tot['att'] or 0) / (tot['kwh'] or 1)
    y = R.testo(M, y, [f'In media ogni kWh costa oggi {euro(pk_att, 3)}. Ogni colonna è un mese: più è alta, più il Comune ha speso.'], 11, GRIGIO)
    R.barre(y - 30, mesi, 'att', ROSSO, mx)
    R.pagina('dx', 'Tutto il Comune')
    y = R.numerone(H - 140, f'Spesa stimata con {nome_off}', euro(tot['off']), VERDE, f'differenza {euro(abs(diff))} {"in meno" if meno else "in più"}')
    pk_off = (tot['off'] or 0) / (tot['kwh'] or 1)
    y = R.testo(M, y, [f'In media ogni kWh costerebbe {euro(pk_off, 3)}. Stessi mesi e stessi consumi della pagina di sinistra: cambia solo il prezzo.'], 11, GRIGIO)
    y = R.barre(y - 30, mesi, 'off', VERDE, mx)
    R.barra_doppia(y, tot['att'], tot['off'])

    # il PUN: come funziona | dove l'offerta conviene di più
    if PUN:
        km = sorted(PUN)[-24:]
        R.pagina('sx', 'Il PUN, il prezzo di borsa')
        y = R.testo(M, H - 140, [
            'Il PUN è il prezzo all\'ingrosso della corrente in Italia, deciso ogni ora in borsa (GME). Cambia ogni mese.',
            'Le fasce: F1 sono le ore di lavoro (lun-ven 8-19), F2 le ore di mezzo, F3 notte, domeniche e festivi. Di solito F3 costa meno.'], 11.5)
        mxp = max(max(v[:3]) for k, v in PUN.items() if k in km) * 1.1
        y = linee(R, y - 30, [('PUN F1', [PUN[k][0] for k in km], ROSSO), ('PUN F2', [PUN[k][1] for k in km], HexColor('#E67E22')),
                              ('PUN F3', [PUN[k][2] for k in km], BLU)], km, mxp)
        ult = km[-1]; pr = km[-13] if len(km) > 12 else km[0]
        R.testo(M, y, [f'PUN medio di {mese(ult)}: {euro(PUN[ult][3], 3)} al kWh; un anno prima ({mese(pr)}) era {euro(PUN[pr][3], 3)}.',
                       'Quando il PUN sale, sale anche il costo di ogni offerta legata al PUN.'], 11)
        R.pagina('dx', 'Dove conviene l\'offerta')
        molt, alfa, comp = OF.get('molt', 1) or 1, OF.get('alfa', 0) or 0, OF.get('comp', 0) or 0
        y = R.testo(M, H - 140, [f'Con {nome_off} il prezzo è: (PUN + {euro(alfa, 3)}) × {str(molt).replace(".", ",")} + {euro(comp, 3)} al kWh (margine più dispacciamento e capacità)'
                                 + (f', più {euro(OF.get("qf"))} al mese per contatore.' if OF.get('qf') else '.')], 11.5)
        off_m = [prezzo(PUN[k][3], OF or {'molt': molt, 'alfa': alfa, 'comp': comp}) for k in km]
        serie = [(f'{nome_off} (stima)', off_m, VERDE)]
        if AT:
            att_m = [prezzo(PUN[k][3], AT) for k in km]
            serie.append((f'{", ".join(forn) or "fornitore di oggi"}, stesso PUN', att_m, ROSSO))
        else:
            att_m = None; serie.append(('prezzo pagato oggi (media 12 mesi)', [pk_att] * len(km), ROSSO))
        serie.append(('PUN (prezzo di borsa)', [PUN[k][3] for k in km], GRIGIO, True))
        mxo = max(off_m + (att_m or [pk_att])) * 1.15
        y = linee(R, y - 30, serie, km, mxo)
        y = R.testo(M, y, ['Linea grigia tratteggiata: il PUN. Le due linee colorate sono calcolate sullo stesso PUN: la distanza fra le due è la differenza di prezzo per ogni kWh '
                           '(solo energia, senza la quota fissa mensile).'], 10, GRIGIO)
        mesi_ok = [m for m in mesi if (m['att'] or 0) > (m['off'] or 0)]
        righe_t = [f'Negli ultimi 12 mesi l\'offerta sarebbe costata meno in {len(mesi_ok)} mesi su {len(mesi)}.']
        if AT:
            pa, po = att_m[-1], off_m[-1]
            righe_t.append(f'Con il PUN di {mese(km[-1])} ({euro(PUN[km[-1]][3], 3)}): oggi {euro(pa, 3)} al kWh, con l\'offerta {euro(po, 3)} '
                           + ('(costa meno).' if po < pa else '(costa di più).'))
            sg = soglia_pun(AT, OF or {})
            if sg is None or not 0 < sg < 1: righe_t.append('I due prezzi salgono e scendono insieme con il PUN: la differenza al kWh resta circa la stessa con qualunque PUN.')
            elif 0 < sg < 1:
                piu = (AT.get('molt') or 1) > (OF.get('molt') or 1)
                righe_t.append(f'I due prezzi si equivalgono quando il PUN è circa {euro(sg, 3)}: ' +
                               (f'sopra questo valore l\'offerta conviene di più.' if piu else f'sotto questo valore l\'offerta conviene, sopra no.'))
        else:
            righe_t.append('Parametri del fornitore di oggi non letti: la linea rossa è il prezzo medio pagato negli ultimi 12 mesi, non segue il PUN.')
        righe_t.append('Conviene di più ai contatori che oggi pagano molto più della media al kWh e a quelli che consumano di notte e nei festivi (F3).')
        y = R.testo(M, y, righe_t, 11.5)
        top = sorted([p for p in pod if p['pk_att'] and p['pk_off']], key=lambda p: -((p['pk_att'] or 0) - (p['pk_off'] or 0)))[:3]
        if top:
            R.testo(M, y, ['Dove la differenza al kWh è più grande: ' + '; '.join(f'{p["pod"]} ({euro(p["pk_att"], 3)} → {euro(p["pk_off"], 3)})' for p in top) + '.'], 10.5, GRIGIO)

    # ultima · cosa fare
    R.pagina('', 'E adesso?')
    R.testo(M, H - 150, [
        '1. Controllare con l\'ufficio del Comune che i contatori in elenco siano tutti quelli giusti.',
        '2. Fare gli interventi segnati come «da fare» dopo la verifica di un tecnico o del distributore.',
        '3. Chiedere al nuovo fornitore l\'offerta scritta con gli stessi prezzi usati qui e rifare il conto: solo allora i numeri diventano sicuri.',
        'I dettagli dei calcoli, contatore per contatore e mese per mese, sono nel file Excel che accompagna questo fascicolo.'], 13)
    R.salva()
    return out, R.n + (R.n % 2)


if __name__ == '__main__':
    print(crea_report(sys.argv[1], sys.argv[2], sys.argv[3]))
