"""Compilatore di offerte economiche (M-COM-4).

L'offerta si genera partendo da uno STAMPO, un'offerta vera esportata da Albert, così
impaginato, logo, stili, numerazioni e tabelle restano identici. Nello stampo si
sostituiscono solo le parti variabili: testata, elenco e descrizione degli interventi,
totali, condizioni particolari e conferma d'ordine.

I testi legali NON li scrive nessun modello linguistico: vengono da MODELLI VERSIONATI,
ognuno ricavato da un documento ufficiale (.docx) o incollato a mano:
  - condizioni   condizioni generali 1..21 + approvazione ex artt. 1341-1342 c.c.
  - riferimenti  riferimenti normativi sulla sicurezza dei lavori in quota
  - privacy      nota privacy breve + informativa art. 13 Reg. UE 679/16 (con le caselle)
Quando M-COM-4 cambia si importa la nuova versione, la si confronta con quella in vigore
e la si mette in vigore: le offerte già fatte ricordano la versione con cui sono nate.

Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import copy
import datetime
import time
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import threading
import uuid

import docx
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

BASE = os.path.dirname(os.path.abspath(__file__))
CARTELLA = os.path.join(BASE, 'modelli-offerta')
STAMPO = os.path.join(CARTELLA, 'stampo.docx')
VERSIONI = os.path.join(CARTELLA, 'versioni')
REGISTRO = os.path.join(CARTELLA, 'registro.json')
CICLI = os.path.abspath(os.path.join(BASE, '..', '..', '..',
                                     'knowledge-base', 'cicli-tecnici', 'cicli.json'))
AUTORE = 'Vincenzo Arch. Vignola'

# Voce sempre presente in ogni offerta, come l'allestimento del cantiere (decisione di
# Vincenzo del 2026-09-23): calo dei rifiuti e trasporto a discarica, anche a importo 0,
# che nell'offerta si scrive «pari a 0». Fasi: la prima dal modello di via Morghen 181,
# la seconda la dicitura piu' usata nelle offerte Albert (24 su 125).
VOCE_DISCARICA = 'CALO DEI RIFIUTI E TRASPORTO A DISCARICA'
FASI_DISCARICA = ['Tiro in basso dei materiali e smaltimento presso discariche autorizzate;',
                  'Smaltimento dei materiali di risulta presso le discariche autorizzate;']


# frasi di calo/smaltimento/discarica: stanno solo nella voce finale, dalle altre si tolgono
_FASE_DISCARICA = re.compile(r'^\s*(smaltimento|tiro in basso|calo|trasporto)\b[^;]*?(discaric|a rifiuto)', re.I)
_CODA_DISCARICA = [re.compile(x, re.I) for x in (
    r',?\s*con relativo carico e trasporto (in|a|presso)( una| la)? (pubblica )?discarica( autorizzata)?',
    r',?\s*e (relativo )?(carico e )?trasporto (in|a|presso)( una| la)? (pubblica )?discarica( autorizzata)?',
    r',?\s*(calo a terra e )?successivo smaltimento')]


def togli_discarica(testo):
    """'' se la fase parla solo di smaltimento, altrimenti la fase senza la coda sulla discarica"""
    t = testo or ''
    if _FASE_DISCARICA.search(t):
        return ''
    for rx in _CODA_DISCARICA:
        t = rx.sub('', t)
    return re.sub(r'\s+([;.,])', r'\1', t).strip()


def e_verifica(v):
    return (v.get('titolo') or '').strip().upper().startswith('VERIFICA PRELIMINARE')


def e_discarica(v):
    return (v.get('titolo') or '').strip().upper() == VOCE_DISCARICA


def con_discarica(voci):
    """le voci con la voce della discarica sempre presente, in fondo alle lavorazioni"""
    voci = [v for v in voci or []]
    d = next((v for v in voci if e_discarica(v)), None)
    if d is None:
        d = {'titolo': VOCE_DISCARICA, 'importo': 0, 'fasi': [FASI_DISCARICA[0]]}
    else:
        voci.remove(d)
        if not [f for f in (d.get('fasi') or []) if (f or '').strip()]:
            d = dict(d, fasi=[FASI_DISCARICA[0]])
    return voci + [d]


def oggetto_automatico(voci):
    """«Lavori in facciata: …» dalle lavorazioni vere (senza le voci presenti in ogni offerta)"""
    fisse = ('VERIFICA PRELIMINARE', 'ALLESTIMENTO', VOCE_DISCARICA)
    nomi = [v['titolo'].strip() for v in voci if not v['titolo'].strip().upper().startswith(fisse)]
    nomi = [n[:1].upper() + n[1:].lower() for n in nomi]
    return ('Lavori in facciata: ' + '; '.join(nomi)) if nomi else ''


def riferimento_commerciale(c):
    c = c or {}
    parti = [c.get('nome'), c.get('ruolo'), ('cell. ' + c['telefono']) if c.get('telefono') else '', c.get('email')]
    parti = [x for x in parti if x]
    return ('Riferimento tecnico commerciale: ' + ' · '.join(parti)) if parti else ''


def _foto_leggera(percorso, lato=1400):
    from PIL import Image, ImageOps
    with Image.open(percorso) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((lato, lato))
        buf = io.BytesIO()
        im.convert('RGB').save(buf, 'JPEG', quality=82, optimize=True)
    buf.seek(0)
    return buf


def _inserisci_foto(doc, dopo, foto, titolo_modello=None):
    """documentazione fotografica del sopralluogo subito dopo l'elemento «dopo»: un titolo e
    una tabella a due colonne con foto, numero, area e didascalia"""
    from docx.shared import Cm, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    tit = copy.deepcopy(titolo_modello) if titolo_modello is not None else doc.add_paragraph()._p
    _imposta(tit, 'Documentazione fotografica del sopralluogo (%d foto):' % len(foto))
    t = doc.add_table(rows=(len(foto) + 1) // 2, cols=2)
    for i, x in enumerate(foto):
        c = t.rows[i // 2].cells[i % 2]
        c.width = Cm(8.6)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        try:
            p.add_run().add_picture(_foto_leggera(x['percorso']), width=Cm(8.2))
        except Exception:
            p.add_run('[foto non leggibile]')
        d = c.add_paragraph()
        d.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = d.add_run('Foto %s%s' % (x.get('numero', ''), (' — ' + x['area']) if x.get('area') else ''))
        rr.bold, rr.font.size = True, Pt(8.5)
        testo = ' · '.join(y for y in (x.get('voce'), x.get('didascalia')) if y)
        if testo:
            rr = d.add_run('\n' + testo); rr.font.size = Pt(8.5)
    dopo.addnext(tit)
    tit.addnext(t._tbl)
    _pagina_centrata(doc, tit, t._tbl)


# ombreggiatura e contorni sfumati di tutte le immagini (scelti da Vincenzo il 2026-09-23 su
# «v06 mod 3»): ombra nera, trasparenza 60%, dimensioni 100%, sfocatura 4 pt, angolo 45°,
# distanza 3 pt; nessun alone; contorni sfumati 4 pt. 1 pt = 12700 EMU.
EFFETTI_IMMAGINE = ('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                    '<a:outerShdw blurRad="50800" dist="38100" dir="2700000" sx="100000" sy="100000" algn="tl" rotWithShape="0">'
                    '<a:srgbClr val="000000"><a:alpha val="40000"/></a:srgbClr></a:outerShdw>'
                    '<a:softEdge rad="50800"/></a:effectLst>')


def effetti_immagini(doc):
    """aggiunge (o sostituisce) gli effetti alle immagini del corpo del documento; loghi di
    intestazione e piè di pagina restano come sono"""
    from lxml import etree
    A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
    PIC = 'http://schemas.openxmlformats.org/drawingml/2006/picture'
    dopo = ('xfrm', 'custGeom', 'prstGeom', 'noFill', 'solidFill', 'gradFill', 'blipFill', 'pattFill', 'grpFill', 'ln')
    n = 0
    for sppr in doc.element.body.iter('{%s}spPr' % PIC):
        vecchio = sppr.find('{%s}effectLst' % A)
        if vecchio is not None:
            sppr.remove(vecchio)
        eff = etree.fromstring(EFFETTI_IMMAGINE)
        prima = [c for c in sppr if etree.QName(c).localname in dopo]
        sppr.insert(sppr.index(prima[-1]) + 1 if prima else 0, eff)
        n += 1
    return n


def _unisci_media_doppie(percorso):
    """lo stampo ripete lo stesso logo in ogni sezione: le immagini identiche diventano una
    sola (come fa Word quando salva), il file pesa meno della metà"""
    import zipfile
    with zipfile.ZipFile(percorso) as z:
        voci = {n: z.read(n) for n in z.namelist()}
    media = sorted(n for n in voci if n.startswith('word/media/'))
    prima, doppie = {}, {}
    for n in media:
        h = hashlib.md5(voci[n]).hexdigest()
        if h in prima:
            doppie[n] = prima[h]
        else:
            prima[h] = n
    if not doppie:
        return 0
    for n in list(voci):
        if n.endswith('.rels'):
            x = voci[n].decode('utf-8')
            for d, c in doppie.items():
                x = x.replace('media/' + d.split('/')[-1] + '"', 'media/' + c.split('/')[-1] + '"')
            voci[n] = x.encode('utf-8')
    for d in doppie:
        del voci[d]
    tmp = percorso + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in voci.items():
            z.writestr(n, b)
    os.replace(tmp, percorso)
    return len(doppie)


# ------------------------------------------------------------------ modelli (stampi)
# Si sceglie lo stampo da cui nasce l'offerta. «Vins1» (dal «v03 mod2» di Vincenzo del
# 2026-09-23) ha i segnaposto {{…}} al posto dei dati e i suoi testi legali; «albert» e'
# l'esportazione Albert del 16/09 con i marcatori storici (Cliente:, Spettabile, c/o…).
MODELLI = os.path.join(CARTELLA, 'modelli.json')


def modelli():
    d = _leggi(MODELLI, None) or {}
    el = list(d.get('modelli') or [])
    if not any(m['id'] == 'albert' for m in el):
        el.append({'id': 'albert', 'nome': 'Stampo Albert (export 16/09/2026)', 'file': 'stampo.docx', 'versioni': {},
                   'note': 'Offerta esportata da Albert: testata con i marcatori storici'})
    for m in el:                       # percorso completo: la dashboard apre e mostra il file
        m['percorso'] = os.path.join(CARTELLA, m['file'])
    return {'predefinito': d.get('predefinito') or el[0]['id'], 'modelli': el}


def modello_offerta(mid):
    d = modelli()
    return next((m for m in d['modelli'] if m['id'] == (mid or d['predefinito'])), None) or \
        next(m for m in d['modelli'] if m['id'] == d['predefinito'])


SEGNAPOSTO = re.compile(r'\{\{([A-Z_]+)\}\}')


def riempi_segnaposto(doc, valori):
    """sostituisce {{NOME}} in corpo, intestazioni e piè di pagina (anche nelle caselle di testo).
    Un valore None toglie l'intero paragrafo (es. il referente quando non c'e')."""
    radici = [doc.element.body]
    for sez in doc.sections:
        for parte in (sez.header, sez.footer):
            radici.append(parte._element)
    via = []
    for radice in radici:
        for p in list(radice.iter(qn('w:p'))):
            ts = list(p.iter(qn('w:t')))
            if not any('{{' in (t.text or '') for t in ts):
                continue
            togli = [False]

            def cambia(m):
                v = valori.get(m.group(1), '')
                if v is None:
                    togli[0] = True
                    return ''
                return str(v)
            for t in ts:
                t.text = SEGNAPOSTO.sub(cambia, t.text or '')
                t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            if togli[0]:
                via.append(p)
    for p in via:
        if p.getparent() is not None:
            p.getparent().remove(p)


TIPO_CLIENTE = {'privato': 'Privato:', 'condominio': 'Condominio:', 'amministratore': 'Amministrazione:',
                'tecnico': 'Studio tecnico:', 'avvocato': 'Studio legale:', 'impresa': 'Impresa:'}


def importo_scritto(v):
    """come si scrive l'importo di una voce: la discarica a 0 diventa «pari a 0»"""
    n = numero(v.get('importo'))
    return 'pari a 0' if n == 0 and e_discarica(v) else euro(n)
FIRMA = 'Scheda VgdV per Realized'
SOGLIA_CONTRATTO = 20000.0
_LOCK = threading.Lock()

TIPI = {
    'condizioni': 'Condizioni generali (M-COM-4)',
    'riferimenti': 'Riferimenti normativi',
    'privacy': 'Privacy e informativa art. 13',
}
R_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
MC_FALLBACK = '{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback'


# ------------------------------------------------------------------ utilità

def _t(el):
    """Testo di un paragrafo o di una tabella, senza il doppione dei box di Word."""
    if el.tag == qn('w:p'):
        return ''.join(x.text or '' for x in el.iter(qn('w:t'))
                       if not any(a.tag in (MC_FALLBACK, qn('w:txbxContent')) for a in x.iterancestors())).strip()
    return ' '.join(''.join(x.text or '' for x in c.iter(qn('w:t'))) for c in el.iter(qn('w:tc'))).strip()


def _corpo(doc):
    return [el for el in doc.element.body.iterchildren() if el.tag in (qn('w:p'), qn('w:tbl'))]


def euro(n):
    s = '{:,.2f}'.format(float(n or 0))
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')


def numero(v):
    if v in (None, ''):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace('€', '').replace(' ', '')
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return 0.0


def slug(t, n=50):
    t = (t or '').lower().translate(str.maketrans('àèéìòù', 'aeeiou'))
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:n]


