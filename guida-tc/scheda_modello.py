"""VinS Realized · SCHEDA MODELLO del Comune, stampabile in PDF (v1.26.0, 30/11/2026). Solo regole Python.
Decisioni di Vincenzo 30/11: prima pagina «da telefono»; spesa SIOPE solo luce (1.03.02.05.004) e gas (1.03.02.05.006);
nomi dei responsabili degli atti ammessi nella scheda INTERNA; tutti gli atti con data di creazione e data dell'ultimo atto estratto;
interventi CUP dal 2025; tutti i contatti con i referenti (anche dalle determine); tutti i fornitori, le utenze (POD/PDR) e gli
affidamenti a società esterne/partecipate (in house); percorso Google Maps verso il Comune.
Uso: python3 scheda_modello.py <Comune o IPA> [--html]   → PDF in iCloud Realized/comuni/<Regione>/<Prov>/<Comune>/00_Scheda/"""
import json, os, re, sys, time, glob, html, base64, io, sqlite3, datetime, subprocess, urllib.parse
import piattaforma as P
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
e_ = lambda s: html.escape(str(s if s is not None else ''))
LUCE, GAS = '1.03.02.05.004', '1.03.02.05.006'
INHOUSE = re.compile(r"IN HOUSE|PARTECIPAT|SOCIETA' IN HOUSE|AZIENDA SPECIALE|MULTISERVIZI|CONSORZIO", re.I)


