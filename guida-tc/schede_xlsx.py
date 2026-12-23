"""VinS Realized · EXCEL UNICO delle schede dei Comuni (v2.30.0, 16/12/2026; v2.30.1 data di aggiornamento in testa a ogni foglio e per Comune; v2.31.1 dati MEF-PCC; v2.32.0 un file per regione ogni fine settimana: python3 schede_xlsx.py settimana [--forza]).

Decisione di Vincenzo (16/12/2026): un solo Excel con i dati più importanti delle schede (web 9903, PDF, Telegram), con i link alle fonti,
che SOSTITUISCE recap_xlsx.py, /api/scadenze-comuni.xlsx e /api/priorita-comuni.xlsx (prima erano 4 file che potevano non coincidere).
Usa le stesse funzioni delle schede: quadro_comuni (contratti, convenzioni, aggregatore, spesa, albo, RUP), tempestivita (sito del Comune e MEF),
mappa_realized (punteggio, centralino, coordinate), registro_date (date di lettura delle fonti), rubrica-comuni (uffici e contatti).

Fogli: Leggimi · Riepilogo (per regione) · Comuni (una riga per Comune) · Da chiamare · Scadenze (luce e gas) · Tempestività ·
Vicini (in linea d'aria) · Contatti · Fonti e date · Novità (cosa è cambiato dalla versione precedente).
Sola lettura: si rigenera ogni notte, le note di lavoro stanno nella pipeline del 9903. «dato mancante» = nessuna fonte lo riporta (il Comune non si toglie mai).

File (solo sul server, mai nel repository): dati/schede-xlsx/AAAA-MM-GG_Schede-Comuni.xlsx (uno al giorno, si aggiungono) + Schede-Comuni_ULTIMO.xlsx
e AAAA-MM-GG_istantanea.json (pochi campi per Comune, serve al foglio Novità).
Uso: python3 schede_xlsx.py salva        → file completo del giorno (giro di notte)
     python3 schede_xlsx.py Campania     → solo una regione, nella cartella corrente (prova)
Da codice: xlsx(regione='', prov='') → bytes (regioni e province anche più di una, separate da virgola)."""
import os, re, io, sys, json, glob, math, time, shutil, datetime, collections

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); sys.path.insert(0, QUI)
CART = os.path.join(DATI, 'schede-xlsx')
MANCA = 'dato mancante'
ENTRO = 180            # giorni: «in scadenza» per il foglio Da chiamare e per i vicini
RAGGIO_KM = 30         # vicini: al massimo a questa distanza in linea d'aria
N_VICINI = 5
DIVERGE = 15           # giorni di differenza tra sito del Comune e MEF oltre i quali si segnala
ORDINE_REG = ['Campania', 'Basilicata', 'Calabria', 'Puglia', 'Molise', 'Lazio', 'Abruzzo', 'Umbria', 'Marche', 'Toscana', 'Emilia-Romagna', 'Piemonte',
              'Valle d’Aosta', 'Lombardia', 'Trentino-Alto Adige', 'Veneto', 'Friuli-Venezia Giulia', 'Liguria', 'Sicilia', 'Sardegna']

# colori: testo scuro su fondo chiaro (regola 5)
TESTA = 'DBE4FF'; SCURO = '111827'
FILL_ITP = {'verde': 'DCFCE7', 'giallo': 'FEF9C3', 'rosso': 'FEE2E2', 'grigio': 'F1F5F9'}
FILL_SIT = {'scaduto': 'FEE2E2', 'in corso': 'DCFCE7', 'data non nota': 'F1F5F9'}


def _oggi(): return datetime.date.today()


def _j(n, d=None):
    try:
        with open(os.path.join(DATI, n), encoding='utf-8') as f: return json.load(f)
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, n), d)
    except Exception: return d


def _lista(s): return {x.strip() for x in (s or '').split(',') if x.strip()}


def _data(v):
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)', str(v or ''))
    try: return datetime.date(int(m[1]), int(m[2]), int(m[3])) if m else None
    except ValueError: return None


def _km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(min(1, math.sqrt(h)))


def _link(u): return u if re.match(r'https?://', str(u or '')) else ''


# --------------------------------------------------------------------------------------------- raccolta dati (le stesse fonti delle schede)
class Fonti:
    """carica una volta tutto ciò che serve; ogni pezzo che manca diventa «dato mancante», mai un errore che ferma il file"""
    def __init__(self):
        import quadro_comuni as QC
        self.QC = QC; self.q = QC.quadro() or {}; self.Q = self.q.get('comuni', {})
        self.R = {c['ipa']: c for c in (_j('rubrica-comuni.json', {'comuni': []}) or {}).get('comuni', [])}
        try:
            import mappa_realized as MP; self.M = {m['ipa']: m for m in MP.mappa()['comuni'] if m.get('ipa')}
        except Exception as ex: self.M = {}; print('mappa non disponibile:', repr(ex)[:120], flush=True)
        try:
            import registro_date as RD; self.RD = RD; self.D = RD.leggi()
        except Exception as ex: self.RD = None; self.D = {}; print('registro date non disponibile:', repr(ex)[:120], flush=True)
        try:
            import tempestivita as TEMP; self.T = TEMP
        except Exception: self.T = None
        try:
            import piattaforma; self.base = piattaforma.base(9903)
        except Exception: self.base = 'http://desktop-1hsp2e0:9903'
        self._itp = {}

    def itp(self, ipa):
        if ipa not in self._itp:
            try: self._itp[ipa] = self.T.indicatore(ipa) if self.T else {'stato': 'nd', 'colore': 'grigio', 'testo': 'dato non presente'}
            except Exception as ex: self._itp[ipa] = {'stato': 'nd', 'colore': 'grigio', 'testo': 'dato non presente', 'motivo': 'errore (%s)' % type(ex).__name__}
        return self._itp[ipa]

    def priorita(self):
        try: return self.QC.righe_priorita('', '', '')
        except Exception as ex: print('priorità non disponibile:', repr(ex)[:120], flush=True); return []


