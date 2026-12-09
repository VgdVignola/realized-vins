"""v3.65.0 — Dopo il preventivo: contratto, pagamenti, inizio e fine lavori (mansionario cap. 6–8).

Per ogni pratica (sopralluogo) calcola i passaggi da fare in base all'importo deliberato:
  · fino a 20.000 € → conferma d'ordine M-COM-4 completa e firmata;
  · oltre 20.000 € → contratto d'appalto M-COM-5 (non modificabile, firmato e siglato) + conferma d'ordine;
poi consegna all'RA, EDXMCOM6 (comunicazione inizio lavori), fattura d'acconto, verifica dell'incasso
7 giorni prima, SAL, EDXMCOM8 (fine lavori) e saldo. Ogni passaggio si spunta a mano o si riconosce
dai file nella cartella della pratica (codici DEL, CTR, INI, SIC, FIN, FAT).
I moduli M-COM-6 e M-COM-8 riprendono il testo dei moduli aziendali (M-COM-6 Rev.05 del 15/10/2018,
M-COM-8 Rev.07) letti dalla pratica De Ciccio del 2021."""
import datetime
import glob
import os
import re

import condizioni_pagamento as CP

SOGLIA_CONTRATTO = 20000.0

PASSI = [
    # (chiave, titolo, solo_oltre_20k, codice_file, nota dal mansionario)
    ('conferma', 'Conferma d’ordine M-COM-4 compilata e firmata', None, 'DEL',
     'Dati del condominio, CODICE FISCALE, dati amministratore, condizioni di pagamento della tabella, Sì/No detrazione, firma tua e del cliente. Una copia al cliente.'),
    ('contratto', 'Contratto d’appalto M-COM-5 firmato e siglato in ogni pagina', True, 'CTR',
     'Non si modifica (D.lgs. 81/08). Parti in giallo da compilare con l’RA. Richieste del cliente solo in allegato, con lo studio legale.'),
    ('verbale', 'Verbale d’assemblea con l’approvazione dei lavori', None, 'VRB',
     'Da chiedere all’amministratore: allegato della pratica, serve anche per il credito.'),
    ('albert', 'Delibera caricata su Albert, identica al firmato', None, None,
     'Preventivo, conferma d’ordine (e M-COM-5), verbale M-COM-2, foto, descrizione dei lavori. Vietate: delibere non firmate, condizioni cancellate o in bianco, oggetto o protocollo diversi.'),
    ('ra', 'Pratica consegnata all’RA per la programmazione', None, None,
     'Insieme alla pratica consegni «il cliente». Si chiama il cliente con l’RA per fissare la data (entro 7 giorni dalla delibera).'),
    ('rischio', 'Valutazione del rischio (allegato POS), se il cliente la chiede', None, 'SIC',
     'Solo su richiesta del cliente, per i lavori in sospensione.'),
    ('mcom6', 'EDXMCOM6 · comunicazione di inizio lavori firmata dal cliente', None, 'INI',
     'Data di inizio + conferma della copertura finanziaria (art. 1135 c.c.). Da restituire firmata per mail/PEC: rende definitiva la conferma d’ordine.'),
    ('acconto', 'Fattura d’acconto emessa all’inserimento in programmazione', None, 'FAT',
     'Regola 3: parte il giorno dell’inserimento in programmazione, con scadenza prima dell’inizio del cantiere.'),
    ('incasso', 'Acconto incassato (verifica almeno 7 giorni prima dell’inizio)', None, None,
     'Regole 1 e 4: senza acconto il cantiere non parte. Deroghe solo da RA e DT, e le comunichi solo con l’ok dell’RA.'),
    ('sal', 'SAL pagati durante i lavori', True, None,
     'Regola 5: un SAL non saldato ferma le lavorazioni fino al pagamento.'),
    ('mcom8', 'EDXMCOM8 · comunicazione di fine lavori firmata', None, 'FIN',
     'Senza riscontro entro 7 giorni i lavori si considerano regolarmente eseguiti e si emettono le fatture di saldo.'),
    ('saldo', 'Fattura di saldo incassata e telefonata al cliente', None, None,
     '«La vendita si conclude con l’incasso». Dopo il cantiere si chiama sempre il cliente.'),
]