def _j(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def _eur(v):
    try: return '€ ' + f'{float(v):,.0f}'.replace(',', '.')
    except Exception: return '—'


def comune(q):
    R = _j(os.path.join(D, 'rubrica-comuni.json'), {'comuni': []})['comuni']; q = (q or '').strip().lower()
    c = next((x for x in R if x['ipa'].lower() == q), None) or next((x for x in R if x['nome'].lower() == q), None)
    if not c:
        import diario_realized as DR
        t = list(DR.trova_comuni(q)); c = next((x for x in R if t and x['ipa'] == t[0]['ipa']), None)
    return c


def siope(cf):
    """spesa mensile luce e gas dal 2025 (archivio ufficiale SIOPE+)"""
    import popola_da_sqlite as P
    out = {}
    try:
        con = sqlite3.connect(P.DB_PATH)
        ids = [r[0] for r in con.execute("SELECT id_siope FROM enti WHERE cf=?", (cf,))]
        for idn in ids:
            for a, m, cod, imp in con.execute("SELECT anno, mese, codice, importo FROM spesa_mensile WHERE id_siope=? AND anno>=2025 AND codice IN (?,?)", (idn, LUCE, GAS)):
                k = '%d-%02d' % (a, m); x = out.setdefault(k, {'luce': 0.0, 'gas': 0.0}); x['luce' if cod == LUCE else 'gas'] += imp or 0
    except Exception as ex:
        out['_errore'] = str(ex)[:100]
    return out


def atti(c):
    """tutti gli atti estratti (albo e altri), escluse le righe SIOPE; unisce archivio del Monitor e copia iCloud"""
    L, visti = [], set()
    fonti = [os.path.join(D, 'atti-albo', c['ipa'] + '.json'), os.path.join(D, 'atti-energia', c['ipa'] + '.json')]   # atti-albo: albo ricostruito (30/11)
    try:
        import albo_archivia_icloud as A
        cart = A._cartella_comune(c.get('regione') or A.REGIONE_DI_PROV.get(c.get('provincia'), ''), c.get('nomeProvincia') or c.get('provincia'), c['nome'])
        fonti += sorted(glob.glob(os.path.join(cart, '02_Energia', 'albo-pretorio', '*_atti-energia.json')))
    except Exception:
        cart = ''
    meta = {'segnali': {}, 'fornitori': {}, 'cig': set(), 'pod': set(), 'pdr': set(), 'piattaforma': ''}
    for f in fonti:
        d = _j(f, {}) or {}
        meta['piattaforma'] = meta['piattaforma'] or d.get('piattaforma', '')
        for k, v in (d.get('segnali') or {}).items(): meta['segnali'][k] = meta['segnali'].get(k) or v
        for k, v in (d.get('fornitori_citati') or {}).items(): meta['fornitori'][k] = max(meta['fornitori'].get(k, 0), v if isinstance(v, int) else 1)
        for k in ('cig', 'pod', 'pdr'): meta[k].update(d.get(k) or [])
        for a in d.get('atti') or []:
            if str(a.get('fonte', '')).startswith('siope'): continue
            chiave = (a.get('numero'), a.get('data_iso') or a.get('data'), (a.get('oggetto') or '')[:60])
            if chiave in visti: continue
            visti.add(chiave); L.append(a)
    L.sort(key=lambda a: a.get('data_iso') or a.get('data') or '', reverse=True)
    return L, meta, cart


def _tel(n):
    n = str(n or '').strip()
    if not n or n == '—': return '—'
    d = re.sub(r'[^\d+]', '', n); d = d if d.startswith('+') else ('+39' + d if not d.startswith('00') else '+' + d[2:])
    return '<a class="tel" href="tel:%s">📞 %s</a>' % (e_(d), e_(n))


def _mail(m):
    m = str(m or '').strip()
    if not m or m == '—': return '—'
    return ' · '.join('<a href="mailto:%s">✉ %s</a>' % (e_(x.strip()), e_(x.strip())) for x in re.split(r'[;,\s]+', m) if '@' in x) or e_(m)


PAGAM = re.compile(r'liquidaz|pagament|impegno di spesa|impegno e liquid|fattur|bollett', re.I)


def referenti_da_atti(A):
    """uffici e responsabili che firmano gli atti energia, con recapiti se presenti nell'atto"""
    R = {}
    for a in A:
        resp, uff = (a.get('responsabile') or '').strip(), (a.get('ufficio') or '').strip()
        if not resp and not uff: continue
        k = (resp.lower(), uff.lower()); x = R.setdefault(k, {'responsabile': resp, 'ufficio': uff, 'n': 0, 'ultimo': '', 'recapiti': set()})
        x['n'] += 1; x['ultimo'] = max(x['ultimo'], a.get('data_iso') or a.get('data') or '')
        if PAGAM.search(a.get('oggetto') or '') and 'determin' in (a.get('tipo') or 'determina'): x['pagamenti'] = x.get('pagamenti', 0) + 1
        rc = a.get('recapiti') or []
        if isinstance(rc, dict): rc = [rc.get(k) for k in ('telefono', 'mail', 'pec') if rc.get(k)]      # v1.35.0: i recapiti degli atti sono un dizionario (telefono, mail, pec, fonte…)
        for v in rc:
            if isinstance(v, str) and v.strip(): x['recapiti'].add(v.strip())
    return sorted(R.values(), key=lambda x: (-x.get('pagamenti', 0), -x['n'], x['ultimo']))


def maps_url(c):
    dest = '%s, %s %s (%s)' % (c.get('indirizzo') or ('Municipio ' + c['nome']), c.get('cap') or '', c['nome'], c.get('provincia') or '')
    return 'https://www.google.com/maps/dir/?api=1&destination=' + urllib.parse.quote(dest) + '&travelmode=driving', dest


def _qr(url):
    try:
        import qrcode
        b = io.BytesIO(); qrcode.make(url, box_size=4, border=1).save(b, format='PNG')
        return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
    except Exception:
        return ''


def _bd(v):
    v = str(v or '')
    cl = 'b-ros' if v.startswith('SÌ') and 'salv' in _bd.k else ('b-ver' if v.startswith('SÌ') else ('b-ara' if v.startswith('FORSE') else 'b-gri'))
    return '<span class="bd %s">%s</span>' % (cl, e_(v))
_bd.k = ''


def _bds(v):
    v = str(v or ''); cl = 'b-ros' if v.startswith('SÌ') else ('b-ara' if v.startswith('FORSE') else 'b-ver')
    return '<span class="bd %s">%s</span>' % (cl, e_(v))


def _siope_compatta(S):
    K = [k for k in sorted(S) if isinstance(S[k], dict)][-12:]
    if not K: return '<p>Dati SIOPE non disponibili</p>'
    return '<table><tr><th>Mese</th>%s</tr><tr><th>Luce</th>%s</tr><tr><th>Gas</th>%s</tr></table>' % (
        ''.join('<th>%s</th>' % k[2:] for k in K), ''.join('<td>%s</td>' % _eur(S[k]['luce']).replace('€ ', '') for k in K), ''.join('<td>%s</td>' % _eur(S[k]['gas']).replace('€ ', '') for k in K))


def _sopra_html(SOP, R_AU, R_SIO):
    if not SOP.get('applicabile'):
        return 'non applicabile (Consip o contratto proprio)' if SOP.get('omega') else e_(SOP.get('nota', '—'))
    o = SOP['omega']; m = SOP['mwh']
    t = '%s stima consumo %.0f–%.0f MWh/anno%s · parametro Ω %s (%s, biennio %s) %.2f €/MWh%s → <span class="bd b-ros">sopra il PUN: € %.0f–%.0f/anno</span>' % (
        SOP['semaforo'], m[0], m[1], R_SIO, e_(o['esercente']), e_(o['area']), o['biennio'], o['omega'], R_AU, SOP['extraPUN'][0], SOP['extraPUN'][1])
    t += (' · <b>rispetto a Consip: € %.0f–%.0f/anno</b>' % SOP['extraConsip']) if SOP.get('extraConsip') else ' · confronto Consip: <i>spread della convenzione da inserire in dati/parametri-salvaguardia.json</i>'
    return t + ' <small>[stima a range, da verificare con le bollette]</small>'


def _link_cig(x):
    """v2.23.0: pagina ANAC del singolo CIG; senza CIG l'elenco dei dataset (i dataset annuali cig-2026/smartcig-2026 non esistono: 404)"""
    cig = re.sub(r'[^A-Za-z0-9]', '', str(x.get('cig') or ''))
    return ('https://dati.anticorruzione.it/superset/dashboard/dettaglio_cig/?cig=' + cig) if cig else 'https://dati.anticorruzione.it/opendata/dataset'


def _tab_fornitori(contr, meta, rif):
    F = {}
    for x in contr:
        n = (x.get('fornitore') or '').strip()
        if not n: continue
        tipo = 'gas' if re.search(r'\bgas\b|metano', (x.get('oggetto') or ''), re.I) else 'luce'
        f = F.setdefault((n.upper(), tipo), {'nome': n, 'tipo': tipo, 'dal': x.get('data') or '', 'al': x.get('data') or '', 'rapporti': set(), 'rif': []})
        d_ = x.get('data') or ''; f['dal'] = min(f['dal'] or d_, d_); f['al'] = max(f['al'], x.get('scadenzaStimata') or d_)
        f['rapporti'].add('Consip' if x.get('consip') else ('in house' if INHOUSE.search(x.get('procedura') or '') else (x.get('procedura') or '').lower()[:30]))
        f['rif'].append(rif('ANAC · %s %s' % (x.get('tipo') or 'CIG', x.get('cig') or ''), _link_cig(x)))
    for n in meta['fornitori']:
        if not any(k[0] == n.upper() for k in F): F[(n.upper(), '?')] = {'nome': n, 'tipo': 'citato negli atti', 'dal': '', 'al': '', 'rapporti': {'citato in atti'}, 'rif': []}
    L = sorted(F.values(), key=lambda f: f['al'] or '', reverse=True)[:LIM.get('forn', 999)]
    if not L: return '<p>Nessun fornitore individuato nelle fonti (ANAC 2023–2025, atti): <b>da chiedere al Comune</b>.</p>'
    att = L[0]['nome']
    return '<table><tr><th>Fornitore</th><th>Luce/gas</th><th>Dal</th><th>Al (o ultimo atto)</th><th>Tipo di rapporto</th><th>Fonti</th></tr>' + ''.join(
        '<tr%s><td>%s%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (' class="hl"' if f['nome'] == att else '', '⭐ ' if f['nome'] == att else '', e_(f['nome']), e_(f['tipo']), e_(f['dal']), e_(f['al']), e_(', '.join(sorted(f['rapporti']))), ''.join(f['rif'][:6])) for f in L) + '</table><small>⭐ = fornitore più recente</small>'


def _tab_pod(A, meta, rif):
    P = {}
    for a in A:
        for k, lst in (('POD', a.get('pod') or []), ('PDR', a.get('pdr') or [])):
            for v in lst: P.setdefault((k, v), []).append(a)
    for k, key in (('POD', 'pod'), ('PDR', 'pdr')):
        for v in meta[key]: P.setdefault((k, v), [])
    if not P: return '<p>Nessun POD/PDR negli atti letti: <b>elenco POD da chiedere al Comune</b> (passo 0 del Bill Audit).</p>'
    return '<table><tr><th>Tipo</th><th>Codice</th><th>Ultimo atto che lo cita</th><th>Oggetto</th><th>Fonte</th></tr>' + ''.join(
        '<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>' % (k, e_(v), e_((L[0].get('data_iso') or L[0].get('data')) if L else '—'), e_((L[0].get('oggetto') or '')[:90] if L else 'archivio atti'),
                                                                               rif('Albo pretorio · %s n. %s del %s' % ((L[0].get('tipo') or 'atto').replace('_', ' '), L[0].get('numero') or 's.n.', L[0].get('data_iso') or L[0].get('data') or ''), L[0].get('url') or L[0].get('url_elenco') or '') if L else '')
        for (k, v), L in sorted(P.items())[:LIM.get('pod', 999)]) + '</table>'


LIM = {'contr': 999, 'op': 999, 'atti': 9999, 'uff': True, 'org': True, 'siope': 'tabella', 'note': 999}
AUTORE = 'Arch. Vincenzo Vignola'


def _lg(S):
    """v1.102.0: parziali luce e gas 2025 e 2026 (reali e stima 12 mesi) dai dati SIOPE+"""
    k25 = [k for k, v in S.items() if k.startswith('2025') and isinstance(v, dict)]; k26 = sorted(k for k, v in S.items() if k.startswith('2026') and isinstance(v, dict))
    r = {'n26': len(k26)}
    for t in ('luce', 'gas'):
        r[t + '25'] = sum(S[k][t] for k in k25); r[t + '26'] = sum(S[k][t] for k in k26)
        r[t + '26s'] = r[t + '26'] / len(k26) * 12 if k26 else None
    return r


def _var(a, b):
    return ('%+.0f%%' % ((b / a - 1) * 100)) if (a and b is not None) else 'n.d.'


def _lg_righe(S):
    r = _lg(S)
    if not r['n26'] and not (r['luce25'] or r['gas25']): return ''
    t26 = (r['luce26s'] or 0) + (r['gas26s'] or 0)
    return ('<small><b>2025</b>: luce %s + gas %s = <b>%s</b><br><b>2026</b> (stima 12 mesi su %d mesi): luce %s + gas %s = <b>%s</b><br>'
            'Δ luce %s · Δ gas %s · Δ totale %s</small>') % (_eur(r['luce25']), _eur(r['gas25']), _eur(r['luce25'] + r['gas25']), r['n26'], _eur(r['luce26s']), _eur(r['gas26s']), _eur(t26),
                                                        _var(r['luce25'], r['luce26s']), _var(r['gas25'], r['gas26s']), _var(r['luce25'] + r['gas25'], t26 if r['n26'] else None))


def _lg_totali(S):
    r = _lg(S); t25 = r['luce25'] + r['gas25']; t26 = r['luce26'] + r['gas26']; t26s = (r['luce26s'] or 0) + (r['gas26s'] or 0) if r['n26'] else None
    rapp = lambda a, b: ('%.2f (%s)' % (b / a, _var(a, b))) if (a and b is not None) else 'n.d.'
    return ('<tr><th>Totale 2025</th><th>%s</th><th>%s</th><th>%s</th></tr>'
            '<tr><th>Totale 2026 (%d mesi)</th><th>%s</th><th>%s</th><th>%s</th></tr>'
            '<tr><th>2026 stima 12 mesi</th><th>%s</th><th>%s</th><th>%s</th></tr>'
            '<tr><th>Rapporto 2026/2025 (stima su 12 mesi)</th><th>%s</th><th>%s</th><th>%s</th></tr>') % (
        _eur(r['luce25']), _eur(r['gas25']), _eur(t25), r['n26'], _eur(r['luce26']), _eur(r['gas26']), _eur(t26),
        _eur(r['luce26s']), _eur(r['gas26s']), _eur(t26s), rapp(r['luce25'], r['luce26s']), rapp(r['gas25'], r['gas26s']), rapp(t25, t26s))


_RX_DITTA = re.compile(r"(?:ditta|societ[àa]|operatore(?: economico)?|alla|a favore (?:della|di))\s+([A-Z][\w&.'\- ]{2,60}?(?:S\.?\s?p\.?\s?A\.?|S\.?\s?r\.?\s?l\.?s?|S\.?\s?a\.?\s?s\.?|S\.?\s?n\.?\s?c\.?|SPA|SRL))", re.I)


def aggiornamenti_determine(c, A, rif):
    """v1.102.0: ultime determine e delibere pubblicate, lette con il motore del Radar (tipo di procedura, importo, CIG, ditta, termini) + voci del Radar 9905"""
    import radar_gare as RG, urllib.parse
    RV = {}
    try:
        for v in (_j(os.path.join(D, 'radar-gare.json'), {}) or {}).get('voci', []):
            if v.get('ipa') == c['ipa']: RV[(str(v.get('numero') or ''), v.get('pubblicato') or '')] = v
    except Exception: pass
    da = (datetime.date.today() - datetime.timedelta(days=365)).isoformat()
    L = [a for a in A if (a.get('data_iso') or '') >= da]
    lim = LIM.get('agg', 12) if LIM.get('atti', 0) < 9999 else 9999
    righe, n_gare, tot = '', 0, 0
    for a in L[:lim]:
        o = a.get('oggetto') or ''; di = a.get('data_iso') or ''
        v = RV.get((str(a.get('numero') or ''), di)) or {}
        tp, forte = RG.tipo_di(o)
        tp = v.get('tipo') or tp or (a.get('tipo') or '').replace('_', ' ')
        gara = bool(v) or (forte and not RG.NO.search(o))
        n_gare += gara
        imp = v.get('importo') or RG.importo(o)
        if imp: tot += imp
        cig = v.get('cig') or (RG.CIG.findall(o) or [''])[0] or (', '.join(a['cig'][:2]) if isinstance(a.get('cig'), list) else '')
        m = _RX_DITTA.search(o); ditta = m.group(1).strip() if m else ''
        m2 = RG.SCAD.search(o); scad = RG.data_it('%s/%s/%s' % m2.groups()) if m2 else ''
        term = v.get('termine') or scad
        nota = v.get('nota_termine') or ''
        el = a.get('url_elenco') or ''
        if a.get('url'): link = a['url']
        elif el: link = P.base(9905) + '/atto_link?' + urllib.parse.urlencode({'l': el, 't': o[:300], 'p': di, 'n': a.get('numero') or ''})
        else: link = ''
        righe += '<tr%s><td>%s</td><td>%s</td><td>%s%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            ' class="hl"' if gara else '', e_(di), e_(a.get('numero')), '<span class="bd b-ros">GARA</span> ' if gara else '', e_(tp or '—'), e_(o[:220]),
            _eur(imp) if imp else '—', e_(cig or '—'), e_(ditta or '—'), (('<b>%s</b>' % e_(term)) + (('<br><small>%s</small>' % e_(nota[:80])) if nota else '')) if term else '—',
            ('<a href="%s">atto</a>' % e_(link)) if link else '—')
    R_R = rif('Radar avvisi VinS (9905) · atti dell’albo pretorio letti e classificati per procedura, importo, CIG e termini', P.base(9905))
    if not L: return '<h2>🔔 Aggiornamenti: determine pubblicate negli ultimi 12 mesi%s</h2><p>Nessun atto energia pubblicato negli ultimi 12 mesi tra quelli estratti.</p>' % R_R
    h = '<h2>🔔 Aggiornamenti: determine pubblicate negli ultimi 12 mesi%s</h2>' % R_R
    h += '<p><b>%d atti</b> dal %s · <b>%d</b> con indicazioni di gara/procedura (in giallo) · importi letti nell’oggetto: %s · ultimo: <b>%s</b></p>' % (
        len(L), datetime.date.fromisoformat(da).strftime('%d/%m/%Y'), n_gare, _eur(tot) if tot else '—', e_(L[0].get('data_iso')))
    h += '<table style="font-size:8.5px"><tr><th>Data</th><th>N.</th><th>Tipo / procedura</th><th>Oggetto</th><th>Importo</th><th>CIG</th><th>Ditta</th><th>Termine</th><th></th></tr>%s</table>' % righe
    if len(L) > lim: h += '<p><small>Mostrati i %d più recenti su %d: elenco completo nella «Scheda completa».</small></p>' % (lim, len(L))
    h += '<p><small>Tipo, importo, CIG, ditta e termini sono letti dall’oggetto dell’atto con le regole del Radar: da verificare sull’atto (link «atto» = singolo atto sull’albo, serve il Radar 9905 acceso).</small></p>'
    return h


def _html_base(c):
    oggi = datetime.date.today()
    E = (_j(os.path.join(D, 'energia-comuni.json'), {}) or {}).get('comuni', {}).get(c['ipa'], {}) or {}
    VA = (_j(os.path.join(D, 'verifica-acquisto.json'), {}) or {}).get(c['ipa'], {}) or {}
    OP = ((_j(os.path.join(D, 'opere-comuni.json'), {}) or {}).get('comuni') or {}).get(str(c.get('cf', '')).zfill(11), []) or []
    A, meta, cart = atti(c); REF = referenti_da_atti(A); S = siope(c.get('cf', ''))
    NOTE = []                                                   # v1.27.0: riferimenti numerati in calce (richiesta di Vincenzo 30/11)
    def rif(testo, url=''):
        k = (testo, url)
        for i, x in enumerate(NOTE):
            if x == k: return '<sup>[%d]</sup>' % (i + 1)
        NOTE.append(k); return '<sup>[%d]</sup>' % len(NOTE)
    R_IPA = rif('Indice PA · ente %s (codice IPA %s), consultato il %s' % (c.get('denominazione') or c['nome'], c['ipa'], c.get('aggiornatoIPA') or 'n.d.'), 'https://www.indicepa.gov.it/ipa-portale/consultazione/indirizzo-sede/ricerca-ente')
    R_INT = rif('Ministero dell’Interno · Anagrafe degli amministratori locali', 'https://dait.interno.gov.it/elezioni/anagrafe-amministratori')
    R_SIO = rif('SIOPE+ · pagamenti mensili per codice gestionale 1.03.02.05.004 (energia elettrica) e 1.03.02.05.006 (gas), ente CF %s' % c.get('cf', ''), 'https://www.siope.it')
    ultimo_atto = (A[0].get('data_iso') or A[0].get('data')) if A else ''
    import importlib, scheda_analisi as AN; importlib.reload(AN)
    regione = AN.regione_di(c); contr0 = E.get('contratti') or []
    STA = AN.stato(VA, contr0); REG = AN.regolarita(S); SOP = AN.sopra_parametri(S, regione, STA['salvaguardia'])
    op0 = [o for o in OP if str(o.get('anno') or '') >= '2025']; RIFA = AN.rifasamento(op0, A)
    try:
        import comuni_mese as CM; pip = next((r for r in CM.vista()['comuni'] if r['ipa'] == c['ipa']), None)
    except Exception: pip = None
    url, dest = maps_url(c); qr = _qr(url)
    org = c.get('organi') or []; sind = next((o['nome'] for o in org if o.get('carica') == 'Sindaco'), '')
    uff = c.get('uffici') or []
    tec = next((u for u in uff if 'tecnico' in (u.get('ruoli') or [])), None) or next((u for u in uff if re.search(r'tecnic|lavori pubblici', u.get('nome', ''), re.I)), None)
    rag = next((u for u in uff if 'fatture' in (u.get('ruoli') or [])), None) or next((u for u in uff if re.search(r'ragioneria|finanziar|bilancio', u.get('nome', ''), re.I)), None)
    # --- aggancio commerciale
    agg = []
    st = VA.get('stato', '')
    if 'salv' in st: agg.append('Risulta in <b>salvaguardia</b> (%s): regime di solito più caro, da verificare.' % e_(st.replace('_', ' ')))
    R_VA = rif('Verifica Consip/salvaguardia VinS (%s): %s' % ((VA.get('_creato') or '')[:10] or 'n.d.', '; '.join((VA.get('passi') or [])[:3])), '') if VA else ''
    if 'salv' in st and agg: agg[-1] += R_VA
    if VA.get('fine'): agg.append('Contratto/convenzione fino a <b>%s</b>.%s' % (e_(VA['fine']), R_VA))
    sg = meta['segnali']
    _ad = lambda pat: next((a for a in A if re.search(pat, a.get('oggetto') or '', re.I)), None)
    def _ra(pat):
        a = _ad(pat); return rif('Albo pretorio · %s n. %s del %s' % ((a.get('tipo') or 'atto').replace('_', ' '), a.get('numero') or 's.n.', a.get('data_iso') or a.get('data') or ''), a.get('url') or a.get('url_elenco') or '') if a else ''
    if sg.get('debiti_fuori_bilancio'): agg.append('Negli atti: <b>debiti fuori bilancio</b> legati all’energia.' + _ra(r'debit\w* fuori bilancio'))
    if sg.get('contenzioso'): agg.append('Negli atti: <b>contenzioso</b> con fornitori di energia.' + _ra(r'contenzios|decreto ingiuntivo|ricorso'))
    y25 = sum(v['luce'] + v['gas'] for k, v in S.items() if k.startswith('2025') and isinstance(v, dict))
    m26 = sorted(k for k in S if k.startswith('2026')); y26 = sum(S[k]['luce'] + S[k]['gas'] for k in m26)
    if y25 and m26:
        var = (y26 / len(m26) * 12 / y25 - 1) * 100
        agg.append('Spesa luce+gas 2026 (media su 12 mesi) <b>%+.0f%%</b> rispetto al 2025.%s' % (var, R_SIO))
    if not agg: agg.append('Nessun segnale forte nei dati: chiedere come acquistano l’energia e una bolletta recente.')
    _y25 = sum(v['luce'] + v['gas'] for k, v in S.items() if k.startswith('2025') and isinstance(v, dict)); _m26 = sorted(k for k in S if k.startswith('2026'))
    VAR = ((sum(S[k]['luce'] + S[k]['gas'] for k in _m26) / len(_m26) * 12 / _y25 - 1) * 100) if (_y25 and _m26) else None
    GANCI = AN.ganci(STA, REG, SOP, RIFA, meta, VAR, STA.get('fine'))
    R_AU = rif(AN.parametri()['_fonte'], 'https://www.acquirenteunico.it')
    # --- chi chiamare
    chi = []
    for r in REF[:3]: chi.append('%s<b>%s</b> · %s <small>(firma %d atti energia%s, ultimo %s)</small>%s' % ('<span class="bd b-blu">RESPONSABILE DELLA SPESA · firma le determine di pagamento</span><br>' if r.get('pagamenti') else '', e_(r['responsabile'] or '—'), e_(r['ufficio']), r['n'], (', di cui %d di pagamento' % r['pagamenti']) if r.get('pagamenti') else '', e_(r['ultimo']), ('<br>' + ' · '.join(_mail(v) if '@' in v else _tel(v) for v in sorted(r['recapiti']))) if r['recapiti'] else ''))
    for u, t in ((tec, 'Ufficio tecnico'), (rag, 'Ragioneria')):
        if u: chi.append('<b>%s</b> · %s · %s<br>%s · %s' % (e_(u.get('responsabile') or '—'), t, e_(u.get('nome')), _tel(u.get('telResponsabile') or u.get('telefono')), _mail(u.get('mailResponsabile') or u.get('mail') or u.get('pec'))))
    # --- tabelle
    righe_sp = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td><b>%s</b></td></tr>' % (k, _eur(v['luce']), _eur(v['gas']), _eur(v['luce'] + v['gas'])) for k, v in sorted(S.items()) if isinstance(v, dict))
    contr = E.get('contratti') or []
    righe_c = ''.join('<tr%s><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        ' class="ih"' if INHOUSE.search((x.get('procedura') or '') + ' ' + (x.get('fornitore') or '')) else '', e_(x.get('data')), e_(x.get('categoria')), e_(x.get('fornitore') or '—'),
        e_((x.get('oggetto') or '')[:110]), e_(x.get('procedura')), _eur(x.get('importo')), e_((x.get('tipo') or '') + ' ' + (x.get('cig') or '')) + rif('ANAC · Open Data %s %s (anno %s): «%s»' % (x.get('tipo') or 'CIG', x.get('cig') or '', (x.get('data') or '')[:4], (x.get('oggetto') or '')[:70]), _link_cig(x))) for x in sorted(contr, key=lambda x: x.get('data') or '', reverse=True)[:LIM['contr']])
    inh = [x for x in contr if INHOUSE.search((x.get('procedura') or '') + ' ' + (x.get('fornitore') or ''))]
    forn = sorted(set([x.get('fornitore') for x in contr if x.get('fornitore')] + list(meta['fornitori'])))
    op = [o for o in OP if str(o.get('anno') or '') >= '2025']
    vis = set(); op = [o for o in op if not (o['id'] in vis or vis.add(o['id']))]
    righe_op = ''.join('<tr%s><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (' class="ih"' if o.get('energia') else '', e_(o.get('id')) + rif('OpenCUP · progetto CUP %s' % o.get('id'), 'https://www.opencup.gov.it/portale/web/opencup/home/progetto/-/cup/%s' % o.get('id')), e_(o.get('anno')), e_((o.get('titolo') or '')[:140]), e_(o.get('settore')), _eur(o.get('importo')), e_(o.get('stato'))) for o in sorted(op, key=lambda o: (not o.get('energia'), -(o.get('importo') or 0)))[:LIM['op']])
    A_s = sorted(A, key=lambda a: (not PAGAM.search(a.get('oggetto') or ''), ''.join(chr(255 - ord(ch)) for ch in (a.get('data_iso') or a.get('data') or ''))))[:LIM['atti']] if LIM['atti'] < len(A) else A
    righe_a = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        e_(a.get('data_iso') or a.get('data')), e_(a.get('numero')), e_((a.get('tipo') or '').replace('_', ' ')), e_((a.get('oggetto') or '')[:200]),
        e_(a.get('ufficio')), e_(a.get('responsabile')), rif('Albo pretorio · %s n. %s del %s' % ((a.get('tipo') or 'atto').replace('_', ' '), a.get('numero') or 's.n.', a.get('data_iso') or a.get('data') or ''), a.get('url') or a.get('url_elenco') or '')) for a in A_s)
    righe_uff = ''.join('<tr%s><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td></tr>' % (
        ' class="hl"' if (u.get('ruoli') or re.search(r'tecnic|lavori|ragioner|finanz|patrimonio|manutenz|ambiente', u.get('nome', ''), re.I)) else '',
        e_(u.get('nome')), e_(u.get('responsabile') or '—'), _tel(u.get('telResponsabile') or u.get('telefono')), _mail(u.get('mailResponsabile') or u.get('mail')), _mail(u.get('pec'))) for u in uff if LIM['uff'] or u.get('ruoli') or re.search(r'tecnic|lavori|ragioner|finanz|patrimonio|manutenz|ambiente|segreter|general', u.get('nome', ''), re.I))
    righe_org = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (e_(o.get('incarico') or o.get('carica')), e_(o.get('nome')), e_(o.get('inCarica'))) for o in org)
    righe_ref = ''.join('<tr class="hl"><td>%s%s</td><td>%s</td><td>%s%s</td><td>%s</td><td>%s</td></tr>' % ('<span class="bd b-blu">RESPONSABILE DELLA SPESA</span><br>' if r.get('pagamenti') else '', e_(r['responsabile']), e_(r['ufficio']), r['n'], (' (%d pagamenti)' % r['pagamenti']) if r.get('pagamenti') else '', e_(r['ultimo']), ' · '.join(_mail(v) if '@' in v else _tel(v) for v in sorted(r['recapiti'])) or '—') for r in REF[:LIM.get('ref', 999)])
    cop = [('SIOPE+ luce/gas', (max(k for k in S if k[:1] == '2') if any(k[:1] == '2' for k in S) else 'non disponibile')),
           ('Albo pretorio', ('%s · %d atti · ultimo %s' % (meta['piattaforma'] or '—', len(A), ultimo_atto or '—')) if A else 'non ancora letto'),
           ('Contratti ANAC', '%d CIG energia (file 2026 non ancora scaricati)' % len(contr)), ('Opere OpenCUP', '%d dal 2025' % len(op)), ('COR (RNA aiuti)', 'non ancora tra le fonti')]
    FOGLI = (fogli_5_6(c, rif) + pagina_ganci(c, rif)) if LIM.get('fogli56', True) else ''
    return f'''<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Scheda {e_(c['nome'])}</title><style>
@page{{size:A4;margin:12mm 11mm}} body{{font:10.5px/1.4 'Noto Sans','DejaVu Sans',-apple-system,Helvetica,Arial,'Noto Color Emoji','Noto Sans Symbols 2',sans-serif;color:#111}} h1{{font-size:20px;margin:0;color:#0b1fd6}} h2{{font-size:13px;margin:14px 0 4px;color:#0b1fd6;border-bottom:1.5px solid #0b1fd6}}
.int{{display:flex;justify-content:space-between;border-bottom:3px solid #0b1fd6;padding-bottom:6px}} .meta{{text-align:right;font-size:9.5px;color:#333}} table{{width:100%;border-collapse:collapse;margin:3px 0}} th,td{{border:1px solid #ccd;padding:2.5px 4px;text-align:left;vertical-align:top}} th{{background:#eef1ff}}
.box{{border:1.5px solid #0b1fd6;border-radius:6px;padding:7px 9px;margin:6px 0}} .hl td{{background:#fff8d6}} .ih td{{background:#e9f7ee}} .pb{{page-break-before:always}} .riserv{{font-size:8.5px;color:#a00}} small{{color:#555}} .autore{{margin-top:8px;font-size:10px;border-top:1px solid #0b1fd6;padding-top:4px}} .note{{font-size:7.5px;column-count:2;column-gap:14px;padding-left:16px}} .note li{{break-inside:avoid}} .tel{{font-size:12px}} a.tel{{color:#0b1fd6;font-weight:700;text-decoration:none}} a{{color:#0b1fd6}} .bd{{display:inline-block;padding:1px 8px;border-radius:10px;font-weight:700;color:#111}} .b-ros{{background:#ffd6d6;color:#8a0000}} .b-ara{{background:#ffe7b8;color:#6b4000}} .b-ver{{background:#d7f5df;color:#0d5c24}} .b-gri{{background:#e8e8e8;color:#333}} .b-blu{{background:#dfe6ff;color:#0b1fd6}} .btn{{display:inline-block;background:#0b1fd6;color:#fff !important;padding:6px 12px;border-radius:8px;font-weight:700;text-decoration:none;font-size:12px}} .sint th{{width:22%}} .big{{font-size:13px;font-weight:700}} .gancio{{background:#fff3cd;border-color:#b58100}} .qr{{float:right;margin-left:8px;text-align:center;font-size:8.5px}}
</style></head><body>
<div class="int"><div><h1>{e_(c.get('denominazione') or 'Comune di ' + c['nome'])}</h1>{e_(c.get('nomeProvincia') or c.get('provincia'))} · {e_(regione)} · {e_(c.get('abitanti') or '—')} abitanti · CF {e_(c.get('cf'))}<br>{_itp_html(c)}</div>
<div class="meta">Scheda creata il <b>{oggi.strftime('%d/%m/%Y')}</b><br>Ultimo atto estratto: <b>{e_(ultimo_atto or 'nessuno')}</b><br>Realizzata da <b>{AUTORE}</b><br><span class="riserv">USO INTERNO · contiene nomi e dati commerciali</span><br><a href="{e_(url)}">🧭 Percorso dalla tua posizione</a></div></div>

<h2>🧭 Situazione in sintesi</h2>
<p class="mappa"><a class="btn" href="{e_(url)}">🧭 Apri il percorso dalla tua posizione al Comune (Google Maps)</a></p>
<table class="sint"><tr><th>Consip</th><td class="big">{_bd(STA['consip'])}</td><th>Salvaguardia</th><td class="big">{_bds(STA['salvaguardia'])}</td></tr>
<tr><th>Spesa luce+gas 2026 vs 2025</th><td colspan=3>{('<span class="bd %s">%+.0f%%</span> (media 2026 su 12 mesi rispetto al 2025)' % ('b-ros' if VAR > 10 else ('b-ara' if VAR > 0 else 'b-ver'), VAR)) if VAR is not None else 'n.d.'}{R_SIO}<br>{_lg_righe(S)}</td></tr>
<tr><th>Sopra i parametri di salvaguardia</th><td colspan=3>{_sopra_html(SOP, R_AU, R_SIO)}</td></tr>
<tr><th>Pagamenti SIOPE (12 mesi)</th><td colspan=3><span class="bd {'b-ros' if REG['semaforo'] == '🔴' else ('b-ara' if REG['semaforo'] == '🟡' else 'b-ver')}">{REG['semaforo']} {REG['mesiPagati']}/12 mesi pagati</span>{(' · ' + e_('; '.join(REG['note']))) if REG['note'] else ''}{' · <span class="bd b-ros">può far pensare a salvaguardia o morosità</span>' if REG['indizioSalvaguardia'] else ''}{R_SIO}</td></tr>
<tr><th>Rifasamento / energia reattiva</th><td colspan=3>{'⚠️ ' if RIFA['segnali'] else ''}{e_(RIFA['esito'])}{(' · ' + str(len(RIFA['segnali'])) + ' progetti/atti') if RIFA['segnali'] else ''}</td></tr>
<tr><th>Progetti energia dal 2025</th><td>{sum(1 for o in op0 if o.get('energia'))} CUP energia su {len(set(o['id'] for o in op0))}</td><th>Debiti f.b. / contenzioso</th><td>{'SÌ' if meta['segnali'].get('debiti_fuori_bilancio') else 'no'} / {'SÌ' if meta['segnali'].get('contenzioso') else 'no'}</td></tr>
<tr><th>Prove della verifica</th><td colspan=3><small>{e_(' · '.join(STA['prove']) or '—')}</small>{R_VA if VA else ''}</td></tr></table>
<div class="box gancio"><b>🎯 Gancio principale:</b> {e_(GANCI[0][0])} <small>(fonte: {e_(GANCI[0][1])})</small><br><b>Domanda:</b> «{e_(GANCI[0][2])}»</div>
{altri_dati(c, rif)}
<p><small>Esiti SÌ/NO/FORSE e stime sono <b>indizi</b> ricavati da dati pubblici: da confermare con il Comune, mai da presentare come fatti.</small></p>

<h2>📝 Studio pre-incontro</h2>
<div class="box">
<b>1. Situazione in 3 righe</b><br>Compra l’energia: <b>{e_(STA['consip'] if STA['consip'].startswith('SÌ') else ('salvaguardia ' + STA['salvaguardia'].lower() if not STA['salvaguardia'].startswith('NO') else STA['statoVerifica'].replace('_', ' ')))}</b>{(' fino a ' + e_(STA['fine'])) if STA.get('fine') else ''} · spesa luce ultimi 12 mesi {_eur(SOP.get('spesa12'))}{R_SIO} · tendenza 2026 {('%+.0f%%' % VAR) if VAR is not None else 'n.d.'}.<br>
<b>2. I 3 ganci</b><ol>{''.join('<li><b>%s</b> <small>(%s)</small><br>❓ «%s»</li>' % (e_(g[0]), e_(g[1]), e_(g[2])) for g in GANCI[:3])}</ol>
<b>3. Cosa portare</b>: brochure Realized PA · scheda «da lasciare» (senza prezzi) · modulo richiesta documenti Bill Audit.<br>
<b>4. Cosa chiedere</b>: una bolletta luce e una gas recenti · elenco POD/PDR · contratto o determina di adesione/affidamento in corso{' · conferma del regime di salvaguardia' if not STA['salvaguardia'].startswith('NO') else ''}{' · verifica penali di energia reattiva dopo i lavori' if RIFA['segnali'] else ''}.<br>
<b>5. Chi incontrare</b>: vedi «Da telefono» qui sotto (chi firma gli atti energia, Ufficio tecnico, Ragioneria).<br>
<b>6. Obiezioni probabili</b><ul>{''.join('<li>%s → %s</li>' % (e_(o[0]), e_(o[1])) for o in ([AN.OBIEZIONI['consip']] if STA['consip'].startswith('SÌ') else []) + [AN.OBIEZIONI['budget'], AN.OBIEZIONI['gia'], AN.OBIEZIONI['tempo']])}</ul>
<b>7. Esito atteso</b>: ricevere le bollette e l’elenco POD entro una data concordata → fase 3 «Incontro» nei Comuni del mese; appunti: ______________________________________________
</div>

<h2>📞 Da telefono</h2>
<div class="box">
<div class="qr">{('<img src="%s" width="92"><br>Percorso Google Maps' % qr) if qr else ''}</div>
<b>Chi chiamare</b><ol>{''.join('<li class="tel">%s</li>' % x for x in chi) or '<li>—</li>'}</ol>
<b>Aggancio</b><ul>{''.join('<li>%s</li>' % x for x in agg)}</ul>
<b>Pipeline</b>: {('fase %d · %s · prossima azione: %s' % (pip['fase'], e_(pip['stato']), e_((pip.get('prossima') or {}).get('testo', '—')))) if pip else 'non assegnato nel mese'}<br>
<b>Centralino / PEC</b>: {_tel(next((u.get('telefono') for u in uff if u.get('telefono')), ''))} · {_mail(c.get('pec'))} · Sito: <a href="{e_(c.get('sito') or '')}">{e_(c.get('sito') or '—')}</a>
</div>
<h2>🗺 Percorso verso il Comune</h2>
<p>Destinazione: <b>{e_(dest)}</b><br>Link Google Maps (in auto, dalla posizione attuale): <a href="{e_(url)}">{e_(url)}</a><br><small>Dal telefono: inquadra il QR code qui sopra. Nella scheda interattiva il link apre direttamente il navigatore.</small></p>

<h2>👥 Contatti del Comune</h2>
<b>Organi</b>{R_INT}: {(' · '.join('%s <b>%s</b>' % (e_(o.get('incarico') or o.get('carica')), e_(o.get('nome'))) for o in org)) if not LIM['org'] else ''}{('<table><tr><th>Carica</th><th>Nome</th><th>In carica dal</th></tr>' + (righe_org or '<tr><td colspan=3>—</td></tr>') + '</table>') if LIM['org'] else ''}
<b>Referenti dagli atti (determine e delibere energia)</b><table><tr><th>Responsabile</th><th>Ufficio</th><th>Atti</th><th>Ultimo</th><th>Recapiti nell'atto</th></tr>{righe_ref or '<tr><td colspan=5>Nessun atto letto con firmatario (albo non ancora estratto o atti senza responsabile)</td></tr>'}</table>
<b>Uffici (Indice PA)</b>{R_IPA} <small>in giallo gli uffici utili per l'energia</small><table><tr><th>Ufficio</th><th>Responsabile</th><th>Telefono</th><th>Mail</th><th>PEC</th></tr>{righe_uff or '<tr><td colspan=5>—</td></tr>'}</table>

<h2>⚡ Fornitori, utenze e affidamenti</h2>
<p><b>Fornitori individuati</b> ({len(forn)}): {e_(' · '.join(forn) or '—')}<br>
<b>Stato di acquisto</b>: {e_(st.replace('_', ' ') or '—')}{(' · fino a ' + e_(VA['fine'])) if VA.get('fine') else ''}<br>
<b>Utenze individuate</b>: POD {len(meta['pod'])} {e_(', '.join(sorted(meta['pod'])[:40]))} · PDR {len(meta['pdr'])} {e_(', '.join(sorted(meta['pdr'])[:40]))}<br>
<b>Affidamenti a società in house / partecipate</b>: {len(inh)} <small>(righe in verde)</small></p>
<b>Tutti i fornitori elettrici e gas</b>{_tab_fornitori(contr, meta, rif)}
<b>Tutti i POD e PDR individuati</b>{_tab_pod(A, meta, rif)}
<table><tr><th>Data</th><th>Categoria</th><th>Fornitore</th><th>Oggetto</th><th>Procedura</th><th>Importo</th><th>CIG</th></tr>{righe_c or '<tr><td colspan=7>Nessun contratto energia in ANAC 2023–2025</td></tr>'}</table>

<h2>📈 Spesa luce e gas (SIOPE+, dal 2025){R_SIO}</h2>
{_siope_compatta(S) if LIM['siope'] == 'compatta' else ''}<table>{('<tr><th>Mese</th><th>Luce (1.03.02.05.004)</th><th>Gas (1.03.02.05.006)</th><th>Totale</th></tr>' + (righe_sp or '<tr><td colspan=4>Dati SIOPE non disponibili</td></tr>')) if LIM['siope'] != 'compatta' else ''}
{_lg_totali(S)}</table>

<h2>🏗 Interventi con CUP dal 2025 (OpenCUP)</h2>
<table><tr><th>CUP</th><th>Anno</th><th>Titolo</th><th>Settore</th><th>Importo</th><th>Stato</th></tr>{righe_op or '<tr><td colspan=6>Nessun intervento con CUP dal 2025</td></tr>'}</table>
<small>In verde gli interventi legati all’energia. COR (Registro nazionale aiuti): fonte non ancora collegata.</small>

{aggiornamenti_determine(c, A, rif)}
<h2>📄 Tutti gli atti estratti ({len(A)})</h2>
<table><tr><th>Data</th><th>N.</th><th>Tipo</th><th>Oggetto</th><th>Ufficio</th><th>Responsabile</th><th>Link</th></tr>{righe_a or '<tr><td colspan=7>Albo pretorio non ancora letto per questo Comune</td></tr>'}</table>

<h2>🗂 Fonti e copertura</h2><table>{''.join('<tr><th>%s</th><td>%s</td></tr>' % (e_(a), e_(b)) for a, b in cop)}</table>
<h2>📚 Riferimenti</h2><ol class="note">{''.join('<li>%s%s</li>' % (e_(t), (' — <a href="%s">%s</a>' % (e_(u), e_(u))) if u else '') for t, u in NOTE)}</ol>
{('<p><small>Elenco ridotto ai più rilevanti: %d atti, %d contratti e %d CUP in tutto, completi nell’allegato «Scheda completa».</small></p>' % (len(A), len(contr), len(op))) if LIM['atti'] < 9999 else ''}
<p class="autore">Scheda realizzata da <b>{AUTORE}</b> · Realized · {oggi.strftime('%d/%m/%Y')}</p>
<p class="riserv">Dati da fonti pubbliche (Indice PA, Ministero dell’Interno, SIOPE+, ANAC, OpenCUP, albo pretorio). I dati ricavati dal testo degli atti sono da verificare sull’atto. Documento interno: non consegnare al Comune.</p>
{FOGLI}
</body></html>'''


