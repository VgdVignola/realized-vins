/* VinS Realized v0.7.0 — Collegamenti: numeri WhatsApp (QR), account Gmail (Composio) e bot Telegram del progetto.
   Tutto nuovo e separato: nessun numero, casella o bot di altri programmi. L'invio resta sempre un'azione esplicita. */

const Collegamenti = {
  c:null, tg:null, gm:null,

  async scollega(chat, nome){
    if(!confirm('Scollegare «' + nome + '»? Non potrà più usare il bot e riceverà un avviso. Per rientrare serviranno il codice e la tua approvazione.')) return;
    await API.post('/vgdv/scollega', {chat}); avviso('Chat scollegata', 'ok'); vaiA('collegamenti');
  },
  async nuovoCodice(ruolo){
    if(!confirm('Creare un nuovo codice? Il vecchio non funzionerà più; le chat già abbinate restano abbinate.')) return;
    await API.post('/vgdv/nuovo-codice', {ruolo}); avviso('Nuovo codice creato', 'ok'); vaiA('collegamenti');
  },
  async richiesta(chat, ok, nome){
    if(!confirm(ok ? 'Far entrare «' + nome + '» nel bot?' : 'Rifiutare la richiesta di «' + nome + '»?')) return;
    const r = await API.post('/vgdv/richiesta', {chat, ok}); r.errore ? avviso(r.errore, 'err') : avviso(ok ? 'Ingresso approvato' : 'Richiesta rifiutata', 'ok'); vaiA('collegamenti', true);
  },
  async ruolo(chat, ruolo){
    if(!confirm('Passare questa chat a «' + ruolo + '»?' + (ruolo === 'utente' ? ' Potrà usare schede, domande, moduli e registrare esiti sui Comuni affidati.' : ' Avrà accesso completo.'))) return;
    const r = await API.post('/vgdv/ruolo', {chat, ruolo: ruolo === 'utente' ? 'utente' : 'admin'}); if(r.errore) alert(r.errore); vaiA('collegamenti');
  },

  async render(){
    try { this.c = await API.get('/canali'); } catch(e){ this.c = {whatsapp:[], email:{caselle:[]}}; }
    try { this.tg = await API.get('/telegram/stato'); } catch(e){ this.tg = {}; }
    try { this.vg = await API.get('/vgdv/codice'); } catch(e){ this.vg = null; }
    try { const a = await API.get('/vgdv/abbinate'); this.ch = a.chat || []; this.rich = a.richieste || []; } catch(e){ this.ch = []; this.rich = []; }
    setTimeout(() => this.aggiorna(), 4000);
    const wa = this.c.whatsapp || [], caselle = ((this.c.email || {}).caselle) || [];
    return `<h1>Collegamenti</h1>
      <p class="occhiello">I canali del progetto realized: <b>numeri, caselle e bot nuovi</b>, separati da qualsiasi altro lavoro.
        Nessun messaggio parte da solo: le bozze si approvano una per una.</p>

      <h2>📱 WhatsApp</h2>
      ${wa.map(w => `<div class="box"><b>${U.esc(w.nome)}</b> · ${w.connesso ? '🟢 collegato ' + U.esc(w.numero || '') : w.processoAttivo ? '🟡 in attesa del QR' : '⚪ spento'}
        <div class="azioni"><button class="b piccolo primario" onclick="Collegamenti.qr('${w.linea}')">Collega con QR</button>
          ${w.connesso ? `<button class="b piccolo" onclick="Collegamenti.wa('${w.linea}',false)">Spegni</button>` : ''}</div>
        ${!w.connesso && w.qr ? `<p>Sul telefono del numero da collegare: WhatsApp › ⋮ › <b>Dispositivi collegati</b> › Collega un dispositivo, poi inquadra (si rinnova ogni ~20 s):</p><img src="${w.qr}" alt="QR" style="width:260px">` : ''}</div>`).join('')}
      <div class="azioni"><input id="cg-wa-nome" placeholder="Nome del numero (es. Realized 2)"><button class="b" onclick="Collegamenti.waNuovo()">+ Aggiungi numero</button></div>

      <h2>✉️ Gmail (tramite Composio)</h2>
      ${caselle.length ? caselle.map(m => `<div class="box"><b>${U.esc(m.indirizzo || m.id)}</b> · account «${U.esc(m.account || m.id)}» · ${m.attivo ? '🟢 letta da VinS' : '⏸ in pausa'}
        <div class="azioni"><button class="b piccolo" onclick="Collegamenti.mail('${U.esc(m.id)}',${!m.attivo})">${m.attivo ? 'Metti in pausa' : 'Attiva la lettura'}</button></div></div>`).join('') : '<div class="vuoto-msg">Nessuna casella.</div>'}
      <div class="box"><b>Collega un nuovo account Gmail</b>
        <p class="cl-origine">Scegli un nome breve (es. <i>realized</i>): si apre la pagina di Google per autorizzare l'account; poi torna qui e premi «Aggiorna».</p>
        <div class="azioni"><input id="cg-alias" placeholder="realized"><button class="b primario" onclick="Collegamenti.mailNuovo()">Collega account</button>
          <button class="b fantasma" onclick="vaiA('collegamenti',true)">Aggiorna</button></div><div id="cg-mail-esito"></div></div>

      <h2>✈️ Telegram</h2>
      <div class="box">${this.tg.configurato ? `<b>Bot @${U.esc(this.tg.username)}</b> (${U.esc(this.tg.nome)}) · ${this.tg.attivo ? '🟢 riceve i messaggi' : '⏸ in pausa'}
          <div class="azioni"><button class="b piccolo" onclick="Collegamenti.tgAttiva(${!this.tg.attivo})">${this.tg.attivo ? 'Metti in pausa' : 'Attiva la ricezione'}</button>
          <a class="b piccolo fantasma" target="_blank" href="https://t.me/${U.esc(this.tg.username)}">Apri il bot</a></div>`
        : `<b>Nessun bot collegato.</b>`}
        <p class="cl-origine">${U.esc(this.tg.istruzioni || '')}</p>
        <div class="azioni"><input id="cg-tg" type="password" placeholder="Token del bot (123456:ABC…)" style="min-width:320px"><button class="b primario" onclick="Collegamenti.tgSalva()">Collega bot</button></div>
        <p class="cl-origine">I messaggi delle chat non abbinate finiscono in Messaggi come conversazioni «telegram»; le risposte si inviano solo con un tuo clic.</p></div>
      <h2>🎙 VgdV · assistente per le trasferte (Telegram)</h2>
      <div class="box">${this.vg ? `Per abbinare il tuo Telegram: apri il bot${this.tg.username ? ` <a target="_blank" href="https://t.me/${U.esc(this.tg.username)}">@${U.esc(this.tg.username)}</a>` : ''} e scrivi
        <div style="margin:6px 0">🔑 <b>Amministratore</b> (tu, accesso completo): <code style="font-size:16px">/vgdv ${U.esc(this.vg.codice)}</code> · abbinati: <b>${this.vg.abbinate}</b></div>
        <div style="margin:6px 0">👥 <b>Consulenti</b> (schede, domande, moduli, esiti e note sui Comuni affidati a loro): <code style="font-size:16px">/vgdv ${U.esc(this.vg.codiceUtenti)}</code> · abbinati: <b>${this.vg.utenti}</b></div>` : ''}
        <p class="cl-origine">Il codice da solo non basta: chi lo scrive entra solo dopo la tua approvazione, qui o su Telegram.</p>
        ${(this.rich || []).length ? `<h3 style="margin:10px 0 4px">🔐 Richieste di ingresso</h3>${this.rich.map(x => `<div style="margin:6px 0"><b>${U.esc(x.nome)}</b> ${x.username ? '@' + U.esc(x.username) : ''} <small style="color:#555">· id ${U.esc(x.chat)}</small> · ${x.ruolo === 'amministratore' ? '<b>amministratore</b>' : 'collaboratore'} · ${x.stato === 'attesa' ? 'in attesa' : 'rifiutata'}
          <button class="b piccolo primario" data-chat="${U.esc(x.chat)}" data-nome="${U.esc(x.nome)}" onclick="Collegamenti.richiesta(this.dataset.chat, true, this.dataset.nome)">Approva</button>${x.stato === 'attesa' ? ` <button class="b piccolo" data-chat="${U.esc(x.chat)}" data-nome="${U.esc(x.nome)}" onclick="Collegamenti.richiesta(this.dataset.chat, false, this.dataset.nome)">Rifiuta</button>` : ''}</div>`).join('')}` : ''}
        <h3 style="margin:10px 0 4px">Chat abbinate (<span title="Chi è in elenco vede gli stessi dati tuoi">${(this.ch || []).length}</span>)</h3>
        <table style="width:100%;font-size:13px">${(this.ch || []).map(x => `<tr><td><b>${U.esc(x.nome || '—')}</b> ${x.username ? '@' + U.esc(x.username) : ''} <small style="color:#777">· id ${U.esc(x.chat)}</small> <span style="background:${x.ruolo === 'utente' ? '#e8f0ff' : '#ffe9c2'};border-radius:8px;padding:1px 7px;font-weight:700;color:#111">${x.ruolo === 'utente' ? '👥 consulente' : '🔑 amministratore'}</span></td><td align="right"><button class="b piccolo" onclick="Collegamenti.ruolo('${U.esc(x.chat)}', '${x.ruolo === 'utente' ? 'amministratore' : 'utente'}')">${x.ruolo === 'utente' ? '→ Amministratore' : '→ Consulente'}</button> <button class="b piccolo" onclick="Collegamenti.scollega('${U.esc(x.chat)}', '${U.esc(x.nome || x.chat)}')">⛔ Scollega</button></td></tr>`).join('') || '<tr><td>Nessuna chat abbinata</td></tr>'}</table>
        <div class="azioni"><button class="b piccolo" onclick="Collegamenti.nuovoCodice('amministratore')" title="Il vecchio codice smette di funzionare; le chat già abbinate restano">🔄 Nuovo codice amministratore</button> <button class="b piccolo" onclick="Collegamenti.nuovoCodice('utenti')" title="Il vecchio codice dei consulenti smette di funzionare; le chat già abbinate restano">🔄 Nuovo codice consulenti</button></div>
        <p class="cl-origine">Poi chiedi scrivendo o con un <b>vocale</b>: referenti e telefoni dei Comuni, ufficio fatture, spese, contratti, norme del second brain,
        «10 vicini in auto» (anche mandando la 📍 posizione), «mandami la scheda PDF di …». Gli invii WhatsApp ad altri numeri partono solo dopo il tuo «sì».
        Il bot deve essere collegato e con la ricezione attiva.</p></div>`;
  },

  async aggiorna(){
    if(location.hash.split('~')[0] !== '#collegamenti') return;
    const prima = JSON.stringify((this.c.whatsapp || []).map(w => [w.qr, w.connesso]));
    try { const c = await API.get('/canali'); if(JSON.stringify((c.whatsapp || []).map(w => [w.qr, w.connesso])) !== prima) return vaiA('collegamenti', true); } catch(e){}
    setTimeout(() => this.aggiorna(), 4000);
  },
  async qr(id){ const r = await API.post('/canali/wa/ricollega', {id, modo:'qr'}); r.errore ? avviso(r.errore, 'err') : (avviso('QR in arrivo…', 'ok'), setTimeout(() => vaiA('collegamenti', true), 4000)); },
  async wa(id, attivo){ await API.post('/canali/wa/attiva', {id, attivo}); vaiA('collegamenti', true); },
  async waNuovo(){ const nome = document.getElementById('cg-wa-nome').value; const r = await API.post('/canali/wa/aggiungi', {nome}); r.errore ? avviso(r.errore, 'err') : setTimeout(() => vaiA('collegamenti', true), 3000); },
  async mail(id, attivo){ await API.post('/canali/mail/attiva', {id, attivo}); vaiA('collegamenti', true); },
  async mailNuovo(){
    const alias = document.getElementById('cg-alias').value;
    const r = await API.post('/canali/mail/aggiungi', {nuovo:true, alias});
    const el = document.getElementById('cg-mail-esito');
    if(r.errore) return avviso(r.errore, 'err');
    if(r.url){ window.open(r.url, '_blank'); el.innerHTML = `<p>Se la pagina non si è aperta: <a href="${U.esc(r.url)}" target="_blank">autorizza l'account Google</a>, poi premi «Aggiorna».</p>`; }
    else el.innerHTML = '<p>Account aggiunto.</p>';
  },
  async tgSalva(){ const r = await API.post('/telegram/salva', {chiave:document.getElementById('cg-tg').value}); r.errore ? avviso(r.errore, 'err') : (avviso('Bot @' + r.username + ' collegato', 'ok'), vaiA('collegamenti', true)); },
  async tgAttiva(a){ const r = await API.post('/telegram/attiva', {attivo:a}); r.errore ? avviso(r.errore, 'err') : vaiA('collegamenti', true); },
};
