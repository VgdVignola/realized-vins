"""VinS Realized · Archivio dei Comuni su iCloud Drive › Realized: un fascicolo per Comune, ogni file con la data di aggiornamento.
  comuni/<Regione>/<Provincia>/<Comune>/
    00_Scheda/                AAAA-MM-GG_Scheda-<Comune>.pdf         (copia della scheda per il telefono)
    01_Chi-sono/              AAAA-MM-GG_Chi-sono-<Comune>.pdf + .md (vertice, uffici, referenti, avvisi, fonti con data)
    02_Energia/               AAAA-MM-GG_Energia-<Comune>.xlsx (+ .json)  (SIOPE mensile, contratti ANAC, note)
    03_Sito-e-contatti/       AAAA-MM-GG_Sito-<Comune>.md + AAAA-MM-GG_Contatti-<Comune>.vcf
    04_Pagamenti-trasparenza/ (file scaricati dal sito del Comune: trasparenza_pagamenti.py)
    05_Pratica/               (si crea con «Crea la pratica»)
    99_Storico/<AAAA-MM>/     i file dei mesi precedenti (una versione per mese)
  storico/<AAAA-MM>/          copia mensile dei dati di VinS (una per mese)
Uso: REGIONE=campania python3 archivio_comuni.py [--solo "Nome Comune"] [--senza-pdf] [--base cartella]
Rifacibile quando vuoi: sostituisce i file dello stesso mese e sposta in 99_Storico quelli dei mesi prima."""
import json, os, re, sys, shutil, glob, subprocess, datetime, tempfile, html as H
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OGGI = datetime.date.today().isoformat(); MESE = OGGI[:7]
REGIONE = os.environ.get('REGIONE', 'campania').lower(); NOME_REG = {'emilia': 'Emilia-Romagna', 'piemonte': 'Piemonte', 'valledaosta': 'Valle d’Aosta', 'lombardia': 'Lombardia', 'trentino': 'Trentino-Alto Adige', 'veneto': 'Veneto', 'friuli': 'Friuli-Venezia Giulia', 'liguria': 'Liguria', 'sicilia': 'Sicilia', 'sardegna': 'Sardegna'}.get(REGIONE, REGIONE.capitalize())
BASE = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized'))
if '--base' in sys.argv: BASE = sys.argv[sys.argv.index('--base') + 1]
CHROME = __import__('piattaforma').CHROME
SOLO = sys.argv[sys.argv.index('--solo') + 1] if '--solo' in sys.argv else ''
SENZA_PDF = '--senza-pdf' in sys.argv
PROV = sys.argv[sys.argv.index('--provincia') + 1].upper() if '--provincia' in sys.argv else ''
STUDI = os.path.join(os.path.dirname(QUI), 'studi', NOME_REG)
sys.path.insert(0, QUI)
j = lambda n, d: json.load(open(os.path.join(DATI, n))) if os.path.exists(os.path.join(DATI, n)) else d
R = [c for c in j('rubrica-comuni.json', {'comuni': []})['comuni'] if (c.get('regione') or 'Campania') == NOME_REG]
E = j('energia-comuni.json', {}).get('comuni', {}); PIPE = j('realized-pipeline.json', {}); AGG = j('rubrica-comuni.json', {}).get('aggiornamenti', {})
FASI = {'da_contattare': 'Da contattare', 'contattato': 'Contattato', 'incontro': 'Incontro', 'documenti': 'Documenti ricevuti', 'analisi': 'Analisi presentata', 'atto': 'Atto in corso', 'attivo': 'Cliente attivo', 'scartato': 'Non interessato'}
OC = j('opencup-comuni.json', {}).get('comuni', {})
SIOPE_FINO = j('energia-comuni.json', {}).get('siopeFinoA', '')

def nome_file(s): return re.sub(r'-+', '-', re.sub(r'[^A-Za-z0-9]+', '-', s.replace("'", '').replace('’', ''))).strip('-')
def cart_nome(s): return re.sub(r'\s+', ' ', re.sub(r'[\\/:*?"<>|\u2019\']', '-', s)).strip()
def it(d):   # data ISO → gg/mm/aaaa
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)', str(d or '')); return f'{m[3]}/{m[2]}/{m[1]}' if m else (str(d) if d else '—')
def eur(v): return f'{float(v):,.0f} €'.replace(',', '.') if v not in (None, '') else '—'

