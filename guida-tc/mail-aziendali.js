/* 📬 Mail aziendali (Outlook) — v3.54.0 (21/10/2026, decisioni di Vincenzo: 1 sì · 2 sì · 3 sì · 4 no · 5 sì).
   La casella aziendale non è collegata (serve l'ok dell'IT): le mail partono da Outlook con il tuo clic, VinS le registra.
   - «📋 Copia le mail per Outlook» apre la campagna: modelli (1, 2, 4), oggetto, indirizzi da incollare in Ccn,
     vgdvignola@gmail.com nel campo A (la copia arriva alla Gmail VgdV, già collegata: è la prova dell'invio);
   - «✓ Inviata da Outlook»: nota nel diario di ogni destinatario (→ «SMS - Email» in Da caricare su gestionale) e campagna archiviata;
   - in Comunicazioni il riquadro «📬 Mail aziendali»: campagne, verifica con la copia arrivata in Gmail, chi non ha ancora
     ricevuto un modello. */
const MailAziendali = {
  GMAIL: 'vgdvignola@gmail.com',
  d: null,

  async carica(){ try { this.d = await API.get('/campagne-mail'); } catch(e){ this.d = {campagne:[], modelli:{}, ricevuti:{}}; } return this.d; },

  async apri(ids, opz){
    this._dopo = null;
    const pre = (opz || {}).modelli || [];
    ids = [...new Set(ids || [])];
    if(!ids.length) return avviso('Seleziona almeno un cliente', 'err');
    await this.carica();
    const righe = ids.map(id => ({id, c:STATO.clienti.find(x => x.id === id) || {}, mail:Fidelizzazione.mailDi(id)}));
    const con = [], visti = new Set();
    righe.forEach(r => { const m = (r.mail || '').trim().toLowerCase(); if(m && !visti.has(m)){ visti.add(m); con.push(r); } });
    const senza = righe.filter(r => !r.mail);
    const doppi = righe.length - senza.length - con.length;
    this._dest = con.map(r => ({id:r.id, nome:r.c.nome, mail:r.mail.trim().toLowerCase()}));
    const ccn = this._dest.map(x => x.mail).join('; ');
    const mod = Object.entries(this.d.modelli || {});
    const gia = k => this._dest.filter(x => ((this.d.ricevuti || {})[x.id] || []).includes(k)).length;
    modale(`<h3>📬 Mail da Outlook a ${con.length} client${con.length === 1 ? 'e' : 'i'}</h3>
      <div class="campo"><label>Modelli che invii</label>${mod.map(([k, n]) => `<label style="margin-right:12px"><input type="checkbox" class="ma-mod" value="${k}" ${pre.includes(k) ? 'checked' : ''}> ${U.esc(n)}
        ${gia(k) ? `<small class="cl-origine">(già ricevuto da ${gia(k)})</small>` : ''}</label>`).join('')}</div>
      <div class="campo"><label>Oggetto (facoltativo)</label><input id="ma-ogg" placeholder="come in Outlook"></div>
      <ol class="ma-passi">
        <li>In Outlook: <b>Nuovo messaggio da modello</b> e scegli il modello.</li>
        <li>Campo <b>A</b>: il tuo indirizzo aziendale <code>vgdvignola@gmail.com</code> <button class="b piccolo" onclick="MailAziendali.copia('vgdvignola@gmail.com')">📋 Copia</button>
          <small class="cl-origine">nessuna copia verso caselle esterne: senza l'ok dell'IT la Gmail VgdV non si usa</small></li>
        <li>Campo <b>Ccn</b>: gli indirizzi dei clienti <button class="b piccolo primario" onclick="MailAziendali.copia(document.getElementById('ma-ccn').value)">📋 Copia gli indirizzi</button>
          <textarea id="ma-ccn" rows="3" style="width:100%;margin-top:4px" onclick="this.select()">${U.esc(ccn)}</textarea></li>
        <li>Invia da Outlook, poi torna qui e premi <b>✓ Inviata da Outlook</b>.</li></ol>
      ${senza.length ? `<p class="cl-origine">Senza mail in scheda (${senza.length}): ${senza.map(r => U.esc(r.c.nome || r.id)).join(', ')}</p>` : ''}
      ${doppi ? `<p class="cl-origine">Indirizzi doppi tolti: ${doppi}</p>` : ''}
      <div class="azioni"><button class="b primario" onclick="MailAziendali.inviata()">✓ Inviata da Outlook</button>
        <button class="b" onclick="chiudiModale()">Chiudi senza registrare</button></div>`);
    this.copia(ccn, true);
  },

  async copia(testo, zitto){
    try { await navigator.clipboard.writeText(testo); }
    catch(e){ const t = document.createElement('textarea'); t.value = testo; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); }
    if(!zitto) avviso('Copiato', 'ok');
  },

  async inviata(){
    const modelli = [...document.querySelectorAll('.ma-mod:checked')].map(x => x.value);
    if(!modelli.length && !confirm('Nessun modello spuntato: registro comunque l’invio?')) return;
    const ogg = (document.getElementById('ma-ogg') || {}).value || '';
    const nomi = modelli.map(k => (this.d.modelli || {})[k] || k);
    const r = await API.post('/campagne-mail', {modelli, oggetto:ogg, destinatari:this._dest, ccn:''});
    if(r.errore) return avviso(r.errore, 'err');
    const ora = new Date().toTimeString().slice(0, 5);
    const testo = ('Mail da Outlook aziendale' + (modelli.length ? ' con i modelli ' + modelli.join(', ') + ': ' + nomi.map(n => n.replace(/^\d_/, '').replace(/-/g, ' ')).join(', ') : '') + (ogg ? ' · ' + ogg : '')).slice(0, 110);
    // v3.56.0: ogni mail (un modello = una mail) è una comunicazione a sé nel diario e su gestionale
    const voci = modelli.length ? modelli.map((k, i) => [k, nomi[i]]) : [['', '']];
    for(const x of this._dest){
      const c = STATO.clienti.find(y => y.id === x.id); if(!c) continue;
      voci.forEach(([k, n], i) => {
        const t = k ? ('Mail da Outlook aziendale · modello ' + k + ': ' + n.replace(/^\d_/, '').replace(/-/g, ' ') + (ogg ? ' · ' + ogg : '')).slice(0, 110) : testo;
        (c.seguiti = c.seguiti || []).push({id:U.id(), creato:new Date().toISOString(), data:U.oggi(), ora, durata:0, tipo:'mail', esito:'inviato',
          argomenti:[], testo:t, azioni:[], fasePiramide:'', sottoprodotti:[], modificato:new Date().toISOString(), daAttivita:true,
          messaggio:{canale:'email', destinatario:x.mail, oggetto:ogg || n || '', modello:k, da:'vgdvignola@gmail.com (Outlook)', campagna:r.campagna.id}});
      });
    }
    const rs = await API.post('/clienti', {clienti:STATO.clienti});
    chiudiModale();
    if(rs && rs.errore) return avviso('Campagna salvata, note non salvate: ' + rs.errore, 'err');
    if(this._dopo){ const f = this._dopo; this._dopo = null; try { await f(); } catch(e){} }
    avviso('Registrate: ' + this._dest.length * voci.length + ' mail (' + voci.length + ' per cliente) · nel diario e in Da caricare su gestionale', 'ok');
  },

  /* riquadro in Comunicazioni */
  box(){ setTimeout(() => this.disegna(), 0); return '<section class="scheda" id="ma-box"><h2>📬 Mail aziendali (Outlook)</h2><p class="cl-origine">Carico…</p></section>'; },
  async disegna(){
    const el = document.getElementById('ma-box'); if(!el) return;
    const d = await this.carica();
    const lista = (STATO.clienti || []).filter(c => { const f = c.fidelizzazione || {}; return ((f.canali || {}).email || (f.canali || {}).mailing) && !/TEST/.test(c.nome || ''); });
    const manca = Object.entries(d.modelli || {}).map(([k, n]) => [n, lista.filter(c => !((d.ricevuti || {})[c.id] || []).includes(k))]);
    el.innerHTML = `<h2>📬 Mail aziendali (Outlook)</h2>
      <p class="cl-origine">Le mail partono da Outlook; VinS le registra con «✓ Inviata da Outlook» (da Fidelizzazione o dalla tabella Clienti: «📋 Copia mail»).
        Senza l'autorizzazione dell'IT nessuna copia va su caselle esterne: la campagna è registrata da te; le risposte si trascinano in VinS (file .eml).</p>
      ${(d.campagne || []).length ? `<table class="tab"><tr><th>Data</th><th>Modelli</th><th>Destinatari</th><th>Oggetto</th><th>Verifica</th></tr>
        ${d.campagne.map(c => `<tr><td>${U.data(c.data)} ${U.esc(c.ora || '')}</td><td>${(c.modelli || []).map(k => U.esc((d.modelli || {})[k] || k)).join('<br>') || '—'}</td>
          <td title="${U.esc((c.destinatari || []).map(x => x.nome + ' <' + x.mail + '>').join('\n'))}">${(c.destinatari || []).length}</td><td>${U.esc(c.oggetto || '—')}</td>
          <td>${(c.verifica || []).length ? '✅ copia arrivata in Gmail (' + c.verifica.length + ')' : (c.ccn ? '⏳ copia non ancora vista' : '✓ registrata')}</td></tr>`).join('')}</table>`
        : '<div class="vuoto-msg">Nessuna campagna registrata.</div>'}
      <h3 style="margin-top:12px">Chi non ha ancora ricevuto (liste Mail e Mailing)</h3>
      ${manca.map(([n, cl]) => `<p><b>${U.esc(n)}</b>: ${cl.length ? cl.length + ' — ' + cl.slice(0, 12).map(c => U.esc(c.nome)).join(', ') + (cl.length > 12 ? '…' : '')
        + ` <button class="b piccolo" onclick="MailAziendali.apri(${JSON.stringify(cl.map(c => c.id)).replace(/"/g, '&quot;')})">📋 Prepara l'invio</button>` : 'tutti ✓'}</p>`).join('')}`;
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `.ma-passi{margin:8px 0 8px 18px;display:grid;gap:8px}.ma-passi code{background:#F2F4F8;padding:1px 6px;border-radius:6px}`;
  document.head.appendChild(st);
})();
