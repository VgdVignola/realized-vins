"""Scheda richiesta del CORNER fisico Realized S.r.l.  — v3.27.0 (16/10/2026, richiesta di Vincenzo).

Una sola pagina A4 nello stile dei materiali (cartellina A3, mail «Realized Group»): logo, blu #002D72, giallo #F7EA48,
icone ufficiali dei servizi. Due usi:
  - VUOTA: da stampare e compilare a penna quando VinS non c'è (html_scheda(None));
  - COMPILATA: dal modulo in VinS, con le foto in una seconda pagina, poi PDF da girare all'area (mail .eml con allegato,
    che si apre in Mail/Outlook come bozza: non parte niente da solo).
Parte pura: riceve dati e percorsi, non legge la configurazione del server.
"""
import base64, datetime, html, io, os, re, shutil, subprocess, tempfile, time
from email.message import EmailMessage

QUI = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(QUI, 'corner-asset')
CHROME = __import__('piattaforma').CHROME
BLU, GIA = '#002D72', '#F7EA48'
TC = dict(nome='Arch. Vincenzo Vignola', ruolo='Tecnico Commerciale · Area ', tel='377 961 0657',
          mail='vgdvignola@gmail.com', sede='Via Santa Lucia 93-95 · 80132 Napoli')

RUOLI = [('proprietario', 'Proprietario'), ('inquilino', 'Inquilino'), ('amministratore', 'Amministratore'),
         ('consigliere', 'Consigliere'), ('tecnico', 'Tecnico / professionista'), ('commerciante', 'Negozio / ufficio'), ('altro', 'Altro')]
IMMOBILI = [('condominio', 'Condominio'), ('casa', 'Casa singola'), ('negozio', 'Negozio / ufficio'), ('storico', 'Edificio storico / vincolato')]
SERVIZI = [('facciata', 'Facciata e intonaci', '1_faciate'), ('balconi', 'Balconi e frontalini', '1_balconi-blu'),
           ('cornicioni', 'Cornicioni', '2_cornicioni'), ('tetto', 'Tetto e coperture', '14_tetto'),
           ('terrazzo', 'Terrazzi e infiltrazioni', '2_impermeabilizzazione-terrazzi'), ('pluviali', 'Pluviali e grondaie', '2_grondaie-e-pluviali'),
           ('volatili', 'Dissuasori volatili', '4_dissuasori-volatili-blu'), ('vetrate', 'Pulizia vetrate', '5_vetri-blu'),
           ('restauro', 'Restauro / beni culturali', '3_luoghi-pubblici-blu-1'), ('pittura', 'Tinteggiatura', '15_tinteggiatura'),
           ('veranda', 'Veranda', '2_edifici-blu'), ('parapetti', 'Parapetti e ringhiere', '9_parapetti-e-ringhiere')]   # 12: due righe piene
VERSIONE = 'v1.4 · Ott 2026'   # v1.4: 12° servizio «Parapetti e ringhiere»
#   # v1.3: consensi commerciali validi 24 mesi
#   # v1.2 (16/10/2026): retro con informativa privacy e consensi mail / cellulare (M-PRIV-01 v1.2.0)
# v1.1 (16/10/2026): veranda, «Altro (specificare)» nel punto 3, versione in testata
DA_QUANDO = [('meno1', 'meno di 1 mese'), ('1-6', '1–6 mesi'), ('oltre6', 'oltre 6 mesi')]
DECIDE = [('io', 'Io'), ('assemblea', 'Assemblea'), ('amministratore', 'Amministratore')]
QUANDO = [('subito', 'Subito'), ('3mesi', 'Entro 3 mesi'), ('anno', 'Entro l’anno'), ('info', 'Mi informo')]
CANALI = [('telefono', 'Telefono'), ('whatsapp', 'WhatsApp'), ('mail', 'Mail')]
FASCE = [('mattina', 'Mattina'), ('pomeriggio', 'Pomeriggio')]
PRIORITA = {'A': 'A · richiamare in giornata', 'B': 'B · entro 2 giorni', 'C': 'C · entro la settimana'}