# v3.66.0 — casella di ogni passaggio: (sottocartella, codice, descrizione nel nome, parola che deve esserci per contare)
CASELLE = {
    'conferma': ('3_Contratto', 'DEL', 'conferma-ordine-firmata', ''),
    'contratto': ('3_Contratto', 'CTR', 'contratto-appalto-MCOM5-firmato', ''),
    'verbale': ('3_Contratto', 'VRB', 'verbale-assemblea', ''),
    'rischio': ('4_Cantiere', 'SIC', 'valutazione-rischio', ''),
    'mcom6': ('3_Contratto', 'INI', 'MCOM6-FIRMATO-dal-cliente', 'FIRMAT'),
    'acconto': ('6_Fatture', 'FAT', 'fattura-acconto', 'ACCONTO'),
    'incasso': ('6_Fatture', 'PAG', 'contabile-acconto', 'ACCONTO'),
    'sal': ('6_Fatture', 'FAT', 'fattura-SAL', 'SAL'),
    'mcom8': ('4_Cantiere', 'FIN', 'MCOM8-FIRMATO-dal-cliente', 'FIRMAT'),
    'saldo': ('6_Fatture', 'FAT', 'fattura-saldo', 'SALDO'),
}


def _scarta(nome):
    u = nome.upper()
    return nome.startswith(('~$', '.')) or 'BOZZA' in u or 'SUPERATO' in u


def file_passo(cart, k):
    """i file della casella k presenti nella cartella della pratica (senza bozze, superati, file temporanei di Word)"""
    if not cart or k not in CASELLE:
        return []
    sotto, cod, _, parola = CASELLE[k]
    out = []
    for f in glob.glob(os.path.join(cart, '*', '*_%s_*' % cod)):
        n = os.path.basename(f)
        if _scarta(n) or (parola and parola not in n.upper()):
            continue
        out.append(n)
    return sorted(set(out))


def salva_file(cart, k, nome_orig, dati):
    """salva il file caricato nella casella k con il nome ISO AAAA-MM-GG_CODICE_descrizione.ext"""
    if k not in CASELLE:
        raise ValueError('casella sconosciuta')
    sotto, cod, descr, _ = CASELLE[k]
    ext = (os.path.splitext(nome_orig or '')[1] or '.pdf').lower()[:6]
    dest = os.path.join(cart, sotto)
    os.makedirs(dest, exist_ok=True)
    base = '%s_%s_%s' % (datetime.date.today().isoformat(), cod, descr)
    f, i = os.path.join(dest, base + ext), 2
    while os.path.exists(f):
        f, i = os.path.join(dest, '%s_%d%s' % (base, i, ext)), i + 1
    with open(f, 'wb') as h:
        h.write(dati)
    return f


def _num(v):
    try:
        return float(str(v).replace('.', '').replace(',', '.')) if isinstance(v, str) and ',' in str(v) else float(v)
    except Exception:
        return 0.0


def cartella_pratica(sp):
    return os.path.dirname(sp.get('cartella') or '') if sp.get('cartella') else ''


def _file_con(cart, codice):
    if not cart or not codice:
        return []
    return sorted(os.path.basename(f) for f in glob.glob(os.path.join(cart, '*', '*_%s_*' % codice)) + glob.glob(os.path.join(cart, '*', '*_%s.*' % codice)))


def importo_pratica(sp, cliente, offerte):
    """deliberato: dalle delibere del cliente successive al sopralluogo, altrimenti dalle offerte emesse"""
    dl = [d for d in (cliente or {}).get('delibere') or [] if (d.get('data') or '') >= (sp.get('data') or '')]
    if dl:
        return sum(_num(d.get('importo')) for d in dl), 'deliberato', dl
    tot = sum(_num(o.get('totale')) for o in offerte if o.get('totale'))
    return tot, 'preventivato', []


