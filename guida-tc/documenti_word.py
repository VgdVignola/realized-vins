"""Documenti Word impaginati con un modello .dotx — v1.147.0, sezione DOTX dalla v1.148.0.
v1.149.0: modelli .dotx caricati con drag&drop; documento base anche in PDF (pdftotext).

Si parte da un documento base (testo/Markdown incollato, .docx, .md o .txt caricato) e lo si impagina
con uno dei modelli .dotx della libreria (Tools/modelli-word/*.dotx, es. EA_V.Vignola_0.0.3.dotx).

Come funziona con i modelli EA (copertina | contenuto | chiusura, tre sezioni):
- copertina e chiusura restano quelle del modello; titolo, destinatario, categoria, sottotitolo e riferimento
  vanno nelle proprietà del documento, che Word riporta nelle caselle della copertina e nell'header;
- la parte centrale d'esempio del modello si svuota (si tiene il sommario, se richiesto) e al suo posto entra
  il testo, con gli stili del modello: # → Titolo 1, ## → Titolo 2, ### → Titolo 3, elenchi, tabelle,
  «> » → EA Riquadro, «!! » → EA Attenzione, «>> » → EA Testo normativo, «Fonte:» → EA Nota fonte.
Un .dotx senza le tre sezioni viene usato così com'è: si svuota il corpo e si mette il testo.
"""
import base64
import copy
import datetime
import io
import os
import re
import urllib.parse
import zipfile

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor

QUI = os.path.dirname(os.path.abspath(__file__))
MODELLI = os.path.normpath(os.path.join(QUI, '..', '..', 'modelli-word'))
USCITA = os.path.join(MODELLI, 'creati')

TIPO_DOC = b'wordprocessingml.document.main+xml'
TIPO_DOTX = b'wordprocessingml.template.main+xml'