def _stampa(h, out):
    import scheda_config as SC
    tmp = out[:-4] + '.html'; open(tmp, 'w', encoding='utf-8').write(P.sistema_link(h))
    subprocess.run([SC.CHROME, '--headless', '--disable-gpu', '--no-pdf-header-footer', '--hide-scrollbars', '--print-to-pdf=' + out, tmp], capture_output=True, timeout=180)
    os.remove(tmp)
    try:
        import fitz; return fitz.open(out).page_count
    except Exception: return 0


LIVELLI = [dict(ref=10, forn=12, pod=30, contr=12, op=8, atti=15, uff=False, org=False, siope='compatta', note=999), dict(ref=6, forn=8, pod=20, contr=8, op=5, atti=8, uff=False, org=False, siope='compatta', note=999),
           dict(ref=4, forn=6, pod=12, contr=5, op=3, atti=5, uff=False, org=False, siope='compatta', note=999), dict(ref=3, forn=4, pod=8, contr=3, op=2, atti=3, uff=False, org=False, siope='compatta', note=999)]


def pdf(q, cartella=None, completa=True):
    """scheda di MASSIMO 4 PAGINE (decisione di Vincenzo 30/11) + allegato «Scheda completa» con tutti gli atti, contratti e CUP"""
    c = comune(q)
    if not c: return {'errore': 'Comune non trovato: %s' % q}
    if not cartella:
        try:
            import albo_archivia_icloud as A
            cartella = os.path.join(A._cartella_comune(c.get('regione') or A.REGIONE_DI_PROV.get(c.get('provincia'), ''), c.get('nomeProvincia') or c.get('provincia'), c['nome']), '00_Scheda')
        except Exception:
            cartella = os.path.join(D, 'schede-modello')
    os.makedirs(cartella, exist_ok=True); base = re.sub(r'[^A-Za-z0-9]+', '-', c['nome']).strip('-'); oggi = time.strftime('%Y-%m-%d')
    out = os.path.join(cartella, '%s_Scheda-modello-%s.pdf' % (oggi, base)); pag = 0
    for lv in LIVELLI:
        LIM.update(lv); pag = _stampa(html_scheda(c), out)
        if pag and pag <= 7: break      # 4 pagine di scheda + fogli 5 (mappa), 6 (Comuni vicini) e 7 (ganci)
    try: aggiungi_note_pdf(out, c); pag += 1
    except Exception as ex_: print('[scheda] note pdf:', ex_)
    r = {'ok': os.path.exists(out), 'file': out, 'comune': c['nome'], 'pagine': pag}
    try:                                                  # v1.38.0: la stessa scheda come struttura Markdown
        md_ = out[:-4] + '.md'; open(md_, 'w', encoding='utf-8').write('---\ntitolo: Scheda modello %s\ndata: %s\nautore: Arch. Vincenzo Vignola · Realized\nuso: interno\n---\n\n' % (c['nome'], oggi) + html_a_md(html_scheda(c))); r['md'] = md_
    except Exception as ex_: print('[scheda] md:', ex_)
    if completa:
        LIM.update(ref=999, forn=999, pod=999, contr=999, op=999, atti=9999, uff=True, org=True, siope='tabella', note=999)
        out2 = os.path.join(cartella, '%s_Scheda-completa-%s.pdf' % (oggi, base)); r['completa'] = out2; r['pagineCompleta'] = _stampa(html_scheda(c), out2)
        try: aggiungi_note_pdf(out2, c)
        except Exception: pass
    LIM.update(LIVELLI[0]); return r

