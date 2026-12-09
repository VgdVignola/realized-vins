/* 🗓 Piano comunicazioni — v3.55.0 (21/10/2026, decisioni di Vincenzo: tutte sì, fino a fine gennaio 2027).
   Ogni lunedì alle 8:30 una comunicazione «di presenza» ai fidelizzati, alternando 💬 WhatsApp e ✉️ mail.
   Regole: si riceve sul canale con il consenso (chi ha un solo canale riceve ogni 2 settimane); salta chi è stato sentito
   nei 3 giorni prima del lunedì; giovedì si prepara, venerdì si approva (prova al 377 per WhatsApp).
   WhatsApp approvato: parte da solo il lunedì alle 8:30 (server, _piano_poller). Mail: la mandi da Outlook con «📋 Prepara l'invio»
   (MailAziendali) e la registri con «✓ Inviata da Outlook». Dati: dati/piano-comunicazioni.json. */
const PianoCom = {
  d: null, aperta: '',
  ICO: {whatsapp:'💬 WhatsApp', email:'✉️ Mail'},
  STATI: {da_preparare:['⚪', 'da preparare'], pronta:['🟡', 'pronta'], approvata:['🟢', 'approvata'], inviata:['✅', 'inviata']},
  GRUPPI: {amministratori:'🏢 Amministratori', privati:'🏠 Privati', tecnici:'📐 Tecnici'},

  async carica(){ try { this.d = await API.get('/piano-comunicazioni'); } catch(e){ this.d = {settimane:[]}; } },
  piu(d, n){ const x = new Date(d + 'T12:00'); x.setDate(x.getDate() + n); return x.toISOString().slice(0, 10); },

  sentito(c, lun){       // contatto personale nei 3 giorni prima del lunedì
    const da = this.piu(lun, -3), a = this.piu(lun, -1);
    return (c.seguiti || []).some(n => n.data >= da && n.data <= a && ['telefonata', 'incontro', 'sopralluogo', 'whatsapp', 'mail'].includes(n.tipo) && !(n.messaggio || {}).campagna);
  },
  consenso(c, k){
    const f = c.fidelizzazione || {}, cs = (f.consensi || {})[k];
    return !!((f.canali || {})[k] && cs && !(cs.scade && cs.scade < U.oggi()) && !(f.pausa || {})[k] && !f.esclusoConsenso && !(c.nienteInformative || {}).attivo && !c.cestino);
  },
  destinatari(w){
    const ks = w.canale === 'email' ? ['email', 'mailing'] : ['whatsapp'];
    const dentro = [], fuori = [];
    (STATO.clienti || []).forEach(c => {
      if(/TEST/.test(c.nome || '') || c.prova || (c.fidelizzazione || {}).prova) return;
      const k = ks.find(x => this.consenso(c, x)); if(!k) return;
      const ok = w.canale === 'email' ? !!Fidelizzazione.mailDi(c.id) : FidListe.idoneo(c, 'whatsapp');
      if(!ok) return fuori.push([c, 'recapito mancante']);
      if(this.sentito(c, w.data)) return fuori.push([c, 'sentito nei 3 giorni prima']);
      dentro.push({c, gruppo:FidListe.tipoDi(c)});
    });
    return {dentro, fuori};
  },

  async render(){
    await this.carica();
    const W = this.d.settimane || [], oggi = U.oggi();
    const prossima = W.find(w => w.data >= oggi && w.stato !== 'inviata');
    if(!this.aperta && prossima) this.aperta = prossima.id;
    return `<h1>🗓 Piano comunicazioni</h1>
      <p class="occhiello">Ogni <b>lunedì alle ${U.esc(this.d.ora || '08:30')}</b> una comunicazione ai fidelizzati, alternando 💬 WhatsApp e ✉️ mail.
        <b>Giovedì</b> prepari (insieme al piano di battaglia), <b>venerdì</b> approvi. Chi hai sentito nei 3 giorni prima salta il turno.
        Niente parte senza la tua approvazione.</p>
      ${await this.benvenuti()}
      ${this.cruscotto()}
      <div class="pc-lista">${W.map(w => this.scheda(w)).join('')}</div>`;
  },

  scheda(w){
    const [ic, st] = this.STATI[w.stato] || this.STATI.da_preparare, aperta = this.aperta === w.id;
    const testa = `<div class="pc-testa" onclick="PianoCom.aperta=PianoCom.aperta==='${w.id}'?'':'${w.id}';vaiA('pianocom')">
      <b>${U.data(w.data)}</b> <span class="pc-can ${w.canale}">${this.ICO[w.canale]}</span> <span>${U.esc(w.tema)}</span>
      <span class="rc-spazio"></span><span>${ic} ${st}</span>${w.esito ? `<small class="cl-origine"> · ${U.esc(w.esito)}</small>` : ''}</div>`;
    if(!aperta) return `<section class="scheda pc-w">${testa}</section>`;
    const {dentro, fuori} = this.destinatari(w);
    const perG = {}; dentro.forEach(x => perG[x.gruppo] = (perG[x.gruppo] || 0) + 1);
    const corpo = w.canale === 'whatsapp'
      ? Object.entries(this.GRUPPI).map(([g, n]) => `<div class="campo"><label>${n} ${perG[g] ? '· ' + perG[g] + ' destinatari' : ''}</label>
          <textarea class="pc-t" data-g="${g}" rows="4" style="width:100%">${U.esc((w.testi || {})[g] || '')}</textarea></div>`).join('')
        + '<small class="cl-origine">{nome} diventa il nome del destinatario. Prova sempre al 377 prima di approvare.</small>'
      : `<div class="campo"><label>Oggetto</label><input id="pc-ogg" value="${U.esc(w.oggetto || '')}" style="width:100%"></div>
         <div class="campo"><label>Testo (da incollare in Outlook, o usa il modello)</label><textarea id="pc-corpo" rows="9" style="width:100%">${U.esc(w.corpo || '')}</textarea></div>`;
    const az = w.canale === 'whatsapp'
      ? `<button class="b" onclick="PianoCom.salva('${w.id}')">💾 Salva i testi</button>
         <button class="b" onclick="PianoCom.prova('${w.id}')">📱 Prova al 377</button>
         ${w.stato === 'approvata'
           ? `<button class="b" onclick="PianoCom.stato('${w.id}','pronta')">↩ Togli l'approvazione</button>`
           : `<button class="b primario" onclick="PianoCom.approva('${w.id}')">✓ Approva: parte ${U.data(w.data)} alle ${U.esc(this.d.ora || '08:30')}</button>`}`
      : `<button class="b" onclick="PianoCom.salva('${w.id}')">💾 Salva</button>
         <button class="b" onclick="MailAziendali.copia(document.getElementById('pc-corpo').value)">📋 Copia il testo</button>
         <button class="b primario" onclick="PianoCom.mail('${w.id}')">📬 Prepara l'invio da Outlook</button>`;
    return `<section class="scheda pc-w aperta">${testa}
      <p class="cl-origine">Allegato consigliato: <b>${U.esc(w.allegato || '—')}</b> (Modelli stampabili / Materiale promozionale).</p>
      ${corpo}
      <p><b>${dentro.length} destinatari</b> ${Object.entries(perG).map(([g, n]) => U.esc(this.GRUPPI[g] || g) + ' ' + n).join(' · ')}
        ${fuori.length ? `<details><summary class="cl-origine">${fuori.length} esclusi</summary><small>${fuori.map(([c, m]) => U.esc(c.nome) + ' (' + m + ')').join(' · ')}</small></details>` : ''}
        <small class="cl-origine"> · l'elenco si ricalcola fino al momento dell'approvazione</small></p>
      <div class="azioni">${az}</div></section>`;
  },

  leggiTesti(){ const t = {}; document.querySelectorAll('.pc-t').forEach(x => t[x.dataset.g] = x.value); return t; },
  campi(w){
    if(w.canale === 'whatsapp') return {testi:this.leggiTesti()};
    return {oggetto:(document.getElementById('pc-ogg') || {}).value || '', corpo:(document.getElementById('pc-corpo') || {}).value || ''};
  },
  W(id){ return (this.d.settimane || []).find(x => x.id === id); },
  async salva(id, extra, zitto){
    const w = this.W(id); const campi = Object.assign(this.campi(w), extra || {});
    if(!extra && w.stato === 'da_preparare') campi.stato = 'pronta';
    const r = await API.post('/piano-comunicazioni', {id, campi});
    if(r.errore) return avviso(r.errore, 'err');
    if(!zitto) avviso('Salvato', 'ok');
    vaiA('pianocom'); return r;
  },
  async stato(id, s){ return this.salva(id, {stato:s, invio:null}); },
  async prova(id){
    const t = this.leggiTesti();
    if(!Object.values(t).every(x => x.trim())) return avviso('Scrivi il testo per ogni gruppo', 'err');
    const r = await API.post('/campagna-wa/avvia', {test:true, gruppi:Object.keys(t), testi:t, titolo:'Prova piano'});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Prova inviata al 377: un messaggio per gruppo', 'ok');
  },
  async approva(id){
    const w = this.W(id), {dentro} = this.destinatari(w), t = this.leggiTesti();
    if(!dentro.length) return avviso('Nessun destinatario', 'err');
    if(!Object.values(t).every(x => x.trim())) return avviso('Scrivi il testo per ogni gruppo', 'err');
    if(!confirm('Approvo il WhatsApp «' + w.tema + '» a ' + dentro.length + ' fidelizzati: parte da solo ' + U.data(w.data) + ' alle ' + (this.d.ora || '08:30') + '. Hai fatto la prova al 377?')) return;
    const dest = dentro.map(x => ({clienteId:x.c.id, nome:x.c.nome, numero:FidListe.recapito(x.c, 'whatsapp'), gruppo:x.gruppo}));
    await this.salva(id, {testi:t, stato:'approvata', invio:{destinatari:dest, approvataIl:new Date().toISOString()}}, true);
    avviso('Approvata: ' + dest.length + ' WhatsApp partono ' + U.data(w.data) + ' alle ' + (this.d.ora || '08:30'), 'ok');
  },
  async mail(id){
    const w = this.W(id), {dentro} = this.destinatari(w);
    await this.salva(id, this.campi(w), true);
    await MailAziendali.apri(dentro.map(x => x.c.id));
    const o = document.getElementById('ma-ogg'); if(o) o.value = w.oggetto || '';
    MailAziendali._dopo = async () => { await API.post('/piano-comunicazioni', {id, campi:{stato:'inviata', esito:'inviata da Outlook', inviataIl:new Date().toISOString()}}); vaiA('pianocom'); };
  },

  /* v3.56.0 — 🆕 benvenuto ai nuovi fidelizzati: un WhatsApp (presentazione + scheda contatto) e le 3 mail (modelli 1, 2, 4) */
  async benvenuti(){
    const m = await MailAziendali.carica(), ric = m.ricevuti || {}, MOD = ['1', '2', '4'];
    const fid = (STATO.clienti || []).filter(c => { const f = c.fidelizzazione || {}; return Object.values(f.canali || {}).some(Boolean) && !/TEST/.test(c.nome || '') && !c.cestino; });
    const manca = fid.map(c => ({c, wa:this.consenso(c, 'whatsapp') && !c.benvenutoWa && FidListe.idoneo(c, 'whatsapp'),
      mail:(this.consenso(c, 'email') || this.consenso(c, 'mailing')) && !!Fidelizzazione.mailDi(c.id) ? MOD.filter(k => !(ric[c.id] || []).includes(k)) : []}))
      .filter(x => x.wa || x.mail.length);
    if(!manca.length) return '<section class="scheda"><b>🆕 Benvenuto ai nuovi fidelizzati</b> · tutti accolti ✓</section>';
    const tutteMail = manca.filter(x => x.mail.length === 3).map(x => x.c.id);
    return `<section class="scheda"><h2>🆕 Benvenuto ai nuovi fidelizzati (${manca.length})</h2>
      <p class="cl-origine">Chi entra nella fidelizzazione riceve una comunicazione unica: 💬 WhatsApp di presentazione con la scheda contatto + ✉️ le 3 mail (modelli 1, 2 e 4).
        Su gestionale ogni mail e ogni WhatsApp risultano come comunicazioni a sé.</p>
      ${tutteMail.length > 1 ? `<button class="b primario" onclick="MailAziendali.apri(${JSON.stringify(tutteMail).replace(/"/g, '&quot;')}, {modelli:['1','2','4']})">📬 Le 3 mail a tutti i ${tutteMail.length} nuovi</button>` : ''}
      <table class="tab"><tr><th>Cliente</th><th>WhatsApp</th><th>Mail da ricevere</th><th></th></tr>
      ${manca.map(x => `<tr><td><a onclick="Clienti.apri('${x.c.id}')">${U.esc(x.c.nome)}</a>${(x.c.fidelizzazione || {}).dal ? `<br><small class="cl-origine">dal ${U.data(x.c.fidelizzazione.dal)}</small>` : ''}</td>
        <td>${x.wa ? `<button class="b piccolo giallo" onclick="Clienti.benvenuto('${x.c.id}')">👋 Benvenuto</button>` : (x.c.benvenutoWa ? '✅ ' + U.data(x.c.benvenutoWa) : '—')}</td>
        <td>${x.mail.length ? x.mail.map(k => 'modello ' + k).join(', ') : '✅'}</td>
        <td>${x.mail.length ? `<button class="b piccolo" onclick="MailAziendali.apri(['${x.c.id}'], {modelli:${JSON.stringify(x.mail).replace(/"/g, '&quot;')}})">📬 Mail</button>` : ''}</td></tr>`).join('')}</table></section>`;
  },

  /* cruscotto «sempre presenti»: ultime 8 settimane per fidelizzato */
  cruscotto(){
    const lun = d => { const x = new Date(d + 'T12:00'); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x.toISOString().slice(0, 10); };
    const sett = []; let l = lun(U.oggi()); for(let i = 0; i < 8; i++){ sett.unshift(l); l = this.piu(l, -7); }
    const fid = (STATO.clienti || []).filter(c => { const f = c.fidelizzazione || {}; return Object.values(f.canali || {}).some(Boolean) && !/TEST/.test(c.nome || ''); });
    if(!fid.length) return '';
    const IC = {mail:'✉️', whatsapp:'💬', telefonata:'📞', incontro:'🤝', sopralluogo:'🏢'};
    const cella = (c, s) => { const e = this.piu(s, 6);
      const t = [...new Set((c.seguiti || []).filter(n => n.data >= s && n.data <= e && IC[n.tipo]).map(n => IC[n.tipo]))];
      return `<td class="${t.length ? 'pc-ok' : (s <= U.oggi() ? 'pc-no' : '')}">${t.join('') || '—'}</td>`; };
    const scoperti = fid.filter(c => !(c.seguiti || []).some(n => n.data >= sett[7] && IC[n.tipo])).length;
    return `<section class="scheda"><details><summary><b>📊 Sempre presenti</b> · ${fid.length} fidelizzati · <span class="${scoperti ? 'fd-rit' : ''}">${scoperti} scoperti questa settimana</span></summary>
      <div class="fd-tab-wrap"><table class="fd-tab"><thead><tr><th>Cliente</th>${sett.map(s => `<th>${s.slice(8, 10)}/${s.slice(5, 7)}</th>`).join('')}</tr></thead>
      <tbody>${fid.map(c => `<tr><td><a onclick="Clienti.apri('${c.id}')">${U.esc(c.nome)}</a></td>${sett.map(s => cella(c, s)).join('')}</tr>`).join('')}</tbody></table></div></details></section>`;
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `.pc-testa{display:flex;gap:10px;align-items:center;cursor:pointer;flex-wrap:wrap}
  .pc-w{padding:10px 14px}.pc-w.aperta{border-left:4px solid var(--blu,#1e3a8a)}
  .pc-can{border-radius:999px;padding:1px 9px;font-size:12px;font-weight:700}.pc-can.whatsapp{background:#dcfce7;color:#166534}.pc-can.email{background:#dbeafe;color:#1e3a8a}
  td.pc-ok{background:#ecfdf5;text-align:center}td.pc-no{background:#fef2f2;text-align:center;color:#b91c1c}`;
  document.head.appendChild(st);
})();