# ---------- libreria dei modelli ----------
def elenco_modelli():
    out = []
    for cartella, etichetta in ((MODELLI, ''), (os.path.join(MODELLI, 'archivio'), 'archivio')):
        if not os.path.isdir(cartella):
            continue
        for n in sorted(os.listdir(cartella), reverse=True):
            if n.lower().endswith('.dotx') and not n.startswith('~$'):
                f = os.path.join(cartella, n)
                out.append({'nome': n, 'percorso': os.path.relpath(f, MODELLI), 'archivio': bool(etichetta),
                            'data': datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%Y-%m-%d')})
    return {'modelli': out, 'cartella': MODELLI}


def _apri_dotx(rel):
    f = os.path.normpath(os.path.join(MODELLI, rel))
    if not f.startswith(MODELLI) or not os.path.isfile(f):
        raise ValueError('Modello non trovato: ' + rel)
    # python-docx apre solo .docx: cambio il tipo del documento principale in memoria
    buf = io.BytesIO()
    with zipfile.ZipFile(f) as zin, zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            dati = zin.read(it.filename)
            if it.filename == '[Content_Types].xml':
                dati = dati.replace(TIPO_DOTX, TIPO_DOC)
            zout.writestr(it, dati)
    buf.seek(0)
    return docx.Document(buf)


# ---------- lettura del documento base in blocchi ----------
def blocchi_da_testo(testo):
    """Markdown semplice → lista di blocchi (tipo, contenuto)."""
    out, tab = [], []
    def chiudi_tab():
        if tab:
            righe = [r for r in tab if not re.fullmatch(r'\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?', r)]
            out.append(('tabella', [[c.strip() for c in r.strip().strip('|').split('|')] for r in righe]))
            tab.clear()
    for riga in (testo or '').replace('\r\n', '\n').split('\n'):
        r = riga.rstrip()
        if r.lstrip().startswith('|'):
            tab.append(r.strip()); continue
        chiudi_tab()
        s = r.strip()
        if not s:
            continue
        m = re.match(r'^(#{1,3})\s+(.*)', s)
        if m:
            out.append(('h%d' % len(m.group(1)), m.group(2))); continue
        if s.startswith('!!'):
            out.append(('attenzione', s[2:].strip())); continue
        if s.startswith('>>'):
            out.append(('normativo', s[2:].strip())); continue
        if s.startswith('>'):
            out.append(('riquadro', s[1:].strip())); continue
        m = re.match(r'^[-*•]\s+(.*)', s)
        if m:
            out.append(('punto', m.group(1))); continue
        m = re.match(r'^\d+[.)]\s+(.*)', s)
        if m:
            out.append(('numero', m.group(1))); continue
        if re.match(r'^(fonte|fonti)\s*:', s, re.I):
            out.append(('fonte', s)); continue
        out.append(('testo', s))
    chiudi_tab()
    return out


def blocchi_da_docx(dati):
    d = docx.Document(io.BytesIO(dati))
    out = []
    for el in d.element.body:
        if el.tag == qn('w:tbl'):
            t = docx.table.Table(el, d)
            larg = [int(w.get(qn('w:w'), '0')) for w in el.findall(qn('w:tblPr') + '/' + qn('w:tblW')) if w.get(qn('w:type')) == 'dxa']
            if larg and max(larg) >= 11000:
                continue  # copertina o chiusura a tutta pagina di un documento già impaginato: le rimette il modello
            righe = [[c.text.strip() for c in r.cells] for r in t.rows]
            # tabelle usate come riquadri (una colonna, o una riga con celle uguali): diventano «EA Riquadro»
            unica = all(len(set(r)) == 1 for r in righe)
            if unica or len(t.columns) == 1:
                for r in righe:
                    for riga in (r[0] if r else '').split('\n'):
                        if riga.strip():
                            out.append(('riquadro', riga.strip()))
            elif len(righe) == 1:  # riga sola «etichetta | valore»: si accoda alla tabella precedente dello stesso tipo
                if out and out[-1][0] == 'tabella_kv':
                    out[-1][1].append(righe[0])
                else:
                    out.append(('tabella_kv', [righe[0]]))
            else:
                out.append(('tabella', righe))
        elif el.tag == qn('w:p'):
            p = docx.text.paragraph.Paragraph(el, d)
            s = p.text.strip()
            if not s:
                continue
            nome = (p.style.name if p.style is not None else '').lower()
            if nome.startswith(('toc', 'sommario')) or s.lower() in ('sommario', 'indice dei capitoli') or _ha_toc(el):
                continue  # il sommario lo rifà il modello
            m = re.search(r'(heading|titolo)\s*([1-3])', nome)
            if m:
                out.append(('h' + m.group(2), s))
            elif nome in ('title', 'titolo'):
                out.append(('h1', s))
            elif 'list number' in nome or 'elenco numerato' in nome:
                out.append(('numero', s))
            elif 'list' in nome or 'elenco' in nome or p._p.pPr is not None and p._p.pPr.numPr is not None:
                out.append(('punto', s))
            elif nome.startswith('ea '):
                out.append(({'ea riquadro': 'riquadro', 'ea attenzione': 'attenzione', 'ea testo normativo': 'normativo',
                             'ea nota fonte': 'fonte'}.get(nome, 'testo'), s))
            else:
                out.append(('testo', s))
    return out


# ---------- scrittura nel modello ----------
STILI = {'h1': 'Heading 1', 'h2': 'Heading 2', 'h3': 'Heading 3', 'punto': 'List Bullet', 'numero': 'List Number',
         'riquadro': 'EA Riquadro', 'attenzione': 'EA Attenzione', 'normativo': 'EA Testo normativo',
         'fonte': 'EA Nota fonte', 'testo': 'Normal'}


def _stile(doc, nome):
    try:
        return doc.styles[nome]
    except KeyError:
        return doc.styles['Normal']


def _testo_con_grassetti(p, testo):
    """**grassetto** e *corsivo* in linea."""
    for pezzo in re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*)', testo):
        if pezzo.startswith('**') and pezzo.endswith('**'):
            p.add_run(pezzo[2:-2]).bold = True
        elif pezzo.startswith('*') and pezzo.endswith('*') and len(pezzo) > 2:
            p.add_run(pezzo[1:-1]).italic = True
        elif pezzo:
            p.add_run(pezzo)


def _nuovo_par(doc, ancora, stile, testo, pagina_nuova=False):
    p = doc.add_paragraph(style=_stile(doc, stile))
    _testo_con_grassetti(p, testo)
    if pagina_nuova:
        p.paragraph_format.page_break_before = True
    ancora.addprevious(p._p)
    return p


def _nuova_tabella(doc, ancora, righe, intestazione=True):
    if not righe:
        return
    n = max(len(r) for r in righe)
    t = doc.add_table(rows=0, cols=n)
    try:
        t.style = doc.styles['EA Tabella']
    except KeyError:
        t.style = doc.styles['Table Grid'] if 'Table Grid' in [s.name for s in doc.styles] else None
    look = OxmlElement('w:tblLook')
    for k, v in (('w:firstRow', '1' if intestazione else '0'), ('w:firstColumn', '1'), ('w:noHBand', '0'), ('w:noVBand', '1'), ('w:lastRow', '0'), ('w:lastColumn', '0')):
        look.set(qn(k), v)
    t._tbl.tblPr.append(look)
    for i, r in enumerate(righe):
        celle = t.add_row().cells
        for c, v in zip(celle, r + [''] * (n - len(r))):
            run = c.paragraphs[0].add_run(v)
            if i == 0 and intestazione:  # intestazione: bianco esplicito, lo stile di paragrafo vincerebbe sul colore della tabella
                run.bold = True; run.font.color.rgb = RGBColor.from_string('FFFFFF')
    ancora.addprevious(t._tbl)
    ancora.addprevious(doc.add_paragraph()._p)  # spazio dopo la tabella


def _sectpr_par(body):
    return [el for el in body if el.tag == qn('w:p') and el.find('.//' + qn('w:sectPr')) is not None]


def _ha_toc(el):
    return any('TOC' in (t.text or '') for t in el.iter(qn('w:instrText')))


def compila(doc, blocchi, sommario=True, capitolo_su_pagina_nuova=True):
    body = doc.element.body
    fini = _sectpr_par(body)
    figli = list(body)
    if len(fini) >= 2:                      # modello EA: copertina | contenuto | chiusura
        inizio, fine = figli.index(fini[0]) + 1, figli.index(fini[1])
        ancora = fini[1]
        zona = figli[inizio:fine]
        tieni = set()
        if sommario:
            for i, el in enumerate(zona):
                if _ha_toc(el):
                    # dal primo elemento della zona fino all'interruzione di pagina dopo il sommario
                    j = i
                    while j + 1 < len(zona) and not zona[j].findall('.//' + qn('w:br')):
                        j += 1
                    tieni = set(range(0, j + 1))
                    break
        for k, el in enumerate(zona):
            if k not in tieni:
                body.remove(el)
        # le pagine nuove le decidono i titoli del testo, non più quelle del modello
        primo_titolo = True
    else:                                   # modello generico: corpo svuotato
        for el in figli:
            if el.tag != qn('w:sectPr'):
                body.remove(el)
        ancora = OxmlElement('w:p'); body.insert(len(body) - 1, ancora)
        primo_titolo = True
    for tipo, val in blocchi:
        if tipo in ('tabella', 'tabella_kv'):
            _nuova_tabella(doc, ancora, val, intestazione=tipo == 'tabella')
            continue
        pagina = False
        if tipo == 'h1':
            pagina = capitolo_su_pagina_nuova and not primo_titolo  # il primo capitolo segue sommario o copertina
            primo_titolo = False
        _nuovo_par(doc, ancora, STILI.get(tipo, 'Normal'), val, pagina)
    if len(fini) < 2 and ancora.getparent() is not None and not len(ancora):
        body.remove(ancora)


MESI = ['01_gennaio', '02_febbraio', '03_marzo', '04_aprile', '05_maggio', '06_giugno', '07_luglio',
        '08_agosto', '09_settembre', '10_ottobre', '11_novembre', '12_dicembre']


def _slug(s, n=60):
    """Parte di nome file: minuscole, senza accenti, spazi e simboli, parole unite da trattini."""
    import unicodedata
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s.lower()).strip('-')
    return s[:n].rstrip('-')