def scelti(F, regione='', prov=''):
    """ipa dei Comuni da mettere nel file, in ordine: regione (Campania prima), provincia, nome"""
    REG, PRV = _lista(regione), _lista(prov); out = []
    for ipa in set(F.Q) | set(F.R):
        q = F.Q.get(ipa) or {}; c = F.R.get(ipa) or {}
        reg = q.get('regione') or c.get('regione') or ''; pv = q.get('prov') or c.get('provincia') or ''
        if REG and reg not in REG: continue
        if PRV and pv not in PRV: continue
        out.append((ORDINE_REG.index(reg) if reg in ORDINE_REG else 99, reg, pv, q.get('nome') or c.get('nome') or ipa, ipa))
    return [x[-1] for x in sorted(out)]


def _situazione(k):
    fine = _data((k or {}).get('fine'))
    if not fine: return 'data non nota', None, None
    gg = (_oggi() - fine).days
    return ('scaduto' if gg > 0 else 'in corso'), gg, fine


def _solidita(k):
    try: return F_QC._solidita(k, (k or {}).get('fine') if (k or {}).get('fine') not in (None, '', MANCA) else '')
    except Exception: return ''


F_QC = None


def riga_comune(F, ipa, completa=True):
    """un dizionario con i dati più importanti della scheda del Comune (completa=False: senza tempestività, per i soli vicini di altre regioni)"""
    q = F.Q.get(ipa) or {}; c = F.R.get(ipa) or {}; m = F.M.get(ipa) or {}
    L = q.get('elettrica') or {}; G = q.get('gas') or {}; a = q.get('aggregatore') or {}; sp = q.get('spesa') or {}; b = q.get('benchmark') or {}
    al = q.get('albo') or {}; rup = al.get('rup') or {}; I = F.itp(ipa) if completa else {}; mef = I.get('mef') or {}
    PC = I.get('pcc') or {}; PG = PC.get('pagamenti') or {}; DB = PC.get('debito') or {}
    sl, gl, fl = _situazione(L); sg, gg_, fg = _situazione(G); cv = L.get('convenzione') or {}
    rischi = ' · '.join('%s (%d, ultimo %s)' % (r.get('tipo'), r.get('n') or 0, (_data(r.get('ultimo')) or '').strftime('%d/%m/%Y') if _data(r.get('ultimo')) else '?') for r in (al.get('rischi') or []))
    agg = {'aderisce': 'aderisce', 'potrebbe': 'potrebbe aderire', 'nessuno': 'nessuno (solo Consip o gare proprie)'}.get(a.get('stato'), MANCA)
    link_l = _link(L.get('linkAnac') or ((L.get('albo') or {}).get('url') if L.get('fonte') == 'albo' else ''))
    return {
        'ipa': ipa, 'comune': q.get('nome') or c.get('nome') or ipa, 'regione': q.get('regione') or c.get('regione') or MANCA, 'prov': q.get('prov') or c.get('provincia') or MANCA,
        'abitanti': q.get('abitanti') or c.get('abitanti'), 'fascia': q.get('fascia') or '', 'punteggio': m.get('punteggio'),
        'l_sit': sl, 'l_gg': gl, 'l_fine': fl, 'l_inizio': _data(L.get('inizio')), 'l_forn': L.get('fornitore') or MANCA, 'l_tipo': L.get('tipo') or MANCA,
        'l_conv': (cv.get('gara') or (cv.get('centrale') or '')) if cv else ('non convenzionato' if L.get('stato') not in (None, MANCA) and not L.get('convenzionato') else ''),
        'l_conv_fine': _data(cv.get('fine')) if cv else None, 'l_sol': _solidita(L) if fl else 'nessuna data', 'l_link': link_l, 'l_salv': 'sì' if L.get('salvaguardia') else '',
        'g_sit': sg, 'g_gg': gg_, 'g_fine': fg, 'g_forn': G.get('fornitore') or MANCA, 'g_link': _link(G.get('linkAnac')),
        'agg': agg + ((': ' + a['ente']) if a.get('ente') else ''),
        'sp_anno': sp.get('anno') or '', 'sp_luce': sp.get('energia'), 'sp_ab': sp.get('euroAb'), 'sp_scarto': b.get('scarto'), 'sp_pct': sp.get('pctCorrente'),
        'itp_v': I.get('valore'), 'itp_col': I.get('colore') or 'grigio', 'itp_txt': I.get('testo') or 'dato non presente', 'itp_giud': I.get('giudizio') or I.get('motivo') or '',
        'itp_per': I.get('periodo') or '', 'itp_letto': _data(I.get('aggiornato')), 'itp_url': _link(I.get('url')),
        'mef_v': mef.get('valore'), 'mef_per': mef.get('periodo') or '', 'mef_url': _link(mef.get('url')),
        # v2.31.1: altri dati MEF-PCC (tempestivita.pcc, v2.31.0): tempo medio, quota pagata, debito scaduto, ognuno col link al file RGS
        'pcc_tm': PG.get('tempoMedio'), 'pcc_rit': PG.get('ritardo'), 'pcc_quota': PG.get('quotaPagata'), 'pcc_per': PG.get('periodo') or '', 'pcc_url': _link(PG.get('url')),
        'deb': DB.get('importo'), 'deb_al': _data(DB.get('al')), 'deb_nota': DB.get('nota') or '', 'deb_url': _link(DB.get('url')),
        'rischi': rischi or ('nessuno tra %s atti letti' % al.get('nAtti') if al else 'albo non ancora letto'),
        'rup': (rup.get('nome') or '') + ((' · ' + rup['ufficio']) if rup.get('ufficio') else ''),
        'centralino': m.get('centralino') or '', 'pec': c.get('pec') or '', 'sito': _link(c.get('sito')),
        'scheda': F.base + '/scheda-modello/' + ipa, 'pdf': F.base + '/scheda-pdf/' + ipa,
        'lat': m.get('lat'), 'lng': m.get('lng'), 'aggiornato': _aggiornato(F, ipa, I),
    }


