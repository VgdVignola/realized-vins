"""VinS Realized · DIARIO DELLE GIORNATE (v2.36.0, 17/12/2026).
Ogni giorno alle 23:59 il 9903 scrive il riassunto della giornata, ANCHE se Vincenzo non ha mandato il vocale di recap:
note del diario (confermate e no), azioni fatte e nuove, impegni, messaggi WhatsApp in entrata e in uscita (solo il conteggio).
File: dati/diario-giorni/AAAA-MM-GG.md + .json (si aggiungono: una seconda versione dello stesso giorno diventa _v2, _v3…)
e dati/diario-giorni/diario-completo.md con tutte le giornate (la più recente in alto), rifatto da quei file.
Pagina: /diario-giorni sul 9903. Telegram: riassunto alle 23:59 senza suono, /giorno [data] per rileggerlo.
Se il server era spento, i giorni mancanti degli ultimi 7 si recuperano da soli (senza messaggi).
Uso a mano: python3 diario_giorno.py [AAAA-MM-GG] [--senza-modello] · python3 diario_giorno.py recupera"""
import json, os, re, sys, time, datetime, html as H
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
CART = os.path.join(DATI, 'diario-giorni'); COMPLETO = os.path.join(CART, 'diario-completo.md')
GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']
MESI = ['', 'gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
MINUTI_DOPO = 10          # la domanda «com'è andata?» parte 10 minuti dopo la fine dell'appuntamento
ORE_DOPO_MAX = 3          # oltre 3 ore dalla fine non si chiede più (sarà nel riassunto della sera)


def data_lunga(d):
    o = datetime.date.fromisoformat(d); return '%s %d %s %d' % (GIORNI[o.weekday()], o.day, MESI[o.month], o.year)


def _jsonl_giorno(percorso, data):
    """righe di un .jsonl del giorno (campo «quando» in ISO, UTC o locale): solo lettura"""
    out = []
    if not os.path.exists(percorso): return out
    with open(percorso, encoding='utf-8', errors='replace') as f:
        for r in f:
            try: x = json.loads(r)
            except ValueError: continue
            q = str(x.get('quando') or '')
            try:
                t = datetime.datetime.fromisoformat(q.replace('Z', '+00:00'))
                if t.tzinfo: t = t.astimezone().replace(tzinfo=None)
                if t.date().isoformat() == data and not x.get('storico'): out.append(x)
            except ValueError: continue
    return out


def raccogli(data, note, wa_in=None, wa_out=None):
    """funzione pura: dalle note del diario (lista completa) e dai messaggi WhatsApp del giorno -> fatti della giornata"""
    del_giorno = sorted([n for n in note if n.get('data') == data and n.get('tipo') != 'recap'], key=lambda n: n.get('ora') or '')
    fatte, nuove, eventi = [], [], []
    for n in note:
        for a in n.get('azioni') or []:
            if a.get('stato') == 'fatta' and a.get('chiusa') == data: fatte.append(dict(a, nota=n.get('id')))
            if n.get('data') == data and a.get('stato') in ('proposta', 'confermata'): nuove.append(dict(a, nota=n.get('id')))
        for e in n.get('eventi') or []:
            if e.get('data') == data and e.get('stato') != 'scartato': eventi.append(e)
    wa_in, wa_out = wa_in or [], wa_out or []
    return {'data': data, 'note': del_giorno, 'da_confermare': [n for n in del_giorno if n.get('stato') == 'da_confermare'],
            'fatte': fatte, 'nuove': nuove, 'eventi': sorted(eventi, key=lambda e: e.get('ora') or '99'),
            'wa': {'entrata': len(wa_in), 'uscita': len(wa_out),
                   'contatti': len({x.get('numero') or x.get('lid') for x in wa_in + wa_out if x.get('numero') or x.get('lid')})}}


def testo_md(F, racconto='', nome_comune=lambda i: i, tempi=None):
    """funzione pura: markdown della giornata"""
    L = ['## %s' % data_lunga(F['data']).capitalize(), '']
    if racconto: L += [racconto.strip(), '']
    if not F['note'] and not F['fatte'] and not F['eventi'] and not F['wa']['entrata'] + F['wa']['uscita']:
        L += ['Nessuna attività registrata.', '']
    if F['eventi']:
        L.append('**Impegni**')
        L += ['- %s %s%s' % (e.get('ora') or '—', e.get('titolo', ''), (' · ' + nome_comune(e['comune'])) if e.get('comune') else '') for e in F['eventi']]; L.append('')
    if F['note']:
        L.append('**Note della giornata**')
        for n in F['note']:
            com = ', '.join(nome_comune(i) for i in n.get('comuni') or [])
            L.append('- %s%s%s: %s' % (n.get('ora', ''), (' · ' + com) if com else '', ' (da confermare)' if n.get('stato') == 'da_confermare' else '', (n.get('riassunto') or '')[:300]))
        L.append('')
    if F['fatte']:
        L.append('**Fatto oggi**')
        L += ['- ✔️ %s%s' % (a.get('testo', ''), (' · ' + nome_comune(a['comune'])) if a.get('comune') else '') for a in F['fatte']]; L.append('')
    if F['nuove']:
        L.append('**Nuove cose da fare e call to action**')
        L += ['- %s%s%s%s' % ('📣 ' if a.get('tipo') == 'call_to_action' else '', a.get('testo', ''), (' · ' + nome_comune(a['comune'])) if a.get('comune') else '',
                               (' · entro %s/%s' % (a['scadenza'][8:], a['scadenza'][5:7])) if a.get('scadenza') else ' · da destinarsi') for a in F['nuove']]; L.append('')
    w = F['wa']
    if w['entrata'] or w['uscita']:
        L += ['**WhatsApp**: %d ricevuti, %d inviati, %d contatti.' % (w['entrata'], w['uscita'], w['contatti']), '']
    if F['da_confermare']:
        L += ['⚠️ %d note ancora da confermare (Telegram o VinS › Diario).' % len(F['da_confermare']), '']
    if tempi:
        L += ['_Scritto il %s in %.1f s (raccolta %.1f s, racconto %.1f s)._' % (tempi['scritto'], tempi['totale'], tempi['raccolta'], tempi['racconto']), '']
    return '\n'.join(L)


def genera(data=None, usa_modello=True):
    import diario_realized as DR
    t0 = time.time(); d = data or datetime.date.today().isoformat()
    F = raccogli(d, DR.carica(), _jsonl_giorno(os.path.join(DATI, 'wa_in.jsonl'), d), _jsonl_giorno(os.path.join(DATI, 'wa_out.jsonl'), d))
    t1 = time.time(); racconto, modello = '', ''
    if F['note']:
        try: r = DR.recap(d, usa_modello=usa_modello); racconto, modello = r.get('testo') or '', r.get('modello') or ''
        except Exception as e: print('[diario-giorno] racconto non riuscito:', e)
    t2 = time.time()
    tempi = {'scritto': datetime.datetime.now().strftime('%d/%m/%Y %H:%M'), 'totale': t2 - t0, 'raccolta': t1 - t0, 'racconto': t2 - t1}
    md = testo_md(F, racconto, DR.nome_comune, tempi)
    return {'data': d, 'md': md, 'modello': modello, 'tempi': tempi, 'conteggi': {'note': len(F['note']), 'fatte': len(F['fatte']), 'nuove': len(F['nuove']),
            'eventi': len(F['eventi']), 'da_confermare': len(F['da_confermare']), 'wa': F['wa']}}


def nome_libero(cart, data):
    """funzione pura sul disco: AAAA-MM-GG, poi AAAA-MM-GG_v2, _v3… (mai sovrascrivere)"""
    base = os.path.join(cart, data); k = 1
    while os.path.exists(base + ('' if k == 1 else '_v%d' % k) + '.md'): k += 1
    return base + ('' if k == 1 else '_v%d' % k)


def salva(rec):
    os.makedirs(CART, exist_ok=True); b = nome_libero(CART, rec['data'])
    open(b + '.md', 'w', encoding='utf-8').write(rec['md'])
    json.dump(rec, open(b + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rifai_completo(); return b + '.md'


def ultime_versioni(cart=None):
    """{data: percorso .md dell'ultima versione}"""
    out = {}; cart = cart or CART
    if not os.path.isdir(cart): return out
    for f in sorted(os.listdir(cart)):
        m = re.fullmatch(r'(\d{4}-\d\d-\d\d)(?:_v(\d+))?\.md', f)
        if m:
            k = int(m.group(2) or 1)
            if m.group(1) not in out or k > out[m.group(1)][0]: out[m.group(1)] = (k, os.path.join(cart, f))
    return {d: p for d, (k, p) in out.items()}


def rifai_completo():
    """diario-completo.md = tutte le giornate, la più recente in alto (file derivato: si rifà dai file dei giorni)"""
    U = ultime_versioni(); parti = ['# Diario delle giornate · Realized', '', 'Aggiornato il %s · %d giornate.' % (datetime.datetime.now().strftime('%d/%m/%Y %H:%M'), len(U)), '']
    for d in sorted(U, reverse=True): parti += [open(U[d], encoding='utf-8').read().strip(), '', '---', '']
    tmp = COMPLETO + '.tmp'; open(tmp, 'w', encoding='utf-8').write('\n'.join(parti)); os.replace(tmp, COMPLETO)


def giorno_salvato(data):
    p = ultime_versioni().get(data); return open(p, encoding='utf-8').read() if p else None


def mancanti(oggi=None, giorni=7, cart=None):
    """giorni passati (fino a ieri) senza file: si recuperano dopo un server spento"""
    o = datetime.date.fromisoformat(oggi) if oggi else datetime.date.today(); U = ultime_versioni(cart)
    return [(o - datetime.timedelta(days=i)).isoformat() for i in range(giorni, 0, -1) if (o - datetime.timedelta(days=i)).isoformat() not in U]


def recupera(oggi=None, usa_modello=True):
    fatti = []
    for d in mancanti(oggi):
        salva(genera(d, usa_modello)); fatti.append(d)
    return fatti


def da_chiedere(eventi, adesso, gia, minuti=MINUTI_DOPO, ore_max=ORE_DOPO_MAX):
    """funzione pura: impegni con orario finiti da almeno 10 minuti (e da meno di 3 ore) per cui non si è ancora chiesto «com'è andata?»"""
    out = []
    for e in eventi:
        if not e.get('ora') or e.get('stato') == 'scartato' or gia.get('dopo-' + str(e.get('id'))): continue
        try: ini = datetime.datetime.strptime('%s %s' % (e['data'], e['ora']), '%Y-%m-%d %H:%M')
        except (KeyError, ValueError): continue
        fine = ini + datetime.timedelta(minutes=int(e.get('durata_min') or 60))
        if fine + datetime.timedelta(minutes=minuti) <= adesso <= fine + datetime.timedelta(hours=ore_max): out.append(e)
    return out


def pagina():
    """/diario-giorni: tutte le giornate, con ricerca (testo scuro su fondo chiaro)"""
    U = ultime_versioni(); blocchi = []
    for d in sorted(U, reverse=True):
        t = open(U[d], encoding='utf-8').read()
        corpo = H.escape(t)
        corpo = re.sub(r'^## (.+)$', r'<h2>\1</h2>', corpo, flags=re.M)
        corpo = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', corpo); corpo = re.sub(r'(?<![\w])_(.+?)_(?![\w])', r'<i>\1</i>', corpo)
        blocchi.append('<section class="g" data-t="%s">%s</section>' % (H.escape(t.lower(), quote=True), corpo.replace('\n', '<br>')))
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Diario delle giornate · Realized</title><style>body{font:16px/1.5 system-ui,sans-serif;background:#f7f7f5;color:#1d1d1b;margin:0;padding:16px;max-width:860px;margin:auto}'
            'h1{font-size:22px}h2{font-size:18px;margin:0 0 6px}.g{background:#fff;border:1px solid #ddd;border-radius:10px;padding:14px;margin:12px 0}'
            'input{width:100%%;font-size:16px;padding:10px;border:1px solid #bbb;border-radius:8px;box-sizing:border-box;color:#1d1d1b;background:#fff}i{color:#555}</style></head><body>'
            '<h1>Diario delle giornate</h1><p>%d giornate · riassunto scritto ogni sera alle 23:59. File completo: dati/diario-giorni/diario-completo.md</p>'
            '<input id="q" placeholder="Cerca un Comune, una persona, una parola…" oninput="var v=this.value.toLowerCase();'
            'document.querySelectorAll(\'.g\').forEach(function(s){s.style.display=s.dataset.t.indexOf(v)>=0?\'\':\'none\'})">%s</body></html>'
            % (len(U), ''.join(blocchi) or '<p>Nessuna giornata ancora salvata.</p>'))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if a and a[0] == 'recupera': print('recuperati:', recupera(usa_modello='--senza-modello' not in sys.argv))
    else:
        r = genera(a[0] if a else None, usa_modello='--senza-modello' not in sys.argv); print(r['md']); print('salvato in', salva(r))
