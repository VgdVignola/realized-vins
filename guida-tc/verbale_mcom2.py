"""Verbale di sopralluogo M-COM-2 (Rev.08 del 22/01/2016) in Word.

- CAMPI: i campi del modulo cartaceo (modelli-sopralluogo/M-COM-2_Rev08_modello.pdf);
- prompt_compila / leggi_compila: l'LLM legge note, note vocali, aree e risposte alle
  domande e propone i valori dei campi; li conferma Vincenzo nella scheda;
- genera: il .docx impaginato come il modulo, con aree, note e foto numerate.
Parte pura: riceve dati e percorsi, non legge la configurazione del server.
"""
import json, os, re

MODELLO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modelli-sopralluogo')
LOGO = os.path.join(MODELLO_DIR, 'logo-realized-service.png')

# chiave -> (etichetta, tipo, opzioni) ; tipo: testo | una | piu
CAMPI = {
    'committente': ('Committente', 'testo', None),
    'numeroPratica': ('Numero Pratica', 'testo', None),
    'indirizzo': ('Indirizzo cantiere', 'testo', None),
    'referenti': ('Referenti (contatti)', 'testo', None),
    'dataVisita': ('Data visita', 'testo', None),
    'effettuataDa': ('Effettuata da: T.C.', 'testo', None),
    'unita': ('N° Unità (appartamenti)', 'testo', None),
    'accessoTetto': ('Accesso al tetto', 'piu', [('condominiale', 'Condominiale'), ('privato', 'Privato (nome)'),
                                                  ('ascensore', 'Presente ascensore'), ('mezzi', 'Accesso con mezzi al cantiere')]),
    'accessoPrivatoNome': ('Accesso privato: nome', 'testo', None),
    'tipoTetto': ('Tipo di tetto', 'piu', [('piano', 'Piano'), ('falde', 'A falde')]),
    'areeCantiere': ('Aree di cantiere', 'piu', [('pubblica', 'Area pubblica'), ('privata', 'Privata'), ('condominiale', 'Condominiale')]),
    'esigenza': ('Esigenza d’intervento', 'una', [('urgenza', 'Urgenza'), ('ordinaria', 'Programmato (manutenzione ordinaria)'),
                                                 ('straordinaria', 'Programmato (manutenzione straordinaria)')]),
    'subappalto': ('Sub-appalto', 'una', [('si', 'Sì'), ('no', 'No')]),
    'occupazioneSuolo': ('Occupazione suolo', 'una', [('si', 'Sì'), ('no', 'No'), ('parziale', 'Parziale')]),
    'occupazioneNote': ('Occupazione suolo: note', 'testo', None),
    'interferenze': ('Interferenze con altre imprese', 'una', [('si', 'Sì'), ('no', 'No')]),
    'ponteggi': ('Utilizzo di ponteggi o piattaforme', 'una', [('impossibile', 'Impossibile'), ('difficolta', 'Con difficoltà'), ('possibile', 'Possibile')]),
    'ponteggiNote': ('Ponteggi o piattaforme: note', 'testo', None),
    'ancoraggi': ('Ancoraggi', 'piu', [('volumi', 'Volumi tecnici'), ('sottotetto', 'Struttura sottotetto'), ('lineavita', 'Presente linea vita')]),
    'ancoraggiAltro': ('Ancoraggi: altro', 'testo', None),
    'descrizione': ('Descrizione dell’intervento', 'testo', None),
}


def pulisci(valori):
    """tiene solo chiavi e opzioni previste"""
    out = {}
    for k, v in (valori or {}).items():
        if k not in CAMPI:
            continue
        _, tipo, opz = CAMPI[k]
        chiavi = [o[0] for o in opz or []]
        if tipo == 'testo':
            out[k] = str(v or '').strip()[:6000]
        elif tipo == 'una':
            out[k] = v if v in chiavi else ''
        else:
            out[k] = [x for x in (v if isinstance(v, list) else [v]) if x in chiavi]
    return out


