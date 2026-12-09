/* v1.165.0 — 📇 Rubrica: tutti i contatti con l'origine a colpo d'occhio (EA blu/giallo, VgdV arancio).
   Importazione guidata (rubrica Google o pacchetti clienti EA, CSV o Excel): anteprima, unione dei doppioni,
   contatti già in rubrica o già in VinS, conflitti di origine; poi conferma. Export .vcf con la sigla per il telefono. */

const Rubrica = {
  d:null, q:'', filtro:'tutti', pagina:0, ant:null,

  sigla(o){ return `<span class="rb-sigla ${o === 'EA' ? 'ea' : 'vgdv'}">${U.esc(o || 'VgdV')}</span>`; },
  nome(c){ return [c.nome, c.cognome].filter(Boolean).join(' ') || c.azienda || (c.email || [])[0] || c.indirizzo || '(senza nome)'; },

  async render(){
    this.d = await API.get('/rubrica');
    const cc = this.d.contatti, q = this.q.toLowerCase();
    const conta = o => cc.filter(c => c.origine === o).length;
    const el = cc.filter(c => (this.filtro === 'tutti' || c.origine === this.filtro) &&
      (!q || (this.nome(c) + ' ' + (c.azienda || '') + ' ' + (c.telefoni || []).map(t => t.numero.replace(/\s/g, '')).join(' ') + ' ' + (c.email || []).join(' ')).toLowerCase().includes(q.replace(/\s/g, q.match(/\d/) ? '' : ' '))))
      .sort((a, b) => this.nome(a).localeCompare(this.nome(b), 'it'));
    const pag = el.slice(this.pagina * 100, this.pagina * 100 + 100);
    return `<h1>📇 Rubrica</h1>
      <p class="occhiello">Tutti i contatti con l'origine davanti: ${this.sigla('EA')} Realized S.r.l. · ${this.sigla('VgdV')} rubrica personale.
        I contatti personali non vanno ad gestionale, ai report o al companybrain.</p>
      <div class="azioni"><button class="b giallo" onclick="Rubrica.importa()">📥 Importa contatti o pacchetto EA</button>
        <a class="b" href="/api/rubrica/vcf?origine=VgdV">📱 .vcf VgdV per il telefono</a>
        <a class="b" href="/api/rubrica/vcf?origine=EA">📱 .vcf EA</a>
        <a class="b fantasma" href="/api/rubrica/vcf?origine=tutti">.vcf tutti</a></div>
      <div class="azioni">
        ${[['tutti', 'Tutti (' + cc.length + ')'], ['EA', 'EA (' + conta('EA') + ')'], ['VgdV', 'VgdV (' + conta('VgdV') + ')']].map(([k, n]) =>
          `<button class="b piccolo ${this.filtro === k ? 'primario' : ''}" onclick="Rubrica.filtro='${k}';Rubrica.pagina=0;vaiA('rubrica')">${n}</button>`).join('')}
        <input type="search" placeholder="🔍 Nome, azienda, numero, mail…" value="${U.esc(this.q)}" style="flex:1;min-width:220px"
          oninput="Rubrica.q=this.value;Rubrica.pagina=0;clearTimeout(Rubrica._t);Rubrica._t=setTimeout(()=>vaiA('rubrica'),300)"></div>
      ${cc.length ? `<table class="tabdati rb-tab"><thead><tr><th></th><th>Nome</th><th>Azienda / ruolo</th><th>Telefoni</th><th>Mail</th><th></th><th title="Preferito in copia agli appuntamenti">⭐ cc</th></tr></thead><tbody>
        ${pag.map(c => `<tr><td>${this.sigla(c.origine)}</td><td><b>${U.esc(this.nome(c))}</b>${c.compleanno ? ' <small title="compleanno">🎂</small>' : ''}</td>
          <td><small>${U.esc([c.azienda, c.ruolo].filter(Boolean).join(' · '))}</small></td>
          <td>${(c.telefoni || []).map(t => `<div class="rb-tel">${this.sigla(c.origine)} <a href="tel:${U.esc(t.numero.replace(/\s/g, ''))}">${U.esc(t.numero)}</a></div>`).join('')}</td>
          <td><small>${(c.email || []).map(U.esc).join('<br>')}</small></td>
          <td><small class="cl-origine">${c.inVinS ? '🔗 ' + U.esc(c.inVinS.tipo) : ''}</small></td>
          <td><button class="b piccolo ${c.copiaPreferito ? 'primario' : 'fantasma'}" title="Preferito da mettere in copia agli appuntamenti"
            onclick="Rubrica.preferito('${U.esc(c.id)}', ${!c.copiaPreferito})">${c.copiaPreferito ? '⭐' : '☆'}</button></td></tr>`).join('')}
        </tbody></table>
        <div class="azioni">${this.pagina ? `<button class="b piccolo" onclick="Rubrica.pagina--;vaiA('rubrica')">‹ Precedenti</button>` : ''}
          <span class="cl-origine">${el.length ? this.pagina * 100 + 1 : 0}–${Math.min(el.length, this.pagina * 100 + 100)} di ${el.length}</span>
          ${(this.pagina + 1) * 100 < el.length ? `<button class="b piccolo" onclick="Rubrica.pagina++;vaiA('rubrica')">Successivi ›</button>` : ''}</div>`
        : '<div class="vuoto-msg">Rubrica vuota: importa la tua rubrica Google (CSV) o un pacchetto EA.</div>'}
      ${this.d.pacchetti.length ? `<h3>Importazioni</h3><table class="tabdati"><tbody>${this.d.pacchetti.slice().reverse().map(p => `<tr>
        <td>${U.esc(p.data.slice(0, 16).replace('T', ' '))}</td><td><b>${U.esc(p.nome)}</b></td>
        <td>${Object.entries(p.perOrigine || {}).map(([o, n]) => this.sigla(o) + ' ' + n).join(' ')}</td><td>${p.nuovi} nuovi · ${p.aggiornati} aggiornati</td></tr>`).join('')}</tbody></table>` : ''}`;
  },

  importa(){
    this.ant = null;
    modale(`<h3>📥 Importa contatti</h3>
      <p class="cl-origine">Rubrica Google (Contatti → Esporta → CSV Google) o pacchetto clienti di EA (CSV o Excel). Prima vedi l'anteprima, poi confermi.</p>
      <div class="campo"><label>Origine dei contatti</label>
        <select id="rb-modo">
          <option value="auto">Automatica: etichetta «Realized S.r.l.» = EA, gli altri = VgdV (rubrica Google)</option>
          <option value="EA">Tutti EA (pacchetto clienti di Realized S.r.l.)</option>
          <option value="VgdV">Tutti VgdV (contatti personali)</option></select></div>
      <div class="campo"><label>Nome del pacchetto</label><input id="rb-pac" placeholder="es. Pacchetto EA Vomero ottobre 2026"></div>
      <div class="campo"><label>File</label><input type="file" id="rb-file" accept=".csv,.xlsx,.xlsm"></div>
      <div class="azioni"><button class="b primario" onclick="Rubrica.anteprima()">Anteprima</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>
      <div id="rb-ant"></div>`);
  },

  async anteprima(){
    const f = document.getElementById('rb-file').files[0];
    if(!f) return avviso('Scegli il file', 'err');
    const b64 = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result.split(',')[1]); r.readAsDataURL(f); });
    const el = document.getElementById('rb-ant'); el.textContent = '…leggo il file';
    const a = this.ant = await API.post('/rubrica/anteprima', {nome:f.name, dati:b64, modo:document.getElementById('rb-modo').value, pacchetto:document.getElementById('rb-pac').value});
    if(a.errore){ el.innerHTML = '⚠️ ' + U.esc(a.errore); return; }
    el.innerHTML = `<h4>Anteprima</h4><table class="tabdati"><tbody>
        <tr><td>Righe nel file</td><td>${a.righe}${a.vuote ? ' (' + a.vuote + ' vuote, scartate)' : ''}</td></tr>
        <tr><td>Contatti dopo l'unione dei doppioni</td><td><b>${a.contatti}</b> (${a.doppioniUniti} doppioni uniti)</td></tr>
        <tr><td>Per origine</td><td>${Object.entries(a.perOrigine).map(([o, n]) => this.sigla(o) + ' ' + n).join(' &nbsp; ')}</td></tr>
        <tr><td>Nuovi in rubrica</td><td><b>${a.nuovi}</b></td></tr>
        <tr><td>Già in rubrica (si completano, non si duplicano)</td><td>${a.giaInRubrica}</td></tr>
        <tr><td>Già in VinS come clienti o possibili clienti</td><td>${a.giaInVinS} <small class="cl-origine">(restano dove sono: in rubrica si collegano)</small></td></tr>
        <tr><td>Compleanni → Ricorrenze</td><td>${a.compleanni}</td></tr></tbody></table>
      ${a.conflitti.length ? `<div class="box giallo"><b>⚠️ ${a.conflitti.length} contatti già in rubrica con un'origine diversa</b>
        <div style="max-height:140px;overflow:auto"><small>${a.conflitti.slice(0, 60).map(c => U.esc(c.nome) + ': ' + c.attuale + ' → ' + c.nuova).join('<br>')}</small></div>
        <label><input type="checkbox" id="rb-cambia"> Cambia l'origine con quella del nuovo file (altrimenti resta quella attuale)</label></div>` : ''}
      ${a.esempiVinS.length ? `<details><summary>Esempi già in VinS</summary><small>${a.esempiVinS.map(x => U.esc(x.nome) + ' → ' + U.esc(x.tipo) + ' ' + U.esc(x.vins)).join('<br>')}</small></details>` : ''}
      <div class="azioni"><button class="b primario" onclick="Rubrica.conferma()">✅ Importa ${a.contatti} contatti</button></div>`;
  },

  async preferito(id, si){                     // v1.175.0 — preferiti in copia (Telegram li propone per primi)
    const r = await API.post('/rubrica/preferito', {id, si});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(si ? '⭐ Preferito in copia: VgdV lo propone negli appuntamenti' : 'Tolto dai preferiti in copia', 'ok');
    vaiA('rubrica');
  },
  async conferma(){
    if(!this.ant) return;
    const r = await API.post('/rubrica/importa', {token:this.ant.token, cambiaOrigine:(document.getElementById('rb-cambia') || {}).checked});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso(`Importati: ${r.pacchetto.nuovi} nuovi, ${r.pacchetto.aggiornati} aggiornati · ${r.compleanni} compleanni in Ricorrenze`, 'ok');
    vaiA('rubrica');
  },
};

(function(){
  const st = document.createElement('style');
  st.textContent = `.rb-sigla{display:inline-block;font-size:10.5px;font-weight:800;padding:1px 6px;border-radius:5px;letter-spacing:.3px;vertical-align:middle}
    .rb-sigla.ea{background:#1D3F8F;color:#F5E84B}.rb-sigla.vgdv{background:#f07c1e;color:#fff}
    .rb-tel{white-space:nowrap}.rb-tab td{vertical-align:top}`;
  document.head.appendChild(st);
})();
