/* Archivio documentale — modelli aziendali, documentazione d'impresa,
   materiale commerciale e documenti prodotti dagli strumenti. */

const Documenti = {
  elenco:[], conta:{}, cartella:'', filtro:'', cerca:'', prodotti:[],

  categorie:{
    modelli:     {nome:'Modelli aziendali',       nota:'I moduli del sistema qualità ISO 9001 citati dal mansionario. Vanno tenuti alla revisione corrente: usa sempre l’ultima versione ricevuta dall’azienda.'},
    impresa:     {nome:'Documentazione d’impresa', nota:'Quello che i clienti chiedono prima di deliberare. Ha una scadenza: qui vedi cosa sta per scadere.'},
    commerciale: {nome:'Materiale commerciale',    nota:'Brochure, schede tecniche e portfolio da portare in assemblea.'},
    commesse:    {nome:'Documenti di commessa',    nota:'Copie archiviate delle pratiche chiuse: delibere, verbali, documenti di fine lavori.'},
    archivio:    {nome:'Altro archivio',           nota:'Documenti che non rientrano nelle altre categorie.'}
  },

  etichetteStato:{mancante:'Da caricare', scaduto:'Scaduto',
                  inScadenza:'In scadenza', aggiornato:'Aggiornato'},
  classeStato:{mancante:'potenziale', scaduto:'inattivo',
               inScadenza:'semiattivo', aggiornato:'attivo'},

  async render(){
    const r = await API.get('/documenti');
    this.elenco = r.documenti || []; this.conta = r.conta || {};
    this.cartella = r.cartella || '';
    const p = await API.get('/output');
    this.prodotti = p.file || [];

    const scadenzari = this.elenco.filter(d =>
      d.stato === 'scaduto' || d.stato === 'inScadenza');
    const mancanti = this.elenco.filter(d => d.stato === 'mancante' && d.obbligatorio);

    return `
      <h1>Documenti</h1>
      <p class="occhiello">L’archivio dei modelli dell’impresa e dei documenti da tenere
        aggiornati. Il catalogo è già compilato con i moduli che il mansionario nomina:
        carica il file che ti ha dato l’azienda e resta tracciato.</p>

      <div class="kpi">
        <div class="k"><div class="v">${this.conta.aggiornato || 0}</div><div class="l">Aggiornati</div></div>
        <div class="k"><div class="v">${this.conta.inScadenza || 0}</div><div class="l">In scadenza</div></div>
        <div class="k"><div class="v">${this.conta.scaduto || 0}</div><div class="l">Scaduti</div></div>
        <div class="k"><div class="v">${this.conta.mancante || 0}</div><div class="l">Da caricare</div></div>
        <div class="k"><div class="v">${this.prodotti.length}</div><div class="l">Documenti prodotti</div></div>
      </div>

      ${scadenzari.length ? `<div class="box rosso"><div class="tit">Da rinnovare</div>
        <p>${scadenzari.map(d => '<strong>' + U.esc(d.codice) + '</strong> ' +
          U.esc(d.nome) + ' — ' + (d.stato === 'scaduto' ? 'scaduto il ' : 'scade il ') +
          U.data(d.scadenza)).join('<br>')}</p>
        <p style="margin-top:8px">Sono i documenti che l’amministratore chiede prima di
          deliberare: con uno scaduto la pratica si ferma.</p></div>` : ''}

      ${mancanti.length ? `<div class="box giallo"><div class="tit">Obbligatori non ancora caricati</div>
        <p>${mancanti.map(d => U.esc(d.codice)).join(' · ')}</p>
        <p style="margin-top:6px">Chiedili al tuo Responsabile Area: sono i modelli che
          servono per lavorare, non copie di cortesia.</p></div>` : ''}

      <div class="griglia g2" style="margin:20px 0 6px">
        <div class="campo"><label>Cerca</label>
          <input type="text" placeholder="codice, nome, descrizione…"
            value="${U.esc(this.cerca)}" oninput="Documenti.setCerca(this.value)"></div>
        <div class="campo"><label>Categoria</label>
          <select onchange="Documenti.setFiltro(this.value)">
            <option value="">Tutte (${this.elenco.length})</option>
            ${Object.keys(this.categorie).map(k => {
              const n = this.elenco.filter(d => d.categoria === k).length;
              return `<option value="${k}" ${this.filtro===k?'selected':''}>${this.categorie[k].nome} (${n})</option>`;
            }).join('')}
            <option value="__prodotti" ${this.filtro==='__prodotti'?'selected':''}>Documenti prodotti (${this.prodotti.length})</option>
          </select></div>
      </div>
      <div class="azioni" style="margin-top:6px">
        <button class="b primario" onclick="Documenti.nuovo()">+ Aggiungi documento</button>
        <button class="b" onclick="API.post('/apri',{percorso:'${U.esc(this.cartella)}'})">Apri la cartella</button>
      </div>

      <div id="doc-elenco">${this.corpo()}</div>
    `;
  },

  corpo(){
    if(this.filtro === '__prodotti') return this.corpoProdotti();
    const q = this.cerca.toLowerCase().trim();
    const visibili = this.elenco.filter(d => {
      if(this.filtro && d.categoria !== this.filtro) return false;
      if(!q) return true;
      return [d.codice, d.nome, d.descrizione].some(v => (v||'').toLowerCase().includes(q));
    });
    if(!visibili.length) return '<div class="vuoto-msg">Nessun documento con questi filtri.</div>';

    const perCat = {};
    visibili.forEach(d => (perCat[d.categoria] = perCat[d.categoria] || []).push(d));
    return Object.keys(perCat).map(cat => `
      <h2>${U.esc((this.categorie[cat]||{}).nome || cat)}</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">
        ${U.esc((this.categorie[cat]||{}).nota || '')}</p>
      <div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th style="width:96px">Codice</th><th>Documento</th><th>Stato</th>
        <th>Revisione</th><th>Scadenza</th><th></th></tr></thead><tbody>
        ${perCat[cat].map(d => this.riga(d)).join('')}
      </tbody></table></div>`).join('');
  },

  riga(d){
    const file = d.file || [];
    return `<tr>
      <td><strong class="mono">${U.esc(d.codice)}</strong>
        ${d.obbligatorio ? '<br><small style="color:var(--err)">obbligatorio</small>' : ''}</td>
      <td><strong>${U.esc(d.nome)}</strong>
        ${d.capitolo ? ` <a href="#c${d.capitolo}" onclick="vaiA('c${d.capitolo}')"
            style="font-size:11.5px;white-space:nowrap">cap. ${d.capitolo}</a>` : ''}
        <br><small style="color:var(--tenue)">${U.esc((d.descrizione||'').slice(0,150))}${(d.descrizione||'').length>150?'…':''}</small>
        ${file.length ? '<br><small style="color:var(--ok)">' + file.length +
          (file.length===1?' versione caricata':' versioni caricate') + '</small>' : ''}</td>
      <td><span class="tag ${this.classeStato[d.stato]}">${this.etichetteStato[d.stato]}</span></td>
      <td><small>${d.dataRevisione ? U.data(d.dataRevisione) : '—'}
        ${d.periodicita ? '<br><span style="color:var(--tenue)">' + U.esc(d.periodicita) + '</span>' : ''}</small></td>
      <td><small>${d.scadenza ? U.data(d.scadenza) : '—'}</small></td>
      <td style="white-space:nowrap">
        <button class="b piccolo" onclick="Documenti.apri('${U.esc(d.codice)}')">Apri</button></td>
    </tr>`;
  },

  corpoProdotti(){
    if(!this.prodotti.length) return '<div class="vuoto-msg">Nessun documento prodotto. ' +
      'Le proposte e le locandine che generi finiscono qui.</div>';
    return `<h2>Documenti prodotti</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">
        Offerte e materiale promozionale generati dagli strumenti, in ordine di creazione.</p>
      <div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Nome</th><th>Tipo</th><th class="num">Dimensione</th><th>Creato</th><th></th>
      </tr></thead><tbody>${this.prodotti.map(f => `<tr>
        <td>${U.esc(f.nome)}</td>
        <td><span class="tag neutro">${f.cartella === 'proposte' ? 'Offerta' : 'Locandina'}</span></td>
        <td class="num">${(f.byte/1024).toFixed(0)} kB</td>
        <td><small>${U.data(new Date(f.modificato*1000))}</small></td>
        <td style="white-space:nowrap">
          <button class="b piccolo" onclick="API.post('/apri',{percorso:${JSON.stringify(f.percorso)}})">Apri</button>
          <button class="b piccolo" onclick="API.post('/apri',{percorso:${JSON.stringify(f.percorso)},rivela:true})">Finder</button>
        </td></tr>`).join('')}</tbody></table></div>`;
  },

  setCerca(v){ this.cerca = v; document.getElementById('doc-elenco').innerHTML = this.corpo(); },
  setFiltro(v){ this.filtro = v; vaiA('documenti'); },

  apri(codice){
    const d = this.elenco.find(x => x.codice === codice);
    if(!d) return;
    const file = d.file || [];
    modale(`
      <h3><span class="mono">${U.esc(d.codice)}</span> ${U.esc(d.nome)}
        <span class="tag ${this.classeStato[d.stato]}">${this.etichetteStato[d.stato]}</span></h3>
      <p style="font-size:14.5px">${U.esc(d.descrizione || '')}</p>
      ${d.capitolo ? `<p style="font-size:13.5px"><a href="#c${d.capitolo}"
        onclick="chiudiModale();vaiA('c${d.capitolo}')">Vedi il capitolo ${d.capitolo} del manuale →</a></p>` : ''}

      <div class="griglia g3" style="margin:16px 0">
        <div class="campo"><label>Revisione</label>
          <input type="date" id="dc-revisione" value="${d.dataRevisione || ''}"></div>
        <div class="campo"><label>Scadenza</label>
          <input type="date" id="dc-scadenza" value="${d.scadenza || ''}">
          <span class="aiuto">${d.periodicita ? 'periodicità: ' + U.esc(d.periodicita) : ''}</span></div>
        <div class="campo"><label>Note</label>
          <input type="text" id="dc-note" value="${U.esc(d.note || '')}"
            placeholder="es. ricevuto dal RA"></div>
      </div>
      <div class="azioni" style="margin-top:0">
        <button class="b" onclick="Documenti.salvaDati('${U.esc(codice)}')">Salva dati</button>
      </div>

      <h3>Versioni caricate</h3>
      ${file.length ? `<table class="tabdati"><tbody>${file.map((f,i) => `<tr>
        <td>${U.esc(f.nome)}${f.note ? '<br><small style="color:var(--tenue)">' + U.esc(f.note) + '</small>' : ''}</td>
        <td><small>${U.data(f.caricato)}</small></td>
        <td class="num"><small>${(f.byte/1024).toFixed(0)} kB</small></td>
        <td style="white-space:nowrap">
          <button class="b piccolo" onclick="API.post('/apri',{percorso:${JSON.stringify(f.percorso)}})">Apri</button>
          <button class="b piccolo pericolo" onclick="Documenti.eliminaFile('${U.esc(codice)}',${i})">×</button>
        </td></tr>`).join('')}</tbody></table>
        <p style="font-size:13px;color:var(--tenue)">La più recente è in cima: è quella da usare.</p>` :
        '<p style="color:var(--tenue)">Nessun file caricato.</p>'}

      <h3>Carica una nuova versione</h3>
      <input type="file" id="dc-file" style="font-size:14px">
      <div class="campo" style="margin-top:10px"><label>Nota sulla versione</label>
        <input type="text" id="dc-notafile" placeholder="es. revisione settembre 2026"></div>
      <div class="azioni">
        <button class="b primario" id="dc-invia" onclick="Documenti.carica('${U.esc(codice)}')">Carica</button>
        ${!d.daCatalogo ? `<button class="b pericolo" onclick="Documenti.elimina('${U.esc(codice)}')">Elimina documento</button>` : ''}
      </div>`);
  },

  async carica(codice){
    const inp = document.getElementById('dc-file');
    const f = inp.files && inp.files[0];
    if(!f) return avviso('Scegli un file', 'err');
    if(f.size > 40*1024*1024) return avviso('File troppo grande (massimo 40 MB)', 'err');
    const b = document.getElementById('dc-invia');
    b.disabled = true; b.innerHTML = '<span class="filo"></span> Carico…';
    const dati = await new Promise(res => {
      const r = new FileReader();
      r.onload = () => res(r.result);
      r.readAsDataURL(f);
    });
    const r = await API.post('/documenti/carica', {codice, nome:f.name, dati,
      note: document.getElementById('dc-notafile').value});
    b.disabled = false; b.textContent = 'Carica';
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso('Documento archiviato' + (r.scadenza ? ' — scadenza ' + U.data(r.scadenza) : ''), 'ok');
    vaiA('documenti');
  },

  async salvaDati(codice){
    const d = this.elenco.find(x => x.codice === codice);
    const voce = Object.assign({}, d);
    voce.dataRevisione = document.getElementById('dc-revisione').value;
    voce.scadenza = document.getElementById('dc-scadenza').value;
    voce.note = document.getElementById('dc-note').value;
    const r = await API.post('/documenti/salva', {documento: voce});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Dati salvati', 'ok'); vaiA('documenti');
  },

  async eliminaFile(codice, indice){
    if(!confirm('Eliminare questa versione del file?')) return;
    await API.post('/documenti/elimina', {codice, indice});
    chiudiModale(); avviso('Versione eliminata'); vaiA('documenti');
  },

  async elimina(codice){
    if(!confirm('Eliminare il documento dall’archivio?')) return;
    await API.post('/documenti/elimina', {codice});
    chiudiModale(); avviso('Documento eliminato'); vaiA('documenti');
  },

  nuovo(){
    modale(`<h3>Nuovo documento in archivio</h3>
      <div class="griglia g2">
        <div class="campo"><label>Codice *</label>
          <input type="text" id="dn-codice" placeholder="es. SCHEDA-GRONDE" class="mono"></div>
        <div class="campo"><label>Categoria</label>
          <select id="dn-categoria">
            ${Object.keys(this.categorie).map(k =>
              `<option value="${k}">${this.categorie[k].nome}</option>`).join('')}
          </select></div>
      </div>
      <div class="campo" style="margin-top:12px"><label>Nome *</label>
        <input type="text" id="dn-nome"></div>
      <div class="campo" style="margin-top:12px"><label>Descrizione</label>
        <textarea id="dn-descrizione" style="min-height:80px"></textarea></div>
      <div class="griglia g2" style="margin-top:12px">
        <div class="campo"><label>Periodicità</label>
          <select id="dn-periodicita">
            <option value="">nessuna</option>
            <option value="120 giorni">120 giorni</option>
            <option value="6 mesi">6 mesi</option>
            <option value="annuale">annuale</option>
            <option value="2 anni">2 anni</option>
            <option value="5 anni">5 anni</option>
            <option value="a revisione">a revisione aziendale</option>
          </select></div>
        <div class="campo"><label>Scadenza</label>
          <input type="date" id="dn-scadenza"></div>
      </div>
      <div class="azioni">
        <button class="b primario" onclick="Documenti.salvaNuovo()">Crea</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button>
      </div>`);
  },

  async salvaNuovo(){
    const v = k => (document.getElementById('dn-' + k) || {}).value || '';
    const codice = v('codice').trim().toUpperCase();
    if(!codice || !v('nome').trim()) return avviso('Codice e nome sono obbligatori', 'err');
    if(this.elenco.some(d => d.codice === codice)) return avviso('Codice già in uso', 'err');
    const r = await API.post('/documenti/salva', {documento:{
      codice, categoria:v('categoria'), nome:v('nome').trim(),
      descrizione:v('descrizione'), periodicita:v('periodicita'),
      scadenza:v('scadenza'), obbligatorio:false, file:[]}});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Documento creato', 'ok'); vaiA('documenti');
  }
};
