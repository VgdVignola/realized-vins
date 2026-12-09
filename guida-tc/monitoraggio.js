/* VinS Realized v1.3.0 — Monitoraggio delle fonti (freschezza, copertura, novità) e pagina DATI MANCANTI:
   per ogni Comune cosa non è stato trovato, come trovarlo, inserimento a mano con fonte e data, «da fare» in calendario. */
const Monitoraggio = {
  M: null, L: null, prov: '', gruppo: '', voce: '', soloPrior: false,
  esc(s){ return U.esc(s == null ? '' : String(s)); },
  SEM: {verde:'🟢', giallo:'🟡', rosso:'🔴'},

  render(){
    setTimeout(async () => { this.M = await API.get('/realized/monitoraggio'); this.disegna(); }, 30);
    return `<h1>Monitoraggio dati</h1><p class="occhiello">Quanto sono freschi i dati, quanto coprono i 1.478 Comuni, cosa è cambiato. Le istruzioni per aggiornare tutto sono in
      <b>companybrain › 10_Procedure</b> (anche in PDF su iCloud Drive/Realized).</p><div id="mo-el">Carico…</div>`;
  },
  disegna(){
    const el = document.getElementById('mo-el'); if(!el) return; const M = this.M;
    const nomiP = {NA:'Napoli', SA:'Salerno', CE:'Caserta', AV:'Avellino', BN:'Benevento'};
    el.innerHTML = `<h2>Fonti</h2><table style="width:100%;font-size:13px"><tr><th></th><th align="left">Fonte</th><th align="left">Dati al</th><th align="left">Aggiornata il</th><th align="left">Prossimo aggiornamento</th><th></th></tr>
      ${M.fonti.map(f => `<tr><td>${this.SEM[f.stato]}</td><td>${this.esc(f.nome)}</td><td>${this.esc(f.datiAl)}</td><td>${this.esc(f.aggiornato)}</td><td>${this.esc(f.prossimo)}</td><td class="cl-avv">${this.esc(f.errore)}</td></tr>`).join('')}</table>
      <p class="cl-origine">Aggiornamento completo: <code>bash aggiorna_tutto.sh</code> nella cartella guida-tc (Crucial X9 collegato). Programmato il 1° lunedì del mese alle 7:00 se attivi l’avvio automatico.</p>
      <h2>Dati mancanti per provincia</h2><table style="width:100%;font-size:12.5px"><tr><th align="left">Voce</th>${Object.keys(M.copertura).map(p => `<th>${nomiP[p]}<br><small>${M.copertura[p].comuni}</small></th>`).join('')}</tr>
      ${M.controlli.map(c => `<tr><td>${this.esc(c.gruppo)} · ${this.esc(c.voce)}</td>${Object.entries(M.copertura).map(([p, v]) => { const n = v.mancanti[c.codice] || 0;
        return `<td align="center" style="cursor:pointer;background:${n ? `rgba(219,68,55,${Math.min(.6, n / v.comuni)})` : '#e8f5e9'}" onclick="Monitoraggio.prov='${p}';Monitoraggio.voce='${c.codice}';vaiA('mancanti')">${n || '✓'}</td>`; }).join('')}</tr>`).join('')}</table>
      <p class="cl-origine">Clic su un numero: elenco di quei Comuni nella pagina «Dati mancanti».</p>
      <h2>Novità dagli aggiornamenti (${M.novita.length})</h2>${M.novita.length ? `<table style="width:100%;font-size:12.5px">${M.novita.slice(0, 150).map(n => `<tr><td>${this.esc(n.data)}</td><td>${this.esc(n.tipo)}</td>
        <td><a href="#" onclick="vaiA('rubricacomuni');setTimeout(()=>RubricaComuni.apri('${this.esc(n.ipa)}'),1500);return false">${this.esc(n.comune)}</a></td><td>${this.esc(n.testo)}</td></tr>`).join('')}</table>` : '<div class="vuoto-msg">Nessuna novità: compariranno dopo il prossimo aggiornamento (confronto con i dati di oggi).</div>'}
      <h2>Registro aggiornamenti</h2>${M.registro.map(r => `<div class="cl-origine">${this.esc(r.data)} · ${this.esc(r.cosa)}</div>`).join('')}`;
  },

  /* ---------------- DATI MANCANTI ---------------- */
  mancanti(){
    setTimeout(async () => { this.L = (await API.get('/realized/mancanti')).comuni; if(!this.M) this.M = await API.get('/realized/monitoraggio'); this.disegnaM(); }, 30);
    FiltroRegioni.hook = () => this.disegnaM();
    return `<h1>Dati mancanti</h1>${FiltroRegioni.barra()}<p class="occhiello">Per ogni Comune le informazioni <b>non trovate</b> nelle fonti ufficiali e sui siti, con <b>dove cercarle</b>.
      Quando trovi un dato (telefonata, sito, incontro) inseriscilo con ✎: viene salvato con fonte e data e il Comune esce dall’elenco per quella voce.</p>
      <div class="azioni"><label>Provincia <select id="dm-p" onchange="Monitoraggio.prov=this.value;Monitoraggio.disegnaM()"><option value="">tutte</option>${FiltroRegioni.opzioni().map(([p]) => `<option ${this.prov === p ? 'selected' : ''}>${p}</option>`).join('')}</select></label>
        <label>Gruppo <select onchange="Monitoraggio.gruppo=this.value;Monitoraggio.disegnaM()"><option value="">tutti</option>${['Persone', 'Uffici', 'Contatti', 'Energia', 'Pratica'].map(g => `<option>${g}</option>`).join('')}</select></label>
        <label>Voce <select id="dm-v" onchange="Monitoraggio.voce=this.value;Monitoraggio.disegnaM()"><option value="">tutte</option></select></label>
        <label><input type="checkbox" onchange="Monitoraggio.soloPrior=this.checked;Monitoraggio.disegnaM()"> solo i 50 con punteggio più alto</label>
        <button class="b fantasma" onclick="Monitoraggio.esporta()">⬇ Esporta CSV</button></div><div id="dm-el">Carico…</div>`;
  },
  filtrati(){
    let L = this.L.filter(x => FiltroRegioni.ok(x.provincia) && (!this.prov || x.provincia === this.prov));
    L = L.map(x => Object.assign({}, x, {m: x.mancanti.filter(v => (!this.gruppo || v.gruppo === this.gruppo) && (!this.voce || v.codice === this.voce))})).filter(x => x.m.length);
    L.sort((a, b) => b.punteggio - a.punteggio); if(this.soloPrior) L = L.slice(0, 50); return L;
  },
  disegnaM(){
    const el = document.getElementById('dm-el'); if(!el || !this.L) return;
    const sv = document.getElementById('dm-v'); if(sv && sv.options.length < 3) sv.innerHTML = '<option value="">tutte</option>' + this.M.controlli.map(c => `<option value="${c.codice}" ${this.voce === c.codice ? 'selected' : ''}>${this.esc(c.gruppo)} · ${this.esc(c.voce)}</option>`).join('');
    const L = this.filtrati();
    el.innerHTML = `<p><b>${L.length}</b> Comuni con dati mancanti · ${L.reduce((s, x) => s + x.m.length, 0)} voci da completare</p>
      <table style="width:100%;font-size:12.5px"><tr><th align="left">Comune</th><th>Punti</th><th align="left">Cosa manca · dove cercarlo</th><th></th></tr>
      ${L.slice(0, 300).map(x => `<tr><td><b>${this.esc(x.nome)}</b> <small>(${x.provincia})</small><br><small class="cl-origine">${(x.abitanti || 0).toLocaleString('it-IT')} ab.</small></td><td align="center">${x.punteggio}</td>
        <td>${x.m.map(v => `<div><span class="b piccolo fantasma" style="cursor:pointer" title="Inserisci il dato trovato" onclick="Monitoraggio.inserisci('${x.ipa}','${v.codice}','${this.esc(v.voce).replace(/'/g, '’')}')">✎</span> <b>${this.esc(v.voce)}</b> <small class="cl-origine">— ${this.esc(v.come)}</small></div>`).join('')}</td>
        <td><button class="b piccolo" onclick="vaiA('rubricacomuni');setTimeout(()=>RubricaComuni.apri('${x.ipa}'),1500)">Fascicolo</button>
          <button class="b piccolo fantasma" onclick="Monitoraggio.daFare('${x.ipa}')">+ Da fare</button></td></tr>`).join('')}</table>
      ${L.length > 300 ? '<p class="cl-origine">Mostrati i primi 300: usa i filtri.</p>' : ''}`;
  },
  async inserisci(ipa, codice, voce){
    const val = prompt(`${voce}: cosa hai trovato? (es. nome, telefono, «nessuno», «paga tramite partecipata»)`); if(val === null || !val.trim()) return;
    const fonte = prompt('Fonte (es. telefonata a Segreteria, sito › Giunta, incontro):', '') || '';
    const man = (await API.get('/realized/dati?f=manuali')) || {}; delete man.errore;
    (man[ipa] = man[ipa] || {})[codice] = {valore: val.trim(), fonte, data: new Date().toISOString().slice(0, 10)};
    await API.post('/realized/dati', {f:'manuali', dati:man}); avviso('Dato salvato con fonte e data', 'ok');
    this.L = (await API.get('/realized/mancanti')).comuni; this.disegnaM();
  },
  async daFare(ipa){
    if(typeof RubricaComuni === 'undefined') return; await RubricaComuni.carica();
    const c = RubricaComuni.R.comuni.find(x => x.ipa === ipa), x = this.L.find(y => y.ipa === ipa); RubricaComuni.c = c;
    const data = prompt('Quando? (AAAA-MM-GG)', new Date(Date.now() + 86400000).toISOString().slice(0, 10)); if(!data) return;
    const s = Object.assign({fase:'da_contattare', persone:[], note:''}, Realized.stato(c.id));
    const a = {id:'at' + Date.now(), data, ora:'09:30', tipo:'📞 Telefonata', chi:'Segreteria / Ufficio tecnico', esito:'Completare: ' + x.mancanti.map(v => v.voce).join(', '), fatto:false};
    (s.attivita = s.attivita || []).push(a); Realized.P[c.id] = s; await Realized.salva('pipeline', Realized.P); await RubricaComuni.inCalendario(a);
    avviso('Aggiunto al fascicolo e al calendario', 'ok');
  },
  esporta(){
    const L = this.filtrati(), righe = [['Comune', 'Provincia', 'Abitanti', 'Punteggio', 'Voce mancante', 'Dove cercarla']];
    L.forEach(x => x.m.forEach(v => righe.push([x.nome, x.provincia, x.abitanti, x.punteggio, v.voce, v.come])));
    const csv = righe.map(r => r.map(v => '"' + String(v).replace(/"/g, '""') + '"').join(';')).join('\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + csv], {type:'text/csv'})); a.download = 'dati-mancanti-' + new Date().toISOString().slice(0, 10) + '.csv'; a.click();
  },
};
