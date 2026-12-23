"""VinS Realized · Prove di Storia, telefonate, «Chi chiamo oggi», novità e numeri del mese (v2.65.0). Dati inventati."""
import os, unittest
import ambiente


class Comuni(unittest.TestCase):
    def setUp(self): os.chdir(ambiente.G)

    def test_storia(self):
        """Storia del Comune: solo aggiunte, ritorno indietro, riga rotta, appunti futuri fuori dalla cronologia"""
        import os,json,datetime
        import storia_comune as ST, diario_comune as D
        P={'pr-ipa-c_x1':{'fase':'da_contattare','note':'v','persone':[{'nome':'Tizio'}],'attivita':[{'id':'a1','data':'2026-12-01','esito':'x'}],'assegnato':'A'},'pr-ipa-c_x2':{'fase':'incontro'}}
        N={'pr-ipa-c_x1':{'fase':'contattato','note':'n','persone':[],'attivita':[{'id':'a2','data':'2026-12-02','esito':'y'}]}}
        M=ST.unisci_pratica(P,N); r=M['pr-ipa-c_x1']
        assert [a['id'] for a in r['attivita']]==['a1','a2'] and r['assegnato']=='A' and 'pr-ipa-c_x2' in M
        assert ST.unisci_pratica(M,M)==M
        assert ST.registra_pratica(P,M)==3, ST.righe('c_x1')
        assert ST.registra_pratica(M,M)==0
        v=ST.aggiungi('c_x1','nota','prova','2026-12-03'); n=len(ST.righe('c_x1')); ST.annulla('c_x1',v['id']); assert len(ST.righe('c_x1'))==n-1
        open('dati/storia-comuni/c_x1.jsonl','a').write('{"id":"rot'); ST.aggiungi('c_x1','nota','dopo'); assert ST.righe('c_x1')[-1]['testo']=='dopo'
        for b in (('c_x1','zz','t'),('c_x1','nota',' '),('../x','nota','t')):
            try: ST.aggiungi(*b); assert 0
            except ValueError: pass
        d=D.costruisci('c_x1',[],{'attivita':[{'id':'q','tipo':'Tel','data':'2099-01-01','esito':'fare','fatto':False}]},[],{},None,None,ST.eventi('c_x1',{'storia':[{'data':'2026-11-01','da':'da_contattare','a':'contattato'}]}))
        assert d['da_fare'][0]['testo']=='Tel · fare' and all(e['data']<'2099' for e in d['eventi'])

    def test_telefonata(self):
        """Telefonata: richiami, appuntamento, stop, valori sbagliati, mese nuovo, archivio rovinato mai riscritto"""
        import os,datetime as dt,json
        import comuni_mese as CM
        if os.path.exists(CM.FILE): os.remove(CM.FILE)
        T=lambda e,**k: CM.telefonata('c_x1','Provopoli (NA)',e,**k); oggi=dt.date.today(); D=lambda n:(oggi+dt.timedelta(n)).isoformat()
        r=T('non_risponde'); assert r['comune']['fase']==2 and r['azione']['tentativi']==1 and dt.date.fromisoformat(r['azione']['scadenza']).weekday()<5
        r=T('non_risponde'); ap=[a for a in r['comune']['azioni'] if a['stato']=='da fare']; assert len(ap)==1 and ap[0]['tentativi']==2
        r=T('parlato',nota='mandare scheda',quando=D(3)); ap=[a for a in r['comune']['azioni'] if a['stato']=='da fare']; assert len(ap)==1 and ap[0]['scadenza']==D(3) and r['comune']['fase']==2
        r=T('appuntamento',quando=D(5),ora='10:00',soggetto={'nome':'Tizio'}); ap=[a for a in r['comune']['azioni'] if a['stato']=='da fare']; assert len(ap)==1 and r['comune']['fase']==3 and 'Tizio' in ap[0]['testo']
        r=T('parlato'); assert r['comune']['fase']==3 and sum(a['stato']=='da fare' for a in r['comune']['azioni'])==2
        r=T('non_interessato'); assert r['comune']['stato']=='stop' and sum(a['stato']=='da fare' for a in r['comune']['azioni'])==1
        r=T('non_interessato'); assert sum(a['stato']=='da fare' for a in r['comune']['azioni'])==1
        r=T('parlato'); assert r['comune']['stato']=='attivo'
        for k in (dict(e='x'),dict(e='appuntamento'),dict(e='parlato',quando=D(-1)),dict(e='parlato',ora='9')):
            e=k.pop('e')
            try: T(e,**k); assert 0,e
            except ValueError: pass
        d=CM._carica(); m=CM.mese_corrente(); d['mesi']['2026-01']=d['mesi'].pop(m); CM._salva(d); r=T('non_risponde'); assert r['comune']['riportatoDa']=='2026-01' and CM._carica()['mesi']['2026-01']['comuni']['c_x1']['stato']=='riportato'
        open(CM.FILE,'w').write('{rotto')
        try: T('parlato'); assert 0
        except RuntimeError: assert open(CM.FILE).read()=='{rotto'
        os.remove(CM.FILE); [os.remove('dati/'+x) for x in os.listdir('dati') if 'rovinato' in x]

    def test_chi_chiamo_oggi(self):
        """Scelta dei 5 Comuni: scadenze, già sentiti, richiami da fare"""
        import os,datetime as dt,json
        import oggi_comuni as O, quadro_comuni as QC, comuni_mese as CM
        g=dt.date.today(); D=lambda n:(g+dt.timedelta(n)).isoformat()
        R=[dict(ipa='c_y%d'%i,comune='Com%d'%i,prov='NA',commodity='luce',fornitore='F',fine=D(20+i*10),solidita='alta' if i%2 else 'bassa',comeFine='',spesaPrec=1000*(i+1)) for i in range(8)]
        R.append(dict(R[0],commodity='gas',fine=D(400))); assert O.candidati(R,'SA',g)==[] and len(O.candidati(R,'NA',g))==8 and len(O.candidati(R,'NA',g,{'c_y1'}))==7
        x=dict(O.candidati(R,'',g)[0],anno=2025,ultimo='')
        vecchia = QC.righe_priorita; self.addCleanup(setattr, QC, 'righe_priorita', vecchia); QC.righe_priorita=lambda *a:R
        out,n=O.da_chiamare(R,'',g,{'c_y3':{'eventi':[{'data':D(-2)}]}}); assert len(out)==5 and n==0 and 'c_y3' not in [r['ipa'] for r in out]
        CM.telefonata('c_y1','Com1 (NA)','non_risponde'); out,n=O.da_chiamare(R,'',g,{}); assert 'c_y1' not in [r['ipa'] for r in out]
        d=CM._carica(); d['mesi'][CM.mese_corrente()]['comuni']['c_y1']['azioni'][-1]['scadenza']=D(-1); CM._salva(d)
        out,n=O.da_chiamare(R,'',g,{}); assert n==1 and out[0]['ipa']=='c_y1' and out[0]['tipo']=='richiamo'; os.remove(CM.FILE)

    def test_novita_e_numeri(self):
        """Cambi notturni (prima volta solo fotografia, cambi di massa scartati) e numeri del mese"""
        import os,json; import novita_fonti as N, storia_comune as ST, numeri_mese as NM, datetime as dt
        R=lambda s,i='c_z1':{'ipa':i,'ruoliChiave':{'sindaco':{'nome':s},'tecnico':[{'responsabile':'T'}]}}
        Q=lambda f,e:{'c_z1':{'elettrica':{'fornitore':f,'fine':e}}}
        a=N.foto([R('Uno')],Q('Alfa','2026-12-31')); b=N.foto([R('Due')],Q('Alfa','2027-12-31'))
        c,s,x=N.confronta(a,b); assert {k for k,_,_ in c['c_z1']}=={'sindaco','fineLuce'} and s['c_z1']['sindaco']=='Due' and not x
        c,s,x=N.confronta(a,N.foto([R('')],{})); assert not c and s==a
        A=N.foto([R('Uno','c_%d'%i) for i in range(100)],{}); B=N.foto([R('Due' if i<60 else 'Uno','c_%d'%i) for i in range(100)],{}); c,s,x=N.confronta(A,B); assert x=={'sindaco'} and not c and s==A
        json.dump({'comuni':[R('Uno')]},open('dati/rubrica-comuni.json','w')); json.dump({'comuni':Q('Alfa','2026-12-31')},open('dati/quadro-comuni.json','w')); N.main(); assert not ST.righe('c_z1')
        json.dump({'comuni':[R('Due')]},open('dati/rubrica-comuni.json','w')); N.main(); N.main(); assert len(ST.righe('c_z1'))==1
        o=dt.date.today().isoformat(); M=o[:7]
        S,st=NM.passi_di([{'data':o,'tipo':'telefonata','esito':'non_risponde'}],[{'data':o,'tipo':'telefonata','esito':'parlato'},{'data':o,'campo':'fase','a':'documenti'}],{'attivita':[{'data':'2099-01-01','tipo':'Incontro'}]},{'m':{'comuni':{'c':{'storia':[{'data':o,'evento':'stop attività','esito':'x'}]}}}},[],'c')
        assert S=={(M,'chiamati'),(M,'risposto'),(M,'bollette')} and st=={M:'x'}

    def test_giro_siti_senza_tempo(self):
        """Un Comune senza sito non ha «secondi»: il giro deve arrivare in fondo (si fermava fino alla v2.65.0)"""
        import contextlib, io, tempestivita as T
        from unittest import mock
        with mock.patch.object(T, '_rubrica', return_value=[{'ipa': 'c_s%d' % i, 'nome': 'Prova %d' % i, 'provincia': 'NA', 'sito': ''} for i in range(3)]):
            o = io.StringIO()
            with contextlib.redirect_stdout(o): T.giro_siti(3)
        self.assertIn('[3/3]', o.getvalue()); self.assertIn('fatto in', o.getvalue())


if __name__ == '__main__': unittest.main()
