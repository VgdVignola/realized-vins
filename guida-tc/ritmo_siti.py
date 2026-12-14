"""VinS Realized · Ritmo per sito (v2.1.0, 08/12/2026): pausa minima tra due richieste allo stesso sito, valida tra tutti i processi,
e stop automatico di 60 minuti dopo un 403 (il sito ci ha bloccato: insistere allunga il blocco).
Pause per sito in dati/pianificazione-aggiornamenti.json → pausaHost {host: secondi} (dashboard /aggiornamenti, Programma)."""
import os, json, time, fcntl
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati')
# v2.17.0: anche i siti Halley condivisi da centinaia di Comuni (chiudevano la connessione alle letture troppo fitte)
BASE = {'www.servizipubblicaamministrazione.it': 8, 'www.halleyweb.com': 3, 'halleyweb.com': 3}; STOP_403 = 3600


class SitoBloccato(Exception): pass


def _pausa(host):
    try: p = json.load(open(os.path.join(D, 'pianificazione-aggiornamenti.json'))).get('pausaHost')
    except Exception: p = None
    return float(dict(BASE, **(p or {})).get(host, 0))   # v2.17.0: le pause della dashboard si aggiungono a quelle di base


def aspetta(host):
    """Da chiamare prima di ogni richiesta al sito. Solleva SitoBloccato se il sito ci ha dato 403 da meno di un'ora."""
    s = _pausa(host)
    f = os.path.join(D, f'.ritmo-{host}')
    with open(f, 'a+') as h:
        fcntl.flock(h, fcntl.LOCK_EX); h.seek(0)
        try: x = json.loads(h.read() or '{}')
        except Exception: x = {}
        if x.get('bloccatoFino', 0) > time.time():
            raise SitoBloccato(f'{host} in pausa dopo un 403 fino alle {time.strftime("%H:%M", time.localtime(x["bloccatoFino"]))}: non riprovo')
        if s: time.sleep(max(0, x.get('ultima', 0) + s - time.time()))
        x['ultima'] = time.time(); h.seek(0); h.truncate(); h.write(json.dumps(x))


def segna_403(host):
    f = os.path.join(D, f'.ritmo-{host}')
    with open(f, 'a+') as h:
        fcntl.flock(h, fcntl.LOCK_EX); h.seek(0)
        try: x = json.loads(h.read() or '{}')
        except Exception: x = {}
        x['bloccatoFino'] = time.time() + STOP_403; x['ultimo403'] = time.strftime('%Y-%m-%dT%H:%M:%S'); h.seek(0); h.truncate(); h.write(json.dumps(x))


def stato():
    out = {}
    for n in os.listdir(D):
        if n.startswith('.ritmo-'):
            try: x = json.load(open(os.path.join(D, n)))
            except Exception: continue
            out[n[7:]] = {'pausa': _pausa(n[7:]), 'bloccatoFino': time.strftime('%Y-%m-%dT%H:%M', time.localtime(x['bloccatoFino'])) if x.get('bloccatoFino', 0) > time.time() else None, 'ultimo403': x.get('ultimo403')}
    return out