def nome_uscita(titolo, destinatario=''):
    """v1.150.0: il file creato si rinomina SEMPRE con la regola del progetto
    AAAA-MM-GG_dotx_<titolo>[_<destinatario>].docx e va in creati/AAAA/MM_mese/; mai il nome originale."""
    oggi = datetime.date.today()
    cartella = os.path.join(USCITA, str(oggi.year), MESI[oggi.month - 1])
    base = '%s_dotx_%s' % (oggi.isoformat(), _slug(titolo, 50) or 'documento')
    if _slug(destinatario):
        base += '_' + _slug(destinatario, 30)
    nome, i = base + '.docx', 2
    while os.path.exists(os.path.join(cartella, nome)):
        nome = '%s-%d.docx' % (base, i); i += 1
    return cartella, nome


def titolo_da_file(nome_file):
    """Titolo leggibile dal nome del file originale: via estensione, date, trattini e sigle tecniche."""
    t = re.sub(r'\.[^.]+$', '', os.path.basename(nome_file or ''))
    t = re.sub(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}[./]\d{1,2}[./]\d{2,4}\b', ' ', t)
    t = re.sub(r'\b(agg|rev|def|bozza|copia|v\d+)\b\.?', ' ', t, flags=re.I)
    t = re.sub(r'[_\-+]+', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    # parole in maiuscolo (tranne le sigle corte, es. EA, 15K) in minuscolo, poi iniziale maiuscola
    sigle = {'EA', 'IVA', 'TC', 'RA', 'RC', 'PEC', 'SDD', 'TAN', 'TAEG', 'CF', 'ISO'}
    t = ' '.join(w.lower() if w.isupper() and w not in sigle and not re.search(r'\d', w) else w for w in t.split())
    return t[:1].upper() + t[1:]


def crea(d):
    """d: modello, titolo, destinatario, categoria, sottotitolo, riferimento, testo | file(base64)+nomeFile,
    sommario (bool), paginaPerCapitolo (bool)."""
    doc = _apri_dotx(d.get('modello') or '')
    if d.get('file'):
        dati = base64.b64decode(d['file'].split(',', 1)[-1])
        nome = (d.get('nomeFile') or '').lower()
        if nome.endswith('.docx'):
            blocchi = blocchi_da_docx(dati)
        elif nome.endswith('.pdf'):
            blocchi = blocchi_da_pdf(dati)
        else:
            blocchi = blocchi_da_testo(dati.decode('utf-8', 'ignore'))
    else:
        blocchi = blocchi_da_testo(d.get('testo', ''))
    if not blocchi:
        return {'errore': 'Il documento base è vuoto.'}
    titolo = (d.get('titolo') or '').strip()
    if not titolo:  # se manca: dal nome del file caricato, poi il primo titolo del testo
        titolo = titolo_da_file(d.get('nomeFile')) or next((v for t, v in blocchi if t == 'h1'), 'Documento')
    cp = doc.core_properties
    cp.title = titolo
    cp.subject = d.get('destinatario') or cp.subject or ''
    cp.category = d.get('categoria') or cp.category or ''
    cp.comments = d.get('sottotitolo') or ''
    cp.keywords = d.get('riferimento') or ''
    cp.author = 'Vincenzo Arch. Vignola'
    cp.created = cp.modified = datetime.datetime.now()
    compila(doc, blocchi, sommario=d.get('sommario', True) is not False,
            capitolo_su_pagina_nuova=d.get('paginaPerCapitolo', True) is not False)
    cartella, nome = nome_uscita(titolo, d.get('destinatario') or '')
    os.makedirs(cartella, exist_ok=True)
    f = os.path.join(cartella, nome)
    doc.save(f)
    conta = {}
    for t, _ in blocchi:
        conta[t] = conta.get(t, 0) + 1
    rel = os.path.relpath(f, USCITA)
    return {'ok': True, 'nome': nome, 'percorso': rel, 'origine': d.get('nomeFile') or '', 'titolo': titolo,
            'url': '/api/documenti-word/scarica?nome=' + urllib.parse.quote(rel), 'blocchi': conta}


def creati():
    """Tutti i documenti creati, anche nelle sottocartelle anno/mese, dal più recente."""
    out = []
    for radice, _, files in os.walk(USCITA):
        for n in files:
            if n.endswith('.docx') and not n.startswith('~$'):
                f = os.path.join(radice, n)
                out.append((os.path.getmtime(f), os.path.relpath(f, USCITA), n))
    out.sort(reverse=True)
    return {'cartella': USCITA, 'documenti': [{'nome': n, 'percorso': rel, 'url': '/api/documenti-word/scarica?nome=' + urllib.parse.quote(rel),
                                              'data': datetime.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M')} for t, rel, n in out[:40]]}


def file_creato(rel):
    f = os.path.normpath(os.path.join(USCITA, rel or ''))
    return f if rel and f.startswith(USCITA + os.sep) and os.path.isfile(f) else None
