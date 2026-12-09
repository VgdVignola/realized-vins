/* 📚 Modelli WhatsApp — v3.18.2 (18/10/2026, richiesta di Vincenzo).
   In «Messaggi»: modelli standard modificabili (✎), nuovi modelli, e invio di un modello a
   👤 clienti scelti · 👥 un gruppo (solo iscritti con consenso WhatsApp) · 📱 numeri scritti a mano.
   L'invio passa dalla coda della 📣 Campagna WhatsApp (server): fino a 10 destinatari parte subito, oltre in fila
   (45–90 s, 9–19 lun–ven, max 30 al giorno). «Allega il mio contatto» = scheda contatto di Vincenzo dopo il testo.
   {nome} = nome nel saluto. Prova sempre possibile al solo 377 961 0657. */

const FIRMA_WA = '\n\n— *Arch. Vincenzo Vignola*\nin collaborazione con Realized S.r.l.\n📞 [cellulare]\n✉️ vgdvignola@gmail.com\n\n_Per non ricevere altri messaggi risponda NO._';

const ModelliWA = {
  m:null, aperto:null, dest:'clienti', scelti:[], cerca:'', numeri:'', gruppi:['amministratori'],
  BASE:[],

  async carica(){
    try { const r = await API.get('/modelli-wa'); this.m = r.modelli || JSON.parse(JSON.stringify(this.BASE)); } catch(e){ this.m = JSON.parse(JSON.stringify(this.BASE)); }
    this.BASE.forEach(b => { if(!this.m.some(x => x.id === b.id)) this.m.push(JSON.parse(JSON.stringify(b))); });   // v3.5: i modelli nuovi compaiono anche se ne hai salvati di tuoi
  },
  async salva(){ const r = await API.post('/modelli-wa/salva', {modelli:this.m}); if(r.errore) avviso(r.errore, 'err'); },
  ridisegna(){ const el = document.getElementById('mwa-box'); if(el) el.outerHTML = this.box(); },

  box(){
    if(!this.m) return '<div id="mwa-box"></div>';
    const a = this.m.find(x => x.id === this.aperto);
    return `<div class="scheda" id="mwa-box"><h2 style="margin-top:0">📚 Modelli WhatsApp</h2>
      <p class="cl-origine">Scegli un modello, correggilo (✎) e mandalo a clienti, a un gruppo o a numeri che scrivi tu. <b>{nome}</b> = nome nel saluto. Partono dal 348 541 1306.</p>
      <div class="azioni">${this.m.map(x => `<button class="b ${x.id === this.aperto ? 'primario' : ''}" onclick="ModelliWA.apri('${x.id}')">${U.esc(x.titolo)}</button>`).join('')}
        <button class="b fantasma" onclick="ModelliWA.nuovo()">＋ Nuovo modello</button></div>
      ${a ? this.editor(a) : ''}</div>`;
  },
  editor(a){
    const cl = (STATO.clienti || []), q = this.cerca.trim().toLowerCase();
    const ris = q.length < 2 ? [] : cl.filter(c => (c.nome || '').toLowerCase().includes(q) || (c.telefono || '').replace(/\D/g, '').includes(q.replace(/\D/g, '') || '§')).slice(0, 10);
    const tab = (k, n) => `<button class="b piccolo ${this.dest === k ? 'primario' : ''}" onclick="ModelliWA.leggi();ModelliWA.dest='${k}';ModelliWA.ridisegna()">${n}</button>`;
    let dst = '';
    if(this.dest === 'clienti') dst = `<input type="search" id="mwa-q" value="${U.esc(this.cerca)}" placeholder="cerca cliente per nome o telefono" style="width:100%"
        oninput="ModelliWA.leggi();ModelliWA.cerca=this.value;clearTimeout(ModelliWA._t);ModelliWA._t=setTimeout(()=>{ModelliWA.ridisegna();const e=document.getElementById('mwa-q');if(e){e.focus();e.setSelectionRange(e.value.length,e.value.length)}},300)">
      ${ris.map(c => `<div class="azioni" style="padding:2px 0"><span style="flex:1">${U.esc(c.nome)} <small>${U.esc(c.telefono || '')}</small></span>
        <button class="b piccolo" onclick="ModelliWA.leggi();ModelliWA.aggiungi('${c.id}')">＋</button></div>`).join('')}
      <div>${this.scelti.map(x => `<span class="tag">${U.esc(x.nome)} <a onclick="ModelliWA.leggi();ModelliWA.scelti=ModelliWA.scelti.filter(y=>y.numero!=='${x.numero}');ModelliWA.ridisegna()">✕</a></span>`).join(' ') || '<small class="cl-origine">nessun cliente scelto</small>'}</div>`;
    else if(this.dest === 'gruppo') dst = Object.entries({amministratori:'🏢 Amministratori', tecnici:'📐 Tecnici', privati:'🏠 Privati'}).map(([g, n]) =>
        `<label style="margin-right:12px"><input type="checkbox" class="mwa-g" value="${g}" ${this.gruppi.includes(g) ? 'checked' : ''}> ${n}</label>`).join('') + '<br><small class="cl-origine">Solo iscritti con consenso WhatsApp (Fidelizzazione › Liste).</small>';
    else dst = `<textarea id="mwa-num" rows="3" style="width:100%" placeholder="un numero per riga, anche con il nome: 3331234567 Mario Rossi">${U.esc(this.numeri)}</textarea>`;
    return `<div class="campo"><label>Titolo</label><input id="mwa-tit" value="${U.esc(a.titolo)}"></div>
      <div class="campo"><label>Testo (✎ modificabile)</label><textarea id="mwa-testo" rows="14" style="width:100%">${U.esc(a.testo)}</textarea></div>
      <label><input type="checkbox" id="mwa-vc" ${a.vcard ? 'checked' : ''}> 📇 Allega la mia scheda contatto (il cliente tocca «Aggiungi»)</label>
      <div class="azioni"><button class="b" onclick="ModelliWA.salvaModello()">💾 Salva il modello</button>
        <button class="b fantasma" onclick="ModelliWA.elimina()">🗑 Elimina</button>
        <button class="b fantasma" onclick="ModelliWA.ripristina()">↺ Testi standard</button></div>
      <h3>A chi</h3><div class="azioni">${tab('clienti', '👤 Clienti')}${tab('gruppo', '👥 Gruppo')}${tab('numeri', '📱 Numeri')}</div>${dst}
      <div class="azioni" style="margin-top:10px"><button class="b giallo" onclick="ModelliWA.invia(true)">🧪 Prova solo al 377 961 0657</button>
        <button class="b primario" onclick="ModelliWA.invia(false)">📲 Invia</button></div>`;
  },
  async apri(id){ this.leggi(); this.aperto = this.aperto === id ? null : id; if(!(STATO.clienti || []).length) STATO.clienti = (await API.get('/clienti')).clienti || []; this.ridisegna(); },
  leggi(){
    const a = (this.m || []).find(x => x.id === this.aperto), g = id => document.getElementById(id);
    if(a && g('mwa-testo')){ a.titolo = g('mwa-tit').value; a.testo = g('mwa-testo').value; a.vcard = g('mwa-vc').checked; }
    if(g('mwa-num')) this.numeri = g('mwa-num').value;
    if(document.querySelector('.mwa-g')) this.gruppi = [...document.querySelectorAll('.mwa-g:checked')].map(x => x.value);
  },
  aggiungi(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const n = ((c.fidelizzazione || {}).recapiti || {}).whatsapp || c.telefono || '';
    if(!/^3/.test(n.replace(/\D/g, '').slice(-10))) return avviso('Questo cliente non ha un cellulare', 'err');
    if(!this.scelti.some(x => x.numero === n)) this.scelti.push({clienteId:c.id, nome:c.nome, numero:n});
    this.cerca = ''; this.ridisegna();
  },
  async salvaModello(){ this.leggi(); await this.salva(); avviso('💾 Modello salvato', 'ok'); this.ridisegna(); },
  async nuovo(){ this.leggi(); const id = 'm' + Date.now(); this.m.push({id, titolo:'✏️ Nuovo modello', vcard:false, testo:'Buongiorno{nome}, …' + FIRMA_WA}); this.aperto = id; await this.salva(); this.ridisegna(); },
  async elimina(){ if(!confirm('Eliminare questo modello?')) return; this.m = this.m.filter(x => x.id !== this.aperto); this.aperto = null; await this.salva(); this.ridisegna(); },
  async ripristina(){ if(!confirm('Rimettere i modelli standard? I tuoi modelli nuovi restano, quelli standard tornano al testo originale.')) return;
    this.m = this.BASE.map(b => JSON.parse(JSON.stringify(b))).concat(this.m.filter(x => !this.BASE.some(b => b.id === x.id))); await this.salva(); this.ridisegna(); },
  async invia(test){
    this.leggi(); const a = this.m.find(x => x.id === this.aperto); if(!a) return;
    const corpo = {testo:a.testo, vcard:a.vcard, test, titolo:a.titolo, modello:test ? '' : a.id};
    if(test){ corpo.destinatari = [{numero:'+393779610657', nome:'Vincenzo', clienteId:'cl-test-amministratore'}]; corpo.test = false; corpo.prova = true; }
    else if(this.dest === 'clienti'){ if(!this.scelti.length) return avviso('Scegli almeno un cliente', 'err'); corpo.destinatari = this.scelti; }
    else if(this.dest === 'numeri'){
      corpo.destinatari = this.numeri.split('\n').map(r => r.trim()).filter(Boolean).map(r => { const m = r.match(/^([+\d\s./-]{8,})\s*(.*)$/); return m ? {numero:m[1], nome:m[2] || ''} : null; }).filter(Boolean);
      if(!corpo.destinatari.length) return avviso('Scrivi almeno un numero di cellulare', 'err');
    } else { if(!this.gruppi.length) return avviso('Scegli almeno un gruppo', 'err'); corpo.gruppi = this.gruppi; corpo.testi = Object.fromEntries(this.gruppi.map(g => [g, a.testo])); }
    const n = corpo.destinatari ? corpo.destinatari.length : 'gli iscritti dei gruppi scelti';
    if(!confirm((test ? '🧪 PROVA solo al 377 961 0657' : 'Invio «' + a.titolo + '» a ' + n + (typeof n === 'number' ? ' destinatari' : '')) + (a.vcard ? ' con la tua scheda contatto' : '') + '. Procedo?')) return;
    const r = await API.post('/campagna-wa/avvia', corpo);
    if(r.errore) return avviso(r.errore, 'err');
    avviso(test ? '🧪 Prova in partenza verso il 377' : '📲 Invio avviato: lo segui in Fidelizzazione › Liste › 📣 Campagna', 'ok');
  },
};
