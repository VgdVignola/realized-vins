"""VinS Realized · Differenze tra Mac e server Linux/WSL (v2.3.0, 09/12/2026). Sul Mac tutto resta come prima.
Variabili d'ambiente utili sul server: VINS_CHROME (percorso di Chrome), VINS_BIND (0.0.0.0 per farsi raggiungere dalla tailnet),
VINS_HOST (nome o IP Tailscale del server nei link: sul PC il nome MagicDNS, es. desktop-1hsp2e0, che non cambia con la rete di WSL), VINS_NO_TELEGRAM=1 (bot spento: un solo bot alla volta tra Mac e server)."""
import os, re, sys, shutil, ipaddress, urllib.parse
from http.server import ThreadingHTTPServer
MAC = sys.platform == 'darwin'
_CAND = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome-stable', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
CHROME = os.environ.get('VINS_CHROME') or next((p for p in _CAND if os.path.exists(p)), None) or shutil.which('google-chrome') or shutil.which('chromium') or _CAND[0]
BIND = os.environ.get('VINS_BIND', '127.0.0.1')
def _da_env_file(nome):
    """v2.23.0: i programmi lanciati a mano o dagli script (non dal servizio) non hanno le variabili di ~/vins.env: le legge da lì"""
    try:
        for r in open(os.path.expanduser('~/vins.env'), encoding='utf-8'):
            if r.strip().startswith(nome + '='): return r.split('=', 1)[1].strip().strip('"\'') or None
    except OSError: pass
    return None


# v2.23.0: il server è il PC (Tailscale desktop-1hsp2e0 / 100.82.48.120); l'IP del Mac (100.123.10.71) nei link non apre nulla quando il Mac è spento
SERVER_TAILNET = 'desktop-1hsp2e0'; SERVER_IP = '100.82.48.120'
HOST = os.environ.get('VINS_HOST') or _da_env_file('VINS_HOST') or SERVER_TAILNET
TELEGRAM = not os.environ.get('VINS_NO_TELEGRAM')
_TAILNET = ipaddress.ip_network('100.64.0.0/10')


def ammesso(ip):
    """Solo questo computer e la rete Tailscale."""
    try: a = ipaddress.ip_address(ip.split('%')[0].replace('::ffff:', ''))
    except Exception: return False
    return a.is_loopback or a in _TAILNET


# v2.62.0: un sito qualsiasi aperto nel browser di un computer della tailnet può mandare comandi a http://desktop-1hsp2e0:9903:
# l'indirizzo di chi chiama è giusto, la pagina no. Il browser dichiara la pagina di partenza in «Origin»: se è un sito esterno si rifiuta.
def _host(x):
    """nome senza porta da «nome:9903», «[::1]:9903» o «http://nome:9903»"""
    try: return (urllib.parse.urlsplit(x if '://' in x else '//' + x).hostname or '').rstrip('.').lower()
    except ValueError: return ''


def nostro(h):
    """il nome è di questo server: senza punti (desktop-1hsp2e0, localhost), indirizzo privato, o quello impostato in vins.env"""
    if not h: return False
    if h in (HOST.lower(), _HOST_LINK.lower()): return True
    try: a = ipaddress.ip_address(h)
    except ValueError: return '.' not in h or h.endswith('.localhost')
    return a.is_loopback or a.is_private or a in _TAILNET


def richiesta_ok(intest, ammesse=()):
    """False se la richiesta parte da una pagina di un altro sito, o se un sito esterno finge di essere questo server (Host estraneo).
    Chi non è un browser (script, curl, bot) non manda Origin e passa come prima."""
    ho = _host(intest.get('Host') or '')
    if ho and not nostro(ho) and not ho.endswith('.ts.net'): return False
    o = (intest.get('Origin') or '').strip()
    if not o or o in ammesse: return True
    if o == 'null': return intest.get('Sec-Fetch-Site') == 'same-origin'
    oo = _host(o)
    return nostro(oo) or (oo.endswith('.ts.net') and oo == ho)


