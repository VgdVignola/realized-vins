#!/usr/bin/env python3
"""
Fogli di analisi aggiunti al modulo EE di un Comune (porta 9003).

  LEGENDA      classi BTA/BTIP, fasce orarie, parametri modificabili, PUN mese per mese per fascia (GME)
  MIGLIORIE    per ogni POD: taratura della potenza, rifasamento, fasce, fase, classe, IVA (con formule)
  ATTUALE      parametri del prezzo del fornitore attuale (dalla fattura) + 12 mesi di consumi e costo della vendita
  ECONENERGIA  stessa struttura: per ora copia dei parametri di ATTUALE (si cambiano in alto, una volta per tutti i POD)
  CONFRONTO    POD per POD e mese per mese, con grafici (simulazione: non è una promessa di risparmio)
  RELAZIONI    relazione tecnica POD per POD: cosa dicono le fatture, cosa si può fare, cosa va verificato
  CALCOLI      come sono fatti i calcoli, l'IVA, le accise, e l'elenco delle anomalie (anche rispetto alla legenda)

I costi simulati sono solo quelli della VENDITA (la parte che cambia col fornitore), IVA esclusa:
rete, oneri di sistema e accise restano uguali con qualunque fornitore.
"""
import calendar, datetime as dt, json, math, os
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
import fatture_estrai as FE

GIALLO = PatternFill('solid', fgColor='FFF2A8')
TESTA = PatternFill('solid', fgColor='DCE6F1')
TITOLO = Font(bold=True, size=13, color='1F2937')
GRASS = Font(bold=True, color='1F2937')
INPUT = Font(color='1D4ED8')           # blu: valore che si può cambiare a mano
ACAPO = Alignment(wrap_text=True, vertical='top')

# classi della legenda del modulo EE: da kW (limite basso) -> classe
CLASSI = [(0, 'BTA 1'), (1.501, 'BTA 2'), (3.001, 'BTA 3'), (6.001, 'BTA 4'), (10.001, 'BTA 5'), (15.001, 'BTA 6')]
QUOTA_POTENZA_BASE = 4.39            # €/kW/mese, valore tipico letto nelle fatture BT 2026 (si cambia in LEGENDA)


# ---------------------------------------------------------------- PUN e ore per fascia
PASSANTI_STIMA = 0.020  # €/kWh dispacciamento + capacità: media delle fatture 12/2026 (0,014-0,032)


def passanti(o):
    """(valore €/kWh, è_stima): voci addebitate a parte dal fornitore (dispacciamento, capacità)"""
    if not o: return (0, False)
    v = o.get('passanti')
    return (PASSANTI_STIMA, True) if v is None else (v, False)


def pun_fasce(cart):
    """PUN per fascia €/kWh: valori del repository + aggiornamenti nella cartella dati (che vincono)"""
    base = FE.leggi_json(os.path.join(FE.MODELLI_BASE, 'pun_fasce.json'), {}) or {}
    agg = FE.leggi_json(os.path.join(cart, 'pun_fasce.json'), {}) or {}
    M = dict(base.get('mesi') or {}); M.update(agg.get('mesi') or {})
    return M


