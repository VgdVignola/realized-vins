"""Foto dell'archivio: lettura EXIF (data, ora, GPS), formato standard e ottimizzazione.
Funzioni pure sui file, senza dipendenze dal server: si collaudano da sole."""
import datetime
import io
import unicodedata

from PIL import Image, ImageOps

ESTENSIONI_FOTO = ('.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff')
CM_PER_POLLICE = 2.54
TAG_ORIENTAMENTO, TAG_DESCRIZIONE, TAG_DATA = 0x0112, 0x010E, 0x0132
IFD_EXIF, IFD_GPS, TAG_DATA_SCATTO = 0x8769, 0x8825, 0x9003

IMPOSTAZIONI_DEFAULT = {'dpi': 150, 'lato': 'altezza', 'misura_cm': 15.0,
                        'max_larghezza_cm': 15.0, 'max_altezza_cm': 15.0,
                        'verticale': True, 'qualita': 85, 'conserva_originali': True}


def _gradi(dms, rif):
    try:
        g, m, s = [float(x) for x in dms]
    except (TypeError, ValueError):
        return None
    valore = g + m / 60 + s / 3600
    return -valore if str(rif).upper() in ('S', 'W') else valore


def leggi_exif(percorso):
    """Dimensioni come la foto si vede (dopo la rotazione EXIF), data di scatto,
    coordinate GPS e dpi."""
    with Image.open(percorso) as im:
        exif = im.getexif()
        w, h = im.size
        if exif.get(TAG_ORIENTAMENTO, 1) in (5, 6, 7, 8):
            w, h = h, w
        grezza = exif.get_ifd(IFD_EXIF).get(TAG_DATA_SCATTO) or exif.get(TAG_DATA)
        quando = None
        if grezza:
            try:
                quando = datetime.datetime.strptime(str(grezza).strip()[:19],
                                                    '%Y:%m:%d %H:%M:%S').isoformat()
            except ValueError:
                pass
        gps = exif.get_ifd(IFD_GPS)
        lat = _gradi(gps.get(2), gps.get(1)) if gps.get(2) else None
        lng = _gradi(gps.get(4), gps.get(3)) if gps.get(4) else None
        dpi = im.info.get('dpi')
        return {'larghezza': w, 'altezza': h, 'quando': quando, 'lat': lat, 'lng': lng,
                'dpi': int(round(float(dpi[0]))) if dpi else None, 'formato': im.format}


def cm_px(cm, dpi):
    return int(round(float(cm) / CM_PER_POLLICE * int(dpi)))


def formato_obiettivo(larghezza, altezza, imp):
    """Misura finale della foto. Si fissa un lato (altezza o larghezza) e l'altro segue
    il rapporto della foto; se sfora il suo massimo si riquadra con un ritaglio centrale.
    Con 'verticale', una foto orizzontale si riquadra in verticale conservando il
    rapporto della fotocamera: 4:3 diventa 3:4."""
    w, h = float(larghezza), float(altezza)
    note = []
    if imp.get('verticale') and w > h:
        w = h * h / w
        note.append('orizzontale riquadrata in verticale')
    rapporto = w / h
    if imp.get('lato') == 'larghezza':
        lw = min(float(imp['misura_cm']), float(imp['max_larghezza_cm']))
        lh = lw / rapporto
        if lh > float(imp['max_altezza_cm']) + 1e-9:
            lh = float(imp['max_altezza_cm'])
            note.append('altezza oltre il massimo: riquadrata')
    else:
        lh = min(float(imp['misura_cm']), float(imp['max_altezza_cm']))
        lw = lh * rapporto
        if lw > float(imp['max_larghezza_cm']) + 1e-9:
            lw = float(imp['max_larghezza_cm'])
            note.append('larghezza oltre il massimo: riquadrata')
    dpi = int(imp['dpi'])
    px = [cm_px(lw, dpi), cm_px(lh, dpi)]
    finale = px[0] / px[1]
    disponibile = float(larghezza) if float(larghezza) / float(altezza) <= finale \
        else float(altezza) * finale
    if px[0] > disponibile + 1:
        note.append('ingrandita: la foto originale è più piccola della misura')
    return {'cm': [round(lw, 2), round(lh, 2)], 'px': px, 'dpi': dpi, 'note': note}


def conforme(info, imp):
    """(già a norma?, formato obiettivo) per una foto letta con leggi_exif."""
    fo = formato_obiettivo(info['larghezza'], info['altezza'], imp)
    ok = (abs(info['larghezza'] - fo['px'][0]) <= 1 and abs(info['altezza'] - fo['px'][1]) <= 1
          and (info.get('dpi') or 0) == fo['dpi'] and info.get('formato') == 'JPEG')
    return ok, fo


def _ascii(testo):
    return unicodedata.normalize('NFKD', str(testo or '')).encode('ascii', 'ignore').decode()


def ottimizza(origine, destinazione, imp, descrizione=''):
    """Scrive una NUOVA foto JPEG a norma in 'destinazione'. L'originale non si tocca.
    Data di scatto e GPS restano nei metadati; l'indirizzo va nella descrizione."""
    with Image.open(origine) as sorgente:
        exif = sorgente.getexif()
        im = ImageOps.exif_transpose(sorgente)
        fo = formato_obiettivo(im.width, im.height, imp)
        lw, lh = fo['px']
        finale = lw / lh
        if im.width / im.height > finale:
            nw = int(round(im.height * finale))
            x = (im.width - nw) // 2
            riquadro = (x, 0, x + nw, im.height)
        else:
            nh = int(round(im.width / finale))
            y = (im.height - nh) // 2
            riquadro = (0, y, im.width, y + nh)
        im = im.crop(riquadro).resize((lw, lh), Image.LANCZOS)
        if im.mode not in ('RGB', 'L'):
            im = im.convert('RGB')
        exif[TAG_ORIENTAMENTO] = 1
        if descrizione:
            exif[TAG_DESCRIZIONE] = _ascii(descrizione)
        im.save(destinazione, 'JPEG', quality=int(imp.get('qualita', 85)),
                dpi=(fo['dpi'], fo['dpi']), exif=exif.tobytes(), optimize=True)
    return fo


def miniatura(percorso, lato=360):
    with Image.open(percorso) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((lato, lato))
        if im.mode not in ('RGB', 'L'):
            im = im.convert('RGB')
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=80)
        return buf.getvalue()
