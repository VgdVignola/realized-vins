"""Locandine da stampa (v1.2.0): le stesse occasioni dei biglietti WhatsApp, impaginate su foglio A4
(verticale e orizzontale). L'A3 ha le stesse proporzioni: lo stesso PDF si stampa in A3 «adatta al foglio».

Unità del disegno: decimi di millimetro (A4 = 2100×2970). Tutto il contenuto sta dentro il margine
(MARGINE_MM, da regolare sulla stampante): fuori dal margine il foglio resta bianco, niente al vivo.
Uso:  python3 stampa_locandine.py [id ...] [--margine 10]   → biglietti/stampa/<id>-A4-verticale.pdf e -orizzontale.pdf
"""
import os, sys, html, subprocess, tempfile, time
import fidelizzazione as F

MARGINE_MM = 10
USCITA = os.path.join(F.BIGLIETTI, 'stampa')
LOGO_R = 103 / 400          # altezza/larghezza del logo


def _righe(testo, larghezza, fs, peso=0.52):
    """a capo per larghezza: stima del carattere medio = peso × corpo"""
    return F._righe(testo, max(8, int(larghezza / (fs * peso))))


def _testi(x, y, righe, fs, interl, colore, peso='400', extra=''):
    e = html.escape
    return ['<text x="%d" y="%d" font-family="%s" font-weight="%s" font-size="%d" fill="%s"%s>%s</text>'
            % (x, y + i * interl, F.FONT, peso, fs, colore, extra, e(r)) for i, r in enumerate(righe)]


def vcard():
    """biglietto da visita elettronico del TC: inquadrandolo il telefono propone di salvare il contatto"""
    return '\r\n'.join([
        'BEGIN:VCARD', 'VERSION:3.0', 'N:Vignola;Vincenzo;;Arch.;', 'FN:Arch. Vincenzo Vignola',
        'ORG:Realized S.r.l.;', 'TITLE:Tecnico Commerciale',
        'TEL;TYPE=CELL,VOICE:' + F.TC['telefono'].replace(' ', ''), 'EMAIL;TYPE=WORK:' + F.TC['email'],
        'ADR;TYPE=WORK:;;Via Santa Lucia\\, 93-95;Napoli;NA;80132;Italia', 'URL:https://www.realized-service.it',
        'END:VCARD'])


def _qr(x, y, lato):
    """QR vettoriale (moduli neri su quadrato bianco, con zona di rispetto): resta nitido a ogni formato"""
    import qrcode
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0)
    q.add_data(vcard()); q.make(fit=True)
    mat = q.get_matrix()
    n = len(mat)
    bordo = lato * 4 / (n + 8)
    mod = (lato - 2 * bordo) / n
    d = ''.join('M%.2f %.2fh%.2fv%.2fh-%.2fz' % (x + bordo + c * mod, y + bordo + r * mod, mod, mod, mod)
                for r, riga in enumerate(mat) for c, v in enumerate(riga) if v)
    return ['<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="#FFFFFF"/>' % (x, y, lato, lato, bordo * 0.6),
            '<path d="%s" fill="#001F52" shape-rendering="crispEdges"/>' % d]


