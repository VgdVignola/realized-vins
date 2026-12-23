"""VinS Realized · Sezioni «📚 Libreria atti», «📡 Radar gare e scadenze» e «🤝 Appuntamento» della scheda del Comune (v2.2.0, 09/12/2026).
Usate dal PDF (scheda_modello.html_scheda) e dai messaggi Telegram (scheda_modello.testo_tg). Solo regole Python, nessun dato inventato:
ogni riga riporta la fonte; dove manca un dato lo dice.
Fonti: libreria atti (iCloud Realized/libreria-atti/<Prov>/<Comune>/<anno>.jsonl, 9904) · radar scadenze CIG ANAC (dati/radar-scadenze.json),
atti dei CIG (dati/atti-cig.json), radar gare (dati/radar-gare.json, gare-energia.json, 9905)."""
import os, json, glob, html as H, pickle, datetime, collections, re
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
from percorso_libreria import libreria_base
ICL = libreria_base()   # 10/12/2026: C:\\Realized\\library sul server Windows
e_ = lambda s: H.escape(str(s if s is not None else ''))
OGGI = lambda: datetime.date.today()


def _j(p, d=None):
    try: return json.load(open(p))
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d


def _eur(v):
    try: return '€ ' + f'{float(v):,.0f}'.replace(',', '.')
    except Exception: return '—'


def _it(d):
    try: return datetime.date.fromisoformat(str(d)[:10]).strftime('%d/%m/%Y')
    except Exception: return str(d or '—')


def _indice(nome, chiave='ipa', lista='voci'):
    """radar-scadenze.json pesa ~80 MB: indice per IPA in cache, rifatto solo se il file cambia."""
    f = os.path.join(D, nome); cache = os.path.join(D, f'.indice-{nome}.pkl')
    try: mt = os.path.getmtime(f)
    except Exception: return {}
    try:
        x = pickle.load(open(cache, 'rb'))
        if x['mt'] == mt: return x['idx']
    except Exception: pass
    idx = collections.defaultdict(list)
    for v in (_j(f, {}) or {}).get(lista, []):
        if v.get(chiave): idx[v[chiave]].append(v)
    idx = dict(idx)
    try: pickle.dump({'mt': mt, 'idx': idx}, open(cache, 'wb'))
    except Exception: pass
    return idx


# ───────────────────────── libreria ─────────────────────────
def libreria(c):
    R = []
    for base in (ICL, os.path.join(D, 'libreria-atti')):
        for f in glob.glob(os.path.join(base, c.get('provincia') or '*', c['nome'], '*.jsonl')):
            for r in open(f, errors='replace'):
                try: R.append(json.loads(r))
                except Exception: pass
        if R: break
    vis = set(); R = [r for r in R if not ((r.get('numero'), r.get('data_iso'), r.get('oggetto')) in vis or vis.add((r.get('numero'), r.get('data_iso'), r.get('oggetto'))))]
    atti = [r for r in R if r.get('fonte') != 'siope_energia_sqlite']
    atti.sort(key=lambda r: r.get('data_iso') or '', reverse=True)
    cnt = lambda k: collections.Counter(x for r in atti for x in (r.get(k) or []))
    return {'tot': len(atti), 'pdf': sum(1 for r in atti if r.get('file_pdf')), 'anni': dict(sorted(collections.Counter(r.get('anno') for r in atti).items(), reverse=True)),
            'tipi': collections.Counter((r.get('tipo') or 'altro').replace('_', ' ') for r in atti).most_common(6),
            'fornitori': cnt('fornitori').most_common(8), 'cig': sorted(cnt('cig')), 'pod': len(cnt('pod')), 'pdr': len(cnt('pdr')),
            'responsabili': collections.Counter((r.get('responsabile') or '').strip() for r in atti if r.get('responsabile')).most_common(4),
            'ultimi': atti[:12], 'ultimo': (atti[0].get('data_iso') if atti else None), 'siope': len(R) - len(atti)}