def piano_pagamenti(importo, condizione=''):
    f = CP.fascia(importo) or {}
    opz = [{'codice': k, 'testo': f.get(k)} for k in ('A', 'B', 'C') if f.get(k)]
    cond = condizione or (opz[0]['testo'] if opz else '')
    rate = []
    for pct, quando in CP.rate(cond):
        if pct is None:
            continue
        rate.append({'pct': pct, 'quando': quando, 'importo': round(importo * pct / 100.0, 2)})
    return {'opzioni': opz, 'condizione': cond, 'ammessa': CP.ammessa(cond, importo) if cond else False, 'rate': rate}


def stato(sp, cliente, offerte):
    importo, origine, dl = importo_pratica(sp, cliente, offerte)
    oltre = importo > SOGLIA_CONTRATTO
    cart = cartella_pratica(sp)
    fatti = sp.get('postDelibera') or {}
    passi = []
    for k, tit, solo, cod, nota in PASSI:
        if solo is True and not oltre:
            continue
        files = file_passo(cart, k)
        f = fatti.get(k) or {}
        passi.append({'k': k, 'titolo': tit, 'nota': nota, 'codice': cod or '', 'file': files, 'casella': k in CASELLE,
                      'cartellina': CASELLE.get(k, ('',))[0],
                      'fatto': bool(f.get('fatto')) or bool(files),
                      'il': f.get('il', ''), 'manuale': bool(f.get('fatto'))})
    cond = (dl[0].get('pagamento') if dl else '') or sp.get('pagamento') or ''
    return {'importo': importo, 'origine': origine, 'oltre20k': oltre,
            'documento': 'M-COM-5 contratto d’appalto + conferma d’ordine' if oltre else 'M-COM-4 conferma d’ordine',
            'passi': passi, 'pagamenti': piano_pagamenti(importo, cond), 'delibere': dl,
            'prossimo': next((p['titolo'] for p in passi if not p['fatto']), 'pratica chiusa')}


# ---------------------------------------------------------------- moduli M-COM-6 / M-COM-8
def _data_it(s):
    try:
        return datetime.date.fromisoformat(s[:10]).strftime('%d/%m/%Y')
    except Exception:
        return s or '____________'


def _documento(titolo, codice_rev, righe_ditta, righe_cliente, firma_ditta, chiusura):
    import docx
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    d = docx.Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Cm(2.2)
    st = d.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(11)

    def p(t='', b=False, c=False, sz=None):
        x = d.add_paragraph(); r = x.add_run(t); r.bold = b
        if sz: r.font.size = Pt(sz)
        if c: x.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return x
    p('Realized S.r.l. SPA', b=True)
    p('PROCEDURA DI NORMA ISO 9001')
    for t in righe_ditta[0]:
        p(t)
    p(titolo, b=True, c=True, sz=14)
    p('PARTE RISERVATA ALLA DITTA:', b=True)
    for t in righe_ditta[1]:
        p(t)
    p('Realized S.r.l. SPA'); p(firma_ditta); p('.................................................')
    p('PARTE RISERVATA AL CLIENTE:', b=True)
    for t in righe_cliente:
        p(t)
    p('IL CLIENTE'); p('.................................................')
    p('(per le società: timbro e firma del legale rappresentante)')
    for t in chiusura:
        p(t)
    p(codice_rev, sz=9)
    return d


MODELLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modelli-iso')
REV = {'mcom6': 'M-COM-6 Rev.06 del 15/03/2024', 'mcom8': 'M-COM-8 Rev.08'}


def _run(par, i, testo):
    if i < len(par.runs):
        par.runs[i].text = testo


