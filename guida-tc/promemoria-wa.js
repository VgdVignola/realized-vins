/* v1.133.0 — Promemoria WhatsApp degli appuntamenti, da inviare a mano (Comunicazioni).
   La sera prima (e negli altri momenti accesi nelle impostazioni) VinS prepara il messaggio con giorno,
   ora e luogo; Vincenzo lo apre in WhatsApp con un clic, preme invio e lo segna come inviato.
   Niente parte da solo. Le bozze sono le stesse del motore recap (recap_clienti.py, dati/bozze.json). */

const PromemoriaWA = {
  d:null, impAperte:false,

  async carica(forza){
    try { this.d = await API.get('/promemoria-wa' + (forza ? '?forza=1' : '')); } catch(e){ this.d = null; }
    this.badge(this.d ? this.d.daInviare : 0, this.d ? this.d.mancanti.length : 0);
    return this.d;
  },

  /* pallino a destra di «Comunicazioni» nel menu: quanti promemoria aspettano l'invio */
  async aggiornaBadge(){
    try {
      const r = await API.get('/promemoria-wa?solo=conta');
      this.badge(r.n || 0, r.mancanti || 0);
    } catch(e){}
  },
  badge(n, mancanti){
    const voce = document.querySelector('#menu [data-vista=messaggi]');
    if(!voce) return;
    let b = voce.querySelector('.menu-pallino-wa');
    if(!b){ b = document.createElement('b'); b.className = 'menu-pallino-wa'; voce.appendChild(b); }
    b.textContent = n; b.hidden = !n;
    b.title = n + (n === 1 ? ' promemoria WhatsApp da inviare' : ' promemoria WhatsApp da inviare') +
              (mancanti ? ' · ' + mancanti + ' appuntamenti di domani senza promemoria possibile' : '');
  },

  mostraFatti:false,
  STATI:{programmato:['🕒', 'programmato'], da_inviare:['📱', 'da inviare'], inviato:['✔', 'inviato'],
         saltato:['–', 'saltato'], scaduto:['⌛', 'non inviato']},

  box(){
    const d = this.d;
    if(!d) return '';
    const imp = d.impostazioni || {}, nomi = d.nomi || {};
    const tutti = d.programmati || [];
    const vis = tutti.filter(x => this.mostraFatti || ['programmato', 'da_inviare'].includes(x.stato));
    const perGiorno = {};
    vis.forEach(x => (perGiorno[x.quando.slice(0, 10)] = perGiorno[x.quando.slice(0, 10)] || []).push(x));
    const oggi = new Date().toISOString().slice(0, 10);
    const giorni = Object.keys(perGiorno).sort().map(g => `<div class="pw-giorno ${g === oggi ? 'oggi' : ''}">
        <h4>${g === oggi ? 'Oggi · ' : ''}${U.data(g)}</h4>${perGiorno[g].map(x => this.riga(x)).join('')}</div>`).join('');
    const nProg = tutti.filter(x => x.stato === 'programmato').length, nFatti = tutti.length - vis.length;
    return `<div class="box verde" id="pw-box">
      <div class="tit">🔔 Promemoria appuntamenti su WhatsApp · ${d.daInviare ? d.daInviare + ' da inviare' : 'nessuno da inviare ora'}${nProg ? ' · ' + nProg + ' programmati' : ''}
        <span style="flex:1"></span>
        <button class="b piccolo" onclick="PromemoriaWA.ricarica(true)" title="Ricontrolla l'agenda adesso">↻</button>
        <button class="b piccolo" onclick="PromemoriaWA.impAperte=!PromemoriaWA.impAperte;PromemoriaWA.ridisegna()">⚙︎ Quando prepararli</button></div>
      <p class="cl-origine">Ogni incontro e appuntamento in Agenda ha i suoi messaggi già preparati, con la data di invio.
        Quando arriva l'ora diventano «da inviare»: «Apri in WhatsApp» apre la chat con il testo pronto, lo invii tu e poi «Segna inviato».
        Niente parte da solo. Puoi correggere il testo anche prima.</p>
      ${(d.urgenti || []).map(u => `<div class="box rosso"><b>${U.esc(u.testo)}</b>
        <div class="azioni"><button class="b primario" onclick="PromemoriaWA.azione('annulla','${U.esc(u.chiave)}')">❌ Annulla e proponi 2 date</button>
          <button class="b" onclick="PromemoriaWA.azione('voce','${U.esc(u.chiave)}')">✅ Confermato a voce</button>
          <button class="b fantasma" onclick="PromemoriaWA.azione('aspetta','${U.esc(u.chiave)}')">⏳ Aspetto</button></div></div>`).join('')}
      ${this.impAperte ? this.impostazioni(imp, nomi) + this.impConferma() : ''}
      ${giorni || '<p class="rc-vuoto">Nessun incontro o appuntamento in agenda nei prossimi 45 giorni.</p>'}
      ${nFatti || this.mostraFatti ? `<button class="b piccolo fantasma" onclick="PromemoriaWA.mostraFatti=!PromemoriaWA.mostraFatti;PromemoriaWA.ridisegna()">
        ${this.mostraFatti ? 'Nascondi inviati e saltati' : 'Mostra inviati e saltati (' + nFatti + ')'}</button>` : ''}
    </div>`;
  },

  riga(x){
    const ev = x.evento || {}, [ic, st] = this.STATI[x.stato] || ['', x.stato], k = U.esc(x.chiave);
    const attivo = ['programmato', 'da_inviare'].includes(x.stato);
    return `<div class="pw-riga st-${x.stato}" data-chiave="${k}">
      <div class="pw-testa"><span class="pw-st">${ic} ${st} · ${U.esc(x.quando.slice(11))}</span>
        <b>${U.esc(x.cliente || '(senza nome)')}</b> · ${U.esc(x.nomeMomento)} per ${U.esc(ev.giorno || '')} alle ${U.esc(ev.ora || '')}
        <small class="cl-origine">${U.esc(ev.titolo || '')}${ev.indirizzo ? ' · 📍 ' + U.esc(ev.indirizzo) : ''}${x.destinatario ? ' · 📱 ' + U.esc(x.destinatario) : ''}</small>
        ${x.problema ? `<div class="pw-problema">⚠️ ${U.esc(x.problema)} —
          ${x.clienteId ? (/cellulare/.test(x.problema) ? `<a href="#" onclick="Clienti.recapiti('${U.esc(x.clienteId)}');return false">aggiungi il cellulare</a>`
                                                : `<a href="#" onclick="vaiA('clienti');setTimeout(()=>Clienti.apri('${U.esc(x.clienteId)}'),400);return false">apri la scheda</a>`)
                        : `<a href="#" onclick="vaiA('agenda');setTimeout(()=>Agenda.editor('${U.esc(x.voceId)}'),400);return false">collega il cliente</a>`}
          ${x.destinatario ? '' : '· intanto puoi aprire WhatsApp e scegliere tu il contatto'}</div>` : ''}</div>
      ${attivo ? `<details ${x.stato === 'da_inviare' ? 'open' : ''}><summary>Testo del messaggio</summary>
        <textarea class="pw-testo" onchange="PromemoriaWA.salvaTesto(this)">${U.esc(x.testo || '')}</textarea></details>
      <div class="azioni">
        ${this.conScheda(x) ? `<button class="b ${x.stato === 'da_inviare' ? 'primario' : ''}" onclick="PromemoriaWA.inviaScheda(this)" title="Parte da VinS: immagine con logo, tua foto e recapiti + testo">🖼 Invia con scheda</button>
          <a class="b piccolo fantasma" href="/api/promemoria-wa/scheda?chiave=${encodeURIComponent(x.chiave)}" target="_blank">👁 Anteprima</a>` : ''}
        <button class="b ${x.stato === 'da_inviare' && !this.conScheda(x) ? 'primario' : ''}" onclick="PromemoriaWA.apri(this)">📱 Apri in WhatsApp</button>
        <button class="b" onclick="PromemoriaWA.copia(this)">Copia</button>
        <button class="b" onclick="PromemoriaWA.segna(this, 'inviato')">✔ Segna inviato</button>
        <button class="b fantasma" onclick="PromemoriaWA.segna(this, 'saltato')">Non serve</button>
      </div>` : `<div class="azioni"><button class="b piccolo fantasma" onclick="PromemoriaWA.segna(this, 'riapri')">↺ Riapri</button></div>`}
    </div>`;
  },

  impostazioni(imp, nomi){
    const riga = (k, extra) => `<div class="pw-imp">
      <label class="interruttore"><input type="checkbox" ${imp[k] && imp[k].attivo ? 'checked' : ''}
        onchange="PromemoriaWA.imposta('${k}', 'attivo', this.checked)"><span>${U.esc(nomi[k] || k)}</span></label>${extra}</div>`;
    const ora = (k, vuoto) => `<input type="time" value="${U.esc((imp[k] || {}).ora || '')}"
        onchange="PromemoriaWA.imposta('${k}', 'ora', this.value)">${vuoto ? `<small class="cl-origine">${vuoto}</small>` : ''}`;
    return `<div class="pw-imps">
      ${riga('conferma', ' <small class="cl-origine">subito, quando confermi l’appuntamento (con link al calendario e indicazioni Maps)</small>')}
      ${riga('sera', ' alle ' + ora('sera', 'di lunedì: la domenica sera'))}
      ${riga('r24', ' alle ' + ora('r24', 'vuoto = alla stessa ora dell’appuntamento'))}
      ${riga('r3', ` <input type="number" min="1" max="10" style="width:56px" value="${(imp.r3 || {}).giorni || 3}"
          onchange="PromemoriaWA.imposta('r3', 'giorni', Number(this.value))"> giorni prima, alle ${ora('r3', 'chiede «1 confermo / 2 sposto»')}`)}
      ${riga('r0', ' alle ' + ora('r0'))}
      ${riga('dopo', ' dalle ' + ora('dopo'))}
    </div>`;
  },

  /* v1.166.0 — conferma obbligatoria, solleciti, scadenza, risposte di servizio, invio automatico */
  impConferma(){
    const a = this.app || {}; if(!this.app){ API.get('/appuntamenti/impostazioni').then(r => { this.app = r.impostazioni; this.ridisegna(); }); return ''; }
    const c = a.confermaObbligatoria, n = (k, sez, campo, w) => `<input type="number" style="width:${w || 56}px" value="${U.esc(a[sez][campo])}" onchange="PromemoriaWA.impApp('${sez}','${campo}',Number(this.value))">`;
    const t = (sez, campo) => `<input type="time" value="${U.esc(a[sez][campo])}" onchange="PromemoriaWA.impApp('${sez}','${campo}',this.value)">`;
    const sp = (sez, campo, testo) => `<label class="interruttore"><input type="checkbox" ${a[sez][campo] ? 'checked' : ''} onchange="PromemoriaWA.impApp('${sez}','${campo}',this.checked)"><span>${testo}</span></label>`;
    return `<div class="pw-imps"><h4>✅ Conferma obbligatoria del cliente</h4>
      <div class="pw-imp">${sp('confermaObbligatoria', 'attivo', 'Attiva: finché non risponde 1, solleciti al posto dei recap')}</div>
      <div class="pw-imp">Sollecito ogni ${n(0, 'confermaObbligatoria', 'ogniOre')} ore, dalle ${t('confermaObbligatoria', 'dalle')} alle ${t('confermaObbligatoria', 'alle')}, al massimo ${n(0, 'confermaObbligatoria', 'maxSolleciti')} (giorni lavorativi)</div>
      <div class="pw-imp">Senza conferma ${n(0, 'confermaObbligatoria', 'scadenzaOre')} ore prima: <b>avviso urgente</b> e decidi tu se annullare · nessuna scadenza se fissato a meno di ${n(0, 'confermaObbligatoria', 'senzaScadenzaSotto')} ore</div>
      <h4>🔁 Sposta / disdici (risposte 2 e 3)</h4>
      <div class="pw-imp">${sp('servizio', 'attivo', 'Prepara la risposta: chiede il motivo e propone le date')} · ${n(0, 'proposte', 'quante', 46)} date entro ${n(0, 'proposte', 'giorniLavorativi', 46)} giorni lavorativi · richiamo dopo una disdetta tra ${n(0, 'disdetta', 'richiamoGiorni', 46)} giorni</div>
      <h4>📞 Telefonate prenotabili (link personale al cliente)</h4>
      <div class="pw-imp">${sp('telefonate', 'attivo', 'Attive')} · durata ${n(0, 'telefonate', 'durata', 46)}′ · prenotabili nei prossimi ${n(0, 'telefonate', 'giorniAvanti', 46)} giorni lavorativi, almeno ${n(0, 'telefonate', 'anticipoOre', 46)} ore prima</div>
      ${(a.telefonate.fasce || []).map((f, i) => `<div class="pw-imp">Fascia ${i + 1}: ${['lun', 'mar', 'mer', 'gio', 'ven'].map((g, k) => `<label><input type="checkbox" ${f.giorni.includes(k) ? 'checked' : ''} onchange="PromemoriaWA.fasciaTel(${i},'g',${k},this.checked)"> ${g}</label>`).join(' ')}
        dalle <input type="time" value="${U.esc(f.dalle)}" onchange="PromemoriaWA.fasciaTel(${i},'dalle',this.value)"> alle <input type="time" value="${U.esc(f.alle)}" onchange="PromemoriaWA.fasciaTel(${i},'alle',this.value)">
        <a href="#" onclick="PromemoriaWA.fasciaTel(${i},'via');return false">✕</a></div>`).join('')}
      <div class="pw-imp"><button class="b piccolo" onclick="PromemoriaWA.fasciaTel(-1,'nuova')">+ Fascia</button> · cuscinetto fra due impegni ${n(0, 'cuscinetto', 'minuti', 46)}′</div>
      <h4>⏰ Avvisi e chiusura</h4>
      <div class="pw-imp">${sp('avvisi', 'attivo', 'Avviso su Telegram 30′ e 5′ prima di ogni impegno')}</div>
      <div class="pw-imp">${sp('chiusura', 'attivo', 'Ricordami gli incontri «da chiudere» (nota + prossimo passo)')} ogni ${n(0, 'chiusura', 'ogniOre', 46)} ore</div>
      <h4>📨 Invio automatico</h4>
      <div class="pw-imp"><label class="interruttore"><input type="checkbox" disabled><span>Clienti: sempre con il tuo ok (fisso)</span></label></div>
      <div class="pw-imp">${sp('invioAutomatico', 'rubricaVgdV', 'Rubrica personale VgdV: invio senza controllo')}</div>
      <div class="pw-imp">${sp('prenotazione', 'beta', 'Pagina dell’appuntamento per il cliente (beta): link nella conferma e nei solleciti')}</div>
      <div class="pw-imp">Indirizzo della pagina <input style="width:260px" value="${U.esc(a.prenotazione.url || (location.protocol + '//' + location.hostname + ':9960'))}" onchange="PromemoriaWA.impApp('prenotazione','url',this.value)">
        <small class="cl-origine">oggi raggiungibile solo da Tailscale (prova tu); per i clienti serve un indirizzo pubblico (Oracle)</small></div></div>`;
  },
  async fasciaTel(i, cosa, a, b){
    const f = JSON.parse(JSON.stringify(this.app.telefonate.fasce || []));
    if(cosa === 'nuova') f.push({giorni:[1, 2, 3, 4], dalle:'09:00', alle:'12:30'});
    else if(cosa === 'via') f.splice(i, 1);
    else if(cosa === 'g'){ const g = new Set(f[i].giorni); b ? g.add(a) : g.delete(a); f[i].giorni = [...g].sort(); }
    else f[i][cosa] = a;
    return this.impApp('telefonate', 'fasce', f);
  },
  async impApp(sez, campo, valore){
    const r = await API.post('/appuntamenti/impostazioni', {impostazioni:{[sez]:{[campo]:valore}}});
    if(r.errore) return avviso(r.errore, 'err');
    this.app = r.impostazioni; avviso('Salvato', 'ok'); this.ricarica(true);
  },
  async azione(az, chiave){
    const r = await API.post('/appuntamenti/azione', {azione:az, chiave});
    avviso(r.errore || r.testo, r.errore ? 'err' : 'ok'); this.ricarica(true);
  },

  async imposta(k, campo, valore){
    const r = await API.post('/promemoria-wa/impostazioni', {impostazioni:{[k]:{[campo]:valore}}});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Salvato', 'ok');
    this.ricarica(true);
  },

  voce(el){ const r = el.closest('.pw-riga'); return this.d.programmati.find(x => x.chiave === r.dataset.chiave); },
  testoDi(el){ const t = el.closest('.pw-riga').querySelector('.pw-testo'); return t ? t.value : (this.voce(el) || {}).testo || ''; },

  conScheda(x){                                 // v1.178.0: schede solo ai clienti (lei), non solleciti, non a chi è in copia
    return !x.partecipante && x.clienteId && x.destinatario && ['conferma', 'r3', 'r24', 'sera', 'r0', 'cta'].includes(x.momento);
  },
  async inviaScheda(el){
    const x = this.voce(el);
    if(!x || !confirm('Inviare a ' + (x.cliente || x.destinatario) + ' la scheda grafica con il testo?')) return;
    el.disabled = true; el.textContent = '⏳ Preparo la scheda…';
    const r = await API.post('/promemoria-wa/invia-scheda', {chiave:x.chiave, testo:this.testoDi(el)});
    if(r.errore){ el.disabled = false; el.textContent = '🖼 Invia con scheda'; return avviso(r.errore, 'err'); }
    avviso(r.conScheda ? 'Inviato con la scheda' : 'Inviato (solo testo: scheda non disponibile)', 'ok'); this.ricarica();
  },
  apri(el){
    const x = this.voce(el);
    if(!x) return;
    const num = x.destinatario ? U.telPulito(x.destinatario) : '';
    window.open('https://wa.me/' + num + '?text=' + encodeURIComponent(this.testoDi(el)), '_blank');
    el.closest('.pw-riga').classList.add('aperta');
  },

  async copia(el){
    try { await navigator.clipboard.writeText(this.testoDi(el)); avviso('Testo copiato', 'ok'); }
    catch(e){ avviso('Copia non riuscita', 'err'); }
  },

  async salvaTesto(el){
    const x = this.voce(el);
    const r = await API.post('/promemoria-wa/segna', {chiave:x.chiave, stato:'bozza', testo:el.value});
    if(r.errore) return avviso(r.errore, 'err');
    x.testo = el.value; avviso('Testo salvato: sarà questo all’invio', 'ok');
  },

  async segna(el, stato){
    const x = this.voce(el);
    const r = await API.post('/promemoria-wa/segna', {chiave:x.chiave, stato, testo:this.testoDi(el)});
    if(r.errore) return avviso(r.errore, 'err');
    avviso({inviato:'Segnato come inviato', saltato:'Segnato: non serve', riapri:'Riaperto'}[stato], 'ok');
    this.ricarica();
  },

  async ricarica(forza){ await this.carica(forza); this.ridisegna(); },
  ridisegna(){
    const el = document.getElementById('pw-box');
    if(el) el.outerHTML = this.box();
  },
};