# ------------------------------------------------------------------ LLM
def prompt_compila(materiale, attuali):
    righe = []
    for k, (et, tipo, opz) in CAMPI.items():
        if tipo == 'testo':
            righe.append('"%s": testo  // %s' % (k, et))
        else:
            righe.append('"%s": %s tra %s  // %s' % (k, 'UNA stringa' if tipo == 'una' else 'LISTA di stringhe',
                                                      ', '.join('"%s" (%s)' % o for o in opz), et))
    return ("Compili il verbale di sopralluogo M-COM-2 di un'impresa di lavori edili su corda "
            "(facciate, cornicioni, coperture, impermeabilizzazioni, pulizie, dissuasori).\n"
            "Hai il materiale raccolto dal tecnico durante e dopo il sopralluogo (note scritte, trascrizioni "
            "di note vocali, schede delle aree, risposte a domande). Restituisci SOLO un oggetto JSON con i campi "
            "che il materiale permette di compilare:\n" + '\n'.join(righe) + "\n\n"
            "Regole:\n"
            "- usa solo quello che c'e' nel materiale: se un campo non e' deducibile con certezza NON metterlo;\n"
            "- non indicare mai che l'occupazione di suolo pubblico non serve se non e' detto esplicitamente;\n"
            "- «descrizione»: testo tecnico ordinato per aree di intervento (cosa, dove, quanto, stato, criticita'), "
            "in italiano, frasi complete, senza prezzi e senza inventare misure;\n"
            "- aggiungi anche \"_motivi\": {campo: breve citazione del materiale da cui l'hai ricavato};\n"
            "- niente markdown, niente testo fuori dal JSON.\n\n"
            "VALORI GIA' INSERITI (non contraddirli senza motivo):\n%s\n\nMATERIALE:\n%s"
            % (json.dumps(attuali or {}, ensure_ascii=False), materiale))


def leggi_compila(risposta):
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', (risposta or '').strip())
    a, b = t.find('{'), t.rfind('}')
    if a < 0 or b <= a:
        raise ValueError('Il modello non ha restituito JSON')
    d = json.loads(t[a:b + 1])
    motivi = d.get('_motivi') if isinstance(d.get('_motivi'), dict) else {}
    valori = pulisci(d)
    valori = {k: v for k, v in valori.items() if v not in ('', [], None)}
    return valori, {k: str(v)[:300] for k, v in motivi.items() if k in valori}


# ------------------------------------------------- redazione tecnica (v3.26.0, 16/10/2026)
# L'LLM riscrive in forma tecnica ma semplice gli appunti del TC: descrizione didascalica
# (richiesta del cliente · cosa si propone · casi particolari), aree con note e quantita',
# note del sopralluogo ed esito. Nel verbale finisce una sezione FONTI che dice da dove viene
# ogni testo e che e' stato ottimizzato dall'LLM (modello e data), con gli appunti originali.
def prompt_redazione(materiale, aree):
    elenco = '\n'.join('- id "%s": %s' % (a.get('id'), a.get('nome')) for a in aree)
    return ("Sei il redattore tecnico di un'impresa di lavori edili su corda (Realized S.r.l.). Devi redigere i testi del "
            "verbale di sopralluogo M-COM-2 partendo dagli APPUNTI del tecnico commerciale qui sotto (note scritte di getto, "
            "note vocali, schede delle aree, risposte a domande).\n"
            "Scrivi in italiano corretto, tecnico ma comprensibile a chiunque (cliente, amministratore, condomini): frasi brevi, "
            "termini tecnici spiegati tra parentesi la prima volta, nessun gergo interno, nessun prezzo.\n"
            "Regole ferme: usa SOLO i fatti degli appunti; non inventare misure, quantita', materiali o cause; se una quantita' "
            "non c'e' scrivi \"da rilevare\"; correggi refusi e ripetizioni; tieni nomi e numeri di telefono solo se servono "
            "come referenti; le avvertenze (es. garanzia, sicurezza, verifiche a carico della proprieta') vanno riportate fedelmente.\n\n"
            "AREE DEL SOPRALLUOGO (usa questi id):\n" + elenco + "\n\n"
            "Restituisci SOLO questo JSON:\n"
            "{\"descrizione\": {\"richiesta\": \"cosa ha chiesto il cliente e perche'\", "
            "\"proposta\": \"cosa si propone di fare, in ordine logico (dal minimo indispensabile all'intervento completo)\", "
            "\"particolari\": [\"casi particolari e questioni procedurali: garanzia, verifiche, competenze condominio/privato, "
            "autorizzazioni, sicurezza, cosa resta escluso\"]},\n"
            " \"aree\": [{\"id\": \"id area\", \"stato\": \"1-5 o vuoto\", \"misure\": \"quantita' e misure (es. 9 m, 100 mq) o da rilevare\", "
            "\"criticita\": \"breve\", \"note\": \"cosa si fa in quest'area\"}],\n"
            " \"interventi\": [{\"voce\": \"lavorazione\", \"quantita\": \"es. 9 m · da rilevare\", \"area\": \"id area\"}],\n"
            " \"note\": \"note del sopralluogo riscritte: cosa si e' visto, dove, perche' conta\",\n"
            " \"esito\": \"esito e prossimi passi, con chi e cosa\",\n"
            " \"fonti\": [{\"testo\": \"parte del verbale\", \"da\": \"da quale appunto viene (citazione breve)\"}],\n"
            " \"dubbi\": [\"cosa manca o va verificato dal tecnico\"]}\n"
            "Includi in «aree» solo le aree di cui gli appunti parlano. Niente markdown, niente testo fuori dal JSON.\n\n"
            "APPUNTI:\n%s" % materiale)


