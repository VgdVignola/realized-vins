"""Tabelle con numeri nei documenti Word: fogli Excel incorporati (doppio clic in Word per modificarli), con i parziali nelle formule delle celle.
Regola di Vincenzo del 02/11/2026: ogni tabella con numeri, somme o formule nei documenti (M-COM-2,5 e successivi) si fa così.

incorpora(doc, nome, righe, ...)  aggiunge il foglio in fondo al documento; se c'è sostituisci=<elemento> prende il suo posto.
  righe  lista di righe: numero, testo o formula ("=7+12+7", "=C3-24*2.88")
  intest / parziali / totali  indici (da 0) delle righe da evidenziare;  larg  larghezze colonne Excel;  mostra {(riga, col): testo} per l'anteprima
In Word si vede un'immagine con i risultati; i parziali restano nella formula e si vedono aprendo il foglio.

Log versioni (VgdV_Log)
  1.0.0  2026-11-02  Aggiunto  Prima versione.
"""
import io, os, re
import openpyxl
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter as GL, column_index_from_string as CI
from PIL import Image, ImageDraw, ImageFont
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from docx.oxml import parse_xml
from docx.oxml.ns import qn

BLU, CHIARO = '1E2F63', 'E8ECF6'
LATO = Side(style='thin', color='A8B1C5')
NS = ('xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"')


def valori(righe):
    """risultati delle formule (somme, riferimenti, + - * /), per l'anteprima e i controlli; le formule IF restano vuote"""
    memo = {}

    def val(r, c):
        if (r, c) in memo:
            return memo[(r, c)]
        v = righe[r][c] if r < len(righe) and c < len(righe[r]) else None
        if isinstance(v, str) and v.startswith('=IF('):
            v = None
        elif isinstance(v, str) and v.startswith('='):
            def somma(m):
                x = [val(a, b) for a in range(int(m[2]) - 1, int(m[4])) for b in range(CI(m[1]) - 1, CI(m[3]))]
                return repr(sum(y for y in x if isinstance(y, (int, float))))
            e = re.sub(r'SUM\(([A-Z]+)(\d+):([A-Z]+)(\d+)\)', somma, v[1:])
            e = re.sub(r'\$?([A-Z]{1,2})\$?(\d+)', lambda m: repr(val(int(m[2]) - 1, CI(m[1]) - 1) or 0), e)
            v = eval(e, {'__builtins__': {}})
        memo[(r, c)] = v
        return v
    return [[val(r, c) for c in range(len(righe[r]))] for r in range(len(righe))]


def _testo(v):
    if v is None or v == '':
        return ''
    if isinstance(v, str):
        return v
    return ('{:,.2f}'.format(v)).replace(',', 'X').replace('.', ',').replace('X', '.')


def foglio_xlsx(nome, righe, intest, parziali, totali, larg):
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = nome[:31]
    for r, row in enumerate(righe):
        for c, v in enumerate(row):
            x = ws.cell(r + 1, c + 1, v if v != '' else None)
            forte = r in intest or r in parziali or r in totali
            x.border = Border(left=LATO, right=LATO, top=LATO, bottom=LATO)
            x.font = Font(name='Calibri', size=10, bold=forte, color='FFFFFF' if r in intest else '000000')
            x.alignment = Alignment(wrap_text=True, vertical='center', horizontal='left' if c == 0 else 'center')
            if isinstance(v, (int, float)) or (isinstance(v, str) and v.startswith('=')):
                x.number_format = '#,##0.00'
            if r in intest:
                x.fill = PatternFill('solid', fgColor=BLU)
            elif forte:
                x.fill = PatternFill('solid', fgColor=CHIARO)
    for i, w in enumerate(larg, 1):
        ws.column_dimensions[GL(i)].width = w
    wb.calculation.fullCalcOnLoad = True
    b = io.BytesIO(); wb.save(b)
    return b.getvalue()


