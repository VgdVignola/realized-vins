"""Conferma obbligatoria degli appuntamenti, solleciti, scadenza, sposta/disdici via WhatsApp (v1.166.0, 04/10/2026).

Decisioni di Vincenzo (04/10/2026):
- risposte 1 conferma · 2 sposta · 3 disdice;
- senza conferma: sollecito ogni N ore (3) nella fascia 9–18 dei giorni lavorativi, al massimo M (3), configurabili;
- 24 ore prima senza conferma: NON si annulla da solo, si chiede a Vincenzo con un avviso urgente;
- appuntamenti fissati a meno di 48 ore (configurabile): nessuna scadenza;
- sposta: 2 date entro 7 giorni lavorativi, compatibili con l'agenda; disdetta: richiamo entro 2 giorni (configurabile);
- invio automatico: MAI per i clienti (serve sempre l'ok di Vincenzo); sì per i contatti della rubrica personale VgdV,
  se la casella è spuntata. I partecipanti in copia non devono confermare.
Modulo puro: niente rete, niente file. Il server passa dati e impostazioni.
"""
import datetime

PREDEFINITE = {
    'confermaObbligatoria': {'attivo': True, 'ogniOre': 3, 'dalle': '09:00', 'alle': '18:00', 'maxSolleciti': 3,
                             'scadenzaOre': 24, 'senzaScadenzaSotto': 48, 'annullamento': 'chiedi'},
    'servizio': {'attivo': True},                      # chiedere il motivo e proporre le date (2 / 3)
    'proposte': {'quante': 2, 'giorniLavorativi': 7},
    'disdetta': {'richiamoGiorni': 2},
    'invioAutomatico': {'clienti': False, 'rubricaVgdV': True},
    'prenotazione': {'beta': False},
    # v1.169.0 — telefonate prenotabili dal cliente (link personale): 15', solo nelle fasce, sempre 5' di cuscinetto
    'telefonate': {'attivo': True, 'durata': 15, 'giorniAvanti': 10, 'anticipoOre': 2,
                   'fasce': [{'giorni': [1, 2, 3, 4], 'dalle': '09:00', 'alle': '12:30'}]},
    'cuscinetto': {'minuti': 5},
    'avvisi': {'attivo': True, 'minuti': [30, 5]},
    'chiusura': {'attivo': True, 'ogniOre': 3},
}
ORARI = (('09:30', '13:30'), ('15:00', '18:00'))


def impostazioni(salvate=None):
    out = {}
    for k, v in PREDEFINITE.items():
        out[k] = dict(v)
        out[k].update((salvate or {}).get(k) or {})
    return out


def _t(s, d):
    try:
        h, m = [int(x) for x in str(s).split(':')[:2]]
        return datetime.time(h, m)
    except (ValueError, TypeError):
        return d


def _lavorativo(d):
    return d.weekday() < 5


def solleciti(conferma_il, inizio, imp, gia=0):
    """istanti dei solleciti dopo la conferma: ogni N ore nella fascia, giorni lavorativi, prima dell'appuntamento"""
    c = imp['confermaObbligatoria']
    passo = datetime.timedelta(hours=max(1, int(c.get('ogniOre') or 3)))
    dalle, alle = _t(c.get('dalle'), datetime.time(9)), _t(c.get('alle'), datetime.time(18))
    out, q = [], conferma_il + passo
    limite = inizio - datetime.timedelta(hours=1)
    giri = 0
    while len(out) < int(c.get('maxSolleciti') or 3) and q < limite and giri < 400:
        giri += 1
        if not _lavorativo(q.date()) or q.time() > alle:
            q = datetime.datetime.combine(q.date() + datetime.timedelta(days=1), dalle)
            continue
        if q.time() < dalle:
            q = datetime.datetime.combine(q.date(), dalle)
            continue
        out.append(q)
        q = q + passo
    return out


def scadenza(inizio, confermato_dal, imp):
    """quando chiedere a Vincenzo se annullare: N ore prima, spostato all'ultimo orario utile lavorativo.
    None se l'appuntamento è stato fissato a meno di X ore (48) dall'inizio."""
    c = imp['confermaObbligatoria']
    if confermato_dal and (inizio - confermato_dal) < datetime.timedelta(hours=int(c.get('senzaScadenzaSotto') or 48)):
        return None
    q = inizio - datetime.timedelta(hours=int(c.get('scadenzaOre') or 24))
    dalle, alle = _t(c.get('dalle'), datetime.time(9)), _t(c.get('alle'), datetime.time(18))
    for _ in range(14):
        if _lavorativo(q.date()) and dalle <= q.time() <= alle:
            break
        if _lavorativo(q.date()) and q.time() > alle:
            q = datetime.datetime.combine(q.date(), alle)
        else:
            q = datetime.datetime.combine(q.date() - datetime.timedelta(days=1), alle)
    return q


