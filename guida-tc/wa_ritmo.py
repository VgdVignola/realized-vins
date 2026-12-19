"""v2.46.0 (19/12/2026) — ritmo degli invii automatici su WhatsApp.

Decisione di Vincenzo: al massimo 3 messaggi al minuto, 20 all'ora, 60 al giorno; prima di ogni
invio «sta scrivendo…» e una pausa casuale tra 5 e 15 secondi. Oltre il limite il messaggio
aspetta in coda e parte appena si può: al cliente non si dice che c'è un limite.

Qui solo funzioni pure (si provano senza server): il server tiene la coda e chiama il ponte.
"""
import random

PREDEFINITO = {'attivo': True, 'alMinuto': 3, 'allOra': 20, 'alGiorno': 60, 'pausaMin': 5, 'pausaMax': 15}
FINESTRE = (('alMinuto', 60), ('allOra', 3600), ('alGiorno', 86400))


def config(c=None):
    """configurazione completa e con valori sensati (anche se nel file c'è qualcosa di strano)"""
    d = dict(PREDEFINITO)
    d.update({k: v for k, v in (c or {}).items() if k in PREDEFINITO})
    d['attivo'] = bool(d['attivo'])
    for k, lo, hi in (('alMinuto', 1, 20), ('allOra', 1, 200), ('alGiorno', 1, 1000), ('pausaMin', 0, 30), ('pausaMax', 0, 30)):
        try:
            d[k] = min(max(float(d[k]), lo), hi)
        except (TypeError, ValueError):
            d[k] = PREDEFINITO[k]
        if k not in ('pausaMin', 'pausaMax'):
            d[k] = int(d[k])
    if d['pausaMax'] < d['pausaMin']:
        d['pausaMin'], d['pausaMax'] = d['pausaMax'], d['pausaMin']
    return d


def valida(c):
    """errore (testo) o None, per il salvataggio dalle impostazioni"""
    try:
        for k in ('alMinuto', 'allOra', 'alGiorno', 'pausaMin', 'pausaMax'):
            if k in c:
                float(c[k])
    except (TypeError, ValueError):
        return 'I limiti devono essere numeri'
    d = config(c)
    if d['alMinuto'] > d['allOra'] or d['allOra'] > d['alGiorno']:
        return 'I limiti non tornano: al minuto ≤ all’ora ≤ al giorno'
    return None


def attesa(storico, ora, cfg):
    """secondi da aspettare prima del prossimo invio (0 = si può subito).
    storico: istanti (secondi) degli invii già fatti; finestre mobili di 1 minuto, 1 ora, 24 ore."""
    cfg = config(cfg)
    att = 0.0
    for chiave, w in FINESTRE:
        lim = cfg[chiave]
        dentro = sorted(t for t in storico if t > ora - w)
        if len(dentro) >= lim:
            att = max(att, dentro[len(dentro) - lim] + w - ora)
    return max(att, 0.0)


def pausa(cfg, rnd=random):
    """secondi di «sta scrivendo…» prima dell'invio, ogni volta diversi"""
    cfg = config(cfg)
    return round(rnd.uniform(cfg['pausaMin'], cfg['pausaMax']), 1)


def conteggi(storico, ora):
    """quanti invii nell'ultimo minuto, ora e giorno (per la pagina)"""
    return {k: sum(1 for t in storico if t > ora - w) for k, w in FINESTRE}
