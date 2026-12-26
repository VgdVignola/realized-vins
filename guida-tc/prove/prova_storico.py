"""VinS Realized · Prove dell'archivio della spesa elettrica dal 2020 (v2.70.0). Dati inventati, nessuna rete."""
import contextlib, io, json, os, subprocess, tempfile, unittest, zipfile
import ambiente
import storico_energia as S


def fai_zip(p, nome, righe):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with zipfile.ZipFile(p, 'w') as z: z.writestr(nome, ''.join(','.join(f'"{x}"' for x in r) + '\n' for r in righe))


class Storico(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); T = self.t.name
        vecchi = {k: getattr(S, k) for k in ('C', 'D', 'ARCH', 'scarica')}
        self.addCleanup(lambda: [setattr(S, k, v) for k, v in vecchi.items()])
        S.C, S.D, S.ARCH = T, T + '/dati', T + '/dati/storico-energia'; S.scarica = lambda a: os.path.exists(S.zip_anno(a)); os.makedirs(S.D)
        json.dump({'comuni': [{'ipa': 'c_x1', 'cf': '123', 'nome': 'Provopoli', 'provincia': 'NA', 'regione': 'Campania'}]}, open(S.D + '/rubrica-comuni.json', 'w'))
        fai_zip(T + '/fonti/siope/SIOPE_ANAGRAFICHE.zip', 'ANAG_ENTI_SIOPE.D1.csv', [('900', '', '', '00000000123', 'PROVOPOLI'), ('901', '', '', '999', 'ALTRO')])

    def anno(self, a, righe): fai_zip(S.zip_anno(a), 'u.csv', righe)

    def giro(self):
        o = io.StringIO()
        with contextlib.redirect_stdout(o): rc = S.aggiorna()
        return rc, o.getvalue()

    def test_archivio(self):
        """somma i movimenti, scarta altri codici, anni ed enti; il secondo giro non rilegge; gli anni assenti non sono un errore"""
        self.anno(2020, [('900', '2020', '01', S.CODICE, '123456010'), ('900', '2020', '1', S.CODICE, '20'), ('900', '2020', '02', '1.03.02.05.006', '5'),
                         ('900', '2019', '03', S.CODICE, '7'), ('901', '2020', '01', S.CODICE, '9')])
        rc, o = self.giro(); self.assertEqual(rc, 0); self.assertIn('2021, 2022', o)
        self.assertEqual(S.leggi(2020)['comuni'], {'c_x1': {'01': 1234560.3}})
        self.assertIn('nessuna novità', self.giro()[1])
        self.assertIn('siope-storico', S.zip_anno(2022)); self.assertNotIn('storico', S.zip_anno(2023))
        o = io.StringIO()
        with contextlib.redirect_stdout(o): S.comune('provopoli'); S.stato()
        self.assertIn('2020: 1.234.560,30 € in 1 mesi', o.getvalue()); self.assertIn('Campania (1): 2020 1', o.getvalue())

    def test_correzioni(self):
        """un mese in più non crea copie; un importo corretto conserva la copia di prima; un file vuoto non tocca l'archivio"""
        r = [('900', '2023', '01', S.CODICE, '100')]; V = S.ARCH + '/versioni'
        self.anno(2023, r); self.giro(); self.anno(2023, r + [('900', '2023', '02', S.CODICE, '200')]); self.giro()
        self.assertEqual(S.leggi(2023)['comuni']['c_x1'], {'01': 1, '02': 2}); self.assertFalse(os.path.exists(V))
        self.anno(2023, [('900', '2023', '01', S.CODICE, '99900')]); self.giro()
        self.assertEqual(json.load(open(V + '/' + os.listdir(V)[0]))['comuni']['c_x1'], {'01': 1, '02': 2})
        self.anno(2023, [('901', '2023', '01', S.CODICE, '1')]); self.assertEqual(self.giro()[0], 1)
        self.assertEqual(S.leggi(2023)['comuni']['c_x1'], {'01': 999})

    def test_scarico_fallito(self):
        """scarica_fonti.sh: con siope.it fermo restano le copie di prima"""
        T = self.t.name; b = T + '/bin'; os.makedirs(b)
        for n, x in (('curl', 'exit 22'), ('python3', 'exit 1')):
            open(b + '/' + n, 'w').write('#!/bin/bash\n' + x + '\n'); os.chmod(b + '/' + n, 0o755)
        p = T + '/fonti/siope/SIOPE_ANAGRAFICHE.zip'; prima = open(p, 'rb').read()
        subprocess.run(['bash', os.path.join(ambiente.G, 'scarica_fonti.sh'), T, T], env={**os.environ, 'PATH': b + ':' + os.environ['PATH']}, capture_output=True)
        self.assertEqual(open(p, 'rb').read(), prima); self.assertFalse(os.path.exists(p + '.nuovo'))
