"""Listini e scontistica a giorni di lavoro (beta): parti pure usate da server.py.

Le regole stanno in listini/scontistica-giorni.md: parametri (`- chiave: valore`), scala
(`| giorno | sconto % |`), categorie scontabili e registro versioni. Qui si leggono e si
calcolano sconto del preventivo, affiliazione trimestrale del titolare e regolarità
dei pagamenti. Niente file né rete: il server passa i dati.
"""
import datetime
import hashlib
import math
import re

PREDEFINITI = {'sconto_massimo': 20.0, 'giorno_inizio': 2, 'giorno_tetto': 15, 'ripartenza_quota': 0.5,
               'ripartenza_massimo': 7, 'conta_lavoro_corrente': 'si', 'ritardo_massimo_giorni': 30,
               'finestra_mesi': 12, 'senza_storico': 'ammesso'}
STATI = ('bozza', 'inviato', 'accettato', 'eseguito', 'rifiutato')


def _num(v):
    try:
        return float(str(v).replace(',', '.').replace('%', '').strip())
    except (TypeError, ValueError):
        return None


def _celle(r):
    return [x.strip() for x in r.strip().strip('|').split('|')]


def analizza_listino(testo, nome=''):
    avvisi, meta, corpo = [], {}, testo
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', testo, re.S)
    if m:
        for r in m.group(1).splitlines():
            if ':' in r:
                k, v = r.split(':', 1)
                meta[k.strip().lower()] = v.strip()
        corpo = testo[m.end():]
    else:
        avvisi.append('Manca l’intestazione tra --- con id, versione e date')
    par, scala, categorie, regole, registro, intro = {}, {}, {}, [], [], []
    sez = ''
    for riga in corpo.splitlines():
        r = riga.rstrip()
        if r.startswith('## '):
            sez = r[3:].strip().lower()
            continue
        if sez.startswith('registro'):
            c = _celle(r) if r.strip().startswith('|') else None
            if c and len(c) >= 4 and re.fullmatch(r'v?\d+\.\d+\.\d+', c[0]):
                registro.append({'versione': c[0].lstrip('v'), 'data': c[1], 'tipo': c[2], 'modifica': ' | '.join(c[3:])})
        elif sez == 'parametri':
            p = re.match(r'^\s*[-*]\s*([a-z_]+)\s*:\s*(.+?)\s*$', r)
            if p:
                par[p.group(1)] = p.group(2)
        elif sez == 'scala':
            c = _celle(r) if r.strip().startswith('|') else None
            if c and len(c) >= 2 and re.fullmatch(r'\d+', c[0]) and _num(c[1]) is not None:
                scala[int(c[0])] = _num(c[1])
        elif sez == 'categorie':
            c = _celle(r) if r.strip().startswith('|') else None
            if c and len(c) >= 2 and c[0].lower() not in ('categoria',) and not set(c[0]) <= set('-: '):
                categorie[c[0].lower()] = {'scontabile': c[1].lower() in ('sì', 'si', 'yes', 'x'), 'descrizione': c[2] if len(c) > 2 else ''}
        elif sez == 'regole':
            if r.strip():
                regole.append(re.sub(r'^\s*[-*]\s+', '', r.strip()))
        elif not sez and r.strip():
            intro.append(r.strip())

    P = dict(PREDEFINITI)
    for k, v in par.items():
        if k not in PREDEFINITI:
            avvisi.append('Parametro sconosciuto: %s' % k)
            continue
        if isinstance(PREDEFINITI[k], str):
            P[k] = v.lower()
        else:
            n = _num(v)
            if n is None:
                avvisi.append('Parametro %s: «%s» non è un numero' % (k, v))
            else:
                P[k] = int(n) if isinstance(PREDEFINITI[k], int) else n
    tetto = P['giorno_tetto']
    mancano = [g for g in range(1, tetto + 1) if g not in scala]
    if mancano:
        avvisi.append('Scala: mancano i giorni %s' % ', '.join(map(str, mancano)))
    valori = [scala[g] for g in sorted(scala)]
    if any(b < a for a, b in zip(valori, valori[1:])):
        avvisi.append('Scala: lo sconto non deve scendere salendo di giorni')
    if scala.get(tetto) is not None and abs(scala[tetto] - P['sconto_massimo']) > 1e-9:
        avvisi.append('Scala: al giorno %d lo sconto è %s%%, ma sconto_massimo è %s%%' % (tetto, scala[tetto], P['sconto_massimo']))
    if any(scala.get(g, 0) > 0 for g in range(1, P['giorno_inizio'])):
        avvisi.append('Scala: prima del giorno %d lo sconto deve essere 0' % P['giorno_inizio'])
    if not any(c['scontabile'] for c in categorie.values()):
        avvisi.append('Categorie: nessuna categoria scontabile')
    versione = meta.get('versione', '0.0.0')
    if versione not in {x['versione'] for x in registro}:
        avvisi.append('La versione %s non compare nel registro versioni' % versione)
    return {'id': meta.get('id') or nome, 'titolo': meta.get('titolo') or nome, 'versione': versione,
            'stato': meta.get('stato', ''), 'creata': meta.get('creata', ''), 'aggiornata': meta.get('aggiornata', ''),
            'descrizione': ' '.join(intro), 'parametri': P, 'scala': scala, 'categorie': categorie, 'regole': regole,
            'registro': registro, 'avvisi': avvisi, 'hash': hashlib.sha1(testo.encode('utf-8')).hexdigest()[:12]}


def leggi_listino(percorso):
    with open(percorso, encoding='utf-8') as f:
        return analizza_listino(f.read(), 'scontistica-giorni')