def leggi_redazione(risposta):
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', (risposta or '').strip())
    a, b = t.find('{'), t.rfind('}')
    if a < 0 or b <= a:
        raise ValueError('Il modello non ha restituito JSON')
    d = json.loads(t[a:b + 1])
    de = d.get('descrizione') if isinstance(d.get('descrizione'), dict) else {'proposta': str(d.get('descrizione') or '')}
    return {'descrizione': {'richiesta': str(de.get('richiesta') or ''), 'proposta': str(de.get('proposta') or ''),
                            'particolari': [str(x) for x in (de.get('particolari') or []) if x]},
            'aree': [x for x in (d.get('aree') or []) if isinstance(x, dict) and x.get('id')],
            'interventi': [x for x in (d.get('interventi') or []) if isinstance(x, dict) and x.get('voce')],
            'note': str(d.get('note') or ''), 'esito': str(d.get('esito') or ''),
            'fonti': [x for x in (d.get('fonti') or []) if isinstance(x, dict)],
            'dubbi': [str(x) for x in (d.get('dubbi') or []) if x]}


def testo_descrizione(r):
    """la descrizione didascalica in testo (per il campo M-COM-2 e per il Word)"""
    de = (r or {}).get('descrizione') or {}
    p = []
    if de.get('richiesta'): p.append('1. QUANTO RICHIESTO DAL CLIENTE\n' + de['richiesta'])
    if de.get('proposta'): p.append('2. COSA SI PROPONE\n' + de['proposta'])
    if de.get('particolari'): p.append('3. CASI PARTICOLARI E PASSAGGI PROCEDURALI\n' + '\n'.join('• ' + x for x in de['particolari']))
    iv = (r or {}).get('interventi') or []
    if iv: p.append('INTERVENTI E QUANTITÀ\n' + '\n'.join('• %s — %s' % (x.get('voce'), x.get('quantita') or 'da rilevare') for x in iv))
    return '\n\n'.join(p)


# ------------------------------------------------------------------ campi marcati (v3.51.0)
# Ogni testo generato sta in un «controllo contenuto» di Word con un'etichetta (w:tag) invisibile:
# mcom2.<campo> · area.<id>.<campo> · note.<campo>. Così le correzioni fatte a mano nel Word si rileggono esattamente.
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def _sdt(tag):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    sdt = OxmlElement('w:sdt'); pr = OxmlElement('w:sdtPr')
    for nome in ('w:alias', 'w:tag'):
        e = OxmlElement(nome); e.set(qn('w:val'), tag[:64]); pr.append(e)
    sdt.append(pr); cont = OxmlElement('w:sdtContent'); sdt.append(cont)
    return sdt, cont


def marca_run(run, tag):
    """avvolge un run in un controllo contenuto in linea (campi di una riga)"""
    sdt, cont = _sdt(tag)
    r = run._r; r.addprevious(sdt); cont.append(r)


def marca_paragrafi(paragrafi, tag):
    """avvolge uno o più paragrafi in un controllo contenuto di blocco (testi lunghi, anche su più paragrafi)"""
    sdt, cont = _sdt(tag)
    els = [getattr(p, '_p', p) for p in paragrafi]   # Paragraph di python-docx o elemento w:p
    els[0].addprevious(sdt)
    for p in els:
        cont.append(p)
    if sdt.getparent().tag.endswith('}tc') and sdt.getnext() is None:   # in Word una cella deve finire con un paragrafo
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        p = OxmlElement('w:p'); pPr = OxmlElement('w:pPr'); sp = OxmlElement('w:spacing')
        sp.set(qn('w:before'), '0'); sp.set(qn('w:after'), '0'); sp.set(qn('w:line'), '40'); sp.set(qn('w:lineRule'), 'exact')
        pPr.append(sp); p.append(pPr); sdt.addnext(p)


