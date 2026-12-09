"""VinS Realized · SCHEDA PUNTEGGIO da fornire agli interlocutori del Comune (22/11/2026).
Pagina A4 per il Comune (stampa/PDF dal browser): indice di margine di miglioramento con le sue voci, posizione rispetto a Consip, tipologie di possibilità,
criticità da affrontare e come si può migliorare. Solo fatti del Comune da fonti pubbliche; nessun nome di fornitore, nessun prezzo, nessuna offerta;
non contiene i criteri commerciali interni (es. commissariamento, raggiungibilità degli uffici). Il documento può circolare e essere richiesto da terzi."""
import os, base64, datetime, html as H
import scheda_comune as SC
QUI = os.path.dirname(os.path.abspath(__file__)); LOGO = os.path.join(os.path.dirname(QUI), 'layout-realized', 'img', 'logo-realized-colori.png')
e = lambda x: H.escape(str(x if x is not None else ''))
SOGLIA_DIRETTO = 140000
def _logo():
    try: return 'data:image/png;base64,' + base64.b64encode(open(LOGO, 'rb').read()).decode()
    except Exception: return ''
import fonti_link as FL
def fascia(v):
    """(etichetta, colore, indicazione): verde = verifica consigliata, giallo = opportuna, rosso = non prioritaria"""
    return ('Margine contenuto', '#dc2626', 'Verifica non prioritaria') if v < 20 else ('Margine moderato', '#d97706', 'Verifica opportuna') if v < 40 else ('Margine significativo', '#16a34a', 'Verifica consigliata')
def voci(d):
    """voci dell'indice per il Comune (solo criteri oggettivi): [(titolo, punti, perché)]"""
    cal, _ = SC.punteggio_dettaglio(d); V = []
    for a, b, n in cal:
        if a.startswith('Comune commissariato') or a.startswith('Ufficio tecnico raggiungibile'): continue
        t = {'Spesa per energia 2024': 'Peso della spesa per energia elettrica', 'Spesa per abitante sopra la mediana': 'Spesa per abitante sopra la mediana provinciale',
             'Nessun contratto energia trovato': 'Nessun contratto sull’energia nei dati pubblici', 'In convenzione Consip': 'Acquisto già in convenzione Consip',
             'Contratti di servizio luce / illuminazione': 'Contratti di servizio luce o illuminazione pubblica', 'Mesi senza pagamenti': 'Mesi senza pagamenti per energia'}.get(a, a)
        V.append((t, b, n))
    return V
def indice(V): return max(0.0, round(sum(x[1] for x in V), 1))
def valore_contratto(d):
    s = [d['sp'][a] for a in ('2023', '2024', '2025') if d['sp'].get(a)]
    if not s: return None
    ult = d['sp'].get('2025') or s[-1]; ann = ult / 1.22
    return {'annuo': ann, 'triennio': ann * 3}
def possibilita(d):
    prof, qual, E = d['prof'], d['qual'], d['E']; v = valore_contratto(d); P = []
    P.append(('Verifica dei parametri di prezzo Consip', 'Sempre', 'Confronto tra prezzo fatturato e parametri della convenzione per lo stesso periodo.'))
    P.append(('Controllo delle fatture (Bill Audit)', 'Sempre', 'Una bolletta recente (2025) per partire; poi elenco POD e fatture di 12 mesi.'))
    if prof['canale'] != 'consip': P.append(('Adesione alla convenzione Consip', 'Se è disponibile e conveniente', 'Atto del Comune: ordinativo di fornitura sulla convenzione in vigore.'))
    if v:
        if v['triennio'] <= SOGLIA_DIRETTO: P.append(('Affidamento diretto motivato', 'Valore stimato del contratto sotto 140.000 €', f'Valore indicativo: ≈ {SC.eur(v["annuo"])} l’anno, ≈ {SC.eur(v["triennio"])} su tre anni (imponibile).'))
        else:
            P.append(('Procedura negoziata o gara', 'Valore stimato del contratto sopra 140.000 € (su più anni)', f'Valore indicativo: ≈ {SC.eur(v["annuo"])} l’anno, ≈ {SC.eur(v["triennio"])} su tre anni (imponibile). La durata decide la fascia.'))
            if not qual.get('qualificato'): P.append(('Centrale di committenza o soggetto aggregatore', 'Comune non qualificato ANAC, sopra 140.000 €', 'Il Comune può procedere da solo solo sotto 140.000 €.'))
    return P
