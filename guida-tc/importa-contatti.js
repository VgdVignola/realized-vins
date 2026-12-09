/* Importa contatti — trascini (o scegli) un file .xlsx o .csv, la dashboard propone quale
   colonna è il nome, il telefono, l'email…, tu correggi e confermi. I contatti già presenti
   (stesso codice, telefono, email o codice fiscale) non si duplicano: si completano solo i
   campi vuoti. La lista del CRM (senza intestazione) si riconosce da sola e segue il suo import. */

const ImportaContatti = {
  a:null,

  apri(){
    this.a = null;
    modale(`<div class="ic"><h2>📥 Importa contatti</h2>
      <p class="cl-origine">Un file Excel (.xlsx) o CSV con i contatti, uno per riga. Nel passo dopo scegli quale colonna è cosa.
        Una copia datata del file resta in <code>dati/basi/</code>.</p>
      <label class="ic-zona" id="ic-zona">
        <input type="file" accept=".xlsx,.xlsm,.csv" hidden onchange="ImportaContatti.file(this.files[0]);this.value=''">
        <b>Trascina qui il file</b><span>oppure clicca per sceglierlo</span></label>
      <details class="ic-incolla" style="margin-top:12px"><summary><b>📋 Oppure incolla una tabella da Excel</b></summary>
        <div class="campo" style="margin-top:8px"><label>Nome della lista *</label>
          <input id="ic-nome" placeholder="es. Amministratori Vomero settembre 2026"></div>
        <div class="campo"><label>Tabella <small>(in Excel seleziona le celle, intestazione compresa, Cmd+C e poi Cmd+V qui)</small></label>
          <textarea id="ic-tabella" rows="8" style="font-family:monospace;white-space:pre" placeholder="Nome	Telefono	Email	Indirizzo
Studio Rossi	081 1234567	rossi@…	Via Toledo 10, Napoli"
            oninput="ImportaContatti.contaIncolla()"></textarea>
          <small class="cl-origine" id="ic-conta">Nessuna riga incollata.</small></div>
        <button class="b primario" onclick="ImportaContatti.incolla()">Continua: scegli le colonne</button></details>
      <div id="ic-esito"></div>
      <p class="cl-origine" style="margin-top:14px">Il file è sul Mac e preferisci il percorso?
        <a href="#" onclick="Clienti.pannelloImporta();return false">Import dal percorso (lista CRM)</a></p></div>`);
    const z = document.getElementById('ic-zona');
    ['dragenter', 'dragover'].forEach(ev => z.addEventListener(ev, e => { e.preventDefault(); z.classList.add('sopra'); }));
    ['dragleave', 'drop'].forEach(ev => z.addEventListener(ev, e => { e.preventDefault(); z.classList.remove('sopra'); }));
    z.addEventListener('drop', e => { const f = e.dataTransfer.files[0]; if(f) this.file(f); });
  },

  /* tabella incollata da Excel (celle separate da tabulazione): diventa un CSV con il nome
     della lista, e da lì segue lo stesso percorso di un file trascinato */
  righeIncollate(){
    const t = (document.getElementById('ic-tabella') || {}).value || '';
    return t.replace(/\r/g, '').split('\n').filter(r => r.trim()).map(r => r.split('\t'));
  },
  contaIncolla(){
    const r = this.righeIncollate(), el = document.getElementById('ic-conta');
    if(el) el.textContent = r.length ? r.length + ' righe · ' + Math.max(...r.map(x => x.length)) + ' colonne' + (r.length > 1 ? ' (la prima è l’intestazione, se c’è)' : '') : 'Nessuna riga incollata.';
  },
  incolla(){
    const nome = (document.getElementById('ic-nome').value || '').trim().replace(/[\/\\:*?"<>|]/g, '-');
    const righe = this.righeIncollate();
    if(!nome) return avviso('Scrivi come si chiama la lista', 'err');
    if(!righe.length) return avviso('Incolla prima la tabella', 'err');
    if(Clienti.visibili && STATO.clienti.some(c => (Clienti.origine(c) || '').replace(/\.(xlsx|xlsm|csv)$/i, '') === nome)
       && !confirm('Esiste già una lista «' + nome + '». Aggiungo i contatti a quella?')) return;
    const csv = righe.map(r => r.map(c => '"' + c.trim().replace(/"/g, '""') + '"').join(';')).join('\r\n');
    this.file(new File(['\ufeff' + csv], nome + '.csv', {type:'text/csv'}));
  },

  async file(f){
    if(!f) return;
    if(f.size > 40 * 1024 * 1024) return avviso('File troppo grande (oltre 40 MB)', 'err');
    const es = document.getElementById('ic-esito');
    if(es) es.innerHTML = '<p class="cl-origine">Leggo «' + U.esc(f.name) + '»…</p>';
    const dati = await new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = ko; r.readAsDataURL(f); });
    let r;
    try { r = await API.post('/contatti/anteprima', {nome:f.name, dati}); } catch(e){ r = {errore:'Server non raggiungibile'}; }
    if(r.errore){ if(es) es.innerHTML = '<div class="box giallo"><p>' + U.esc(r.errore) + '</p></div>'; return; }
    this.a = r; this.abbina();
  },

  async foglio(nome){
    const r = await API.post('/contatti/anteprima', {file:this.a.file, foglio:nome}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.a = r; this.abbina();
  },

  abbina(){
    const a = this.a;
    const scelta = c => `<select data-i="${c.i}" class="ic-campo"><option value="">— non importare —</option>${Object.entries(a.campi)
      .map(([k, t]) => `<option value="${k}" ${c.campo === k ? 'selected' : ''}>${U.esc(t)}</option>`).join('')}</select>`;
    modale(`<div class="ic"><h2>📥 ${U.esc(a.nome)}</h2>
      <p class="cl-origine">${a.righe} righe${a.intestazione >= 0 ? ' · intestazione alla riga ' + (a.intestazione + 1) : ' · nessuna intestazione trovata'}
        ${a.fogli.length > 1 ? ` · foglio <select onchange="ImportaContatti.foglio(this.value)">${a.fogli.map(x => `<option ${x === a.foglio ? 'selected' : ''}>${U.esc(x)}</option>`).join('')}</select>` : ''}</p>
      ${a.crm ? `<div class="box verde"><div class="tit">È una lista del CRM</div>
        <p>Riconosciuta dal tracciato (codice cliente in colonna 9, senza intestazione): la importo con le sue regole,
          codice CRM come chiave, fonte, filiale, livello e valori compresi.</p>
        <div class="azioni"><button class="b primario" onclick="ImportaContatti.importa(this)">Importa lista CRM</button>
          <button class="b" onclick="ImportaContatti.a.crm=false;ImportaContatti.abbina()">No, scelgo io le colonne</button></div></div>` : `
      <div class="campo" style="max-width:340px"><label>Di chi è questa lista?</label>
        <select id="ic-prop"><option value="mio">👤 Mia (ricerca mia)</option>${[...new Set(['Papa', 'Scherillo', 'Capasso', 'EA'].concat((STATO.clienti || []).map(c => c.proprieta || '').filter(p => p.startsWith('girato:')).map(p => p.slice(7))))].map(k => `<option value="girato:${U.esc(k)}">🤝 Girata da ${U.esc(k)}</option>`).join('')}</select>
        <small class="cl-origine">Se un contatto è anche nella lista di un collega, resta del collega.</small></div>
      <div class="campo" style="max-width:340px"><label>Ruolo dei contatti senza colonna «ruolo»</label>
        <select id="ic-ruolo">${a.ruoli.map(x => `<option ${x === 'amministratore' ? 'selected' : ''}>${x}</option>`).join('')}</select></div>
      <div class="tab-scroll"><table class="tabdati ic-tab"><thead><tr>${a.colonne.map(c => `<th>${U.esc(c.titolo)}<br>${scelta(c)}</th>`).join('')}</tr></thead>
        <tbody>${a.anteprima.map(r => '<tr>' + a.colonne.map(c => '<td>' + U.esc(r[c.i] || '') + '</td>').join('') + '</tr>').join('')}</tbody></table></div>
      <p class="cl-origine">Le prime ${a.anteprima.length} righe. Chi c’è già (stesso codice, telefono, email o codice fiscale) non viene duplicato:
        si completano solo i campi vuoti, note e correzioni restano come sono.</p>
      <div class="azioni"><button class="b primario" onclick="ImportaContatti.importa(this)">Importa ${a.righe} righe</button>
        <button class="b" onclick="ImportaContatti.apri()">Altro file</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`}
      <div id="ic-esito"></div></div>`);
  },

  async importa(bt){
    const a = this.a, mappa = {};
    document.querySelectorAll('.ic-campo').forEach(s => { if(s.value) mappa[s.dataset.i] = s.value; });
    const doppi = Object.values(mappa).filter((v, i, t) => t.indexOf(v) !== i && !['nome', 'note', 'indirizzo'].includes(v));
    if(doppi.length) return avviso('Stesso campo su due colonne: ' + [...new Set(doppi)].join(', '), 'err');
    bt.disabled = true; bt.textContent = 'Importo…';
    const r = await API.post('/contatti/importa', {file:a.file, foglio:a.foglio, crm:a.crm, mappa, intestazione:a.intestazione,
      ruolo:(document.getElementById('ic-ruolo') || {}).value, proprieta:(document.getElementById('ic-prop') || {}).value || 'mio'}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false; bt.textContent = 'Importa';
    if(r.errore) return avviso(r.errore, 'err');
    await Clienti.ricarica();
    const k = r.conti || {};
    modale(`<div class="ic"><h2>✓ Import completato</h2>
      <div class="box verde"><p><b>${k.nuovi || 0}</b> contatti nuovi · <b>${k.aggiornati || 0}</b> già presenti e completati ·
        <b>${k.invariati || 0}</b> già presenti e invariati · ${r.luoghi || 0} indirizzi.</p>
        <p class="cl-origine">Copia archiviata: <code>${U.esc(r.copia || '')}</code>. In Clienti li trovi con il file di origine «${U.esc(r.file || a.nome)}».</p></div>
      ${(r.giaPresenti || []).length ? `<details><summary>Già presenti (${r.giaPresenti.length})</summary><ul>${r.giaPresenti.map(x =>
        `<li>riga ${x.riga}: ${U.esc(x.nome)} → ${U.esc(x.esistente)}${x.completato ? ' (completato)' : ''}</li>`).join('')}</ul></details>` : ''}
      ${(r.senzaNome || []).length ? `<details><summary>Senza nome (${r.senzaNome.length}): importati con email o telefono al posto del nome</summary><ul>${r.senzaNome.map(x =>
        `<li>riga ${x.riga}: ${U.esc(x.dati)}</li>`).join('')}</ul></details>` : ''}
      <div class="azioni"><button class="b giallo" onclick="Clienti.localizza(this)">📍 Localizza gli indirizzi</button>
        <button class="b primario" onclick="chiudiModale();Clienti.raggruppa='inserito';Clienti.salvaPreferenze();vaiA('clienti')">Vedi i clienti</button></div></div>`);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .modale:has(.ic){max-width:980px}
  .ic-zona{display:flex;flex-direction:column;align-items:center;gap:4px;border:2px dashed var(--bordo);border-radius:14px;padding:42px 16px;
    cursor:pointer;background:#fafbfc;text-align:center;margin:12px 0}
  .ic-zona b{font-size:18px;color:var(--blu)}.ic-zona span{color:var(--tenue)}
  .ic-zona.sopra{border-color:var(--blu);background:#eef4ff}
  .ic-tab th{vertical-align:top;min-width:150px}.ic-tab th select{margin-top:6px;width:100%;font-size:12.5px}
  .ic-tab td{font-size:13px;white-space:nowrap;max-width:220px;overflow:hidden;text-overflow:ellipsis}
  .ic details{margin:8px 0}.ic details ul{max-height:220px;overflow:auto;font-size:13px}`;
  document.head.appendChild(st);
})();
