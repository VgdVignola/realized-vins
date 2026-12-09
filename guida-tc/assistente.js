/* VgdV — assistente in sovraimpressione.
   Risponde sul mansionario, legge i file che gli alleghi, sa cercare in rete,
   e dichiara sempre con quale motore e modello sta lavorando.
   Conserva ogni domanda fatta, in tutte le sessioni. */

const Assistente = {
  aperto:false, scheda:'chat', conversazione:[], storico:[], totale:0,
  inCorso:false, allegati:[], ricercaWeb:false, capacita:null,
  ascolto:false, riconoscitore:null, leggiVoce:false,
  voceMotore:'browser', voceGemini:'Kore', voceStile:'', voceVelocita:1,
  voceImpostazioniAperte:false, vociGemini:[], vociBrowser:[], vociBrowserPronte:false,
  modalitaConversazione:false, _riavvioProgrammato:false,

  TONI:[
    {id:'diretto', nome:'Diretto ed esigente'},
    {id:'motivazionale', nome:'Motivazionale'},
    {id:'neutro', nome:'Neutro operativo'}
  ],

  esempi:[
    'Come sto andando con i sottoprodotti questa settimana?',
    'Cosa dovrei migliorare per raggiungere gli obiettivi?',
    'Quali condizioni di pagamento applico a un lavoro da 60.000 €?',
    'Il cliente dice “ci devo pensare”: cosa rispondo?',
    'Un amministratore non paga da 45 giorni, come procedo?',
    'Cosa devo portare al sopralluogo?'
  ],

  esempiAgenda:[
    'Come sto andando con i sottoprodotti questa settimana e cosa miglioro?',
    'Cosa mi conviene pianificare domani per recuperare terreno?',
    'Con gli arretrati che ho, cosa chiudo o riprogrammo per primo?',
    'Prevedi come chiudo la settimana se continuo con questo ritmo',
    'Aggiungimi un sopralluogo domani mattina',
    'Quanto manca per centrare gli obiettivi del bimestre?'
  ],
  riepilogoAgenda:null,

  monta(){
    const b = document.createElement('button');
    b.className = 'assist-bolla'; b.id = 'assist-bolla';
    b.title = 'VgdV — segretario e assistente operativo  (⌘K)';
    b.innerHTML = '<span style="font-size:15px;font-weight:800;letter-spacing:-.5px">VgdV</span>';
    b.onclick = () => this.commuta();
    document.body.appendChild(b);

    const p = document.createElement('div');
    p.className = 'assist'; p.id = 'assist';
    p.innerHTML = `
      <div class="testa">
        <div><div class="t">VgdV</div>
          <div class="s" id="assist-sotto">segretario e assistente operativo</div></div>
        <div style="display:flex;gap:6px">
          <button title="Chiavi API, motori e provider" onclick="Assistente.impostazioni()">⚙</button>
          <button title="Svuota la conversazione" onclick="Assistente.pulisci()">⟲</button>
          <button title="Chiudi" onclick="Assistente.commuta()">×</button>
        </div>
      </div>
      <div class="schede">
        <button id="sc-chat" class="att" onclick="Assistente.vaiScheda('chat')">Domanda</button>
        <button id="sc-agenda" onclick="Assistente.vaiScheda('agenda')">Agenda</button>
        <button id="sc-storico" onclick="Assistente.vaiScheda('storico')">
          Storico <span id="assist-tot"></span></button>
        <button id="sc-capacita" onclick="Assistente.vaiScheda('capacita')">Cosa sa fare</button>
      </div>
      <div class="corpo" id="assist-corpo"></div>
      <div class="voce-pannello" id="assist-voce-pannello" hidden></div>
      <div class="pieduccio" id="assist-piede">
        <div id="assist-allegati" class="allegati"></div>
        <textarea id="assist-dom" placeholder="Chiedi, fai preparare un messaggio o un impegno, oppure trascina qui un file…"
          onkeydown="Assistente.tasto(event)"></textarea>
        <div class="sotto">
          <div class="strumenti">
            <button class="b fantasma piccolo" title="Allega file"
              onclick="document.getElementById('assist-file').click()">＋ file</button>
            <button class="b fantasma piccolo" id="assist-mic" title="Parla invece di scrivere"
              onclick="Assistente.commutaAscolto()">🎙</button>
            <button class="b fantasma piccolo" id="assist-conversazione"
              title="Avvia una conversazione vocale continua: parli, VgdV ti risponde a voce e riascolta da solo"
              onclick="Assistente.commutaConversazione()">🗣 Conversazione</button>
            <label class="interruttore" title="Cerca anche in rete">
              <input type="checkbox" id="assist-web" onchange="Assistente.commutaWeb(this.checked)">
              <span>web</span></label>
            <label class="interruttore" title="Leggi le risposte ad alta voce">
              <input type="checkbox" id="assist-voce" onchange="Assistente.commutaVoce(this.checked)">
              <span>🔊</span></label>
            <button class="b fantasma piccolo" title="Impostazioni voce"
              onclick="Assistente.commutaImpostazioniVoce()">⚙︎🔊</button>
            <input type="file" id="assist-file" multiple hidden
              onchange="Assistente.aggiungiFile(this.files)">
          </div>
          <div class="invio">
            <select id="assist-tono" title="Tono del supervisore" onchange="Assistente.salvaTono(this.value)"></select>
            <select id="assist-motore" onchange="Assistente.aggiornaSotto()"></select>
            <button class="b primario piccolo" id="assist-invia"
              onclick="Assistente.chiedi()">Chiedi</button>
          </div>
        </div>
      </div>`;
    document.body.appendChild(p);

    // trascinamento dei file sul pannello
    ['dragenter','dragover'].forEach(e => p.addEventListener(e, ev => {
      ev.preventDefault(); p.classList.add('sgancia');
    }));
    ['dragleave','drop'].forEach(e => p.addEventListener(e, ev => {
      ev.preventDefault();
      if(e === 'dragleave' && p.contains(ev.relatedTarget)) return;
      p.classList.remove('sgancia');
    }));
    p.addEventListener('drop', ev => {
      if(ev.dataTransfer && ev.dataTransfer.files.length){
        this.commuta(true); this.aggiungiFile(ev.dataTransfer.files);
      }
    });

    document.addEventListener('keydown', e => {
      if((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k'){
        e.preventDefault(); this.commuta(true);
      }
    });
    this.aggiornaMotori();
    this.iniziaTono();
    this.iniziaVoce();
    this.disegna();
    this.caricaStorico();
  },

  /* ------------------------- tono supervisore ------------------- */
  iniziaTono(){
    const s = document.getElementById('assist-tono');
    if(!s) return;
    s.innerHTML = this.TONI.map(t => `<option value="${t.id}">${U.esc(t.nome)}</option>`).join('');
    let salvato = 'diretto';
    try { salvato = localStorage.getItem('vgdv_tono') || 'diretto'; } catch(e){}
    s.value = this.TONI.some(t => t.id === salvato) ? salvato : 'diretto';
  },

  salvaTono(v){ try { localStorage.setItem('vgdv_tono', v); } catch(e){} },

  tonoScelto(){ return (document.getElementById('assist-tono') || {}).value || 'diretto'; },

  /* --------------------------- voce (STT/TTS) --------------------- */
  /* Web Speech API del browser: gratis, nessuna chiave, usa i motori gia'
     installati sul sistema. Il riconoscimento (in Chrome) manda l'audio ai
     server Google per trascriverlo; la sintesi invece e' locale. */
  iniziaVoce(){
    const Riconoscimento = window.SpeechRecognition || window.webkitSpeechRecognition;
    const mic = document.getElementById('assist-mic');
    if(!Riconoscimento){ if(mic) mic.style.display = 'none'; }
    else {
      this.riconoscitore = new Riconoscimento();
      this.riconoscitore.lang = 'it-IT';
      this.riconoscitore.interimResults = false;
      this.riconoscitore.maxAlternatives = 1;
      this.riconoscitore.onresult = e => {
        const testo = e.results[0][0].transcript;
        const campo = document.getElementById('assist-dom');
        if(campo){ campo.value = testo; }
        this.chiedi(testo);
      };
      this.riconoscitore.onerror = () => {
        this.ascolto = false; this.aggiornaMic(); this._riavviaAscoltoConversazione();
      };
      this.riconoscitore.onend = () => { this.ascolto = false; this.aggiornaMic(); };
    }

    try {
      this.voceMotore = localStorage.getItem('vgdv_voce_motore') || 'browser';
      this.voceGemini = localStorage.getItem('vgdv_voce_gemini') || 'Kore';
      this.voceStile = localStorage.getItem('vgdv_voce_stile') || '';
      this.voceVelocita = parseFloat(localStorage.getItem('vgdv_voce_velocita') || '1') || 1;
      this.leggiVoce = localStorage.getItem('vgdv_leggi_voce') === '1';
      this._indiceVoceBrowser = localStorage.getItem('vgdv_voce_browser_idx');
    } catch(e){}

    if(!window.speechSynthesis){
      const v = document.getElementById('assist-voce');
      if(v) v.parentElement.style.display = 'none';
    } else {
      const v = document.getElementById('assist-voce');
      if(v){ v.checked = this.leggiVoce; v.disabled = (this.voceMotore === 'nessuna'); }
      const carica = () => {
        this.vociBrowser = window.speechSynthesis.getVoices().filter(x => x.lang && x.lang.toLowerCase().startsWith('it'));
        this.vociBrowserPronte = true;
        if(this.voceImpostazioniAperte) this.disegnaImpostazioniVoce();
      };
      carica();
      window.speechSynthesis.onvoiceschanged = carica;
    }

    API.get('/voce/voci').then(r => { this.vociGemini = r.voci || []; }).catch(() => {});
  },

  /* -------------------- pannello impostazioni voce -------------------- */
  commutaImpostazioniVoce(){
    this.voceImpostazioniAperte = !this.voceImpostazioniAperte;
    const p = document.getElementById('assist-voce-pannello');
    if(!p) return;
    p.hidden = !this.voceImpostazioniAperte;
    if(this.voceImpostazioniAperte) this.disegnaImpostazioniVoce();
  },

  disegnaImpostazioniVoce(){
    const p = document.getElementById('assist-voce-pannello');
    if(!p) return;
    const opzioniGemini = this.vociGemini.map(v =>
      `<option value="${v}" ${v===this.voceGemini?'selected':''}>${v}</option>`).join('');
    const opzioniBrowser = this.vociBrowser.map((v,i) =>
      `<option value="${i}">${U.esc(v.name)}</option>`).join('');
    p.innerHTML = `
      <div class="vp-riga">
        <label class="vp-radio"><input type="radio" name="vp-motore" value="nessuna"
          ${this.voceMotore==='nessuna'?'checked':''} onchange="Assistente.impostaMotoreVoce('nessuna')">
          Nessuna — solo risposte scritte</label>
        <label class="vp-radio"><input type="radio" name="vp-motore" value="browser"
          ${this.voceMotore==='browser'?'checked':''} onchange="Assistente.impostaMotoreVoce('browser')">
          Voce del browser (gratis, offline)</label>
        <label class="vp-radio"><input type="radio" name="vp-motore" value="gemini"
          ${this.voceMotore==='gemini'?'checked':''} onchange="Assistente.impostaMotoreVoce('gemini')">
          Gemini TTS (cloud, 30 voci)</label>
      </div>

      ${this.voceMotore === 'nessuna' ? '' : this.voceMotore === 'gemini' ? `
      <div class="vp-riga">
        <label>Voce</label>
        <select onchange="Assistente.impostaVoceGemini(this.value)">${opzioniGemini || '<option>caricamento…</option>'}</select>
      </div>
      <div class="vp-riga">
        <label>Istruzione di stile (facoltativa)</label>
        <input type="text" placeholder="es. tono professionale e caloroso" value="${U.esc(this.voceStile)}"
          oninput="Assistente.impostaStileVoce(this.value)">
      </div>` : `
      <div class="vp-riga">
        <label>Voce di sistema</label>
        <select onchange="Assistente.impostaVoceBrowser(this.value)">${opzioniBrowser ||
          '<option>' + (this.vociBrowserPronte ? 'nessuna voce italiana trovata' : 'caricamento…') + '</option>'}</select>
      </div>
      <div class="vp-riga">
        <label>Velocità: <span id="vp-velocita-val">${this.voceVelocita.toFixed(1)}×</span></label>
        <input type="range" min="0.5" max="3.5" step="0.1" value="${this.voceVelocita}"
          oninput="Assistente.impostaVelocitaVoce(this.value)">
      </div>`}

      ${this.voceMotore === 'nessuna' ? '' :
        '<button class="b fantasma piccolo" onclick="Assistente.provaVoce()">▶ Prova la voce</button>'}`;
  },

  impostaMotoreVoce(v){
    this.voceMotore = v;
    try{ localStorage.setItem('vgdv_voce_motore', v); }catch(e){}
    this.leggiVoce = (v !== 'nessuna');
    try{ localStorage.setItem('vgdv_leggi_voce', this.leggiVoce ? '1' : '0'); }catch(e){}
    const chk = document.getElementById('assist-voce');
    if(chk){ chk.checked = this.leggiVoce; chk.disabled = (v === 'nessuna'); }
    if(v === 'nessuna' && window.speechSynthesis) window.speechSynthesis.cancel();
    this.disegnaImpostazioniVoce();
  },
  impostaVoceGemini(v){ this.voceGemini = v; try{localStorage.setItem('vgdv_voce_gemini', v);}catch(e){} },
  impostaStileVoce(v){ this.voceStile = v; try{localStorage.setItem('vgdv_voce_stile', v);}catch(e){} },
  impostaVoceBrowser(i){ this._indiceVoceBrowser = i; try{localStorage.setItem('vgdv_voce_browser_idx', i);}catch(e){} },
  impostaVelocitaVoce(v){
    this.voceVelocita = parseFloat(v);
    try{localStorage.setItem('vgdv_voce_velocita', v);}catch(e){}
    const s = document.getElementById('vp-velocita-val'); if(s) s.textContent = this.voceVelocita.toFixed(1) + '×';
  },

  provaVoce(){
    this.leggiAdAltaVoce('Collega, questa è la voce che userò per leggerti le risposte.', true);
  },

  commutaAscolto(){
    if(!this.riconoscitore) return;
    if(this.ascolto){ this.riconoscitore.stop(); this.ascolto = false; }
    else {
      if(this.scheda !== 'chat') this.vaiScheda('chat');
      try { this.riconoscitore.start(); this.ascolto = true; }
      catch(e){ this.ascolto = false; }
    }
    this.aggiornaMic();
  },

  aggiornaMic(){
    const mic = document.getElementById('assist-mic');
    if(mic) mic.classList.toggle('ascolto', this.ascolto);
  },

  /* ---------------------- conversazione vocale continua ---------------------- */
  /* Parli, la domanda va all'AI, la risposta arriva scritta E parlata, e appena
     finisce di parlare il microfono si riaccende da solo per il turno dopo —
     finche' non premi di nuovo il pulsante per fermarla. */
  commutaConversazione(){
    if(this.modalitaConversazione) this.fermaConversazione();
    else this.avviaConversazione();
  },

  avviaConversazione(){
    if(!this.riconoscitore){
      avviso('Il riconoscimento vocale non è disponibile in questo browser', 'err');
      return;
    }
    if(this.voceMotore === 'nessuna') this.impostaMotoreVoce('browser');
    this.leggiVoce = true;
    try{ localStorage.setItem('vgdv_leggi_voce', '1'); }catch(e){}
    const v = document.getElementById('assist-voce'); if(v){ v.checked = true; v.disabled = false; }
    this.modalitaConversazione = true;
    this.aggiornaBottoneConversazione();
    if(this.scheda !== 'chat') this.vaiScheda('chat');
    if(!this.ascolto) this.commutaAscolto();
  },

  fermaConversazione(){
    this.modalitaConversazione = false;
    this.aggiornaBottoneConversazione();
    if(this.ascolto && this.riconoscitore) this.riconoscitore.stop();
    if(window.speechSynthesis) window.speechSynthesis.cancel();
    if(this._audioVoce) this._audioVoce.pause();
  },

  aggiornaBottoneConversazione(){
    const b = document.getElementById('assist-conversazione');
    if(!b) return;
    b.classList.toggle('attiva', this.modalitaConversazione);
    b.textContent = this.modalitaConversazione ? '⏹ Termina conversazione' : '🗣 Conversazione';
  },

  /* richiamato quando la voce ha finito di parlare (o e' fallita): se la
     conversazione e' ancora attiva, riaccende il microfono da solo */
  _riavviaAscoltoConversazione(){
    if(!this.modalitaConversazione || this._riavvioProgrammato) return;
    this._riavvioProgrammato = true;
    setTimeout(() => {
      this._riavvioProgrammato = false;
      if(this.modalitaConversazione && !this.ascolto && !this.inCorso) this.commutaAscolto();
    }, 500);
  },

  commutaVoce(on){
    this.leggiVoce = on;
    try { localStorage.setItem('vgdv_leggi_voce', on ? '1' : '0'); } catch(e){}
    if(!on && window.speechSynthesis) window.speechSynthesis.cancel();
  },

  /* forzaProva: bypassa l'interruttore 🔊 quando si preme "Prova la voce" */
  async leggiAdAltaVoce(testo, forzaProva){
    if((!this.leggiVoce && !forzaProva) || !testo) return;
    if(this.voceMotore === 'gemini') return this._leggiConGemini(testo);
    this._leggiConBrowser(testo);
  },

  _leggiConBrowser(testo){
    if(!window.speechSynthesis){ this._riavviaAscoltoConversazione(); return; }
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(testo);
    u.lang = 'it-IT';
    u.rate = this.voceVelocita || 1;
    const idx = parseInt(this._indiceVoceBrowser, 10);
    const voceScelta = (!isNaN(idx) && this.vociBrowser[idx]) ? this.vociBrowser[idx] :
      this.vociBrowser[0];
    if(voceScelta) u.voice = voceScelta;
    u.onend = () => this._riavviaAscoltoConversazione();
    u.onerror = () => this._riavviaAscoltoConversazione();
    window.speechSynthesis.speak(u);
  },

  async _leggiConGemini(testo){
    try {
      const r = await API.post('/voce/gemini', {testo: testo.slice(0, 4000),
        voce: this.voceGemini, stile: this.voceStile});
      if(r.errore){ avviso('Voce Gemini: ' + r.errore, 'err'); this._riavviaAscoltoConversazione(); return; }
      if(this._audioVoce){ this._audioVoce.pause(); }
      this._audioVoce = new Audio('data:' + r.mime + ';base64,' + r.audio);
      this._audioVoce.playbackRate = this.voceVelocita || 1;   // v1.162.0: fino a 3,5×
      this._audioVoce.onended = () => this._riavviaAscoltoConversazione();
      this._audioVoce.onerror = () => this._riavviaAscoltoConversazione();
      this._audioVoce.play();
    } catch(e){ avviso('Voce Gemini non disponibile', 'err'); this._riavviaAscoltoConversazione(); }
  },

  /* ------------------------- motori --------------------------- */
  async aggiornaMotori(){
    const s = document.getElementById('assist-motore');
    if(!s) return;
    try { this.capacita = await API.get('/capacita'); } catch(e){ this.capacita = null; }
    const motori = (this.capacita && this.capacita.motori) || [];
    s.innerHTML = motori.map(m =>
      `<option value="${m.id}" ${m.predefinito?'selected':''}>${U.esc(m.nome)}</option>`
    ).join('') || '<option value="">nessun motore</option>';
    s.style.display = motori.length > 1 ? '' : 'none';
    const b = document.getElementById('assist-bolla');
    if(b) b.classList.toggle('spenta', !motori.length);
    this.aggiornaSotto();
    // al primo avvio disegna() gira prima che le capacita' siano arrivate:
    // senza questo resterebbe scritto 'nessun motore configurato'
    if(this.scheda === 'chat' && !this.conversazione.length) this.disegna();
  },

  motoreScelto(){
    const id = (document.getElementById('assist-motore') || {}).value || '';
    const motori = (this.capacita && this.capacita.motori) || [];
    return motori.find(m => m.id === id) || motori[0] || null;
  },

  aggiornaSotto(){
    const m = this.motoreScelto();
    const d = document.getElementById('assist-sotto');
    if(!d) return;
    if(!m){ d.textContent = 'nessun motore configurato'; return; }

    // il motore puo' non supportare la ricerca web: si spegne PRIMA di scrivere
    // il sottotitolo, altrimenti resta scritto 'web attivo' su chi non la fa
    const w = document.getElementById('assist-web');
    if(!m.ricercaWeb && this.ricercaWeb) this.ricercaWeb = false;
    if(w){
      w.disabled = !m.ricercaWeb;
      w.checked = this.ricercaWeb;
      w.parentElement.title = m.ricercaWeb ? 'Cerca anche in rete: ' + m.comeRicerca
                                           : 'Ricerca web non disponibile su ' + m.nome;
      w.parentElement.classList.toggle('spento', !m.ricercaWeb);
    }
    d.innerHTML = U.esc(m.nome) + ' · ' + U.esc(m.modello) +
      (this.ricercaWeb ? ' · <span style="color:var(--giallo)">web attivo</span>' : '');
  },

  commutaWeb(on){
    this.ricercaWeb = on;
    this.aggiornaSotto();
  },

  /* ------------------------ allegati -------------------------- */
  async aggiungiFile(lista){
    for(const f of lista){
      if(f.size > 15*1024*1024){ avviso(f.name + ': oltre 15 MB', 'err'); continue; }
      if(this.allegati.length >= 8){ avviso('Massimo 8 file', 'err'); break; }
      const dati = await new Promise(res => {
        const r = new FileReader(); r.onload = () => res(r.result); r.readAsDataURL(f);
      });
      this.allegati.push({nome:f.name, tipo:f.type || 'application/octet-stream',
                          dati, byte:f.size});
    }
    this.disegnaAllegati();
    const t = document.getElementById('assist-dom'); if(t) t.focus();
  },

  togliAllegato(i){ this.allegati.splice(i,1); this.disegnaAllegati(); },

  disegnaAllegati(){
    const d = document.getElementById('assist-allegati');
    if(!d) return;
    d.innerHTML = this.allegati.map((a,i) => `
      <span class="allegato">${a.tipo.startsWith('image/') ? '▣' : '▤'}
        ${U.esc(a.nome.slice(0,26))}${a.nome.length>26?'…':''}
        <button onclick="Assistente.togliAllegato(${i})" title="Togli">×</button></span>`).join('');
    d.style.display = this.allegati.length ? 'flex' : 'none';
  },

  /* -------------------------- pannello ------------------------ */
  commuta(forzaApri){
    this.aperto = forzaApri ? true : !this.aperto;
    document.getElementById('assist').classList.toggle('aperto', this.aperto);
    document.getElementById('assist-bolla').classList.toggle('attiva', this.aperto);
    if(this.aperto){
      // una finestra alla volta: aprendo VgdV si chiude la piramide (e viceversa, in piramide.js)
      if(typeof Piramide !== 'undefined' && Piramide.aperto) Piramide.commuta();
      this.aggiornaMotori();
      setTimeout(() => { const t = document.getElementById('assist-dom'); if(t) t.focus(); }, 80);
    }
  },

  vaiScheda(s){
    this.scheda = s;
    ['chat','agenda','storico','capacita'].forEach(k =>
      document.getElementById('sc-'+k).classList.toggle('att', k === s));
    document.getElementById('assist-piede').style.display = s === 'chat' ? '' : 'none';
    if(s === 'storico') this.caricaStorico();
    else if(s === 'capacita') this.disegnaCapacita();
    else if(s === 'agenda') this.disegnaAgenda();
    else this.disegna();
  },

  tasto(e){
    if(e.key === 'Enter' && !e.shiftKey){ e.preventDefault(); this.chiedi(); }
    if(e.key === 'Escape') this.commuta();
  },

  disegna(){
    const c = document.getElementById('assist-corpo');
    if(!c) return;
    if(!this.conversazione.length){
      const m = this.motoreScelto();
      c.innerHTML = `<div class="benvenuto">
        ${m ?
          'Rispondo su quello che c’è scritto nel mansionario. Se una cosa non c’è, te lo dico e ti indico a chi chiedere.<br><br>' +
          'Puoi <strong>allegare file</strong> col pulsante ＋ o trascinandoli qui, e attivare la <strong>ricerca web</strong> quando serve qualcosa che nel manuale non c’è.' :
          '<strong style="color:var(--err)">Nessun motore configurato.</strong><br>Aggiungi una chiave in Impostazioni. Lo storico delle domande resta comunque consultabile.'}
        <div class="esempi">
          ${this.esempi.map(e => `<button onclick="Assistente.chiedi(${JSON.stringify(e).replace(/"/g,'&quot;')})">${U.esc(e)}</button>`).join('')}
        </div></div>`;
      return;
    }
    c.innerHTML = this.conversazione.map(m => `
      <div class="msg">
        <div class="dom">${U.esc(m.domanda)}
          ${m.allegati && m.allegati.length ? '<div class="dom-all">▤ ' +
            m.allegati.map(a => U.esc(a)).join(' · ') + '</div>' : ''}</div>
        ${m.attesa ? '<div class="ris"><span class="filo"></span> ' +
            (m.ricercaWeb ? 'cerco in rete e nel mansionario…' : 'consulto il mansionario…') + '</div>' :
          `<div class="ris ${m.errore ? 'err' : ''}">${U.esc(m.errore || m.risposta)}</div>
           ${m.fontiWeb && m.fontiWeb.length ? '<div class="fonti"><b>Dal web:</b> ' +
             m.fontiWeb.map(f => '<a href="' + U.esc(f.url) + '" target="_blank">' +
             U.esc(f.titolo || f.url) + '</a>').join(' · ') + '</div>' : ''}
           ${m.sezioni && m.sezioni.length ?
             '<div class="fonti"><b>Dal mansionario:</b> ' +
             m.sezioni.map(s => U.esc(s)).join(' · ') + '</div>' : ''}
           ${m.motore ? '<div class="fonti" style="opacity:.75">' + U.esc(m.motore) + '</div>' : ''}
           ${m.proposta ? Assistente.schedaProposta(m.proposta, this.conversazione.indexOf(m)) : ''}`}
      </div>`).join('');
    c.scrollTop = c.scrollHeight;
  },

  async chiedi(testoEsempio){
    if(this.inCorso) return;
    const campo = document.getElementById('assist-dom');
    const domanda = (testoEsempio || campo.value || '').trim();
    if(domanda.length < 3 && !this.allegati.length) return;
    if(this.scheda !== 'chat') this.vaiScheda('chat');
    campo.value = '';

    const allegatiInvio = this.allegati.slice();
    const motore = (document.getElementById('assist-motore') || {}).value || '';
    const voce = {domanda, attesa:true, ricercaWeb:this.ricercaWeb,
                  allegati: allegatiInvio.map(a => a.nome)};
    this.conversazione.push(voce);
    this.allegati = []; this.disegnaAllegati();
    this.disegna();
    this.inCorso = true;
    document.getElementById('assist-invia').disabled = true;

    // memoria: gli ultimi turni già conclusi, così VgdV non riparte da capo ogni volta
    const storia = [];
    this.conversazione.slice(-7, -1).forEach(m => {
      if(m.domanda) storia.push({ruolo:'user', testo:m.domanda});
      if(m.risposta) storia.push({ruolo:'model', testo:m.risposta});
    });

    const r = await API.post('/assistente', {domanda, provider:motore,
      allegati: allegatiInvio.map(a => ({nome:a.nome, tipo:a.tipo, dati:a.dati})),
      ricercaWeb: this.ricercaWeb, tono: this.tonoScelto(), storia});

    voce.attesa = false;
    if(r.errore){
      voce.errore = r.errore + (r.dettaglio ? '\n\n' + r.dettaglio : '');
      this._riavviaAscoltoConversazione();
    } else {
      voce.risposta = r.testo; voce.sezioni = r.sezioni; voce.fontiWeb = r.fontiWeb;
      voce.proposta = r.proposta;
      voce.motore = (r.provider || '') + ' · ' + (r.modello || '') +
                    (r.ricercaWeb ? ' · ricerca web attiva' : '');
      this.leggiAdAltaVoce(r.testo, this.modalitaConversazione);
    }
    this.inCorso = false;
    document.getElementById('assist-invia').disabled = false;
    this.disegna();
    this.caricaStorico();
  },

  /* la bozza di un impegno proposta da VgdV: non viene mai salvata da sola,
     apre l'editor vero dell'Agenda già compilato e l'utente conferma lui */
  schedaProposta(p, i){
    if(p.tipo === 'messaggio') return this.schedaMessaggio(p, i);
    return `<div class="scheda" style="margin:8px 0 0;padding:12px 14px">
      <div class="tit" style="font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.5px;color:var(--blu);margin-bottom:6px">Bozza impegno</div>
      <div style="font-size:14.5px"><strong>${U.esc(p.t)}</strong><br>
        <span style="color:var(--tenue)">${U.esc(p.area)}${p.data ? ' · ' + U.esc(p.data) : ''}${p.ora ? ' · ' + U.esc(p.ora) : ''}${p.durata ? ' · ' + p.durata + '′' : ''}</span>
        ${p.nota ? '<br><span style="color:var(--tenue)">' + U.esc(p.nota) + '</span>' : ''}</div>
      <div class="azioni" style="margin:10px 0 0">
        <button class="b primario piccolo" onclick="Assistente.confermaProposta(${i})">Apri e conferma nell’Agenda</button>
      </div></div>`;
  },

  schedaMessaggio(p, i){
    const canaleNome = p.canale === 'mail' ? 'Mail' : 'WhatsApp';
    return `<div class="scheda" style="margin:8px 0 0;padding:12px 14px">
      <div class="tit" style="font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.5px;color:var(--blu);margin-bottom:6px">Bozza messaggio · ${canaleNome}</div>
      <div style="font-size:14.5px"><strong>${U.esc(p.nome)}</strong>
        <span style="color:var(--tenue)"> · ${U.esc(p.recapito || '')}</span>
        ${p.oggetto ? '<br><span style="color:var(--tenue)">Oggetto: ' + U.esc(p.oggetto) + '</span>' : ''}
        <div style="white-space:pre-wrap;margin-top:6px">${U.esc(p.testo)}</div></div>
      <div class="azioni" style="margin:10px 0 0">
        <button class="b primario piccolo" onclick="Assistente.confermaMessaggio(${i})">Apri ${canaleNome} e controllalo</button>
      </div></div>`;
  },

  confermaMessaggio(i){
    const p = (this.conversazione[i] || {}).proposta;
    if(!p || !p.recapito) return avviso('Manca il recapito: rifai la richiesta', 'err');
    if(p.canale === 'mail'){
      window.open('mailto:' + encodeURIComponent(p.recapito) +
        '?subject=' + encodeURIComponent(p.oggetto || '') +
        '&body=' + encodeURIComponent(p.testo || ''), '_blank');
    } else {
      window.open('https://wa.me/' + U.telPulito(p.recapito) + '?text=' + encodeURIComponent(p.testo || ''), '_blank');
    }
  },

  confermaProposta(i){
    const p = (this.conversazione[i] || {}).proposta;
    if(!p || typeof Agenda === 'undefined') return avviso('Apri prima la sezione Agenda', 'err');
    vaiA('agenda');
    setTimeout(() => {
      Agenda.editor(undefined, '', p.data || Agenda.ymd(new Date()), p.ora || '09:00');
      const v = t => (document.getElementById(t) || {}).value;
      document.getElementById('ag-t').value = p.t || '';
      document.getElementById('ag-area').value = p.area || 'Commerciale';
      document.getElementById('ag-durata').value = p.durata || 30;
      document.getElementById('ag-nota').value = p.nota || '';
      document.getElementById('ag-imp').checked = !!p.importante;
      document.getElementById('ag-urg').checked = !!p.urgente;
      Agenda.campiTipo();
    }, 80);
  },

  pulisci(){ this.conversazione = []; this.allegati = []; this.disegnaAllegati(); this.disegna(); },

  impostazioni(){
    this.commuta(false);
    vaiA('impostazioni');
    setTimeout(() => {
      const h = [...document.querySelectorAll('#contenuto h2')]
        .find(x => x.textContent.includes('Motori'));
      if(h) h.scrollIntoView({behavior:'smooth', block:'start'});
    }, 400);
  },

  /* --------------------- scheda Agenda ------------------------- */
  /* Fotografia immediata (nessun LLM: dati veri gia' calcolati dal server) +
     domande pronte che aprono la chat gia' impostata su Gemini, l'unico
     motore che sa leggere/scrivere davvero sull'Agenda. Serve a rendere
     VgdV il punto in cui organizzare, prevedere e migliorare il ritmo di
     lavoro, non solo rispondere a domande sul mansionario. */
  async disegnaAgenda(){
    const c = document.getElementById('assist-corpo');
    if(!c) return;
    c.innerHTML = '<div class="benvenuto">Carico l’agenda…</div>';
    let r;
    try { r = await API.get('/agenda/riepilogo-vgdv'); } catch(e){ r = null; }
    this.riepilogoAgenda = r;
    if(!r || r.errore){ c.innerHTML = '<div class="benvenuto">Agenda non raggiungibile.</div>'; return; }

    const COLORE = {
      'Allarme': 'var(--err)', 'Rischio': 'var(--att)',
      'Ritmo desiderato': 'var(--ok)', 'Prosperità o abbondanza': 'var(--blu)',
      'Start up o invisibilità': 'var(--tenue)', 'Prima settimana misurata': 'var(--tenue)'
    };
    const coloreCondiz = COLORE[r.condizioneOperativa] || 'var(--tenue)';

    const righeOggi = r.oggi.length ? r.oggi.map(v => `
      <div class="avg-riga">
        <span class="avg-ora">${U.esc(v.ora)}</span>
        <span class="avg-tag q${v.q}">Q${v.q}</span>
        <span class="avg-t">${U.esc(v.t)}${v.luogo ? ' <span class="avg-luogo">— ' + U.esc(v.luogo) + '</span>' : ''}</span>
      </div>`).join('') :
      '<div class="avg-vuoto">Nessun impegno con orario per oggi.</div>';

    const barre = r.sottoprodotti.map(s => `
      <div class="avg-sotto">
        <div class="avg-sotto-testa">
          <span>${U.esc(s.nome)}</span>
          <span class="avg-sotto-num">${s.fatto} / ${s.meta}</span>
        </div>
        <div class="avg-bar"><i style="width:${Math.min(100,s.pct)}%;
          background:${s.pct>=100?'var(--ok)':s.pct>=60?'var(--blu)':s.pct>0?'var(--att)':'var(--bordo)'}"></i></div>
      </div>`).join('');

    const periodo = r.periodo ? `
      <div class="cap-sez"><h4>${U.esc(r.periodo.nome)} — Allegato 2</h4>
        ${r.periodo.kpi.map(k => `
          <div class="avg-sotto-testa" style="margin:3px 0">
            <span>${U.esc(k.nome)}</span>
            <span class="avg-sotto-num">${k.fatto} / ${k.obiettivo}${k.fatto>=k.obiettivo?' ✓':''}</span>
          </div>`).join('')}
      </div>` : '';

    c.innerHTML = `
      <div class="cap-sez">
        <h4>Oggi ${r.arretrati ? `<span class="avg-badge" style="background:var(--err)"
          title="Attivita' arretrate: vai in Agenda → Arretrati"
          onclick="vaiA('agenda'); setTimeout(()=>Agenda.vArretrati(),80); Assistente.commuta();"
          >${r.arretrati} arretrat${r.arretrati===1?'a':'e'}</span>` : ''}</h4>
        ${righeOggi}
      </div>

      <div class="cap-sez">
        <h4>Condizione operativa — ${U.esc(r.settimana)}</h4>
        <div class="avg-badge" style="background:${coloreCondiz};margin-bottom:8px">
          ${U.esc(r.condizioneOperativa)}</div>
        ${barre}
      </div>

      ${periodo}

      ${new Date().getDay() === 4 ? `
      <div class="cap-sez avg-giovedi">
        <h4>Oggi è giovedì</h4>
        <p>È il giorno del recap: quanto fatto, cosa manca, cosa fare o non fare nei
          giorni che restano — regola fissa in
          <span class="mono">REGOLE-SUPERVISORE-VGDV.md</span>.</p>
        <button class="b primario piccolo" onclick="Assistente.recapSettimana()">
          Fai il recap adesso</button>
      </div>` : ''}

      <div class="cap-sez"><h4>Chiedi a VgdV sull’agenda</h4>
        <div class="esempi">
          <button onclick="Assistente.recapSettimana()">📋 Recap della settimana (sottoprodotti + arretrati + obiettivi)</button>
          ${this.esempiAgenda.map(e => `<button onclick="Assistente.chiediAgenda(${JSON.stringify(e).replace(/"/g,'&quot;')})">${U.esc(e)}</button>`).join('')}
        </div>
        <p class="cap-nota">Uso sempre Google Gemini per queste domande: e’ l’unico motore
          che legge davvero l’agenda e prepara le bozze, invece di rispondere a memoria.
          Tono attuale: <strong>${U.esc((this.TONI.find(t=>t.id===this.tonoScelto())||{}).nome||'')}</strong>
          (si cambia dal menu in basso quando sei nella chat).</p>
      </div>`;
  },

  /* recap settimanale: percorso diretto e deterministico (non lascia scegliere
     al modello quale funzione usare — vedi nota in recap_dedicato() sul server) */
  async recapSettimana(){
    if(this.inCorso) return;
    this.vaiScheda('chat');
    const voce = {domanda:'Recap della settimana', attesa:true};
    this.conversazione.push(voce);
    this.disegna();
    this.inCorso = true;
    const invia = document.getElementById('assist-invia'); if(invia) invia.disabled = true;

    const r = await API.post('/agenda/recap', {tono: this.tonoScelto()});
    voce.attesa = false;
    if(r.errore){ voce.errore = r.errore; }
    else {
      voce.risposta = r.testo;
      voce.motore = (r.provider || '') + ' · ' + (r.modello || '');
      this.leggiAdAltaVoce(r.testo);
    }
    this.inCorso = false;
    if(invia) invia.disabled = false;
    this.disegna();
    this.caricaStorico();
  },

  /* passa alla chat, forza Gemini (serve per leggere/scrivere l'agenda) e chiede */
  chiediAgenda(domanda){
    const s = document.getElementById('assist-motore');
    const haGemini = s && [...s.options].some(o => o.value === 'gemini');
    if(haGemini) s.value = 'gemini';
    if(this.ricercaWeb) this.commutaWeb(false);
    const w = document.getElementById('assist-web'); if(w) w.checked = false;
    this.aggiornaSotto();
    this.vaiScheda('chat');
    this.chiedi(domanda);
  },

  /* ------------------------- capacità ------------------------- */
  async disegnaCapacita(){
    const c = document.getElementById('assist-corpo');
    if(!c) return;
    if(!this.capacita) this.capacita = await API.get('/capacita');
    const k = this.capacita;
    if(!k || !k.motori){ c.innerHTML = '<div class="benvenuto">Backend non raggiungibile.</div>'; return; }
    c.innerHTML = `
      <div class="cap-sez"><h4>Motore in uso</h4>
        ${k.motori.length ? k.motori.map(m => `
          <div class="cap-motore ${m.predefinito?'pref':''}">
            <div class="n">${U.esc(m.nome)}${m.predefinito?' <span class="tag attivo">predefinito</span>':''}</div>
            <div class="m mono">${U.esc(m.modello)}</div>
            ${(m.modelli||[]).length > 1 ? '<div class="m">selezionabili: ' +
              m.modelli.map(x => U.esc(x.nome)).join(' · ') + '</div>' : ''}
            <div class="w">${m.ricercaWeb ?
              '✓ ricerca web — ' + U.esc(m.comeRicerca) :
              '✗ ricerca web non disponibile'}</div>
          </div>`).join('') :
          '<p style="color:var(--err)">Nessun motore configurato.</p>'}
        <p class="cap-nota">La scelta è limitata a una lista chiusa di modelli approvati.
          Quando non scegli il motore a mano viene usato il predefinito.</p></div>

      <div class="cap-sez"><h4>Cosa faccio con il modello</h4>
        <ul class="cap-op">${(k.operazioni||[]).map(o =>
          `<li><b>${U.esc(o.dove)}</b><br>${U.esc(o.cosa)}</li>`).join('')}</ul></div>

      <div class="cap-sez"><h4>File che so leggere</h4>
        <p>${(k.allegati.tipi||[]).map(t => '<span class="tag neutro">' + U.esc(t) + '</span>').join(' ')}</p>
        <p class="cap-nota">${U.esc(k.allegati.limite)}.
          ${k.allegati.immaginiAlModello ?
            'Le immagini vengono guardate direttamente dal modello.' :
            'Delle immagini leggo solo i dati tecnici, non il contenuto: per questo serve Gemini.'}</p></div>

      <div class="cap-sez"><h4>Ricerca web</h4>
        <p>È <strong>spenta</strong> di default: rispondo sui dati veri della dashboard e sul
        mansionario. Quando accendi l'interruttore <b>web</b> cerco anche in rete, e nella
        risposta distinguo sempre quello che viene da dentro da quello che viene da fuori,
        con i collegamenti alle fonti.</p>
        <p class="cap-nota">Serve per cose che nel mansionario non ci sono: normativa aggiornata,
        schede prodotto, notizie sull'azienda, prezzi di mercato.</p></div>

      <div class="cap-sez"><h4>Su cosa mi baso</h4>
        <p>Non solo il mansionario: leggo i dati veri di Agenda, Clienti, Possibili clienti,
        Comunicazioni, Pagamenti, Documenti e Ricorrenze con gli strumenti sopra, e il
        mansionario completo (<strong>${(k.mansionario.caratteri/1000).toFixed(0)}.000 caratteri</strong>
        in ${k.mansionario.sezioni} sezioni) per le regole aziendali. Per ogni domanda scelgo
        le fonti pertinenti e te le mostro sotto la risposta, così sai da dove viene.</p>
        <p class="cap-nota">Non invento numeri, scadenze, recapiti o nomi di moduli che non ci sono.
          Se un dato non ce l'ho te lo dico e ti indico come procurartelo.</p></div>`;
  },

  /* -------------------------- storico ------------------------- */
  async caricaStorico(){
    const r = await API.get('/domande?limite=300');
    this.storico = r.domande || [];
    this.totale = r.totale || 0;
    const t = document.getElementById('assist-tot');
    if(t) t.textContent = this.totale ? '(' + this.totale + ')' : '';
    if(this.scheda === 'storico') this.disegnaStorico();
  },

  disegnaStorico(filtro){
    const c = document.getElementById('assist-corpo');
    if(!c) return;
    const q = (filtro || '').toLowerCase().trim();
    const voci = q ? this.storico.filter(v =>
      ((v.domanda||'') + ' ' + (v.risposta||'')).toLowerCase().includes(q)) : this.storico;
    c.innerHTML = `
      <input type="text" class="storico-cerca" placeholder="Cerca fra le domande già fatte…"
        value="${U.esc(filtro || '')}" oninput="Assistente.disegnaStorico(this.value)">
      ${this.totale ? `<div style="font-size:12px;color:var(--tenue);margin-bottom:10px">
        ${voci.length} di ${this.totale} domande, da tutte le sessioni
        <button class="b fantasma piccolo" style="float:right"
          onclick="Assistente.esporta()">esporta</button></div>` : ''}
      ${voci.length ? voci.map(v => `
        <div class="storico-v" onclick="Assistente.riprendi(${JSON.stringify(v.domanda).replace(/"/g,'&quot;')})">
          <div class="d">${U.esc(v.domanda)}</div>
          ${v.risposta ? '<div class="r">' + U.esc(v.risposta) + '</div>' :
            '<div class="r" style="color:var(--err)">' + U.esc(v.errore || '') + '</div>'}
          <div class="m"><span>${U.esc((v.quando||'').replace('T',' ').slice(0,16))}
            ${v.ricercaWeb ? ' · web' : ''}${(v.allegati||[]).length ? ' · ▤' + v.allegati.length : ''}</span>
            <span>${U.esc(v.modello || v.provider || '')}</span></div>
        </div>`).join('') :
        '<div style="color:var(--tenue);font-size:13.5px;padding:16px 0;text-align:center">' +
        (this.totale ? 'Nessuna domanda trovata.' :
         'Non hai ancora fatto domande.<br>Quelle che farai restano qui, sessione dopo sessione.') + '</div>'}`;
    const inp = c.querySelector('.storico-cerca');
    if(inp && filtro !== undefined){ inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
  },

  riprendi(domanda){
    this.vaiScheda('chat');
    document.getElementById('assist-dom').value = domanda;
    document.getElementById('assist-dom').focus();
  },

  esporta(){
    const righe = this.storico.slice().reverse().map(v =>
      '## ' + (v.quando||'').replace('T',' ').slice(0,16) + '\n\n' +
      '**D:** ' + v.domanda + '\n\n' +
      '**R:** ' + (v.risposta || ('[errore] ' + (v.errore||''))) + '\n' +
      (v.sezioni && v.sezioni.length ? '\n_Mansionario: ' + v.sezioni.join(' · ') + '_\n' : '') +
      (v.allegati && v.allegati.length ? '_Allegati: ' + v.allegati.join(', ') + '_\n' : '') +
      (v.ricercaWeb ? '_Ricerca web attiva_\n' : ''));
    U.scarica('vgdv-domande-' + U.oggi() + '.md',
      '# Domande a VgdV\n\nEsportate il ' + U.data(U.oggi()) +
      ' — ' + this.totale + ' domande in totale.\n\n' + righe.join('\n---\n\n'),
      'text/markdown;charset=utf-8');
  }
};
