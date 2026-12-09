/* v1.155.0 — 🧠 Brain: vista a grafo del companybrain, tipo Obsidian.
   Nodi: cartelle, file (Raw, Context, knowledge-base, companybrain, Tools), clienti, luoghi, persone (Info di lavoro).
   Legami: cartella → file, [[collegamenti]] fra note, menzioni riconosciute nei nomi e nei testi (proposte, tratteggiate),
   cliente → luogo. Colori per stato del file: da classificare, nome non a norma, a norma; orfani evidenziati.
   Solo lettura: niente si sposta da qui. */

const Brain = {
  d:null, g:null, filtro:{file:true, cartella:true, cliente:true, luogo:true, persona:true}, stato:'', q:'', scelto:null,
  COL:{cartella:'#94a3b8', cliente:'#1D3F8F', luogo:'#0e8a8a', persona:'#8e44ad',
       da_classificare:'#d8850f', non_a_norma:'#c0392b', a_norma:'#159c62'},

  async render(){
    this.g = null;
    setTimeout(() => this.avvia(), 0);
    return `<h1>🧠 Brain</h1>
      <p class="occhiello">Il companybrain come grafo: cartelle, documenti, clienti, luoghi e persone, con i loro collegamenti.
        Serve a controllare che ogni file sia archiviato con il nome giusto e collegato a chi riguarda. Solo lettura.</p>
      <div id="br-motore" class="scheda br-motore"><p class="cl-origine">Controllo il motore…</p></div>
      <div id="br-approva" class="scheda br-approva"></div>
      <div id="br-raw" class="scheda br-raw"></div>
      <div id="br-stat" class="kpi"></div>
      <div class="azioni br-barra">
        <input type="search" id="br-q" placeholder="🔍 Cerca un nodo…" oninput="Brain.q=this.value;Brain.ridisegna(true)">
        ${['file','cartella','cliente','luogo','persona'].map(t => `<label><input type="checkbox" ${this.filtro[t] ? 'checked' : ''}
          onchange="Brain.filtro['${t}']=this.checked;Brain.ridisegna()"> ${{file:'📄 file', cartella:'📁 cartelle', cliente:'👤 clienti', luogo:'📍 luoghi', persona:'ℹ️ persone'}[t]}</label>`).join('')}
        <select onchange="Brain.stato=this.value;Brain.ridisegna()"><option value="">tutti i file</option>
          <option value="da_classificare">🟠 da classificare</option><option value="non_a_norma">🔴 nome non a norma</option>
          <option value="a_norma">🟢 a norma</option><option value="orfano">⚪ orfani (senza collegamenti)</option></select>
        <button class="b piccolo" onclick="Brain.carica(true)">↻ Ricalcola</button>
      </div>
      <div class="br-wrap"><div id="br-grafo"><p class="cl-origine" style="padding:20px">Costruisco il grafo…</p></div>
        <aside id="br-dett"><p class="cl-origine">Clicca un nodo per vedere cosa è e a cosa è collegato.</p></aside></div>
      <div class="br-leg">
        <span><i style="background:${this.COL.da_classificare}"></i>file da classificare</span>
        <span><i style="background:${this.COL.non_a_norma}"></i>nome non a norma</span>
        <span><i style="background:${this.COL.a_norma}"></i>a norma</span>
        <span><i style="background:${this.COL.cartella}"></i>cartella</span>
        <span><i style="background:${this.COL.cliente}"></i>cliente</span>
        <span><i style="background:${this.COL.luogo}"></i>luogo</span>
        <span><i style="background:${this.COL.persona}"></i>persona</span>
        <span>— [[collegamento]] · <b style="color:#25D366">—</b> confermato · - - menzione proposta (✔/✕ nel pannello)</span></div>`;
  },

  async libreria(){
    if(window.ForceGraph) return;
    await new Promise((ok, ko) => { const s = document.createElement('script');
      s.src = 'https://cdn.jsdelivr.net/npm/force-graph@1.43.5/dist/force-graph.min.js'; s.onload = ok; s.onerror = ko; document.head.appendChild(s); });
  },

  /* ⚙️ Motore: stato del convertitore (Mac / Oracle), lettura dell'ingresso (L1), ultimi lavori */
  async motore(){
    const el = document.getElementById('br-motore'); if(!el) return;
    let r; try { r = await API.get('/brain/motore'); } catch(e){ return; }
    const conv = r.convertitori || [];
    const acceso = conv.find(c => c.raggiungibile);
    const conta = acceso ? acceso.conta || {} : {};
    el.innerHTML = `<div class="br-motore-testa"><b>⚙️ Motore</b>
        ${conv.map(c => `<span class="br-sem ${c.raggiungibile ? 'ok' : 'ko'}">${c.raggiungibile ? '🟢' : '🔴'} ${/127\.0\.0\.1|localhost/.test(c.url) ? 'Mac' : 'Oracle'}
          ${c.raggiungibile ? '· vista ' + U.esc(c.vista || '') : '· spento'}</span>`).join('')}
        <span class="cl-origine">modalità ${U.esc(r.modalita)} · notte ${acceso && acceso.notturno && acceso.notturno.attivo ? 'alle ' + U.esc(acceso.notturno.ora) : 'spenta'}</span>
        <span style="flex:1"></span>
        <button class="b piccolo primario" onclick="Brain.leggi()" ${acceso ? '' : 'disabled'}>📖 Leggi l'ingresso (L1)</button>
        <button class="b piccolo" onclick="Brain.motore()">↻</button></div>
      <div class="cl-origine">Coda: ${conta.attesa || 0} in attesa · ${conta.in_corso || 0} in corso · ${conta.fatto || 0} fatti · ${conta.errore || 0} errori</div>
      ${acceso && (acceso.ultimi || []).length ? `<details><summary>Ultimi lavori</summary><table class="tabdati"><tbody>
        ${acceso.ultimi.slice(0, 15).map(u => `<tr><td>${U.esc(u.nome)}</td><td>${U.esc(u.stato)}</td><td>${u.qualita != null ? 'q ' + u.qualita : ''}</td>
          <td><small>${U.esc(u.metodo || u.errore || '')}</small></td></tr>`).join('')}</tbody></table></details>` : ''}`;
    if(conta.attesa || conta.in_corso) setTimeout(() => { if(document.getElementById('br-motore')) this.motore(); }, 5000);
  },
  async leggi(){
    const r = await API.post('/brain/leggi', {});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('📖 ' + (r.accodati || 0) + ' file in lettura', 'ok');
    this.motore();
  },

  /* 🏷 L2: proposte di tipo, data, soggetto, nome e cartella; approva / correggi / attesa / scarta; annulla */
  pr:null,
  async proposte(){
    const el = document.getElementById('br-approva'); if(!el) return;
    let r; try { r = await API.get('/brain/proposte'); } catch(e){ return; }
    this.pr = r;
    const j = r.job, sicure = r.proposte.filter(p => p.confidenza >= r.soglia);
    el.innerHTML = `<div class="br-motore-testa"><b>🏷 Da approvare (L2)</b>
        <span class="cl-origine">${r.proposte.length} proposte · ${sicure.length} sicure (≥ ${Math.round(r.soglia * 100)}%)</span>
        ${j.in_corso ? `<span class="br-sem">⏳ classifico ${j.fatti}/${j.totale}…</span>` : ''}
        <span style="flex:1"></span>
        <button class="b piccolo" onclick="Brain.classifica()" ${j.in_corso ? 'disabled' : ''}>🏷 Classifica l'ingresso</button>
        ${sicure.length ? `<button class="b piccolo primario" onclick="Brain.approvaSicure()">✔ Approva le ${sicure.length} sicure</button>` : ''}
        ${r.proposte.length ? `<button class="b piccolo primario" onclick="Brain.approvaTutte()">✔✔ Approva tutte (${r.proposte.length})</button>` : ''}
        <button class="b piccolo" onclick="Brain.registro()">↶ Registro e annulla</button></div>
      ${r.proposte.length ? `<div class="br-pr-lista">${r.proposte.map((p, i) => `<div class="br-pr ${p.confidenza >= r.soglia ? 'sicura' : 'dubbia'}">
          <div class="br-pr-testa"><span class="br-conf">${Math.round(p.confidenza * 100)}%</span>
            <b>${U.esc(p.tipo)}</b> ${U.esc(p.tipoNome || '')} · <small class="cl-origine">${U.esc(p.nomeAttuale)}</small>
            <a class="b piccolo fantasma" target="_blank" href="/api/brain/file?p=${encodeURIComponent('Tools/vins/companybrain/' + p.file + '.md')}">📖</a></div>
          <input class="br-pr-nome" id="br-n-${i}" value="${U.esc(p.nome)}" title="Nome proposto: correggilo se serve">
          <input class="br-pr-cart" id="br-c-${i}" value="${U.esc(p.cartella)}" title="Cartella di destinazione nel companybrain">
          <small class="cl-origine">${U.esc(p.perche || '')}${p.clienteId ? ' · 👤 collegato al cliente' : ''}</small>
          <div class="azioni"><button class="b piccolo primario" onclick="Brain.decidi(${i},'approva')">✔ Approva</button>
            <button class="b piccolo" onclick="Brain.decidi(${i},'attesa')">⏸ Attesa</button>
            <button class="b piccolo fantasma" onclick="Brain.decidi(${i},'scarta')">🗑 Scarta</button></div></div>`).join('')}</div>`
        : '<p class="cl-origine">Nessuna proposta da approvare. «Classifica l’ingresso» prepara le proposte per i file letti (L1).</p>'}`;
    if(j.in_corso) setTimeout(() => { if(document.getElementById('br-approva')) this.proposte(); }, 6000);
  },
  async classifica(){
    const r = await API.post('/brain/classifica', {limite:40});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('🏷 Classifico ' + (r.avviati || 0) + ' file…', 'ok'); this.proposte();
  },
  async decidi(i, azione){
    const p = this.pr.proposte[i];
    const voce = {file:p.file, azione, nome:document.getElementById('br-n-' + i).value.trim(), cartella:document.getElementById('br-c-' + i).value.trim()};
    const r = await API.post('/brain/applica', {voci:[voce]});
    if(r.errore) return avviso(r.errore, 'err');
    avviso({approva:'✔ Archiviato: ', attesa:'⏸ In attesa: ', scarta:'🗑 Scartato: '}[azione] + (r.fatti[0] ? r.fatti[0].dove : ''), 'ok');
    this.proposte(); this.carica(true);
  },
  async approvaSicure(){
    const sicure = this.pr.proposte.map((p, i) => ({p, i})).filter(x => x.p.confidenza >= this.pr.soglia);
    if(!confirm('Archiviare ' + sicure.length + ' file con il nome e la cartella proposti? Ogni spostamento resta annullabile.')) return;
    const voci = sicure.map(({p, i}) => ({file:p.file, azione:'approva', nome:document.getElementById('br-n-' + i).value.trim(), cartella:document.getElementById('br-c-' + i).value.trim()}));
    const r = await API.post('/brain/applica', {voci});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('✔ ' + r.fatti.length + ' file archiviati', 'ok'); this.proposte(); this.carica(true);
  },
  /* v1.185.2 — approva in blocco tutte le proposte visibili, con nome e cartella come sono nei campi (corretti compresi) */
  async approvaTutte(){
    const tutte = this.pr.proposte.map((p, i) => ({p, i}));
    if(!confirm('Archiviare TUTTI i ' + tutte.length + ' file con il nome e la cartella scritti nei campi (anche quelli sotto la soglia di sicurezza)? Ogni spostamento resta annullabile dal Registro.')) return;
    const voci = tutte.map(({p, i}) => ({file:p.file, azione:'approva', nome:document.getElementById('br-n-' + i).value.trim(), cartella:document.getElementById('br-c-' + i).value.trim()}));
    const r = await API.post('/brain/applica', {voci});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('✔ ' + r.fatti.length + ' file archiviati', 'ok'); this.proposte(); this.carica(true);
  },
  async registro(){
    const r = await fetch('/api/brain/file?p=' + encodeURIComponent('Tools/vins/companybrain/25_SISTEMA/log-archiviazione.jsonl')).then(x => x.ok ? x.text() : '');
    const el = (r || '').trim().split('\n').filter(Boolean).map(x => { try { return JSON.parse(x); } catch(e){ return null; } }).filter(Boolean).reverse().slice(0, 40);
    modale(`<h3>↶ Registro dell'archivio</h3><p class="cl-origine">Ogni spostamento si può annullare: il file torna dov'era, con i suoi file accompagnatori.</p>
      ${el.length ? `<table class="tabdati"><tbody>${el.map(v => `<tr><td><small>${U.esc(v.quando)}</small></td><td>${U.esc(v.azione)}</td>
        <td><small>${U.esc((v.coppie && v.coppie[0] ? v.coppie[0][0].split('/').pop() + ' → ' + v.coppie[0][1] : ''))}</small></td>
        <td>${v.annullato ? '<small>annullato</small>' : v.azione === 'raw-nel-brain' ? '' : `<button class="b piccolo" onclick="Brain.annulla('${v.id}')">Annulla</button>`}</td></tr>`).join('')}</tbody></table>`
        : '<p>Nessuna operazione.</p>'}`);
  },
  async annulla(id){
    const r = await API.post('/brain/annulla', {id});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('↶ Annullato: il file è tornato nell’ingresso', 'ok'); this.proposte(); this.carica(true);
  },

  /* Raw nel companybrain: anteprima «da → a», poi spostamento con conferma; al posto di Raw resta un collegamento */
  async raw(){
    const el = document.getElementById('br-raw'); if(!el) return;
    let r; try { r = await API.get('/brain/raw'); } catch(e){ return; }
    if(r.fatto){ el.innerHTML = `<b>📦 Raw</b> <span class="cl-origine">è già nel companybrain (${U.esc(r.collegamento)}); i percorsi Raw/… restano validi.</span>`; return; }
    el.innerHTML = `<details><summary><b>📦 Porta Raw/ nel companybrain</b> <span class="cl-origine">${r.file} file · ${r.mb} MB → poi lettura (L1) e classificazione</span></summary>
      <p>Da <code>${U.esc(r.da)}</code><br>a <code>${U.esc(r.a)}</code> (struttura delle cartelle conservata).</p>
      <table class="tabdati"><tbody>${r.cartelle.map(c => `<tr><td>${U.esc(c.nome)}</td><td class="num">${c.file}</td></tr>`).join('')}</tbody></table>
      <p class="cl-origine">${U.esc(r.nota)} Usano Raw/: ${r.riferimenti.map(U.esc).join(' · ')}.</p>
      <button class="b giallo" onclick="Brain.spostaRaw()">📦 Sposta Raw nel companybrain</button></details>`;
  },
  async spostaRaw(){
    if(prompt('Scrivi SPOSTA per portare Raw/ nel companybrain (resta un collegamento al suo posto):') !== 'SPOSTA') return;
    const r = await API.post('/brain/raw', {conferma:'SPOSTA'});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('📦 Raw spostato: ' + r.file + ' file. Ora «📖 Leggi» e poi «🏷 Classifica».', 'ok');
    this.raw(); this.carica(true);
  },

  async collega(fid, nid, valore){
    const r = await API.post('/brain/collega', {file:fid, nodo:nid, valore});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(valore === 'si' ? '✔ Collegamento confermato' : '✕ Collegamento scartato', 'ok');
    await this.carica(true); this.dettaglio(fid);
  },

  async avvia(){
    this.proposte(); this.raw();
    this.motore();
    try { await this.libreria(); } catch(e){ document.getElementById('br-grafo').innerHTML = '<div class="vuoto-msg">Libreria del grafo non raggiungibile (serve internet la prima volta).</div>'; return; }
    await this.carica(false);
  },

  async carica(forza){
    const r = await API.get('/brain/grafo' + (forza ? '?forza=1' : ''));
    if(r.errore) return avviso(r.errore, 'err');
    this.d = r;
    const s = r.stat;
    if(!document.getElementById('br-stat')) return;   // v3.0.0: pagina già lasciata mentre il grafo arrivava
    document.getElementById('br-stat').innerHTML = [
      [s.file, 'file'], [s.L1 + ' · ' + s.L2 + ' · ' + s.L3, 'L1 letti · L2 a norma · L3 collegati'], [s.da_classificare, 'da classificare', 'giallo'], [s.non_a_norma, 'nome non a norma', 'rosso'], [s.a_norma, 'a norma'],
      [s.orfani, 'orfani'], [s.clienti_collegati, 'clienti collegati'], [s.legami, 'collegamenti']]
      .map(([v, l, c]) => `<div class="k ${c || ''}"><div class="v">${v}</div><div class="l">${l}</div></div>`).join('');
    this.ridisegna();
  },

  visibili(){
    const q = this.q.toLowerCase();
    const ok = n => this.filtro[n.tipo] !== false &&
      (n.tipo !== 'file' || !this.stato || (this.stato === 'orfano' ? n.orfano : n.stato === this.stato));
    let nodi = this.d.nodi.filter(ok);
    const ids = new Set(nodi.map(n => n.id));
    let legami = this.d.legami.filter(l => ids.has(l.s) && ids.has(l.t));
    if(q){   // cercando: il nodo trovato e i vicini
      const trovati = new Set(nodi.filter(n => (n.nome + ' ' + (n.percorso || '')).toLowerCase().includes(q)).map(n => n.id));
      legami.forEach(l => { if(trovati.has(l.s) || trovati.has(l.t)){ trovati.add(l.s); trovati.add(l.t); } });
      nodi = nodi.filter(n => trovati.has(n.id)); legami = legami.filter(l => trovati.has(l.s) && trovati.has(l.t));
    }
    return {nodes: nodi.map(n => Object.assign({}, n)), links: legami.map(l => ({source:l.s, target:l.t, tipo:l.tipo}))};
  },

  colore(n){
    if(n.tipo === 'file') return n.orfano && this.stato !== 'orfano' ? '#cbd5e1' : this.COL[n.stato] || '#999';
    return this.COL[n.tipo] || '#999';
  },

  ridisegna(){
    const el = document.getElementById('br-grafo'); if(!el || !this.d || !window.ForceGraph) return;
    const dati = this.visibili();
    if(!this.g){
      el.innerHTML = '';
      this.g = ForceGraph()(el).width(el.clientWidth).height(el.clientHeight || 620).backgroundColor('#0f1b33')
        .nodeId('id').nodeLabel(n => (n.tipo === 'file' ? '📄 ' : n.tipo === 'cartella' ? '📁 ' : '') + n.nome)
        .nodeVal(n => n.tipo === 'cartella' ? 4 : n.tipo === 'cliente' || n.tipo === 'persona' ? 3 : 1.4)
        .nodeColor(n => this.colore(n))
        .linkColor(l => l.tipo === 'menzione' ? 'rgba(245,232,75,.55)' : l.tipo === 'confermato' ? 'rgba(37,211,102,.9)' : l.tipo === 'link' ? 'rgba(255,255,255,.8)' : 'rgba(148,163,184,.35)')
        .linkLineDash(l => l.tipo === 'menzione' ? [3, 3] : null)
        .linkWidth(l => l.tipo === 'link' || l.tipo === 'confermato' ? 1.6 : 0.8)
        .onNodeClick(n => this.dettaglio(n.id))
        .nodeCanvasObjectMode(() => 'after')
        .nodeCanvasObject((n, ctx, scala) => {
          if(scala < 2.2 && n.tipo === 'file') return;
          ctx.font = (n.tipo === 'cartella' ? 'bold ' : '') + 10 / scala + 'px system-ui'; ctx.fillStyle = 'rgba(230,236,247,.85)';
          ctx.fillText(n.nome.slice(0, 34), n.x + 4, n.y + 3);
        });
      new ResizeObserver(() => this.g && this.g.width(el.clientWidth)).observe(el);
    }
    this.g.graphData(dati);
  },

  dettaglio(id){
    const n = this.d.nodi.find(x => x.id === id); if(!n) return;
    const nn = Object.fromEntries(this.d.nodi.map(x => [x.id, x]));
    const vicini = this.d.legami.filter(l => l.s === id || l.t === id).map(l => ({l, n: nn[l.s === id ? l.t : l.s]})).filter(x => x.n);
    const STATO = {da_classificare:'🟠 da classificare', non_a_norma:'🔴 nome non a norma', a_norma:'🟢 a norma'};
    document.getElementById('br-dett').innerHTML = `<h3>${U.esc(n.nome)}</h3>
      <p class="cl-origine">${{file:'📄 File', cartella:'📁 Cartella', cliente:'👤 Cliente', luogo:'📍 Luogo', persona:'ℹ️ Persona'}[n.tipo] || n.tipo}
        ${n.percorso ? '<br><code>' + U.esc(n.percorso) + '</code>' : ''}</p>
      ${n.tipo === 'file' ? `<p><b>${n.livello || ''}</b> · ${n.letto ? '📖 letto' : 'non ancora letto'} · ${STATO[n.stato] || ''}${n.orfano ? ' · ⚪ non collegato a clienti, luoghi o note' : ''}${n.elenco ? ' · elenco con ' + n.elenco + ' nomi' : ''}</p>
        <p><a class="b piccolo" target="_blank" href="/api/brain/file?p=${encodeURIComponent(n.percorso)}">Apri il file</a>
          ${n.letto && !/\.(md|txt)$/i.test(n.percorso) ? `<a class="b piccolo" target="_blank" href="/api/brain/file?p=${encodeURIComponent(n.percorso + '.md')}">📖 Testo (.md)</a>` : ''}</p>` : ''}
      ${n.tipo === 'cliente' ? `<p><button class="b piccolo" onclick="Clienti.apri('${U.esc(n.rif)}')">Apri la scheda</button></p>` : ''}
      <h4>Collegamenti (${vicini.length})</h4>
      <ul class="br-vicini">${vicini.slice(0, 80).map(({l, n: v}) => `<li><a href="#" onclick="Brain.dettaglio('${U.esc(v.id)}');return false">
        ${{file:'📄', cartella:'📁', cliente:'👤', luogo:'📍', persona:'ℹ️'}[v.tipo] || '•'} ${U.esc(v.nome)}</a>
        <small>${{menzione:'menzione proposta', confermato:'✔ confermato', link:'[[collegamento]]', cartella:'cartella', luogo:'luogo'}[l.tipo] || l.tipo}
          ${l.tipo === 'menzione' ? (() => { const f = n.tipo === 'file' ? n.id : v.id, e = n.tipo === 'file' ? v.id : n.id;
            return ` <button class="b piccolo" onclick="Brain.collega('${U.esc(f)}','${U.esc(e)}','si')">✔</button><button class="b piccolo fantasma" onclick="Brain.collega('${U.esc(f)}','${U.esc(e)}','no')">✕</button>`; })() : ''}</small></li>`).join('')}</ul>`;
    if(this.g){ const g = this.g.graphData().nodes.find(x => x.id === id); if(g && g.x !== undefined){ this.g.centerAt(g.x, g.y, 600); this.g.zoom(3, 600); } }
  },
};
