"""VinS Realized · Stato di acquisto di un Comune: Consip (attuale/passato), salvaguardia (confermata/probabile), libero mercato, e se i dati bastano.
Regole (decise da Vincenzo il 24/11/2026):
- «salvaguardia» = stato, non accusa: la causa (mancato pagamento, gara scaduta o deserta) sta nella scheda, mai nella legenda.
- confermata = c'è un atto/CIG/nota che lo dice; probabile = nessun CIG energia + buco nei pagamenti: da verificare.
- Consip attuale = ultimo CIG in convenzione del 2025 in poi (o scadenza stimata futura) [IPOTESI]; passato = prima.
- asterisco (dati parziali) = non abbiamo letto albo pretorio/archivio a sufficienza per dire in quale caso sta."""
import json, os, re, time
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
_SALV = re.compile(r'salvaguardia|ultima istanza', re.I)
_C = {}
# centrali di committenza riconoscibili dal testo del CIG (oggetto / centro di costo); senza nome resta «convenzione, centrale non indicata»
CENTRALI = [('Consip', re.compile(r'consip', re.I)), ('So.Re.Sa. (Campania)', re.compile(r'so\.?\s?re\.?\s?sa\b|soresa', re.I)),
            ('Intercent-ER (Emilia-Romagna)', re.compile(r'intercent', re.I)), ('START / Regione Toscana', re.compile(r'\bstart\b.{0,40}toscana|soggetto aggregatore.{0,30}toscana', re.I)),
            ('Umbria Salute e Servizi / Regione Umbria', re.compile(r'umbria salute|punto zero|soggetto aggregatore.{0,30}umbria', re.I)),
            ('InnovaPuglia / EmPULIA', re.compile(r'innovapuglia|empulia', re.I)), ('ARIC (Abruzzo)', re.compile(r'\baric\b', re.I))]

def _j(n, d):
    try: return json.load(open(os.path.join(DATI, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, n), d)
    except Exception: return d

def _carica():
    t = os.path.getmtime(os.path.join(DATI, 'allerta-pagamenti.json')) if os.path.exists(os.path.join(DATI, 'allerta-pagamenti.json')) else 0
    if _C.get('t') == t: return _C
    al = {}
    for a in _j('allerta-pagamenti.json', []):
        if str(a.get('tipo', '')).startswith('buco_pagamento'): al[a['ipa']] = a
    _C.update(t=t, allerta=al); return _C

def _pilota(ipa):
    import fornitori_pod; return fornitori_pod.pilota(ipa)

def stato(e, ipa, canale):
    """e = riga energia-comuni; canale = esito di canale_acquisto.profilo. Restituisce consip, salv, dati, perche."""
    adesso = time.strftime('%Y-%m-%d'); perche = []
    L = (e or {}).get('contratti') or []
    ee = [c for c in L if c.get('categoria') == 'Fornitura energia elettrica'] or L
    cv = [c for c in ee if c.get('consip') or c.get('accordoQuadro') or 'ACCORDO QUADRO' in str(c.get('procedura', ''))]
    consip = 'no'
    if cv:
        ult = max(cv, key=lambda c: c.get('data') or '')
        fut = (ult.get('scadenzaStimata') or '') >= adesso and ult.get('scadenzaStimata')
        consip = 'attuale' if (fut or (ult.get('data') or '') >= '2025-01-01') else 'passato'
        cen = next((n for n, rx in CENTRALI if any(rx.search(str(c.get('oggetto', '')) + ' ' + str(c.get('centroCosto', ''))) for c in cv)), '')
        perche.append('Convenzione %s (%s): CIG %s del %s' % (consip, cen or 'Consip o centrale regionale: non indicata nel CIG', ult.get('cig', ''), ult.get('data', '')))
    sv = [c for c in L if _SALV.search(json.dumps(c, ensure_ascii=False))]
    P = _pilota(ipa); albo_letto = bool(P and not P.get('errore') and (P.get('n_atti_letti') or 0) > 0)
    if P:
        for lista in (P.get('fornitori') or {}).values():
            for f in lista or []:
                if _SALV.search(json.dumps(f, ensure_ascii=False)): sv.append(f)
    nota = [n for n in (e or {}).get('note', []) if _SALV.search(str(n))]
    salv = 'no'
    if sv or nota:
        salv = 'confermata'; perche.append('Salvaguardia: ' + ('CIG %s del %s' % (sv[0].get('cig', ''), sv[0].get('data', '')) if sv and sv[0].get('cig') else 'atto o nota trovati'))
    elif canale == 'nessuno' and ipa in _carica()['allerta']:
        salv = 'probabile'; perche.append('Salvaguardia probabile: nessun CIG sull’energia 2023–25 e buco nei pagamenti (%s)' % _carica()['allerta'][ipa].get('dettaglio', '')[:120])
    # dati sufficienti? chi ha un riscontro positivo (confermato) è a posto; chi risulta «libero» o «probabile» ha bisogno di albo/archivio letto
    parziale = False
    if consip == 'no' and salv != 'confermata' and not albo_letto: parziale = True
    if salv == 'probabile' and not albo_letto: parziale = True
    if not L and not albo_letto: parziale = True
    if parziale: perche.append('* Dati parziali: albo pretorio/archivio non letti a sufficienza, non si può dire con certezza in quale caso sta.')
    return {'centrale': (cen if cv else ''), 'consip': consip, 'salv': salv, 'parziale': parziale, 'albo': albo_letto, 'perche': perche,
            'libero': consip == 'no' and salv == 'no'}
