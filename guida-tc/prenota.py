"""Pagina dell'appuntamento per il cliente (beta, v1.167.0, 04/10/2026).

Un link personale (token casuale) nel messaggio di conferma e nei solleciti: il cliente vede il suo appuntamento
e può Confermare, Scegliere un altro orario (fra quelli liberi dell'agenda) o Disdire indicando il motivo.
Ogni scelta arriva a Vincenzo come avviso: lo spostamento in agenda lo approva sempre lui.

Gira su una porta separata (9960) che serve SOLO queste pagine: nessun dato della dashboard è raggiungibile da qui.
Modulo puro per l'HTML; il server passa i dati.
"""
import html

STILE = """
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f4f6fb;color:#1f2a44}
.c{max-width:520px;margin:0 auto;padding:20px 16px 40px}
.t{background:#1D3F8F;color:#fff;border-radius:16px;padding:20px;margin-bottom:16px}
.t small{color:#F5E84B;font-weight:700;letter-spacing:.4px;text-transform:uppercase;font-size:12px}
.t h1{font-size:22px;margin:6px 0 10px}.t p{margin:4px 0;font-size:16px}
.t a{color:#F5E84B}
.s{background:#fff;border-radius:14px;padding:16px;margin-bottom:14px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.s h2{font-size:17px;margin:0 0 10px}
button,.b{display:block;width:100%;padding:14px;border-radius:12px;border:0;font-size:16px;font-weight:700;cursor:pointer;margin:8px 0;text-align:center}
.ok{background:#159c62;color:#fff}.sp{background:#e8f1fb;color:#1D3F8F}.no{background:#fff;color:#c0392b;border:2px solid #f3c6c0}
.sl{display:flex;flex-direction:column;gap:6px}.sl label{display:flex;gap:10px;align-items:center;padding:12px;border:2px solid #e3e8f2;border-radius:12px;font-size:16px}
.sl input{width:20px;height:20px}textarea{width:100%;min-height:80px;border-radius:12px;border:2px solid #e3e8f2;padding:10px;font-size:15px;font-family:inherit}
.f{font-size:13px;color:#7b8599;text-align:center;margin-top:20px}.esito{font-size:18px;text-align:center;padding:30px 10px}
"""


def _e(s):
    return html.escape(str(s or ''))


def pagina(d):
    """d: nome, titolo, giorno, ora, indirizzo, maps, calendario, stato, slots [(iso, etichetta)], token, esito"""
    corpo = ''
    if d.get('esito'):
        corpo = '<div class="s esito">%s</div>' % _e(d['esito'])
    elif d.get('stato') in ('annullato', 'disdetta'):
        corpo = '<div class="s esito">Questo appuntamento è stato disdetto. Se vuole fissarne un altro, risponda al messaggio WhatsApp.</div>'
    else:
        slots = ''.join('<label><input type="radio" name="slot" value="%s"> %s</label>' % (_e(v), _e(t)) for v, t in d.get('slots') or [])
        corpo = '''
<form method="post" class="s"><input type="hidden" name="azione" value="confermo">
  <h2>%s</h2><button class="ok">✅ Confermo</button></form>
<form method="post" class="s"><input type="hidden" name="azione" value="scegli">
  <h2>🔁 Preferisco un altro orario</h2>
  <div class="sl">%s</div>
  <textarea name="motivo" placeholder="Motivo o preferenze (facoltativo)"></textarea>
  <button class="sp">Proponi questo orario</button></form>
<form method="post" class="s"><input type="hidden" name="azione" value="disdico">
  <h2>❌ Devo disdire</h2>
  <textarea name="motivo" placeholder="Motivo (facoltativo)"></textarea>
  <button class="no">Disdico l’appuntamento</button></form>''' % (
            'Già confermato, grazie!' if d.get('stato') == 'confermato' else 'Ci sarà?',
            slots or '<p>Nessun orario libero nei prossimi giorni: scriva nel motivo quando le è comodo.</p>')
    return '''<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Il suo appuntamento</title><meta name="robots" content="noindex"><style>%s</style></head><body><div class="c">
<div class="t"><small>Appuntamento</small><h1>%s</h1><p>📅 %s alle %s</p>%s%s%s</div>%s
<div class="f">Arch. Vincenzo Vignola — Tecnico Commerciale Realized S.r.l.<br>Ogni scelta arriva direttamente a me.</div>
</div></body></html>''' % (STILE, _e(d.get('titolo')), _e(d.get('giorno')), _e(d.get('ora')),
                            ('<p>📍 %s</p>' % _e(d['indirizzo'])) if d.get('indirizzo') else '',
                            ('<p><a href="%s">Indicazioni su Google Maps</a></p>' % _e(d['maps'])) if d.get('maps') else '',
                            ('<p><a href="%s">Aggiungi al calendario</a></p>' % _e(d['calendario'])) if d.get('calendario') else '',
                            corpo)


