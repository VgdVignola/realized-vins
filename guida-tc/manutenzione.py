"""Manutenzione dei file dell'archivio: parti pure usate da server.py.

- scansione di tutto l'archivio o di una cartella: dove stanno le foto oltre 1 MB;
- compressione: foto sotto 1 MB a 150 dpi, abbassando qualità e, se serve, risoluzione
  (i dpi da soli non cambiano il peso: contano pixel e qualità JPEG);
- nome standard (tracciabilità ISO 9001, punto 7.5):
    foto       intestatario_indirizzo-civico_AAAA-MM-GG_HHMM[_voce].jpg
    documenti  intestatario_indirizzo-civico_AAAA-MM-GG_TIPO_descrizione[_v01].pdf
  dove intestatario = amministratore, proprietario o committente.
"""
import io
import os
import re

from PIL import Image, ImageOps

import archivio_regole

MB = 1_000_000
FOTO = ('.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff')
ESCLUSE = {'_originali', '_scartate', '99_SISTEMA', '.git'}
NON_RINOMINARE = {'SCHEDA-LAVORO.md', 'LAVORI.md', 'arrivi.jsonl'}
RUMORE = {'img', 'dsc', 'dscn', 'pxl', 'wa', 'whatsapp', 'image', 'immagine', 'scan', 'scansione',
          'documento', 'doc', 'file', 'copia', 'copy', 'nuovo', 'new', 'final', 'def', 'definitivo',
          'screenshot', 'schermata', 'foto', 'photo', 'jpg', 'jpeg', 'pdf'}
CONFORME = re.compile(r'^[a-z0-9-]+_[a-z0-9-]+_\d{4}-\d{2}-\d{2}(_\d{4})?(_[A-Za-z0-9-]+)*\.[a-z0-9]+$')


def _cammina(base, ricorsivo):
    for dp, dn, fn in os.walk(base):
        dn[:] = sorted(d for d in dn if d not in ESCLUSE and not d.startswith('.')) if ricorsivo else []
        for n in sorted(fn):
            if not n.startswith('.') and '.tmp-ott' not in n:
                yield os.path.join(dp, n)


def scansiona(radice, cartella='', ricorsivo=True, soglia=MB):
    """Riepilogo per cartella e foto oltre la soglia. La dimensione si legge senza aprire
    il file, quindi su Drive non scarica i file «solo online»."""
    base = os.path.join(radice, cartella)
    cartelle, grandi = {}, []
    for p in _cammina(base, ricorsivo):
        try:
            dim = os.path.getsize(p)
        except OSError:
            continue
        rel = os.path.relpath(p, radice)
        c = os.path.dirname(rel)
        e = cartelle.setdefault(c, {'cartella': c, 'file': 0, 'foto': 0, 'grandi': 0, 'byte': 0, 'byteGrandi': 0})
        e['file'] += 1
        e['byte'] += dim
        if os.path.splitext(p)[1].lower() in FOTO:
            e['foto'] += 1
            if dim > soglia:
                e['grandi'] += 1
                e['byteGrandi'] += dim
                grandi.append({'rel': rel, 'byte': dim})
    grandi.sort(key=lambda x: -x['byte'])
    stima = sum(max(0, x['byte'] - int(soglia * 0.8)) for x in grandi)
    return {'cartelle': sorted(cartelle.values(), key=lambda x: (-x['byteGrandi'], x['cartella'])),
            'grandi': grandi, 'totaleGrandi': sum(x['byte'] for x in grandi), 'risparmioStimato': stima}


def comprimi(origine, destinazione, max_byte=MB, dpi=150, lato_max=3000, lato_min=900):
    """JPEG sotto max_byte a 150 dpi: prima la qualità (85 → 60), poi la risoluzione
    (−20% alla volta). Data di scatto e GPS restano nei metadati."""
    with Image.open(origine) as s:
        exif = s.getexif()
        im = ImageOps.exif_transpose(s)
        im.load()
    if im.mode not in ('RGB', 'L'):
        im = im.convert('RGB')
    exif[0x0112] = 1
    try:
        ex = exif.tobytes()
    except Exception:
        ex = b''
    lato = min(max(im.size), lato_max)
    while True:
        r = im
        if max(im.size) > lato:
            k = lato / max(im.size)
            r = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        for q in (85, 80, 75, 70, 65, 60):
            buf = io.BytesIO()
            r.save(buf, 'JPEG', quality=q, dpi=(dpi, dpi), exif=ex, optimize=True, progressive=True)
            if buf.tell() <= max_byte:
                break
        if buf.tell() <= max_byte or lato <= lato_min:
            break
        lato = max(lato_min, int(lato * 0.8))
    with open(destinazione, 'wb') as f:
        f.write(buf.getvalue())
    return {'byte': buf.tell(), 'px': list(r.size), 'qualita': q, 'dpi': dpi}


def data_ora_da_nome(radice):
    m = re.search(r'(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})(?:[-_ T.]?(\d{2})[-_.:]?(\d{2}))?', radice)
    if not m or not (1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(3)) <= 31):
        return '', ''
    ora = m.group(4) + m.group(5) if m.group(4) and int(m.group(4)) < 24 and int(m.group(5)) < 60 else ''
    return '%s-%s-%s' % m.groups()[:3], ora


def tipo_da_nome(radice, regole):
    basso = radice.lower()
    for codice, info in (regole or {}).get('tipi', {}).items():
        if codice != 'FOT' and any(i in basso for i in info.get('indizi', [])):
            return codice
    return 'DOC'


def descrizione(radice, n=5):
    parole = [w for w in archivio_regole.slug(radice, 200).split('-')
              if len(w) > 1 and w not in RUMORE and not w.isdigit() and not re.match(r'^\d+[a-z]?$', w)]
    return '-'.join(parole[:n])


def nome_standard(intestatario, indirizzo, data, ora='', tipo='', descr='', versione='', est='.jpg', maxc=90):
    parti = [archivio_regole.slug(intestatario, 28) or 'senza-intestatario',
             archivio_regole.slug(indirizzo, 34) or 'senza-indirizzo', data]
    if ora:
        parti.append(ora)
    if tipo:
        parti.append(tipo.upper())
    coda = [versione] if versione else []
    base = '_'.join(parti)
    d = archivio_regole.slug(descr, 40)
    spazio = maxc - len(est) - len(base) - sum(len(c) + 1 for c in coda) - 1
    if d and spazio > 3:
        base += '_' + d[:spazio].strip('-')
    return '_'.join([base] + coda) + est


def conforme(nome):
    return bool(CONFORME.match(nome))