# ───────────────────────── radar ─────────────────────────
def radar(c):
    S = _indice('radar-scadenze.json').get(c['ipa'], []); AC = _j(os.path.join(D, 'atti-cig.json'), {}) or {}
    for v in S:   # i giorni alla scadenza si ricalcolano su oggi (nel radar sono del giorno in cui è stato costruito)
        try: v['giorniAllaScadenza'] = (datetime.date.fromisoformat(v['dataScadenza'][:10]) - OGGI()).days
        except Exception: v['giorniAllaScadenza'] = None
        a = AC.get(v.get('cig')) or {}
        v['_link'] = next(iter((a.get('link') or {}).values()), None) or v.get('linkAnac')
        v['_attoTipo'] = next(iter(a.get('link') or {}), None) if a.get('link') else ('ANAC' if v.get('linkAnac') else None)
    contr = sorted(S, key=lambda v: (v.get('dataScadenza') or '9999'))
    futuri = [v for v in contr if v.get('giorniAllaScadenza') is not None and v['giorniAllaScadenza'] >= 0]
    G = [g for g in (_j(os.path.join(D, 'radar-gare.json'), {}) or {}).get('voci', []) if g.get('ipa') == c['ipa']]
    nome = c['nome'].upper()
    GE = [g for g in (_j(os.path.join(D, 'gare-energia.json'), {}) or {}).get('gare', {}).values() if isinstance(g, dict) and
          (g.get('ipa') == c['ipa'] or re.search(r'\bCOMUNE DI ' + re.escape(nome) + r'\b', (g.get('ente') or '').upper() + ' ' + (g.get('titolo') or '').upper()))] \
        if isinstance((_j(os.path.join(D, 'gare-energia.json'), {}) or {}).get('gare'), dict) else []
    G = sorted(G + [{'tipo': 'Gara (' + (g.get('fonte') or '') + ')', 'titolo': g.get('titolo'), 'link': g.get('link'), 'pubblicato': g.get('pubblicato'), 'scadenza': g.get('scadenza_offerte'), 'stato': '', 'origine': g.get('fonte')} for g in GE],
               key=lambda g: g.get('pubblicato') or '', reverse=True)
    return {'contratti': contr, 'futuri': futuri, 'prossima': futuri[0] if futuri else None, 'gare': G,
            'scaduti': [v for v in contr if v.get('giorniAllaScadenza') is not None and v['giorniAllaScadenza'] < 0]}


# ───────────────────────── appuntamento ─────────────────────────
def appuntamento(c, L, R):
    """Cosa è successo e cosa serve sapere per essere incisivi all'incontro: punti costruiti solo dai dati sopra."""
    P, F = [], []   # punti chiave, fatti in ordine di tempo
    p = R['prossima']
    if p:
        g = p.get('giorniAllaScadenza'); quando = 'OGGI' if g == 0 else (f'tra {g} giorni' if g < 60 else f'tra {round(g / 30.4)} mesi')
        P.append(f'⏰ Prossimo contratto in scadenza: <b>{e_(p.get("categoria"))}</b> il <b>{_it(p.get("dataScadenza"))}</b> ({quando}, livello {e_(p.get("livello"))}{" · data stimata" if p.get("sottoscrizioneStimata") else ""}) · {e_((p.get("oggetto") or "")[:90])} · {_eur(p.get("importo"))}')
        if p.get('primoContatto'): P.append(f'📅 Finestra di primo contatto dal <b>{_it(p["primoContatto"])}</b>' + (' — <b>siamo già dentro la finestra</b>' if p['primoContatto'] <= OGGI().isoformat() else ''))
    elif R['contratti']: P.append('⏰ Nessun contratto energia con scadenza futura nota: gli ultimi risultano scaduti o senza durata → chiedere come è coperta oggi la fornitura (Consip, salvaguardia, proroga).')
    else: P.append('⏰ Nessun CIG energia trovato in ANAC per questo Comune: chiedere contratto o determina in corso.')
    att = [g for g in R['gare'] if (g.get('stato') or '') in ('attiva', 'aperta') or (g.get('scadenza') or '') >= OGGI().isoformat()]
    if att: P.append(f'📡 <b>{len(att)} gara/avviso in corso</b>: {e_((att[0].get("titolo") or "")[:110])}' + (f' (scade {_it(att[0]["scadenza"])})' if att[0].get('scadenza') else ''))
    if L['tot']: P.append(f'📚 In libreria {L["tot"]} atti energia ({L["pdf"]} PDF), ultimo del {_it(L["ultimo"])}' + (f'; fornitori citati: {e_(", ".join(f for f, _ in L["fornitori"][:3]))}' if L['fornitori'] else ''))
    if L['responsabili']: P.append(f'👤 Chi firma gli atti energia: <b>{e_(L["responsabili"][0][0])}</b> ({L["responsabili"][0][1]} atti)' + (f', poi {e_(L["responsabili"][1][0])}' if len(L['responsabili']) > 1 else ''))
    if L['pod'] or L['pdr']: P.append(f'🔌 Negli atti: {L["pod"]} POD e {L["pdr"]} PDR citati → chiedere l\'elenco completo delle utenze')
    for v in R['contratti'][-6:]:
        F.append((v.get('dataSottoscrizione') or '', f'firmato contratto {e_(v.get("categoria"))}: {e_((v.get("oggetto") or "")[:80])} · {_eur(v.get("importo"))}' + (f' · scade {_it(v.get("dataScadenza"))}' if v.get('dataScadenza') else '')))
    for g in R['gare'][:5]: F.append((g.get('pubblicato') or '', f'{e_(g.get("tipo"))}: {e_((g.get("titolo") or "")[:90])}'))
    for a in L['ultimi'][:5]: F.append((a.get('data_iso') or '', f'atto {e_((a.get("tipo") or "").replace("_", " "))} n. {e_(a.get("numero"))}: {e_((a.get("oggetto") or "")[:90])}'))
    F = sorted([f for f in F if f[0]], reverse=True)[:12]
    D_ = ['Il contratto/convenzione in corso e la data di fine effettiva' + (f' (ANAC dice {_it(p["dataScadenza"])})' if p else ''),
          'Bollette luce e gas degli ultimi 12 mesi ed elenco POD/PDR',
          'Chi decide e chi firma la determina di affidamento' + (f' (dagli atti: {e_(L["responsabili"][0][0])})' if L['responsabili'] else ''),
          'Se intendono aderire alla prossima convenzione Consip o fare una procedura propria, e con quali tempi']
    if att: D_.insert(0, 'Stato della gara/avviso in corso e se possiamo partecipare o supportarli')
    return {'punti': P, 'fatti': F, 'domande': D_}