# ---------------- v1.29.0 (30/11/2026) — stessa scheda come TESTO impaginato per Telegram (HTML di Telegram, messaggi ≤ 4.000 caratteri) ----------------
def testo_tg(q):
    c = comune(q)
    if not c: return []
    E = (_j(os.path.join(D, 'energia-comuni.json'), {}) or {}).get('comuni', {}).get(c['ipa'], {}) or {}
    VA = (_j(os.path.join(D, 'verifica-acquisto.json'), {}) or {}).get(c['ipa'], {}) or {}
    OP = ((_j(os.path.join(D, 'opere-comuni.json'), {}) or {}).get('comuni') or {}).get(str(c.get('cf', '')).zfill(11), []) or []
    A, meta, _ = atti(c); REF = referenti_da_atti(A); S = siope(c.get('cf', ''))
    url, dest = maps_url(c); uff = c.get('uffici') or []; org = c.get('organi') or []; contr = E.get('contratti') or []
    ult = (A[0].get('data_iso') or A[0].get('data')) if A else 'nessuno'
    B = []  # blocchi
    B.append('🏛 <b>%s</b>\n%s · %s · %s abitanti · CF %s\n🗓 Scheda del %s · ultimo atto estratto: <b>%s</b>\n<i>Uso interno</i>' % (
        e_(c.get('denominazione') or c['nome']), e_(c.get('nomeProvincia') or c.get('provincia')), e_(__import__('scheda_analisi').regione_di(c)), e_(c.get('abitanti') or '—'), e_(c.get('cf')), datetime.date.today().strftime('%d/%m/%Y'), e_(ult)) + '\n' + _itp_tg(c))
    import importlib, scheda_analisi as AN; importlib.reload(AN)
    STA = AN.stato(VA, contr); REG = AN.regolarita(S); SOP = AN.sopra_parametri(S, AN.regione_di(c), STA['salvaguardia'])
    RIFA = AN.rifasamento([o for o in OP if str(o.get('anno') or '') >= '2025'], A)
    _y = sum(v['luce'] + v['gas'] for k, v in S.items() if k.startswith('2025') and isinstance(v, dict)); _m = sorted(k for k in S if k.startswith('2026'))
    VAR = ((sum(S[k]['luce'] + S[k]['gas'] for k in _m) / len(_m) * 12 / _y - 1) * 100) if (_y and _m) else None
    G = AN.ganci(STA, REG, SOP, RIFA, meta, VAR, STA.get('fine'))
    T = ['🧭 <b>SITUAZIONE IN SINTESI</b>', 'Consip: <b>%s</b> · Salvaguardia: <b>%s</b>' % (e_(STA['consip']), e_(STA['salvaguardia'])),
         'Pagamenti SIOPE 12 mesi: %s %d/12%s' % (REG['semaforo'], REG['mesiPagati'], (' · ' + e_('; '.join(REG['note']))) if REG['note'] else '')]
    if SOP.get('applicabile'): T.append('Sopra il PUN (Ω %s %.2f €/MWh): <b>€ %.0f–%.0f/anno</b> [stima]' % (e_(SOP['omega']['esercente']), SOP['omega']['omega'], SOP['extraPUN'][0], SOP['extraPUN'][1]))
    T.append('Rifasamento: %s · progetti/atti segnale: %d' % (e_(RIFA['esito']), len(RIFA['segnali'])))
    T.append('\n📝 <b>STUDIO PRE-INCONTRO · 3 ganci</b>')
    for i, g in enumerate(G[:3], 1): T.append('%d. <b>%s</b> (%s)\n   ❓ «%s»' % (i, e_(g[0]), e_(g[1]), e_(g[2])))
    T.append('Cosa chiedere: bolletta luce + gas, elenco POD/PDR, contratto o determina in corso.')
    T.append('<i>Indizi da dati pubblici: da confermare col Comune.</i>')
    B.append('\n'.join(T))
    T = ['📞 <b>DA TELEFONO</b>']
    for r in REF[:3]: T.append(('💶 <b>RESPONSABILE DELLA SPESA</b> (firma le determine di pagamento)\n' if r.get('pagamenti') else '') + '• <b>%s</b> · %s (firma %d atti, ultimo %s)%s' % (e_(r['responsabile'] or '—'), e_(r['ufficio']), r['n'], e_(r['ultimo']), ('\n  ☎ ' + e_(', '.join(sorted(r['recapiti'])))) if r['recapiti'] else ''))
    for u in [x for x in uff if x.get('ruoli') or re.search(r'tecnic|lavori pubblici|ragioner|finanz', x.get('nome', ''), re.I)][:4]:
        T.append('• <b>%s</b> · %s\n  ☎ %s · ✉ %s' % (e_(u.get('responsabile') or '—'), e_(u.get('nome')), e_(u.get('telResponsabile') or u.get('telefono') or '—'), e_(u.get('mailResponsabile') or u.get('mail') or u.get('pec') or '—')))
    st = VA.get('stato', '')
    T.append('\n🎯 Stato acquisto: <b>%s</b>%s' % (e_(st.replace('_', ' ') or '—'), (' · fino a ' + e_(VA['fine'])) if VA.get('fine') else ''))
    sg = [k.replace('_', ' ') for k, v in (meta['segnali'] or {}).items() if v]
    if sg: T.append('🚦 Segnali negli atti: <b>%s</b>' % e_(', '.join(sg)))
    T.append('PEC: %s · Sito: %s' % (e_(c.get('pec') or '—'), e_(c.get('sito') or '—')))
    B.append('\n'.join(T))
    B.append('🗺 <b>PERCORSO</b>\n%s\n<a href="%s">Apri il percorso in Google Maps</a>' % (e_(dest), e_(url)))
    T = ['👥 <b>CONTATTI</b>', '<u>Organi</u>'] + ['• %s: %s' % (e_(o.get('incarico') or o.get('carica')), e_(o.get('nome'))) for o in org]
    if REF: T += ['<u>Referenti dagli atti</u>'] + ['• %s · %s · %d atti%s' % (e_(r['responsabile']), e_(r['ufficio']), r['n'], (' · ☎ ' + e_(', '.join(sorted(r['recapiti'])))) if r['recapiti'] else '') for r in REF]
    T += ['<u>Uffici (Indice PA)</u>'] + ['• %s%s: %s · ☎ <b>%s</b> · ✉ %s' % ('⭐ ' if (u.get('ruoli') or re.search(r'tecnic|lavori|ragioner|finanz|patrimonio|manutenz', u.get('nome', ''), re.I)) else '', e_(u.get('nome')), e_(u.get('responsabile') or '—'), e_(u.get('telResponsabile') or u.get('telefono') or '—'), e_(u.get('mailResponsabile') or u.get('mail') or '—')) for u in uff]
    B.append('\n'.join(T))
    inh = [x for x in contr if INHOUSE.search((x.get('procedura') or '') + ' ' + (x.get('fornitore') or ''))]
    forn = sorted(set([x.get('fornitore') for x in contr if x.get('fornitore')] + list(meta['fornitori'])))
    T = ['⚡ <b>FORNITORI, UTENZE E AFFIDAMENTI</b>', 'Fornitori: %s' % e_(' · '.join(forn) or '—'),
         'POD (%d): %s' % (len(meta['pod']), e_(', '.join(sorted(meta['pod'])[:30]) or '—')), 'PDR (%d): %s' % (len(meta['pdr']), e_(', '.join(sorted(meta['pdr'])[:30]) or '—')),
         'Affidamenti in house / partecipate: %d' % len(inh), '<u>Contratti energia (ANAC)</u>']
    for x in sorted(contr, key=lambda x: x.get('data') or '', reverse=True):
        T.append('• %s · %s%s · %s · %s · %s %s' % (e_(x.get('data')), '🟢 ' if x in inh else '', e_(x.get('fornitore') or '—'), e_((x.get('oggetto') or '')[:80]), _eur(x.get('importo')), e_(x.get('tipo') or ''), e_(x.get('cig') or '')))
    B.append('\n'.join(T))
    y25 = sum(v['luce'] + v['gas'] for k, v in S.items() if k.startswith('2025') and isinstance(v, dict)); m26 = sorted(k for k in S if k.startswith('2026'))
    T = ['📈 <b>SPESA LUCE E GAS (SIOPE+)</b>'] + ['• %s: luce %s · gas %s · <b>%s</b>' % (k, _eur(v['luce']), _eur(v['gas']), _eur(v['luce'] + v['gas'])) for k, v in sorted(S.items()) if isinstance(v, dict)]
    T.append('Totale 2025: <b>%s</b> · 2026 (%d mesi): <b>%s</b>' % (_eur(y25), len(m26), _eur(sum(S[k]['luce'] + S[k]['gas'] for k in m26))))
    B.append('\n'.join(T))
    vis = set(); op = [o for o in OP if str(o.get('anno') or '') >= '2025' and not (o['id'] in vis or vis.add(o['id']))]
    B.append('\n'.join(['🏗 <b>INTERVENTI CUP DAL 2025</b> (%d)' % len(op)] + ['• %s%s · %s · %s · %s' % ('⚡ ' if o.get('energia') else '', e_(o.get('id')), e_(o.get('anno')), e_((o.get('titolo') or '')[:90]), _eur(o.get('importo'))) for o in op] or ['—']))
    T = ['📄 <b>ATTI ESTRATTI</b> (%d%s)' % (len(A), ', qui gli ultimi 50: elenco completo nel PDF' if len(A) > 50 else '')]
    for a in A[:50]:   # v2.2.1: su Telegram al massimo 50 atti
        u = a.get('url') or a.get('url_elenco') or ''
        T.append('• %s · %s n. %s · %s%s%s' % (e_(a.get('data_iso') or a.get('data')), e_((a.get('tipo') or '').replace('_', ' ')), e_(a.get('numero') or 's.n.'), e_((a.get('oggetto') or '')[:110]),
                                              (' · ' + e_(a.get('responsabile'))) if a.get('responsabile') else '', (' · <a href="%s">atto</a>' % e_(u)) if u else ''))
    if not A: T.append('Albo pretorio non ancora letto per questo Comune.')
    B.append('\n'.join(T))
    try:   # v2.2.0: appuntamento, radar gare e scadenze, libreria atti
        import importlib, scheda_radar_libreria as SRL; importlib.reload(SRL); B[1:1] = SRL.tg(c)[:1]; B += SRL.tg(c)[1:]
    except Exception as ex_: B.append('📡📚 Radar e libreria non disponibili: %s' % e_(repr(ex_)[:200]))
    B.append('ℹ️ Fonti: Indice PA, Ministero dell’Interno, SIOPE+, ANAC, OpenCUP, albo pretorio. Riferimenti numerati completi nel PDF «Scheda modello». Dati dagli atti da verificare.')
    # spezzo in messaggi da ≤ 3.900 caratteri, senza tagliare una riga
    out, cur = [], ''
    for b in B:
        for riga in b.split('\n'):
            if len(cur) + len(riga) + 1 > 3900: out.append(cur); cur = ''
            cur += riga + '\n'
        cur += '\n'
    if cur.strip(): out.append(cur)
    return out


# ---------------- v1.34.0 (30/11/2026) — «Altri dati», foglio 5 (mappa) e foglio 6 (10 Comuni più vicini su STRADA) ----------------
def dati_mappa(ipa, _mem={}):
    """riga del Comune come nella Mappa dei Comuni (punteggio, €/abitante, stato finanziario, ANAC, canale…), cache 6 ore"""
    f = os.path.join(D, 'cache-mappa-schede.json')
    try:
        if time.time() - os.path.getmtime(f) < 6 * 3600 and not _mem: _mem.update(json.load(open(f)))
    except Exception: pass
    if not _mem:
        import mappa_realized as MP
        _mem.update({c['ipa']: c for c in MP.mappa()['comuni'] if c.get('ipa')}); json.dump(_mem, open(f, 'w'), ensure_ascii=False)
    return _mem.get(ipa) or {}


_MEMO = {}
def _memo(chiave, fn, secondi=900):
    """cache in memoria per i pezzi pesanti (vicini, mappa, spese): la scheda li ricalcola più volte per il limite di pagine"""
    t = time.time(); x = _MEMO.get(chiave)
    if x and t - x[0] < secondi: return x[1]
    v = fn(); _MEMO[chiave] = (t, v); return v