def date_libere(occupati, da, imp, durata=60, preferite=None):
    """2 proposte (configurabile) nei prossimi 7 giorni lavorativi, dentro gli orari di lavoro, senza sovrapposizioni.
    occupati: {data iso: [(min_inizio, min_fine)]}; preferite: {data iso: [min_inizio]} (fasce riservate a incontri)."""
    p = imp['proposte']
    quante, giorni = int(p.get('quante') or 2), int(p.get('giorniLavorativi') or 7)
    out, d, contati = [], da, 0
    while contati < giorni and len(out) < quante:
        d = d + datetime.timedelta(days=1)
        if not _lavorativo(d):
            continue
        contati += 1
        occ = occupati.get(d.isoformat(), [])
        cand = list((preferite or {}).get(d.isoformat(), []))
        for a, b in ORARI:
            ha, hb = _t(a, None), _t(b, None)
            m = ha.hour * 60 + ha.minute
            while m + durata <= hb.hour * 60 + hb.minute:
                cand.append(m)
                m += 30
        cus = int((imp.get('cuscinetto') or {}).get('minuti') or 5)
        for m in cand:
            if all(m + durata + cus <= s or m >= e + cus for s, e in occ):
                out.append(datetime.datetime.combine(d, datetime.time(m // 60, m % 60)))
                break                                   # una proposta per giorno, giorni diversi
    return out


def lettera(i):
    return 'ABCDEFG'[i]


def testo_proposte(nome, date, tu=False, motivo_chiesto=True):
    from recap_clienti import data_lunga
    righe = '\n'.join('%s) %s alle %s' % (lettera(i), data_lunga(x.date()), x.strftime('%H:%M')) for i, x in enumerate(date))
    if tu:
        return ('Ciao %s, nessun problema! %sTi propongo:\n%s\nRispondimi con la lettera, oppure dimmi tu un giorno.\nVincenzo'
                % (nome.split(' ')[0], 'Se ti va, dimmi in breve il motivo. ' if motivo_chiesto else '', righe))
    return ('Buongiorno %s, nessun problema. %sLe propongo:\n%s\nMi risponda con la lettera, oppure mi indichi lei un giorno.\n'
            'Arch. Vincenzo Vignola — Realized S.r.l.' % (nome, 'Se vuole, mi indichi brevemente il motivo. ' if motivo_chiesto else '', righe))


def testo_disdetta(nome, tu=False):
    if tu:
        return 'Ciao %s, nessun problema. Se ti va dimmi il motivo; ti ricontatto io nei prossimi giorni per trovare un altro momento.\nVincenzo' % nome.split(' ')[0]
    return ('Buongiorno %s, nessun problema, grazie per avermi avvisato. Se vuole, mi indichi brevemente il motivo: '
            'la ricontatterò nei prossimi giorni per fissare quando le è più comodo.\nArch. Vincenzo Vignola — Realized S.r.l.' % nome)


def testo_sollecito(n, totale, dati, tu=False):
    g, o = dati.get('giorno', ''), dati.get('ora', '')
    if tu:
        return ['Ciao %s, mi confermi %s alle %s? Rispondi 1 per confermare, 2 per spostare, 3 per disdire. Grazie!\nVincenzo',
                'Ciao %s, mi serve una conferma per %s alle %s: rispondi 1 (confermo), 2 (spostiamo) o 3 (disdico).\nVincenzo',
                'Ciao %s, ultimo promemoria per %s alle %s: senza conferma dovrò liberare l’orario. 1 confermo · 2 sposto · 3 disdico.\nVincenzo'][min(n, 3) - 1] \
            % ((dati.get('nome') or '').split(' ')[0], g, o)
    return ['Buongiorno %s, le chiedo gentilmente conferma per %s alle %s. Risponda 1 per confermare, 2 per spostare, 3 per disdire.\n'
            'Arch. Vincenzo Vignola — Realized S.r.l.',
            'Buongiorno %s, per tenerle l’orario di %s alle %s mi serve la sua conferma: 1 confermo · 2 spostiamo · 3 disdico.\n'
            'Arch. Vincenzo Vignola — Realized S.r.l.',
            'Buongiorno %s, ultimo promemoria per %s alle %s: senza conferma dovrò liberare l’orario. 1 confermo · 2 spostiamo · 3 disdico.\n'
            'Arch. Vincenzo Vignola — Realized S.r.l.'][min(n, 3) - 1] % (dati.get('nome') or '', g, o)


def testo_annullato(nome, giorno, date):
    from recap_clienti import data_lunga
    righe = '\n'.join('%s) %s alle %s' % (lettera(i), data_lunga(x.date()), x.strftime('%H:%M')) for i, x in enumerate(date))
    return ('Buongiorno %s, non avendo ricevuto conferma ho liberato l’orario di %s. Se le fa piacere, le propongo:\n%s\n'
            'Mi risponda con la lettera, oppure mi indichi lei un giorno.\nArch. Vincenzo Vignola — Realized S.r.l.' % (nome, giorno, righe))



def slot_telefono(occupati, adesso, imp):
    """orari da 15' per le telefonate: solo nelle fasce telefoniche, senza sovrapposizioni, con il cuscinetto"""
    t = imp['telefonate']
    dur, cus = int(t.get('durata') or 15), int((imp.get('cuscinetto') or {}).get('minuti') or 5)
    primo = adesso + datetime.timedelta(hours=int(t.get('anticipoOre') or 2))
    out, d, contati = [], adesso.date(), 0
    while contati < int(t.get('giorniAvanti') or 10):
        if _lavorativo(d):
            contati += 1
            occ = occupati.get(d.isoformat(), [])
            for f in t.get('fasce') or []:
                if d.weekday() not in (f.get('giorni') or []):
                    continue
                a, b = _t(f.get('dalle'), datetime.time(9)), _t(f.get('alle'), datetime.time(12, 30))
                m = a.hour * 60 + a.minute
                while m + dur <= b.hour * 60 + b.minute:
                    q = datetime.datetime.combine(d, datetime.time(m // 60, m % 60))
                    if q >= primo and all(m + dur + cus <= s or m >= e + cus for s, e in occ):
                        out.append(q)
                    m += dur
        d += datetime.timedelta(days=1)
    return out