def rifiutata(h):
    """v2.64.0: una riga nel registro del servizio (journalctl) per ogni richiesta rifiutata: porta, pagina e sito di partenza, senza parametri"""
    print('  403 porta %s %s %s da %s, host %s' % (h.server.server_address[1], h.command, urllib.parse.urlsplit(h.path).path[:80],
          _host(h.headers.get('Origin') or '') or '-', _host(h.headers.get('Host') or '') or '-'), file=sys.stderr, flush=True)


class ServerTailnet(ThreadingHTTPServer):
    """Come ThreadingHTTPServer, ma rifiuta chi non è in locale o nella tailnet (serve quando VINS_BIND=0.0.0.0)."""
    def __init__(self, indirizzo, gestore, *a, **k):
        class G(gestore):       # v2.62.0: controllo prima di do_GET/do_POST, uguale per 9003, 9904, 9905 e 9906
            def parse_request(self):
                if not super().parse_request(): return False
                if richiesta_ok(self.headers): return True
                rifiutata(self); self.send_error(403, 'Richiesta da un altro sito'); return False
        super().__init__(indirizzo, G, *a, **k)

    def verify_request(self, request, client_address): return ammesso(client_address[0])


# ---------------------------------------------------------------- v2.4.0: link nelle schede e nei PDF
# I PDF si aprono sul telefono, su un altro computer o vengono inoltrati: un link relativo («/scheda/…»),
# «127.0.0.1» o l'IP del Mac non portano da nessuna parte. Tutti gli href passano da qui prima della stampa.
_HOST_LINK = os.environ.get('VINS_HOST_LINK') or _da_env_file('VINS_HOST_LINK') or HOST
_VECCHI = re.compile(r'^https?://(?:127\.0\.0\.1|localhost|0\.0\.0\.0|\[::1\]|100\.123\.10\.71)(?::(\d+))?', re.I)
_DOMINIO = re.compile(r'^(?:www\.)?[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+(?:[:/?#]|$)', re.I)
_HREF = re.compile(r'(<a\b[^>]*?)\shref\s*=\s*(["\'])(.*?)\2', re.I | re.S)


def base(porta=9903):
    """indirizzo del server VinS raggiungibile dalla tailnet (telefono, Mac, PC), es. http://desktop-1hsp2e0:9903"""
    return 'http://%s:%s' % (_HOST_LINK, porta)


def base_telegram(porta=9903):
    """v2.68.0: come base(), ma per i pulsanti con link di Telegram, che rifiutano i nomi senza punti (desktop-1hsp2e0): lì serve l'IP Tailscale"""
    return 'http://%s:%s' % (SERVER_IP, porta) if _HOST_LINK == SERVER_TAILNET else base(porta)


def link_assoluto(u, porta=9903):
    """link valido anche fuori dal browser che l'ha generato; '' se non può funzionare (percorso locale, '#', vuoto)"""
    u = (u or '').strip()
    if not u or u in ('#', '-', '—') or u.lower().startswith(('javascript:', 'file:', 'data:')): return ''
    if u.startswith('#') or u.lower().startswith(('mailto:', 'tel:', 'sms:')): return u
    m = _VECCHI.match(u)
    if m: return base(m.group(1) or porta) + u[m.end():]
    if u.lower().startswith(('http://', 'https://')): return u
    if u.startswith('//'): return 'https:' + u
    if u.startswith('/') and not re.match(r'^/(Users|home|mnt|tmp|var|Volumes|private)/', u): return base(porta) + u
    if _DOMINIO.match(u): return 'https://' + u
    return ''


def sistema_link(h, porta=9903):
    """corregge tutti gli href di una pagina prima della stampa in PDF; i link che non possono funzionare diventano testo"""
    ids = set(re.findall(r'\bid\s*=\s*["\']?([^"\'\s>]+)', h))
    def f(m):
        q = m.group(2); n = link_assoluto(m.group(3).replace('&amp;', '&'), porta)
        if n.startswith('#') and n[1:] not in ids: n = ''
        if not n: return m.group(1)
        return '%s href=%s%s%s' % (m.group(1), q, n.replace('&', '&amp;').replace(q, '%22' if q == '"' else '%27'), q)
    return _HREF.sub(f, h)
