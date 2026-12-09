"""Foto e rilievo del fabbricato: parti pure (senza rete né file) usate da server.py.

- dove sta la cartella foto: <anno>/<amministratore>/<condominio>/Foto/01_sopralluogo_AAAA-MM-GG
  e 02_web_AAAA-MM-GG (come il mansionario: «Amministratore → condominio → foto»);
- i link che aprono il palazzo in Google Maps, Street View, Earth, Bing, Apple, Mapillary;
- l'angolo con cui Street View guarda la facciata, la distanza della foto dal palazzo;
- cosa fotografare al sopralluogo, per intervento (cicli e macrofasi del mansionario).
"""
import math
import urllib.parse

# Voci sempre richieste: Verbale di sopralluogo M-COM-2 e allestimento di cantiere
COMUNI = [
    ('insieme', 'Vista d’insieme del fabbricato dalla strada'),
    ('civico', 'Numero civico e ingresso'),
    ('facciate', 'Ogni facciata interessata (fronte, retro, cortile)'),
    ('tetto', 'Accesso al tetto e tipo di copertura'),
    ('ancoraggi', 'Punti di ancoraggio in copertura per le funi'),
    ('terra', 'Aree a piano terra da transennare / suolo pubblico'),
    ('ostacoli', 'Ringhiere, tende e balconi da coprire'),
    ('servizi', 'Punti acqua e luce per il cantiere'),
    ('interferenze', 'Interferenze: altre imprese, impianti, alberi, linee aeree'),
]

# Interventi: i cinque cicli di «Le basi tecniche dei nostri servizi» e le macrofasi
# del preventivo su Albert (cornicione/frontalino, impermeabilizzazione a caldo)
INTERVENTI = {
    'sicurezza': ('Messa in sicurezza facciata', [
        ('pericolanti', 'Porzioni di intonaco o CLS pericolanti, da lontano e da vicino'),
        ('ferri', 'Ferri d’armatura scoperti'),
        ('fessure', 'Fessurazioni e distacchi'),
        ('caduta', 'Zona sottostante di possibile caduta')]),
    'tinteggio': ('Ripristino e decorazione con tinteggio', [
        ('degrado', 'Intonaco degradato, con misura di riferimento'),
        ('colore', 'Colore esistente accanto a un riferimento neutro'),
        ('cornici', 'Cornici, marcapiani e decori'),
        ('ripristini', 'Zone già ripristinate in passato')]),
    'rasatura': ('Ripristino con rasatura armata', [
        ('cavillature', 'Cavillature diffuse, da vicino con luce radente'),
        ('passanti', 'Fessure passanti'),
        ('superficie', 'Dettaglio della superficie da rasare')]),
    'tonachino': ('Ripristino con tonachino o graffiato', [
        ('finitura', 'Finitura esistente da vicino'),
        ('distacchi', 'Zone di rivestimento distaccate'),
        ('colore_riv', 'Colore del rivestimento')]),
    'cappotto': ('Ripristino e cappotto termico', [
        ('frontespizio', 'Frontespizio e raccordi (scossaline)'),
        ('davanzali', 'Davanzali, soglie e spessori degli infissi'),
        ('impianti', 'Impianti in facciata: gas, condizionatori, pluviali'),
        ('zoccolatura', 'Zoccolatura e attacco a terra')]),
    'cornicione': ('Cornicione e frontalini', [
        ('frontalino', 'Frontalino ammalorato, da vicino'),
        ('ferri_corn', 'Ferri scoperti del cornicione'),
        ('sviluppo', 'Sviluppo in metri lineari (con metro in foto)'),
        ('sottobalconi', 'Sottobalconi, cielini e gocciolatoi')]),
    'impermeabilizzazione': ('Impermeabilizzazione a caldo', [
        ('manto', 'Manto esistente e stato della guaina'),
        ('bocchettoni', 'Bocchettoni, pluviali e scarichi'),
        ('risvolti', 'Risvolti, parapetti e giunti'),
        ('infiltrazioni', 'Infiltrazioni ai piani sottostanti (dall’interno)')]),
    # aggiunti il 2026-09-23 su richiesta di Vincenzo
    'pulizia': ('Pulizia finestre e facciata', [
        ('vetrate', 'Vetrate e finestre da pulire, con i loro accessi'),
        ('sporco', 'Tipo di sporco sulla facciata (smog, guano, muschio, graffiti)'),
        ('materiali', 'Materiali da trattare (vetro, pietra, intonaco, rivestimenti)'),
        ('acqua', 'Punti acqua e zona sottostante da proteggere')]),
    'volatili': ('Dissuasori volatili', [
        ('posatoi', 'Posatoi: cornicioni, davanzali, insegne, travi'),
        ('guano', 'Guano e danni già presenti'),
        ('nidi', 'Punti di nidificazione e specie (piccioni, gabbiani)'),
        ('sviluppo_dis', 'Sviluppo in metri lineari dei posatoi (con metro in foto)')]),
    # v1.103.0: aree allineate ai cicli della libreria delle offerte
    'balconi': ('Balconi: messa in sicurezza e risanamento', [
        ('frontalini_b', 'Frontalini e cielini dei balconi, con distacchi e ferri scoperti'),
        ('pavimenti_b', 'Pavimenti e soglie dei balconi, infiltrazioni sotto'),
        ('ringhiere', 'Ringhiere e parapetti: ancoraggi e ruggine'),
        ('numero_b', 'Numero e misure dei balconi (con metro in foto)')]),
    'freddo': ('Impermeabilizzazione copertura piana a freddo', [
        ('superficie_f', 'Superficie della copertura e stato del manto'),
        ('risvolti', 'Risvolti, parapetti e bocchettoni di scarico'),
        ('infiltrazioni_f', 'Infiltrazioni nei piani sottostanti'),
        ('accesso_f', 'Accesso alla copertura')]),
    'pluviali': ('Pluviali e grondaie', [
        ('discendenti', 'Discendenti: tratti rotti, staffe, innesti'),
        ('grondaie', 'Grondaie e canali di gronda'),
        ('sviluppo_p', 'Sviluppo in metri e piani serviti'),
        ('pozzetti', 'Scarico a terra e pozzetti')]),
    'falde': ('Copertura a falde', [
        ('tegole', 'Tegole o coppi rotti e spostati'),
        ('colmi', 'Colmi, compluvi e scossaline'),
        ('sottotetto', 'Sottotetto: macchie e infiltrazioni'),
        ('camini', 'Canne fumarie e comignoli')]),
    'pensiline': ('Pensiline, tettoie e tende', [
        ('struttura_p', 'Struttura e ancoraggi'),
        ('copertura_p', 'Copertura: lastre, vetri, teli'),
        ('scarico_p', 'Raccolta e scarico dell’acqua')]),
    'ispezione': ('Ispezione / verifica in copertura', [
        ('generale_i', 'Vista generale della copertura'),
        ('criticita_i', 'Punti critici trovati'),
        ('impianti_i', 'Antenne, impianti e linee vita presenti')]),
}


