"""v3.0.0 — Contatore d'uso: quante volte si apre ogni pagina, si preme ogni pulsante, si chiama ogni funzione del server.

Decisione di Vincenzo (10/10/2026, brainstorming v3 punto 7): prima di togliere o nascondere qualcosa
si misura l'uso per una settimana. Si contano solo NOMI di pagine e funzioni (es. «vista:agenda»,
«fn:Clienti.nonRisponde», «api:/api/offerte/genera»): nessun dato dei clienti.
File: dati/uso.json → {"inizio": "AAAA-MM-GG", "giorni": {"AAAA-MM-GG": {"ui": {chiave: n}, "api": {percorso: n}}}}
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import collections
import datetime
import glob
import json
import os
import re
import tempfile
import threading
import time

_BLOCCO = threading.Lock()
_API = collections.Counter()
_ULTIMO_SALVATAGGIO = [time.time()]
# chiamate ripetute in automatico (stato, controlli periodici): non dicono nulla sull'uso
_RUMORE = ('/api/stato', '/api/uso', '/api/salute', '/api/sync-g', '/api/canali', '/api/llm/stato',
           '/api/whatsapp/stato', '/api/versioni', '/api/comunicazioni-giorno')


def _file(dati):
    return os.path.join(dati, 'uso.json')


def _leggi(dati):
    try:
        with open(_file(dati), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {'inizio': datetime.date.today().isoformat(), 'giorni': {}}


def _scrivi(dati, d):
    fd, tmp = tempfile.mkstemp(prefix='uso.json.', suffix='.tmp', dir=dati)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _file(dati))


_CHIAVE_OK = re.compile(r'^(vista|fn|id|txt|tasto|gesto):[^\x00-\x1f"<>\\]{1,76}$')


def conta(dati, conteggi, tipo='ui'):
    """somma i conteggi arrivati dal browser (solo chiavi «nome:funzione», max 80 caratteri)"""
    oggi = datetime.date.today().isoformat()
    with _BLOCCO:
        d = _leggi(dati)
        g = d['giorni'].setdefault(oggi, {}).setdefault(tipo, {})
        for k, n in (conteggi or {}).items():
            k = str(k)[:80]
            if not _CHIAVE_OK.match(k):
                continue
            try:
                g[k] = g.get(k, 0) + max(0, min(int(n), 500))
            except (TypeError, ValueError):
                continue
        _scrivi(dati, d)
    return {'ok': True}


def conta_api(dati, percorso):
    """conta le chiamate al server; salva al massimo una volta al minuto"""
    if not percorso.startswith('/api/') or percorso.startswith(_RUMORE):
        return
    _API['/'.join(percorso.split('/')[:5])] += 1
    if time.time() - _ULTIMO_SALVATAGGIO[0] > 60:
        salva_api(dati)


def salva_api(dati):
    with _BLOCCO:
        if not _API:
            return
        oggi = datetime.date.today().isoformat()
        d = _leggi(dati)
        g = d['giorni'].setdefault(oggi, {}).setdefault('api', {})
        for k, n in _API.items():
            g[k] = g.get(k, 0) + n
        _API.clear()
        _ULTIMO_SALVATAGGIO[0] = time.time()
        _scrivi(dati, d)


def universo(base):
    """tutte le pagine (data-vista) e le funzioni dei pulsanti (onclick) presenti nel codice"""
    fn, viste = set(), set()
    for f in glob.glob(os.path.join(base, '*.js')) + [os.path.join(base, 'index.html')]:
        try:
            testo = open(f, encoding='utf-8').read()
        except OSError:
            continue
        for m in re.finditer(r'onclick="\s*(?:event\.stopPropagation\(\);\s*)?([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)+)\s*\(', testo):
            fn.add('fn:' + m.group(1))
        for m in re.finditer(r'data-vista="([\w-]+)"', testo):
            viste.add('vista:' + m.group(1))
    return {'funzioni': sorted(fn), 'viste': sorted(viste)}


def riepilogo(dati, base, giorni=7):
    salva_api(dati)
    d = _leggi(dati)
    dal = (datetime.date.today() - datetime.timedelta(days=giorni - 1)).isoformat()
    tot = {'ui': collections.Counter(), 'api': collections.Counter()}
    per_giorno = {}
    for g, v in sorted(d.get('giorni', {}).items()):
        if g < dal:
            continue
        per_giorno[g] = sum((v.get('ui') or {}).values())
        for t in ('ui', 'api'):
            tot[t].update(v.get(t) or {})
    u = universo(base)
    usate = set(tot['ui'])
    return {
        'inizio': d.get('inizio'), 'dal': dal, 'giorni': per_giorno,
        'ui': tot['ui'].most_common(), 'api': tot['api'].most_common(),
        'viste_mai': [v for v in u['viste'] if v not in usate],
        'funzioni_mai': [f for f in u['funzioni'] if f not in usate],
        'totale_funzioni': len(u['funzioni']), 'totale_viste': len(u['viste']),
    }
