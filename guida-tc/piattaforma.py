"""VinS Realized · Differenze tra Mac e server Linux/WSL (v2.3.0, 09/12/2026). Sul Mac tutto resta come prima.
Variabili d'ambiente utili sul server: VINS_CHROME (percorso di Chrome), VINS_BIND (0.0.0.0 per farsi raggiungere dalla tailnet),
VINS_HOST (nome o IP Tailscale del server nei link: sul PC il nome MagicDNS, es. desktop-1hsp2e0, che non cambia con la rete di WSL), VINS_NO_TELEGRAM=1 (bot spento: un solo bot alla volta tra Mac e server)."""
import os, re, sys, shutil, ipaddress
from http.server import ThreadingHTTPServer
MAC = sys.platform == 'darwin'
_CAND = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome-stable', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
CHROME = os.environ.get('VINS_CHROME') or next((p for p in _CAND if os.path.exists(p)), None) or shutil.which('google-chrome') or shutil.which('chromium') or _CAND[0]
BIND = os.environ.get('VINS_BIND', '127.0.0.1')
HOST = os.environ.get('VINS_HOST', '100.123.10.71')   # IP Tailscale del Mac (valore di prima)
TELEGRAM = not os.environ.get('VINS_NO_TELEGRAM')
_TAILNET = ipaddress.ip_network('100.64.0.0/10')


_GW = None


def gateway_wsl():
    """v2.6.2: in WSL con rete NAT le richieste dalla tailnet arrivano inoltrate da Windows (netsh portproxy sull'IP Tailscale):
    il mittente visto da Ubuntu è il gateway (Windows), non 100.x. Lo si ammette solo dentro WSL. VINS_GATEWAY_WSL=0 lo spegne."""
    global _GW
    if _GW is None:
        _GW = ''
        try:
            if os.environ.get('VINS_GATEWAY_WSL', '1') != '0' and 'microsoft' in open('/proc/sys/kernel/osrelease').read().lower():
                for r in open('/proc/net/route').read().splitlines()[1:]:
                    c = r.split()
                    if len(c) > 2 and c[1] == '00000000':
                        _GW = str(ipaddress.ip_address(bytes.fromhex(c[2])[::-1])); break
        except Exception: _GW = ''
    return _GW


def ammesso(ip):
    """Solo questo computer, la rete Tailscale e (in WSL con rete NAT) Windows che inoltra le porte della tailnet."""
    try: a = ipaddress.ip_address(ip.split('%')[0].replace('::ffff:', ''))
    except Exception: return False
    return a.is_loopback or a in _TAILNET or (bool(gateway_wsl()) and str(a) == gateway_wsl())


class ServerTailnet(ThreadingHTTPServer):
    """Come ThreadingHTTPServer, ma rifiuta chi non è in locale o nella tailnet (serve quando VINS_BIND=0.0.0.0)."""
    def verify_request(self, request, client_address): return ammesso(client_address[0])


# ---------------------------------------------------------------- v2.4.0: link nelle schede e nei PDF
# I PDF si aprono sul telefono, su un altro computer o vengono inoltrati: un link relativo («/scheda/…»),
# «127.0.0.1» o l'IP del Mac non portano da nessuna parte. Tutti gli href passano da qui prima della stampa.
_HOST_LINK = os.environ.get('VINS_HOST_LINK') or HOST
_VECCHI = re.compile(r'^https?://(?:127\.0\.0\.1|localhost|0\.0\.0\.0|\[::1\]|100\.123\.10\.71)(?::(\d+))?', re.I)
_DOMINIO = re.compile(r'^(?:www\.)?[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+(?:[:/?#]|$)', re.I)
_HREF = re.compile(r'(<a\b[^>]*?)\shref\s*=\s*(["\'])(.*?)\2', re.I | re.S)


def base(porta=9903):
    """indirizzo del server VinS raggiungibile dalla tailnet (telefono, Mac, PC), es. http://desktop-1hsp2e0:9903"""
    return 'http://%s:%s' % (_HOST_LINK, porta)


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