# ---------------------------------------------------------------- trimestri
def trimestre(d):
    return (d.year, (d.month - 1) // 3 + 1)


def trimestre_prec(t):
    return (t[0], t[1] - 1) if t[1] > 1 else (t[0] - 1, 4)


def nome_trimestre(t):
    return '%d-T%d' % t


def fine_trimestre(t):
    if t[1] == 4:
        return datetime.date(t[0], 12, 31)
    return datetime.date(t[0], 3 * t[1] + 1, 1) - datetime.timedelta(days=1)


def _data(s):
    try:
        return datetime.date.fromisoformat(str(s or '')[:10])
    except ValueError:
        return None


def sconto_per_giorni(L, giorni):
    g = int(math.floor(max(0.0, float(giorni or 0)) + 1e-9))
    g = min(g, L['parametri']['giorno_tetto'])
    return L['scala'].get(g, 0.0) if g >= 1 else 0.0


def giorni_eseguiti(preventivi, titolare, t):
    tot = 0.0
    for p in preventivi:
        d = _data(p.get('dataEsecuzione') or p.get('data'))
        if p.get('titolareId') == titolare and p.get('stato') == 'eseguito' and d and trimestre(d) == t:
            tot += float(_num(p.get('giorni')) or 0)
    return tot


def affiliazione(L, preventivi, titolare, oggi):
    P, t = L['parametri'], trimestre(oggi)
    prec = giorni_eseguiti(preventivi, titolare, trimestre_prec(t))
    bonus = min(P['ripartenza_massimo'], math.floor(prec * P['ripartenza_quota'] + 1e-9))
    fatti = giorni_eseguiti(preventivi, titolare, t)
    maturati = bonus + fatti
    tetto = P['giorno_tetto']
    prossimo = next((g for g in range(int(maturati) + 1, tetto + 1) if L['scala'].get(g, 0) > sconto_per_giorni(L, maturati)), None)
    return {'trimestre': nome_trimestre(t), 'fino': fine_trimestre(t).isoformat(), 'giorniPrecedente': prec,
            'bonus': bonus, 'fatti': fatti, 'maturati': maturati, 'sconto': sconto_per_giorni(L, maturati),
            'tettoRaggiunto': maturati >= tetto,
            'prossimo': {'giorno': prossimo, 'sconto': L['scala'].get(prossimo)} if prossimo else None,
            'ripartenzaProssima': min(P['ripartenza_massimo'], math.floor(fatti * P['ripartenza_quota'] + 1e-9))}


def regolarita(L, fatture, oggi):
    """fatture: [{numero, scadenza, saldataIl, residuo, data}] del titolare."""
    P = L['parametri']
    da = oggi - datetime.timedelta(days=int(round(P['finestra_mesi'] * 30.44)))
    peggiore, dettaglio = 0, []
    for f in fatture:
        scad = _data(f.get('scadenza'))
        rif = _data(f.get('data')) or scad
        if not scad or not rif or rif < da:
            continue
        pagata = _data(f.get('saldataIl'))
        if pagata:
            rit = (pagata - scad).days
        elif float(f.get('residuo') or 0) > 0.005 and scad < oggi:
            rit = (oggi - scad).days
        else:
            rit = 0
        if rit > 0:
            dettaglio.append({'fattura': f.get('numero') or '', 'ritardo': rit, 'aperta': not pagata})
        peggiore = max(peggiore, rit)
    contate = sum(1 for f in fatture if _data(f.get('data')) or _data(f.get('scadenza')))
    if not contate:
        ok = P['senza_storico'] == 'ammesso'
        return {'ok': ok, 'peggiore': 0, 'dettaglio': [], 'nota': 'Nessuna fattura: ' + ('ammesso' if ok else 'escluso') + ' per regola'}
    ok = peggiore <= P['ritardo_massimo_giorni']
    return {'ok': ok, 'peggiore': peggiore, 'dettaglio': dettaglio,
            'nota': ('Pagamenti regolari' if ok else 'Ritardo di %d giorni oltre la scadenza' % peggiore) +
                    ' (limite %d gg, ultimi %d mesi)' % (P['ritardo_massimo_giorni'], P['finestra_mesi'])}


def calcola(L, prev, preventivi, fatture, oggi):
    """Sconto proposto per un preventivo; gli altri preventivi servono per i giorni maturati."""
    altri = [p for p in preventivi if p.get('id') != prev.get('id')]
    aff = affiliazione(L, altri, prev.get('titolareId'), oggi)
    giorni = float(_num(prev.get('giorni')) or 0)
    rif = aff['maturati'] + (giorni if L['parametri']['conta_lavoro_corrente'] in ('si', 'sì') else 0)
    reg = regolarita(L, fatture, oggi)
    perc = sconto_per_giorni(L, rif) if reg['ok'] else 0.0
    scontabile = escluso = 0.0
    righe = []
    for v in prev.get('voci') or []:
        imp = float(_num(v.get('importo')) or 0)
        cat = (v.get('categoria') or 'lavoro').lower()
        s = (L['categorie'].get(cat) or {}).get('scontabile', False)
        if s:
            scontabile += imp
        else:
            escluso += imp
        righe.append({'descrizione': v.get('descrizione', ''), 'categoria': cat, 'importo': imp, 'scontabile': s})
    sconto = round(scontabile * perc / 100, 2)
    return {'percentuale': perc, 'giorniRiferimento': min(rif, L['parametri']['giorno_tetto']), 'giorniLavoro': giorni,
            'affiliazione': aff, 'regolarita': reg, 'righe': righe, 'scontabile': round(scontabile, 2),
            'escluso': round(escluso, 2), 'sconto': sconto, 'totale': round(scontabile - sconto + escluso, 2),
            'motivo': '' if reg['ok'] else 'Nessuno sconto: ' + reg['nota'],
            'listino': {'id': L['id'], 'versione': L['versione'], 'hash': L['hash']}}
