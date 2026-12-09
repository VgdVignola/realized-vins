/* Mappa dei possibili clienti — vista «🗺 Mappa» in Possibili clienti.
   Pallini colorati per fase (gli stessi colori dell'imbuto), più grandi se la priorità è
   alta; filtri per fase e comune; i clienti da gestionale; la tua posizione; «Vicini»
   per trovare i contatti a meno di 3 km da uno scelto; giro ottimizzato fino a 9 tappe
   che mescola possibili clienti e clienti (stessa /api/itinerario della mappa Clienti).
   Gli indirizzi si localizzano a blocchi con Google (va solo l'indirizzo). */

const ProspMappa = {
  mappa:null, filtri:null, clienti:true, comune:'', giro:[], itin:null, modo:'DRIVE', ritorno:false,
  pos:null, vicini:null, _livGiro:null, _livPos:null, fermare:false,
  COLORI:{da_arricchire:'#9aa6bd', da_contattare:'#0A2A66', in_contatto:'#2563eb', interessato:'#f59e0b',
          appuntamento:'#c99a06', convertito:'#16a34a', in_pausa:'#c7cedd', scartato:'#c0392b'},
  RAGGIO_KM:3,

  html(vis){
    const d = Prospetti.d;
    this.filtri = this.filtri || Object.fromEntries(d.fasi.map(([k]) => [k, !['convertito', 'scartato'].includes(k)]));
    const loc = vis.filter(p => p.lat), senza = vis.filter(p => !p.lat && p.indirizzo && !p.geoNonTrovato).length;
    const noInd = vis.filter(p => !p.indirizzo).length, nonTrov = vis.filter(p => p.geoNonTrovato).length;
    const comuni = {};
    loc.forEach(p => { if(p.citta) comuni[p.citta] = (comuni[p.citta] || 0) + 1; });
    return `<div class="pm-barra">
        ${senza ? `<button class="b giallo" onclick="ProspMappa.localizza(this)">📍 Localizza indirizzi (${senza} da fare)</button>` : ''}
        <button class="b" onclick="ProspMappa.miaPosizione(this)">🎯 La mia posizione</button>
        <select onchange="ProspMappa.comune=this.value;ProspMappa.disegna()"><option value="">Tutti i comuni (${loc.length})</option>
          ${Object.entries(comuni).sort((a, b) => b[1] - a[1]).map(([c, n]) => `<option ${this.comune === c ? 'selected' : ''} value="${U.esc(c)}">${U.esc(c)} (${n})</option>`).join('')}</select>
        <label class="interruttore"><input type="checkbox" ${this.clienti ? 'checked' : ''} onchange="ProspMappa.clienti=this.checked;ProspMappa.disegna()"> Clienti da gestionale</label>
        <label class="interruttore"><input type="checkbox" ${this.soloIncrocio ? 'checked' : ''} onchange="ProspMappa.soloIncrocio=this.checked;ProspMappa.disegna()"> <b style="color:#f97316">V</b> Solo incrocio Napoli Lead (${loc.filter(p => p.incrocio).length})</label>
        <label class="interruttore pm-giallo"><input type="checkbox" ${this.soloDubbi ? 'checked' : ''} onchange="ProspMappa.soloDubbi=this.checked;ProspMappa.disegna()"> ⚠ Solo dati da verificare (${loc.filter(p => Prospetti.dubbi(p).length).length})</label>
      </div>
      <div class="pm-filtri">${d.fasi.map(([k, n]) => `<label class="pm-f"><input type="checkbox" ${this.filtri[k] ? 'checked' : ''}
          onchange="ProspMappa.filtri['${k}']=this.checked;ProspMappa.disegna()"><i style="background:${this.COLORI[k]}"></i>${U.esc(n)} <b>${loc.filter(p => p.fase === k).length}</b></label>`).join('')}</div>
      <p class="cl-origine">${loc.length} di ${vis.length} contatti sulla mappa${senza ? ` · ${senza} da localizzare` : ''}${nonTrov ? ` · ${nonTrov} indirizzi non trovati` : ''}${noInd ? ` · ${noInd} senza indirizzo` : ''}.
        Pallino più grande = priorità più alta. Clic su un pallino: scheda, chiamata, giro, vicini.</p>
      <div class="cl-mappa-e-giro"><div id="pm-mappa" class="cl-mappa"></div><div id="pm-giro" class="cl-giro">${this.pannello()}</div></div>`;
  },

  visibili(){ return Prospetti.visibili().filter(p => p.lat && this.filtri[p.fase] && (!this.comune || p.citta === this.comune) && (!this.soloDubbi || Prospetti.dubbi(p).length)); },

  async disegna(){
    const el = document.getElementById('pm-mappa');
    if(!el) return;
    try { await Clienti.caricaLeaflet(); } catch(e){ el.innerHTML = '<p class="vuoto-msg">Mappa non disponibile: serve la connessione a internet.</p>'; return; }
    if(!(Clienti.luoghi || []).length) try { await Clienti.carica(); } catch(e){}
    // v1.119.5: dopo un'operazione (togli, stella, contattato…) la mappa si ridisegna ma resta dove eri
    let vistaPrima = null;
    if(this.mappa){ try { vistaPrima = {c:this.mappa.getCenter(), z:this.mappa.getZoom()}; this.mappa.remove(); } catch(e){} }
    if(!this._tieniVista) vistaPrima = null;
    this._tieniVista = false;
    const m = L.map(el).setView([40.85, 14.25], 11);
    if(typeof mappaDueDita === 'function') mappaDueDita(m);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom:19, attribution:'© OpenStreetMap'}).addTo(m);
    if(this.clienti) (Clienti.luoghi || []).filter(l => l.lat).forEach(l => {
      const cl = STATO.clienti.filter(c => c.luogoId === l.id);
      L.marker([l.lat, l.lng], {icon:L.divIcon({className:'cl-icona ' + (l.tipo === 'condominio' ? 'sim-cond' : 'sim-amm'), iconSize:[14, 14], iconAnchor:[7, 7]}),
        zIndexOffset:-100, opacity:.8}).addTo(m)
        .bindPopup(`<b>Cliente da gestionale</b> ·${cl.map(c => U.esc(c.nome)).join(', ') || U.esc(l.nome)}<br><small>${U.esc(l.indirizzoGoogle || l.indirizzo)}</small>
          <div class="pm-pop-az"><button class="b piccolo" onclick="ProspMappa.aggiungi('${l.id}')">${this.giro.includes(l.id) ? '✓ nel giro' : '+ Giro'}</button>
            ${cl.map(c => `<button class="b piccolo pericolo" title="Elimina il contatto ${U.esc(c.nome)}" onclick="ProspMappa.eliminaCliente('${U.esc(c.id)}')">🗑 Elimina${cl.length > 1 ? ' ' + U.esc(c.nome) : ''}</button>`).join('')}</div>`);
    });
    const punti = [];
    this.visibili().forEach(p => {
      const dubbio = Prospetti.dubbi(p).length > 0;      // bordo giallo: dati da verificare
      if(p.incrocio){     // dall'incrocio Clienti vs Napoli Lead: V arancione, ben visibile
        L.marker([p.lat, p.lng], {icon:L.divIcon({className:'pm-v' + (dubbio || p.incrocio.esito === 'DA VERIFICARE' ? ' pm-v-dubbio' : ''),
          html:'<svg viewBox="0 0 24 24" width="26" height="26"><path d="M2 3h6l4 11 4-11h6L15 21H9z" fill="#f97316" stroke="#7c2d12" stroke-width="1.6" stroke-linejoin="round"/></svg>',
          iconSize:[26, 26], iconAnchor:[13, 22]}), zIndexOffset:1000}).addTo(m).bindPopup(() => this.popup(p));
      } else L.circleMarker([p.lat, p.lng], {radius:5 + Math.round((p.priorita || 0) / 20), color:dubbio ? '#facc15' : '#fff', weight:dubbio ? 4 : 1.5,
        fillColor:this.COLORI[p.fase] || '#0A2A66', fillOpacity:.9}).addTo(m).bindPopup(() => this.popup(p));
      punti.push([p.lat, p.lng]);
    });
    if(vistaPrima) m.setView(vistaPrima.c, vistaPrima.z, {animate:false});
    else if(punti.length) m.fitBounds(punti, {padding:[30, 30], maxZoom:15});
    this.mappa = m;
    this.disegnaPos(); this.disegnaGiro();
  },

  popup(p){
    const fase = (Prospetti.d.fasi.find(f => f[0] === p.fase) || [])[1] || p.fase, x = p.extra || {};
    const inc = p.incrocio ? `<div style="color:#c2410c"><b>V · Incrocio Napoli Lead</b> — ${p.incrocio.esito === 'DA VERIFICARE'
      ? 'da verificare' + (p.incrocio.clienteCorrispondente ? ': simile al cliente ' + U.esc(p.incrocio.clienteCorrispondente) + ' (' + U.esc(p.incrocio.campi || '') + ')' : '')
      : 'nessun riscontro tra i Clienti'}</div>` : '';
    return inc + `<b>${U.esc(p.nome)}</b><br><small>${U.esc(p.indirizzoGoogle || p.indirizzo || '')}${p.zona ? ' · ' + U.esc(p.zona) : ''}</small>
      <br><span style="color:${this.COLORI[p.fase]}">●</span> ${U.esc(fase)} · priorità ${p.priorita || 0}${x.recensioni ? ' · ⭐ ' + x.voto + ' (' + x.recensioni + ')' : ''}
      ${p.telefono ? `<br><a href="tel:${U.esc(p.telefono)}">📞 ${U.esc(p.telefono)}</a>` : ''}${p.email ? `<br><a href="mailto:${U.esc(p.email)}">✉️ ${U.esc(p.email)}</a>` : ''}
      ${Prospetti.dubbi(p).length ? `<div class="pr-dubbi">⚠ ${Prospetti.dubbi(p).map(x => U.esc(x)).join('<br>⚠ ')}</div>` : ''}
      <div class="pm-pop-az"><button class="b piccolo primario" onclick="Prospetti.apri('${p.id}')">Scheda</button>
        <button class="b piccolo" onclick="ContattoEA.apri('prospetto', '${p.id}')">📇</button>
        <button class="b piccolo" onclick="ProspMappa.aggiungi('${p.id}')">${this.giro.includes(p.id) ? '✓ nel giro' : '+ Giro'}</button>
        <button class="b piccolo" onclick="ProspMappa.viciniA('${p.id}')">🔎 Vicini</button>
        <button class="b piccolo pericolo" title="Elimina questo contatto (non è un buon contatto)" onclick="ProspMappa.elimina('${p.id}')">🗑 Elimina</button>
        ${p.maps ? `<a class="b piccolo" href="${U.esc(p.maps)}" target="_blank" rel="noopener">Maps</a>` : ''}</div>`;
  },

  /* elimina un cliente (quadratino «Cliente da gestionale») dalla mappa, senza perdere zona e zoom */
  async eliminaCliente(id){
    const c = STATO.clienti.find(x => x.id === id);
    if(!c || !confirm('Eliminare il contatto «' + c.nome + '» dai Clienti?\nNon si può annullare.')) return;
    STATO.clienti = STATO.clienti.filter(x => x.id !== id);
    const r = await API.post('/clienti', {clienti: STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    const centro = this.mappa && this.mappa.getCenter(), z = this.mappa && this.mappa.getZoom();
    await this.disegna();
    if(centro) this.mappa.setView(centro, z, {animate:false});
    avviso('Contatto eliminato: ' + c.nome, 'ok');
  },

  /* elimina un contatto direttamente dalla mappa, senza perdere zona e zoom */
  async elimina(id){
    const p = Prospetti.d.prospetti.find(x => x.id === id);
    if(!p || !confirm('Eliminare «' + p.nome + '» dai possibili clienti?\nNon si può annullare.')) return;
    const r = await API.post('/prospetti/elimina', {id});
    if(r.errore) return avviso(r.errore, 'err');
    Prospetti.d.prospetti = Prospetti.d.prospetti.filter(x => x.id !== id);
    this.giro = (this.giro || []).filter(x => x !== id);
    const c = this.mappa && this.mappa.getCenter(), z = this.mappa && this.mappa.getZoom();
    await this.disegna();
    if(c) this.mappa.setView(c, z, {animate:false});
    avviso('Contatto eliminato', 'ok');
  },

  /* ---------------- localizzazione a blocchi ---------------- */
  async localizza(bt){
    if(bt.dataset.attivo){ this.fermare = true; bt.textContent = 'Mi fermo dopo questo blocco…'; return; }
    bt.dataset.attivo = '1'; this.fermare = false;
    let fatti = 0, ultimo = null;
    while(true){
      bt.textContent = `📍 Localizzo… ${fatti} fatti (clic per fermare)`;
      let r;
      try { r = await API.post('/prospetti/geocodifica', {limite:40, lista:Prospetti.lista}); } catch(e){ avviso('Server non raggiungibile', 'err'); break; }
      ultimo = r;
      if(r.errore){ avviso('Localizzazione interrotta: ' + r.errore, 'err'); break; }
      fatti += r.fatti;
      if(!r.restanti || !r.fatti || this.fermare) break;
    }
    delete bt.dataset.attivo;
    if(ultimo && !ultimo.errore) avviso(`Localizzati ${fatti} indirizzi${ultimo.restanti ? ' · ne restano ' + ultimo.restanti : ''}`, 'ok');
    vaiA('prospetti');
  },

  /* ---------------- posizione ---------------- */
  miaPosizione(bt){
    if(!navigator.geolocation) return avviso('Questo browser non può rilevare la posizione', 'err');
    if(bt) bt.disabled = true;
    navigator.geolocation.getCurrentPosition(p => {
      if(bt) bt.disabled = false;
      this.pos = {lat:p.coords.latitude, lng:p.coords.longitude, precisione:Math.round(p.coords.accuracy)};
      Clienti.posizione = this.pos;          // la stessa posizione vale anche per la mappa Clienti
      this.itin = null; this.aggiorna(); this.disegnaPos(true);
    }, e => { if(bt) bt.disabled = false; avviso('Posizione non disponibile: ' + e.message, 'err'); }, {enableHighAccuracy:true, timeout:15000});
  },

  disegnaPos(centra){
    const p = this.pos || Clienti.posizione;
    if(!this.mappa || !p) return;
    if(this._livPos) try { this._livPos.remove(); } catch(e){}
    this._livPos = L.circleMarker([p.lat, p.lng], {radius:8, color:'#fff', weight:3, fillColor:'#2563eb', fillOpacity:1}).addTo(this.mappa).bindPopup('Sei qui');
    if(centra) this.mappa.setView([p.lat, p.lng], 14);
  },

  /* ---------------- vicini ---------------- */
  km(a, b){
    const r = x => x * Math.PI / 180, dLa = r(b.lat - a.lat), dLo = r(b.lng - a.lng);
    const h = Math.sin(dLa / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(dLo / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(h));
  },

  viciniA(id){
    const c = Prospetti.perId(id);
    if(!c || !c.lat) return;
    const utili = ['da_contattare', 'in_contatto', 'interessato', 'appuntamento', 'da_arricchire'];
    const lista = Prospetti.d.prospetti.filter(p => p.id !== id && p.lat && utili.includes(p.fase))
      .map(p => ({p, km:this.km(c, p)})).filter(x => x.km <= this.RAGGIO_KM).sort((a, b) => a.km - b.km).slice(0, 12);
    this.vicini = {centro:c, lista};
    if(this.mappa){ this.mappa.closePopup(); this.mappa.setView([c.lat, c.lng], 14); }
    this.aggiorna();
  },

  /* ---------------- giro ---------------- */
  aggiungi(id){
    if(this.giro.includes(id)) return avviso('Già nel giro');
    if(this.giro.length >= 9) return avviso('Al massimo 9 tappe per giro', 'err');
    this.giro.push(id); this.itin = null;
    if(this.mappa) this.mappa.closePopup();
    this.aggiorna(); this.disegnaGiro();
  },
  aggiungiVicini(){
    const c = this.vicini;
    if(!c) return;
    [c.centro].concat(c.lista.map(x => x.p)).forEach(p => { if(this.giro.length < 9 && !this.giro.includes(p.id)) this.giro.push(p.id); });
    this.itin = null; this.aggiorna(); this.disegnaGiro();
  },
  togli(id){ this.giro = this.giro.filter(x => x !== id); this.itin = null; this.aggiorna(); this.disegnaGiro(); },
  svuota(){ this.giro = []; this.itin = null; this.aggiorna(); this.disegnaGiro(); },
  aggiorna(){ const el = document.getElementById('pm-giro'); if(el) el.innerHTML = this.pannello(); },

  tappa(id){
    const p = Prospetti.perId(id);
    if(p) return {nome:p.nome, sotto:p.indirizzoGoogle || p.indirizzo || '', lat:p.lat, lng:p.lng, tipo:'possibile cliente'};
    const l = (Clienti.luoghi || []).find(x => x.id === id), c = STATO.clienti.find(x => x.luogoId === id);
    return {nome:c ? c.nome : l ? l.nome : id, sotto:l ? l.indirizzo : '', lat:l && l.lat, lng:l && l.lng, tipo:'cliente da gestionale'};
  },

  pannello(){
    const it = this.itin, v = this.vicini;
    const modi = [['DRIVE', '🚗 Auto'], ['TWO_WHEELER', '🛵 Scooter'], ['WALK', '🚶 A piedi'], ['TRANSIT', '🚇 Mezzi']];
    let h = '';
    if(v) h += `<div class="pm-vicini"><h3>🔎 Vicino a ${U.esc(v.centro.nome)}</h3>
        <p class="cl-origine">${v.lista.length} contatti entro ${this.RAGGIO_KM} km, dal più vicino.</p>
        <ol>${v.lista.map(x => `<li><a href="#" onclick="Prospetti.apri('${x.p.id}');return false">${U.esc(x.p.nome)}</a>
          <small>${x.km.toFixed(1)} km · ${U.esc(((Prospetti.d.fasi.find(f => f[0] === x.p.fase) || [])[1]) || '')}${x.p.telefono ? ' · 📞' : ''}</small>
          <button class="b piccolo" onclick="ProspMappa.aggiungi('${x.p.id}')">${this.giro.includes(x.p.id) ? '✓' : '+'}</button></li>`).join('')}</ol>
        <div class="azioni">${v.lista.length ? '<button class="b giallo piccolo" onclick="ProspMappa.aggiungiVicini()">Metti nel giro (max 9)</button>' : ''}
          <button class="b fantasma piccolo" onclick="ProspMappa.vicini=null;ProspMappa.aggiorna()">Chiudi</button></div></div>`;
    h += `<h3>🧭 Giro (${this.giro.length} tappe)</h3>`;
    if(!this.giro.length) return h + `<p class="cl-origine">Clicca un pallino → «+ Giro», oppure «🔎 Vicini» per riempire la mezza giornata nella stessa zona. Puoi aggiungere anche i clienti da gestionale (quadratini).</p>`;
    if(it) h += `<div class="box verde cl-itin"><div class="tit">Ordine migliore · ${it.minutiTotali}′ · ${it.kmTotali} km</div>
        <ol>${it.tappe.map((t, i) => `<li>${t.id === 'partenza' ? '🎯 ' : ''}<b>${U.esc(t.id === 'partenza' ? t.nome : this.tappa(t.id).nome)}</b>
          ${it.tratti[i] ? `<br><small>↓ ${it.tratti[i].minuti}′ · ${it.tratti[i].km} km</small>` : ''}</li>`).join('')}${it.ritorno ? '<li>↩ ritorno alla partenza</li>' : ''}</ol>
        ${it.minutiOrdineInserito > it.minutiTotali ? `<p>Risparmi <b>${it.minutiOrdineInserito - it.minutiTotali}′</b> rispetto all’ordine di inserimento.</p>` : ''}
        <p class="cl-origine">Tempi: ${U.esc(it.fonte)}.</p>
        <a class="b primario" href="${U.esc(it.link)}" target="_blank" rel="noopener">Apri il giro in Google Maps</a></div>`;
    else h += `<ol class="cl-tappe">${this.giro.map(id => { const t = this.tappa(id);
        return `<li><b>${U.esc(t.nome)}</b> <small>${U.esc(t.tipo)} · ${U.esc(t.sotto)}</small>
          <button class="b piccolo" title="Togli" onclick="ProspMappa.togli('${id}')">✕</button></li>`; }).join('')}</ol>`;
    h += `<div class="campo"><label>Partenza</label><p class="cl-origine" style="margin:0">${this.pos || Clienti.posizione ? '🎯 dalla tua posizione' : 'dalla prima tappa (rileva la posizione per partire da dove sei)'}</p></div>
      <div class="campo"><label>Come ti muovi</label><select onchange="ProspMappa.modo=this.value;ProspMappa.itin=null;ProspMappa.aggiorna()">
        ${modi.map(([k, e]) => `<option value="${k}" ${this.modo === k ? 'selected' : ''}>${e}</option>`).join('')}</select></div>
      <label class="interruttore"><input type="checkbox" ${this.ritorno ? 'checked' : ''} onchange="ProspMappa.ritorno=this.checked;ProspMappa.itin=null;ProspMappa.aggiorna()"> Ritorno alla partenza</label>
      <div class="azioni"><button class="b giallo" onclick="ProspMappa.calcola(this)">Calcola il giro migliore</button>
        ${it ? '<button class="b" onclick="ProspMappa.itin=null;ProspMappa.aggiorna();ProspMappa.disegnaGiro()">Modifica tappe</button>' : ''}
        <button class="b fantasma" onclick="ProspMappa.svuota()">Svuota</button></div>`;
    return h;
  },

  async calcola(bt){
    if(bt){ bt.disabled = true; bt.textContent = 'Calcolo…'; }
    const p = this.pos || Clienti.posizione;
    const r = await API.post('/itinerario', {tappe:this.giro, modo:this.modo, ritorno:this.ritorno,
      partenza:p ? {lat:p.lat, lng:p.lng, nome:'La tua posizione'} : null});
    if(r.errore){ if(bt){ bt.disabled = false; bt.textContent = 'Calcola il giro migliore'; } return avviso(r.errore, 'err'); }
    this.itin = r; this.aggiorna(); this.disegnaGiro(true);
  },

  disegnaGiro(adatta){
    if(!this.mappa || !window.L) return;
    if(this._livGiro) try { this._livGiro.remove(); } catch(e){}
    const liv = L.layerGroup();
    const tappe = this.itin ? this.itin.tappe.filter(t => t.id !== 'partenza') : this.giro.map(id => Object.assign({id}, this.tappa(id))).filter(t => t.lat);
    tappe.forEach((t, i) => L.marker([t.lat, t.lng], {icon:L.divIcon({className:'cl-num', html:String(i + 1), iconSize:[22, 22], iconAnchor:[11, 28]}), zIndexOffset:1500}).addTo(liv));
    if(this.itin){
      const linea = this.itin.tappe.map(t => [t.lat, t.lng]);
      if(this.itin.ritorno) linea.push(linea[0]);
      L.polyline(linea, {color:'#c0392b', weight:3, opacity:.8}).addTo(liv);
      if(adatta) this.mappa.fitBounds(linea, {padding:[40, 40], maxZoom:15});
    }
    this._livGiro = liv.addTo(this.mappa);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .pm-barra{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
  .pm-barra select{max-width:100%}
  .pm-filtri{display:flex;flex-wrap:wrap;gap:6px 12px;margin:6px 0;font-size:13px}
  .pm-f{display:inline-flex;align-items:center;gap:5px;cursor:pointer}
  .pm-f i{width:11px;height:11px;border-radius:50%;display:inline-block;border:1.5px solid #fff;box-shadow:0 0 0 1px #0002}
  .pm-pop-az{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
  .pm-vicini{border-bottom:1px solid var(--bordo);padding-bottom:8px;margin-bottom:8px}
  .pm-vicini ol{padding-left:18px;margin:4px 0}.pm-vicini li{margin:4px 0}
  .pm-vicini li small{display:block;color:var(--tenue)}`;
  document.head.appendChild(st);
})();
