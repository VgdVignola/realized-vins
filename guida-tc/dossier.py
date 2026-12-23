"""VinS Realized · DOSSIER PRIMA DELL'INCONTRO (v2.60.0, 23/12/2026). Solo lettura, nessun modello di linguaggio.
Una pagina sola, /dossier/<ipa>, divisa in due parti che non si mescolano:
- «Per te»: chi incontri, contratto e scadenza, stima dei consumi, cosa è già successo, cosa chiedere (si stampa in A4, NON si consegna);
- «Da consegnare»: scheda per il Comune e il PDF di Realized adatto al punto in cui siete.
La stima dei consumi parte dalla spesa SIOPE (IVA compresa) e da una forbice di prezzo: è un ordine di grandezza, mai una promessa di risparmio."""
import datetime, html as H, os, re, urllib.parse
PREZZO = (0.28, 0.40); IVA = 1.22      # €/kWh tutto compreso, IVA esclusa: forbice attorno a 0,35, la media delle fatture vere lette finora
SCHEDE = {'1': ('Presentazione', 'primo incontro'), '2': ('Approfondimento tecnico', 'ufficio tecnico, RUP'), '3': ('Approfondimento finanziario', 'ragioneria'), '4': ('Come procedere', 'dopo l’incontro: atti e PEC')}
e = lambda x: H.escape(str('' if x is None else x))
mig = lambda v: format(int(round(v)), ',').replace(',', '.')


def stima(spesa):
    """funzione pura: (kWh minimi, massimi) da una spesa annua IVA compresa, arrotondati a due cifre"""
    if not spesa or spesa <= 0: return None
    def tondo(v): p = 10 ** max(0, len(str(int(v))) - 2); return int(round(v / p) * p)
    return tondo(spesa / IVA / PREZZO[1]), tondo(spesa / IVA / PREZZO[0])


def quale(fase, ruolo=''):
    """funzione pura: numeri delle schede da portare, la prima è quella principale"""
    if fase in ('documenti', 'analisi', 'atto', 'attivo'): return ['4', '3']
    r = str(ruolo or '').lower()
    if re.search(r'ragion|finanz|contab|tribut|bilancio', r): return ['1', '3']
    if re.search(r'tecnic|rup|lavori|manutenz|patrimonio', r): return ['1', '2']
    return ['1']


def file_schede(cartella):
    """{numero: nome file} dei PDF «Realized_PA_N_…» nella cartella dei materiali; se ce n'è più di uno, il più recente"""
    out = {}
    if os.path.isdir(cartella):
        for f in sorted(os.listdir(cartella), key=lambda n: os.path.getmtime(os.path.join(cartella, n))):
            m = re.match(r'Realized_PA_([1-4])_.*\.pdf$', f, re.I)
            if m: out[m[1]] = f
    return out


def dati(ipa, clienti):
    import comuni_mese as CM, diario_comune as DCO, quadro_comuni as QC, scheda_comune as SC, storia_comune as ST
    d = SC.dati(ipa)
    if not d: return None
    try: utenze = (ST._j('pratiche/%s.json' % ipa, {}) or {}).get('utenze') or []
    except AttributeError: utenze = []
    mesi = CM._carica()['mesi']; r = next((mesi[m]['comuni'][ipa] for m in sorted(mesi, reverse=True) if ipa in (mesi[m].get('comuni') or {})), {})
    return {'d': d, 'q': QC.per_comune(ipa) or {}, 'storia': ST.per_pagina(DCO.carica(ipa, clienti)), 'contatti': SC.contatti_suggeriti(d, 1), 'soggetto': r.get('soggetto') or {},
            'incontro': next((a for a in r.get('azioni') or [] if a['stato'] == 'da fare' and a['tipo'] == 'appuntamento'), None), 'utenze': utenze}


