"""VinS Realized · BATTITO verso un servizio esterno (v2.56.0, 23/12/2026). Solo Python.
Se il PC si spegne, nessun programma sul PC può avvisare. Qui è al contrario: ogni 5 minuti il 9903 dice «sono vivo» a un indirizzo
fuori dal PC (per esempio healthchecks.io); se il segnale manca, è quel servizio a scrivere a Vincenzo.
Si manda solo la richiesta all'indirizzo e, se una porta è ferma, il suo numero: mai dati di clienti o Comuni.
L'indirizzo è personale: sta in dati/battito.json sul server, non nel codice, e nelle pagine si vede solo in parte.
Uso: python3 battito.py stato"""
import datetime, json, os, socket, sys, tempfile, threading, time, urllib.parse, urllib.request
QUI = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(QUI, 'dati', 'battito.json')
OGNI = 300; PORTE = (9903, 9904, 9905)          # le tre sempre attive; 9003 e 9906 sono facoltative
STATO = {'ultimo': '', 'esito': '', 'ferme': []}; _LUCCHETTO = threading.Lock(); _SVEGLIA = threading.Event()


def indirizzo():
    try: return json.load(open(FILE, encoding='utf-8')).get('indirizzo') or ''
    except Exception: return ''


def controlla(u):
    """funzione pura: indirizzo https esterno, senza utente e password; '' = spento"""
    u = str(u or '').strip().rstrip('/')
    if not u: return ''
    p = urllib.parse.urlsplit(u); h = p.hostname or ''
    if p.scheme != 'https' or '.' not in h or p.username or p.query or p.fragment or not p.path.strip('/') or any(c.isspace() for c in u) or h.replace('.', '').isdigit():
        raise ValueError('serve l’indirizzo https completo copiato dal servizio, per esempio https://hc-ping.com/…')
    return u


def imposta(u):
    u = controlla(u); os.makedirs(os.path.dirname(FILE), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(FILE), suffix='.tmp')          # mkstemp: leggibile solo dal proprietario
    with os.fdopen(fd, 'w', encoding='utf-8') as f: json.dump({'indirizzo': u, 'dal': datetime.datetime.now().isoformat(timespec='seconds')}, f)
    os.replace(tmp, FILE); STATO.update(ultimo='', esito='', ferme=[]); _SVEGLIA.set()
    return batti() if u else {'esito': 'spento'}


def ferme(porte=PORTE):
    out = []
    for p in porte:
        for giro in range(2):                    # due tentativi: un riavvio di pochi secondi non è un guasto
            try: socket.create_connection(('127.0.0.1', p), 5).close(); break
            except OSError:
                if giro: out.append(p)
                else: time.sleep(20)
    return out


def _chiama(u, corpo=b''):
    r = urllib.request.Request(u, data=corpo, headers={'User-Agent': 'battito/1'})
    with urllib.request.urlopen(r, timeout=15) as x: return x.status


def batti(chiama=_chiama, porte=PORTE):
    u = indirizzo()
    if not u: return {'esito': 'spento'}
    with _LUCCHETTO:
        giu = ferme(porte)
        try: chiama(u + ('/fail' if giu else ''), ('Porte ferme: ' + ', '.join(map(str, giu))).encode() if giu else b''); esito = 'ok'
        except Exception as ex: esito = 'non arrivato: ' + type(ex).__name__ + ((' ' + str(ex.code)) if hasattr(ex, 'code') else '')
        STATO.update(ultimo=datetime.datetime.now().isoformat(timespec='seconds'), esito=esito, ferme=giu)
        return dict(STATO)


def stato():
    u = indirizzo(); p = urllib.parse.urlsplit(u)
    return dict(STATO, attivo=bool(u), dove=(p.hostname + '/…' + u[-4:]) if u else '')


def giro():
    time.sleep(60)
    while True:
        try: batti()
        except Exception as ex: print('[battito]', repr(ex)[:120])
        _SVEGLIA.clear(); _SVEGLIA.wait(OGNI)


if __name__ == '__main__':
    print({k: v for k, v in stato().items() if k in ('attivo', 'dove')} if sys.argv[1:2] == ['stato'] else __doc__)
