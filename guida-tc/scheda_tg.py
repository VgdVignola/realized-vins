"""VinS Realized · scheda del Comune per Telegram (HTML): ogni dato è cliccabile e porta alla fonte (fonti_link). 22/11/2026"""
import html as H
import scheda_comune as SC, fonti_link as FL
BASE = __import__('piattaforma').base(9903); SEDE = '40.8597,14.2822'
def semaforo(p):
    p = float(p or 0)
    return ('🔴', 'non consigliato') if p < 20 else ('🟡', 'da valutare') if p < 40 else ('🟢', 'consigliato')
LEGENDA = '🔴 sotto 20 non consigliato · 🟡 20–39 da valutare · 🟢 40 e oltre consigliato'
def testo(ipa):
    d = SC.dati(ipa)
    if not d: return None
    c, E, prof, qual, sp, var = d['c'], d['E'], d['prof'], d['qual'], d['sp'], d['var']; cc = dict(c, ipa=c['ipa']); e = H.escape; visti = set()
    def a(testo, tipo, cc_, **k):
        m = (tipo not in visti); visti.add(tipo); return FL.a(testo, tipo, cc_, mostra=m, **k)
    bc = c.get('buonComune') or {}; p = bc.get('punteggio') or 0; em, et = semaforo(p); it = lambda x: str(x).replace('.', ',')
    ab = ('{:,}'.format(c['abitanti'])).replace(',', '.'); nome_, prov_ = e(c['nome']), e(c['provincia'])
    R = [f'🏛 <b>{nome_}</b> ({prov_}) · {ab} abitanti', f'{em} Punteggio <b>{round(p)}</b> — {et}']
    # v2.28.0 — indicatore di tempestività dei pagamenti, con periodo e data dei dati (o «non disponibile»)
    I = d.get('ITP') or {'stato': 'nd', 'motivo': 'non calcolato'}
    if I['stato'] in ('pcc', 'sito'):
        R.append('⏱ Tempestività pagamenti: <b>' + e(I['testo']) + '</b>\n   ' + e(I['periodo']) + ((' · dati al ' + e(SC.it(I['aggiornato']))) if I.get('aggiornato') else '')
                 + ' · fonte ' + ('<a href="' + e(I['url'], quote=True) + '">' + e(I['fonte']) + '</a>' if I.get('url') else e(I['fonte'])))
    elif I['stato'] == 'pubblicato': R.append('⏱ Tempestività pagamenti: <a href="' + e(I['url'], quote=True) + '">pubblicata sul sito del Comune</a> (valore da leggere)')
    else: R.append('⏱ Tempestività pagamenti: <b>non disponibile</b> (' + e(I.get('motivo') or '') + ')')
    # ultima spesa SIOPE
    s26 = d['sp26']; mesi = ['', 'gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic']
    riga = '⚡ Ultima spesa SIOPE: '
    if s26.get('tot'): riga += a('2026 parziale ' + SC.kk(s26['tot']) + ' (fino a ' + mesi[int(s26['fino'])] + ')', 'siope', cc) + ' · '
    riga += a('2025 ' + SC.kk(sp.get('2025')), 'siope', cc) + ((' (' + it('{:+.0f}'.format(var[1])) + '%)') if var[1] is not None else '')
    R.append(riga)
    # come compra + ultimo CIG
    cig = next((x for x in (E.get('contratti') or []) if x.get('cig') and 'energia' in (x.get('categoria') or '').lower()), None)
    rg = '🛒 Come compra: ' + a(prof['canaleNome'], 'anac', cc) + ' · %s diretti, %s convenzioni, %s gare' % (prof['nAffDiretti'], prof['nConvenzioni'], prof['nGare'])
    if cig: rg += '\n   Ultimo CIG energia: ' + a(cig['cig'], 'cig', cc, cig=cig['cig']) + ' ' + e((cig.get('oggetto') or '')[:50].title())
    else: rg += '\n   Nessun CIG sull’energia nei dati ANAC 2023–25'
    R.append(rg)
    R.append('🔵 Consip: ' + a('in convenzione' if (E.get('consip') or prof['canale'] == 'consip') else 'non risulta', 'consip', cc))
    R.append('🎓 Qualificazione ANAC: ' + a((f'livello {qual["livelloSF"]}' if qual.get('livelloSF') else ('solo lavori' if qual.get('qualificato') else 'non qualificata')), 'qualificazione', cc))
    # progetti
    OP = [o for o in d['OP'] if SC.recente(o)]; sc = ([o for o in OP if o.get('energia')] or OP)[:3]
    if sc: R.append('📈 Progetti del Comune:\n' + '\n'.join('   • ' + a(o['titolo'][:60].title(), 'opencup', cc, cup=o.get('id')) + ' · ' + e(SC.eur(o.get('importo'))) + ' · ' + e(str(o.get('anno') or '')) for o in sc))
    # soggetti da contattare
    cs = [x for x in SC.contatti_suggeriti(d, 1) if (x['tel'] or x['diretto'] or x['mail'])][:4]
    if cs: R.append('☎ Soggetti da contattare ' + a('(fonte Indice PA)', 'ipa', cc) + ':\n' + '\n'.join('   • ' + e(x['ruolo']) + ((' · ' + e(x['nome'])) if x['nome'] else '') + ((' · ' + e((x['tel'] or x['diretto']).replace('+39', ''))) if (x['tel'] or x['diretto']) else '') + ((' · ' + e(x['mail'])) if x['mail'] else '') + (' (da verificare)' if 'candidato' in x['fonte'] else '') for x in cs))
    sito = FL.link('sito', cc)[0]
    perc = SC.percorso_link(c['ipa'], SEDE); g = SC.gancio_progetti(c['ipa']) or {}
    R.append('🧭 <a href="' + e(perc, quote=True) + '">Percorso dalla sede</a>' + ((' · <a href="' + e(sito, quote=True) + '">sito del Comune</a>') if sito else ''))
    if g.get('frase'): R.append('🎯 Gancio sui progetti: ' + e(g['frase']))
    R.append('🗂 <a href="%s/scheda/%s">Scheda completa</a> · 📋 <a href="%s/scheda-punteggio/%s">Scheda punteggio per il Comune</a>' % (BASE, e(c['ipa']), BASE, e(c['ipa'])))
    R.append('<i>Legenda punteggio: ' + LEGENDA + '. Tocca il dato per aprire la fonte; dove non c’è un link diretto, tra parentesi trovi cosa cercare. Dati VinS al ' + e(SC.it(d['ultimo'])) + '.</i>')
    return '\n'.join(R)[:4000]