def dati(c):
    L = libreria(c); R = radar(c)
    return L, R, appuntamento(c, L, R)


# ───────────────────────── PDF ─────────────────────────
def html(c):
    L, R, A = dati(c)
    h = ['<h2 class="pb">🤝 Appuntamento · cosa sapere per essere incisivi</h2><div class="box"><b>Punti chiave</b><ul>%s</ul>' % ''.join('<li>%s</li>' % p for p in A['punti'])]
    h.append('<b>Cosa è successo (dal più recente)</b><ul>%s</ul>' % (''.join('<li>%s · %s</li>' % (_it(d), t) for d, t in A['fatti']) or '<li>Nessun evento registrato nelle fonti.</li>'))
    h.append('<b>Da chiedere o verificare all\'incontro</b><ol>%s</ol></div>' % ''.join('<li>%s</li>' % d for d in A['domande']))
    # radar
    h.append('<h2>📡 Radar gare e scadenze contratti (9905)</h2>')
    if R['contratti']:
        h.append('<table><tr><th>Tipo</th><th>Oggetto</th><th>Importo</th><th>Firmato</th><th>Scadenza</th><th>Finestra</th><th>Liv.</th><th>Atto</th></tr>%s</table>' % ''.join(
            '<tr><td>%s</td><td>%s<br><small>CIG %s · %s</small></td><td>%s</td><td>%s%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                e_(v.get('categoria')), e_((v.get('oggetto') or '')[:110]), e_(v.get('cig')), e_((v.get('procedura') or '')[:50]), _eur(v.get('importo')), _it(v.get('dataSottoscrizione')),
                '*' if v.get('sottoscrizioneStimata') else '', _it(v.get('dataScadenza')) if v.get('dataScadenza') else '—', e_(v.get('finestra') or ''), e_(v.get('livello')),
                ('<a href="%s">%s</a>' % (e_(v['_link']), e_(v.get('_attoTipo') or 'atto'))) if v.get('_link') else '—') for v in R['contratti'][-15:][::-1]))
        h.append('<p><small>Fonte: CIG ANAC; scadenza = firma + durata ANAC (liv. B) o pubblicazione + durata (C, * data stimata); D = durata da leggere sull’atto.</small></p>')
    else: h.append('<p>Nessun CIG energia di questo Comune nel radar delle scadenze.</p>')
    if R['gare']:
        h.append('<table><tr><th>Pubblicato</th><th>Tipo</th><th>Titolo</th><th>Scadenza</th><th>Stato</th><th>Fonte</th></tr>%s</table>' % ''.join(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (_it(g.get('pubblicato')), e_(g.get('tipo')), e_((g.get('titolo') or '')[:140]), _it(g.get('scadenza')) if g.get('scadenza') else '—', e_(g.get('stato') or ''),
                                                                                         ('<a href="%s">%s</a>' % (e_(g['link']), e_(g.get('origine') or 'link'))) if g.get('link') else e_(g.get('origine'))) for g in R['gare'][:15]))
    else: h.append('<p>Nessuna gara o avviso energia di questo Comune nel radar gare.</p>')
    # libreria
    h.append('<h2>📚 Libreria atti energia (9904)</h2>')
    if L['tot']:
        h.append('<table class="sint"><tr><th>Atti in libreria</th><td>%d (%d con PDF) · per anno: %s · ultimo: %s</td></tr><tr><th>Tipi</th><td>%s</td></tr><tr><th>Fornitori citati</th><td>%s</td></tr><tr><th>Utenze</th><td>%d POD · %d PDR · %d CIG</td></tr><tr><th>Chi firma</th><td>%s</td></tr></table>' % (
            L['tot'], L['pdf'], ', '.join(f'{a}: {n}' for a, n in L['anni'].items()), _it(L['ultimo']), e_(', '.join(f'{t} ({n})' for t, n in L['tipi'])),
            e_(', '.join(f'{f} ({n})' for f, n in L['fornitori']) or '—'), L['pod'], L['pdr'], len(L['cig']), e_(', '.join(f'{r} ({n})' for r, n in L['responsabili']) or '—')))
        h.append('<table><tr><th>Data</th><th>Tipo</th><th>N.</th><th>Oggetto</th><th>Ufficio</th><th>Doc</th></tr>%s</table>' % ''.join(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (_it(a.get('data_iso')), e_((a.get('tipo') or '').replace('_', ' ')), e_(a.get('numero')), e_((a.get('oggetto') or '')[:140]), e_(a.get('ufficio') or ''),
                                                                                         ('<a href="%s">atto</a>' % e_(a['link'])) if a.get('link') else ('PDF' if a.get('file_pdf') else '—')) for a in L['ultimi']))
    else: h.append('<p>La libreria atti non è ancora stata scaricata per questo Comune (oggi copre la provincia di Napoli).</p>')
    return ''.join(h)