def criticita(d):
    c, E, prof, qual, var = d['c'], d['E'], d['prof'], d['qual'], d['var']; C = []
    if prof['canale'] == 'nessuno' or not E.get('nContrattiEE'): C.append(('Nessun CIG sull’energia', 'Nei dati ANAC 2023–25 non risultano CIG sull’energia elettrica.', 'Chiarire con quale atto si acquista (convenzione, proroga, altra stazione appaltante).'))
    if var[1] is not None and var[1] > 10: C.append(('Spesa in salita', f'Spesa 2025 {var[1]:+.0f}% sul 2024.', 'Verificare potenza impegnata, energia reattiva, ricalcoli e nuovi punti di prelievo.'))
    if prof['canale'] == 'diretto' and prof['nAffDiretti'] >= 3: C.append(('Affidamenti diretti ripetuti', f'{prof["nAffDiretti"]} affidamenti diretti sull’energia nei dati ANAC 2023–25.', 'Valutare un unico contratto o l’adesione a convenzione; il valore complessivo non va frazionato.'))
    if any('nessun pagamento' in n for n in E.get('note', [])): C.append(('Mesi senza pagamenti', 'Nei pagamenti pubblici (SIOPE) risultano mesi senza spesa per energia.', 'Possibili arretrati o conguagli: riconciliare fatture e pagamenti.'))
    sc = E.get('prossimaScadenza')
    if sc: C.append(('Scadenza del contratto', ('Scaduto (stima) il ' if sc < datetime.date.today().isoformat() else 'In scadenza (stima) il ') + SC.it(sc) + '.', 'Verificare se c’è una proroga e preparare per tempo la scelta successiva.'))
    if not qual.get('qualificato'): C.append(('Stazione appaltante non qualificata', 'Non risulta qualificazione ANAC per servizi e forniture.', 'Sopra 140.000 € serve una centrale di committenza o un soggetto aggregatore.'))
    if E.get('nLuce'): C.append(('Contratti di servizio luce', f'{E["nLuce"]} contratti di servizio luce o illuminazione nei dati ANAC.', 'Capire se l’energia è dentro un canone pluriennale e chi controlla i consumi reali.'))
    return C
def indicazione_consip(d):
    p = d['prof']; q = {'consip': 'Il Comune acquista in convenzione Consip. **Indicazione:** controllare che prezzi e parametri in fattura coincidano con quelli della convenzione e presidiarne la scadenza.',
        'diretto': 'Il Comune acquista con affidamenti diretti. **Indicazione:** verificare se il prezzo che si paga rispetta i parametri Consip della stessa edizione.',
        'gara': 'Il Comune acquista tramite gare o centrali di committenza. **Indicazione:** verificare l’allineamento del prezzo ai parametri Consip e le scadenze.',
        'nessuno': 'Non risultano CIG sull’energia. **Indicazione:** chiarire il titolo con cui si acquista e verificare i parametri di prezzo Consip.'}.get(p['canale'], '')
    return H.escape(q).replace('**Indicazione:**', '<b>Indicazione:</b>')