def non_trovata():
    return '<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>%s</style></head>' \
           '<body><div class="c"><div class="s esito">Link non valido o scaduto.</div></div></body></html>' % STILE


def pagina_auto(giorni, salvato=False):
    """modulo della disponibilità della macchina (v1.168.0): per ogni giorno mattina e pomeriggio, disponibile / non disponibile.
    giorni: [(iso, etichetta, {'mattina': 'aperta'|'chiusa'|'', 'pomeriggio': ...})]"""
    def scelta(iso, f, st):
        nome = '☀️ Mattina' if f == 'mattina' else '🌇 Pomeriggio'
        return ('<label style="flex:1;border:2px solid #e3e8f2;border-radius:12px;padding:10px;font-size:15px">%s<br>'
                '<select name="%s_%s" style="width:100%%;font-size:16px;margin-top:6px;padding:6px">'
                '<option value="">—</option><option value="aperta" %s>🚗 disponibile</option>'
                '<option value="chiusa" %s>⛔ non disponibile</option></select></label>'
                % (nome, _e(iso), f, 'selected' if st.get(f) == 'aperta' else '', 'selected' if st.get(f) == 'chiusa' else ''))
    righe = ''.join('<div class="s" style="padding:12px"><b>%s</b><div style="display:flex;gap:8px;margin-top:8px">%s%s</div></div>'
                    % (_e(et), scelta(iso, 'mattina', st), scelta(iso, 'pomeriggio', st)) for iso, et, st in giorni)
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Disponibilità della macchina</title><meta name="robots" content="noindex"><style>%s</style></head><body><div class="c">'
            '<div class="t"><small>Macchina</small><h1>Quando è disponibile?</h1><p>Per ogni giorno segna mattina e pomeriggio. '
            'Gli appuntamenti fuori Napoli si fissano solo quando la macchina c’è.</p></div>%s<form method="post">%s'
            '<button class="ok">💾 Salva</button></form><div class="f">VinS · disponibilità della macchina</div></div></body></html>'
            % (STILE, '<div class="s esito">Salvato, grazie!</div>' if salvato else '', righe))



