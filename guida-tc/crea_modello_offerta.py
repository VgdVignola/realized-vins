"""Crea un modello di offerta (stampo) da un'offerta modificata a mano in Word.

Uso:  python3 crea_modello_offerta.py <offerta modificata.docx> <Nome modello> [--predefinito]

Dall'offerta si tengono impaginazione, caratteri, stili, relazione, blocco del commerciale e
testi legali; i dati dell'offerta diventano segnaposto {{…}} che il compilatore riempie:
  OGGETTO, CLIENTE_TIPO, CLIENTE, INDIRIZZO, REFERENTE, COMM_NOME, COMM_RUOLO, COMM_EMAIL,
  COMM_TEL, PROT, LUOGO, DATA, DEST_NOME, DEST_INDIRIZZO
Le foto del sopralluogo e la frase dello sconto si tolgono: le rimette il compilatore
(le foto al posto del titolo «Documentazione fotografica del sopralluogo»).
I testi legali del file diventano versioni con l'etichetta del modello, usate di base con
quel modello (quelle in vigore per gli altri modelli non cambiano).

Primo modello: «Vins1», dal file «…dissuasori_v03 mod2.docx» di Vincenzo (2026-09-23).
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import copy
import datetime
import json
import os
import re
import sys

import docx
from docx.oxml.ns import qn

import offerte as O

# titoli di capitolo che prendono il formato di «CONDIZIONI GENERALI»
TITOLI_CAPITOLI = {'Relazione', 'RIFERIMENTI NORMATIVI', 'Informativa Cartacea Clienti 3F'}

XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'


def testo(p):
    return ''.join(t.text or '' for t in p.iter(qn('w:t')))


def metti(p, pezzi):
    """pezzi: lista di testi, uno per ogni w:t del paragrafo (quelli in piu' restano vuoti)"""
    ts = list(p.iter(qn('w:t')))
    for i, t in enumerate(ts):
        t.text = pezzi[i] if i < len(pezzi) else ''
        t.set(XML_SPACE, 'preserve')


def sostituisci(p, vecchio, nuovo):
    """sostituisce un testo che puo' essere spezzato su piu' w:t: il risultato va nel primo"""
    ts = list(p.iter(qn('w:t')))
    pieno = ''.join(t.text or '' for t in ts)
    i = pieno.find(vecchio)
    if i < 0:
        return False
    fine = i + len(vecchio)
    pos, primo = 0, True
    for t in ts:
        a, b = pos, pos + len(t.text or '')
        pos = b
        if b <= i or a >= fine:
            continue
        x = t.text or ''
        testa = x[:max(0, i - a)] if a < i else ''
        coda = x[fine - a:] if b > fine else ''
        t.text = testa + (nuovo if primo else '') + coda
        t.set(XML_SPACE, 'preserve')
        primo = False
    return True


# --- pulizia dei dati d'esempio (v1.97.0) --------------------------------------------------
# Nello stampo restano solo righe-tipo con il criterio di compilazione: il compilatore usa la
# prima voce come forma (titolo, fase, importo) e rimpiazza tutto. Gli importi restano 0,00
# perche' il compilatore cerca le cifre per sostituirle.
DA_COMPILARE = '[da compilare: %s]'
RIGHE_SCONTO = ('SCONTO APPLICATO', 'IMPORTO LAVORI SCONTATO', 'lavori scontati', 'IMPORTO COMPLESSIVO SCONTATO')


def _righe(t):
    return [r for r in t if r.tag == qn('w:tr')]


def _prima_cella(tr, testo_nuovo):
    tc = tr.find(qn('w:tc'))
    ps = tc.findall(qn('w:p'))
    for x in ps[1:]:
        tc.remove(x)
    if ps:
        metti(ps[0], [testo_nuovo])


def _zero(e):
    for t in e.iter(qn('w:t')):
        if t.text and re.search(r'\d,\d{2}', t.text):
            t.text = re.sub(r'\d[\d.]*,\d{2}', '0,00', t.text)


def pulisci(doc):
    corpo = doc.element.body
    tab = [e for e in corpo if e.tag == qn('w:tbl')]
    # 1. elenco degli interventi: una riga-tipo
    rr = _righe(tab[0])
    for tr in rr[1:]:
        tab[0].remove(tr)
    _prima_cella(rr[0], 'LAVORAZIONE (titolo del ciclo scelto)')
    # 2. descrizione: dopo la verifica preliminare una sola voce-tipo (titolo, fase, importo)
    desc = next(t for t in tab if 'Oneri di ricerca' in testo(t))     # la legenda puo' stare prima
    rr = _righe(desc)
    k = next(i for i, tr in enumerate(rr) if 'Oneri di ricerca' in testo(tr)) + 1
    resto = rr[k:]
    piene = [tr for tr in resto if testo(tr).strip()]
    tit, fase = piene[0], piene[1]
    imp = next(tr for tr in piene if testo(tr).startswith('IMPORTO A CORPO'))
    dopo_imp = resto[resto.index(imp) + 1] if resto.index(imp) + 1 < len(resto) else None
    tieni = {id(tit), id(fase), id(imp)}
    if dopo_imp is not None and not testo(dopo_imp).strip():
        tieni.add(id(dopo_imp))
    prima = resto[:resto.index(tit)]
    for tr in resto:
        if id(tr) not in tieni and tr not in prima:
            desc.remove(tr)
    _prima_cella(tit, 'LAVORAZIONE (titolo del ciclo scelto)')
    _prima_cella(fase, 'Fase del ciclo (dalla libreria dei cicli; una riga per fase)')
    _prima_cella(imp, 'IMPORTO A CORPO € 0,00+ IVA')
    # 3. totali: via le righe dello sconto (le rimette il compilatore), cifre a 0,00
    par = [e for e in corpo if e.tag == qn('w:p')]
    for p in par:
        t = testo(p)
        if any(t.startswith(x) or x in t[:60] for x in RIGHE_SCONTO) and '€' in t:
            ppr = p.find(qn('w:pPr'))
            sect = ppr.find(qn('w:sectPr')) if ppr is not None else None
            if sect is not None:          # la fine sezione passa al paragrafo prima
                prec = p.getprevious()
                pp = prec.find(qn('w:pPr'))
                if pp is None:
                    pp = prec.makeelement(qn('w:pPr'), {}); prec.insert(0, pp)
                pp.append(sect)
            corpo.remove(p)
        elif t.startswith(('IMPORTO TOTALE OPERE', 'IMPORTO COMPLESSIVO', '3% costi complessivi')):
            _zero(p)
    # 4. condizioni particolari e modalita' di pagamento
    par = [e for e in corpo if e.tag == qn('w:p')]
    for marca, crit in (('Condizione di Pagamento', 'condizioni di pagamento'),
                        ('Data presunta inizio lavori', 'data presunta di inizio'),
                        ('Durata della presente offerta', 'durata dell’offerta')):
        i = next((j for j, p in enumerate(par) if testo(p).strip().startswith(marca)), -1)
        if i >= 0:
            q = next((p for p in par[i + 1:i + 4] if testo(p).strip()), None)
            if q is not None:
                metti(q, [DA_COMPILARE % crit])
    for p in par:
        if testo(p).startswith('Modalità di pagamento'):
            metti(p, ['Modalità di pagamento: ' + DA_COMPILARE % 'condizioni di pagamento'])
    # 5. conferma d'ordine: intestatario e riepilogo
    tab = [e for e in corpo if e.tag == qn('w:tbl')]
    intest = next(t for t in tab if testo(t).startswith('INTESTATARIO'))
    for tr in _righe(intest):
        celle = tr.findall(qn('w:tc'))
        if len(celle) > 1:
            et = testo(celle[0]).strip().rstrip(':') or 'dato'
            ps = celle[1].findall(qn('w:p'))
            for x in ps[1:]:
                celle[1].remove(x)
            if ps:
                metti(ps[0], [DA_COMPILARE % et.lower()])
    riep = next(t for t in tab if testo(t).startswith('TIPOLOGIA INTERVENTO'))
    rr = _righe(riep)
    for tr in rr[5:]:
        if any(x.upper() in testo(tr).upper() for x in RIGHE_SCONTO):
            riep.remove(tr)
    celle = rr[1].findall(qn('w:tc'))
    for c, nuovo in zip(celle[:2], ('LAVORAZIONI (una riga per voce)', '0,00')):
        ps = c.findall(qn('w:p'))
        for x in ps[1:]:
            c.remove(x)
        if ps:
            metti(ps[0], [nuovo])
    for tr in _righe(riep)[2:]:
        _zero(tr)


def crea(sorgente, nome, predefinito=False, versione='1.0.0', pubblicato=None):
    doc = docx.Document(sorgente)
    corpo = list(doc.element.body)
    par = [e for e in corpo if e.tag == qn('w:p') and testo(e).strip()]
    trova = lambda f: next((p for p in par if f(testo(p).strip())), None)

    # oggetto sotto il titolo e nella riga «Oggetto:»
    ti = next(i for i, p in enumerate(par) if testo(p).strip().upper() == 'OFFERTA ECONOMICA')
    metti(par[ti + 1], ['{{OGGETTO}}'])
    ogg = trova(lambda t: t.startswith('Oggetto:'))
    metti(ogg, ['Oggetto: OFFERTA ECONOMICA — {{OGGETTO}}'])

    # testata: cliente, referente, commerciale, protocollo, data, destinatario
    cli = trova(lambda t: t.startswith('Cliente:'))
    ts = [t.text or '' for t in cli.iter(qn('w:t'))]
    # «Cliente: Privato:» «nome» «indirizzo» (su piu' righe, un w:t ciascuno)
    k = next(i for i, x in enumerate(ts) if x.strip().rstrip(':') in ('Privato', 'Condominio', 'Amministrazione'))
    if ts[k].strip().endswith(':'):     # da un'offerta generata: «Privato:» in un solo pezzo
        nuovi = ts[:k] + ['{{CLIENTE_TIPO}}:']
    else:
        nuovi = ts[:k] + ['{{CLIENTE_TIPO}}'] + [''] * (1 if k + 1 < len(ts) and ts[k + 1].strip() == ':' else 0)
    resto = ts[len(nuovi):]
    metti(cli, nuovi + ['{{CLIENTE}}', '{{INDIRIZZO}}'] + [''] * max(0, len(resto) - 2))
    ref = trova(lambda t: t.startswith('Referente'))
    if ref is None:
        # da un'offerta generata senza referente il paragrafo manca: lo riprende dal modello 1
        m1 = next((m for m in (O._leggi(O.MODELLI, None) or {}).get('modelli', []) if m['id'] == 'vins1'), None)
        if m1:
            d1 = docx.Document(os.path.join(O.CARTELLA, m1['file']))
            r1 = next((p for p in d1.element.body.iter(qn('w:p')) if testo(p).startswith('Referente')), None)
            if r1 is not None:
                ref = copy.deepcopy(r1)
                cli.addnext(ref)
                par.insert(par.index(cli) + 1, ref)
    if ref is not None:
        metti(ref, ['Referente ', '{{REFERENTE}}'])
    i_ref = par.index(ref) if ref is not None else par.index(cli)
    blocco = par[i_ref + 1:i_ref + 5]          # nome, ruolo, email, cellulare del commerciale
    metti(blocco[0], ['{{COMM_NOME}}'])
    metti(blocco[1], ['{{COMM_RUOLO}}'])
    metti(blocco[2], ['{{COMM_EMAIL}}'])
    metti(blocco[3], ['cell. ', '{{COMM_TEL}}'])
    metti(trova(lambda t: t.startswith('Prot.')), ['Prot. {{PROT}}'])
    metti(trova(lambda t: ', lì' in t), ['{{LUOGO}}, lì  {{DATA}}'])
    sp = trova(lambda t: t.startswith('Spettabile'))
    metti(sp, ['Spettabile ', '{{DEST_NOME}}', '{{DEST_INDIRIZZO}}'])

    # foto del sopralluogo: resta solo il titolo, come punto d'inserimento con il suo stile
    fot = trova(lambda t: t.startswith('Documentazione fotografica del sopralluogo'))
    if fot is not None:
        metti(fot, ['Documentazione fotografica del sopralluogo'])
        dopo = fot.getnext()
        while dopo is not None and dopo.tag == qn('w:tbl') and 'Foto ' in testo(dopo):
            nx = dopo.getnext()
            dopo.getparent().remove(dopo)
            dopo = nx
    # frase dello sconto: la scrive il compilatore solo se lo sconto e' attivo
    for p in [e for e in doc.element.body.iter(qn('w:p')) if testo(e).startswith('SI PRECISA CHE SU QUESTA OFFERTA')]:
        p.getparent().remove(p)

    # titoli dei capitoli con lo stesso formato di «CONDIZIONI GENERALI» (paragrafo e carattere)
    corpo_p = [e for e in doc.element.body.iter(qn('w:p')) if testo(e).strip()]
    fonte = next((p for p in corpo_p if testo(p).strip() == 'CONDIZIONI GENERALI'), None)
    uniformati = []
    if fonte is not None:
        ppr_f = fonte.find(qn('w:pPr'))
        rpr_f = next((r.find(qn('w:rPr')) for r in fonte.iter(qn('w:r')) if r.find(qn('w:rPr')) is not None), None)
        for p in corpo_p:
            t = testo(p).strip()
            if t.rstrip(':').strip() in TITOLI_CAPITOLI and p is not fonte:
                vecchio = p.find(qn('w:pPr'))
                nuovo = copy.deepcopy(ppr_f) if ppr_f is not None else None
                if vecchio is not None:
                    sect = vecchio.find(qn('w:sectPr'))        # un'eventuale fine sezione resta dov'e'
                    p.remove(vecchio)
                    if nuovo is not None and sect is not None:
                        nuovo.append(sect)
                if nuovo is not None:
                    p.insert(0, nuovo)
                for r in p.iter(qn('w:r')):
                    x = r.find(qn('w:rPr'))
                    if x is not None:
                        r.remove(x)
                    if rpr_f is not None:
                        r.insert(0, copy.deepcopy(rpr_f))
                uniformati.append(t)
    print('Titoli uniformati:', uniformati)

    pulisci(doc)
    cp = doc.core_properties                  # proprieta' del modello, non dell'offerta da cui nasce
    cp.title = '%s v%s' % (nome, versione)
    cp.subject = 'Modello di offerta M-COM-4'
    cp.keywords = ''
    ident = re.sub(r'[^a-z0-9]+', '', nome.lower())
    pubblicato = pubblicato or datetime.date.today().isoformat()
    dest = os.path.join(O.CARTELLA, 'modelli', '%s v%s %s.docx' % (nome, versione, pubblicato))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    # immagini delle foto tolte: via anche le relazioni rimaste senza riferimento
    xml = doc.element.xml
    for rid, rel in list(doc.part.rels.items()):
        if rel.reltype.endswith('/image') and ('"%s"' % rid) not in xml:
            del doc.part.rels[rid]
    doc.save(dest)
    O._unisci_media_doppie(dest)

    # testi legali del file -> versioni del modello
    imp = O.importa_docx(sorgente, etichetta='', codice='M-COM-4', note='Testi del modello %s' % nome,
                         fonte=os.path.basename(sorgente))
    if imp.get('errore'):
        print('Testi legali non importati:', imp['errore'])
        versioni = {}
    else:
        versioni = {v['tipo']: v['id'] for v in imp.get('create', []) + imp.get('uguali', [])}
        nuove = {v['id'] for v in imp.get('create', [])}          # solo le versioni nate ora prendono il nome del modello
        reg = O.registro()
        for v in reg['versioni']:
            if v['id'] in nuove:
                v['etichetta'] = '%s · %s' % (nome, O.TIPI[v['tipo']])
        O._salva_registro(reg)

    d = O._leggi(O.MODELLI, None) or {}
    el = [m for m in d.get('modelli') or [] if m['id'] != ident]
    el.insert(0, {'id': ident, 'nome': nome, 'file': os.path.relpath(dest, O.CARTELLA), 'versioni': versioni,
                  'versione': versione, 'pubblicato': pubblicato,
                  'fonte': os.path.basename(sorgente), 'creato': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
                  'note': 'Da offerta modificata a mano: impaginazione, caratteri, relazione, blocco commerciale e testi legali'})
    d['modelli'] = el
    if predefinito or not d.get('predefinito'):
        d['predefinito'] = ident
    O._scrivi(O.MODELLI, d)
    return {'id': ident, 'file': dest, 'versioni': versioni}


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print(json.dumps(crea(sys.argv[1], sys.argv[2], '--predefinito' in sys.argv), ensure_ascii=False, indent=1))