def _testo_xml(el):
    out = []
    for n in el.iter():
        t = n.tag.split('}')[-1]
        if t == 't': out.append(n.text or '')
        elif t in ('br', 'cr'): out.append('\n')
        elif t == 'tab': out.append('\t')
        elif t == 'p' and out: out.append('\n')
    return ''.join(out).strip('\n')


def leggi_campi(percorso):
    """{etichetta: testo} di tutti i campi marcati del Word (anche corretti a mano)"""
    from docx import Document
    doc = Document(percorso)
    campi = {}
    for sdt in doc.element.body.iter('{%s}sdt' % W_NS):
        tg = sdt.find('{%s}sdtPr/{%s}tag' % (W_NS, W_NS))
        cont = sdt.find('{%s}sdtContent' % W_NS)
        if tg is not None and cont is not None:
            campi[tg.get('{%s}val' % W_NS)] = _testo_xml(cont).replace('\r', '')
    return campi


def leggi_struttura(percorso, aree_ids):
    """verbali creati prima dei campi marcati: i testi si ritrovano al loro posto nell'impaginazione nota
    (tabella dati generali, tabella logistica, descrizione, tabella aree, note del sopralluogo)"""
    from docx import Document
    doc = Document(percorso)
    out, T = {}, doc.tables
    etich = {'Committente': 'committente', 'Numero Pratica': 'numeroPratica', 'Indirizzo cantiere': 'indirizzo', 'Referenti (contatti)': 'referenti',
             'Data visita': 'dataVisita', 'Effettuata da: T.C.': 'effettuataDa', 'N° Unità (appartamenti)': 'unita'}
    if T:
        visti = set()
        for row in T[0].rows:
            for c in row.cells:
                if id(c._tc) in visti: continue
                visti.add(id(c._tc))
                for riga in c.text.split('\n'):
                    for et, k in etich.items():
                        if riga.startswith(et + ':'):
                            out['mcom2.' + k] = riga[len(et) + 1:].strip()
    for t in T:
        if t.rows and t.rows[0].cells[0].text.strip().upper().startswith('DESCRIZIONE DELL'):
            out['mcom2.descrizione'] = t.rows[1].cells[0].text.strip('\n')
        if t.rows and [c.text.strip() for c in t.rows[0].cells][:2] == ['Area', 'Stato 1–5']:
            for i, row in enumerate(t.rows[1:]):
                if i < len(aree_ids) and aree_ids[i]:
                    for j, k in enumerate(('nome', 'stato', 'misure', 'criticita', 'note')):
                        out['area.%s.%s' % (aree_ids[i], k)] = row.cells[j].text.strip()
    for p in doc.paragraphs:
        for et, k in (('Referente in loco: ', 'referente'), ('Note: ', 'note'), ('Esito e prossimi passi: ', 'esito')):
            if p.text.startswith(et):
                out.setdefault('note.' + k, p.text[len(et):].strip())
    return out


# ------------------------------------------------------------------ Word
def _leggera(percorso, lato=1400):
    """copia in memoria della foto per il Word: 1400 px bastano a 8,4 cm (circa 420 dpi)
    e il documento resta leggero da mandare per mail; il file in Foto/ non si tocca"""
    import io
    from PIL import Image, ImageOps
    with Image.open(percorso) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((lato, lato))
        buf = io.BytesIO()
        im.convert('RGB').save(buf, 'JPEG', quality=82, optimize=True)
    buf.seek(0)
    return buf