def pagina_telefonata(d):
    """d: nome, telefono, slots [(iso, giorno, ora)], esito"""
    if d.get('esito'):
        corpo = '<div class="s esito">%s</div>' % _e(d['esito'])
    else:
        giorni = {}
        for iso, g, o in d.get('slots') or []:
            giorni.setdefault(g, []).append((iso, o))
        sl = ''.join('<div class="s" style="padding:12px"><b>%s</b><div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">%s</div></div>' % (
            _e(g), ''.join('<label style="border:2px solid #e3e8f2;border-radius:10px;padding:8px 10px;font-size:15px">'
                           '<input type="radio" name="slot" value="%s" required> %s</label>' % (_e(i), _e(o)) for i, o in v))
            for g, v in giorni.items()) or '<div class="s">Nessun orario libero nei prossimi giorni: risponda al messaggio WhatsApp.</div>'
        corpo = ('<form method="post">%s<div class="s"><h2>Di cosa vuole parlare?</h2><textarea name="argomento" placeholder="Argomento (facoltativo)"></textarea>'
                 '<h2 style="margin-top:12px">Numero da chiamare</h2><input name="numero" value="%s" style="width:100%%;font-size:16px;padding:10px;border-radius:12px;border:2px solid #e3e8f2">'
                 '<button class="ok">📞 Fissa la telefonata</button></div></form>' % (sl, _e(d.get('telefono'))))
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Fissa una telefonata</title><meta name="robots" content="noindex"><style>%s</style></head><body><div class="c">'
            '<div class="t"><small>Telefonata</small><h1>Buongiorno %s</h1><p>Scelga quando preferisce che la chiami: la telefonata dura circa 15 minuti.</p></div>'
            '%s<div class="f">Arch. Vincenzo Vignola — Tecnico Commerciale Realized S.r.l.</div></div></body></html>' % (STILE, _e(d.get('nome')), corpo))



MESI_IT = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
STATI_AUTO = [('vincenzo', '🚗 Vincenzo'), ('tiziana', '👩 Tiziana'), ('libera', '✅ Libera')]


def _colore_giorno(st):
    m, q = st.get('mattina'), st.get('pomeriggio')
    if m == q == 'tiziana':
        return 'tiz'                      # giornata di Tiziana
    if m in ('vincenzo', 'libera') and q in ('vincenzo', 'libera'):
        return 'vin'                      # macchina disponibile tutto il giorno
    return 'mix'                          # mezza giornata: da guardare


COLORI = {'tiz': ('#fde8e6', '#e57368', '👩 Tiziana'), 'vin': ('#e3f6ec', '#159c62', '🚗 Disponibile'), 'mix': ('#fff4dc', '#e0a020', '½ Mezza giornata')}


