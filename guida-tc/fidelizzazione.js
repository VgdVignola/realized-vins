/* Fidelizzazione — v1.111.0. Comunicazioni ricorrenti (1-2 al mese) ai clienti con la spunta
   «⭐ Fidelizzato», sul canale scelto nella scheda del cliente. Occasioni e testi nel file
   Tools/comunicazioni-clienti/fidelizzazione/CALENDARIO-FIDELIZZAZIONE-{AMMINISTRATORI,PRIVATI}.md (da far approvare all'RA).
   v1.126.0 — due rami: Amministratori (tecnico: un servizio per ricorrenza, finanziamento, vetrate, volatili, beni culturali)
   e Privati (clienti che hanno già fatto lavori: manutenzione). Il ramo del cliente viene dal tipo, e si cambia nella scheda.
   Le bozze si preparano in blocco e finiscono in Agenda → Da inviare: si approvano tutte insieme
   (invio scaglionato su WhatsApp) o una per una. Niente compleanni e onomastici: stanno in Ricorrenze. */
const Fidelizzazione = {
  d:null,
  CANALI:{whatsapp:'📱 WhatsApp', email:'✉️ Mail', entrambi:'📱✉️ Tutti e due'},

  scheda:'cruscotto', nMesi:6,
  ramo:'amministratori',            // ramo mostrato in «Occasioni e invii»; nel cruscotto anche «tutti»
  ramoCrusc:'tutti',
  RAMI:{amministratori:['🏢', 'Amministratori', 'Approccio tecnico: a ogni ricorrenza un servizio diverso, sempre con il finanziamento a rate; anche vetrate, volatili e beni culturali.'],
        privati:['🏠', 'Privati', 'Clienti che hanno già fatto lavori con noi: cura e manutenzione di quanto fatto, tono personale, circa una comunicazione al mese.']},
  barraRami(k, conTutti){
    const att = this[k];
    return `<div class="azioni fd-rami">${conTutti ? `<button class="b piccolo ${att === 'tutti' ? 'primario' : ''}" onclick="Fidelizzazione.${k}='tutti';vaiA('fidelizzazione')">Tutti</button>` : ''}
      ${Object.entries(this.RAMI).map(([r, [ic, n]]) => `<button class="b ${conTutti ? 'piccolo' : ''} ${att === r ? 'primario' : ''}" onclick="Fidelizzazione.${k}='${r}';vaiA('fidelizzazione')">${ic} ${n}</button>`).join('')}</div>`;
  },

  async render(){
    try { this.d = await API.get('/fidelizzazione'); } catch(e){ return '<div class="vuoto-msg">Server non raggiungibile.</div>'; }
    const schede = `<div class="azioni fd-schede">
      <a class="b ${this.scheda === 'cruscotto' ? 'primario' : ''}" href="#fidelizzazione~cruscotto" style="text-decoration:none">📊 Cruscotto contatti</a>
      <a class="b ${this.scheda === 'occasioni' ? 'primario' : ''}" href="#fidelizzazione~occasioni" style="text-decoration:none">📅 Occasioni e invii</a>
      <a class="b ${this.scheda === 'biglietti' ? 'primario' : ''}" href="#fidelizzazione~biglietti" style="text-decoration:none">🎨 Biglietti: crea e modifica</a>
      <a class="b ${this.scheda === 'liste' ? 'primario' : ''}" href="#fidelizzazione~liste" style="text-decoration:none">📋 Liste</a></div>`;
    if(this.scheda === 'biglietti') return this.vEditor(schede);
    if(this.scheda === 'liste') return FidListe.render(schede);   // v3.17.0
    if(this.scheda === 'cruscotto'){
      try { this.c = await API.get('/fidelizzazione/cruscotto?mesi=' + this.nMesi); } catch(e){ this.c = null; }
      return `<h1>Fidelizzazione</h1>
        <p class="occhiello">Quante volte ogni cliente fidelizzato è stato contattato, mese per mese: messaggi per gli eventi,
          altri messaggi, telefonate di recall e incontri. Obiettivo del mansionario: sentito ogni settimana, visitato ogni mese.</p>
        ${schede}${this.barraRami('ramoCrusc', true)}${this.cruscotto()}`;
    }
    return this.vOccasioni(schede);
  },

  // ---- cruscotto dei contatti
  CAT:[['eventi', '📣', 'Messaggi per eventi e ricorrenze'], ['messaggi', '✉️', 'Altri messaggi WhatsApp e mail'],
       ['telefonate', '📞', 'Telefonate (recall)'], ['incontri', '🤝', 'Incontri e sopralluoghi']],

  semaforo(m, corrente){
    const ob = this.c.obiettivo, cont = m.eventi + m.messaggi + m.telefonate + m.incontri;
    // il mese in corso si giudica in proporzione ai giorni passati
    const quota = corrente ? Math.max(1, Math.round(ob.contattiMese * new Date().getDate() / 30)) : ob.contattiMese;
    const okC = cont >= quota, okI = m.incontri >= ob.incontriMese || (corrente && new Date().getDate() < 20);
    return !cont ? 'rosso' : okC && okI ? 'verde' : 'giallo';
  },

  cruscotto(){
    if(!this.c) return '<div class="vuoto-msg">Server non raggiungibile.</div>';
    const c = Object.assign({}, this.c, {righe: this.c.righe.filter(r => this.ramoCrusc === 'tutti' || r.ramo === this.ramoCrusc)});
    const mc = c.mesi[c.mesi.length - 1], giorni = d => d ? Math.round((new Date(c.oggi) - new Date(d)) / 864e5) : null;
    const tot = k => c.righe.reduce((t, r) => t + (r.mesi[mc] || {})[k], 0);
    const nonSentiti = c.righe.filter(r => giorni(r.sentito) === null || giorni(r.sentito) > 7).length;
    const nonVisti = c.righe.filter(r => giorni(r.visto) === null || giorni(r.visto) > 30).length;
    const nomeMese = m => new Date(m + '-15').toLocaleDateString('it-IT', {month:'short', year:'2-digit'});
    const kpi = `<div class="fd-kpi">
      <div><b>${c.righe.length}</b><span>clienti fidelizzati</span></div>
      <div><b>${this.CAT.reduce((t, [k]) => t + tot(k), 0)}</b><span>contatti a ${nomeMese(mc)}</span></div>
      ${this.CAT.map(([k, ic, n]) => `<div title="${n}"><b>${ic} ${tot(k)}</b><span>${n.split(' ')[0].toLowerCase()} ${k === 'eventi' ? 'per eventi' : ''}</span></div>`).join('')}
      <div class="${nonSentiti ? 'allarme' : ''}"><b>${nonSentiti}</b><span>non sentiti da 7+ giorni</span></div>
      <div class="${nonVisti ? 'allarme' : ''}"><b>${nonVisti}</b><span>non visitati da 30+ giorni</span></div></div>`;
    const legenda = `<div class="fd-leg">${this.CAT.map(([, ic, n]) => `<span>${ic} ${n}</span>`).join('')}
      <span><i class="fd-dot verde"></i>obiettivo raggiunto (≥${c.obiettivo.contattiMese} contatti e ≥${c.obiettivo.incontriMese} incontro)</span>
      <span><i class="fd-dot giallo"></i>in parte</span><span><i class="fd-dot rosso"></i>nessun contatto</span>
      <select onchange="Fidelizzazione.nMesi=+this.value;vaiA('fidelizzazione')">${[3, 6, 12].map(n => `<option value="${n}" ${this.nMesi === n ? 'selected' : ''}>ultimi ${n} mesi</option>`).join('')}</select></div>`;
    if(!c.righe.length) return kpi + `<div class="box giallo"><div class="tit">Tutto pronto: mancano i clienti fidelizzati</div>
      <p>Il cruscotto si riempie da solo appena metti la spunta <b>⭐ Fidelizzato</b> nella scheda dei clienti (Clienti → apri il cliente).
      Da quel momento conta i messaggi per gli eventi inviati da qui, i messaggi WhatsApp e mail scambiati, le telefonate e gli incontri
      registrati nel diario del cliente (anche quelli nati dalle note vocali).</p></div>` + legenda;
    // prima della spunta il mese si mostra (storico) ma non si giudica
    const cella = (r, m) => { const x = r.mesi[m], st = m < (r.dal || '').slice(0, 7) ? 'prima' : this.semaforo(x, m === mc);
      return `<td class="fd-cella s-${st}">${this.CAT.map(([k, ic]) => x[k] ? `<span title="${k}">${ic}${x[k]}</span>` : '').join('') || '—'}</td>`; };
    const totMese = m => this.CAT.map(([k, ic]) => { const n = c.righe.reduce((t, r) => t + r.mesi[m][k], 0); return n ? `<span>${ic}${n}</span>` : ''; }).join('') || '—';
    const barraMail = `<div class="fd-mail-barra"><label><input type="checkbox" onchange="Fidelizzazione.selTutti(this.checked)"> Seleziona tutti</label>
      <button class="b piccolo primario" onclick="Fidelizzazione.copiaMail()">📋 Copia le mail per Outlook</button>
      <button class="b piccolo giallo" onclick="FidListe.inLista([...document.querySelectorAll('.fd-sel:checked')].map(x => x.value))">📨 Aggiungi alle liste</button>
      <span id="fd-mail-conta" class="cl-origine">0 selezionati</span></div>`;
    return kpi + legenda + barraMail + `<div class="fd-tab-wrap"><table class="fd-tab"><thead><tr><th><input type="checkbox" title="Seleziona tutti" onchange="Fidelizzazione.selTutti(this.checked)"></th><th>Cliente</th>${c.mesi.map(m => `<th>${nomeMese(m)}</th>`).join('')}
        <th>Sentito</th><th>Visto</th><th>Prossimo appuntamento</th></tr></thead><tbody>
      ${c.righe.map(r => `<tr><td><input type="checkbox" class="fd-sel" value="${U.esc(r.id)}" onchange="Fidelizzazione.contaSel()"></td><td><a onclick="Clienti.apri('${r.id}')">${(this.RAMI[r.ramo] || [''])[0]} ${U.esc(r.nome)}</a><small>${this.CANALI[r.canale] || ''}</small></td>
          ${c.mesi.map(m => cella(r, m)).join('')}
          <td class="${giorni(r.sentito) === null || giorni(r.sentito) > 7 ? 'fd-rit' : ''}">${r.sentito ? U.data(r.sentito) + '<small>' + giorni(r.sentito) + ' gg fa</small>' : 'mai'}</td>
          <td class="${giorni(r.visto) === null || giorni(r.visto) > 30 ? 'fd-rit' : ''}">${r.visto ? U.data(r.visto) + '<small>' + giorni(r.visto) + ' gg fa</small>' : 'mai'}</td>
          <td>${r.prossimo ? U.data(r.prossimo.slice(0, 10)) + ' ' + U.esc(r.prossimo.slice(11)) : '<span class="fd-rit">da fissare</span>'}</td></tr>`).join('')}
      </tbody><tfoot><tr><td></td><td>Totale</td>${c.mesi.map(m => `<td class="fd-cella">${totMese(m)}</td>`).join('')}<td colspan="3"></td></tr></tfoot></table></div>`;
  },

  /* v3.53.2 — mail dei clienti selezionati, separate da «; » per i campi A/Ccn di Outlook */
  mailDi(id){
    const c = (STATO.clienti || []).find(x => x.id === id) || {};
    const f = (c.fidelizzazione && c.fidelizzazione.recapiti) || {};
    return [f.email, f.mailing, c.email].find(x => typeof x === 'string' && /@/.test(x) && !c.emailPec) || (c.emailPec ? '' : '');
  },
  selTutti(si){ document.querySelectorAll('.fd-sel').forEach(x => x.checked = si); document.querySelectorAll('.fd-mail-barra input, .fd-tab thead input').forEach(x => x.checked = si); this.contaSel(); },
  contaSel(){
    const sel = [...document.querySelectorAll('.fd-sel:checked')].map(x => x.value);
    const n = sel.filter(id => this.mailDi(id)).length, el = document.getElementById('fd-mail-conta');
    if(el) el.textContent = sel.length + ' selezionati · ' + n + ' con mail' + (sel.length - n ? ' · ' + (sel.length - n) + ' senza mail' : '');
  },
  async copiaMail(ids){
    const sel = ids || [...document.querySelectorAll('.fd-sel:checked')].map(x => x.value);
    if(typeof MailAziendali !== 'undefined') return MailAziendali.apri(sel);      // v3.54.0: campagna registrata
    if(!sel.length) return avviso('Seleziona almeno un cliente', 'err');
    const mail = [...new Set(sel.map(id => this.mailDi(id)).filter(Boolean).map(x => x.trim().toLowerCase()))];
    const senza = sel.filter(id => !this.mailDi(id)).map(id => ((STATO.clienti || []).find(x => x.id === id) || {}).nome || id);
    if(!mail.length) return avviso('Nessuno dei selezionati ha una mail in scheda', 'err');
    const testo = mail.join('; ');
    try { await navigator.clipboard.writeText(testo); }
    catch(e){ const t = document.createElement('textarea'); t.value = testo; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); }
    modale(`<h3>📋 ${mail.length} mail copiate</h3>
      <p>Incolla in Outlook nel campo <b>Ccn</b> (consigliato: così i destinatari non vedono gli indirizzi degli altri) con ⌘V.</p>
      <textarea rows="5" style="width:100%" onclick="this.select()">${U.esc(testo)}</textarea>
      ${senza.length ? `<p class="cl-origine">Senza mail in scheda (${senza.length}): ${senza.map(U.esc).join(', ')}</p>` : ''}
      <div class="azioni"><button class="b" onclick="chiudiModale()">Chiudi</button></div>`);
  },

  vOccasioni(schede){
    const d = this.d, oggi = U.oggi(), ramo = this.ramo, [ic, nRamo, desc] = this.RAMI[ramo];
    const occasioni = d.occasioni.filter(o => o.ramo === ramo), clienti = d.clienti.filter(c => c.ramo === ramo);
    const file = (d.file || {})[ramo] || '', ver = (d.versione || {})[ramo] || '?';
    const mesi = {};
    const sconti = {};   // v1.130.0: sconto del 10% del mese, per ramo (SCONTI-DEL-MESE.md)
    (d.sconti || []).filter(x => x.ramo === ramo).forEach(x => { sconti[x.mese] = x; mesi[x.mese] = mesi[x.mese] || []; });
    occasioni.forEach(o => { const m = (o.prossima || '').slice(0, 7); (mesi[m] = mesi[m] || []).push(o); });
    const ordinati = Object.entries(mesi).sort(([a], [b]) => (a || '9999').localeCompare(b || '9999'));
    return `<h1>Fidelizzazione</h1>${schede}
      <p class="occhiello">Una o due comunicazioni al mese ai clienti fidelizzati: un saluto per una festa o una stagione,
        con un servizio di Realized S.r.l. da ricordare. Le bozze si preparano in blocco e partono solo con il tuo ok.
        Due rami, ognuno con il suo calendario e i suoi clienti.</p>
      ${this.barraRami('ramo')}
      <div class="box ${ramo === 'privati' ? 'giallo' : 'blu'} fd-ramo-desc"><b>${ic} Ramo ${nRamo}</b> · ${U.esc(desc)}
        <small>${d.occasioni.filter(o => o.ramo === 'amministratori').length} occasioni per gli amministratori · ${d.occasioni.filter(o => o.ramo === 'privati').length} per i privati ·
        clienti fidelizzati: ${d.clienti.filter(c => c.ramo === 'amministratori').length} amministratori, ${d.clienti.filter(c => c.ramo === 'privati').length} privati</small></div>
      ${d.invio && d.invio.inCorso ? `<div class="box blu"><div class="tit">Invio in corso</div><p>${d.invio.fatti} di ${d.invio.totale} inviati (un WhatsApp ogni ~75 secondi).</p></div>` : ''}
      <div class="fd-griglia">
        <div class="fd-col">
          <h3>⭐ ${nRamo} fidelizzati (${clienti.length})</h3>
          <p class="cl-origine">Ricevono le comunicazioni solo i clienti con la spunta «⭐ Fidelizzato» nella loro scheda, dove scegli anche il canale
            e il ramo (di norma i privati vanno nel ramo Privati, tutti gli altri nel ramo Amministratori).</p>
          ${clienti.length ? clienti.map(c => `<div class="fd-cl" onclick="Clienti.apri('${c.id}')">
              <b>${U.esc(c.nome)}</b><span>${this.CANALI[c.canale] || c.canale}</span>
              <small>${c.ultimoInvio ? 'ultimo invio ' + U.data(c.ultimoInvio) : 'mai scritto'}</small></div>`).join('')
            : '<div class="vuoto-msg">Nessun cliente con la spunta. Apri un cliente e spunta «⭐ Fidelizzato».</div>'}
        </div>
        <div class="fd-col">
          <h3>📅 Calendario delle occasioni</h3>
          <p class="cl-origine">Da <code>${U.esc(file.split('/Tools/')[1] ? 'Tools/' + file.split('/Tools/')[1] : file)}</code> · v${U.esc(ver)}.
            Le occasioni <b>approvate</b> preparano le bozze da sole ${3} giorni prima; le altre con il tasto.
            Gli sconti del mese stanno in <code>${U.esc((d.scontiFile || '').split('/Tools/')[1] ? 'Tools/' + d.scontiFile.split('/Tools/')[1] : (d.scontiFile || ''))}</code> · v${U.esc(d.scontiVersione || '?')}.</p>
          ${ordinati.map(([m, el]) => `<h4 class="fd-mese">${m ? new Date(m + '-15').toLocaleDateString('it-IT', {month:'long', year:'numeric'}) : '—'}
              ${el.length > 2 ? '<span class="az-avv">più di 2 nel mese</span>' : ''}</h4>
            ${sconti[m] ? this.sconto(sconti[m]) : ''}
            ${el.map(o => this.occasione(o)).join('')}`).join('')}
        </div>
      </div>`;
  },

  sconto(x){
    const st = {approvato:'s-ok', 'da approvare':'s-da', sospeso:'s-so'}[x.stato] || '';
    return `<div class="fd-sconto${x.stato === 'sospeso' ? ' fd-sconto-off' : ''}">
      ${x.locandinaUrl ? `<img class="fd-sconto-img" src="${this.anteprimaA4(x.stampa) || x.locandinaUrl}" alt="Locandina dello sconto" loading="lazy"
          onclick="Fidelizzazione.locandinaSconto('${U.esc(x.codice)}')" title="Locandina A4 dello sconto (clic per ingrandire)">` : ''}
      <div class="fd-sconto-perc">−${x.percentuale}%</div>
      <div class="fd-occ-c">
        <div><b>Sconto del mese</b> <span class="fd-st ${st}">${U.esc(x.stato)}</span></div>
        <small>${U.esc(x.categoria)} · preventivi accettati entro il ${U.data(x.scadenza)} · non cumulabile${x.ramo === 'amministratori' ? ' · solo interventi ordinari, senza delibera' : ''}</small>
        <small class="cl-origine">${x.stato === 'approvato' ? 'La frase entra da sola nelle bozze di questo mese.' : 'Entra nelle bozze solo dopo l’ok dell’RA (stato «approvato»).'}</small>
        ${Fidelizzazione.tastiStampa(x.stampa)}
      </div></div>`;
  },

  occasione(o){
    const b = o.bozze || {}, st = {approvato:'s-ok', 'da approvare':'s-da', sospeso:'s-so'}[o.stato] || '';
    return `<div class="fd-occ">
      <img src="${this.anteprimaA4(o.stampa) || o.bigliettoUrl}" alt="" loading="lazy" onclick="Fidelizzazione.biglietto('${U.esc(o.id)}')" title="Locandina (clic per ingrandire)">
      <button class="b piccolo fantasma fd-modifica" title="Modifica testi e biglietto" onclick="Fidelizzazione.apriEditor('${U.esc(o.id)}')">✏️</button>
      <div class="fd-occ-c">
        <div><b>${U.esc(o.titolo)}</b> <span class="fd-st ${st}">${U.esc(o.stato)}</span></div>
        <small>invio ${U.data(o.prossima)} · ${U.esc(o.servizio)}</small>
        ${Fidelizzazione.tastiStampa(o.stampa)}
        <details><summary>Testi</summary><p class="fd-t"><b>WhatsApp</b><br>${U.esc(o.wa).replace(/\n/g, '<br>')}</p>
          <p class="fd-t"><b>Mail · ${U.esc(o.oggetto)}</b><br>${U.esc(o.mail).replace(/\n/g, '<br>')}</p></details>
        <div class="fd-az">
          ${b.totale ? `<span class="cl-origine">${b.da_approvare} bozze da approvare · ${b.inviate} inviate</span>
            ${b.da_approvare ? `<button class="b piccolo primario" onclick="Fidelizzazione.inviaBlocco('${U.esc(o.id)}')">Approva e invia tutte (${b.da_approvare})</button>
              <button class="b piccolo" onclick="vaiA('agenda').then(() => Agenda.vai('inviare'))">Rivedi una per una</button>` : ''}`
            : o.stato !== 'sospeso' ? `<button class="b piccolo giallo" onclick="Fidelizzazione.prepara('${U.esc(o.id)}')">Prepara le bozze</button>` : ''}
        </div>
      </div></div>`;
  },

  /* ---- v1.128.0 — editor dei biglietti: testi, tema, foto, slogan e sottotitolo, con anteprima dal vivo.
     Salva nel calendario del ramo (CALENDARIO-FIDELIZZAZIONE-*.md) e rifà il biglietto. */
  ed:null, edIdPrima:'', foto:[],
  CAMPI_ED:[['titolo','Titolo dell’occasione','input'], ['id','Id (lettere minuscole e trattini)','input'], ['invio','Data di invio (MM-GG, pasqua-4, pasqua+1)','input'],
    ['stato','Stato','stato'], ['servizio','Servizio ricordato','input'], ['tema','Tema del biglietto','tema'], ['inquadratura','Inquadratura della foto','inquadratura'],
    ['occhiello','Occhiello (riga piccola sopra lo slogan)','input'], ['slogan','Slogan (titolo grande)','input'],
    ['evidenza','Evidenza automatica dell’argomento','evidenza'], ['sottotitolo','Sottotitolo / descrizione del biglietto','area'], ['wa','Testo WhatsApp','area'],
    ['oggetto','Oggetto della mail','input'], ['mail','Testo della mail','area']],
  apriEditor(id){
    const o = this.d.occasioni.find(x => x.id === id);
    if(o){ this.ramo = o.ramo; this.ed = Object.assign({}, o); this.edIdPrima = o.id; }
    this.scheda = 'biglietti'; vaiA('fidelizzazione');
  },
  nuovo(copia){
    const base = copia ? Object.assign({}, this.ed, {id:(this.ed.id || '') + '-copia', titolo:(this.ed.titolo || '') + ' (copia)', stato:'da approvare'})
      : {id:'', titolo:'', invio:'', stato:'da approvare', servizio:'', tema:'', immagine:'', occhiello:'', slogan:'', sottotitolo:'',
         wa:'Buongiorno {nome}, …\n{firma}', oggetto:'', mail:'Gentile {nome},\n…\nUn cordiale saluto,\n{firma}'};
    this.ed = base; this.edIdPrima = ''; vaiA('fidelizzazione');
  },
  async vEditor(schede){
    try { this.foto = (await API.get('/fidelizzazione/foto')).foto || []; } catch(e){ this.foto = []; }
    const occ = this.d.occasioni.filter(o => o.ramo === this.ramo);
    if(!this.ed || (this.edIdPrima && !occ.some(o => o.id === this.edIdPrima))) { const o = occ[0]; this.ed = o ? Object.assign({}, o) : null; this.edIdPrima = o ? o.id : ''; }
    const e = this.ed || {};
    setTimeout(() => {                               // prima anteprima, appena la pagina è disegnata
      this.aggiorna();
      const box = document.querySelector('.fd-ed-anteprima');
      if(box && window.ResizeObserver){
        if(this._ro) this._ro.disconnect();
        this._ro = new ResizeObserver(() => { if(box.dataset.trascina) this.zoom(0, Math.round(box.getBoundingClientRect().width)); });
        box.addEventListener('pointerdown', ev => { const r = box.getBoundingClientRect(); if(r.right - ev.clientX < 24 && r.bottom - ev.clientY < 24) box.dataset.trascina = '1'; });
        window.addEventListener('pointerup', () => { delete box.dataset.trascina; }, {once:false});
        this._ro.observe(box);
      }
    }, 60);
    const campo = ([k, n, tipo]) => {
      const v = U.esc(e[k] || '');
      if(tipo === 'stato') return `<label>${n}<select data-k="${k}">${['da approvare','approvato','sospeso'].map(x => `<option ${e[k] === x ? 'selected' : ''}>${x}</option>`).join('')}</select></label>`;
      if(tipo === 'tema') return `<label>${n}<select data-k="${k}"><option value="">predefinito</option>${['scuro','chiaro'].map(x => `<option value="${x}" ${e[k] === x ? 'selected' : ''}>${x === 'scuro' ? '🔵 scuro (sfondo blu)' : '⚪ chiaro (sfondo bianco)'}</option>`).join('')}</select></label>`;
      if(tipo === 'inquadratura') return `<label>${n}<select data-k="${k}">${[['','al centro'],['alto','parte alta'],['basso','parte bassa']].map(([v2, t2]) => `<option value="${v2}" ${(e[k] || '') === v2 ? 'selected' : ''}>${t2}</option>`).join('')}</select></label>`;
      if(tipo === 'evidenza') return `<label>${n}<select data-k="${k}">${[['','automatica (servizio in evidenza, anche su WhatsApp)'],['nessuna','spenta: solo quella che metto io']].map(([v2, t2]) => `<option value="${v2}" ${(e[k] || '') === v2 ? 'selected' : ''}>${t2}</option>`).join('')}</select></label>`;
      if(tipo === 'area' && k === 'sottotitolo') return `<label class="fd-ed-largo">${n}${this.barraEvidenza()}<textarea id="fd-sott"`
        + ` data-k="${k}" rows="4" placeholder="Se lo lasci vuoto uso l’inizio della mail. L’argomento (servizio ricordato) va in evidenza da solo.">${v}</textarea>`
        + `<small class="cl-origine">**testo** = evidenza (grassetto + colore del tema) · [[testo|colore|b]] = colore e grassetto. Seleziona il testo e usa i pulsanti.</small></label>`;
      if(tipo === 'area') return `<label class="fd-ed-largo">${n}<textarea data-k="${k}" rows="${k === 'sottotitolo' ? 3 : 5}" ${k === 'sottotitolo' ? 'placeholder="Se lo lasci vuoto uso l’inizio della mail"' : ''}>${v}</textarea></label>`;
      return `<label>${n}<input data-k="${k}" value="${v}" ${k === 'id' && this.edIdPrima ? 'title="Cambiarlo rinomina l’occasione"' : ''}></label>`;
    };
    return `<h1>Fidelizzazione</h1>${schede}
      <p class="occhiello">Crea un nuovo biglietto o modifica testi, foto e colori di quelli esistenti. L’anteprima si aggiorna mentre scrivi;
        «Salva» scrive nel calendario del ramo e rifà il biglietto. La fascia in basso (sede e riferimento TC) resta sempre uguale.</p>
      ${this.barraRami('ramo')}
      <div class="fd-ed" style="--fd-prev-w:${this.prevW()}px">
        <div class="fd-ed-lista">
          <button class="b giallo" onclick="Fidelizzazione.nuovo()">➕ Nuovo biglietto</button>
          ${occ.map(o => `<div class="fd-ed-voce ${o.id === this.edIdPrima ? 'si' : ''}" onclick="Fidelizzazione.apriEditor('${U.esc(o.id)}')">
              <img src="${o.bigliettoUrl}" loading="lazy" alt=""><span><b>${U.esc(o.titolo)}</b><small>${U.data(o.prossima)} · ${U.esc(o.stato)}</small></span></div>`).join('')}
        </div>
        <div class="fd-ed-form" oninput="Fidelizzazione.aggiorna()" onchange="Fidelizzazione.aggiorna()">
          <h3>${this.edIdPrima ? '✏️ ' + U.esc(e.titolo || '') : '➕ Nuovo biglietto · ramo ' + this.RAMI[this.ramo][1]}</h3>
          <div class="fd-ed-campi">${this.CAMPI_ED.map(campo).join('')}</div>
          <div class="fd-ed-foto"><b>Foto al centro del biglietto</b>
            <div class="fd-ed-attuale">
              ${e.immagine === 'nessuna' ? '<div class="fd-ed-nofoto">nessuna foto</div>'
                : `<img src="${(e.immagine || e.fotoUsata) ? '/api/fidelizzazione/asset?nome=' + encodeURIComponent(e.immagine || e.fotoUsata) : ''}" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'fd-ed-nofoto',textContent:'foto automatica (dal nome del biglietto)'}))" alt="">`}
              <div class="fd-ed-bott">
                <label class="b giallo" title="Carica una foto che prende il posto di quella di questo biglietto (la precedente resta da parte)">🔄 Sostituisci la foto
                  <input type="file" accept=".jpg,.jpeg,.png" hidden onchange="Fidelizzazione.caricaFoto(this, true)"></label>
                <label class="b" title="Aggiunge una foto alla libreria e la usa per questo biglietto">⬆︎ Aggiungi alla libreria
                  <input type="file" accept=".jpg,.jpeg,.png" hidden onchange="Fidelizzazione.caricaFoto(this, false)"></label>
                <button class="b fantasma" onclick="Fidelizzazione.scegliFoto('nessuna')">🚫 Senza foto</button>
                <small class="cl-origine">Puoi anche trascinare un’immagine sull’anteprima: sostituisce la foto del biglietto.</small>
              </div>
            </div>
            <small class="cl-origine">Libreria: clicca per usarla · ✕ per toglierla (solo se nessun biglietto la usa)</small>
            <div class="fd-ed-griglia">
              <button class="fd-ed-ft ${!e.immagine ? 'si' : ''}" onclick="Fidelizzazione.scegliFoto('')">automatica</button>
              ${this.foto.map(f => `<span class="fd-ed-ftw"><img class="fd-ed-ft ${e.immagine === f ? 'si' : ''}" src="/api/fidelizzazione/asset?nome=${encodeURIComponent(f)}" title="${U.esc(f)}" loading="lazy" onclick="Fidelizzazione.scegliFoto('${U.esc(f)}')">
                <button class="fd-ed-x" title="Togli dalla libreria" onclick="Fidelizzazione.eliminaFoto('${U.esc(f)}')">✕</button></span>`).join('')}
            </div></div>
          <div class="azioni">
            <button class="b primario" onclick="Fidelizzazione.salva()">💾 Salva</button>
            ${this.edIdPrima ? '<button class="b" onclick="Fidelizzazione.nuovo(true)">⧉ Duplica come nuovo</button>' : ''}
            <small class="cl-origine">Nei testi: {nome} = nome del cliente, {firma} = la tua firma.</small>
          </div>
        </div>
        <div class="fd-ed-anteprima" ondragover="event.preventDefault();this.classList.add('drag')" ondragleave="this.classList.remove('drag')"
          ondrop="event.preventDefault();this.classList.remove('drag');Fidelizzazione.caricaFoto({files:event.dataTransfer.files}, true)">
          <div class="fd-ed-zoom">
            <button class="b piccolo" title="Riduci" onclick="Fidelizzazione.zoom(-60)">−</button>
            <input type="range" min="220" max="1080" step="20" value="${this.prevW()}" title="Dimensione dell’anteprima" oninput="Fidelizzazione.zoom(0, +this.value)">
            <button class="b piccolo" title="Ingrandisci" onclick="Fidelizzazione.zoom(60)">+</button>
            <button class="b piccolo fantasma" title="Dimensione reale (1080 px)" onclick="Fidelizzazione.zoom(0, 1080)">1:1</button>
            <button class="b piccolo fantasma" title="Torna alla misura standard" onclick="Fidelizzazione.zoom(0, 360)">↺</button>
          </div>
          <div id="fd-ed-prev" class="vuoto-msg">Anteprima…</div><small class="cl-origine">⤵ trascina qui una foto per sostituirla · trascina l’angolo in basso a destra per ridimensionare</small></div>
      </div>${this.editorSconti()}`;
  },

  /* ---- v1.131.0 — sconti del mese (promozioni mensili) modificabili dall'editor: categoria del ramo e stato.
     Scrive in SCONTI-DEL-MESE.md; lo stato del mese è uno solo per i due rami. */
  editorSconti(){
    const sc = (this.d && this.d.scontiMesi) || {}, ramo = this.ramo, nRamo = this.RAMI[ramo][1];
    const mesi = ['gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto','settembre','ottobre','novembre','dicembre'];
    const corr = new Date().getMonth() + 1;
    const ord = Array.from({length:12}, (_, i) => (corr - 1 + i) % 12 + 1);   // dal mese in corso
    return `<h2 class="fd-sc-tit">🏷️ Promozioni mensili · ramo ${nRamo}</h2>
      <p class="occhiello">Uno sconto del 10% al mese su una categoria di lavorazioni, fino a fine mese, non cumulabile${ramo === 'amministratori' ? ', solo interventi ordinari senza delibera' : ''}.
        Lo <b>stato</b> vale per tutti e due i rami. Solo con «approvato» (dopo l’ok dell’RA) la frase entra da sola nelle bozze del mese.</p>
      <div class="fd-sc-ed">${ord.map(m => { const x = sc[m] || {}, st = x.stato || 'da approvare';
        return `<div class="fd-sc-riga" data-mese="${m}">
          <b>${mesi[m - 1]}${m === corr ? ' <small>(in corso)</small>' : ''}</b>
          <input data-k="categoria" value="${U.esc(x[ramo] || '')}" placeholder="categoria in sconto (vuoto = nessuno sconto)">
          <input data-k="breve" value="${U.esc(x['breve-' + ramo] || '')}" title="Argomento breve nel titolo (vuoto = sintesi automatica)"
            placeholder="titolo: ${U.esc((x[ramo] || '').split(',')[0].replace(/\b(di|delle|dei|degli|della|del|dal|dalla)\s+/gi, '') || 'automatico')}">
          <select data-k="stato">${['da approvare','approvato','sospeso'].map(s => `<option ${s === st ? 'selected' : ''}>${s}</option>`).join('')}</select>
          <button class="b piccolo primario" onclick="Fidelizzazione.salvaSconto(${m}, this)">💾</button></div>`; }).join('')}</div>`;
  },
  async salvaSconto(mese, btn){
    const riga = btn.closest('.fd-sc-riga'), v = k => riga.querySelector(`[data-k="${k}"]`).value;
    const r = await API.post('/fidelizzazione', {azione:'salva-sconto', mese, ramo:this.ramo, categoria:v('categoria'), stato:v('stato'), breve:v('breve')});
    if(r.errore) return avviso(r.errore, 'err');
    this.d = await API.get('/fidelizzazione');
    avviso('Sconto salvato in SCONTI-DEL-MESE.md', 'ok');
  },
  /* dimensione dell'anteprima (v1.129.1): pulsanti, cursore o angolo trascinabile; si ricorda nel browser */
  prevW(){ try { return +localStorage.getItem('guida-tc-fd-prev-w') || 360; } catch(e){ return 360; } },
  zoom(passo, valore){
    const w = Math.max(220, Math.min(1080, valore || this.prevW() + passo));
    try { localStorage.setItem('guida-tc-fd-prev-w', w); } catch(e){}
    const g = document.querySelector('.fd-ed'); if(g) g.style.setProperty('--fd-prev-w', w + 'px');
    const b = document.querySelector('.fd-ed-anteprima'); if(b && !b.dataset.trascina) b.style.width = '';   // i pulsanti vincono sull'angolo
    const r = document.querySelector('.fd-ed-zoom input'); if(r) r.value = w;
  },
  leggiForm(){
    const e = Object.assign({}, this.ed || {});
    document.querySelectorAll('.fd-ed-form [data-k]').forEach(x => e[x.dataset.k] = x.value);
    return e;
  },
  // v1.179.0 — evidenzia il testo selezionato del sottotitolo: colore a scelta e grassetto
  COLORI_EV:{giallo:'#F5E84B', blu:'#1D3F8F', azzurro:'#5FA8E8', verde:'#2BB673', rosso:'#E5533D', bianco:'#FFFFFF', notte:'#001F52'},
  barraEvidenza(){
    return `<span class="azioni" style="margin:4px 0;gap:6px;align-items:center" onclick="event.preventDefault()">
      <button type="button" class="b piccolo primario" title="Grassetto + colore di evidenza del tema" onmousedown="event.preventDefault();Fidelizzazione.evidenzia('**')">★ Evidenzia</button>
      ${Object.entries(this.COLORI_EV).map(([n, c]) => `<button type="button" title="${n}" onmousedown="event.preventDefault();Fidelizzazione.evidenzia(&quot;${n}&quot;)"
        style="width:24px;height:24px;border-radius:50%;border:2px solid #c9d1e0;background:${c};cursor:pointer;padding:0"></button>`).join('')}
      <label style="display:inline-flex;gap:4px;align-items:center;font-size:13px"><input type="checkbox" id="fd-ev-b" checked> grassetto</label>
      <button type="button" class="b piccolo fantasma" title="Togli i marcatori dal testo selezionato" onmousedown="event.preventDefault();Fidelizzazione.evidenzia('')">✕ Pulisci</button></span>`;
  },
  evidenzia(modo){
    const ta = document.getElementById('fd-sott'); if(!ta) return;
    const a = ta.selectionStart, b = ta.selectionEnd, sel = ta.value.slice(a, b);
    let nuovo;
    if(modo === '') nuovo = sel.replace(/\*\*(.+?)\*\*/g, '$1').replace(/\[\[(.+?)\|\w*(\|b)?\]\]/g, '$1');
    else if(!sel.trim()) return avviso('Seleziona prima il testo da evidenziare', 'err');
    else if(modo === '**') nuovo = '**' + sel + '**';
    else nuovo = '[[' + sel + '|' + modo + (document.getElementById('fd-ev-b').checked ? '|b' : '') + ']]';
    ta.setRangeText(nuovo, a, b, 'select'); ta.focus(); this.aggiorna();
  },
  aggiorna(){
    clearTimeout(this._t);
    this._t = setTimeout(async () => {
      if(!document.querySelector('.fd-ed-form')) return;
      this.ed = this.leggiForm();
      const r = await API.post('/fidelizzazione', {azione:'anteprima', occasione:Object.assign({}, this.ed, {id:this.ed.id || (this.ramo === 'privati' ? 'p-nuova' : 'nuova')})}).catch(() => null);
      const el = document.getElementById('fd-ed-prev'); if(!el || !r || !r.svg) return;
      if(this._url) URL.revokeObjectURL(this._url);
      this._url = URL.createObjectURL(new Blob([r.svg], {type:'image/svg+xml'}));
      el.className = ''; el.innerHTML = `<img src="${this._url}" alt="Anteprima del biglietto">`;
    }, 350);
  },
  scegliFoto(f){ this.ed = Object.assign(this.leggiForm(), {immagine:f}); vaiA('fidelizzazione'); },
  idBiglietto(o){
    let id = o.id || (o.titolo || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    if(id && this.ramo === 'privati' && !id.startsWith('p-')) id = 'p-' + id;
    return id;
  },
  async caricaFoto(inp, sostituisci){
    const f = inp.files && inp.files[0]; if(!f) return;
    if(!/\.(jpe?g|png)$/i.test(f.name)) return avviso('Servono immagini .jpg o .png', 'err');
    const o = this.leggiForm(), perId = sostituisci ? this.idBiglietto(o) : '';
    if(sostituisci && !perId) return avviso('Scrivi prima il titolo del biglietto', 'err');
    const dati = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(f); });
    const r = await API.post('/fidelizzazione', {azione:'carica-foto', nome:f.name, dati, perId});
    if(r.errore) return avviso(r.errore, 'err');
    this.ed = Object.assign(o, {immagine:r.nome});
    avviso(sostituisci ? 'Foto sostituita: ricorda di salvare il biglietto' : 'Foto aggiunta alla libreria', 'ok'); vaiA('fidelizzazione');
  },
  async eliminaFoto(nome){
    if(!confirm('Togliere «' + nome + '» dalla libreria? (resta in asset/foto/_eliminate)')) return;
    const r = await API.post('/fidelizzazione', {azione:'elimina-foto', nome});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Foto tolta dalla libreria', 'ok'); vaiA('fidelizzazione');
  },
  // v1.180.0 — controllo di qualità prima del salvataggio
  controlli(o){
    const pulito = s => (s || '').replace(/\*\*(.+?)\*\*/g, '$1').replace(/\[\[(.+?)\|\w*(\|b)?\]\]/g, '$1');
    const sott = o.sottotitolo || '', avvisi = [];
    if(pulito(o.slogan || o.titolo).length > 66) avvisi.push('Lo slogan supera 3 righe: verrà tagliato');
    if(pulito(sott).length > 300) avvisi.push('Il sottotitolo è lungo (' + pulito(sott).length + ' caratteri): nella locandina finirà con «…»');
    const ev = /\*\*.+?\*\*|\[\[.+?\]\]/.test(sott) || (o.evidenza !== 'nessuna' && (o.servizio || '').split(/[,;]| e /).some(a => a.trim().length > 5 && pulito(sott || o.mail).toLowerCase().includes(a.trim().toLowerCase())));
    if(!ev) avvisi.push('Nessun testo in evidenza: seleziona l’argomento e usa ★ Evidenzia');
    if(/\bSC-\d{4}/i.test([o.slogan, o.occhiello, sott, o.wa, o.mail].join(' ')) || /codice (sconto|da citare)/i.test([sott, o.wa, o.mail].join(' '))) avvisi.push('Ci sono codici sconto: vanno tolti');
    return avvisi;
  },
  async salva(){
    const o = this.leggiForm();
    const avv = this.controlli(o);
    if(avv.length && !confirm('Controllo prima di salvare:\n\n• ' + avv.join('\n• ') + '\n\nSalvo lo stesso?')) return;
    o.id = this.idBiglietto(o);
    const r = await API.post('/fidelizzazione', {azione:'salva', ramo:this.ramo, occasione:o, idPrima:this.edIdPrima});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Salvato nel calendario ' + this.RAMI[this.ramo][1] + ': il biglietto è stato rifatto', 'ok');
    this.edIdPrima = r.id; this.ed = null;
    this.d = await API.get('/fidelizzazione');
    this.ed = Object.assign({}, this.d.occasioni.find(x => x.id === r.id) || o);
    vaiA('fidelizzazione');
  },

  // anteprima della versione A4 verticale (l'SVG accanto al PDF), se c'è
  anteprimaA4(st){
    return st && st.verticale ? st.verticale.replace(/\.pdf$/, '.svg') : '';
  },

  locandinaSconto(codice){
    const x = (this.d.sconti || []).find(s => s.codice === codice);
    if(!x) return;
    const img = this.anteprimaA4(x.stampa) || x.locandinaUrl;
    modale(`<h2>${U.esc(x.titolo || 'Sconto del mese')}</h2>
      <img src="${img}" style="width:100%;max-width:620px;display:block;margin:auto;border-radius:6px;box-shadow:0 4px 18px rgba(0,0,0,.18)">
      ${this.tastiStampa(x.stampa)}
      <p class="cl-origine">Locandina A4 con QR del contatto. Per WhatsApp: <a href="${x.locandinaUrl}" target="_blank" rel="noopener">formato telefono</a>.</p>`);
  },

  // v1.133.0 — locandine A4 da stampa (verticale e orizzontale, con QR del contatto): si aprono come PDF
  tastiStampa(st){
    st = st || {};
    if(!st.verticale && !st.orizzontale) return '';
    return `<div class="fd-stampa">🖨️ Stampa A4:
      ${st.verticale ? `<a class="b piccolo" href="${st.verticale}" target="_blank" rel="noopener">▯ verticale</a>` : ''}
      ${st.orizzontale ? `<a class="b piccolo" href="${st.orizzontale}" target="_blank" rel="noopener">▭ orizzontale</a>` : ''}</div>`;
  },

  biglietto(id){
    const o = this.d.occasioni.find(x => x.id === id);
    const a4 = this.anteprimaA4(o.stampa);
    modale(`<h2>${U.esc(o.titolo)} · ${a4 ? 'locandina A4' : 'biglietto'}</h2><img src="${a4 || o.bigliettoUrl}" style="width:100%;max-width:${a4 ? 620 : 540}px;display:block;margin:auto;border-radius:${a4 ? 6 : 12}px">
      ${a4 ? `<p class="cl-origine">Per WhatsApp: <a href="${o.bigliettoUrl}" target="_blank" rel="noopener">formato telefono</a>.</p>` : ''}
      <p class="cl-origine">Bozza da far approvare. Per sostituirla con il biglietto aziendale metti un file con lo stesso nome
        (<code>${U.esc(o.biglietto || o.id + '.svg')}</code>) in <code>Tools/comunicazioni-clienti/fidelizzazione/biglietti/</code>.
        Per ora i messaggi partono solo come testo: il biglietto si allega a mano.</p>
      ${this.tastiStampa(o.stampa)}
      ${o.stampa && o.stampa.verticale ? `<p class="cl-origine">Questo è il biglietto per WhatsApp (formato telefono). La versione da stampare (A4/A3, con QR) è nei PDF qui sopra.</p>` : ''}`);
  },

  async prepara(id){
    const r = await API.post('/fidelizzazione', {azione:'prepara', id});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.nuove + ' bozze preparate' + (r.daApprovare ? ' · attenzione: testo non ancora approvato' : '') +
           (r.saltati && r.saltati.length ? ' · ' + r.saltati.length + ' saltati per recapito mancante' : ''), r.nuove ? 'ok' : 'err');
    vaiA('fidelizzazione');
  },

  async inviaBlocco(id){
    const bz = await API.get('/bozze');
    const el = (bz.bozze || []).filter(b => b.tipo === 'fidelizzazione' && b.occasione === id);
    const o = this.d.occasioni.find(x => x.id === id);
    if(!el.length) return avviso('Nessuna bozza da inviare', 'err');
    const wa = el.filter(b => b.canale === 'whatsapp').length;
    if(!confirm(`Inviare «${o.titolo}» a ${el.length} destinatari (${wa} WhatsApp, ${el.length - wa} mail)?` +
                (o.stato !== 'approvato' ? '\n\n⚠ Il testo NON è ancora segnato come approvato nel calendario.' : '') +
                (wa > 1 ? `\n\nI WhatsApp partono uno ogni ~75 secondi (circa ${Math.ceil(wa * 75 / 60)} minuti).` : ''))) return;
    const r = await API.post('/fidelizzazione', {azione:'invia-blocco', ids:el.map(b => b.id)});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Invio avviato: ' + r.totale + ' messaggi', 'ok');
    vaiA('fidelizzazione');
  },

  // nella scheda del cliente: spunta e canale
  /* v1.190.0 (08/10/2026) — LIVELLI E CANALI. Tre livelli: 📨 mailing list (solo newsletter del marketing),
     ⭐ fidelizzato (comunicazioni ricorrenti), 💎 fidelizzato attivo (in più: sentito ogni settimana, visto ogni mese).
     Canali a scelta multipla, ciascuno col suo consenso informato (data e modo). Per compatibilità col server
     restano «attiva» (= fidelizzato o attivo) e «canale» (whatsapp/email/entrambi, dai canali spuntati). */
  LIVELLI:{'':['—', 'Nessuno'], mailing:['📨', 'Mailing list'], fidelizzato:['⭐', 'Fidelizzato'], attivo:['💎', 'Fidelizzato attivo']},
  CANALI_MULTI:{whatsapp:'📱 WhatsApp', email:'✉️ Mail', mailing:'📨 Mailing list marketing', recall:'📞 Telefonata di recall'},
  MODI_CONSENSO:['al telefono', 'di persona', 'per mail', 'su WhatsApp', 'modulo firmato'],
  livelloDi(c){
    const f = c.fidelizzazione || {};
    if(this.LIVELLI[f.livello] && f.livello) return f.livello;
    return f.attiva ? 'fidelizzato' : '';
  },
  canaliDi(c){
    const f = c.fidelizzazione || {};
    if(f.canali) return f.canali;
    if(!f.attiva) return {};
    const k = f.canale || (c.telefono ? 'whatsapp' : 'email');
    return k === 'entrambi' ? {whatsapp:true, email:true} : {[k]:true};
  },
  /* scrive livello, canali, consenso e ramo; riallinea attiva/canale per il server */
  applica(c, {livello, canali, modo, ramo}){
    const f = Object.assign({}, c.fidelizzazione);
    if(livello !== undefined) f.livello = livello;
    if(canali){
      const prima = f.canali || {};
      f.canali = canali;
      f.consensi = f.consensi || {};
      Object.keys(canali).forEach(k => { if(canali[k] && !prima[k]) f.consensi[k] = {il:U.oggi(), modo:modo || 'al telefono'}; });
    }
    if(ramo) f.ramo = ramo;
    const lv = f.livello || '', cn = f.canali || {};
    f.attiva = lv === 'fidelizzato' || lv === 'attivo';
    f.canale = cn.whatsapp && cn.email ? 'entrambi' : cn.email && !cn.whatsapp ? 'email' : 'whatsapp';
    if(lv === 'mailing' && !cn.mailing){ f.canali = Object.assign({}, cn, {mailing:true}); f.consensi = f.consensi || {};
      if(!f.consensi.mailing) f.consensi.mailing = {il:U.oggi(), modo:modo || 'al telefono'}; }
    f.dal = f.dal || U.oggi();
    c.fidelizzazione = f;
  },
  riquadro(c){
    const lv = this.livelloDi(c), cn = this.canaliDi(c), cs = (c.fidelizzazione || {}).consensi || {};
    return `<div class="fd-scheda fd-multi">
      <div><b>Fidelizzazione</b>
        ${Object.entries(this.LIVELLI).map(([k, [i, t]]) => `<button class="b piccolo ${lv === k ? 'primario' : ''}" onclick="Fidelizzazione.salvaScheda('${c.id}', {livello:'${k}'})">${i} ${t}</button>`).join(' ')}</div>
      <div>${Object.entries(this.CANALI_MULTI).map(([k, t]) => `<label title="${cs[k] ? 'Consenso ' + U.esc(cs[k].modo) + ' il ' + U.data(cs[k].il) : 'Spunta = consenso informato raccolto oggi'}">
          <input type="checkbox" ${cn[k] ? 'checked' : ''} onchange="Fidelizzazione.salvaCanale('${c.id}', '${k}', this.checked)"> ${t}${cs[k] && cn[k] ? ' <small class="cl-origine">✓ ' + U.data(cs[k].il) + '</small>' : ''}</label>`).join(' ')}</div>
      <div><label>Consenso informato <select id="fd-modo">${this.MODI_CONSENSO.map(m => `<option>${m}</option>`).join('')}</select></label>
        <select title="Ramo della fidelizzazione" onchange="Fidelizzazione.salvaScheda('${c.id}', {ramo:this.value})">
        ${Object.entries(this.RAMI).map(([k, [ic, n]]) => `<option value="${k}" ${this.ramoDi(c) === k ? 'selected' : ''}>${ic} ${n}</option>`).join('')}</select></div></div>`;
  },
  async salvaScheda(cid, cosa){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    const modo = (document.getElementById('fd-modo') || {}).value;
    this.applica(c, Object.assign({modo}, cosa));
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso(cosa.ramo ? 'Ramo salvato: ' + this.RAMI[cosa.ramo][1] : 'Livello: ' + this.LIVELLI[this.livelloDi(c)][1], 'ok');
    Clienti.apri(cid);
  },
  async salvaCanale(cid, k, v){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    this.applica(c, {canali:Object.assign({}, this.canaliDi(c), {[k]:v}), modo:(document.getElementById('fd-modo') || {}).value});
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso(this.CANALI_MULTI[k] + (v ? ': consenso registrato' : ': tolto'), 'ok');
    Clienti.apri(cid);
  },
  // stessa regola del server (fidelizzazione.ramo_di): scelta a mano, altrimenti privato → privati, il resto → amministratori
  ramoDi(c){
    const r = (c.fidelizzazione || {}).ramo;
    if(this.RAMI[r]) return r;
    return ((c.tipoSoggetto || c.ruolo || '').toLowerCase() === 'privato') ? 'privati' : 'amministratori';
  },

  async imposta(cid, k, v){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    c.fidelizzazione = Object.assign({canale: c.telefono ? 'whatsapp' : 'email'}, c.fidelizzazione, {[k]:v, dal:(c.fidelizzazione || {}).dal || U.oggi()});
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso(k === 'attiva' ? (v ? '⭐ ' + c.nome + ' tra i fidelizzati (ramo ' + this.RAMI[this.ramoDi(c)][1] + ')' : c.nome + ' tolto dai fidelizzati')
      : k === 'ramo' ? 'Ramo salvato: ' + this.RAMI[v][1] : 'Canale salvato', 'ok');
    if(k === 'attiva') document.querySelectorAll('.fd-scheda select').forEach(s => s.disabled = !v);
  }
};

(function(){ const st0 = document.createElement('style'); st0.textContent = '.fd-mail-barra{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:6px 0 8px}'; document.head.appendChild(st0); })();
