/* Guide interattive — tutorial che si sovrappongono alla dashboard.
   Il resto dello schermo si scurisce, resta illuminato solo l'elemento di cui si parla;
   un fumetto spiega cosa fare. Tre tipi di passo:
     leggi  → si va avanti con «Avanti»
     clic   → la guida aspetta che tu clicchi l'elemento illuminato
     scrivi → la guida aspetta che tu scriva nel campo illuminato
   Le guide non salvano mai dati: nei moduli si chiude sempre senza salvare. */

const Tour = {
  guida:null, id:'', i:0, el:null, fatto:false, _via:[],
  CHIAVE:'guida-tc-tour-fatti',

  /* ------------------------------------------------------------ le guide */
  GUIDE:{   // v2.49.2 (20/12/2026): guide riscritte per Realized PA; v2.52.0: testi allineati al menu attuale
    primi:{titolo:'Primi passi', durata:'1 minuto', pagina:'', passi:[
      {sel:'.brand', titolo:'VinS Realized', testo:'Questo è <b>VinS</b>, lo strumento di lavoro di Realized PA: i Comuni, l’energia elettrica delle loro utenze, le gare, l’agenda e i messaggi in un posto solo.'},
      {sel:'#menu', titolo:'Il menu', testo:'<b>Oggi</b> (la giornata e l’agenda), <b>Comuni</b> (mappa ed elenco, Percorso), <b>Energia</b> (fatture, confronto offerte), <b>Messaggi</b>, <b>Libreria atti</b>, <b>Radar gare</b>, <b>Excel dei Comuni</b>, <b>Sapere</b> (mansionario, Chiedi e normativa, materiali) e <b>Impostazioni</b>. Sotto ogni voce compaiono le sue pagine; le pagine parenti sono schede in alto.'},
      {sel:'#q', titolo:'Cerca uno strumento', testo:'Scrivi cosa vuoi fare («confronto offerte», «scadenze Consip», «giro dei Comuni») e VinS ti dice dove andare. Trova anche le pagine che non sono nel menu.'},
      {sel:'#versione', titolo:'La versione e le novità', testo:'Un clic sul numero apre lo <b>storico</b> con cosa è cambiato.'},
      {sel:'#wa-switch', titolo:'WhatsApp e mail', testo:'Pallino <b>verde</b>: collegato. <b>Giallo</b>: da collegare. Si aprono con un clic.'},
      {sel:'#piu-bolla', facoltativo:true, titolo:'＋ Le funzioni veloci', testo:'Il tasto ＋ in basso a destra: agente, attività, nota vocale, calendario, VgdV.'},
      {sel:'#aiuto-sez', titolo:'❓ Aiuto della pagina', testo:'Su ogni pagina la guida: a cosa serve e come si usa.'}
    ]},

    comuni:{titolo:'I Comuni: mappa, elenco e giro', durata:'2 minuti', pagina:'mappacomuni', passi:[
      {vista:'mappacomuni', intro:true, titolo:'La mappa dei Comuni', testo:'Ogni pallino è un Comune: colore e dimensione dicono punteggio, come compra l’energia e a che punto sei. I filtri regione e provincia valgono anche per l’elenco.'},
      {intro:true, titolo:'Clic su un Comune', testo:'Si apre la scheda: dati, ultima azione, note, e i <b>Vicini</b> per costruire il <b>giro della giornata</b>.'},
      {vista:'rubricacomuni', intro:true, titolo:'L’elenco dei Comuni', testo:'Provincia → Comune → organi e uffici → persone: sindaco, giunta, ragioneria, ufficio tecnico, con i recapiti trovati nelle fonti.'},
      {vista:'comunimese', intro:true, titolo:'Comuni del mese', testo:'I Comuni da sentire questo mese, con l’esito da segnare dopo la chiamata.'}
    ]},

    energia:{titolo:'Energia', durata:'1 minuto', pagina:'energia', passi:[
      {vista:'energia', intro:true, titolo:'Gli strumenti dell’energia', testo:'<b>Fatture e confronto offerte</b>: carichi le bollette del Comune, VinS estrae POD e consumi, crea il modulo EE e confronta le offerte. <b>Radar gare</b>: avvisi, adesioni Consip e scadenze dei contratti. <b>Moduli fornitori</b>: compilazione dei moduli per il Comune.'},
      {intro:true, titolo:'Mai cifre di risparmio', testo:'Nei testi per i Comuni non si promettono cifre di risparmio: il confronto mostra i dati, la decisione resta all’ente.'}
    ]},

    agenda:{titolo:'Agenda e appuntamenti', durata:'1 minuto', pagina:'agenda', passi:[
      {vista:'agenda', intro:true, titolo:'L’agenda', testo:'Impegni con i Comuni, telefonate, scadenze. Collega sempre il Comune o il referente all’impegno: così promemoria e recap si preparano da soli.'},
      {intro:true, titolo:'Dopo l’incontro', testo:'VinS propone il prossimo passo: raccolta delle bollette, confronto offerte, nuovo incontro, contatti di altri Comuni, restare in contatto.'}
    ]},


    toni:{titolo:'Il tono dei messaggi', durata:'1 minuto', pagina:'comunicazioni', passi:[
      {vista:'comunicazioni', sel:'.tono-barra', facoltativo:true, titolo:'Quattro registri', testo:'Sopra ogni messaggio: <b>🎩 Formale tecnico</b> (Lei, titolo e cognome) · <b>🤝 Cordiale</b> (Lei, caldo) · <b>👋 Tu, per nome</b> · <b>🍻 Amico stretto</b>. Un tocco riscrive il testo cambiando solo il registro.'},
      {intro:true, titolo:'Il tono giusto per ogni referente', testo:'Con un sindaco o un responsabile di servizio usa di solito <b>🎩 Formale tecnico</b>; con un tecnico che conosci bene puoi passare a <b>🤝 Cordiale</b>. Date, importi, indirizzi e firma non cambiano; ai Comuni nulla parte senza il tuo ok.'}
    ]},

    vgdv:{titolo:'L’assistente VgdV', durata:'1 minuto', pagina:'', passi:[
      {prima:() => { if(typeof Assistente !== 'undefined' && !Assistente.aperto) Assistente.commuta(true); },
       sel:'#assist-dom', azione:'scrivi', esempio:'Come compra l’energia un Comune sotto i 5.000 abitanti?', min:5, titolo:'Fai una domanda', testo:'VgdV si apre dal tasto <b>＋ → 💬 VgdV</b> (o con ⌘K). <b>Scrivi</b> una domanda: sul mansionario, sui numeri, su come rispondere a un’obiezione. Puoi anche trascinare un file.'},
      {sel:'#assist-mic', facoltativo:true, titolo:'Parlare invece di scrivere', testo:'Il microfono detta la domanda; la spunta «voce» fa leggere la risposta.'},
      {sel:'#assist-corpo', titolo:'Le risposte', testo:'Risponde come un supervisore e dice sempre con quale motore lavora. Per chiudere: la × in alto o di nuovo ⌘K. La domanda di prova non è stata inviata.'}
    ], dopo:() => { if(typeof Assistente !== 'undefined' && Assistente.aperto) Assistente.commuta(); }}
  },
  /* ------------------------------------------------ il percorso completo
     Tutte le guide in sequenza, nell'ordine in cui si lavora, con una scheda di
     apertura per ogni capitolo e alla fine il piano di miglioramento sui dati veri. */
  CAPITOLI:[
    ['primi', 'Orientarsi', 'Dove sono gli strumenti e cosa dicono i pallini in alto.'],
    ['comuni', 'I Comuni', 'La mappa e l’elenco sono la base: ogni giorno parti da lì per scegliere chi sentire e dove andare.'],
    ['energia', 'Energia', 'Bollette, confronto offerte e moduli: il cuore del lavoro con i Comuni.'],
    ['agenda', 'Pianificare', 'Appuntamenti, telefonate e prossimi passi in un solo calendario.'],
    ['toni', 'Scrivere ai Comuni', 'Il registro giusto per sindaci, responsabili e uffici.'],
    ['vgdv', 'Farsi aiutare', 'VgdV conosce il mansionario e i dati: usalo per preparare un incontro o una risposta.']
  ],

  percorso(){
    const passi = [];
    this.CAPITOLI.forEach(([id, nome, perche], n) => {
      const g = this.GUIDE[id], prec = n ? this.GUIDE[this.CAPITOLI[n - 1][0]] : null;
      const cap = 'Cap. ' + (n + 1) + '/' + this.CAPITOLI.length + ' · ' + nome;
      passi.push({intro:true, cap, titolo:'Capitolo ' + (n + 1) + ' — ' + nome,
        testo: perche + `<p class="tour-cap-info">In questo capitolo: <b>${U.esc(g.titolo)}</b> · ${g.passi.length} passi · ${g.durata}</p>`,
        prima: () => { try { chiudiModale(); if(prec && prec.dopo) prec.dopo(); if(typeof Piramide !== 'undefined' && Piramide.aperto) Piramide.commuta();
                             if(typeof Assistente !== 'undefined' && Assistente.aperto) Assistente.commuta(); } catch(e){} }});
      g.passi.forEach(x => passi.push(Object.assign({}, x, {cap})));
    });
    passi.push({intro:true, cap:'Il tuo piano', titolo:'Cosa migliorare adesso', testo:'<p>Controllo i tuoi dati…</p>',
      prima: async () => {
        const ultimo = this.GUIDE[this.CAPITOLI[this.CAPITOLI.length - 1][0]];
        try { if(ultimo.dopo) ultimo.dopo(); if(typeof Assistente !== 'undefined' && Assistente.aperto) Assistente.commuta(); } catch(e){}
        const p = this.guida.passi[this.guida.passi.length - 1];
        p.testo = await this.piano();
      }});
    return {titolo:'Percorso completo', durata:'circa 8 minuti', passi};
  },

  /* il piano di miglioramento: controlli sui dati veri, ognuno con un «Vai» */
  async piano(){   // v2.49.2: solo i controlli che servono a Realized PA
    const voci = [];
    const add = (ok, testo, vai, guida) => voci.push({ok, testo, vai, guida});
    const prendi = async u => { try { return await API.get(u); } catch(e){ return null; } };
    const [canali, bozze, agenda] = await Promise.all([prendi('/canali'), prendi('/bozze'), prendi('/agenda')]);
    if(canali){
      const wa = (canali.whatsapp || []).some(w => w.connesso);
      add(wa, wa ? 'WhatsApp collegato' : 'WhatsApp non collegato: i messaggi dei Comuni non arrivano', 'comunicazioni', 'toni');
      const mail = ((canali.email || {}).caselle || []).filter(c => c.attivo);
      const mailOk = mail.length && mail.every(c => !c.errore);
      add(mailOk, mailOk ? 'Posta collegata e letta' : 'Nessuna casella mail attiva o c’è un errore', 'comunicazioni', 'toni');
    }
    if(agenda){
      const oggi = U.oggi();
      const futuri = (agenda.voci || []).filter(v => v.tipo === 'una' && (v.data || '') >= oggi && /incontr|appuntament|riunion/i.test(v.t || ''));
      const senza = futuri.filter(v => !v.clienteId).length;
      if(futuri.length) add(!senza, senza ? senza + ' appuntamenti senza referente collegato: niente promemoria automatici' : 'Appuntamenti collegati ai referenti', 'agenda', 'agenda');
    }
    if(bozze){
      if((bozze.bozze || []).length) add(false, bozze.bozze.length + ' bozze da approvare in Messaggi → Da inviare', 'messaggi', 'agenda');
      (bozze.interni || []).forEach(x => add(false, x.testo, 'messaggi', 'agenda'));
    }
    const da = voci.filter(v => !v.ok), ok = voci.filter(v => v.ok);
    return `<p>${da.length ? 'Ecco da dove partire, in ordine:' : 'Tutto in ordine: continua così.'}</p>
      <ul class="tour-piano">${da.concat(ok).map(v => `<li class="${v.ok ? 'ok' : 'da'}">${v.ok ? '✓' : '⚠'} ${U.esc(v.testo)}
        ${v.ok ? '' : `<button class="b piccolo" onclick="Tour.chiudi();vaiA('${v.vai}')">Vai</button>
          <a href="#" onclick="Tour.avvia('${v.guida}');return false">guida</a>`}</li>`).join('')}</ul>
      <p class="tour-cap-info">Riapri il percorso o le singole guide quando vuoi dal pulsante «? Guide».</p>`;
  },

  cartaPercorso(){
    let da = 0;
    try { da = Number(localStorage.getItem('guida-tc-percorso-passo') || 0); } catch(e){}
    const fatto = this.fatti().includes('percorso'), tot = this.percorso().passi.length;
    return `<div class="tour-percorso"><div><b>🧭 Percorso completo</b>
        <small>Tutti gli strumenti in sequenza, nell’ordine in cui si lavora, con consigli per usarli al meglio e alla fine il tuo piano di miglioramento · ${this.CAPITOLI.length} capitoli · circa 8 minuti</small></div>
      <div class="tour-percorso-az">${da > 0 && !fatto ? `<button class="b primario piccolo" onclick="chiudiModale();Tour.avvia('percorso', ${da})">Riprendi (passo ${da + 1}/${tot})</button>
          <button class="b piccolo" onclick="chiudiModale();Tour.avvia('percorso')">Da capo</button>`
        : `<button class="b primario piccolo" onclick="chiudiModale();Tour.avvia('percorso')">${fatto ? '✓ Rifai' : 'Inizia'}</button>`}
        <button class="b piccolo" onclick="chiudiModale();Tour.avvia('percorso', ${tot - 1})">Solo il piano</button></div></div>`;
  },

  PAGINE:{dashboard:'dashboard', agenda:'agenda', clienti:'clienti', prospetti:'prospetti', comunicazioni:'comunicazioni', pagamenti:'pagamenti'},

  /* ------------------------------------------------------------ motore */
  fatti(){ try { return JSON.parse(localStorage.getItem(this.CHIAVE) || '[]'); } catch(e){ return []; } },
  segna(id){ try { const f = this.fatti(); if(!f.includes(id)) f.push(id); localStorage.setItem(this.CHIAVE, JSON.stringify(f)); } catch(e){} },

  monta(){
    setTimeout(() => {
      let visto = false;
      try { visto = !!localStorage.getItem('guida-tc-tour-invito'); } catch(e){}
      if(visto || this.fatti().includes('primi')) return;
      const d = document.createElement('div');
      d.className = 'tour-invito'; d.id = 'tour-invito';
      d.innerHTML = `<div class="tour-invito-testa" title="Tieni premuto e trascina per spostare"><b>Prima volta qui?</b>
          <button class="tour-x" title="Chiudi" aria-label="Chiudi" onclick="Tour.chiudiInvito()">×</button></div>
        <p>Un giro guidato di un minuto: ti mostro dove sono gli strumenti.</p>
        <div class="azioni"><button class="b primario piccolo" onclick="Tour.chiudiInvito();Tour.avvia('primi')">Giro di 1 minuto</button>
        <button class="b piccolo" onclick="Tour.chiudiInvito();Tour.avvia('percorso')">Percorso completo</button>
        <button class="b fantasma piccolo" onclick="Tour.chiudiInvito()">Più tardi</button></div>`;
      document.body.appendChild(d);
      this.spostabile(d);
    }, 2500);
  },
  chiudiInvito(){ try { localStorage.setItem('guida-tc-tour-invito', '1'); } catch(e){} const d = document.getElementById('tour-invito'); if(d) d.remove();
    if(this._invitoResize){ window.removeEventListener('resize', this._invitoResize); this._invitoResize = null; } },

  /* v2.27.3 — il riquadro «Prima volta qui?» si sposta tenendo premuto (mouse, dito o penna) in un punto
     qualsiasi che non sia un pulsante; resta sempre dentro lo schermo, anche se la finestra si rimpicciolisce. */
  spostabile(d){
    const dentro = (x, y) => {
      const W = window.innerWidth, H = window.innerHeight, w = d.offsetWidth, h = d.offsetHeight;
      d.style.left = Math.round(Math.max(4, Math.min(W - w - 4, x))) + 'px';
      d.style.top = Math.round(Math.max(4, Math.min(H - h - 4, y))) + 'px';
      d.style.bottom = 'auto'; d.style.right = 'auto';
    };
    let via = null;
    d.addEventListener('pointerdown', e => {
      if(e.button > 0 || e.target.closest('button, a, input, select, textarea')) return;
      const r = d.getBoundingClientRect();
      via = {id:e.pointerId, dx:e.clientX - r.left, dy:e.clientY - r.top};
      d.setPointerCapture(e.pointerId); d.classList.add('trascino'); e.preventDefault();
    });
    d.addEventListener('pointermove', e => { if(via && e.pointerId === via.id) dentro(e.clientX - via.dx, e.clientY - via.dy); });
    const fine = e => { if(!via || e.pointerId !== via.id) return; via = null; d.classList.remove('trascino');
      try { d.releasePointerCapture(e.pointerId); } catch(_){} };
    d.addEventListener('pointerup', fine); d.addEventListener('pointercancel', fine);
    this._invitoResize = () => { if(d.style.top) { const r = d.getBoundingClientRect(); dentro(r.left, r.top); } };
    window.addEventListener('resize', this._invitoResize);
  },

  apriElenco(){
    const f = this.fatti(), qui = Object.entries(this.GUIDE).find(([, g]) => g.pagina && g.pagina === vistaCorrente);
    const riga = ([id, g]) => `<div class="tour-riga"><div><b>${f.includes(id) ? '✓ ' : ''}${U.esc(g.titolo)}</b>
        <small>${g.passi.length} passi · ${g.durata}</small></div>
      <button class="b ${f.includes(id) ? '' : 'primario'} piccolo" onclick="chiudiModale();Tour.avvia('${id}')">${f.includes(id) ? 'Rivedi' : 'Avvia'}</button></div>`;
    modale(`<h3>Guide passo passo</h3>
      ${typeof Dove !== 'undefined' ? `<div class="dove-box"><label for="dove-q"><b>Dove lo trovo?</b> Scrivi cosa vuoi fare</label>
        <input id="dove-q" type="search" autocomplete="off" placeholder="Es. confronto offerte, scadenze Consip, giro dei Comuni…"
          oninput="Dove.cerca(this.value)"><div id="dove-ris"></div></div>` : ''}
      <p class="cl-origine">Ogni guida illumina gli strumenti uno alla volta e ti chiede di cliccare o scrivere. Non salva nulla: nei moduli si chiude sempre senza salvare. Esc per uscire.</p>
      ${this.cartaPercorso()}
      ${qui ? '<h4 class="tour-sez">Per questa pagina</h4>' + riga(qui) : ''}
      <h4 class="tour-sez">Tutte le guide (${f.filter(x => this.GUIDE[x]).length}/${Object.keys(this.GUIDE).length} fatte)</h4>
      ${Object.entries(this.GUIDE).map(riga).join('')}`);
    setTimeout(() => { const q = document.getElementById('dove-q'); if(q && !matchMedia('(pointer:coarse)').matches) q.focus(); }, 80);
  },

  async avvia(id, da){
    this.chiudi(true);
    this.guida = id === 'percorso' ? this.percorso() : this.GUIDE[id]; this.id = id;
    this.i = Math.max(0, Math.min(Number(da) || 0, (this.guida ? this.guida.passi.length : 1) - 1));
    if(!this.guida) return;
    const velo = document.createElement('div'); velo.id = 'tour-velo'; velo.className = 'tour-velo';
    const buco = document.createElement('div'); buco.id = 'tour-buco'; buco.className = 'tour-buco';
    const fum = document.createElement('div'); fum.id = 'tour-fumetto'; fum.className = 'tour-fumetto';
    document.body.append(velo, buco, fum);
    const ridisegna = () => this.posiziona();
    window.addEventListener('resize', ridisegna); window.addEventListener('scroll', ridisegna, true);
    const tasti = e => { if(e.key === 'Escape'){ e.stopPropagation(); this.chiudi(); } };
    document.addEventListener('keydown', tasti, true);
    this._globali = () => { window.removeEventListener('resize', ridisegna); window.removeEventListener('scroll', ridisegna, true);
                            document.removeEventListener('keydown', tasti, true); };
    this._timer = setInterval(() => { if(this.el && !document.contains(this.el)){ const p = this.guida.passi[this.i]; this.el = this.trova(p); } this.posiziona(); }, 400);
    this.passo();
  },

  trova(p){
    if(!p) return null;
    const vis = e => e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
    let e = null;
    if(p.sel) e = [...document.querySelectorAll(p.sel)].find(vis) || null;
    else if(p.testo_) e = [...document.querySelectorAll(p.dove || 'button, a, h1, h2, h3')].find(x => vis(x) && (x.innerText || '').trim().startsWith(p.testo_)) || null;
    if(e && p.contenitore) e = e.closest(p.contenitore) || e;
    return e;
  },

  async passo(){
    const g = this.guida;
    if(!g) return;
    (this._via || []).forEach(f => f()); this._via = [];
    const p = g.passi[this.i];
    this.fatto = !p.azione || p.azione === 'leggi';
    if(this.id === 'percorso') try { localStorage.setItem('guida-tc-percorso-passo', String(this.i)); } catch(e){}
    try {
      if(p.vista === 'agenda' && p.sotto && typeof Agenda !== 'undefined') Agenda.vista = p.sotto;
      if(p.prima) await p.prima();
      if(p.vista && (vistaCorrente !== p.vista || p.ricarica || p.sotto)) await vaiA(p.vista);
    } catch(e){ console.warn('[guida]', e); }
    let el = null;
    for(let t = 0; t < 25 && !el && !p.intro; t++){ el = this.trova(p); if(!el) await new Promise(r => setTimeout(r, 160)); }
    if(!el && p.facoltativo && this.i < g.passi.length - 1){ this.i++; return this.passo(); }
    this.el = el;
    if(el){
      el.scrollIntoView({block:'center', behavior:'smooth'});
      await new Promise(r => setTimeout(r, 380));
      this.ascolta(p, el);
    }
    this.disegnaFumetto(p, !!el);
    this.posiziona();
  },

  ascolta(p, el){
    if(p.azione === 'clic'){
      const f = () => { this.fatto = true; setTimeout(() => this.avanti(), 350); };
      el.addEventListener('click', f, {once:true});
      this._via.push(() => el.removeEventListener('click', f));
    }
    if(p.azione === 'scrivi'){
      const campo = el.matches('input,textarea,select') ? el : el.querySelector('input,textarea');
      if(!campo) { this.fatto = true; return; }
      setTimeout(() => campo.focus(), 400);
      const f = () => {
        const ok = (campo.value || '').trim().length >= (p.min || 1);
        if(ok && !this.fatto){ this.fatto = true; this.disegnaFumetto(p, true); }
      };
      campo.addEventListener('input', f);
      this._via.push(() => campo.removeEventListener('input', f));
    }
  },

  disegnaFumetto(p, trovato){
    const g = this.guida, fum = document.getElementById('tour-fumetto');
    if(!fum) return;
    const ultimo = this.i === g.passi.length - 1;
    const invito = p.intro ? '' : !trovato ? '<p class="tour-avviso">Non vedo questo elemento adesso (forse dipende dai dati): vai pure avanti.</p>'
      : p.azione === 'clic' ? '<p class="tour-invito-az">👉 Clicca sull’elemento illuminato</p>'
      : p.azione === 'scrivi' ? `<p class="tour-invito-az">✍️ Scrivi nel campo illuminato${p.esempio ? ', per esempio: <i>' + U.esc(p.esempio) + '</i>' : ''} ${this.fatto ? '<b class="tour-ok">✓ fatto</b>' : ''}</p>` : '';
    const puoi = this.fatto || !trovato;
    fum.classList.toggle('intro', !!p.intro);
    fum.innerHTML = `<div class="tour-intest"><span>${U.esc(g.titolo)}${p.cap ? ' · ' + U.esc(p.cap) : ''} · ${this.i + 1}/${g.passi.length}</span>
        <button class="tour-x" title="Chiudi la guida (Esc)" onclick="Tour.chiudi()">×</button></div>
      <div class="tour-barra"><i style="width:${Math.round(100 * (this.i + 1) / g.passi.length)}%"></i></div>
      <h4>${U.esc(p.titolo || '')}</h4><div class="tour-testo">${p.testo || ''}</div>${invito}
      <div class="tour-comandi">
        <button class="b fantasma piccolo" ${this.i ? '' : 'disabled'} onclick="Tour.indietro()">← Indietro</button>
        ${!puoi ? '<a href="#" class="tour-salta" onclick="Tour.avanti(true);return false">salta</a>' : ''}
        <button class="b primario piccolo" ${puoi ? '' : 'disabled'} onclick="Tour.avanti(true)">${ultimo ? 'Fine ✓' : 'Avanti →'}</button></div>`;
  },

  posiziona(){
    const buco = document.getElementById('tour-buco'), velo = document.getElementById('tour-velo'), fum = document.getElementById('tour-fumetto');
    if(!buco || !fum) return;
    const W = window.innerWidth, H = window.innerHeight;
    if(!this.el || !document.contains(this.el)){
      buco.style.display = 'none';
      velo.style.clipPath = 'none';
      fum.style.left = Math.max(12, (W - fum.offsetWidth) / 2) + 'px'; fum.style.top = Math.max(12, (H - fum.offsetHeight) / 2) + 'px';
      return;
    }
    const r = this.el.getBoundingClientRect(), pad = 6;
    const x = Math.max(0, r.left - pad), y = Math.max(0, r.top - pad);
    const w = Math.min(W - x, r.width + 2 * pad), h = Math.min(H - y, r.height + 2 * pad);
    Object.assign(buco.style, {display:'block', left:x + 'px', top:y + 'px', width:w + 'px', height:h + 'px'});
    // velo con un foro: fuori si blocca il clic, dentro il foro l'elemento resta cliccabile
    velo.style.clipPath = `path(evenodd, "M0 0H${W}V${H}H0Z M${x} ${y}h${w}v${h}h${-w}Z")`;
    const fw = fum.offsetWidth, fh = fum.offsetHeight, m = 14;
    let left = Math.min(Math.max(12, r.left), W - fw - 12), top;
    if(r.bottom + m + fh < H) top = r.bottom + m;
    else if(r.top - m - fh > 0) top = r.top - m - fh;
    else { top = Math.max(12, Math.min(H - fh - 12, r.top)); left = r.right + m + fw < W ? r.right + m : Math.max(12, r.left - m - fw); }
    fum.style.left = left + 'px'; fum.style.top = top + 'px';
  },

  avanti(forza){
    if(!this.guida) return;
    if(!forza && !this.fatto) return;
    if(this.i >= this.guida.passi.length - 1){
      const id = this.id, titolo = this.guida.titolo;
      this.segna(id);
      if(id === 'percorso'){ this.CAPITOLI.forEach(([g]) => this.segna(g)); try { localStorage.removeItem('guida-tc-percorso-passo'); } catch(e){} }
      this.chiudi(); avviso('Guida completata: «' + titolo + '» ✓', 'ok'); return;
    }
    this.i++; this.passo();
  },
  indietro(){ if(this.i > 0){ this.i--; this.passo(); } },

  chiudi(silenzioso){
    (this._via || []).forEach(f => f()); this._via = [];
    if(this._globali) this._globali(); this._globali = null;
    clearInterval(this._timer);
    ['tour-velo', 'tour-buco', 'tour-fumetto'].forEach(id => { const e = document.getElementById(id); if(e) e.remove(); });
    const g = this.guida;
    this.guida = null; this.el = null;
    if(g && !silenzioso){
      try { if(document.getElementById('velo').classList.contains('aperto') && document.querySelector('#modale #n-testo, #modale #pc-cliente, #modale #ag-cliente, #modale .canali')) chiudiModale(); } catch(e){}
      try { if(typeof Piramide !== 'undefined' && Piramide.aperto) Piramide.commuta(); } catch(e){}
      try { if(g.dopo) g.dopo(); } catch(e){}
    }
  }
};