def pagina(ipa, clienti, cartella):
    X = dati(ipa, clienti)
    if not X: return None
    d, st, c = X['d'], X['storia'], X['d']['c']; it = lambda v: '/'.join(reversed(str(v)[:10].split('-'))); so = X['soggetto']; fase = (d.get('P') or {}).get('fase') or 'da_contattare'
    anno, sp = next(((a, d['sp'][a]) for a in ('2025', '2024', '2023') if d['sp'].get(a)), ('', 0)); kwh = sum(float(u.get('kwh') or 0) for u in X['utenze'] if isinstance(u, dict)); s = stima(sp)
    cons = ('<b>%s kWh l’anno</b> da %d utenze caricate nella pratica (dato vero)' % (mig(kwh), len(X['utenze'])) if kwh else
            '<b>fra %s e %s kWh l’anno</b><br><small>Stima dalla spesa %s di %s € IVA compresa (SIOPE), con un prezzo fra %s e %s €/kWh. Serve per capire la grandezza: il dato vero è nelle bollette.</small>'
            % (mig(s[0]), mig(s[1]), anno, mig(sp), *(str(p).replace('.', ',').ljust(4, '0') for p in PREZZO)) if s else 'spesa non pubblicata: chiedere le bollette')
    contr, chiedi = [], []
    for cat, n in (('elettrica', 'Luce'), ('gas', 'Gas')):
        k = X['q'].get(cat) or {}; ok = lambda v: v not in (None, '', 'dato mancante'); fo, fi = k.get('fornitore'), k.get('fine')
        contr.append('<tr><td>%s</td><td>%s</td><td>%s%s</td></tr>' % (n, e(fo) if ok(fo) else 'non trovato', it(fi) if ok(fi) else 'non trovata', '<br><small>%s</small>' % e(k.get('comeFine')) if ok(fi) and k.get('comeFine') else ''))
        if not ok(fo): chiedi.append('Chi è il fornitore %s e con quale atto?' % ('di energia elettrica' if n == 'Luce' else 'del gas'))
        if not ok(fi): chiedi.append('Quando scade il contratto %s? È in proroga?' % n.lower())
        elif str(fi)[:10] < datetime.date.today().isoformat(): chiedi.append('Il contratto %s risulta scaduto il %s: con quale contratto o proroga siete forniti oggi?' % (n.lower(), it(fi)))
        elif not str(k.get('fonte', '')).startswith('ANAC') or k.get('fineStimata'): chiedi.append('Il contratto %s scade davvero il %s?' % (n.lower(), it(fi)))
    chiedi += ['Chi è il RUP e chi firma la spesa per le bollette?', 'Ultimo ciclo di fatturazione: PDF delle fatture esplose, non XML.', 'Elenco delle utenze (POD e PDR), con illuminazione pubblica a parte.', 'Qual è il prossimo passo e chi lo segue?']
    li = lambda L: '<ul>' + ''.join('<li>%s</li>' % x for x in L) + '</ul>'
    pers = ['<b>%s</b>%s%s' % (e(so.get('nome')), ' · ' + e(so['ruolo']) if so.get('ruolo') else '', ' · ☎ ' + e(so['telefono']) if so.get('telefono') else '')] if so.get('nome') else []
    pers += ['%s%s%s%s' % (e(x['ruolo']), ': <b>%s</b>' % e(x['nome']) if x['nome'] else '', ' · ☎ ' + e((x['tel'] or x['diretto']).replace('+39', '')) if x['tel'] or x['diretto'] else '', ' (da verificare)' if 'candidato' in x['fonte'] else '') for x in X['contatti'][:4]]
    fatti = ['%s · %s' % (it(v['data']), e(v['testo'][:220])) for v in st['eventi'][:8]]; fare = [e(a['testo']) + (' · entro ' + it(a['scadenza']) if a['scadenza'] else '') for a in st['daFare'][:6]]
    F, Q = file_schede(cartella), quale(fase, so.get('ruolo')); doc = []
    for n in Q + [x for x in SCHEDE if x not in Q]:
        t, quando = SCHEDE[n]; cons_ = ' <mark>da portare</mark>' if n in Q else ''
        doc.append('%s%s <small>(%s)</small>' % ('<a href="/api/realized/materiale/file?n=%s" target="_blank">📄 %s</a>' % (urllib.parse.quote(F[n]), t) if n in F else '%s: <b class="no">PDF non presente sul server</b>' % t, cons_, quando))
    a = X['incontro']; inc = 'Incontro del <b>%s%s</b>%s' % (it(a['scadenza']), ' alle ' + e(a['ora']) if a.get('ora') else '', ' · ' + e(a['luogo']) if a.get('luogo') else '') if a else 'Nessun incontro fissato'
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Dossier · %s</title><style>'
            'body{font:15px/1.45 system-ui,sans-serif;background:#f7f7f5;color:#1d1d1b;max-width:920px;margin:auto;padding:14px}h1{font-size:23px;margin:0}h2{font-size:16px;margin:16px 0 4px;color:#0b1fd6}section{background:#fff;border:1px solid #cfd5e1;border-radius:10px;padding:12px 16px;margin-top:12px}'
            'ul{margin:4px 0;padding-left:20px}li{margin:3px 0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%%}td,th{text-align:left;border-bottom:1px solid #e3e3e3;padding:5px;vertical-align:top}small{color:#4b5563}mark{background:#fde68a;color:#1d1d1b;padding:0 5px;border-radius:4px}.no{color:#b91c1c}'
            'a{color:#0b1fd6}button{font:600 14px system-ui;padding:8px 14px;border:1px solid #0b1fd6;background:#0b1fd6;color:#fff;border-radius:8px;cursor:pointer}'
            '@media print{body{background:#fff;font-size:12px;padding:0;max-width:none}.nostampa{display:none}section{border:0;padding:0}h2{margin-top:9px}@page{size:A4;margin:13mm}}</style></head><body>'
            '<h1>Dossier · Comune di %s (%s)</h1><p>%s · %s abitanti · fase: %s</p>'
            '<section class="nostampa"><h2 style="margin-top:0">Da consegnare al Comune</h2><ul><li><a href="/scheda-punteggio/%s" target="_blank">📋 Scheda per il Comune</a> <mark>da portare</mark> <small>(solo dati pubblici, senza fornitori né prezzi)</small></li>%s</ul></section>'
            '<section><h2 style="margin-top:0">Per te · non consegnare <button class="nostampa" onclick="print()">🖨 Stampa questa parte</button></h2><h2>Chi incontri</h2>%s<h2>Contratti</h2><table><tr><th></th><th>Fornitore</th><th>Scadenza</th></tr>%s</table>'
            '<h2>Consumo di energia elettrica</h2><p>%s</p><h2>Da chiedere</h2>%s<h2>Cosa è già successo</h2>%s%s<p class="nostampa"><a href="/scheda/%s" target="_blank">Scheda completa a video</a> · <a href="/scheda-pdf/%s" target="_blank">Scheda completa in PDF</a> <small>(la prima volta può metterci due minuti)</small></p></section></body></html>'
            % (e(c['nome']), e(c['nome']), e(c['provincia']), inc, mig(c.get('abitanti') or 0), e(fase.replace('_', ' ')), e(ipa), ''.join('<li>%s</li>' % x for x in doc), li(pers) if pers else '<p>Nessun recapito trovato.</p>', ''.join(contr), cons, li(chiedi),
               li(fatti) if fatti else '<p>Nessun contatto registrato: è la prima volta.</p>', '<h2>Da fare</h2>' + li(fare) if fare else '', e(ipa), e(ipa)))
