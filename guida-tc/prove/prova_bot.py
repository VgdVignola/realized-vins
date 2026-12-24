"""VinS Realized · Prove del bot di lavoro: annulla, domanda dopo l'incontro, scheda prima della visita (v2.67.0).
Telegram e calendario finti, Comuni inventati: non parte nessun messaggio."""
import datetime as dt, json, os, unittest
from unittest import mock
import ambiente

COMUNI = [('c_a1', 'Alfaville', 'NA'), ('c_b2', 'Betaburgo', 'SA')]


class Bot(unittest.TestCase):
    def setUp(self):
        os.chdir(ambiente.G); os.makedirs('dati/storia-comuni', exist_ok=True)
        import server as S, bot_lavoro as BL, comuni_mese as CM, diario_realized as DR, storia_comune as ST
        self.S, self.BL, self.CM, self.DR, self.ST = S, BL, CM, DR, ST; self.out, self.cal, self.n = [], [], 100
        rub = {'comuni': [{'ipa': i, 'id': 'pr-ipa-' + i, 'nome': n, 'provincia': p, 'regione': 'Campania', 'ruoliChiave': {}, 'telefono': '0810000001', 'pec': 'x@example.org'} for i, n, p in COMUNI]}
        self.file = {'rubrica-comuni.json': rub, 'realized-pipeline.json': {'pr-ipa-c_b2': {'fase': 'documenti', 'prossima': 'vecchia', 'note': 'mia'}}, 'clienti.json': []}
        self.prima = {}
        for n in list(self.file) + ['comuni-mese.json', 'bot-lavoro.json', 'bot-esiti.jsonl', 'storia-comuni/c_a1.jsonl', 'storia-comuni/c_b2.jsonl']:
            p = os.path.join('dati', n); self.prima[p] = open(p, encoding='utf-8').read() if os.path.exists(p) else None
            if n in self.file: json.dump(self.file[n], open(p, 'w'))
            elif self.prima[p] is not None: os.remove(p)
        def tg(metodo, d=None, **k): self.n += 1; self.out.append((metodo, d or {})); return {'ok': True, 'result': {'message_id': self.n}}
        comuni = [{'ipa': i, 'nome': n, 'prov': p, 'lat': None, 'lng': None} for i, n, p in COMUNI]; self.eventi = []
        for o, a, v in ((S, '_tg', tg), (S, 'config', lambda: {'telegram_bot': {'chiave': 'X', 'attivo': True, 'chatVgdV': ['1'], 'chatUtenti': []}}),
                        (S, 'realized_crea_evento', lambda e: (self.cal.append(('crea', e)), {'ok': True, 'eventId': 'ev1'})[1]), (S, 'realized_togli_evento', lambda i: (self.cal.append(('togli', i)), '')[1]),
                        (DR, '_comuni', lambda: comuni), (DR, 'eventi_giorno', lambda g: [e for e in self.eventi if e['data'] == g])):
            m = mock.patch.object(o, a, v); m.start(); self.addCleanup(m.stop)
        BL._USATI.clear()

    def tearDown(self):
        for p, t in self.prima.items():
            if t is not None: open(p, 'w', encoding='utf-8').write(t)
            elif os.path.exists(p): os.remove(p)

    def tocca(self, dati, msg=50): self.out.clear(); self.BL.tocco('1', dati, {'message': {'message_id': msg}}); return self.out[-1][1] if self.out else {}
    def tasto(self, inizio, d=None):
        for r in ((d or self.out[-1][1]).get('reply_markup') or {}).get('inline_keyboard') or []:
            for b in r:
                if b['callback_data'].startswith(inizio): return b['callback_data']
    def foto(self, ipa): return self.BL._foto(ipa), json.load(open('dati/realized-pipeline.json')).get('pr-ipa-' + ipa)

    def test_aiuto(self):
        """sotto la guida: scheda e pagine; un collaboratore vede solo la scheda; se Telegram rifiuta i link gli indirizzi arrivano scritti"""
        T = lambda d: [b for r in d['reply_markup']['inline_keyboard'] for b in r]
        d = self.tocca('bl:z:ai'); self.assertIn('Benvenuto', self.out[0][1]['text']); self.assertEqual(T(d)[0]['callback_data'], 'bl:S')
        U = [b['url'] for b in T(d)[1:]]; self.assertEqual(len(U), 5)
        for u in U: self.assertIn('.', u.split('/')[2])                      # Telegram rifiuta i nomi senza punti
        for p in ('9903', '9905', '9906'): self.assertTrue(any(':%s/' % p in u for u in U), p)
        self.out.clear(); self.S._dr_comando('1', '/aiuto'); self.assertEqual(T(self.out[-1][1]), T(d))
        self.out.clear(); self.BL.testo('1', '❓ Aiuto'); self.assertEqual(T(self.out[-1][1]), T(d))
        self.out.clear(); self.BL.aiuto('2'); self.assertEqual([b.get('callback_data') for b in T(self.out[-1][1])], ['bl:S'])
        vero = self.S._tg
        def rifiuta(m, x=None, **k): return {'ok': False, 'description': 'Wrong HTTP URL'} if "'url'" in str(x) else vero(m, x, **k)
        with mock.patch.object(self.S, '_tg', rifiuta): d = self.tocca('bl:z:ai')
        self.assertIn(':9906/', d['text']); self.assertEqual(len(T(d)), 1)
        self.BL.aspetta('1', 'nota', 'c_a1'); d = self.tocca('bl:S'); self.assertTrue(d['reply_markup']['inline_keyboard']); self.assertIn('1', self.S._SK); self.assertNotIn('1', self.BL._ATTESA)
        self.S._SK.clear()

    def test_scorciatoie(self):
        """pulsanti fissi in basso: Scheda per tutti, Excel e ricerche solo per l'amministratore; ogni pulsante ha la sua azione"""
        K = lambda a: [b['text'] for r in self.BL.tastiera(a)['keyboard'] for b in r]
        for t in K(True) + K(False): self.assertIn(t, self.BL.TASTI)
        self.assertIn('📊 Excel e ricerche', K(True)); self.assertIn('📇 Scheda', K(False)); self.assertNotIn('📊 Excel e ricerche', K(False))
        self.BL.aspetta('1', 'nota', 'c_a1'); self.out.clear(); self.assertTrue(self.BL.testo('1', '📇 Scheda')); self.assertIn('1', self.S._SK); self.assertNotIn('1', self.BL._ATTESA)
        self.out.clear(); self.assertTrue(self.BL.testo('1', '📊 Excel e ricerche')); self.assertNotIn('1', self.S._SK)
        self.assertEqual(len([b for r in self.out[-1][1]['reply_markup']['inline_keyboard'] for b in r if b.get('url')]), 5)
        self.assertFalse(self.BL.testo('2', '📊 Excel e ricerche'))
        self.out.clear(); self.BL.cambia(lambda d: d['menu'].update({'1': 'v1a'})); self.BL.menu_se_nuovo('1'); self.assertIn('keyboard', self.out[-1][1]['reply_markup']); self.out.clear(); self.BL.menu_se_nuovo('1'); self.assertEqual(self.out, [])

    def test_annulla(self):
        """ogni esito torna indietro, nell'ordine; la nota, le persone e la fase di prima restano"""
        for ipa in ('c_a1', 'c_b2'):
            for k in ('nr', 'pa', 'ap:20991201:1000', 'vi', 'vr', 'ri:20991202:0900', 'F'):
                p0, q0 = self.foto(ipa)
                d = self.tocca('bl:F:%s:no:' % ipa if k == 'F' else 'bl:E:%s:%s' % (ipa, k if ':' in k else k + ':-:-') + ':'); u = self.tasto('bl:U:', d); self.assertTrue(u, (k, d))
                self.assertNotEqual(self.foto(ipa)[0], p0)
                r = self.tocca(u); self.assertIn('Annullato', r['text']); self.assertNotIn('⚠️', r['text']); p1, q1 = self.foto(ipa); self.assertEqual(p1, p0, k)
                self.assertEqual((q1 or {}).get('note', ''), (q0 or {}).get('note', '')); self.assertEqual(q1.get('prossima'), (q0 or {}).get('prossima')); self.assertEqual(q1['fase'], (q0 or {}).get('fase') or 'da_contattare')
                self.assertIn('già stato annullato', self.tocca(u)['text'])
        self.assertEqual(self.BL.esiti_di(dt.date.today().isoformat()), []); self.assertIn(('togli', 'ev1'), self.cal)
        self.assertGreater(len(open('dati/storia-comuni/c_a1.jsonl').read().splitlines()), 10)      # si aggiunge e basta

    def test_annulla_solo_se_nulla_e_cambiato(self):
        """dopo un secondo esito il primo non si annulla; annullato il secondo, sì. Lo stesso messaggio si può riusare"""
        a = self.tasto('bl:U:', self.tocca('bl:E:c_a1:nr:-:-:', 1)); b = self.tasto('bl:U:', self.tocca('bl:E:c_a1:pa:-:-:', 2)); f = self.foto('c_a1')
        self.assertIn('Non annullo', self.tocca(a, 1)['text']); self.assertEqual(self.foto('c_a1'), f)
        self.assertIn('Annullato', self.tocca(b, 2)['text']); self.assertIn('Annullato', self.tocca(a, 1)['text'])
        self.assertTrue(self.tasto('bl:U:', self.tocca('bl:E:c_a1:nr:-:-:', 1)))

    def test_annulla_rimette_la_bozza(self):
        """il racconto non si perde: si sceglie un altro esito senza ridirlo"""
        bid = self.BL._salva_bozza('1', {'ipa': 'c_a1', 'tipo': 'vis', 'nota': 'visto il tecnico', 'quando': '', 'riassunto': 'visto il tecnico', 'persone': [], 'azioni': [], 'letto': True, 'ora': '', 'passo': '', 'testo': 't'})
        u = self.tasto('bl:U:', self.tocca('bl:E:c_a1:vi:-:-:' + bid)); d = self.tocca(u); self.assertEqual(self.BL.stato()['bozze'][bid]['nota'], 'visto il tecnico')
        self.assertIn('visto il tecnico', self.tocca(self.tasto('bl:i:', d))['text'])

    def test_impegni(self):
        """gli appuntamenti presi con «Esito» contano come quelli del Diario, senza doppioni; i rimandati spariscono"""
        g = '2099-12-01'; self.tocca('bl:E:c_a1:ap:20991201:1000:'); self.assertEqual([(e['comune'], e['ora']) for e in self.BL.impegni(g)], [('c_a1', '10:00')])
        self.eventi = [{'id': 'd1', 'titolo': 'Incontro', 'data': g, 'ora': '10:00', 'comune': 'c_a1', 'stato': 'confermato'}]; self.assertEqual([e['id'] for e in self.BL.impegni(g)], ['d1'])
        d = self.tocca('bl:E:c_a1:ri:20991202:1130:', 51); self.assertIn('02/12/2099', d['text']); self.assertEqual(self.BL.impegni(g), []); self.assertEqual([e['ora'] for e in self.BL.impegni('2099-12-02')], ['11:30'])
        self.assertEqual([r['tipo'] for r in self.ST.righe('c_a1')][-2:].count('incontro'), 0)

    def test_dopo(self):
        """domanda con i pulsanti, Comune già noto per il vocale, niente domanda se l'esito c'è già, elenco della sera"""
        o = dt.date.today().isoformat(); e = {'id': 'x', 'titolo': 'Incontro', 'data': o, 'ora': '00:00', 'comune': 'c_a1', 'stato': 'confermato'}; self.eventi = [e]
        self.assertEqual(self.BL.senza_esito(), [('c_a1', o)]); self.out.clear(); self.BL.chiedi_esito('1', e); self.assertTrue(self.tasto('bl:E:c_a1:vi')); self.assertEqual(self.BL.comune_atteso('1'), 'c_a1')
        self.tocca('bl:E:c_a1:vi:-:-:', 60); self.assertEqual(self.BL.comune_atteso('1'), ''); self.assertEqual(self.BL.senza_esito(), []); self.out.clear(); self.BL.chiedi_esito('1', e); self.assertEqual(self.out, [])

    def test_orologio(self):
        """un appuntamento preso con «Esito»: scheda un'ora prima, domanda dopo la fine, una volta sola; vale anche il racconto senza nome"""
        S, BL = self.S, self.BL; g = '2099-12-01'; b = {'chatVgdV': ['1']}; f = os.path.join('dati', 'prova-orologio.json'); self.addCleanup(lambda: os.path.exists(f) and os.remove(f))
        self.tocca('bl:E:c_a1:ap:20991201:1000:'); st = {'giorniRecuperati': g}; pdf = []
        class Oggi(dt.date):
            @classmethod
            def today(cls): return cls(2099, 12, 1)
        def giro(h, m): self.out.clear(); S._diario_giorno_tick(b, st, f, dt.datetime(2099, 12, 1, h, m)); return [d['text'] for t, d in self.out if t == 'sendMessage']
        with mock.patch.object(BL, '_pdf_visita', lambda c, i: pdf.append(i)), mock.patch.object(BL, '_oggi', Oggi.today), mock.patch.object(self.CM, '_oggi', Oggi.today):
            self.assertEqual(giro(8, 0), []); t = giro(9, 0); self.assertEqual(len(t), 1); self.assertIn('Tra un’ora (10:00): Alfaville', t[0]); self.assertEqual(giro(9, 1), []); self.assertEqual(giro(11, 5), [])
            t = giro(11, 10); self.assertEqual(len(t), 1); self.assertIn('Com’è andata a Alfaville', t[0]); self.assertEqual(giro(11, 11), [])
        self.assertEqual(pdf, ['c_a1']); visto = {}
        def nota(testo, chat, fonte, ultimo, audio=None): visto['comune'] = ultimo; return {}
        with mock.patch.object(self.DR, 'elabora_nota', nota), mock.patch.object(S, '_dr_riepilogo', lambda r: ''), mock.patch.object(S, '_dr_tastiera', lambda r: {}), mock.patch.object(S, '_dr_extra', lambda c, r: None): S._dr_nota('1', 'ho visto il tecnico', 'vocale')
        self.assertEqual(visto['comune'], 'Alfaville')

    def test_prima(self):
        """un'ora prima: referente, contratti con la data, ultime note; un archivio illeggibile si dichiara"""
        import quadro_comuni as QC
        self.ST.aggiungi('c_a1', 'nota', 'vogliono la brochure'); e = {'id': 'x', 'titolo': 'Incontro', 'data': '2099-12-01', 'ora': '10:00', 'comune': 'c_a1', 'luogo': ''}
        with mock.patch.object(QC, 'righe_priorita', return_value=[{'ipa': 'c_a1', 'commodity': 'luce', 'fornitore': 'Prova Energia', 'fine': '2099-12-31', 'solidita': 'bassa'}]): t = self.BL.testo_visita(e)
        for x in ('Alfaville', 'Prova Energia', '31/12/2099 (data da verificare)', 'brochure'): self.assertIn(x, t)
        self.assertNotIn('⚠️', t)
        with mock.patch.object(QC, 'righe_priorita', side_effect=ValueError): self.assertIn('Contratti non letti', self.BL.testo_visita(e))


if __name__ == '__main__': unittest.main()