# ───────────────────────── Telegram ─────────────────────────
def tg(c):
    L, R, A = dati(c); B = []
    B.append('\n'.join(['🤝 <b>APPUNTAMENTO · COSA SAPERE</b>'] + ['• ' + p for p in A['punti']] + ['\n<u>Cosa è successo</u>'] +
                       (['• %s · %s' % (_it(d), t) for d, t in A['fatti']] or ['• nessun evento nelle fonti']) + ['\n<u>Da chiedere all\'incontro</u>'] + ['%d. %s' % (i, d) for i, d in enumerate(A['domande'], 1)]))
    T = ['📡 <b>RADAR GARE E SCADENZE</b>']
    for v in R['contratti'][-10:][::-1]:
        T.append('• %s · %s · %s · firmato %s → scade <b>%s</b> (%sliv. %s)%s' % (e_(v.get('categoria')), e_((v.get('oggetto') or '')[:70]), _eur(v.get('importo')), _it(v.get('dataSottoscrizione')),
                                                                              _it(v.get('dataScadenza')) if v.get('dataScadenza') else 'durata da leggere sull’atto', (e_(v['finestra']) + ', ') if v.get('finestra') else '', e_(v.get('livello')),
                                                                              (' · <a href="%s">%s</a>' % (e_(v['_link']), e_(v.get('_attoTipo') or 'atto'))) if v.get('_link') else ''))
    if not R['contratti']: T.append('Nessun CIG energia nel radar scadenze.')
    T.append('<u>Gare e avvisi</u>')
    T += ['• %s · %s · %s%s' % (_it(g.get('pubblicato')), e_(g.get('tipo')), e_((g.get('titolo') or '')[:100]), (' · <a href="%s">link</a>' % e_(g['link'])) if g.get('link') else '') for g in R['gare'][:8]] or ['Nessuna gara o avviso energia.']
    B.append('\n'.join(T))
    T = ['📚 <b>LIBRERIA ATTI</b>']
    if L['tot']:
        T.append('%d atti (%d PDF) · ultimo %s · %d POD · %d PDR' % (L['tot'], L['pdf'], _it(L['ultimo']), L['pod'], L['pdr']))
        if L['fornitori']: T.append('Fornitori: ' + e_(', '.join(f'{f} ({n})' for f, n in L['fornitori'][:5])))
        T += ['• %s · %s n. %s · %s%s' % (_it(a.get('data_iso')), e_((a.get('tipo') or '').replace('_', ' ')), e_(a.get('numero')), e_((a.get('oggetto') or '')[:90]), (' · <a href="%s">atto</a>' % e_(a['link'])) if a.get('link') else '') for a in L['ultimi'][:8]]
    else: T.append('Non ancora scaricata per questo Comune (oggi copre la provincia di Napoli).')
    B.append('\n'.join(T))
    return B
