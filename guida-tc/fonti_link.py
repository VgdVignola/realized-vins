"""VinS Realized · LINK ALLE FONTI (22/11/2026). Ogni dato estratto è cliccabile e porta alla fonte per vederlo com'è oggi.
Link DIRETTI verificati il 22/11/2026: pagina ANAC del singolo CIG, sito del Comune, convenzioni Consip.
Dove la fonte non ha un indirizzo per singolo Comune (Indice PA, SIOPE, ANAC per ente, OpenCUP, Ministero dell'Interno) si usa il portale + la CHIAVE DA CERCARE (CF, codice IPA, CUP).
Nota: il vecchio indirizzo diretto di Indice PA (…/risultati?codiceIpa=) oggi dà 404 e non va più usato."""
import html as H
PORTALI = {
    'ipa': 'https://www.indicepa.gov.it/ipa-portale/consultazione/indirizzo-sede/ricerca-ente',
    'siope': 'https://www.siope.it/Siope/',
    'anac': 'https://dati.anticorruzione.it/opendata/dataset',
    'qualificazione': 'https://portale-servizi.anticorruzione.it/qualificazione',
    'opencup': 'https://www.opencup.gov.it/',
    'consip': 'https://www.acquistinretepa.it/opencms/opencms/vetrina_iniziative.html',
    'interno': 'https://dait.interno.gov.it/elezioni/open-data/amministratori-locali-in-carica'}
NOMI = {'ipa': 'Indice PA', 'siope': 'SIOPE', 'anac': 'ANAC', 'qualificazione': 'ANAC qualificazione', 'opencup': 'OpenCUP', 'consip': 'Consip', 'interno': 'Ministero dell’Interno', 'cig': 'ANAC (CIG)', 'sito': 'sito del Comune'}
def link(tipo, c, cig=None, cup=None):
    """→ (url, chiave_da_cercare). c = dizionario del Comune (cf, ipa, nome, sito)."""
    cf = (c.get('cf') or '').zfill(11) if c.get('cf') else ''
    if tipo == 'cig' and cig: return 'https://dettaglio-cig.anticorruzione.it/cig/' + cig, ''
    if tipo == 'sito': return (c.get('sito') or ''), ''
    if tipo == 'ipa': return PORTALI['ipa'], 'Codice IPA: ' + str(c.get('ipa', ''))
    if tipo == 'siope': return PORTALI['siope'], 'Ente: ' + str(c.get('nome', '')) + (', CF ' + cf if cf else '')
    if tipo in ('anac', 'qualificazione'): return PORTALI[tipo], ('CF ' + cf) if cf else str(c.get('nome', ''))
    if tipo == 'opencup': return PORTALI['opencup'], ('CUP ' + cup) if cup else (('CF ' + cf) if cf else '')
    if tipo == 'interno': return PORTALI['interno'], 'Comune: ' + str(c.get('nome', ''))
    if tipo == 'consip': return PORTALI['consip'], ''
    return '', ''
def a(testo, tipo, c, mostra=True, **k):
    """HTML Telegram: il dato stesso è il link; senza link diretto si aggiunge la chiave da cercare tra parentesi"""
    u, ch = link(tipo, c, **k); t = H.escape(str(testo))
    if not u: return t
    return '<a href="%s">%s</a>' % (H.escape(u, quote=True), t) + (' <i>(cerca %s)</i>' % H.escape(ch) if (ch and mostra) else '')
def ah(testo, tipo, c, **k):
    """HTML per le pagine: dato cliccabile, chiave nel tooltip"""
    u, ch = link(tipo, c, **k); t = H.escape(str(testo))
    return t if not u else '<a href="%s" target="_blank" title="%s">%s</a>' % (H.escape(u, quote=True), H.escape(('Fonte: ' + NOMI.get(tipo, tipo)) + ((' · cerca ' + ch) if ch else '')), t)