def pasqua(a):
    b, c = divmod(a, 100); d = (19 * (a % 19) + b - b // 4 - (b - (8 * b + 13) // 25) + 15) % 30
    e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7; f = d + e - 7 * ((a % 19 + 11 * d + 22 * e) // 451) + 114
    return dt.date(a, f // 31, f % 31 + 1)


def ore_fasce(mese):
    """ore F1, F2, F3 del mese 'AAAA-MM' (ARERA: F1 lun-ven 8-19; F2 lun-ven 7-8 e 19-23, sab 7-23; F3 il resto, domeniche e festivi)"""
    a, m = map(int, mese.split('-'))
    fest = {(1, 1), (1, 6), (4, 25), (5, 1), (6, 2), (8, 15), (11, 1), (12, 8), (12, 25), (12, 26)}
    lp = pasqua(a) + dt.timedelta(days=1); fest.add((lp.month, lp.day))
    f = [0, 0, 0]
    for g in range(1, calendar.monthrange(a, m)[1] + 1):
        d = dt.date(a, m, g); w = d.weekday()
        if w == 6 or (m, g) in fest: f[2] += 24
        elif w == 5: f[1] += 16; f[2] += 8
        else: f[0] += 11; f[1] += 5; f[2] += 8
    return f


def mesi_indietro(fine, n=12):
    a, m = map(int, fine.split('-')); R = []
    for _ in range(n):
        R.append(f'{a}-{m:02d}'); m -= 1
        if m == 0: a, m = a - 1, 12
    return R[::-1]


# ---------------------------------------------------------------- dati per POD
def classe_attesa(kw, soglia=30, oltre='BTA 6'):
    if kw is None: return None
    if kw > soglia: return oltre
    return [c for lim, c in CLASSI if kw >= lim][-1]


def mesi_pod(d, finestra):
    """kWh F1/F2/F3 per ogni mese della finestra e da dove vengono"""
    A = d.get('analisi') or {}; mens = A.get('mensile') or {}; R = {}
    medie = None
    if mens:
        k = list(mens.values()); medie = [sum(x['f'][i] for x in k) / len(k) for i in range(3)]
    fa = A.get('fasce_annue')
    for mese in finestra:
        if mese in mens:
            x = mens[mese]; R[mese] = (x['f'], 'stimato in fattura' if x.get('stimato') else 'reale (fattura)', bool(x.get('stimato')))
        elif fa and any(fa):
            R[mese] = ([v / 12 for v in fa], 'annuo per fascia / 12', True)
        elif medie:
            R[mese] = (medie, f'media dei {len(mens)} mesi in fattura', True)
        elif d.get('kwh'):
            R[mese] = ([d['kwh'] / 12 * q for q in (0.35, 0.25, 0.40)], 'consumo annuo / 12, fasce ipotizzate 35/25/40', True)
        else:
            R[mese] = ([0, 0, 0], 'nessun dato', True)
    return R


def anomalie_pod(d, imp):
    """problemi da segnalare per un POD: rispetto alla legenda, all'IVA, ai dati mancanti"""
    A = d.get('analisi') or {}; Z = A.get('prezzo') or {}; R = []
    kw = d.get('kw_imp'); cl = (d.get('classe') or '').upper().replace('BTA', 'BTA ').replace('  ', ' ').strip()
    att = classe_attesa(kw, imp.get('soglia_kw_bt', 30), imp.get('oltre_soglia', 'BTA 6'))
    if kw and kw > imp.get('soglia_kw_bt', 30):
        R.append(f'potenza {kw:g} kW oltre {imp.get("soglia_kw_bt", 30)} kW: la legenda del modulo arriva a BTA 6, verificare se è media tensione o BTA 6')
    if att and cl and not cl.startswith('BTIP') and cl.replace(' ', '') != att.replace(' ', ''):
        R.append(f'classe {d.get("classe")} non coerente con {kw:g} kW secondo la legenda (sarebbe {att})')
    if (d.get('fase') or '').upper().startswith('MONO') and kw and kw > 6:
        R.append(f'monofase con {kw:g} kW: oltre 6 kW di solito la fornitura è trifase, verificare')
    if d.get('iva') is not None and d['iva'] not in (22, 22.0):
        R.append(f'IVA al {d["iva"]:g}%: aliquota agevolata, verificare che il Comune ne abbia diritto per questo uso')
    if Z and not Z.get('quota_potenza_rete'):
        R.append('quota potenza della rete non trovata o pari a 0 in fattura: usato il valore della LEGENDA')
    if A.get('non_pagato'):
        R.append('in fattura risultano importi non pagati' + (f' ({FE_euro(A["non_pagato"])})' if isinstance(A['non_pagato'], (int, float)) else ''))
    if d.get('kwh') == 0:
        R.append('consumo annuo pari a zero: verificare se il POD serve ancora')
    R += [n for n in d.get('note') or [] if any(k in n for k in ('parametri del prezzo', 'valori molto diversi', 'potenza massima prelevata', 'regola di analisi'))]
    return R


def FE_euro(x): return ('€ ' + f'{x:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')) if isinstance(x, (int, float)) else str(x)


# ---------------------------------------------------------------- aiuti di scrittura
def testata(ws, r, nomi, larg=None):
    for i, n in enumerate(nomi):
        c = ws.cell(r, 2 + i, n); c.fill = TESTA; c.font = GRASS; c.alignment = Alignment(wrap_text=True, vertical='center')
    ws.row_dimensions[r].height = 42
    for i, w in enumerate(larg or []): ws.column_dimensions[L(2 + i)].width = w


def scrivi(ws, r, c, v, fmt=None, giallo=False, inp=False, nota=None):
    x = ws.cell(r, c, v)
    if fmt: x.number_format = fmt
    if giallo: x.fill = GIALLO
    if inp: x.font = INPUT
    if nota: x.comment = Comment(nota, 'Realized')
    return x


# ---------------------------------------------------------------- costruzione
def aggiungi_fogli(wb, comune, righe, cart, offerta=None):
    """righe = voci dell'indice (una per POD, la fattura più recente). Ritorna l'elenco delle anomalie per il registro."""
    imp = FE.impostazioni(cart); PUN = pun_fasce(cart)
    dati = [v['dati'] for v in righe]
    # finestra di 12 mesi: fino all'ultimo mese fatturato, non oltre l'ultimo PUN disponibile
    ult = []
    for d in dati:
        A = d.get('analisi') or {}
        ult += (A.get('mesi_fattura') or []) + list((A.get('mensile') or {}).keys())
    fine_pun = max(PUN) if PUN else None
    fine = max(ult) if ult else (fine_pun or dt.date.today().strftime('%Y-%m'))
    if fine_pun and fine > fine_pun: fine = fine_pun
    finestra = mesi_indietro(fine)
    G = {}
    _legenda(wb, PUN, finestra, imp, G)
    att = _fornitore(wb, 'ATTUALE', dati, finestra, G, None)
    eco = _fornitore(wb, 'ECONENERGIA', dati, finestra, G, att, offerta)
    _migliorie(wb, dati, imp, G, att)
    _confronto(wb, dati, finestra, att, eco)
    anom = {d['pod']: anomalie_pod(d, imp) for d in dati}
    _relazioni(wb, comune, dati, finestra, anom, imp)
    _calcoli(wb, anom, finestra, G)
    try: wb.calculation.fullCalcOnLoad = True       # Excel ricalcola le formule all'apertura
    except AttributeError: pass
    return anom, finestra


def _legenda(wb, PUN, finestra, imp, G):
    ws = wb.create_sheet('LEGENDA')
    ws['B1'] = 'LEGENDA E VALORI DI RIFERIMENTO'; ws['B1'].font = TITOLO
    ws['B2'] = 'I valori in blu si possono cambiare: tutti i fogli si aggiornano.'
    testata(ws, 4, ['Da kW', 'A kW', 'Classe (altri usi BT)'], [14, 14, 26, 14, 14, 14, 14, 14, 16, 30])
    lim = [l for l, _ in CLASSI] + [None]
    for i, (l, c) in enumerate(CLASSI):
        ws.cell(5 + i, 2, l); ws.cell(5 + i, 3, (lim[i + 1] - 0.001) if lim[i + 1] else imp.get('soglia_kw_bt', 30)); ws.cell(5 + i, 4, c)
    r = 5 + len(CLASSI)
    ws.cell(r, 2, imp.get('soglia_kw_bt', 30) + 0.001); ws.cell(r, 3, 'oltre'); ws.cell(r, 4, imp.get('oltre_soglia', 'BTA 6') + ' (da verificare: media tensione?)').fill = GIALLO
    G['classi'] = f'LEGENDA!$B$5:$B${r}'; G['classi_nome'] = f'LEGENDA!$D$5:$D${r}'
    ws.cell(r + 1, 2, 'Pubblica illuminazione: sempre BTIP. Tensione: monofase 220 V, trifase 380 V.')
    r += 3
    ws.cell(r, 2, 'FASCE ORARIE (ARERA)').font = GRASS
    for i, t in enumerate(['F1 = lunedì-venerdì dalle 8 alle 19 (non festivi)', 'F2 = lunedì-venerdì 7-8 e 19-23, sabato 7-23',
                           'F3 = lunedì-sabato 23-7, domeniche e festivi tutto il giorno', 'F0 = monorario: media del PUN delle tre fasce pesata sulle ore del mese']):
        ws.cell(r + 1 + i, 2, t)
    r += 6
    ws.cell(r, 2, 'PARAMETRI').font = GRASS
    par = [('margine', 'Margine sulla potenza massima per proporre la nuova potenza', 1.2, '0.00'),
           ('cosfi_obiettivo', 'cos φ obiettivo dopo il rifasamento', 0.95, '0.00'),
           ('cosfi_33', 'cos φ sotto il quale si paga la reattiva (reattiva oltre il 33% dell\'attiva)', 0.95, '0.00'),
           ('cosfi_75', 'cos φ sotto il quale la reattiva costa di più (oltre il 75%)', 0.8, '0.00'),
           ('quota_potenza', 'Quota potenza della rete €/kW/mese (se non letta in fattura)', QUOTA_POTENZA_BASE, '0.0000'),
           ('passo_kw', 'Taglio minimo della potenza contrattuale (kW)', 0.5, '0.0'),
           ('iva', 'IVA ordinaria', 0.22, '0%'), ('iva_agevolata', 'IVA agevolata', 0.10, '0%'),
           ('accisa', 'Accisa €/kWh (informativa, uguale con ogni fornitore)', 0.0125, '0.0000'),
           ('allinea', 'Applica il fattore di allineamento alla fattura (1 = sì, 0 = no)', 0, '0')]
    for i, (k, t, v, f) in enumerate(par):
        ws.cell(r + 1 + i, 2, t); c = scrivi(ws, r + 1 + i, 4, v, f, inp=True); G[k] = f'LEGENDA!$D${r + 1 + i}'
    ws.column_dimensions['B'].width = 14
    r += len(par) + 3
    ws.cell(r, 2, 'PUN INDEX GME PER FASCIA (€/kWh) E ORE DEL MESE').font = GRASS
    testata(ws, r + 1, ['Mese', 'PUN F1', 'PUN F2', 'PUN F3', 'Ore F1', 'Ore F2', 'Ore F3', 'PUN F0 (pesato)', 'Fonte'])
    r0 = r + 2; mesi = sorted(set(PUN) | set(finestra))
    for i, m in enumerate(mesi):
        rr = r0 + i; p = PUN.get(m); o = ore_fasce(m)
        ws.cell(rr, 2, m)
        if p:
            for j, f in enumerate(('F1', 'F2', 'F3')): scrivi(ws, rr, 3 + j, p[f], '0.00000', inp=True)
            ws.cell(rr, 10, p.get('fonte', 'GME'))
        else:       # mese senza PUN: si usa l'ultimo disponibile, in giallo
            prec = max([k for k in PUN if k < m] or [None]) if PUN else None
            for j, f in enumerate(('F1', 'F2', 'F3')): scrivi(ws, rr, 3 + j, PUN[prec][f] if prec else 0, '0.00000', giallo=True, inp=True)
            ws.cell(rr, 10, f'non ancora pubblicato: usato {prec}' if prec else 'mancante').fill = GIALLO
        for j in range(3): ws.cell(rr, 6 + j, o[j])
        scrivi(ws, rr, 9, f'=SUMPRODUCT(C{rr}:E{rr},F{rr}:H{rr})/SUM(F{rr}:H{rr})', '0.00000')
    r1 = r0 + len(mesi) - 1
    G['pun'] = f'LEGENDA!$B${r0}:$I${r1}'; G['pun_mesi'] = f'LEGENDA!$B${r0}:$B${r1}'
    ws.freeze_panes = 'B4'


def _fornitore(wb, nome, dati, finestra, G, att, offerta=None):
    """foglio ATTUALE o ECONENERGIA: parametri per POD in alto, 12 mesi per POD sotto"""
    ws = wb.create_sheet(nome); eco = att is not None
    ws['B1'] = ('FORNITORE ECONENERGIA (simulazione)' if eco else 'FORNITORE ATTUALE (dalle fatture)'); ws['B1'].font = TITOLO
    ws['B2'] = ('Prezzo vendita = (PUN + alfa) × moltiplicatore + componenti €/kWh; + quota fissa €/mese. Solo la parte che cambia col fornitore, IVA esclusa.')
    if eco:
        ws['B3'] = 'Offerta Econenergia per tutti i POD (lascia vuoto per usare i valori del fornitore attuale):'; ws['B3'].font = GRASS
        testata(ws, 4, ['', 'Tipo (FASCE/MONORARIO)', 'Moltiplicatore', 'Alfa €/kWh', 'Componenti €/kWh', 'Quota fissa €/mese'])
        o = offerta or {}
        pas = passanti(o)
        val = [o.get('tipo'), o.get('moltiplicatore'), o.get('alfa'), round((o.get('componenti') or 0) + pas[0], 6), o.get('quota_fissa')] if o else [None] * 5
        for c, v, f in zip(range(3, 8), val, (None, '0.0000', '0.000000', '0.000000', '0.00')):
            scrivi(ws, 5, c, v, f, inp=True).fill = PatternFill('solid', fgColor='EEF4FF')
        if o and pas[1]: ws.cell(5, 6).fill = PatternFill('solid', fgColor='FFF2CC')
        ws['B5'] = 'tutti i POD'
        ws['B6'] = (f"Offerta: {o.get('nome')} ({o.get('fornitore') or ''}). Componenti = spread {(o.get('componenti') or 0):.4f} + dispacciamento e capacità {pas[0]:.4f} €/kWh".replace('.', ',') + f""
                    f"{' (STIMA dalle fatture attuali, da confermare col fornitore)' if pas[1] else ''}{' — ' + o['note'] if o.get('note') else ''}" if o else
                    'Nessuna offerta scelta: i POD usano i parametri del fornitore attuale. Per un POD con un\'offerta diversa cambia i valori blu nella sua riga.')
        p0 = 8
    else: p0 = 4
    testata(ws, p0, ['POD', 'Fornitore', 'Tipo prezzo', 'Moltiplicatore PUN', 'Alfa €/kWh', 'Componenti €/kWh (somma)', 'Quota fissa vendita €/mese',
                     'Quota potenza rete €/kW/mese', 'Prezzo medio vendita energia in fattura €/kWh (senza quota fissa)', 'Prezzo energia calcolato sui mesi della fattura €/kWh (senza quota fissa)',
                     'Scarto fattura / calcolo', 'Dettaglio componenti'],
            [17, 20, 13, 12, 11, 13, 12, 12, 13, 13, 11, 60, 12, 12, 12, 12, 14, 30, 10])
    P = {}; n = len(dati); m0 = p0 + n + 4            # riga del primo mese
    for i, d in enumerate(dati):
        r = p0 + 1 + i; P[d['pod']] = r
        Z = (d.get('analisi') or {}).get('prezzo') or {}; A = d.get('analisi') or {}
        ws.cell(r, 2, d['pod']); ws.cell(r, 3, 'ECONENERGIA' if eco else d.get('fornitore'))
        if eco:
            ra = att['P'][d['pod']]
            for c, col in ((4, 'D'), (5, 'E'), (6, 'F'), (7, 'G'), (8, 'H')):
                top = {4: 'C', 5: 'D', 6: 'E', 7: 'F', 8: 'G'}[c]
                scrivi(ws, r, c, f'=IF(ISBLANK(${top}$5),ATTUALE!{col}{ra},${top}$5)', inp=True)
            ws.cell(r, 13, 'offerta comune a tutti i POD (riga 5)' if offerta else 'copia del fornitore attuale finché non si inseriscono i valori dell\'offerta')
            scrivi(ws, r, 9, f'=ATTUALE!I{ra}')
        else:
            molt = Z.get('moltiplicatore'); comp = sum(v for v in (Z.get('componenti') or {}).values() if v)
            scrivi(ws, r, 4, Z.get('tipo') or 'FASCE', inp=True)
            scrivi(ws, r, 5, molt if molt is not None else 1, inp=True, giallo=molt is None, nota=None if molt is not None else 'moltiplicatore non letto: messo 1')
            scrivi(ws, r, 6, Z.get('alfa') or 0, '0.000000', inp=True)
            scrivi(ws, r, 7, round(comp, 6), '0.000000', inp=True, giallo=any(v is None for v in (Z.get('componenti') or {}).values()) or not Z)
            qf = Z.get('quota_fissa_mese')
            scrivi(ws, r, 8, qf if qf is not None else 0, '0.00', inp=True, giallo=qf is None)
            qp = Z.get('quota_potenza_rete')
            scrivi(ws, r, 9, qp if qp else f'={G["quota_potenza"]}', '0.0000', inp=True, giallo=not qp)
            scrivi(ws, r, 10, A.get('prezzo_medio_vendita'), '0.000000')
            ws.cell(r, 13, '; '.join(f'{k} {v:g}' if v is not None else f'{k} non letto' for k, v in (Z.get('componenti') or {}).items()) or 'parametri non letti')
        for c in (6, 7): ws.cell(r, c).number_format = '0.000000'
        ws.cell(r, 8).number_format = '0.00'; ws.cell(r, 9).number_format = '0.0000'
    # 12 mesi per POD
    ws.cell(m0 - 1, 2, 'CONSUMI E COSTO DELLA VENDITA MESE PER MESE (in giallo i consumi stimati)').font = GRASS
    testata(ws, m0, ['POD', 'Mese', 'kWh F1', 'kWh F2', 'kWh F3', 'kWh totale', 'PUN F1', 'PUN F2', 'PUN F3', 'PUN F0',
                     'Prezzo F1 €/kWh', 'Prezzo F2 €/kWh', 'Prezzo F3 €/kWh', 'Costo energia €', 'Quota fissa €', 'Costo vendita €', 'Origine consumi', 'Mese in fattura'])
    pun = G['pun']; riga = m0 + 1; mesi_att = att['mesi'] if eco else None; MESI = {}
    for d in dati:
        r = P[d['pod']]; fat = set((d.get('analisi') or {}).get('mesi_fattura') or [])
        cons = None if eco else mesi_pod(d, finestra)
        for mese in finestra:
            x = riga; MESI[(d['pod'], mese)] = x
            ws.cell(x, 2, d['pod']); ws.cell(x, 3, mese)
            for j in range(3):
                if eco: scrivi(ws, x, 4 + j, f'=ATTUALE!{L(4 + j)}{mesi_att[(d["pod"], mese)]}', '#,##0')
                else: scrivi(ws, x, 4 + j, round(cons[mese][0][j], 1), '#,##0', giallo=cons[mese][2], inp=True)
            scrivi(ws, x, 7, f'=SUM(D{x}:F{x})', '#,##0')
            for j in range(4): scrivi(ws, x, 8 + j, f'=VLOOKUP($C{x},{pun},{2 + j if j < 3 else 8},0)', '0.00000')
            for j in range(3):
                pf = f'IF($D${r}="MONORARIO",$K{x},{L(8 + j)}{x})'
                scrivi(ws, x, 12 + j, f'=({pf}+$F${r})*$E${r}+$G${r}', '0.000000')
            scrivi(ws, x, 15, f'=D{x}*L{x}+E{x}*M{x}+F{x}*N{x}', '#,##0.00')
            scrivi(ws, x, 16, f'=$H${r}', '#,##0.00')
            if eco: scrivi(ws, x, 17, f'=O{x}+P{x}', '#,##0.00')
            else: scrivi(ws, x, 17, f'=O{x}*IF({G["allinea"]}=1,IFERROR($J${r}/$K${r},1),1)+P{x}', '#,##0.00')
            ws.cell(x, 18, f'=ATTUALE!R{mesi_att[(d["pod"], mese)]}' if eco else cons[mese][1])
            ws.cell(x, 19, 1 if mese in fat else 0)
            riga += 1
    fine = riga - 1; rng = lambda c: f'${c}${m0 + 1}:${c}${fine}'
    for d in (dati if not eco else []):      # prezzo calcolato sui mesi della fattura (per confrontarlo con quello scritto in fattura)
        r = P[d['pod']]
        scrivi(ws, r, 11, f'=IFERROR(SUMIFS({rng("O")},{rng("B")},B{r},{rng("S")},1)/SUMIFS({rng("G")},{rng("B")},B{r},{rng("S")},1),"")', '0.000000')
        scrivi(ws, r, 12, f'=IFERROR(J{r}/K{r}-1,"")', '0.0%')
    a, b = p0 + 1, p0 + len(dati)
    ws.conditional_formatting.add(f'L{a}:L{b}', FormulaRule(formula=[f'AND(ISNUMBER(L{a}),ABS(L{a})>0.1)'], fill=GIALLO))
    ws.freeze_panes = ws.cell(p0 + 1, 3)
    return {'P': P, 'mesi': MESI, 'm0': m0, 'fine': fine, 'nome': nome}


def _migliorie(wb, dati, imp, G, att):
    ws = wb.create_sheet('MIGLIORIE')
    ws['B1'] = 'MIGLIORIE POSSIBILI POD PER POD'; ws['B1'].font = TITOLO
    ws['B2'] = 'Calcoli tecnici da verificare con il distributore e con un tecnico. Le colonne in blu si possono cambiare (es. costo dell\'intervento).'
    nomi = ['POD', 'Fornitore', 'Classe letta', 'Classe secondo la legenda', 'Verifica classe', 'Fase', 'kW impegnati', 'kW disponibili',
            'Potenza massima prelevata 12 mesi (kW)', 'Mesi di potenza letti', 'Utilizzo della potenza', 'Potenza proposta (kW)', 'kW in meno',
            'Quota potenza €/kW/mese', 'Differenza annua quota potenza € (stima)', 'cos φ medio', 'Reattiva pagata €/anno (stima)', 'Condensatori kVAr (stima)',
            'Costo intervento rifasamento € (da inserire)', 'Rientro in mesi', '% F1', '% F2', '% F3', 'Tipo prezzo', 'Indicazione fasce', 'Fase: indicazione',
            'IVA', 'Mesi di consumo stimati', 'Importi non pagati']
    testata(ws, 4, nomi, [17, 18, 10, 12, 13, 10, 10, 10, 12, 9, 10, 11, 9, 11, 13, 9, 12, 11, 13, 9, 7, 7, 7, 11, 34, 30, 7, 10, 14])
    a = att
    for i, d in enumerate(dati):
        r = 5 + i; A = d.get('analisi') or {}; ra = a['P'][d['pod']]
        rngB = f"ATTUALE!$B${a['m0'] + 1}:$B${a['fine']}"
        ws.cell(r, 2, d['pod']); ws.cell(r, 3, d.get('fornitore')); ws.cell(r, 4, d.get('classe'))
        scrivi(ws, r, 5, f'=IF(H{r}="","",LOOKUP(H{r},{G["classi"]},{G["classi_nome"]}))')
        scrivi(ws, r, 6, f'=IF(OR(D{r}="",E{r}=""),"",IF(LEFT(UPPER(D{r}),4)="BTIP","illuminazione pubblica",IF(SUBSTITUTE(UPPER(D{r})," ","")=SUBSTITUTE(UPPER(E{r})," ",""),"ok","DA VERIFICARE")))')
        ws.cell(r, 7, d.get('fase'))
        scrivi(ws, r, 8, d.get('kw_imp'), '0.0', inp=True); scrivi(ws, r, 9, d.get('kw_disp'), '0.0')
        pm = A.get('pmax_12')
        scrivi(ws, r, 10, pm, '0.00', inp=True, giallo=pm is None or (pm is not None and pm <= 1),
               nota='potenza massima non scritta in fattura: chiederla al distributore' if pm is None else ('valore arrotondato in fattura' if pm <= 1 else None))
        ws.cell(r, 11, A.get('pmax_n'))
        scrivi(ws, r, 12, f'=IF(OR(J{r}="",H{r}=""),"",J{r}/H{r})', '0%')
        scrivi(ws, r, 13, f'=IF(OR(J{r}="",H{r}="",J{r}<=1),"",MIN(H{r},MAX({G["passo_kw"]},CEILING(J{r}*{G["margine"]},{G["passo_kw"]}))))', '0.0')
        scrivi(ws, r, 14, f'=IF(M{r}="","",H{r}-M{r})', '0.0')
        scrivi(ws, r, 15, f'=ATTUALE!I{ra}', '0.0000')
        scrivi(ws, r, 16, f'=IF(N{r}="","",N{r}*O{r}*12)', '#,##0')
        cf = A.get('cosfi')
        scrivi(ws, r, 17, cf, '0.00', giallo=cf is None, nota='cos φ non ricavabile dalla fattura' if cf is None else None)
        re_ = A.get('reattiva_euro'); nm = len(A.get('mesi_fattura') or []) or 1
        scrivi(ws, r, 18, round(re_ * 12 / nm, 2) if re_ else 0, '#,##0', giallo=bool(re_), nota=f'{FE_euro(re_)} in {nm} mesi di fattura, riportati a 12' if re_ else None)
        scrivi(ws, r, 19, f'=IF(OR(Q{r}="",J{r}="",Q{r}>={G["cosfi_obiettivo"]}),0,ROUND(J{r}*(TAN(ACOS(Q{r}))-TAN(ACOS({G["cosfi_obiettivo"]}))),1))', '0.0')
        scrivi(ws, r, 20, None, '#,##0', inp=True)
        scrivi(ws, r, 21, f'=IF(OR(T{r}="",R{r}=0),"",ROUND(T{r}/(R{r}/12),0))', '0')
        for j in range(3):
            scrivi(ws, r, 22 + j, f'=IFERROR(SUMIF({rngB},B{r},ATTUALE!${L(4 + j)}${a["m0"] + 1}:${L(4 + j)}${a["fine"]})/SUMIF({rngB},B{r},ATTUALE!$G${a["m0"] + 1}:$G${a["fine"]}),"")', '0%')
        scrivi(ws, r, 25, f'=ATTUALE!D{ra}')
        scrivi(ws, r, 26, f'=IF(V{r}="","",IF(V{r}>0.5,"consumi soprattutto in F1 (ore di punta): valutare spostamento dei carichi",'
                          f'IF(Y{r}="MONORARIO","consumi poco in F1: valutare prezzo a fasce","fasce equilibrate")))')
        scrivi(ws, r, 27, f'=IF(OR(G{r}="",H{r}=""),"",IF(AND(LEFT(UPPER(G{r}),3)="TRI",H{r}<=6,J{r}<>"",J{r}<=3),"trifase con poca potenza: valutare monofase",'
                          f'IF(AND(LEFT(UPPER(G{r}),4)="MONO",H{r}>6),"monofase oltre 6 kW: verificare","")))')
        scrivi(ws, r, 28, (d.get('iva') or 0) / 100 if d.get('iva') is not None else None, '0%', giallo=d.get('iva') not in (None, 22, 22.0))
        scrivi(ws, r, 29, f'=COUNTIFS({rngB},B{r},ATTUALE!$R${a["m0"] + 1}:$R${a["fine"]},"<>reale (fattura)")', '0')
        npg = A.get('non_pagato'); ws.cell(r, 30, (FE_euro(npg) if isinstance(npg, (int, float)) else ('sì' if npg else '')))
    r = 6 + len(dati)
    ws.cell(r, 2, 'TOTALE').font = GRASS
    for c in ('H', 'N', 'P', 'R', 'S'): scrivi(ws, r, ord(c) - 64, f'=SUM({c}5:{c}{r - 1})', '#,##0.0').font = GRASS
    ws.freeze_panes = 'C5'


def _confronto(wb, dati, finestra, att, eco):
    ws = wb.create_sheet('CONFRONTO')
    ws['B1'] = 'CONFRONTO ATTUALE / ECONENERGIA (simulazione sugli ultimi 12 mesi)'; ws['B1'].font = TITOLO
    ws['B2'] = ('Solo costo della vendita, IVA esclusa. È una simulazione sui consumi passati: non è una promessa di risparmio. '
                'Finché il foglio ECONENERGIA ha gli stessi parametri del fornitore attuale la differenza è zero.')
    testata(ws, 4, ['POD', 'Fornitore attuale', 'kWh 12 mesi', 'Costo vendita attuale €', 'Costo vendita Econenergia €', 'Differenza €', 'Differenza %',
                    '€/kWh attuale', '€/kWh Econenergia', 'IVA', 'Differenza IVA compresa €'], [17, 20, 12, 15, 15, 13, 11, 12, 12, 8, 15])
    ra = lambda f, c: f"{f['nome']}!${c}${f['m0'] + 1}:${c}${f['fine']}"
    for i, d in enumerate(dati):
        r = 5 + i
        ws.cell(r, 2, d['pod']); ws.cell(r, 3, d.get('fornitore'))
        scrivi(ws, r, 4, f'=SUMIF({ra(att, "B")},B{r},{ra(att, "G")})', '#,##0')
        scrivi(ws, r, 5, f'=SUMIF({ra(att, "B")},B{r},{ra(att, "Q")})', '#,##0.00')
        scrivi(ws, r, 6, f'=SUMIF({ra(eco, "B")},B{r},{ra(eco, "Q")})', '#,##0.00')
        scrivi(ws, r, 7, f'=E{r}-F{r}', '#,##0.00'); scrivi(ws, r, 8, f'=IFERROR(G{r}/E{r},0)', '0.0%')
        scrivi(ws, r, 9, f'=IFERROR(E{r}/D{r},"")', '0.0000'); scrivi(ws, r, 10, f'=IFERROR(F{r}/D{r},"")', '0.0000')
        scrivi(ws, r, 11, (d.get('iva') if d.get('iva') is not None else 22) / 100, '0%', giallo=d.get('iva') is None)
        scrivi(ws, r, 12, f'=G{r}*(1+K{r})', '#,##0.00')
    t = 5 + len(dati); ws.cell(t, 2, 'TOTALE').font = GRASS
    for c in 'DEFGL': scrivi(ws, t, ord(c) - 64, f'=SUM({c}5:{c}{t - 1})', '#,##0.00').font = GRASS
    scrivi(ws, t, 8, f'=IFERROR(G{t}/E{t},0)', '0.0%')
    # mese per mese
    m = t + 3; ws.cell(m - 1, 2, 'MESE PER MESE (tutti i POD)').font = GRASS
    testata(ws, m, ['Mese', 'Costo attuale €', 'Costo Econenergia €', 'Differenza €', 'Differenza cumulata €'])
    for i, mese in enumerate(finestra):
        r = m + 1 + i; ws.cell(r, 2, mese)
        scrivi(ws, r, 3, f'=SUMIF({ra(att, "C")},B{r},{ra(att, "Q")})', '#,##0')
        scrivi(ws, r, 4, f'=SUMIF({ra(eco, "C")},B{r},{ra(eco, "Q")})', '#,##0')
        scrivi(ws, r, 5, f'=C{r}-D{r}', '#,##0'); scrivi(ws, r, 6, f'=E{r}' if i == 0 else f'=F{r - 1}+E{r}', '#,##0')
    f = m + len(finestra)
    ch = BarChart(); ch.type = 'col'; ch.title = 'Costo della vendita mese per mese'; ch.y_axis.title = '€'
    ch.add_data(Reference(ws, min_col=3, max_col=4, min_row=m, max_row=f), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=m + 1, max_row=f)); ch.height, ch.width = 8, 18
    ws.add_chart(ch, f'H{m}')
    ln = LineChart(); ln.title = 'Differenza cumulata (attuale − Econenergia)'; ln.y_axis.title = '€'
    ln.add_data(Reference(ws, min_col=6, min_row=m, max_row=f), titles_from_data=True)
    ln.set_categories(Reference(ws, min_col=2, min_row=m + 1, max_row=f)); ln.height, ln.width = 8, 18
    ws.add_chart(ln, f'H{m + 17}')
    pb = BarChart(); pb.type = 'bar'; pb.title = 'Costo vendita 12 mesi per POD'; pb.x_axis.title = 'POD'
    pb.add_data(Reference(ws, min_col=5, max_col=6, min_row=4, max_row=t - 1), titles_from_data=True)
    pb.set_categories(Reference(ws, min_col=2, min_row=5, max_row=t - 1)); pb.height, pb.width = max(8, len(dati) * 0.8), 18
    ws.add_chart(pb, f'N4')
    ws.freeze_panes = 'C5'


def _relazioni(wb, comune, dati, finestra, anom, imp):
    ws = wb.create_sheet('RELAZIONI'); ws.column_dimensions['B'].width = 130
    ws['B1'] = f'RELAZIONE TECNICA POD PER POD — Comune di {comune}'; ws['B1'].font = TITOLO
    ws['B2'] = (f'Periodo considerato: {finestra[0]} – {finestra[-1]}. Indicazioni tecniche da verificare; i valori in euro sono nei fogli '
                'MIGLIORIE e CONFRONTO e sono stime, non promesse di risparmio.')
    r = 4
    for d in dati:
        A = d.get('analisi') or {}; Z = A.get('prezzo') or {}
        ws.cell(r, 2, f"POD {d['pod']} — {d.get('fornitore') or ''} — {' '.join(x for x in (d.get('toponimo'), d.get('via'), d.get('civico')) if x)}").font = GRASS
        ws.cell(r, 2).fill = TESTA; r += 1
        righe = ['Cosa dicono le fatture:']
        righe.append(f"• consumo annuo {fmt(d.get('kwh'))} kWh" + (' (stimato: meno di 12 mesi disponibili)' if 'kwh' in (d.get('verifica') or []) else '') +
                     f"; potenza impegnata {fmt(d.get('kw_imp'), 1)} kW, {d.get('fase') or 'fase non indicata'}, classe {d.get('classe') or 'non indicata'}.")
        fa = A.get('fasce_annue')
        mens = A.get('mensile') or {}
        if mens:
            ult = sorted(mens)[-12:]; f = [sum(mens[k]['f'][i] for k in ult) for i in range(3)]; tot = sum(f) or 1
            righe.append(f"• consumi per fascia ({len(ult)} mesi): F1 {f[0] / tot:.0%}, F2 {f[1] / tot:.0%}, F3 {f[2] / tot:.0%}; mesi stimati dal fornitore: {sum(1 for k in ult if mens[k].get('stimato'))}.")
        elif fa and any(fa):
            tot = sum(fa); righe.append(f"• consumi per fascia (annui): F1 {fa[0] / tot:.0%}, F2 {fa[1] / tot:.0%}, F3 {fa[2] / tot:.0%}; il dettaglio mese per mese non è in fattura.")
        pm = A.get('pmax_12'); kw = d.get('kw_imp')
        if pm is not None and pm > 1:
            righe.append(f"• potenza massima prelevata {fmt(pm, 2)} kW ({A.get('pmax_n')} mesi letti)" + (f", pari al {pm / kw:.0%} della potenza impegnata." if kw else '.'))
        elif pm is not None:
            righe.append('• potenza massima prelevata non significativa (arrotondata a ≤ 1 kW in fattura).')
        else:
            righe.append('• la potenza massima prelevata non è scritta in fattura.')
        cf = A.get('cosfi')
        if cf is not None: righe.append(f"• cos φ medio {fmt(cf, 2)}" + (f"; energia reattiva addebitata nel periodo: sì." if A.get('reattiva_euro') else '.'))
        righe.append(f"• prezzo {Z.get('tipo') or 'non letto'}" + (f", PUN × {fmt(Z['moltiplicatore'], 2)}" if Z.get('moltiplicatore') else '') + '.')
        righe.append('Cosa si può fare:')
        az = []
        if pm is not None and pm > 1 and kw and pm * 1.2 < kw:
            az.append(f"• taratura della potenza: la potenza massima usata è molto sotto quella impegnata; si può chiedere una riduzione (proposta nel foglio MIGLIORIE, colonna M), "
                      'controllando prima picchi stagionali e avviamenti di motori o pompe.')
        elif pm is not None and pm > 1 and kw and pm > kw:
            az.append('• la potenza massima supera quella impegnata: rischio di distacchi; valutare un aumento di potenza.')
        elif pm is None and kw and kw > 6:
            az.append('• per valutare la taratura serve la potenza massima: chiederla al distributore (curve di carico quartorarie).')
        if cf is not None and cf < 0.95:
            az.append(f"• rifasamento: cos φ {fmt(cf, 2)} sotto 0,95; un banco di condensatori ridurrebbe la reattiva pagata (dimensione stimata nel foglio MIGLIORIE, colonna S).")
        elif A.get('reattiva_euro'):
            az.append('• in fattura c\'è un addebito per energia reattiva: verificare con un tecnico l\'impianto di rifasamento.')
        if mens or (fa and any(fa)):
            ff = [sum(mens[k]['f'][i] for k in sorted(mens)[-12:]) for i in range(3)] if mens else fa
            q1 = ff[0] / (sum(ff) or 1)
            if q1 > 0.5: az.append('• molti consumi in F1 (giorni feriali di giorno): dove possibile spostare carichi (pompe, riscaldamento accumulo, ricariche) in F2/F3.')
            elif (Z.get('tipo') == 'MONORARIO') and q1 < 0.35: az.append('• pochi consumi in F1 con prezzo monorario: confrontare con un prezzo a fasce.')
        if (d.get('fase') or '').upper().startswith('TRI') and kw and kw <= 6 and pm is not None and 1 < pm <= 3:
            az.append('• fornitura trifase con potenza bassa: valutare con il distributore il passaggio a monofase se non ci sono carichi trifase.')
        if d.get('kwh') == 0: az.append('• nessun consumo: verificare se il punto serve ancora o se va disattivato (resterebbero solo i costi fissi).')
        az.append('• cambio fornitore: confronto del costo della vendita nel foglio CONFRONTO, con i parametri dell\'offerta nel foglio ECONENERGIA.')
        righe += az
        if anom.get(d['pod']):
            righe.append('Da verificare:'); righe += ['• ' + a for a in anom[d['pod']]]
        for t in righe:
            c = ws.cell(r, 2, t); c.alignment = ACAPO
            if t.endswith(':'): c.font = GRASS
            r += 1
        r += 1


def fmt(x, dec=0):
    if x is None: return '-'
    return f'{x:,.{dec}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def _calcoli(wb, anom, finestra, G):
    ws = wb.create_sheet('CALCOLI'); ws.column_dimensions['B'].width = 140
    T = [('COME SONO FATTI I CALCOLI', 1),
         (f'Periodo: i 12 mesi da {finestra[0]} a {finestra[-1]} (fino all\'ultimo mese fatturato con PUN pubblicato).', 0),
         ('', 0), ('Consumi mese per mese (fogli ATTUALE ed ECONENERGIA)', 1),
         ('• Se la fattura riporta i consumi mese per mese per fascia, si usano quelli (colonna "Origine consumi" = reale o stimato in fattura).', 0),
         ('• Se la fattura riporta solo il consumo annuo per fascia, ogni mese vale 1/12 (cella gialla).', 0),
         ('• Se mancano alcuni mesi, si usa la media dei mesi presenti (cella gialla). Il consumo annuo del modulo EE, se il periodo è più corto di 12 mesi, è riportato a 12 mesi e la cella è gialla.', 0),
         ('', 0), ('Prezzo della vendita', 1),
         ('• Prezzo di fascia = (PUN della fascia + alfa) × moltiplicatore + componenti. Con prezzo MONORARIO si usa il PUN F0 = media delle tre fasce pesata sulle ore del mese (LEGENDA).', 0),
         ('• Il moltiplicatore comprende le perdite di rete quando il contratto le applica al PUN (es. PUN × 1,1). Le componenti sono spread, dispacciamento, capacità e simili in €/kWh.', 0),
         ('• Costo energia = kWh F1 × prezzo F1 + kWh F2 × prezzo F2 + kWh F3 × prezzo F3. Costo vendita = costo energia + quota fissa mensile.', 0),
         ('• Il PUN mese per mese per fascia è quello del GME (Prezzo medio di acquisto per fasce). Se un mese non è ancora pubblicato si usa l\'ultimo disponibile (giallo).', 0),
         ('• Scarto fattura / calcolo (foglio ATTUALE): confronta il prezzo medio della vendita energia scritto in fattura (€/kWh, senza quota fissa) con quello calcolato sugli stessi mesi. '
          'Uno scarto oltre il 10% indica una voce non letta o consumi del periodo stimati. Con "Applica il fattore di allineamento" = 1 in LEGENDA il costo attuale viene corretto in proporzione.', 0),
         ('', 0), ('Cosa non cambia col fornitore', 1),
         ('• Trasporto e gestione del contatore, oneri generali di sistema, accise: li decide ARERA e lo Stato, sono uguali con ogni fornitore. Per questo il confronto riguarda solo la vendita.', 0),
         ('• Accisa: 0,0125 €/kWh per gli usi non domestici fino a 200.000 kWh/mese (valore in LEGENDA, solo informativo).', 0),
         ('', 0), ('IVA', 1),
         ('• IVA = imponibile × aliquota. L\'imponibile è la somma di vendita, rete, oneri e accise. Aliquota ordinaria 22%; 10% solo per usi ammessi (es. alcune attività e imprese; per un Comune va verificata).', 0),
         ('• Per i Comuni vale lo split payment (art. 17-ter DPR 633/72): il fornitore scrive l\'IVA in fattura ma il Comune la versa direttamente all\'Erario. '
          'Il costo per il Comune resta IVA compresa: per questo il CONFRONTO riporta anche la differenza IVA compresa = differenza × (1 + aliquota).', 0),
         ('• Nel modulo EE (foglio LUCE) l\'IVA è scritta in percentuale; se in fattura compare un\'aliquota diversa dal 22% la cella è gialla.', 0),
         ('', 0), ('Migliorie (foglio MIGLIORIE)', 1),
         ('• Potenza proposta = potenza massima degli ultimi 12 mesi × margine (LEGENDA, 1,2), arrotondata al taglio di 0,5 kW, mai sopra quella attuale. '
          'Differenza annua = kW in meno × quota potenza €/kW/mese × 12.', 0),
         ('• Condensatori kVAr = potenza massima × (tan φ attuale − tan φ obiettivo). La reattiva si paga sopra il 33% dell\'attiva (cos φ < 0,95), di più sopra il 75% (cos φ < 0,8).', 0),
         ('• Rientro in mesi = costo dell\'intervento (da inserire) / reattiva pagata al mese.', 0),
         ('', 0), ('Problemi con la legenda: come si segnalano', 1),
         ('• La colonna "Verifica classe" in MIGLIORIE confronta la classe scritta in fattura con quella che la legenda del modulo assegna ai kW impegnati: "DA VERIFICARE" se non coincidono.', 0),
         ('• Sopra la soglia di 30 kW la legenda non ha una classe: il modulo mette BTA 6 in giallo (oppure media tensione, dalle impostazioni) e la relazione lo segnala.', 0),
         ('• La pubblica illuminazione (BTIP) è sempre accettata. Monofase oltre 6 kW e trifase con poca potenza sono segnalati come da verificare.', 0),
         ('', 0), ('ANOMALIE TROVATE', 1)]
    r = 1
    for t, b in T:
        c = ws.cell(r, 2, t); c.alignment = ACAPO
        if b: c.font = TITOLO if r == 1 else GRASS
        r += 1
    n = 0
    for pod, A in anom.items():
        for a in A: ws.cell(r, 2, f'POD {pod}: {a}').alignment = ACAPO; r += 1; n += 1
    if not n: ws.cell(r, 2, 'Nessuna anomalia trovata.')


DESCRIZIONI = {
    'LUCE': 'Modulo di cambio fornitore: dati del Comune e un POD per riga, letti dalle fatture.',
    'LEGENDA': 'Valori di riferimento: classi di potenza, PUN per fascia, ore delle fasce. I valori in blu si possono cambiare.',
    'ATTUALE': 'Fornitore attuale: prezzo ricavato dalle fatture POD per POD e costo della vendita sui 12 mesi.',
    'ECONENERGIA': "Simulazione con l'offerta di confronto applicata agli stessi consumi, POD per POD.",
    'MIGLIORIE': 'Verifiche tecniche POD per POD: classe, potenza impegnata e utilizzata, interventi possibili.',
    'CONFRONTO': 'Confronto tra costo attuale e offerta: differenza in euro e in percentuale. Solo vendita, IVA esclusa, simulazione.',
    'RELAZIONI': 'Relazione tecnica in parole semplici, POD per POD.',
    'CALCOLI': 'Spiegazione di come sono fatti i calcoli e da dove vengono i numeri.',
    'CONTROLLO': 'Controllo: fattura, data, file e modello usati per ogni POD.'}


def _xml(t): return str(t).replace('&', '&&')


def impagina(wb, comune):
    """stampa A4 orizzontale, una pagina in larghezza, intestazione e piè di pagina Realized con la descrizione del foglio;
    sfondi sfumati (dal chiaro allo scuro) sulle celle in percentuale"""
    from openpyxl.formatting.rule import ColorScaleRule
    for ws in wb.worksheets:
        ps = ws.page_setup; ps.orientation = 'landscape'; ps.paperSize = ws.PAPERSIZE_A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True; ps.fitToWidth = 1; ps.fitToHeight = 0
        ws.print_options.horizontalCentered = True
        ws.page_margins.left = ws.page_margins.right = 0.4; ws.page_margins.top = ws.page_margins.bottom = 0.75
        desc = DESCRIZIONI.get(ws.title, '')
        ws.oddHeader.left.text = '&B&14Realized&B'; ws.oddHeader.left.color = '1F3A93'
        ws.oddHeader.center.text = f'&B{ws.title}&B · Comune di ' + _xml(comune)[:120]
        ws.oddHeader.right.text = '&D'
        ws.oddFooter.left.text = _xml(desc)[:240]; ws.oddFooter.left.size = 8
        ws.oddFooter.right.text = 'Pagina &P di &N'
        if ws.max_row >= 4 and ws.title not in ('LUCE', 'CONTROLLO', 'RELAZIONI', 'CALCOLI'): ws.print_title_rows = '1:4'
        col = {}
        for row in ws.iter_rows():
            for c in row:
                if c.value is not None and '%' in (c.number_format or '') and not isinstance(c.value, str) or (isinstance(c.value, str) and c.value.startswith('=') and '%' in (c.number_format or '')):
                    tot = any(str(ws.cell(c.row, k).value or '').upper().startswith('TOTALE') for k in (1, 2, 3))
                    if not tot: col.setdefault(c.column_letter, []).append(c.row)
        for L, R in col.items():
            if len(R) < 2 or ws.title in ('LUCE', 'LEGENDA') or str(ws[f'{L}4'].value or '').strip().upper().startswith('IVA'): continue
            ws.conditional_formatting.add(f'{L}{min(R)}:{L}{max(R)}', ColorScaleRule(start_type='min', start_color='FFFFFF', mid_type='percentile', mid_value=50,
                                                                                    mid_color='FFE699', end_type='max', end_color='F4B183'))


def interventi(d):
    """interventi di miglioramento prevedibili per un POD e come farli (testi brevi, senza cifre di risparmio)"""
    A = d.get('analisi') or {}; Z = A.get('prezzo') or {}; R = []
    kw = d.get('kw_imp'); pm = A.get('pmax_12'); cf = A.get('cosfi')
    if pm is not None and pm > 1 and kw and pm * 1.2 < kw:
        R.append(f'Taratura potenza: da {fmt(kw, 1)} a circa {fmt(max(0.5, math.ceil(pm * 1.2 * 2) / 2), 1)} kW. Come: richiesta di riduzione al fornitore/distributore dopo aver controllato picchi e avviamenti.')
    elif pm is not None and pm > 1 and kw and pm > kw:
        R.append('Aumento potenza: la potenza massima supera quella impegnata. Come: richiesta di aumento per evitare distacchi.')
    elif pm is None and kw and kw > 6:
        R.append('Taratura da valutare: chiedere al distributore le curve di carico (potenza massima non in fattura).')
    if cf is not None and cf < 0.95:
        R.append(f'Rifasamento: cos φ {fmt(cf, 2)}. Come: banco di condensatori dimensionato da un tecnico (kVAr nel foglio MIGLIORIE).')
    elif A.get('reattiva_euro'):
        R.append('Reattiva addebitata: far verificare il rifasamento esistente da un tecnico.')
    mens = A.get('mensile') or {}; fa = A.get('fasce_annue')
    ff = [sum(mens[k]['f'][i] for k in sorted(mens)[-12:]) for i in range(3)] if mens else fa
    if ff and sum(ff):
        q1 = ff[0] / sum(ff)
        if q1 > 0.5: R.append('Fasce: consumi soprattutto in F1. Come: spostare pompe, accumuli e ricariche in F2/F3 con timer.')
        elif Z.get('tipo') == 'MONORARIO' and q1 < 0.35: R.append('Prezzo: pochi consumi in F1 con monorario. Come: passare a un prezzo per fasce.')
    if (d.get('fase') or '').upper().startswith('TRI') and kw and kw <= 6 and pm is not None and 1 < pm <= 3:
        R.append('Fase: trifase con poca potenza. Come: verificare con il distributore il passaggio a monofase.')
    if d.get('kwh') == 0: R.append('Nessun consumo: verificare se il POD serve ancora, altrimenti disattivarlo.')
    if d.get('iva') is not None and d['iva'] != 22: R.append(f'IVA al {d["iva"]:g}%: verificare il diritto all\'aliquota agevolata.')
    if A.get('non_pagato'): R.append('Importi non pagati in fattura: verificare con la ragioneria.')
    return R
