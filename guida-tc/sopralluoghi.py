"""Sopralluoghi: parti pure (senza file né rete) usate da server.py.

Un sopralluogo e' una scheda: cliente, fabbricato, aree di intervento, foto, note.
Le foto stanno nella cartella del fabbricato (Foto/01_sopralluogo_AAAA-MM-GG) e si
chiamano, decisione di Vincenzo del 2026-09-23:

    intestatario_indirizzo_AAAA-MM-GG_NNN.jpg

intestatario = amministratore (o il cliente, se privato); NNN riparte da 001 a ogni
sopralluogo e segue l'ordine di scatto.
"""
import re
import archivio_regole
import foto_fabbricato as FF

STATI = {'in_cantiere': 'In cantiere', 'da_rifinire': 'Da rifinire', 'chiusa': 'Chiusa'}

# aree di intervento: le voci del mansionario (cicli + cornicione/frontalino +
# impermeabilizzazione) piu' «Generale», che raccoglie le foto sempre richieste
AREA_GENERALE = 'generale'


# vista aerea (aerofotogrammetria da Google Earth/Maps): aree che compaiono solo se
# nel sopralluogo e' acceso l'interruttore «Vista aerea»
AREE_AEREE = {
    'aerea_alto': ('Vista aerea — dall’alto', [
        ('pianta', 'Inquadramento dall’alto: copertura e sagoma del palazzo'),
        ('contesto', 'Contesto: strade, cortili, accessi dei mezzi e aree di cantiere')]),
    'aerea_viste': ('Vista aerea — viste del palazzo', [
        ('nord', 'Vista da nord'), ('est', 'Vista da est'), ('sud', 'Vista da sud'), ('ovest', 'Vista da ovest'),
        ('intervento', 'Vista della parte su cui si interviene')]),
}
FONTE_AEREA = 'Immagine © Google (Earth / Maps)'


def catalogo_aree():
    out = [{'tipo': AREA_GENERALE, 'nome': 'Generale e cantiere',
            'voci': [{'id': k, 'testo': t} for k, t in FF.COMUNI]}]
    for k, (nome, voci) in FF.INTERVENTI.items():
        out.append({'tipo': k, 'nome': nome, 'voci': [{'id': v, 'testo': t} for v, t in voci]})
    for k, (nome, voci) in AREE_AEREE.items():
        out.append({'tipo': k, 'nome': nome, 'aerea': True, 'voci': [{'id': v, 'testo': t} for v, t in voci]})
    return out


def voci_area(tipo):
    return next((a['voci'] for a in catalogo_aree() if a['tipo'] == tipo), [])


def nuovo_id(esistenti, anno):
    n = [int(m.group(1)) for x in esistenti for m in [re.fullmatch(r'SP-%s-(\d+)' % anno, x.get('id', ''))] if m]
    return 'SP-%s-%03d' % (anno, max(n, default=0) + 1)


def radice_nome(intestatario, indirizzo, data):
    return '_'.join([archivio_regole.slug(intestatario, 28) or 'senza-intestatario',
                     archivio_regole.slug(indirizzo, 34) or 'senza-indirizzo', data])


CATEGORIE_FOTO = ['Inquadramento', 'Ancoraggio', 'Intervento 1', 'Intervento 2', 'Intervento 3', 'Dettaglio', 'Altro']


def ordine(foto):
    """ordine scelto a mano (campo pos, frecce ◀ ▶ e «Raggruppa per categoria");
    le foto senza pos (appena caricate) vanno in fondo, in ordine di scatto;
    a parita' (o senza EXIF) quello di caricamento"""
    return sorted(foto, key=lambda f: (0 if f.get('pos') is not None else 1, f.get('pos') if f.get('pos') is not None else 0,
                                       f.get('quando') or '', f.get('caricata') or '', f.get('fid') or ''))


def numerazione(foto, radice, est='.jpg', oggetto=False):
    """-> [(foto, nome_nuovo)] con NNN progressivo nell'ordine delle foto (vedi ordine);
    con oggetto=True (v3.34.0) si aggiunge l'oggetto letto dall'LLM: ..._NNN_frontalino-balcone.jpg (o _altro)"""
    suf = lambda f: ('_' + archivio_regole.slug(f.get('oggetto'), 30)) if oggetto and f.get('oggetto') else ''
    return [(f, '%s_%03d%s%s' % (radice, i, suf(f), est)) for i, f in enumerate(ordine(foto), 1)]


def riepilogo(sp):
    foto = sp.get('foto') or []
    per_area = {}
    for f in foto:
        per_area[f.get('area') or ''] = per_area.get(f.get('area') or '', 0) + 1
    aree = []
    for a in sp.get('aree') or []:
        voci = voci_area(a.get('tipo'))
        fatte = {f.get('voce') for f in foto if f.get('area') == a['id'] and f.get('voce')}
        aree.append({'id': a['id'], 'foto': per_area.get(a['id'], 0), 'voci': len(voci),
                     'vociFatte': len([v for v in voci if v['id'] in fatte])})
    mancano = [a['nome'] for a in sp.get('aree') or [] if not per_area.get(a['id'])]
    return {'foto': len(foto), 'aree': aree, 'senzaFoto': mancano,
            'byte': sum(f.get('byte') or 0 for f in foto)}