def _font(forte):
    for f in ('/System/Library/Fonts/Supplemental/Arial%s.ttf' % (' Bold' if forte else ''), '/Library/Fonts/Arial.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, 26)
    return ImageFont.load_default()


def anteprima(righe, intest, parziali, totali, larg, mostra=None):
    V = valori(righe); mostra = mostra or {}
    T = [[mostra.get((r, c)) or _testo(V[r][c]) for c in range(len(righe[r]))] for r in range(len(righe))]
    cw = [int(w * 17) for w in larg]; prova = ImageDraw.Draw(Image.new('L', (1, 1)))

    def a_capo(t, f, m):
        out, l = [], ''
        for w in str(t).split(' '):
            if prova.textlength((l + ' ' + w).strip(), font=f) <= m:
                l = (l + ' ' + w).strip()
            else:
                out.append(l); l = w
        return out + [l]
    alt = [max(max(len(a_capo(t, _font(True), cw[c] - 14)) for c, t in enumerate(row)) * 32 + 14, 44) for row in T]
    W, H = sum(cw) + 2, sum(alt) + 2
    im = Image.new('RGB', (W, H), 'white'); dr = ImageDraw.Draw(im); y = 0
    for r, row in enumerate(T):
        x = 0; forte = r in intest or r in parziali or r in totali; f = _font(forte)
        for c, t in enumerate(row):
            dr.rectangle([x, y, x + cw[c], y + alt[r]], fill='#' + BLU if r in intest else ('#' + CHIARO if forte else 'white'), outline='#A8B1C5')
            ll = a_capo(t, f, cw[c] - 14); yy = y + (alt[r] - len(ll) * 32) // 2
            for l in ll:
                xx = x + 8 if c == 0 else x + (cw[c] - dr.textlength(l, font=f)) / 2
                dr.text((xx, yy), l, font=f, fill='white' if r in intest else '#111827'); yy += 32
            x += cw[c]
        y += alt[r]
    b = io.BytesIO(); im.save(b, 'PNG'); b.seek(0)
    return b, W, H


def incorpora(doc, nome, righe, intest=(), parziali=(), totali=(), larg=None, mostra=None, sostituisci=None, larghezza_cm=17.0):
    larg = larg or [14] * len(righe[0])
    part = doc.part; n = sum(1 for p in part.package.iter_parts() if '/word/embeddings/' in str(p.partname)) + 1
    dati = foglio_xlsx(nome, righe, set(intest), set(parziali), set(totali), larg)
    pz = Part(PackURI('/word/embeddings/Microsoft_Excel_Worksheet%d.xlsx' % n), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', dati, part.package)
    rx = part.relate_to(pz, 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/package')
    png, W, H = anteprima(righe, set(intest), set(parziali), set(totali), larg, mostra)
    ri, _ = part.get_or_add_image(png)
    wp = larghezza_cm / 2.54 * 72; hp = wp * H / W
    x = parse_xml('<w:p %s><w:r><w:object w:dxaOrig="%d" w:dyaOrig="%d"><v:shapetype id="_x0000_t75" coordsize="21600,21600" o:spt="75" o:preferrelative="t" path="m@4@5l@4@11@9@11@9@5xe" filled="f" stroked="f"><v:stroke joinstyle="miter"/><v:path o:extrusionok="f" gradientshapeok="t" o:connecttype="rect"/><o:lock v:ext="edit" aspectratio="t"/></v:shapetype>'
                  '<v:shape id="_x0000_i10%d" type="#_x0000_t75" style="width:%.1fpt;height:%.1fpt" o:ole=""><v:imagedata r:id="%s" o:title=""/></v:shape>'
                  '<o:OLEObject Type="Embed" ProgID="Excel.Sheet.12" ShapeID="_x0000_i10%d" DrawAspect="Content" ObjectID="_17%d0000000" r:id="%s"/></w:object></w:r></w:p>'
                  % (NS, wp * 20, hp * 20, n, wp, hp, ri, n, n, rx))
    if sostituisci is not None:
        sostituisci.addprevious(x); sostituisci.getparent().remove(sostituisci)
    else:
        doc.add_paragraph()._p.addprevious(x)
    return x