def prepara(cartella, prefisso_data=True):
    """sposta in 99_Storico i file datati di mesi precedenti; elimina quelli dello stesso mese (verranno rifatti)."""
    os.makedirs(cartella, exist_ok=True)
    for f in os.listdir(cartella):
        p = os.path.join(cartella, f); m = re.match(r'(\d{4}-\d\d)-\d\d_', f)
        if not (m and os.path.isfile(p)): continue
        if m[1] == MESE:
            if SENZA_PDF and f.endswith('.pdf'): continue      # PDF sospesi: si tengono quelli già fatti
            os.remove(p)
        else:
            dst = os.path.join(os.path.dirname(cartella), '99_Storico', m[1], os.path.basename(cartella)); os.makedirs(dst, exist_ok=True); shutil.move(p, os.path.join(dst, f))

def pdf_da_html(h, pdf):
    if SENZA_PDF: return False
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as t: t.write(__import__('piattaforma').sistema_link(h)); tmp = t.name
    try: subprocess.run([CHROME, '--headless', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={pdf}', tmp], capture_output=True, timeout=90)
    except Exception: pass
    os.remove(tmp); return os.path.exists(pdf)

CSS = 'body{font:11pt/1.4 -apple-system,Helvetica,Arial;margin:18mm;color:#111}h1{font-size:19pt;margin:0 0 2pt}h2{font-size:13pt;border-bottom:1px solid #99a;margin:14pt 0 4pt;color:#0b1fd6}h3{font-size:11pt;margin:8pt 0 2pt}.agg{color:#555;font-size:9.5pt}table{border-collapse:collapse;width:100%;font-size:9.5pt}td,th{border:1px solid #ccd;padding:2px 5px;text-align:left;vertical-align:top}th{background:#eef}.av{background:#fff7d6;padding:3px 6px;border-radius:4px;margin:3px 0}a{color:#0b4f8a}'

def tabella(righe, intest=None):
    t = '<table>' + (('<tr>' + ''.join(f'<th>{H.escape(str(x))}</th>' for x in intest) + '</tr>') if intest else '')
    return t + ''.join('<tr>' + ''.join(f'<td>{x}</td>' for x in r) + '</tr>' for r in righe) + '</table>'
def tel(n): return f'<a href="tel:{n}">{n.replace("+39", "")}</a>' if n else ''
def ml(m): return f'<a href="mailto:{H.escape(m)}">{H.escape(m)}</a>' if m else ''

def chi_sono(c):
    k = c['ruoliChiave']; fonti = c.get('fonti', []); data_agg = it(OGGI)
    md = [f'# {c["denominazione"]} ({c["provincia"]}) — Chi sono', f'*Ultimo aggiornamento: {data_agg} · dati letti da fonti ufficiali (date a fondo pagina)*', '',
          f'- **Abitanti** (ISTAT 1/1/2025): {c["abitanti"]:,}'.replace(',', '.') + f' · **CF** {c["cf"]} · **IPA** {c["ipa"]}',
          f'- **Indirizzo**: {c["indirizzo"]}, {c["cap"]} {c["nome"]}', f'- **PEC**: {c["pec"] or "—"} · **Mail**: {c["mail"] or "—"}', f'- **Sito**: {c["sito"] or "—"}',
          f'- **Punteggio «buon Comune»**: {(c.get("buonComune") or {}).get("punteggio", "—")} (calcolato il {it((c.get("buonComune") or {}).get("calcolato"))})', '']
    h = [f'<h1>{H.escape(c["denominazione"])} <small>({c["provincia"]})</small> — Chi sono</h1><p class=agg>Ultimo aggiornamento: <b>{data_agg}</b> · dati da fonti ufficiali, date a fondo pagina</p>',
         f'<p>{c["abitanti"]:,} abitanti (ISTAT 1/1/2025) · CF {c["cf"]} · IPA {c["ipa"]}<br>{H.escape(c["indirizzo"])}, {c["cap"]} {H.escape(c["nome"])}<br>PEC {ml(c["pec"])} · Mail {ml(c["mail"])}<br><a href="{c["sito"]}">{H.escape(c["sito"] or "")}</a></p>'.replace(',', '.', 1)]
    for n in c.get('note', []):
        n2 = n.replace('**', ''); md.append(f'> {n2}'); h.append(f'<div class=av>{H.escape(n2)}</div>')
    md.append(''); md.append('## Chi decide')
    h.append('<h2>Chi decide</h2>')
    org = [o for o in c['organi'] if o['carica'] == 'Sindaco' or 'icesindaco' in (o['incarico'] or '') or o['carica'].startswith('Commiss') or 'ssessore' in o['carica'] or 'Assessore' in (o['incarico'] or '')]
    if org:
        for o in org: md.append(f'- **{o["carica"]}{" · " + o["incarico"] if o["incarico"] else ""}**: {o["nome"]} (in carica dal {it(o["inCarica"])}, eletto il {it(o["elezione"])}) — fonte: Ministero dell’Interno')
        h.append(tabella([[H.escape(o['carica'] + (' · ' + o['incarico'] if o['incarico'] else '')), H.escape(o['nome']), it(o['inCarica']), it(o['elezione'])] for o in org], ['Carica', 'Nome', 'In carica dal', 'Eletto il']))
    else: md.append('- nessun dato nell’Anagrafe degli amministratori'); h.append('<p>Nessun dato nell’Anagrafe degli amministratori.</p>')
    md += ['', '## Uffici e referenti (Indice PA)']; h.append('<h2>Uffici e referenti (Indice PA)</h2>')
    righe = []
    for u in sorted(c['uffici'], key=lambda u: (0 if u['ruoli'] else 1, u['nome'])):
        tt = u['telefono'] or u['telResponsabile']; md.append(f'- **{u["nome"]}** — {u["responsabile"] or "responsabile non indicato"} · tel {tt or "—"} · mail {u["mail"] or u["mailResponsabile"] or "—"}{" · PEC " + u["pec"] if u["pec"] else ""} (agg. {it(u["aggiornato"])})')
        righe.append([H.escape(u['nome']), H.escape(u['responsabile']), tel(tt), ml(u['mail'] or u['mailResponsabile']) + (' · PEC ' + ml(u['pec']) if u['pec'] else ''), it(u['aggiornato'])])
    h.append(tabella(righe, ['Ufficio', 'Responsabile', 'Telefono', 'Mail / PEC', 'Agg.']) if righe else '<p>Nessun ufficio in Indice PA.</p>')
    p = PIPE.get(c['id'], {}); ult = (sorted(p.get('attivita', []), key=lambda a: a.get('data', '')) or [{}])[-1]
    md += ['', '## Stato del lavoro (VinS)', f'- Fase: {FASI.get(p.get("fase", "da_contattare"), "")} · prossima azione: {p.get("prossima") or "—"} · ultima attività: {ult.get("data", "")} {ult.get("tipo", "")} {ult.get("esito", "")}'.rstrip()]
    h.append(f'<h2>Stato del lavoro (VinS)</h2><p>Fase: <b>{FASI.get(p.get("fase", "da_contattare"), "")}</b> · prossima azione: {H.escape(p.get("prossima") or "—")} · ultima attività: {ult.get("data", "")} {H.escape(str(ult.get("tipo", "")))} {H.escape(str(ult.get("esito", "")))}</p>')
    md += ['', '## Fonti e date']; h.append('<h2>Fonti e date</h2><ul>')
    for f in fonti:
        md.append(f'- {f["nome"]} — dati al {it(f.get("aggiornato"))}, letti il {it(f.get("letto"))} — {f.get("link", "")}'); h.append(f'<li>{H.escape(f["nome"])} — dati al {it(f.get("aggiornato"))}, letti il {it(f.get("letto"))} — <a href="{f.get("link", "")}">link</a></li>')
    h.append('</ul>')
    return '\n'.join(md) + '\n', f'<!doctype html><meta charset=utf-8><title>{H.escape(c["nome"])} · Chi sono</title><style>{CSS}</style>' + ''.join(h)

def energia_xlsx(c, e, dst):
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'SIOPE mensile'
    ws.append([f'{c["denominazione"]} — energia elettrica (SIOPE cod. 1.03.02.05.004) — ultimo aggiornamento {it(OGGI)} · pagamenti fino a {SIOPE_FINO}']); ws.append([])
    ws.append(['Anno'] + [f'{i:02d}' for i in range(1, 13)] + ['Totale €'])
    for a in sorted(e.get('siope', {})): ws.append([a] + [round(e['siope'][a].get(f'{i:02d}', 0), 2) for i in range(1, 13)] + [round(sum(e['siope'][a].values()), 2)])
    ws['A1'].font = Font(bold=True)
    for cel in ws[3]: cel.font = Font(bold=True, color='FFFFFF'); cel.fill = PatternFill('solid', fgColor='0B1FD6')
    w2 = wb.create_sheet('Contratti ANAC'); k = ['data', 'tipo', 'cig', 'categoria', 'oggetto', 'importo', 'fornitore', 'consip', 'accordoQuadro', 'procedura', 'durataGiorni', 'scadenzaStimata', 'stato', 'esito', 'centroCosto']
    w2.append(k)
    for x in e.get('contratti', []): w2.append([str(x.get(q, '')) for q in k])
    for cel in w2[1]: cel.font = Font(bold=True, color='FFFFFF'); cel.fill = PatternFill('solid', fgColor='0B1FD6')
    oc = OC.get(c['cf'].zfill(11), [])
    w4 = wb.create_sheet('Progetti OpenCUP'); w4.append(['CUP', 'Titolo', 'Anno decisione', 'Costo €', 'Finanziamento €', 'Stato'])
    for x in oc: w4.append([x['cup'], x['titolo'], x['anno'], x['costo'], x['finanziamento'], x['stato']])
    for cel in w4[1]: cel.font = Font(bold=True, color='FFFFFF'); cel.fill = PatternFill('solid', fgColor='0B1FD6')
    w3 = wb.create_sheet('Note e fonti')
    for n in e.get('note', []): w3.append([n])
    w3.append([]); w3.append([f'Fonti: SIOPE https://www.siope.it/Siope/ (fino a {SIOPE_FINO}) · ANAC https://dati.anticorruzione.it/opendata/dataset (CIG/SmartCIG 2023–2025) · elaborazione {it(OGGI)}'])
    w3.append(['Scadenze stimate = data di pubblicazione + durata prevista: indizi da verificare.'])
    wb.save(dst)

def vcard(c):
    def e(s): return str(s or '').replace('\\', '\\\\').replace(',', '\\,').replace(';', '\\;').replace('\n', ' ')
    S = j(f'rubrica-siti/{c["ipa"]}.json', {}); out = []
    def card(nome, ruolo, tels, mail, pec, note):
        if not (tels or mail or pec): return
        out.append('BEGIN:VCARD\r\nVERSION:3.0\r\n' + f'N:;{e(nome)};;;\r\nFN:{e(nome)}\r\nORG:{e(c["denominazione"])}\r\nTITLE:{e(ruolo)}\r\n'
                   + ''.join(f'TEL;TYPE=WORK,VOICE:{t}\r\n' for t in dict.fromkeys(tels)) + (f'EMAIL;TYPE=WORK:{mail}\r\n' if mail else '') + (f'EMAIL;TYPE=INTERNET:{pec}\r\n' if pec else '')
                   + f'NOTE:{e(note)}\r\nEND:VCARD\r\n')
    cen = (S.get('centralino') or [{}])[0].get('numero', '')
    card(f'{c["nome"]} · Centralino', 'Centralino', [cen], c['mail'], c['pec'], f'Dal sito del Comune, da verificare · agg. {it(OGGI)}')
    for u in c['uffici']:
        t = [x for x in (u['telefono'], u['telResponsabile']) if x]
        if t or u['mail'] or u['mailResponsabile']: card(f'{c["nome"]} · {u["nome"].title()}' + (f' · {u["responsabile"]}' if u['responsabile'] else ''), u['nome'], t, u['mail'] or u['mailResponsabile'], u['pec'], f'Indice PA, agg. {it(u["aggiornato"])}')
    return ''.join(out)

def sito_md(c):
    S = j(f'rubrica-siti/{c["ipa"]}.json', {})
    if not S: return ''
    m = [f'# {c["denominazione"]} — dal sito del Comune', f'*Letto il {it(S.get("letto"))} · archivio aggiornato il {it(OGGI)}*', f'> {S.get("avviso", "")}', '', f'- Sito: {S.get("sito", "")}']
    for chiave, tit in (('centralino', 'Centralino'), ('telefoni', 'Telefoni'), ('mail', 'Mail e PEC'), ('orari', 'Orari'), ('interni', 'Interni')):
        v = S.get(chiave) or []
        if v:
            m += ['', f'## {tit}']
            for x in v[:25]: m.append('- ' + (x.get('numero') or x.get('mail') or x.get('testo') or str(x)) + (f' — {x["pagina"]}' if x.get('pagina') else ''))
    return '\n'.join(m) + '\n'

def fascicolo(c):
    prov = c['nomeProvincia']; base = os.path.join(BASE, 'comuni', NOME_REG, cart_nome(prov), cart_nome(c['nome'])); nf = nome_file(c['nome']); out = {}
    # 00 scheda
    d0 = os.path.join(base, '00_Scheda'); prepara(d0)
    sch = sorted(glob.glob(os.path.join(STUDI, 'schede-comuni', f'*_Scheda-{nf}.pdf')))
    if sch: shutil.copy2(sch[-1], os.path.join(d0, f'{OGGI}_Scheda-{nf}.pdf')); out['scheda'] = 1
    # 01 chi sono
    d1 = os.path.join(base, '01_Chi-sono'); prepara(d1); md, h = chi_sono(c)
    open(os.path.join(d1, f'{OGGI}_Chi-sono-{nf}.md'), 'w', encoding='utf-8').write(md); out['chi'] = 1
    if pdf_da_html(h, os.path.join(d1, f'{OGGI}_Chi-sono-{nf}.pdf')): out['chiPdf'] = 1
    # 02 energia
    d2 = os.path.join(base, '02_Energia'); prepara(d2); e = E.get(c['ipa'])
    if e:
        energia_xlsx(c, e, os.path.join(d2, f'{OGGI}_Energia-{nf}.xlsx')); json.dump(dict(e, aggiornato=OGGI), open(os.path.join(d2, f'{OGGI}_Energia-{nf}.json'), 'w'), ensure_ascii=False, indent=1); out['energia'] = 1
    # 03 sito e contatti
    d3 = os.path.join(base, '03_Sito-e-contatti'); prepara(d3); sm = sito_md(c)
    if sm: open(os.path.join(d3, f'{OGGI}_Sito-{nf}.md'), 'w', encoding='utf-8').write(sm); out['sito'] = 1
    vc = vcard(c)
    if vc: open(os.path.join(d3, f'{OGGI}_Contatti-{nf}.vcf'), 'w', encoding='utf-8').write(vc); out['vcf'] = 1
    os.makedirs(os.path.join(base, '04_Pagamenti-trasparenza'), exist_ok=True)
    return out

def storico_mensile():
    d = os.path.join(BASE, 'storico', MESE)
    if os.path.isdir(d) and os.listdir(d): return 'già presente'
    os.makedirs(d, exist_ok=True)
    for n in ['rubrica-comuni.json', 'energia-comuni.json', 'geo-comuni.json', 'realized-pipeline.json', 'realized-manuali.json', 'prospetti.json', 'anac-qualificazione.json'] + [os.path.basename(p) for p in glob.glob(os.path.join(DATI, 'studio-*.json'))]:
        if os.path.exists(os.path.join(DATI, n)): shutil.copy2(os.path.join(DATI, n), os.path.join(d, n))
    return 'creato'

if __name__ == '__main__':
    lista = [c for c in R if (not SOLO or c['nome'].lower() == SOLO.lower()) and (not PROV or c['provincia'] == PROV)]
    tot = {}
    for i, c in enumerate(lista, 1):
        try:
            for k, v in fascicolo(c).items(): tot[k] = tot.get(k, 0) + v
        except Exception as ex: print('ERRORE', c['nome'], str(ex)[:100])
        if i % 25 == 0: print(i, '/', len(lista), flush=True)
    print(NOME_REG, len(lista), 'fascicoli ·', tot, '· storico mensile:', storico_mensile())