def _fascia(t, scuro, x0, y0, w, h, ritr):
    """parte bassa fissa: sede | riferimento TC | QR del contatto, scalata sull'altezza della fascia"""
    s = min(h / 300, w / 1480)
    acc = t['occhiello'] if scuro else '#1D3F8F'
    nome = '#FFFFFF' if scuro else '#001F52'
    yc = y0 + h / 2
    # zona QR a destra: quadrato + scritta sotto
    qs = h * 0.58
    fs_q = h * 0.072
    xq = x0 + w - 60 * s - qs
    yq = yc - (qs + fs_q * 2.6) / 2
    # blocchi: sede a sinistra, TC al centro tra sede e QR
    xs = x0 + 60 * s
    fine_sede = xs + 430 * s
    blocco = (168 + 20 + 330) * s
    xc = fine_sede + (xq - fine_sede - blocco) / 2 + 84 * s
    tx = xc + 104 * s
    sep = lambda x: '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f" opacity=".35"/>' % (
        x, y0 + 44 * s, x, y0 + h - 36 * s, t['fascia_testo'], 2 * s)
    p = ['<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (x0, y0, w, h, t['fascia']),
         '<rect x="%d" y="%d" width="%d" height="%d" fill="#F5E84B"/>' % (x0, y0, w, 8 * s),
         sep((fine_sede + xc - 84 * s) / 2), sep(xq - (xq - (tx + 330 * s)) / 2)]
    p += _testi(xs, yc - 72 * s, ['LA SEDE'], 20 * s, 0, acc, '700', ' letter-spacing="%.1f"' % (4 * s))
    for i, r in enumerate(F.SEDE):
        p += _testi(xs, yc - 24 * s + i * 40 * s, [r], (28 if i == 0 else 26) * s, 0, t['fascia_testo'],
                    '700' if i == 0 else '400', ' text-decoration="underline"' if i == 3 else '')
    p += ['<clipPath id="cr"><circle cx="%.1f" cy="%.1f" r="%.1f"/></clipPath>' % (xc, yc, 80 * s),
          '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#F5E84B"/>' % (xc, yc, 84 * s)]
    if ritr:
        p.append('<image x="%.1f" y="%.1f" width="%.1f" height="%.1f" clip-path="url(#cr)" href="%s"/>'
                 % (xc - 80 * s, yc - 80 * s, 160 * s, 160 * s, ritr))
    p += _testi(tx, yc - 58 * s, ['Vincenzo Arch.', 'Vignola'], 29 * s, 34 * s, nome, '900')
    p += _testi(tx, yc + 10 * s, ['TECNICO COMMERCIALE', 'NAPOLI 1'], 18 * s, 24 * s, acc, '700',
                ' letter-spacing="%.1f"' % (2 * s))
    p += _testi(tx, yc + 72 * s, [F.TC['telefono']], 21 * s, 0, t['fascia_testo'])
    p += _testi(tx, yc + 100 * s, [F.TC['email']], 20 * s, 0, t['fascia_testo'])
    p += _qr(xq, yq, qs)
    p += ['<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-weight="%s" font-size="%.1f" fill="%s">%s</text>'
          % (xq + qs / 2, yq + qs + fs_q * (1.3 + i * 1.2), F.FONT, '700' if i else '400', fs_q, nome if i else t['fascia_testo'], r)
          for i, r in enumerate(['Se cerchi info,', 'inquadra il QR'])]
    return p


def riquadro_verticale(margine_mm=MARGINE_MM):
    """(larghezza, altezza) del riquadro foto della locandina verticale: la stessa forma si usa in orizzontale"""
    m = margine_mm * 10
    w, h = 2100 - 2 * m, 2970 - 2 * m
    pad = round(min(w, h) * 0.055)
    return w - 2 * pad, round((h - round(h * 0.17)) * 0.40)


