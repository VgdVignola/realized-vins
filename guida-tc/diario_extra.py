"""VinS Realized · DIARIO: briefing, Comuni fermi, «chiedi al diario» (v2.38.0, 17/12/2026).
- Briefing un'ora prima di ogni impegno con un Comune: diario del Comune (fase, persone, da fare, ultimi eventi) su Telegram.
- Comuni fermi: ogni lunedì alle 8:00 l'elenco dei Comuni in trattativa senza contatti da 14 giorni o senza un prossimo passo con data.
- Chiedi al diario: /chiedi <domanda> cerca in tutte le note (trascrizioni comprese) e risponde citando data e Comune.
Funzioni pure qui; invii e chiamate al modello nel 9903 (server.py)."""
import re, datetime, unicodedata
IN_TRATTATIVA = ('contattato', 'incontro', 'documenti', 'analisi', 'atto')
GIORNI_FERMO = 14
VUOTE = {'il', 'lo', 'la', 'i', 'gli', 'le', 'un', 'una', 'di', 'a', 'da', 'in', 'con', 'su', 'per', 'tra', 'fra', 'e', 'o', 'che', 'chi', 'cosa', 'come', 'quando', 'dove',
         'mi', 'ha', 'ho', 'del', 'della', 'dei', 'delle', 'al', 'alla', 'nel', 'nella', 'detto', 'comune', 'cosa', 'non', 'si', 'sono', 'era', 'quale', 'quali'}