def genera(sp, cliente, tipo, campi, cartella):
    """v3.65.1 — M-COM-6 (inizio) o M-COM-8 (fine) compilati sui MODELLI AZIENDALI in vigore
    (OneDrive «EA OneDrive»: M-COM-6 Rev.06 del 15/03/2024, M-COM-8 Rev.08), copiati in modelli-iso/.
    Il timbro e la firma di Realized S.r.l. non si inseriscono: li appone l'RA."""
    import docx
    c = cliente or {}
    committente = campi.get('committente') or c.get('nome') or ''
    indirizzo = campi.get('indirizzo') or (sp.get('mcom2') or {}).get('indirizzo') or c.get('indirizzo') or ''
    offerta = campi.get('offerta') or '____________'
    oggi = _data_it(campi.get('data') or datetime.date.today().isoformat())
    vuoto = lambda v: _data_it(v) if v else '____/____/________'
    if tipo == 'mcom6':
        d = docx.Document(os.path.join(MODELLI, 'M-COM-6_Rev06.docx'))
        P = d.paragraphs
        P[4].runs[0].text = 'DATA: ' + oggi
        P[5].runs[0].text = 'COMMITTENTE: ' + committente
        _run(P[6], 1, ' ' + indirizzo)
        _run(P[12], 1, vuoto(campi.get('inizio')) + ' ')
        _run(P[12], 3, ' ' + vuoto(campi.get('conferma')) + ' ')
        _run(P[12], 5, offerta)
        sotto, cod = '3_Contratto', 'INI_MCOM6_comunicazione-inizio-lavori'
    else:
        d = docx.Document(os.path.join(MODELLI, 'M-COM-8_Rev08.docx'))
        P = d.paragraphs
        P[1].runs[0].text = 'DATA: ' + oggi
        P[2].runs[0].text = 'COMMITTENTE: ' + committente
        _run(P[3], 2, indirizzo)
        _run(P[9], 1, vuoto(campi.get('fine')))
        _run(P[9], 2, '  è avvenuta da parte del Resp. Area la consegna delle lavorazioni di ' + (campi.get('lavorazioni') or ''))
        _run(P[10], 1, '  %s   rif' % vuoto(campi.get('conferma')))
        _run(P[10], 4, ' ' + offerta)
        P[17].runs[0].text = 'Con la presente confermiamo di aver preso visione dell’intervento realizzato come da nostra conferma d’ordine relativa all’ Offerta N°  %s\t' % offerta
        if campi.get('note'):
            P[11].add_run('\n' + campi['note'])
        sotto, cod = '4_Cantiere', 'FIN_MCOM8_comunicazione-fine-lavori'
    dest = os.path.join(cartella, sotto)
    os.makedirs(dest, exist_ok=True)
    nome = '%s_%s_%s.docx' % (datetime.date.today().isoformat(), cod, re.sub(r'[^A-Za-z0-9]+', '-', str(offerta)).strip('-')[:60] or 'offerta')
    f = os.path.join(dest, nome)
    d.save(f)
    return f


# ---------------------------------------------------------------- dati per la fatturazione (da girare all'RA)
def dati_fatturazione(sp, cliente, amministratore, offerte, st):
    """proposta precompilata dei dati per la fattura; quello che Vincenzo ha già salvato prevale"""
    c, a = cliente or {}, amministratore or {}
    note = c.get('note') or ''
    m = re.search(r'PEC[^:]*:\s*([^\s(]+)', note)
    rate = st['pagamenti']['rate']
    base = {
        'intestatario': c.get('nome', ''), 'cf': c.get('codiceFiscale') or c.get('cf') or '', 'piva': c.get('piva', ''),
        'indirizzo': c.get('indirizzo', ''), 'pec': c.get('pec', ''), 'sdi': (m.group(1) if m else '') or c.get('sdi', ''),
        'amministratore': a.get('nome', ''), 'ammRecapiti': ' · '.join(x for x in (a.get('telefono'), a.get('email')) if x),
        'cantiere': (sp.get('mcom2') or {}).get('indirizzo') or c.get('indirizzo', ''),
        'protocolli': ' · '.join(o.get('protocollo', '') for o in offerte if o.get('protocollo')) or ' · '.join(str(d.get('prot', '')) for d in st['delibere']),
        'deliberato': st['importo'], 'condizione': st['pagamenti']['condizione'],
        'rata': rate[0]['quando'] if rate else '', 'pct': rate[0]['pct'] if rate else 0, 'imponibile': rate[0]['importo'] if rate else 0,
        'iva': '', 'ritenuta': (c.get('ruolo') == 'condominio'), 'scadenza': '', 'descrizione': '', 'note': '',
    }
    base.update(sp.get('fatturazione') or {})
    return base