def priorita(s):
    """A: urgenza o «decido io» + subito; B: assemblea/amministratore o entro 3 mesi; C: il resto"""
    if s.get('urgenza') or (s.get('decide') == 'io' and s.get('quando') == 'subito'):
        return 'A'
    if s.get('decide') in ('assemblea', 'amministratore') or s.get('quando') in ('subito', '3mesi') or s.get('sopralluogo'):
        return 'B'
    return 'C'


def _img(nome, mime=None):
    p = os.path.join(ASSET, nome)
    if not os.path.exists(p):
        return ''
    mime = mime or ('image/svg+xml' if p.endswith('.svg') else 'image/png')
    return 'data:%s;base64,%s' % (mime, base64.b64encode(open(p, 'rb').read()).decode())


def _qr(dati):
    try:
        import qrcode, qrcode.image.svg
        q = qrcode.QRCode(border=0); q.add_data(dati)
        b = io.BytesIO(); q.make_image(image_factory=qrcode.image.svg.SvgPathImage).save(b)
        s = b.getvalue().decode(); return s[s.find('<svg'):]
    except Exception:
        return ''


def _foto_uri(p, lato=1100):
    from PIL import Image, ImageOps
    with Image.open(p) as im:
        im = ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((lato, lato))
        b = io.BytesIO(); im.save(b, 'JPEG', quality=82)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


CSS = """@page{size:A4;margin:0}*{box-sizing:border-box}
body{margin:0;font-family:'Avenir Next','Helvetica Neue',Arial,sans-serif;color:#0b1b3a;font-size:9.4pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pag{width:210mm;height:297mm;padding:8mm 11mm 0;position:relative;overflow:hidden;break-after:page}.pag:last-child{break-after:auto}
.testa{display:flex;align-items:center;justify-content:space-between;background:%(B)s;color:#fff;margin:-9mm -11mm 0;padding:5mm 11mm 4mm}
.testa img{height:11mm;background:%(G)s;border-radius:2mm;padding:1.6mm 3mm}.testa h1{margin:0;font-size:15pt;text-align:right;line-height:1.1}.testa h1 small{display:block;font-size:8.5pt;color:%(G)s;font-weight:600}
.fascia{background:%(G)s;margin:0 -11mm 2.2mm;padding:2mm 11mm;display:flex;justify-content:space-between;font-weight:700;color:%(B)s;font-size:9pt}
.blocco{border:.35mm solid #c9d3e6;border-radius:2.5mm;padding:1.6mm 3mm;margin-bottom:1.6mm}.blocco h2{margin:0 0 1.4mm;font-size:9.6pt;color:%(B)s}
.blocco h2 b{display:inline-block;background:%(B)s;color:%(G)s;border-radius:50%%;width:5mm;height:5mm;text-align:center;line-height:5mm;font-size:8pt;margin-right:1.5mm}
.riga{display:flex;gap:3mm;align-items:flex-end;margin:.9mm 0}.riga label{white-space:nowrap;font-size:8.6pt;color:#3b4559}
.linea{flex:1;border-bottom:.3mm solid #8a96ad;min-height:5.2mm;font-size:10pt;font-weight:600;color:#0b1b3a;padding:0 1mm;font-family:'Segoe Print','Bradley Hand',cursive}
.compilata .linea{font-family:inherit}
.box{display:inline-block;width:3.6mm;height:3.6mm;border:.35mm solid %(B)s;border-radius:.7mm;vertical-align:-0.6mm;margin-right:1mm;text-align:center;line-height:3mm;font-size:8pt;font-weight:900;color:%(B)s}
.box.si{background:%(G)s}.ops{display:flex;flex-wrap:wrap;gap:1mm 4mm;font-size:8.8pt}
.serv{display:grid;grid-template-columns:repeat(6,1fr);gap:1.2mm}.serv div{border:.3mm solid #dfe5f1;border-radius:2mm;padding:1.2mm;text-align:center;font-size:7.6pt;line-height:1.15}
.serv div.si{background:#fff8c2;border-color:%(B)s}.serv img{width:8mm;height:8mm;display:block;margin:0 auto .5mm}.altro{display:flex;gap:2mm;align-items:flex-end;margin-top:1.4mm;font-size:8.8pt}
.urg{border:.5mm solid #c0392b;background:#fdeceb;border-radius:2mm;padding:1.3mm 2.5mm;margin-top:1.4mm;font-weight:700;color:#c0392b;font-size:8.8pt}
.testo{border:.3mm solid #c9d3e6;border-radius:1.5mm;min-height:12mm;padding:1.5mm 2mm;font-size:9.5pt;white-space:pre-wrap;background:repeating-linear-gradient(transparent,transparent 5.4mm,#e6ebf4 5.4mm,#e6ebf4 5.7mm)}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:2.2mm}.priv{font-size:7.4pt;color:#3b4559;line-height:1.3}
.tc{background:#eef1f6;border:.35mm dashed #7a8496;border-radius:2.5mm;padding:1.8mm 3mm;margin-bottom:2mm;font-size:8.5pt}.tc h2{margin:0 0 1mm;font-size:9pt;color:#3b4559}
.piede{position:absolute;left:0;right:0;bottom:0;background:%(B)s;color:#fff;padding:2.6mm 11mm;display:flex;gap:3mm;align-items:center;font-size:8pt;line-height:1.35}
.piede img.r{width:13mm;height:13mm;border-radius:50%%;background:%(G)s;object-fit:cover}.piede .qr{width:13mm;height:13mm;background:#fff;padding:.8mm;border-radius:1mm}.piede .qr svg{width:100%%;height:100%%}
.piede .emerg{margin-left:auto;text-align:right;color:%(G)s;font-weight:700}
.fotogr{display:grid;grid-template-columns:1fr 1fr;gap:3mm}.fotogr figure{margin:0;border:.3mm solid #c9d3e6;border-radius:2mm;padding:1.5mm}.fotogr img{width:100%%;height:72mm;object-fit:cover;border-radius:1mm}
.fotogr figcaption{font-size:7.5pt;color:#5b6478;margin-top:1mm}""" % dict(B=BLU, G=GIA)