def genera(percorso, v, aree, note, foto, autore='Vincenzo Arch. Vignola', redazione=None, originali=None, scarno=True):
    """v: valori M-COM-2; aree: [{nome, stato, misure, criticita, note}];
    note: {'referente','note','esito'}; foto: [{percorso, numero, area, voce, didascalia}]
    scarno (v3.84.0, decisione 28/10/2026): il verbale UFFICIALE da caricare su Albert riporta solo le informazioni
    sull'allestimento del cantiere con le caselle barrate (come i verbali delle pratiche archiviate); descrizione, aree,
    note, misure e foto vanno nell'M-COM-2,5, che sviluppa per esteso la base del preventivo."""
    if scarno:
        v = {k: v.get(k) for k in v if k in ('dataVisita', 'effettuataDa') or CAMPI.get(k, ('', ''))[1] in ('una', 'piu')
             or k in ('accessoPrivatoNome', 'occupazioneNote', 'ponteggiNote', 'ancoraggiAltro',
                      'committente', 'numeroPratica', 'indirizzo', 'referenti', 'unita')}   # v3.88.1: dati del committente sempre (28/10)
        aree, note, foto, redazione = [], {}, [], None
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    MONO = 'Courier New'
    doc = Document()
    sez = doc.sections[0]
    sez.page_height, sez.page_width = Cm(29.7), Cm(21.0)
    sez.left_margin = sez.right_margin = Cm(1.6)
    sez.top_margin, sez.bottom_margin, sez.header_distance = Cm(1.2), Cm(1.4), Cm(0.6)
    st = doc.styles['Normal']
    st.font.name, st.font.size = 'Calibri', Pt(10)
    st.paragraph_format.space_after = Pt(0)

    def bordi(tab, colore='000000', spessore=6, tratteggio_interno=True):
        tbl = tab._tbl
        pr = tbl.tblPr
        b = OxmlElement('w:tblBorders')
        for lato in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            e = OxmlElement('w:' + lato)
            interno = lato.startswith('inside')
            e.set(qn('w:val'), 'dashed' if interno and tratteggio_interno else 'single')
            e.set(qn('w:sz'), str(4 if interno else spessore)); e.set(qn('w:color'), colore)
            b.append(e)
        pr.append(b)

    def cella(c, testo, grassetto=False, corsivo=False, mono=False, dim=9.5, allinea=None):
        p = c.paragraphs[0]
        p.text = ''
        r = p.add_run(testo)
        r.bold, r.italic, r.font.size = grassetto, corsivo, Pt(dim)
        if mono:
            r.font.name = MONO
        if allinea:
            p.alignment = allinea
        return p

    def larghezze(tab, cm):
        # larghezze fisse, come il modulo: senza, Word adatta le colonne al testo
        tab.autofit = False
        pr = tab._tbl.tblPr
        w = OxmlElement('w:tblW'); w.set(qn('w:w'), str(int(sum(cm) * 567))); w.set(qn('w:type'), 'dxa'); pr.append(w)
        griglia = tab._tbl.tblGrid
        for i, col in enumerate(griglia.findall(qn('w:gridCol'))):
            if i < len(cm):
                col.set(qn('w:w'), str(int(cm[i] * 567)))
        for riga in tab.rows:
            for i, w in enumerate(cm):
                if i < len(riga.cells):
                    riga.cells[i].width = Cm(w)

    # testata come il modulo: logo | titolo | codice e revisione
    h = sez.header
    th = h.add_table(1, 3, Cm(17.8))
    bordi(th, tratteggio_interno=False)
    larghezze(th, [5.2, 8.6, 4.0])
    th.rows[0].cells[0].paragraphs[0].add_run().add_picture(LOGO, width=Cm(4.8))
    p = cella(th.rows[0].cells[1], 'VERBALE DI SOPRALLUOGO CANTIERE\nE COMPOSIZIONE OFFERTA', True, dim=11,
              allinea=WD_ALIGN_PARAGRAPH.CENTER)
    cella(th.rows[0].cells[2], 'M-COM-2\nRev.08\nDel 22/01/2016', True, dim=8, allinea=WD_ALIGN_PARAGRAPH.CENTER)
    h.paragraphs[0].text = ''
    # piede: pagina e firma dell'autore
    f = sez.footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = f.add_run('Scheda VgdV per Realized · %s    ' % autore); r.font.size = Pt(7.5); r.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    for tipo, testo in (('begin', None), (None, 'PAGE'), ('end', None)):
        r = f.add_run()
        if tipo:
            e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), tipo); r._r.append(e)
        else:
            e = OxmlElement('w:instrText'); e.set(qn('xml:space'), 'preserve'); e.text = testo; r._r.append(e)
    r = f.add_run(' | Pag.'); r.font.size = Pt(9)

    # ---- scrittura a pezzi: testo del modello (nero, Courier corsivo come il modulo),
    # valori inseriti (blu, Calibri, piu' leggibili) e caselle di controllo di Word
    BLU = RGBColor(0x1F, 0x4E, 0xB4)

    def casella(p, spuntata):
        """casella vera di Word (content control): un clic mette o toglie la X"""
        sdt = OxmlElement('w:sdt')
        pr = OxmlElement('w:sdtPr')
        cb = OxmlElement('w14:checkbox')
        for tag, val in (('w14:checked', '1' if spuntata else '0'),):
            e = OxmlElement(tag); e.set(qn('w14:val'), val); cb.append(e)
        for tag, cod in (('w14:checkedState', '2612'), ('w14:uncheckedState', '2610')):
            e = OxmlElement(tag); e.set(qn('w14:val'), cod); e.set(qn('w14:font'), 'MS Gothic'); cb.append(e)
        pr.append(cb)
        sdt.append(pr)
        cont = OxmlElement('w:sdtContent')
        r = OxmlElement('w:r')
        rpr = OxmlElement('w:rPr')
        fonti = OxmlElement('w:rFonts')
        for a in ('w:ascii', 'w:eastAsia', 'w:hAnsi', 'w:cs'):
            fonti.set(qn(a), 'MS Gothic')
        rpr.append(fonti)
        col = OxmlElement('w:color'); col.set(qn('w:val'), '1F4EB4'); rpr.append(col)
        sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '22'); rpr.append(sz)
        r.append(rpr)
        t = OxmlElement('w:t'); t.text = '\u2612' if spuntata else '\u2610'; r.append(t)
        cont.append(r)
        sdt.append(cont)
        p._p.append(sdt)

    def scrivi(c, pezzi):
        p = c.paragraphs[0]
        p.text = ''
        for pezzo in pezzi:
            tipo, testo = pezzo[0], pezzo[1]
            if tipo == 'x':
                casella(p, testo)
                continue
            r = p.add_run(testo)
            if tipo == 'v':
                r.font.name, r.font.size, r.font.color.rgb = 'Calibri', Pt(10.5), BLU
                if len(pezzo) > 2 and pezzo[2]:
                    marca_run(r, pezzo[2])
            else:
                r.font.name, r.font.size, r.italic = MONO, Pt(9), True
                if tipo == 'mb':
                    r.bold, r.italic, r.font.size = True, False, Pt(8.5)
        return p

    # dati generali
    doc.add_paragraph()
    t = doc.add_table(4, 2)
    bordi(t)
    larghezze(t, [9.8, 8.0])
    # scarno: i campi vuoti NON si marcano, così la rilettura del Word non cancella i dati del sopralluogo
    campo = lambda et, k: [('m', et + ': '), ('v', v.get(k) or '', None if scarno and not v.get(k) else 'mcom2.' + k)]
    scrivi(t.rows[0].cells[0], campo('Committente', 'committente'))
    scrivi(t.rows[0].cells[1], campo('Numero Pratica', 'numeroPratica'))
    a = t.rows[1].cells[0].merge(t.rows[1].cells[1])
    scrivi(a, campo('Indirizzo cantiere', 'indirizzo') + [('m', '\n')] + campo('Referenti (contatti)', 'referenti'))
    scrivi(t.rows[2].cells[0], campo('Data visita', 'dataVisita'))
    scrivi(t.rows[2].cells[1], campo('Effettuata da: T.C.', 'effettuataDa'))
    u = t.rows[3].cells[0].merge(t.rows[3].cells[1])
    scrivi(u, campo('N° Unità (appartamenti)', 'unita'))

    # logistica di cantiere: caselle cliccabili in Word
    def caselle(k):
        _, tipo, opz = CAMPI[k]
        scelti = v.get(k) or ([] if tipo == 'piu' else '')
        scelti = scelti if isinstance(scelti, list) else [scelti]
        out = []
        for n, o in enumerate(opz):
            out += [('m', '   ' if n else ''), ('x', o[0] in scelti), ('m', ' ' + o[1])]
        return out

    doc.add_paragraph()
    righe = [
        ('LOGISTICA DI CANTIERE', None),
        ('ACCESSO AL TETTO', caselle('accessoTetto') + ([('m', '\nPrivato: '), ('v', v['accessoPrivatoNome'], 'mcom2.accessoPrivatoNome')] if v.get('accessoPrivatoNome') else [])),
        ('TIPO DI TETTO', caselle('tipoTetto')),
        ('AREE DI CANTIERE', caselle('areeCantiere')),
        ('ESIGENZA D’INTERVENTO', caselle('esigenza')),
        ('SUB-APPALTO', caselle('subappalto')),
        ('OCCUPAZIONE SUOLO', caselle('occupazioneSuolo') + [('m', '\nNOTE: '), ('v', v.get('occupazioneNote') or '', 'mcom2.occupazioneNote')]),
        ('INTERFERENZE CON ALTRE IMPRESE', caselle('interferenze')),
        ('UTILIZZO DI PONTEGGI O PIATTAFORME', caselle('ponteggi') + [('m', '\nNOTE: '), ('v', v.get('ponteggiNote') or '', 'mcom2.ponteggiNote')]),
        ('ANCORAGGI', caselle('ancoraggi') + [('m', '\nALTRO: '), ('v', v.get('ancoraggiAltro') or '', 'mcom2.ancoraggiAltro')]),
    ]
    t = doc.add_table(len(righe), 2)
    bordi(t)
    larghezze(t, [4.6, 13.2])
    for i, (et, pezzi) in enumerate(righe):
        if pezzi is None:
            c = t.rows[i].cells[0].merge(t.rows[i].cells[1])
            cella(c, et, True, mono=True, dim=12)
        else:
            cella(t.rows[i].cells[0], et, True, mono=True, dim=8.5)
            scrivi(t.rows[i].cells[1], pezzi)

    doc.add_paragraph()
    t = doc.add_table(2, 1)
    bordi(t)
    larghezze(t, [17.8])
    cella(t.rows[0].cells[0], 'DESCRIZIONE DELL’INTERVENTO', True, mono=True, dim=12)
    pd = scrivi(t.rows[1].cells[0], [('v', v.get('descrizione') or '\n\n\n')])
    if not scarno:
        marca_paragrafi([pd], 'mcom2.descrizione')

    # aree di intervento e note (pagina successiva) — non nel verbale scarno
    if not scarno:
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        tit = doc.add_paragraph(); r = tit.add_run('AREE DI INTERVENTO'); r.bold, r.font.name, r.font.size = True, MONO, Pt(12)
        t = doc.add_table(1 + max(1, len(aree)), 5)
        bordi(t)
        larghezze(t, [3.8, 1.4, 3.4, 4.2, 5.0])
        for j, et in enumerate(('Area', 'Stato 1–5', 'Misure', 'Criticità', 'Note')):
            cella(t.rows[0].cells[j], et, True, mono=True, dim=8.5)
        for i, a in enumerate(aree, 1):
            for j, k in enumerate(('nome', 'stato', 'misure', 'criticita', 'note')):
                pa = scrivi(t.rows[i].cells[j], [('v', str(a.get(k) or ''))])
                if a.get('id'):
                    marca_paragrafi([pa], 'area.%s.%s' % (a['id'], k))
        if any((note or {}).values()):
            doc.add_paragraph()
            tit = doc.add_paragraph(); r = tit.add_run('NOTE DEL SOPRALLUOGO'); r.bold, r.font.name, r.font.size = True, MONO, Pt(12)
            for et, k in (('Referente in loco', 'referente'), ('Note', 'note'), ('Esito e prossimi passi', 'esito')):
                if note.get(k):
                    p = doc.add_paragraph(); r = p.add_run(et + ': '); r.bold = True
                    r = p.add_run(note[k]); r.font.name, r.font.size, r.font.color.rgb = 'Calibri', Pt(10.5), BLU
                    p.paragraph_format.space_after = Pt(4)
                    marca_run(r, 'note.' + k)

    # v3.26.0 — fonti della redazione: chi ha scritto cosa, da quali appunti, e gli appunti originali
    if redazione:
        doc.add_paragraph()
        tit = doc.add_paragraph(); r = tit.add_run('FONTI E REDAZIONE DEI TESTI'); r.bold, r.font.name, r.font.size = True, MONO, Pt(12)
        p = doc.add_paragraph(); r = p.add_run(
            'Descrizione dell’intervento, aree di intervento, note ed esito sono stati redatti a partire dagli appunti del tecnico '
            '(note scritte, note vocali, schede delle aree e foto del sopralluogo) e ottimizzati con un modello linguistico (LLM%s) il %s, '
            'da rivedere e confermare a cura del tecnico commerciale %s prima dell’approvazione del verbale. I fatti, le misure e le avvertenze sono quelli degli appunti; dove manca una misura è indicato «da rilevare».'
            % ((' · ' + redazione.get('modello')) if redazione.get('modello') else '', redazione.get('il', ''), autore))
        r.font.size = Pt(9)
        for x in redazione.get('fonti') or []:
            p = doc.add_paragraph(style=None); r = p.add_run('• %s ← ' % (x.get('testo') or '')); r.font.size = Pt(8.5); r.bold = True
            r = p.add_run(x.get('da') or ''); r.font.size = Pt(8.5); r.italic = True
            p.paragraph_format.space_after = Pt(1)
        if redazione.get('dubbi'):
            p = doc.add_paragraph(); r = p.add_run('Da verificare: ' + '; '.join(redazione['dubbi'])); r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)
        o = originali or {}
        if any(o.values()):
            p = doc.add_paragraph(); r = p.add_run('Appunti originali del tecnico'); r.bold = True; r.font.size = Pt(9)
            for et, k in (('Note', 'note'), ('Esito', 'esito')):
                if o.get(k):
                    p = doc.add_paragraph(); r = p.add_run(et + ': ' + o[k]); r.font.size = Pt(8); r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    # documentazione fotografica, due per riga
    if foto:
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        tit = doc.add_paragraph(); r = tit.add_run('DOCUMENTAZIONE FOTOGRAFICA (%d foto)' % len(foto))
        r.bold, r.font.name, r.font.size = True, MONO, Pt(12)
        try:                                                 # v3.53.0: legenda delle aree all'inizio delle foto
            import legenda_aree
            leg = legenda_aree.inserisci(tit._p)
            if leg:
                leg[-1].addnext(doc.add_paragraph()._p)
        except Exception as e:
            print('[verbale] legenda non inserita:', e)
        import foto_griglia                                  # v3.89.12: 4 foto per pagina, riquadro fisso

        def did(d, x):
            r = d.add_run('Foto %s — %s' % (x.get('numero', ''), x.get('area', ''))); r.bold, r.font.size = True, Pt(8.5)
            testo = ' · '.join(y for y in (x.get('voce'), x.get('didascalia')) if y)
            if testo:
                r = d.add_run('\n' + testo[:100]); r.font.size = Pt(8)
            r = d.add_run('\n' + os.path.basename(x['percorso'])); r.font.size = Pt(6.5); r.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

        def stile(t):
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            bordi(t, tratteggio_interno=False)
            larghezze(t, [8.9, 8.9])
        sect = doc.element.body.find(qn('w:sectPr'))
        for e in foto_griglia.griglia(doc, foto, did, post=stile, prima_pagina_nuova=True):
            if sect is not None:
                sect.addprevious(e)
            else:
                doc.element.body.append(e)

    # Word vuole le proprieta' della tabella una sola volta e in un ordine preciso
    # (schema OOXML): altrimenti dice che il file e' danneggiato e non lo apre
    ordine = ['tblStyle', 'tblpPr', 'tblOverlap', 'bidiVisual', 'tblStyleRowBandSize', 'tblStyleColBandSize', 'tblW', 'jc',
              'tblCellSpacing', 'tblInd', 'tblBorders', 'shd', 'tblLayout', 'tblCellMar', 'tblLook', 'tblCaption', 'tblDescription']
    parti = [doc.element.body] + [x._element for x in (sez.header, sez.footer)]
    for radice in parti:
        for pr in radice.iter(qn('w:tblPr')):
            figli = {}
            for c in list(pr):
                figli[c.tag.split('}')[1]] = c          # a parita' di nome vince l'ultimo scritto
                pr.remove(c)
            for nome in ordine:
                if nome in figli:
                    pr.append(figli[nome])

    try:                                   # stessa ombreggiatura e contorni sfumati delle offerte
        import offerte
        offerte.effetti_immagini(doc)
    except Exception:
        pass
    cp = doc.core_properties
    cp.author, cp.last_modified_by = autore, autore
    cp.title = 'Verbale di sopralluogo M-COM-2 — %s' % (v.get('indirizzo') or '')
    cp.subject, cp.comments = 'Scheda VgdV per Realized', 'Scheda VgdV per Realized · %s' % autore
    doc.save(percorso)
    return percorso