def richiesta_fattura(sp, dati, cartella, ra_nome='', tc_nome='Vincenzo Arch. Vignola'):
    """documento «Richiesta di emissione fattura» per l'RA (Word) + testo della mail; salvati in 6_Fatture"""
    import docx
    from docx.shared import Pt
    eu = lambda n: ('%.2f' % float(n or 0)).replace('.', ',') + ' €'
    imp = float(dati.get('imponibile') or 0)
    rit = round(imp * 0.04, 2) if dati.get('ritenuta') else 0
    d = docx.Document()
    st = d.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10.5)
    d.add_heading('Richiesta di emissione fattura · %s' % (dati.get('rata') or ''), 1)
    d.add_paragraph('Per: %s (Responsabile Area) · Da: %s (TC ) · %s' % (ra_nome or 'RA', tc_nome, _data_it(datetime.date.today().isoformat())))
    t = d.add_table(rows=0, cols=2); t.style = 'Table Grid'
    righe = [('Intestatario', dati.get('intestatario')), ('Codice fiscale', dati.get('cf')), ('Partita IVA', dati.get('piva') or '—'),
             ('Indirizzo di fatturazione', dati.get('indirizzo')), ('PEC', dati.get('pec') or 'da chiedere'), ('Codice SDI', dati.get('sdi') or '0000000'),
             ('Amministratore', '%s %s' % (dati.get('amministratore') or '', ('· ' + dati['ammRecapiti']) if dati.get('ammRecapiti') else '')),
             ('Cantiere', dati.get('cantiere')), ('Offerte / protocolli Albert', dati.get('protocolli')),
             ('Importo deliberato', eu(dati.get('deliberato')) + ' + IVA'), ('Condizione di pagamento', dati.get('condizione')),
             ('Rata da fatturare', '%s%% · %s' % (('%g' % float(dati.get('pct') or 0)), dati.get('rata') or '')),
             ('Imponibile della rata', eu(imp)), ('Aliquota IVA', dati.get('iva') or 'da indicare (RA / amministrazione)'),
             ('Ritenuta d’acconto 4% (condominio sostituto d’imposta)', ('sì · ' + eu(rit)) if dati.get('ritenuta') else 'no'),
             ('Scadenza', _data_it(dati['scadenza']) if dati.get('scadenza') else 'prima dell’inizio lavori (regola 3)'),
             ('Descrizione in fattura', dati.get('descrizione') or ('%s · rif. offerte %s' % (dati.get('rata') or '', dati.get('protocolli') or ''))),
             ('Note', dati.get('note') or '—')]
    for k, v in righe:
        r = t.add_row().cells; r[0].text = k; r[1].text = str(v or ''); r[0].paragraphs[0].runs[0].bold = True
    d.add_paragraph('')
    d.add_paragraph('Promemoria (mansionario): la fattura d’acconto parte il giorno dell’inserimento in programmazione, con scadenza prima '
                    'dell’inizio del cantiere; l’incasso si verifica almeno 7 giorni prima dell’inizio; senza acconto il cantiere non parte.')
    dest = os.path.join(cartella, '6_Fatture'); os.makedirs(dest, exist_ok=True)
    slug = re.sub(r'[^a-z0-9]+', '-', (dati.get('rata') or 'rata').lower()).strip('-')[:30]
    f = os.path.join(dest, '%s_RIC_richiesta-emissione-fattura_%s.docx' % (datetime.date.today().isoformat(), slug))
    d.save(f)
    mail = ('Ciao %s,\n\nti chiedo di emettere la fattura «%s» per %s (%s).\n'
            'Imponibile %s + IVA%s · rif. offerte %s.\nIn allegato i dati completi per la fatturazione.\n\nGrazie,\n%s'
            % ((ra_nome or '').split(' ')[0] or 'RA', dati.get('rata') or '', dati.get('intestatario') or '', dati.get('cantiere') or '',
               eu(imp), (' · ritenuta 4%% %s' % eu(rit)) if rit else '', dati.get('protocolli') or '', tc_nome))
    return f, mail
