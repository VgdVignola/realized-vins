"""VinS Realized · Prove automatiche delle protezioni (v2.62.0). Dati inventati, cartella temporanea, bot spento.
    python3 -m unittest discover -s guida-tc/prove -p 'prova_*.py'
"""
import http.client, json, os, shutil, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

CODICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASA = tempfile.mkdtemp(prefix='vins-prove-'); G = os.path.join(CASA, 'guida-tc')
# il server crea cartelle accanto a sé: si prova una copia, mai il codice in uso né i suoi dati
shutil.copytree(CODICE, G, ignore=shutil.ignore_patterns('dati', 'config.json', 'output', 'node_modules', 'prove', '__pycache__', 'sessione*', '_backup'))
os.environ.update(VINS_NO_TELEGRAM='1', VINS_COPIA='1'); sys.path.insert(0, G); os.chdir(G)
import piattaforma as P
import server as S
import avviso_giri


def tearDownModule():
    os.chdir('/'); shutil.rmtree(CASA, ignore_errors=True)


def chiedi(porta, metodo, percorso, **intest):
    c = http.client.HTTPConnection('127.0.0.1', porta, timeout=20)
    c.request(metodo, percorso, body=b'{}' if metodo == 'POST' else None, headers={k.replace('_', '-'): v for k, v in intest.items()})
    r = c.getresponse(); r.read(); c.close(); return r.status


def scrivi(f, testo, minuti_fa=5):
    with open(f, 'w', encoding='utf-8') as x: x.write(testo)
    t = time.time() - minuti_fa * 60; os.utime(f, (t, t))


class Provenienza(unittest.TestCase):
    def test_regole(self):
        ok = lambda **h: P.richiesta_ok({k.replace('_', '-'): v for k, v in h.items()})
        for o in ('http://desktop-1hsp2e0:9905', 'http://localhost:9903', 'http://127.0.0.1:9906', 'http://100.82.48.120:9903', 'http://[::1]:9903'):
            self.assertTrue(ok(Host='desktop-1hsp2e0:9903', Origin=o), o)
        self.assertTrue(ok(Host='desktop-1hsp2e0:9903')); self.assertTrue(ok())
        self.assertTrue(ok(Host='pc.rete.ts.net', Origin='https://pc.rete.ts.net'))
        for h in (dict(Host='desktop-1hsp2e0:9903', Origin='https://sito.example'), dict(Host='sito.example:9903'),
                  dict(Host='sito.example:9903', Origin='http://sito.example:9903'), dict(Host='localhost', Origin='null'),
                  dict(Host='localhost', Origin='https://altro.rete.ts.net'), dict(Host='localhost', Origin='http://[rotto')):
            self.assertFalse(ok(**h), h)

    def test_porte(self):
        class H(BaseHTTPRequestHandler):
            def do_GET(self): self.send_response(200); self.send_header('Content-Length', '0'); self.end_headers()
            do_POST = do_GET
            def log_message(self, *a): pass
        for srv in (P.ServerTailnet(('127.0.0.1', 0), H), ThreadingHTTPServer(('127.0.0.1', 0), S.Gestore)):
            threading.Thread(target=srv.serve_forever, daemon=True).start(); p = srv.server_address[1]
            self.assertEqual(chiedi(p, 'GET', '/'), 200); self.assertEqual(chiedi(p, 'POST', '/api/prova', Origin='https://sito.example'), 403)
            self.assertEqual(chiedi(p, 'GET', '/', Host='sito.example'), 403)
            self.assertNotEqual(chiedi(p, 'POST', '/api/prova', Origin='http://127.0.0.1:%d' % p), 403)
            srv.shutdown(); srv.server_close()


class FileRovinati(unittest.TestCase):
    def test_copia_e_avviso(self):
        d = tempfile.mkdtemp(dir=CASA); f = os.path.join(d, 'archivio.json'); scrivi(f, '{"a": 1, "b"')
        with mock.patch.object(avviso_giri, 'segna') as segna:
            self.assertEqual(S.leggi_json(f, {}), {}); S.leggi_json(f, {}); S.scrivi_json(f, {'nuovo': 1})
            copie = [x for x in os.listdir(d) if '.rovinato-' in x]
            self.assertEqual(len(copie), 1); self.assertEqual(open(os.path.join(d, copie[0])).read(), '{"a": 1, "b"'); self.assertEqual(segna.call_count, 1)
            self.assertEqual(S.leggi_json(f, {}), {'nuovo': 1}); self.assertEqual(S.leggi_json(os.path.join(d, 'manca.json'), 5), 5)
            c = os.path.join(d, 'config.json'); scrivi(c, '{'); S.leggi_json(c, {})
            self.assertFalse([x for x in os.listdir(d) if x.startswith('config.json.')])

    def test_script_dei_giri(self):
        import archivio_atti, archivio_sicuro, quadro_comuni
        with mock.patch.object(avviso_giri, 'segna') as segna:
            os.makedirs(archivio_atti.DIR, exist_ok=True); f = os.path.join(archivio_atti.DIR, 'c_prova.json')
            scrivi(f, '{"atti": [', 0); self.assertEqual(archivio_atti.carica('c_prova')['atti'], []); self.assertEqual(segna.call_count, 0)   # in scrittura
            scrivi(f, '{"atti": ['); archivio_atti.carica('c_prova'); self.assertEqual(segna.call_count, 1)
            scrivi(os.path.join(quadro_comuni.DATI, 'x.json'), ''); self.assertEqual(quadro_comuni.j('x.json', 7), 7); self.assertEqual(segna.call_count, 2)
            self.assertEqual([os.path.basename(x)[:22] for x in archivio_sicuro.da_recuperare() if 'c_prova' in x], ['c_prova.json.rovinato-'])

    def test_stato(self):
        self.assertEqual(S.voci_protezione()[0][1], 'rosso')
        with open(os.path.join(S.DATI, 'backup-stato.json'), 'w') as f: json.dump({'quando': S.datetime.datetime.now().isoformat(timespec='seconds'), 'esito': 'ok', 'file_totali': 1200}, f)
        self.assertEqual(S.voci_protezione()[0][1], 'verde')
        scrivi(os.path.join(S.BASE, '.versione-scartata'), 'abcdef123\n')
        self.assertIn('abcdef1', S.voci_protezione()[1][2])


if __name__ == '__main__': unittest.main()
