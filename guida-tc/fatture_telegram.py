"""VinS Realized · Confronto bollette dal bot Telegram (v2.24.0, 14/12/2026). Nessun modello di linguaggio, nessuna chiamata a Telegram.

Il bot (server.py, 9903) NON riceve mai bollette in chat. Con «/confronto <Comune>»:
  1. consultazione: se il 9003 ha già fatto confronti per quel Comune, il bot manda riepilogo, Excel e Report PDF degli ultimi;
  2. caricamento: con «/carica <Comune>» (o se non c'è ancora un confronto) il bot crea un LINK MONOUSO alla pagina /c/<codice> del 9003,
     valido 15 minuti e legato alla chat Telegram di chi l'ha chiesto. Le bollette vanno dal telefono/PC direttamente al server (rete Tailscale).
     A fine caricamento il 9003 crea il confronto con l'offerta di riferimento e aggiunge l'esito a <cartella fatture>/telegram/esiti.jsonl;
     il bot legge le righe nuove ogni minuto e manda alla stessa chat riepilogo, Excel e Report PDF.

File nella cartella fatture (vedi fatture_estrai.cartella_fatture), si aggiungono e non si cancellano:
  telegram/link/<codice>.json   un file per link: chat, nome, Comune, scadenza, stato (nuovo → in_corso → elaborazione → chiuso)
  telegram/esiti.jsonl          una riga per confronto finito, letta dal bot
Uso da riga di comando, per prova:  python3 fatture_telegram.py link <chat> "<nome>" <Comune>   ·   python3 fatture_telegram.py confronti <Comune>"""
import json, os, re, secrets, sys, threading, time, unicodedata
import fatture_estrai as FE

VALIDITA_MIN = 15           # minuti per aprire il link e iniziare a caricare
DURATA_MAX_MIN = 60         # minuti massimi dall'apertura per finire il caricamento
MAX_FILE_LINK = 40          # bollette al massimo per un link
_BLOCCO = threading.Lock()
SIMULAZIONE = ('È una simulazione sui consumi delle fatture caricate e sui prezzi dell\'offerta salvata nel 9003, '
               'non una promessa di risparmio: i numeri vanno controllati prima di parlarne con il Comune.')


def _cart(cart=None): return cart or FE.cartella_fatture()
def _dir_link(cart): return os.path.join(_cart(cart), 'telegram', 'link')
def _file_esiti(cart): return os.path.join(_cart(cart), 'telegram', 'esiti.jsonl')


def norm(t):
    """nome del Comune confrontabile: minuscolo, senza accenti, senza «comune di»"""
    t = unicodedata.normalize('NFKD', str(t or '')).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'^\s*comune\s+di\s+', '', t)
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


# ---------------------------------------------------------------- link monouso
def crea_link(chat, nome, comune, cart=None):
    """nuovo link di caricamento per una chat Telegram; ritorna il codice (32 caratteri casuali)"""
    cod = secrets.token_urlsafe(24)
    adesso = time.time()
    L = {'codice': cod, 'chat': str(chat), 'nome': (nome or '')[:80], 'comune': (comune or '').strip()[:80], 'creato': adesso,
         'scade': adesso + VALIDITA_MIN * 60, 'stato': 'nuovo', 'lotto': '', 'file': 0}
    d = _dir_link(cart); os.makedirs(d, exist_ok=True)
    FE.scrivi_json(os.path.join(d, cod + '.json'), L)
    return cod


def leggi_link(cod, cart=None):
    if not re.fullmatch(r'[A-Za-z0-9_-]{20,64}', cod or ''): return None
    return FE.leggi_json(os.path.join(_dir_link(cart), cod + '.json'))


def _scrivi_link(L, cart=None): FE.scrivi_json(os.path.join(_dir_link(cart), L['codice'] + '.json'), L)


def controlla(L):
    """'' se il link si può usare per caricare, altrimenti il motivo (detto in modo semplice)"""
    if not L: return 'Link non valido. Chiedi un link nuovo al bot con /carica <Comune>.'
    adesso = time.time()
    if L.get('stato') in ('elaborazione', 'chiuso'): return 'Questo link è già stato usato. Per altre bollette chiedi un link nuovo al bot con /carica <Comune>.'
    if L.get('stato') == 'nuovo' and adesso > L.get('scade', 0): return 'Il link è scaduto (vale %d minuti). Chiedi un link nuovo al bot con /carica <Comune>.' % VALIDITA_MIN
    if L.get('stato') == 'in_corso' and adesso > L.get('iniziato', L.get('creato', 0)) + DURATA_MAX_MIN * 60: return 'Il caricamento è durato troppo. Chiedi un link nuovo al bot.'
    if (L.get('file') or 0) >= MAX_FILE_LINK: return 'Con un link si caricano al massimo %d bollette. Premi «Fatto» e poi chiedi un altro link.' % MAX_FILE_LINK
    return ''