def _aggiornato(F, ipa, I):
    """v2.30.1: data di aggiornamento dei dati del Comune = la lettura più recente tra le sue fonti (registro_date), la tempestività e il quadro"""
    d = [_data(x.get('lettoIl')) for x in ((F.D.get(ipa) or {}).values())] + [_data((I or {}).get('aggiornato')), _data(F.q.get('creato'))]
    d = [x for x in d if x and x <= _oggi()]
    return max(d) if d else None


# --------------------------------------------------------------------------------------------- vicini in linea d'aria (griglia di 0,3° per non confrontare tutti con tutti)
def vicini(righe_tutte, scelte):
    cella = lambda la, lo: (int(la / 0.3), int(lo / 0.3))
    G = collections.defaultdict(list)
    for r in righe_tutte:
        if r['lat'] and r['lng']: G[cella(r['lat'], r['lng'])].append(r)
    out = []
    for r in scelte:
        if not (r['lat'] and r['lng']): continue
        cx, cy = cella(r['lat'], r['lng']); cand = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for v in G.get((cx + dx, cy + dy), []):
                    if v['ipa'] == r['ipa']: continue
                    if not (v['l_sit'] == 'scaduto' or (v['l_sit'] == 'in corso' and v['l_gg'] is not None and v['l_gg'] >= -ENTRO)): continue
                    d = _km((r['lat'], r['lng']), (v['lat'], v['lng']))
                    if d <= RAGGIO_KM: cand.append((d, v))
        cand.sort(key=lambda x: x[0])
        for d, v in cand[:N_VICINI]: out.append((r, v, round(d, 1)))
    return out


# --------------------------------------------------------------------------------------------- novità rispetto all'istantanea precedente
CAMPI_ISTANTANEA = ('l_forn', 'l_fine', 'l_sit', 'g_forn', 'g_fine', 'itp_v', 'itp_col', 'rischi', 'agg')
NOMI_CAMPI = {'l_forn': 'Fornitore luce', 'l_fine': 'Scadenza luce', 'l_sit': 'Situazione luce', 'g_forn': 'Fornitore gas', 'g_fine': 'Scadenza gas',
              'itp_v': 'Tempestività (giorni)', 'itp_col': 'Colore tempestività', 'rischi': 'Rischi dall’albo', 'agg': 'Soggetto aggregatore'}


def istantanea(righe):
    return {r['ipa']: {k: (r[k].isoformat() if isinstance(r[k], datetime.date) else r[k]) for k in CAMPI_ISTANTANEA} for r in righe}


def precedente(prima_di, cartella=None):
    """ultima istantanea salvata con data anteriore a prima_di (AAAA-MM-GG); (data, dati) o (None, {})"""
    L = sorted(f for f in glob.glob(os.path.join(cartella or CART, '*_istantanea.json')) if os.path.basename(f)[:10] < prima_di)
    if not L: return None, {}
    try: return os.path.basename(L[-1])[:10], json.load(open(L[-1], encoding='utf-8'))
    except Exception: return None, {}


def novita(righe, prec):
    out = []
    for r in righe:
        p = prec.get(r['ipa'])
        if p is None:
            if prec: out.append((r, 'Comune nuovo nel file', '', ''))
            continue
        ora = istantanea([r])[r['ipa']]
        for k in CAMPI_ISTANTANEA:
            if (p.get(k) or '') != (ora.get(k) or ''): out.append((r, NOMI_CAMPI[k], p.get(k), ora.get(k)))
    return out


# --------------------------------------------------------------------------------------------- scrittura
def _wb():
    import openpyxl
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    return openpyxl.Workbook(write_only=True), WriteOnlyCell, Font, PatternFill, Alignment, get_column_letter, ILLEGAL_CHARACTERS_RE