def svg_stampa(occ, orientamento='verticale', margine_mm=MARGINE_MM):
    t = F.TEMI[F.tema_di(occ)]
    scuro = F.tema_di(occ) == 'scuro'
    W, H = (2100, 2970) if orientamento == 'verticale' else (2970, 2100)
    m = margine_mm * 10
    x0, y0, w, h = m, m, W - 2 * m, H - 2 * m
    foto = F._dati_immagine(F.foto_di(occ))
    logo = F._dati_immagine(os.path.join(F.ASSET, 'logo.png'))
    ritr = F._dati_immagine(os.path.join(F.ASSET, 'ritratto-vignola.png'))
    occhiello = (occ.get('occhiello') or occ['titolo']).upper()
    slogan_t = occ.get('slogan') or occ.get('oggetto') or occ['titolo']
    pad = round(min(w, h) * 0.055)
    fh = round(h * (0.17 if orientamento == 'verticale' else 0.22))      # altezza della fascia
    alto = h - fh
    inq = {'alto': 'YMin', 'basso': 'YMax'}.get(occ.get('inquadratura'), 'YMid')

    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%dmm" viewBox="0 0 %d %d">' % (W // 10, H // 10, W, H),
         '<rect width="%d" height="%d" fill="#FFFFFF"/>' % (W, H),
         '<defs><clipPath id="cq"><rect x="%d" y="%d" width="%d" height="%d"/></clipPath></defs>' % (x0, y0, w, alto),
         '<g clip-path="url(#cq)"><rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (x0, y0, w, alto, t['fondo']),
         '<circle cx="%d" cy="%d" r="%d" fill="%s"/></g>' % (x0 + w - pad * 1.2, y0 - pad * 0.2, min(w, h) * 0.22, t['cerchio'])]
    if occ.get('badge'):                                   # v1.180.0: lo sconto nel cerchio giallo
        R = min(w, h) * 0.22
        p.append('<text x="%d" y="%d" text-anchor="middle" font-family="%s" font-weight="900" font-size="%d" fill="#001F52">%s</text>'
                 % (x0 + w - pad * 1.2 - R * 0.36, y0 - pad * 0.2 + R * 0.52, F.FONT, R * 0.27, html.escape(occ['badge'])))
    if not scuro:   # sul tema chiaro un filo delimita la locandina sul foglio bianco
        p.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="%s" stroke-width="4"/>' % (x0, y0, w, h, t['cornice']))

    if orientamento == 'verticale':
        lw = round(w * 0.36)
        yl = y0 + pad
        fx, fy, fw, fhh = x0 + pad, yl + lw * LOGO_R + pad * 0.8, w - 2 * pad, round(alto * 0.40)
        cx, cw = x0 + pad, w - 2 * pad                  # colonna dei testi
        ytesto = fy + fhh + pad * 1.2
        fs_s = 118
    else:
        lw = round(w * 0.24)
        yl = y0 + pad
        # v1.1.0 (decisione di Vincenzo 02/10/2026): la foto ha lo STESSO rettangolo della verticale
        # (stesse proporzioni, stessa inquadratura), solo rimpicciolito per entrare nella colonna
        # di destra e centrato tra alto e basso. Niente riquadratura diversa.
        vw, vh = riquadro_verticale(margine_mm)
        maxw, maxh = round((w - 3 * pad) * 0.52), alto - 2 * pad
        k = min(maxw / vw, maxh / vh)
        fw, fhh = round(vw * k), round(vh * k)
        cx, cw = x0 + pad, w - 3 * pad - fw
        ytesto = yl + lw * LOGO_R + pad * 1.6
        # v1.2.0 (02/10/2026): la foto parte alla stessa altezza del blocco di testo (occhiello),
        # senza uscire dalla parte alta
        fx, fy = x0 + w - pad - fw, min(round(ytesto), y0 + alto - pad - fhh)
        fs_s = 104
    if logo:
        p.append('<image x="%d" y="%d" width="%d" height="%d" href="%s"/>' % (x0 + pad, yl, lw, lw * LOGO_R, logo))
    r = 46
    p.append('<clipPath id="cf"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>' % (fx, fy, fw, fhh, r))
    if foto:
        p.append('<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMid%s slice" clip-path="url(#cf)" href="%s"/>'
                 % (fx, fy, fw, fhh, inq, foto))
    else:
        p.append('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>' % (fx, fy, fw, fhh, r, t['fascia']))
    p.append('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="none" stroke="%s" stroke-width="5"/>' % (fx, fy, fw, fhh, r, t['cornice']))

    # testi: occhiello, slogan (max 3 righe), barretta, sottotitolo fino al bordo della parte alta
    fs_o = round(fs_s * 0.40)
    slogan = _righe(slogan_t, cw, fs_s, 0.58)
    while len(slogan) > 3 and fs_s > 70:
        fs_s -= 6
        slogan = _righe(slogan_t, cw, fs_s, 0.58)
    slogan = slogan[:3]
    y = ytesto + fs_o
    p += _testi(cx, y, [occhiello], fs_o, 0, t['occhiello'], '700', ' letter-spacing="%.1f"' % (fs_o * 0.19))
    y += fs_o * 0.6 + fs_s * 1.05
    p += _testi(cx, y, slogan, fs_s, fs_s * 1.1, t['testo'], '900')
    y += (len(slogan) - 1) * fs_s * 1.1 + fs_s * 0.45
    p.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (cx, y, fs_s * 2.6, fs_s * 0.16, t['accento']))
    fs_t = round(fs_s * 0.46)
    y += fs_s * 0.16
    y_bar = y
    while True:   # se il testo non entra, si rimpicciolisce (fino al 75%) prima di tagliarlo
        y = y_bar + fs_t * 1.9
        sott = F.righe_ricche(F.con_evidenza(occ), max(8, int(cw / (fs_t * 0.50))), 'scuro' if scuro else 'chiaro')
        spazio = int((y0 + alto - pad * 0.8 - y) // (fs_t * 1.4)) + 1
        if len(sott) <= spazio or fs_t <= round(fs_s * 0.46 * 0.75):
            break
        fs_t -= 2
    if len(sott) > spazio:
        sott = sott[:max(spazio, 0)]
        if sott:
            w, b, c = sott[-1][-1]; sott[-1][-1] = (w.rstrip('.,;:') + '…', b, c)
    p += ['<text x="%d" y="%d" font-family="%s" font-weight="400" font-size="%d" fill="%s" opacity=".95">%s</text>'
          % (cx, y + i * fs_t * 1.4, F.FONT, fs_t, t['testo'], F.tspan(r)) for i, r in enumerate(sott)]

    p += _fascia(t, scuro, x0, y0 + alto, w, fh, ritr)
    p.append('</svg>')
    return ''.join(p)


CHROME = F.CHROME


def pdf_da_svg(svg, out, orientamento):
    """PDF A4 vettoriale (testi incorporati) con Chrome headless; pagina senza margini: il margine è già nel disegno"""
    pagina = ('<!doctype html><meta charset="utf-8"><style>@page{size:A4 %s;margin:0}html,body{margin:0}'
              'svg{display:block;width:%s;height:%s}</style>%s'
              % ('portrait' if orientamento == 'verticale' else 'landscape',
                 '210mm' if orientamento == 'verticale' else '297mm',
                 '297mm' if orientamento == 'verticale' else '210mm', svg))
    tmp = tempfile.mkdtemp(prefix='vins-a4-')            # v1.179.0: Chrome a volte lascia file nel profilo -> pulizia tollerante
    if True:
        hp = os.path.join(tmp, 'p.html')
        with open(hp, 'w') as f:
            f.write(pagina)
        if os.path.exists(out):
            os.remove(out)
        pr = subprocess.Popen([CHROME, '--headless=new', '--disable-gpu', '--user-data-dir=' + os.path.join(tmp, 'prof'),
                               '--no-pdf-header-footer', '--print-to-pdf=' + out, 'file://' + hp],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fine = time.time() + 60
        while time.time() < fine and pr.poll() is None:
            if os.path.isfile(out) and os.path.getsize(out) > 0:
                time.sleep(1)
                break
            time.sleep(0.3)
        if pr.poll() is None:
            pr.kill()
            try:
                pr.wait(timeout=10)
            except Exception:
                pass
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return os.path.isfile(out) and os.path.getsize(out) > 0


def genera(ids=None, margine_mm=MARGINE_MM):
    _, occ = F.leggi_tutti()
    tutte = list(occ)
    # sconti del mese: gli stessi 12 mesi delle locandine WhatsApp (da ottobre 2026 a settembre 2027)
    _, sconti = F.leggi_sconti()
    for k in range(12):
        anno, mese = 2026 + (9 + k) // 12, (9 + k) % 12 + 1
        for ramo in F.RAMI:
            x = F.sconto_del_mese(sconti, ramo, anno, mese)
            if x:
                tutte.append(F.occ_sconto(x, occ))
    os.makedirs(USCITA, exist_ok=True)
    fatti = []
    for o in tutte:
        if ids and o['id'] not in ids:
            continue
        for ori in ('verticale', 'orizzontale'):
            svg = svg_stampa(o, ori, margine_mm)
            base = os.path.join(USCITA, '%s-A4-%s' % (o['id'], ori))
            with open(base + '.svg', 'w') as f:
                f.write(svg)
            if pdf_da_svg(svg, base + '.pdf', ori):
                fatti.append(base + '.pdf')
    return fatti


if __name__ == '__main__':
    a = sys.argv[1:]
    mg = MARGINE_MM
    if '--margine' in a:
        i = a.index('--margine'); mg = float(a[i + 1]); del a[i:i + 2]
    for p in genera(a or None, mg):
        print(p)
