"""Foto nei documenti Word (M-COM-2, M-COM-2,5, M-COM-4): SEMPRE 4 per pagina, 2 × 2.

Ogni foto sta in un riquadro di misura fissa (RIQ_L × RIQ_A cm): quelle orizzontali riempiono la larghezza,
quelle verticali l'altezza; nessuna viene tagliata e nessuna fa «scappare» le altre a una pagina nuova.
Le righe hanno altezza esatta e non si spezzano; ogni gruppo di 4 è una tabella a sé e comincia una pagina nuova,
quindi una foto troppo alta non può più lasciare pagine con 2 sole foto.

griglia(doc, foto, didascalia, post=None, prima_pagina_nuova=False) → elementi (tabelle e separatori di pagina) da inserire in sequenza nel documento
  foto        lista di dict con almeno 'percorso'
  didascalia  funzione (paragrafo, foto) che scrive la didascalia (max ~2 righe)
  post        funzione facoltativa (tabella) per bordi e allineamento propri del documento

Log versioni (VgdV_Log)
  1.0.0  2026-10-30  Aggiunto  Prima versione: 4 foto per pagina con riquadro fisso (decisione di Vincenzo del 30/10/2026).
"""
import io
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

RIQ_L, RIQ_A = 8.4, 8.0        # riquadro della foto (cm)
RIGA_A = 9.6                   # altezza esatta di una riga: riquadro + didascalia
PER_PAGINA = 4


def foto_nel_riquadro(percorso, lato=1400):
    """(JPEG in memoria, larghezza cm, altezza cm): la foto si adatta al riquadro senza essere tagliata"""
    from PIL import Image, ImageOps
    with Image.open(percorso) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        sc = min(RIQ_L / im.width, RIQ_A / im.height)
        w, h = im.width * sc, im.height * sc
        im.thumbnail((lato, lato))
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=82, optimize=True)
    buf.seek(0)
    return buf, w, h


def _riga_fissa(riga):
    pr = riga._tr.get_or_add_trPr()
    for tag in ('w:cantSplit', 'w:trHeight'):
        for v in pr.findall(qn(tag)):
            pr.remove(v)
    pr.append(OxmlElement('w:cantSplit'))
    h = OxmlElement('w:trHeight')
    h.set(qn('w:val'), str(int(RIGA_A / 2.54 * 1440))); h.set(qn('w:hRule'), 'exact')
    pr.append(h)


def _separatore():
    """paragrafo minuscolo che apre una pagina nuova"""
    p = OxmlElement('w:p'); ppr = OxmlElement('w:pPr')
    ppr.append(OxmlElement('w:pageBreakBefore'))
    sp = OxmlElement('w:spacing'); sp.set(qn('w:before'), '0'); sp.set(qn('w:after'), '0'); sp.set(qn('w:line'), '20'); sp.set(qn('w:lineRule'), 'exact')
    ppr.append(sp)
    rpr = OxmlElement('w:rPr'); sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '2'); rpr.append(sz); ppr.append(rpr)
    p.append(ppr)
    return p


def griglia(doc, foto, didascalia, post=None, prima_pagina_nuova=False):
    """prima_pagina_nuova=True quando prima delle foto c'è altro (titolo + legenda delle aree): le foto partono dalla pagina dopo"""
    elementi = []
    for n0 in range(0, len(foto), PER_PAGINA):
        gruppo = foto[n0:n0 + PER_PAGINA]
        t = doc.add_table(rows=2, cols=2)
        for riga in t.rows:
            _riga_fissa(riga)
        for i, x in enumerate(gruppo):
            c = t.rows[i // 2].cells[i % 2]
            c.width = Cm(RIQ_L + 0.4)
            p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            try:
                buf, w, h = foto_nel_riquadro(x['percorso'])
                p.add_run().add_picture(buf, width=Cm(w), height=Cm(h))
            except Exception:
                p.add_run('[foto non leggibile]')
            d = c.add_paragraph(); d.alignment = WD_ALIGN_PARAGRAPH.CENTER
            d.paragraph_format.space_before = Pt(2); d.paragraph_format.space_after = Pt(0)
            didascalia(d, x)
        if post:
            post(t)
        corpo = t._tbl.getparent(); corpo.remove(t._tbl)      # doc.add_table l'ha messa in fondo: la sposta il chiamante
        if n0 or prima_pagina_nuova:
            elementi.append(_separatore())
        elementi.append(t._tbl)
    return elementi


def inserisci_dopo(primo, elementi):
    """mette gli elementi uno dopo l'altro dopo `primo`; ritorna l'ultimo"""
    prev = primo
    for e in elementi:
        prev.addnext(e); prev = e
    return prev