class Scrittore:
    def __init__(self, testata=''):
        self.testata = testata     # v2.30.1: riga 1 di ogni foglio = data di aggiornamento del file (bloccata)
        self.wb, self.C, self.Font, self.Fill, self.Al, self.L, self.ILL = _wb()
        self.rosso = self.Font(color='B91C1C', italic=True); self.blu = self.Font(color='1D4ED8', underline='single'); self.neretto = self.Font(bold=True, color=SCURO)

    def foglio(self, nome, colonne, righe, blocca='B2', filtro=True):
        """colonne: [(titolo, larghezza, formato)]; righe: liste di valori. Valori speciali: ('link', testo, url), ('fill', valore, colore, formato)"""
        ws = self.wb.create_sheet(nome); r0 = 2 if self.testata else 1
        # in scrittura veloce riquadri bloccati e larghezze vanno impostati PRIMA della prima riga
        if blocca:
            m = re.fullmatch(r'([A-Z]+)(\d+)', blocca); ws.freeze_panes = '%s%d' % (m[1], int(m[2]) + r0 - 1)
        elif self.testata: ws.freeze_panes = 'A2'
        for i, (_, w, _) in enumerate(colonne, 1): ws.column_dimensions[self.L(i)].width = w
        if self.testata:
            c = self.C(ws, value=self.testata); c.font = self.Font(bold=True, color='0B1FD6', size=12); c.fill = self.Fill('solid', fgColor='FFF7CC'); ws.append([c])
        tt = []
        for t, _, _ in colonne:
            c = self.C(ws, value=t); c.font = self.neretto; c.fill = self.Fill('solid', fgColor=TESTA); c.alignment = self.Al(wrap_text=True, vertical='top'); tt.append(c)
        ws.append(tt); n = 1
        for r in righe:
            out = []
            for (t, w, fmt), v in zip(colonne, r):
                if isinstance(v, tuple) and v and v[0] == 'link':
                    if not v[2]:
                        x = v[1] if v[1] not in ('apri', 'scheda', 'PDF') else None
                        if fmt and isinstance(x, (int, float, datetime.date)) and not isinstance(x, bool): c = self.C(ws, value=x); c.number_format = fmt; out.append(c)
                        else: out.append(x)
                        continue
                    c = self.C(ws, value=v[1]); c.hyperlink = v[2]; c.font = self.blu
                    if fmt and isinstance(v[1], (int, float, datetime.date)) and not isinstance(v[1], bool): c.number_format = fmt
                    out.append(c); continue
                if isinstance(v, tuple) and v and v[0] == 'fill':
                    c = self.C(ws, value=self._pulito(v[1])); c.fill = self.Fill('solid', fgColor=v[2]); c.font = self.Font(color=SCURO)
                    nf = (v[3] if len(v) > 3 else None) or fmt
                    if nf and isinstance(v[1], (int, float)): c.number_format = nf
                    out.append(c); continue
                if v == MANCA: c = self.C(ws, value=v); c.font = self.rosso; out.append(c); continue
                if fmt and isinstance(v, (int, float, datetime.date)) and not isinstance(v, bool):
                    c = self.C(ws, value=v); c.number_format = fmt; out.append(c); continue
                out.append(self._pulito(v))
            ws.append(out); n += 1
        if filtro and n > 1: ws.auto_filter.ref = 'A%d:%s%d' % (r0, self.L(len(colonne)), n + r0 - 1)
        return ws

    def _pulito(self, v):
        return self.ILL.sub('', v) if isinstance(v, str) else v

    def testo(self, nome, righe, larg=(34, 120)):
        ws = self.wb.create_sheet(nome)
        for i, w in enumerate(larg, 1): ws.column_dimensions[self.L(i)].width = w
        if self.testata:
            ws.freeze_panes = 'A2'; c = self.C(ws, value=self.testata); c.font = self.Font(bold=True, color='0B1FD6', size=12); c.fill = self.Fill('solid', fgColor='FFF7CC'); ws.append([c])
        for r in righe:
            out = []
            for k, v in enumerate(r):
                c = self.C(ws, value=v); c.alignment = self.Al(wrap_text=True, vertical='top'); c.font = self.neretto if k == 0 else self.Font(color=SCURO); out.append(c)
            ws.append(out)
        return ws

    def bytes(self):
        b = io.BytesIO(); self.wb.save(b); return b.getvalue()


D_FMT = 'DD/MM/YYYY'