def elenco_voci(interventi):
    """Le voci da fotografare per gli interventi scelti: prima le comuni, poi le specifiche."""
    voci = [{'id': k, 'testo': t, 'gruppo': 'Sempre'} for k, t in COMUNI]
    for i in interventi or []:
        if i in INTERVENTI:
            nome, lista = INTERVENTI[i]
            voci += [{'id': k, 'testo': t, 'gruppo': nome} for k, t in lista]
    return voci


def stato_checklist(interventi, foto):
    conta = {}
    for f in foto or []:
        if f.get('cartella', '').startswith('01_') and f.get('voce'):
            conta[f['voce']] = conta.get(f['voce'], 0) + 1
    voci = elenco_voci(interventi)
    for v in voci:
        v['foto'] = conta.get(v['id'], 0)
    return {'voci': voci, 'fatte': sum(1 for v in voci if v['foto']), 'totale': len(voci)}


def cartella_relativa(anno, amministratore, condominio):
    return [str(anno), amministratore or 'Senza amministratore', condominio or 'Fabbricato']


def sottocartella(tipo, data):
    return ('01_sopralluogo_%s' if tipo == 'sopralluogo' else '02_web_%s') % data


def orientamento(lat1, lng1, lat2, lng2):
    """Angolo (0 = nord, in senso orario) da cui il punto 1 guarda il punto 2."""
    f1, f2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lng2 - lng1)
    x = math.sin(dl) * math.cos(f2)
    y = math.cos(f1) * math.sin(f2) - math.sin(f1) * math.cos(f2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def distanza(lat1, lng1, lat2, lng2):
    """Metri tra due punti."""
    r = 6371000
    f1, f2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def link(luogo, origine=None):
    """Tutti i modi di vedere il palazzo, a partire dalle coordinate confermate."""
    lat, lng = luogo.get('lat'), luogo.get('lng')
    if lat is None or lng is None:
        return {}
    ll = '%.6f,%.6f' % (lat, lng)
    q = urllib.parse.urlencode
    dest = {'api': 1, 'destination': ll, 'travelmode': 'driving'}
    if luogo.get('placeId'):
        dest['destination_place_id'] = luogo['placeId']
    if origine:
        dest['origin'] = '%.6f,%.6f' % origine
    return {
        'percorso': 'https://www.google.com/maps/dir/?' + q(dest),
        'mappa': luogo.get('maps') or 'https://www.google.com/maps/search/?' + q({'api': 1, 'query': ll}),
        'streetview': 'https://www.google.com/maps/@?' + q({'api': 1, 'map_action': 'pano', 'viewpoint': ll}),
        'satellite': 'https://www.google.com/maps/@?' + q({'api': 1, 'map_action': 'map', 'center': ll,
                                                           'zoom': 20, 'basemap': 'satellite'}),
        'earth': 'https://earth.google.com/web/@%.6f,%.6f,40a,180d,35y,0h,60t,0r' % (lat, lng),
        'bing': 'https://www.bing.com/maps?cp=%.6f~%.6f&lvl=20&style=b' % (lat, lng),
        'apple': 'https://maps.apple.com/?' + q({'ll': ll, 't': 'k', 'z': 19}),
        'mapillary': 'https://www.mapillary.com/app/?' + q({'lat': '%.6f' % lat, 'lng': '%.6f' % lng, 'z': 19}),
        'catasto': 'https://geoportale.cartografia.agenziaentrate.gov.it/age-inspire/srv/ita/catalog.search#/map',
        'coordinate': ll,
    }


def inquadrature(pano, luogo):
    """Da dove Street View guarda il palazzo: facciata, parte alta, due scorci laterali."""
    h = orientamento(pano['lat'], pano['lng'], luogo['lat'], luogo['lng'])
    d = distanza(pano['lat'], pano['lng'], luogo['lat'], luogo['lng'])
    alto = 35 if d < 25 else 25
    return [('facciata', round(h), 10, 90), ('alto', round(h), alto, 75),
            ('scorcio-sx', round((h - 40) % 360), 15, 90), ('scorcio-dx', round((h + 40) % 360), 15, 90)]