def _leggi(percorso, predefinito):
    try:
        with open(percorso, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return predefinito


def _scrivi(percorso, dati):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    tmp = percorso + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
    os.replace(tmp, percorso)


# ------------------------------------------------------------ i blocchi legali

def _trova(elementi, inizia):
    for i, el in enumerate(elementi):
        if _t(el).startswith(inizia):
            return i
    return -1


def blocchi(doc):
    """Posizione dei blocchi legali nel corpo: {tipo: {parte: (da, a)}} con a esclusa."""
    el = _corpo(doc)
    out = {}
    a = _trova(el, 'CONDIZIONI GENERALI')
    b = _trova(el, 'Condizioni particolari')
    c = _trova(el, 'Ai sensi e per gli effetti di cui agli artt. 1341')
    if a >= 0 and b > a:
        out['condizioni'] = {'testo': (a, b)}
        if c >= 0:
            out['condizioni']['approvazione'] = (c, c + 1)
    a = _trova(el, 'RIFERIMENTI NORMATIVI')
    b = _trova(el, 'Rimanendo a Vostra disposizione')
    if a >= 0 and b >= a:
        out['riferimenti'] = {'testo': (a, b + 1)}
    p = _trova(el, 'Privacy :')
    i = _trova(el, 'Il Titolare del trattamento dei dati personali')
    if p >= 0 or i >= 0:
        out['privacy'] = {}
        if p >= 0:
            out['privacy']['nota'] = (p + 1, p + 2)
        if i >= 0:
            out['privacy']['informativa'] = (i, len(el))
    return out


def clausole(elementi):
    """Clausole numerate delle condizioni generali: [{n, titolo, da, a}] (indici relativi)."""
    teste = []
    for i, el in enumerate(elementi):
        t = _t(el)
        m = re.match(r'^(\d{1,2})\s*\.\s*(?!\d)(.{3,200})$', t)
        if el.tag == qn('w:p') and m and len(t) < 230:
            teste.append((i, int(m.group(1)), re.sub(r'\s+', ' ', m.group(2)).strip(' .')))
    out = []
    for k, (i, n, tit) in enumerate(teste):
        fine = teste[k + 1][0] if k + 1 < len(teste) else len(elementi)
        out.append({'n': n, 'titolo': tit, 'da': i, 'a': fine})
    return out


def _testo_blocco(doc, parti):
    el = _corpo(doc)
    righe = []
    for nome, (a, b) in parti.items():
        for x in el[a:b]:
            t = _t(x)
            if t:
                righe.append(t)
    return righe


# -------------------------------------------------------------- il registro

def registro():
    r = _leggi(REGISTRO, None)
    if not r:
        r = {'versioni': [], 'in_vigore': {}}
    return r


def _salva_registro(r):
    _scrivi(REGISTRO, r)


def _vista_versione(v, r):
    return dict(v, in_vigore=r['in_vigore'].get(v['tipo']) == v['id'])


def stato_modelli():
    r = registro()
    return {'tipi': TIPI, 'stampo': os.path.exists(STAMPO), 'stampoFonte': r.get('stampo_fonte', ''),
            'versioni': [_vista_versione(v, r) for v in sorted(r['versioni'], key=lambda v: v['importata'], reverse=True)],
            'in_vigore': r['in_vigore']}


def importa_docx(sorgente, tipi=None, codice='M-COM-4', etichetta='', valida_dal='', note='', fonte=''):
    """Ricava dal .docx le versioni dei modelli legali richiesti (tutti quelli che contiene).
    Se il testo è identico a una versione già registrata non la duplica."""
    try:
        doc = docx.Document(sorgente)
    except Exception as e:
        return {'errore': 'Il file non è un .docx leggibile: %s' % e}
    trovati = blocchi(doc)
    tipi = [t for t in (tipi or TIPI.keys()) if t in TIPI]
    mancanti = [TIPI[t] for t in tipi if t not in trovati]
    tipi = [t for t in tipi if t in trovati]
    if not tipi:
        return {'errore': 'Nel documento non ho trovato nessun blocco legale riconoscibile '
                          '(cerco «CONDIZIONI GENERALI», «RIFERIMENTI NORMATIVI», «Privacy :» e '
                          '«Il Titolare del trattamento dei dati personali»).'}
    create, uguali = [], []
    with _LOCK:
        r = registro()
        for tipo in tipi:
            righe = _testo_blocco(doc, trovati[tipo])
            impronta = hashlib.sha256('\n'.join(righe).encode('utf-8')).hexdigest()
            gia = next((v for v in r['versioni'] if v['tipo'] == tipo and v['hash'] == impronta), None)
            if gia:
                uguali.append(_vista_versione(gia, r))
                continue
            vid = '%s-%s-%s' % (tipo, datetime.date.today().strftime('%Y%m%d'), uuid.uuid4().hex[:4])
            os.makedirs(os.path.join(VERSIONI, tipo), exist_ok=True)
            dest = os.path.join(VERSIONI, tipo, vid + '.docx')
            shutil.copy2(sorgente, dest)
            v = {'id': vid, 'tipo': tipo, 'codice': codice or 'M-COM-4',
                 'etichetta': etichetta or '%s del %s' % (TIPI[tipo], datetime.date.today().isoformat()),
                 'valida_dal': valida_dal or datetime.date.today().isoformat(), 'note': note,
                 'fonte': fonte or os.path.basename(sorgente), 'origine': 'docx',
                 'importata': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
                 'hash': impronta, 'righe': len(righe), 'file': os.path.relpath(dest, CARTELLA)}
            if tipo == 'condizioni':
                a, b = trovati[tipo]['testo']
                v['clausole'] = [{'n': c['n'], 'titolo': c['titolo']} for c in clausole(_corpo(doc)[a:b])]
                ap = trovati[tipo].get('approvazione')
                v['approvazione'] = _t(_corpo(doc)[ap[0]]) if ap else ''
            r['versioni'].append(v)
            if tipo not in r['in_vigore']:
                r['in_vigore'][tipo] = vid
            create.append(_vista_versione(v, r))
        _salva_registro(r)
    return {'ok': True, 'create': create, 'uguali': uguali, 'nonTrovati': mancanti}


def importa_testo(tipo, testo, codice='M-COM-4', etichetta='', valida_dal='', note=''):
    """Versione scritta o incollata a mano. Si costruisce un .docx dallo stampo con gli stessi
    stili: «N. Titolo» diventa titolo di clausola, «- voce» un elenco, il resto paragrafi."""
    if tipo not in TIPI:
        return {'errore': 'Tipo di modello sconosciuto'}
    if not os.path.exists(STAMPO):
        return {'errore': 'Manca lo stampo: importa prima un\'offerta completa'}
    righe = [x.rstrip() for x in (testo or '').splitlines()]
    if not any(righe):
        return {'errore': 'Il testo è vuoto'}
    doc = docx.Document(STAMPO)
    pos = blocchi(doc).get(tipo)
    if not pos:
        return {'errore': 'Lo stampo non contiene il blocco %s' % TIPI[tipo]}
    # la formula di approvazione specifica ha il suo posto, accanto alle firme
    approvazione = [x for x in righe if x.strip().startswith('Ai sensi e per gli effetti di cui agli artt. 1341')]
    righe = [x for x in righe if x not in approvazione]
    if tipo == 'condizioni' and approvazione and pos.get('approvazione'):
        _imposta(_corpo(doc)[pos['approvazione'][0]], approvazione[-1].strip())
    el = _corpo(doc)
    a, b = pos['testo'] if tipo != 'privacy' else pos.get('informativa')
    esempi = el[a:b]
    titolo = next((x for x in esempi if re.match(r'^\d{1,2}\s*\.\s*\D', _t(x))), esempi[0])
    elenco = next((x for x in esempi if _t(x).startswith('-')), None)
    semplice = next((x for x in esempi if _t(x) and not re.match(r'^\d', _t(x)) and not _t(x).startswith('-')
                     and x.tag == qn('w:p') and x is not esempi[0]), esempi[-1])
    nuovi = []
    if tipo == 'condizioni':
        nuovi.append(copy.deepcopy(esempi[0]))       # «CONDIZIONI GENERALI»
        righe = [x for x in righe if x.strip().upper() != 'CONDIZIONI GENERALI']
    for riga in righe:
        if not riga.strip():
            continue
        if re.match(r'^\d{1,2}\s*\.\s*\D', riga.strip()):
            base = titolo
        elif riga.strip().startswith('-') and elenco is not None:
            base = elenco
        else:
            base = semplice
        p = copy.deepcopy(base)
        _imposta(p, riga.strip())
        nuovi.append(p)
    _sostituisci(doc, a, b, nuovi)
    tmp = os.path.join(CARTELLA, '_testo-%s.docx' % uuid.uuid4().hex[:6])
    doc.save(tmp)
    try:
        return importa_docx(tmp, [tipo], codice, etichetta, valida_dal, note, fonte='testo incollato')
    finally:
        os.remove(tmp)


def metti_in_vigore(vid):
    with _LOCK:
        r = registro()
        v = next((x for x in r['versioni'] if x['id'] == vid), None)
        if not v:
            return {'errore': 'Versione non trovata'}
        r['in_vigore'][v['tipo']] = vid
        v.setdefault('storia', []).append({'in_vigore_dal': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')})
        _salva_registro(r)
    return {'ok': True}


def testo_versione(vid):
    v = next((x for x in registro()['versioni'] if x['id'] == vid), None)
    if not v:
        return {'errore': 'Versione non trovata'}
    doc = docx.Document(os.path.join(CARTELLA, v['file']))
    parti = blocchi(doc).get(v['tipo'], {})
    return {'versione': v, 'righe': _testo_blocco(doc, parti)}


def confronta(vid, con=''):
    a = testo_versione(vid)
    if a.get('errore'):
        return a
    con = con or registro()['in_vigore'].get(a['versione']['tipo'], '')
    b = testo_versione(con) if con else {'righe': [], 'versione': {}}
    if b.get('errore'):
        return b
    diff = []
    for op in difflib.SequenceMatcher(None, b['righe'], a['righe']).get_opcodes():
        tag, i1, i2, j1, j2 = op
        if tag == 'equal':
            continue
        diff.append({'tipo': {'replace': 'modificato', 'delete': 'tolto', 'insert': 'aggiunto'}[tag],
                     'prima': b['righe'][i1:i2], 'dopo': a['righe'][j1:j2]})
    return {'nuova': a['versione'], 'vecchia': b['versione'], 'differenze': diff}


def imposta_stampo(sorgente):
    try:
        doc = docx.Document(sorgente)
    except Exception as e:
        return {'errore': 'Il file non è un .docx leggibile: %s' % e}
    trovati = blocchi(doc)
    manca = [TIPI[t] for t in TIPI if t not in trovati]
    el = _corpo(doc)
    for marca in ('Cliente:', 'Oggetto:', 'Descrizione interventi', 'Condizione di Pagamento'):
        if _trova(el, marca) < 0:
            manca.append('«%s»' % marca)
    if len([x for x in el if x.tag == qn('w:tbl')]) < 5:
        manca.append('le tabelle di interventi e conferma d\'ordine')
    if manca:
        return {'errore': 'Il documento non ha la struttura di un\'offerta completa: manca ' + ', '.join(manca)}
    with _LOCK:
        os.makedirs(CARTELLA, exist_ok=True)
        shutil.copy2(sorgente, STAMPO)
        r = registro()
        r['stampo_fonte'] = os.path.basename(sorgente)
        _salva_registro(r)
    return {'ok': True}


# --------------------------------------------------------- scrittura nel docx

def _imposta(p, testo):
    """Sostituisce il testo di un paragrafo tenendo la formattazione del primo run."""
    runs = p.findall(qn('w:r'))
    if not runs:
        r = p.makeelement(qn('w:r'), {})
        p.append(r)
        runs = [r]
    primo = runs[0]
    for r in runs[1:]:
        p.remove(r)
    for x in list(primo):
        if x.tag != qn('w:rPr'):
            primo.remove(x)
    for k, pezzo in enumerate(str(testo).split('\n')):
        if k:
            primo.append(primo.makeelement(qn('w:br'), {}))
        for j, parte in enumerate(pezzo.split('\t')):
            if j:
                primo.append(primo.makeelement(qn('w:tab'), {}))
            if parte:
                t = primo.makeelement(qn('w:t'), {})
                t.text = parte
                t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
                primo.append(t)


def _sectpr_dentro(elementi):
    for el in elementi:
        s = el.find('./' + qn('w:pPr') + '/' + qn('w:sectPr'))
        if s is not None:
            return s
    return None


def _sostituisci(doc, a, b, nuovi, sorgente=None):
    """Mette `nuovi` al posto degli elementi del corpo [a, b), conservando l'eventuale
    interruzione di sezione dello stampo e ricollegando immagini e link del documento sorgente."""
    el = _corpo(doc)
    vecchi = el[a:b]
    if not vecchi:
        return
    sezione = _sectpr_dentro(vecchi)
    if sezione is not None:
        sezione = copy.deepcopy(sezione)
    for n in nuovi:
        for s in n.findall('.//' + qn('w:sectPr')):
            s.getparent().remove(s)
        if sorgente is not None:
            _ricollega(n, sorgente, doc)
    ancora = vecchi[0]
    for n in nuovi:
        ancora.addprevious(n)
    for v in vecchi:
        v.getparent().remove(v)
    if sezione is not None and nuovi:
        ultimo = nuovi[-1]
        if ultimo.tag != qn('w:p'):
            ultimo.addnext(ultimo.makeelement(qn('w:p'), {}))
            ultimo = ultimo.getnext()
        ppr = ultimo.find(qn('w:pPr'))
        if ppr is None:
            ppr = ultimo.makeelement(qn('w:pPr'), {})
            ultimo.insert(0, ppr)
        ppr.append(sezione)


def _ricollega(el, sorgente, dest):
    for x in el.iter():
        for k, v in list(x.attrib.items()):
            if not k.startswith(R_NS) or v not in sorgente.part.rels:
                continue
            rel = sorgente.part.rels[v]
            if rel.reltype == RT.IMAGE:
                nuovo, _ = dest.part.get_or_add_image(io.BytesIO(rel.target_part.blob))
            elif rel.is_external:
                nuovo = dest.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
            else:
                continue
            x.set(k, nuovo)


def _versione_doc(vid):
    v = next((x for x in registro()['versioni'] if x['id'] == vid), None)
    if not v:
        return None, None
    return v, docx.Document(os.path.join(CARTELLA, v['file']))


def _applica_modello(doc, tipo, vid, escludi=()):
    v, src = _versione_doc(vid)
    if not v:
        return 'Versione %s non trovata: resta il testo dello stampo' % vid
    parti_src = blocchi(src).get(tipo, {})
    el_src = _corpo(src)
    # dal fondo verso l'alto, così gli indici dello stampo non si spostano
    for parte in sorted(parti_src, key=lambda p: -blocchi(doc).get(tipo, {}).get(p, (0, 0))[0]):
        pos = blocchi(doc).get(tipo, {}).get(parte)
        if not pos:
            continue
        a, b = parti_src[parte]
        nuovi = [copy.deepcopy(x) for x in el_src[a:b]]
        if parte == 'testo' and tipo == 'condizioni' and escludi:
            via = set()
            for c in clausole(nuovi):
                if c['n'] in escludi:
                    via.update(range(c['da'], c['a']))
            nuovi = [x for i, x in enumerate(nuovi) if i not in via]
        _sostituisci(doc, pos[0], pos[1], nuovi, src)
    return ''


def _paragrafo_dopo(el, marca):
    i = _trova(el, marca)
    if i < 0:
        return None
    for x in el[i + 1:]:
        if x.tag == qn('w:p') and _t(x):
            return x
    return None


def _righe(tbl):
    return tbl.findall(qn('w:tr'))


def _celle(tr):
    return tr.findall(qn('w:tc'))


def _par(tc):
    return tc.findall(qn('w:p'))


def _data_it(d):
    try:
        return datetime.date.fromisoformat(d).strftime('%d/%m/%Y')
    except Exception:
        return datetime.date.today().strftime('%d/%m/%Y')


def _norm(t):
    return re.sub(r'\s+', ' ', (t or '').lower()).strip(' ;.')


def _modello_fase(testo):
    """Una fase della libreria come espressione: gli spazi ____ accettano qualsiasi compilazione."""
    pezzi = re.split(r'_{3,}', _norm(testo))
    return re.compile('.+'.join(re.escape(x) for x in pezzi))


def sconto_attivo(o):
    sc = o.get('sconto') or {}
    return bool(sc.get('attivo')) and numero(sc.get('valore')) > 0


def lavori_scontati(o, opere):
    """importo dei lavori dopo lo sconto sul totale delle opere. Modi: percentuale,
    euro di sconto, importo finale dei lavori. Il 3% per la sicurezza si calcola poi
    su questo importo e non si sconta (come nel modello di via Morghen 181)."""
    sc = o.get('sconto') or {}
    v = numero(sc.get('valore'))
    modo = sc.get('modo') or 'percentuale'
    if modo == 'percentuale':
        return round(opere * (1 - v / 100.0), 2)
    if modo == 'euro':
        return round(opere - v, 2)
    return round(v, 2)                      # importo finale dei lavori


# ---- v1.182.0 — offerta divisa in parti (facciate, corpi, cortili, scale…), decisione di Vincenzo 06/10/2026
PRIORITA = {'urgente': 'urgente', 'programmabile': 'programmabile'}


def parti_offerta(o, voci):
    """[(parte, voci della parte, quota delle parti comuni ripartita a mano, subtotale)] e il residuo delle parti comuni.
    Le varianti (in alternativa) non entrano nei subtotali."""
    parti = [p for p in (o.get('parti') or []) if (p.get('nome') or '').strip()]
    ids = {p['id'] for p in parti}
    comuni = [v for v in voci if v.get('parte') not in ids]
    righe = []
    for p in parti:
        vp = [v for v in voci if v.get('parte') == p['id']]
        quota = round(sum(numero((v.get('ripartizione') or {}).get(p['id'])) for v in comuni if not v.get('variante')), 2)
        sub = round(sum(numero(v.get('importo')) for v in vp if not v.get('variante')) + quota, 2)
        righe.append((p, vp, quota, sub))
    tot_comuni = round(sum(numero(v.get('importo')) for v in comuni if not v.get('variante')), 2)
    residuo = round(tot_comuni - sum(r[2] for r in righe), 2)
    return righe, comuni, residuo


def nome_parte(p):
    pr = PRIORITA.get(p.get('priorita') or '')
    return (p.get('nome') or '').strip().upper() + (' — PRIORITÀ %s' % pr.upper() if pr else '')


def calcola(o):
    voci = [v for v in (o.get('voci') or []) if (v.get('titolo') or '').strip() and not v.get('variante') and not e_verifica(v)]
    opere = round(sum(numero(v.get('importo')) for v in voci), 2)
    sicurezza = round(opere * 0.03, 2)
    totale = round(opere + sicurezza, 2)
    out = {'opere': opere, 'sicurezza': sicurezza, 'totale': totale}
    base = totale
    if sconto_attivo(o):
        sc = lavori_scontati(o, opere)
        out.update(sconto=True, lavoriScontati=sc, scontoEuro=round(opere - sc, 2),
                   scontoPct=(numero((o.get('sconto') or {}).get('pctEtichetta')) or round(100 * (opere - sc) / opere, 1)) if opere else 0,   # v3.90.12: da VinSore la % dichiarata (lo sconto non tocca l'allestimento)
                   sicurezzaScontata=round(sc * 0.03, 2), totaleScontato=round(sc * 1.03, 2))
        base = out['totaleScontato']
    out.update(contratto=base >= SOGLIA_CONTRATTO, clausola=8 if base >= SOGLIA_CONTRATTO else 7)
    return out


def verifica(o):
    """Semaforo: rosso blocca la generazione, giallo avvisa, verde conferma."""
    out = []
    add = lambda liv, msg: out.append({'livello': liv, 'messaggio': msg})
    libreria = {c['titolo']: [_modello_fase(t) for f in c['fasi'] for t in [f['testo']] + f.get('altre', [])]
                for c in cicli().get('cicli', [])}
    c = o.get('cliente') or {}
    # v1.182.2: la verifica preliminare è un testo fisso dello stampo, non una voce con importo
    voci = [v for v in (o.get('voci') or []) if (v.get('titolo') or '').strip() and not e_verifica(v)]
    if not (c.get('nome') or '').strip():
        add('rosso', 'Manca il nome del cliente')
    if not (c.get('indirizzo') or '').strip():
        add('rosso', 'Manca l\'indirizzo del palazzo')
    if not voci:
        add('rosso', 'Nessuna lavorazione inserita')
    for v in voci:
        if numero(v.get('importo')) <= 0 and not e_discarica(v):
            add('rosso', '«%s»: manca l\'importo a corpo' % v['titolo'].capitalize())
        fasi = [f for f in (v.get('fasi') or []) if (f or '').strip()]
        if not fasi:
            add('rosso', '«%s»: nessuna fase descritta' % v['titolo'].capitalize())
        for f in fasi:
            if re.search(r'_{3,}', f):
                add('rosso', '«%s»: c\'è uno spazio ____ da compilare («%s…»)' % (v['titolo'].capitalize(), f[:60]))
        note = libreria.get((v.get('titolo') or '').strip().upper())
        libere = [f for f in fasi if note is not None and not any(m.fullmatch(_norm(f)) for m in note)]
        if libere:
            add('giallo', '«%s»: %d fase/i scritte a mano, non presenti nelle offerte: rileggile' %
                (v['titolo'].capitalize(), len(libere)))
    tot0 = calcola(o)
    if tot0.get('sconto'):
        if tot0['lavoriScontati'] <= 0 or tot0['lavoriScontati'] >= tot0['opere']:
            add('rosso', 'Sconto non valido: l\'importo scontato dei lavori (%s €) deve stare tra 0 e il totale delle opere (%s €)'
                % (euro(tot0['lavoriScontati']), euro(tot0['opere'])))
        else:
            add('giallo', 'Sconto attivo: %s € (%s%%). Nell\'offerta: «l\'importo dei lavori sarà di %s + 3%% + IVA»'
                % (euro(tot0['scontoEuro']), str(tot0['scontoPct']).replace('.', ','), euro(tot0['lavoriScontati'])))
    if not (o.get('pagamento') or '').strip():
        add('rosso', 'Manca la condizione di pagamento (nelle offerte resta spesso vuota: compilala)')
    else:                                                  # v3.11.0: solo la tabella aziendale o il finanziamento
        import condizioni_pagamento as _CP
        _base = tot0.get('totaleScontato', tot0.get('totale'))
        if not _CP.ammessa(o['pagamento'], _base):
            add('rosso', 'Condizione di pagamento non ammessa per %s €: scegli A, B, C della fascia oppure il finanziamento (tabella in REGOLE.json)'
                % euro(_base))
    if not (o.get('protocollo') or '').strip():
        add('giallo', 'Protocollo Albert non indicato: l\'offerta esce con «da assegnare»')
    if not (c.get('cf') or '').strip():
        add('giallo', 'Codice fiscale / P.IVA mancante nella conferma d\'ordine')
    if not (c.get('pec') or '').strip():
        add('giallo', 'PEC / codice SDI mancante nella conferma d\'ordine')
    tot = calcola(o)
    if tot['contratto']:
        add('giallo', 'Importo complessivo %s € ≥ 20.000: vale la clausola 8, serve il CONTRATTO QUADRO '
                      '(M-COM-5) entro 30 giorni dalla firma' % euro(tot['totale']))
    r = registro()
    vers = o.get('versioni') or {}
    for tipo, nome in TIPI.items():
        vid = vers.get(tipo) or r['in_vigore'].get(tipo)
        if not vid:
            add('rosso', 'Nessuna versione di «%s»: importala in Condizioni e privacy' % nome)
        elif vid != r['in_vigore'].get(tipo):
            add('giallo', '«%s»: stai usando una versione diversa da quella in vigore' % nome)
    escl = set(int(x) for x in (o.get('escludiClausole') or []))
    if escl:
        vid = vers.get('condizioni') or r['in_vigore'].get('condizioni')
        v = next((x for x in r['versioni'] if x['id'] == vid), {})
        add('giallo', 'Hai tolto le clausole %s dalle condizioni standard: l\'offerta non è più M-COM-4 integrale'
            % ', '.join(str(x) for x in sorted(escl)))
        if tot['clausola'] in escl:
            add('rosso', 'Hai tolto la clausola %d, che è proprio quella che vale per questo importo' % tot['clausola'])
        app = v.get('approvazione', '')
        citate = [n for n in escl if re.search(r'\b%d \(' % n, app)]
        if citate:
            add('rosso', 'Le clausole %s sono citate nell\'approvazione ex artt. 1341-1342 c.c.: toglierle rende '
                         'incoerente la firma specifica' % ', '.join(map(str, citate)))
    if not any(x['livello'] == 'rosso' for x in out):
        add('verde', 'Pronta: testi legali dalle versioni in vigore, cicli e importi compilati')
    return out


def _testata_albert(el, o, nome, indirizzo, prot, data, voci, oggetto):
    """testata dello stampo Albert: marcatori Cliente:, Prot., lì, Spettabile, c/o"""
    x = el[_trova(el, 'Cliente:')]
    _imposta(x, 'Cliente: %s' % nome)
    y = _paragrafo_dopo(el, 'Cliente:')
    if y is not None:
        _imposta(y, indirizzo)
        rif = riferimento_commerciale(o.get('commerciale'))
        if rif:
            z = copy.deepcopy(y); _imposta(z, rif); y.addnext(z)
    ti = next((k for k, e in enumerate(el) if e.tag == qn('w:p') and _t(e).strip().upper() == 'OFFERTA ECONOMICA'), -1)
    if oggetto and ti >= 0:
        z = copy.deepcopy(x); _imposta(z, oggetto); el[ti].addnext(z)
    if ti >= 0:                       # v3.90.13: niente righe vuote tra titolo/oggetto e immagine di copertina
        k = ti + 1
        while k < len(el) and el[k].tag == qn('w:p') and not _t(el[k]).strip() and not el[k].xpath('.//w:drawing|.//w:pict|.//w:br'):
            el[k].getparent().remove(el[k]); del el[k]
    ko = _trova(el, 'Oggetto:')
    if oggetto and ko >= 0:
        _imposta(el[ko], 'Oggetto: OFFERTA ECONOMICA — %s' % oggetto)
    _imposta(el[_trova(el, 'Prot.')], 'Prot. %s' % prot)
    i = next(k for k, e in enumerate(el) if ', lì' in _t(e))
    _imposta(el[i], '%s, lì  %s' % ((o.get('luogo') or 'NAPOLI').upper(), _data_it(data)))
    dest = o.get('destinatario') or {}
    s = _trova(el, 'Spettabile')
    dopo = [e for e in el[s + 1:s + 8] if e.tag == qn('w:p') and _t(e) and not _t(e).startswith('c/o')]
    if len(dopo) >= 2:
        _imposta(dopo[0], dest.get('nome') or nome)
        _imposta(dopo[1], dest.get('indirizzo') or indirizzo)
    k = _trova(el, 'c/o')
    if k >= 0:
        _imposta(el[k], 'c/o  %s' % (dest.get('co') or ''))


def _righe_sconto(tot):
    pct = str(tot['scontoPct']).replace('.', ',')
    return [('SCONTO APPLICATO (%s%%)' % pct, '- ' + euro(tot['scontoEuro'])),
            ('IMPORTO LAVORI SCONTATO', euro(tot['lavoriScontati'])),
            ('3% ricerca e sviluppo sicurezza sui lavori scontati', euro(tot['sicurezzaScontata'])),
            ('IMPORTO COMPLESSIVO SCONTATO', euro(tot['totaleScontato']))]


def _sconto_nei_totali(el, tot):
    """sotto «IMPORTO COMPLESSIVO» della descrizione, un paragrafo per riga (come nel «v01 mod»
    di Vincenzo): lo sconto evidenziato in giallo, il 3% sui lavori scontati piccolo e in corsivo
    come il 3% sopra. Solo l'ultimo paragrafo porta la fine sezione dell'originale: le copie senza
    sectPr, altrimenti ogni riga diventava una sezione nuova"""
    k = _trova(el, 'IMPORTO COMPLESSIVO')
    if k < 0 or el[k].tag != qn('w:p'):
        return
    p = el[k]
    rpr = next((r.find(qn('w:rPr')) for r in p.findall(qn('w:r')) if r.find(qn('w:rPr')) is not None), None)
    # formato del «3% costi complessivi…» che sta sopra (corsivo, 8 pt)
    tre = next((el[h] for h in range(k - 1, max(-1, k - 4), -1)
                if el[h].tag == qn('w:p') and _t(el[h]).startswith('3%')), None)
    rpr3 = None
    if tre is not None:
        rpr3 = next((r.find(qn('w:rPr')) for r in tre.findall(qn('w:r')) if r.find(qn('w:rPr')) is not None), None)
    ppr = p.find(qn('w:pPr'))
    sect = ppr.find(qn('w:sectPr')) if ppr is not None else None
    if sect is not None:
        ppr.remove(sect)
    righe = _righe_sconto(tot)
    dopo = p
    for i, (etichetta, valore) in enumerate(righe):
        testo = '%s\t€\t%s' % (etichetta, valore) + ('' if i == 0 else '  + IVA')
        q = p.makeelement(qn('w:p'), {})
        if ppr is not None:
            q.append(copy.deepcopy(ppr))
        base = rpr3 if (etichetta.startswith('3%') and rpr3 is not None) else rpr
        for j, parte in enumerate(testo.split('\t')):
            r = q.makeelement(qn('w:r'), {})
            x = copy.deepcopy(base) if base is not None else r.makeelement(qn('w:rPr'), {})
            if i == 0:                      # SCONTO APPLICATO: evidenziato in giallo
                for vecchio in x.findall(qn('w:highlight')):
                    x.remove(vecchio)
                x.append(x.makeelement(qn('w:highlight'), {qn('w:val'): 'yellow'}))
            r.append(x)
            if j:
                r.append(r.makeelement(qn('w:tab'), {}))
            t = r.makeelement(qn('w:t'), {'{http://www.w3.org/XML/1998/namespace}space': 'preserve'})
            t.text = parte
            r.append(t)
            q.append(r)
        dopo.addnext(q)
        dopo = q
    if sect is not None:
        qp = dopo.find(qn('w:pPr'))
        if qp is None:
            qp = dopo.makeelement(qn('w:pPr'), {}); dopo.insert(0, qp)
        rp = qp.find(qn('w:rPr'))                    # sectPr va dopo rPr nello schema
        (rp.addnext(sect) if rp is not None else qp.append(sect))


def _sconto_in_conferma(rr, tot):
    """nella tabella della conferma d'ordine, dopo «IMPORTO COMPLESSIVO»: le righe dello sconto"""
    if len(rr) < 5:
        return
    base, dopo = rr[4], rr[4]
    for etichetta, valore in _righe_sconto(tot):
        tr = copy.deepcopy(base)
        celle = _celle(tr)
        _imposta(_par(celle[0])[0], etichetta.upper() if not etichetta.startswith('3%') else etichetta)
        for t in celle[1].iter(qn('w:t')):
            if t.text and re.search(r'\d,\d{2}', t.text):
                t.text = re.sub(r'\d[\d.]*,\d{2}', valore.replace('- ', ''), t.text)
                if valore.startswith('- '):
                    t.text = '- ' + t.text
        dopo.addnext(tr)
        dopo = tr


def _pagina_centrata(doc, primo, ultimo):
    """mette primo..ultimo in una sezione a se' con allineamento verticale al centro
    (le foto stanno al centro della pagina, non in alto)"""
    corpo = doc.element.body
    # le proprieta' della sezione che contiene le foto: la prima sectPr che segue, o quella del corpo
    x, sect = ultimo, None
    while x is not None and sect is None:
        x = x.getnext()
        if x is not None and x.tag == qn('w:p'):
            ppr = x.find(qn('w:pPr'))
            if ppr is not None and ppr.find(qn('w:sectPr')) is not None:
                sect = ppr.find(qn('w:sectPr'))
    if sect is None:
        sect = corpo.find(qn('w:sectPr'))
    if sect is None:
        return

    def chiudi(p, centrata):
        s = copy.deepcopy(sect)
        for v in s.findall(qn('w:vAlign')) + s.findall(qn('w:type')):
            s.remove(v)
        t = s.makeelement(qn('w:type'), {qn('w:val'): 'nextPage'})
        s.insert(0, t)
        if centrata:
            va = s.makeelement(qn('w:vAlign'), {qn('w:val'): 'center'})
            # vAlign va dopo cols/formProt, prima di noEndnote/titlePg (ordine dello schema)
            dopo = [c for c in s if c.tag in (qn('w:pgSz'), qn('w:pgMar'), qn('w:paperSrc'), qn('w:pgBorders'), qn('w:lnNumType'),
                                             qn('w:pgNumType'), qn('w:cols'), qn('w:formProt'))]
            s.insert(s.index(dopo[-1]) + 1 if dopo else len(s), va)
        ppr = p.find(qn('w:pPr'))
        if ppr is None:
            ppr = p.makeelement(qn('w:pPr'), {}); p.insert(0, ppr)
        ppr.append(s)

    # fine della sezione precedente: un paragrafo vuoto subito prima del titolo delle foto
    prima = primo.makeelement(qn('w:p'), {})
    primo.addprevious(prima)
    chiudi(prima, False)
    # fine della sezione delle foto: un paragrafo vuoto dopo l'ultima tabella
    fine = ultimo.makeelement(qn('w:p'), {})
    ultimo.addnext(fine)
    chiudi(fine, True)


def genera(o, cartella_uscita, mail_consulente=''):
    """Scrive il .docx dell'offerta e il suo .offerta.json. Ritorna il percorso."""
    semaforo = verifica(o)
    rossi = [x['messaggio'] for x in semaforo if x['livello'] == 'rosso']
    if rossi and not o.get('forza'):        # v1.198.1: «Genera comunque» = decide Vincenzo, si genera anche con dati mancanti
        return {'errore': 'Prima di generare correggi: ' + '; '.join(rossi), 'semaforo': semaforo, 'forzabile': True}
    mod = modello_offerta(o.get('modello'))
    stampo = os.path.join(CARTELLA, mod['file'])
    if not os.path.exists(stampo):
        return {'errore': 'Manca lo stampo del modello «%s»' % mod['nome']}
    doc = docx.Document(stampo)
    c = o.get('cliente') or {}
    voci = [v for v in o['voci'] if (v.get('titolo') or '').strip() and not e_verifica(v)]
    # di base la voce della discarica c'e' sempre; si toglie solo se l'offerta lo dice (lavoro senza rifiuti)
    voci = [v for v in voci if not e_discarica(v)] if o.get('senzaDiscarica') else con_discarica(voci)
    # prima lavorazione sempre l'allestimento del cantiere
    voci = sorted(voci, key=lambda v: 0 if (v.get('titolo') or '').strip().upper().startswith('ALLESTIMENTO') else 1)
    voci = [v if e_discarica(v) else dict(v, fasi=[f for f in (togli_discarica(x) for x in v.get('fasi') or []) if f])
            for v in voci]
    o = dict(o, voci=voci, modello=mod['id'])
    avvisi = []
    tot = calcola(o)
    divisa = bool([p for p in (o.get('parti') or []) if (p.get('nome') or '').strip()])
    if divisa:
        righe_parti, comuni, residuo = parti_offerta(o, voci)
        # sequenza: parti comuni, poi ogni parte con le sue voci e il subtotale
        sequenza = [('testa', 'PARTI COMUNI A TUTTO IL FABBRICATO', None)] + [('voce', None, v) for v in comuni]
        if residuo < 0:
            avvisi.append('Le quote ripartite superano l’importo delle parti comuni')
        for p, vp, quota, sub in righe_parti:
            sequenza.append(('testa', nome_parte(p), None))
            sequenza += [('voce', None, v) for v in vp]
            sequenza.append(('sub', 'SUBTOTALE %s € %s + IVA%s' % ((p.get('nome') or '').strip().upper(), euro(sub),
                             (' (comprese le parti comuni per € %s)' % euro(quota)) if quota else ''), None))
    else:
        sequenza = [('voce', None, v) for v in voci]
    r = registro()
    # testi legali: scelti nell'offerta, altrimenti quelli del modello, altrimenti quelli in vigore
    vers = {t: (o.get('versioni') or {}).get(t) or (mod.get('versioni') or {}).get(t) or r['in_vigore'].get(t) for t in TIPI}
    a_segnaposto = '{{' in ''.join(t.text or '' for t in doc.element.body.iter(qn('w:t')))

    # 1. testi legali (dal fondo, i blocchi non si sovrappongono)
    escl = set(int(x) for x in (o.get('escludiClausole') or []))
    for tipo in ('privacy', 'riferimenti', 'condizioni'):
        # testo del modello stesso (es. Vins1): e' gia' nello stampo con la sua formattazione,
        # sostituirlo con il .docx della versione farebbe perdere caratteri e titoli
        if vers[tipo] and vers[tipo] == (mod.get('versioni') or {}).get(tipo) and not (tipo == 'condizioni' and escl):
            continue
        esito = _applica_modello(doc, tipo, vers[tipo], escl)
        if esito:
            avvisi.append(esito)

    el = _corpo(doc)
    nome, indirizzo = c.get('nome', '').strip(), c.get('indirizzo', '').strip()
    prot = (o.get('protocollo') or '').strip() or 'da assegnare'
    data = o.get('data') or datetime.date.today().isoformat()

    # 2. testata
    oggetto = (o.get('oggetto') or '').strip() or oggetto_automatico(voci)
    if a_segnaposto:
        cm = o.get('commerciale') or {}
        dest = o.get('destinatario') or {}
        riempi_segnaposto(doc, {
            'OGGETTO': oggetto, 'CLIENTE': nome, 'INDIRIZZO': indirizzo,
            'CLIENTE_TIPO': TIPO_CLIENTE.get((c.get('tipo') or '').lower(), ''),
            'REFERENTE': ('Amm. ' + c['amministratore'].strip()) if (c.get('amministratore') or '').strip() else None,
            'COMM_NOME': ' '.join(x for x in (cm.get('titolo'), cm.get('nome')) if x) or None,
            'COMM_RUOLO': cm.get('ruolo') or None, 'COMM_EMAIL': cm.get('email') or mail_consulente or None,
            'COMM_TEL': cm.get('telefono') or None, 'PROT': prot,
            'LUOGO': (o.get('luogo') or 'NAPOLI').upper(), 'DATA': _data_it(data),
            'DEST_NOME': dest.get('nome') or nome, 'DEST_INDIRIZZO': dest.get('indirizzo') or indirizzo})
    else:
        _testata_albert(el, o, nome, indirizzo, prot, data, voci, oggetto)
    el = _corpo(doc)
    # v3.90.13: tra il testo del titolo/oggetto e l'immagine di copertina niente righe vuote
    _ti = next((k for k, e in enumerate(el) if e.tag == qn('w:p') and _t(e).strip().upper() == 'OFFERTA ECONOMICA'), -1)
    if _ti >= 0:
        _k = _ti + 1
        while _k < len(el) and el[_k].tag == qn('w:p') and _t(el[_k]).strip():
            _k += 1                                              # riga dell'oggetto (o più righe di testo)
        while _k < len(el) and el[_k].tag == qn('w:p') and not _t(el[_k]).strip() and not el[_k].xpath('.//w:drawing|.//w:pict|.//w:br'):
            el[_k].getparent().remove(el[_k]); del el[_k]
        el = _corpo(doc)

    # 3. elenco degli interventi (tabella subito dopo la formula d'apertura)
    tabelle = [e for e in el if e.tag == qn('w:tbl')]
    elenco = tabelle[0]
    modello = _righe(elenco)[0]
    for tr in _righe(elenco):
        elenco.remove(tr)
    for tipo, testo, v in sequenza:
        if tipo == 'sub':
            continue
        tr = copy.deepcopy(modello)
        ps = _par(_celle(tr)[0])
        _imposta(ps[0], ('▸ ' + testo) if tipo == 'testa' else (('VARIANTE IN ALTERNATIVA — ' if v.get('variante') else '') + v['titolo'].upper()))
        for p in ps[1:]:
            p.getparent().remove(p)
        elenco.append(tr)

    # 4. descrizione degli interventi: la verifica preliminare resta quella dello stampo
    # la tabella con la verifica preliminare (nel modello 2 la legenda sta prima)
    desc = next((t for t in tabelle if 'Oneri di ricerca' in _t(t)), tabelle[1])
    righe = _righe(desc)
    fine_verifica = next(k for k, tr in enumerate(righe) if 'Oneri di ricerca' in _t(tr)) + 1
    vuota = righe[fine_verifica] if fine_verifica < len(righe) and not _t(righe[fine_verifica]) else None
    titolo_tr = next(tr for tr in righe[fine_verifica:] if _t(tr))
    fase_tr = righe[righe.index(titolo_tr) + 1]
    importo_tr = next(tr for tr in righe[fine_verifica:] if _t(tr).startswith('IMPORTO A CORPO'))
    if vuota is None:
        vuota = next(tr for tr in righe[fine_verifica:] if not _t(tr))
    stampi = [copy.deepcopy(t) for t in (titolo_tr, fase_tr, importo_tr, vuota)]
    for tr in righe[fine_verifica:]:
        desc.remove(tr)
    if vuota is not None and _righe(desc)[-1] is not None and _t(_righe(desc)[-1]):
        desc.append(copy.deepcopy(stampi[3]))
    for n, (tipo, testo, v) in enumerate(sequenza):
        if tipo in ('testa', 'sub'):                       # v1.182.0: intestazione della parte e subtotale
            tr = copy.deepcopy(stampi[0] if tipo == 'testa' else stampi[2])
            ps = _par(_celle(tr)[0])
            _imposta(ps[0], ('— ' + testo + ' —') if tipo == 'testa' else testo)
            [p.getparent().remove(p) for p in ps[1:]]
            desc.append(tr)
            if tipo == 'sub' and n < len(sequenza) - 1:
                desc.append(copy.deepcopy(stampi[3]))
            continue
        tr = copy.deepcopy(stampi[0])
        ps = _par(_celle(tr)[0])
        _imposta(ps[0], ('VARIANTE IN ALTERNATIVA — ' if v.get('variante') else '') + v['titolo'].upper())
        [p.getparent().remove(p) for p in ps[1:]]
        desc.append(tr)
        for f in [f for f in v.get('fasi') or [] if (f or '').strip()]:
            tr = copy.deepcopy(stampi[1])
            ps = _par(_celle(tr)[0])
            testo = f.strip()
            if testo.startswith('IN ALTERNATIVA — '):
                testo = 'IN ALTERNATIVA\n' + testo[len('IN ALTERNATIVA — '):]
            _imposta(ps[0], testo)
            [p.getparent().remove(p) for p in ps[1:]]
            desc.append(tr)
        tr = copy.deepcopy(stampi[2])
        ps = _par(_celle(tr)[0])
        _imposta(ps[0], ('IMPORTO A CORPO: pari a 0' if importo_scritto(v) == 'pari a 0'
                         else ('IMPORTO A CORPO IN ALTERNATIVA € %s+ IVA (non compreso nel totale)' if v.get('variante')
                               else 'IMPORTO A CORPO € %s+ IVA') % importo_scritto(v)))
        [p.getparent().remove(p) for p in ps[1:]]
        desc.append(tr)
        if n < len(sequenza) - 1 and not (divisa and sequenza[n + 1][0] == 'sub'):
            desc.append(copy.deepcopy(stampi[3]))

    # 5. totali dopo la tabella
    el = _corpo(doc)
    for marca, valore in (('IMPORTO TOTALE OPERE', tot['opere']), ('3% costi complessivi', tot['sicurezza']),
                          ('IMPORTO COMPLESSIVO', tot['totale'])):
        k = _trova(el, marca)
        if k >= 0 and el[k].tag == qn('w:p'):
            vecchio = ''.join(t.text or '' for t in el[k].iter(qn('w:t')))
            testo = ''.join((t.text or '') if t.tag == qn('w:t') else '\t'
                            for t in el[k].iter(qn('w:t'), qn('w:tab')))
            testo = re.sub(r'\d[\d.]*,\d{2}', euro(valore), testo, count=1) if re.search(r'\d,\d{2}', vecchio) \
                else testo
            _imposta(el[k], testo)

    if tot.get('sconto'):
        _sconto_nei_totali(el, tot)

    # 6. condizioni particolari
    for marca, chiave, predef in (('Condizione di Pagamento', 'pagamento', ''),
                                  ('Data presunta inizio lavori', 'inizio', 'Da concordarsi'),
                                  ('Durata della presente offerta', 'durata', '60 giorni dalla sua emissione;')):
        p = _paragrafo_dopo(el, marca)
        if p is not None:
            _imposta(p, (o.get(chiave) or predef).strip())

    # 7. conferma d'ordine
    tabelle = [e for e in _corpo(doc) if e.tag == qn('w:tbl')]
    conf = next(t for t in tabelle if 'CONFERMA D' in _t(t))
    for t in conf.iter(qn('w:t')):
        if t.text:
            t.text = re.sub(r'\d{2}IT\d{9}\s*-\s*\d+', prot, t.text)
            t.text = re.sub(r'\d{2}/\d{2}/\d{4}', _data_it(data), t.text)
    intest = next(t for t in tabelle if _t(t).startswith('INTESTATARIO'))
    valori = [nome, indirizzo, c.get('cf', ''), c.get('amministratore', ''), c.get('contatti', ''), c.get('pec', '')]
    for tr, val in zip(_righe(intest), valori):
        _imposta(_par(_celle(tr)[1])[0], val or '')
    riep = next(t for t in tabelle if _t(t).startswith('TIPOLOGIA INTERVENTO'))
    rr = _righe(riep)
    if divisa:
        pac = o.get('pacchetto') or {}
        col0 = (['☐ PARTI COMUNI (allestimento, ancoraggi…)'] if residuo > 0.004 else []) \
            + ['☐ ' + nome_parte(p) for p, _, _, _ in righe_parti]
        col1 = ([euro(residuo)] if residuo > 0.004 else []) + [euro(sub) for _, _, _, sub in righe_parti]
        if pac.get('attivo') and numero(pac.get('percentuale')) > 0:
            col0.append('☐ OPZIONE: TUTTE LE PARTI INSIEME (sconto %s%%)' % str(pac.get('percentuale')).replace('.', ','))
            col1.append(euro(round(tot['opere'] * (1 - numero(pac.get('percentuale')) / 100.0), 2)))
        coppie = ((0, col0), (1, col1))
    else:
        coppie = ((0, [(('VARIANTE — ' if v.get('variante') else '') + v['titolo'].upper()) for v in voci]),
                  (1, [importo_scritto(v) + (' (in alternativa)' if v.get('variante') else '') for v in voci]))
    for col, testi in coppie:
        cella = _celle(rr[1])[col]
        ps = _par(cella)
        base = ps[0]
        for p in ps:
            cella.remove(p)
        for t in testi:
            p = copy.deepcopy(base)
            _imposta(p, t + ' ')
            cella.append(p)
    for riga, valore in ((2, tot['opere']), (3, tot['sicurezza']), (4, tot['totale'])):
        if riga < len(rr):
            for t in _celle(rr[riga])[1].iter(qn('w:t')):
                if t.text and re.search(r'\d,\d{2}', t.text):
                    t.text = re.sub(r'\d[\d.]*,\d{2}', euro(valore), t.text)
    if tot.get('sconto'):
        _sconto_in_conferma(rr, tot)
    if divisa:                                             # v1.182.0: delibera per parti
        corpo = _corpo(doc)
        km = _trova(corpo, 'Modalità di pagamento')
        nota = copy.deepcopy(corpo[km] if km >= 0 else next(x for x in corpo if x.tag == qn('w:p') and _t(x).strip()))
        _imposta(nota, 'Barrare le parti deliberate. L’importo dei lavori è la somma delle parti scelte; il 3% per la sicurezza '
                       'si calcola su tale importo. Le voci indicate «in alternativa» non sono comprese.')
        riep.addnext(nota)
    if tot.get('sconto'):
        # stessa dicitura del modello di via Morghen 181, subito sotto la tabella
        corpo = _corpo(doc)
        km = _trova(corpo, 'Modalità di pagamento')
        p = copy.deepcopy(corpo[km] if km >= 0 else next(x for x in corpo if x.tag == qn('w:p') and _t(x).strip()))
        _imposta(p, 'SI PRECISA CHE SU QUESTA OFFERTA SI APPLICA UNO SCONTO, PERTANTO L\u2019IMPORTO DEI LAVORI SARA\u2019 DI '
                    '%s + 3%% + IVA.' % euro(tot['lavoriScontati']))
        for rr_ in p.iter(qn('w:r')):
            rpr = rr_.find(qn('w:rPr'))
            if rpr is None:
                rpr = rr_.makeelement(qn('w:rPr'), {}); rr_.insert(0, rpr)
            if rpr.find(qn('w:b')) is None:
                # w:b va subito dopo rStyle/rFonts (ordine dello schema), altrimenti Word rifiuta il file
                dopo = [c for c in rpr if c.tag in (qn('w:rStyle'), qn('w:rFonts'))]
                rpr.insert(rpr.index(dopo[-1]) + 1 if dopo else 0, rpr.makeelement(qn('w:b'), {}))
        riep.addnext(p)
    el = _corpo(doc)
    k = _trova(el, 'Dal sopralluogo effettuato')          # v3.84.1 descrizione dell'intervento scritta per questa offerta
    if k >= 0 and (o.get('relazione') or '').strip():
        _imposta(el[k], o['relazione'].strip())
    k = _trova(el, 'Modalità di pagamento')
    if k >= 0:
        _imposta(el[k], 'Modalità di pagamento: %s;' % (o.get('pagamento') or '').strip().rstrip(';'))
    k = _trova(el, 'Da restituirci')
    if k >= 0 and mail_consulente:
        _imposta(el[k], 'Da restituirci a mano o a mezzo mail a %s' % mail_consulente)

    # 8. proprietà del documento
    cp = doc.core_properties
    cp.author = AUTORE
    cp.last_modified_by = AUTORE
    cp.title = 'Offerta economica — %s — %s' % (nome, indirizzo)
    cp.subject = 'Offerta economica M-COM-4 · Prot. %s' % prot
    cp.comments = '%s · versioni: %s' % (FIRMA, ', '.join('%s=%s' % (t, vers[t]) for t in TIPI))
    cp.keywords = ', '.join(dict.fromkeys(v['titolo'].lower() for v in voci))[:250]   # v3.88.2: titoli unici e max 255 caratteri (offerte con parti ripetute)
    cp.created = cp.modified = datetime.datetime.now()

    os.makedirs(cartella_uscita, exist_ok=True)
    # la lavorazione che dà il nome al file: non le voci presenti in ogni offerta
    principale = next((v for v in voci if not v['titolo'].upper().startswith(('ALLESTIMENTO', 'VERIFICA PRELIMINARE'))), voci[0])
    radice = '%s_PRE_%s_%s' % (data, slug(indirizzo, 40) or slug(nome, 40), slug(principale['titolo'], 30))
    n = 1
    while os.path.exists(os.path.join(cartella_uscita, '%s_v%02d.docx' % (radice, n))):
        n += 1
    percorso = os.path.join(cartella_uscita, '%s_v%02d.docx' % (radice, n))
    foto = [f for f in (o.get('fotoSopralluogo') or []) if f.get('percorso') and os.path.exists(f['percorso'])]
    if foto:
        corpo = _corpo(doc)
        kf = _trova(corpo, 'Documentazione fotografica del sopralluogo')
        kr = _trova(corpo, 'A tale riguardo')
        kt = _trova(corpo, 'Relazione')
        if kf >= 0:                         # Vins1: il punto delle foto e' nello stampo, con il suo stile
            segna = corpo[kf]
            _inserisci_foto(doc, segna, foto, segna)
            segna.getparent().remove(segna)
        elif kr >= 0:
            _inserisci_foto(doc, corpo[kr], foto, corpo[kt] if kt >= 0 else None)
        else:
            avvisi.append('Relazione non trovata nello stampo: foto del sopralluogo non inserite')
    effetti_immagini(doc)
    doc.save(percorso)
    _unisci_media_doppie(percorso)
    registrata = dict(o, generata=datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
                      versioniUsate=vers, totali=tot, file=percorso, semaforo=semaforo)
"""Compilatore di offerte economiche (M-COM-4).

L'offerta si genera partendo da uno STAMPO, un'offerta vera esportata da Albert, così
impaginato, logo, stili, numerazioni e tabelle restano identici. Nello stampo si
sostituiscono solo le parti variabili: testata, elenco e descrizione degli interventi,
totali, condizioni particolari e conferma d'ordine.

I testi legali NON li scrive nessun modello linguistico: vengono da MODELLI VERSIONATI,
ognuno ricavato da un documento ufficiale (.docx) o incollato a mano:
  - condizioni   condizioni generali 1..21 + approvazione ex artt. 1341-1342 c.c.
  - riferimenti  riferimenti normativi sulla sicurezza dei lavori in quota
  - privacy      nota privacy breve + informativa art. 13 Reg. UE 679/16 (con le caselle)
Quando M-COM-4 cambia si importa la nuova versione, la si confronta con quella in vigore
e la si mette in vigore: le offerte già fatte ricordano la versione con cui sono nate.

Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import copy
import datetime
import time
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import threading
import uuid

import docx
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

BASE = os.path.dirname(os.path.abspath(__file__))
CARTELLA = os.path.join(BASE, 'modelli-offerta')
STAMPO = os.path.join(CARTELLA, 'stampo.docx')
VERSIONI = os.path.join(CARTELLA, 'versioni')
REGISTRO = os.path.join(CARTELLA, 'registro.json')
CICLI = os.path.abspath(os.path.join(BASE, '..', '..', '..',
                                     'knowledge-base', 'cicli-tecnici', 'cicli.json'))
AUTORE = 'Vincenzo Arch. Vignola'

# Voce sempre presente in ogni offerta, come l'allestimento del cantiere (decisione di
# Vincenzo del 2026-09-23): calo dei rifiuti e trasporto a discarica, anche a importo 0,
# che nell'offerta si scrive «pari a 0». Fasi: la prima dal modello di via Morghen 181,
# la seconda la dicitura piu' usata nelle offerte Albert (24 su 125).
VOCE_DISCARICA = 'CALO DEI RIFIUTI E TRASPORTO A DISCARICA'
FASI_DISCARICA = ['Tiro in basso dei materiali e smaltimento presso discariche autorizzate;',
                  'Smaltimento dei materiali di risulta presso le discariche autorizzate;']


# frasi di calo/smaltimento/discarica: stanno solo nella voce finale, dalle altre si tolgono
_FASE_DISCARICA = re.compile(r'^\s*(smaltimento|tiro in basso|calo|trasporto)\b[^;]*?(discaric|a rifiuto)', re.I)
_CODA_DISCARICA = [re.compile(x, re.I) for x in (
    r',?\s*con relativo carico e trasporto (in|a|presso)( una| la)? (pubblica )?discarica( autorizzata)?',
    r',?\s*e (relativo )?(carico e )?trasporto (in|a|presso)( una| la)? (pubblica )?discarica( autorizzata)?',
    r',?\s*(calo a terra e )?successivo smaltimento')]


def togli_discarica(testo):
    """'' se la fase parla solo di smaltimento, altrimenti la fase senza la coda sulla discarica"""
    t = testo or ''
    if _FASE_DISCARICA.search(t):
        return ''
    for rx in _CODA_DISCARICA:
        t = rx.sub('', t)
    return re.sub(r'\s+([;.,])', r'\1', t).strip()


def e_verifica(v):
    return (v.get('titolo') or '').strip().upper().startswith('VERIFICA PRELIMINARE')


def e_discarica(v):
    return (v.get('titolo') or '').strip().upper() == VOCE_DISCARICA


def con_discarica(voci):
    """le voci con la voce della discarica sempre presente, in fondo alle lavorazioni"""
    voci = [v for v in voci or []]
    d = next((v for v in voci if e_discarica(v)), None)
    if d is None:
        d = {'titolo': VOCE_DISCARICA, 'importo': 0, 'fasi': [FASI_DISCARICA[0]]}
    else:
        voci.remove(d)
        if not [f for f in (d.get('fasi') or []) if (f or '').strip()]:
            d = dict(d, fasi=[FASI_DISCARICA[0]])
    return voci + [d]


def oggetto_automatico(voci):
    """«Lavori in facciata: …» dalle lavorazioni vere (senza le voci presenti in ogni offerta)"""
    fisse = ('VERIFICA PRELIMINARE', 'ALLESTIMENTO', VOCE_DISCARICA)
    nomi = [v['titolo'].strip() for v in voci if not v['titolo'].strip().upper().startswith(fisse)]
    nomi = [n[:1].upper() + n[1:].lower() for n in nomi]
    return ('Lavori in facciata: ' + '; '.join(nomi)) if nomi else ''


def riferimento_commerciale(c):
    c = c or {}
    parti = [c.get('nome'), c.get('ruolo'), ('cell. ' + c['telefono']) if c.get('telefono') else '', c.get('email')]
    parti = [x for x in parti if x]
    return ('Riferimento tecnico commerciale: ' + ' · '.join(parti)) if parti else ''


def _foto_leggera(percorso, lato=1400):
    from PIL import Image, ImageOps
    with Image.open(percorso) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((lato, lato))
        buf = io.BytesIO()
        im.convert('RGB').save(buf, 'JPEG', quality=82, optimize=True)
    buf.seek(0)
    return buf


def _inserisci_foto(doc, dopo, foto, titolo_modello=None):
    """documentazione fotografica del sopralluogo subito dopo l'elemento «dopo»: un titolo e le foto,
    SEMPRE 4 per pagina (2 × 2, riquadro fisso: foto_griglia.py, v3.89.12)"""
    from docx.shared import Pt
    import foto_griglia
    tit = copy.deepcopy(titolo_modello) if titolo_modello is not None else doc.add_paragraph()._p
    _imposta(tit, 'Documentazione fotografica del sopralluogo (%d foto):' % len(foto))

    def did(d, x):
        rr = d.add_run('Foto %s%s' % (x.get('numero', ''), (' — ' + x['area']) if x.get('area') else ''))
        rr.bold, rr.font.size = True, Pt(8.5)
        testo = ' · '.join(y for y in (x.get('voce'), x.get('didascalia')) if y)
        if testo:
            rr = d.add_run('\n' + testo[:110]); rr.font.size = Pt(8)
    dopo.addnext(tit)
    con_legenda = 'LEGENDA TIPOLOGIE' not in ''.join(x.text or '' for x in doc.element.body.iter(qn('w:t'))).upper()   # la legenda occupa spazio: le foto partono dalla pagina dopo
    ultimo = foto_griglia.inserisci_dopo(tit, foto_griglia.griglia(doc, foto, did, prima_pagina_nuova=con_legenda))
    try:                                                     # v3.53.0: legenda delle aree all'inizio della documentazione fotografica
        import legenda_aree
        if 'LEGENDA TIPOLOGIE' not in ''.join(x.text or '' for x in doc.element.body.iter(qn('w:t'))).upper():
            legenda_aree.inserisci(tit)
    except Exception:
        pass
    _pagina_centrata(doc, tit, ultimo)


# ombreggiatura e contorni sfumati di tutte le immagini (scelti da Vincenzo il 2026-09-23 su
# «v06 mod 3»): ombra nera, trasparenza 60%, dimensioni 100%, sfocatura 4 pt, angolo 45°,
# distanza 3 pt; nessun alone; contorni sfumati 4 pt. 1 pt = 12700 EMU.
EFFETTI_IMMAGINE = ('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                    '<a:outerShdw blurRad="50800" dist="38100" dir="2700000" sx="100000" sy="100000" algn="tl" rotWithShape="0">'
                    '<a:srgbClr val="000000"><a:alpha val="40000"/></a:srgbClr></a:outerShdw>'
                    '<a:softEdge rad="50800"/></a:effectLst>')


def effetti_immagini(doc):
    """aggiunge (o sostituisce) gli effetti alle immagini del corpo del documento; loghi di
    intestazione e piè di pagina restano come sono"""
    from lxml import etree
    A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
    PIC = 'http://schemas.openxmlformats.org/drawingml/2006/picture'
    dopo = ('xfrm', 'custGeom', 'prstGeom', 'noFill', 'solidFill', 'gradFill', 'blipFill', 'pattFill', 'grpFill', 'ln')
    n = 0
    for sppr in doc.element.body.iter('{%s}spPr' % PIC):
        vecchio = sppr.find('{%s}effectLst' % A)
        if vecchio is not None:
            sppr.remove(vecchio)
        eff = etree.fromstring(EFFETTI_IMMAGINE)
        prima = [c for c in sppr if etree.QName(c).localname in dopo]
        sppr.insert(sppr.index(prima[-1]) + 1 if prima else 0, eff)
        n += 1
    return n


def _unisci_media_doppie(percorso):
    """lo stampo ripete lo stesso logo in ogni sezione: le immagini identiche diventano una
    sola (come fa Word quando salva), il file pesa meno della metà"""
    import zipfile
    with zipfile.ZipFile(percorso) as z:
        voci = {n: z.read(n) for n in z.namelist()}
    media = sorted(n for n in voci if n.startswith('word/media/'))
    prima, doppie = {}, {}
    for n in media:
        h = hashlib.md5(voci[n]).hexdigest()
        if h in prima:
            doppie[n] = prima[h]
        else:
            prima[h] = n
    if not doppie:
        return 0
    for n in list(voci):
        if n.endswith('.rels'):
            x = voci[n].decode('utf-8')
            for d, c in doppie.items():
                x = x.replace('media/' + d.split('/')[-1] + '"', 'media/' + c.split('/')[-1] + '"')
            voci[n] = x.encode('utf-8')
    for d in doppie:
        del voci[d]
    tmp = percorso + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in voci.items():
            z.writestr(n, b)
    os.replace(tmp, percorso)
    return len(doppie)


# ------------------------------------------------------------------ modelli (stampi)
# Si sceglie lo stampo da cui nasce l'offerta. «Vins1» (dal «v03 mod2» di Vincenzo del
# 2026-09-23) ha i segnaposto {{…}} al posto dei dati e i suoi testi legali; «albert» e'
# l'esportazione Albert del 16/09 con i marcatori storici (Cliente:, Spettabile, c/o…).
MODELLI = os.path.join(CARTELLA, 'modelli.json')


def modelli():
    d = _leggi(MODELLI, None) or {}
    el = list(d.get('modelli') or [])
    if not any(m['id'] == 'albert' for m in el):
        el.append({'id': 'albert', 'nome': 'Stampo Albert (export 16/09/2026)', 'file': 'stampo.docx', 'versioni': {},
                   'note': 'Offerta esportata da Albert: testata con i marcatori storici'})
    for m in el:                       # percorso completo: la dashboard apre e mostra il file
        m['percorso'] = os.path.join(CARTELLA, m['file'])
    return {'predefinito': d.get('predefinito') or el[0]['id'], 'modelli': el}


def modello_offerta(mid):
    d = modelli()
    return next((m for m in d['modelli'] if m['id'] == (mid or d['predefinito'])), None) or \
        next(m for m in d['modelli'] if m['id'] == d['predefinito'])


SEGNAPOSTO = re.compile(r'\{\{([A-Z_]+)\}\}')


def riempi_segnaposto(doc, valori):
    """sostituisce {{NOME}} in corpo, intestazioni e piè di pagina (anche nelle caselle di testo).
    Un valore None toglie l'intero paragrafo (es. il referente quando non c'e')."""
    radici = [doc.element.body]
    for sez in doc.sections:
        for parte in (sez.header, sez.footer):
            radici.append(parte._element)
    via = []
    for radice in radici:
        for p in list(radice.iter(qn('w:p'))):
            ts = list(p.iter(qn('w:t')))
            if not any('{{' in (t.text or '') for t in ts):
                continue
            togli = [False]

            def cambia(m):
                v = valori.get(m.group(1), '')
                if v is None:
                    togli[0] = True
                    return ''
                return str(v)
            for t in ts:
                t.text = SEGNAPOSTO.sub(cambia, t.text or '')
                t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            if togli[0]:
                via.append(p)
    for p in via:
        if p.getparent() is not None:
            p.getparent().remove(p)


TIPO_CLIENTE = {'privato': 'Privato:', 'condominio': 'Condominio:', 'amministratore': 'Amministrazione:',
                'tecnico': 'Studio tecnico:', 'avvocato': 'Studio legale:', 'impresa': 'Impresa:'}


def importo_scritto(v):
    """come si scrive l'importo di una voce: la discarica a 0 diventa «pari a 0»"""
    n = numero(v.get('importo'))
    return 'pari a 0' if n == 0 and e_discarica(v) else euro(n)
FIRMA = 'Scheda VgdV per Realized'
SOGLIA_CONTRATTO = 20000.0
_LOCK = threading.Lock()

TIPI = {
    'condizioni': 'Condizioni generali (M-COM-4)',
    'riferimenti': 'Riferimenti normativi',
    'privacy': 'Privacy e informativa art. 13',
}
R_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
MC_FALLBACK = '{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback'


# ------------------------------------------------------------------ utilità

def _t(el):
    """Testo di un paragrafo o di una tabella, senza il doppione dei box di Word."""
    if el.tag == qn('w:p'):
        return ''.join(x.text or '' for x in el.iter(qn('w:t'))
                       if not any(a.tag in (MC_FALLBACK, qn('w:txbxContent')) for a in x.iterancestors())).strip()
    return ' '.join(''.join(x.text or '' for x in c.iter(qn('w:t'))) for c in el.iter(qn('w:tc'))).strip()


def _corpo(doc):
    return [el for el in doc.element.body.iterchildren() if el.tag in (qn('w:p'), qn('w:tbl'))]


def euro(n):
    s = '{:,.2f}'.format(float(n or 0))
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')


def numero(v):
    if v in (None, ''):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace('€', '').replace(' ', '')
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return 0.0


def slug(t, n=50):
    t = (t or '').lower().translate(str.maketrans('àèéìòù', 'aeeiou'))
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:n]


def _leggi(percorso, predefinito):
    try:
        with open(percorso, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return predefinito


def _scrivi(percorso, dati):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    tmp = percorso + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
    os.replace(tmp, percorso)


# ------------------------------------------------------------ i blocchi legali

def _trova(elementi, inizia):
    for i, el in enumerate(elementi):
        if _t(el).startswith(inizia):
            return i
    return -1


def blocchi(doc):
    """Posizione dei blocchi legali nel corpo: {tipo: {parte: (da, a)}} con a esclusa."""
    el = _corpo(doc)
    out = {}
    a = _trova(el, 'CONDIZIONI GENERALI')
    b = _trova(el, 'Condizioni particolari')
    c = _trova(el, 'Ai sensi e per gli effetti di cui agli artt. 1341')
    if a >= 0 and b > a:
        out['condizioni'] = {'testo': (a, b)}
        if c >= 0:
            out['condizioni']['approvazione'] = (c, c + 1)
    a = _trova(el, 'RIFERIMENTI NORMATIVI')
    b = _trova(el, 'Rimanendo a Vostra disposizione')
    if a >= 0 and b >= a:
        out['riferimenti'] = {'testo': (a, b + 1)}
    p = _trova(el, 'Privacy :')
    i = _trova(el, 'Il Titolare del trattamento dei dati personali')
    if p >= 0 or i >= 0:
        out['privacy'] = {}
        if p >= 0:
            out['privacy']['nota'] = (p + 1, p + 2)
        if i >= 0:
            out['privacy']['informativa'] = (i, len(el))
    return out


def clausole(elementi):
    """Clausole numerate delle condizioni generali: [{n, titolo, da, a}] (indici relativi)."""
    teste = []
    for i, el in enumerate(elementi):
        t = _t(el)
        m = re.match(r'^(\d{1,2})\s*\.\s*(?!\d)(.{3,200})$', t)
        if el.tag == qn('w:p') and m and len(t) < 230:
            teste.append((i, int(m.group(1)), re.sub(r'\s+', ' ', m.group(2)).strip(' .')))
    out = []
    for k, (i, n, tit) in enumerate(teste):
        fine = teste[k + 1][0] if k + 1 < len(teste) else len(elementi)
        out.append({'n': n, 'titolo': tit, 'da': i, 'a': fine})
    return out


def _testo_blocco(doc, parti):
    el = _corpo(doc)
    righe = []
    for nome, (a, b) in parti.items():
        for x in el[a:b]:
            t = _t(x)
            if t:
                righe.append(t)
    return righe


# -------------------------------------------------------------- il registro

def registro():
    r = _leggi(REGISTRO, None)
    if not r:
        r = {'versioni': [], 'in_vigore': {}}
    return r


def _salva_registro(r):
    _scrivi(REGISTRO, r)


def _vista_versione(v, r):
    return dict(v, in_vigore=r['in_vigore'].get(v['tipo']) == v['id'])


def stato_modelli():
    r = registro()
    return {'tipi': TIPI, 'stampo': os.path.exists(STAMPO), 'stampoFonte': r.get('stampo_fonte', ''),
            'versioni': [_vista_versione(v, r) for v in sorted(r['versioni'], key=lambda v: v['importata'], reverse=True)],
            'in_vigore': r['in_vigore']}


def importa_docx(sorgente, tipi=None, codice='M-COM-4', etichetta='', valida_dal='', note='', fonte=''):
    """Ricava dal .docx le versioni dei modelli legali richiesti (tutti quelli che contiene).
    Se il testo è identico a una versione già registrata non la duplica."""
    try:
        doc = docx.Document(sorgente)
    except Exception as e:
        return {'errore': 'Il file non è un .docx leggibile: %s' % e}
    trovati = blocchi(doc)
    tipi = [t for t in (tipi or TIPI.keys()) if t in TIPI]
    mancanti = [TIPI[t] for t in tipi if t not in trovati]
    tipi = [t for t in tipi if t in trovati]
    if not tipi:
        return {'errore': 'Nel documento non ho trovato nessun blocco legale riconoscibile '
                          '(cerco «CONDIZIONI GENERALI», «RIFERIMENTI NORMATIVI», «Privacy :» e '
                          '«Il Titolare del trattamento dei dati personali»).'}
    create, uguali = [], []
    with _LOCK:
        r = registro()
        for tipo in tipi:
            righe = _testo_blocco(doc, trovati[tipo])
            impronta = hashlib.sha256('\n'.join(righe).encode('utf-8')).hexdigest()
            gia = next((v for v in r['versioni'] if v['tipo'] == tipo and v['hash'] == impronta), None)
            if gia:
                uguali.append(_vista_versione(gia, r))
                continue
            vid = '%s-%s-%s' % (tipo, datetime.date.today().strftime('%Y%m%d'), uuid.uuid4().hex[:4])
            os.makedirs(os.path.join(VERSIONI, tipo), exist_ok=True)
            dest = os.path.join(VERSIONI, tipo, vid + '.docx')
            shutil.copy2(sorgente, dest)
            v = {'id': vid, 'tipo': tipo, 'codice': codice or 'M-COM-4',
                 'etichetta': etichetta or '%s del %s' % (TIPI[tipo], datetime.date.today().isoformat()),
                 'valida_dal': valida_dal or datetime.date.today().isoformat(), 'note': note,
                 'fonte': fonte or os.path.basename(sorgente), 'origine': 'docx',
                 'importata': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
                 'hash': impronta, 'righe': len(righe), 'file': os.path.relpath(dest, CARTELLA)}
            if tipo == 'condizioni':
                a, b = trovati[tipo]['testo']
                v['clausole'] = [{'n': c['n'], 'titolo': c['titolo']} for c in clausole(_corpo(doc)[a:b])]
                ap = trovati[tipo].get('approvazione')
                v['approvazione'] = _t(_corpo(doc)[ap[0]]) if ap else ''
            r['versioni'].append(v)
            if tipo not in r['in_vigore']:
                r['in_vigore'][tipo] = vid
            create.append(_vista_versione(v, r))
        _salva_registro(r)
    return {'ok': True, 'create': create, 'uguali': uguali, 'nonTrovati': mancanti}


def importa_testo(tipo, testo, codice='M-COM-4', etichetta='', valida_dal='', note=''):
    """Versione scritta o incollata a mano. Si costruisce un .docx dallo stampo con gli stessi
    stili: «N. Titolo» diventa titolo di clausola, «- voce» un elenco, il resto paragrafi."""
    if tipo not in TIPI:
        return {'errore': 'Tipo di modello sconosciuto'}
    if not os.path.exists(STAMPO):
        return {'errore': 'Manca lo stampo: importa prima un\'offerta completa'}
    righe = [x.rstrip() for x in (testo or '').splitlines()]
    if not any(righe):
        return {'errore': 'Il testo è vuoto'}
    doc = docx.Document(STAMPO)
    pos = blocchi(doc).get(tipo)
    if not pos:
        return {'errore': 'Lo stampo non contiene il blocco %s' % TIPI[tipo]}
    # la formula di approvazione specifica ha il suo posto, accanto alle firme
    approvazione = [x for x in righe if x.strip().startswith('Ai sensi e per gli effetti di cui agli artt. 1341')]
    righe = [x for x in righe if x not in approvazione]
    if tipo == 'condizioni' and approvazione and pos.get('approvazione'):
        _imposta(_corpo(doc)[pos['approvazione'][0]], approvazione[-1].strip())
    el = _corpo(doc)
    a, b = pos['testo'] if tipo != 'privacy' else pos.get('informativa')
    esempi = el[a:b]
    titolo = next((x for x in esempi if re.match(r'^\d{1,2}\s*\.\s*\D', _t(x))), esempi[0])
    elenco = next((x for x in esempi if _t(x).startswith('-')), None)
    semplice = next((x for x in esempi if _t(x) and not re.match(r'^\d', _t(x)) and not _t(x).startswith('-')
                     and x.tag == qn('w:p') and x is not esempi[0]), esempi[-1])
    nuovi = []
    if tipo == 'condizioni':
        nuovi.append(copy.deepcopy(esempi[0]))       # «CONDIZIONI GENERALI»
        righe = [x for x in righe if x.strip().upper() != 'CONDIZIONI GENERALI']
    for riga in righe:
        if not riga.strip():
            continue
        if re.match(r'^\d{1,2}\s*\.\s*\D', riga.strip()):
            base = titolo
        elif riga.strip().startswith('-') and elenco is not None:
            base = elenco
        else:
            base = semplice
        p = copy.deepcopy(base)
        _imposta(p, riga.strip())
        nuovi.append(p)
    _sostituisci(doc, a, b, nuovi)
    tmp = os.path.join(CARTELLA, '_testo-%s.docx' % uuid.uuid4().hex[:6])
    doc.save(tmp)
    try:
        return importa_docx(tmp, [tipo], codice, etichetta, valida_dal, note, fonte='testo incollato')
    finally:
        os.remove(tmp)


def metti_in_vigore(vid):
    with _LOCK:
        r = registro()
        v = next((x for x in r['versioni'] if x['id'] == vid), None)
        if not v:
            return {'errore': 'Versione non trovata'}
        r['in_vigore'][v['tipo']] = vid
        v.setdefault('storia', []).append({'in_vigore_dal': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')})
        _salva_registro(r)
    return {'ok': True}


def testo_versione(vid):
    v = next((x for x in registro()['versioni'] if x['id'] == vid), None)
    if not v:
        return {'errore': 'Versione non trovata'}
    doc = docx.Document(os.path.join(CARTELLA, v['file']))
    parti = blocchi(doc).get(v['tipo'], {})
    return {'versione': v, 'righe': _testo_blocco(doc, parti)}


def confronta(vid, con=''):
    a = testo_versione(vid)
    if a.get('errore'):
        return a
    con = con or registro()['in_vigore'].get(a['versione']['tipo'], '')
    b = testo_versione(con) if con else {'righe': [], 'versione': {}}
    if b.get('errore'):
        return b
    diff = []
    for op in difflib.SequenceMatcher(None, b['righe'], a['righe']).get_opcodes():
        tag, i1, i2, j1, j2 = op
        if tag == 'equal':
            continue
        diff.append({'tipo': {'replace': 'modificato', 'delete': 'tolto', 'insert': 'aggiunto'}[tag],
                     'prima': b['righe'][i1:i2], 'dopo': a['righe'][j1:j2]})
    return {'nuova': a['versione'], 'vecchia': b['versione'], 'differenze': diff}


def imposta_stampo(sorgente):
    try:
        doc = docx.Document(sorgente)
    except Exception as e:
        return {'errore': 'Il file non è un .docx leggibile: %s' % e}
    trovati = blocchi(doc)
    manca = [TIPI[t] for t in TIPI if t not in trovati]
    el = _corpo(doc)
    for marca in ('Cliente:', 'Oggetto:', 'Descrizione interventi', 'Condizione di Pagamento'):
        if _trova(el, marca) < 0:
            manca.append('«%s»' % marca)
    if len([x for x in el if x.tag == qn('w:tbl')]) < 5:
        manca.append('le tabelle di interventi e conferma d\'ordine')
    if manca:
        return {'errore': 'Il documento non ha la struttura di un\'offerta completa: manca ' + ', '.join(manca)}
    with _LOCK:
        os.makedirs(CARTELLA, exist_ok=True)
        shutil.copy2(sorgente, STAMPO)
        r = registro()
        r['stampo_fonte'] = os.path.basename(sorgente)
        _salva_registro(r)
    return {'ok': True}


# --------------------------------------------------------- scrittura nel docx

def _imposta(p, testo):
    """Sostituisce il testo di un paragrafo tenendo la formattazione del primo run."""
    runs = p.findall(qn('w:r'))
    if not runs:
        r = p.makeelement(qn('w:r'), {})
        p.append(r)
        runs = [r]
    primo = runs[0]
    for r in runs[1:]:
        p.remove(r)
    for x in list(primo):
        if x.tag != qn('w:rPr'):
            primo.remove(x)
    for k, pezzo in enumerate(str(testo).split('\n')):
        if k:
            primo.append(primo.makeelement(qn('w:br'), {}))
        for j, parte in enumerate(pezzo.split('\t')):
            if j:
                primo.append(primo.makeelement(qn('w:tab'), {}))
            if parte:
                t = primo.makeelement(qn('w:t'), {})
                t.text = parte
                t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
                primo.append(t)


def _sectpr_dentro(elementi):
    for el in elementi:
        s = el.find('./' + qn('w:pPr') + '/' + qn('w:sectPr'))
        if s is not None:
            return s
    return None


def _sostituisci(doc, a, b, nuovi, sorgente=None):
    """Mette `nuovi` al posto degli elementi del corpo [a, b), conservando l'eventuale
    interruzione di sezione dello stampo e ricollegando immagini e link del documento sorgente."""
    el = _corpo(doc)
    vecchi = el[a:b]
    if not vecchi:
        return
    sezione = _sectpr_dentro(vecchi)
    if sezione is not None:
        sezione = copy.deepcopy(sezione)
    for n in nuovi:
        for s in n.findall('.//' + qn('w:sectPr')):
            s.getparent().remove(s)
        if sorgente is not None:
            _ricollega(n, sorgente, doc)
    ancora = vecchi[0]
    for n in nuovi:
        ancora.addprevious(n)
    for v in vecchi:
        v.getparent().remove(v)
    if sezione is not None and nuovi:
        ultimo = nuovi[-1]
        if ultimo.tag != qn('w:p'):
            ultimo.addnext(ultimo.makeelement(qn('w:p'), {}))
            ultimo = ultimo.getnext()
        ppr = ultimo.find(qn('w:pPr'))
        if ppr is None:
            ppr = ultimo.makeelement(qn('w:pPr'), {})
            ultimo.insert(0, ppr)
        ppr.append(sezione)


def _ricollega(el, sorgente, dest):
    for x in el.iter():
        for k, v in list(x.attrib.items()):
            if not k.startswith(R_NS) or v not in sorgente.part.rels:
                continue
            rel = sorgente.part.rels[v]
            if rel.reltype == RT.IMAGE:
                nuovo, _ = dest.part.get_or_add_image(io.BytesIO(rel.target_part.blob))
            elif rel.is_external:
                nuovo = dest.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
            else:
                continue
            x.set(k, nuovo)


def _versione_doc(vid):
    v = next((x for x in registro()['versioni'] if x['id'] == vid), None)
    if not v:
        return None, None
    return v, docx.Document(os.path.join(CARTELLA, v['file']))


def _applica_modello(doc, tipo, vid, escludi=()):
    v, src = _versione_doc(vid)
    if not v:
        return 'Versione %s non trovata: resta il testo dello stampo' % vid
    parti_src = blocchi(src).get(tipo, {})
    el_src = _corpo(src)
    # dal fondo verso l'alto, così gli indici dello stampo non si spostano
    for parte in sorted(parti_src, key=lambda p: -blocchi(doc).get(tipo, {}).get(p, (0, 0))[0]):
        pos = blocchi(doc).get(tipo, {}).get(parte)
        if not pos:
            continue
        a, b = parti_src[parte]
        nuovi = [copy.deepcopy(x) for x in el_src[a:b]]
        if parte == 'testo' and tipo == 'condizioni' and escludi:
            via = set()
            for c in clausole(nuovi):
                if c['n'] in escludi:
                    via.update(range(c['da'], c['a']))
            nuovi = [x for i, x in enumerate(nuovi) if i not in via]
        _sostituisci(doc, pos[0], pos[1], nuovi, src)
    return ''


def _paragrafo_dopo(el, marca):
    i = _trova(el, marca)
    if i < 0:
        return None
    for x in el[i + 1:]:
        if x.tag == qn('w:p') and _t(x):
            return x
    return None


def _righe(tbl):
    return tbl.findall(qn('w:tr'))


def _celle(tr):
    return tr.findall(qn('w:tc'))


def _par(tc):
    return tc.findall(qn('w:p'))


def _data_it(d):
    try:
        return datetime.date.fromisoformat(d).strftime('%d/%m/%Y')
    except Exception:
        return datetime.date.today().strftime('%d/%m/%Y')


def _norm(t):
    return re.sub(r'\s+', ' ', (t or '').lower()).strip(' ;.')


def _modello_fase(testo):
    """Una fase della libreria come espressione: gli spazi ____ accettano qualsiasi compilazione."""
    pezzi = re.split(r'_{3,}', _norm(testo))
    return re.compile('.+'.join(re.escape(x) for x in pezzi))


def sconto_attivo(o):
    sc = o.get('sconto') or {}
    return bool(sc.get('attivo')) and numero(sc.get('valore')) > 0


def lavori_scontati(o, opere):
    """importo dei lavori dopo lo sconto sul totale delle opere. Modi: percentuale,
    euro di sconto, importo finale dei lavori. Il 3% per la sicurezza si calcola poi
    su questo importo e non si sconta (come nel modello di via Morghen 181)."""
    sc = o.get('sconto') or {}
    v = numero(sc.get('valore'))
    modo = sc.get('modo') or 'percentuale'
    if modo == 'percentuale':
        return round(opere * (1 - v / 100.0), 2)
    if modo == 'euro':
        return round(opere - v, 2)
    return round(v, 2)                      # importo finale dei lavori


# ---- v1.182.0 — offerta divisa in parti (facciate, corpi, cortili, scale…), decisione di Vincenzo 06/10/2026
PRIORITA = {'urgente': 'urgente', 'programmabile': 'programmabile'}


def parti_offerta(o, voci):
    """[(parte, voci della parte, quota delle parti comuni ripartita a mano, subtotale)] e il residuo delle parti comuni.
    Le varianti (in alternativa) non entrano nei subtotali."""
    parti = [p for p in (o.get('parti') or []) if (p.get('nome') or '').strip()]
    ids = {p['id'] for p in parti}
    comuni = [v for v in voci if v.get('parte') not in ids]
    righe = []
    for p in parti:
        vp = [v for v in voci if v.get('parte') == p['id']]
        quota = round(sum(numero((v.get('ripartizione') or {}).get(p['id'])) for v in comuni if not v.get('variante')), 2)
        sub = round(sum(numero(v.get('importo')) for v in vp if not v.get('variante')) + quota, 2)
        righe.append((p, vp, quota, sub))
    tot_comuni = round(sum(numero(v.get('importo')) for v in comuni if not v.get('variante')), 2)
    residuo = round(tot_comuni - sum(r[2] for r in righe), 2)
    return righe, comuni, residuo


def nome_parte(p):
    pr = PRIORITA.get(p.get('priorita') or '')
    return (p.get('nome') or '').strip().upper() + (' — PRIORITÀ %s' % pr.upper() if pr else '')


def calcola(o):
    voci = [v for v in (o.get('voci') or []) if (v.get('titolo') or '').strip() and not v.get('variante') and not e_verifica(v)]
    opere = round(sum(numero(v.get('importo')) for v in voci), 2)
    sicurezza = round(opere * 0.03, 2)
    totale = round(opere + sicurezza, 2)
    out = {'opere': opere, 'sicurezza': sicurezza, 'totale': totale}
    base = totale
    if sconto_attivo(o):
        sc = lavori_scontati(o, opere)
        out.update(sconto=True, lavoriScontati=sc, scontoEuro=round(opere - sc, 2),
                   scontoPct=(numero((o.get('sconto') or {}).get('pctEtichetta')) or round(100 * (opere - sc) / opere, 1)) if opere else 0,   # v3.90.12: da VinSore la % dichiarata (lo sconto non tocca l'allestimento)
                   sicurezzaScontata=round(sc * 0.03, 2), totaleScontato=round(sc * 1.03, 2))
        base = out['totaleScontato']
    out.update(contratto=base >= SOGLIA_CONTRATTO, clausola=8 if base >= SOGLIA_CONTRATTO else 7)
    return out


def verifica(o):
    """Semaforo: rosso blocca la generazione, giallo avvisa, verde conferma."""
    out = []
    add = lambda liv, msg: out.append({'livello': liv, 'messaggio': msg})
    libreria = {c['titolo']: [_modello_fase(t) for f in c['fasi'] for t in [f['testo']] + f.get('altre', [])]
                for c in cicli().get('cicli', [])}
    c = o.get('cliente') or {}
    # v1.182.2: la verifica preliminare è un testo fisso dello stampo, non una voce con importo
    voci = [v for v in (o.get('voci') or []) if (v.get('titolo') or '').strip() and not e_verifica(v)]
    if not (c.get('nome') or '').strip():
        add('rosso', 'Manca il nome del cliente')
    if not (c.get('indirizzo') or '').strip():
        add('rosso', 'Manca l\'indirizzo del palazzo')
    if not voci:
        add('rosso', 'Nessuna lavorazione inserita')
    for v in voci:
        if numero(v.get('importo')) <= 0 and not e_discarica(v):
            add('rosso', '«%s»: manca l\'importo a corpo' % v['titolo'].capitalize())
        fasi = [f for f in (v.get('fasi') or []) if (f or '').strip()]
        if not fasi:
            add('rosso', '«%s»: nessuna fase descritta' % v['titolo'].capitalize())
        for f in fasi:
            if re.search(r'_{3,}', f):
                add('rosso', '«%s»: c\'è uno spazio ____ da compilare («%s…»)' % (v['titolo'].capitalize(), f[:60]))
        note = libreria.get((v.get('titolo') or '').strip().upper())
        libere = [f for f in fasi if note is not None and not any(m.fullmatch(_norm(f)) for m in note)]
        if libere:
            add('giallo', '«%s»: %d fase/i scritte a mano, non presenti nelle offerte: rileggile' %
                (v['titolo'].capitalize(), len(libere)))
    tot0 = calcola(o)
    if tot0.get('sconto'):
        if tot0['lavoriScontati'] <= 0 or tot0['lavoriScontati'] >= tot0['opere']:
            add('rosso', 'Sconto non valido: l\'importo scontato dei lavori (%s €) deve stare tra 0 e il totale delle opere (%s €)'
                % (euro(tot0['lavoriScontati']), euro(tot0['opere'])))
        else:
            add('giallo', 'Sconto attivo: %s € (%s%%). Nell\'offerta: «l\'importo dei lavori sarà di %s + 3%% + IVA»'
                % (euro(tot0['scontoEuro']), str(tot0['scontoPct']).replace('.', ','), euro(tot0['lavoriScontati'])))
    if not (o.get('pagamento') or '').strip():
        add('rosso', 'Manca la condizione di pagamento (nelle offerte resta spesso vuota: compilala)')
    else:                                                  # v3.11.0: solo la tabella aziendale o il finanziamento
        import condizioni_pagamento as _CP
        _base = tot0.get('totaleScontato', tot0.get('totale'))
        if not _CP.ammessa(o['pagamento'], _base):
            add('rosso', 'Condizione di pagamento non ammessa per %s €: scegli A, B, C della fascia oppure il finanziamento (tabella in REGOLE.json)'
                % euro(_base))
    if not (o.get('protocollo') or '').strip():
        add('giallo', 'Protocollo Albert non indicato: l\'offerta esce con «da assegnare»')
    if not (c.get('cf') or '').strip():
        add('giallo', 'Codice fiscale / P.IVA mancante nella conferma d\'ordine')
    if not (c.get('pec') or '').strip():
        add('giallo', 'PEC / codice SDI mancante nella conferma d\'ordine')
    tot = calcola(o)
    if tot['contratto']:
        add('giallo', 'Importo complessivo %s € ≥ 20.000: vale la clausola 8, serve il CONTRATTO QUADRO '
                      '(M-COM-5) entro 30 giorni dalla firma' % euro(tot['totale']))
    r = registro()
    vers = o.get('versioni') or {}
    for tipo, nome in TIPI.items():
        vid = vers.get(tipo) or r['in_vigore'].get(tipo)
        if not vid:
            add('rosso', 'Nessuna versione di «%s»: importala in Condizioni e privacy' % nome)
        elif vid != r['in_vigore'].get(tipo):
            add('giallo', '«%s»: stai usando una versione diversa da quella in vigore' % nome)
    escl = set(int(x) for x in (o.get('escludiClausole') or []))
    if escl:
        vid = vers.get('condizioni') or r['in_vigore'].get('condizioni')
        v = next((x for x in r['versioni'] if x['id'] == vid), {})
        add('giallo', 'Hai tolto le clausole %s dalle condizioni standard: l\'offerta non è più M-COM-4 integrale'
            % ', '.join(str(x) for x in sorted(escl)))
        if tot['clausola'] in escl:
            add('rosso', 'Hai tolto la clausola %d, che è proprio quella che vale per questo importo' % tot['clausola'])
        app = v.get('approvazione', '')
        citate = [n for n in escl if re.search(r'\b%d \(' % n, app)]
        if citate:
            add('rosso', 'Le clausole %s sono citate nell\'approvazione ex artt. 1341-1342 c.c.: toglierle rende '
                         'incoerente la firma specifica' % ', '.join(map(str, citate)))
    if not any(x['livello'] == 'rosso' for x in out):
        add('verde', 'Pronta: testi legali dalle versioni in vigore, cicli e importi compilati')
    return out


def _testata_albert(el, o, nome, indirizzo, prot, data, voci, oggetto):
    """testata dello stampo Albert: marcatori Cliente:, Prot., lì, Spettabile, c/o"""
    x = el[_trova(el, 'Cliente:')]
    _imposta(x, 'Cliente: %s' % nome)
    y = _paragrafo_dopo(el, 'Cliente:')
    if y is not None:
        _imposta(y, indirizzo)
        rif = riferimento_commerciale(o.get('commerciale'))
        if rif:
            z = copy.deepcopy(y); _imposta(z, rif); y.addnext(z)
    ti = next((k for k, e in enumerate(el) if e.tag == qn('w:p') and _t(e).strip().upper() == 'OFFERTA ECONOMICA'), -1)
    if oggetto and ti >= 0:
        z = copy.deepcopy(x); _imposta(z, oggetto); el[ti].addnext(z)
    if ti >= 0:                       # v3.90.13: niente righe vuote tra titolo/oggetto e immagine di copertina
        k = ti + 1
        while k < len(el) and el[k].tag == qn('w:p') and not _t(el[k]).strip() and not el[k].xpath('.//w:drawing|.//w:pict|.//w:br'):
            el[k].getparent().remove(el[k]); del el[k]
    ko = _trova(el, 'Oggetto:')
    if oggetto and ko >= 0:
        _imposta(el[ko], 'Oggetto: OFFERTA ECONOMICA — %s' % oggetto)
    _imposta(el[_trova(el, 'Prot.')], 'Prot. %s' % prot)
    i = next(k for k, e in enumerate(el) if ', lì' in _t(e))
    _imposta(el[i], '%s, lì  %s' % ((o.get('luogo') or 'NAPOLI').upper(), _data_it(data)))
    dest = o.get('destinatario') or {}
    s = _trova(el, 'Spettabile')
    dopo = [e for e in el[s + 1:s + 8] if e.tag == qn('w:p') and _t(e) and not _t(e).startswith('c/o')]
    if len(dopo) >= 2:
        _imposta(dopo[0], dest.get('nome') or nome)
        _imposta(dopo[1], dest.get('indirizzo') or indirizzo)
    k = _trova(el, 'c/o')
    if k >= 0:
        _imposta(el[k], 'c/o  %s' % (dest.get('co') or ''))


def _righe_sconto(tot):
    pct = str(tot['scontoPct']).replace('.', ',')
    return [('SCONTO APPLICATO (%s%%)' % pct, '- ' + euro(tot['scontoEuro'])),
            ('IMPORTO LAVORI SCONTATO', euro(tot['lavoriScontati'])),
            ('3% ricerca e sviluppo sicurezza sui lavori scontati', euro(tot['sicurezzaScontata'])),
            ('IMPORTO COMPLESSIVO SCONTATO', euro(tot['totaleScontato']))]


def _sconto_nei_totali(el, tot):
    """sotto «IMPORTO COMPLESSIVO» della descrizione, un paragrafo per riga (come nel «v01 mod»
    di Vincenzo): lo sconto evidenziato in giallo, il 3% sui lavori scontati piccolo e in corsivo
    come il 3% sopra. Solo l'ultimo paragrafo porta la fine sezione dell'originale: le copie senza
    sectPr, altrimenti ogni riga diventava una sezione nuova"""
    k = _trova(el, 'IMPORTO COMPLESSIVO')
    if k < 0 or el[k].tag != qn('w:p'):
        return
    p = el[k]
    rpr = next((r.find(qn('w:rPr')) for r in p.findall(qn('w:r')) if r.find(qn('w:rPr')) is not None), None)
    # formato del «3% costi complessivi…» che sta sopra (corsivo, 8 pt)
    tre = next((el[h] for h in range(k - 1, max(-1, k - 4), -1)
                if el[h].tag == qn('w:p') and _t(el[h]).startswith('3%')), None)
    rpr3 = None
    if tre is not None:
        rpr3 = next((r.find(qn('w:rPr')) for r in tre.findall(qn('w:r')) if r.find(qn('w:rPr')) is not None), None)
    ppr = p.find(qn('w:pPr'))
    sect = ppr.find(qn('w:sectPr')) if ppr is not None else None
    if sect is not None:
        ppr.remove(sect)
    righe = _righe_sconto(tot)
    dopo = p
    for i, (etichetta, valore) in enumerate(righe):
        testo = '%s\t€\t%s' % (etichetta, valore) + ('' if i == 0 else '  + IVA')
        q = p.makeelement(qn('w:p'), {})
        if ppr is not None:
            q.append(copy.deepcopy(ppr))
        base = rpr3 if (etichetta.startswith('3%') and rpr3 is not None) else rpr
        for j, parte in enumerate(testo.split('\t')):
            r = q.makeelement(qn('w:r'), {})
            x = copy.deepcopy(base) if base is not None else r.makeelement(qn('w:rPr'), {})
            if i == 0:                      # SCONTO APPLICATO: evidenziato in giallo
                for vecchio in x.findall(qn('w:highlight')):
                    x.remove(vecchio)
                x.append(x.makeelement(qn('w:highlight'), {qn('w:val'): 'yellow'}))
            r.append(x)
            if j:
                r.append(r.makeelement(qn('w:tab'), {}))
            t = r.makeelement(qn('w:t'), {'{http://www.w3.org/XML/1998/namespace}space': 'preserve'})
            t.text = parte
            r.append(t)
            q.append(r)
        dopo.addnext(q)
        dopo = q
    if sect is not None:
        qp = dopo.find(qn('w:pPr'))
        if qp is None:
            qp = dopo.makeelement(qn('w:pPr'), {}); dopo.insert(0, qp)
        rp = qp.find(qn('w:rPr'))                    # sectPr va dopo rPr nello schema
        (rp.addnext(sect) if rp is not None else qp.append(sect))


def _sconto_in_conferma(rr, tot):
    """nella tabella della conferma d'ordine, dopo «IMPORTO COMPLESSIVO»: le righe dello sconto"""
    if len(rr) < 5:
        return
    base, dopo = rr[4], rr[4]
    for etichetta, valore in _righe_sconto(tot):
        tr = copy.deepcopy(base)
        celle = _celle(tr)
        _imposta(_par(celle[0])[0], etichetta.upper() if not etichetta.startswith('3%') else etichetta)
        for t in celle[1].iter(qn('w:t')):
            if t.text and re.search(r'\d,\d{2}', t.text):
                t.text = re.sub(r'\d[\d.]*,\d{2}', valore.replace('- ', ''), t.text)
                if valore.startswith('- '):
                    t.text = '- ' + t.text
        dopo.addnext(tr)
        dopo = tr


def _pagina_centrata(doc, primo, ultimo):
    """mette primo..ultimo in una sezione a se' con allineamento verticale al centro
    (le foto stanno al centro della pagina, non in alto)"""
    corpo = doc.element.body
    # le proprieta' della sezione che contiene le foto: la prima sectPr che segue, o quella del corpo
    x, sect = ultimo, None
    while x is not None and sect is None:
        x = x.getnext()
        if x is not None and x.tag == qn('w:p'):
            ppr = x.find(qn('w:pPr'))
            if ppr is not None and ppr.find(qn('w:sectPr')) is not None:
                sect = ppr.find(qn('w:sectPr'))
    if sect is None:
        sect = corpo.find(qn('w:sectPr'))
    if sect is None:
        return

    def chiudi(p, centrata):
        s = copy.deepcopy(sect)
        for v in s.findall(qn('w:vAlign')) + s.findall(qn('w:type')):
            s.remove(v)
        t = s.makeelement(qn('w:type'), {qn('w:val'): 'nextPage'})
        s.insert(0, t)
        if centrata:
            va = s.makeelement(qn('w:vAlign'), {qn('w:val'): 'center'})
            # vAlign va dopo cols/formProt, prima di noEndnote/titlePg (ordine dello schema)
            dopo = [c for c in s if c.tag in (qn('w:pgSz'), qn('w:pgMar'), qn('w:paperSrc'), qn('w:pgBorders'), qn('w:lnNumType'),
                                             qn('w:pgNumType'), qn('w:cols'), qn('w:formProt'))]
            s.insert(s.index(dopo[-1]) + 1 if dopo else len(s), va)
        ppr = p.find(qn('w:pPr'))
        if ppr is None:
            ppr = p.makeelement(qn('w:pPr'), {}); p.insert(0, ppr)
        ppr.append(s)

    # fine della sezione precedente: un paragrafo vuoto subito prima del titolo delle foto
    prima = primo.makeelement(qn('w:p'), {})
    primo.addprevious(prima)
    chiudi(prima, False)
    # fine della sezione delle foto: un paragrafo vuoto dopo l'ultima tabella
    fine = ultimo.makeelement(qn('w:p'), {})
    ultimo.addnext(fine)
    chiudi(fine, True)


def _marca(p, tag):
    """v3.52.0 — il paragrafo diventa un campo marcato (controllo contenuto di Word) per riprendere le modifiche fatte a mano"""
    try:
        from verbale_mcom2 import marca_paragrafi
        marca_paragrafi([p], tag)
    except Exception:
        pass


CLAUSOLE_ROSSE = ('spettanza del Committente richiedente',)   # testi da evidenziare in rosso grassetto (colore delle CLAUSOLE: EE0000)


def _clausole_rosse(doc):
    from docx.shared import RGBColor
    def par(d):
        for p in d.paragraphs:
            yield p
        for t in d.tables:
            for r in t.rows:
                for c in r.cells:
                    yield from c.paragraphs
    for p in par(doc):
        if any(k in p.text for k in CLAUSOLE_ROSSE):
            for r in p.runs:
                r.font.color.rgb = RGBColor(0xEE, 0x00, 0x00)
                r.bold = True


def genera(o, cartella_uscita, mail_consulente=''):
    """Scrive il .docx dell'offerta e il suo .offerta.json. Ritorna il percorso."""
    semaforo = verifica(o)
    rossi = [x['messaggio'] for x in semaforo if x['livello'] == 'rosso']
    if rossi and not o.get('forza'):        # v1.198.1: «Genera comunque» = decide Vincenzo, si genera anche con dati mancanti
        return {'errore': 'Prima di generare correggi: ' + '; '.join(rossi), 'semaforo': semaforo, 'forzabile': True}
    mod = modello_offerta(o.get('modello'))
    stampo = os.path.join(CARTELLA, mod['file'])
    if not os.path.exists(stampo):
        return {'errore': 'Manca lo stampo del modello «%s»' % mod['nome']}
    doc = docx.Document(stampo)
    c = o.get('cliente') or {}
    voci = [v for v in o['voci'] if (v.get('titolo') or '').strip() and not e_verifica(v)]
    # di base la voce della discarica c'e' sempre; si toglie solo se l'offerta lo dice (lavoro senza rifiuti)
    voci = [v for v in voci if not e_discarica(v)] if o.get('senzaDiscarica') else con_discarica(voci)
    # prima lavorazione sempre l'allestimento del cantiere
    voci = sorted(voci, key=lambda v: 0 if (v.get('titolo') or '').strip().upper().startswith('ALLESTIMENTO') else 1)
    voci = [v if e_discarica(v) else dict(v, fasi=[f for f in (togli_discarica(x) for x in v.get('fasi') or []) if f])
            for v in voci]
    o = dict(o, voci=voci, modello=mod['id'])
    avvisi = []
    tot = calcola(o)
    divisa = bool([p for p in (o.get('parti') or []) if (p.get('nome') or '').strip()])
    if divisa:
        righe_parti, comuni, residuo = parti_offerta(o, voci)
        # sequenza: parti comuni, poi ogni parte con le sue voci e il subtotale
        sequenza = [('testa', 'PARTI COMUNI A TUTTO IL FABBRICATO', None)] + [('voce', None, v) for v in comuni]
        if residuo < 0:
            avvisi.append('Le quote ripartite superano l’importo delle parti comuni')
        for p, vp, quota, sub in righe_parti:
            sequenza.append(('testa', nome_parte(p), None))
            sequenza += [('voce', None, v) for v in vp]
            sequenza.append(('sub', 'SUBTOTALE %s € %s + IVA%s' % ((p.get('nome') or '').strip().upper(), euro(sub),
                             (' (comprese le parti comuni per € %s)' % euro(quota)) if quota else ''), None))
    else:
        sequenza = [('voce', None, v) for v in voci]
    r = registro()
    # testi legali: scelti nell'offerta, altrimenti quelli del modello, altrimenti quelli in vigore
    vers = {t: (o.get('versioni') or {}).get(t) or (mod.get('versioni') or {}).get(t) or r['in_vigore'].get(t) for t in TIPI}
    a_segnaposto = '{{' in ''.join(t.text or '' for t in doc.element.body.iter(qn('w:t')))

    # 1. testi legali (dal fondo, i blocchi non si sovrappongono)
    escl = set(int(x) for x in (o.get('escludiClausole') or []))
    for tipo in ('privacy', 'riferimenti', 'condizioni'):
        # testo del modello stesso (es. Vins1): e' gia' nello stampo con la sua formattazione,
        # sostituirlo con il .docx della versione farebbe perdere caratteri e titoli
        if vers[tipo] and vers[tipo] == (mod.get('versioni') or {}).get(tipo) and not (tipo == 'condizioni' and escl):
            continue
        esito = _applica_modello(doc, tipo, vers[tipo], escl)
        if esito:
            avvisi.append(esito)

    el = _corpo(doc)
    nome, indirizzo = c.get('nome', '').strip(), c.get('indirizzo', '').strip()
    prot = (o.get('protocollo') or '').strip() or 'da assegnare'
    data = o.get('data') or datetime.date.today().isoformat()

    # 2. testata
    oggetto = (o.get('oggetto') or '').strip() or oggetto_automatico(voci)
    if a_segnaposto:
        cm = o.get('commerciale') or {}
        dest = o.get('destinatario') or {}
        riempi_segnaposto(doc, {
            'OGGETTO': oggetto, 'CLIENTE': nome, 'INDIRIZZO': indirizzo,
            'CLIENTE_TIPO': TIPO_CLIENTE.get((c.get('tipo') or '').lower(), ''),
            'REFERENTE': ('Amm. ' + c['amministratore'].strip()) if (c.get('amministratore') or '').strip() else None,
            'COMM_NOME': ' '.join(x for x in (cm.get('titolo'), cm.get('nome')) if x) or None,
            'COMM_RUOLO': cm.get('ruolo') or None, 'COMM_EMAIL': cm.get('email') or mail_consulente or None,
            'COMM_TEL': cm.get('telefono') or None, 'PROT': prot,
            'LUOGO': (o.get('luogo') or 'NAPOLI').upper(), 'DATA': _data_it(data),
            'DEST_NOME': dest.get('nome') or nome, 'DEST_INDIRIZZO': dest.get('indirizzo') or indirizzo})
    else:
        _testata_albert(el, o, nome, indirizzo, prot, data, voci, oggetto)
    el = _corpo(doc)
    # v3.90.13: tra il testo del titolo/oggetto e l'immagine di copertina niente righe vuote
    _ti = next((k for k, e in enumerate(el) if e.tag == qn('w:p') and _t(e).strip().upper() == 'OFFERTA ECONOMICA'), -1)
    if _ti >= 0:
        _k = _ti + 1
        while _k < len(el) and el[_k].tag == qn('w:p') and _t(el[_k]).strip():
            _k += 1                                              # riga dell'oggetto (o più righe di testo)
        while _k < len(el) and el[_k].tag == qn('w:p') and not _t(el[_k]).strip() and not el[_k].xpath('.//w:drawing|.//w:pict|.//w:br'):
            el[_k].getparent().remove(el[_k]); del el[_k]
        el = _corpo(doc)

    # 3. elenco degli interventi (tabella subito dopo la formula d'apertura)
    tabelle = [e for e in el if e.tag == qn('w:tbl')]
    elenco = tabelle[0]
    modello = _righe(elenco)[0]
    for tr in _righe(elenco):
        elenco.remove(tr)
    for tipo, testo, v in sequenza:
        if tipo == 'sub':
            continue
        tr = copy.deepcopy(modello)
        ps = _par(_celle(tr)[0])
        _imposta(ps[0], ('▸ ' + testo) if tipo == 'testa' else (('VARIANTE IN ALTERNATIVA — ' if v.get('variante') else '') + v['titolo'].upper()))
        for p in ps[1:]:
            p.getparent().remove(p)
        elenco.append(tr)

    # 4. descrizione degli interventi: la verifica preliminare resta quella dello stampo
    # la tabella con la verifica preliminare (nel modello 2 la legenda sta prima)
    desc = next((t for t in tabelle if 'Oneri di ricerca' in _t(t)), tabelle[1])
    righe = _righe(desc)
    fine_verifica = next(k for k, tr in enumerate(righe) if 'Oneri di ricerca' in _t(tr)) + 1
    vuota = righe[fine_verifica] if fine_verifica < len(righe) and not _t(righe[fine_verifica]) else None
    titolo_tr = next(tr for tr in righe[fine_verifica:] if _t(tr))
    fase_tr = righe[righe.index(titolo_tr) + 1]
    importo_tr = next(tr for tr in righe[fine_verifica:] if _t(tr).startswith('IMPORTO A CORPO'))
    if vuota is None:
        vuota = next(tr for tr in righe[fine_verifica:] if not _t(tr))
    stampi = [copy.deepcopy(t) for t in (titolo_tr, fase_tr, importo_tr, vuota)]
    for tr in righe[fine_verifica:]:
        desc.remove(tr)
    if vuota is not None and _righe(desc)[-1] is not None and _t(_righe(desc)[-1]):
        desc.append(copy.deepcopy(stampi[3]))
    for n, (tipo, testo, v) in enumerate(sequenza):
        if tipo in ('testa', 'sub'):                       # v1.182.0: intestazione della parte e subtotale
            tr = copy.deepcopy(stampi[0] if tipo == 'testa' else stampi[2])
            ps = _par(_celle(tr)[0])
            _imposta(ps[0], ('— ' + testo + ' —') if tipo == 'testa' else testo)
            [p.getparent().remove(p) for p in ps[1:]]
            desc.append(tr)
            if tipo == 'sub' and n < len(sequenza) - 1:
                desc.append(copy.deepcopy(stampi[3]))
            continue
        tr = copy.deepcopy(stampi[0])
        ps = _par(_celle(tr)[0])
        _imposta(ps[0], ('VARIANTE IN ALTERNATIVA — ' if v.get('variante') else '') + v['titolo'].upper())
        [p.getparent().remove(p) for p in ps[1:]]
        vi = voci.index(v)                                  # v3.52.0: campi marcati per riprendere le modifiche dal Word
        _marca(ps[0], 'off.%d.titolo' % vi)
        desc.append(tr)
        for j, f in enumerate([f for f in v.get('fasi') or [] if (f or '').strip()]):
            tr = copy.deepcopy(stampi[1])
            ps = _par(_celle(tr)[0])
            testo = f.strip()
            if testo.startswith('IN ALTERNATIVA — '):
                testo = 'IN ALTERNATIVA\n' + testo[len('IN ALTERNATIVA — '):]
            _imposta(ps[0], testo)
            [p.getparent().remove(p) for p in ps[1:]]
            _marca(ps[0], 'off.%d.fase.%d' % (vi, j))
            desc.append(tr)
        tr = copy.deepcopy(stampi[2])
        ps = _par(_celle(tr)[0])
        _imposta(ps[0], ('IMPORTO A CORPO: pari a 0' if importo_scritto(v) == 'pari a 0'
                         else ('IMPORTO A CORPO IN ALTERNATIVA € %s+ IVA (non compreso nel totale)' if v.get('variante')
                               else 'IMPORTO A CORPO € %s+ IVA') % importo_scritto(v)))
        [p.getparent().remove(p) for p in ps[1:]]
        _marca(ps[0], 'off.%d.importo' % vi)
        desc.append(tr)
        if n < len(sequenza) - 1 and not (divisa and sequenza[n + 1][0] == 'sub'):
            desc.append(copy.deepcopy(stampi[3]))

    # 5. totali dopo la tabella
    el = _corpo(doc)
    for marca, valore in (('IMPORTO TOTALE OPERE', tot['opere']), ('3% costi complessivi', tot['sicurezza']),
                          ('IMPORTO COMPLESSIVO', tot['totale'])):
        k = _trova(el, marca)
        if k >= 0 and el[k].tag == qn('w:p'):
            vecchio = ''.join(t.text or '' for t in el[k].iter(qn('w:t')))
            testo = ''.join((t.text or '') if t.tag == qn('w:t') else '\t'
                            for t in el[k].iter(qn('w:t'), qn('w:tab')))
            testo = re.sub(r'\d[\d.]*,\d{2}', euro(valore), testo, count=1) if re.search(r'\d,\d{2}', vecchio) \
                else testo
            _imposta(el[k], testo)

    if tot.get('sconto'):
        _sconto_nei_totali(el, tot)

    # 6. condizioni particolari
    for marca, chiave, predef in (('Condizione di Pagamento', 'pagamento', ''),
                                  ('Data presunta inizio lavori', 'inizio', 'Da concordarsi'),
                                  ('Durata della presente offerta', 'durata', '60 giorni dalla sua emissione;')):
        p = _paragrafo_dopo(el, marca)
        if p is not None:
            _imposta(p, (o.get(chiave) or predef).strip())
            _marca(p, 'off.cond.' + chiave)

    # 7. conferma d'ordine
    tabelle = [e for e in _corpo(doc) if e.tag == qn('w:tbl')]
    conf = next(t for t in tabelle if 'CONFERMA D' in _t(t))
    for t in conf.iter(qn('w:t')):
        if t.text:
            t.text = re.sub(r'\d{2}IT\d{9}\s*-\s*\d+', prot, t.text)
            t.text = re.sub(r'\d{2}/\d{2}/\d{4}', _data_it(data), t.text)
    intest = next(t for t in tabelle if _t(t).startswith('INTESTATARIO'))
    valori = [nome, indirizzo, c.get('cf', ''), c.get('amministratore', ''), c.get('contatti', ''), c.get('pec', '')]
    for tr, val in zip(_righe(intest), valori):
        _imposta(_par(_celle(tr)[1])[0], val or '')
    riep = next(t for t in tabelle if _t(t).startswith('TIPOLOGIA INTERVENTO'))
    rr = _righe(riep)
    if divisa:
        pac = o.get('pacchetto') or {}
        col0 = (['☐ PARTI COMUNI (allestimento, ancoraggi…)'] if residuo > 0.004 else []) \
            + ['☐ ' + nome_parte(p) for p, _, _, _ in righe_parti]
        col1 = ([euro(residuo)] if residuo > 0.004 else []) + [euro(sub) for _, _, _, sub in righe_parti]
        if pac.get('attivo') and numero(pac.get('percentuale')) > 0:
            col0.append('☐ OPZIONE: TUTTE LE PARTI INSIEME (sconto %s%%)' % str(pac.get('percentuale')).replace('.', ','))
            col1.append(euro(round(tot['opere'] * (1 - numero(pac.get('percentuale')) / 100.0), 2)))
        coppie = ((0, col0), (1, col1))
    else:
        coppie = ((0, [(('VARIANTE — ' if v.get('variante') else '') + v['titolo'].upper()) for v in voci]),
                  (1, [importo_scritto(v) + (' (in alternativa)' if v.get('variante') else '') for v in voci]))
    for col, testi in coppie:
        cella = _celle(rr[1])[col]
        ps = _par(cella)
        base = ps[0]
        for p in ps:
            cella.remove(p)
        for t in testi:
            p = copy.deepcopy(base)
            _imposta(p, t + ' ')
            cella.append(p)
    for riga, valore in ((2, tot['opere']), (3, tot['sicurezza']), (4, tot['totale'])):
        if riga < len(rr):
            for t in _celle(rr[riga])[1].iter(qn('w:t')):
                if t.text and re.search(r'\d,\d{2}', t.text):
                    t.text = re.sub(r'\d[\d.]*,\d{2}', euro(valore), t.text)
    if tot.get('sconto'):
        _sconto_in_conferma(rr, tot)
    if divisa:                                             # v1.182.0: delibera per parti
        corpo = _corpo(doc)
        km = _trova(corpo, 'Modalità di pagamento')
        nota = copy.deepcopy(corpo[km] if km >= 0 else next(x for x in corpo if x.tag == qn('w:p') and _t(x).strip()))
        _imposta(nota, 'Barrare le parti deliberate. L’importo dei lavori è la somma delle parti scelte; il 3% per la sicurezza '
                       'si calcola su tale importo. Le voci indicate «in alternativa» non sono comprese.')
        riep.addnext(nota)
    if tot.get('sconto'):
        # stessa dicitura del modello di via Morghen 181, subito sotto la tabella
        corpo = _corpo(doc)
        km = _trova(corpo, 'Modalità di pagamento')
        p = copy.deepcopy(corpo[km] if km >= 0 else next(x for x in corpo if x.tag == qn('w:p') and _t(x).strip()))
        _imposta(p, 'SI PRECISA CHE SU QUESTA OFFERTA SI APPLICA UNO SCONTO, PERTANTO L\u2019IMPORTO DEI LAVORI SARA\u2019 DI '
                    '%s + 3%% + IVA.' % euro(tot['lavoriScontati']))
        for rr_ in p.iter(qn('w:r')):
            rpr = rr_.find(qn('w:rPr'))
            if rpr is None:
                rpr = rr_.makeelement(qn('w:rPr'), {}); rr_.insert(0, rpr)
            if rpr.find(qn('w:b')) is None:
                # w:b va subito dopo rStyle/rFonts (ordine dello schema), altrimenti Word rifiuta il file
                dopo = [c for c in rpr if c.tag in (qn('w:rStyle'), qn('w:rFonts'))]
                rpr.insert(rpr.index(dopo[-1]) + 1 if dopo else 0, rpr.makeelement(qn('w:b'), {}))
        riep.addnext(p)
    el = _corpo(doc)
    k = _trova(el, 'Dal sopralluogo effettuato')          # v3.84.1 descrizione dell'intervento scritta per questa offerta
    if k >= 0 and (o.get('relazione') or '').strip():
        _imposta(el[k], o['relazione'].strip())
    k = _trova(el, 'Modalità di pagamento')
    if k >= 0:
        _imposta(el[k], 'Modalità di pagamento: %s;' % (o.get('pagamento') or '').strip().rstrip(';'))
    k = _trova(el, 'Da restituirci')
    if k >= 0 and mail_consulente:
        _imposta(el[k], 'Da restituirci a mano o a mezzo mail a %s' % mail_consulente)

    # 8. proprietà del documento
    cp = doc.core_properties
    cp.author = AUTORE
    cp.last_modified_by = AUTORE
    cp.title = 'Offerta economica — %s — %s' % (nome, indirizzo)
    cp.subject = 'Offerta economica M-COM-4 · Prot. %s' % prot
    cp.comments = '%s · versioni: %s' % (FIRMA, ', '.join('%s=%s' % (t, vers[t]) for t in TIPI))
    cp.keywords = ', '.join(dict.fromkeys(v['titolo'].lower() for v in voci))[:250]   # v3.88.2: titoli unici e max 255 caratteri (offerte con parti ripetute)
    cp.created = cp.modified = datetime.datetime.now()

    os.makedirs(cartella_uscita, exist_ok=True)
    # la lavorazione che dà il nome al file: non le voci presenti in ogni offerta
    principale = next((v for v in voci if not v['titolo'].upper().startswith(('ALLESTIMENTO', 'VERIFICA PRELIMINARE'))), voci[0])
    radice = '%s_PRE_%s_%s' % (data, slug(indirizzo, 40) or slug(nome, 40), slug(principale['titolo'], 30))
    n = 1
    while os.path.exists(os.path.join(cartella_uscita, '%s_v%02d.docx' % (radice, n))):
        n += 1
    percorso = os.path.join(cartella_uscita, '%s_v%02d.docx' % (radice, n))
    foto = [f for f in (o.get('fotoSopralluogo') or []) if f.get('percorso') and os.path.exists(f['percorso'])]
    if foto:
        corpo = _corpo(doc)
        kf = _trova(corpo, 'Documentazione fotografica del sopralluogo')
        kr = _trova(corpo, 'A tale riguardo')
        kt = _trova(corpo, 'Relazione')
        if kf >= 0:                         # Vins1: il punto delle foto e' nello stampo, con il suo stile
            segna = corpo[kf]
            _inserisci_foto(doc, segna, foto, segna)
            segna.getparent().remove(segna)
        elif kr >= 0:
            _inserisci_foto(doc, corpo[kr], foto, corpo[kt] if kt >= 0 else None)
        else:
            avvisi.append('Relazione non trovata nello stampo: foto del sopralluogo non inserite')
    effetti_immagini(doc)
    _clausole_rosse(doc)                     # v3.66.1: clausole evidenziate in rosso come nelle offerte inviate
    doc.save(percorso)
    _unisci_media_doppie(percorso)
    registrata = dict(o, generata=datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
                      versioniUsate=vers, totali=tot, file=percorso, semaforo=semaforo)
    # oltre 20.000 € serve anche il contratto d'appalto M-COM-5, compilato dagli stessi dati
    mcom5 = None
    if tot.get('contratto'):
        try:
            import contratto_mcom5
            m5 = contratto_mcom5.genera(o, tot, voci, cartella_uscita, os.path.basename(percorso)[:-5])
            mcom5 = m5['percorso']
            avvisi += m5['avvisi']
            registrata['mcom5'] = mcom5
        except Exception as e:
            avvisi.append('M-COM-5 non generato: %s' % e)
    _scrivi(percorso[:-5] + '.offerta.json', registrata)
    return {'ok': True, 'percorso': percorso, 'totali': tot, 'avvisi': avvisi, 'semaforo': semaforo, 'mcom5': mcom5}


# i cicli di Vincenzo: aggiunti, nascosti e valori di riferimento (unita' e €/unita').
# File a parte perche' cicli.json si rigenera da estrai_cicli.py.
CICLI_MIEI = os.path.join(os.path.dirname(CICLI), 'cicli-miei.json')
UNITA = ('mq', 'ml', 'cad', 'a corpo')

def cicli():
    d = _leggi(CICLI, None) or {'offerte': 0, 'cicli': []}
    m = _leggi(CICLI_MIEI, None) or {}
    rif, nascosti = m.get('riferimenti') or {}, set(m.get('nascosti') or [])
    tutti = [dict(c, mio=False) for c in d.get('cicli') or []]
    titoli = {c['titolo'] for c in tutti}
    for c in m.get('aggiunti') or []:
        if c.get('titolo') and c['titolo'] not in titoli:
            tutti.append({'titolo': c['titolo'], 'offerte': 0, 'protocolli': [], 'note': [], 'mio': True,
                          'fasi': [{'testo': t, 'offerte': None, 'tipo': True, 'altre': [], 'protocolli': []} for t in c.get('fasi') or []]})
    # catalogo delle lavorazioni (CATALOGO-LAVORAZIONI.md): macrocategoria e sottocategoria per i cicli
    # che ci sono gia', e le lavorazioni nuove con le loro fasi
    import catalogo
    kat = catalogo.leggi()
    per_titolo = {c['titolo']: c for c in tutti}
    for x in kat.get('lavorazioni') or []:
        c = per_titolo.get(x['titolo'])
        if c is None:
            c = {'titolo': x['titolo'], 'offerte': 0, 'protocolli': [], 'note': [], 'mio': False,
                 'fasi': [{'testo': f['testo'], 'offerte': f['offerte'], 'tipo': f['tipo'], 'altre': [], 'protocolli': [],
                           'bozza': f['bozza']} for f in x['fasi']]}
            tutti.append(c)
            per_titolo[x['titolo']] = c
        c.update(macro=x['macro'], sotto=x['sotto'], catalogo=True, unitaCatalogo=x.get('unita') or '')
    for c in tutti:
        r = rif.get(c['titolo']) or {}
        c.update(unita=r.get('unita') or c.get('unitaCatalogo') or '', prezzo=r.get('prezzo') or '', nascosto=c['titolo'] in nascosti)
    # v1.159.0: la libreria dei cicli nel companybrain (24_LIBRERIA_TECNICA/Cicli/*.md) prevale: fasi, unità, macro e stato
    import cicli_lib
    per_titolo = {c['titolo']: c for c in tutti}
    for x in cicli_lib.tutti():
        c = per_titolo.get(x['titolo'])
        fasi = [{'testo': f['testo'], 'offerte': None, 'tipo': f['tipo'], 'altre': [], 'protocolli': [],
                 'materiale': f.get('materiale', ''), 'resa': f.get('resa', ''), 'consumo': f.get('consumo', '')} for f in x['fasi']]
        if c is None:
            c = {'titolo': x['titolo'], 'offerte': x['offerteAlbert'], 'protocolli': [], 'note': [], 'mio': True}
            tutti.append(c); per_titolo[x['titolo']] = c
        c.update(fasi=fasi, libreria=True, versione=x['versione'], stato=x['stato'], macro=x['macro'] or c.get('macro', ''),
                 sotto=x['sotto'] or c.get('sotto', ''), unita=x['unita'] or c.get('unita', ''), fileLibreria=x['file'],
                 gruppo=x.get('gruppo', ''), variante=x.get('variante', ''))
    if not tutti:
        return {'errore': 'Libreria dei cicli non trovata: lancia knowledge-base/cicli-tecnici/estrai_cicli.py', 'cicli': []}
    return dict(d, cicli=tutti)

def salva_cicli_miei(m):
    """dal compilatore: {aggiunti:[{titolo,fasi[]}], nascosti:[titolo], riferimenti:{titolo:{unita,prezzo}}}"""
    m = m if isinstance(m, dict) else {}
    agg = []
    for c in m.get('aggiunti') or []:
        t = str((c or {}).get('titolo') or '').strip().upper()[:120]
        if t:
            agg.append({'titolo': t, 'fasi': [str(x).strip()[:2000] for x in c.get('fasi') or [] if str(x).strip()][:30]})
    rif = {}
    for t, r in (m.get('riferimenti') or {}).items():
        u = (r or {}).get('unita') if (r or {}).get('unita') in UNITA else ''
        p = str((r or {}).get('prezzo') or '').replace(',', '.').strip()[:12]
        if u or p:
            rif[str(t)[:120]] = {'unita': u, 'prezzo': p}
    _scrivi(CICLI_MIEI, {'aggiornato': time.strftime('%Y-%m-%dT%H:%M:%S'), 'aggiunti': agg,
                         'nascosti': sorted({str(x)[:120] for x in m.get('nascosti') or []}), 'riferimenti': rif})
    return {'ok': True, 'cicli': cicli()}



# i cicli di Vincenzo: aggiunti, nascosti e valori di riferimento (unita' e €/unita').
# File a parte perche' cicli.json si rigenera da estrai_cicli.py.
CICLI_MIEI = os.path.join(os.path.dirname(CICLI), 'cicli-miei.json')
UNITA = ('mq', 'ml', 'cad', 'a corpo')

def cicli():
    d = _leggi(CICLI, None) or {'offerte': 0, 'cicli': []}
    m = _leggi(CICLI_MIEI, None) or {}
    rif, nascosti = m.get('riferimenti') or {}, set(m.get('nascosti') or [])
    tutti = [dict(c, mio=False) for c in d.get('cicli') or []]
    titoli = {c['titolo'] for c in tutti}
    for c in m.get('aggiunti') or []:
        if c.get('titolo') and c['titolo'] not in titoli:
            tutti.append({'titolo': c['titolo'], 'offerte': 0, 'protocolli': [], 'note': [], 'mio': True,
                          'fasi': [{'testo': t, 'offerte': None, 'tipo': True, 'altre': [], 'protocolli': []} for t in c.get('fasi') or []]})
    # catalogo delle lavorazioni (CATALOGO-LAVORAZIONI.md): macrocategoria e sottocategoria per i cicli
    # che ci sono gia', e le lavorazioni nuove con le loro fasi
    import catalogo
    kat = catalogo.leggi()
    per_titolo = {c['titolo']: c for c in tutti}
    for x in kat.get('lavorazioni') or []:
        c = per_titolo.get(x['titolo'])
        if c is None:
            c = {'titolo': x['titolo'], 'offerte': 0, 'protocolli': [], 'note': [], 'mio': False,
                 'fasi': [{'testo': f['testo'], 'offerte': f['offerte'], 'tipo': f['tipo'], 'altre': [], 'protocolli': [],
                           'bozza': f['bozza']} for f in x['fasi']]}
            tutti.append(c)
            per_titolo[x['titolo']] = c
        c.update(macro=x['macro'], sotto=x['sotto'], catalogo=True, unitaCatalogo=x.get('unita') or '')
    for c in tutti:
        r = rif.get(c['titolo']) or {}
        c.update(unita=r.get('unita') or c.get('unitaCatalogo') or '', prezzo=r.get('prezzo') or '', nascosto=c['titolo'] in nascosti)
    # v1.159.0: la libreria dei cicli nel companybrain (24_LIBRERIA_TECNICA/Cicli/*.md) prevale: fasi, unità, macro e stato
    import cicli_lib
    per_titolo = {c['titolo']: c for c in tutti}
    for x in cicli_lib.tutti():
        c = per_titolo.get(x['titolo'])
        fasi = [{'testo': f['testo'], 'offerte': None, 'tipo': f['tipo'], 'altre': [], 'protocolli': [],
                 'materiale': f.get('materiale', ''), 'resa': f.get('resa', ''), 'consumo': f.get('consumo', '')} for f in x['fasi']]
        if c is None:
            c = {'titolo': x['titolo'], 'offerte': x['offerteAlbert'], 'protocolli': [], 'note': [], 'mio': True}
            tutti.append(c); per_titolo[x['titolo']] = c
        c.update(fasi=fasi, libreria=True, versione=x['versione'], stato=x['stato'], macro=x['macro'] or c.get('macro', ''),
                 sotto=x['sotto'] or c.get('sotto', ''), unita=x['unita'] or c.get('unita', ''), fileLibreria=x['file'],
                 gruppo=x.get('gruppo', ''), variante=x.get('variante', ''))
    if not tutti:
        return {'errore': 'Libreria dei cicli non trovata: lancia knowledge-base/cicli-tecnici/estrai_cicli.py', 'cicli': []}
    return dict(d, cicli=tutti)

def salva_cicli_miei(m):
    """dal compilatore: {aggiunti:[{titolo,fasi[]}], nascosti:[titolo], riferimenti:{titolo:{unita,prezzo}}}"""
    m = m if isinstance(m, dict) else {}
    agg = []
    for c in m.get('aggiunti') or []:
        t = str((c or {}).get('titolo') or '').strip().upper()[:120]
        if t:
            agg.append({'titolo': t, 'fasi': [str(x).strip()[:2000] for x in c.get('fasi') or [] if str(x).strip()][:30]})
    rif = {}
    for t, r in (m.get('riferimenti') or {}).items():
        u = (r or {}).get('unita') if (r or {}).get('unita') in UNITA else ''
        p = str((r or {}).get('prezzo') or '').replace(',', '.').strip()[:12]
        if u or p:
            rif[str(t)[:120]] = {'unita': u, 'prezzo': p}
    _scrivi(CICLI_MIEI, {'aggiornato': time.strftime('%Y-%m-%dT%H:%M:%S'), 'aggiunti': agg,
                         'nascosti': sorted({str(x)[:120] for x in m.get('nascosti') or []}), 'riferimenti': rif})
    return {'ok': True, 'cicli': cicli()}