def html_scheda(s=None, foto=None):
    """s=None → scheda VUOTA da stampare; s=dict → scheda compilata (con foto nella seconda pagina)"""
    s = s or {}
    vuota = not s
    e = lambda k: html.escape(str(s.get(k) or ''))
    def box(si): return '<span class="box %s">%s</span>' % ('si' if si else '', '✓' if si else '')
    def ops(lista, k, multi=False):
        val = s.get(k) or ([] if multi else '')
        return '<div class="ops">%s</div>' % ''.join('<span>%s%s</span>' % (box(o in val if multi else o == val), html.escape(t)) for o, t in lista)
    def riga(*campi):
        return '<div class="riga">%s</div>' % ''.join('<label>%s</label><div class="linea" style="flex:%s">%s</div>' % (et, fl, e(k)) for et, k, fl in campi)
    serv = s.get('servizi') or []
    data = s.get('data') or ('' if vuota else datetime.date.today().strftime('%d/%m/%Y'))
    pr = s.get('priorita') or ('' if vuota else priorita(s))
    p1 = """<section class="pag %(cl)s">
<div class="testa"><img src="%(logo)s" alt="Realized S.r.l."><h1>Richiesta di informazioni<small>CORNER Realized S.r.l. · AREA NAPOLI 1</small></h1></div>
<div class="fascia"><span>Scheda n. %(num)s</span><span>Data %(data)s</span><span>Compilata %(modo)s</span><span style="font-weight:400">%(ver)s</span></div>
<div class="blocco"><h2><b>1</b>Chi è</h2>%(r1)s%(r2)s%(rt)s<div class="riga"><label>Lei è:</label>%(ruolo)s</div></div>
<div class="blocco"><h2><b>2</b>Dove si trova l’immobile</h2>%(r3)s<div class="riga"><label>Tipo:</label>%(imm)s</div></div>
<div class="blocco"><h2><b>3</b>Di cosa ha bisogno <small style="font-weight:400;color:#5b6478">(una o più caselle)</small></h2>
 <div class="serv">%(serv)s</div>
 <div class="altro">%(altb)s <b>Altro</b> (specificare):<div class="linea">%(alt)s</div></div><div class="linea" style="margin-top:1.2mm;min-height:4.8mm"></div><div class="urg">%(urg)s C’È UN PERICOLO O UN’URGENZA (calcinacci, infiltrazioni in corso, distacchi)</div></div>
<div class="blocco"><h2><b>4</b>Descriva il problema</h2><div class="testo">%(desc)s</div>
 <div class="riga"><label>Da quanto tempo?</label>%(daq)s<span style="margin-left:auto">%(foto)s Ho delle foto (le mando su WhatsApp)</span></div></div>
<div class="g2"><div class="blocco"><h2><b>5</b>Decisione e tempi</h2><div class="riga"><label>Chi decide:</label>%(dec)s</div>
 <div class="riga"><label>Quando:</label>%(qua)s</div><div class="riga">%(fin)s <b>Mi interessa il finanziamento a tasso 0</b></div></div>
 <div class="blocco"><h2><b>6</b>Come la ricontattiamo</h2><div class="riga"><label>Con:</label>%(can)s</div>
 <div class="riga"><label>Quando:</label>%(fas)s</div><div class="riga">%(sop)s <b>Vorrei un sopralluogo gratuito</b></div></div></div>
<div class="blocco"><h2><b>7</b>Privacy</h2><div class="priv">%(p1)s Acconsento al trattamento dei miei dati da parte di Realized S.r.l. per rispondere a questa richiesta (obbligatorio), secondo l’informativa art. 13 Reg. UE 2016/679 <b>sul retro</b>.<br>
 %(p2)s Acconsento a ricevere informazioni e novità su servizi e finanziamenti (facoltativo: scelga i canali sul retro, punto B).</div>
 <div class="riga"><label>Firma</label><div class="linea">%(firma)s</div></div></div>
<div class="tc"><h2>RISERVATO AL TECNICO COMMERCIALE</h2>%(rtc)s<div class="riga"><label>Priorità:</label><div class="ops">%(pri)s</div>
 <label>Inserita:</label><div class="ops"><span>%(vins)s VinS</span><span>%(alb)s Albert</span></div></div></div>
<div class="piede"><img class="r" src="%(rit)s"><div><b>%(tcn)s</b> · %(tcr)s<br>📞 %(tel)s · ✉️ %(mail)s<br>📍 %(sede)s</div>
 <div class="qr">%(qr)s</div><div class="emerg">🚨 Per qualsiasi emergenza,<br>Realized S.r.l. c’è · Ott 2026</div></div></section>""" % dict(
        cl='' if vuota else 'compilata', logo=_img('realized-logo-blu-trasparente.png'), num=e('numero') or '__________', data=data or '___ / ___ / ______',
        modo='☐ al corner ☐ su VinS' if vuota else ('su VinS da ' + (e('ricevutaDa') or TC['nome'])),
        r1=riga(('Nome e cognome', 'nome', 3), ('Telefono', 'telefono', 2)),
        rt=('<div class="riga"><label>Altri numeri</label><div class="linea">%s</div></div>' % html.escape(' · '.join('%s%s' % (x.get('numero'), (' (' + x['nota'] + ')') if x.get('nota') else '') for x in s.get('telefoni') or []))) if (vuota or s.get('telefoni')) else '',
        r2=riga(('Mail', 'email', 3), ('', 'x', 0)).replace('<label></label><div class="linea" style="flex:0"></div>', '<span style="font-size:8.6pt">%s WhatsApp su questo numero</span>' % box(s.get('whatsappOk'))),
        ruolo=ops(RUOLI, 'ruolo'), r3=riga(('Indirizzo', 'indirizzo', 4), ('Piano / scala', 'piano', 1)), imm=ops(IMMOBILI, 'immobile'),
        serv=''.join('<div class="%s"><img src="%s">%s %s</div>' % ('si' if k in serv else '', _img(ic + '.svg'), box(k in serv), html.escape(t)) for k, t, ic in SERVIZI),
        urg=box(s.get('urgenza')), altb=box(bool(s.get('altro'))), alt=e('altro'), ver=VERSIONE, desc=e('descrizione'), daq=ops(DA_QUANDO, 'daQuando'), foto=box(s.get('haFoto') or bool(foto)),
        dec=ops(DECIDE, 'decide'), qua=ops(QUANDO, 'quando'), fin=box(s.get('finanziamento')), can=ops(CANALI, 'canali', True),
        fas=ops(FASCE, 'fascia'), sop=box(s.get('sopralluogo')), p1=box(s.get('privacy')), p2=box(s.get('marketing')),
        firma='(compilata in VinS con il consenso dell’interessato)' if s.get('privacy') and not vuota else '',
        rtc=riga(('Ricevuta da', 'ricevutaDa', 2), ('Zona', 'zona', 1), ('Prossimo passo e data', 'prossimo', 3)),
        pri=''.join('<span>%s%s</span>' % (box(pr == k), k) for k in 'ABC'), vins=box(not vuota), alb=box(s.get('suAlbert')),
        rit=_img('ritratto-vignola.png'), tcn=TC['nome'], tcr=TC['ruolo'], tel=TC['tel'], mail=TC['mail'], sede=TC['sede'],
        qr=_qr('https://wa.me/393779610657?text=' + __import__('urllib.parse').parse.quote('Ciao, vorrei avere maggiori informazioni riguardo Realized S.r.l. (K)')))   # v2.45.1: QR verso il numero di lavoro
    retro = html_retro(s)
    p2 = ''
    if foto:
        p2 = '<section class="pag compilata"><div class="testa"><img src="%s"><h1>Foto allegate<small>SCHEDA %s · %s</small></h1></div><div style="height:4mm"></div><div class="fotogr">%s</div></section>' % (
            _img('realized-logo-blu-trasparente.png'), e('numero'), e('nome'),
            ''.join('<figure><img src="%s"><figcaption>Foto %d · %s</figcaption></figure>' % (_foto_uri(p), i + 1, html.escape(os.path.basename(p))) for i, p in enumerate(foto[:8])))
    return '<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Scheda corner %s</title><style>%s</style></head><body>%s%s%s</body></html>' % (e('numero'), CSS + CSS_RETRO, p1, retro, p2)


