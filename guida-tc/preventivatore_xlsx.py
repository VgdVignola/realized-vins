"""v3.12.0 — «Albert offline»: preventivatore xlsx che lavora come la pagina Preventivi di Albert.

Fogli: Istruzioni · Pratica · Lavorazioni · Riepilogo · Pagamento · Finanziamento · Simulazioni · Avvisi ·
Catalogo (letto da Albert, con righe aggiuntive libere) · Condizioni · MetodiAlbert · PerAlbert.
Formule (indagine su Albert, pratica 26IT001067452, 12/10/2026, nulla salvato):
  ore = quantità / produzione oraria × squadra (2) × difficoltà / 100   (difficoltà massima 100)
  prezzo di listino = (ore × costo orario 30 €/h + costo materiale × quantità) ÷ (1 − MLC 55%)   [verificato su 2 fasi]
  oneri = % oneri sicurezza + contributo strutture + marketing (9,18%) sul netto
Finanziamento Tasso 0 (scheda Sella): acconto min 10%, 19–60 rate, istruttoria 250 €, incasso 3,90 €/rata,
rata ≤ 200 €/mese a condòmino, media ≤ 10.000 € a condòmino, almeno 4 aderenti. TAN 0; TAEG ufficiale = banca.
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import json
import os
import re

import openpyxl
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

BLU, GIALLO, GRIGIO, VERDE, ROSSO = '1E3A8A', 'F5E84B', 'EEF1F6', 'D1FAE5', 'FEE2E2'
INPUT = PatternFill('solid', fgColor='FFF9DB')         # celle da compilare
CALC = PatternFill('solid', fgColor=GRIGIO)            # celle calcolate
HEAD = PatternFill('solid', fgColor=BLU)
FH = Font(bold=True, color='FFFFFF')
SOTTILE = Border(*(Side(style='thin', color='CBD5E1'),) * 4)
BLOCCHI, FASI_BLOCCO, P0, PASSO = 8, 12, 10, 14     # foglio Preventivo: 8 macrofasi × 12 fasi, primo blocco alla riga 10
RIGHE_LAV = BLOCCHI * FASI_BLOCCO


def _testa(ws, riga, valori, larghezze=None):
    for j, v in enumerate(valori, 1):
        c = ws.cell(riga, j, v)
        c.fill, c.font, c.alignment = HEAD, FH, Alignment(wrap_text=True, vertical='center')
    if larghezze:
        for j, w in enumerate(larghezze, 1):
            ws.column_dimensions[get_column_letter(j)].width = w


def _aiuto(ws, celle):
    """finestra di aiuto (messaggio di input di Excel) + commento su ogni cella: se la cella ha già una tendina,
    il messaggio si aggiunge a quella; altrimenti una convalida «sempre vera» che porta solo il messaggio"""
    for ref, titolo, testo in celle:
        testo = (testo or 'Compila come in Albert.').strip()
        dv = next((d for d in ws.data_validations.dataValidation if ref in str(d.sqref).split()), None)
        if dv is None:
            dv = DataValidation(type='custom', formula1='TRUE', allow_blank=True)
            ws.add_data_validation(dv); dv.add(ref)
        dv.showInputMessage = True
        dv.promptTitle = titolo[:32]
        dv.prompt = testo[:255]
        if ':' not in ref:
            ws[ref].comment = Comment('%s\n\n%s' % (titolo, testo), 'Guida VinS')


def _scheda_preventivo(wb, dvm, dvf, dvd, dvs):
    """v3.14.0 — il foglio «Preventivo» ricalca la pagina Preventivi di Albert: intestazione, passi, Dati generali,
    8 blocchi Lavorazioni (Categoria → Macrofase, Notturno/Trasferta/Festivo, 12 fasi che si aprono e chiudono con +/−),
    Metodo di pagamento e, a destra, il pannello Riepilogo Ordine sempre visibile."""
    blu = PatternFill('solid', fgColor='2B3990'); gia = PatternFill('solid', fgColor='F5E84B'); card = PatternFill('solid', fgColor='F4F6FA')
    pv = wb.create_sheet('Preventivo', 1)
    pv.sheet_properties.tabColor = 'F5E84B'
    for d in (dvm, dvf, dvd, dvs):
        pv.add_data_validation(d)
    for col, w in zip('ABCDEFGHIJKLMNO', (3, 16, 58, 9, 9, 11, 9, 9, 12, 12, 14, 26, 2, 34, 14)):
        pv.column_dimensions[col].width = w
    for c in range(2, 13):
        pv.cell(1, c).fill = blu
    pv['B1'] = '="RICHIESTA · "&Pratica!B2&" · "&Pratica!B3&" · Ramo BUILDINGS (IT)"'; pv['B1'].font = Font(bold=True, color='FFFFFF', size=14)
    pv['B2'] = ('=IF(NOTE="","① Dati generali ⚠","① Dati generali ✓")&"   ─   "&IF(NETTO>0,"② Lavorazioni ✓","② Lavorazioni ⚠")&"   ─   "&IF(FIN="No","③ Finanziamento —","③ Finanziamento "&IF(COUNTIF(Finanziamento!B25:B31,"⚠*")=0,"✓","⚠"))'
                '&"   ─   "&IF(LEFT(Pagamento!B9,1)="⚠","④ Pagamento ⚠","④ Pagamento ✓")&"   ─   "&IF(COUNTIF(Avvisi!B2:B12,"⚠*")=0,"⑤ Controllo ✓","⑤ Controllo ⚠")')
    pv['B2'].font = Font(bold=True, color='2B3990', size=12)
    # Dati generali (si modificano nel foglio Pratica: qui si vedono come in Albert)
    pv['B4'] = 'Dati Generali'; pv['B4'].font = Font(bold=True, size=13, color='2B3990')
    pv['L4'] = '=HYPERLINK("#Pratica!B2","✎ modifica")'; pv['L4'].font = Font(color='2B3990', underline='single')
    righe = [('Sede *', '=Pratica!B6', 'Responsabile', '=Pratica!B7'), ('Coordinatore', '=Pratica!B24', '% oneri', '=ONERI'),
             ('Note *', '=IF(NOTE="","⚠ mancano le note",NOTE)', 'Finanziamento', '=FIN&" · condòmini "&NCOND&" (aderenti "&NADER&")"')]
    for k, (a1, f1, a2, f2) in enumerate(righe, 5):
        pv.cell(k, 2, a1).font = Font(color='5B6880'); pv.cell(k, 3, f1).font = Font(bold=True)
        pv.cell(k, 6, a2).font = Font(color='5B6880'); pv.cell(k, 8, f2).font = Font(bold=True)
        for c in range(2, 13):
            pv.cell(k, c).fill = card
    pv['B8'] = '=" Lavorazioni ( Prezzo Netto Totale: "&TEXT(NETTO,"#.##0,00")&" )"'; pv['B8'].font = Font(bold=True, size=13, color='2B3990')
    pv['L8'] = '+1 = scegli la macrofase nel blocco vuoto'; pv['L8'].font = Font(italic=True, color='5B6880')
    testa = ['', 'Fase', 'Prod. or.', 'Difficoltà', 'Quantità', 'Unità', 'Ore', 'Listino', 'Prezzo forzato', 'Prezzo netto', 'Controllo']
    for b in range(BLOCCHI):
        hd = P0 + b * PASSO
        pv.cell(hd, 2, 'MACROFASE %d' % (b + 1)).font = Font(bold=True, color='FFFFFF')
        for c in range(2, 13):
            pv.cell(hd, c).fill = blu
        x = pv.cell(hd, 3); x.fill = gia; x.font = Font(bold=True); dvm.add('C%d' % hd)
        for col, lab in (('E', 'Notturno'), ('G', 'Trasferta'), ('I', 'Festivo')):
            pv['%s%d' % (col, hd)] = lab; pv['%s%d' % (col, hd)].font = Font(color='FFFFFF')
        for col in ('F', 'H', 'J'):
            pv['%s%d' % (col, hd)].fill = gia; dvs.add('%s%d' % (col, hd))
        pv.cell(hd, 11, '=SUM(K{a}:K{z})'.format(a=hd + 1, z=hd + FASI_BLOCCO)); pv.cell(hd, 11).font = Font(bold=True, color='FFFFFF'); pv.cell(hd, 11).number_format = '#,##0.00'
        pv.cell(hd, 12, '=IF(C{h}="","",IFERROR(INDEX(Catalogo!$A:$A,MATCH(C{h},Catalogo!$B:$B,0)),""))'.format(h=hd)); pv.cell(hd, 12).font = Font(color='FFFFFF', italic=True)
        for p in range(FASI_BLOCCO):
            r = hd + 1 + p; lr = 2 + b * FASI_BLOCCO + p
            pv.cell(r, 2, p + 1).font = Font(color='9CA3AF')
            for col in ('C', 'E', 'F', 'J'):
                pv['%s%d' % (col, r)].fill = INPUT
            dvf.add('C%d' % r); dvd.add('E%d' % r)
            for col, src in (('D', 'G'), ('G', 'F'), ('H', 'H'), ('I', 'J'), ('K', 'L'), ('L', 'P')):
                pv['%s%d' % (col, r)] = '=IF(C{r}="","",Lavorazioni!{s}{lr})'.format(r=r, s=src, lr=lr)
                pv['%s%d' % (col, r)].fill = CALC
            for col in ('H', 'I', 'J', 'K'):
                pv['%s%d' % (col, r)].number_format = '#,##0.00'
            pv.row_dimensions[r].outlineLevel = 1
        pv.conditional_formatting.add('L%d:L%d' % (hd + 1, hd + FASI_BLOCCO), FormulaRule(formula=['LEFT(L%d,1)="⚠"' % (hd + 1)], fill=PatternFill('solid', fgColor=ROSSO)))
    # la fase dipende dalla macrofase del blocco: tendina filtrata con riferimento assoluto all'intestazione
    dvf.formula1 = '=INDIRECT(VLOOKUP(INDEX($C:$C,{p0}+INT((ROW()-{p0})/{ps})*{ps}),MACRONOMI,2,0))'.format(p0=P0, ps=PASSO)
    pv.sheet_properties.outlinePr.summaryBelow = False
    fine = P0 + BLOCCHI * PASSO
    pv.cell(fine, 2, 'Metodo Pagamento *').font = Font(bold=True, size=13, color='2B3990')
    pv.cell(fine + 1, 3, '=IF(FIN<>"No","Finanziamento "&FIN&" — vedi foglio Finanziamento",Pagamento!B7)').font = Font(bold=True)
    pv.cell(fine + 2, 3, '=Pagamento!B9')
    pv.cell(fine + 1, 12, '=HYPERLINK("#Pratica!B23","✎ scegli A/B/C")').font = Font(color='2B3990', underline='single')
    # pannello Riepilogo Ordine a destra (come il pannello laterale di Albert)
    pv['N1'] = 'Riepilogo Ordine'; pv['N1'].fill = blu; pv['O1'].fill = blu; pv['N1'].font = Font(bold=True, color='FFFFFF', size=13)
    voci = [('DATI PREVENTIVO', None), ('Prev. Standard', 2), ('Prev. Reale', 3), ('Totale Costi', 4), ('Materiale Preventivato', 5), ('MLC Standard', 6),
            ('MLC Reale', 7), ('Oneri sicurezza/strutture/marketing', 8), ('Oneri Finanziamento', 9), ('Magg. Cessioni', 10), ('Magg. Finanziamento', 11),
            ('Maggiorazione Segnalatori', 12), ('SALES', None), ('Ore Deliberate', 13), ('MLC Deliberata', 14), ('Deliberato Reale', 15), ('Venduto', 16),
            ('FINANCE', None), ('Certificato', 17), ('Fatturato', 18), ('Incassato', 19), ('OPERATION', None), ('Ore Pianificate', 20), ('% Incidenza Materiali', 23),
            ('% Incidenza MDO', 25), ('IVA', None), ('Totale IVA compresa', 'TOTIVA')]
    for k, (lab, src) in enumerate(voci, 2):
        a = pv.cell(k, 14, lab)
        if src is None:
            a.font = Font(bold=True, color='2B3990')
            continue
        v = pv.cell(k, 15, '=%s' % src if isinstance(src, str) else '=RiepilogoOrdine!C%d' % src)
        v.number_format = '0.00%' if ('MLC' in lab or '%' in lab) else '#,##0.00'
        if lab in ('Prev. Reale', 'MLC Reale', 'Venduto'):
            for c in (a, v):
                c.fill = PatternFill('solid', fgColor='E8F5E9')
    pv.conditional_formatting.add('O8', CellIsRule(operator='lessThan', formula=['0.55'], fill=PatternFill('solid', fgColor=ROSSO)))
    pv.freeze_panes = 'C4'
    for d, t, p in ((dvm, 'Macrofase', 'Come in Albert: Categoria → Macrofase. Le 12 righe sotto sono le fasi (si aprono/chiudono con +/− a sinistra).'),
                    (dvf, 'Fase', 'Le fasi della macrofase del blocco (in Albert: freccia della riga e spunta). Le fasi «di base» vanno inserite se servono.'),
                    (dvd, 'Difficoltà', 'Da 1 a 100 (100 = la più alta). 80 = ore e prezzo −20%.'),
                    (dvs, 'Notturno / Trasferta / Festivo', 'sì = +28% / +10% / +45% sul COSTO della manodopera di tutto il blocco: il prezzo non cambia, la MLC scende.')):
        d.showInputMessage = True; d.promptTitle = t; d.prompt = p
    _aiuto(pv, [('F%d:F%d' % (P0, fine), 'Quantità', 'Quantità nell’unità della fase (MQ, ML, A CORPO…).'),
                ('J%d:J%d' % (P0, fine), 'Prezzo forzato', 'Facoltativo: il «Prezzo netto» scritto a mano in Albert. Se è sotto il listino la MLC reale scende.')])
    return pv


def _nome(s):
    return 'MF_' + re.sub(r'[^A-Za-z0-9]', '_', s)[:60]


def genera(percorso, catalogo, condizioni, metodi, simulazioni=None, coordinatori=None):
    wb = openpyxl.Workbook()
    ist = wb.active
    ist.title = 'Tutorial'
    ist.column_dimensions['A'].width = 7; ist.column_dimensions['B'].width = 30; ist.column_dimensions['C'].width = 74
    ist.column_dimensions['D'].width = 58; ist.column_dimensions['E'].width = 22
    ist.cell(1, 1, 'TUTORIAL — Compilare un preventivo come in Albert (Vincenzo Arch. Vignola · Realized S.r.l.)').font = Font(bold=True, size=14, color=BLU)
    ist.cell(2, 1, 'Celle GIALLE = da compilare · celle GRIGIE = calcolate. Seleziona una cella gialla: compare la FINESTRA DI AIUTO; passa sul triangolino rosso: la GUIDA estesa.').font = Font(italic=True, color='5B6880')
    _testa(ist, 4, ['Passo', 'Dove', 'Cosa fare', 'Come in Albert', 'Vai'])
    passi = [
        ('Pratica', 'Pratica!B2', 'Scrivi codice pratica, cliente, tipo (Privato/Condominio/Società) ed edificio.', 'Pratiche → apri la pratica (passi Edificio e Soggetti).'),
        ('Sede e responsabile', 'Pratica!B6', 'Sede: IT ED NAPOLI 01 (tendina). Responsabile: il tuo nome.', 'Preventivi → Dati Generali: Sede, Responsabile Commerciale.'),
        ('Coordinatore', 'Pratica!B24', 'Scegli il coordinatore: GRIVO TOMMASO è la prima scelta per Napoli 01; gli altri a scendere per sede.', 'Preventivi → Dati Generali → Coordinatore.'),
        ('Note', 'Pratica!B8', 'Scrivi le note del preventivo (obbligatorie: senza, Albert non salva).', 'Dati Generali → Note *.'),
        ('Parametri', 'Pratica!B9', 'Controlla oneri 9,18%, costo orario 30 €/h, squadra 2, MLC 55%, maggiorazioni 28/10/45%, IVA, sconto.', '% oneri nella pagina; gli altri sono dentro i calcoli di Albert.'),
        ('Lavorazioni', 'Preventivo!C10', 'Nel foglio PREVENTIVO (come Albert): scegli la macrofase nella barra blu, poi nelle 12 righe sotto le fasi con Difficoltà (≤100) e Quantità. Ore e prezzi si calcolano da soli; a destra il Riepilogo Ordine.', '«+1» → Categoria → Macrofase → apri la riga → spunta la fase → Difficoltà e Quantità.'),
        ('Prezzi a mano', 'Preventivo!J11', 'Se vuoi un prezzo diverso dal listino, scrivilo in «Prezzo forzato»: diventa il Prev. Reale.', 'Campo «Prezzo netto» della fase.'),
        ('Maggiorazioni', 'Preventivo!F10', 'Notturno / Trasferta / Festivo nella barra blu del blocco: «sì» solo se servono. Aumentano i costi, non il prezzo.', 'Spunte sulla riga della macrofase.'),
        ('Lavorazioni nuove', 'Catalogo!A1', 'Se una lavorazione non c’è, aggiungila in fondo al Catalogo (Fonte = Aggiunta): compare nelle tendine.', 'In Albert si sceglie la fase più vicina o la macrofase «COSTI».'),
        ('Riepilogo Ordine', 'RiepilogoOrdine!A1', 'Controlla Prev. Standard/Reale, costi, MLC reale (≥55%, verde), oneri, venduto. Guarda la tabella VARIAZIONI.', 'Pulsante «Riepilogo Ordine» in alto a destra.'),
        ('Pagamento', 'Pagamento!A1', 'Senza finanziamento: scegli A, B o C in Pratica!B23. Il foglio dice la voce di Albert e se è «Da approvare».', 'Metodo Pagamento * (tendina).'),
        ('Finanziamento', 'Finanziamento!A1', 'Se serve: Pratica!B22 = Tasso 0 o Tasso Esposto; compila condòmini, aderenti, millesimi, rate, anticipo. Controlli in verde/rosso.', 'Abilita Finanziamento → Tipologia → campi → «Calcola» (Esposto).'),
        ('Condòmini', 'Condomini!A1', 'Numero di condòmini (1–1000) e aderenti in Pratica!B25:B26. Il foglio mostra come cambiano quote, rate a testa e fattibilità da 1 a 1000 condòmini (adesione % in Pratica!B27). Il preventivo non cambia.', 'Albert: condòmini e aderenti dall’elenco partecipanti (Tasso 0) o «Numero di Condomini *» (Tasso Esposto).'),
        ('Simulazioni', 'Simulazioni!A1', 'Confronta 10–15 condòmini con adesione 100/80/60/50% e 24/36/60 rate. In SimulazioniAlbert i calcoli reali di Albert.', '—'),
        ('Avvisi', 'Avvisi!A1', 'Tutto «ok»? Le righe rosse vanno sistemate prima di caricare su Albert.', 'Gli stessi controlli che Albert fa al salvataggio.'),
        ('Per Albert', 'PerAlbert!A1', 'Ricopia i campi in Albert nell’ordine indicato. NON premere Salva finché non hai ricontrollato il Riepilogo Ordine.', 'Istruzioni di caricamento (in sospeso).'),
    ]
    for k, (t, dove, cosa, alb) in enumerate(passi, 5):
        ist.cell(k, 1, k - 4).font = Font(bold=True, size=13, color=BLU)
        ist.cell(k, 2, t).font = Font(bold=True)
        ist.cell(k, 3, cosa).alignment = Alignment(wrap_text=True, vertical='top')
        ist.cell(k, 4, alb).alignment = Alignment(wrap_text=True, vertical='top')
        c = ist.cell(k, 5, '=HYPERLINK("#%s","→ %s")' % (dove, dove.split('!')[0]))
        c.font = Font(color='1E3A8A', underline='single')
        ist.row_dimensions[k].height = 42
    r = len(passi) + 7
    ist.cell(r, 1, 'ESEMPIO GUIDATO (da provare)').font = Font(bold=True, color=BLU)
    es = ['1) Preventivo!C10 = MESSA IN SICUREZZA BALCONI · C11 = FRONTALINO E SOTTOBALCONE MESSA IN SICUREZZA 10/30% · E11 = 100 · F11 = 100',
          '   → ore 26,67 · prezzo 1.777,78 € · costo 800 € · MLC 55% (identico ad Albert).',
          '2) C12 = ONERI DI DISCARICA · F12 = 100 → 577,78 € (materiale 200 €).',
          '3) RiepilogoOrdine: Prev. Reale 2.355,56 · oneri 216,24 · Venduto 2.571,80.',
          '4) Prova «sì» in Notturno (F10, barra blu): costi 1.300,80 · MLC reale 44,78% (rossa) — come in Albert.',
          '5) Togli il Notturno e scrivi 1.500 in J11 (prezzo forzato): MLC reale 46,67% e avviso.']
    for k, t in enumerate(es, r + 1):
        ist.cell(k, 2, t)
    ist.freeze_panes = 'A5'

    # ---------------- Catalogo
    cat = wb.create_sheet('Catalogo')
    _testa(cat, 1, ['Categoria', 'Macrofase', 'Fase', 'Prod. oraria rif.', 'Costo materiale rif. (€/u)', 'Unità', 'Di base', 'Fonte', 'Chiave'],
           [30, 38, 58, 14, 18, 9, 9, 10, 70])
    r = 2
    macro = []
    for m in catalogo:
        if m.get('errore'):
            continue
        macro.append((m['categoria'], m['macrofase']))
        for f in m['fasi']:
            cat.append([m['categoria'], m['macrofase'], f['fase'], f.get('prodOraria'), f.get('costoMateriale'), f.get('um') or '',
                        'sì' if f.get('diBase') else '', 'Albert', None])
            cat.cell(r, 9, '=B%d&" | "&C%d' % (r, r))
            r += 1
    for k in range(40):                                   # righe libere per lavorazioni aggiuntive
        cat.append([None, None, None, None, None, None, None, 'Aggiunta', None])
        for j in range(1, 8):
            cat.cell(r, j).fill = INPUT
        cat.cell(r, 9, '=IF(C%d="","",B%d&" | "&C%d)' % (r, r, r))
        r += 1
    ultima_cat = r - 1
    cat.freeze_panes = 'A2'

    # elenchi per le tendine: macrofasi e fasi per macrofase (nomi definiti)
    el = wb.create_sheet('Elenchi')
    el.sheet_state = 'hidden'
    el['A1'] = 'Macrofasi'
    tutte = sorted(set(x[1] for x in macro))
    for i, m in enumerate(tutte, 2):
        el.cell(i, 1, m)
        el.cell(i, 2, _nome(m))
    wb.defined_names['MACROFASI'] = DefinedName('MACROFASI', attr_text="Elenchi!$A$2:$A$%d" % (len(tutte) + 1))
    wb.defined_names['MACRONOMI'] = DefinedName('MACRONOMI', attr_text="Elenchi!$A$2:$B$%d" % (len(tutte) + 1))
    col = 4
    for m in tutte:
        fasi = [f['fase'] for x in catalogo if x.get('macrofase') == m and not x.get('errore') for f in x['fasi']]
        el.cell(1, col, m)
        for i, f in enumerate(fasi, 2):
            el.cell(i, col, f)
        # 40 righe libere dal catalogo «Aggiunta» con quella macrofase: la tendina le include (formula)
        for k in range(40):
            rr = len(tutte) + 0
            el.cell(len(fasi) + 2 + k, col,
                    '=IFERROR(INDEX(Catalogo!$C$1:$C$%d,AGGREGATE(15,6,ROW(Catalogo!$B$2:$B$%d)/((Catalogo!$B$2:$B$%d="%s")*(Catalogo!$H$2:$H$%d="Aggiunta")),%d)),"")'
                    % (ultima_cat, ultima_cat, ultima_cat, m.replace('"', '""'), ultima_cat, k + 1))
        lettera = get_column_letter(col)
        wb.defined_names[_nome(m)] = DefinedName(_nome(m), attr_text="Elenchi!$%s$2:$%s$%d" % (lettera, lettera, len(fasi) + 41))
        col += 1

    # ---------------- Pratica
    pr = wb.create_sheet('Pratica', 1)
    _testa(pr, 1, ['Campo', 'Valore', 'Note'], [42, 46, 70])
    campi = [
        ('Codice pratica Albert', '26IT001067452', 'es. 26IT001067452 (Albert: Pratiche)'),
        ('Cliente / soggetto', 'Gabriele Irace', ''),
        ('Tipo cliente', 'Privato', 'Privato / Condominio / Società'),
        ('Edificio / indirizzo', 'Via Francesco Saverio Correra 250, Napoli', ''),
        ('Sede', 'IT ED NAPOLI 01', ''),
        ('Responsabile commerciale', 'Vignola Vincenzo', ''),
        ('Note (obbligatorie in Albert)', '', 'senza note Albert non salva'),
        ('% oneri sicurezza + contributo strutture + marketing', 9.18, 'Albert: 9,18 di base'),
        ('Costo orario manodopera (€/h)', 30, 'Albert: 30 €/h (verificato) — modificabile'),
        ('Operatori per squadra', 2, 'ore = quantità / prod. oraria × squadra × difficoltà/100'),
        ('Sconto commerciale %', 0, 'sul netto lavori; avviso se oltre 10%'),
        ('Aliquota IVA %', 10, '10% manutenzione su residenziale (da verificare); 22% altri casi'),
        ('Margine di listino (MLC %)', 55, 'Albert ricarica i costi del 55%: listino = costo ÷ 0,45 — modificabile'),
        ('Maggiorazione Notturno (% sul costo manodopera)', 28, 'Albert: +28% (verificato)'),
        ('Maggiorazione Trasferta (% sul costo manodopera)', 10, 'Albert: +10% (verificato)'),
        ('Maggiorazione Festivo (% sul costo manodopera)', 45, 'Albert: +45% (verificato)'),
        ('Maggiorazione cessioni (€)', 0, 'Riepilogo Ordine «Magg. Cessioni» (cessione del credito: in Albert non attiva)'),
        ('Oneri finanziamento (€)', 0, 'Riepilogo Ordine: Albert li calcola al salvataggio — inserire se noti'),
        ('Maggiorazione finanziamento (€)', 0, 'come sopra'),
        ('Maggiorazione segnalatori (€)', 0, 'se la pratica arriva da un segnalatore'),
        ('Finanziamento', 'No', 'No / Tasso 0 / Tasso Esposto'),
        ('Condizione di pagamento (senza finanziamento)', 'A', 'A / B / C della fascia (foglio Pagamento)'),
        ('Coordinatore', 'GRIVO TOMMASO', 'prima scelta per IT ED NAPOLI 01; le altre sedi a scendere (foglio Coordinatori)'),
        ('Numero di condòmini (1–1000)', 12, 'tutti i condòmini dell’edificio: serve al finanziamento (Albert lo prende dall’elenco partecipanti)'),
        ('Condòmini che aderiscono al finanziamento', 9, 'chi paga a rate (minimo 4): da loro dipendono rata a testa e quota massima'),
        ('Adesione prevista per le simulazioni %', 75, 'usata nel foglio Condomini per stimare gli aderenti al variare del numero di condòmini'),
            ]
    for i, (a, b, c) in enumerate(campi, 2):
        pr.cell(i, 1, a).font = Font(bold=True)
        x = pr.cell(i, 2, b); x.fill = INPUT; x.border = SOTTILE
        pr.cell(i, 3, c).font = Font(color='5B6880', italic=True)
    dv = DataValidation(type='list', formula1='"Privato,Condominio,Società"'); pr.add_data_validation(dv); dv.add('B4')
    dv = DataValidation(type='list', formula1='"No,Tasso 0,Tasso Esposto"'); pr.add_data_validation(dv); dv.add('B22')
    dv = DataValidation(type='list', formula1='"A,B,C"'); pr.add_data_validation(dv); dv.add('B23')
    # v3.13.0 — Sede e Coordinatore (come in Albert): Napoli 01 e GRIVO TOMMASO per primi, poi le altre sedi a scendere
    cd = wb.create_sheet('Coordinatori')
    _testa(cd, 1, ['Coordinatore', 'Sede', 'Ordine'], [36, 26, 9])
    cdat = coordinatori or {'coordinatori': ['GRIVO TOMMASO'], 'sedi': ['IT ED NAPOLI 01'], 'sedeCoordinatore': {'GRIVO TOMMASO': 'IT ED NAPOLI 01'}}
    sedeC = cdat.get('sedeCoordinatore') or {}
    elenco = sorted(cdat['coordinatori'], key=lambda c: (0 if sedeC.get(c) == 'IT ED NAPOLI 01' else 1 if sedeC.get(c) else 2, c.upper()))
    for k, c in enumerate(elenco, 2):
        cd.cell(k, 1, c); x = cd.cell(k, 2, sedeC.get(c, '')); x.fill = INPUT; cd.cell(k, 3, k - 1)
    cd.cell(len(elenco) + 3, 1, 'Sedi').font = Font(bold=True, color=BLU)
    sedi = list(dict.fromkeys(['IT ED NAPOLI 01'] + (cdat.get('sedi') or [])))
    for k in range(20):
        x = cd.cell(len(elenco) + 4 + k, 1, sedi[k] if k < len(sedi) else None); x.fill = INPUT
    cd.cell(1, 5, 'Come si usa').font = Font(bold=True)
    cd.cell(2, 5, 'Albert mostra al tuo profilo solo la sede IT ED NAPOLI 01 e un elenco unico di coordinatori.')
    cd.cell(3, 5, 'Scrivi accanto a ogni coordinatore la sua sede: la tendina li ordina per sede (Napoli 01 per prima, GRIVO TOMMASO in cima).')
    cd.cell(4, 5, 'Aggiungi le altre sedi sotto «Sedi»: compaiono nella tendina Sede del foglio Pratica.')
    cd.column_dimensions['E'].width = 100
    rs = len(elenco) + 4
    wb.defined_names['COORDINATORI'] = DefinedName('COORDINATORI', attr_text="Coordinatori!$A$2:$A$%d" % (len(elenco) + 1))
    wb.defined_names['SEDI'] = DefinedName('SEDI', attr_text="Coordinatori!$A$%d:$A$%d" % (rs, rs + 19))
    dvsed = DataValidation(type='list', formula1='=SEDI', allow_blank=False); pr.add_data_validation(dvsed); dvsed.add('B6')
    dvco = DataValidation(type='list', formula1='=COORDINATORI', allow_blank=True); pr.add_data_validation(dvco); dvco.add('B24')
    dvn = DataValidation(type='whole', operator='between', formula1='1', formula2='1000', showErrorMessage=True, errorTitle='Condòmini', error='Da 1 a 1000.')
    pr.add_data_validation(dvn); dvn.add('B25')
    dva = DataValidation(type='whole', operator='between', formula1='0', formula2='1000', showErrorMessage=True, errorTitle='Aderenti', error='Da 0 a 1000 (non più dei condòmini).')
    pr.add_data_validation(dva); dva.add('B26')
    dvp = DataValidation(type='whole', operator='between', formula1='0', formula2='100', showErrorMessage=True, errorTitle='Adesione', error='Da 0 a 100.')
    pr.add_data_validation(dvp); dvp.add('B27')
    for nome, cella in (('NCOND', '25'), ('NADER', '26'), ('ADESIONE', '27')):
        wb.defined_names[nome] = DefinedName(nome, attr_text="Pratica!$B$" + cella)
    _aiuto(pr, [('B%d' % i, a3, c3) for i, (a3, b3, c3) in enumerate(campi, 2)])
    for nome, cella in (('ONERI', 'B9'), ('COSTOORA', 'B10'), ('SQUADRA', 'B11'), ('SCONTO', 'B12'), ('IVA', 'B13'), ('MLC', 'B14'),
                        ('MAGG_NOTT', 'B15'), ('MAGG_TRAS', 'B16'), ('MAGG_FEST', 'B17'), ('MAGG_CESS', 'B18'), ('ONERI_FIN', 'B19'),
                        ('MAGG_FIN', 'B20'), ('MAGG_SEGN', 'B21'), ('FIN', 'B22'), ('CONDIZ', 'B23'), ('NOTE', 'B8')):
        wb.defined_names[nome] = DefinedName(nome, attr_text="Pratica!$%s$%s" % (cella[0], cella[1:]))

    # ---------------- Lavorazioni
    lv = wb.create_sheet('Lavorazioni', 2)
    _testa(lv, 1, ['#', 'Macrofase', 'Fase', 'Difficoltà (≤100)', 'Quantità', 'Unità', 'Prod. oraria', 'Ore', 'Costo materiale €/u',
                   'Prezzo listino', 'Prezzo forzato (opz.)', 'Prezzo netto riga (= Prev. Reale)', 'Notturno', 'Trasferta', 'Festivo', 'Controllo', 'Costo riga (con maggiorazioni)', 'MLC riga', 'Prev. Standard riga', 'Materiale riga'],
           [4, 36, 56, 12, 11, 8, 10, 10, 13, 14, 14, 16, 9, 9, 9, 34, 16, 10, 16, 13])
    dvm = DataValidation(type='list', formula1='=MACROFASI', allow_blank=True)
    dvf = DataValidation(type='list', formula1='=INDIRECT(VLOOKUP($B2,MACRONOMI,2,0))', allow_blank=True)
    dvd = DataValidation(type='decimal', operator='between', formula1='1', formula2='100', showErrorMessage=True,
                         errorTitle='Difficoltà', error='In Albert la difficoltà va da 1 a 100 (100 = la più alta).')
    dvs = DataValidation(type='list', formula1='"sì,no"', allow_blank=True)
    for i in range(2, RIGHE_LAV + 2):
        lv.cell(i, 1, i - 1)
        # v3.14.0 — si compila nel foglio Preventivo (stile Albert): qui arrivano i valori
        b, p = (i - 2) // FASI_BLOCCO, (i - 2) % FASI_BLOCCO
        hd = P0 + b * PASSO; ph = hd + 1 + p
        lv.cell(i, 2, '=IF(Preventivo!C{ph}="","",Preventivo!$C${hd})'.format(ph=ph, hd=hd))
        lv.cell(i, 3, '=IF(Preventivo!C{ph}="","",Preventivo!C{ph})'.format(ph=ph))
        lv.cell(i, 4, '=IF(Preventivo!E{ph}="","",Preventivo!E{ph})'.format(ph=ph))
        lv.cell(i, 5, '=IF(Preventivo!F{ph}="","",Preventivo!F{ph})'.format(ph=ph))
        lv.cell(i, 11, '=IF(Preventivo!J{ph}="","",Preventivo!J{ph})'.format(ph=ph))
        for j, col in ((13, 'F'), (14, 'H'), (15, 'J')):
            lv.cell(i, j, '=IF(Preventivo!${c}${hd}="sì","sì","")'.format(c=col, hd=hd))
        for j in (2, 3, 4, 5, 11, 13, 14, 15):
            lv.cell(i, j).fill = CALC
        k = 'B%d&" | "&C%d' % (i, i)
        lv.cell(i, 6, '=IF(C{r}="","",IFERROR(INDEX(Catalogo!$F:$F,MATCH({k},Catalogo!$I:$I,0)),""))'.format(r=i, k=k))
        lv.cell(i, 7, '=IF(C{r}="","",IFERROR(INDEX(Catalogo!$D:$D,MATCH({k},Catalogo!$I:$I,0)),""))'.format(r=i, k=k))
        lv.cell(i, 8, '=IF(OR(G{r}="",G{r}=0,E{r}=""),0,E{r}/G{r}*SQUADRA*IF(D{r}="",100,D{r})/100)'.format(r=i))
        lv.cell(i, 9, '=IF(C{r}="","",IFERROR(INDEX(Catalogo!$E:$E,MATCH({k},Catalogo!$I:$I,0)),0))'.format(r=i, k=k))
        # Albert: Notturno +28%, Trasferta +10%, Festivo +45% sul costo della manodopera (non sul prezzo)
        lv.cell(i, 20, '=IF(C{r}="",0,ROUND(N(I{r})*N(E{r}),2))'.format(r=i))
        lv.cell(i, 17, '=IF(C{r}="",0,ROUND(H{r}*COSTOORA*(1+(IF(M{r}="sì",MAGG_NOTT,0)+IF(N{r}="sì",MAGG_TRAS,0)+IF(O{r}="sì",MAGG_FEST,0))/100)+T{r},2))'.format(r=i))
        lv.cell(i, 10, '=IF(C{r}="",0,ROUND((H{r}*COSTOORA+T{r})/(1-MLC/100),2))'.format(r=i))
        lv.cell(i, 19, '=IF(C{r}="",0,ROUND(Q{r}/(1-MLC/100),2))'.format(r=i))
        for jj in (19, 20):
            lv.cell(i, jj).number_format = '#,##0.00'; lv.cell(i, jj).fill = CALC
        lv.cell(i, 18, '=IF(OR(C{r}="",L{r}=0),"",(L{r}-Q{r})/L{r})'.format(r=i))
        lv.cell(i, 18).number_format = '0.0%'; lv.cell(i, 17).number_format = '#,##0.00'; lv.cell(i, 17).fill = CALC; lv.cell(i, 18).fill = CALC
        lv.cell(i, 12, '=IF(K{r}<>"",K{r},J{r})'.format(r=i))
        lv.cell(i, 16, '=IF(C{r}="","",IF(ISNA(MATCH({k},Catalogo!$I:$I,0)),"⚠ fase non della macrofase",IF(N(D{r})>100,"⚠ difficoltà oltre 100",IF(N(E{r})=0,"⚠ quantità mancante","ok"))))'.format(r=i, k=k))
        for j in (6, 7, 8, 9, 10, 12, 16):
            lv.cell(i, j).fill = CALC
        for j in (8, 9, 10, 11, 12):
            lv.cell(i, j).number_format = '#,##0.00'
    n = RIGHE_LAV + 1
    lv.sheet_properties.tabColor = '9CA3AF'
    lv.cell(1, 22, 'Foglio di calcolo: si compila nel foglio «Preventivo». Formule verificate su Albert.').font = Font(italic=True, color='5B6880')
    lv.cell(n + 2, 2, 'TOTALI').font = Font(bold=True)
    lv.cell(n + 2, 8, '=SUM(H2:H%d)' % n); lv.cell(n + 2, 10, '=SUM(J2:J%d)' % n); lv.cell(n + 2, 12, '=SUM(L2:L%d)' % n)
    lv.cell(n + 2, 17, '=SUM(Q2:Q%d)' % n); lv.cell(n + 2, 17).number_format = '#,##0.00'
    lv.cell(n + 2, 19, '=SUM(S2:S%d)' % n); lv.cell(n + 2, 19).number_format = '#,##0.00'
    lv.cell(n + 2, 20, '=SUM(T2:T%d)' % n); lv.cell(n + 2, 20).number_format = '#,##0.00'
    wb.defined_names['PREVSTD'] = DefinedName('PREVSTD', attr_text="Lavorazioni!$S$%d" % (n + 2))
    wb.defined_names['MATERIALE'] = DefinedName('MATERIALE', attr_text="Lavorazioni!$T$%d" % (n + 2))
    wb.defined_names['COSTI'] = DefinedName('COSTI', attr_text="Lavorazioni!$Q$%d" % (n + 2))
    for j in (8, 10, 12):
        lv.cell(n + 2, j).font = Font(bold=True); lv.cell(n + 2, j).number_format = '#,##0.00'
    wb.defined_names['NETTO'] = DefinedName('NETTO', attr_text="Lavorazioni!$L$%d" % (n + 2))
    wb.defined_names['ORE'] = DefinedName('ORE', attr_text="Lavorazioni!$H$%d" % (n + 2))
    lv.freeze_panes = 'C2'
    lv.conditional_formatting.add('P2:P%d' % n, FormulaRule(formula=['LEFT(P2,1)="⚠"'], fill=PatternFill('solid', fgColor=ROSSO)))

    _scheda_preventivo(wb, dvm, dvf, dvd, dvs)

    # ---------------- Riepilogo
    rp = wb.create_sheet('Riepilogo', 3)
    _testa(rp, 1, ['Voce', 'Importo', 'Note'], [46, 18, 60])
    voci = [
        ('Prezzo netto lavorazioni (somma righe)', '=NETTO', 'come «Prezzo Netto Totale» di Albert'),
        ('Sconto commerciale', '=-ROUND(NETTO*SCONTO/100,2)', ''),
        ('Netto scontato', '=B2+B3', ''),
        ('Oneri (sicurezza + strutture + marketing)', '=ROUND(B4*ONERI/100,2)', 'Albert: % oneri'),
        ('Totale imponibile', '=B4+B5', 'base per fascia di pagamento e contratti'),
        ('IVA', '=ROUND(B6*IVA/100,2)', ''),
        ('Totale IVA compresa', '=B6+B7', ''),
        ('Ore manodopera totali', '=ORE', ''),
        ('Costi (manodopera + materiali)', '=COSTI', 'costo orario × ore + materiali'),
        ('MLC reale sul netto scontato', '=IF(B4=0,0,(B4-COSTI)/B4)', 'soglia 55%'),
        ('Documento', '=IF(B6>20000,"M-COM-5 contratto d’appalto","M-COM-4 conferma d’ordine")', 'soglia 20.000 €'),
        ('Area Manager', '=IF(B6>50000,"SÌ: valutazione con Area Manager / RSPP","no")', 'oltre 50.000 €'),
    ]
    for i, (a, b, c) in enumerate(voci, 2):
        rp.cell(i, 1, a).font = Font(bold=True); x = rp.cell(i, 2, b); x.fill = CALC; x.number_format = '#,##0.00'
        rp.cell(i, 3, c).font = Font(color='5B6880', italic=True)
    rp['B11'].number_format = '0.0%'
    for nome, cella in (('IMPONIBILE', 'B6'), ('TOTIVA', 'B8'), ('MLCREALE', 'B11')):
        wb.defined_names[nome] = DefinedName(nome, attr_text="Riepilogo!$%s$%s" % (cella[0], cella[1:]))

    # ---------------- Riepilogo Ordine (come il pannello di Albert, si aggiorna mentre compili)
    ro = wb.create_sheet('RiepilogoOrdine', 4)
    _testa(ro, 1, ['Sezione', 'Voce (come in Albert)', 'Valore', 'Come si calcola'], [16, 50, 16, 76])
    vo = [
        ('DATI PREVENTIVO', 'Prev. Standard', '=PREVSTD', 'costi (con maggiorazioni notturno/trasferta/festivo) ÷ (1 − MLC 55%)'),
        ('', 'Prev. Reale', '=NETTO-ROUND(NETTO*SCONTO/100,2)', 'somma dei prezzi netti delle fasi (forzati inclusi), meno lo sconto'),
        ('', 'Totale Costi', '=COSTI', 'ore × costo orario × (1 + maggiorazioni) + materiali'),
        ('', 'Materiale Preventivato', '=MATERIALE', 'costo materiale × quantità'),
        ('', 'MLC Standard', '=IF(C2=0,0,(C2-C4)/C2)', '55% salvo maggiorazioni sul prezzo'),
        ('', 'MLC Reale', '=IF(C3=0,0,(C3-C4)/C3)', 'scende con sconti, prezzi forzati più bassi e maggiorazioni sui costi'),
        ('', 'Oneri di sicurezza, Contributo Strutture, Contributo Marketing', '=ROUND(C3*ONERI/100,2)', '% oneri (9,18) sul Prev. Reale'),
        ('', 'Oneri Finanziamento', '=ONERI_FIN', 'Albert: calcolati al salvataggio (da verificare su pratica condominiale)'),
        ('', 'Magg. Cessioni', '=MAGG_CESS', ''),
        ('', 'Magg. Finanziamento', '=MAGG_FIN', ''),
        ('', 'Maggiorazione Segnalatori', '=MAGG_SEGN', ''),
        ('SALES', 'Ore Deliberate', '=ORE', 'a preventivo = ore manodopera; diventano «deliberate» con la delibera'),
        ('', 'MLC Deliberata', '=C7', ''),
        ('', 'Deliberato Reale', '=C3', 'dopo la delibera'),
        ('', 'Venduto', '=C3+C8+C9+C10+C11+C12', 'Prev. Reale + oneri (+ eventuali maggiorazioni), IVA esclusa — Albert: 1.940,98 su 1.777,78'),
        ('FINANCE', 'Certificato', 0, 'in cantiere'), ('', 'Fatturato', 0, ''), ('', 'Incassato', 0, ''),
        ('OPERATION', 'Ore Pianificate', 0, 'in programmazione'), ('', 'Ore Consuntivate', 0, ''), ('', 'Materiale Consuntivato', 0, ''),
        ('', '% Incidenza Materiali', '=IF(C4=0,0,C5/C4)', 'a preventivo: materiale / costi'), ('', 'MDO Consuntivata', 0, ''),
        ('', '% Incidenza MDO', '=IF(C4=0,0,(C4-C5)/C4)', 'a preventivo: manodopera / costi'), ('', '% Avanzamento SAL', 0, ''), ('', 'Valore Prodotto', 0, ''),
    ]
    for i, (a2, b2, c2, d2) in enumerate(vo, 2):
        ro.cell(i, 1, a2).font = Font(bold=True, color=BLU); ro.cell(i, 2, b2)
        x = ro.cell(i, 3, c2); x.fill = CALC
        x.number_format = '0.00%' if ('MLC' in b2 or '%' in b2) else '#,##0.00'
        ro.cell(i, 4, d2).font = Font(color='5B6880', italic=True)
    ro.conditional_formatting.add('C7', CellIsRule(operator='lessThan', formula=['0.55'], fill=PatternFill('solid', fgColor=ROSSO)))
    ro.conditional_formatting.add('C7', CellIsRule(operator='greaterThanOrEqual', formula=['0.55'], fill=PatternFill('solid', fgColor=VERDE)))
    # Variazioni: cosa succede al riepilogo cambiando una cosa alla volta (rispetto al preventivo attuale)
    r0 = len(vo) + 4
    ro.cell(r0, 1, 'VARIAZIONI (una alla volta, sul preventivo attuale)').font = Font(bold=True, color=BLU)
    _testa(ro, r0 + 1, ['Variazione', 'Prev. Reale', 'Totale Costi', 'MLC Reale', 'Venduto'])
    var = [('Preventivo attuale', '=C3', '=C4'),
           ('Sconto 5%', '=C3*0.95', '=C4'), ('Sconto 10%', '=C3*0.9', '=C4'), ('Sconto 15%', '=C3*0.85', '=C4'),
           ('Tutto in Notturno (+28% MDO)', '=C3', '=C4+(C4-C5)*MAGG_NOTT/100'), ('Tutto in Trasferta (+10% MDO)', '=C3', '=C4+(C4-C5)*MAGG_TRAS/100'),
           ('Tutto Festivo (+45% MDO)', '=C3', '=C4+(C4-C5)*MAGG_FEST/100'),
           ('Difficoltà −20%', '=C3*0.8', '=(C4-C5)*0.8+C5'), ('Prezzo forzato −10% su tutte le fasi', '=C3*0.9', '=C4'),
           ('Costo orario +10%', '=C3', '=(C4-C5)*1.1+C5')]
    for k, (nm, pr_, co_) in enumerate(var):
        rr = r0 + 2 + k
        ro.cell(rr, 1, nm); ro.cell(rr, 2, pr_); ro.cell(rr, 3, co_)
        ro.cell(rr, 4, '=IF(B{r}=0,0,(B{r}-C{r})/B{r})'.format(r=rr)); ro.cell(rr, 5, '=B{r}*(1+ONERI/100)'.format(r=rr))
        for j in (2, 3, 5):
            ro.cell(rr, j).number_format = '#,##0.00'
        ro.cell(rr, 4).number_format = '0.00%'
    ro.conditional_formatting.add('D%d:D%d' % (r0 + 2, r0 + 1 + len(var)), CellIsRule(operator='lessThan', formula=['0.55'], fill=PatternFill('solid', fgColor=ROSSO)))
    wb.defined_names['MLCREALE_RO'] = DefinedName('MLCREALE_RO', attr_text="RiepilogoOrdine!$C$7")

    # ---------------- Condizioni (tabella aziendale) e metodi Albert
    co = wb.create_sheet('Condizioni')
    _testa(co, 1, ['Da €', 'A €', 'Condizione A', 'Condizione B', 'Condizione C'], [12, 12, 60, 60, 60])
    for f in condizioni['fasce']:
        co.append([f['da'], f['a'] if f['a'] is not None else 99999999, f['A'], f['B'], f['C']])
    co.append([]); co.append(['Finanziamento', '', condizioni['finanziamento']['testo']])
    ma = wb.create_sheet('MetodiAlbert')
    _testa(ma, 1, ['Voce in Albert (testo)', 'Tipo'], [120, 26])
    for t in metodi['automatici']:
        ma.append([t, 'Automatico'])
    for t in metodi['daApprovare']:
        ma.append([t, 'Automatico · DA APPROVARE'])
    n_ma = 1 + len(metodi['automatici']) + len(metodi['daApprovare'])

    # ---------------- Pagamento
    pg = wb.create_sheet('Pagamento', 4)
    _testa(pg, 1, ['Voce', 'Valore'], [44, 120])
    norm = lambda c: 'SUBSTITUTE(SUBSTITUTE(UPPER({0})," DALLA FINE DEI LAVORI"," FINE DEI LAVORI"),"A 30GG FINE LAVORI","A 30GG FINE DEI LAVORI")'.format(c)
    pv = [
        ('Imponibile (fascia)', '=IMPONIBILE'),
        ('Finanziamento', '=FIN'),
        ('Condizione scelta (A/B/C)', '=CONDIZ'),
        ('Testo della condizione', '=IF(FIN<>"No",Condizioni!C%d,IFERROR(INDEX(Condizioni!$C$2:$E$7,MATCH(IMPONIBILE,Condizioni!$A$2:$A$7,1),MATCH(CONDIZ,{"A","B","C"},0)),""))' % (len(condizioni['fasce']) + 3)),
        ('Disponibile in questa fascia?', '=IF(FIN<>"No","—",IF(B5="","⚠ la condizione scelta non esiste in questa fascia: usa A","sì"))'),
        ('Voce di Albert corrispondente', '=IF(FIN<>"No","Finanziamento: vedi foglio Finanziamento",IFERROR(INDEX(MetodiAlbert!$A$2:$A$%d,MATCH(%s,INDEX(%s,0),0)),"⚠ nessuna voce identica in Albert: scegli la più vicina"))'
         % (n_ma, norm('B5'), norm('MetodiAlbert!$A$2:$A$%d' % n_ma))),
        ('Tipo in Albert', '=IFERROR(INDEX(MetodiAlbert!$B$2:$B$%d,MATCH(B7,MetodiAlbert!$A$2:$A$%d,0)),"")' % (n_ma, n_ma)),
        ('Avviso', '=IF(ISNUMBER(SEARCH("APPROVARE",B8)),"⚠ metodo «Da approvare» in Albert: serve l’approvazione","ok")'),
    ]
    for i, (a, b) in enumerate(pv, 2):
        pg.cell(i, 1, a).font = Font(bold=True); x = pg.cell(i, 2, b); x.fill = CALC; x.alignment = Alignment(wrap_text=True)
    pg['B2'].number_format = '#,##0.00'
    pg.cell(12, 1, 'Rate (senza finanziamento)').font = Font(bold=True, color=BLU)
    _testa(pg, 13, ['Rata', 'Importo IVA esclusa · % · descrizione'])
    for k in range(8):
        r = 14 + k
        pg.cell(r, 1, k + 1)
        pg.cell(r, 2, '=IFERROR(TRIM(INDEX(TEXTSPLIT($B$5,"+"),%d)),"")' % (k + 1))
    pg.cell(23, 1, 'Nota').font = Font(italic=True)
    pg.cell(23, 2, 'In Albert il testo usa «A 30GG FINE DEI LAVORI»: il confronto ignora questa differenza. Le voci «Da approvare» restano ammesse ma con avviso.')

    # ---------------- Finanziamento (Tasso 0)
    fn = wb.create_sheet('Finanziamento', 5)
    _testa(fn, 1, ['Voce', 'Valore', 'Note'], [52, 18, 70])
    fv = [
        ('Totale lavori compreso oneri e IVA', '=TOTIVA', 'Albert: «Totale importo lavori compreso Oneri, Maggiorazioni, IVA»', False),
        ('Numero di condòmini', '=NCOND', 'dalla Pratica (1–1000): non cambia rata, TAN e TAEG', False),
        ('Numero di condòmini che aderiscono', '=NADER', 'dalla Pratica; minimo 4: da qui dipendono rata a testa e quota massima', False),
        ('Totale millesimi di chi finanzia', 750, 'su 1000', True),
        ('Numero rate', 60, 'da 19 a 60', True),
        ('Anticipo in % (minimo 10)', 10, '', True),
        ('Spese istruttorie (€)', 250, 'scheda Sella', True),
        ('Incasso per rata (€)', 3.90, 'scheda Sella', True),
        ('Quota dei lavori di chi aderisce', '=ROUND(B2*B5/1000,2)', '', False),
        ('Quota di chi NON aderisce (paga come anticipo)', '=B2-B10', '«Anticipo con IVA per i condòmini che non aderiscono»', False),
        ('Anticipo con IVA di chi aderisce', '=ROUND(B10*B7/100,2)', '', False),
        ('Anticipo totale (aderenti + non aderenti)', '=B11+B12', '«Anticipo con IVA»', False),
        ('Percentuale finanziata sul totale', '=IF(B2=0,0,(B10-B12)/B2)', '', False),
        ('Finanziato Banca Sella con IVA', '=B10-B12+B8', 'comprese le spese istruttorie', False),
        ('Totale rata mensile del condominio', '=IF(B6=0,0,ROUND(B15/B6+B9,2))', '', False),
        ('Rata media per condòmino aderente', '=IF(B4=0,0,ROUND(B16/B4,2))', '≤ 200 €/mese', False),
        ('Rata per 100 millesimi', '=IF(B5=0,0,ROUND(B16*100/B5,2))', '', False),
        ('Finanziato medio per condòmino aderente', '=IF(B4=0,0,ROUND(B15/B4,2))', '≤ 10.000 € (media)', False),
        ('Costo del finanziamento (istruttoria + incassi)', '=B8+B9*B6', 'TAN 0: nessun interesse', False),
        ('TAEG stimato (indicativo)', '=IFERROR(((1+RATE(B6,-B16,B15-B8-16))^12-1),0)', 'istruttoria, incassi e bollo 16 €; quello ufficiale lo dà la banca', False),
    ]
    for i, (a, b, c, inp) in enumerate(fv, 2):
        fn.cell(i, 1, a).font = Font(bold=True); x = fn.cell(i, 2, b); x.fill = INPUT if inp else CALC
        x.number_format = '0.00%' if 'TAEG' in a or 'Percentuale' in a else '#,##0.00'
        fn.cell(i, 3, c).font = Font(color='5B6880', italic=True)
    _aiuto(fn, [('B3', 'Numero di condòmini', 'Tutti i condòmini dell’edificio (in Albert arriva dall’elenco partecipanti).'),
                ('B4', 'Condòmini che aderiscono', 'Chi paga a rate. Minimo 4. Chi non aderisce paga la sua quota come anticipo.'),
                ('B5', 'Millesimi di chi finanzia', 'Somma dei millesimi dei soli aderenti (su 1000).'),
                ('B6', 'Numero rate', 'Da 19 a 60. Più rate = rata più bassa (limite 200 €/mese a condòmino).'),
                ('B7', 'Anticipo %', 'Minimo 10% per chi aderisce.'),
                ('B8', 'Spese istruttorie', 'Scheda Sella: 250 € per pratica.'), ('B9', 'Incasso per rata', 'Scheda Sella: 3,90 € per rata del condominio.')])
    fn.cell(24, 1, 'Controlli').font = Font(bold=True, color=BLU)
    ctrl = [('Importo tra 10.000 e 200.000 € IVA compresa', '=AND(B2>=10000,B2<=200000)'),
            ('Almeno 4 condòmini aderenti', '=B4>=4'), ('Aderenti ≤ condòmini', '=B4<=B3'),
            ('Durata tra 19 e 60 rate', '=AND(B6>=19,B6<=60)'), ('Anticipo almeno 10%', '=B7>=10'),
            ('Rata media ≤ 200 € per condòmino', '=B17<=200'), ('Finanziato medio ≤ quota massima (10.000 − 250/aderenti)', '=B19<=10000-250/MAX(1,B4)')]
    for i, (a, f) in enumerate(ctrl, 25):
        fn.cell(i, 1, a); fn.cell(i, 2, '=IF(%s,"ok","⚠ NO")' % f[1:])
    fn.conditional_formatting.add('B25:B31', FormulaRule(formula=['LEFT(B25,1)="⚠"'], fill=PatternFill('solid', fgColor=ROSSO)))
    fn.conditional_formatting.add('B25:B31', CellIsRule(operator='equal', formula=['"ok"'], fill=PatternFill('solid', fgColor=VERDE)))

    # ---------------- Tasso Esposto (Albert «Calcola»: rata = PMT(TAN/12, n, valore + istruttoria))
    fn.cell(34, 1, 'FINANZIAMENTO TASSO ESPOSTO (interessi a carico del cliente)').font = Font(bold=True, color=BLU)
    te = [('Valore da finanziare con IVA', '=ROUND(TOTIVA*0.5,2)', 'scegli tu (non oltre il totale)', True),
          ('Numero rate (19–60)', 60, '', True),
          ('TAN %', 10.52, 'Albert 12/10/2026: 10,50–10,54% (vedi SimulazioniAlbert)', True),
          ('Spese istruttoria finanziate (€)', 250, 'ricavate dalle rate di Albert', True),
          ('Numero condòmini', '=B3', '', False), ('Condòmini che aderiscono', '=B4', '', False),
          ('Importo della singola rata (condominio)', '=ROUND(PMT(B37/100/12,B36,-(B35+B38)),2)', 'come «Importo della Singola Rata» di Albert', False),
          ('TAEG stimato', '=(1+RATE(B36,-(B41+Finanziamento!B9),B35-16))^12-1', 'rata + 3,90 € incasso, importo − 16 € bollo: riproduce Albert (12,11% vs 12,12% a 60 rate)', False),
          ('Anticipo con IVA (totale − finanziato)', '=MAX(0,TOTIVA-B35)', '', False),
          ('Anticipo in %', '=IF(TOTIVA=0,0,B43/TOTIVA)', '', False),
          ('Rata per singolo condòmino aderente', '=IF(B40=0,0,ROUND(B41/B40,2))', '', False),
          ('Totale rate per condòmino', '=B45*B36', 'Albert: quota massima finanziabile ≈ 10.000 € a condòmino', False),
          ('Interessi e spese totali', '=B41*B36-B35', 'quanto costa in più rispetto al pagamento diretto', False)]
    for i, (a2, b2, c2, inp) in enumerate(te, 35):
        fn.cell(i, 1, a2).font = Font(bold=True); x = fn.cell(i, 2, b2); x.fill = INPUT if inp else CALC
        x.number_format = '0.00%' if ('TAEG' in a2 or 'Anticipo in %' in a2) else '#,##0.00'
        fn.cell(i, 3, c2).font = Font(color='5B6880', italic=True)
    _aiuto(fn, [('B35', 'Valore da finanziare', 'Tasso Esposto: quanto si finanzia (IVA compresa), non oltre il totale lavori.'),
                ('B36', 'Numero rate', 'Da 19 a 60, come la tendina di Albert.'), ('B37', 'TAN %', 'Albert 12/10/2026: 10,50–10,54%. Aggiornalo se cambia.'),
                ('B38', 'Istruttoria finanziata', '250 €: Albert la aggiunge al capitale della rata.')])
    if simulazioni:
        sa = wb.create_sheet('SimulazioniAlbert')
        _testa(sa, 1, ['Condòmini', 'Aderenti', 'Valore finanziato', 'Rate', 'Rata', 'TAN %', 'TAEG %', 'Anticipo %', 'Anticipo con IVA', 'Rata per condòmino', 'Totale rate / quota max'],
               [11, 10, 15, 7, 11, 9, 9, 11, 15, 16, 26])
        for x in simulazioni:
            if not x.get('tan'):
                continue
            num = lambda v: float(v) if v not in (None, '') else None
            sa.append([x['c'], x['a'], x['val'], x['rate'], num(x['rata']), num(x['tan']), num(x['taeg']), num(x['anticipo']), num(x['antIva']),
                       round(num(x['rataCond']), 2) if x.get('rataCond') else None, x.get('quota', '')])
        sa.cell(sa.max_row + 2, 1, 'Fonte: «Calcola» del Finanziamento Tasso Esposto in Albert, pratica 26IT001067452, 12/10/2026, su lavori di prova (nulla salvato).').font = Font(italic=True, color='5B6880')

    # ---------------- Condomini: come il numero di condòmini (1–1000) incide su preventivo e finanziamento
    cn = wb.create_sheet('Condomini', 6)
    _testa(cn, 1, ['Condòmini', 'Aderenti (adesione %)', 'Spesa media a condòmino (IVA compresa)', 'Finanziato per aderente (Tasso 0)',
                   'Rata a testa Tasso 0 (60 rate)', 'Rate minime per stare ≤ 200 €/mese', 'Rata a testa Tasso Esposto (60 rate)', 'Quota massima finanziabile a condòmino',
                   'Esito finanziamento'], [11, 14, 18, 18, 16, 16, 18, 18, 50])
    punti = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200, 300, 500, 750, 1000]
    fin0 = '(TOTIVA*ADESIONE/100*(1-Finanziamento!$B$7/100)+Finanziamento!$B$8)'
    for k, nc in enumerate(punti, 2):
        cn.cell(k, 1, nc)
        cn.cell(k, 2, '=MIN(A{r},ROUND(A{r}*ADESIONE/100,0))'.format(r=k))
        cn.cell(k, 3, '=ROUND(TOTIVA/A{r},2)'.format(r=k))
        cn.cell(k, 4, '=IF(B{r}=0,0,ROUND({f}/B{r},2))'.format(r=k, f=fin0))
        cn.cell(k, 5, '=IF(B{r}=0,0,ROUND(({f}/60+Finanziamento!$B$9)/B{r},2))'.format(r=k, f=fin0))
        cn.cell(k, 6, '=IF(B{r}=0,"—",MAX(19,ROUNDUP(D{r}/(200-Finanziamento!$B$9/B{r}),0)))'.format(r=k))
        cn.cell(k, 7, '=IF(B{r}=0,0,ROUND(PMT(Finanziamento!$B$37/1200,60,-(TOTIVA*ADESIONE/100+Finanziamento!$B$38))/B{r},2))'.format(r=k))
        cn.cell(k, 8, '=IF(B{r}=0,0,ROUND(10000-250/B{r},2))'.format(r=k))
        cn.cell(k, 9, '=IF(B{r}<4,"⚠ meno di 4 aderenti: niente finanziamento",IF(D{r}>H{r},"⚠ quota per aderente oltre il massimo: più anticipo o più aderenti",IF(F{r}>60,"⚠ servirebbero più di 60 rate",IF(OR(TOTIVA<10000,TOTIVA>200000),"⚠ importo fuori 10.000–200.000 €","ok"))))'.format(r=k))
        for j in range(3, 9):
            if j != 6:
                cn.cell(k, j).number_format = '#,##0.00'
    n = len(punti) + 1
    rr = n + 2
    note = ['Cosa cambia con il numero di condòmini (verificato su 95 calcoli di Albert, 12/10/2026):',
            '• il preventivo (prezzi, costi, MLC, oneri, venduto) NON dipende dal numero di condòmini;',
            '• nel finanziamento TAN, TAEG e rata del condominio NON cambiano: conta quanti ADERISCONO;',
            '• rata a testa = rata del condominio ÷ aderenti; quota massima finanziabile = 10.000 − 250 ÷ aderenti (come Albert);',
            '• servono almeno 4 aderenti; chi non aderisce paga la sua quota come anticipo;',
            '• la spesa media a condòmino è indicativa: la ripartizione vera è per millesimi. Adesione % in Pratica!B27.']
    for k, t in enumerate(note):
        cn.cell(rr + k, 1, t).font = Font(bold=(k == 0), color=BLU if k == 0 else '16233D')
    cn.conditional_formatting.add('I2:I%d' % n, FormulaRule(formula=['LEFT(I2,1)="⚠"'], fill=PatternFill('solid', fgColor=ROSSO)))
    cn.conditional_formatting.add('I2:I%d' % n, CellIsRule(operator='equal', formula=['"ok"'], fill=PatternFill('solid', fgColor=VERDE)))
    cn.freeze_panes = 'A2'

    # ---------------- Simulazioni: 10–15 condòmini, adesione 100/80/60/50%, 24/36/60 rate
    sm = wb.create_sheet('Simulazioni', 6)
    _testa(sm, 1, ['Condòmini', 'Adesione %', 'Aderenti', 'Millesimi aderenti', 'Rate', 'Anticipo aderenti', 'Anticipo non aderenti',
                   'Finanziato Sella', 'Rata condominio', 'Rata media aderente', 'Finanziato medio', 'TAEG stimato', 'Esito'],
           [11, 11, 10, 15, 7, 15, 17, 15, 15, 16, 15, 12, 40])
    r = 2
    for cnd in range(10, 16):
        for ad in (100, 80, 60, 50):
            for rate in (24, 36, 60):
                sm.cell(r, 1, cnd); sm.cell(r, 2, ad / 100); sm.cell(r, 5, rate)
                sm.cell(r, 3, '=ROUNDDOWN(A{r}*B{r},0)'.format(r=r))
                sm.cell(r, 4, '=ROUND(1000*B{r},0)'.format(r=r))     # ipotesi: millesimi proporzionali all'adesione
                sm.cell(r, 6, '=ROUND(TOTIVA*D{r}/1000*Finanziamento!$B$7/100,2)'.format(r=r))
                sm.cell(r, 7, '=ROUND(TOTIVA*(1000-D{r})/1000,2)'.format(r=r))
                sm.cell(r, 8, '=ROUND(TOTIVA*D{r}/1000-F{r}+Finanziamento!$B$8,2)'.format(r=r))
                sm.cell(r, 9, '=ROUND(H{r}/E{r}+Finanziamento!$B$9,2)'.format(r=r))
                sm.cell(r, 10, '=IF(C{r}=0,0,ROUND(I{r}/C{r},2))'.format(r=r))
                sm.cell(r, 11, '=IF(C{r}=0,0,ROUND(H{r}/C{r},2))'.format(r=r))
                sm.cell(r, 12, '=IFERROR((1+RATE(E{r},-I{r},H{r}-Finanziamento!$B$8-16))^12-1,0)'.format(r=r))
                sm.cell(r, 13, '=IF(C{r}<4,"⚠ meno di 4 aderenti",IF(J{r}>200,"⚠ rata oltre 200 €: allunga",IF(K{r}>10000,"⚠ oltre 10.000 € medi",IF(OR(TOTIVA<10000,TOTIVA>200000),"⚠ importo fuori limiti","ok"))))'.format(r=r))
                sm.cell(r, 2).number_format = '0%'; sm.cell(r, 12).number_format = '0.00%'
                for j in (6, 7, 8, 9, 10, 11):
                    sm.cell(r, j).number_format = '#,##0.00'
                r += 1
    sm.cell(r + 1, 1, 'Ipotesi: millesimi degli aderenti proporzionali alla % di adesione; chi non aderisce paga la sua quota come anticipo. TAEG = stima su istruttoria e incassi.').font = Font(italic=True, color='5B6880')
    sm.conditional_formatting.add('M2:M%d' % (r - 1), FormulaRule(formula=['LEFT(M2,1)="⚠"'], fill=PatternFill('solid', fgColor=ROSSO)))
    sm.freeze_panes = 'A2'

    # ---------------- Avvisi
    av = wb.create_sheet('Avvisi', 7)
    _testa(av, 1, ['Controllo (come in Albert)', 'Esito'], [70, 50])
    avv = [('Note compilate (obbligatorie)', '=IF(NOTE="","⚠ mancano le note","ok")'),
           ('Almeno una lavorazione', '=IF(NETTO>0,"ok","⚠ nessuna lavorazione")'),
           ('Righe lavorazioni senza problemi', '=IF(COUNTIF(Lavorazioni!P:P,"⚠*")=0,"ok","⚠ "&COUNTIF(Lavorazioni!P:P,"⚠*")&" righe da correggere")'),
           ('Difficoltà ≤ 100', '=IF(COUNTIF(Lavorazioni!D:D,">100")=0,"ok","⚠ difficoltà oltre 100")'),
           ('Sconto ≤ 10%', '=IF(SCONTO<=10,"ok","⚠ sconto elevato: motivazione per Albert")'),
           ('Metodo di pagamento', '=IF(FIN<>"No","finanziamento",Pagamento!B9)'),
           ('MLC ≥ 55%', '=IF(MLCREALE>=0.55,"ok","⚠ MLC sotto il 55%: "&TEXT(MLCREALE,"0,0%"))'),
           ('Documento', '=Riepilogo!B12'), ('Area Manager', '=Riepilogo!B13'),
           ('Finanziamento: controlli', '=IF(FIN="No","—",IF(COUNTIF(Finanziamento!B25:B31,"⚠*")=0,"ok","⚠ vedi foglio Finanziamento"))')]
    for i, (a, f) in enumerate(avv, 2):
        av.cell(i, 1, a); av.cell(i, 2, f)
    av.conditional_formatting.add('B2:B20', FormulaRule(formula=['LEFT(B2,1)="⚠"'], fill=PatternFill('solid', fgColor=ROSSO)))

    # ---------------- PerAlbert
    pa = wb.create_sheet('PerAlbert', 8)
    _testa(pa, 1, ['Campo Albert', 'Valore da inserire'], [52, 100])
    pv2 = [('Pratica', '=Pratica!B2'), ('Sede *', '=Pratica!B6'), ('Responsabile Commerciale', '=Pratica!B7'), ('Coordinatore', '=Pratica!B24'), ('Note *', '=NOTE'), ('% oneri sicurezza, contributo strutture, contributo marketing', '=ONERI'),
           ('Abilita finanziamento', '=IF(FIN="No","NO","SÌ — "&FIN)'),
           ('Metodo pagamento *', '=IF(FIN<>"No","(finanziamento)",Pagamento!B7)'),
           ('Lavorazioni (una riga per macrofase; fasi spuntate con difficoltà e quantità)', 'vedi tabella sotto')]
    for i, (a, f) in enumerate(pv2, 2):
        pa.cell(i, 1, a).font = Font(bold=True); pa.cell(i, 2, f)
    _testa(pa, 12, ['Macrofase', 'Fase · difficoltà · quantità · unità · prezzo netto'])
    for k in range(RIGHE_LAV):
        r = 13 + k; s = 2 + k
        pa.cell(r, 1, '=IF(Lavorazioni!C{s}="","",Lavorazioni!B{s})'.format(s=s))
        pa.cell(r, 2, '=IF(Lavorazioni!C{s}="","",Lavorazioni!C{s}&" · diff. "&IF(Lavorazioni!D{s}="",100,Lavorazioni!D{s})&" · "&Lavorazioni!E{s}&" "&Lavorazioni!F{s}&" · € "&TEXT(Lavorazioni!L{s},"#.##0,00"))'.format(s=s))

    for ws in wb.worksheets:
        ws.sheet_view.zoomScale = 110
    ordine = ['Tutorial', 'Preventivo', 'Pratica', 'Lavorazioni', 'Riepilogo', 'RiepilogoOrdine', 'Pagamento', 'Finanziamento', 'Condomini', 'Simulazioni', 'Avvisi', 'PerAlbert']
    wb._sheets = [wb[n] for n in ordine if n in wb.sheetnames] + [w for w in wb._sheets if w.title not in ordine]
    wb.active = 0
    wb.save(percorso)
    return percorso


# ------------------------------------------------------------------ v3.14.0 dallo stato della pagina VinS all'xlsx

def da_stato(stato, percorso, catalogo, condizioni, metodi, simulazioni=None, coordinatori=None):
    """genera il preventivatore e lo compila con lo stato della pagina «Preventivo come Albert» di VinS"""
    genera(percorso, catalogo, condizioni, metodi, simulazioni, coordinatori)
    wb = openpyxl.load_workbook(percorso)
    pr, pv, fn = wb['Pratica'], wb['Preventivo'], wb['Finanziamento']
    par = stato.get('parametri') or {}
    for cella, val in (('B2', stato.get('codice')), ('B3', stato.get('cliente')), ('B4', stato.get('tipo')), ('B5', stato.get('edificio')),
                       ('B6', stato.get('sede')), ('B7', stato.get('responsabile')), ('B8', stato.get('note')), ('B9', par.get('oneri')),
                       ('B10', par.get('costoOra')), ('B11', par.get('squadra')), ('B12', par.get('sconto')), ('B13', par.get('iva')),
                       ('B14', par.get('mlc')), ('B15', par.get('nott')), ('B16', par.get('tras')), ('B17', par.get('fest')),
                       ('B22', (stato.get('fin') or {}).get('tipo') or 'No'), ('B23', stato.get('condizione') or 'A'), ('B24', stato.get('coordinatore')),
                       ('B25', (stato.get('fin') or {}).get('condomini')), ('B26', (stato.get('fin') or {}).get('aderenti'))):
        if val not in (None, ''):
            pr[cella] = val
    avvisi = []
    for b, riga in enumerate((stato.get('righe') or [])[:BLOCCHI]):
        hd = P0 + b * PASSO
        pv['C%d' % hd] = riga.get('macrofase')
        for col, k in (('F', 'notturno'), ('H', 'trasferta'), ('J', 'festivo')):
            if riga.get(k):
                pv['%s%d' % (col, hd)] = 'sì'
        attive = [f for f in riga.get('fasi') or [] if f.get('attiva')]
        if len(attive) > FASI_BLOCCO:
            avvisi.append('%s: %d fasi, nel file ne entrano %d' % (riga.get('macrofase'), len(attive), FASI_BLOCCO))
        for p, f in enumerate(attive[:FASI_BLOCCO]):
            r = hd + 1 + p
            pv['C%d' % r] = f.get('fase'); pv['E%d' % r] = f.get('diff') or 100; pv['F%d' % r] = f.get('q') or 0
            if f.get('forzato') not in (None, ''):
                pv['J%d' % r] = f['forzato']
    if len(stato.get('righe') or []) > BLOCCHI:
        avvisi.append('%d macrofasi: nel file ne entrano %d' % (len(stato['righe']), BLOCCHI))
    fi = stato.get('fin') or {}
    for cella, k in (('B5', 'millesimi'), ('B6', 'rate'), ('B7', 'anticipo'),
                     ('B35', 'valore'), ('B36', 'rateEsposto'), ('B37', 'tan')):
        if fi.get(k) not in (None, ''):
            fn[cella] = fi[k]
    wb.save(percorso)
    return avvisi
