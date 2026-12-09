/* Note vocali — appunti parlati di sopralluoghi, incontri, appuntamenti e telefonate.
   Si registra dal telefono (o si carica un audio, anche un vocale WhatsApp); il server
   conserva l'audio, lo trascrive con Gemini e ne ricava sintesi, cose da ricordare,
   dati tecnici e impegni. Gli impegni diventano voci d'agenda o azioni del diario del
   cliente solo quando li porti tu, uno per uno.
   Mentre registri, ogni pezzo di audio (10 s) finisce anche nel browser (IndexedDB):
   se la pagina si chiude o manca la rete, la registrazione si recupera e si invia dopo. */

const NoteVocali = {
  note:[], gemini:false, ctx:{}, filtro:{q:'', tipo:'', stato:''}, aperta:null, attesa:null,
  rec:null, flusso:null, parti:[], inizio:0, accumulato:0, pausa:false, marcatori:[], timer:null,
  lucchetto:null, audioCtx:null, idCorrente:null, coda:[],

  TIPI:{sopralluogo:'🏢 Sopralluogo', incontro:'🤝 Incontro', appuntamento:'📅 Appuntamento',
        telefonata:'📞 Telefonata', promemoria:'📝 Promemoria', recap:'🌙 Recap della giornata',
        evento:'🎉 Evento', persona:'👤 Persona conosciuta', vins_bug:'🐞 Bug VinS', vins_idea:'💡 Idea VinS',
        vins:'🛠 Miglioramento VinS', auto:'✨ Riconosci da solo'},
  STATI:{vuota:'da scrivere', da_trascrivere:'da trascrivere', trascrivo:'trascrivo…', analizzo:'analizzo…',
         trascritta:'pronta', codifico:'codifico…', errore:'errore'},
  AZ:{appuntamento:'📅 Appuntamento', appinc:'📅🤝 Appuntamento + incontro', incontro:'🤝 Incontro', azione:'📞 Azione', cliente:'👤 Scheda cliente', prospetto:'✚ Possibile cliente', info:'ℹ️ Info di lavoro',
      vins:'🛠 Segnalazione VinS', conferma:'✔ Conferma attività'},
  // durate di riferimento (Tools/agenda/DURATE-E-CONTROLLO.md)
  DURATE:{appuntamento:60, sopralluogo:30, richiamo:5, invio:10, altro:15},

  puoRegistrare(){ return !!(window.isSecureContext && navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder); },

  /* ------------------------------------------------ coda nel browser (IndexedDB) */
  db(){
    if(this._db) return this._db;
    this._db = new Promise((ok, ko) => {
      const r = indexedDB.open('guida-tc-note-vocali', 1);
      r.onupgradeneeded = () => r.result.createObjectStore('code', {keyPath:'id'});
      r.onsuccess = () => ok(r.result); r.onerror = () => ko(r.error);
    });
    return this._db;
  },
  async idb(modo, fn){
    try {
      const db = await this.db();
      return await new Promise((ok, ko) => {
        const t = db.transaction('code', modo), st = t.objectStore('code'), r = fn(st);
        t.oncomplete = () => ok(r && r.result); t.onerror = () => ko(t.error);
      });
    } catch(e){ return null; }
  },
  metti(rec){ return this.idb('readwrite', st => st.put(rec)); },
  togli(id){ return this.idb('readwrite', st => st.delete(id)); },
  async inCoda(){ return (await this.idb('readonly', st => st.getAll())) || []; },

  /* ------------------------------------------------ pagina */
  async carica(){
    try { const r = await API.get('/note-vocali'); this.note = r.note || []; this.gemini = !!r.gemini; }
    catch(e){ this.note = []; this.offline = true; }
    this.coda = await this.inCoda();
  },

  async render(){
    await this.carica();
    if(typeof Agenda !== 'undefined' && !Agenda.dati) try { await Agenda.carica(); } catch(e){}
    this.sorveglia();
    const ctx = this.ctx, cl = STATO.clienti.find(c => c.id === ctx.clienteId);
    const oggi = this.impegniDiOggi();
    if(this._tipoPreset){ ctx.tipo = this._tipoPreset; this._tipoPreset = null; }
    const mic = this.puoRegistrare();
    return `<h1>Note vocali</h1>
      <p class="occhiello">Parla invece di scrivere: durante il sopralluogo, dopo l’incontro, in macchina dopo una telefonata.
        La dashboard conserva l’audio, lo trascrive e ti prepara sintesi, cose da ricordare e impegni da mettere in agenda.</p>
      ${this.coda.length ? `<div class="box giallo nv-coda"><div class="tit">⏳ ${this.coda.length} registrazion${this.coda.length > 1 ? 'i' : 'e'} ancora nel telefono</div>
        <p>Non sono arrivate al server (rete assente o pagina chiusa durante la registrazione). Non cancellare i dati del browser prima di inviarle.</p>
        ${this.coda.map(r => `<div class="nv-riga-coda"><span>${U.esc(this.TIPI[r.meta.tipo] || '')} · ${U.esc(r.meta.data)} ${U.esc(r.meta.ora)} · ${this.durata(r.meta.durata)}${r.finita ? '' : ' · interrotta'}</span>
          <span><button class="b piccolo primario" onclick="NoteVocali.inviaDaCoda('${r.id}')">Invia</button>
          <button class="b piccolo fantasma" onclick="NoteVocali.scartaCoda('${r.id}')">Scarta</button></span></div>`).join('')}</div>` : ''}
      <div class="nv-nuova">
        <h3>Nuova nota</h3>
        <div class="griglia g4 nv-ctx">
          <div class="campo"><label>Che cos’è</label><select id="nv-tipo" onchange="NoteVocali.ctx.tipo=this.value">${Object.entries(this.TIPI)
            .map(([k, v]) => `<option value="${k}" ${(ctx.tipo || 'sopralluogo') === k ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
          <div class="campo nv-largo"><label>Cliente <small>(facoltativo)</small></label>
            <input id="nv-cliente" list="nv-clienti" value="${U.esc(cl ? cl.nome : '')}" placeholder="Scrivi il nome…" onchange="NoteVocali.scegliCliente(this.value)">
            <datalist id="nv-clienti">${STATO.clienti.map(c => `<option value="${U.esc(c.nome)}">`).join('')}</datalist></div>
          <div class="campo nv-largo"><label>Impegno di oggi <small>(facoltativo)</small></label>
            <select id="nv-agenda" onchange="NoteVocali.scegliImpegno(this.value)"><option value="">— nessuno —</option>${oggi.map(o =>
              `<option value="${U.esc(o.chiave)}" ${ctx.agendaId === o.chiave ? 'selected' : ''}>${U.esc((o.v.ora || '') + ' ' + o.v.t)}</option>`).join('')}</select></div>
        </div>
        <div class="nv-bottoni">
          ${mic ? `<button class="b nv-grande" onclick="NoteVocali.registra()">🎙 Registra</button>` :
            `<label class="b nv-grande">🎙 Registra con il telefono<input type="file" accept="audio/*" capture hidden onchange="NoteVocali.daFile(this)"></label>`}
          <label class="b">📎 Carica un audio<input type="file" accept="audio/*,.opus,.m4a,.ogg,.oga,.amr,.3gp,.mp3,.wav,.aac,.webm" hidden onchange="NoteVocali.daFile(this)"></label>
          <button class="b" onclick="NoteVocali.scrivi()">✍️ Scrivi o detta</button>
        </div>
        ${mic ? '' : `<p class="cl-origine nv-nota">${window.isSecureContext ? 'Questo browser non registra: usa Chrome.' :
          'Da qui il browser non può usare il microfono (serve l’indirizzo https di Tailscale): «Registra con il telefono» apre il registratore del telefono e poi carica l’audio. Vanno bene anche i vocali WhatsApp.'}</p>`}
        ${this.gemini ? '' : '<p class="cl-origine nv-nota">⚠ Manca la chiave Gemini (Impostazioni): l’audio si conserva ma non si trascrive.</p>'}
      </div>
      <div class="nv-filtri">
        <input type="search" placeholder="Cerca nelle note, nei clienti, nelle trascrizioni…" value="${U.esc(this.filtro.q)}" oninput="NoteVocali.filtro.q=this.value;NoteVocali.disegnaElenco()">
        <select onchange="NoteVocali.filtro.tipo=this.value;NoteVocali.disegnaElenco()"><option value="">Tutti i tipi</option>${Object.entries(this.TIPI)
          .map(([k, v]) => `<option value="${k}" ${this.filtro.tipo === k ? 'selected' : ''}>${v}</option>`).join('')}</select>
        <select onchange="NoteVocali.filtro.stato=this.value;NoteVocali.disegnaElenco()"><option value="">Tutte</option>
          <option value="impegni" ${this.filtro.stato === 'impegni' ? 'selected' : ''}>Con impegni da portare</option>
          <option value="dacodificare" ${this.filtro.stato === 'dacodificare' ? 'selected' : ''}>Da codificare o in parte</option>
          <option value="errore" ${this.filtro.stato === 'errore' ? 'selected' : ''}>Con errori</option></select>
        <button class="b" onclick="NoteVocali.codificaTutte()" title="Manda all'LLM di Impostazioni tutte le note trascritte non ancora codificate">✨ Codifica tutte le note (${this.note.filter(n => (n.testo || '').trim() && !n.codifica).length})</button>
        <button class="b" onclick="NoteVocali.apriVins()">📌 Punti aperti VinS</button>
      </div>
      <div id="nv-elenco">${this.elenco()}</div>`;
  },

  nomeCliente(id){ const c = STATO.clienti.find(x => x.id === id); return c ? c.nome : ''; },
  durata(s){ s = Math.round(s || 0); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); },

  impegniDiOggi(){
    if(typeof Agenda === 'undefined' || !Agenda.dati) return [];
    try { return Agenda.del(new Date()).filter(o => o.v.q && o.v.q <= 2); } catch(e){ return []; }
  },

  scegliCliente(nome){
    const c = STATO.clienti.find(x => x.nome === nome.trim());
    this.ctx.clienteId = c ? c.id : '';
    this.ctx.luogoId = c && c.ruolo === 'condominio' ? (c.luogoId || '') : (this.ctx.luogoId || '');
    if(nome.trim() && !c) avviso('Cliente non trovato: la nota resta senza cliente (puoi collegarlo dopo)', 'err');
  },

  scegliImpegno(chiave){
    const o = this.impegniDiOggi().find(x => x.chiave === chiave);
    this.ctx.agendaId = o ? chiave : ''; this.ctx.agendaTitolo = o ? o.v.t : '';
    if(!o) return;
    const cid = o.v.clienteId || (o.v.origine && o.v.origine.clienteId);
    if(cid && !this.ctx.clienteId){
      this.ctx.clienteId = cid;
      const el = document.getElementById('nv-cliente'); if(el) el.value = this.nomeCliente(cid);
    }
    const t = (o.v.t || '').toLowerCase(), tipo = /sopralluog|ispezion/.test(t) ? 'sopralluogo' : /telefon|richiam|chiamar/.test(t) ? 'telefonata'
      : /incontr|riunion|appuntament|assemblea/.test(t) ? 'incontro' : '';
    if(tipo){ this.ctx.tipo = tipo; const s = document.getElementById('nv-tipo'); if(s) s.value = tipo; }
  },

  /* chiamata dalle schede cliente e fabbricato */
  nuova(ctx){
    this.ctx = Object.assign({}, ctx || {});
    chiudiModale();
    vaiA('vocali');
  },

  meta(){
    const ora = new Date();
    return {id:'nv-' + U.id(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5),
      tipo:(document.getElementById('nv-tipo') || {}).value || this.ctx.tipo || 'sopralluogo',
      clienteId:this.ctx.clienteId || '', luogoId:this.ctx.luogoId || '', sopralluogoId:this.ctx.sopralluogoId || '',
      agendaId:this.ctx.agendaId || '', agendaTitolo:this.ctx.agendaTitolo || ''};
  },

  /* ------------------------------------------------ elenco */
  filtrate(){
    const q = this.filtro.q.trim().toLowerCase();
    return this.note.filter(n => {
      if(this.filtro.tipo && n.tipo !== this.filtro.tipo) return false;
      if(this.filtro.stato === 'errore' && n.stato !== 'errore') return false;
      if(this.filtro.stato === 'impegni' && !this.daPortare(n).length) return false;
      if(this.filtro.stato === 'dacodificare' && this.statoCodifica(n).k === 'ok') return false;
      if(!q) return true;
      const a = n.analisi || {};
      return [n.titolo, n.testo, n.agendaTitolo, this.nomeCliente(n.clienteId), a.sintesi, (a.da_ricordare || []).join(' '),
        (a.dati_tecnici || []).join(' ')].join(' ').toLowerCase().includes(q);
    }).sort((x, y) => (y.data + y.ora).localeCompare(x.data + x.ora));
  },

  daPortare(n){
    const fatti = new Set([...(n.inAgenda || []).map(x => x.k), ...(n.fatti || [])]);
    return ((n.analisi || {}).impegni || []).map((x, k) => Object.assign({k}, x)).filter(x => !fatti.has(x.k));
  },

  elenco(){
    const v = this.filtrate();
    if(!v.length) return `<div class="vuoto-msg">${this.note.length ? 'Nessuna nota con questi filtri.' : 'Ancora nessuna nota vocale: la prima la registri qui sopra.'}</div>`;
    let giorno = '', out = '';
    v.forEach(n => {
      if(n.data !== giorno){ giorno = n.data; out += `<h3 class="nv-giorno">${U.data(n.data)}</h3>`; }
      const a = n.analisi || {}, dp = this.daPortare(n).length, cl = this.nomeCliente(n.clienteId);
      out += `<div class="nv-carta" onclick="NoteVocali.apri('${n.id}')">
        <div class="nv-carta-testa"><span>${this.TIPI[n.tipo] || '📝'}</span><b>${U.esc(n.titolo || (cl ? cl : 'Nota delle ' + n.ora))}</b>
          <small>${U.esc(n.ora || '')}${n.durata ? ' · ' + this.durata(n.durata) : ''}${cl && n.titolo ? ' · ' + U.esc(cl) : ''}</small>
          <span class="nv-stato s-${n.stato}">${this.STATI[n.stato] || n.stato}</span>${this.timbro(n)}${n.chiusura ? '<span class="nv-stato s-trascritta" title="Chiusura attuata">✅ chiusa</span>' : (typeof ChiusuraNota !== 'undefined' && ChiusuraNota.daChiudere(n)) ? '<span class="nv-stato s-impegni" title="Call to action da fare">🎯 da chiudere</span>' : ''}</div>
        ${a.sintesi ? `<p>${U.esc(a.sintesi.slice(0, 260))}${a.sintesi.length > 260 ? '…' : ''}</p>` : n.testo ? `<p>${U.esc(n.testo.slice(0, 200))}…</p>` : ''}
      </div>`;
    });
    return out;
  },

  disegnaElenco(){ const el = document.getElementById('nv-elenco'); if(el) el.innerHTML = this.elenco(); },

  /* finché qualcosa si sta trascrivendo, l'elenco (e la nota aperta) si aggiornano da soli */
  sorveglia(){
    clearTimeout(this.attesa);
    if(!this.note.some(n => ['trascrivo', 'analizzo', 'codifico'].includes(n.stato))) return;
    this.attesa = setTimeout(async () => {
      if(vistaCorrente !== 'vocali' && !this.aperta) return;
      const prima = JSON.stringify(this.note.map(n => [n.id, n.stato]));
      await this.carica();
      if(JSON.stringify(this.note.map(n => [n.id, n.stato])) !== prima){
        this.disegnaElenco();
        if(this.aperta && document.querySelector('#modale .nv-scheda')) this.apri(this.aperta);
      }
      this.sorveglia();
    }, 4000);
  },

  /* ------------------------------------------------ registrazione */
  async registra(){
    let flusso;
    try { flusso = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true, noiseSuppression:true, autoGainControl:true}}); }
    catch(e){ return avviso('Microfono non disponibile: ' + (e.name === 'NotAllowedError' ? 'permesso negato' : e.message), 'err'); }
    const mime = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus'].find(m => MediaRecorder.isTypeSupported(m)) || '';
    const rec = new MediaRecorder(flusso, mime ? {mimeType:mime, audioBitsPerSecond:32000} : {});
    const meta = this.meta();
    Object.assign(this, {rec, flusso, parti:[], marcatori:[], accumulato:0, inizio:Date.now(), pausa:false, idCorrente:meta.id, metaCorrente:meta});
    rec.ondataavailable = e => {
      if(!e.data || !e.data.size) return;
      this.parti.push(e.data);
      this.metti({id:meta.id, meta:Object.assign({}, meta, {durata:this.secondi(), marcatori:this.marcatori}),
        mime:rec.mimeType || mime, parti:this.parti.slice(), finita:false});
    };
    rec.onstop = () => this.finito();
    rec.start(10000);
    try { this.lucchetto = await navigator.wakeLock.request('screen'); } catch(e){ this.lucchetto = null; }
    this.schermoRegistrazione();
    this.livello();
    this.timer = setInterval(() => this.orologio(), 500);
  },

  secondi(){ return Math.round((this.accumulato + (this.pausa ? 0 : Date.now() - this.inizio)) / 1000); },

  schermoRegistrazione(){
    const m = this.metaCorrente, cl = this.nomeCliente(m.clienteId);
    modale(`<div class="nv-reg">
      <div class="nv-reg-testa">${this.TIPI[m.tipo]}${cl ? ' · ' + U.esc(cl) : ''}${m.agendaTitolo ? '<br><small>' + U.esc(m.agendaTitolo) + '</small>' : ''}</div>
      <div class="nv-punto ${this.pausa ? 'pausa' : ''}" id="nv-punto"></div>
      <div class="nv-tempo" id="nv-tempo">${this.durata(this.secondi())}</div>
      <div class="nv-livello"><i id="nv-livello"></i></div>
      <p class="cl-origine" id="nv-avviso">Parla pure normalmente: il telefono resta acceso finché registri.</p>
      <div class="nv-marcatori" id="nv-marcatori">${this.marcatori.map(x => `<span>📍 ${this.durata(x.s)} ${U.esc(x.t)}</span>`).join('')}</div>
      <div class="nv-reg-bottoni">
        <button class="b" onclick="NoteVocali.segna()">📍 Segna momento</button>
        <button class="b" id="nv-pausa" onclick="NoteVocali.pausaRiprendi()">${this.pausa ? '▶ Riprendi' : '⏸ Pausa'}</button>
        <button class="b primario nv-fine" onclick="NoteVocali.fine()">⏹ Fine e salva</button>
      </div>
      <button class="b piccolo fantasma" onclick="NoteVocali.annulla()">Annulla la registrazione</button>
    </div>`);
    // il × della finestra non deve buttare via la registrazione
    window._alChiudereModale = () => { if(this.rec && this.rec.state !== 'inactive') setTimeout(() => this.schermoRegistrazione(), 0); };
  },

  orologio(){
    const s = this.secondi(), t = document.getElementById('nv-tempo');
    if(t) t.textContent = this.durata(s);
    const av = document.getElementById('nv-avviso');
    if(av && s > 45 * 60) av.innerHTML = '<b style="color:#b45309">Oltre 45 minuti: chiudi questa nota e aprine un’altra, la trascrizione automatica arriva fino a circa 50 minuti.</b>';
  },

  livello(){
    try {
      const C = window.AudioContext || window.webkitAudioContext;
      this.audioCtx = new C();
      const an = this.audioCtx.createAnalyser(); an.fftSize = 512;
      this.audioCtx.createMediaStreamSource(this.flusso).connect(an);
      const buf = new Uint8Array(an.fftSize);
      const giro = () => {
        if(!this.rec || this.rec.state === 'inactive') return;
        an.getByteTimeDomainData(buf);
        let m = 0; for(const x of buf) m = Math.max(m, Math.abs(x - 128));
        const el = document.getElementById('nv-livello'); if(el) el.style.width = Math.min(100, m * 1.6) + '%';
        requestAnimationFrame(giro);
      };
      giro();
    } catch(e){ /* senza misuratore si registra lo stesso */ }
  },

  segna(){
    const t = prompt('Cosa succede in questo momento? (es. foto facciata nord, crepa sul frontalino)', '') ;
    if(t === null) return;
    this.marcatori.push({s:this.secondi(), t:t.trim().slice(0, 120)});
    const el = document.getElementById('nv-marcatori');
    if(el) el.innerHTML = this.marcatori.map(x => `<span>📍 ${this.durata(x.s)} ${U.esc(x.t)}</span>`).join('');
  },

  pausaRiprendi(){
    if(!this.rec) return;
    if(this.pausa){ this.rec.resume(); this.inizio = Date.now(); this.pausa = false; }
    else { this.rec.pause(); this.accumulato += Date.now() - this.inizio; this.pausa = true; }
    const b = document.getElementById('nv-pausa'); if(b) b.textContent = this.pausa ? '▶ Riprendi' : '⏸ Pausa';
    const p = document.getElementById('nv-punto'); if(p) p.classList.toggle('pausa', this.pausa);
  },

  fine(){ if(this.rec && this.rec.state !== 'inactive'){ this.durataFinale = this.secondi(); this.rec.stop(); } },

  annulla(){
    if(!confirm('Buttare via questa registrazione?')) return;
    this.scartando = true;
    this.fine();
  },

  spegni(){
    clearInterval(this.timer);
    if(this.flusso) this.flusso.getTracks().forEach(t => t.stop());
    if(this.audioCtx) try { this.audioCtx.close(); } catch(e){}
    if(this.lucchetto) try { this.lucchetto.release(); } catch(e){}
    this.flusso = this.audioCtx = this.lucchetto = null;
  },

  async finito(){
    const id = this.idCorrente, rec = this.rec;
    this.spegni(); this.rec = null;
    window._alChiudereModale = null;
    if(this.scartando){ this.scartando = false; await this.togli(id); chiudiModale(); return avviso('Registrazione buttata', 'ok'); }
    const meta = Object.assign({}, this.metaCorrente, {durata:this.durataFinale || this.secondi(), marcatori:this.marcatori});
    const blob = new Blob(this.parti, {type:rec.mimeType || 'audio/webm'});
    await this.metti({id, meta, mime:blob.type, parti:[blob], finita:true});
    modale('<div class="nv-reg"><div class="nv-tempo">⬆</div><p>Invio la registrazione…</p></div>');
    await this.invia(id, meta, blob, 'registrazione.' + (blob.type.includes('mp4') ? 'm4a' : blob.type.includes('ogg') ? 'ogg' : 'webm'));
  },

  async invia(id, meta, blob, nome){
    let r;
    try {
      const audio = await new Promise((ok, ko) => { const f = new FileReader(); f.onload = () => ok(f.result); f.onerror = ko; f.readAsDataURL(blob); });
      r = await API.post('/nota-vocale', Object.assign({}, meta, {id, audio, mime:blob.type, nomeFile:nome}));
    } catch(e){ r = {errore:'rete'}; }
    if(!r || r.errore){
      chiudiModale();
      avviso(r && r.errore !== 'rete' ? r.errore : 'Server non raggiungibile: la registrazione resta nel telefono, la invii dopo', 'err');
      if(vistaCorrente === 'vocali') vaiA('vocali');
      return false;
    }
    await this.togli(id);
    this.ctx = {};
    await this.carica();
    if(vistaCorrente === 'vocali') contenuto.innerHTML = await this.render();
    this.apri(id);
    return true;
  },

  async inviaDaCoda(id){
    const r = (await this.inCoda()).find(x => x.id === id);
    if(!r) return;
    const blob = new Blob(r.parti, {type:r.mime || 'audio/webm'});
    modale('<div class="nv-reg"><div class="nv-tempo">⬆</div><p>Invio la registrazione…</p></div>');
    await this.invia(id, r.meta, blob, 'registrazione.' + (blob.type.includes('mp4') ? 'm4a' : 'webm'));
  },

  async scartaCoda(id){
    if(!confirm('Scartare questa registrazione? Non si potrà recuperare.')) return;
    await this.togli(id); vaiA('vocali');
  },

  /* audio dal registratore del telefono o da un file (anche i vocali WhatsApp) */
  async daFile(inp){
    const f = inp.files && inp.files[0]; inp.value = '';
    if(!f) return;
    if(f.size > 60 * 1024 * 1024) return avviso('File troppo grande (oltre 60 MB)', 'err');
    const meta = this.meta();
    // la data del file e' quella della registrazione, se il telefono la conserva
    if(f.lastModified && Date.now() - f.lastModified < 7 * 864e5){
      const d = new Date(f.lastModified);
      meta.data = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
      meta.ora = d.toTimeString().slice(0, 5);
    }
    meta.durata = await new Promise(ok => { const a = new Audio(); a.preload = 'metadata';
      a.onloadedmetadata = () => ok(isFinite(a.duration) ? a.duration : 0); a.onerror = () => ok(0); a.src = URL.createObjectURL(f); });
    const tipo = f.type || ({opus:'audio/ogg', m4a:'audio/mp4', amr:'audio/amr', '3gp':'audio/3gpp'}[f.name.split('.').pop().toLowerCase()] || '');
    const blob = f.slice(0, f.size, tipo);
    await this.metti({id:meta.id, meta, mime:tipo, parti:[blob], finita:true});
    modale('<div class="nv-reg"><div class="nv-tempo">⬆</div><p>Carico «' + U.esc(f.name) + '»…</p></div>');
    await this.invia(meta.id, meta, blob, f.name);
  },

  async scrivi(){
    const meta = this.meta();
    const r = await API.post('/nota-vocale', meta).catch(() => null);
    if(!r || r.errore) return avviso('Server non raggiungibile', 'err');
    this.ctx = {};
    await this.carica(); contenuto.innerHTML = await this.render();
    this.apri(meta.id);
    setTimeout(() => { const t = document.getElementById('nv-testo'); if(t) t.focus(); }, 50);
  },

  /* ------------------------------------------------ scheda della nota */
  apri(id){
    const n = this.note.find(x => x.id === id);
    if(!n) return;
    this.aperta = id;
    const a = n.analisi || {}, lavora = ['trascrivo', 'analizzo'].includes(n.stato);
    const inAg = new Map((n.inAgenda || []).map(x => [x.k, x])), fatti = new Set(n.fatti || []);
    const lista = (tit, v) => v && v.length ? `<h4>${tit}</h4><ul>${v.map(x => '<li>' + U.esc(x) + '</li>').join('')}</ul>` : '';
    modale(`<div class="nv-scheda">
      <div class="nv-scheda-testa">
        <input id="nv-titolo" value="${U.esc(n.titolo || '')}" placeholder="Titolo (lo propone l’analisi)" onchange="NoteVocali.salvaCampo('${id}','titolo',this.value)">
        <small class="cl-origine">${U.data(n.data)} alle ${U.esc(n.ora || '')}${n.durata ? ' · ' + this.durata(n.durata) : ''}${n.agendaTitolo ? ' · 📅 ' + U.esc(n.agendaTitolo) : ''}
          · <span class="nv-stato s-${n.stato}">${this.STATI[n.stato] || n.stato}</span></small>
      </div>
      <div class="griglia g2 nv-coll">
        <div class="campo"><label>Tipo</label><select onchange="NoteVocali.salvaCampo('${id}','tipo',this.value)">${Object.entries(this.TIPI)
          .map(([k, v]) => `<option value="${k}" ${n.tipo === k ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
        <div class="campo"><label>Cliente</label><input list="nv-clienti-s" value="${U.esc(this.nomeCliente(n.clienteId))}" placeholder="Collega un cliente…"
          onchange="NoteVocali.collegaCliente('${id}',this.value)"><datalist id="nv-clienti-s">${STATO.clienti.map(c => `<option value="${U.esc(c.nome)}">`).join('')}</datalist></div>
      </div>
      ${n.audio ? `<audio id="nv-audio" controls preload="metadata" src="/api/note-vocali/audio?id=${encodeURIComponent(id)}"></audio>` : ''}
      ${(n.marcatori || []).length ? `<div class="nv-marcatori">${n.marcatori.map(x => `<button class="b piccolo" onclick="NoteVocali.salta(${Number(x.s) || 0})">📍 ${this.durata(x.s)} ${U.esc(x.t || '')}</button>`).join('')}</div>` : ''}
      ${lavora ? `<div class="box nv-lavoro"><span class="nv-giro"></span> ${n.stato === 'trascrivo' ? 'Trascrivo l’audio… (circa mezzo minuto ogni 10 minuti di registrazione)' : 'Preparo sintesi e impegni…'}
        <br><small>Puoi chiudere questa finestra: la nota si completa da sola.</small></div>` : ''}
      ${n.stato === 'codifico' ? '<div class="box nv-lavoro"><span class="nv-giro"></span> Codifico la nota in azioni con l’LLM di Impostazioni…</div>' : ''}
      ${this.schedaCodifica(n)}
      ${n.stato === 'errore' ? `<div class="box giallo"><div class="tit">Qualcosa non è andato</div><p>${U.esc(n.errore || '')}</p>
        ${n.audio ? `<button class="b piccolo" onclick="NoteVocali.lavora('${id}','trascrivi')">Riprova la trascrizione</button>` : ''}
        ${n.testo ? `<button class="b piccolo" onclick="NoteVocali.lavora('${id}','analizza')">Riprova l’analisi</button>` : ''}</div>` : ''}
      ${n.stato === 'da_trascrivere' ? `<button class="b primario" onclick="NoteVocali.lavora('${id}','trascrivi')">Trascrivi</button>` : ''}
      ${typeof ChiusuraNota !== 'undefined' && !lavora ? ChiusuraNota.riquadro(n) : ''}
      ${a.sintesi ? `<h4>Sintesi</h4><p class="nv-sintesi">${U.esc(a.sintesi)}</p>` : ''}
      ${(a.impegni || []).length && !n.codifica ? `<h4>Impegni emersi</h4><p class="cl-origine">Correggi testo, data e ora se serve, poi portali in agenda. Nulla parte da solo.</p>
        ${a.impegni.map((x, k) => { const ag = inAg.get(k), ok = fatti.has(k);
          return `<div class="nv-impegno ${ag || ok ? 'fatto' : ''}">
            <input id="nvi-t-${k}" value="${U.esc(x.cosa)}" ${ag ? 'disabled' : ''}>
            <input id="nvi-d-${k}" type="date" value="${U.esc(x.data)}" ${ag ? 'disabled' : ''}>
            <input id="nvi-o-${k}" type="time" value="${U.esc(x.ora)}" ${ag ? 'disabled' : ''}>
            <small>${U.esc([x.tipo, x.chi].filter(Boolean).join(' · '))}</small>
            ${ag ? `<span class="nv-stato s-trascritta">in agenda ${U.data(ag.data)}</span>` : ok ? '<span class="nv-stato s-trascritta">fatto</span>'
              : `<button class="b piccolo primario" onclick="NoteVocali.inAgenda('${id}',${k})">📅 In agenda</button>
                 <button class="b piccolo" title="Non serve metterlo in agenda" onclick="NoteVocali.segnaFatto('${id}',${k})">✓</button>`}
          </div>`; }).join('')}` : ''}
      ${lista('Da ricordare', a.da_ricordare)}
      ${lista('Dati tecnici', a.dati_tecnici)}
      ${(a.persone || []).length ? `<h4>Persone</h4><ul>${a.persone.map(p => `<li>${U.esc([p.nome, p.ruolo, p.telefono].filter(Boolean).join(' · '))}</li>`).join('')}</ul>` : ''}
      ${lista('Punti emersi', a.punti)}
      <h4>${n.fonte === 'gemini' ? 'Trascrizione' : 'Testo'} <small class="cl-origine">${n.fonte === 'gemini' ? '(correggila pure: si salva da sola)' : '(scrivi o usa il microfono della tastiera)'}</small></h4>
      <textarea id="nv-testo" rows="${n.testo ? 10 : 6}" oninput="NoteVocali.testoCambiato('${id}')" placeholder="Cosa è successo, cosa vi siete detti, cosa devi ricordare…">${U.esc(n.testo || '')}</textarea>
      <small class="cl-origine" id="nv-salvo"></small>
      <div class="azioni">
        ${n.testo && !lavora ? `<button class="b" onclick="NoteVocali.lavora('${id}','analizza')">${n.analisi ? '↻ Rifai l’analisi del testo' : '✨ Ricava sintesi e impegni'}</button>` : ''}
        ${n.clienteId ? `<button class="b giallo" onclick="NoteVocali.alDiario('${id}')">${n.diarioNotaId ? '📓 Di nuovo nel diario' : '📓 Porta nel diario del cliente'}</button>` : ''}
        <button class="b" onclick="NoteVocali.copia('${id}')">📋 Copia</button>
        ${n.audio ? `<a class="b" href="/api/note-vocali/audio?id=${encodeURIComponent(id)}" download>⬇ Audio</a>` : ''}
        <button class="b pericolo" onclick="NoteVocali.elimina('${id}')">Elimina</button>
      </div>
    </div>`);
    window._alChiudereModale = () => { this.salvaTesto(); this.aperta = null; };
    this.sorveglia();
  },

  salta(s){ const a = document.getElementById('nv-audio'); if(a){ a.currentTime = s; a.play(); } },

  nota(id){ return this.note.find(x => x.id === id); },

  async salvaCampo(id, k, v){
    const n = this.nota(id); if(!n) return;
    n[k] = v;
    const r = await API.post('/nota-vocale', {id, [k]:v}).catch(() => null);
    if(!r || r.errore) return avviso('Non salvato', 'err');
    Object.assign(n, r.nota);
    this.disegnaElenco();
  },

  collegaCliente(id, nome){
    const c = STATO.clienti.find(x => x.nome === nome.trim());
    if(nome.trim() && !c) return avviso('Cliente non trovato', 'err');
    const n = this.nota(id);
    const luogo = c && c.ruolo === 'condominio' ? (c.luogoId || '') : (n.luogoId || '');
    API.post('/nota-vocale', {id, clienteId:c ? c.id : '', luogoId:luogo}).then(r => { if(r && r.nota){ Object.assign(n, r.nota); this.apri(id); this.disegnaElenco(); } });
  },

  testoCambiato(id){
    this.testoDa = id;
    const s = document.getElementById('nv-salvo'); if(s) s.textContent = 'salvo…';
    clearTimeout(this.tTesto); this.tTesto = setTimeout(() => this.salvaTesto(), 900);
  },

  async salvaTesto(){
    clearTimeout(this.tTesto);
    const id = this.testoDa, el = document.getElementById('nv-testo');
    if(!id || !el) return;
    this.testoDa = null;
    const n = this.nota(id); if(!n || n.testo === el.value) return;
    n.testo = el.value;
    const r = await API.post('/nota-vocale', {id, testo:el.value}).catch(() => null);
    const s = document.getElementById('nv-salvo');
    if(!r || r.errore){ if(s) s.textContent = 'non salvato: riprovo'; this.testoDa = id; return; }
    Object.assign(n, r.nota);
    if(s) s.textContent = 'salvato ✓';
  },

  async lavora(id, cosa){
    await this.salvaTesto();
    const r = await API.post('/nota-vocale/lavora', {id, cosa}).catch(() => null);
    if(!r || r.errore) return avviso(r ? r.errore : 'Server non raggiungibile', 'err');
    await this.carica(); this.disegnaElenco(); this.apri(id);
  },

  async inAgenda(id, k){
    const n = this.nota(id), x = n.analisi.impegni[k];
    const t = document.getElementById('nvi-t-' + k).value.trim(), data = document.getElementById('nvi-d-' + k).value,
          ora = document.getElementById('nvi-o-' + k).value;
    if(!t) return avviso('Scrivi cosa fare', 'err');
    if(!data) return avviso('Dai una data all’impegno: serve per ricordartelo', 'err');
    if(typeof Agenda === 'undefined') return avviso('Agenda non disponibile', 'err');
    await Agenda.carica();
    if(!Agenda.serverOk) return avviso('Agenda non raggiungibile: riprova tra poco', 'err');
    const cl = this.nomeCliente(n.clienteId), vid = 'nv-' + id.replace(/^nv-/, '') + '-' + k;
    const conCliente = ['appuntamento', 'sopralluogo'].includes(x.tipo) && n.clienteId;
    const voce = {id:vid, t:t + (cl && !t.includes(cl) ? ' — ' + cl : ''), area:x.tipo === 'sopralluogo' ? 'Cantiere' : 'Commerciale',
      q:x.tipo === 'appuntamento' || x.tipo === 'sopralluogo' ? 1 : 2, tipo:'una', data, ora:ora || '09:00',
      durata:this.DURATE[x.tipo] || 15, avviso:30,
      nota:'Dalla nota vocale del ' + U.data(n.data) + (n.titolo ? ' · ' + n.titolo : ''), origine:{notaVocaleId:id}};
    if(conCliente) voce.clienteId = n.clienteId;
    const i = Agenda.dati.voci.findIndex(v => v.id === vid);
    if(i >= 0) Agenda.dati.voci[i] = Object.assign({}, Agenda.dati.voci[i], voce); else Agenda.dati.voci.push(voce);
    await Agenda.salva();
    const inAg = (n.inAgenda || []).filter(y => y.k !== k).concat([{k, voceId:vid, data, ora}]);
    await this.salvaCampo(id, 'inAgenda', inAg);
    avviso('In agenda il ' + U.data(data) + (ora ? ' alle ' + ora : ''), 'ok');
    this.apri(id);
  },

  async segnaFatto(id, k){
    const n = this.nota(id);
    await this.salvaCampo(id, 'fatti', [...new Set([...(n.fatti || []), k])]);
    this.apri(id);
  },

  testoCompleto(n){
    const a = n.analisi || {}, sez = (t, v) => v && v.length ? '\n' + t.toUpperCase() + '\n' + v.map(x => '- ' + x).join('\n') + '\n' : '';
    return (n.titolo || 'Nota vocale') + ' — ' + U.data(n.data) + ' ' + (n.ora || '') + (this.nomeCliente(n.clienteId) ? ' — ' + this.nomeCliente(n.clienteId) : '') + '\n'
      + (a.sintesi ? '\n' + a.sintesi + '\n' : '')
      + sez('Impegni', (a.impegni || []).map(x => x.cosa + (x.data ? ' (' + U.data(x.data) + (x.ora ? ' ' + x.ora : '') + ')' : '')))
      + sez('Da ricordare', a.da_ricordare) + sez('Dati tecnici', a.dati_tecnici)
      + sez('Persone', (a.persone || []).map(p => [p.nome, p.ruolo, p.telefono].filter(Boolean).join(' · ')))
      + (n.testo ? '\nTRASCRIZIONE\n' + n.testo + '\n' : '');
  },

  async copia(id){
    try { await navigator.clipboard.writeText(this.testoCompleto(this.nota(id))); avviso('Testo copiato', 'ok'); }
    catch(e){ avviso('Copia non riuscita', 'err'); }
  },

  /* apre la «Nuova nota» del diario già compilata: tipo, orario, recap e azioni;
     salvi tu, con i sottoprodotti e i richiami in agenda del diario */
  async alDiario(id){
    await this.salvaTesto();
    const n = this.nota(id), c = STATO.clienti.find(x => x.id === n.clienteId);
    if(!c || typeof Clienti === 'undefined') return avviso('Cliente non trovato', 'err');
    const a = n.analisi || {}, sez = (t, v) => v && v.length ? '\n\n' + t + ':\n' + v.map(x => '- ' + x).join('\n') : '';
    const testo = ((a.sintesi || n.testo || '').trim() + sez('Da ricordare', a.da_ricordare) + sez('Dati tecnici', a.dati_tecnici)
      + '\n\n(Nota vocale del ' + U.data(n.data) + ' alle ' + n.ora + ': audio e trascrizione in Note vocali)').trim();
    const giaInAgenda = new Set([...(n.inAgenda || []).map(x => x.k), ...(n.fatti || [])]);
    const azioni = (a.impegni || []).map((x, k) => ({k, x})).filter(o => !giaInAgenda.has(o.k) && o.x.chi !== 'cliente');
    const prima = (c.seguiti || []).length;
    Clienti.nuovaNota(c.id);
    const metti = (k, v) => { const el = document.getElementById('n-' + k); if(el) el.value = v; };
    metti('data', n.data); metti('ora', n.ora);
    if(n.durata) metti('durata', Math.max(5, Math.round(n.durata / 300) * 5));
    metti('tipo', {sopralluogo:'sopralluogo', incontro:'incontro', appuntamento:'incontro', telefonata:'telefonata'}[n.tipo] || 'nota');
    try { Clienti.suggerisciSp(c.id); Clienti.mostraEsito(c.id); } catch(e){}
    metti('testo', testo);
    if(azioni.length) document.getElementById('nt-righe').innerHTML = azioni.map(o => Clienti.rigaAzione({testo:o.x.cosa, data:o.x.data, ora:o.x.ora})).join('');
    // al salvataggio si ricorda quale nota del diario è nata da questa nota vocale
    const bt = document.querySelector('#modale .azioni .b.primario');
    if(bt) bt.onclick = async () => {
      await Clienti.salvaNota(c.id, '');
      const dopo = c.seguiti || [];
      if(dopo.length > prima){
        const nuova = dopo.slice().sort((x, y) => (y.creato || '').localeCompare(x.creato || ''))[0];
        await this.salvaCampo(id, 'diarioNotaId', nuova.id);
        await this.salvaCampo(id, 'fatti', [...new Set([...(n.fatti || []), ...azioni.map(o => o.k)])]);
      }
    };
  },

  /* ------------------------------------------------ codifica in azioni (v1.109.0) */
  statoCodifica(n){
    const c = n.codifica;
    if(!(n.testo || '').trim()) return {k:'vuota'};
    if(!c) return {k:'no', t:'da codificare'};
    const az = c.azioni || [], fatte = az.filter(a => a.esito !== 'proposta').length;
    if(!az.length) return {k:'ok', t:'codificata · nessuna azione'};
    if(fatte === az.length) return {k:'ok', t:'codificata ✓'};
    return {k:'parte', t:fatte ? 'codificata in parte ' + fatte + '/' + az.length : 'codificata · ' + az.length + ' da applicare'};
  },

  timbro(n){
    const s = this.statoCodifica(n);
    if(s.k === 'vuota') return '';
    const az = ((n.codifica || {}).azioni || []).filter(a => a.esito === 'applicata'), conta = {};
    az.forEach(a => conta[a.tipo] = (conta[a.tipo] || 0) + 1);
    const ic = {appuntamento:'📅', appinc:'📅🤝', incontro:'🤝', azione:'📞', cliente:'👤', prospetto:'✚', vins:'🛠', conferma:'✔'};
    return `<span class="nv-stato s-cod-${s.k}">${s.t}</span>` +
      (az.length ? `<small class="nv-conta">${Object.entries(conta).map(([t, n]) => ic[t] + ' ' + n).join(' · ')}</small>` : '');
  },

  schedaCodifica(n){
    const c = n.codifica;
    if(!(n.testo || '').trim()) return '';
    if(!c) return `<div class="nv-cod"><h4>Codifica in azioni</h4>
      ${n.erroreCodifica ? `<p class="cl-origine" style="color:#991b1b">Ultimo tentativo: ${U.esc(n.erroreCodifica)}</p>` : ''}
      ${n.stato !== 'codifico' ? `<button class="b primario" onclick="NoteVocali.lavora('${n.id}','codifica')">✨ Codifica in azioni</button>` : ''}</div>`;
    const az = c.azioni || [], clienti = STATO.clienti;
    return `<div class="nv-cod"><h4>Codifica in azioni <small class="cl-origine">${U.esc(c.modello || '')} · ${U.esc((c.il || '').replace('T', ' ').slice(0, 16))}</small></h4>
      <p class="cl-origine">Ecco come la nota diventa azioni. Correggi quello che serve, poi <b>Applica</b>: nulla parte da solo. La nota resta com’è.</p>
      ${az.length ? az.map((a, i) => {
        const fatto = a.esito !== 'proposta', cl = clienti.find(x => x.id === a.clienteId);
        const conData = ['appuntamento', 'azione'].includes(a.tipo);
        return `<div class="nv-az ${fatto ? 'fatto e-' + a.esito : ''}" data-i="${i}">
          <div class="nv-az-testa"><select class="az-tipo" ${fatto ? 'disabled' : ''}>${Object.entries(this.AZ).map(([k, v]) => `<option value="${k}" ${k === a.tipo ? 'selected' : ''}>${v}</option>`).join('')}</select>
            <input class="az-titolo" value="${U.esc(a.titolo)}" ${fatto ? 'disabled' : ''}>
            ${fatto ? `<span class="nv-stato ${a.esito === 'applicata' ? 's-trascritta' : ''}">${a.esito === 'applicata' ? 'applicata' + (a.rif ? ' · ' + U.esc(a.rif) : '') : 'scartata'}</span>
               ${a.esito === 'scartata' ? `<button class="b piccolo" onclick="NoteVocali.riprendi('${n.id}',${i})">riprendi</button>` : ''}`
              : `<button class="b piccolo primario" onclick="NoteVocali.applica('${n.id}',[${i}])">✓ Applica</button>
                 <button class="b piccolo" title="Scarta" onclick="NoteVocali.scarta('${n.id}',${i})">✗</button>`}</div>
          <div class="nv-az-campi">
            ${conData || ['conferma', 'incontro', 'appinc'].includes(a.tipo) ? `<input class="az-data" type="date" value="${U.esc(a.data)}" ${fatto ? 'disabled' : ''}><input class="az-ora" type="time" value="${U.esc(a.ora)}" ${fatto ? 'disabled' : ''}>` : ''}
            ${conData ? `<select class="az-q" ${fatto ? 'disabled' : ''}>${[1,2,3,4].map(q => `<option value="${q}" ${q === a.q ? 'selected' : ''}>Q${q}</option>`).join('')}</select>` : ''}
            ${a.tipo === 'vins' ? `<select class="az-cat" ${fatto ? 'disabled' : ''}><option value="errore" ${a.categoria === 'errore' ? 'selected' : ''}>Errore</option><option value="miglioramento" ${a.categoria !== 'errore' ? 'selected' : ''}>Miglioramento</option></select>` : ''}
            ${['appuntamento', 'appinc', 'incontro', 'azione', 'cliente'].includes(a.tipo) ? `<input class="az-cliente" list="nv-clienti-s" value="${U.esc(cl ? cl.nome : '')}" placeholder="${U.esc(a.cliente ? 'Citato: ' + a.cliente + ' — scegli il cliente' : 'Cliente (facoltativo)')}" ${fatto ? 'disabled' : ''}>
              ${!fatto && a.cliente && !cl ? '<small class="az-avv">⚠ cliente non riconosciuto con certezza: sceglilo</small>' : cl && a.sicurezza ? `<small class="cl-origine">sicuro al ${a.sicurezza}%</small>` : ''}` : ''}
          </div>
          <textarea class="az-dett" rows="2" ${fatto ? 'disabled' : ''}>${U.esc(a.dettaglio || '')}</textarea>
          ${this.conflitto(a)}
        </div>`; }).join('') : '<p class="tenue">Nessuna azione da ricavare da questa nota.</p>'}
      <div class="azioni">
        ${az.some(a => a.esito === 'proposta') ? `<button class="b giallo" onclick="NoteVocali.applica('${n.id}')">✓ Applica tutte le azioni rimaste</button>` : ''}
        <button class="b" onclick="NoteVocali.lavora('${n.id}','codifica')">↻ Rifai la codifica</button>
      </div></div>`;
  },

  // un appuntamento sopra un'attività fissa della settimana (riunione, verifica…) si segnala in giallo
  conflitto(a){
    if(a.tipo !== 'appuntamento' || !a.data || !a.ora || typeof Agenda === 'undefined' || !Agenda.dati) return '';
    const d = Agenda.daYmd(a.data), ini = SettimanaTipo.min(a.ora), fin = ini + (a.durata || 60);
    const su = Agenda.del(d).filter(v => v.ora && v.q === 1 && SettimanaTipo.min(v.ora) < fin && SettimanaTipo.min(v.ora) + (v.durata || 0) > ini);
    return su.length ? `<small class="az-avv">⚠ si sovrappone a: ${su.map(v => U.esc(v.ora + ' ' + v.t)).join(', ')}</small>` : '';
  },

  // legge i campi corretti a mano nella scheda
  leggiRiga(n, i){
    const el = document.querySelector('#modale .nv-az[data-i="' + i + '"]'), a = Object.assign({}, n.codifica.azioni[i]);
    if(!el) return a;
    const v = c => { const x = el.querySelector(c); return x ? x.value : null; };
    a.tipo = v('.az-tipo') || a.tipo; a.titolo = (v('.az-titolo') || a.titolo).trim(); a.dettaglio = v('.az-dett') ?? a.dettaglio;
    if(v('.az-data') !== null) a.data = v('.az-data');
    if(v('.az-ora') !== null) a.ora = v('.az-ora');
    if(v('.az-q') !== null) a.q = Number(v('.az-q'));
    if(v('.az-cat') !== null) a.categoria = v('.az-cat');
    if(v('.az-cliente') !== null){ const c = STATO.clienti.find(x => x.nome === v('.az-cliente').trim()); a.clienteId = c ? c.id : ''; }
    return a;
  },

  async salvaCodifica(n){
    const r = await API.post('/nota-vocale', {id:n.id, codifica:n.codifica}).catch(() => null);
    if(!r || r.errore) return avviso('Codifica non salvata', 'err');
    Object.assign(n, r.nota); this.disegnaElenco();
  },

  async applica(id, quali){
    await this.salvaTesto();
    const n = this.nota(id), az = n.codifica.azioni;
    const idx = quali || az.map((a, i) => i).filter(i => az[i].esito === 'proposta');
    const righe = idx.map(i => [i, this.leggiRiga(n, i)]);
    for(const [i, a] of righe){
      if(['appuntamento', 'azione'].includes(a.tipo) && !a.data) return avviso('«' + a.titolo + '»: manca la data', 'err');
      if(['incontro', 'appinc'].includes(a.tipo) && (a.data || n.data) > Agenda.ymd(new Date())) return avviso('«' + a.titolo + '»: un incontro futuro non è ancora svolto. Usa «Appuntamento»: su gestionale andrà con il giorno in cui l’hai preso', 'err');
      if(['cliente', 'incontro', 'appinc'].includes(a.tipo) && !a.clienteId) return avviso('«' + a.titolo + '»: scegli il cliente', 'err');
    }
    let ok = 0;
    for(const [i, a] of righe){
      try { a.rif = await this.esegui(n, a, i); a.esito = 'applicata'; a.applicataIl = new Date().toISOString(); az[i] = a; ok++; }
      catch(e){ avviso('«' + a.titolo + '»: ' + e.message, 'err'); break; }
    }
    // da ogni nota: la trascrizione va nella scheda dei clienti coinvolti (una volta sola per cliente)
    await this.trascriviNeiClienti(n);
    await this.salvaCodifica(n);
    if(ok) avviso(ok + (ok === 1 ? ' azione applicata' : ' azioni applicate'), 'ok');
    this.apri(id);
  },

  async esegui(n, a, i){
    const orig = 'Dalla nota vocale del ' + U.data(n.data) + (n.titolo ? ' · ' + n.titolo : '');
    if(a.tipo === 'appuntamento' || a.tipo === 'azione'){
      await Agenda.carica();
      if(!Agenda.serverOk) throw new Error('agenda non raggiungibile');
      const cl = this.nomeCliente(a.clienteId), vid = 'nvc-' + n.id.replace(/^nv-/, '') + '-' + i;
      const voce = {id:vid, t:a.titolo + (cl && !a.titolo.includes(cl) ? ' — ' + cl : ''), area:/sopralluog/i.test(a.titolo) ? 'Cantiere' : 'Commerciale',
        q:a.q || (a.tipo === 'appuntamento' ? 1 : 2), tipo:'una', data:a.data, ora:a.ora || '09:00', durata:a.durata || (a.tipo === 'appuntamento' ? 60 : 15),
        avviso:a.tipo === 'appuntamento' ? 30 : 10, nota:[a.dettaglio, orig].filter(Boolean).join(' · '), origine:{notaVocaleId:n.id}};
      if(a.clienteId) voce.clienteId = a.clienteId;
      if(a.tipo === 'appuntamento' && a.clienteId){   // v3.98.0: su gestionale con il giorno in cui è stato preso (quello della nota)
        const sop = /sopralluog/i.test(a.titolo);
        voce.t = (sop ? '🏢 ' : '🤝 ') + voce.t.replace(/^(🤝|🏢)\s*/, '');
        voce.appuntamento = {stato:'preso', presoIl:n.data, tipo:sop ? 'sopralluogo' : 'incontro'};
      }
      // v1.115.0: nessuna sovrapposizione in agenda
      const esito = await Conflitti.verifica(voce);
      if(!esito.ok) throw new Error(esito.perche === 'doppione' ? 'c’è già in agenda: non aggiunto' : 'sovrapposizione non risolta: non aggiunto');
      a.data = voce.data; a.ora = voce.ora;
      const k = Agenda.dati.voci.findIndex(v => v.id === vid);
      if(k >= 0) Agenda.dati.voci[k] = Object.assign({}, Agenda.dati.voci[k], voce); else Agenda.dati.voci.push(voce);
      await Agenda.salva();
      return 'in agenda ' + U.data(voce.data) + (voce.ora ? ' ' + voce.ora : '');
    }
    if(a.tipo === 'cliente'){
      const c = STATO.clienti.find(x => x.id === a.clienteId);
      c.seguiti = c.seguiti || [];
      c.seguiti.push({id:U.id(), creato:new Date().toISOString(), data:n.data, ora:n.ora, durata:0, tipo:'nota', esito:'',
        argomenti:[], testo:(a.titolo + (a.dettaglio ? '\n' + a.dettaglio : '') + '\n\n(' + orig + ')').trim(), azioni:[], sottoprodotti:[],
        notaVocaleId:n.id, modificato:new Date().toISOString()});
      await API.post('/clienti', {clienti:STATO.clienti});
      return 'nel diario di ' + c.nome;
    }
    if(a.tipo === 'incontro' || a.tipo === 'appinc'){
      // v3.97.0 — incontro già svolto: nel diario con i sottoprodotti, così compare in «Da caricare su gestionale» (appinc = due attività)
      const c = STATO.clienti.find(x => x.id === a.clienteId);
      const inc = (c.delibere || []).length ? 'incontriClienti' : 'incontriNuovi', sp = a.tipo === 'appinc' ? ['appuntamentiNuovi', inc] : [inc];
      c.seguiti = c.seguiti || [];
      const adesso = new Date().toISOString(), data = a.data || n.data, ora = a.ora || n.ora;
      // la trascrizione della stessa nota è già un incontro nel diario: la completo, niente doppione
      const gia = c.seguiti.find(x => x.notaVocaleId === n.id && x.tipo === 'incontro');
      if(gia) Object.assign(gia, {data, ora, sottoprodotti:sp, modificato:adesso});
      else c.seguiti.push({id:U.id(), creato:adesso, data, ora, durata:0, tipo:'incontro', esito:'', argomenti:[],
        testo:(a.titolo + (a.dettaglio ? '\n' + a.dettaglio : '') + '\n\n(' + orig + ')').trim(), azioni:[], sottoprodotti:sp,
        notaVocaleId:n.id, modificato:adesso});
      await API.post('/clienti', {clienti:STATO.clienti});
      return 'da caricare su gestionale · ' + c.nome;
    }
    if(a.tipo === 'vins'){
      const r = await API.post('/vins-segnalazioni', {azione:'aggiungi', titolo:a.titolo, dettaglio:a.dettaglio, categoria:a.categoria, notaId:n.id});
      if(r.errore) throw new Error(r.errore);
      return 'in coda VinS';
    }
    if(a.tipo === 'prospetto'){
      // il possibile cliente si inserisce a mano (serve il controllo dei doppioni): intanto un promemoria in agenda
      return await this.esegui(n, Object.assign({}, a, {tipo:'azione', titolo:'Inserire nei possibili clienti: ' + a.titolo,
        data:a.data || Agenda.ymd(new Date()), q:2}), i);
    }
    if(a.tipo === 'info'){
      const r = await API.post('/info-lavoro', {azione:'aggiungi', voce:{titolo:a.titolo, testo:a.dettaglio || '', fonte:'Nota vocale del ' + U.data(n.data), notaId:n.id}});
      if(r.errore) throw new Error(r.errore);
      return 'in Info di lavoro';
    }
    if(a.tipo === 'conferma') return 'confermata';
    return '';
  },

  async trascriviNeiClienti(n){
    const ids = new Set([n.clienteId, ...(n.codifica.azioni || []).filter(a => a.esito === 'applicata' && a.clienteId).map(a => a.clienteId)].filter(Boolean));
    const fatti = new Set(n.codifica.clientiTrascritti || []);
    let cambi = false;
    for(const cid of ids){
      if(fatti.has(cid)) continue;
      const c = STATO.clienti.find(x => x.id === cid); if(!c) continue;
      const a = n.analisi || {};
      c.seguiti = c.seguiti || [];
      const giaIncontro = c.seguiti.some(x => x.notaVocaleId === n.id && x.tipo === 'incontro');   // v3.97.0: niente secondo incontro su gestionale
      c.seguiti.push({id:U.id(), creato:new Date().toISOString(), data:n.data, ora:n.ora, durata:n.durata ? Math.round(n.durata / 60) : 0,
        tipo:giaIncontro ? 'nota' : {sopralluogo:'sopralluogo', incontro:'incontro', appuntamento:'incontro', telefonata:'telefonata'}[n.tipo] || 'nota', esito:'',
        argomenti:[], azioni:[], sottoprodotti:[], notaVocaleId:n.id, modificato:new Date().toISOString(),
        testo:('🎙 Nota vocale ' + (n.titolo ? '«' + n.titolo + '» ' : '') + 'del ' + U.data(n.data) + ' ' + (n.ora || '') + '\n\n'
          + (a.sintesi || '') + '\n\nTrascrizione:\n' + (n.testo || '')).trim()});
      fatti.add(cid); cambi = true;
    }
    if(cambi){ await API.post('/clienti', {clienti:STATO.clienti}); n.codifica.clientiTrascritti = [...fatti]; }
  },

  async scarta(id, i){ const n = this.nota(id); n.codifica.azioni[i].esito = 'scartata'; await this.salvaCodifica(n); this.apri(id); },
  async riprendi(id, i){ const n = this.nota(id); n.codifica.azioni[i].esito = 'proposta'; await this.salvaCodifica(n); this.apri(id); },

  async codificaTutte(){
    const r = await API.post('/nota-vocale/codifica-tutte', {}).catch(() => null);
    if(!r || r.errore) return avviso(r ? r.errore : 'Server non raggiungibile', 'err');
    avviso(r.n ? r.n + ' note in codifica: le schede si riempiono da sole' : 'Nessuna nota da codificare', 'ok');
    await this.carica(); this.disegnaElenco(); this.sorveglia();
  },

  /* ------------------------------------------------ coda VinS */
  async apriVins(){ return vaiA('punti'); },   // v1.114.0: la coda è diventata la sezione «Punti aperti VinS»
  async apriVinsVecchia(){
    const r = await API.get('/vins-segnalazioni').catch(() => ({segnalazioni:[]}));
    const el = (r.segnalazioni || []).slice().reverse(), ST = {aperta:'aperta', in_corso:'in lavorazione', fatta:'chiusa'};
    modale(`<h2>🛠 Coda VinS</h2><p class="cl-origine">Errori e miglioramenti del software, dalle note vocali o scritti qui.
      Copia in <code>Tools/vins/SEGNALAZIONI-VINS.md</code>, da cui si riparte a ogni sessione di sviluppo.</p>
      <div class="griglia g2"><input id="vs-t" placeholder="Titolo"><select id="vs-c"><option value="miglioramento">Miglioramento</option><option value="errore">Errore</option></select></div>
      <textarea id="vs-d" rows="2" placeholder="Dettaglio: cosa succede o cosa vorresti, dove, perché" style="width:100%;margin-top:6px"></textarea>
      <button class="b primario" style="margin:6px 0 12px" onclick="NoteVocali.aggiungiVins()">+ Aggiungi</button>
      ${el.length ? el.map(x => `<div class="vs-riga st-${x.stato}"><span class="vs-cat ${x.categoria}">${x.categoria === 'errore' ? '🐞' : '💡'}</span>
        <div><b>${U.esc(x.titolo)}</b><small>${U.esc(x.dettaglio || '')}</small><small class="cl-origine">${U.esc((x.creata || '').slice(0, 10))}${x.notaId ? ' · da nota vocale' : ''}</small></div>
        <select onchange="NoteVocali.statoVins('${x.id}',this.value)">${Object.entries(ST).map(([k, v]) => `<option value="${k}" ${x.stato === k ? 'selected' : ''}>${v}</option>`).join('')}</select></div>`).join('')
        : '<p class="tenue">Nessuna segnalazione.</p>'}`);
  },
  async aggiungiVins(){
    const t = document.getElementById('vs-t').value.trim();
    if(!t) return avviso('Scrivi un titolo', 'err');
    await API.post('/vins-segnalazioni', {azione:'aggiungi', titolo:t, dettaglio:document.getElementById('vs-d').value, categoria:document.getElementById('vs-c').value});
    this.apriVins();
  },
  async statoVins(id, stato){ await API.post('/vins-segnalazioni', {azione:'stato', id, stato}); },

  /* ------------------------------------------------ recap delle 18:00 e bottone REC */
  vaiARegistrare(tipo){
    this._tipoPreset = tipo || null;
    vaiA('vocali');
  },

  controllaRecap(){
    const d = new Date(), g = d.getDay(), oggi = U.oggi();
    if(g < 1 || g > 5 || d.getHours() < 18) return;
    if(this.note.some(n => n.tipo === 'recap' && n.data === oggi)) return;
    let visto = ''; try { visto = localStorage.getItem('vins-recap-avviso') || ''; } catch(e){}
    const b = document.getElementById('rec-bolla'); if(b) b.classList.add('recap');
    if(visto === oggi) return;
    try { localStorage.setItem('vins-recap-avviso', oggi); } catch(e){}
    if(window.Notification && Notification.permission === 'granted')
      new Notification('VinS · recap della giornata', {body:'Sono le 18: registra la nota vocale di recap per chiudere la giornata.'});
    const t = document.createElement('div');
    t.className = 'recap-avviso';
    t.innerHTML = `<b>🌙 Recap della giornata</b><span>Sono le 18: registra la nota di chiusura (anche 2 minuti). L’LLM la confronta con l’agenda di oggi e con le note non ancora codificate.</span>
      <button class="b primario" onclick="this.parentNode.remove();NoteVocali.vaiARegistrare('recap')">🎙 Registra ora</button>
      <button class="b fantasma" onclick="this.parentNode.remove()">Più tardi</button>`;
    document.body.appendChild(t);
  },

  async avviaControlli(){
    const b = document.createElement('button');
    b.className = 'rec-bolla'; b.id = 'rec-bolla'; b.title = 'Note vocali: registra o apri le registrazioni';
    b.innerHTML = '<span class="rec-punto"></span><span class="rec-t">REC</span>';
    b.onclick = () => this.vaiARegistrare(new Date().getHours() >= 18 && !this.note.some(n => n.tipo === 'recap' && n.data === U.oggi()) ? 'recap' : null);
    document.body.appendChild(b);
    // v1.134.0 — 🐞 segnalazione rapida di un bug o di un'idea su VinS, dalla pagina in cui sei
    const s = document.createElement('button');
    s.className = 'segnala-bolla'; s.id = 'segnala-bolla'; s.title = 'Segnala un bug o un’idea su VinS (anche a voce)';
    s.textContent = '🐞';
    s.onclick = () => this.segnala();
    document.body.appendChild(s);
    const giro = async () => { try { if(vistaCorrente !== 'vocali') await this.carica(); this.controllaRecap(); } catch(e){} };
    setTimeout(giro, 5000); setInterval(giro, 5 * 60000);
  },

  segnala(){
    const pagina = (typeof vistaCorrente !== 'undefined' && vistaCorrente) || location.hash.slice(1) || '';
    const ver = (document.querySelector('.versione, #versione') || {}).textContent || '';
    modale(`<h2>🐞 Segnala su VinS</h2>
      <p class="cl-origine">Pagina: <b>${U.esc(pagina)}</b>${ver ? ' · ' + U.esc(ver.trim()) : ''} · ${U.esc(new Date().toLocaleString('it-IT'))}</p>
      <div class="campo"><label>Che cos’è</label><select id="sg-cat">
        <option value="errore">🐞 Bug (qualcosa non funziona)</option><option value="miglioramento">💡 Idea / miglioramento</option></select></div>
      <div class="campo"><label>Titolo</label><input id="sg-t" placeholder="es. Il pulsante Carica non apre gestionale"></div>
      <div class="campo"><label>Dettaglio</label><textarea id="sg-d" rows="4" placeholder="Cosa ti aspettavi, cosa è successo, come rifarlo"></textarea></div>
      <div class="azioni"><button class="b primario" onclick="NoteVocali.inviaSegnalazione('${U.esc(pagina)}', '${U.esc(ver.trim())}')">Salva nei Punti aperti</button>
        <button class="b" onclick="chiudiModale();NoteVocali.vaiARegistrare(document.getElementById('sg-cat')?.value === 'errore' ? 'vins_bug' : 'vins_idea')">🎙 Dillo a voce</button></div>`);
    setTimeout(() => document.getElementById('sg-t')?.focus(), 50);
  },

  async inviaSegnalazione(pagina, ver){
    const v = id => (document.getElementById(id) || {}).value || '';
    if(!v('sg-t').trim()) return avviso('Scrivi almeno il titolo', 'err');
    const r = await API.post('/vins-segnalazioni', {azione:'aggiungi', categoria:v('sg-cat'), titolo:v('sg-t').trim(),
      dettaglio:(v('sg-d').trim() + `\n[pagina: ${pagina}${ver ? ' · ' + ver : ''} · ${new Date().toLocaleString('it-IT')}]`).trim()});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Segnalazione salvata nei Punti aperti VinS', 'ok');
    if(typeof PuntiAperti !== 'undefined') PuntiAperti.aggiornaBadge();
  },

  async elimina(id){
    if(!confirm('Eliminare questa nota vocale? L’audio va nel cestino (dati/note-vocali/_cestino), non si perde.')) return;
    const r = await API.post('/nota-vocale/elimina', {id}).catch(() => null);
    if(!r || r.errore) return avviso(r ? r.errore : 'Server non raggiungibile', 'err');
    this.aperta = null; chiudiModale();
    this.note = this.note.filter(x => x.id !== id); this.disegnaElenco();
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .segnala-bolla{position:fixed;right:300px;bottom:28px;z-index:900;width:52px;height:52px;border-radius:50%;
    border:2px solid #dc2626;background:#fff;font-size:24px;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,.18)}
  .segnala-bolla:hover{background:#fee2e2}
  @media (max-width:700px){ .segnala-bolla{right:auto;left:20px;bottom:80px;width:42px;height:42px;font-size:19px} }
  .nv-nuova{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:12px 16px;margin:12px 0 18px}
  .nv-nuova h3{margin:0 0 6px}
  .nv-ctx.griglia{grid-template-columns:1fr 1.5fr 1.5fr}
  .nv-bottoni{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
  .nv-bottoni label.b{cursor:pointer}
  .nv-grande{font-size:17px;padding:14px 22px;background:#dc2626;color:#fff;border-color:#dc2626}
  .nv-nota{margin:8px 0 0}
  .nv-coda .nv-riga-coda{display:flex;justify-content:space-between;gap:8px;align-items:center;padding:4px 0;flex-wrap:wrap}
  .nv-filtri{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px}
  .nv-filtri input{flex:1 1 240px;min-width:0}
  .nv-filtri select{flex:0 1 auto;width:auto;max-width:100%}
  .nv-giorno{margin:18px 0 6px;font-size:14px;color:var(--tenue);text-transform:capitalize}
  .nv-carta{background:#fff;border:1px solid var(--bordo);border-radius:10px;padding:10px 12px;margin:6px 0;cursor:pointer}
  .nv-carta:hover{border-color:var(--blu)}
  .nv-carta p{margin:6px 0 0;font-size:14px;color:#333}
  .nv-carta-testa{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
  .nv-carta-testa small{color:var(--tenue)}
  .nv-stato{font-size:11.5px;border-radius:10px;padding:1px 8px;background:#eef2f7;color:#334155;white-space:nowrap}
  .nv-stato.s-trascritta{background:#dcfce7;color:#166534}.nv-stato.s-errore{background:#fee2e2;color:#991b1b}
  .nv-stato.s-trascrivo,.nv-stato.s-analizzo{background:#e0e7ff;color:#3730a3}.nv-stato.s-impegni{background:#fef3c7;color:#92400e}
  .modale:has(.nv-reg),.modale:has(.nv-scheda){max-width:760px}
  .nv-reg{text-align:center;padding:10px 0}
  .nv-reg-testa{font-weight:650;color:var(--blu);padding-right:28px}
  .nv-punto{width:22px;height:22px;border-radius:50%;background:#dc2626;margin:18px auto 4px;animation:nvpulsa 1.2s infinite}
  .nv-punto.pausa{background:#9ca3af;animation:none}
  @keyframes nvpulsa{50%{box-shadow:0 0 0 12px #dc262622}}
  .nv-tempo{font-size:clamp(44px,14vw,72px);font-weight:700;font-variant-numeric:tabular-nums;line-height:1.1}
  .nv-livello{height:8px;background:#eef2f7;border-radius:4px;overflow:hidden;margin:10px auto;max-width:320px}
  .nv-livello i{display:block;height:100%;width:0;background:#16a34a;transition:width .08s}
  .nv-reg-bottoni{display:grid;grid-template-columns:1fr 1fr 1.4fr;gap:8px;margin:14px 0 10px}
  .nv-reg-bottoni .b{padding:15px 6px;font-size:16px;justify-content:center}
  .nv-marcatori{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin:6px 0;font-size:13px}
  .nv-marcatori span{background:#fef9e7;border-radius:10px;padding:2px 8px}
  .nv-scheda-testa{padding-right:28px}
  .nv-scheda-testa input{width:100%;font-size:20px;font-weight:650;border:0;border-bottom:1px solid var(--bordo);padding:4px 0;box-sizing:border-box;background:transparent}
  .nv-scheda audio{width:100%;margin:10px 0 4px}
  .nv-scheda h4{margin:16px 0 6px;color:var(--blu)}
  .nv-scheda ul{margin:0;padding-left:20px}.nv-scheda li{margin:2px 0}
  .nv-sintesi{background:#f8fafc;border-radius:8px;padding:10px 12px;margin:0}
  .nv-scheda textarea{width:100%;box-sizing:border-box;font-size:15px}
  .nv-lavoro{display:block;background:#eef2ff;border-radius:8px;padding:10px 12px;margin:10px 0}
  .nv-giro{display:inline-block;width:14px;height:14px;border:2px solid #6366f1;border-top-color:transparent;border-radius:50%;animation:nvgira 1s linear infinite;vertical-align:-2px}
  @keyframes nvgira{to{transform:rotate(360deg)}}
  .nv-stato.s-codifico{background:#e0e7ff;color:#3730a3}
  .nv-stato.s-cod-ok{background:#1d4ed8;color:#fff}.nv-stato.s-cod-parte{background:#fef3c7;color:#92400e}.nv-stato.s-cod-no{background:#f1f5f9;color:#64748b;border:1px dashed #94a3b8}
  .nv-conta{color:var(--tenue);font-size:12px}
  .nv-cod{border-top:2px solid var(--giallo);margin-top:14px;padding-top:4px}
  .nv-az{border:1px solid var(--bordo);border-radius:9px;padding:8px;margin:6px 0;background:#fff}
  .nv-az.fatto{background:#f8fafc;opacity:.85}.nv-az.e-scartata{opacity:.55}
  .nv-az-testa{display:grid;grid-template-columns:170px 1fr auto auto;gap:6px;align-items:center}
  .nv-az-campi{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0;align-items:center}
  .nv-az-campi input[type=date]{width:150px}.nv-az-campi input[type=time]{width:100px}.nv-az-campi .az-cliente{flex:1 1 220px}.nv-az-campi select{width:auto}
  .nv-az textarea{width:100%;box-sizing:border-box;font-size:13px}
  .az-avv{color:#92400e;background:#fef3c7;border-radius:6px;padding:1px 6px;font-size:12px}
  .vs-riga{display:grid;grid-template-columns:28px 1fr auto;gap:8px;align-items:start;border-bottom:1px solid var(--bordo);padding:7px 0}
  .vs-riga small{display:block}.vs-riga.st-fatta{opacity:.55}
  .rec-bolla{position:fixed;right:176px;bottom:26px;z-index:900;height:58px;min-width:58px;padding:0 14px;border-radius:29px;border:0;cursor:pointer;
    background:#fff;color:#1d2b53;box-shadow:0 6px 22px rgba(7,28,69,.35);display:flex;align-items:center;gap:7px;font-weight:800;letter-spacing:1px}
  .rec-bolla:hover{transform:scale(1.06)}
  .rec-punto{width:16px;height:16px;border-radius:50%;background:#dc2626;box-shadow:0 0 0 3px #fee2e2}
  .rec-bolla.recap .rec-punto{animation:nvpulsa 1.2s infinite}
  .rec-bolla.recap::after{content:'recap';font-size:10px;font-weight:700;color:#dc2626;letter-spacing:0}
  .recap-avviso{position:fixed;right:24px;bottom:100px;z-index:950;max-width:360px;background:#0A2A66;color:#fff;border-radius:12px;padding:14px;
    box-shadow:0 10px 30px rgba(0,0,0,.35);display:flex;flex-direction:column;gap:8px}
  .recap-avviso span{font-size:13px;line-height:1.4;color:#dbe4f5}
  @media(max-width:700px){ .rec-bolla{right:auto;left:16px;bottom:18px;height:50px} .nv-az-testa{grid-template-columns:1fr 1fr} }
  .nv-impegno{display:grid;grid-template-columns:1fr 140px 100px auto auto auto;gap:6px;align-items:center;margin:5px 0}
  .nv-impegno small{color:var(--tenue);font-size:11.5px}
  .nv-impegno.fatto input{opacity:.6}
  @media(max-width:700px){
    .nv-ctx.griglia{grid-template-columns:1fr}
    .nv-impegno{grid-template-columns:1fr 1fr;border-bottom:1px solid var(--bordo);padding-bottom:6px}
    .nv-impegno input:first-child{grid-column:1/-1}
    .nv-reg-bottoni{grid-template-columns:1fr 1fr}.nv-reg-bottoni .nv-fine{grid-column:1/-1}
  }`;
  document.head.appendChild(st);
})();
if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => NoteVocali.avviaControlli()); else NoteVocali.avviaControlli();
