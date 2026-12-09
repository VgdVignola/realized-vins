"""Impostazioni di cartelle, rinomina e foto dell'archivio, e i file .md che le
descrivono. I .md si rigenerano a ogni salvataggio: si leggono, non si modificano."""
import copy
import datetime
import re
import unicodedata

import archivio_foto

SEGNAPOSTO = {
    'modello_foto': ('indirizzo', 'data', 'ora', 'fase', 'cliente', 'palazzo'),
    'modello_lavoro': ('data', 'palazzo', 'indirizzo', 'cliente'),
    'modello_mese': ('mm', 'nomemese'),
}

IMPOSTAZIONI_DEFAULT = {
    'cartelle': {'modello_lavoro': '{data} {palazzo} - {indirizzo}', 'indice_cliente': True,
                 'mese': True, 'modello_mese': '{mm}_{nomemese}'},
    'rinomina': {'modello_foto': '{cliente}_{indirizzo}_{data}_{ora}', 'senza_gps': 'pratica'},
    'foto': dict(archivio_foto.IMPOSTAZIONI_DEFAULT),
}

MESI_IT = ('', 'gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno',
           'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre')


def valori_mese(data):
    """Da una data AAAA-MM-GG ai segnaposto della cartella del mese: {mm} '09',
    {nomemese} 'settembre'. Su data non valida usa il mese corrente."""
    m = re.match(r'^\d{4}-(\d{2})-\d{2}$', str(data or ''))
    mm = int(m.group(1)) if m else datetime.date.today().month
    return {'mm': '%02d' % mm, 'nomemese': MESI_IT[mm]}

SOTTOCARTELLE_DESCRITTE = [
    ('0_Scheda', 'SCHEDA-LAVORO.md, il riassunto di tutto'),
    ('1_Sopralluogo', 'verbale M-COM-2, rilievi'),
    ('2_Preventivo', 'offerta M-COM-4 v01, v02…, computo'),
    ('3_Contratto', 'delibera o conferma d’ordine, M-COM-5, EDXMCOM6'),
    ('4_Cantiere', 'POS, relazioni, SAL · Foto_Ante / Foto_Durante / Foto_Post'),
    ('5_Chiusura', 'EDXMCOM8 fine lavori, collaudo, reclami'),
    ('6_Amministrativo', 'fatture, solleciti, rinegoziazioni'),
]


def slug(testo, maxlen=60):
    t = unicodedata.normalize('NFKD', str(testo or '')).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t[:maxlen].strip('-')


def unisci(salvate):
    imp = copy.deepcopy(IMPOSTAZIONI_DEFAULT)
    for sezione, valori in (salvate or {}).items():
        if sezione in imp and isinstance(valori, dict):
            imp[sezione].update({k: v for k, v in valori.items() if k in imp[sezione]})
    return imp


