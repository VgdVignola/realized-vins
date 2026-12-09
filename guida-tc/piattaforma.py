"""VinS Realized · Differenze tra Mac e server Linux/WSL (v2.3.0, 09/12/2026). Sul Mac tutto resta come prima.
Variabili d'ambiente utili sul server: VINS_CHROME (percorso di Chrome), VINS_BIND (0.0.0.0 per farsi raggiungere dalla tailnet),
VINS_HOST (nome o IP Tailscale del server nei link), VINS_NO_TELEGRAM=1 (bot spento: un solo bot alla volta tra Mac e server)."""
import os, sys, shutil, ipaddress
from http.server import ThreadingHTTPServer
MAC = sys.platform == 'darwin'
_CAND = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome-stable', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
CHROME = os.environ.get('VINS_CHROME') or next((p for p in _CAND if os.path.exists(p)), None) or shutil.which('google-chrome') or shutil.which('chromium') or _CAND[0]
BIND = os.environ.get('VINS_BIND', '127.0.0.1')
HOST = os.environ.get('VINS_HOST', '100.123.10.71')   # IP Tailscale del Mac (valore di prima)
TELEGRAM = not os.environ.get('VINS_NO_TELEGRAM')
_TAILNET = ipaddress.ip_network('100.64.0.0/10')


def ammesso(ip):
    """Solo questo computer e la rete Tailscale."""
    try: a = ipaddress.ip_address(ip.split('%')[0].replace('::ffff:', ''))
    except Exception: return False
    return a.is_loopback or a in _TAILNET


class ServerTailnet(ThreadingHTTPServer):
    """Come ThreadingHTTPServer, ma rifiuta chi non è in locale o nella tailnet (serve quando VINS_BIND=0.0.0.0)."""
    def verify_request(self, request, client_address): return ammesso(client_address[0])
