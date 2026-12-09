"""v1.178.0 — Schede grafiche (immagine 1080×1350) per WhatsApp e Telegram, decisione di Vincenzo 04/10/2026.

Prime schede: 1) appuntamento (conferma e recap ai clienti), 3) «come restiamo» (recap dopo l'incontro),
8) avviso 30′ a Vincenzo su Telegram. Solleciti e famiglia/amici (rubrica VgdV): solo testo.
Logo Realized in testata, ritratto e recapiti di Vincenzo nel piede. Regole grafiche: regole-funnel.md (## generale).
Rendering in locale con Chrome headless: i dati dei clienti non escono dal Mac.
"""
import datetime
import hashlib
import html
import os
import subprocess
import tempfile
import time

BASE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(BASE, 'schede-asset')
CARTELLA = os.path.join(BASE, 'dati', 'schede-grafiche')
CHROME = __import__('piattaforma').CHROME
W, H = 1080, 1350

PIEDE = {'nome': 'Arch. Vincenzo Vignola', 'ruolo': '', 'tel': '[cellulare]',
         'mail': 'vgdvignola@gmail.com', 'sede': 'Realized S.r.l. · Via Santa Lucia 93, 80132 Napoli'}

STILE = """*{box-sizing:border-box}html,body{margin:0;width:1080px;height:1350px;overflow:hidden}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#1f2a44;background:#fff;display:flex;flex-direction:column}
.testa{background:#F5E84B;padding:44px 52px;display:flex;align-items:center;justify-content:space-between}
.testa.blu{background:#1D3F8F}.testa img{height:100px}.testa.blu img{background:#F5E84B;border-radius:14px;padding:8px 12px}
.tipo{background:#1D3F8F;color:#F5E84B;font-weight:800;font-size:30px;letter-spacing:2px;text-transform:uppercase;padding:14px 26px;border-radius:40px}
.testa.blu .tipo{background:#F5E84B;color:#1D3F8F}
.corpo{flex:1;padding:52px 56px 30px;display:flex;flex-direction:column;gap:30px}
.saluto{font-size:38px;color:#5b6680}.tit{font-size:62px;font-weight:800;color:#1D3F8F;line-height:1.1}
.data{display:flex;gap:34px;align-items:center;background:#f4f6fb;border-radius:36px;padding:28px 34px}
.cal{width:150px;text-align:center;border-radius:26px;overflow:hidden;border:5px solid #1D3F8F;flex:none}
.cal b{display:block;background:#1D3F8F;color:#fff;font-size:30px;padding:6px 0;text-transform:uppercase}
.cal.ora{width:220px}.cal.ora span{font-size:52px}.cal span{display:block;font-size:56px;font-weight:800;color:#1D3F8F;padding:6px 0}
.data p{margin:0;font-size:38px}.data p:first-child{font-weight:800;font-size:44px}
.info{font-size:36px;display:flex;flex-direction:column;gap:16px;line-height:1.3}
.ok{background:#159c62;color:#fff;border-radius:26px;padding:24px;text-align:center;font-weight:800;font-size:40px;margin-top:auto}
.passi{display:flex;flex-direction:column;gap:22px;font-size:38px;line-height:1.3}.passi div{display:flex;gap:22px;align-items:flex-start}
.passi span{background:#1D3F8F;color:#fff;border-radius:50%;width:60px;height:60px;flex:none;text-align:center;font-weight:800;font-size:32px;line-height:60px}
.piede{display:flex;align-items:center;gap:28px;border-top:3px solid #e3e8f2;padding:30px 48px}
.piede img{width:140px;height:140px;border-radius:50%;flex:none}.piede p{margin:0;font-size:28px;line-height:1.4}.piede p b{font-size:34px;color:#1D3F8F}"""


def _e(s):
    return html.escape(str(s or ''))


def _img(nome):
    return 'file://' + os.path.join(ASSET, nome)


def _piede(vgdv=False):
    if vgdv:
        return ('<div class="piede"><img src="%s"><p><b>VgdV</b> · la tua segretaria<br>Dopo l’impegno: nota vocale + prossimo passo con la data</p></div>'
                % _img('ritratto-vignola.png'))
    p = PIEDE
    return ('<div class="piede"><img src="%s"><p><b>%s</b> · %s<br>📞 %s · %s<br>📍 %s</p></div>'
            % (_img('ritratto-vignola.png'), _e(p['nome']), _e(p['ruolo']), _e(p['tel']), _e(p['mail']), _e(p['sede'])))


def _testa(tipo, blu=False):
    return '<div class="testa%s"><img src="%s"><span class="tipo">%s</span></div>' % (' blu' if blu else '', _img('logo.png'), _e(tipo))


def _cal(iso, sopra=None, sotto=None, cls=''):
    try:
        g = datetime.date.fromisoformat((iso or '')[:10])
        sopra = sopra or ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom'][g.weekday()]
        sotto = sotto or str(g.day)
    except ValueError:
        pass
    return '<div class="cal %s"><b>%s</b><span>%s</span></div>' % (cls, _e(sopra or ''), _e(sotto or ''))


def _pagina(corpo, h=H):
    return '<!doctype html><html><head><meta charset="utf-8"><style>%s html,body{height:%dpx}</style></head><body>%s</body></html>' % (STILE, h, corpo)


