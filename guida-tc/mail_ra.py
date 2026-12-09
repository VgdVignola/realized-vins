"""Mail settimanale al Responsabile d'Area: risultati, aspettative, correttivi.

Nessun testo inventato: numeri dai sottoprodotti registrati, obiettivi dal mansionario
(10-10-10 settimanali, Allegato 2 per il periodo), condizione operativa dal cap. 9.
Il testo e' solo una BOZZA da rivedere e inviare a mano.
"""
import datetime, math

CORRETTIVI = {
    'telefonateNuovi': 'aggiungere un blocco di telefonate oltre alle 3 ore del martedì e giovedì, lavorando la coda «Da chiamare ora»',
    'appuntamentiNuovi': 'chiudere ogni telefonata proponendo una data (obiettivo 5 il martedì e 5 il giovedì)',
    'incontriNuovi': 'trasformare gli appuntamenti già presi in incontri fissati entro 7 giorni',
    'telefonateClienti': 'sentire ogni cliente attivo una volta a settimana, partendo da chi non ha note recenti',
    'incontriClienti': 'fissare in agenda i blocchi incontri (2 al giorno)',
    'richieste': 'chiedere referral e indotto a ogni cliente sentito, presidiando cantiere, eventi e web',
    'ispezioni': 'fissare in agenda i blocchi sopralluoghi (2 al giorno)',
    'preventivi': 'consegnare i preventivi in sospeso e fissare subito il recall (2 al giorno)',
    'chiusure': 'sollecitare le conferme d’ordine sui preventivi già consegnati',
}
# Allegato 2: KPI di periodo -> sottoprodotti che li alimentano
KPI_ALLEGATO2 = [('Appuntamenti', ['appuntamentiNuovi']), ('Incontri fatti', ['incontriNuovi', 'incontriClienti']),
                 ('Richieste ottenute', ['richieste']), ('Sopralluoghi', ['ispezioni']), ('Preventivi', ['preventivi'])]


MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']


def lavorativi(dal, al):
    n, d = 0, dal
    while d <= al:
        if d.weekday() < 5:
            n += 1
        d += datetime.timedelta(days=1)
    return n


def esito(prodotti, atteso):
    """Insisti / in linea / in vantaggio, in base al ritmo atteso a oggi."""
    if atteso <= 0:
        return 'in linea'
    r = prodotti / atteso
    return 'insisti' if r < 0.7 else 'in vantaggio' if r > 1.1 else 'in linea'


def mese_di(ref):
    p = ref.replace(day=1)
    u = (p.replace(month=p.month % 12 + 1, day=1) if p.month < 12 else p.replace(year=p.year + 1, month=1, day=1)) - datetime.timedelta(days=1)
    return p, u


def componi(c):
    """c: lunedi, oggi, meta [(k,nome,meta,fonte)], sett{k:n}, mese{k:n}, periodo (dict|None),
    periodo_prodotti{k:n}, condizione (nome,testo), arretrati, pianificati [str], prec{k:n}, profilo."""
    lun, dom = c['lunedi'], c['lunedi'] + datetime.timedelta(days=6)
    fmt = lambda d: d.strftime('%d/%m')
    oggi = c['oggi']
    mp, mu = mese_di(lun + datetime.timedelta(days=4))
    tot_m, tr_m = lavorativi(mp, mu), max(0, lavorativi(mp, min(oggi, dom, mu)))
    prossima = lun + datetime.timedelta(days=7)
    righe, corr, obi, zero = [], [], [], []
    for k, nome, meta, _ in c['meta']:
        p = c['sett'].get(k, 0)
        pct = round(100 * p / meta) if meta else 0
        righe.append('- %s: %d su %d (%d%%)' % (nome, p, meta, pct))
        if meta and p == 0:
            zero.append(nome)
            rec = min(math.ceil(meta * 0.25), math.ceil(meta * 0.5))
            obi.append('- %s: %d (obiettivo %d + %d di recupero)' % (nome, meta + rec, meta, rec))
        elif meta and p / meta < 0.9:
            rec = min(math.ceil((meta - p) * 0.5), math.ceil(meta * 0.25))
            corr.append('- %s (%d%% dell’obiettivo): %s.' % (nome, pct, CORRETTIVI.get(k, 'riprendere il ritmo')))
            obi.append('- %s: %d (obiettivo %d + %d di recupero)' % (nome, meta + rec, meta, rec))
        elif meta and p / meta >= 1.1:
            obi.append('- %s: %d (obiettivo pieno: consolido il ritmo, senza abbassare la guardia)' % (nome, meta))
        else:
            obi.append('- %s: %d' % (nome, meta))
    mese = []
    for k, nome, meta, _ in c['meta']:
        m_tot = round(meta * tot_m / 5)
        pm = c['mese'].get(k, 0)
        prev = round(pm / tr_m * tot_m) if tr_m else 0
        mese.append('- %s: %d su %d di obiettivo mensile (a questo ritmo, %d a fine mese)' % (nome, pm, m_tot, prev))
    a2 = []
    per = c.get('periodo')
    if per:
        for i, (kpi, chiavi) in enumerate(KPI_ALLEGATO2):
            f = sum(c['periodo_prodotti'].get(x, 0) for x in chiavi)
            a2.append('- %s: %d su %d' % (kpi, f, per['obiettivi'][i]))
    cond = c['condizione']
    nome_ra = c.get('destinatario_nome') or ''
    corpo = ['Ciao%s,' % (' ' + nome_ra if nome_ra else ''), '',
             'ti mando il punto della settimana dal %s al %s.' % (fmt(lun), fmt(dom)), '',
             'RISULTATI DELLA SETTIMANA'] + righe + ['',
             'CONDIZIONE OPERATIVA: %s' % cond[0], cond[1], '',
             'PUNTO SUL MESE (%s %d)' % (MESI[mp.month - 1], mp.year)] + mese
    if a2:
        corpo += ['', 'ALLEGATO 2 — %s (obiettivi di periodo)' % per['nome']] + a2
    if zero:
        corr.append('- Nessuna attività la scorsa settimana su: %s. Le riporto nei blocchi già in agenda, partendo dagli appuntamenti e dai richiami già fissati.' % ', '.join(zero))
    corpo += ['', 'CORRETTIVI'] + (corr or ['- Nessuno: tutti i sottoprodotti sono in linea con l’obiettivo.'])
    if c.get('arretrati'):
        corpo += ['- Agenda: %d attività arretrate da chiudere o riprogrammare.' % c['arretrati']]
    corpo += ['', 'OBIETTIVI DELLA SETTIMANA DAL %s AL %s' % (fmt(prossima), fmt(prossima + datetime.timedelta(days=6)))] + obi
    if c.get('pianificati'):
        corpo += ['', 'GIÀ IN AGENDA PER LA SETTIMANA'] + c['pianificati']
    corpo += ['', 'Se hai indicazioni diverse sugli obiettivi o vuoi affiancarmi su qualche appuntamento, dimmelo.', '',
              'Un saluto,', c['profilo'].get('nome', 'Vincenzo Vignola'), c['profilo'].get('ruolo', '')]
    oggetto = 'Risultati settimana %s–%s e obiettivi della prossima — %s' % (fmt(lun), fmt(dom), c['profilo'].get('nome', ''))
    return {'oggetto': oggetto, 'corpo': '\n'.join(corpo).strip() + '\n'}
