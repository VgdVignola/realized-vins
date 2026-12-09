/* 📤 Condividi — v3.5 (18/10/2026, decisioni di Vincenzo: ovunque, link 7 giorni anche pubblici).
   Condividi.apri({percorso | stampabile, titolo, clienteId, nome, testo}) → cosa (PDF/Word) · a chi (cliente, numero/mail, me) · come
   (WhatsApp con allegato, mail .eml per Outlook, link + QR valido 7 giorni anche dal Funnel pubblico, Telegram a me). Niente parte senza clic;
   ogni condivisione resta nel diario del cliente. */
const Condividi = {
  x:null, cl:null,
  apri(o){
    this.x = Object.assign({}, o); this.cl = o.clienteId ? (STATO.clienti || []).find(c => c.id === o.clienteId) : null;
    const c = this.cl || {}, tel = ((c.fidelizzazione || {}).recapiti || {}).whatsapp || c.telefono || '';
    const testo = o.testo || ('Buongiorno' + (c.nome ? ' ' + c.nome.split(' ')[0] : '') + ', le invio «' + (o.titolo || 'il documento') + '».');
    modale(`<h3>📤 Condividi · ${U.esc(o.titolo || '')}</h3>
      <div class="campo"><label>A chi</label>
        <input id="cd-cerca" placeholder="cerca un cliente (nome o telefono)…" value="${U.esc(c.nome || '')}" oninput="Condividi.cerca(this.value)">
        <div id="cd-ris"></div></div>
      <div class="griglia g2"><div class="campo"><label>WhatsApp (numero)</label><input id="cd-num" value="${U.esc(tel)}" placeholder="+39 3…"></div>
        <div class="campo"><label>Mail</label><input id="cd-mail" value="${U.esc(c.email || '')}"></div></div>
      <div class="campo"><label>Messaggio</label><textarea id="cd-testo" rows="3" style="width:100%">${U.esc(testo)}</textarea></div>
      <div class="griglia g2">
        <button class="b primario" onclick="Condividi.invia('wa')">📱 WhatsApp con il file</button>
        <button class="b" onclick="Condividi.eml()">✉️ Mail per Outlook (.eml)</button>
        <button class="b" onclick="Condividi.invia('link')">🔗 Link + QR (7 giorni)</button>
        <button class="b" onclick="Condividi.invia('telegram')">✈️ A me su Telegram</button></div>
      <div id="cd-esito" style="margin-top:10px"></div>
      <div class="azioni"><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  cerca(q){
    q = (q || '').toLowerCase().trim(); const el = document.getElementById('cd-ris'); if(!el) return;
    if(q.length < 2){ el.innerHTML = ''; return; }
    const r = (STATO.clienti || []).filter(c => (c.nome || '').toLowerCase().includes(q) || (c.telefono || '').replace(/\D/g, '').includes(q.replace(/\D/g, '') || '§')).slice(0, 6);
    el.innerHTML = r.map(c => `<div class="azioni" style="padding:2px 0"><span style="flex:1">${U.esc(c.nome)} <small>${U.esc(c.telefono || '')} ${U.esc(c.email || '')}</small></span>
      <button class="b piccolo" onclick="Condividi.scegli('${c.id}')">scegli</button></div>`).join('');
  },
  scegli(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return; this.cl = c; this.x.clienteId = id;
    const g = i => document.getElementById(i);
    g('cd-cerca').value = c.nome; g('cd-ris').innerHTML = '';
    g('cd-num').value = ((c.fidelizzazione || {}).recapiti || {}).whatsapp || c.telefono || ''; g('cd-mail').value = c.email || '';
    g('cd-testo').value = 'Buongiorno ' + (c.nome || '').split(' ')[0] + ', le invio «' + (this.x.titolo || 'il documento') + '».';
  },
  corpo(az){ const g = i => (document.getElementById(i) || {}).value || '';
    return {azione:az, percorso:this.x.percorso, stampabile:this.x.stampabile, titolo:this.x.titolo, clienteId:this.x.clienteId || '', numero:g('cd-num'), email:g('cd-mail'), testo:g('cd-testo')}; },
  async invia(az){
    const b = this.corpo(az), es = document.getElementById('cd-esito');
    if(az === 'wa' && !confirm('Invio «' + (b.titolo || 'documento') + '» su WhatsApp a ' + b.numero + '?')) return;
    es.innerHTML = '<p class="cl-origine">Un momento…</p>';
    const r = await API.post('/condividi', b).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ es.innerHTML = '<div class="box rosso">⚠ ' + U.esc(r.errore) + '</div>'; return; }
    if(az === 'link') es.innerHTML = `<div class="box verde"><div style="display:flex;gap:12px;align-items:center"><div style="width:140px">${r.qr}</div>
      <div><small style="word-break:break-all">${U.esc(r.url)}</small><br><small>valido fino al ${U.esc((r.scade || '').replace('T', ' '))}</small><br>
      <button class="b piccolo" onclick="navigator.clipboard.writeText('${U.esc(r.url)}');avviso('Link copiato','ok')">📋 Copia</button></div></div></div>`;
    else es.innerHTML = '<div class="box verde">✅ ' + (az === 'wa' ? 'Inviato su WhatsApp' : 'Inviato a te su Telegram') + '</div>';
  },
  async eml(){
    const b = this.corpo('eml');
    const res = await fetch('/api/condividi/eml', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(Object.assign(b, {oggetto:'Realized Group | ' + (b.titolo || '')}))});
    if(!res.ok) return avviso('File non trovato', 'err');
    const a = document.createElement('a'); a.href = URL.createObjectURL(await res.blob()); a.download = U.oggi() + '_' + (b.titolo || 'documento').slice(0, 30).replace(/[^\w]+/g, '-') + '_da-inviare.eml'; a.click();
    document.getElementById('cd-esito').innerHTML = '<div class="box verde">⬇ Mail pronta con il file allegato: doppio clic → Outlook → Inoltra → Invia</div>';
  },
};