def html_appuntamento(d):
    """d: nome, titolo, iso, giorno (per esteso), ora, durata, indirizzo, con [nomi], portare, etichetta, azione"""
    info = ''.join('<div>%s</div>' % x for x in (
        ('📍 ' + _e(d['indirizzo'])) if d.get('indirizzo') else '',
        ('👥 Con: ' + _e(', '.join(d['con']))) if d.get('con') else '',
        ('📎 Utile avere: ' + _e(d['portare'])) if d.get('portare') else '') if x)
    return _pagina('%s<div class="corpo"><div class="saluto">Buongiorno %s,</div><div class="tit">%s</div>'
                   '<div class="data">%s<div><p>%s</p><p>ore %s%s</p></div></div><div class="info">%s</div>%s</div>%s'
                   % (_testa(d.get('etichetta') or 'Appuntamento'), _e(d.get('nome')), _e(d.get('titolo')), _cal(d.get('iso')),
                      _e(d.get('giorno')), _e(d.get('ora')), (' · circa %s' % _e(d['durata'])) if d.get('durata') else '', info,
                      ('<div class="ok">%s</div>' % _e(d['azione'])) if d.get('azione') else '', _piede()))


def html_cta(d):
    """d: nome, passi [(testo, quando)], trattato"""
    passi = ''.join('<div><span>%d</span><p style="margin:0">%s%s</p></div>' % (i + 1, _e(t), (' — <b>%s</b>' % _e(g)) if g else '')
                    for i, (t, g) in enumerate(d.get('passi') or []))
    return _pagina('%s<div class="corpo"><div class="saluto">Buongiorno %s, grazie per l’incontro.</div><div class="tit">Prossimi passi</div>'
                   '<div class="passi">%s</div>%s</div>%s'
                   % (_testa('Come restiamo'), _e(d.get('nome')), passi,
                      ('<div class="info"><div>✅ %s</div></div>' % _e(d['trattato'])) if d.get('trattato') else '', _piede()))


def html_avviso(d):
    """d: minuti, titolo, ora, luogo, tragitto, telefono, nota, ultima, stato"""
    info = ''.join('<div>%s</div>' % x for x in (
        ('☎️ ' + _e(d['telefono'])) if d.get('telefono') else '', ('📝 ' + _e(d['nota'][:160])) if d.get('nota') else '',
        ('🗂 Ultima nota: ' + _e(d['ultima'][:160])) if d.get('ultima') else '', _e(d.get('stato') or '')) if x)
    return _pagina('%s<div class="corpo"><div class="tit">%s</div><div class="data">%s<div><p>%s</p><p>%s</p></div></div>'
                   '<div class="info">%s</div></div>%s'
                   % (_testa('Tra %s minuti' % d.get('minuti', 30), blu=True), _e(d.get('titolo')), _cal('', 'Oggi', d.get('ora'), 'ora'),
                      _e(d.get('luogo') or 'Luogo da indicare'), _e(d.get('tragitto') or ''), info, _piede(vgdv=True)), 1080)


def html_copertina(d):
    """v3.5 — copertina dei messaggi WhatsApp/Telegram: titolo, 3 punti con icona, riquadro offerta, invito, piede con ritratto"""
    punti = ''.join('<div><span>%s</span>%s</div>' % (_e(p[0]), _e(p[1:].strip())) if p and not p[0].isalnum() else '<div><span>✓</span>%s</div>' % _e(p)
                    for p in (d.get('punti') or [])[:3] if p)
    offerta = ('<div style="background:#F5E84B;color:#1D3F8F;border-radius:26px;padding:26px 30px;font-size:38px;font-weight:800;line-height:1.25">%s</div>' % _e(d['offerta'])) if d.get('offerta') else ''
    invito = ('<div class="ok" style="background:#1D3F8F">%s</div>' % _e(d['invito'])) if d.get('invito') else ''
    corpo = ('<div class="testa"><img src="%s"><span class="tipo">%s</span></div><div class="corpo"><div class="tit">%s</div>'
             '<div class="passi">%s</div>%s%s</div>%s') % (_img('logo.png'), _e(d.get('occhiello') or ''), _e(d.get('titolo')), punti, offerta, invito, _piede())
    return _pagina(corpo)


def png(contenuto, h=None):
    h_px = h or (1080 if 'html,body{height:1080px}' in contenuto else H)
    """HTML → PNG 1080×1350 con Chrome headless (cache per contenuto). None se non riesce."""
    os.makedirs(CARTELLA, exist_ok=True)
    h = hashlib.sha1(contenuto.encode('utf-8')).hexdigest()[:16]
    out = os.path.join(CARTELLA, h + '.png')
    if os.path.isfile(out) and os.path.getsize(out) > 0:
        return out
    if not os.path.isfile(CHROME):
        return None
    sorgente = os.path.join(CARTELLA, h + '.html')
    with open(sorgente, 'w', encoding='utf-8') as f:
        f.write(contenuto)
    prof = tempfile.mkdtemp(prefix='vins-scheda-')
    if True:
        pr = subprocess.Popen([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                               '--user-data-dir=' + prof, '--screenshot=' + out, '--window-size=%d,%d' % (W, h_px), 'file://' + sorgente],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fine = time.time() + 40
        while time.time() < fine and pr.poll() is None:
            if os.path.isfile(out) and os.path.getsize(out) > 0:
                time.sleep(0.6)
                break
            time.sleep(0.3)
        if pr.poll() is None:
            pr.kill()
            try:
                pr.wait(5)
            except Exception:
                pass
    import shutil
    shutil.rmtree(prof, ignore_errors=True)
    try:
        os.remove(sorgente)
    except OSError:
        pass
    return out if os.path.isfile(out) and os.path.getsize(out) > 0 else None


def pulisci(giorni=30):
    if not os.path.isdir(CARTELLA):
        return
    limite = time.time() - giorni * 86400
    for n in os.listdir(CARTELLA):
        p = os.path.join(CARTELLA, n)
        if os.path.getmtime(p) < limite:
            os.remove(p)