def html(ipa):
    d = SC.dati(ipa)
    if not d: return '<!doctype html><meta charset=utf-8><body>Comune non trovato'
    c, E, prof, qual, sp = d['c'], d['E'], d['prof'], d['qual'], d['sp']; V = voci(d); ind = indice(V); fa, col, cons_ = fascia(ind); cc = dict(c)
    ah = FL.ah; oggi = datetime.date.today()
    pc = (sp.get('2025') or 0) / c['abitanti'] if c['abitanti'] else 0; med = SC._media_prov(c['provincia'])
    cf_ = (c.get('cf') or '').zfill(11)
    riga = lambda a, b: f'<tr><td>{a}</td><td><b>{b}</b></td></tr>'
    spesa = ''.join('<td class="n"><b>' + ah(SC.kk(sp.get(an)), 'siope', cc) + '</b><br><small>' + an + '</small></td>' for an in ('2023', '2024', '2025'))
    cons = ('<tr>' + riga('In convenzione Consip', ah('Sì' if (E.get('consip') or prof['canale'] == 'consip') else 'Non risulta', 'consip', cc)) + '</tr>' + riga('Come acquista (ANAC 2023–25)', ah(prof['canaleNome'], 'anac', cc)) + riga('Adesioni a convenzione', ah(prof['nConvenzioni'], 'anac', cc)) + riga('Affidamenti diretti', ah(prof['nAffDiretti'], 'anac', cc)) + riga('Gare', ah(prof['nGare'], 'anac', cc))
            + riga('Qualificazione ANAC', ah(('livello ' + qual['livelloSF']) if qual.get('livelloSF') else ('solo lavori' if qual.get('qualificato') else 'non qualificata per servizi e forniture'), 'qualificazione', cc)) + (riga('Scadenza stimata del contratto', SC.it(E['prossimaScadenza'])) if E.get('prossimaScadenza') else ''))
    return f'''<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Scheda punteggio · {e(c["nome"])}</title>
<style>@page{{size:A4;margin:14mm 12mm 14mm}}*{{box-sizing:border-box}}body{{font:13px/1.5 Montserrat,Arial,sans-serif;color:#3b3d42;margin:0;background:#eef2f7}}.pag{{max-width:820px;margin:0 auto;background:#fff;padding:22px 28px}}
h1{{font-size:22px;color:#191825;margin:10px 0 2px}}h2{{font-size:15px;color:#0073E6;margin:18px 0 6px;border-bottom:2px solid #0073E6;padding-bottom:3px}}table{{border-collapse:collapse;width:100%}}td,th{{padding:5px 8px;border-bottom:1px solid #e5e7eb;text-align:left;vertical-align:top}}th{{background:#f3f6fa;font-size:12px}}.n{{text-align:right}}
.top{{display:flex;justify-content:space-between;align-items:center;border-bottom:5px solid #0073E6;padding-bottom:10px}}.badge{{display:inline-block;border-radius:14px;padding:2px 10px;color:#fff;font-weight:700;font-size:12px}}small,.nota{{color:#6b7280;font-size:11px}}.noprint button{{background:#0073E6;color:#fff;border:0;border-radius:8px;padding:8px 16px;font:700 13px Montserrat,Arial;cursor:pointer}}
.ind{{display:flex;gap:18px;align-items:center;margin:8px 0}}.ind .g{{font-size:46px;font-weight:800;color:{col};line-height:1}}.barra{{height:12px;background:#e5e7eb;border-radius:6px;overflow:hidden;position:relative}}.barra i{{display:block;height:100%;background:{col};width:{min(100, ind)}%}}
.crit{{border-left:4px solid #d97706;background:#fffaf0;padding:6px 10px;margin:6px 0;border-radius:4px;page-break-inside:avoid}}.pie{{margin-top:18px;border-top:1px solid #cbd5e1;padding-top:8px;font-size:11px;color:#6b7280}}
@media print{{body{{background:#fff}}.pag{{padding:0;max-width:none}}.noprint{{display:none}}}}</style><body><div class="pag">
<div class="noprint" style="text-align:right;margin-bottom:8px"><button onclick="window.print()">🖨 Stampa A4 / Salva PDF</button></div>
<div class="top"><img src="{_logo()}" alt="Realized" style="height:54px"><div style="text-align:right"><small>RISERVATO · DOCUMENTO PER IL COMUNE</small><br><small>Dati pubblici al {SC.it(oggi.isoformat())}</small></div></div>
<h1>Scheda punteggio energetico</h1><div style="font-size:16px;color:#54595F"><b>Comune di {e(c["nome"])}</b> ({e(c["provincia"])}) · {f'{c["abitanti"]:,}'.replace(',', '.')} abitanti</div>
<h2>1. Indice di margine di miglioramento</h2>
<div class="ind"><div class="g">{ind:.0f}</div><div style="flex:1"><span class="badge" style="background:{col}">{fa} · {cons_}</span><div class="barra" style="margin:6px 0"><i></i></div><div style="font-size:11px;margin:2px 0"><span class="badge" style="background:#dc2626">sotto 20</span> verifica non prioritaria &nbsp;<span class="badge" style="background:#d97706">20–39</span> verifica opportuna &nbsp;<span class="badge" style="background:#16a34a">40 e oltre</span> verifica consigliata</div><small>Scala indicativa da 0 a 100: più è alto, maggiore è lo spazio per verificare e migliorare gli acquisti di energia elettrica. È costruito solo con dati pubblici.</small></div></div>
<table><tr><th>Criterio</th><th class="n">Punti</th><th>Dato</th></tr>{"".join(f'<tr><td>{e(t)}</td><td class="n"><b>{p:+.1f}</b></td><td class="nota">{e(n)}</td></tr>' for t, p, n in V)}<tr><td><b>Indice</b></td><td class="n"><b>{ind:.1f}</b></td><td class="nota">somma dei criteri (minimo 0)</td></tr></table>
<h2>2. Spesa per energia elettrica</h2>
<table><tr>{spesa}<td class="n"><b>{pc:.0f} €</b><br><small>per abitante 2025{(' · mediana provincia ' + f'{med:.0f} €') if med else ''}</small></td></tr></table><p class="nota">Pagamenti SIOPE, IVA compresa.{(' Variazione 2025 su 2024: ' + f'{d["var"][1]:+.1f}%'.replace('.', ',') + '.') if d['var'][1] is not None else ''}</p>
<h2>3. Posizione rispetto a Consip</h2><table>{cons}</table><p>{indicazione_consip(d)}</p>
<h2>4. Tipologie di possibilità</h2><table><tr><th>Possibilità</th><th>Quando</th><th>Dettaglio</th></tr>{"".join(f"<tr><td><b>{e(a)}</b></td><td>{e(b)}</td><td>{e(cc)}</td></tr>" for a, b, cc in possibilita(d))}</table>
<h2>5. Criticità da affrontare</h2>{"".join(f'<div class="crit"><b>{e(t)}</b> — {e(x)}<br><small>{e(y)}</small></div>' for t, x, y in criticita(d)) or '<p class="nota">Dai dati pubblici non emergono criticità evidenti.</p>'}
<h2>6. Come si può migliorare</h2><ol style="margin:4px 0;padding-left:20px"><li><b>Primo passo:</b> una bolletta recente di energia elettrica (quella del 2025).</li><li><b>Verifica:</b> elenco dei punti di prelievo (POD) e fatture di 12 mesi, per controllare prezzo, potenza, energia reattiva, letture, oneri e pagamenti.</li><li><b>Relazione scritta</b> al Comune con le anomalie trovate e le aree di miglioramento, in intervalli.</li><li><b>Decisione del Comune:</b> scelta della procedura e del fornitore, sempre del Comune.</li></ol>
<ul style="margin:6px 0;padding-left:20px">{"".join(f"<li>{e(x)}</li>" for x in SC.miglioramenti(d)[:6])}</ul>
<p class="nota">Ogni dato con un collegamento è cliccabile e porta alla fonte pubblica per verificarlo: SIOPE (spese), ANAC (acquisti e qualificazione), Consip (convenzioni). Dove la fonte non ha un indirizzo per singolo Comune, passando sul dato si legge cosa cercare: codice fiscale {cf_}.</p>
<div class="pie"><b>Realized S.r.l.</b> · Via Console Cesario 3, 80132 Napoli · Tel. 081 342 5450 · info@realizedsrl.it · www.realizedpa.it<br>Fonti pubbliche: SIOPE, ANAC (CIG e qualificazione), Indice PA, Ministero dell’Interno, OpenCUP. I dati sono pubblici e parziali e le valutazioni indicative: non costituiscono offerta, preventivo o impegno. Ogni decisione spetta al Comune.</div></div></body></html>'''