def vicini(ipa, n=24):
    return _memo(('vicini', ipa, n), lambda: _vicini(ipa, n))


def _vicini(ipa, n=24):
    """10 Comuni più vicini con km di STRADA (Google Routes, cache 30 giorni) e punteggi — da vicini_giro.tabella"""
    m = sys.modules.get('__main__')
    if hasattr(m, 'config'):
        import vicini_giro as V; return V.tabella(ipa, n)
    import urllib.request
    try:
        req = urllib.request.Request('http://127.0.0.1:9903/api/vg/tabella', data=json.dumps({'da': ipa, 'n': n}).encode(), headers={'Content-Type': 'application/json'})
        return json.load(urllib.request.urlopen(req, timeout=120))
    except Exception as ex:
        return {'errore': str(ex)[:120], 'comuni': []}


def _tile(z, x, y):
    import urllib.request
    p = os.path.join(D, 'cache-tiles', str(z), str(x), '%d.png' % y)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        req = urllib.request.Request('https://tile.openstreetmap.org/%d/%d/%d.png' % (z, x, y), headers={'User-Agent': 'VinS-Realized/1.0 (scheda Comune, uso interno, cache locale)'})
        open(p, 'wb').write(urllib.request.urlopen(req, timeout=20).read())
    return p


COL_DEC = ['#cbd5e1', '#93c5fd', '#38bdf8', '#2dd4bf', '#4ade80', '#a3e635', '#facc15', '#fb923c', '#ef4444', '#b91c1c']      # come mappa-comuni.js (COL_DEC)


def _marker(d, x, y, v, vmax, col, canale, badges, num):
    """pallino come nella Mappa dei Comuni: colore = decina di punteggio, grandezza = punteggio, bordo = come compra, numero = punteggio"""
    import math
    from PIL import ImageFont
    r = int(9 + 9 * math.sqrt(max(0, v) / (vmax or 1)))
    chiaro = col in ('#cbd5e1', '#93c5fd', '#facc15', '#a3e635', '#4ade80', '#2dd4bf')
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    if canale == 'consip': d.ellipse((x - r - 3, y - r - 3, x + r + 3, y + r + 3), outline='#1d4ed8', width=1); d.ellipse((x - r, y - r, x + r, y + r), outline='#1d4ed8', width=2)
    elif canale == 'diretto': d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), outline='#111827', width=3)
    elif canale == 'gara':
        for k in range(0, 360, 30): d.arc((x - r - 1, y - r - 1, x + r + 1, y + r + 1), k, k + 18, fill='#7c3aed', width=3)
    else:
        for k in range(0, 360, 20):
            px_, py_ = x + (r + 1) * math.cos(math.radians(k)), y + (r + 1) * math.sin(math.radians(k)); d.ellipse((px_ - 1, py_ - 1, px_ + 1, py_ + 1), fill='#6b7280')
    try: f1 = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 11 if r < 14 else 13); f2 = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 9)
    except Exception: f1 = f2 = ImageFont.load_default()
    d.text((x, y), str(num), fill='#111' if chiaro else 'white', font=f1, anchor='mm')
    def pill(px_, py_, t, bg, fg='white', fnt=f2):
        w = 5 + 6 * len(t); d.rounded_rectangle((px_ - w / 2, py_ - 7, px_ + w / 2, py_ + 7), radius=6, fill=bg, outline='white'); d.text((px_, py_), t, fill=fg, font=fnt, anchor='mm')
    for (t, bg, fg, pos) in badges:
        dx, dy = {'bl': (-r + 2, r - 2), 'tl': (-r + 2, -r + 2), 'tr': (r - 2, -r + 2), 'br': (r - 2, r - 2)}[pos]; pill(x + dx, y + dy, t, bg, fg)
    return r


