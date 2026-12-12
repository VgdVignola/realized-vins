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
            pod.append({'pod': r[0], 'forn': r[1], 'kwh': r[2], 'att': r[3], 'off': r[4], 'diff': r[5], 'perc': r[6], 'pk_att': r[7], 'pk_off': r[8]})
        elif modo == 'dopo' and isinstance(r[0], str) and len(r[0]) == 7 and r[0][4] == '-' and isinstance(r[1], (int, float)):
            mesi.append({'mese': r[0], 'att': r[1], 'off': r[2]})
    if not tot: raise ValueError('foglio CONFRONTO senza riga TOTALE (file non ricalcolato?)')
    return off, pod, tot, mesi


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

    def salva(self):
        if self.n % 2: self.pagina('', ''); self.testo(M, H / 2, ['Pagina lasciata bianca per la stampa fronte-retro.'], 10, GRIGIO)
        self.c.save()


def crea_report(calc, comune, out, righe=None, offerta=None):
    """calc = xlsx calcolato; righe = voci del Comune (per gli indirizzi dei POD); offerta = dizionario dell'offerta.
    La filigrana SIMULAZIONE resta finché l'offerta non ha 'confermata': true."""
    nome_off, pod, tot, mesi = leggi(calc)
    nome_off = (offerta or {}).get('nome') or nome_off
    prova = not (offerta or {}).get('confermata')
    ind = {}
    for v in righe or []:
        d = v.get('dati', v)
        ind[d.get('pod')] = ' '.join(str(x) for x in (d.get('toponimo'), d.get('via'), d.get('civico')) if x).strip().title()
    R = Report(out, comune, nome_off, prova); c = R.c
    periodo = f"da {mese(mesi[0]['mese'])} a {mese(mesi[-1]['mese'])}" if mesi else 'ultimi 12 mesi'
    diff = tot['diff'] or 0; meno = diff >= 0

    # 1 · copertina (pagina di destra)
    R.pagina('', 'Energia elettrica')
    y = R.testo(M, H - 150, [f'Comune di {comune}'], 26, BLU, 'Helvetica-Bold')
    y = R.testo(M, y - 10, ['Quanto spende oggi il Comune per la luce, e quanto spenderebbe con un\'altra offerta.',
                            f'Conti fatti sulle bollette vere, mese per mese, {periodo}.'], 14, SCURO)
    y = R.testo(M, y - 20, ['Come si legge questo fascicolo: aprilo. A SINISTRA trovi quello che il Comune spende oggi. '
                            f'A DESTRA, sulla pagina di fronte, la stessa cosa con l\'offerta {nome_off}.'], 13, SCURO)
    if prova:
        c.setFillColor(HexColor('#FFF4CE')); c.rect(M, y - 70, W - 2 * M, 64, stroke=0, fill=1)
        R.testo(M + 12, y - 28, ['ATTENZIONE: i prezzi dell\'offerta sono ancora da confermare. Tutti i numeri sono una prova.'], 12, SCURO, 'Helvetica-Bold')
    c.setFillColor(GRIGIO); c.setFont('Helvetica', 10); c.drawString(M, 80, f'Preparato da Realized il {dt.date.today().strftime("%d/%m/%Y")}')

    # 2 · come leggere (sinistra) e 3 · in breve (destra)
    R.pagina('', 'Prima di iniziare: tre parole')
    R.testo(M, H - 150, [
        'POD: è il "codice del contatore". Ogni edificio del Comune (scuola, municipio, lampioni…) ha il suo.',
        'kWh: è l\'unità con cui si misura quanta corrente si usa. Una famiglia ne usa circa 2.700 in un anno.',
        'Costo della vendita: è la parte della bolletta che dipende dal fornitore scelto. Le tasse, il trasporto della corrente e gli oneri '
        'li pagano tutti allo stesso modo, qualunque fornitore si scelga: per questo qui non li contiamo.',
        'Stima: prendiamo i consumi veri dell\'ultimo anno e facciamo il conto con i prezzi dell\'altra offerta. '
        'Se in futuro i consumi o i prezzi cambiano, cambia anche il risultato.'], 13)
    R.pagina('dx', 'In breve')
    y = R.numerone(H - 140, 'Differenza stimata in un anno', euro(abs(diff)) + (' in meno' if meno else ' in più'), VERDE if meno else ROSSO,
                   f'{abs(tot["perc"] or 0) * 100:.0f}% {"in meno" if meno else "in più"}')
    y = R.barra_doppia(y - 10, tot['att'], tot['off'])
    R.testo(M, y, [f'Vuol dire circa {euro(abs(diff) / 12)} {"in meno" if meno else "in più"} ogni mese, '
                   f'cioè circa {euro(abs(diff) / 365, 2)} al giorno.',
                   f'Il conto riguarda {len(pod)} contatori e {num(tot["kwh"])} kWh in un anno, '
                   f'quanto usano circa {num((tot["kwh"] or 0) / KWH_FAMIGLIA)} famiglie.'], 13)

    # 4-5 · il Comune intero: oggi | con l'offerta
    mx = max([m['att'] or 0 for m in mesi] + [m['off'] or 0 for m in mesi] + [1])
    R.pagina('sx', 'Tutto il Comune')
    y = R.numerone(H - 140, f'Spesa per la vendita in un anno ({periodo})', euro(tot['att']), ROSSO, f'circa {euro((tot["att"] or 0) / 12)} al mese')
    R.testo(M, y, ['Ogni colonna è un mese: più è alta, più il Comune ha speso.'], 11, GRIGIO); R.barre(y - 30, mesi, 'att', ROSSO, mx)
    R.pagina('dx', 'Tutto il Comune')
    y = R.numerone(H - 140, f'Spesa stimata con {nome_off}', euro(tot['off']), VERDE, f'circa {euro((tot["off"] or 0) / 12)} al mese')
    R.testo(M, y, ['Stessi mesi e stessi consumi della pagina di sinistra: cambia solo il prezzo.'], 11, GRIGIO); R.barre(y - 30, mesi, 'off', VERDE, mx)

    # 6… · contatore per contatore: oggi | con l'offerta
    for i, p in enumerate(sorted(pod, key=lambda p: -(p['att'] or 0))):
        dove = ind.get(p['pod']) or ''
        tit = f'Contatore {i + 1} di {len(pod)}'
        for lato in ('sx', 'dx'):
            R.pagina(lato, tit)
            y = R.testo(M, H - 140, [f'{dove}  ·  codice {p["pod"]}' if dove else f'codice {p["pod"]}'], 12, GRIGIO)
            if lato == 'sx':
                y = R.numerone(y, f'Spesa in un anno con {p["forn"] or "il fornitore attuale"}', euro(p['att']), ROSSO, f'{num(p["kwh"])} kWh')
                R.testo(M, y, [f'Ogni kWh costa in media {euro(p["pk_att"], 3)}.',
                               f'Al mese sono circa {euro((p["att"] or 0) / 12)}.'], 13)
            else:
                d = p['diff'] or 0
                y = R.numerone(y, f'Spesa stimata con {nome_off}', euro(p['off']), VERDE, f'{num(p["kwh"])} kWh')
                y = R.testo(M, y, [f'Ogni kWh costerebbe in media {euro(p["pk_off"], 3)}.',
                                   f'Differenza stimata: {euro(abs(d))} {"in meno" if d >= 0 else "in più"} in un anno '
                                   f'({abs(p["perc"] or 0) * 100:.0f}%).'], 13)
                R.barra_doppia(y - 10, p['att'], p['off'])

    # ultima · cosa fare
    R.pagina('', 'E adesso?')
    R.testo(M, H - 150, [
        '1. Controllare con l\'ufficio del Comune che i contatori in elenco siano tutti quelli giusti.',
        '2. Chiedere al nuovo fornitore l\'offerta scritta con gli stessi prezzi usati qui.',
        '3. Rifare il conto con l\'offerta scritta: solo allora i numeri diventano sicuri.',
        'I dettagli dei calcoli, contatore per contatore e mese per mese, sono nel file Excel che accompagna questo fascicolo.'], 13)
    R.salva()
    return out, R.n + (R.n % 2)


if __name__ == '__main__':
    print(crea_report(sys.argv[1], sys.argv[2], sys.argv[3]))