def carica_file(cod, nome_file, dati, cart=None):
    """una bolletta arrivata dalla pagina del link: crea il gruppo (lotto) al primo file e la passa all'estrazione del 9003"""
    import fatture_archivio as FA
    cart = _cart(cart)
    with _BLOCCO:
        L = leggi_link(cod, cart); m = controlla(L)
        if m: raise PermissionError(m)
        if not L.get('lotto'):
            L['lotto'] = FA.nuovo_lotto(cart, f"Telegram · {L.get('nome') or L['chat']} · {L.get('comune')}")
            L['stato'] = 'in_corso'; L['iniziato'] = time.time()
        L['file'] = (L.get('file') or 0) + 1; _scrivi_link(L, cart)
    if not dati.startswith(b'%PDF'): return {'stato': 'rosso', 'esito': 'non è un PDF', 'note': ['il file non è un PDF']}
    v = FA.salva_caricato(cart, L['lotto'], nome_file, dati)
    return {k: v.get(k) for k in ('stato', 'esito', 'note', 'secondi')} | {'comune': (v.get('dati') or {}).get('comune') or ''}


def offerta_riferimento(cart):
    import fatture_archivio as FA
    O = FA.offerte(cart)
    if 'econenergia' in O: return O['econenergia']
    return next((o for o in O.values() if o.get('riferimento')), None)


def chiudi(cod, cart=None):
    """fine caricamento: registro del gruppo, confronto per il Comune (o i Comuni) delle bollette, riga in esiti.jsonl per il bot"""
    import fatture_archivio as FA
    cart = _cart(cart); t0 = time.time()
    with _BLOCCO:
        L = leggi_link(cod, cart)
        if not L: raise PermissionError('Link non valido.')
        if L.get('stato') != 'in_corso' or not L.get('lotto'): raise PermissionError('Nessuna bolletta caricata con questo link, oppure link già chiuso.')
        L['stato'] = 'elaborazione'; _scrivi_link(L, cart)
    esito = {'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'codice': cod, 'chat': L['chat'], 'nome': L.get('nome'), 'comune_chiesto': L.get('comune'),
             'confronti': [], 'errori': [], 'altri_comuni': []}
    try:
        reg = FA.log_lotto(cart, L['lotto']); esito['registro'] = os.path.basename(reg) if reg else ''
        lt = FA.lotto(cart, L['lotto']) or {}; V = lt.get('voci', [])
        esito['bollette'] = len(V)
        esito['lette'] = sum(1 for v in V if v.get('esito') == 'riconosciuta')
        esito['doppioni'] = sum(1 for v in V if v.get('esito') == 'doppione')
        esito['non_lette'] = sum(1 for v in V if v.get('esito') not in ('riconosciuta', 'doppione'))
        shas = {v.get('sha') for v in V}
        trovati = []
        for v in FA.voci(cart):
            c = (v.get('dati') or {}).get('comune')
            if v.get('sha') in shas and c and (v['dati'].get('fornitore')) and c not in trovati: trovati.append(c)
        chiesto = [c for c in trovati if norm(c) == norm(L.get('comune'))]
        da_fare = chiesto or trovati[:3]
        esito['altri_comuni'] = [c for c in trovati if c not in da_fare]
        if not da_fare: esito['errori'].append('Nessuna bolletta è stata letta: controlla che siano PDF originali del fornitore (non foto o scansioni).')
        off = offerta_riferimento(cart)
        for c in da_fare:
            try:
                out, n, log = FA.compila_xlsx(cart, c, off)
                a = next((e for e in reversed(FA.attivita(cart)) if e.get('file') == os.path.basename(out)), {})
                esito['confronti'].append(riassunto(a) or {'comune': c, 'file': os.path.basename(out), 'pod': n})
            except Exception as e:
                esito['errori'].append(f'{c}: confronto non creato ({e})')
    except Exception as e:
        esito['errori'].append(f'errore nell\'elaborazione: {e}')
    esito['secondi'] = round(time.time() - t0, 1)
    with _BLOCCO:
        L = leggi_link(cod, cart) or L; L['stato'] = 'chiuso'; L['chiuso'] = time.time(); _scrivi_link(L, cart)
        os.makedirs(os.path.dirname(_file_esiti(cart)), exist_ok=True)
        with open(_file_esiti(cart), 'a', encoding='utf-8') as f: f.write(json.dumps(esito, ensure_ascii=False) + '\n')
    return esito