def mappa_png(centro, punti, W=760, H=820):
    """mappa OpenStreetMap con il Comune (★ rosso) e i vicini disegnati come nella Mappa dei Comuni di VinS. punti: [{lat,lng,v,canale,badges,num}] → (PNG base64, posizioni px)"""
    import math
    from PIL import Image, ImageDraw, ImageFont
    def px(lat, lng, z):
        n = 2 ** z; x = (lng + 180) / 360 * n * 256; s_ = math.sin(math.radians(lat)); y = (0.5 - math.log((1 + s_) / (1 - s_)) / (4 * math.pi)) * n * 256; return x, y
    tutti = [centro] + [(p['lat'], p['lng']) for p in punti]; z = 14
    while z > 5:
        xs, ys = zip(*[px(p[0], p[1], z) for p in tutti])
        if max(xs) - min(xs) < W - 100 and max(ys) - min(ys) < H - 100: break
        z -= 1
    cx, cy = [(a + b) / 2 for a, b in ((min(xs), max(xs)), (min(ys), max(ys)))]; x0, y0 = cx - W / 2, cy - H / 2
    img = Image.new('RGB', (W, H), 'white')
    coppie = [(tx, ty) for tx in range(int(x0 // 256), int((x0 + W) // 256) + 1) for ty in range(int(y0 // 256), int((y0 + H) // 256) + 1)]
    from concurrent.futures import ThreadPoolExecutor
    def _t(c_):
        try: return c_, _tile(z, c_[0], c_[1])
        except Exception: return c_, None
    with ThreadPoolExecutor(max_workers=6) as ex_:                      # le tessere si scaricano in parallelo (prima una alla volta)
        for (tx, ty), f_ in ex_.map(_t, coppie):
            if f_:
                try: img.paste(Image.open(f_).convert('RGB'), (int(tx * 256 - x0), int(ty * 256 - y0)))
                except Exception: pass
    d = ImageDraw.Draw(img); vmax = max([p.get('v') or 0 for p in punti] + [1]); pos = []
    try: fnt = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    except Exception: fnt = ImageFont.load_default()
    for p in punti:
        x, y = px(p['lat'], p['lng'], z); x -= x0; y -= y0; v = p.get('v') or 0
        col = COL_DEC[min(9, max(0, int(v // 10)))]
        r = _marker(d, x, y, v, vmax, col, p.get('canale'), p.get('badges') or [], p.get('num', ''))
        pos.append((x, y, r + 4))
    x, y = px(centro[0], centro[1], z); x -= x0; y -= y0
    d.ellipse((x - 14, y - 14, x + 14, y + 14), fill='#d00000', outline='white', width=3); d.text((x, y), '★', fill='white', font=fnt, anchor='mm')
    d.rectangle((W - 190, H - 18, W, H), fill='white'); d.text((W - 186, H - 16), '© OpenStreetMap contributors', fill='#333')
    b = io.BytesIO(); img.save(b, format='PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode(), pos, (W, H)


LEGENDA_MAPPA = (
    '<div class="leg" style="font-size:9px"><b>Legenda della mappa</b> (come nella Mappa dei Comuni di VinS)<br>'
    '<b>Numero nel pallino</b> = punteggio · <b>grandezza</b> = punteggio · <b>colore</b> = punteggio per decine: ' + ''.join('<span style="display:inline-block;width:11px;height:11px;border-radius:6px;background:%s;border:1px solid #888;vertical-align:middle"></span> %d–%d ' % (c_, i * 10, i * 10 + 9) for i, c_ in enumerate(COL_DEC)) +
    '<br><b>Bordo = come compra</b>: <span style="border:3px solid #111827;border-radius:8px;padding:0 5px">continuo nero</span> affidamento diretto · <span style="border:4px double #1d4ed8;border-radius:8px;padding:0 4px">doppio blu</span> Consip/convenzione · '
    '<span style="border:3px dashed #7c3aed;border-radius:8px;padding:0 4px">tratteggiato viola</span> gara/CUC · <span style="border:2px dotted #6b7280;border-radius:8px;padding:0 4px">puntinato grigio</span> nessun CIG<br>'
    '<b>Etichetta in alto a destra</b> = qualificazione ANAC: <span class="bd" style="background:#16a34a;color:#fff">SF1/SF2/SF3</span> servizi e forniture · <span class="bd" style="background:#f59e0b;color:#fff">L</span> solo lavori · <span class="bd" style="background:#dc2626;color:#fff">✕</span> non qualificato<br>'
    '<b>In basso a sinistra</b> <span class="bd" style="background:#2563eb;color:#fff">C</span> Consip/convenzione attuale · <span class="bd" style="background:#fff;color:#2563eb;border:1px solid #2563eb">C</span> passata · '
    '<b>in alto a sinistra</b> <span class="bd" style="background:#ea580c;color:#fff">S</span> salvaguardia confermata · <span class="bd" style="background:#fff;color:#ea580c;border:1px dashed #ea580c">S?</span> probabile · '
    '<span class="bd" style="background:#fde047;color:#111">*</span> dati parziali · <span class="bd" style="background:#0f766e;color:#fff">≈</span> spesa energia stabile 2023-25 (±10%) · trend spesa 2025/2024: <span style="color:#dc2626">▲</span> sale (oltre +5%) <span style="color:#16a34a">▼</span> scende <span style="color:#6b7280">＝</span> invariata · '
    '<span style="color:#d00000">★</span> Comune della scheda · <b>clic su un pallino</b> = scheda di quel Comune</div>')


def luce_2026(cf):
    return _memo(('luce', cf), lambda: _luce_2026(cf), 1800)


def _luce_2026(cf):
    """spesa luce SIOPE: 2025 intero, 2026 stimata su 12 mesi (media dei mesi disponibili × 12) e variazione % — stessa convenzione di VinS"""
    S = siope(cf); l25 = sum(v['luce'] for k, v in S.items() if k.startswith('2025') and isinstance(v, dict))
    m26 = [v['luce'] for k, v in sorted(S.items()) if k.startswith('2026') and isinstance(v, dict)]
    stim = (sum(m26) / len(m26) * 12) if m26 else None
    return l25, stim, ((stim / l25 - 1) * 100) if (stim is not None and l25) else None, len(m26)


def _badges_mappa(m):
    """badge del pallino come nella Mappa dei Comuni: ANAC (alto-destra), Consip C (basso-sx), salvaguardia S (alto-sx), parziale *, stabile ≈ (basso-dx)"""
    B = []; a = m.get('stAcq') or {}; q = m.get('qualif') or {}
    t = q.get('livelloSF') or ('L' if q.get('qualificato') else '✕'); B.append((t, '#16a34a' if q.get('livelloSF') else ('#f59e0b' if q.get('qualificato') else '#dc2626'), 'white', 'tr'))
    if a.get('consip') == 'attuale': B.append(('C', '#2563eb', 'white', 'bl'))
    elif a.get('consip') == 'passato': B.append(('C', 'white', '#2563eb', 'bl'))
    if a.get('salv') == 'confermata': B.append(('S', '#ea580c', 'white', 'tl'))
    elif a.get('salv') == 'probabile': B.append(('S?', 'white', '#ea580c', 'tl'))
    if a.get('parziale'): B.append(('*', '#fde047', '#111', 'tr'))
    if m.get('stabile'): B.append(('≈', '#0f766e', 'white', 'br'))
    return B


def fogli_5_6(c, rif):
    V = vicini(c['ipa']); L = sorted(V.get('comuni') or [], key=lambda x: x.get('kmAria') or 9999)[:20]; da = V.get('da') or {}      # i 20 più vicini IN LINEA D'ARIA, con km e minuti su strada
    G = (_j(os.path.join(D, 'geo-comuni.json'), {}) or {}); g = G.get(c['ipa']) or G.get(c.get('id')) or {}
    lat, lng = da.get('lat') or g.get('lat'), da.get('lng') or g.get('lng')
    R_V = rif('%s · distanze su strada calcolate il %s' % (V.get('fonte') or 'Google Routes', V.get('calcolato') or ''), 'https://developers.google.com/maps/documentation/routes')
    R_O = rif('Mappa: © OpenStreetMap contributors', 'https://www.openstreetmap.org/copyright')
    cf_di = {x['ipa']: x.get('cf', '') for x in (_j(os.path.join(D, 'rubrica-comuni.json'), {'comuni': []})['comuni'])}
    for x in L:
        x['mappa'] = dati_mappa(x['ipa']); x['luce'] = luce_2026(cf_di.get(x['ipa'], ''))
    pts = [{'lat': x['lat'], 'lng': x['lng'], 'v': x.get('punteggio') or 0, 'canale': x.get('canale'), 'badges': _badges_mappa(x['mappa']), 'num': i} for i, x in enumerate(L, 1) if x.get('lat')]
    img, pos, (W_, H_) = ('', [], (1, 1))
    try:
        if lat: img, pos, (W_, H_) = _memo(('mappa', c['ipa']), lambda: mappa_png((lat, lng), pts))
    except Exception: img = ''
    url_c, dest = maps_url(c)
    f5 = '<h2 class="pb">🗺 Foglio 5 · Dove si trova %s%s</h2>' % (e_(c['nome']), R_O)
    if img:
        ancore = ''.join(('<a href="' + P.base(9903) + '/scheda/%s" title="%s" style="position:absolute;left:%.2f%%;top:%.2f%%;width:%.2f%%;height:%.2f%%;transform:translate(-50%%,-50%%);display:block"></a>') % (
            e_(L[i]['ipa']), e_(L[i]['nome']), x / W_ * 100, y / H_ * 100, 2 * r / W_ * 100, 2 * r / H_ * 100) for i, (x, y, r) in enumerate(pos))
        f5 += '<div style="position:relative"><img src="%s" style="width:100%%;border:1px solid #ccd;border-radius:6px">%s</div>' % (img, ancore)
    else: f5 += '<p>Mappa non disponibile (coordinate mancanti).</p>'
    f5 += '<p>★ rosso = %s · pallini numerati = i 20 Comuni più vicini in linea d&rsquo;aria (foglio 6) · <b>clic su un pallino = scheda di quel Comune</b> (serve Tailscale acceso: si apre dal server VinS) · <a class="btn" href="%s">🧭 Percorso dalla tua posizione</a></p>' % (e_(c['nome']), e_(url_c)) + LEGENDA_MAPPA
    if not L: return f5 + '<h2>🚗 Foglio 6 · Comuni vicini</h2><p>Elenco non disponibile: %s</p>' % e_(V.get('errore', ''))
    righe = ''
    L = sorted(L, key=lambda x: (x.get('minuti') if isinstance(x.get('minuti'), (int, float)) else 9999, x.get('km') or 9999))   # v1.102.0: ordine per tempo su strada
    for i, x in enumerate(L, 1):
        u = 'https://www.google.com/maps/dir/?api=1&origin=%s&destination=%s&travelmode=driving' % (urllib.parse.quote('%s (%s)' % (c['nome'], c.get('provincia', ''))), urllib.parse.quote('Municipio %s (%s)' % (x['nome'], x.get('prov', ''))))
        l25, stim, dl, nm = x['luce']; pu = x.get('punteggio') or 0
        bd = ('<span class="bd %s">%+.0f%%</span>' % ('b-ros' if dl > 10 else ('b-ara' if dl > 0 else 'b-ver'), dl)) if dl is not None else '—'
        righe += ('<tr><td><b>%d</b></td><td><a href="' + P.base(9903) + '/scheda/%s"><b>%s</b></a> (%s)</td><td><b>%s</b>%s<br><small>%s min</small></td><td>%s</td><td><span class="bd %s">%s</span></td><td>%s</td><td>%s</td><td>%s<br><small>(%d mesi)</small></td><td>%s</td><td>%s%s</td><td>%s</td><td>%s</td><td><a href="%s">percorso</a></td></tr>') % (
            i, e_(x['ipa']), e_(x['nome']), e_(x.get('prov')), ('%s km' % str(x.get('km')).replace('.', ',')), ' <small>(stima)</small>' if x.get('stimato') else '', x.get('minuti', '—'), ('%s km' % str(x.get('kmAria')).replace('.', ',')),
            'b-ver' if pu >= 30 else ('b-ara' if pu >= 10 else 'b-gri'), e_(pu), e_(f"{x.get('abitanti') or 0:,}".replace(',', '.')), _eur(l25) if l25 else '—', _eur(stim) if stim is not None else '—', nm, bd,
            e_(x.get('canaleNome') or '—'), ' · Consip' if x.get('consip') else '', e_(x.get('anac') or '—'), {'su': '↗', 'giu': '↘', 'uguale': '→'}.get(x.get('trend'), '—') + (' commiss.' if x.get('commissariato') else ''), e_(u))
    migliori = sorted(L, key=lambda x: -(x.get('punteggio') or 0))[:3]
    f_nota = '<p><small>Clic sul nome di un Comune o sul suo pallino: si apre la sua scheda, creata al momento. Km e tempo su strada da Google Routes senza traffico. Spesa luce da SIOPE+ (codice 1.03.02.05.004): <b>2026 stimata</b> = media dei mesi disponibili × 12; <b>Δ</b> = variazione della stima 2026 sul 2025 (rosso oltre +10%, arancio tra 0 e +10%, verde se cala).</small></p>'
    f6 = '<h2 class="pb">🚗 Foglio 6 · I 20 Comuni più vicini in linea d&rsquo;aria, in ordine di tempo su strada%s</h2>' % R_V
    f6 += '<table style="font-size:8.5px"><tr><th>#</th><th>Comune</th><th>Strada / tempo ▲</th><th>Aria</th><th>Punt.</th><th>Abitanti</th><th>Spesa luce 2025</th><th>Spesa luce 2026 (stima 12 mesi)</th><th>Δ 2026/2025</th><th>Come compra</th><th>ANAC</th><th>Trend</th><th></th></tr>%s</table>' % righe
    f6 += '<p><b>Da abbinare nello stesso giro</b> (punteggio più alto): %s. <small>Per un giro ottimizzato: Telegram «/giro %s, %s».</small></p>' % (
        ' · '.join('%s (%s km su strada, %s punti)' % (e_(x['nome']), str(x.get('km')).replace('.', ','), x.get('punteggio')) for x in migliori), e_(c['nome']), e_(migliori[0]['nome']) if migliori else '')
    return f5 + f6 + f_nota


def vicini_web(ipa):
    """v2.27.0: la stessa sezione del PDF del bot (mappa, distanze e 20 Comuni vicini) dentro la scheda a video /scheda/<ipa> del 9903.
    Riusa fogli_5_6: nessun calcolo nuovo. I link alle schede diventano relativi (si aprono dallo stesso server da cui si guarda)."""
    c = comune(ipa)
    if not c: return '<p class="vuoto">Comune non trovato.</p>'
    NOTE = []
    def rif(testo, url=''):
        k = (testo, url)
        if k not in NOTE: NOTE.append(k)
        return '<sup>[%d]</sup>' % (NOTE.index(k) + 1)
    h = fogli_5_6(c, rif).replace(P.base(9903) + '/scheda/', '/scheda/')
    h = re.sub(r'<h2 class="pb">(.*?)</h2>', r'<h3>\1</h3>', h).replace('<h2>', '<h3>').replace('</h2>', '</h3>')
    h = h.replace('Foglio 5 · ', '').replace('Foglio 6 · ', '').replace(' (foglio 6)', '').replace(' (serve Tailscale acceso: si apre dal server VinS)', '')
    h = h.replace('<table style="font-size:8.5px">', '<div style="overflow-x:auto"><table class="vic">', 1).replace('</table>', '</table></div>', 1)
    if NOTE: h += '<p class="nota">Fonti: ' + ' · '.join('[%d] %s' % (i, ('<a href="%s">%s</a>' % (e_(u), e_(t))) if u else e_(t)) for i, (t, u) in enumerate(NOTE, 1)) + '</p>'
    return h


def altri_dati(c, rif):
    m = dati_mappa(c['ipa'])
    if not m: return ''
    fin = (m.get('fin') or {}); q = (m.get('qualif') or {})
    nov = []
    try:
        import aggiorna_comuni as AC; nov = AC.novita(c['ipa'])
    except Exception: pass
    pun = ''
    try:
        import pun_simulazione as PS; r = PS.simula(c['ipa']) if hasattr(PS, 'simula') else None
        if r and r.get('min') is not None: pun = '€ %s–%s (a consumi invariati, solo se contratto indicizzato)' % (f"{r['min']:,.0f}".replace(',', '.'), f"{r['max']:,.0f}".replace(',', '.'))
    except Exception: pass
    righe = [('Punteggio commerciale', '<span class="bd %s">%s punti</span> %s' % ('b-ver' if (m.get('punteggio') or 0) >= 30 else 'b-ara', e_(m.get('punteggio')), e_('; '.join((m.get('perche') or [])[:3])))),
             ('Spesa luce per abitante', '%s €/ab (2024)' % e_(str(m.get('euroAb') or '—').replace('.', ','))),
             ('Stato finanziario', '<span class="bd %s">%s</span>%s%s' % ('b-ros' if fin.get('stato') in ('dissesto', 'riequilibrio') else 'b-ver', e_(fin.get('stato') or 'normale'), (' dal ' + e_(fin.get('anno'))) if fin.get('anno') else '', ' · <span class="bd b-ros">commissariato</span>' if m.get('commissariato') else '')),
             ('Qualificazione ANAC', e_(q.get('testo') or '—')),
             ('Come compra', '%s · affidamenti diretti %s (max %s) · convenzioni %s · gare %s' % (e_(m.get('canaleNome') or '—'), e_(m.get('nAffDiretti') or 0), _eur(m.get('maxAffDiretto')), e_(m.get('nConvenzioni') or 0), e_(m.get('nGare') or 0)))]
    if pun: righe.append(('Simulazione PUN 2026 vs 2025', pun))
    righe.append(('Novità dall’ultimo mese', e_(', '.join(nov)) if nov else 'nessuna (prima istantanea o nessun cambiamento)'))
    return '<h2>📌 Altri dati</h2><table class="sint">%s</table>' % ''.join('<tr><th>%s</th><td>%s</td></tr>' % (a, b) for a, b in righe)


# ---------------- v1.36.0 — legenda, note e rettifiche (evidenza gialla, fonte barrata), riquadro compilabile nel PDF ----------------
LEGENDA = ('<div class="leg"><b>Come leggere la scheda</b> · <span class="bd b-ros">rosso</span> segnale forte/criticità · <span class="bd b-ara">arancio</span> da verificare · <span class="bd b-ver">verde</span> a posto · '
           '<span class="bd b-gri">grigio</span> dato mancante · <sup>[n]</sup> riferimento numerato in calce · <mark>giallo</mark> = informazione aggiunta <b>a mano</b> (✏️) con la fonte originale <s>barrata</s> · '
           '🟢 riga verde = affidamento a società in house/partecipata · ⭐ = fornitore più recente / ufficio utile · ☎ ✉ numeri e mail cliccabili · <b>SÌ/NO/FORSE</b> sono indizi da dati pubblici, da confermare.</div>')


def _applica_rettifiche(h, ipa):
    import rettifiche as RT
    voci = [v for v in RT.carica(ipa)['voci'] if v.get('stato') == 'attiva']; applicate, ricontrollare, note = [], [], []
    for v in voci:
        if v['tipo'] == 'rettifica' and v.get('vecchio'):
            old = e_(v['vecchio'])
            if old and old in h:
                h = h.replace(old, '<s class="barr">%s</s> <mark>%s ✏️</mark>' % (old, e_(v['nuovo'])), 1); applicate.append(v)
            else: ricontrollare.append(v)
        else: note.append(v)
    righe = ''.join('<li><mark>%s</mark> <small>— a mano, %s, fonte: %s</small></li>' % (e_(v['testo'] or v['nuovo']), e_(v['data']), e_(v['fonte'])) for v in note)
    righe += ''.join('<li><s class="barr">%s</s> → <mark>%s</mark> <small>— rettifica del %s, fonte: %s</small></li>' % (e_(v['vecchio']), e_(v['nuovo']), e_(v['data']), e_(v['fonte'])) for v in applicate)
    righe += ''.join('<li>⚠️ <b>da ricontrollare</b>: la fonte non riporta più «%s» (rettifica del %s: «%s»). Verificare se il dato automatico è cambiato.</li>' % (e_(v['vecchio']), e_(v['data']), e_(v['nuovo'])) for v in ricontrollare)
    box = '<h2>🗒 Note e rettifiche a mano</h2>%s<p><small>Le informazioni aggiunte a mano compaiono in giallo; il dato della fonte automatica resta visibile ma barrato. Una rettifica vale finché la fonte non cambia.</small></p>' % (('<ul>' + righe + '</ul>') if righe else '<p>Nessuna nota o rettifica registrata. Compila l’ultima pagina del PDF o manda un vocale su Telegram («rettifica …»).</p>')
    return h, box


# ---------------- v2.22.0 (14/12/2026) — sezioni della scheda web nel PDF del bot: scadenze di contratti e convenzioni, aggregatore e prezzo da battere,
# € per abitante e benchmark, rischi dall'albo, referente (RUP). Ogni dato assente è scritto «dato mancante» (decisione di Vincenzo 14/12).
MANCA_H = '<span class="bd b-gri">dato mancante</span>'


def _qd(v):
    """data ISO → gg/mm/aaaa; vuoto o «dato mancante» → etichetta grigia"""
    v = str(v or '')
    if not v or v.startswith('dato mancante'): return MANCA_H
    return '/'.join(reversed(v[:10].split('-'))) if re.match(r'\d{4}-\d\d-\d\d', v) else e_(v)


def _qv(v, f=None):
    if v in (None, '') or str(v).startswith('dato mancante'): return MANCA_H
    return f(v) if f else e_(v)


def _num_it(v, dec=2):
    return f'{float(v):,.{dec}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def _q_contratto(k, nome):
    if not k or k.get('stato') in (None, 'dato mancante'):
        return '<tr><th>%s</th><td colspan=3>%s <small>nessun contratto trovato in ANAC né sull’albo</small>%s</td></tr>' % (nome, MANCA_H, ' · <span class="bd b-ros">salvaguardia</span>' if (k or {}).get('salvaguardia') else '')
    g = k.get('giorni'); st = k.get('stato') or ''
    col = 'b-ros' if st == 'scaduto' else ('b-ara' if g is not None and g <= 180 else ('b-ver' if st in ('in corso', 'in partenza') else 'b-gri'))
    sc = '<span class="bd %s">%s%s</span>' % (col, e_(st), (' · %d giorni' % g) if g is not None and g >= 0 else (' da %d giorni' % -g if g is not None else ''))
    cv = k.get('convenzione') or {}
    conv = ('%s%s<br><small>dal %s al %s · %s</small>' % (e_(cv.get('centrale') or ''), (' · ' + e_(cv.get('gara')[:90])) if cv.get('gara') and not str(cv.get('gara')).startswith('dato mancante') else '',
                                                        _qd(cv.get('inizio')), _qd(cv.get('fine')), e_(cv.get('aff') or ''))) if cv else ('non convenzionato (contratto proprio)' if not k.get('convenzionato') else MANCA_H)
    righe = ('<tr><th rowspan=%d>%s</th><td><b>%s</b> · fornitore %s<br><small>CIG %s%s</small></td><td>dal <b>%s</b>%s<br>al <b>%s</b> %s</td><td><small>affidabilità %s · %s</small></td></tr>'
             % (3 if k.get('precedente') else 2, nome, e_(k.get('tipo') or ''), _qv(k.get('fornitore')), _qv(k.get('cig')), (' · ' + e_(k.get('procedura'))) if k.get('procedura') else '',
                _qd(k.get('inizio')), ' (stimata)' if k.get('inizioStimato') else '', _qd(k.get('fine')), sc, e_(k.get('livello') or ''), e_(k.get('comeFine') or '')))
    righe += '<tr><td colspan=3><small>Convenzione:</small> %s%s</td></tr>' % (conv, ' · <span class="bd b-ros">anche salvaguardia</span>' if k.get('salvaguardia') else '')
    pr = k.get('precedente')
    if pr: righe += '<tr><td colspan=3><small>📜 <b>Dall’albo</b>: %s. Contratto precedente in ANAC: %s · %s · dal %s al %s (CIG %s)</small></td></tr>' % (
        e_((k.get('albo') or {}).get('aff') or 'atto d’albo'), e_(pr.get('tipo') or ''), _qv(pr.get('fornitore')), _qd(pr.get('inizio')), _qd(pr.get('fine')), _qv(pr.get('cig')))
    return righe


def quadro_html(c):
    try:
        import quadro_comuni as QC; q = QC.per_comune(c['ipa'])
    except Exception as ex_: return '<h2>📅 Contratti, scadenze e confronti</h2><p>Sezione non disponibile: %s</p>' % e_(repr(ex_)[:160])
    if not q: return '<h2>📅 Contratti, scadenze e confronti</h2><p>%s: il quadro dei Comuni non contiene ancora questo ente (si ricalcola ogni notte).</p>' % MANCA_H
    sp, a, b, al = q.get('spesa') or {}, q.get('aggregatore') or {}, q.get('benchmark') or {}, q.get('albo') or {}
    AGG = {'aderisce': ('b-blu', 'aderisce'), 'potrebbe': ('b-ara', 'potrebbe aderire'), 'nessuno': ('b-gri', 'nessun aggregatore (solo Consip o gare proprie)')}
    cl, tx = AGG.get(a.get('stato'), ('b-gri', 'dato mancante'))
    pot = a.get('potenziale') or {}; lt = a.get('consipLotto') or {}
    prezzo = []
    if pot.get('spread'): prezzo.append('%s: <b>%s</b>%s' % (e_(pot.get('nome')), e_(pot['spread']), (' (dal %s al %s)' % (_qd(pot.get('inizio')), _qd(pot.get('fine')))) if pot.get('inizio') else ''))
    elif pot.get('offerta'): prezzo.append('%s: %s' % (e_(pot.get('nome')), e_(pot['offerta'][:160])))
    if lt: prezzo.append('Consip %s, lotto %s (%s): <b>%s</b>' % (e_(lt.get('convenzione')), e_(lt.get('lotto')), e_(lt.get('area')), e_(lt.get('fornitore'))))
    ab = q.get('abitanti')
    bm = (('mediana della fascia %s in %s: <b>%s €/ab</b> (%d Comuni) · scarto <span class="bd %s">%+.0f%%</span> · più alto del %s%% dei Comuni simili'
           % (e_(b.get('fascia')), e_(q.get('regione')), _num_it(b['medianaRegione']), b.get('nRegione') or 0, 'b-ros' if (b.get('scarto') or 0) > 20 else ('b-ara' if (b.get('scarto') or 0) > 0 else 'b-ver'),
              b.get('scarto') or 0, b.get('posizione'))) if b.get('medianaRegione') and b.get('scarto') is not None else MANCA_H)
    ris = al.get('rischi') or []
    rischi = ('<br>'.join('<span class="bd b-ros">%s</span> %d atti, ultimo %s: %s' % (e_(r['tipo']), r['n'], _qd(r.get('ultimo')), e_((r.get('oggetto') or '')[:120])) for r in ris)
              if ris else ('nessun atto di salvaguardia, contenzioso o debiti fuori bilancio tra %s atti letti' % e_(al.get('nAtti') or 0) if al else MANCA_H + ' <small>albo non ancora letto</small>'))
    rup = al.get('rup')
    rup_h = ('<b>%s</b> · %s · %d atti energia, ultimo %s<br><small>%s</small>' % (e_(rup['nome']), e_(rup.get('ufficio') or ''), rup.get('nAtti') or 0, _qd(rup.get('ultimo')), e_(rup.get('aff') or ''))) if rup else MANCA_H + ' <small>nessun atto energia firmato negli ultimi 2 anni</small>'
    return ('<h2>📅 Contratti, scadenze e confronti</h2><table class="sint">'
            + _q_contratto(q.get('elettrica'), '⚡ Luce') + _q_contratto(q.get('gas'), '🔥 Gas')
            + '<tr><th>Soggetto aggregatore</th><td colspan=3><span class="bd %s">%s</span>%s<br><small>%s</small></td></tr>' % (cl, e_(tx), (' · <b>' + e_(a.get('ente')) + '</b>') if a.get('ente') else '', e_(a.get('aff') or ''))
            + '<tr><th>Prezzo da battere</th><td colspan=3>%s<br><small>Riferimento di confronto, non una promessa di risparmio.</small></td></tr>' % ('<br>'.join(prezzo) or MANCA_H)
            + '<tr><th>Abitanti</th><td>%s<br><small>%s · fascia %s</small></td><th>Spesa luce %s</th><td>%s · <b>%s €/ab</b> · %s della spesa corrente</td></tr>' % (
                _qv(ab, lambda v: _num_it(v, 0)), e_(q.get('fonteAbitanti') or ''), _qv(q.get('fascia')), e_(sp.get('anno') or ''), _qv(sp.get('energia'), _eur),
                _qv(sp.get('euroAb'), _num_it), _qv(sp.get('pctCorrente'), lambda v: _num_it(v) + '%'))
            + '<tr><th>Confronto €/abitante</th><td colspan=3>%s</td></tr>' % bm
            + '<tr><th>Rischi dall’albo</th><td colspan=3>%s</td></tr>' % rischi
            + '<tr><th>Referente (RUP)</th><td colspan=3>%s</td></tr>' % rup_h
            + '</table><p><small>Fonti: CIG ANAC, CIG madre delle convenzioni, atti d’albo, SIOPE, ISTAT. Affidabilità: A letta sull’atto · B durata + inizio stimato · C stima · D senza durata. «dato mancante» = nessuna fonte lo riporta.</small></p>')


def quadro_tg(c):
    """righe brevi per la sintesi Telegram"""
    try:
        import quadro_comuni as QC; q = QC.per_comune(c['ipa'])
    except Exception: q = None
    if not q: return []
    def d(v): v = str(v or ''); return '/'.join(reversed(v[:10].split('-'))) if re.match(r'\d{4}-\d\d-\d\d', v) else 'dato mancante'
    T = ['', '📅 <b>CONTRATTI E SCADENZE</b>']
    for cat, nome in (('elettrica', 'Luce'), ('gas', 'Gas')):
        k = q.get(cat) or {}
        if k.get('stato') in (None, 'dato mancante'): T.append('%s: dato mancante' % nome); continue
        T.append('%s: <b>%s</b> · %s · dal %s al <b>%s</b> (%s)%s' % (nome, e_(k.get('tipo')), e_(k.get('fornitore') or 'dato mancante'), d(k.get('inizio')), d(k.get('fine')), e_(k.get('stato')),
                                                                ' · 📜 dall’albo' if k.get('precedente') else ''))
    a = q.get('aggregatore') or {}; sp = q.get('spesa') or {}; b = q.get('benchmark') or {}; rup = (q.get('albo') or {}).get('rup')
    T.append('Aggregatore: %s%s' % ({'aderisce': 'aderisce', 'potrebbe': 'potrebbe aderire', 'nessuno': 'nessuno (solo Consip)'}.get(a.get('stato'), 'dato mancante'), (' · ' + e_(a.get('ente'))) if a.get('ente') else ''))
    T.append('Spesa luce: %s €/ab%s' % (_num_it(sp['euroAb']) if sp.get('euroAb') else 'dato mancante', (' (%+.0f%% sulla mediana dei Comuni simili)' % b['scarto']) if b.get('scarto') is not None else ''))
    T.append('Referente (RUP): %s' % (e_(rup['nome']) if rup else 'dato mancante'))
    return T


def _itp(c):
    """v2.28.0 — indicatore di tempestività dei pagamenti (tempestivita.py: PCC-MEF, riserva sito del Comune)"""
    try:
        import tempestivita as TEMP; return TEMP, TEMP.indicatore(c['ipa'])
    except Exception as ex_: return None, {'stato': 'nd', 'motivo': 'errore nella lettura (%s)' % type(ex_).__name__}


def _itp_html(c):
    TEMP, I = _itp(c)
    if I['stato'] in ('pcc', 'sito'):
        return '⏱ Indicatore di tempestività dei pagamenti: <b>%s</b> · %s%s · fonte %s' % (e_(I['testo']), e_(I['periodo']),
                (' · dati al ' + e_(TEMP._data(I['aggiornato']))) if I.get('aggiornato') else '', ('<a href="%s">%s</a>' % (e_(I['url']), e_(I['fonte']))) if I.get('url') else e_(I['fonte']))
    if I['stato'] == 'pubblicato': return '⏱ Indicatore di tempestività dei pagamenti: <a href="%s">pubblicato sul sito del Comune</a> (valore da leggere)' % e_(I['url'])
    return '⏱ Indicatore di tempestività dei pagamenti: <b>non disponibile</b> <small>(%s)</small>' % e_(I.get('motivo') or '')


def _itp_tg(c):
    TEMP, I = _itp(c)
    if I['stato'] in ('pcc', 'sito'):
        return '⏱ Tempestività pagamenti: <b>%s</b>\n   %s%s · fonte %s' % (e_(I['testo']), e_(I['periodo']), (' · dati al ' + e_(TEMP._data(I['aggiornato']))) if I.get('aggiornato') else '',
                                                                       ('<a href="%s">%s</a>' % (e_(I['url']), e_(I['fonte']))) if I.get('url') else e_(I['fonte']))
    if I['stato'] == 'pubblicato': return '⏱ Tempestività pagamenti: <a href="%s">pubblicata sul sito del Comune</a> (valore da leggere)' % e_(I['url'])
    return '⏱ Tempestività pagamenti: <b>non disponibile</b> (%s)' % e_(I.get('motivo') or '')


def html_scheda(c):
    h = _html_base(c)
    h, box = _applica_rettifiche(h, c['ipa'])
    h = h.replace('<h2>🧭 Situazione in sintesi</h2>', LEGENDA + '<h2>🧭 Situazione in sintesi</h2>', 1)
    h = h.replace('<h2>📝 Studio pre-incontro</h2>', quadro_html(c) + '<h2>📝 Studio pre-incontro</h2>', 1)
    try: cbox = cta_html(c)
    except Exception as ex_: cbox = ''
    try:   # v2.2.0: sezioni Appuntamento, Radar gare e scadenze, Libreria atti
        import importlib, scheda_radar_libreria as SRL; importlib.reload(SRL); rbox = SRL.html(c)
    except Exception as ex_: rbox = '<h2>📡 Radar e 📚 Libreria</h2><p>Sezione non disponibile: %s</p>' % e_(repr(ex_)[:200])
    h = h.replace('<h2>📚 Riferimenti</h2>', rbox + cbox + box + '<h2>📚 Riferimenti</h2>', 1)
    h = h.replace('</style>', '.leg{font-size:8.5px;border:1px solid #ccd;border-radius:6px;padding:4px 7px;margin:6px 0;background:#fafbff} mark{background:#fff200;color:#111;padding:0 2px} s.barr{color:#777}</style>', 1)
    return h


def aggiungi_note_pdf(path, c):
    """ultima pagina: NOTE E RETTIFICHE + CALL TO ACTION con campi compilabili già precompilati (si modificano a mano)"""
    import fitz
    try: k = cta(c)
    except Exception: k = {'prima': [], 'dopo': [], 'chiedere': [], 'domande': [], 'eccezioni': [], 'mail': ''}
    d = fitz.open(path); pg = d.new_page(width=595, height=842)
    pg.insert_text((30, 36), 'Note, rettifiche e call to action · %s' % c['nome'], fontsize=14, fontname='hebo', color=(0.04, 0.12, 0.84))
    pg.insert_text((30, 50), 'Le voci inserite in VinS compaiono nella scheda successiva in giallo, con la fonte originale barrata. Anche a voce su Telegram: «rettifica %s: …».' % c['nome'], fontsize=7.5, fontname='helv')
    def campo(nome, rect, testo='', mult=True, fs=7):
        wd = fitz.Widget(); wd.field_name = nome; wd.field_type = fitz.PDF_WIDGET_TYPE_TEXT; wd.rect = fitz.Rect(*rect); wd.text_fontsize = fs
        if mult: wd.field_flags = fitz.PDF_TX_FIELD_IS_MULTILINE
        wd.border_color = (0.7, 0.7, 0.8); wd.border_width = 0.6; wd.fill_color = (1, 1, 0.92); wd.field_value = testo; pg.add_widget(wd)
    col = [(30, 140, 'Dato'), (174, 165, 'Cosa dice la scheda'), (343, 165, 'Rettifica / nota'), (512, 53, 'Fonte')]; y = 66
    for x, w, t in col: pg.insert_text((x, y), t, fontsize=7.5, fontname='hebo')
    for r in range(5):
        yy = y + 4 + r * 24
        for kk, (x, w, t) in enumerate(col): campo('nota_%d_%d' % (r + 1, kk + 1), (x, yy, x + w - 4, yy + 21), '', True, 7.5)
    pg.insert_text((30, 205), 'Appunti dell’incontro', fontsize=8.5, fontname='hebo'); campo('appunti', (30, 210, 565, 262), '', True, 8)
    L = lambda xs: '\n'.join('• ' + x for x in xs)
    sez = [('cta_prima', 'Call to action · da fare PRIMA del prossimo appuntamento', L(k['prima']), 272, 340), ('cta_chiedere', 'Cosa chiedere al referente', L(k['chiedere']), 348, 388),
           ('cta_domande', 'Domande da fare', L(k['domande']), 396, 448), ('cta_eccezioni', 'Eccezioni da rispondere (anche per mail)', '\n'.join('• %s → %s' % (a, b) for a, b in k['eccezioni']), 456, 548),
           ('cta_dopo', 'Da fare DOPO', L(k['dopo']), 556, 604), ('cta_mail', 'Bozza di mail di riepilogo (da inviare solo dopo l’ok)', k['mail'], 612, 778)]
    for nome, tit, txt, y0, y1 in sez:
        pg.insert_text((30, y0 - 2), tit, fontsize=8.5, fontname='hebo'); campo(nome, (30, y0 + 2, 565, y1), txt, True, 7)
    for i, t in enumerate(['da verificare', 'da correggere negli archivi']):
        wd = fitz.Widget(); wd.field_name = 'spunta_%d' % (i + 1); wd.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX; wd.rect = fitz.Rect(30 + i * 170, 790, 42 + i * 170, 802); wd.border_color = (0.3, 0.3, 0.5); wd.border_width = 1; wd.fill_color = (1, 1, 1); pg.add_widget(wd)
        pg.insert_text((46 + i * 170, 800), t, fontsize=8, fontname='helv')
    pg.insert_text((30, 826), 'Scheda realizzata da Arch. Vincenzo Vignola · Realized · uso interno', fontsize=7.5, fontname='helv')
    d.save(path + '.tmp', garbage=3, deflate=True); d.close(); os.replace(path + '.tmp', path)


# ---------------- v1.37.0 — CALL TO ACTION per il prossimo appuntamento: cose da fare, domande, eccezioni da rispondere via mail, bozza di mail ----------------
def cta(c):
    import scheda_analisi as AN
    E = (_j(os.path.join(D, 'energia-comuni.json'), {}) or {}).get('comuni', {}).get(c['ipa'], {}) or {}
    VA = (_j(os.path.join(D, 'verifica-acquisto.json'), {}) or {}).get(c['ipa'], {}) or {}
    OP = ((_j(os.path.join(D, 'opere-comuni.json'), {}) or {}).get('comuni') or {}).get(str(c.get('cf', '')).zfill(11), []) or []
    A, meta, _ = atti(c); S = siope(c.get('cf', '')); contr = E.get('contratti') or []
    STA = AN.stato(VA, contr); REG = AN.regolarita(S); SOP = AN.sopra_parametri(S, AN.regione_di(c), STA['salvaguardia'])
    RIFA = AN.rifasamento([o for o in OP if str(o.get('anno') or '') >= '2025'], A)
    l25, stim, dl, nm = luce_2026(c.get('cf', ''))
    GAN = AN.ganci(STA, REG, SOP, RIFA, meta, dl, STA.get('fine'))
    REF = referenti_da_atti(A); resp = next((r for r in REF if r.get('pagamenti')), REF[0] if REF else None)
    chi = (resp['responsabile'] + ' (' + resp['ufficio'] + ')') if resp and resp.get('responsabile') else 'il responsabile tecnico / la Ragioneria'
    pod_noti = bool(meta['pod'] or meta['pdr'])
    prima = ['Confermare data, ora e partecipanti dell’incontro con ' + chi, 'Stampare la scheda (4 pagine) e portare la brochure Realized PA e la scheda «da lasciare» senza prezzi', 'Portare il modulo di richiesta documenti del Bill Audit',
             'Ripassare i 3 ganci e le domande qui sotto']
    if STA['salvaguardia'].startswith(('SÌ', 'FORSE')): prima.append('Verificare sul momento il regime di acquisto (Consip / contratto / salvaguardia) e annotare la data di inizio')
    if REG['indizioSalvaguardia']: prima.append('Chiedere come vengono pagate le fatture di energia (tempi, ritardi, conguagli)')
    if RIFA['segnali']: prima.append('Chiedere l’elenco dei lavori recenti (LED, pompe, fotovoltaico) e una bolletta con le voci di energia reattiva')
    dopo = ['Entro 24 ore: mail di riepilogo (bozza qui sotto) con l’elenco dei documenti richiesti', 'Registrare un vocale su Telegram con esito, persone, documenti promessi e prossima data', 'Aggiornare la fase nei «Comuni del mese»']
    chiedere = ['Una bolletta di luce e una di gas recenti', 'Elenco dei POD e dei PDR con indirizzo e uso' if not pod_noti else 'Conferma dell’elenco POD/PDR trovato negli atti', 'Contratto o determina di adesione/affidamento in corso']
    domande = [g[2] for g in GAN[:4]]
    ecc = []
    if STA['consip'].startswith('SÌ'): ecc.append((AN.OBIEZIONI['consip'][0], AN.OBIEZIONI['consip'][1]))
    if STA['salvaguardia'].startswith('NO'): ecc.append(('«Non siamo in salvaguardia»', 'Perfetto, è il dato che cerchiamo di confermare: ci basta una bolletta per verificare il regime e il prezzo applicato.'))
    ecc += [AN.OBIEZIONI['budget'], AN.OBIEZIONI['gia'], AN.OBIEZIONI['tempo']]
    if RIFA['segnali']: ecc.append(('«Dopo i lavori è tutto a posto»', 'Spesso l’energia reattiva emerge solo in bolletta dopo gli interventi: controlliamo le righe di penale con voi, senza costi.'))
    mail = ('Oggetto: Seguito dell’incontro – gestione delle utenze energetiche del Comune di %s\n\nGentile %s,\ngrazie per il tempo dedicato all’incontro. Come concordato Le riepilogo i punti emersi e quanto ci serve per procedere:\n'
            '- documenti: %s;\n- punti da chiarire: %s.\n\nRimango a disposizione per ogni dubbio.\nCordiali saluti\nVincenzo Vignola\nRealized' % (
                c['nome'], (resp['responsabile'] if resp and resp.get('responsabile') else '[nome referente]'), '; '.join(chiedere), '; '.join(d.rstrip('?') for d in domande[:2])))
    return {'prima': prima, 'dopo': dopo, 'chiedere': chiedere, 'domande': domande, 'eccezioni': ecc, 'mail': mail, 'chi': chi}


def cta_html(c):
    k = cta(c)
    li = lambda L: ''.join('<li>%s</li>' % e_(x) for x in L)
    return ('<h2>📣 Call to action · prossimo appuntamento</h2><div class="box"><b>Prima</b><ul>%s</ul><b>Cosa chiedere al referente</b><ul>%s</ul><b>Domande da fare</b><ul>%s</ul>'
            '<b>Eccezioni da rispondere (anche per mail) </b><ul>%s</ul><b>Dopo</b><ul>%s</ul><b>Bozza di mail di riepilogo</b> <small>(da inviare solo dopo l’ok)</small><br><small>%s</small></div>') % (
        li(k['prima']), li(k['chiedere']), li(k['domande']), ''.join('<li>%s → %s</li>' % (e_(a), e_(b)) for a, b in k['eccezioni']), li(k['dopo']), e_(k['mail']).replace('\n', '<br>'))


# ---------------- v1.38.0 — pagina dei GANCI per aprire la conversazione, scheda in Markdown, sintesi per Telegram ----------------
ENERG = re.compile(r'energia|elettric|illuminazion|\bgas\b|fornitur|bollett|\bluce\b|\bpod\b|consip|impiant|fotovolta|\bled\b|efficientament', re.I)


def ganci_attacco(c):
    """spunti per attaccare bottone con l'amministrazione, ricavati dalle attività ricostruite da fonti pubbliche: [{prio, titolo, frase, fonte, url}]"""
    E = (_j(os.path.join(D, 'energia-comuni.json'), {}) or {}).get('comuni', {}).get(c['ipa'], {}) or {}
    VA = (_j(os.path.join(D, 'verifica-acquisto.json'), {}) or {}).get(c['ipa'], {}) or {}
    OP = ((_j(os.path.join(D, 'opere-comuni.json'), {}) or {}).get('comuni') or {}).get(str(c.get('cf', '')).zfill(11), []) or []
    A, meta, _ = atti(c); m = dati_mappa(c['ipa']) or {}; G = []
    for a in [x for x in A if ENERG.search(x.get('oggetto') or '')][:3]:
        tp = (a.get('tipo') or 'atto').replace('_', ' ')
        G.append({'prio': 9, 'titolo': 'Atto recente: %s n. %s' % (tp, a.get('numero') or 's.n.'), 'frase': 'Ho visto che il %s è stata pubblicata la %s n. %s: «%s». A che punto siete? Posso aiutarvi nella parte di controllo delle fatture?' % (a.get('data_iso') or a.get('data') or '', tp, a.get('numero') or 's.n.', (a.get('oggetto') or '')[:110]),
                  'fonte': 'Albo pretorio · %s n. %s' % (tp, a.get('numero') or 's.n.'), 'url': a.get('url') or a.get('url_elenco') or ''})
    vis = set(); op = [o for o in OP if str(o.get('anno') or '') >= '2025' and not (o['id'] in vis or vis.add(o['id']))]
    _viste = set(); op_u = []
    for o in sorted(op, key=lambda o: (not o.get('energia'), -(o.get('importo') or 0))):
        k_ = re.sub(r'[^a-z]', '', (o.get('titolo') or '').lower())[:35]
        if k_ not in _viste: _viste.add(k_); op_u.append(o)
    def _tit(t, n=95):
        t = re.sub(r'\s+', ' ', (t or '').replace('*', ' ')).strip().lower().capitalize()
        return t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + '…'
    for o in op_u[:3]:
        G.append({'prio': 8 if o.get('energia') else 6, 'titolo': 'Intervento in corso (CUP %s)' % o['id'], 'frase': 'Vedo che avete in corso «%s» (€ %s, %s). Come procedono i lavori? Ci sono impianti elettrici o nuove utenze coinvolti?' % (_tit(o.get('titolo')), f"{(o.get('importo') or 0):,.0f}".replace(',', '.'), o.get('stato') or 'stato n.d.'),
                  'fonte': 'OpenCUP · CUP %s' % o['id'], 'url': 'https://www.opencup.gov.it/portale/web/opencup/home/progetto/-/cup/%s' % o['id']})
    l25, stim, dl, nm = luce_2026(c.get('cf', ''))
    if dl is not None: G.append({'prio': 8 if abs(dl) > 10 else 5, 'titolo': 'Spesa luce 2026 rispetto al 2025', 'frase': 'Dai dati pubblici la spesa luce 2026 è stimata in € %s (%+.0f%% sul 2025, %d mesi disponibili): ve lo aspettavate? Da quali utenze arriva?' % (f"{stim:,.0f}".replace(',', '.'), dl, nm), 'fonte': 'SIOPE+ · pagamenti luce', 'url': 'https://www.siope.it'})
    sind = next((o for o in (c.get('organi') or []) if o.get('carica') == 'Sindaco'), None)
    if sind and (sind.get('inCarica') or '') >= '2024-01': G.append({'prio': 5, 'titolo': 'Nuova amministrazione', 'frase': 'Il sindaco %s è in carica dal %s: la gestione delle utenze e il contenimento dei costi sono tra le priorità della nuova amministrazione?' % (sind['nome'], sind['inCarica']), 'fonte': 'Ministero dell’Interno · Anagrafe amministratori', 'url': 'https://dait.interno.gov.it/elezioni/anagrafe-amministratori'})
    q = m.get('qualif') or {}
    if q.get('testo'): G.append({'prio': 4, 'titolo': 'Qualificazione ANAC', 'frase': 'Risultate qualificati ANAC (%s): gestite gli acquisti di energia in autonomia o tramite centrali di committenza?' % (q.get('livelloSF') or 'solo lavori'), 'fonte': 'ANAC · qualificazione stazioni appaltanti', 'url': 'https://www.anticorruzione.it'})
    fin = m.get('fin') or {}
    if fin.get('stato') in ('riequilibrio', 'dissesto'): G.append({'prio': 7, 'titolo': 'Situazione finanziaria (%s)' % fin['stato'], 'frase': 'So che il Comune sta seguendo un percorso di %s: tenere sotto controllo i costi dell’energia può dare un respiro al bilancio. Come lo state affrontando? (tono prudente)' % fin['stato'], 'fonte': 'Corte dei conti / MEF', 'url': ''})
    if m.get('commissariato'): G.append({'prio': 6, 'titolo': 'Gestione commissariale', 'frase': 'Con la gestione commissariale le decisioni di spesa passano dal commissario: chi segue oggi le utenze e a chi vanno presentate le proposte?', 'fonte': 'Ministero dell’Interno', 'url': ''})
    if VA.get('fine'): G.append({'prio': 9, 'titolo': 'Scadenza della fornitura', 'frase': 'Da quanto risulta la fornitura/convenzione è in scadenza a %s: avete già pensato a come rinnovarla?' % VA['fine'], 'fonte': 'Verifica acquisto VinS (ANAC)', 'url': ''})
    if meta['segnali'].get('debiti_fuori_bilancio') or meta['segnali'].get('contenzioso'): G.append({'prio': 9, 'titolo': 'Debiti fuori bilancio / contenzioso sull’energia', 'frase': 'Negli atti compaiono debiti fuori bilancio o contenziosi sull’energia: capita spesso con fatture in ritardo o conguagli. Vi interessa un controllo preventivo delle bollette?', 'fonte': 'Albo pretorio', 'url': ''})
    G.append({'prio': 1, 'titolo': 'Apertura generale', 'frase': 'Come gestite oggi le bollette di luce e gas? Chi le controlla prima del pagamento, e quanto tempo richiede agli uffici?', 'fonte': '', 'url': ''})
    G.sort(key=lambda g: -g['prio']); return G


def pagina_ganci(c, rif):
    G = ganci_attacco(c)
    righe = ''.join('<tr><td><b>%d</b></td><td><b>%s</b>%s</td><td>«%s»</td></tr>' % (i, e_(g['titolo']), rif(g['fonte'], g['url']) if g['fonte'] else '', e_(g['frase'])) for i, g in enumerate(G[:10], 1))
    return ('<h2 class="pb">💬 Foglio 7 · Ganci per attaccare bottone con l’amministrazione</h2><p><small>Spunti ricavati dalle attività del Comune ricostruite da fonti pubbliche (albo pretorio, OpenCUP, SIOPE+, ANAC, Indice PA). '
            'Si usano a voce o per mail per aprire la conversazione: tono curioso e rispettoso, mai di critica. Prima di citare un dato, verificarlo sull’atto.</small></p>'
            '<table><tr><th>#</th><th>Spunto <small>(fonte)</small></th><th>Cosa dire</th></tr>%s</table>') % righe


def html_a_md(h):
    """la scheda come struttura Markdown (stessi contenuti dell'HTML/PDF)"""
    from html.parser import HTMLParser
    class P(HTMLParser):
        def __init__(self): super().__init__(); self.o = []; self.skip = 0; self.tab = []; self.riga = None; self.cella = None; self.href = []; self.ol = []
        def handle_starttag(self, t, a):
            a = dict(a)
            if t in ('style', 'script', 'title'): self.skip += 1
            elif t in ('h1', 'h2'): self.o.append('\n\n' + ('# ' if t == 'h1' else '## '))
            elif t == 'table': self.tab = []
            elif t == 'tr': self.riga = []
            elif t in ('td', 'th'): self.cella = []
            elif t == 'li': self.o.append('\n- ')
            elif t in ('p', 'div', 'ul', 'ol'): self.o.append('\n\n' if t != 'ul' else '\n')
            elif t == 'br': self.o.append('  \n' if self.cella is None else ' ')
            elif t == 'a': self.href.append(a.get('href') or ''); self._w('[')
            elif t in ('b', 'strong'): self._w('**')
            elif t == 's': self._w('~~')
            elif t == 'mark': self._w('==')
            elif t == 'img': self._w('')
        def handle_endtag(self, t):
            if t in ('style', 'script', 'title'): self.skip -= 1
            elif t == 'a': h = self.href.pop() if self.href else ''; self._w(']' + ('(%s)' % h if h and not h.startswith('javascript') else ''))
            elif t in ('b', 'strong'): self._w('**')
            elif t == 's': self._w('~~')
            elif t == 'mark': self._w('==')
            elif t in ('td', 'th'): self.riga.append(re.sub(r'\s+', ' ', ''.join(self.cella)).strip().replace('|', '/')); self.cella = None
            elif t == 'tr': self.tab.append(self.riga); self.riga = None
            elif t == 'table':
                if self.tab:
                    n = max(len(r) for r in self.tab); R = [r + [''] * (n - len(r)) for r in self.tab]
                    self.o.append('\n\n| ' + ' | '.join(R[0]) + ' |\n|' + '---|' * n + ''.join('\n| ' + ' | '.join(r) + ' |' for r in R[1:]) + '\n')
                self.tab = []
            elif t in ('p', 'div', 'h1', 'h2'): self.o.append('\n')
        def _w(self, x): (self.cella if self.cella is not None else self.o).append(x)
        def handle_data(self, d):
            if not self.skip: self._w(re.sub(r'\s+', ' ', d))
    p = P(); p.feed(h); t = ''.join(p.o)
    return re.sub(r'\n{3,}', '\n\n', t).strip() + '\n'


def sintesi_tg(q):
    """sintesi per Telegram: prima pagina (semafori) + contatti telefonici + link percorso + qualche gancio. Il PDF completo si invia a parte."""
    c = comune(q)
    if not c: return None
    import scheda_analisi as AN
    E = (_j(os.path.join(D, 'energia-comuni.json'), {}) or {}).get('comuni', {}).get(c['ipa'], {}) or {}
    VA = (_j(os.path.join(D, 'verifica-acquisto.json'), {}) or {}).get(c['ipa'], {}) or {}
    A, meta, _ = atti(c); S = siope(c.get('cf', '')); REF = referenti_da_atti(A); uff = c.get('uffici') or []
    STA = AN.stato(VA, E.get('contratti') or []); REG = AN.regolarita(S); l25, stim, dl, nm = luce_2026(c.get('cf', ''))
    url, dest = maps_url(c)
    T = ['🏛 <b>%s</b> (%s) · %s abitanti' % (e_(c['nome']), e_(c.get('provincia')), e_(c.get('abitanti') or '—')), '<i>Scheda del %s · realizzata da Arch. Vincenzo Vignola · uso interno</i>' % datetime.date.today().strftime('%d/%m/%Y'), _itp_tg(c), '',
         '🧭 <b>IN SINTESI</b>', 'Consip: <b>%s</b> · Salvaguardia: <b>%s</b>' % (e_(STA['consip']), e_(STA['salvaguardia'])),
         'Spesa luce 2026 (stima 12 mesi): <b>%s</b>%s' % (_eur(stim) if stim is not None else 'n.d.', (' (<b>%+.0f%%</b> sul 2025)' % dl) if dl is not None else ''),
         'Pagamenti SIOPE 12 mesi: %s %d/12%s' % (REG['semaforo'], REG['mesiPagati'], (' · ' + e_('; '.join(REG['note']))) if REG['note'] else ''), '', '📞 <b>CHI CHIAMARE</b>']
    for r in REF[:2]: T.append('• <b>%s</b> · %s%s' % (e_(r['responsabile'] or '—'), e_(r['ufficio']), ' · 💶 firma le determine di pagamento' if r.get('pagamenti') else ''))
    for u in [x for x in uff if x.get('ruoli') or re.search(r'tecnic|lavori pubblici|ragioner|finanz', x.get('nome', ''), re.I)][:3]:
        T.append('• <b>%s</b> · %s\n  ☎ %s · ✉ %s' % (e_(u.get('responsabile') or '—'), e_(u.get('nome')), e_(u.get('telResponsabile') or u.get('telefono') or '—'), e_(u.get('mailResponsabile') or u.get('mail') or u.get('pec') or '—')))
    T += ['Centralino: %s · PEC: %s' % (e_(next((u.get('telefono') for u in uff if u.get('telefono')), '—')), e_(c.get('pec') or '—')), '', '🗺 <b>PERCORSO</b>\n%s\n<a href="%s">Apri il percorso dalla tua posizione (Google Maps)</a>' % (e_(dest), e_(url)), '', '💬 <b>GANCI PER APRIRE LA CONVERSAZIONE</b>']
    for i, g in enumerate(ganci_attacco(c)[:3], 1): T.append('%d. <b>%s</b>\n   «%s»' % (i, e_(g['titolo']), e_(g['frase'])))
    T += quadro_tg(c)
    T.append('\n<i>Indizi da dati pubblici, da confermare col Comune. Nel PDF: contatti completi, atti, fornitori, POD/PDR, mappa, 20 Comuni vicini, call to action e note.</i>')
    return '\n'.join(T)


def pdf_recente(q, max_s=3600):
    """se esiste già la scheda di oggi creata da meno di un'ora la riusa (il pulsante «Scheda» risponde subito)"""
    c = comune(q)
    if not c: return None
    try:
        import albo_archivia_icloud as A
        cart = os.path.join(A._cartella_comune(c.get('regione') or A.REGIONE_DI_PROV.get(c.get('provincia'), ''), c.get('nomeProvincia') or c.get('provincia'), c['nome']), '00_Scheda')
        f = os.path.join(cart, '%s_Scheda-modello-%s.pdf' % (time.strftime('%Y-%m-%d'), re.sub(r'[^A-Za-z0-9]+', '-', c['nome']).strip('-')))
        return f if os.path.exists(f) and time.time() - os.path.getmtime(f) < max_s else None
    except Exception: return None


if __name__ == '__main__':
    q = ' '.join(a for a in sys.argv[1:] if not a.startswith('--')) or 'Villaricca'
    if '--html' in sys.argv:
        c = comune(q); print(html_scheda(c)[:3000])
    else:
        print(pdf(q))
