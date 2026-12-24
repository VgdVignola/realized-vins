"""VinS Realized · Prove dell'agente (v2.68.0): strumenti di lettura, conferme e conversazione che restano dopo un riavvio.
Modello, Telegram e calendario finti; Comuni, persone e importi inventati."""
import datetime as dt, json, os, time, unittest
from unittest import mock
import ambiente

COMUNI = [('c_a1', 'Alfaville', 'NA'), ('c_b2', 'Betaburgo', 'SA'), ('c_b3', 'Betaburgo Marina', 'SA')]
OGGI = dt.date.today(); D = lambda n: (OGGI + dt.timedelta(n)).isoformat()


class Agente(unittest.TestCase):
    def setUp(self):
        os.chdir(ambiente.G); os.makedirs('dati/storia-comuni', exist_ok=True)
        import server as S, agente_orchestratore as AG, agente_lettura as AL, bot_lavoro as BL, diario_realized as DR, quadro_comuni as QC
        self.S, self.AG, self.AL, self.BL, self.DR = S, AG, AL, BL, DR
        file = {'rubrica-comuni.json': {'comuni': [{'ipa': i, 'id': 'pr-ipa-' + i, 'nome': n, 'provincia': p, 'regione': 'Campania', 'ruoliChiave': {}} for i, n, p in COMUNI]},
                'realized-pipeline.json': {'pr-ipa-c_b2': {'fase': 'documenti', 'prossima': 'mandare scheda', 'note': 'nota inventata'}}, 'clienti.json': [], 'conversazioni.json': [],
                'agenda.json': {'voci': [{'id': 'v1', 'tipo': 'una', 'data': D(1), 'ora': '09:30', 't': 'Riunione inventata'}, {'id': 'v2', 'tipo': 'una', 'data': D(1), 'ora': '11:00', 't': 'Visita a Betaburgo'},
                                         {'id': 'v3', 'tipo': 'una', 'data': D(1), 'ora': '15:00', 't': 'Annullata'}, {'id': 'v4', 'tipo': 'una', 'data': D(1), 'natura': 'fascia', 't': 'Fascia'}], 'disattivate': {'v3|' + D(1): True}},
                'radar-gare.json': {'aggiornato': D(0), 'voci': [{'ente': 'Alfaville', 'regione': 'Campania', 'provincia': 'NA', 'tipo': 'Avviso pubblico', 'titolo': 'Fornitura', 'pubblicato': D(-5), 'scadenza': D(9), 'stato': 'recente', 'link': 'https://example.org/1'},
                                                                 {'ente': 'Betaburgo', 'regione': 'Campania', 'provincia': 'SA', 'tipo': 'Avviso pubblico', 'titolo': 'Vecchio', 'pubblicato': D(-90), 'scadenza': D(-60), 'stato': 'attiva'}]}}
        nomi = list(file) + ['comuni-mese.json', 'bot-lavoro.json', 'agente-conferme.json', 'agente-chat.json', 'agente-registro.json', 'storia-comuni/c_b2.jsonl']
        self.prima = {p: open(p, encoding='utf-8').read() if os.path.exists(p) else None for p in ('dati/' + n for n in nomi)}
        for p in self.prima:
            if os.path.exists(p): os.remove(p)
        for n, v in file.items(): json.dump(v, open('dati/' + n, 'w'))
        self.eventi = [{'data': D(1), 'ora': '11:00', 'titolo': 'Visita a Betaburgo', 'comune': 'c_b2', 'stato': 'confermato'}]; self.cal = []; self.chiamate = []; self.risposte = []
        def llm(prov, mod, log, *a, **k): self.chiamate.append((prov, mod, log)); return self.risposte.pop(0) if self.risposte else {'errore': 'Gemini 429'}
        def vietato(*a, **k): raise AssertionError('catena di riserva usata')
        q = {'regione': 'Campania', 'prov': 'NA'}
        for o, a, v in ((S, '_llm_genera_uno', llm), (S, 'llm_genera', vietato), (S, 'realized_crea_evento', lambda e: (self.cal.append(e), {'ok': True})[1]),
                        (DR, '_comuni', lambda: [{'ipa': i, 'nome': n, 'prov': p, 'lat': None, 'lng': None} for i, n, p in COMUNI]), (DR, 'eventi_giorno', lambda g: [e for e in self.eventi if e['data'] == g]),
                        (DR, 'carica', lambda: []), (QC, 'quadro', lambda: {'comuni': {'c_a1': q}}), (AG, '_filtra', lambda f: [{'ipa': i, 'nome': n, 'prov': p} for i, n, p in COMUNI if AG._n(f.get('nome')) in AG._n(n)]),
                        (QC, 'righe_priorita', lambda **k: [{'ipa': 'c_a1', 'comune': 'Alfaville', 'prov': 'NA', 'commodity': 'luce', 'fornitore': 'Fornitore X', 'fine': D(40), 'solidita': 'media'}])):
            m = mock.patch.object(o, a, v); m.start(); self.addCleanup(m.stop)

    def tearDown(self):
        for p, t in self.prima.items():
            if t is not None: open(p, 'w', encoding='utf-8').write(t)
            elif os.path.exists(p): os.remove(p)

    def usa(self, quale, **a): return self.AG.STRUMENTI[quale](a)

    def test_agenda(self):
        """impegni del Diario e della pagina Agenda insieme, senza doppioni, annullati e fasce"""
        r = self.usa('agenda', data=D(1)); self.assertEqual([(x['ora'], x['titolo']) for x in r['impegni']], [('09:30', 'Riunione inventata'), ('11:00', 'Visita a Betaburgo')]); self.assertNotIn('non_letto', r)
        self.assertEqual(self.usa('agenda')['impegni_totali'], 0); self.assertIn('errore', self.usa('agenda', data='domani'))
        with mock.patch.object(self.BL, 'impegni', side_effect=RuntimeError('rotto')): self.assertIn('non_letto', self.usa('agenda', data=D(1)))

    def test_storia_e_percorso(self):
        """Storia, Percorso e nomi che vanno bene per più Comuni"""
        import comuni_mese as CM, storia_comune as ST
        CM.telefonata('c_b2', 'Betaburgo (SA)', 'parlato', nota='richiama', quando=D(3)); ST.aggiungi('c_b2', 'telefonata', 'Parlato con il tecnico')
        r = self.usa('storia_comune', nome='betaburgo'); self.assertEqual(r['comune'], 'Betaburgo (SA)'); self.assertIn('Parlato con il tecnico', json.dumps(r, ensure_ascii=False)); self.assertEqual(r['note_della_pratica'], 'nota inventata')
        self.assertIn('più Comuni', self.usa('storia_comune', nome='beta')['errore']); self.assertIn('nessun Comune', self.usa('storia_comune', nome='Zeta')['errore']); self.assertIn('errore', self.usa('storia_comune'))
        p = self.usa('percorso', stato='attivo'); self.assertEqual((p['comuni_nel_percorso'], p['comuni'][0]['entro']), (1, D(3))); self.assertEqual(self.usa('percorso', stato='stop')['comuni_nel_percorso'], 0)

    def test_gare_scadenze_confronti(self):
        """stato delle gare ricalcolato a oggi, provincia per esteso, contratti con la solidità della data"""
        r = self.usa('gare_radar', prov='Napoli'); self.assertEqual([(x['ente'], x['stato']) for x in r['avvisi']], [('Alfaville', 'attiva')]); self.assertEqual(self.usa('gare_radar', stato='scaduta')['avvisi'][0]['ente'], 'Betaburgo')
        r = self.usa('contratti_in_scadenza', regione='campania', giorni=60); self.assertEqual((r['contratti'][0]['fra_giorni'], r['contratti'][0]['solidita']), (40, 'media')); self.assertIn('errore', self.usa('contratti_in_scadenza', regione='Atlantide'))
        import fatture_telegram as FT
        with mock.patch.object(FT, 'confronti', return_value=[]): self.assertEqual(self.usa('confronti_bollette', nome='Alfaville')['confronti'], [])

    def test_frasi(self):
        """le domande sul lavoro arrivano all'agente anche senza punto interrogativo"""
        for t in ('a che punto siamo con Volla', 'cosa ho domani', 'chi chiamo oggi'): self.assertEqual(self.DR.intento(t), 'domanda', t)

    def test_limite(self):
        """un risultato lungo si accorcia e lo dichiara"""
        r = self.AL._entro({'a': [{'t': 'x' * 200}] * 100}, 'a'); self.assertLessEqual(len(json.dumps(r)), self.AL.MASSIMO); self.assertEqual(len(r['a']) + r['righe_non_mostrate'], 100)

    def test_giro_completo(self):
        """il modello chiede l'agenda, riceve i dati e risponde; si usa solo Gemini anche quando è esaurito"""
        self.risposte = [{'testo': json.dumps({'strumento': 'agenda', 'args': {'data': D(1)}})}, {'testo': json.dumps({'risposta': 'Domani due impegni.'})}]
        r = self.AG.esegui('Cosa ho domani?'); self.assertEqual((r['testo'], r['passi'][0]['esito']), ('Domani due impegni.', 'ok')); self.assertIn('Riunione inventata', self.chiamate[1][2])
        self.assertIn('Non riesco a ragionare', self.AG.esegui('Cosa ho domani?')['testo']); self.assertEqual({c[0] for c in self.chiamate}, {'gemini'})
        self.assertTrue(all(self.S.modello_valido(*m) for m in (self.AG.MODELLO, self.AG.RISERVA)))

    def test_conferme_dopo_riavvio(self):
        """la conferma sta su disco, vale una volta sola e scade"""
        self.risposte = [{'testo': json.dumps({'strumento': 'evento_calendario', 'args': {'titolo': 'Incontro', 'data': D(2), 'ora': '10:00'}})}, {'testo': json.dumps({'risposta': 'Da confermare.'})}]
        c = self.AG.esegui('fissa incontro')['conferme'][0]; self.assertIn(c['id'], json.load(open('dati/agente-conferme.json'))); self.assertEqual(self.cal, [])
        self.assertEqual(self.AG.conferma(c['id'], True)['esito'], 'eseguita'); self.assertIn('errore', self.AG.conferma(c['id'], True)); self.assertEqual(len(self.cal), 1)
        x = self.usa('evento_calendario', titolo='Vecchio', data=D(-1)); self.assertIn('già passata', self.AG.conferma(x['id'], True)['errore'])
        y = self.usa('evento_calendario', titolo='Scaduta', data=D(5)); d = json.load(open('dati/agente-conferme.json')); d[y['id']]['creato'] = '2020-01-01T00:00:00'; json.dump(d, open('dati/agente-conferme.json', 'w'))
        self.assertIn('errore', self.AG.conferma(y['id'], True)); self.assertEqual(len(self.cal), 1)

    def test_conversazione(self):
        """ultimi 4 scambi di ogni chat, separati"""
        for i in range(6): self.AG.ricorda_scambio('1', 'd%d' % i, 'r%d' % i)
        self.AG.ricorda_scambio('2', 'altra', 'chat'); s = self.AG.storia_chat('1'); self.assertEqual((len(s), s[0]['t'], s[-1]['t']), (8, 'd2', 'r5')); self.assertEqual(len(self.AG.storia_chat('2')), 2)


if __name__ == '__main__': unittest.main()