def pagina_auto_mese(anno, mese, giorni, prec, succ, salvato=False, vai=''):
    """v1.173.0 — calendario della macchina e delle giornate di Tiziana, mese per mese fino al 2030.
    Colpo d'occhio: mini-calendario colorato (rosso Tiziana, verde disponibile, giallo mezza giornata).
    Per ogni giorno: mattina/pomeriggio, farmacia di destinazione (indirizzo + link Maps) e nota.
    giorni: [(iso, etichetta, {'mattina','pomeriggio','nota','indirizzo','base'}, weekend)]"""
    import urllib.parse as up

    def sel(iso, f, st):
        v = st.get(f) or ''
        return ('<label style="flex:1;font-size:13px;color:#5b6680">%s<select name="%s_%s" style="width:100%%;font-size:15px;padding:6px;margin-top:4px;'
                'border-radius:10px;border:2px solid #e3e8f2;background:#fff">%s</select></label>' % (
                    '☀️ Mattina' if f == 'mattina' else '🌇 Pomeriggio', _e(iso), f,
                    ''.join('<option value="%s"%s>%s</option>' % (k, ' selected' if k == v else '', n) for k, n in STATI_AUTO)))
    import datetime as _dt
    primo = _dt.date(anno, mese, 1)
    celle = ['<div></div>'] * primo.weekday()
    for iso, et, st, fest in giorni:
        fondo, bordo, _ = COLORI[_colore_giorno(st)]
        celle.append('<a href="#g%s" style="display:block;text-align:center;padding:8px 0;border-radius:10px;background:%s;border:2px solid %s;'
                     'color:#1f2a44;text-decoration:none;font-weight:700">%d%s</a>' % (iso, fondo, bordo, int(iso[8:]), '<br><small>💊</small>' if st.get('indirizzo') else ''))
    mini = ('<div class="s"><div style="display:grid;grid-template-columns:repeat(7,1fr);gap:4px;font-size:12px;text-align:center;color:#7b8599;margin-bottom:4px">'
            + ''.join('<div>%s</div>' % g for g in ('lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom')) + '</div>'
            '<div style="display:grid;grid-template-columns:repeat(7,1fr);gap:4px">%s</div>'
            '<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px;font-size:13px">%s</div></div>' % (
                ''.join(celle), ''.join('<span><i style="display:inline-block;width:12px;height:12px;border-radius:3px;background:%s;border:2px solid %s"></i> %s</span>' % c for c in COLORI.values())))
    nav = ('<div style="display:flex;align-items:center;gap:8px;margin-bottom:14px">'
           '%s<b style="flex:1;text-align:center;font-size:20px;text-transform:capitalize">%s %d</b>%s</div>' % (
               ('<a class="b sp" style="width:auto;margin:0;padding:10px 16px;text-decoration:none" href="?m=%s">‹</a>' % prec) if prec else '<span style="width:52px"></span>',
               MESI_IT[mese - 1], anno,
               ('<a class="b sp" style="width:auto;margin:0;padding:10px 16px;text-decoration:none" href="?m=%s">›</a>' % succ) if succ else '<span style="width:52px"></span>'))
    inp = 'style="width:100%;margin-top:8px;padding:8px;font-size:14px;border-radius:10px;border:2px solid #e3e8f2"'
    righe = ''
    for iso, et, st, fest in giorni:
        fondo, bordo, nome = COLORI[_colore_giorno(st)]
        maps = ('<a href="https://www.google.com/maps/search/?api=1&query=%s" target="_blank" style="font-size:13px">🗺 Apri in Maps</a>'
                % up.quote(st['indirizzo'])) if st.get('indirizzo') else ''
        libera = st.get('mattina') == st.get('pomeriggio') == 'libera'
        tasto = ('<button name="%s" value="%s" style="float:right;width:auto;margin:-2px 0 0 8px;padding:8px 12px;font-size:14px;border-radius:10px;%s">%s</button>'
                 % ('ripristina' if libera else 'libera', iso,
                    'background:#fff;color:#1D3F8F;border:2px solid #cfe3f7' if libera else 'background:#159c62;color:#fff',
                    '↩ Ripristina' if libera else '🔓 Libera la macchina'))
        righe += ('<div class="s" id="g%s" style="padding:12px;background:%s;border-left:6px solid %s">%s<b>%s</b> <small style="color:%s;font-weight:700">%s</small>'
                  '<div style="display:flex;gap:8px;margin-top:8px">%s%s</div>'
                  '<input name="%s_indirizzo" value="%s" placeholder="💊 Farmacia di Tiziana: indirizzo" %s>%s'
                  '<input name="%s_nota" value="%s" placeholder="📝 Nota del giorno" %s></div>' % (
                      iso, fondo, bordo, tasto, _e(et), bordo, nome, sel(iso, 'mattina', st), sel(iso, 'pomeriggio', st),
                      _e(iso), _e(st.get('indirizzo')), inp, maps, _e(iso), _e(st.get('nota')), inp))
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Macchina e giornate di Tiziana</title><meta name="robots" content="noindex"><style>%s</style></head><body><div class="c">'
            '<div class="t"><small>Macchina · giornate di Tiziana</small><h1>Chi ha la macchina?</h1><p>Di base lunedì, martedì, giovedì e venerdì sono giornate di Tiziana; '
            'il mercoledì la macchina è di Vincenzo. Per ogni giorno puoi cambiare mattina o pomeriggio, segnare la farmacia dove lavora Tiziana e una nota.</p></div>'
            '%s%s%s<form method="post"><input type="hidden" name="m" value="%04d-%02d"><button type="submit" style="display:none" aria-hidden="true"></button>%s<button class="ok">💾 Salva %s</button></form>%s'
            '<div class="f">VinS · macchina e giornate di Tiziana</div></div>%s</body></html>'
            % (STILE, nav, '<div class="s esito">Salvato, grazie!</div>' if salvato else '', mini, anno, mese, righe, MESI_IT[mese - 1], nav,
               ('<script>var e=document.getElementById("g%s");if(e)e.scrollIntoView();</script>' % _e(vai)) if vai else ''))
