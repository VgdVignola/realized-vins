"""VinS Realized · Pagina /guida dei server 9904 (libreria) e 9905 (radar) (v2.19.0, 14/12/2026).
Legge la guida in markdown da docs/ e la mostra come pagina HTML: testo scuro su fondo chiaro.
Il markdown resta l'unica fonte: si corregge il .md e la pagina cambia da sola (nessuna copia da tenere allineata).
Uso nei server: import guida_pagina; html = guida_pagina.pagina('GUIDA_9904_LIBRERIA.md', '/')"""
import os, re, html as H

QUI = os.path.dirname(os.path.abspath(__file__)); DOCS = os.path.join(QUI, 'docs')
STILE = """body{font:16px/1.55 -apple-system,'Segoe UI',sans-serif;background:#fafaf7;color:#1c1c1c;margin:0}
main{max-width:860px;margin:0 auto;padding:20px 22px 60px}a{color:#0b57d0}nav{position:sticky;top:0;background:#fafaf7;border-bottom:1px solid #ddd;padding:10px 22px;font-size:14px}
h1{font-size:26px;margin:10px 0 14px}h2{font-size:21px;margin:34px 0 10px;padding-top:8px;border-top:2px solid #e3e3dc}h3{font-size:17px;margin:22px 0 8px}
code{background:#ecece6;border-radius:4px;padding:1px 5px;font-size:14px}table{border-collapse:collapse;margin:10px 0;width:100%;font-size:15px}
td,th{border:1px solid #d6d6cf;padding:6px 9px;text-align:left;vertical-align:top}th{background:#efefe8}li{margin:3px 0}
#indice{background:#fff;border:1px solid #e3e3dc;border-radius:8px;padding:8px 18px;font-size:15px}"""


def _riga(t):
    t = H.escape(t, quote=False)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s"]+)\)', r'<a href="\2" target=_blank rel=noopener>\1</a>', t)   # v2.34.0: link markdown
    return t


def _id(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


def html_da_md(md):
    """markdown semplice (titoli, paragrafi, elenchi puntati e numerati, tabelle, grassetto, codice) -> HTML"""
    out, lista, tab, par, indice = [], None, [], [], []

    def chiudi():
        nonlocal lista, tab, par
        if par: out.append('<p>' + ' '.join(par) + '</p>'); par = []
        if lista: out.append(f'</{lista}>'); lista = None
        if tab:
            righe = [r for r in tab if not re.match(r'^\|[\s|:-]+\|$', r)]
            celle = lambda r: [_riga(c.strip()) for c in r.strip().strip('|').split('|')]
            h = '<tr>' + ''.join(f'<th>{c}</th>' for c in celle(righe[0])) + '</tr>'
            b = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in celle(r)) + '</tr>' for r in righe[1:])
            out.append(f'<table>{h}{b}</table>'); tab = []

    for r in md.splitlines():
        s = r.strip()
        m = re.match(r'^(#{1,3})\s+(.*)', s)
        if m:
            chiudi(); n = len(m.group(1)); t = m.group(2)
            if n == 2: indice.append((_id(t), t))
            out.append(f'<h{n} id="{_id(t)}">{_riga(t)}</h{n}>'); continue
        if s.startswith('|'):
            if par or lista: chiudi()
            tab.append(s); continue
        if (r.startswith('   ') or r.startswith('\t')) and lista and s:   # riga rientrata sotto un punto dell'elenco
            out[-1] = out[-1][:-5] + '<br>' + _riga(re.sub(r'^-\s+', '', s)) + '</li>'; continue
        m = re.match(r'^(-|\d+\.)\s+(.*)', s)
        if m:
            tipo = 'ul' if m.group(1) == '-' else 'ol'
            if par or tab or (lista and lista != tipo): chiudi()
            if not lista: out.append(f'<{tipo}>'); lista = tipo
            out.append('<li>' + _riga(m.group(2)) + '</li>'); continue
        if not s: chiudi(); continue
        if lista or tab: chiudi()
        par.append(_riga(s))
    chiudi()
    if indice:   # indice delle sezioni dopo il titolo
        voci = ''.join(f'<li><a href="#{i}">{_riga(t)}</a></li>' for i, t in indice)
        pos = next((k + 1 for k, x in enumerate(out) if x.startswith('<h1')), 0)
        out.insert(pos, f'<div id=indice><b>In questa guida</b><ul>{voci}</ul></div>')
    return '\n'.join(out)


def pagina(nome_md, indietro='/'):
    try:
        md = open(nome_md if os.path.isabs(nome_md) else os.path.join(DOCS, nome_md), encoding='utf-8').read()   # v2.34.0: anche un percorso completo
    except OSError:
        md = '# Guida non trovata\n\nIl file `docs/' + nome_md + '` manca sul server.'
    titolo = (md.lstrip().splitlines() or ['Guida'])[0].lstrip('# ').strip()
    return (f'<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
            f'<title>{H.escape(titolo)}</title><style>{STILE}</style>'
            f'<nav><a href="{H.escape(indietro)}">← torna alla pagina</a> · <a href="#" onclick="print();return false">🖨 stampa o salva in PDF</a></nav>'
            f'<main>{html_da_md(md)}</main></html>')
