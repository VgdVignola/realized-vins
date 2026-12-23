"""Copia di prova del codice, usata da tutte le prove: mai il codice in uso né i suoi dati. Bot spento."""
import atexit, os, shutil, sys, tempfile

CODICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASA = tempfile.mkdtemp(prefix='vins-prove-'); G = os.path.join(CASA, 'guida-tc')
# il server crea cartelle accanto a sé: si prova una copia, mai il codice in uso né i suoi dati
shutil.copytree(CODICE, G, ignore=shutil.ignore_patterns('dati', 'config.json', 'output', 'node_modules', 'prove', '__pycache__', 'sessione*', '_backup'))
os.environ.update(VINS_NO_TELEGRAM='1', VINS_COPIA='1'); sys.path.insert(0, G); os.chdir(G)
os.makedirs(os.path.join(G, 'dati'), exist_ok=True); sys.dont_write_bytecode = True


@atexit.register
def _pulisci(): os.chdir('/'); shutil.rmtree(CASA, ignore_errors=True)
