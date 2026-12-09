"""v1.199.0 — «✅ Chiudi la nota»: dalla nota (vocale o scritta) alle call to action.

Parte pura: prompt per l'LLM, lettura della risposta, follow-up di base per esito, invito calendario (.ics)
e link «aggiungi a Google Calendar». Non legge la configurazione e non invia nulla: lo fa server.py.
Regole (AGENTS.md): ai clienti nulla parte senza l'ok di Vincenzo; telefonate agli amministratori mar–ven 9:00–12:30.
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import datetime
import json
import re
import urllib.parse

ESITI = {
    'appuntamento': 'Appuntamento fissato',
    'non_risponde': 'Non risponde',
    'preventivo': 'Richiesta preventivo',
    'assemblea': 'Esito assemblea',
    'altro': 'Altro',
}
FIRMA = 'Arch. Vincenzo Vignola — Realized S.r.l.'
GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']


def sistema():
    return ('Sei l’assistente di Vincenzo Vignola, tecnico commerciale di Realized S.r.l. (lavori su fune per condomini, Napoli). '
            'Ricevi la nota di una telefonata o di un incontro e prepari la sua CHIUSURA: tutte le call to action. '
            'Non inventare nulla che la nota non dica (persone, stabili, date, importi). Date relative («giovedì», «tra una settimana») '
            'calcolale da oggi; mattina = 10:00, pomeriggio = 15:00 se manca l’ora. '
            'Rispondi SOLO con JSON:\n'
            '{"esito":"appuntamento|non_risponde|preventivo|assemblea|altro",'
            '"riassunto":"una riga per la scheda del cliente",'
            '"decisioni":["cosa si è deciso"],'
            '"appuntamenti":[{"titolo":"","tipo":"call|incontro|sopralluogo","data":"AAAA-MM-GG","ora":"HH:MM","durata":60,"luogo":""}],'
            '"promemoria":[{"testo":"cosa devo fare io","data":"AAAA-MM-GG o vuoto","ora":"HH:MM o vuoto"}],'
            '"nominativi":[{"nome":"","ruolo":"","telefono":""}],'
            '"documenti":["documenti promessi al cliente, es. preventivo"],'
            '"wa":"messaggio WhatsApp di recap al cliente",'
            '"mail":{"oggetto":"","corpo":"mail di riepilogo"}}\n'
            'WhatsApp: dai del lei, saluta, ringrazia, riassume in una riga cosa vi siete detti, ricorda giorno/ora/luogo '
            'dell’appuntamento se c’è e cosa farà ciascuno; massimo 6 righe; firma «' + FIRMA + '». '
            'Mail: più formale, con elenco puntato dei punti decisi e dei prossimi passi; firma con nome, ruolo '
            '() e cellulare [cellulare]. '
            'Se l’esito è «non_risponde» niente WhatsApp di recap (lascia "wa" vuoto) e un promemoria per richiamare.')


def prompt(nota, cliente, oggi=None):
    oggi = oggi or datetime.date.today()
    a = nota.get('analisi') or {}
    return ('Oggi: %s (%s).\nCliente collegato: %s\nTipo nota: %s · %s %s\nTitolo: %s\nSintesi: %s\nPunti: %s\nDa ricordare: %s\n'
            'Testo della nota:\n%s'
            % (oggi.isoformat(), GIORNI[oggi.weekday()], cliente or '(nessuno)', nota.get('tipo', ''), nota.get('data', ''),
               nota.get('ora', ''), nota.get('titolo', ''), a.get('sintesi', ''), '; '.join(a.get('punti') or []),
               '; '.join(a.get('da_ricordare') or []), (nota.get('testo') or '')[:12000]))


def leggi(testo):
    m = re.search(r'\{.*\}', testo or '', re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
    except ValueError:
        return None
    j['esito'] = j.get('esito') if j.get('esito') in ESITI else 'altro'
    for k in ('decisioni', 'appuntamenti', 'promemoria', 'nominativi', 'documenti'):
        j[k] = j.get(k) if isinstance(j.get(k), list) else []
    if not isinstance(j.get('mail'), dict):
        j['mail'] = {'oggetto': '', 'corpo': ''}
    j['wa'] = str(j.get('wa') or '')
    return j


def _giorno_telefonate(d):
    """il primo giorno utile per telefonare agli amministratori: mar–ven (niente lunedì né weekend)"""
    while d.weekday() in (0, 5, 6):
        d += datetime.timedelta(days=1)
    return d


def followup(esito, appuntamenti, oggi=None):
    """follow-up automatici di base (decisione di Vincenzo 10/10/2026), modificabili nel pannello"""
    oggi = oggi or datetime.date.today()
    out = []
    piu = lambda g: _giorno_telefonate(oggi + datetime.timedelta(days=g)).isoformat()
    if esito == 'non_risponde':
        out.append({'testo': 'Richiamare (non ha risposto)', 'data': piu(1), 'ora': '09:30'})
    elif esito == 'preventivo':
        out.append({'testo': 'Telefonare per sapere se ha ricevuto e letto il preventivo', 'data': piu(2), 'ora': '10:00'})
    elif esito == 'assemblea':
        out.append({'testo': 'Richiamare per l’esito dell’assemblea', 'data': piu(1), 'ora': '10:00'})
    else:
        out.append({'testo': 'Risentire il cliente se non ha risposto al recap', 'data': piu(3), 'ora': '10:00'})
    for a in appuntamenti or []:
        try:
            g = datetime.date.fromisoformat(a.get('data') or '')
        except ValueError:
            continue
        prima = g - datetime.timedelta(days=1)
        if prima > oggi:
            out.append({'testo': 'Confermare l’appuntamento di domani: %s' % (a.get('titolo') or ''), 'data': prima.isoformat(), 'ora': '17:00'})
    if esito == 'appuntamento':
        out.append({'testo': 'Chiedere 2–5 nominativi di colleghi', 'data': '', 'ora': ''})
    return out


def _dt(data, ora):
    try:
        return datetime.datetime.fromisoformat('%sT%s' % (data, ora or '10:00'))
    except ValueError:
        return None


def ics(appuntamenti, organizzatore='vgdvignola@gmail.com'):
    """invito calendario con tutti gli appuntamenti (ora locale di Roma)"""
    righe = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//VinS//Chiusura nota//IT', 'METHOD:PUBLISH']
    adesso = datetime.datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
    for i, a in enumerate(appuntamenti or []):
        ini = _dt(a.get('data'), a.get('ora'))
        if not ini:
            continue
        fine = ini + datetime.timedelta(minutes=int(a.get('durata') or 60))
        righe += ['BEGIN:VEVENT', 'UID:vins-%s-%d@realized-service' % (adesso, i), 'DTSTAMP:' + adesso,
                  'DTSTART;TZID=Europe/Rome:' + ini.strftime('%Y%m%dT%H%M%S'), 'DTEND;TZID=Europe/Rome:' + fine.strftime('%Y%m%dT%H%M%S'),
                  'SUMMARY:' + _esc(a.get('titolo') or 'Appuntamento Realized S.r.l.'), 'LOCATION:' + _esc(a.get('luogo') or ''),
                  'ORGANIZER;CN=Vincenzo Vignola:mailto:' + organizzatore, 'END:VEVENT']
    righe.append('END:VCALENDAR')
    return '\r\n'.join(righe) + '\r\n'


def _esc(s):
    return str(s).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def link_google(a):
    ini = _dt(a.get('data'), a.get('ora'))
    if not ini:
        return ''
    fine = ini + datetime.timedelta(minutes=int(a.get('durata') or 60))
    q = {'action': 'TEMPLATE', 'text': a.get('titolo') or 'Appuntamento Realized S.r.l.',
         'dates': ini.strftime('%Y%m%dT%H%M%S') + '/' + fine.strftime('%Y%m%dT%H%M%S'), 'ctz': 'Europe/Rome',
         'location': a.get('luogo') or ''}
    return 'https://calendar.google.com/calendar/render?' + urllib.parse.urlencode(q)