def chrome_pdf(html_file, pdf_file):
    tmp = tempfile.mkdtemp(prefix='vins-corner-')
    if os.path.exists(pdf_file):
        os.remove(pdf_file)
    pr = subprocess.Popen([CHROME, '--headless=new', '--disable-gpu', '--user-data-dir=' + os.path.join(tmp, 'p'), '--no-pdf-header-footer',
                           '--print-to-pdf=' + pdf_file, 'file://' + html_file], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fine = time.time() + 90
    while time.time() < fine and pr.poll() is None:
        if os.path.isfile(pdf_file) and os.path.getsize(pdf_file) > 0:
            time.sleep(1.5); break
        time.sleep(0.3)
    if pr.poll() is None:
        pr.kill()
    shutil.rmtree(tmp, ignore_errors=True)
    return os.path.isfile(pdf_file) and os.path.getsize(pdf_file) > 0


CSS_RETRO = """.rinfo{font-size:8.7pt;line-height:1.45;padding:3mm 4mm!important;color:#1d2a44}.rinfo p{margin:0 0 2mm}
.cons{border:.45mm solid %(B)s;border-radius:2.5mm;padding:3mm 4mm;margin-bottom:3mm}.cons h2{margin:0 0 1.2mm;font-size:9.6pt;color:%(B)s}
.cr{display:grid;grid-template-columns:1fr 26mm 20mm;gap:1mm 3mm;align-items:center;font-size:10pt;padding:2.6mm 0;border-bottom:.25mm solid #e3e8f2}.cr:last-child{border-bottom:0}
.cr small{display:block;color:#5b6478;font-size:7.4pt}.casel{display:grid;grid-template-columns:1.4fr 1fr;gap:3mm;font-size:8.2pt;line-height:1.45;margin-top:4mm}
.casel div{border:.35mm solid %(B)s;border-radius:2mm;padding:2.5mm 3mm}.casel b{color:%(B)s;display:block}""" % dict(B=BLU, G=GIA)


def html_retro(s=None):
    """v1.2 — retro della scheda corner: informativa (struttura dell'informativa ufficiale EA O340248G) e consensi per mail e cellulare"""
    s = s or {}
    vuota = not s
    def box(si): return '<span class="box %s">%s</span>' % ('si' if si else '', '✓' if si else '')
    def sn(k):
        v = s.get(k)
        return '<span>%s SÌ</span>' % box(v is True), '<span>%s NO</span>' % box(v is False)
    m1, m2 = sn('consensoMail'); c1, c2 = sn('consensoCellulare'); n1, n2 = sn('consensoNewsletter')
    info = [
        ('Titolare', 'Realized S.r.l. (vedi casella A). Dati raccolti presso di lei al corner dal personale autorizzato.'),
        ('Dati trattati', 'nome e cognome, telefono e cellulare, e-mail, indirizzo dell’immobile e quanto descritto nella richiesta. Nessun dato particolare o giudiziario; nessuna profilazione.'),
        ('Finalità 1 · Rispondere alla richiesta', 'ricontatto, sopralluogo e preventivo. Base giuridica: misure precontrattuali (art. 6.1.b); conservazione non oltre 6 mesi dall’ultimo rapporto. Necessaria per dar seguito alla richiesta.'),
        ('Finalità 2 · Statistiche aggregate', 'per migliorare i servizi: legittimo interesse (art. 6.1.f), non oltre 6 mesi.'),
        ('Finalità 3 · Comunicazioni commerciali', 'offerte, novità su servizi e finanziamenti, inviti, tramite i canali che sceglie qui sotto (e-mail e/o cellulare: telefonate, SMS, WhatsApp). '
         'Solo con il suo consenso (art. 6.1.a GDPR, art. 130 D.Lgs. 196/2003), facoltativo e revocabile in ogni momento; fino a revoca e comunque non oltre 24 mesi dall’ultimo contatto.'),
        ('Destinatari e trasferimenti', 'persone autorizzate, fornitori nominati responsabili (gestionale, servizi di invio), DPO, autorità per obblighi di legge. Trasferimenti in Paesi UE e in Svizzera (artt. 44 e ss. GDPR). I dati non sono diffusi.'),
        ('Diritti', 'accesso, rettifica, cancellazione, limitazione, portabilità, opposizione anche al marketing diretto (artt. 12–23). Revoca e richieste a privacy@realized-service.com o al DPO, oppure rispondendo «NO» o «CANCELLAMI» a un messaggio. Reclamo al Garante: www.garanteprivacy.it. Durata: come per finalità, +30 giorni per motivi tecnici.'),
    ]
    return """<section class="pag %(cl)s">
<div class="testa"><img src="%(logo)s" alt="Realized S.r.l."><h1>Informativa privacy e consensi<small>CORNER Realized S.r.l. · ART. 13 REG. UE 2016/679</small></h1></div>
<div class="fascia"><span>Scheda n. %(num)s</span><span>Modello M-PRIV-01 v1.2.0 (estratto)</span><span style="font-weight:400">%(ver)s</span></div>
<div class="blocco rinfo">%(info)s</div>
<div class="cons"><h2>A · Consenso al trattamento per rispondere alla richiesta</h2>
 <div class="cr"><div>%(p)s Ho letto l’informativa e acconsento al trattamento dei miei dati per la finalità 1 <small>necessario per ricevere il ricontatto e il preventivo</small></div><div></div><div></div></div></div>
<div class="cons"><h2>B · Consensi alle comunicazioni commerciali <small style="font-weight:400;color:#5b6478">(facoltativi, uno per canale)</small></h2>
 <div class="cr"><div><b>Tramite e-mail</b> <small>offerte e novità all’indirizzo indicato sul fronte · validità 24 mesi</small></div>%(m1)s%(m2)s</div>
 <div class="cr"><div><b>Tramite cellulare</b> <small>telefonate, SMS e WhatsApp al numero indicato sul fronte · validità 24 mesi</small></div>%(c1)s%(c2)s</div>
 <div class="cr"><div><b>Newsletter ed eventi</b> <small>inviti e aggiornamenti periodici · validità 24 mesi</small></div>%(n1)s%(n2)s</div></div>
<div class="g2" style="margin-top:4mm"><div class="riga"><label>Luogo, data e ora</label><div class="linea">%(quando)s</div></div><div class="riga"><label>Firma dell’interessato</label><div class="linea">%(firma)s</div></div></div>
<div class="riga"><label>Raccolta da (persona autorizzata)</label><div class="linea">%(da)s</div></div>
<div class="casel"><div><b>Casella A · Titolare del trattamento</b>Realized S.r.l. · P.IVA 01438360990 · Sede legale Via Turati 29, 20121 Milano · Sede operativa Viale Brigate Partigiane 18 int. 2A, 16129 Genova · N. Verde 800.300.833 · PEC realizedservice@pec.it · privacy@realized-service.com</div>
 <div><b>Casella B · DPO</b>PEC dpo@arubapec.it · Tel. 366 751 8629</div></div>
<div class="piede"><div>Testo ricavato dall’informativa ufficiale Realized S.r.l. «Richiesta informazioni (Potenziali clienti)» Cod. O340248G e dalla Policy privacy V.03/2025 · consensi commerciali validi 24 mesi dall’ultimo contatto · testo da validare con il DPO</div>
 <div class="emerg">M-PRIV-01 · v1.2.0 · Ott 2026</div></div></section>""" % dict(
        cl='' if vuota else 'compilata', logo=_img('realized-logo-blu-trasparente.png'), num=html.escape(str(s.get('numero') or '__________')), ver=VERSIONE,
        info=''.join('<p><b>%s:</b> %s</p>' % (t, x) for t, x in info), p=box(s.get('privacy')),
        m1=m1, m2=m2, c1=c1, c2=c2, n1=n1, n2=n2,
        quando=html.escape(str(s.get('consensoIl') or s.get('data') or '')),
        firma='(raccolta in VinS con il consenso dell’interessato)' if s.get('privacy') and not vuota else '',
        da=html.escape(str(s.get('ricevutaDa') or ('' if vuota else TC['nome']))))


def pdf(percorso, s=None, foto=None):
    h = percorso[:-4] + '.html'
    open(h, 'w', encoding='utf-8').write(html_scheda(s, foto))
    ok = chrome_pdf(h, percorso)
    try: os.remove(h)
    except OSError: pass
    return ok


def eml(percorso, s, pdf_file, a='', cc=''):
    """bozza di mail (.eml) all'area con la scheda in PDF: si apre in Mail/Outlook e si invia a mano"""
    m = EmailMessage()
    m['Subject'] = 'Realized Group | Richiesta dal corner %s · %s · %s' % (s.get('numero', ''), s.get('nome', ''), s.get('indirizzo', ''))
    m['From'] = TC['mail']
    if a: m['To'] = a
    if cc: m['Cc'] = cc
    m['X-Unsent'] = '1'                                    # Outlook/Mail la aprono come bozza
    serv = ', '.join(t for k, t, _ in SERVIZI if k in (s.get('servizi') or [])) or '—'
    m.set_content('Buongiorno,\n\nvi giro la richiesta raccolta al corner Realized S.r.l.  (scheda %s del %s).\n\n'
                  '• Richiedente: %s (%s) · tel. %s%s\n• Immobile: %s%s\n• Bisogno: %s%s\n• Priorità: %s\n• Sopralluogo richiesto: %s\n\n'
                  'Descrizione:\n%s\n\nIn allegato la scheda completa%s.\n\nGrazie,\n%s\n%s · %s'
                  % (s.get('numero', ''), s.get('data', ''), s.get('nome', ''), dict(RUOLI).get(s.get('ruolo'), '—'), s.get('telefono', '—'),
                     (' · ' + s['email']) if s.get('email') else '', s.get('indirizzo', ''), (' · ' + dict(IMMOBILI)[s['immobile']]) if s.get('immobile') in dict(IMMOBILI) else '',
                     serv, ' · ⚠ URGENZA' if s.get('urgenza') else '', PRIORITA.get(s.get('priorita') or priorita(s), ''), 'sì' if s.get('sopralluogo') else 'no',
                     s.get('descrizione') or '—', ' con le foto' if s.get('foto') else '', TC['nome'], TC['ruolo'], TC['tel']))
    m.add_attachment(open(pdf_file, 'rb').read(), maintype='application', subtype='pdf', filename=os.path.basename(pdf_file))
    open(percorso, 'wb').write(bytes(m))
    return percorso


def nome_file(s):
    base = '%s_%s' % (s.get('numero', 'CR'), re.sub(r'[^a-z0-9]+', '-', (s.get('nome') or 'richiesta').lower()).strip('-')[:40])
    return 'Scheda-corner_' + base
