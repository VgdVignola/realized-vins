/* v3.64.0 — Recupero degli appuntamenti: ogni incontro e sopralluogo dal 07/09/2026 deve avere il suo
   «Appuntamento preso» su gestionale, con la data in cui è stato preso. Qui li controlli uno per uno:
   ✓ Conferma → la riga va in «Da caricare su gestionale» (si carica con lo script, Salva lo premi tu). */
const RecuperoApp = {
  d:null, tutti:false,
  CANALI:['telefono', 'WhatsApp', 'di persona', 'QR', 'mail'],
  async render(){
    try { this.d = await API.get('/albert/recupero-appuntamenti'); } catch(e){ return '<h1>Recupero appuntamenti</h1><div class="vuoto-msg">Server non raggiungibile.</div>'; }
    const c = this.d.candidati || [];
    const daFare = x => !x.scelta && !(x.appuntamento && !x.appuntamento.automatico) && !x.doppioneDi;
    const righe = this.tutti ? c : c.filter(daFare);
    const nomi = (STATO.clienti || []).map(k => `<option value="${U.esc(k.nome)}">`).join('');
    const it = g => g ? g.slice(8, 10) + '/' + g.slice(5, 7) : '';
    return `<h1>📅 Recupero appuntamenti</h1>
      <p class="occhiello">Ogni <b>incontro</b> e <b>sopralluogo</b> dal ${it(this.d.dal)}/2026 deve avere prima il suo <b>Appuntamento preso</b> su gestionale,
        con la data in cui l’hai preso. Controlla cliente e data, poi <b>✓ Conferma</b>: la riga va in «Da caricare su gestionale».</p>
      <p><b>${c.filter(daFare).length}</b> da sistemare su ${c.length} ·
        <label><input type="checkbox" ${this.tutti ? 'checked' : ''} onchange="RecuperoApp.tutti=this.checked;vaiA('recupero-app',true)"> mostra anche quelli già a posto</label></p>
      <datalist id="ra-clienti">${nomi}</datalist>
      <table class="tab"><tr><th>Incontro</th><th>Voce</th><th>Cliente</th><th>Appuntamento oggi</th><th>Preso il</th><th>Canale</th><th></th></tr>
      ${righe.map((x, i) => {
        const s = x.scelta || {}, a = x.appuntamento;
        const preso = s.presoIl || x.presoIlAgenda || x.presoIlProposto || x.giorno;
        const stato = s.stato ? {conferma:'✅ confermato', gia_albert:'☑️ già su gestionale', no:'🚫 non è un sottoprodotto', doppione:'⧉ doppione'}[s.stato] : '';
        return `<tr data-i="${c.indexOf(x)}" class="${s.stato ? 'ab-fatto' : ''}">
          <td style="white-space:nowrap"><b>${it(x.giorno)}</b> ${U.esc(x.ora)}<br><small>${x.tipo === 'sopralluogo' ? '🏢 sopralluogo' : '🤝 incontro'}</small></td>
          <td>${U.esc(x.titolo)}${x.luogo && !x.titolo.includes(x.luogo) ? '<br><small>' + U.esc(x.luogo) + '</small>' : ''}
            ${x.statoAgenda ? '<br><small>agenda: ' + U.esc(x.statoAgenda) + '</small>' : ''}${x.doppioneDi ? '<br><small class="sem-giallo">⧉ stesso cliente e giorno di «' + U.esc(x.doppioneDi.slice(0, 40)) + '»</small>' : ''}</td>
          <td><input list="ra-clienti" class="ra-cl" value="${U.esc(s.clienteNome || x.clienteNome)}" placeholder="scegli il cliente" style="min-width:180px">
            ${x.clienteProposto && !s.stato ? '<br><small class="cl-origine">proposto dal titolo: controlla</small>' : ''}</td>
          <td><small>${a ? (a.automatico ? '🟡 proposta automatica' : '🟢 ' + U.esc(a.fonte)) + ' · ' + it(a.data) + (a.caricato ? ' · caricato' : '') : '🔴 nessuno'}
            ${x.contatto ? '<br>ultimo contatto: ' + U.esc(x.contatto) : ''}</small></td>
          <td><input type="date" class="ra-preso" value="${U.esc(preso)}"></td>
          <td><select class="ra-can">${this.CANALI.map(k => `<option ${(s.canale || 'telefono') === k ? 'selected' : ''}>${k}</option>`).join('')}</select></td>
          <td style="white-space:nowrap">${stato ? `<small>${stato}</small><br><button class="b piccolo" onclick="RecuperoApp.scegli(this,'togli')">↺ rifai</button>` : `
            <button class="b piccolo primario" onclick="RecuperoApp.scegli(this,'conferma')">✓ Conferma</button>
            <button class="b piccolo" onclick="RecuperoApp.scegli(this,'gia_albert')" title="È già su gestionale: la riga si segna come caricata">☑️ Già su gestionale</button><br>
            <button class="b piccolo" onclick="RecuperoApp.scegli(this,'doppione')">⧉ Doppione</button>
            <button class="b piccolo" onclick="RecuperoApp.scegli(this,'no')" title="Riunione, formazione, voce interna">🚫 No</button>`}</td></tr>`; }).join('')}
      </table>
      ${righe.length ? '' : '<div class="vuoto-msg">Tutto a posto: ogni incontro ha il suo appuntamento.</div>'}
      <p class="cl-origine">🟡 proposta automatica = VinS l’ha già messa in «Da caricare su gestionale» con una data stimata: confermandola qui fissi cliente, data e canale giusti.
        Dopo la conferma vai su <a href="#albert">Da caricare su gestionale</a> e caricale con lo script come le altre.</p>`;
  },
  async scegli(btn, stato){
    const tr = btn.closest('tr'), x = this.d.candidati[+tr.dataset.i];
    const nome = tr.querySelector('.ra-cl').value.trim();
    const cl = (STATO.clienti || []).find(k => (k.nome || '').trim().toLowerCase() === nome.toLowerCase());
    if((stato === 'conferma' || stato === 'gia_albert') && !cl) return avviso('Scegli il cliente dall’elenco (se non c’è, crealo prima in Contatti)', 'err');
    const r = await API.post('/albert/recupero-appuntamenti', {chiave:x.chiave, stato, clienteId:cl ? cl.id : '', clienteNome:cl ? cl.nome : nome,
      presoIl:tr.querySelector('.ra-preso').value, canale:tr.querySelector('.ra-can').value, tipo:x.tipo, giorno:x.giorno, ora:x.ora, luogo:x.luogo})
      .catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    vaiA('recupero-app', true);
  }
};
