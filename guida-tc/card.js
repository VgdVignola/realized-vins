/* 📇 VgdV Card in VinS — dal progetto Vincio84n/consuelnza/VgdV_Card (app Android).
   Stesso flusso: 1) foto del biglietto (fronte/retro, dalla fotocamera o dalla galleria) · 2) lettura con Gemini ·
   3) revisione: campi modificabili, tipo di ogni numero, gruppi suggeriti, controllo doppioni per telefono/email ·
   4) note: data + evento/luogo, nota libera (anche dettata con il microfono della tastiera), profilo sintetico ·
   5) salvataggio: in VinS (Clienti, lista «Bigliettini»), in Google Contatti (se collegato) e/o file .vcf
      che il telefono apre direttamente nella rubrica. */
const Card = {
  foto: [], d: null,

  async render(){
    this.foto = []; this.d = null;
    return `<h1>📇 Bigliettini → rubrica</h1>
      <p class="occhiello">Fotografa il biglietto da visita (fronte e, se c’è, retro): VinS legge i dati, tu li controlli e li salvi in rubrica.</p>
      <div class="scheda">
        <div class="cd-foto" id="cd-foto">
          <label class="b primario cd-grande">📷 Fotografa il biglietto<input type="file" accept="image/*" capture="environment" hidden onchange="Card.aggiungi(this.files)"></label>
          <label class="b cd-grande">🖼 Dalla galleria<input type="file" accept="image/*" multiple hidden onchange="Card.aggiungi(this.files)"></label>
        </div>
        <div id="cd-anteprime" class="f-anteprime"></div>
        <textarea id="cd-testo" rows="2" placeholder="…oppure incolla il testo del biglietto o di una firma mail"></textarea>
        <div class="azioni"><button class="b giallo" onclick="Card.leggi()">🔎 Leggi il biglietto</button></div>
      </div>
      <div id="cd-rev"></div>`;
  },

  async aggiungi(files){
    for(const f of [...files].slice(0, 2 - this.foto.length)){
      const dati = await new Promise(r => { const x = new FileReader(); x.onload = () => r(x.result); x.readAsDataURL(f); });
      this.foto.push({dati, tipo:f.type || 'image/jpeg'});
    }
    document.getElementById('cd-anteprime').innerHTML = this.foto.map((x, i) =>
      `<span class="cd-mini"><img src="${x.dati}" alt=""><button onclick="Card.foto.splice(${i},1);Card.aggiungi([])">✕</button><small>${i ? 'retro' : 'fronte'}</small></span>`).join('');
    if(this.foto.length && files.length) this.leggi();
  },

  async leggi(){
    const testo = (document.getElementById('cd-testo') || {}).value || '';
    const box = document.getElementById('cd-rev');
    box.innerHTML = '<div class="scheda"><p class="cl-origine">🔎 Leggo il biglietto…</p></div>';
    let r;
    try { r = await API.post('/card/leggi', {immagini:this.foto, testo}); } catch(e){ box.innerHTML = '<div class="vuoto-msg">Server non raggiungibile.</div>'; return; }
    if(r.errore){ box.innerHTML = `<div class="box giallo"><p>${U.esc(r.errore)}</p></div>`; return; }
    this.d = r; box.innerHTML = this.revisione(); this.contaNota();
  },

  revisione(){
    const c = this.d.card, g = this.d.gruppi, tipi = this.d.tipi;
    const campo = (k, et) => `<div class="campo"><label>${et}</label><input id="cd-${k}" value="${U.esc(c[k] || '')}"></div>`;
    return `<div class="scheda">
      <h2>Controlla i dati</h2>
      ${this.d.doppioni.length ? `<div class="box giallo"><p>⚠ Già presente con lo stesso telefono o email: ${this.d.doppioni.map(x =>
        `<b>${U.esc(x.nome)}</b> (${U.esc(x.dove)})`).join(', ')}. Controlla prima di salvare.</p></div>` : ''}
      <div class="griglia g2">${campo('firstName', 'Nome')}${campo('lastName', 'Cognome')}${campo('company', 'Azienda / studio')}${campo('jobTitle', 'Ruolo / titolo')}</div>
      <div class="campo"><label>Telefoni</label><div id="cd-tel">${(c.phones.length ? c.phones : [{number:'', type:'MOBILE'}]).map(p => this.rigaTel(p)).join('')}</div>
        <button class="b piccolo" onclick="document.getElementById('cd-tel').insertAdjacentHTML('beforeend', Card.rigaTel({number:'',type:'WORK'}))">＋ numero</button></div>
      <div class="campo"><label>Email (una per riga)</label><textarea id="cd-emails" rows="2">${U.esc(c.emails.join('\n'))}</textarea></div>
      <div class="griglia g2">${campo('website', 'Sito')}${campo('address', 'Indirizzo')}</div>
      <div class="campo"><label>Gruppi della rubrica</label><div class="nt-scelte">${g.map(x => `<label class="interruttore">
        <input type="checkbox" class="cd-gr" value="${U.esc(x)}" ${c.suggestedGroups.includes(x) ? 'checked' : ''}> ${U.esc(x)}</label>`).join('')}</div></div>
      <h3>Note</h3>
      <div class="griglia g2"><div class="campo"><label>Evento / luogo dove vi siete conosciuti</label><input id="cd-evento" placeholder="es. Aperitivo Santa Lucia"></div>
        <div class="campo"><label>Formato del nome in rubrica</label><select id="cd-formato">
          ${[['FIRST_LAST_COMPANY', 'Nome Cognome (Azienda)'], ['FIRST_LAST', 'Nome Cognome'], ['LAST_FIRST', 'Cognome Nome'], ['COMPANY_FIRST_LAST', 'Azienda - Nome Cognome']]
            .map(([k, n]) => `<option value="${k}">${n}</option>`).join('')}</select></div></div>
      <div class="campo"><label>Nota (puoi dettarla con il 🎤 della tastiera)</label><textarea id="cd-nota" rows="2"></textarea></div>
      <div class="campo"><label>Profilo sintetico (dall’AI)</label><textarea id="cd-summary" rows="2" maxlength="200">${U.esc(c.summary || '')}</textarea></div>
      <h3>Dove salvarlo</h3>
      <div class="nt-scelte">
        <label class="interruttore"><input type="checkbox" id="cd-d-cl" checked> VinS · Clienti (lista «Bigliettini»)</label>
        <label class="interruttore"><input type="checkbox" id="cd-d-g"> Google Contatti (vgdv)</label>
        <label class="interruttore"><input type="checkbox" id="cd-d-vcf" checked> Scarica il file .vcf (sul telefono si apre nella rubrica)</label></div>
      <div class="azioni"><button class="b primario cd-grande" onclick="Card.salva()">💾 Salva in rubrica</button></div>
    </div>`;
  },

  rigaTel(p){
    return `<div class="cd-tel-riga"><input class="cd-num" value="${U.esc(p.number)}" placeholder="+39…" inputmode="tel">
      <select class="cd-tipo">${Object.entries(this.d ? this.d.tipi : {}).map(([k, n]) => `<option value="${k}" ${k === p.type ? 'selected' : ''}>${n}</option>`).join('')}</select>
      <button class="b piccolo" onclick="this.parentNode.remove()">✕</button></div>`;
  },
  contaNota(){},

  async salva(){
    const v = id => ((document.getElementById(id) || {}).value || '').trim();
    const card = {firstName:v('cd-firstName'), lastName:v('cd-lastName'), company:v('cd-company'), jobTitle:v('cd-jobTitle'),
      phones:[...document.querySelectorAll('.cd-tel-riga')].map(r => ({number:r.querySelector('.cd-num').value.trim(), type:r.querySelector('.cd-tipo').value})).filter(p => p.number),
      emails:v('cd-emails').split(/\s+/).filter(Boolean), website:v('cd-website'), address:v('cd-address'), summary:v('cd-summary')};
    const gruppi = [...document.querySelectorAll('.cd-gr:checked')].map(x => x.value);
    const ruolo = gruppi.includes('Amministratori') ? 'amministratore' : gruppi.includes('Privati') ? 'privato' : gruppi.includes('Imprese') ? 'azienda'
      : gruppi.includes('Pubblico') ? 'ente' : gruppi.includes('Tecnici') ? 'tecnico' : 'altro';
    const dest = {clienti:document.getElementById('cd-d-cl').checked, google:document.getElementById('cd-d-g').checked};
    const r = await API.post('/card/salva', {card, gruppi, evento:v('cd-evento'), nota:v('cd-nota'), formato:v('cd-formato'), destinazioni:dest, ruolo});
    if(r.errore) return avviso(r.errore, 'err');
    if(document.getElementById('cd-d-vcf').checked){
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([r.vcf], {type:'text/vcard'}));
      a.download = (r.nome || 'contatto').replace(/[^\w\s.-]/g, '').trim() + '.vcf';
      document.body.appendChild(a); a.click(); a.remove();
    }
    if(dest.clienti){ try { STATO.clienti = (await API.get('/clienti')).clienti || STATO.clienti; } catch(e){} }
    avviso('Salvato: ' + r.nome + (dest.clienti ? ' · in Clienti' : '') + (r.google ? ' · Google: ' + r.google : ''), r.google && r.google.startsWith('errore') ? 'err' : 'ok');
    document.getElementById('cd-rev').innerHTML = `<div class="box verde"><p>✅ <b>${U.esc(r.nome)}</b> salvato.
      ${r.clienteId ? `<button class="b piccolo" onclick="vaiA('clienti');setTimeout(()=>Clienti.apri('${r.clienteId}'),400)">Apri la scheda</button>` : ''}
      <button class="b piccolo" onclick="vaiA('bigliettini')">📇 Un altro biglietto</button></p>
      ${r.google && r.google.startsWith('errore') ? `<p class="cl-origine">Google Contatti non collegato: sul Mac lancia «composio link googlecontacts --alias vgdv», poi riprova.</p>` : ''}</div>`;
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .cd-foto{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:8px}
  .cd-grande{min-height:52px;font-size:16px;padding:12px 18px;cursor:pointer}
  .cd-mini{position:relative;display:inline-flex;flex-direction:column;align-items:center}
  .cd-mini img{height:90px;border-radius:8px;border:1px solid var(--bordo)}
  .cd-mini button{position:absolute;top:2px;right:2px;border:0;border-radius:50%;width:22px;height:22px;background:#0008;color:#fff;cursor:pointer}
  .cd-tel-riga{display:flex;gap:6px;margin:4px 0}
  .cd-tel-riga .cd-num{flex:1;margin:0} .cd-tel-riga select{width:auto;margin:0}`;
  document.head.appendChild(st);
})();