def costruisci(regione='', prov='', prec_data=None, prec=None, F=None, confronto='giorno prima'):
    """→ (bytes del file, righe dei Comuni, statistiche)"""
    global F_QC
    t0 = time.time(); fasi = []
    F = F or Fonti(); F_QC = F.QC; fasi.append(('fonti', time.time() - t0))
    tutti = scelti(F); sel = set(scelti(F, regione, prov))
    R_all = [riga_comune(F, i, i in sel) for i in tutti]; R = [r for r in R_all if r['ipa'] in sel]; fasi.append(('Comuni', time.time() - t0))
    if prec is None: prec_data, prec = precedente(_oggi().isoformat())
    oggi = _oggi(); creato = F.q.get('creato') or ''
    W = Scrittore('File aggiornato il %s · contratti e scadenze del %s · nella colonna «Dati del Comune aggiornati il» la data di ogni Comune'
                  % (datetime.datetime.now().strftime('%d/%m/%Y alle %H:%M'), (_data(creato) or oggi).strftime('%d/%m/%Y')))
    scelta = ' · '.join(x for x in (('Regioni: ' + regione) if regione else '', ('Province: ' + prov) if prov else '') if x) or 'tutta Italia'

    # ---- Leggimi
    W.testo('Leggimi', [
        ('VinS Realized · Schede dei Comuni', 'File unico con i dati più importanti delle schede (web, PDF, Telegram) e i link alle fonti. Sola lettura: si rigenera ogni notte.'),
        ('Generato', '%s · quadro dei contratti del %s · %s · %d Comuni' % (oggi.strftime('%d/%m/%Y'), creato[:16].replace('T', ' ') or MANCA, scelta, len(R))),
        ('Come si legge', 'Riepilogo per capire dove sei per regione; Da chiamare per la lista del giorno; Comuni per la riga completa di un Comune; gli altri fogli sono il dettaglio con i link.'),
        ('«dato mancante»', 'Nessuna fonte lo riporta. Il Comune non viene mai tolto: resta con la cella in rosso corsivo.'),
        ('«scaduto»', 'Non abbiamo trovato il rinnovo, non vuol dire che il Comune è senza contratto: può aver rinnovato con un CIG che non vediamo, essere in salvaguardia o il dato è vecchio. Verificare prima di chiamare.'),
        ('Giorni dalla scadenza', 'Positivo = scaduto da tanti giorni; negativo = contratto ancora attivo per tanti giorni.'),
        ('Solidità della data', 'alta = CIG ANAC con data letta o durata (A/B); media = stima o atto d’albo; bassa = stima dalla cadenza dei rinnovi o dalle ricette. Da chiamare contiene solo alta e media.'),
        ('Tempestività dei pagamenti', 'Dal sito del Comune (fonte principale); a fianco i dati MEF-PCC (ritardo, tempo medio di pagamento, quota pagata del dovuto, debito commerciale scaduto e non pagato), ogni numero cliccabile verso il file RGS. Verde fino a 0 giorni, giallo da 1 a 30, rosso oltre 30, grigio = dato non presente. I due valori possono divergere molto: il MEF conta solo le fatture pagate.'),
        ('Vicini', 'Fino a %d Comuni entro %d km in linea d’aria con il contratto luce scaduto o in scadenza entro %d giorni: servono a costruire un giro. I km su strada sono nella scheda.' % (N_VICINI, RAGGIO_KM, ENTRO)),
        ('Novità', ('Cosa è cambiato rispetto al file del %s (%s): fornitore, scadenze, tempestività, rischi, aggregatore.' % (datetime.date.fromisoformat(prec_data).strftime('%d/%m/%Y'), confronto))
                   if prec_data else 'Confronto con il file del %s: non c’è ancora un file precedente, il foglio è vuoto.' % confronto),
        ('Spesa', 'SIOPE, pagamenti di cassa lordi IVA. € per abitante su abitanti ISTAT; scarto = differenza dalla mediana dei Comuni della stessa fascia nella regione. Riferimento di confronto, non una promessa di risparmio.'),
        ('Link', 'Scheda e PDF aprono il server VinS (rete Tailscale). Fonte = pagina ANAC del CIG, atto d’albo o documento del Comune. Cella vuota = la fonte non ha un indirizzo (nessun link inventato).'),
        ('Fonti', '; '.join('%s: %s' % (k, v) for k, v in (F.q.get('fonti') or {}).items()) or MANCA),
    ])

    # ---- Riepilogo per regione (valori calcolati qui, così il file si apre anche senza ricalcolo)
    agg = collections.OrderedDict()
    for r in R:
        x = agg.setdefault(r['regione'], collections.Counter()); x['n'] += 1; x['ab'] += r['abitanti'] or 0
        x['letti'] += 1 if r['l_sit'] != 'data non nota' else 0
        x['scad'] += 1 if r['l_sit'] == 'scaduto' else 0
        x['entro'] += 1 if r['l_sit'] == 'in corso' and r['l_gg'] is not None and r['l_gg'] >= -ENTRO else 0
        x['salv'] += 1 if r['l_salv'] else 0
        x['itp_' + r['itp_col']] += 1
        x['mancanti'] += sum(1 for k in ('l_forn', 'g_forn') if r[k] == MANCA) + (1 if r['sp_ab'] is None else 0) + (1 if r['itp_v'] is None else 0)
    tot = collections.Counter()
    for x in agg.values(): tot.update(x)
    pc = lambda a, b: round(a / b * 100, 1) if b else None
    rr = [[reg, x['n'], x['ab'], x['letti'], pc(x['letti'], x['n']), x['scad'], x['entro'], x['salv'], x['itp_verde'], x['itp_giallo'], x['itp_rosso'], x['itp_grigio'], pc(x['mancanti'], x['n'] * 4)]
          for reg, x in list(agg.items()) + [('TOTALE', tot)]]
    W.foglio('Riepilogo', [('Regione', 20, None), ('Comuni', 9, '#,##0'), ('Abitanti', 12, '#,##0'), ('Con data di scadenza luce', 12, '#,##0'), ('% con data', 9, '0.0'),
                           ('Luce scaduto', 10, '#,##0'), ('Luce in scadenza entro %d gg' % ENTRO, 12, '#,##0'), ('In salvaguardia', 10, '#,##0'),
                           ('Tempestività verde', 11, '#,##0'), ('gialla', 9, '#,##0'), ('rossa', 9, '#,##0'), ('non presente', 10, '#,##0'), ('% dati chiave mancanti', 11, '0.0')], rr, blocca='B2', filtro=False)

    # ---- Comuni
    def sit(s): return ('fill', s, FILL_SIT.get(s, 'F1F5F9'))
    COL = [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Dati del Comune aggiornati il', 11, D_FMT), ('Codice IPA', 10, None), ('Abitanti', 10, '#,##0'), ('Fascia', 10, None), ('Punteggio', 9, '0.0'),
           ('Luce: situazione', 12, None), ('Luce: giorni dalla scadenza', 10, '0'), ('Luce: scadenza', 11, D_FMT), ('Luce: fornitore', 26, None), ('Luce: come compra', 24, None),
           ('Luce: convenzione', 30, None), ('Fine convenzione', 11, D_FMT), ('Solidità della data', 10, None), ('Fonte contratto luce', 10, None), ('Salvaguardia', 8, None),
           ('Gas: situazione', 12, None), ('Gas: scadenza', 11, D_FMT), ('Gas: fornitore', 24, None), ('Soggetto aggregatore', 28, None),
           ('Spesa luce: anno', 7, None), ('Spesa luce €', 12, '#,##0'), ('€ per abitante', 9, '0.00'), ('Scarto dalla mediana %', 9, '0'), ('% su spesa corrente', 9, '0.0'),
           ('Tempestività (giorni)', 11, '0.00'), ('Tempestività: giudizio', 22, None), ('Tempestività: periodo', 22, None), ('Tempestività: fonte', 10, None), ('Ritardo MEF (giorni)', 9, '0.00'), ('Tempo medio pagamento MEF (giorni)', 10, '0.0'), ('Quota pagata MEF %', 9, '0.0'),
           ('Debito scaduto € (MEF)', 13, '#,##0'), ('Data debito', 11, D_FMT),
           ('Rischi dall’albo', 40, None), ('Referente (RUP, da verificare)', 28, None), ('Centralino', 14, None), ('PEC', 28, None), ('Sito', 10, None), ('Scheda', 8, None), ('PDF', 6, None)]
    def riga(r):
        return [r['regione'], r['prov'], r['comune'], r['aggiornato'], r['ipa'], r['abitanti'] or MANCA, r['fascia'], r['punteggio'],
                sit(r['l_sit']), r['l_gg'], r['l_fine'], r['l_forn'], r['l_tipo'], r['l_conv'], r['l_conv_fine'], r['l_sol'], ('link', 'apri', r['l_link']), r['l_salv'],
                sit(r['g_sit']), r['g_fine'], r['g_forn'], r['agg'],
                r['sp_anno'], r['sp_luce'] if r['sp_luce'] is not None else MANCA, r['sp_ab'] if r['sp_ab'] is not None else MANCA, r['sp_scarto'], r['sp_pct'],
                ('fill', r['itp_v'] if r['itp_v'] is not None else r['itp_txt'], FILL_ITP.get(r['itp_col'], 'F1F5F9'), '0.00'), r['itp_giud'], r['itp_per'], ('link', 'apri', r['itp_url']), ('link', r['mef_v'], r['mef_url'] or r['pcc_url']), ('link', r['pcc_tm'], r['pcc_url']), ('link', r['pcc_quota'], r['pcc_url']),
                ('link', r['deb'], r['deb_url']), r['deb_al'],
                r['rischi'], r['rup'] or MANCA, r['centralino'], r['pec'], ('link', 'sito', r['sito']), ('link', 'scheda', r['scheda']), ('link', 'PDF', r['pdf'])]
    W.foglio('Comuni', COL, (riga(r) for r in R), blocca='E2')

    # ---- Da chiamare: scaduti o in scadenza entro ENTRO giorni, data solida
    dc = [r for r in R if (r['l_sit'] == 'scaduto' or (r['l_sit'] == 'in corso' and r['l_gg'] >= -ENTRO)) and r['l_sol'] in ('alta', 'media')]
    dc.sort(key=lambda r: (0 if r['l_sit'] == 'in corso' else 1, -(r['l_gg'] or 0) if r['l_sit'] == 'in corso' else (r['l_gg'] or 0), r['comune']))
    W.foglio('Da chiamare', [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Dati del Comune aggiornati il', 11, D_FMT), ('Situazione luce', 12, None), ('Giorni dalla scadenza', 10, '0'), ('Scadenza', 11, D_FMT),
                             ('Fornitore', 26, None), ('Come compra', 24, None), ('Solidità', 9, None), ('Fonte', 8, None), ('Tempestività (giorni)', 11, '0.00'), ('€ per abitante', 9, '0.00'),
                             ('Referente (RUP, da verificare)', 28, None), ('Centralino', 14, None), ('PEC', 28, None), ('Scheda', 8, None)],
             ([r['regione'], r['prov'], r['comune'], r['aggiornato'], sit(r['l_sit']), r['l_gg'], r['l_fine'], r['l_forn'], r['l_tipo'], r['l_sol'], ('link', 'apri', r['l_link']),
               ('fill', r['itp_v'] if r['itp_v'] is not None else r['itp_txt'], FILL_ITP.get(r['itp_col'], 'F1F5F9'), '0.00'), r['sp_ab'] if r['sp_ab'] is not None else MANCA,
               r['rup'] or MANCA, r['centralino'], r['pec'], ('link', 'scheda', r['scheda'])] for r in dc), blocca='E2')

    # ---- Scadenze: una riga per contratto, luce e gas (ex /api/priorita-comuni.xlsx)
    PR = [p for p in F.priorita() if p['ipa'] in sel]
    W.foglio('Scadenze', [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Luce/gas', 7, None), ('Situazione', 12, None), ('Giorni dalla scadenza', 10, '0'),
                          ('Inizio contratto', 11, D_FMT), ('Scadenza', 11, D_FMT), ('Fornitore', 26, None), ('Come compra', 24, None), ('Convenzione', 30, None), ('Inizio convenzione', 11, D_FMT),
                          ('Fonte (link)', 9, None), ('Spesa %d € (SIOPE)' % (_oggi().year - 1), 12, '#,##0'), ('Spesa %d € (SIOPE, parziale)' % _oggi().year, 12, '#,##0'), ('Fonte della data', 22, None), ('Livello', 22, None), ('Solidità', 9, None), ('Salvaguardia', 8, None), ('CIG', 12, None),
                          ('Fornitore precedente', 22, None), ('Come è calcolata la scadenza', 40, None)],
             ([p['regione'], p['prov'], p['comune'], p['commodity'], sit(p['gruppo']), p['giorniDallaScadenza'], _data(p.get('inizio')), _data(p.get('fine')), p['fornitore'], p['tipo'],
               p.get('convenzione') or '', _data(p.get('inizioConvenzione')), ('link', 'apri', _link(p.get('link'))), p.get('spesaPrec'), p.get('spesaAnno'), p['fonte'], p['livello'], p['solidita'], p['salvaguardia'], p['cig'],
               p.get('precedente') or '', p.get('comeFine') or ''] for p in PR), blocca='D2')

    # ---- Tempestività: sito del Comune e MEF affiancati
    def diff(r):
        return round(r['itp_v'] - r['mef_v'], 2) if r['itp_v'] is not None and r['mef_v'] is not None else None
    W.foglio('Tempestività', [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Sito del Comune (giorni)', 11, '0.00'), ('Giudizio o motivo', 30, None), ('Periodo', 24, None),
                              ('Letto il', 11, D_FMT), ('Fonte sito', 9, None), ('Ritardo MEF (giorni)', 10, '0.00'), ('Periodo MEF', 30, None), ('Fonte MEF', 9, None),
                              ('Differenza sito − MEF', 10, '0.00'), ('Valori molto diversi', 10, None),
                              ('Tempo medio pagamento MEF (giorni)', 11, '0.0'), ('Quota pagata MEF %', 10, '0.0'), ('Periodo pagamenti MEF', 30, None),
                              ('Debito scaduto € (MEF)', 14, '#,##0'), ('Data debito', 11, D_FMT), ('Nota debito', 26, None)],
             ([r['regione'], r['prov'], r['comune'], ('fill', r['itp_v'] if r['itp_v'] is not None else r['itp_txt'], FILL_ITP.get(r['itp_col'], 'F1F5F9'), '0.00'), r['itp_giud'], r['itp_per'],
               r['itp_letto'], ('link', 'apri', r['itp_url']), ('link', r['mef_v'], r['mef_url']), r['mef_per'], ('link', 'apri', r['mef_url']), diff(r),
               'sì: verificare' if diff(r) is not None and abs(diff(r)) > DIVERGE else '',
               ('link', r['pcc_tm'], r['pcc_url']), ('link', r['pcc_quota'], r['pcc_url']), r['pcc_per'], ('link', r['deb'], r['deb_url']), r['deb_al'], r['deb_nota']] for r in R), blocca='D2')

    # ---- Vicini
    V = vicini(R_all, R); fasi.append(('vicini', time.time() - t0))
    W.foglio('Vicini', [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Vicino', 24, None), ('Prov. vicino', 6, None), ('km in linea d’aria', 9, '0.0'),
                        ('Luce del vicino', 12, None), ('Giorni dalla scadenza', 10, '0'), ('Fornitore del vicino', 26, None), ('Punteggio del vicino', 9, '0.0'), ('Scheda del vicino', 9, None)],
             ([r['regione'], r['prov'], r['comune'], v['comune'], v['prov'], d, sit(v['l_sit']), v['l_gg'], v['l_forn'], v['punteggio'], ('link', 'scheda', v['scheda'])] for r, v, d in V), blocca='D2')

    # ---- Contatti (uffici dell'Indice PA + referente dall'albo)
    def contatti():
        for r in R:
            c = F.R.get(r['ipa']) or {}
            if r['rup']: yield [r['regione'], r['prov'], r['comune'], 'Atti energia (albo pretorio)', 'referente (RUP, da verificare)', r['rup'], '', '', '', '', None]
            for u in c.get('uffici') or []:
                yield [r['regione'], r['prov'], r['comune'], (u.get('nome') or '').title(), ', '.join(u.get('ruoli') or []), u.get('responsabile') or '', u.get('telefono') or '',
                       u.get('telResponsabile') or '', u.get('mail') or u.get('mailResponsabile') or '', u.get('pec') or '', _data(u.get('aggiornato'))]
    W.foglio('Contatti', [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Ufficio', 36, None), ('Ruolo', 18, None), ('Responsabile', 24, None), ('Telefono', 15, None),
                          ('Tel. diretto', 15, None), ('Mail', 28, None), ('PEC', 28, None), ('Agg. Indice PA', 11, D_FMT)], contatti(), blocca='D2')

    # ---- Fonti e date: per ogni Comune ogni fonte con data di lettura e link
    nomi = dict(F.RD.FONTI) if F.RD else {}
    def fonti():
        for r in R:
            base = [r['regione'], r['prov'], r['comune']]
            for k, nome in nomi.items():
                x = (F.D.get(r['ipa']) or {}).get(k) or {}
                if not (x.get('datoAl') or x.get('lettoIl')): continue
                le = _data(x.get('lettoIl'))
                yield base + [nome, str(x.get('datoAl') or '')[:10], le, (oggi - le).days if le else None, ('link', 'apri', r['sito'] if k in ('sito', 'pagamenti') else '')]
            for nome, u, le in (('Contratto luce (ANAC, albo o atto del Comune)', r['l_link'], None), ('Contratto gas (ANAC)', r['g_link'], None),
                                ('Tempestività: sito del Comune', r['itp_url'], r['itp_letto']), ('Tempestività: MEF-PCC', r['mef_url'], None)):
                if u: yield base + [nome, '', le, (oggi - le).days if le else None, ('link', 'apri', u)]
    W.foglio('Fonti e date', [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Fonte', 40, None), ('Dato al', 11, None), ('Letto il', 11, D_FMT), ('Età (giorni)', 9, '0'),
                              ('Link', 8, None)], fonti(), blocca='D2')

    # ---- Novità
    NV = novita(R, prec or {})
    fmt = lambda v: (datetime.date.fromisoformat(v).strftime('%d/%m/%Y') if isinstance(v, str) and re.fullmatch(r'\d{4}-\d\d-\d\d', v) else ('' if v is None else v))
    W.foglio('Novità', [('Regione', 14, None), ('Prov.', 6, None), ('Comune', 24, None), ('Cosa è cambiato', 24, None), ('Prima (%s)' % (fmt(prec_data) or 'nessun file'), 30, None), ('Ora', 30, None), ('Scheda', 8, None)],
             ([r['regione'], r['prov'], r['comune'], cosa, fmt(a), fmt(b), ('link', 'scheda', r['scheda'])] for r, cosa, a, b in NV), blocca='D2')
    fasi.append(('scrittura', time.time() - t0))
    dati = W.bytes(); fasi.append(('salvataggio', time.time() - t0))
    return dati, R, {'comuni': len(R), 'daChiamare': len(dc), 'scadenze': len(PR), 'vicini': len(V), 'novita': len(NV), 'fasi': fasi, 'precedente': prec_data}


