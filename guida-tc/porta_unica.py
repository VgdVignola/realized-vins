"""v2.49.0 — Un indirizzo solo: il 9903 passa le richieste agli altri strumenti.

    http://<server>:9903/fatture/...   -> porta 9003 (fatture energia e confronto offerte)
    http://<server>:9903/radar/...     -> porta 9905 (radar gare)
    http://<server>:9903/excel/...     -> porta 9906 (Excel dei Comuni)
    http://<server>:9903/libreria/...  -> porta 9904 (avanzamento libreria atti)

I programmi dietro restano separati (se uno si blocca gli altri restano su) e le vecchie porte
continuano a funzionare. Le pagine di quei programmi usano indirizzi che iniziano con «/»
(es. '/api/stato'): nelle risposte HTML e JavaScript si aggiunge davanti il prefisso giusto,
così i pulsanti funzionano anche passando dal 9903.
"""
import re
import http.client

PREFISSI = {'/fatture': 9003, '/radar': 9905, '/excel': 9906, '/libreria': 9904}
TIMEOUT = 300          # alcune elaborazioni del 9003 (estrazione, LibreOffice) sono lente
_TESTO = ('text/html', 'javascript', 'text/css')
# '/qualcosa' dopo una virgoletta, un apice inverso o url( : è un indirizzo del programma dietro
# (non dopo / o \ : lì è un'espressione regolare, es. .replace(/'/g, ...);
#  non dopo + : è attaccato a un altro indirizzo, es. U9903+'/scheda/')
_ASSOLUTO = re.compile(r'''(?<![/\\+])(?<!\+ )(["'`]|url\()/(?=[A-Za-z_?.])''')
_RADICE = re.compile(r'''((?:href|action)=["'])/(["'])''')
_SALTA_INTESTAZIONI = {'connection', 'keep-alive', 'transfer-encoding', 'te', 'trailer', 'upgrade',
                       'proxy-authorization', 'proxy-authenticate', 'host', 'content-length',
                       'origin'}       # v2.62.0: la provenienza l'ha già controllata il 9903


def trova(percorso):
    """('/fatture', 9003, '/api/stato?x=1') se il percorso va inoltrato, altrimenti None"""
    for pre, porta in PREFISSI.items():
        if percorso == pre or percorso.startswith(pre + '/') or percorso.startswith(pre + '?'):
            resto = percorso[len(pre):] or '/'
            if resto.startswith('?'): resto = '/' + resto
            return pre, porta, resto
    return None


def riscrivi(testo, pre):
    """aggiunge il prefisso agli indirizzi assoluti; non tocca quelli che già lo hanno"""
    testo = _ASSOLUTO.sub(lambda m: m.group(1) + pre + '/', testo).replace(pre + pre + '/', pre + '/')
    return _RADICE.sub(lambda m: m.group(1) + pre + '/' + m.group(2), testo)     # href="/" = pagina iniziale dello strumento


def inoltra(h, metodo):
    """h = il gestore della richiesta del 9903. Ritorna True se la richiesta era per un altro strumento."""
    t = trova(h.path)
    if not t: return False
    pre, porta, resto = t
    if h.path == pre:                       # /fatture -> /fatture/ (così i link relativi funzionano)
        h.send_response(301); h.send_header('Location', pre + '/'); h.send_header('Content-Length', '0'); h.end_headers()
        return True
    corpo = None
    n = int(h.headers.get('Content-Length', 0) or 0)
    if n: corpo = h.rfile.read(n)
    intest = {k: v for k, v in h.headers.items() if k.lower() not in _SALTA_INTESTAZIONI}
    intest['Accept-Encoding'] = 'identity'  # niente compressione: serve leggere il testo per riscriverlo
    intest['X-Forwarded-Prefix'] = pre
    try:
        c = http.client.HTTPConnection('127.0.0.1', porta, timeout=TIMEOUT)
        c.request(metodo, resto, body=corpo, headers=intest)
        r = c.getresponse()
        dati = r.read()
    except Exception as ex:
        msg = ('<!doctype html><meta charset="utf-8"><body style="font:16px system-ui;background:#fff;color:#111;padding:30px">'
               '<h2>Lo strumento non risponde</h2><p>%s (porta %d) non è raggiungibile: %s</p>'
               '<p><a href="/">Torna al 9903</a></p>' % (pre[1:], porta, type(ex).__name__)).encode('utf-8')
        h.send_response(502); h.send_header('Content-Type', 'text/html; charset=utf-8')
        h.send_header('Content-Length', str(len(msg))); h.end_headers(); h.wfile.write(msg)
        return True
    tipo = r.getheader('Content-Type', '') or ''
    if dati and any(x in tipo for x in _TESTO):
        cs = 'utf-8'
        m = re.search(r'charset=([\w-]+)', tipo)
        if m: cs = m.group(1)
        try: dati = riscrivi(dati.decode(cs), pre).encode(cs)
        except (UnicodeDecodeError, LookupError): pass
    h.send_response(r.status)
    for k, v in r.getheaders():
        kl = k.lower()
        if kl in _SALTA_INTESTAZIONI or kl == 'content-encoding': continue
        if kl == 'location' and v.startswith('/') and not v.startswith('//') and not v.startswith(pre + '/'):
            v = pre + v
        h.send_header(k, v)
    h.send_header('Content-Length', str(len(dati)))
    h.end_headers()
    if metodo != 'HEAD': h.wfile.write(dati)
    return True
