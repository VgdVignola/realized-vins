/* v1.158.0 — 🧮 Costi e resa (riservato): quanto costa e quanto rende una lavorazione, dal listino 2026 nel file xlsx.
   Ricavo = quantità × prezzo €/u × difficoltà (+ fusti) · giorni = quantità ÷ resa × difficoltà (per eccesso al ½) ·
   costo = materiali + giorni × costo squadra (1.300 €/giorno, 2 persone) + ancoraggi · MLC con semaforo al 55% ·
   prezzo minimo per il 55% · sconto massimo · compenso stimato (9% / 11% della MLC). Mai nell'offerta al cliente. */

const Costi = {
  L:null, voci:[{nome:'', quantita:'', difficolta:1}], extra:{ancoraggi:'', altri_costi:'', altri_ricavi:'', sconto_pct:''}, r:null, nome:'', id:'',
  e(x){ return x == null ? '—' : (Math.round(x * 100) / 100).toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2}) + ' €'; },
  p(x){ return x == null ? '—' : (x * 100).toLocaleString('it-IT', {maximumFractionDigits:1}) + '%'; },

  async render(){
    try { this.L = await API.get('/listino-xlsx'); } catch(e){ this.L = {errore:'Server non raggiungibile'}; }
    setTimeout(() => this.ricalcola(), 0);
    const L = this.L;
    if(L.errore) return `<h1>🧮 Costi e resa</h1><div class="box rosso">${U.esc(L.errore)}</div>`;
    return `<h1>🧮 Costi e resa <span class="tag">riservato</span></h1>
      <p class="occhiello">Quanto costa e quanto rende un lavoro, dal listino 2026 che compili nel file xlsx. Solo per te: non entra mai nell'offerta.</p>
      <div class="scheda cs-testa"><b>Listino</b> <code>${U.esc(L.file)}</code> · salvato ${U.esc(L.modificato)} ·
        <b>${L.completi}/${L.totale}</b> lavorazioni complete · squadra ${this.e(L.parametri.costo_squadra)}/giorno (${L.parametri.persone} persone)
        <button class="b piccolo" onclick="Costi.daCompletare()">📋 Da completare (per l'RC)</button>
        <button class="b piccolo" onclick="vaiA('costi')">↻ Rileggi l'xlsx</button></div>
      ${L.avvisi.length ? `<div class="box giallo">${L.avvisi.map(a => '<div>⚠️ ' + U.esc(a) + '</div>').join('')}</div>` : ''}
      <datalist id="cs-lav">${L.lavorazioni.map(x => `<option value="${U.esc(x.nome)}">${U.esc(x.unita)}${x.mancano.length ? ' · incompleta' : ''}</option>`).join('')}</datalist>
      <div class="cs-wrap">
        <div><table class="tabdati cs-tab"><thead><tr><th>Lavorazione</th><th>Q.tà</th><th>Diff.</th><th>Prezzo €/u</th><th>Resa u/g</th><th>Mat. €/u</th>
            <th>Giorni</th><th>Ricavo</th><th>Costo</th><th>MLC</th><th></th></tr></thead><tbody id="cs-righe"></tbody></table>
          <button class="b piccolo" onclick="Costi.voci.push({nome:'',quantita:'',difficolta:1});Costi.disegnaRighe()">+ Lavorazione</button>
          <div class="griglia g2" style="margin-top:10px">
            ${[['ancoraggi','Ancoraggi (n.)'], ['sconto_pct','Sconto al cliente (%)'], ['altri_costi','Altri costi € (noleggi, discarica, trasferta)'], ['altri_ricavi','Altri ricavi €']]
              .map(([k, t]) => `<div class="campo"><label>${t}</label><input type="number" step="0.01" value="${U.esc(this.extra[k])}" oninput="Costi.extra['${k}']=this.value;Costi.ricalcolaPoi()"></div>`).join('')}
          </div></div>
        <aside id="cs-tot" class="scheda"></aside>
      </div>
      <div class="azioni"><input id="cs-nome" placeholder="Nome del calcolo (es. Via Roma 5 – cornicioni)" value="${U.esc(this.nome)}" style="min-width:300px">
        <button class="b primario" onclick="Costi.salva()">💾 Salva il calcolo</button>
        <button class="b" onclick="Costi.salvati()">📂 Calcoli salvati</button>
        <button class="b fantasma" onclick="Costi.voci=[{nome:'',quantita:'',difficolta:1}];Costi.extra={ancoraggi:'',altri_costi:'',altri_ricavi:'',sconto_pct:''};Costi.nome='';Costi.id='';vaiA('costi')">Nuovo</button></div>
      <p class="cl-origine">Formule: ricavo = quantità × prezzo × difficoltà (+ fusti) · giorni = quantità ÷ resa × difficoltà, per eccesso al mezzo giorno ·
        costo = quantità × materiali (+ extra e fusti) + giorni × costo squadra + ancoraggi × costo interno · MLC = (ricavo − costi) ÷ ricavo ·
        compenso = 9% della MLC se ≤ 55%, 11% se oltre (contratto TC Junior). I campi della riga sovrascrivono il listino solo per questo calcolo («e se…»).</p>`;
  },

  lav(nome){ return (this.L.lavorazioni || []).find(x => x.nome.toUpperCase() === String(nome || '').toUpperCase()); },
  disegnaRighe(){
    const el = document.getElementById('cs-righe'); if(!el) return;
    const rr = (this.r && this.r.righe) || [];
    el.innerHTML = this.voci.map((v, i) => { const b = this.lav(v.nome) || {}, x = rr[i] || {};
      const ph = k => b[k] != null ? String(b[k]).replace('.', ',') : 'vuoto';
      const inp = (k, w, step) => `<input type="number" step="${step || 'any'}" style="width:${w}px" value="${U.esc(v[k] ?? '')}" placeholder="${ph(k)}" oninput="Costi.voci[${i}]['${k}']=this.value;Costi.ricalcolaPoi()">`;
      return `<tr class="${x.avvisi && x.avvisi.length ? 'cs-incompleta' : ''}">
        <td><input list="cs-lav" value="${U.esc(v.nome)}" style="min-width:230px" onchange="Costi.voci[${i}].nome=this.value;Costi.ricalcola(true)" placeholder="scegli dal listino">
          <small class="cl-origine">${U.esc(b.unita || '')}${x.avvisi && x.avvisi.length ? ' · ⚠️ ' + U.esc(x.avvisi.join('; ')) : ''}</small></td>
        <td><input type="number" step="any" style="width:70px" value="${U.esc(v.quantita)}" oninput="Costi.voci[${i}].quantita=this.value;Costi.ricalcolaPoi()"></td>
        <td><input type="number" step="0.1" min="0.1" max="3" style="width:55px" value="${U.esc(v.difficolta)}" oninput="Costi.voci[${i}].difficolta=this.value;Costi.ricalcolaPoi()"></td>
        <td>${inp('prezzo', 75)}</td><td>${inp('resa', 60)}</td><td>${inp('costoMat', 65)}</td>
        <td class="num">${x.giorni ?? ''}</td><td class="num">${x.ricavo != null ? this.e(x.ricavo) : ''}</td><td class="num">${x.costo != null ? this.e(x.costo) : ''}</td>
        <td class="num ${x.mlc != null && x.mlc < 0.55 ? 'cs-rosso' : 'cs-verde'}">${x.mlc != null ? this.p(x.mlc) : ''}</td>
        <td><button class="b fantasma piccolo" onclick="Costi.voci.splice(${i},1);if(!Costi.voci.length)Costi.voci.push({nome:'',quantita:'',difficolta:1});Costi.ricalcola(true)">×</button></td></tr>`; }).join('');
  },

  _t:null,
  ricalcolaPoi(){ clearTimeout(this._t); this._t = setTimeout(() => this.ricalcola(false), 350); },
  async ricalcola(ridisegna){
    const voci = this.voci.filter(v => v.nome);
    this.r = await API.post('/calcolo-costi', {voci, extra:this.extra});
    // le righe calcolate sono nell'ordine delle voci con nome: riallineo
    const out = []; let k = 0; this.voci.forEach(v => out.push(v.nome ? (this.r.righe || [])[k++] : null)); this.r.righe = out;
    if(ridisegna !== false || !document.querySelector('#cs-righe input')) this.disegnaRighe();
    else { const tr = document.querySelectorAll('#cs-righe tr'); this.r.righe.forEach((x, i) => { if(!x || !tr[i]) return;
      const c = tr[i].children; c[6].textContent = x.giorni; c[7].textContent = this.e(x.ricavo); c[8].textContent = this.e(x.costo);
      c[9].textContent = x.mlc != null ? this.p(x.mlc) : ''; c[9].className = 'num ' + (x.mlc != null && x.mlc < 0.55 ? 'cs-rosso' : 'cs-verde'); }); }
    this.disegnaTotali();
  },
  disegnaTotali(){
    const el = document.getElementById('cs-tot'); if(!el || !this.r || !this.r.totali) return;
    const t = this.r.totali;
    el.innerHTML = `<h3>Totale</h3>
      <div class="cs-mlc ${t.semaforo}">${this.p(t.mlc)}<small>MLC · minimo 55%</small></div>
      ${(this.r.avvisi || []).filter(a => a.includes('5 giorni')).map(a => '<div class="box giallo">⚠️ ' + U.esc(a) + '</div>').join('')}
      <table class="cs-sint"><tbody>
        <tr><td>Ricavo</td><td>${this.e(t.ricavo)}</td></tr>${t.sconto ? `<tr><td><small>di cui sconto</small></td><td><small>− ${this.e(t.sconto)}</small></td></tr>` : ''}
        <tr><td>Costi</td><td>${this.e(t.costo)}</td></tr>
        <tr><td><small>squadra (${t.giorni} giorni)</small></td><td><small>${this.e(t.squadra)}</small></td></tr>
        <tr><td><small>materiali</small></td><td><small>${this.e(t.materiali)}</small></td></tr>
        <tr><td><b>Margine</b></td><td><b>${this.e(t.margine)}</b></td></tr>
        <tr><td>Prezzo minimo per il 55%</td><td>${this.e(t.prezzoMinimo55)}</td></tr>
        <tr><td>Sconto massimo restando al 55%</td><td>${t.scontoMassimoPct}%</td></tr>
        <tr><td><b>Compenso stimato</b> (${Math.round(t.compensoPct * 100)}%)</td><td><b>${this.e(t.compenso)}</b></td></tr></tbody></table>
      <p class="cl-origine">Il compenso matura quando il cliente paga; acconti mensili 3% dell'incassato, conguaglio a fine commessa (contratto).</p>`;
  },

  daCompletare(){
    const righe = this.L.lavorazioni.filter(x => x.mancano.length);
    const testo = 'Listino 2026 — dati da completare (' + righe.length + ' lavorazioni)\n\n' + righe.map(x => '- ' + x.nome + ' (' + x.unita + '): ' + x.mancano.join(', ')).join('\n')
      + '\n\nParametri da confermare: costi dei materiali (confezione e resa); costo degli ancoraggi per cantieri oltre 5 giorni.'
      + '\nLavorazioni senza descrizione nelle schede gestionale (richiedere a RC): ' + (this.L.lavorazioni.filter(x => /RICHIEDERE A RC/.test(x.note)).map(x => x.nome).join('; ') || 'nessuna') + '.';
    modale(`<h3>📋 Da completare nel listino</h3><p class="cl-origine">Da portare al Responsabile Commerciale. Poi compili l'xlsx e VinS lo rilegge.</p>
      <textarea style="width:100%;min-height:320px;font-size:12.5px">${U.esc(testo)}</textarea>
      <div class="azioni"><button class="b primario" onclick="navigator.clipboard.writeText(this.closest('.modale, .velo, body').querySelector('textarea').value).then(()=>avviso('Copiato','ok'))">Copia</button></div>`);
  },

  async salva(){
    this.nome = document.getElementById('cs-nome').value.trim();
    if(!this.nome) return avviso('Dai un nome al calcolo', 'err');
    const r = await API.post('/calcolo-costi/salva', {id:this.id, calcolo:{nome:this.nome, voci:this.voci, extra:this.extra, totali:this.r && this.r.totali}});
    if(r.errore) return avviso(r.errore, 'err');
    this.id = r.id; avviso('Calcolo salvato', 'ok');
  },
  async salvati(){
    const r = await API.get('/calcolo-costi/salvati');
    modale(`<h3>📂 Calcoli salvati</h3>${(r.calcoli || []).length ? `<table class="tabdati"><tbody>${r.calcoli.map(c => `<tr>
        <td><b>${U.esc(c.nome)}</b><br><small>${U.esc((c.salvato || '').replace('T', ' '))}</small></td>
        <td class="num">${c.totali ? this.e(c.totali.ricavo) + '<br><small>MLC ' + this.p(c.totali.mlc) + '</small>' : ''}</td>
        <td><button class="b piccolo" onclick='Costi.apri(${JSON.stringify(c.id)})'>Apri</button></td></tr>`).join('')}</tbody></table>` : '<p>Nessun calcolo salvato.</p>'}`);
    this._salvati = r.calcoli || [];
  },
  apri(id){
    const c = (this._salvati || []).find(x => x.id === id); if(!c) return;
    Object.assign(this, {voci:c.voci, extra:c.extra, nome:c.nome, id:c.id}); chiudiModale(); vaiA('costi');
  },
};
