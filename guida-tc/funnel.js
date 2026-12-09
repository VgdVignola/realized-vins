/* v1.176.0 — 🌐 Funnel: tutte le pagine pubbliche in un posto solo (Tailscale Funnel → porta 9960).
   Telefonate prenotabili, pagina dell'appuntamento, calendario macchina e Tiziana: link, impostazioni, revoca. */
const Funnel = {
  d: null, filtro: 'tutti',
  async render(){
    this.d = await API.get('/funnel');
    const d = this.d, a = d.impostazioni, L = d.links;
    const n = (sez, campo, w) => `<input type="number" style="width:${w || 56}px" value="${U.esc(a[sez][campo])}" onchange="Funnel.imp('${sez}','${campo}',Number(this.value))">`;
    const sp = (sez, campo, testo) => `<label class="interruttore"><input type="checkbox" ${a[sez][campo] ? 'checked' : ''} onchange="Funnel.imp('${sez}','${campo}',this.checked)"><span>${testo}</span></label>`;
    const tel = L.filter(l => l.tipo === 'tel'), app = L.filter(l => l.tipo === 'app');
    const riga = l => `<tr><td><b>${U.esc(l.nome || '—')}</b>${l.prova ? ' <small class="cl-origine">prova</small>' : ''}</td>
      <td><small>${U.esc((l.creato || '').replace('T', ' ').slice(0, 16))}</small></td>
      <td><a href="${U.esc(l.url)}" target="_blank" rel="noopener"><small>${U.esc(l.url.split('/').slice(-2).join('/'))}</small></a></td>
      <td style="white-space:nowrap"><button class="b piccolo" onclick="Funnel.copia('${U.esc(l.url)}')">📋</button>
        <button class="b piccolo fantasma" title="Disattiva il link" onclick="Funnel.revoca('${U.esc(l.tok)}')">✕</button></td></tr>`;
    const tab = ll => ll.length ? `<table class="tabdati"><thead><tr><th>Per</th><th>Creato</th><th>Link</th><th></th></tr></thead><tbody>${ll.map(riga).join('')}</tbody></table>`
      : '<p class="cl-origine">Nessun link attivo.</p>';
    const clienti = (STATO.clienti || []).slice().sort((x, y) => (x.nome || '').localeCompare(y.nome || ''));
    const R = k => this.regole(k);
    return `<p class="occhiello">Le pagine che i clienti e la famiglia aprono da fuori, raccolte qui. Indirizzo pubblico:
      <a href="${U.esc(d.base)}" target="_blank" rel="noopener"><b>${U.esc(d.base)}</b></a> (Tailscale Funnel → porta ${d.porta}: solo le pagine con il codice, tutto il resto risponde 404).</p>
      <div class="box">${R('generale').replace('📘 Regole e istruzioni', '📘 Regole comuni a tutti i funnel · interfaccia grafica per i clienti')}</div>

      <div class="box"><h3>⚙️ Generale</h3>
        <div class="pw-imp">Indirizzo pubblico <input style="width:340px" value="${U.esc(a.prenotazione.url || '')}" onchange="Funnel.imp('prenotazione','url',this.value)"></div>
        <div class="pw-imp">Cuscinetto fra due impegni qualsiasi ${n('cuscinetto', 'minuti', 46)}′ · ${sp('avvisi', 'attivo', 'Avvisi 30′ e 5′ prima (Telegram + Google Calendar)')}</div></div>

      <div class="box"><h3>📞 Telefonate prenotabili <small class="cl-origine">/t/… · link personale per cliente</small></h3>
        <div class="pw-imp">${sp('telefonate', 'attivo', 'Attive')} · durata ${n('telefonate', 'durata', 46)}′ · nei prossimi ${n('telefonate', 'giorniAvanti', 46)} giorni lavorativi · almeno ${n('telefonate', 'anticipoOre', 46)} ore prima</div>
        ${(a.telefonate.fasce || []).map((f, i) => `<div class="pw-imp">Fascia ${i + 1}: ${['lun', 'mar', 'mer', 'gio', 'ven'].map((g, k) => `<label><input type="checkbox" ${f.giorni.includes(k) ? 'checked' : ''} onchange="Funnel.fascia(${i},'g',${k},this.checked)"> ${g}</label>`).join(' ')}
          dalle <input type="time" value="${U.esc(f.dalle)}" onchange="Funnel.fascia(${i},'dalle',this.value)"> alle <input type="time" value="${U.esc(f.alle)}" onchange="Funnel.fascia(${i},'alle',this.value)">
          <a href="#" onclick="Funnel.fascia(${i},'via');return false">✕</a></div>`).join('')}
        <div class="pw-imp"><button class="b piccolo" onclick="Funnel.fascia(-1,'nuova')">+ Fascia</button></div>
        <div class="pw-imp">Nuovo link per <select id="fn-cli"><option value="">— scegli il cliente —</option>${clienti.map(c => `<option value="${U.esc(c.id)}">${U.esc(c.nome || '')}</option>`).join('')}</select>
          <button class="b piccolo primario" onclick="Funnel.nuovaTel()">Crea link</button></div>
        <div id="fn-msg"></div>
        ${tab(tel)}${R('telefonate')}</div>

      <div class="box"><h3>📅 Pagina dell'appuntamento <small class="cl-origine">/p/… · nella conferma e nei solleciti</small></h3>
        <div class="pw-imp">${sp('prenotazione', 'beta', 'Attiva (beta): il cliente conferma, sposta o disdice dalla pagina')}</div>
        <div class="pw-imp">Date proposte per spostare: ${n('proposte', 'quante', 46)} entro ${n('proposte', 'giorniLavorativi', 46)} giorni lavorativi</div>
        ${tab(app)}${R('appuntamento')}</div>

      <div class="box"><h3>🚗 Macchina e lavoro di Tiziana <small class="cl-origine">/auto/… · fino al ${U.esc(d.auto.fine)}</small></h3>
        <div class="pw-imp"><a href="${U.esc(d.auto.url)}" target="_blank" rel="noopener">${U.esc(d.auto.url)}</a>
          <button class="b piccolo" onclick="Funnel.copia('${U.esc(d.auto.url)}')">📋 Copia</button>
          <button class="b piccolo fantasma" onclick="Funnel.rigenera()">🔄 Nuovo link (il vecchio smette di funzionare)</button></div>
        <div class="pw-imp">Base della settimana: ${Object.entries(d.auto.base).map(([g, v]) => `<b>${g}</b> ${U.esc(v)}`).join(' · ')}</div>
        <div class="pw-imp"><small class="cl-origine">Mese per mese con le frecce · nota, farmacia e indirizzo per giorno · tasto «🔓 Libera la macchina» su ogni giorno.</small></div>${R('macchina')}</div>`;
  },
  aperte: {},
  regole(k){                                   // v1.177.0 — regole e istruzioni del funnel (regole-funnel.md)
    const t = (this.d.regole || {})[k] || '';
    const md = s => U.esc(s).replace(/^### (.*)$/gm, '<h4>$1</h4>').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/^(\s*)- (.*)$/gm, (m, sp, x) => `<div style="margin-left:${sp.length * 8 + 4}px">• ${x}</div>`).replace(/\n\n/g, '<br>');
    return `<details ${this.aperte[k] ? 'open' : ''} ontoggle="Funnel.aperte['${k}']=this.open" style="margin-top:10px"><summary><b>📘 Regole e istruzioni</b></summary>
      ${this.modifica === k ? `<textarea id="fn-reg" style="width:100%;min-height:320px;font-family:ui-monospace,monospace;font-size:13px">${U.esc(t)}</textarea>
        <div class="azioni"><button class="b piccolo primario" onclick="Funnel.salvaRegole('${k}')">Salva</button><button class="b piccolo" onclick="Funnel.modifica='';vaiA('funnel')">Annulla</button></div>`
      : `<div style="font-size:14px;line-height:1.5">${md(t) || '<i>Nessuna regola scritta.</i>'}</div>
        <button class="b piccolo fantasma" onclick="Funnel.modifica='${k}';Funnel.aperte['${k}']=true;vaiA('funnel')">✏️ Modifica</button>`}</details>`;
  },
  async salvaRegole(k){
    const r = await API.post('/funnel/regole', {chiave:k, testo:document.getElementById('fn-reg').value});
    if(r.errore) return avviso(r.errore, 'err');
    this.modifica = ''; avviso('Regole salvate', 'ok'); vaiA('funnel');
  },
  async imp(sez, campo, valore){
    const r = await API.post('/appuntamenti/impostazioni', {impostazioni:{[sez]:{[campo]:valore}}});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Salvato', 'ok'); vaiA('funnel');
  },
  async fascia(i, cosa, a, b){
    const f = JSON.parse(JSON.stringify(this.d.impostazioni.telefonate.fasce || []));
    if(cosa === 'nuova') f.push({giorni:[1, 2, 3, 4], dalle:'09:00', alle:'12:30'});
    else if(cosa === 'via') f.splice(i, 1);
    else if(cosa === 'g'){ const g = new Set(f[i].giorni); b ? g.add(a) : g.delete(a); f[i].giorni = [...g].sort(); }
    else f[i][cosa] = a;
    return this.imp('telefonate', 'fasce', f);
  },
  async nuovaTel(){
    const id = document.getElementById('fn-cli').value;
    if(!id) return avviso('Scegli il cliente', 'err');
    const r = await API.post('/funnel/telefonata', {clienteId: isNaN(id) ? id : Number(id)});
    if(r.errore) return avviso(r.errore, 'err');
    await vaiA('funnel');
    const m = document.getElementById('fn-msg');
    if(m) m.innerHTML = `<div class="box giallo"><b>Messaggio pronto</b> (lo invii tu)<pre style="white-space:pre-wrap">${U.esc(r.testo)}</pre>
      <button class="b piccolo" onclick="Funnel.copia(${U.esc(JSON.stringify(r.testo))})">📋 Copia il messaggio</button></div>`;
  },
  async revoca(tok){
    if(!confirm('Disattivare questo link? Chi lo apre vedrà «pagina non trovata».')) return;
    const r = await API.post('/funnel/revoca', {tok});
    avviso(r.errore || 'Link disattivato', r.errore ? 'err' : 'ok'); vaiA('funnel');
  },
  async rigenera(){
    if(!confirm('Creare un nuovo link per la macchina? Quello vecchio smette di funzionare: dovrai mandare il nuovo a Tiziana.')) return;
    const r = await API.post('/funnel/auto-rigenera', {});
    avviso(r.errore || 'Nuovo link creato', r.errore ? 'err' : 'ok'); vaiA('funnel');
  },
  async copia(t){
    try { await navigator.clipboard.writeText(t); avviso('Copiato', 'ok'); } catch(e){ prompt('Copia:', t); }
  },
};
