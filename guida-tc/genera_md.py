#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera i file markdown di lavoro a partire da capitoli.js.
Un file per capitolo (indice + quadro) e uno per ogni sottocapitolo (h2),
ciascuno con riepilogo, azioni operative e spazio per il miglioramento.

    python3 genera_md.py            aggiorna solo i riepiloghi, conserva le note
    python3 genera_md.py --tutto    rigenera da zero (sovrascrive)
"""
import os, re, sys, json, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
MD   = os.path.join(BASE, 'md')
SRC  = os.path.join(BASE, 'capitoli.js')
OGGI = datetime.date.today().isoformat()
FORZA = '--tutto' in sys.argv

MARCA_INIZIO = '<!-- generato: inizio -->'
MARCA_FINE   = '<!-- generato: fine -->'

# ---------------------------------------------------------------- parsing

def carica_capitoli():
    testo = open(SRC, encoding='utf-8').read()
    capitoli, pos = [], 0
    while True:
        m = re.search(r'\bid:\s*"([^"]+)"\s*,\s*num:\s*"([^"]+)"\s*,\s*'
                      r'titolo:\s*"([^"]+)"\s*,\s*\n?occhiello:\s*"([^"]*)"\s*,\s*\n?html:\s*`',
                      testo[pos:])
        if not m: break
        inizio = pos + m.end()
        fine = testo.index('`', inizio)
        while testo[fine - 1] == '\\':
            fine = testo.index('`', fine + 1)
        capitoli.append({'id': m.group(1), 'num': m.group(2), 'titolo': m.group(3),
                         'occhiello': m.group(4), 'html': testo[inizio:fine]})
        pos = fine
    return capitoli

def sezioni(html):
    """Divide l'html del capitolo sui tag h2."""
    pezzi = re.split(r'<h2>(.*?)</h2>', html)
    fuori = pezzi[0]
    out = []
    for i in range(1, len(pezzi), 2):
        out.append({'titolo': testo_piano(pezzi[i]), 'html': pezzi[i + 1]})
    return fuori, out

# ------------------------------------------------------- html -> markdown

def testo_piano(h):
    h = re.sub(r'(?s)<[^>]+>', '', h)
    return re.sub(r'\s+', ' ', h).strip()

def to_md(html):
    h = html
    h = re.sub(r'(?s)<div class="ris">|</div>\s*(?=<)', '', h)
    h = re.sub(r'(?s)<details class="r"[^>]*><summary>(.*?)</summary><div class="c">(.*?)</div></details>',
               lambda m: '\n**' + testo_piano(m.group(1)) + '**\n' + to_md(m.group(2)), h)
    h = re.sub(r'(?s)<div class="box[^"]*">\s*<div class="tit">(.*?)</div>(.*?)</div>',
               lambda m: '\n> **' + testo_piano(m.group(1)).upper() + '**\n' +
                         '\n'.join('> ' + r for r in to_md(m.group(2)).split('\n')) + '\n', h)
    h = re.sub(r'(?s)<div class="regola">(.*?)</div>',
               lambda m: '\n> [!] ' + testo_piano(m.group(1)) + '\n', h)
    h = re.sub(r'(?s)<div class="cit">(.*?)</div>',
               lambda m: '\n> _' + testo_piano(m.group(1)) + '_\n', h)
    h = re.sub(r'(?s)<div class="script">(.*?)</div>\s*(?=<|$)',
               lambda m: '\n```\n' + testo_piano(m.group(1)) + '\n```\n', h)
    h = re.sub(r'(?s)<h3>(.*?)</h3>', lambda m: '\n### ' + testo_piano(m.group(1)) + '\n', h)
    h = re.sub(r'(?s)<li>(.*?)</li>', lambda m: '- ' + testo_piano(m.group(1)) + '\n', h)
    h = re.sub(r'(?s)<p>(.*?)</p>', lambda m: '\n' + testo_piano(m.group(1)) + '\n', h)
    h = re.sub(r'(?s)<tr>(.*?)</tr>',
               lambda m: '| ' + ' | '.join(testo_piano(c) for c in
                         re.findall(r'(?s)<t[hd][^>]*>(.*?)</t[hd]>', m.group(1))) + ' |\n', h)
    h = re.sub(r'(?s)<[^>]+>', ' ', h)
    h = (h.replace('&nbsp;', ' ').replace('&amp;', '&')
          .replace('&lt;', '<').replace('&gt;', '>'))
    h = re.sub(r'[ \t]+', ' ', h)
    h = re.sub(r' *\n *', '\n', h)
    h = re.sub(r'\n{3,}', '\n\n', h)
    return h.strip()