# ---------------------------------------------------------------- consultazione dei confronti già fatti
CAMPI = ('quando', 'comune', 'file', 'report', 'registro', 'pod', 'kwh_anno', 'periodo', 'offerta', 'costo_attuale', 'costo_offerta', 'differenza', 'salute', 'anomalie', 'fornitori')


def riassunto(a):
    if not a: return None
    r = {k: a.get(k) for k in CAMPI}
    try:
        if a.get('costo_attuale') and a.get('differenza') is not None: r['percento'] = round(-100 * float(a['differenza']) / float(a['costo_attuale']), 1)   # offerta rispetto a oggi
    except Exception: pass
    return r


def confronti(comune, n=3, cart=None):
    """ultimi n confronti del 9003 per un Comune (dal più recente); lista vuota se non ce ne sono"""
    A = FE.leggi_json(os.path.join(_cart(cart), 'attivita.json'), []) or []
    k = norm(comune)
    R = [a for a in A if norm(a.get('comune')) == k] or ([a for a in A if k and k in norm(a.get('comune'))] if len(k) >= 4 else [])
    R.sort(key=lambda a: a.get('quando') or '', reverse=True)
    return [riassunto(a) for a in R[:n]]


def percorso_file(nome, cart=None):
    """percorso di un file di uscita del 9003 (Excel, Report PDF), solo dentro uscita/"""
    d = os.path.realpath(os.path.join(_cart(cart), 'uscita')); p = os.path.realpath(os.path.join(d, os.path.basename(nome or '')))
    return p if p.startswith(d + os.sep) and os.path.isfile(p) else None


def _eu(x):
    try: return f'{float(x):,.0f} €'.replace(',', '.')
    except Exception: return '-'


SEMAFORO = {'ok': '🟢 dati buoni', 'attenzione': '🟡 dati da controllare', 'errori': '🔴 con errori'}


def testo_confronto(r):
    """riepilogo di un confronto per Telegram (testo semplice)"""
    q = r.get('quando') or ''
    righe = [f"📊 {r.get('comune')} · confronto del {q[8:10]}/{q[5:7]}/{q[:4]}" + (f" {q[11:16]}" if len(q) > 15 else ''),
             f"{SEMAFORO.get(r.get('salute'), '')}" + (f" · {r['anomalie']} anomalie" if r.get('anomalie') else ''),
             f"{r.get('pod') or '-'} POD · {(r.get('kwh_anno') or 0):,.0f} kWh/anno".replace(',', '.') + (f" · periodo {r['periodo']}" if r.get('periodo') else '')]
    if r.get('fornitori'): righe.append('Fornitori oggi: ' + str(r['fornitori']))
    if r.get('offerta') and r.get('costo_attuale') is not None:
        righe.append(f"Vendita energia 12 mesi, IVA esclusa: oggi {_eu(r.get('costo_attuale'))} · con {r.get('offerta')} {_eu(r.get('costo_offerta'))}")
        if r.get('percento') is not None: righe.append(f"Simulazione: {r['percento']:+.1f}% rispetto a oggi".replace('.', ','))
    elif not r.get('offerta'): righe.append('Nessuna offerta confrontata in questo file.')
    return '\n'.join(righe)


def testo_esito(es):
    """lo stesso testo che manda il bot (server.py _esiti_confronti) e la pagina del link (9003)"""
    t = [f"Bollette caricate: {es.get('bollette', 0)} · lette {es.get('lette', 0)} · doppioni {es.get('doppioni', 0)} · non lette {es.get('non_lette', 0)}"]
    t += [testo_confronto(r) for r in es.get('confronti', [])]
    if es.get('altri_comuni'): t.append('Nelle bollette ci sono anche: ' + ', '.join(es['altri_comuni']) + ' (confronto non creato: chiedi un link per quel Comune).')
    t += ['⚠ ' + x for x in es.get('errori', [])]
    if es.get('confronti'): t.append(SIMULAZIONE)
    return '\n\n'.join(t)


def link_pagina(cod):
    import piattaforma
    return piattaforma.base(9003) + '/c/' + cod


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 4 and a[0] == 'link': c = crea_link(a[1], a[2], ' '.join(a[3:])); print(link_pagina(c))
    elif len(a) >= 2 and a[0] == 'confronti':
        for r in confronti(' '.join(a[1:])): print(testo_confronto(r), '\n')
    else: print(__doc__)
