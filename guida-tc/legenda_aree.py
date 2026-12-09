"""Legenda «Tipologie di intervento ed inquadramento aree» (v3.53.0, 20/10/2026).

Il blocco (titolo + tabella con freccia d'ingresso, riquadri a colori, linee) viene dall'offerta di Vincenzo
«Via Jannelli 92 … M-COM-4_v006.docx» ed è salvato in modelli-sopralluogo/legenda-aree.xml.
Si inserisce all'inizio della documentazione fotografica di M-COM-2 e M-COM-4 (e nell'M-COM-2,5),
così le foto si possono segnare con gli stessi colori, retini e linee.
  estrai(docx)            → ricava e salva il blocco dal documento sorgente
  inserisci(dopo_el)      → copia il blocco subito dopo l'elemento dato (w:p o w:tbl) e lo ritorna
"""
import copy, os, random, re
from lxml import etree

QUI = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(QUI, 'modelli-sopralluogo', 'legenda-aree.xml')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
WP = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'


def estrai(sorgente):
    import docx
    d = docx.Document(sorgente)
    el = list(d.element.body)
    i = next(k for k, e in enumerate(el) if 'LEGENDA TIPOLOGIE' in ''.join(t.text or '' for t in e.iter('{%s}t' % W)).upper())
    blocco = [el[i]] + [e for e in el[i + 1:i + 2] if e.tag == '{%s}tbl' % W]
    radice = etree.Element('legenda', nsmap=el[i].nsmap)
    for e in blocco:
        radice.append(copy.deepcopy(e))
    _togli_elenchi(radice)
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, 'wb') as f:
        f.write(etree.tostring(radice, encoding='utf-8'))
    return {'ok': True, 'elementi': len(blocco), 'file': FILE}


def _togli_elenchi(radice):
    """«A. Intervento 1» era un elenco numerato del documento sorgente: diventa testo, così vale in qualsiasi documento"""
    lettere = iter('ABCDEFGHIJ')
    for p in radice.iter('{%s}p' % W):
        num = p.find('{%s}pPr/{%s}numPr' % (W, W))
        if num is None:
            continue
        num.getparent().remove(num)
        r = p.find('{%s}r' % W)
        if r is None:
            continue
        nr = copy.deepcopy(r)
        for x in list(nr):
            if x.tag != '{%s}rPr' % W:
                nr.remove(x)
        t = etree.SubElement(nr, '{%s}t' % W); t.text = next(lettere) + '.'
        etree.SubElement(nr, '{%s}tab' % W)
        r.addprevious(nr)


def disponibile():
    return os.path.isfile(FILE)


def inserisci(dopo_el):
    """inserisce una copia del blocco dopo dopo_el; codici dei disegni rinumerati (Word non vuole doppioni)"""
    if not disponibile():
        return []
    radice = etree.fromstring(open(FILE, 'rb').read())
    nuovi = []
    rif = dopo_el
    for e in list(radice):
        c = copy.deepcopy(e)
        for dp in c.iter('{%s}docPr' % WP):
            dp.set('id', str(random.randint(10 ** 8, 2 * 10 ** 9)))
        rif.addnext(c)
        rif = c
        nuovi.append(c)
    return nuovi


if __name__ == '__main__':
    import sys
    print(estrai(sys.argv[1]))