def checklist(html):
    return [testo_piano(x) for x in
            re.findall(r'(?s)<label><input type="checkbox"><span>(.*?)</span></label>', html)]

# ------------------------------------------------------------- scrittura

def conserva(percorso):
    """Restituisce la parte scritta a mano (dopo la marca di fine)."""
    if not os.path.exists(percorso) or FORZA: return None
    testo = open(percorso, encoding='utf-8').read()
    if MARCA_FINE in testo:
        return testo.split(MARCA_FINE, 1)[1].lstrip('\n')
    return None

def scrivi(percorso, generato, coda_default):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    coda = conserva(percorso)
    if coda is None: coda = coda_default
    testo = MARCA_INIZIO + '\n' + generato.rstrip() + '\n' + MARCA_FINE + '\n\n' + coda
    open(percorso, 'w', encoding='utf-8').write(testo)

CODA_SOTTO = """## Come lo applico io

_(le tue parole, i tuoi clienti, i tuoi numeri — questa parte non viene mai sovrascritta)_

## Cosa non funziona ancora

- [ ] 

## Prossima azione

- [ ] 

## Note dal campo

| Data | Cliente | Cosa è successo | Cosa cambio |
|---|---|---|---|
|  |  |  |  |
"""

CODA_CAP = """## Stato del capitolo

- Livello di padronanza: **da valutare** _(da valutare · in allenamento · solido)_
- Ultima revisione: _(data)_

## I tre punti su cui devo migliorare

1. 
2. 
3. 

## Domande da portare al RA / RC

- 
"""

def main():
    capitoli = carica_capitoli()
    if not capitoli:
        print('Nessun capitolo trovato in capitoli.js'); return
    creati = 0
    indice_generale = ['# Indice dei file di lavoro', '',
                       'Rigenerato il ' + OGGI + ' da `genera_md.py`.', '',
                       'Ogni file ha due parti: il **riepilogo generato** (in alto, si aggiorna',
                       'da solo quando rigeneri) e le **tue note** (in basso, non vengono mai',
                       'toccate). Scrivi solo sotto la riga `<!-- generato: fine -->`.', '']

    for i, c in enumerate(capitoli, 1):
        cartella = os.path.join(MD, '%02d-%s' % (i, slug(c['titolo'])))
        fuori, sez = sezioni(c['html'])
        voci = checklist(c['html'])

        # --- file capitolo
        g = ['# %s — %s' % (c['num'], c['titolo']), '', '> ' + c['occhiello'], '',
             '## Sottocapitoli', '']
        for j, s in enumerate(sez, 1):
            g.append('- [%s](%02d-%s.md)' % (s['titolo'], j, slug(s['titolo'])))
        if voci:
            g += ['', '## Checklist operativa del capitolo', '']
            g += ['- [ ] ' + v for v in voci]
        intro = to_md(fuori)
        if intro:
            g += ['', '## In apertura', '', intro]
        scrivi(os.path.join(cartella, '00-capitolo.md'), '\n'.join(g), CODA_CAP)
        creati += 1
        indice_generale.append('## %d. %s' % (i, c['titolo']))
        indice_generale.append('- [Quadro del capitolo](%s/00-capitolo.md)'
                               % os.path.basename(cartella))

        # --- file sottocapitoli
        for j, s in enumerate(sez, 1):
            nome = '%02d-%s.md' % (j, slug(s['titolo']))
            g = ['# ' + s['titolo'], '',
                 '_%s · %s_' % (c['num'], c['titolo']), '',
                 '## Riepilogo', '', to_md(s['html'])]
            scrivi(os.path.join(cartella, nome), '\n'.join(g), CODA_SOTTO)
            creati += 1
            indice_generale.append('  - [%s](%s/%s)'
                                   % (s['titolo'], os.path.basename(cartella), nome))
        indice_generale.append('')

    open(os.path.join(MD, '00-INDICE.md'), 'w', encoding='utf-8').write(
        '\n'.join(indice_generale))
    print('%d file markdown in %s' % (creati + 1, MD))

    # il mansionario unico e' il contesto di tutto: va sempre riallineato
    try:
        import genera_mansionario
        genera_mansionario.main()
    except Exception as e:
        print('MANSIONARIO.md non rigenerato: %s' % e)

def slug(t):
    t = t.lower()
    for a, b in (('à','a'),('è','e'),('é','e'),('ì','i'),('ò','o'),('ù','u'),
                 ('’',''),("'",''),('“',''),('”','')):
        t = t.replace(a, b)
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t[:52] or 'sezione'

if __name__ == '__main__':
    main()
