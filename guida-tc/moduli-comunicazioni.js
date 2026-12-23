/* Comunicazioni — WhatsApp (numero dedicato al lavoro, via ponte Baileys locale)
   ed Email (Gmail, gia' collegato) in un unico archivio di conversazioni per
   cliente, con bozze di risposta pronte da rivedere. NIENTE viene mai inviato
   da solo: ogni invio parte da un click esplicito qui dentro. */

const Q_COLORE = {Q1:'#c0392b', Q2:'#159c62', Q3:'#d8850f', Q4:'#5b6880'};
const TIPO_ETICHETTA = {preventivo:'Preventivo', sollecito:'Sollecito', informazione:'Informazione',
                       reclamo:'Reclamo', conferma:'Conferma', richiesta_appuntamento:'Appuntamento',
                       altro:'Altro'};

const Comunicazioni = {
  conversazioni:[], waStato:{connesso:false, numero:'', qr:'', processoAttivo:false}, filtro:'tutti',
  sezione:'entrata',   // v3.6.0: 'entrata' | 'uscita' | 'conversazioni'
  aperta:null, testoModifica:'', inCorso:false, _timerPallino:null, _timerPagina:null,
  vistaLista:'contatti', libreria:{clienti:[], nonRiconosciuti:[]}, clienteAperto:null,

  /* chiamato una volta all'avvio dell'app: mostra subito lo stato reale nella topbar */
  async iniziaInterruttore(){
    await this.aggiornaSoloStato();
    if(this._timerPallino) clearInterval(this._timerPallino);
    this._timerPallino = setInterval(() => this.aggiornaSoloStato(), 15000);
  },

  canali:{whatsapp:[], email:{caselle:[]}}, _timerCanali:null,

  /* un'unica chiamata per topbar e finestra "Canali collegati" */
  async aggiornaSoloStato(){
    try { this.canali = await API.get('/canali'); } catch(e){ return; }
    try { this.r24 = await API.get('/canali/ricevuti24'); } catch(e){ this.r24 = null; }
    const wa = this.canali.whatsapp || [];
    this.waStato = wa.find(w => w.connesso) || wa.find(w => w.processoAttivo) || wa[0] ||
                   {connesso:false, numero:'', qr:'', processoAttivo:false};
    this.disegnaInterruttore();
    this.disegnaMail();
    this.badgeCensire(this.canali.daCensire || 0);
    if(typeof PromemoriaWA !== 'undefined') PromemoriaWA.aggiornaBadge();
    if(document.getElementById('canali-righe-wa')) this.disegnaRigheCanali();
  },

  /* contatore sul menu Comunicazioni e avviso quando arriva un mittente nuovo da censire */
  _daCensire:null,
  badgeCensire(n){
    const voce = document.querySelector('#menu [data-vista=messaggi]');
    if(voce){
      let b = voce.querySelector('.menu-badge');
      if(!b){ b = document.createElement('b'); b.className = 'menu-badge'; voce.appendChild(b); }
      b.textContent = n; b.hidden = !n;
      b.title = n + ' mittenti da censire: crea la posizione cliente';
    }
    if(this._daCensire !== null && n > this._daCensire)
      avviso('Nuovo mittente da censire in Comunicazioni: crea la posizione cliente', 'err');
    this._daCensire = n;
  },

  /* ---------------- mittenti da censire ---------------- */
  pannelloCensire(){
    const l = (this.libreria || {}).nonRiconosciuti || [];
    if(!l.length) return '';
    return `<div class="box giallo cz-box"><div class="tit">Mittenti da censire (${l.length})</div>
      <p>Ti hanno scritto ma non sono tra i Clienti. Crea la loro posizione cliente, collegali a un cliente
        che hai già, mettili tra i possibili clienti o ignorali. I messaggi finiscono nella cartella del cliente
        solo dopo che è censito (compresi quelli già arrivati).</p>
      ${l.slice(0, 25).map(x => `<div class="cz-riga">
        <div><b>${U.esc(x.nomeContatto && x.nomeContatto !== x.contatto ? x.nomeContatto : x.contatto)}</b>
          <small>${x.canale === 'email' ? '✉️' : '📱'} ${U.esc(x.contatto)}${x.inoltrataDa ? ' · inoltrata da ' + U.esc(x.inoltrataDa) : ''}
            · ${x.messaggi} msg · ${this.fa(x.quando)}</small>
          <div class="cz-anteprima">${U.esc((x.ultimo || '').trim().slice(0, 170))}</div></div>
        <div class="cz-azioni">
          <button class="b piccolo primario" onclick="Comunicazioni.censisciCliente('${x.conversazioneId}')">Crea cliente</button>
          <button class="b piccolo" onclick="Comunicazioni.censisciCollega('${x.conversazioneId}')">Collega a…</button>
          <button class="b piccolo" onclick="Comunicazioni.censisci('${x.conversazioneId}','prospetto')">Possibile cliente</button>
          <button class="b piccolo fantasma" onclick="Comunicazioni.censisci('${x.conversazioneId}','ignora')">Ignora</button></div>
      </div>`).join('')}</div>`;
  },

  censisciCliente(id){
    const x = ((this.libreria || {}).nonRiconosciuti || []).find(y => y.conversazioneId === id) || {};
    const nome = x.nomeContatto && x.nomeContatto !== x.contatto ? x.nomeContatto :
      (x.canale === 'email' ? (x.contatto || '').split('@')[0].replace(/[._-]+/g, ' ').replace(/\b\w/g, m => m.toUpperCase()) : '');
    modale(`<h3>Nuovo contatto di un Comune</h3>
      <p class="cl-origine">${x.canale === 'email' ? '✉️' : '📱'} ${U.esc(x.contatto || '')} — il recapito entra nella scheda, così la prossima volta lo riconosce da solo.</p>
      <div class="griglia g2">
        <div class="campo"><label>Nome e cognome *</label><input type="text" id="cz-nome" value="${U.esc(nome)}"></div>
        <div class="campo"><label>Ruolo</label><select id="cz-ruolo">${['sindaco','assessore','segretario comunale','ragioneria','ufficio tecnico','RUP','altro']
          .map(r => `<option value="${r}">${r}</option>`).join('')}</select></div>
        <div class="campo"><label>Ente o ufficio</label><input type="text" id="cz-studio"></div>
        <div class="campo"><label>Indirizzo (per la mappa)</label><input type="text" id="cz-indirizzo" placeholder="Via…, CAP Comune"></div>
      </div>
      <div class="azioni"><button class="b primario" onclick="Comunicazioni.censisci('${id}','cliente',{dati:{nome:document.getElementById('cz-nome').value,
          ruolo:document.getElementById('cz-ruolo').value, studio:document.getElementById('cz-studio').value,
          indirizzo:document.getElementById('cz-indirizzo').value}})">Crea e archivia i messaggi</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },

  censisciCollega(id){
    const cl = STATO.clienti.slice().sort((a, b) => (a.nome || '').localeCompare(b.nome || ''));
    modale(`<h3>Collega a un cliente esistente</h3>
      <div class="campo"><label>Cliente</label><select id="cz-cliente">${cl.map(c =>
        `<option value="${c.id}">${U.esc(c.nome)}${c.studio ? ' — ' + U.esc(c.studio) : ''}</option>`).join('')}</select></div>
      <p class="cl-origine">Il recapito viene aggiunto alla scheda del cliente scelto.</p>
      <div class="azioni"><button class="b primario" onclick="Comunicazioni.censisci('${id}','collega',{clienteId:document.getElementById('cz-cliente').value})">Collega e archivia</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },

  async censisci(id, azione, extra){
    const r = await API.post('/conversazioni/censisci', Object.assign({conversazioneId:id, azione}, extra || {}));
    if(r.errore) return avviso(r.errore, 'err');
    try { STATO.clienti = (await API.get('/clienti')).clienti || []; } catch(e){}
    if(typeof Clienti !== 'undefined') await Clienti.carica();
    chiudiModale();
    avviso(azione === 'ignora' ? 'Mittente ignorato' : azione === 'prospetto' ? 'Aggiunto ai possibili clienti (lista «Da mail e WhatsApp»)'
           : 'Posizione cliente pronta · ' + (r.archiviati || 0) + ' messaggi archiviati', 'ok');
    this.aggiornaSoloStato();
    vaiA('comunicazioni');
  },

  /* "3 min fa", "2 h fa", "12/09 18:40": quanto e' vecchio un dato della fonte */
  fa(iso){
    if(!iso) return 'mai';
    const t = new Date(iso); if(isNaN(t)) return 'mai';
    const min = Math.round((Date.now() - t) / 60000);
    if(min < 1) return 'ora';
    if(min < 60) return min + ' min fa';
    if(min < 1440) return Math.round(min/60) + ' h fa';
    return t.toLocaleDateString('it-IT', {day:'2-digit', month:'2-digit'}) + ' ' +
           t.toLocaleTimeString('it-IT', {hour:'2-digit', minute:'2-digit'});
  },

  numeroLeggibile(n){
    n = String(n||'').replace(/\D/g,'');
    return n.startsWith('39') ? '+39 ' + n.slice(2,5) + ' ' + n.slice(5) : (n ? '+' + n : '');
  },

  statoWa(w){
    return !w.attivo ? 'aggiornamenti spenti' : w.connesso ? this.numeroLeggibile(w.numero) + ' collegato' :
           !w.processoAttivo ? 'ponte spento: premi «▶ Avvia» oppure ricollega' :
           w.scollegato ? 'sessione scaduta: ricollega con un QR nuovo o con il codice' :
           w.codice ? 'da collegare: inserisci il codice sul telefono' :
           w.qr ? 'da collegare: inquadra il QR' : 'avvio del ponte…';
  },

  /* v3.4.0 — pulsanti per ricollegare il numero dalla scheda Canali collegati */
  tastiRicollega(w){
    const id = U.esc(w.linea);
    return `<div class="canale-azioni">
      ${w.attivo && !w.processoAttivo ? `<button class="bt piccolo" title="Riaccende il ponte con la sessione salvata"
        onclick="Comunicazioni.avviaWa('${id}', this)">▶ Avvia</button>` : ''}
      <button class="bt piccolo" title="Mette da parte la sessione vecchia e crea un QR nuovo da inquadrare"
        onclick="Comunicazioni.ricollegaWa('${id}', 'qr', this)">🔄 Ricollega con nuovo QR</button>
      <button class="bt piccolo" title="Al posto del QR: codice di 8 caratteri da inserire sul telefono del numero"
        onclick="Comunicazioni.ricollegaWa('${id}', 'codice', this)">🔢 Collega con il numero</button>
    </div>`;
  },

  async avviaWa(id, bt){
    bt.disabled = true;
    const r = await API.post('/canali/wa/avvia', {id});
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Ponte avviato: se la sessione è ancora valida si collega da solo, altrimenti ricollega', 'ok');
    this.aggiornaSoloStato();
  },

  async ricollegaWa(id, modo, bt){
    const w = (this.canali.whatsapp || []).find(x => x.linea === id) || {};
    let numero = '';
    if(modo === 'codice'){
      numero = prompt('Numero WhatsApp da collegare (quello del telefono su cui inserirai il codice):',
                      w.numeroAtteso ? this.numeroLeggibile(w.numeroAtteso) : '+39 ');
      if(numero === null) return;
    }
    if(w.connesso && !confirm('«' + (w.nome || id) + '» è collegato adesso. Lo scollego e lo ricollego da capo?')) return;
    bt.disabled = true;
    const r = await API.post('/canali/wa/ricollega', {id, modo, numero});
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    avviso(modo === 'codice' ? 'Tra qualche secondo compare il codice da inserire sul telefono'
                             : 'Tra qualche secondo compare il QR nuovo da inquadrare', 'ok');
    this.aggiornaSoloStato();
  },

  disegnaInterruttore(){
    const b = document.getElementById('wa-switch');
    if(!b) return;
    const tutte = this.canali.whatsapp || [];
    const attive = tutte.filter(w => w.attivo), conn = attive.filter(w => w.connesso);
    b.classList.toggle('acceso', attive.length > 0);
    b.classList.toggle('connesso', attive.length > 0 && conn.length === attive.length);
    const ultimo = attive.map(w => w.ultimoMessaggio).filter(Boolean).sort().pop();
    const info = document.getElementById('wa-info');
    if(info) info.textContent = !attive.length ? 'nessun numero attivo' :
      (attive.length === 1 ? (conn.length ? this.numeroLeggibile(conn[0].numero) : 'da collegare')
                           : conn.length + '/' + attive.length + ' collegati') +
      ' · ultimo msg ' + this.fa(ultimo);
    this.rigaVerifica(b, (this.r24 || {}).verificaWa);
    this.conta24('wa-switch', 'whatsapp');
    b.title = tutte.map(w => '• ' + w.nome + ': ' + this.statoWa(w) +
                              ' — ultimo msg ' + this.fa(w.ultimoMessaggio)).join('\n') +
              '\n— clicca per gestire i numeri';
  },

  /* v3.7.0 — data e ora per esteso (es. «dom 11/10 16:02»), per l'ultima verifica */
  dataOra(iso){
    if(!iso) return 'mai';
    const t = new Date(String(iso).length <= 19 ? iso : iso);
    if(isNaN(t)) return String(iso).replace('T', ' ').slice(0, 16);
    return t.toLocaleDateString('it-IT', {weekday:'short', day:'2-digit', month:'2-digit'}) + ' ' +
           t.toLocaleTimeString('it-IT', {hour:'2-digit', minute:'2-digit'});
  },

  /* v3.7.0 — riga a sé con data e ora dell'ultima verifica di aggiornamento (sempre visibile) */
  rigaVerifica(b, iso){
    let v = b.querySelector('.verifica-info');
    if(!v){ v = document.createElement('small'); v.className = 'verifica-info'; b.insertBefore(v, b.querySelector('.conta24')); }
    v.textContent = '🕒 ultima verifica: ' + this.dataOra(iso);
  },

  /* v3.7.0 — accanto al logo: 📥 Entrata / 📤 Uscita / ⇅ Entrambi (ricordato per canale su questo browser) */
  direzione(k){
    try { return localStorage.getItem('vins-dir-' + k) || 'entrata'; } catch(e){ return 'entrata'; }
  },

  scegliDirezione(k, v, ev){
    if(ev){ ev.stopPropagation(); ev.preventDefault(); }
    try { localStorage.setItem('vins-dir-' + k, v); } catch(e){}
    this.conta24(k === 'email' ? 'mail-switch' : 'wa-switch', k);
  },

  /* sotto WhatsApp e Mail: quanti ricevuti / inviati nelle ultime 24 ore, secondo la scelta */
  conta24(bid, k){
    const b = document.getElementById(bid);
    if(!b) return;
    const dir = this.direzione(k);
    let sc = b.querySelector('.dir-scelta');
    if(!sc){
      sc = document.createElement('span'); sc.className = 'dir-scelta';
      ['click', 'keydown'].forEach(ev => sc.addEventListener(ev, e => e.stopPropagation()));
      const info = b.querySelector('.fonte-info');
      b.insertBefore(sc, info);
    }
    sc.innerHTML = [['entrata', '📥 Entrata'], ['uscita', '📤 Uscita'], ['entrambi', '⇅ Entrambi']].map(([v, t]) =>
      `<button type="button" class="${dir === v ? 'att' : ''}" onclick="Comunicazioni.scegliDirezione('${k}','${v}',event)">${t}</button>`).join('');
    let s = b.querySelector('.conta24');
    if(!s){ s = document.createElement('small'); s.className = 'conta24'; b.appendChild(s); }
    const r = this.r24 || {}, nIn = r[k], nOut = (r.inviati || {})[k];
    const parola = k === 'email' ? ['mail ricevuta', 'mail ricevute', 'mail inviata', 'mail inviate']
                                 : ['messaggio ricevuto', 'messaggi ricevuti', 'messaggio inviato', 'messaggi inviati'];
    const txtIn = nIn + ' ' + (nIn === 1 ? parola[0] : parola[1]), txtOut = (nOut || 0) + ' ' + (nOut === 1 ? parola[2] : parola[3]);
    s.textContent = nIn == null ? '' : 'ultime 24 h: ' + (dir === 'entrata' ? txtIn : dir === 'uscita' ? txtOut : txtIn + ' · ' + txtOut);
    const n = dir === 'entrata' ? nIn : dir === 'uscita' ? nOut : (nIn || 0) + (nOut || 0);
    s.classList.toggle('zero', !n);
    // gli ultimi 50 ricevuti: se ne vedono 5, gli altri scorrendo; la casella cerca in mittente, oggetto e testo
    let cerca = b.querySelector('.u5-cerca');
    if(!cerca){
      cerca = document.createElement('input');
      cerca.type = 'search'; cerca.className = 'u5-cerca';
      cerca.placeholder = k === 'email' ? 'Cerca nelle ultime mail…' : 'Cerca negli ultimi messaggi…';
      ['click', 'keydown', 'keyup'].forEach(ev => cerca.addEventListener(ev, e => e.stopPropagation()));
      cerca.addEventListener('input', () => this.disegnaUltimi(b, k));
      b.appendChild(cerca);
    }
    this.disegnaUltimi(b, k);
  },

  disegnaUltimi(b, k){
    let u = b.querySelector('.ultimi5');
    if(!u){ u = document.createElement('div'); u.className = 'ultimi5'; b.appendChild(u); }
    const dir = this.direzione(k), r = this.r24 || {};
    const ric = (r.ultimi || {})[k] || [], inv = (r.ultimiUscita || {})[k] || [];
    const tutti = dir === 'entrata' ? ric : dir === 'uscita' ? inv :
      ric.concat(inv).sort((a, b) => String(b.quando).localeCompare(String(a.quando))).slice(0, 50);
    const q = (b.querySelector('.u5-cerca') || {}).value || '';
    const parole = q.toLowerCase().split(/\s+/).filter(Boolean);
    const el = parole.length ? tutti.filter(m => {
      const t = ((m.mittente || '') + ' ' + (m.oggetto || '') + ' ' + (m.testo || '')).toLowerCase();
      return parole.every(p => t.includes(p));
    }) : tutti;
    u.innerHTML = el.length ? el.map(m => `<div class="u5 ${m.letto ? '' : 'nuovo'}" title="${U.esc((m.testo || m.oggetto || '').slice(0, 300))}"
        onclick="event.stopPropagation();vaiA('comunicazioni').then(() => Comunicazioni.apri('${U.esc(m.conv)}'))">
        <span class="u5-ora">${this.fa(m.quando)}</span><b>${m.uscita ? '→ ' : ''}${U.esc(m.mittente)}</b><span class="u5-ogg">${m.uscita && m.come ? (m.come === 'automatico' ? '🤖 ' : m.come === 'vins' ? '💻 ' : '✍️ ') : ''}${U.esc(m.oggetto)}</span></div>`).join('')
      : '<div class="u5 vuoto">' + (parole.length ? 'nessun messaggio trovato tra gli ultimi ' + tutti.length :
          dir === 'uscita' ? 'nessun messaggio inviato' : dir === 'entrambi' ? 'nessun messaggio' : 'nessun messaggio ricevuto') + '</div>';
    u.addEventListener('wheel', e => e.stopPropagation(), {passive:true});
  },

  mailFresca(c){
    const giro = (this.canali.email || {}).intervalloMinuti || 7;
    return !!c.ultimoOk && (Date.now() - new Date(c.ultimoOk)) / 60000 <= giro * 2 + 1;
  },

  disegnaMail(){
    const b = document.getElementById('mail-switch');
    const m = this.canali.email;
    if(!b || !m) return;
    const attive = (m.caselle || []).filter(c => c.attivo);
    const errore = attive.some(c => c.errore);
    const fresche = attive.length > 0 && attive.every(c => this.mailFresca(c));
    b.classList.toggle('errore', errore);
    b.classList.toggle('fresca', !errore && fresche);
    b.classList.toggle('vecchia', !errore && !fresche && attive.length > 0);
    const piuVecchio = attive.map(c => c.ultimoOk).sort()[0] || '';
    const info = document.getElementById('mail-info');
    if(info) info.textContent = !attive.length ? 'nessuna casella attiva' :
      attive.length === 1 ? attive[0].indirizzo : attive.length + ' caselle';
    this.rigaVerifica(b, attive.length === 1 ? (attive[0].ultimoControllo || attive[0].ultimoOk) : piuVecchio);
    this.conta24('mail-switch', 'email');
    b.title = (m.caselle || []).map(c => '• ' + c.indirizzo + ': ' +
                (c.attivo ? 'agg. ' + this.fa(c.ultimoOk) + (c.errore ? ' — ERRORE: ' + c.errore : '')
                          : 'aggiornamenti spenti')).join('\n') +
              '\nControllo automatico ogni ' + (m.intervalloMinuti || 7) + ' min — clicca per gestire le caselle';
  },

  /* v3.5.0 — chi ha scritto un messaggio in uscita: a mano dal telefono, da VinS o automatico */
  origineMsg(m){
    if(m.da !== 'io') return m.storico ? ' · recuperato' : '';
    return m.automatico ? ' · 🤖 automatico' : m.inviatoDa === 'vins' ? ' · 💻 da VinS' :
           m.inviatoDa === 'telefono' ? ' · ✍️ a mano dal telefono' : '';
  },

  /* ---------------- finestra "Canali collegati" ---------------- */
  apriCanali(){
    modale(`<div class="canali">
      <h2>Canali collegati</h2>
      <p class="tenue">Ogni numero e ogni casella ha il suo interruttore <b>Aggiornamenti</b>:
        acceso, la dashboard legge i messaggi in arrivo e li archivia nelle schede clienti;
        spento, non legge nulla. Nessun messaggio parte mai da solo.</p>
      <h3>📱 Numeri WhatsApp</h3>
      <div id="canali-righe-wa"></div>
      <div class="canali-agg" id="canali-agg-wa">${this.tastoAggiungi('wa')}</div>
      <h3>✉️ Caselle mail</h3>
      <div id="canali-righe-mail"></div>
      <div class="canali-agg" id="canali-agg-mail">${this.tastoAggiungi('mail')}</div>
    </div>`);
    this.disegnaRigheCanali();
    this.aggiornaSoloStato();
    if(this._timerCanali) clearInterval(this._timerCanali);
    this._timerCanali = setInterval(() => {
      const aperta = document.getElementById('velo').classList.contains('aperto');
      if(!aperta || !document.getElementById('canali-righe-wa')){ clearInterval(this._timerCanali); return; }
      this.aggiornaSoloStato();
    }, 4000);
  },

  tastoAggiungi(tipo){
    return tipo === 'wa'
      ? '<button class="bt" onclick="Comunicazioni.formWa()">+ Aggiungi numero</button>'
      : '<button class="bt" onclick="Comunicazioni.formMail()">+ Aggiungi mail</button>';
  },

  disegnaRigheCanali(){
    const wa = this.canali.whatsapp || [], caselle = (this.canali.email || {}).caselle || [];
    const elWa = document.getElementById('canali-righe-wa');
    if(elWa) elWa.innerHTML = wa.length ? wa.map(w => `
      <div class="canale-riga">
        <span class="pallino ${!w.attivo ? '' : w.connesso ? 'ok' : 'att'}"></span>
        <div class="canale-testo"><b>${U.esc(w.nome)}</b><span>${U.esc(this.statoWa(w))}</span>
          <small>numero previsto: ${w.numeroAtteso ? U.esc(this.numeroLeggibile(w.numeroAtteso)) : 'non indicato'}
            <a href="#" title="Modifica nome e numero" onclick="Comunicazioni.modificaWa('${U.esc(w.linea)}');return false">✎</a>
            ${w.numeroDiverso ? '<b class="rosso"> · ⚠ hai collegato un numero diverso: scollegalo dal telefono e inquadra il QR con il numero giusto</b>' : ''}</small>
          <small>ultimo messaggio ${this.fa(w.ultimoMessaggio)} · stato verificato ${this.fa(w.ultimoControllo)}
          ${w.errore && w.attivo ? ' · ' + U.esc(w.errore) : ''}</small>
          ${w.attivo && !w.processoAttivo && w.motivo ? `<small class="rosso"><b>Perché è spento:</b> ${U.esc(w.motivo)}</small>` : ''}</div>
        <label class="interruttore"><input type="checkbox" ${w.attivo ? 'checked' : ''}
          onchange="Comunicazioni.attivaCanale('wa','${U.esc(w.linea)}',this.checked)"> Aggiornamenti</label>
        <button class="bt piccolo" title="Rimuovi il numero" onclick="Comunicazioni.eliminaCanale('wa','${U.esc(w.linea)}')">🗑</button>
        ${w.attivo && !w.connesso && w.codice ? `<div class="canale-qr">
          <p>Sul telefono ${w.numeroAtteso ? '<b>' + U.esc(this.numeroLeggibile(w.numeroAtteso)) + '</b>' : ''}: WhatsApp →
          <b>Impostazioni → Dispositivi collegati → Collega un dispositivo → Collega con il numero di telefono</b>,
          poi scrivi questo codice:</p><div class="canale-codice">${U.esc(String(w.codice).replace(/^(.{4})(.{4})$/, '$1-$2'))}</div></div>` : ''}
        ${w.attivo && !w.connesso && w.qr && !w.codice ? `<div class="canale-qr">
          <p>Sul telefono: WhatsApp → <b>Impostazioni → Dispositivi collegati → Collega un dispositivo</b>,
          poi inquadra (si rinnova ogni ~20 secondi):</p><img src="${w.qr}" alt="QR WhatsApp"></div>` : ''}
        ${this.tastiRicollega(w)}
      </div>`).join('') : '<p class="tenue">Nessun numero collegato.</p>';

    const elMail = document.getElementById('canali-righe-mail');
    if(elMail) elMail.innerHTML = caselle.length ? caselle.map(c => `
      <div class="canale-riga">
        <span class="pallino ${!c.attivo ? '' : c.errore ? 'err' : this.mailFresca(c) ? 'ok' : 'att'}"></span>
        <div class="canale-testo"><b>${U.esc(c.indirizzo || 'in attesa di autorizzazione')}</b>
          <span>${c.attivo ? 'aggiornata ' + this.fa(c.ultimoOk) : 'aggiornamenti spenti'}
            · account Composio «${U.esc(c.account)}»</span>
          <small>legge: <code>${U.esc(c.filtro || '')}</code>${(c.inoltranti || []).length ? ' · inoltrate da ' + U.esc(c.inoltranti.join(', ')) : ''}
            <a href="#" title="Cartella Gmail e indirizzi che inoltrano" onclick="Comunicazioni.modificaMail('${U.esc(c.id)}');return false">✎</a></small>
          <small>ultimo controllo ${this.fa(c.ultimoControllo)} · ultima mail non letta ${this.fa(c.ultimaMail)}
          ${c.errore && c.attivo ? ' · <span class="rosso">' + U.esc(c.errore) + '</span>' : ''}</small></div>
        <label class="interruttore"><input type="checkbox" ${c.attivo ? 'checked' : ''}
          onchange="Comunicazioni.attivaCanale('mail','${U.esc(c.id)}',this.checked)"> Aggiornamenti</label>
        <button class="bt piccolo" ${c.attivo ? '' : 'disabled'} title="Controlla ora"
          onclick="Comunicazioni.controllaPosta('${U.esc(c.id)}', this)">↻</button>
        <button class="bt piccolo" title="Rimuovi la casella" onclick="Comunicazioni.eliminaCanale('mail','${U.esc(c.id)}')">🗑</button>
      </div>`).join('') : '<p class="tenue">Nessuna casella collegata.</p>';
  },

  formWa(){
    document.getElementById('canali-agg-wa').innerHTML = `
      <input id="canali-nome-wa" placeholder="Nome del numero (es. Secondo telefono)" maxlength="40">
      <button class="bt" onclick="Comunicazioni.aggiungiWa(this)">Collega</button>
      <button class="bt" onclick="document.getElementById('canali-agg-wa').innerHTML = Comunicazioni.tastoAggiungi('wa')">Annulla</button>`;
    document.getElementById('canali-nome-wa').focus();
  },

  async aggiungiWa(bt){
    const nome = document.getElementById('canali-nome-wa').value.trim();
    bt.disabled = true;
    const r = await API.post('/canali/wa/aggiungi', {nome});
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    document.getElementById('canali-agg-wa').innerHTML = this.tastoAggiungi('wa');
    avviso('Numero aggiunto: tra qualche secondo compare il QR da inquadrare', 'ok');
    this.aggiornaSoloStato();
  },

  async formMail(){
    const box = document.getElementById('canali-agg-mail');
    box.innerHTML = '<p class="tenue">Leggo gli account Google collegati a Composio…</p>';
    const r = await API.get('/canali/gmail-composio');
    const usati = ((this.canali.email || {}).caselle || []).map(c => c.account);
    const liberi = (r.account || []).filter(a => a.stato === 'ACTIVE' &&
                     !usati.includes(a.account) && !usati.includes(a.wordId));
    box.innerHTML = `
      <select id="canali-acc" onchange="document.getElementById('canali-alias-box').hidden = this.value !== '__nuovo'">
        ${liberi.map(a => `<option value="${U.esc(a.account)}">Account Composio «${U.esc(a.alias || a.wordId)}»</option>`).join('')}
        <option value="__nuovo" ${liberi.length ? '' : 'selected'}>➕ Collega un nuovo account Google…</option>
      </select>
      <span id="canali-alias-box" ${liberi.length ? 'hidden' : ''}>
        <input id="canali-alias" placeholder="nome breve, es. lavoro2" maxlength="20"></span>
      <button class="bt" onclick="Comunicazioni.aggiungiMail(this)">Aggiungi</button>
      <button class="bt" onclick="document.getElementById('canali-agg-mail').innerHTML = Comunicazioni.tastoAggiungi('mail')">Annulla</button>
      ${r.errore ? '<p class="tenue">' + U.esc(r.errore) + '</p>' : ''}`;
  },

  async aggiungiMail(bt){
    const acc = document.getElementById('canali-acc').value;
    const dati = acc === '__nuovo' ? {nuovo:true, alias:document.getElementById('canali-alias').value} : {account:acc};
    bt.disabled = true;
    const r = await API.post('/canali/mail/aggiungi', dati);
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    const box = document.getElementById('canali-agg-mail');
    box.innerHTML = r.url ? `<div class="box giallo"><p>Ultimo passo: apri la pagina di Google, accedi con la
        casella da collegare e autorizza. Il pallino diventa verde al primo controllo riuscito.</p>
        <a class="bt" href="${U.esc(r.url)}" target="_blank" rel="noopener">Apri l'autorizzazione Google</a>
        <button class="bt" onclick="document.getElementById('canali-agg-mail').innerHTML = Comunicazioni.tastoAggiungi('mail')">Fatto</button></div>`
      : this.tastoAggiungi('mail');
    avviso('Casella aggiunta', 'ok');
    this.aggiornaSoloStato();
  },

  async modificaWa(id){
    const w = (this.canali.whatsapp || []).find(x => x.linea === id) || {};
    const numero = prompt('Numero WhatsApp previsto per «' + (w.nome || id) + '» (es. [cellulare]):', w.numeroAtteso ? '+' + w.numeroAtteso : '');
    if(numero === null) return;
    const nome = prompt('Nome della linea:', w.nome || '');
    if(nome === null) return;
    const r = await API.post('/canali/wa/modifica', {id, numeroAtteso:numero, nome});
    if(r.errore) avviso(r.errore, 'err');
    this.aggiornaSoloStato();
  },

  async modificaMail(id){
    const c = ((this.canali.email || {}).caselle || []).find(x => x.id === id) || {};
    const filtro = prompt('Quali mail leggere (ricerca Gmail). Es.: label:Realized S.r.l. newer_than:30d', c.filtro || '');
    if(filtro === null) return;
    const inoltranti = prompt('Indirizzi che inoltrano a questa casella (il mittente vero si legge nel testo), separati da virgola:',
                              (c.inoltranti || []).join(', '));
    if(inoltranti === null) return;
    const r = await API.post('/canali/mail/modifica', {id, filtro, inoltranti});
    if(r.errore) avviso(r.errore, 'err');
    this.aggiornaSoloStato();
  },

  async attivaCanale(tipo, id, attivo){
    const r = await API.post('/canali/' + tipo + '/attiva', {id, attivo});
    if(r.errore) avviso(r.errore, 'err');
    this.aggiornaSoloStato();
  },

  async eliminaCanale(tipo, id){
    const msg = tipo === 'wa'
      ? 'Rimuovere questo numero dalla dashboard? Il suo ponte si ferma. Per scollegarlo del tutto togli anche il dispositivo da WhatsApp sul telefono (Dispositivi collegati).'
      : 'Rimuovere questa casella dalla dashboard? L’account resta collegato in Composio e le conversazioni già archiviate restano.';
    if(!confirm(msg)) return;
    const r = await API.post('/canali/' + tipo + '/elimina', {id});
    if(r.errore) avviso(r.errore, 'err');
    this.aggiornaSoloStato();
  },

  /* pulsante ↻ in topbar: forza subito un giro di WhatsApp e mail, senza aspettare
     il poller automatico (WA ~1s, mail ogni ~7 min) */
  async aggiornaOra(){
    if(typeof SyncG !== 'undefined') return SyncG.avvia();   // v1.110.0: il ↻ è diventato «Sync G»
    const bt = document.getElementById('aggiorna-canali');
    if(bt){ bt.disabled = true; bt.classList.add('girando'); }
    try{
      await API.post('/canali/aggiorna-ora', {});
      await this.aggiornaSoloStato();
      if(vistaCorrente === 'comunicazioni'){
        await RecapComunicazioni.carica();
        const box = document.getElementById('rc-box');
        if(box) box.outerHTML = RecapComunicazioni.box();
      }
      avviso('WhatsApp e mail aggiornati', 'ok');
    }catch(e){
      avviso('Aggiornamento non riuscito', 'err');
    }finally{
      if(bt){ bt.disabled = false; bt.classList.remove('girando'); }
    }
  },

  async controllaPosta(id, bt){
    if(bt) bt.disabled = true;
    const r = await API.post('/email/sincronizza', id ? {casella:id} : {});
    if(r && r.errore) avviso('Mail: ' + r.errore, 'err');
    else avviso('Posta controllata' + (r && r.nuovi ? ': ' + r.nuovi + ' nuove' : ''), 'ok');
    await this.aggiornaSoloStato();
    if(bt) bt.disabled = false;
  },

  async commutaBridge(){
    const b = document.getElementById('wa-switch');
    if(b) b.disabled = true;
    if(this.waStato.processoAttivo){
      await API.post('/whatsapp/ferma', {});
    } else {
      const r = await API.post('/whatsapp/avvia', {});
      if(r.errore) avviso(r.errore, 'err');
    }
    await this.aggiornaSoloStato();
    if(b) b.disabled = false;
    // se la vista Comunicazioni e' aperta, aggiorna anche il QR mostrato li'
    if(vistaCorrente === 'comunicazioni'){
      const p = document.getElementById('com-pannello-wa');
      if(p) p.outerHTML = this.pannelloWa();
    }
  },

  async render(){
    await this.carica();
    await this.caricaConfigAuto();
    await RecapComunicazioni.carica();
    await PromemoriaWA.carica();
    if(this._timerPagina) clearInterval(this._timerPagina);
    this._timerPagina = setInterval(() => {
      if(vistaCorrente !== 'comunicazioni'){ clearInterval(this._timerPagina); return; }
      this.aggiornaSoloStato().then(() => {
        const p = document.getElementById('com-pannello-wa');
        if(p) p.outerHTML = this.pannelloWa();
      });
    }, 4000);
    return `
      <h1>Comunicazioni</h1>
      <div class="com-sezioni" id="com-sezioni">${this.tabSezioni()}</div>
      ${typeof MailAziendali !== 'undefined' ? MailAziendali.box() : ''}
      ${typeof QRWa !== 'undefined' ? QRWa.box() : ''}
      <div class="azioni" style="margin:10px 0 16px">
        <button class="b primario" onclick="Comunicazioni.aggiornaOra(this)">↻ Aggiorna ora (WhatsApp + mail)</button>
        <button class="b" onclick="Comunicazioni.sincronizzaWa()">↻ Solo WhatsApp</button>
        <button class="b" onclick="Comunicazioni.sincronizzaEmail()">↻ Solo mail</button>
        <select onchange="Comunicazioni.filtra(this.value)">
          <option value="tutti">Tutti i canali</option>
          <option value="whatsapp" ${this.filtro === 'whatsapp' ? 'selected' : ''}>Solo WhatsApp</option>
          <option value="email" ${this.filtro === 'email' ? 'selected' : ''}>Solo email</option>
        </select>
        <select onchange="Comunicazioni.cambiaVistaLista(this.value)" ${this.sezione !== 'conversazioni' ? 'hidden' : ''} id="com-vista-sel">
          <option value="contatti">Vista: per contatto</option>
          <option value="libreria">Vista: libreria clienti</option>
        </select>
      </div>

      <div class="com-layout">
        <div class="com-lista" id="com-lista">${this.listaConversazioni()}</div>
        <div class="com-dettaglio" id="com-dettaglio">${this.dettaglio()}</div>
      </div>
      <h2 style="margin-top:28px">Promemoria, recap e impostazioni</h2>
      ${PromemoriaWA.box()}
      ${CTA.banner()}
      ${RecapComunicazioni.box()}
      ${this.pannelloCensire()}
      <p class="occhiello">WhatsApp (numero di lavoro) ed email in un unico archivio per
        cliente. VgdV legge, classifica e prepara la bozza di risposta — l'invio resta
        sempre una tua azione esplicita, mai automatica.</p>

      ${this.pannelloWa()}
      ${this.pannelloListe()}
      ${this.pannelloRispostaAutomatica()}
      ${this.pannelloParoleChiave()}
      ${this.pannelloFuoriOrario()}
      ${this.pannelloFerie()}
      ${this.pannelloPromemoria()}
      ${this.pannelloBarzellette()}

`;
  },

  async carica(){
    try {
      const [c, w, lib] = await Promise.all([API.get('/conversazioni'), API.get('/whatsapp/stato'),
        API.get('/conversazioni/libreria')]);
      this.conversazioni = (c.conversazioni || []).slice().sort((a,b) => {
        const ua = (a.messaggi[a.messaggi.length-1]||{}).quando || '';
        const ub = (b.messaggi[b.messaggi.length-1]||{}).quando || '';
        return ub.localeCompare(ua);
      });
      this.waStato = w;
      this.libreria = lib;
    } catch(e){}
  },

  cambiaVistaLista(v){
    this.vistaLista = v; this.clienteAperto = null; this.aperta = null;
    document.getElementById('com-lista').innerHTML = this.listaConversazioni();
    document.getElementById('com-dettaglio').innerHTML = this.dettaglio();
  },

  pannelloWa(){
    const w = this.waStato;
    let interno;
    if(w.connesso) interno = `
      <div class="box verde"><div class="tit">WhatsApp connesso — ${U.esc(w.numero)}</div>
        <p>Il ponte legge i messaggi in arrivo sul numero di lavoro. Nessun invio è mai
        automatico (a parte l'eventuale saluto configurato qui sotto).
        Usa l'interruttore <b>📱 WhatsApp</b> in alto per spegnerlo.</p></div>`;
    else if(w.qr) interno = `
      <div class="box giallo"><div class="tit">Collega WhatsApp</div>
        <p>Apri WhatsApp sul telefono di lavoro → <b>Impostazioni → Dispositivi collegati
        → Collega un dispositivo</b>, e inquadra questo QR (si rinnova ogni ~20 secondi):</p>
        <img src="${w.qr}" style="width:220px;height:220px;border:1px solid var(--bordo);border-radius:10px">
      </div>`;
    else if(w.processoAttivo) interno = `
      <div class="box giallo"><div class="tit">Ponte acceso, in attesa del QR…</div>
        <p>Un attimo di pazienza, la pagina si aggiorna da sola.</p></div>`;
    else interno = `
      <div class="box rosso"><div class="tit">WhatsApp spento</div>
        <p>Accendilo con l'interruttore <b>📱 WhatsApp</b> in alto a destra.
        ${U.esc(w.errore || '')}</p></div>`;
    return `<div id="com-pannello-wa">${interno}</div>`;
  },

  /* --------------- messaggi automatici: configurazione --------------- */
  async caricaConfigAuto(){
    try {
      const w = (await API.get('/config')).whatsapp || {};
      this.autoRisposta = Object.assign({attiva:false, testo:'', soloPrimoMessaggio:true}, w.rispostaAutomatica || {});
      this.autoPromemoria = Object.assign({attiva:false, template:'', regole:[]}, w.promemoriaAppuntamenti || {});
      this.autoFuori = Object.assign({attiva:false, testo:'', orari:{}, intervalloOre:12}, w.fuoriOrario || {});
      this.autoFerie = Object.assign({attiva:false, dal:'', al:'', testo:''}, w.ferie || {});
      this.autoBarz = Object.assign({attiva:false, intervalloMinuti:2, frasi:[], archivio:0}, w.barzellette || {});
      this.autoParole = Object.assign({attiva:false, regole:[]}, w.paroleChiave || {});
      this.autoListe = Object.assign({leggiSolo:true, rispondiSolo:true, etichette:['Realized'], numeri:[]}, w.liste || {});
    } catch(e){
      this.autoRisposta = {attiva:false, testo:'', soloPrimoMessaggio:true};
      this.autoPromemoria = {attiva:false, template:'', regole:[]};
      this.autoFuori = {attiva:false, testo:'', orari:{}, intervalloOre:12};
      this.autoFerie = {attiva:false, dal:'', al:'', testo:''};
      this.autoBarz = {attiva:false, intervalloMinuti:2, frasi:[], archivio:0};
      this.autoParole = {attiva:false, regole:[]};
      this.autoListe = {leggiSolo:true, rispondiSolo:true, etichette:['Realized'], numeri:[]};
    }
  },

  /* salva una sezione; se il server la rifiuta ricarica quella vera e ridisegna */
  async salvaSezione(sezione, valori, idPannello, disegna){
    const r = await API.post('/config', {whatsapp: {[sezione]: valori}});
    if(r.errore){
      avviso(r.errore, 'err');
      await this.caricaConfigAuto();
      const el = document.getElementById(idPannello);
      if(el) el.outerHTML = disegna.call(this);
      return false;
    }
    avviso('Salvato', 'ok');
    return true;
  },

  pannelloPromemoria(){
    const a = this.autoPromemoria || {};
    return `
      <div class="box blu" id="com-pannello-promemoria">
        <div class="tit">Promemoria appuntamenti su WhatsApp</div>
        <p style="margin-bottom:10px">Per gli impegni in Agenda con un <b>cliente collegato</b> e un
          numero WhatsApp. Metti quanti promemoria vuoi, ognuno con il suo orario e, se serve, il suo testo.</p>
        <label class="interruttore" style="margin-bottom:6px">
          <input type="checkbox" ${a.attiva?'checked':''}
            onchange="Comunicazioni.promemoriaCampo('attiva', this.checked)"><span>Attivo</span></label>
        ${(a.regole || []).map((r, i) => `
          <div class="com-regola">
            <label class="interruttore" title="Questo promemoria è attivo"><input type="checkbox"
              ${r.attiva?'checked':''} onchange="Comunicazioni.regolaCampo(${i}, 'attiva', this.checked)"><span>on</span></label>
            ${r.tipo === 'minuti_prima' ? `
              <input type="number" min="5" max="2880" step="5" value="${r.minuti || 60}" style="width:80px"
                onchange="Comunicazioni.regolaCampo(${i}, 'minuti', Number(this.value))">` : `
              <input type="number" min="1" max="14" value="${r.giorni || 1}" style="width:60px"
                onchange="Comunicazioni.regolaCampo(${i}, 'giorni', Number(this.value))">`}
            <select onchange="Comunicazioni.regolaCampo(${i}, 'tipo', this.value)">
              <option value="giorni_prima" ${r.tipo==='giorni_prima'?'selected':''}>giorni prima, alle</option>
              <option value="minuti_prima" ${r.tipo==='minuti_prima'?'selected':''}>minuti prima</option>
            </select>
            ${r.tipo === 'minuti_prima' ? '' : `<input type="time" value="${U.esc(r.ora || '18:00')}"
              onchange="Comunicazioni.regolaCampo(${i}, 'ora', this.value)">`}
            <input type="text" class="com-regola-testo" value="${U.esc(r.testo || '')}"
              placeholder="testo di questo promemoria (vuoto = testo generale)"
              onchange="Comunicazioni.regolaCampo(${i}, 'testo', this.value)">
            <button class="b fantasma piccolo" title="Togli" onclick="Comunicazioni.togliRegola(${i})">×</button>
          </div>`).join('')}
        <button class="b piccolo" style="margin-top:8px" onclick="Comunicazioni.aggiungiRegola()">+ Aggiungi promemoria</button>
        <label style="display:block;margin:12px 0 4px;font-size:12.5px;color:var(--tenue)">Testo generale —
          <code>{nome} {titolo} {tipo} {data} {ora} {luogo} {quando}</code> ({quando} = «domani», «tra 60 minuti»…)</label>
        <textarea style="width:100%;min-height:55px;font-size:13.5px;padding:8px 10px;border-radius:8px"
          onchange="Comunicazioni.promemoriaCampo('template', this.value)">${U.esc(a.template||'')}</textarea>
      </div>`;
  },

  promemoriaCampo(campo, valore){
    this.autoPromemoria[campo] = valore;
    return this.salvaSezione('promemoriaAppuntamenti', {[campo]: valore},
                             'com-pannello-promemoria', this.pannelloPromemoria);
  },

  async regolaCampo(i, campo, valore){
    const r = this.autoPromemoria.regole[i];
    r[campo] = valore;
    if(campo === 'tipo'){
      if(valore === 'minuti_prima') r.minuti = r.minuti || 60;
      else { r.giorni = r.giorni || 1; r.ora = r.ora || '18:00'; }
    }
    await this.salvaRegole(campo === 'tipo');
  },

  async salvaRegole(ridisegna){
    const ok = await this.salvaSezione('promemoriaAppuntamenti', {regole: this.autoPromemoria.regole},
                                       'com-pannello-promemoria', this.pannelloPromemoria);
    const el = document.getElementById('com-pannello-promemoria');
    if(ok && ridisegna && el) el.outerHTML = this.pannelloPromemoria();
  },

  aggiungiRegola(){
    this.autoPromemoria.regole.push({id: 'r' + Date.now().toString(36), attiva: true,
                                     tipo: 'minuti_prima', minuti: 30, testo: ''});
    this.salvaRegole(true);
  },

  togliRegola(i){
    if(!confirm('Togliere questo promemoria?')) return;
    this.autoPromemoria.regole.splice(i, 1);
    this.salvaRegole(true);
  },

  pannelloFuoriOrario(){
    const a = this.autoFuori || {};
    const giorni = [['0','Lunedì'],['1','Martedì'],['2','Mercoledì'],['3','Giovedì'],
                    ['4','Venerdì'],['5','Sabato'],['6','Domenica']];
    const fasce = f => (f || []).map(x => x[0] + '-' + x[1]).join(', ');
    return `
      <div class="box blu" id="com-pannello-fuori">
        <div class="tit">Fuori orario d’ufficio</div>
        <p style="margin-bottom:10px">Se un messaggio arriva fuori da questi orari parte questo testo, al
          posto del saluto. Allo stesso contatto non si ripete prima dell’intervallo scelto.
          <code>{riapertura}</code> diventa, per esempio, «lunedì alle 09:30».</p>
        <label class="interruttore" style="margin-bottom:10px"><input type="checkbox" ${a.attiva?'checked':''}
          onchange="Comunicazioni.fuoriCampo('attiva', this.checked)"><span>Attivo</span></label>
        <div class="com-orari">
          ${giorni.map(([k, nome]) => `<label>${nome}</label>
            <input type="text" value="${U.esc(fasce((a.orari || {})[k]))}" placeholder="chiuso"
              onchange="Comunicazioni.fuoriOrari('${k}', this.value)">`).join('')}
        </div>
        <p class="cap-nota" style="margin:4px 0 10px">Fasce separate da virgola, es.
          <code>09:30-13:30, 15:00-18:00</code>. Vuoto = chiuso tutto il giorno.</p>
        <label style="font-size:12.5px;color:var(--tenue)">Non ripetere allo stesso contatto prima di
          <input type="number" min="1" max="168" value="${a.intervalloOre || 12}" style="width:70px"
            onchange="Comunicazioni.fuoriCampo('intervalloOre', Number(this.value))"> ore</label>
        <textarea style="width:100%;min-height:55px;font-size:13.5px;padding:8px 10px;border-radius:8px;margin-top:8px"
          onchange="Comunicazioni.fuoriCampo('testo', this.value)">${U.esc(a.testo||'')}</textarea>
      </div>`;
  },

  fuoriCampo(campo, valore){
    this.autoFuori[campo] = valore;
    return this.salvaSezione('fuoriOrario', {[campo]: valore}, 'com-pannello-fuori', this.pannelloFuoriOrario);
  },

  fuoriOrari(giorno, testo){
    const fasce = [];
    for(const pezzo of testo.split(',').map(s => s.trim()).filter(Boolean)){
      const m = pezzo.match(/^(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})$/);
      if(!m) return avviso('Fascia non valida: «' + pezzo + '». Scrivi per esempio 09:30-13:30', 'err');
      fasce.push([m[1].padStart(2, '0') + ':' + m[2], m[3].padStart(2, '0') + ':' + m[4]]);
    }
    return this.fuoriCampo('orari', Object.assign({}, this.autoFuori.orari, {[giorno]: fasce}));
  },

  pannelloFerie(){
    const a = this.autoFerie || {};
    return `
      <div class="box blu" id="com-pannello-ferie">
        <div class="tit">Ferie o non raggiungibile</div>
        <p style="margin-bottom:10px">Nel periodo indicato risponde questo testo, una sola volta per
          contatto, e vince su fuori orario e saluto. Segnaposto: <code>{dal} {al} {rientro}</code>.</p>
        <label class="interruttore" style="margin-bottom:10px"><input type="checkbox" ${a.attiva?'checked':''}
          onchange="Comunicazioni.ferieCampo('attiva', this.checked)"><span>Attivo</span></label>
        <div style="display:flex;gap:14px;flex-wrap:wrap;margin-bottom:8px;font-size:13px">
          <label>Dal <input type="date" value="${U.esc(a.dal||'')}" onchange="Comunicazioni.ferieCampo('dal', this.value)"></label>
          <label>Al <input type="date" value="${U.esc(a.al||'')}" onchange="Comunicazioni.ferieCampo('al', this.value)"></label>
        </div>
        <textarea style="width:100%;min-height:55px;font-size:13.5px;padding:8px 10px;border-radius:8px"
          onchange="Comunicazioni.ferieCampo('testo', this.value)">${U.esc(a.testo||'')}</textarea>
      </div>`;
  },

  ferieCampo(campo, valore){
    this.autoFerie[campo] = valore;
    if(campo === 'attiva' && valore && (!this.autoFerie.dal || !this.autoFerie.al))
      avviso('Indica anche le date: senza, il messaggio ferie non parte', 'err');
    return this.salvaSezione('ferie', {[campo]: valore}, 'com-pannello-ferie', this.pannelloFerie);
  },

  pannelloBarzellette(){
    const a = this.autoBarz || {};
    return `
      <div class="box blu" id="com-pannello-barz">
        <div class="tit">🙂 Barzelletta a richiesta <span style="font-weight:normal;
          font-size:12px;color:var(--tenue)">— funzione segreta</span></div>
        <p style="margin-bottom:10px">Quando qualcuno scrive <code>raccontami una barzelletta</code>
          parte una battuta presa a caso dall'archivio (${a.archivio || 0} in memoria).
          Vince su ferie e fuori orario: se la chiedono, si risponde.
          Si accende e si spegne come i messaggi di assenza.</p>
        <label class="interruttore" style="margin-bottom:10px">
          <input type="checkbox" ${a.attiva?'checked':''}
            onchange="Comunicazioni.barzCampo('attiva', this.checked)"><span>Attivo</span></label>
        <label style="font-size:12.5px;color:var(--tenue);display:block">Allo stesso contatto non più di una ogni
          <input type="number" min="1" max="120" value="${a.intervalloMinuti || 2}" style="width:70px"
            onchange="Comunicazioni.barzCampo('intervalloMinuti', Number(this.value))"> minuti</label>
        <label style="font-size:12.5px;color:var(--tenue);display:block;margin-top:10px">
          Frasi che fanno partire la barzelletta — una per riga</label>
        <textarea style="width:100%;min-height:72px;font-size:13.5px;padding:8px 10px;
          border-radius:8px;margin-top:4px" placeholder="raccontami una barzelletta"
          onchange="Comunicazioni.barzFrasi(this.value)">${U.esc((a.frasi || []).join('\n'))}</textarea>
        <p class="cap-nota" style="margin-top:6px">Il confronto ignora maiuscole, accenti,
          punteggiatura ed emoji, e trova la frase anche dentro un messaggio più lungo.
          Almeno 6 caratteri per frase, altrimenti partirebbe su quasi ogni messaggio.
          L'archivio delle battute si allunga da <code>dati/barzellette.json</code>.</p>
      </div>`;
  },

  barzCampo(campo, valore){
    return this.salvaSezione('barzellette', {[campo]: valore}, 'com-pannello-barz', this.pannelloBarzellette);
  },

  async barzFrasi(testo){
    const frasi = testo.split('\n').map(f => f.trim()).filter(Boolean);
    if(!frasi.length){ avviso('Serve almeno una frase di attivazione', 'err');
      await this.caricaConfigAuto(); return false; }
    const ok = await this.salvaSezione('barzellette', {frasi}, 'com-pannello-barz', this.pannelloBarzellette);
    if(ok) this.autoBarz.frasi = frasi;
    return ok;
  },

  /* v2.44.0 — il numero è anche privato: leggere e rispondere solo alle liste scelte.
     Le liste sono le etichette di WhatsApp Business (es. «Realized»), più i numeri scritti a mano. */
  pannelloListe(){
    const a = this.autoListe || {etichette:[], numeri:[]};
    setTimeout(() => this.caricaEtichette(), 0);
    return `
      <div class="box blu" id="com-pannello-liste">
        <div class="tit">Liste: chi legge e a chi risponde VinS</div>
        <p style="margin-bottom:10px">Il numero è anche privato. Con <b>Leggi solo le liste</b> acceso, in VinS entrano
          solo le chat con le etichette scelte qui sotto (dall'app WhatsApp Business) o con i numeri dell'elenco: le altre
          non vengono nemmeno salvate. Chi scrive la frase del QR stampato entra comunque.</p>
        <label class="interruttore" style="margin-bottom:6px"><input type="checkbox" ${a.leggiSolo ? 'checked' : ''}
          onchange="Comunicazioni.listeCampo('leggiSolo', this.checked)"><span>Leggi solo le liste</span></label>
        <label class="interruttore" style="margin-bottom:10px"><input type="checkbox" ${a.rispondiSolo ? 'checked' : ''}
          onchange="Comunicazioni.listeCampo('rispondiSolo', this.checked)"><span>Risposte automatiche solo alle liste</span></label>
        <label style="font-size:12.5px;display:block">Etichette (separate da virgola)</label>
        <input value="${U.esc((a.etichette || []).join(', '))}" style="width:100%"
          onchange="Comunicazioni.listeCampo('etichette', this.value.split(',').map(x => x.trim()).filter(Boolean))">
        <div id="com-liste-etichette" class="cap-nota" style="margin-top:6px">Carico le etichette viste dal telefono…</div>
        <label style="font-size:12.5px;display:block;margin-top:10px">Numeri in più, uno per riga (anche senza +39)</label>
        <textarea style="width:100%;min-height:55px;font-size:13.5px;padding:8px 10px;border-radius:8px"
          onchange="Comunicazioni.listeCampo('numeri', this.value.split(/\\n/).map(x => x.trim()).filter(Boolean))">${U.esc((a.numeri || []).join('\n'))}</textarea>
      </div>`;
  },

  async caricaEtichette(){
    const el = document.getElementById('com-liste-etichette'); if(!el) return;
    let d; try { d = await API.get('/whatsapp/etichette'); } catch(e){ d = {etichette:[]}; }
    const scelte = new Set(((this.autoListe || {}).etichette || []).map(x => x.toLowerCase()));
    el.innerHTML = (d.etichette || []).length
      ? 'Etichette sul telefono: ' + d.etichette.map(e => `<b style="${scelte.has(e.nome.toLowerCase()) ? '' : 'font-weight:normal'}">${U.esc(e.nome)}</b> (${e.chat} chat)`).join(' · ')
        + ` · <a href="#" onclick="Comunicazioni.rileggiEtichette();return false">rileggi dal telefono</a>`
      : `Nessuna etichetta ricevuta ancora dal telefono. <a href="#" onclick="Comunicazioni.rileggiEtichette();return false">Chiedile ora</a>
         (serve il numero collegato). Finché non arrivano, con «Leggi solo le liste» acceso entrano solo i numeri dell'elenco.`;
  },

  async rileggiEtichette(){
    const r = await API.post('/whatsapp/etichette/aggiorna', {});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Etichette richieste al telefono: tra qualche secondo compaiono qui', 'ok');
    setTimeout(() => this.caricaEtichette(), 6000);
  },

  async listeCampo(campo, valore){
    if(campo === 'leggiSolo' && valore && !confirm('Da adesso VinS salva solo le chat delle liste scelte. Le altre chat del numero restano solo sul telefono. Confermi?'))
      { const el = document.getElementById('com-pannello-liste'); if(el) el.outerHTML = this.pannelloListe(); return; }
    this.autoListe[campo] = valore;
    const ok = await this.salvaSezione('liste', {[campo]: valore}, 'com-pannello-liste', this.pannelloListe);
    if(ok && campo === 'etichette') this.caricaEtichette();
    return ok;
  },

  /* v2.42.0 — risposte a parole chiave: «appuntamento», «urgente», «calendario», «problema»...
     Testi FISSI scelti da Vincenzo; «Avvisami» manda anche un avviso sul telefono (Telegram). */
  pannelloParoleChiave(){
    const a = this.autoParole || {attiva:false, regole:[]};
    const righe = (a.regole || []).map((r, i) => `
      <div style="border:1px solid #d9e1ef;border-radius:10px;padding:10px;margin-top:10px;background:#fff">
        <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
          <input value="${U.esc(r.nome || '')}" style="font-weight:700;width:160px"
            onchange="Comunicazioni.parolaCampo(${i}, 'nome', this.value)">
          <label class="interruttore"><input type="checkbox" ${r.attiva !== false ? 'checked' : ''}
            onchange="Comunicazioni.parolaCampo(${i}, 'attiva', this.checked)"><span>Accesa</span></label>
          <label class="interruttore"><input type="checkbox" ${r.avvisa ? 'checked' : ''}
            onchange="Comunicazioni.parolaCampo(${i}, 'avvisa', this.checked)"><span>Avvisami sul telefono</span></label>
          <label style="font-size:12.5px">una volta ogni <input type="number" min="1" max="168" value="${r.intervalloOre || 12}"
            style="width:60px" onchange="Comunicazioni.parolaCampo(${i}, 'intervalloOre', Number(this.value))"> ore per contatto</label>
          <button class="b piccolo" style="margin-left:auto" onclick="Comunicazioni.parolaTogli(${i})">Togli</button>
        </div>
        <label style="font-size:12.5px;display:block;margin-top:8px">Parole chiave, separate da virgola</label>
        <input value="${U.esc((r.parole || []).join(', '))}" style="width:100%"
          onchange="Comunicazioni.parolaCampo(${i}, 'parole', this.value.split(',').map(x => x.trim()).filter(Boolean))">
        <label style="font-size:12.5px;display:block;margin-top:8px">Risposta</label>
        <textarea style="width:100%;min-height:55px;font-size:13.5px;padding:8px 10px;border-radius:8px"
          onchange="Comunicazioni.parolaCampo(${i}, 'testo', this.value)">${U.esc(r.testo || '')}</textarea>
      </div>`).join('');
    return `
      <div class="box blu" id="com-pannello-parole">
        <div class="tit">Risposte a parole chiave</div>
        <p style="margin-bottom:10px">Quando un messaggio contiene una di queste parole parte subito la risposta
          scritta qui, una volta per contatto nell'intervallo scelto. Vale la prima regola dall'alto.
          In ferie parte il messaggio di ferie, ma l'avviso sul telefono arriva lo stesso.
          Parole intere: <code>problema</code> non scatta su «problematica»; con <code>*</code> vale l'inizio
          (<code>prenot*</code> = prenotare, prenotazione). Segnaposto: <code>{riapertura}</code>.</p>
        <label class="interruttore"><input type="checkbox" ${a.attiva ? 'checked' : ''}
          onchange="Comunicazioni.paroleAttiva(this.checked)"><span>Attive</span></label>
        ${righe}
        <div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap;align-items:center">
          <button class="b piccolo" onclick="Comunicazioni.parolaNuova()">+ Nuova regola</button>
          <input id="com-parole-prova" placeholder="Prova un messaggio…" style="flex:1;min-width:180px">
          <button class="b piccolo" onclick="Comunicazioni.paroleProva()">Prova</button>
        </div>
        <p class="cap-nota" id="com-parole-esito" style="margin-top:6px"></p>
      </div>`;
  },

  paroleSalva(valori){
    return this.salvaSezione('paroleChiave', valori, 'com-pannello-parole', this.pannelloParoleChiave);
  },

  paroleAttiva(v){
    if(v && !(this.autoParole.regole || []).some(r => r.attiva !== false))
      avviso('Nessuna regola accesa: non partirà nessuna risposta', 'err');
    this.autoParole.attiva = v;
    return this.paroleSalva({attiva: v});
  },

  parolaCampo(i, campo, valore){
    const regole = (this.autoParole.regole || []).map(r => Object.assign({}, r));
    regole[i][campo] = valore;
    this.autoParole.regole = regole;
    return this.paroleSalva({regole});
  },

  async parolaNuova(){
    const regole = (this.autoParole.regole || []).slice();
    regole.push({id: 'r' + Date.now().toString(36), nome: 'Nuova regola', attiva: false, avvisa: false,
                 intervalloOre: 12, parole: [], testo: ''});
    this.autoParole.regole = regole;
    if(await this.paroleSalva({regole})){
      const el = document.getElementById('com-pannello-parole');
      if(el) el.outerHTML = this.pannelloParoleChiave();
    }
  },

  async parolaTogli(i){
    const r = (this.autoParole.regole || [])[i];
    if(!r || !confirm('Togliere la regola «' + (r.nome || '') + '»?')) return;
    const regole = this.autoParole.regole.filter((_, j) => j !== i);
    this.autoParole.regole = regole;
    if(await this.paroleSalva({regole})){
      const el = document.getElementById('com-pannello-parole');
      if(el) el.outerHTML = this.pannelloParoleChiave();
    }
  },

  async paroleProva(){
    const t = (document.getElementById('com-parole-prova') || {}).value || '';
    const el = document.getElementById('com-parole-esito');
    if(!t.trim() || !el) return;
    const r = await API.post('/wa/prova-parole-chiave', {testo: t});
    el.textContent = r.regola ? ('Scatta «' + r.regola + '»' + (r.avvisa ? ' con avviso sul telefono' : '') + ': ' + r.testo)
                              : 'Nessuna regola scatta per questo messaggio.';
  },

  pannelloRispostaAutomatica(){
    const a = this.autoRisposta || {};
    return `
      <div class="box blu">
        <div class="tit">Saluto automatico su WhatsApp</div>
        <p style="margin-bottom:10px">Un testo fisso, deciso da te, inviato subito al posto
          tuo quando arriva un messaggio nuovo — diverso dalla bozza, che invece resta
          sempre da rivedere e inviare a mano.</p>
        <label class="interruttore" style="margin-bottom:10px">
          <input type="checkbox" ${a.attiva?'checked':''}
            onchange="Comunicazioni.salvaAuto('attiva', this.checked)">
          <span>Attivo</span></label>
        <textarea id="com-auto-testo" style="width:100%;min-height:60px;font-size:13.5px;
          padding:8px 10px;border-radius:8px;margin-bottom:8px"
          onchange="Comunicazioni.salvaAuto('testo', this.value)">${U.esc(a.testo||'')}</textarea>
        <label class="interruttore">
          <input type="checkbox" ${a.soloPrimoMessaggio?'checked':''}
            onchange="Comunicazioni.salvaAuto('soloPrimoMessaggio', this.checked)">
          <span>Solo al primo messaggio di ogni contatto</span></label>
      </div>`;
  },

  async salvaAuto(campo, valore){
    this.autoRisposta[campo] = valore;
    await API.post('/config', {whatsapp: {rispostaAutomatica: {[campo]: valore}}});
    avviso('Salvato', 'ok');
  },

  filtra(v){
    this.filtro = v;
    document.getElementById('com-lista').innerHTML = this.listaConversazioni();
    document.getElementById('com-sezioni').innerHTML = this.tabSezioni();
  },

  /* ---------- v3.6.0 — due sezioni: 📥 In entrata e 📤 In uscita (WhatsApp e mail), più le conversazioni ---------- */
  righeMessaggi(dir){
    const out = [];
    for(const c of this.conversazioni){
      if(this.filtro !== 'tutti' && c.canale !== this.filtro) continue;
      for(const m of c.messaggi || []){
        if((m.da === 'io') === (dir === 'uscita')) out.push({c, m});
      }
    }
    return out.sort((a, b) => String(b.m.quando || '').localeCompare(String(a.m.quando || '')));
  },

  tabSezioni(){
    const nonLetti = this.righeMessaggi('entrata').filter(x => !x.m.letto).length;
    const setteGiorni = new Date(Date.now() - 7*86400000).toISOString().slice(0, 10);
    const usciti7 = this.righeMessaggi('uscita').filter(x => String(x.m.quando || '') >= setteGiorni).length;
    const t = (k, etich, extra) => `<button class="com-sez ${this.sezione === k ? 'att' : ''}"
        onclick="Comunicazioni.cambiaSezione('${k}')">${etich}${extra ? ' <span class="com-sez-n">' + extra + '</span>' : ''}</button>`;
    return t('entrata', '📥 In entrata', nonLetti ? nonLetti + ' da leggere' : '') +
           t('uscita', '📤 In uscita', usciti7 ? usciti7 + ' in 7 giorni' : '') +
           t('conversazioni', '💬 Conversazioni', '');
  },

  cambiaSezione(s){
    this.sezione = s;
    if(s !== 'conversazioni') this.vistaLista = 'contatti';
    const sel = document.getElementById('com-vista-sel');
    if(sel){ sel.hidden = s !== 'conversazioni'; sel.value = 'contatti'; }
    document.getElementById('com-sezioni').innerHTML = this.tabSezioni();
    document.getElementById('com-lista').innerHTML = this.listaConversazioni();
  },

  giornoEtichetta(g){
    const d = new Date(g + 'T12:00:00');
    if(isNaN(d)) return g;
    const oggi = new Date().toISOString().slice(0, 10), ieri = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
    return g === oggi ? 'Oggi' : g === ieri ? 'Ieri' :
      d.toLocaleDateString('it-IT', {weekday:'long', day:'numeric', month:'long'});
  },

  listaMessaggi(dir){
    const righe = this.righeMessaggi(dir).slice(0, 400);
    if(!righe.length) return '<div class="vuoto-msg">' + (dir === 'uscita' ? 'Nessun messaggio inviato.' : 'Nessun messaggio ricevuto.') + '</div>';
    let giorno = '', html = '';
    for(const {c, m} of righe){
      const g = String(m.quando || '').slice(0, 10);
      if(g !== giorno){ giorno = g; html += '<div class="com-giorno">' + U.esc(this.giornoEtichetta(g)) + '</div>'; }
      const ora = String(m.quando || '').slice(11, 16);
      const etich = dir === 'uscita' ? (m.automatico ? '🤖 automatico' : m.inviatoDa === 'vins' ? '💻 da VinS' :
                    m.inviatoDa === 'telefono' ? '✍️ a mano' : m.inviatoDa === 'gmail' ? '✍️ da Gmail' : '') :
                    (m.storico ? 'recuperato' : '');
      html += `
        <div class="com-voce ${this.aperta === c.id ? 'att' : ''} ${dir === 'entrata' && !m.letto ? 'com-nuovo' : ''}" onclick="Comunicazioni.apri('${c.id}')">
          <div class="com-voce-testa">
            <span class="com-canale">${c.canale === 'whatsapp' ? '📱' : '✉️'}</span>
            <b>${dir === 'uscita' ? '→ ' : ''}${U.esc(c.nomeContatto)}</b>
            <span class="com-ora">${U.esc(ora)}</span>
          </div>
          ${m.oggetto ? '<div class="com-anteprima"><b>' + U.esc(m.oggetto.slice(0, 80)) + '</b></div>' : ''}
          <div class="com-anteprima">${U.esc(String(m.testo || '').slice(0, 110))}</div>
          <div class="com-meta">
            ${etich ? '<span>' + etich + '</span>' : ''}
            ${c.interno ? '<span>interno</span>' : ''}
            ${dir === 'entrata' && !m.letto ? '<span class="com-non-letti">da leggere</span>' : ''}
          </div>
        </div>`;
    }
    return html;
  },

  async aggiornaOra(bt){
    if(bt){ bt.disabled = true; bt.textContent = '↻ Aggiorno WhatsApp e mail…'; }
    const [w, e] = await Promise.all([API.post('/whatsapp/sincronizza', {}), API.post('/email/sincronizza', {})]);
    const pezzo = (nome, r) => r.errore ? nome + ': ' + r.errore :
      nome + ': ' + (r.ricevuti || 0) + ' ricevuti, ' + (r.inviati || 0) + ' inviati';
    avviso(pezzo('WhatsApp', w || {}) + ' · ' + pezzo('Mail', e || {}), (w || {}).errore || (e || {}).errore ? 'err' : 'ok');
    await this.render().then(html => { document.getElementById('contenuto').innerHTML = html; });
  },

  listaConversazioni(){
    if(this.sezione === 'entrata' || this.sezione === 'uscita') return this.listaMessaggi(this.sezione);
    if(this.vistaLista === 'libreria') return this.listaLibreria();
    const voci = this.conversazioni.filter(c => this.filtro === 'tutti' || c.canale === this.filtro);
    if(!voci.length) return '<div class="vuoto-msg">Nessuna conversazione ancora.</div>';
    return voci.map(c => {
      const ultimo = c.messaggi[c.messaggi.length - 1] || {};
      const cl = (c.classificazione || {});
      const nLette = c.messaggi.filter(m => m.da === 'cliente' && !m.letto).length;
      const bozzeAperte = (c.bozzeRisposta || []).filter(b => b.stato === 'in_attesa').length;
      return `
        <div class="com-voce ${this.aperta===c.id?'att':''}" onclick="Comunicazioni.apri('${c.id}')">
          <div class="com-voce-testa">
            <span class="com-canale">${c.canale === 'whatsapp' ? '📱' : '✉️'}</span>
            <b>${U.esc(c.nomeContatto)}</b>
            ${cl.urgenza ? `<span class="com-q" style="background:${Q_COLORE[cl.urgenza]||'#999'}">${cl.urgenza}</span>` : ''}
          </div>
          <div class="com-anteprima">${U.esc((ultimo.testo||'').slice(0,90))}</div>
          <div class="com-meta">
            ${cl.tipo ? '<span>' + (TIPO_ETICHETTA[cl.tipo]||cl.tipo) + '</span>' : ''}
            ${bozzeAperte ? '<span class="com-bozza-tag">bozza pronta</span>' : ''}
            ${nLette ? '<span class="com-non-letti">' + nLette + '</span>' : ''}
          </div>
        </div>`;
    }).join('');
  },

  apri(id){
    this.aperta = id; this.clienteAperto = null;
    this.testoModifica = '';
    document.getElementById('com-lista').innerHTML = this.listaConversazioni();
    document.getElementById('com-dettaglio').innerHTML = this.dettaglio();
  },

  apriCliente(clienteId){
    this.clienteAperto = clienteId; this.aperta = null;
    document.getElementById('com-lista').innerHTML = this.listaConversazioni();
    document.getElementById('com-dettaglio').innerHTML = this.dettaglio();
  },

  /* Libreria: una scheda per cliente con tutti i canali usati, invece della
     vista piatta per contatto — per rivedere in un colpo solo tutta la storia
     con un cliente, anche se ha scritto sia su WhatsApp che via email. */
  listaLibreria(){
    const l = this.libreria || {clienti:[], nonRiconosciuti:[]};
    if(!l.clienti.length && !l.nonRiconosciuti.length)
      return '<div class="vuoto-msg">Nessuna conversazione ancora.</div>';
    const righeClienti = l.clienti.map(s => `
      <div class="com-voce ${this.clienteAperto===s.clienteId?'att':''}"
        onclick="Comunicazioni.apriCliente('${s.clienteId}')">
        <div class="com-voce-testa"><b>${U.esc(s.nome)}</b></div>
        <div class="com-anteprima">${s.canali.map(c => c==='whatsapp'?'📱':'✉️').join(' ')}
          ${s.totaleMessaggi} messaggi complessivi</div>
      </div>`).join('');
    const righeSconosciuti = l.nonRiconosciuti.length ? `
      <div class="cap-nota" style="padding:8px 4px">Contatti non collegati a nessun cliente
        (${l.nonRiconosciuti.length}) — collegali dalla scheda cliente per vederli qui.</div>` : '';
    return righeClienti + righeSconosciuti;
  },

  dettaglioCliente(){
    const s = (this.libreria.clienti || []).find(x => x.clienteId === this.clienteAperto);
    if(!s) return '<div class="vuoto-msg">Cliente non trovato.</div>';
    const conv = this.conversazioni.filter(c => s.conversazioni.includes(c.id));
    const messaggi = [];
    conv.forEach(c => c.messaggi.forEach(m => messaggi.push(Object.assign({canale: c.canale}, m))));
    messaggi.sort((a,b) => (a.quando||'').localeCompare(b.quando||''));
    return `
      <div class="com-testa-dett"><b>${U.esc(s.nome)}</b>
        <span style="color:var(--tenue);font-size:12.5px">Libreria — ${messaggi.length} messaggi,
          ${conv.length} conversazione/i</span></div>
      <div class="com-messaggi" style="max-height:60vh">
        ${messaggi.map(m => `
          <div class="com-msg ${m.da==='io'?'io':''}">
            <div style="font-size:10.5px;opacity:.7">${m.canale==='whatsapp'?'📱':'✉️'}
              ${this.origineMsg(m)}</div>
            <div>${U.esc(m.testo)}</div>
            <div class="com-quando">${U.esc((m.quando||'').replace('T',' ').slice(0,16))}</div>
          </div>`).join('')}
      </div>`;
  },

  dettaglio(){
    if(this.clienteAperto) return this.dettaglioCliente();
    const c = this.conversazioni.find(x => x.id === this.aperta);
    if(!c) return '<div class="vuoto-msg">Seleziona una conversazione dalla lista.</div>';
    const bozza = (c.bozzeRisposta || []).slice().reverse().find(b => b.stato === 'in_attesa');
    const testoBozza = this.testoModifica || (bozza ? bozza.testo : '');
    const indiceBozza = bozza ? c.bozzeRisposta.lastIndexOf(bozza) : -1;

    return `
      <div class="com-testa-dett">
        <b>${U.esc(c.nomeContatto)}</b>
        <span style="color:var(--tenue);font-size:12.5px">${U.esc(c.contatto)}
          · ${c.canale === 'whatsapp' ? 'WhatsApp' : 'Email'}</span>
      </div>
      <div class="com-messaggi">
        ${c.messaggi.map(m => `
          <div class="com-msg ${m.da === 'io' ? 'io' : ''}">
            ${m.da === 'io' && this.origineMsg(m) ? '<div style="font-size:10.5px;opacity:.7">' + this.origineMsg(m).replace(/^ · /, '') + '</div>' : ''}
            ${m.oggetto ? '<div class="com-oggetto">' + U.esc(m.oggetto) + '</div>' : ''}
            <div>${U.esc(m.testo)}</div>
            <div class="com-quando">${U.esc((m.quando||'').replace('T',' ').slice(0,16))}</div>
          </div>`).join('')}
      </div>
      ${bozza ? `
      <div class="com-bozza">
        <div class="com-bozza-tit">Bozza di risposta — non ancora inviata</div>
        <textarea id="com-testo-bozza" oninput="Comunicazioni.testoModifica=this.value">${U.esc(testoBozza)}</textarea>
        <div class="azioni">
          <button class="b primario" ${this.inCorso?'disabled':''}
            onclick="Comunicazioni.invia('${c.id}', ${indiceBozza})">Invia ora</button>
          <button class="b fantasma" onclick="Comunicazioni.scartaBozza('${c.id}', ${indiceBozza})">Scarta bozza</button>
        </div>
        <p class="cap-nota">${c.canale === 'email' ?
          'Per email la bozza è già salvata anche dentro Gmail: puoi anche aprirla e inviarla da lì.' :
          'Su WhatsApp l’invio avviene da qui, tramite il numero di lavoro collegato.'}</p>
      </div>` : '<div class="cap-nota" style="margin-top:12px">Nessuna bozza in attesa per questa conversazione.</div>'}
    `;
  },

  async invia(convId, indiceBozza){
    const c = this.conversazioni.find(x => x.id === convId);
    const testo = (this.testoModifica || document.getElementById('com-testo-bozza').value || '').trim();
    if(!testo) return avviso('La bozza è vuota', 'err');
    if(c.canale === 'email')
      return avviso('Per email apri la bozza già pronta in Gmail e invia da lì.', 'err');
    if(!confirm('Inviare questo messaggio a ' + c.nomeContatto + ' su WhatsApp?')) return;
    this.inCorso = true;
    const r = await API.post('/whatsapp/invia', {conversazioneId: convId, testo, bozzaIndice: indiceBozza});
    this.inCorso = false;
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Messaggio inviato', 'ok');
    this.testoModifica = '';
    await this.carica();
    this.apri(convId);
  },

  scartaBozza(convId, indiceBozza){
    const c = this.conversazioni.find(x => x.id === convId);
    if(indiceBozza >= 0 && c) c.bozzeRisposta[indiceBozza].stato = 'scartata';
    this.testoModifica = '';
    this.apri(convId);
  },

  async sincronizzaWa(){
    const r = await API.post('/whatsapp/sincronizza', {});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.nuovi ? (r.ricevuti || 0) + ' ricevuti, ' + (r.inviati || 0) + ' inviati' : 'Nessun messaggio nuovo', 'ok');
    await this.render().then(html => { document.getElementById('contenuto').innerHTML = html; });
  },

  async sincronizzaEmail(){
    const r = await API.post('/email/sincronizza', {});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.nuovi ? (r.ricevuti || 0) + ' ricevute, ' + (r.inviati || 0) + ' inviate' : 'Nessuna email nuova', 'ok');
    await this.render().then(html => { document.getElementById('contenuto').innerHTML = html; });
  }
};