def valida(imp):
    """(impostazioni normalizzate, elenco degli errori in italiano)."""
    imp = unisci(imp)
    errori = []
    f = imp['foto']

    def numero(chiave, minimo, massimo, nome, intero=False):
        try:
            v = int(f[chiave]) if intero else float(str(f[chiave]).replace(',', '.'))
        except (TypeError, ValueError):
            errori.append('%s: non è un numero' % nome)
            return
        if not minimo <= v <= massimo:
            errori.append('%s: deve stare fra %s e %s' % (nome, minimo, massimo))
        f[chiave] = v

    numero('dpi', 72, 600, 'Risoluzione (dpi)', intero=True)
    numero('misura_cm', 1, 15, 'Misura del lato di riferimento (cm)')
    numero('max_larghezza_cm', 1, 15, 'Larghezza massima (cm)')
    numero('max_altezza_cm', 1, 15, 'Altezza massima (cm)')
    numero('qualita', 60, 95, 'Qualità JPG', intero=True)
    if f['lato'] not in ('altezza', 'larghezza'):
        errori.append('Lato di riferimento: altezza o larghezza')
    f['verticale'] = bool(f['verticale'])
    f['conserva_originali'] = bool(f['conserva_originali'])

    for sezione, chiave, obbligatori, nome in (
            ('rinomina', 'modello_foto', ('data',), 'Nome delle foto'),
            ('cartelle', 'modello_lavoro', ('data',), 'Nome della cartella del lavoro'),
            ('cartelle', 'modello_mese', ('mm',), 'Nome della cartella del mese')):
        modello = str(imp[sezione][chiave] or '').strip()
        imp[sezione][chiave] = modello
        usati = re.findall(r'\{([a-z]+)\}', modello)
        sconosciuti = [u for u in usati if u not in SEGNAPOSTO[chiave]]
        if sconosciuti:
            errori.append('%s: segnaposto sconosciuti %s' % (nome, ', '.join('{%s}' % s for s in sconosciuti)))
        for o in obbligatori:
            if o not in usati:
                errori.append('%s: manca {%s}' % (nome, o))
        if '/' in modello or '\\' in modello:
            errori.append('%s: niente barre nel nome' % nome)
    if not re.search(r'\{(indirizzo|palazzo)\}', imp['cartelle']['modello_lavoro']):
        errori.append('Nome della cartella del lavoro: serve {indirizzo} o {palazzo}')
    if imp['rinomina']['senza_gps'] not in ('pratica', 'sconosciuto'):
        imp['rinomina']['senza_gps'] = 'pratica'
    imp['cartelle']['indice_cliente'] = bool(imp['cartelle']['indice_cliente'])
    imp['cartelle']['mese'] = bool(imp['cartelle']['mese'])
    return imp, errori


def componi(modello, valori):
    """Riempie un modello. Un segnaposto vuoto sparisce insieme al suo separatore."""
    out = modello
    for k, v in valori.items():
        if v:
            continue
        for schema in (r'\{%s\}\s*[-_]\s*' % k, r'\s*[-_]\s*\{%s\}' % k, r'\{%s\}' % k):
            nuovo = re.sub(schema, '', out, count=1)
            if nuovo != out:
                out = nuovo
                break
    for k, v in valori.items():
        out = out.replace('{%s}' % k, v or '')
    out = re.sub(r'\s{2,}', ' ', out)
    out = re.sub(r'_{2,}', '_', out)
    return out.strip(' _-')


ESEMPIO_FOTO = {'indirizzo': 'via-toledo-195-napoli', 'data': '2026-09-12', 'ora': '1034',
                'fase': 'ante', 'cliente': 'studio-rossi', 'palazzo': 'cond-parco-margherita'}
ESEMPIO_LAVORO = {'data': '2026-09-12', 'palazzo': 'Cond. Parco Margherita',
                  'indirizzo': 'Via Toledo 195 Napoli', 'cliente': 'Studio Rossi'}


def esempi(imp):
    f = imp['foto']
    return {
        'foto': componi(imp['rinomina']['modello_foto'], ESEMPIO_FOTO) + '.jpg',
        'mese': componi(imp['cartelle']['modello_mese'], valori_mese(ESEMPIO_LAVORO['data'])),
        'lavoro': componi(imp['cartelle']['modello_lavoro'], ESEMPIO_LAVORO),
        'lavoroSenzaPalazzo': componi(imp['cartelle']['modello_lavoro'], dict(ESEMPIO_LAVORO, palazzo='')),
        'verticale': archivio_foto.formato_obiettivo(3000, 4000, f),
        'orizzontale': archivio_foto.formato_obiettivo(4000, 3000, f),
    }


def _misura(fo):
    return '%s × %s cm = %d × %d px a %d dpi' % (
        str(fo['cm'][0]).replace('.', ','), str(fo['cm'][1]).replace('.', ','),
        fo['px'][0], fo['px'][1], fo['dpi'])


