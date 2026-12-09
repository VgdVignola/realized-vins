/* DOTX — documenti Word impaginati con un modello .dotx.
   v1.150.0: più documenti insieme (un Word per ciascuno), archivio creati/anno/mese, nome sempre rinominato.
   v1.149.0: libreria dei modelli con drag&drop, documento da trasportare con drag&drop (.docx, .pdf, .txt, .md). */
const Dotx = {
  /* v1.148.0 — sezione dedicata «DOTX» (prima in Fidelizzazione, v1.147.0). Documenti Word: un documento base (testo incollato o file .docx/.md/.txt) impaginato con un
     modello .dotx scelto dalla libreria Tools/modelli-word/ (copertina, header/footer, stili, chiusura con i miei recapiti). */
  doc:{modello:'', titolo:'', destinatario:'', categoria:'', sottotitolo:'', riferimento:'', testo:'', sommario:true, paginaPerCapitolo:true, files:[]},
  GUIDA_MD:`# Titolo 1 = capitolo  ·  ## Titolo 2  ·  ### Titolo 3
- elenco puntato  ·  1. elenco numerato  ·  | tabella | con | barre |
> riquadro informativo  ·  !! avviso di pericolo  ·  >> testo normativo  ·  Fonte: … nota in piccolo
**grassetto**  ·  *corsivo*`,

  async render(){
    let m = {modelli:[]}, c = {documenti:[]};
    try { [m, c] = await Promise.all([API.get('/documenti-word/modelli'), API.get('/documenti-word/creati')]); } catch(e){}
    const D = this.doc;
    if(!D.modello && m.modelli.length) D.modello = (m.modelli.find(x => !x.archivio) || m.modelli[0]).percorso;
    const campo = (k, n, ph) => `<label>${n}<input value="${U.esc(D[k] || '')}" placeholder="${ph || ''}" oninput="Dotx.doc['${k}']=this.value"></label>`;
    const att = m.modelli.filter(x => !x.archivio), arc = m.modelli.filter(x => x.archivio);
    const carta = x => `<div class="dx-mod ${x.percorso === D.modello ? 'scelto' : ''}" onclick="Dotx.doc.modello='${U.esc(x.percorso)}';vaiA('dotx')" title="${U.esc(x.percorso)}">
        <span class="dx-ic">📐</span><b>${U.esc(x.nome)}</b><small>${x.data}${x.archivio ? ' · archivio' : ''}</small></div>`;
    return `<h1>DOTX · Documenti Word</h1>
      <p class="occhiello">Trascina i tuoi modelli .dotx nella libreria, scegli quello di base, poi trascina il documento da trasportare
        nel formato del modello (Word, PDF o testo): VinS lo impagina con copertina, sommario, header e footer e la pagina finale con i tuoi recapiti.</p>
      <div class="fd-griglia dx-griglia">
        <div class="fd-col">
          <h3>1 · Modelli .dotx</h3>
          <div class="dx-drop" id="dx-drop-mod" ondragover="Dotx.sopra(event)" ondragleave="Dotx.fuori(event)" ondrop="Dotx.lascia(event,'modello')"
               onclick="document.getElementById('dx-in-mod').click()">
            <b>⬇️ Trascina qui un .dotx</b><small>oppure clic per sceglierlo · finisce in Tools/modelli-word/</small>
            <input type="file" id="dx-in-mod" accept=".dotx" multiple hidden onchange="Dotx.caricaModelli([...this.files])"></div>
          <div id="dx-esito-mod"></div>
          <p class="cl-origine">Scegli il modello di base (clic):</p>
          <div class="dx-lista">${att.map(carta).join('') || '<div class="vuoto-msg">Nessun modello.</div>'}</div>
          ${arc.length ? `<details><summary>Versioni in archivio (${arc.length})</summary><div class="dx-lista">${arc.map(carta).join('')}</div></details>` : ''}
          <h3>2 · Copertina</h3>
          <div class="fd-doc-campi">
            ${campo('titolo', 'Titolo', 'se vuoto, il primo titolo del documento')}
            ${campo('categoria', 'Categoria', 'es. Relazione tecnica')}
            ${campo('destinatario', 'Destinatario', 'es. Condominio Via Roma 10')}
            ${campo('sottotitolo', 'Sottotitolo', 'una frase')}
            ${campo('riferimento', 'Riferimento', 'es. Rif. preventivo gestionale n. …')}
          </div>
          <label class="fd-doc-spunta"><input type="checkbox" ${D.sommario ? 'checked' : ''} onchange="Dotx.doc.sommario=this.checked"> Sommario</label>
          <label class="fd-doc-spunta"><input type="checkbox" ${D.paginaPerCapitolo ? 'checked' : ''} onchange="Dotx.doc.paginaPerCapitolo=this.checked"> Ogni capitolo su pagina nuova</label>
        </div>
        <div class="fd-col">
          <h3>3 · Documenti da trasportare</h3>
          <div class="dx-drop dx-drop-grande ${D.files.length ? 'pieno' : ''}" ondragover="Dotx.sopra(event)" ondragleave="Dotx.fuori(event)" ondrop="Dotx.lascia(event,'base')"
               onclick="document.getElementById('dx-in-base').click()">
            <b>⬇️ Trascina qui uno o più documenti</b><small>.docx · .pdf · .txt · .md — oppure clic per sceglierli · ne esce un Word per ciascuno</small>
            <input type="file" id="dx-in-base" accept=".docx,.pdf,.txt,.md" multiple hidden onchange="Dotx.caricaBase([...this.files])"></div>
          ${D.files.length ? `<div class="dx-lista">${D.files.map((f, i) => `<div class="dx-mod">
              <span class="dx-ic">${/\.pdf$/i.test(f.nome) ? '📕' : /\.docx$/i.test(f.nome) ? '📘' : '📄'}</span>
              <b>${U.esc(f.nome)}</b><small>titolo: ${U.esc(f.titolo)} <button class="b piccolo fantasma" onclick="Dotx.doc.files.splice(${i},1);vaiA('dotx')">✖</button></small></div>`).join('')}</div>
            <p class="cl-origine">${D.files.length > 1 ? 'Con più file il titolo di ciascuno viene dal nome del file (il campo Titolo vale solo con un file); categoria, destinatario e gli altri campi valgono per tutti.' : ''}</p>` : ''}
          <details ${D.files.length ? '' : 'open'}><summary>…oppure incolla il testo</summary>
            <textarea rows="12" class="fd-doc-testo" placeholder="${U.esc(this.GUIDA_MD)}" oninput="Dotx.doc.testo=this.value" ${D.files.length ? 'disabled' : ''}>${U.esc(D.testo)}</textarea>
            <pre class="fd-t">${U.esc(this.GUIDA_MD)}</pre></details>
          <p class="cl-origine">Modello scelto: <b>${U.esc(D.modello || '—')}</b>. I documenti creati si rinominano sempre <code>AAAA-MM-GG_dotx_titolo_destinatario.docx</code> e vanno in <code>Tools/modelli-word/creati/anno/mese</code>. Dal PDF si prende il testo (non le immagini): titoli ed elenchi
            sono riconosciuti in automatico, i PDF a più colonne possono uscire in disordine.</p>
          <div class="fd-az"><button class="b primario" onclick="Dotx.creaDocumento(this)">📄 Crea ${D.files.length > 1 ? 'i ' + D.files.length + ' documenti' : 'il documento'} Word</button></div>
          <div id="fd-doc-esito"></div>
        </div>
      </div>
      <h3>Documenti creati <button class="b piccolo" onclick="API.post('/documenti-word/apri-cartella', {})">📂 Apri la cartella</button></h3>
      <p class="cl-origine">Archivio: <code>Tools/modelli-word/creati/</code>, una cartella per anno e mese.</p>
      ${c.documenti.length ? c.documenti.map(x => `<div class="fd-cl"><b>${U.esc(x.nome)}</b><small>${U.esc(x.percorso.split('/').slice(0, -1).join(' / '))} · ${x.data}</small>
          <span><a class="b piccolo" href="${x.url}">⬇️ Scarica</a> <button class="b piccolo" onclick="Dotx.apriDoc('${U.esc(x.percorso)}')">Apri in Word</button></span></div>`).join('')
        : '<div class="vuoto-msg">Ancora nessun documento.</div>'}`;
  },

  // ---- drag & drop
  sopra(e){ e.preventDefault(); e.currentTarget.classList.add('sopra'); },
  fuori(e){ e.currentTarget.classList.remove('sopra'); },
  lascia(e, dove){
    e.preventDefault(); e.currentTarget.classList.remove('sopra');
    const fs = [...(e.dataTransfer.files || [])];
    if(dove === 'modello') return this.caricaModelli(fs);
    if(fs.length) this.caricaBase(fs);
  },
  leggi(f){ return new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = ko; r.readAsDataURL(f); }); },

  async caricaModelli(fs){
    const box = document.getElementById('dx-esito-mod'), righe = [];
    for(const f of fs){
      if(!/\.dotx$/i.test(f.name)){ righe.push(`✖ ${U.esc(f.name)}: serve un .dotx`); continue; }
      const dati = await this.leggi(f);
      let r = await API.post('/documenti-word/carica-modello', {nome:f.name, file:dati});
      if(r.esiste && confirm(`Esiste già «${f.name}». Sostituirlo?`)) r = await API.post('/documenti-word/carica-modello', {nome:f.name, file:dati, sostituisci:true});
      if(r.ok){
        this.doc.modello = r.percorso;
        righe.push(`✔ ${U.esc(r.nome)} · struttura ${U.esc(r.struttura)}${r.stiliMancanti.length ? ' · stili mancanti: ' + U.esc(r.stiliMancanti.join(', ')) + ' (useranno «Normale»)' : ''}`);
      } else righe.push(`✖ ${U.esc(f.name)}: ${U.esc(r.errore || 'errore')}`);
    }
    await vaiA('dotx');
    const b = document.getElementById('dx-esito-mod'); if(b) b.innerHTML = `<div class="box blu"><small>${righe.join('<br>')}</small></div>`;
  },

  titoloDa(nome){   // come sul server: niente estensione, date e sigle tecniche
    let t = nome.replace(/\.[^.]+$/, '').replace(/\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}[./]\d{1,2}[./]\d{2,4}\b/g, ' ')
      .replace(/\b(agg|rev|def|bozza|copia|v\d+)\b\.?/gi, ' ').replace(/[_\-+]+/g, ' ').replace(/\s+/g, ' ').trim();
    const sigle = ['EA', 'IVA', 'TC', 'RA', 'RC', 'PEC', 'SDD', 'TAN', 'TAEG', 'CF', 'ISO'];
    t = t.split(' ').map(w => w === w.toUpperCase() && !sigle.includes(w) && !/\d/.test(w) ? w.toLowerCase() : w).join(' ');
    return t.charAt(0).toUpperCase() + t.slice(1);
  },

  async caricaBase(fs){
    const ok = fs.filter(f => /\.(docx|pdf|txt|md)$/i.test(f.name)), no = fs.filter(f => !ok.includes(f));
    if(no.length) alert('Saltati (formato non ammesso): ' + no.map(f => f.name).join(', ') + '\nFormati: .docx, .pdf, .txt, .md');
    for(const f of ok) this.doc.files.push({nome:f.name, dati:await this.leggi(f), titolo:this.titoloDa(f.name)});
    vaiA('dotx');
  },

  async creaDocumento(btn){
    const D = this.doc, box = document.getElementById('fd-doc-esito');
    if(!D.files.length && !D.testo.trim()){ box.innerHTML = '<div class="box giallo">Trascina uno o più documenti o incolla un testo.</div>'; return; }
    btn.disabled = true;
    const base = {modello:D.modello, categoria:D.categoria, destinatario:D.destinatario, sottotitolo:D.sottotitolo,
                  riferimento:D.riferimento, sommario:D.sommario, paginaPerCapitolo:D.paginaPerCapitolo};
    const lavori = D.files.length ? D.files.map(f => Object.assign({}, base, {file:f.dati, nomeFile:f.nome,
                       titolo: D.files.length === 1 && D.titolo ? D.titolo : f.titolo}))
                   : [Object.assign({}, base, {testo:D.testo, titolo:D.titolo})];
    const righe = [];
    for(const [i, l] of lavori.entries()){
      box.innerHTML = `<div class="cl-origine">Impagino ${i + 1} di ${lavori.length}…</div>`;
      let r;
      try { r = await API.post('/documenti-word/crea', l); } catch(e){ r = {errore:'Server non raggiungibile.'}; }
      righe.push(!r || r.errore ? `✖ ${U.esc(l.nomeFile || 'testo')}: ${U.esc((r && r.errore) || 'errore')}`
        : `✔ ${l.nomeFile ? U.esc(l.nomeFile) + ' → ' : ''}<b>${U.esc(r.nome)}</b> <a class="b piccolo" href="${r.url}">⬇️</a>
           <button class="b piccolo" onclick="Dotx.apriDoc('${U.esc(r.percorso)}')">Apri</button>`);
    }
    btn.disabled = false;
    if(lavori.length && righe.every(x => x.startsWith('✔'))) D.files = [];
    await vaiA('dotx');
    const b2 = document.getElementById('fd-doc-esito');
    if(b2) b2.innerHTML = `<div class="box blu">${righe.join('<br>')}<br><small class="cl-origine">All'apertura Word chiede di aggiornare i campi (sommario e numeri di pagina): rispondi Sì.</small></div>`;
  },

  async apriDoc(nome){ await API.post('/documenti-word/apri', {nome}); }
};