# --------------------------------------------------------------------------------------------- uso dal server e dal giro di notte
_CACHE = {}


def _firma():
    try: return os.path.getmtime(os.path.join(DATI, 'quadro-comuni.json'))
    except OSError: return 0


def xlsx(regione='', prov=''):
    """bytes del file per /api/schede-comuni.xlsx (e per i vecchi indirizzi scadenze e priorità).
    Tutta Italia: il file salvato di oggi se è più recente del quadro; altrimenti si genera (in cache finché il quadro non cambia)."""
    oggi = _oggi().isoformat()
    if not regione and not prov:
        f = os.path.join(CART, oggi + '_Schede-Comuni.xlsx')
        try:
            if os.path.getmtime(f) >= _firma(): return open(f, 'rb').read()
        except OSError: pass
    k = (_firma(), oggi, regione, prov)
    if _CACHE.get('k') != k: _CACHE.update(k=k, b=costruisci(regione, prov)[0])
    return _CACHE['b']


def nome_file(regione='', prov=''):
    return _oggi().isoformat() + '_vins_schede-comuni' + ''.join('_' + re.sub(r'[^A-Za-z]+', '-', v)[:60] for v in (regione, prov) if v) + '.xlsx'


def salva():
    """giro di notte: file del giorno + ULTIMO + istantanea per le Novità. Nessun file vecchio viene cancellato."""
    t0 = time.time(); os.makedirs(CART, exist_ok=True); oggi = _oggi().isoformat()
    dati, R, st = costruisci()
    f = os.path.join(CART, oggi + '_Schede-Comuni.xlsx'); tmp = f + '.tmp'
    open(tmp, 'wb').write(dati); os.replace(tmp, f); shutil.copy2(f, os.path.join(CART, 'Schede-Comuni_ULTIMO.xlsx'))
    fi = os.path.join(CART, oggi + '_istantanea.json'); json.dump(istantanea(R), open(fi + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(fi + '.tmp', fi)
    dur = time.time() - t0; fasi = st['fasi']
    print('%s · %d Comuni · %d da chiamare · %d righe scadenze · %d vicini · %d novità (%s) · %d KB'
          % (f, st['comuni'], st['daChiamare'], st['scadenze'], st['vicini'], st['novita'], ('rispetto al ' + st['precedente']) if st['precedente'] else 'nessun file precedente', len(dati) // 1024))
    print('durata %.0f s · fasi: %s · ritmo %.0f Comuni/s' % (dur, ' · '.join('%s %.0fs' % (n, t - (fasi[i - 1][1] if i else 0)) for i, (n, t) in enumerate(fasi)), st['comuni'] / max(dur, 1)))
    return f


# --------------------------------------------------------------------------------------------- v2.32.0: un file per regione ogni fine settimana
SETT = os.path.join(CART, 'settimanali')
WIN = '/mnt/c/Realized/Schede-Comuni-settimanali'     # copia sul disco di Windows dello stesso PC (se c'è /mnt/c/Realized), per aprirli senza browser


def ultima_settimana():
    L = sorted(d for d in glob.glob(os.path.join(SETT, '20??-??-??')) if os.path.isdir(d))
    return os.path.basename(L[-1]) if L else None


def settimana(forza=False):
    """decisione di Vincenzo (16/12/2026): un Excel per ogni regione ogni fine settimana, per lavorare il lunedì con i dati aggiornati.
    Gira nel giro di notte: fa qualcosa solo la domenica, o se l'ultima serie ha più di 7 giorni (recupero se la domenica è saltata).
    Novità = confronto con la serie della settimana prima (non con la notte prima). Le serie vecchie restano tutte."""
    oggi = _oggi(); u = ultima_settimana()
    if not forza and oggi.isoweekday() != 7 and u and (oggi - datetime.date.fromisoformat(u)).days < 7:
        print('serie settimanale: niente da fare (ultima del %s, si rifà la domenica)' % u); return None
    if not forza and u == oggi.isoformat(): print('serie settimanale di oggi già fatta'); return None
    t0 = time.time(); cart = os.path.join(SETT, oggi.isoformat()); os.makedirs(cart, exist_ok=True)
    F = Fonti(); prec_data, prec = precedente(oggi.isoformat(), SETT)
    regioni = [r for r in ORDINE_REG if any((q.get('regione') == r) for q in F.Q.values())]
    tutte = []; righe_log = []
    for reg in regioni:
        t1 = time.time()
        try: dati, R, st = costruisci(reg, '', prec_data, prec, F=F, confronto='settimana prima')
        except Exception as ex: righe_log.append('%s: ERRORE %r' % (reg, ex)); print(righe_log[-1], flush=True); continue
        f = os.path.join(cart, '%s_Schede-Comuni_%s.xlsx' % (oggi.isoformat(), re.sub(r'[^A-Za-z]+', '-', reg).strip('-')))
        open(f + '.tmp', 'wb').write(dati); os.replace(f + '.tmp', f); tutte += R
        righe_log.append('%s: %d Comuni · %d da chiamare · %d novità · %d KB · %.0f s' % (reg, st['comuni'], st['daChiamare'], st['novita'], len(dati) // 1024, time.time() - t1))
        print(righe_log[-1], flush=True)
    fi = os.path.join(SETT, oggi.isoformat() + '_istantanea.json')
    json.dump(istantanea(tutte), open(fi + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(fi + '.tmp', fi)
    if os.path.isdir(os.path.dirname(WIN)):
        try:
            dw = os.path.join(WIN, oggi.isoformat()); os.makedirs(dw, exist_ok=True)
            for f in glob.glob(os.path.join(cart, '*.xlsx')): shutil.copy2(f, dw)
            print('copia per Windows in', dw)
        except OSError as ex: print('copia per Windows non riuscita:', ex)
    dur = time.time() - t0
    print('serie settimanale %s: %d regioni · %d Comuni · confronto con %s · durata %.0f s · ritmo %.0f Comuni/s'
          % (oggi.isoformat(), len(regioni), len(tutte), prec_data or 'nessuna serie precedente', dur, len(tutte) / max(dur, 1)))
    try:
        import subprocess
        subprocess.run([sys.executable, os.path.join(QUI, 'avviso_giri.py'), 'segna', 'Excel dei Comuni della settimana',
                        'Pronti %d file per regione (%d Comuni). Si aprono su http://desktop-1hsp2e0:9906 (serie del %s)' % (len(regioni), len(tutte), oggi.strftime('%d/%m/%Y'))], timeout=60)
    except Exception: pass
    return cart


def file_settimana(regione):
    """percorso dell'ultimo file settimanale della regione, o None"""
    u = ultima_settimana()
    if not u: return None
    f = os.path.join(SETT, u, '%s_Schede-Comuni_%s.xlsx' % (u, re.sub(r'[^A-Za-z]+', '-', regione or '').strip('-')))
    return f if os.path.exists(f) else None


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'salva': salva()
    elif a[0] == 'settimana': settimana(forza='--forza' in a)
    else:
        t0 = time.time(); b, R, st = costruisci(a[0], a[1] if len(a) > 1 else '')
        f = nome_file(a[0], a[1] if len(a) > 1 else ''); open(f, 'wb').write(b)
        print(f, st['comuni'], 'Comuni ·', st['daChiamare'], 'da chiamare · durata %.0f s' % (time.time() - t0))