def genera_md(imp, tipi):
    """I tre file di regole, dalle impostazioni attuali."""
    oggi = datetime.date.today().strftime('%d/%m/%Y')
    es = esempi(imp)
    f = imp['foto']
    testata = ('> Generato il %s dalle impostazioni del pannello **Archivio → Regole**.\n'
               '> Non modificarlo a mano: cambia le impostazioni dal pannello e questo file '
               'si riscrive da solo.\n' % oggi)

    cartelle = '\n'.join([
        '# Regole di creazione delle cartelle', '', testata, '## La struttura', '',
        '```', 'Realized S.r.l. TC/',
        '├── 00_INGRESSO/            _da_classificare/ · _scartati/',
        '├── 01_CLIENTI/<Cliente>/   _RAW/ · Anagrafica/ · Comunicazioni/ · LAVORI.md',
        '├── 02_LAVORI/<anno>/%s<Cliente>/<lavoro>/' % ('<mese>/' if imp['cartelle']['mese'] else ''),
        '├── 03_LIBRERIA_TECNICA/',
        '└── 99_SISTEMA/             regole, indice pratiche, registro', '```', '',
        ('## La cartella del mese\n\n'
         'I lavori sono divisi **mese per mese** dentro l’anno: `02_LAVORI/<anno>/<mese>/<Cliente>/…`.\n\n'
         '- Modello del nome del mese: `%s`\n- Esempio: `%s`\n\n'
         'Segnaposto: `{mm}` (numero a due cifre) e `{nomemese}` (settembre). Disattivabile dalle '
         'impostazioni: senza, i lavori stanno direttamente sotto l’anno.\n'
         % (imp['cartelle']['modello_mese'], es.get('mese', ''))
         if imp['cartelle']['mese'] else
         '## La divisione per mese\n\nDisattivata: i lavori stanno direttamente sotto l’anno, '
         'senza il livello del mese. Si riattiva dalle impostazioni.\n'), '',
        '## La cartella di un lavoro', '',
        'Ogni lavoro è una cartella dentro il suo cliente%s, e fa' %
        (', nel mese e nell’anno in cui si apre' if imp['cartelle']['mese'] else ', nell’anno in cui si apre'),
        'riferimento a un **palazzo con il suo indirizzo** (scelto da Google Maps).', '',
        '- Modello del nome: `%s`' % imp['cartelle']['modello_lavoro'],
        '- Esempio: `%s`' % es['lavoro'],
        '- Senza nome del palazzo: `%s`' % es['lavoroSenzaPalazzo'], '',
        'Segnaposto disponibili: `{data}` (apertura), `{palazzo}`, `{indirizzo}`, `{cliente}`.',
        'Un segnaposto vuoto sparisce insieme al suo separatore.', '',
        '## Le sottocartelle, create tutte all’apertura', '',
        '| Cartella | Contenuto |', '|---|---|'] +
        ['| `%s` | %s |' % (c, d) for c, d in SOTTOCARTELLE_DESCRITTE] + [
        '',
        '## Regole ferree', '',
        '1. L’anno è quello di apertura e non cambia più: una pratica non si sposta mai.',
        '2. Aperta o chiusa è uno stato nell’indice, non uno spostamento.',
        '3. Si apre una pratica quando arriva una **richiesta**, non per ogni telefonata.',
        '4. Nella cartella del cliente, `LAVORI.md` elenca tutti i suoi lavori di tutti gli anni%s.' %
        ('' if imp['cartelle']['indice_cliente'] else ' (disattivato nelle impostazioni)'), ''])

    righe_tipi = ['| `%s` | %s | `%s` |' % (k, v.get('nome', ''), v.get('cartella', ''))
                  for k, v in sorted(tipi.items())]
    rinomina = '\n'.join([
        '# Regole di rinomina dei file', '', testata, '## Le foto', '',
        '- Modello del nome: `%s`' % imp['rinomina']['modello_foto'],
        '- Esempio: `%s`' % es['foto'], '',
        'Segnaposto: `{indirizzo}` (dove è stata scattata), `{data}` (AAAA-MM-GG), `{ora}` (HHMM),',
        '`{fase}` (ante, durante, post), `{cliente}`, `{palazzo}`.', '',
        '**Da dove viene l’indirizzo**',
        '1. dalle coordinate GPS della foto, tradotte in indirizzo con Google Maps;',
        ('2. se la foto non ha il GPS: dall’indirizzo della pratica in cui si trova, oppure '
         'dal luogo dell’impegno in Agenda a quell’ora;' if imp['rinomina']['senza_gps'] == 'pratica'
         else '2. se la foto non ha il GPS: `indirizzo-sconosciuto`, da correggere a mano;'),
        '3. data e ora vengono dalla data di scatto; se manca, dalla data del file.', '',
        '## I documenti', '',
        'Formato: `AAAA-MM-GG_TIPO_soggetto_descrizione.est`. Esempio:',
        '`2026-09-12_PRE_via-toledo-195_cornicione-30ml_v01.pdf`', '',
        '- Preventivi (PRE) e computi (CMP) prendono `_v01`, `_v02`… in ordine di archiviazione.',
        '- Tutto minuscolo tranne il codice tipo, niente accenti, parole separate da trattini.', '',
        '| Codice | Tipo | Dove va |', '|---|---|---|'] + righe_tipi + [
        '',
        '## I file sporchi', '',
        'La pulizia dei nomi toglie le parti che non dicono nulla (`IMG`, `DSC`, `WhatsApp Image`,',
        '`Scan`, `copia`, numeri progressivi), mette la data davanti e riconosce il tipo dalle',
        'parole del nome. La proposta si approva prima di applicarla.', '',
        '## Regole ferree', '',
        '1. Nessun file si rinomina senza approvazione, e ogni rinomina si annulla dal Registro.',
        '2. Non si sovrascrive mai: in caso di nome uguale si aggiunge `_02`, `_03`.',
        '3. Il contenuto dei file non si modifica mai.', ''])

    foto = '\n'.join([
        '# Regole delle foto', '', testata, '## Il formato standard', '',
        '| Impostazione | Valore |', '|---|---|',
        '| Orientamento | %s |' % ('verticale (le orizzontali si riquadrano)' if f['verticale'] else 'libero'),
        '| Lato di riferimento | %s %s cm |' % (f['lato'], str(f['misura_cm']).replace('.', ',')),
        '| Larghezza massima | %s cm |' % str(f['max_larghezza_cm']).replace('.', ','),
        '| Altezza massima | %s cm |' % str(f['max_altezza_cm']).replace('.', ','),
        '| Risoluzione | %d dpi |' % f['dpi'],
        '| Formato | JPG, qualità %d |' % f['qualita'],
        '| Originali | %s |' % ('conservati in `_originali/` accanto alla foto' if f['conserva_originali']
                                else 'non conservati'), '',
        '## Come si calcola', '',
        '1. La foto si raddrizza secondo la rotazione salvata dal telefono.',
        '2. Il lato di riferimento prende la misura impostata; l’altro segue il **rapporto',
        '   della foto**, che non si deforma mai.',
        '3. Se l’altro lato supera il suo massimo, si **riquadra** con un ritaglio centrale.',
        '4. Con l’orientamento verticale, una foto orizzontale si riquadra prima in verticale',
        '   conservando il rapporto della fotocamera (4:3 diventa 3:4).', '',
        '## Con le impostazioni attuali', '',
        '- Foto verticale 3:4 → %s%s' % (_misura(es['verticale']),
                                          (' — ' + '; '.join(es['verticale']['note'])) if es['verticale']['note'] else ''),
        '- Foto orizzontale 4:3 → %s%s' % (_misura(es['orizzontale']),
                                            (' — ' + '; '.join(es['orizzontale']['note'])) if es['orizzontale']['note'] else ''),
        '',
        '## Cosa riporta lo strumento', '',
        'Per ogni foto: indirizzo dove è stata scattata, data e ora, misura attuale, se è già a',
        'norma, e cosa cambierebbe. L’ottimizzazione scrive una **nuova** foto con il nome',
        'standard; data, ora e GPS restano nei metadati, l’indirizzo va nella descrizione.', ''])

    return {'REGOLE-CARTELLE.md': cartelle, 'REGOLE-RINOMINA.md': rinomina, 'REGOLE-FOTO.md': foto}