def _norm(t):
    t = unicodedata.normalize('NFD', str(t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]', ' ', t)


def parole(t): return [w for w in _norm(t).split() if len(w) > 2 and w not in VUOTE]


def briefing_da_fare(eventi, adesso, gia, prima_min=60, margine=15):
    """impegni con un Comune che iniziano tra 45 e 75 minuti e per cui il briefing non è ancora partito"""
    out = []
    for e in eventi:
        if not e.get('ora') or not e.get('comune') or e.get('stato') == 'scartato' or gia.get('brief-' + str(e.get('id'))): continue
        try: ini = datetime.datetime.strptime('%s %s' % (e['data'], e['ora']), '%Y-%m-%d %H:%M')
        except (KeyError, ValueError): continue
        if datetime.timedelta(minutes=prima_min - margine) <= ini - adesso <= datetime.timedelta(minutes=prima_min + margine): out.append(e)
    return out


def ultimo_contatto(ipa, note, pipeline_voce):
    date = [n.get('data', '') for n in note if ipa in (n.get('comuni') or [])] + [a.get('data', '') for a in (pipeline_voce or {}).get('attivita') or []]
    return max([d for d in date if d] or [''])


def comuni_fermi(pipeline, note, oggi, giorni=GIORNI_FERMO):
    """Comuni in trattativa (o con note negli ultimi 90 giorni) fermi: nessun contatto da `giorni` o nessuna azione aperta con scadenza"""
    o = datetime.date.fromisoformat(oggi); lim90 = (o - datetime.timedelta(days=90)).isoformat()
    ipas = {k[len('pr-ipa-'):] for k, v in pipeline.items() if k.startswith('pr-ipa-') and (v or {}).get('fase') in IN_TRATTATIVA}
    ipas |= {i for n in note if (n.get('data') or '') >= lim90 for i in (n.get('comuni') or [])}
    out = []
    for ipa in ipas:
        pv = pipeline.get('pr-ipa-' + ipa) or {}
        if pv.get('fase') in ('scartato', 'attivo'): continue
        ult = ultimo_contatto(ipa, note, pv)
        aperte = [a for n in note if ipa in (n.get('comuni') or []) for a in (n.get('azioni') or []) if a.get('stato') in ('proposta', 'confermata')]
        con_data = [a for a in aperte if a.get('scadenza')]
        gg = (o - datetime.date.fromisoformat(ult)).days if ult else None
        motivi = []
        if gg is None or gg >= giorni: motivi.append('nessun contatto da %s' % ('sempre' if gg is None else '%d giorni' % gg))
        if not con_data and not pv.get('prossima'): motivi.append('nessun prossimo passo con data')
        if motivi: out.append({'ipa': ipa, 'fase': pv.get('fase', ''), 'ultimo': ult, 'giorni': gg, 'aperte': len(aperte), 'motivi': motivi})
    return sorted(out, key=lambda x: -(x['giorni'] if x['giorni'] is not None else 9999))


def cerca(domanda, note, ipa=None, n=8):
    """note più pertinenti alla domanda (parole in comune, più peso al riassunto); se la domanda nomina un Comune, solo quello"""
    q = set(parole(domanda)); out = []
    if not q: return []
    for x in note:
        if ipa and ipa not in (x.get('comuni') or []): continue
        corpo = ' '.join([x.get('riassunto') or '', x.get('testo') or ''] + [a.get('testo', '') for a in x.get('azioni') or []] + [p.get('nome', '') + ' ' + p.get('ruolo', '') for p in x.get('persone') or []])
        w = set(parole(corpo)); s = len(q & w) + 0.5 * len(q & set(parole(x.get('riassunto'))))
        if s > 0 or ipa: out.append((s, x.get('ts') or x.get('data') or '', x))
    out.sort(key=lambda t: (t[0], t[1]), reverse=True)
    return [t[2] for t in out[:n]]


def prompt_risposta(domanda, trovate, nome_comune=lambda i: i):
    fonti = '\n\n'.join('[%d] %s %s%s\n%s' % (k + 1, x.get('data', ''), x.get('ora', ''), (' · ' + ', '.join(nome_comune(i) for i in x.get('comuni') or [])) if x.get('comuni') else '',
                                                (x.get('testo') or x.get('riassunto') or '')[:2500]) for k, x in enumerate(trovate))
    return ('Domanda di Vincenzo sul suo diario di lavoro: «%s»\n\nNOTE DEL DIARIO (le uniche fonti che puoi usare):\n%s\n\n'
            'Rispondi in italiano, breve, senza markdown. Usa SOLO le note: dopo ogni informazione metti il numero della nota tra parentesi quadre, es. [2]. '
            'Se le note non rispondono, dillo chiaramente.' % (domanda, fonti))


# ---- v2.39.0 — call to action: avviso all'ora, recap del pomeriggio, file calendario con allarmi
ORA_DOVE = {'telefonata': '09:30', 'sul_campo': '09:00', 'ufficio': '14:30'}     # stessi orari dei promemoria su Google Calendar
ORA_RECAP = (14, 0)


def ora_azione(a): return a.get('ora') or ORA_DOVE.get(a.get('dove'), '10:00')


def avvisi_ora(aperte, adesso, gia, finestra_ore=2):
    """azioni aperte con scadenza oggi arrivate alla loro ora (entro 2 ore), non ancora avvisate"""
    oggi = adesso.date().isoformat(); out = []
    for a in aperte:
        if a.get('scadenza') != oggi or gia.get('ora-%s-%s-%s' % (a.get('nota'), a.get('id'), oggi)): continue
        try: t = datetime.datetime.strptime(oggi + ' ' + ora_azione(a), '%Y-%m-%d %H:%M')
        except ValueError: continue
        if t <= adesso <= t + datetime.timedelta(hours=finestra_ore): out.append(a)
    return out


def recap_da_fare(aperte, oggi, nome_comune=lambda i: i):
    """recap del pomeriggio: scadute, ancora da fare oggi, call to action in attesa, domani"""
    dom = (datetime.date.fromisoformat(oggi) + datetime.timedelta(days=1)).isoformat()
    riga = lambda a: '- %s%s%s' % ('📣 ' if a.get('tipo') == 'call_to_action' else '', a.get('testo', ''), (' · ' + nome_comune(a['comune'])) if a.get('comune') else '')
    sc = [a for a in aperte if a.get('scadenza') and a['scadenza'] < oggi]; og = [a for a in aperte if a.get('scadenza') == oggi]
    cta = [a for a in aperte if a.get('tipo') == 'call_to_action' and a not in sc and a not in og]; dm = [a for a in aperte if a.get('scadenza') == dom and a not in cta]
    if not (sc or og or cta or dm): return ''
    L = ['📋 Recap di cosa resta da fare']
    if sc: L += ['', '⚠️ Scadute (%d):' % len(sc)] + [riga(a) + ' (era il %s/%s)' % (a['scadenza'][8:], a['scadenza'][5:7]) for a in sc[:10]]
    if og: L += ['', '📌 Ancora da fare oggi (%d):' % len(og)] + [riga(a) + ' · ' + ora_azione(a) for a in og[:10]]
    if cta: L += ['', '📣 Call to action in attesa (%d):' % len(cta)] + [riga(a) + ((' · entro %s/%s' % (a['scadenza'][8:], a['scadenza'][5:7])) if a.get('scadenza') else ' · senza data') for a in cta[:10]]
    if dm: L += ['', '📆 Domani (%d):' % len(dm)] + [riga(a) for a in dm[:10]]
    return '\n'.join(L)


def _esc_ics(s): return str(s or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def ics_azioni(azioni, nome_comune=lambda i: i, avvisi=(30, 0)):
    """file .ics per le azioni con scadenza, con ALLARMI (30 minuti prima e all'ora): si apre dal telefono e finisce nel calendario"""
    adesso = datetime.datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
    R = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//VinS Realized//Diario//IT', 'METHOD:PUBLISH']
    for a in azioni:
        if not a.get('scadenza'): continue
        try: ini = datetime.datetime.strptime(a['scadenza'] + ' ' + ora_azione(a), '%Y-%m-%d %H:%M')
        except ValueError: continue
        fine = ini + datetime.timedelta(minutes=30)
        tit = ('📣 ' if a.get('tipo') == 'call_to_action' else '📌 ') + a.get('testo', '')[:90] + ((' · ' + nome_comune(a['comune'])) if a.get('comune') else '')
        R += ['BEGIN:VEVENT', 'UID:vins-%s-%s@realized' % (a.get('nota', ''), a.get('id', '')), 'DTSTAMP:' + adesso,
              'DTSTART;TZID=Europe/Rome:' + ini.strftime('%Y%m%dT%H%M%S'), 'DTEND;TZID=Europe/Rome:' + fine.strftime('%Y%m%dT%H%M%S'),
              'SUMMARY:' + _esc_ics(tit), 'DESCRIPTION:' + _esc_ics('Promemoria da VinS Realized')]
        for m in avvisi:
            R += ['BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + _esc_ics(tit), 'TRIGGER:-PT%dM' % m, 'END:VALARM']
        R.append('END:VEVENT')
    R.append('END:VCALENDAR')
    return '\r\n'.join(R) + '\r\n'
