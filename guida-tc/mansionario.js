/* VinS Realized · 📘 Mansionario (v1.71.0, fase 1): mappa delle sezioni (stato, ordine, sospensione, nuova sezione)
   e vista sezione con testo md modificabile e anteprima. I file md in companybrain/00_Progetto/mansionario-TC restano la fonte unica. */
const Mansionario = {
  dati: null, corrente: null, sporco: false, filtroLiv: '',
  COLORI: {'da-scrivere': '#e9ecef', 'bozza': '#fff3cd', 'in-revisione': '#dbe9ff', 'completa': '#d4edda', 'sospesa': '#f1f1f1'},
  NOMI: {'da-scrivere': '⬜ da scrivere', 'bozza': '🟨 bozza', 'in-revisione': '🟦 in revisione', 'completa': '🟩 completa', 'sospesa': '⏸ sospesa'},
  esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); },
  async api(url, corpo){
    const r = await fetch(url, corpo ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(corpo)} : {});
    return r.json();
  },

  /* ---------- anteprima md (titoli, grassetto, elenchi, tabelle, codice, marcatori, ID fonti) */
  md(t){
    const righe = String(t || '').split('\n'); let out = [], tab = [], cod = false, lista = false;
    const inl = s => this.esc(s)
      .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\*(.+?)\*/g, '<i>$1</i>').replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\[(VERIFICATO)[^\]]*\]/g, '<span style="background:#d4edda;color:#155724;padding:0 4px;border-radius:3px">✔ $1</span>')
      .replace(/\[(DA VERIFICARE)([^\]]*)\]/g, '<span style="background:#fff3cd;color:#664d03;padding:0 4px;border-radius:3px" title="$2">⚠ $1</span>')
      .replace(/\[(DA DECIDERE)([^\]]*)\]/g, '<span style="background:#f8d7da;color:#721c24;padding:0 4px;border-radius:3px" title="$2">❓ $1</span>')
      .replace(/\[((?:[NDSRPI]\d{2})(?:[,–\-]\s?[NDSRPI]?\d{2})*)([^\]]*)\]/g, (m, ids, resto) =>
        '[' + ids.split(/([,–\-]\s?)/).map(x => /^[NDSRPI]\d{2}$/.test(x)
          ? `<a href="/api/normativa/file?f=companybrain/03_Formazione/fonti-normative/testi/${x}.txt" target="_blank" title="Apri il testo della fonte">${x}</a>` : x).join('') + resto + ']');
    const chiudiTab = () => { if(!tab.length) return;
      const celle = r => r.replace(/^\||\|$/g, '').split('|').map(c => c.trim());
      const [h, , ...b] = tab;
      out.push('<table class="tab" style="margin:8px 0"><tr>' + celle(h).map(c => `<th>${inl(c)}</th>`).join('') + '</tr>' +
        b.map(r => '<tr>' + celle(r).map(c => `<td>${inl(c)}</td>`).join('') + '</tr>').join('') + '</table>'); tab = []; };
    const chiudiLista = () => { if(lista){ out.push('</ul>'); lista = false; } };
    for(const r of righe){
      if(r.startsWith('```')){ chiudiTab(); chiudiLista(); out.push(cod ? '</pre>' : '<pre style="background:#f6f8fa;color:#222;padding:8px">'); cod = !cod; continue; }
      if(cod){ out.push(this.esc(r)); continue; }
      if(/^\s*\|/.test(r)){ chiudiLista(); tab.push(r); continue; } else chiudiTab();
      let m;
      if((m = r.match(/^(#{1,4}) (.+)/))){ chiudiLista(); const n = m[1].length + 1; out.push(`<h${n}>${inl(m[2])}</h${n}>`); continue; }
      if((m = r.match(/^\s*(?:[-*]|\d+\.) (.+)/))){ if(!lista){ out.push('<ul>'); lista = true; } out.push(`<li>${inl(m[1])}</li>`); continue; }
      chiudiLista();
      if(r.startsWith('> ')){ out.push(`<blockquote style="border-left:3px solid #0073E6;margin:6px 0;padding:4px 10px;background:#f4f8ff;color:#222">${inl(r.slice(2))}</blockquote>`); continue; }
      if(/^---+$/.test(r.trim())){ out.push('<hr>'); continue; }
      out.push(r.trim() ? `<p style="margin:4px 0">${inl(r)}</p>` : '');
    }
    chiudiTab(); chiudiLista(); if(cod) out.push('</pre>');
    return out.join('\n');
  },

  testata(){
    return `<h1>📘 Mansionario del Tecnico Commerciale</h1>
      <p class="nota">Le sezioni sono i file md di <code>companybrain/00_Progetto/mansionario-TC</code>: qui si leggono, si riordinano, si sospendono e si riscrivono.
      Ogni salvataggio fa una copia di sicurezza e aggiorna l'elenco dei riferimenti normativi.</p>`;
  },

  /* ---------- Mappa */
  render(){ setTimeout(() => this.carica(), 20); return this.testata() + '<div id="ma-mappa">Carico le sezioni…</div>'; },
  async carica(){
    try { this.dati = await this.api('/api/mansionario/elenco'); } catch(e){ document.getElementById('ma-mappa').textContent = 'Errore: ' + e; return; }
    this.disegna();
  },
  riga(v){
    const opz = this.dati.stati.map(s => `<option value="${s}"${s === v.stato ? ' selected' : ''}>${this.NOMI[s]}</option>`).join('');
    return `<div class="ma-riga" draggable="true" data-id="${v.id}" style="display:flex;gap:10px;align-items:center;padding:8px 10px;margin:4px 0;border:1px solid #ddd;border-radius:6px;background:${this.COLORI[v.stato] || '#fff'};color:#222;cursor:grab;${v.stato === 'sospesa' ? 'opacity:.6' : ''}">
      <span title="Trascina per riordinare">⠿</span>
      <b style="min-width:42px">${this.esc(v.id)}</b>
      <a style="flex:1;color:#0b3d91;cursor:pointer;font-weight:600" onclick="Mansionario.apri('${v.id}')">${this.esc(v.titolo)}</a>
      <span class="nota" style="color:#444">${(v.livelli || []).join(' · ')}</span>
      <span title="Da verificare / da decidere / parole" style="color:#444;font-size:12px">⚠ ${v.da_verificare} · ❓ ${v.da_decidere} · ${v.parole} parole</span>
      <select onchange="Mansionario.cambiaStato('${v.id}', this.value)" style="color:#222">${opz}</select>
      <button class="b piccolo fantasma" onclick="Mansionario.cambiaStato('${v.id}', '${v.stato === 'sospesa' ? 'bozza' : 'sospesa'}')">${v.stato === 'sospesa' ? '▶ riattiva' : '⏸ sospendi'}</button>
    </div>`;
  },
  disegna(){
    const el = document.getElementById('ma-mappa'); if(!el) return;
    const d = this.dati, sez = d.voci.filter(v => (v.tipo || 'sezione') !== 'esempio'), es = d.voci.filter(v => v.tipo === 'esempio');
    const cont = {}; d.voci.forEach(v => cont[v.stato] = (cont[v.stato] || 0) + 1);
    const link = (f, n) => `<button class="b piccolo fantasma" onclick="Mansionario.vedi('${f}')">${n}</button>`;
    el.innerHTML = `
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin:6px 0">${d.stati.map(s => `<span style="background:${this.COLORI[s]};color:#222;padding:3px 8px;border-radius:12px;font-size:12px">${this.NOMI[s]}: ${cont[s] || 0}</span>`).join('')}</div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin:8px 0">
        ${link(d.altri.blueprint, '🧭 Blueprint')}${link(d.altri.glossario, '📖 Termini tecnici')}${link(d.altri.riferimenti, '⚖ Riferimenti normativi')}
        ${d.brainstorming.map(f => link(f, '💡 ' + f.split('/').pop().replace(/^\d{4}-\d{2}-\d{2}_BRAINSTORMING-|\.md$/g, '').replace(/^\d{4}-\d{2}-\d{2}_/, ''))).join('')}
      </div>
      <h2>Sezioni</h2><div id="ma-sez">${sez.map(v => this.riga(v)).join('')}</div>
      <h2>Esempi</h2><div id="ma-es">${es.map(v => this.riga(v)).join('')}</div>
      <h2>➕ Nuova sezione</h2>
      <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
        <input id="ma-nt" placeholder="Titolo (es. Scheda O7 · Adeguamento potenze)" style="min-width:320px">
        <select id="ma-tipo" style="color:#222"><option value="sezione">Sezione</option><option value="scheda-operazione">Scheda operazione</option><option value="esempio">Esempio</option></select>
        <input id="ma-liv" placeholder="Livelli (junior, senior, tecnico)" style="min-width:220px">
        <button class="b" onclick="Mansionario.nuova()">Crea</button>
      </div>
      <p class="nota">Versioni congelate: ${d.versioni.map(f => this.esc(f)).join(' · ') || 'nessuna'}</p>
      <div id="ma-vedi"></div>`;
    this.trascina(document.getElementById('ma-sez')); this.trascina(document.getElementById('ma-es'));
  },
  trascina(box){
    let presa = null;
    box.querySelectorAll('.ma-riga').forEach(r => {
      r.addEventListener('dragstart', () => { presa = r; r.style.opacity = .4; });
      r.addEventListener('dragend', () => { r.style.opacity = ''; presa = null; });
      r.addEventListener('dragover', e => { e.preventDefault(); if(presa && presa !== r){ const sotto = e.offsetY > r.offsetHeight / 2; box.insertBefore(presa, sotto ? r.nextSibling : r); } });
      r.addEventListener('drop', async e => { e.preventDefault(); await this.api('/api/mansionario/ordina', {ids: [...box.querySelectorAll('.ma-riga')].map(x => x.dataset.id)}); });
    });
  },
  async cambiaStato(id, stato){
    const r = await this.api('/api/mansionario/salva', {id, meta: {stato}});
    if(r.errore) return alert(r.errore);
    await this.carica();
  },
  async nuova(){
    const titolo = document.getElementById('ma-nt').value.trim(); if(!titolo) return alert('Scrivi il titolo');
    const r = await this.api('/api/mansionario/nuova', {titolo, tipo: document.getElementById('ma-tipo').value, livelli: document.getElementById('ma-liv').value});
    if(r.errore) return alert(r.errore);
    this.apri(r.id);
  },
  async vedi(f){
    const r = await this.api('/api/mansionario/file?f=' + encodeURIComponent(f)); const el = document.getElementById('ma-vedi');
    el.innerHTML = r.errore ? r.errore : `<div style="border:1px solid #ccc;border-radius:8px;padding:12px;margin-top:12px;background:#fff;color:#222">
      <div style="display:flex;justify-content:space-between"><b>${this.esc(f)}</b><button class="b piccolo fantasma" onclick="document.getElementById('ma-vedi').innerHTML=''">✕ chiudi</button></div>${this.md(r.testo.replace(/^---\n[\s\S]*?\n---\n/, ''))}</div>`;
    el.scrollIntoView({behavior: 'smooth'});
  },

  /* ---------- Sezione: testo e anteprima */
  apri(id){ this.corrente = id; this.sporco = false; vaiA('mansionariosez'); },
  renderSezione(){
    if(!this.corrente) return this.render();
    setTimeout(() => this.caricaSezione(), 20);
    return `<div style="display:flex;gap:8px;align-items:center;margin-bottom:6px"><button class="b fantasma" onclick="Mansionario.esci()">← Mappa</button><h1 style="margin:0" id="ma-tit">📘 …</h1></div><div id="ma-ed">Carico…</div>`;
  },
  async caricaSezione(){
    const s = await this.api('/api/mansionario/sezione?id=' + encodeURIComponent(this.corrente)), el = document.getElementById('ma-ed');
    if(s.errore){ el.textContent = s.errore; return; }
    const m = s.meta, L = k => (m[k] || []).join(', ');
    document.getElementById('ma-tit').textContent = `📘 ${s.id} · ${m.titolo || ''}`;
    const opz = ['da-scrivere', 'bozza', 'in-revisione', 'completa', 'sospesa'].map(x => `<option value="${x}"${x === m.stato ? ' selected' : ''}>${this.NOMI[x]}</option>`).join('');
    el.innerHTML = `
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:6px;margin-bottom:8px;color:#222">
        <label>Titolo<br><input id="ma-m-titolo" value="${this.esc(m.titolo || '')}" style="width:100%"></label>
        <label>Stato<br><select id="ma-m-stato" style="width:100%;color:#222">${opz}</select></label>
        <label>Livelli<br><input id="ma-m-livelli" value="${this.esc(L('livelli'))}" style="width:100%"></label>
        <label>Comuni<br><input id="ma-m-comuni" value="${this.esc(L('comuni'))}" style="width:100%"></label>
        <label>Operazioni<br><input id="ma-m-operazioni" value="${this.esc(L('operazioni'))}" style="width:100%"></label>
        <label>Fonti (ID)<br><input id="ma-m-fonti" value="${this.esc(L('fonti'))}" style="width:100%"></label>
        <label>Decisioni aperte<br><input id="ma-m-decisioni_aperte" value="${this.esc(L('decisioni_aperte'))}" style="width:100%"></label>
      </div>
      <div style="display:flex;gap:6px;align-items:center;margin:6px 0;flex-wrap:wrap">
        <button class="b" onclick="Mansionario.salva()">💾 Salva</button>
        <span id="ma-stato" class="nota">Ultimo aggiornamento: ${this.esc(m.aggiornato || '')} · ⚠ ${s.da_verificare} da verificare · ❓ ${s.da_decidere} da decidere · ✔ ${s.verificato} verificati · ${this.esc(s.file)}</span>
        <span style="flex:1"></span>
        <span class="nota">Anteprima per livello:</span>
        ${['', 'junior', 'senior', 'tecnico'].map(l => `<button class="b piccolo${this.filtroLiv === l ? '' : ' fantasma'}" onclick="Mansionario.filtroLiv='${l}';Mansionario.anteprima()">${l || 'tutto'}</button>`).join('')}
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
        <textarea id="ma-testo" spellcheck="true" style="width:100%;min-height:70vh;font-family:Menlo,monospace;font-size:13px;color:#222;background:#fff;line-height:1.45">${this.esc(s.corpo)}</textarea>
        <div id="ma-ant" style="min-height:70vh;max-height:80vh;overflow:auto;border:1px solid #ddd;border-radius:6px;padding:10px 14px;background:#fff;color:#222"></div>
      </div>`;
    const ta = document.getElementById('ma-testo');
    let t = null; ta.addEventListener('input', () => { this.sporco = true; clearTimeout(t); t = setTimeout(() => this.anteprima(), 250); });
    ta.addEventListener('keydown', e => { if((e.metaKey || e.ctrlKey) && e.key === 's'){ e.preventDefault(); this.salva(); } });
    this.anteprima();
  },
  anteprima(){
    const ta = document.getElementById('ma-testo'), el = document.getElementById('ma-ant'); if(!ta || !el) return;
    let t = ta.value;
    if(this.filtroLiv){
      const simb = {junior: '🟢', senior: '🔵', tecnico: '⚙️'}[this.filtroLiv];
      // mostra i titoli e i paragrafi che portano il simbolo del livello scelto (o nessun simbolo di livello)
      const blocchi = t.split(/\n(?=#{1,3} )/);
      t = blocchi.filter(b => { const tit = b.split('\n')[0]; return !/[🟢🔵🟣⚙]/.test(tit) || tit.includes(simb); }).join('\n');
    }
    el.innerHTML = this.md(t);
  },
  async salva(){
    const meta = {};
    ['titolo', 'stato', 'livelli', 'comuni', 'operazioni', 'fonti', 'decisioni_aperte'].forEach(k => meta[k] = document.getElementById('ma-m-' + k).value);
    const r = await this.api('/api/mansionario/salva', {id: this.corrente, corpo: document.getElementById('ma-testo').value, meta});
    if(r.errore) return alert(r.errore);
    this.sporco = false;
    document.getElementById('ma-stato').textContent = `✅ Salvato ${new Date().toLocaleTimeString('it-IT')} (copia di sicurezza fatta) · ⚠ ${r.da_verificare} da verificare · ❓ ${r.da_decidere} da decidere · ✔ ${r.verificato} verificati`;
    document.getElementById('ma-tit').textContent = `📘 ${this.corrente} · ${meta.titolo}`;
  },
  esci(){
    if(this.sporco && !confirm('Ci sono modifiche non salvate. Uscire lo stesso?')) return;
    this.sporco = false; vaiA('mansionario');
  },
};

/* ---------- fase 2 (v1.72.0): appunti per sezione e paragrafo, cestino delle idee, fonti collegate, glossario con definizioni al passaggio del mouse */
Object.assign(Mansionario, {
  glos: null, filtroApp: 'nuovo', filtroFonti: '',
  schede(attiva){
    const t = [['mansionario', '🗺 Mappa'], ['mansionarioappunti', '📝 Appunti e idee'], ['mansionariofonti', '⚖ Fonti'], ['mansionarioglossario', '📖 Glossario']];
    return `<div class="azioni" style="gap:6px;flex-wrap:wrap;margin:6px 0">${t.map(([v, n]) => `<button class="b${v === attiva ? '' : ' fantasma'}" onclick="vaiA('${v}')">${n}</button>`).join('')}</div>`;
  },
  async caricaGlos(){ if(!this.glos) this.glos = await this.api('/api/mansionario/glossario'); return this.glos; },
  conGlossario(html){
    if(!this.glos) return html;
    const termini = this.glos.termini.map(t => ({k: t.termine.split(/[/(]/)[0].trim(), d: t.definizione})).filter(t => t.k.length > 2).sort((a, b) => b.k.length - a.k.length);
    const visti = new Set();
    return html.replace(/(<[^>]+>)|([^<]+)/g, (m, tag, txt) => {
      if(tag) return tag;
      for(const t of termini){
        if(visti.has(t.k)) continue;
        const re = new RegExp('(^|[^\\wÀ-ÿ])(' + t.k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')(?![\\wÀ-ÿ])');
        if(re.test(txt)){ visti.add(t.k);
          txt = txt.replace(re, `$1<abbr title="${this.esc(t.d.replace(/\*\*/g, ''))}" style="text-decoration:underline dotted #0073E6;cursor:help">$2</abbr>`); }
      }
      return txt;
    });
  },

  /* appunti nella vista sezione */
  async pannelloAppunti(){
    const el = document.getElementById('ma-app'); if(!el) return;
    const ta = document.getElementById('ma-testo');
    const titoli = (ta ? ta.value : '').split('\n').filter(r => /^#{2,3} /.test(r)).map(r => r.replace(/^#+ /, ''));
    const r = await this.api('/api/mansionario/appunti?sez=' + encodeURIComponent(this.corrente));
    el.innerHTML = `<h3 style="margin:10px 0 4px">📝 Appunti di questa sezione</h3>
      <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:flex-start">
        <select id="ma-a-par" style="color:#222;max-width:260px"><option value="">(tutta la sezione)</option>${titoli.map(t => `<option>${this.esc(t)}</option>`).join('')}</select>
        <textarea id="ma-a-testo" placeholder="Nuovo appunto: idea, correzione, cosa aggiungere…" style="flex:1;min-width:260px;min-height:54px;color:#222"></textarea>
        <button class="b" onclick="Mansionario.aggiungiAppunto()">Aggiungi</button>
      </div>${this.listaAppunti(r.voci, true)}`;
  },
  async aggiungiAppunto(sez){
    const testo = document.getElementById('ma-a-testo').value.trim(); if(!testo) return;
    const par = document.getElementById('ma-a-par') ? document.getElementById('ma-a-par').value : '';
    const r = await this.api('/api/mansionario/appunto', {sez: sez || this.corrente, testo, paragrafo: par});
    if(r.errore) return alert(r.errore);
    sez ? this.renderAppuntiCarica() : this.pannelloAppunti();
  },
  listaAppunti(voci, inSezione){
    if(!voci.length) return '<p class="nota">Nessun appunto.</p>';
    const col = {nuovo: '#fff3cd', integrato: '#d4edda', scartato: '#eee'};
    const sezioni = (this.dati ? this.dati.voci : []).map(v => v.id);
    return voci.map(a => `<div style="border:1px solid #ddd;border-left:4px solid ${a.stato === 'nuovo' ? '#e0a800' : a.stato === 'integrato' ? '#28a745' : '#999'};border-radius:6px;padding:8px;margin:6px 0;background:${col[a.stato] || '#fff'};color:#222">
      <div class="nota" style="color:#444">${this.esc(a.data)} · ${this.esc(a.autore)} · <b>${this.esc(a.stato)}</b>${inSezione ? '' : ' · sezione <b>' + this.esc(a.sezione) + '</b>'}${a.paragrafo ? ' · § ' + this.esc(a.paragrafo) : ''}${a.integrato_in ? ' · in ' + this.esc(a.integrato_in) : ''}</div>
      <div style="white-space:pre-wrap;margin:4px 0">${this.esc(a.testo)}</div>
      ${a.stato === 'nuovo' ? `<div style="display:flex;gap:6px;flex-wrap:wrap">
        <button class="b piccolo" onclick="Mansionario.integra('${a.sezione}','${a.id}')">➕ integra nel testo</button>
        <button class="b piccolo fantasma" onclick="Mansionario.statoApp('${a.sezione}','${a.id}','scartato')">✕ scarta</button>
        <select onchange="if(this.value)Mansionario.sposta('${a.sezione}','${a.id}',this.value)" style="color:#222"><option value="">sposta in…</option><option value="inbox">💡 cestino idee</option>${sezioni.filter(s => s !== a.sezione).map(s => `<option>${s}</option>`).join('')}</select>
      </div>` : `<button class="b piccolo fantasma" onclick="Mansionario.statoApp('${a.sezione}','${a.id}','nuovo')">↺ riapri</button>`}
    </div>`).join('');
  },
  async ricaricaApp(){ document.getElementById('ma-testo') ? (await this.caricaSezione()) : this.renderAppuntiCarica(); },
  async integra(sez, id){
    let dest = sez;
    if(sez === 'inbox'){ dest = prompt('In quale sezione lo integro? (es. P2, E01)'); if(!dest) return; }
    if(document.getElementById('ma-testo') && this.sporco && !confirm('Ci sono modifiche non salvate nel testo: verranno ricaricate. Continuare?')) return;
    const r = await this.api('/api/mansionario/appunto/integra', {sez, id, dest});
    if(r.errore) return alert(r.errore);
    this.ricaricaApp();
  },
  async statoApp(sez, id, stato){ await this.api('/api/mansionario/appunto/stato', {sez, id, stato}); this.ricaricaApp(); },
  async sposta(sez, id, a){ await this.api('/api/mansionario/appunto/sposta', {sez, id, a}); this.ricaricaApp(); },

  /* vista Appunti e idee */
  renderAppunti(){ setTimeout(() => this.renderAppuntiCarica(), 20); return this.testata() + this.schede('mansionarioappunti') + '<div id="ma-tutti">Carico…</div>'; },
  async renderAppuntiCarica(){
    if(!this.dati) this.dati = await this.api('/api/mansionario/elenco');
    const r = await this.api('/api/mansionario/appunti'), el = document.getElementById('ma-tutti'); if(!el) return;
    const voci = r.voci.filter(a => !this.filtroApp || a.stato === this.filtroApp);
    const conta = s => r.voci.filter(a => !s || a.stato === s).length;
    el.innerHTML = `<h2>💡 Cestino delle idee</h2>
      <div style="display:flex;gap:6px;flex-wrap:wrap"><textarea id="ma-a-testo" placeholder="Un'idea che non ha ancora una sezione…" style="flex:1;min-width:280px;min-height:54px;color:#222"></textarea>
      <button class="b" onclick="Mansionario.aggiungiAppunto('inbox')">Aggiungi al cestino</button></div>
      <div style="display:flex;gap:6px;margin:10px 0">${[['nuovo', 'nuovi'], ['integrato', 'integrati'], ['scartato', 'scartati'], ['', 'tutti']].map(([s, n]) =>
        `<button class="b piccolo${this.filtroApp === s ? '' : ' fantasma'}" onclick="Mansionario.filtroApp='${s}';Mansionario.renderAppuntiCarica()">${n} (${conta(s)})</button>`).join('')}</div>
      ${this.listaAppunti(voci, false)}`;
  },

  /* vista Fonti */
  renderFonti(){ setTimeout(() => this.renderFontiCarica(), 20); return this.testata() + this.schede('mansionariofonti') + '<div id="ma-fonti">Carico…</div>'; },
  async renderFontiCarica(){
    if(!this.fontiDati) this.fontiDati = await this.api('/api/mansionario/fonti');
    const d = this.fontiDati, el = document.getElementById('ma-fonti'); if(!el) return;
    const q = this.filtroFonti.toLowerCase();
    const righe = d.fonti.filter(f => !q || (f.id + ' ' + f.titolo + ' ' + f.categoria).toLowerCase().includes(q) || (q === 'non citate' && !f.citata_in.length));
    el.innerHTML = `<p class="nota">${d.citate} fonti su ${d.totale} sono citate nel mansionario. Scrivi «non citate» per vedere quelle ancora da usare.</p>
      <input placeholder="Filtra per ID, titolo, categoria… o «non citate»" value="${this.esc(this.filtroFonti)}" oninput="Mansionario.filtroFonti=this.value;Mansionario.renderFontiCarica()" style="min-width:320px;margin-bottom:8px">
      <table class="tab"><tr><th>ID</th><th>Titolo</th><th>Categoria</th><th>Testo</th><th>Citata in</th></tr>
      ${righe.map(f => `<tr><td><b>${f.id}</b></td><td>${this.esc(f.titolo)}</td><td>${this.esc(f.categoria)}</td>
        <td>${f.testo ? `<a href="/api/normativa/file?f=companybrain/03_Formazione/fonti-normative/testi/${f.id}.txt" target="_blank">apri</a>` : (f.in_archivio ? 'in archivio' : '⏳')}</td>
        <td>${f.citata_in.map(s => `<a style="cursor:pointer;color:#0b3d91" onclick="Mansionario.apri('${s}')">${s}</a>`).join(' · ') || '<span style="color:#999">—</span>'}</td></tr>`).join('')}</table>`;
    const inp = el.querySelector('input'); inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length);
  },

  /* vista Glossario */
  renderGlossario(){ setTimeout(() => this.renderGlossarioCarica(), 20); return this.testata() + this.schede('mansionarioglossario') + '<div id="ma-glos">Carico…</div>'; },
  async renderGlossarioCarica(forza){
    if(forza) this.glos = null; const g = await this.caricaGlos(), el = document.getElementById('ma-glos'); if(!el) return;
    const q = (this.filtroGlos || '').toLowerCase();
    el.innerHTML = `<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:8px;color:#222">
        <input placeholder="Cerca un termine…" value="${this.esc(this.filtroGlos || '')}" oninput="Mansionario.filtroGlos=this.value;Mansionario.renderGlossarioCarica()" style="min-width:240px">
        <span class="nota">${g.termini.length} termini${g.senza_definizione ? ` · <b style="color:#a33">⚠ ${g.senza_definizione} senza definizione</b>` : ' · tutti con definizione'}</span></div>
      ${g.sezioni.map(s => { const t = g.termini.filter(x => x.sezione === s && (!q || (x.termine + ' ' + x.definizione).toLowerCase().includes(q)));
        return t.length ? `<h3>${this.esc(s)}</h3><table class="tab"><tr><th>Termine</th><th>Livello</th><th>Definizione</th></tr>${t.map(x => `<tr><td><b>${this.esc(x.termine)}</b></td><td>${this.esc(x.livello)}</td><td>${x.manca ? `<b style="color:#a33">⚠ manca la definizione</b> ${this.esc(x.definizione)}` : this.md(x.definizione).replace(/<\/?p[^>]*>/g, '')}</td></tr>`).join('')}</table>` : ''; }).join('')}
      <h3>➕ Nuovo termine</h3>
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        <select id="ma-g-sez" style="color:#222">${g.sezioni.map(s => `<option>${this.esc(s)}</option>`).join('')}</select>
        <input id="ma-g-term" placeholder="Termine"><select id="ma-g-liv" style="color:#222"><option>🟢</option><option>🔵</option><option>⚙️</option></select>
        <input id="ma-g-def" placeholder="Definizione (con [ID fonte] se presa da un testo)" style="flex:1;min-width:300px">
        <button class="b" onclick="Mansionario.nuovoTermine()">Aggiungi</button></div>`;
    if(q){ const inp = el.querySelector('input'); inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
  },
  async nuovoTermine(){
    const v = id => document.getElementById(id).value;
    const r = await this.api('/api/mansionario/glossario/aggiungi', {sezione: v('ma-g-sez'), termine: v('ma-g-term'), livello: v('ma-g-liv'), definizione: v('ma-g-def')});
    if(r.errore) return alert(r.errore);
    this.renderGlossarioCarica(true);
  },
});

/* aggancia le novità alle viste della fase 1 */
(function(){
  const render0 = Mansionario.render.bind(Mansionario);
  Mansionario.render = function(){ return render0().replace('<div id="ma-mappa">', this.schede('mansionario') + '<div id="ma-mappa">'); };
  const ant0 = Mansionario.anteprima.bind(Mansionario);
  Mansionario.anteprima = function(){ ant0(); const el = document.getElementById('ma-ant'); if(el && this.glos) el.innerHTML = this.conGlossario(el.innerHTML); };
  const car0 = Mansionario.caricaSezione.bind(Mansionario);
  Mansionario.caricaSezione = async function(){
    await this.caricaGlos(); await car0();
    const ed = document.getElementById('ma-ed'); if(ed && !document.getElementById('ma-app')) ed.insertAdjacentHTML('beforeend', '<div id="ma-app"></div>');
    this.anteprima(); this.pannelloAppunti();
  };
})();

/* ---------- fase 3 (v1.73.0): livelli di approfondimento (Racconto → Operativo → Tecnico → Normativo), bacheca, versioni, confronto, Word */
Object.assign(Mansionario, {
  LIV: [['racconto', '🟢', 'Racconto'], ['operativo', '🔵', 'Operativo'], ['tecnico', '⚙️', 'Tecnico'], ['normativo', '⚖', 'Normativo']],
  chipCopertura(c){
    if(!c) return '';
    const col = {scritto: '#28a745', vuoto: '#e0a800', manca: '#ccc'};
    return this.LIV.map(([k, s, n]) => `<span title="${n}: ${c[k]}" style="display:inline-block;padding:1px 5px;margin-right:2px;border-radius:4px;background:${col[c[k]]};color:${c[k] === 'manca' ? '#555' : '#fff'};font-size:11px">${s}</span>`).join('');
  },
  schede(attiva){
    const t = [['mansionario', '🗺 Mappa'], ['mansionariobacheca', '🗂 Bacheca'], ['mansionarioappunti', '📝 Appunti e idee'], ['mansionariofonti', '⚖ Fonti'], ['mansionarioglossario', '📖 Glossario'], ['mansionarioversioni', '🧊 Versioni']];
    return `<div class="azioni" style="gap:6px;flex-wrap:wrap;margin:6px 0">${t.map(([v, n]) => `<button class="b${v === attiva ? '' : ' fantasma'}" onclick="vaiA('${v}')">${n}</button>`).join('')}</div>
      <p class="nota" style="margin:2px 0 8px">Ogni sezione va scritta su 4 livelli di approfondimento: <b>🟢 Racconto</b> (servizi e problemi, semplice) → <b>🔵 Operativo</b> (cosa fa il tecnico) → <b>⚙️ Tecnico</b> (come funziona) → <b>⚖ Normativo</b> (per professionisti, con articoli e ID fonte). I quadratini mostrano quali livelli sono scritti (verde), vuoti (giallo) o mancanti (grigio).</p>`;
  },

  /* bacheca per stato */
  renderBacheca(){ setTimeout(() => this.bachecaCarica(), 20); return this.testata() + this.schede('mansionariobacheca') + '<div id="ma-bac">Carico…</div>'; },
  async bachecaCarica(){
    this.dati = await this.api('/api/mansionario/elenco'); const el = document.getElementById('ma-bac'); if(!el) return;
    el.innerHTML = `<div style="display:grid;grid-template-columns:repeat(5,minmax(160px,1fr));gap:8px">${this.dati.stati.map(s => `
      <div class="ma-col" data-stato="${s}" style="background:${this.COLORI[s]};border-radius:8px;padding:6px;min-height:300px;color:#222">
        <b>${this.NOMI[s]}</b>
        ${this.dati.voci.filter(v => v.stato === s).map(v => `<div class="ma-card" draggable="true" data-id="${v.id}" style="background:#fff;border:1px solid #ccc;border-radius:6px;padding:6px;margin:6px 0;cursor:grab;color:#222">
          <b>${v.id}</b> <a style="color:#0b3d91;cursor:pointer" onclick="Mansionario.apri('${v.id}')">${this.esc(v.titolo)}</a><br>${this.chipCopertura(v.copertura)}
          <div class="nota" style="color:#555">⚠ ${v.da_verificare} · ❓ ${v.da_decidere} · ${v.parole} parole</div></div>`).join('')}
      </div>`).join('')}</div>`;
    let presa = null;
    el.querySelectorAll('.ma-card').forEach(c => c.addEventListener('dragstart', () => presa = c.dataset.id));
    el.querySelectorAll('.ma-col').forEach(col => {
      col.addEventListener('dragover', e => e.preventDefault());
      col.addEventListener('drop', async e => { e.preventDefault(); if(!presa) return;
        const r = await this.api('/api/mansionario/salva', {id: presa, meta: {stato: col.dataset.stato}}); if(r.errore) alert(r.errore); presa = null; this.bachecaCarica(); });
    });
  },

  /* versioni */
  renderVersioni(){ setTimeout(() => this.versioniCarica(), 20); return this.testata() + this.schede('mansionarioversioni') + '<div id="ma-ver">Carico…</div><div id="ma-diff"></div>'; },
  async versioniCarica(){
    this.dati = await this.api('/api/mansionario/elenco'); const d = this.dati, el = document.getElementById('ma-ver'); if(!el) return;
    const md = d.versioni.filter(f => f.endsWith('.md')), sosp = d.voci.filter(v => v.stato === 'sospesa').length;
    const opz = md.map(f => `<option>${this.esc(f)}</option>`).join('');
    el.innerHTML = `<h2>🧊 Congela una nuova versione</h2>
      <p class="nota">Unisce in un solo file tutte le sezioni non sospese (${d.voci.length - sosp} sezioni; ${sosp} sospese restano fuori), più glossario e riferimenti. Le versioni congelate non si modificano.</p>
      <div style="display:flex;gap:6px;flex-wrap:wrap"><input id="ma-v-num" placeholder="Versione (es. 0.4)" style="width:140px"><input id="ma-v-nota" placeholder="Nota (facoltativa)" style="min-width:300px">
      <button class="b" onclick="Mansionario.congela()">🧊 Congela</button></div>
      <h2>Versioni</h2>
      <table class="tab"><tr><th>File</th><th>Azioni</th></tr>${d.versioni.map(f => `<tr><td>${this.esc(f)}</td><td>
        <a class="b piccolo fantasma" href="/api/mansionario/scarica?f=${encodeURIComponent(f)}" target="_blank">${f.endsWith('.docx') ? '⬇ Word' : '👁 apri'}</a>
        ${f.endsWith('.md') ? `<button class="b piccolo fantasma" onclick="Mansionario.word('${this.esc(f)}')">📄 genera Word BOZZA</button>` : ''}</td></tr>`).join('')}</table>
      <h2>🔀 Confronta due versioni</h2>
      <div style="display:flex;gap:6px;flex-wrap:wrap"><select id="ma-c-a" style="color:#222">${opz}</select> → <select id="ma-c-b" style="color:#222">${opz}</select>
      <button class="b" onclick="Mansionario.confronta()">Confronta</button></div>`;
    const b = document.getElementById('ma-c-b'); if(b && b.options.length) b.selectedIndex = b.options.length - 1;
  },
  async congela(){
    const versione = document.getElementById('ma-v-num').value.trim(); if(!versione) return alert('Scrivi il numero di versione');
    const r = await this.api('/api/mansionario/congela', {versione, nota: document.getElementById('ma-v-nota').value});
    if(r.errore) return alert(r.errore);
    alert(`Congelata: ${r.file} (${r.sezioni} sezioni, ${r.escluse_sospese} sospese escluse)`); this.versioniCarica();
  },
  async word(f){
    const r = await this.api('/api/mansionario/word', {file: f}); if(r.errore) return alert(r.errore);
    if(r.avviso) alert(r.avviso); this.versioniCarica();
  },
  async confronta(){
    const a = document.getElementById('ma-c-a').value, b = document.getElementById('ma-c-b').value;
    const r = await this.api(`/api/mansionario/confronta?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`), el = document.getElementById('ma-diff');
    if(r.errore){ el.textContent = r.errore; return; }
    el.innerHTML = `<p><b>+${r.aggiunte}</b> righe aggiunte · <b>−${r.tolte}</b> righe tolte</p><pre style="background:#fff;color:#222;border:1px solid #ddd;padding:8px;max-height:70vh;overflow:auto;white-space:pre-wrap">${r.diff.map(x =>
      `<span style="background:${x.startsWith('+') ? '#d4edda' : x.startsWith('-') ? '#f8d7da' : x.startsWith('@@') ? '#dbe9ff' : 'transparent'}">${this.esc(x)}</span>`).join('\n')}</pre>`;
  },

  /* editor: inserisci il modello dei 4 livelli, filtro anteprima per livello di approfondimento */
  inserisciLivelli(){
    const ta = document.getElementById('ma-testo'); if(!ta) return;
    const tit = prompt('Argomento del paragrafo (es. Uscita dalla salvaguardia)'); if(!tit) return;
    const blocco = '\n' + this.LIV.map(([k, s, n]) => `### ${s} ${n} — ${tit}\n<!-- ${{racconto: 'Servizi e problemi raccontati in modo semplice', operativo: 'Cosa fa il tecnico: passi, dati, cosa dire', tecnico: 'Come funziona: componenti, calcoli, parametri', normativo: 'Per professionisti: articoli, commi, delibere con [ID] e marcatore'}[k]} -->\n`).join('\n') + '\n';
    const i = ta.selectionStart; ta.value = ta.value.slice(0, i) + blocco + ta.value.slice(i); this.sporco = true; this.anteprima();
  },
});

(function(){
  const riga0 = Mansionario.riga.bind(Mansionario);
  Mansionario.riga = function(v){ return riga0(v).replace('<span class="nota" style="color:#444">', `<span>${this.chipCopertura(v.copertura)}</span><span class="nota" style="color:#444">`); };
  const car1 = Mansionario.caricaSezione;
  Mansionario.caricaSezione = async function(){
    await car1.call(this);
    const st = document.getElementById('ma-stato'); if(!st || document.getElementById('ma-liv-btn')) return;
    // sostituisce il filtro per lettore con il filtro per livello di approfondimento
    st.parentElement.querySelectorAll('button.piccolo').forEach(b => b.remove());
    st.parentElement.querySelectorAll('span.nota').forEach(s => { if(s.textContent.includes('Anteprima per livello')) s.remove(); });
    st.parentElement.insertAdjacentHTML('beforeend', `<button id="ma-liv-btn" class="b piccolo fantasma" onclick="Mansionario.inserisciLivelli()">➕ 4 livelli qui</button>
      <span class="nota">Anteprima:</span>${[['', 'tutto']].concat(this.LIV.map(([k, s, n]) => [k, s + ' ' + n])).map(([k, n]) =>
        `<button class="b piccolo${this.filtroLiv === k ? '' : ' fantasma'}" data-liv="${k}" onclick="Mansionario.filtroLiv='${k}';document.querySelectorAll('[data-liv]').forEach(b=>b.classList.toggle('fantasma',b.dataset.liv!==Mansionario.filtroLiv));Mansionario.anteprima()">${n}</button>`).join('')}`);
  };
  Mansionario.anteprima = function(){
    const ta = document.getElementById('ma-testo'), el = document.getElementById('ma-ant'); if(!ta || !el) return;
    let t = ta.value;
    if(this.filtroLiv){
      const simb = (this.LIV.find(x => x[0] === this.filtroLiv) || [])[1];
      const blocchi = t.split(/\n(?=#{1,4} )/);
      t = blocchi.filter(b => { const tit = b.split('\n')[0]; return /^#{1,2} /.test(tit) || !/[🟢🔵🟣⚙⚖]/.test(tit) || tit.includes(simb); }).join('\n');
    }
    el.innerHTML = this.md(t.replace(/<!--([\s\S]*?)-->/g, '*(da scrivere: $1)*'));
    if(this.glos) el.innerHTML = this.conGlossario(el.innerHTML);
  };
})();

/* ---------- fase 4 (v1.74.0): riscrittura assistita (proposta a fianco, mai sovrascritta) e 50 FAQ per sezione con risposte sui 4 livelli */
Object.assign(Mansionario, {
  proposta: null, faqDati: null, faqLiv: 'racconto', faqFiltro: '',
  pannelloProponi(){
    const ed = document.getElementById('ma-ed'); if(!ed || document.getElementById('ma-prop')) return;
    const ta = document.getElementById('ma-testo');
    const titoli = (ta ? ta.value : '').split('\n').filter(r => /^#{2,3} /.test(r) && !/[🟢🔵⚙⚖]/.test(r)).map(r => r.replace(/^#+ /, '').replace(/\{#.*\}/, ''));
    ed.insertAdjacentHTML('afterbegin', `<div id="ma-prop" style="border:1px solid #b6d4fe;background:#f4f8ff;color:#222;border-radius:8px;padding:8px;margin-bottom:8px">
      <b>✨ Proposta di scrittura</b> <span class="nota">Il motore usa testo della sezione, appunti nuovi e fonti di Normativa. La proposta appare qui: decidi tu cosa inserire.</span>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;align-items:center">
        <select id="ma-p-liv" style="color:#222"><option value="tutti">tutti e 4 i livelli</option>${this.LIV.map(([k, s, n]) => `<option value="${k}">${s} ${n}</option>`).join('')}</select>
        <input id="ma-p-arg" list="ma-p-arg-l" placeholder="Argomento (es. Uscita dalla salvaguardia)" style="min-width:260px"><datalist id="ma-p-arg-l">${titoli.map(t => `<option>${this.esc(t)}</option>`).join('')}</datalist>
        <input id="ma-p-istr" placeholder="Istruzioni (facoltative): tono, cosa includere…" style="flex:1;min-width:220px">
        <select id="ma-p-mot" style="color:#222"><option value="nemotron">Nemotron</option><option value="gemini">Gemini</option></select>
        <button class="b" id="ma-p-btn" onclick="Mansionario.proponi()">✨ Proponi</button>
        <button class="b fantasma" onclick="vaiA('mansionariofaq')">❓ FAQ della sezione</button>
      </div><div id="ma-p-out"></div></div>`);
  },
  async proponi(){
    const btn = document.getElementById('ma-p-btn'), out = document.getElementById('ma-p-out');
    btn.disabled = true; out.innerHTML = '<p class="nota">⏳ Scrivo la proposta (può richiedere fino a 2-3 minuti)…</p>';
    const r = await this.api('/api/mansionario/proponi', {id: this.corrente, livello: document.getElementById('ma-p-liv').value,
      argomento: document.getElementById('ma-p-arg').value, istruzioni: document.getElementById('ma-p-istr').value, motore: document.getElementById('ma-p-mot').value});
    btn.disabled = false;
    if(r.errore || !r.proposta){ out.innerHTML = `<p style="color:#a00">${this.esc(r.errore || 'Nessuna proposta')}</p>`; return; }
    this.proposta = r.proposta;
    const c = r.controllo || {}, nonT = (c.citazioni || []).filter(x => !x.trovata);
    const ok = !c.citazioni_non_trovate && !(c.id_non_nei_brani || []).length && !(c.numeri_non_nei_materiali || []).length;
    out.innerHTML = `<div style="margin-top:8px;padding:6px;border-radius:6px;background:${ok ? '#d4edda' : '#fff3cd'};color:#222">
        ${ok ? '✔ Controllo superato: citazioni, ID e numeri trovati nelle fonti.' : '⚠ Da controllare prima di inserire:'}
        ${c.citazioni_non_trovate ? `<br>• ${c.citazioni_non_trovate} citazioni non trovate: ${nonT.map(x => '«' + this.esc(x.citazione.slice(0, 80)) + '»').join('; ')}` : ''}
        ${(c.id_non_nei_brani || []).length ? `<br>• ID non presenti nei brani usati: ${c.id_non_nei_brani.join(', ')}` : ''}
        ${(c.numeri_non_nei_materiali || []).length ? `<br>• numeri non trovati nelle fonti: ${c.numeri_non_nei_materiali.join(', ')}` : ''}
        <br><span class="nota">${r.secondi}s · ${this.esc(r.nota || '')} · fonti: ${r.fonti_usate.map(f => f.id).join(', ')} · appunti usati: ${r.appunti_usati}</span></div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px">
        <textarea id="ma-p-testo" style="min-height:280px;font-family:Menlo,monospace;font-size:12px;color:#222">${this.esc(r.proposta)}</textarea>
        <div style="max-height:400px;overflow:auto;border:1px solid #ddd;background:#fff;padding:8px;color:#222">${this.md(r.proposta)}</div></div>
      <div style="display:flex;gap:6px;margin-top:6px">
        <button class="b" onclick="Mansionario.inserisciProposta()">⤵ Inserisci al cursore</button>
        <button class="b fantasma" onclick="navigator.clipboard.writeText(document.getElementById('ma-p-testo').value)">📋 Copia</button>
        <button class="b fantasma" onclick="document.getElementById('ma-p-out').innerHTML=''">✕ Scarta</button></div>`;
  },
  inserisciProposta(){
    const ta = document.getElementById('ma-testo'), p = document.getElementById('ma-p-testo'); if(!ta || !p) return;
    const i = ta.selectionStart ?? ta.value.length;
    ta.value = ta.value.slice(0, i) + '\n' + p.value.trim() + '\n' + ta.value.slice(ta.selectionEnd ?? i);
    this.sporco = true; this.anteprima(); document.getElementById('ma-p-out').innerHTML = '<p class="nota">Inserita nel testo: rileggi e premi 💾 Salva.</p>';
  },

  /* ---------- FAQ della sezione */
  renderFaq(){
    if(!this.corrente) return this.render();
    setTimeout(() => this.faqCarica(), 20);
    return `<div style="display:flex;gap:8px;align-items:center"><button class="b fantasma" onclick="vaiA('mansionariosez')">← Sezione</button><button class="b fantasma" onclick="vaiA('mansionario')">🗺 Mappa</button>
      <h1 style="margin:0">❓ FAQ · ${this.esc(this.corrente)}</h1></div><div id="ma-faq">Carico…</div>`;
  },
  async faqCarica(){ this.faqDati = await this.api('/api/mansionario/faq?id=' + encodeURIComponent(this.corrente)); this.faqDisegna(); },
  faqDisegna(){
    const d = this.faqDati, el = document.getElementById('ma-faq'); if(!el) return;
    const q = this.faqFiltro.toLowerCase(), n = d.voci.length;
    const voci = d.voci.map((v, i) => [v, i]).filter(([v]) => !q || (v.domanda + ' ' + Object.values(v.risposte || {}).join(' ')).toLowerCase().includes(q));
    el.innerHTML = `
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:8px 0;color:#222">
        <div style="flex:0 0 220px;background:#eee;border-radius:8px;height:14px;overflow:hidden"><div style="width:${Math.min(100, n / d.obiettivo * 100)}%;height:100%;background:#0073E6"></div></div>
        <b>${n} / ${d.obiettivo} domande</b>
        <span class="nota">Risposte per livello:</span>${this.LIV.map(([k, s, nm]) => `<button class="b piccolo${this.faqLiv === k ? '' : ' fantasma'}" onclick="Mansionario.faqLiv='${k}';Mansionario.faqDisegna()">${s} ${nm}</button>`).join('')}
        <button class="b piccolo${this.faqLiv === 'tutti' ? '' : ' fantasma'}" onclick="Mansionario.faqLiv='tutti';Mansionario.faqDisegna()">tutti</button>
        <input placeholder="Cerca nelle FAQ…" value="${this.esc(this.faqFiltro)}" oninput="Mansionario.faqFiltro=this.value;Mansionario.faqDisegna()" style="min-width:200px">
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">
        <button class="b" id="ma-f-gen" onclick="Mansionario.faqGenera()">✨ Genera 10 domande con risposte</button>
        <select id="ma-f-mot" style="color:#222"><option value="nemotron">Nemotron</option><option value="gemini">Gemini</option></select>
        <button class="b fantasma" onclick="Mansionario.faqNuova()">➕ Domanda a mano</button>
        <button class="b fantasma" onclick="Mansionario.faqSalva()">💾 Salva modifiche</button>
        <span id="ma-f-msg" class="nota"></span></div>
      ${voci.map(([v, i]) => `<details style="border:1px solid #ddd;border-radius:6px;margin:5px 0;background:#fff;color:#222" ${q ? 'open' : ''}>
        <summary style="padding:6px 8px;cursor:pointer"><b>${this.esc(v.id || 'F' + (i + 1))}</b> · ${this.esc(v.domanda)}
          <span class="nota" style="color:#555"> · Comuni ${this.esc(v.comune || '')} · ${this.esc(v.stato || '')} · ${this.esc(v.origine || '')}</span></summary>
        <div style="padding:6px 10px">
          <input data-i="${i}" data-k="domanda" value="${this.esc(v.domanda)}" style="width:100%;margin-bottom:4px" onchange="Mansionario.faqCampo(this)">
          <div style="display:flex;gap:6px;margin-bottom:4px"><input data-i="${i}" data-k="comune" value="${this.esc(v.comune || '')}" placeholder="Comuni" onchange="Mansionario.faqCampo(this)">
          <select data-i="${i}" data-k="stato" onchange="Mansionario.faqCampo(this)" style="color:#222">${['da-rivedere', 'bozza', 'approvata', 'sospesa'].map(s => `<option${s === v.stato ? ' selected' : ''}>${s}</option>`).join('')}</select>
          <button class="b piccolo fantasma" onclick="Mansionario.faqTogli(${i})">🗑 togli</button></div>
          ${this.LIV.filter(([k]) => this.faqLiv === 'tutti' || this.faqLiv === k).map(([k, s, nm]) => `<div style="margin:4px 0"><b>${s} ${nm}</b>
            <textarea data-i="${i}" data-k="r:${k}" style="width:100%;min-height:60px;color:#222" onchange="Mansionario.faqCampo(this)">${this.esc((v.risposte || {})[k] || '')}</textarea>
            <div style="background:#fafafa;padding:4px 8px;border-radius:4px">${this.md((v.risposte || {})[k] || '')}</div></div>`).join('')}
        </div></details>`).join('') || '<p class="nota">Nessuna FAQ: genera le prime 10 o scrivine una a mano.</p>'}`;
  },
  faqCampo(el){
    const v = this.faqDati.voci[+el.dataset.i], k = el.dataset.k;
    if(k.startsWith('r:')){ v.risposte = v.risposte || {}; v.risposte[k.slice(2)] = el.value; } else v[k] = el.value;
    if(v.origine && !/rivista/.test(v.origine)) v.origine += ' · rivista';
    document.getElementById('ma-f-msg').textContent = '✏ modifiche da salvare';
  },
  faqNuova(){ const d = prompt('Domanda del tecnico del Comune:'); if(!d) return; this.faqDati.voci.push({domanda: d, comune: 'P, M, G', stato: 'bozza', origine: 'scritta', risposte: {}}); this.faqDisegna(); },
  faqTogli(i){ if(!confirm('Togliere questa domanda?')) return; this.faqDati.voci.splice(i, 1); this.faqDisegna(); document.getElementById('ma-f-msg').textContent = '✏ modifiche da salvare'; },
  async faqSalva(){
    const r = await this.api('/api/mansionario/faq/salva', {id: this.corrente, voci: this.faqDati.voci});
    if(r.errore) return alert(r.errore); this.faqDati = r; this.faqDisegna(); document.getElementById('ma-f-msg').textContent = '✅ salvate (copia di sicurezza fatta)';
  },
  async faqGenera(){
    const b = document.getElementById('ma-f-gen'), m = document.getElementById('ma-f-msg');
    if(m.textContent.includes('da salvare') && !confirm('Ci sono modifiche non salvate che andranno perse. Continuare?')) return;
    b.disabled = true; m.textContent = '⏳ genero 10 domande con 4 risposte ciascuna (2-3 minuti)…';
    const r = await this.api('/api/mansionario/faq/genera', {id: this.corrente, n: 10, motore: document.getElementById('ma-f-mot').value});
    b.disabled = false;
    if(r.errore){ m.textContent = '⚠ ' + r.errore; return; }
    this.faqDati = r; this.faqDisegna();
    const c = r.controllo || {};
    document.getElementById('ma-f-msg').textContent = `✅ aggiunte ${r.aggiunte} domande (stato «da-rivedere») in ${r.secondi}s ${r.nota || ''}` +
      (c.citazioni_non_trovate || (c.id_non_nei_brani || []).length ? ` · ⚠ ${c.citazioni_non_trovate} citazioni non trovate, ID fuori fonte: ${(c.id_non_nei_brani || []).join(', ') || 'nessuno'}` : ' · citazioni controllate');
  },
});
(function(){
  const car = Mansionario.caricaSezione;
  Mansionario.caricaSezione = async function(){ await car.call(this); this.pannelloProponi(); };
  const riga = Mansionario.riga.bind(Mansionario);
  Mansionario.riga = function(v){ return riga(v).replace('<select', `<a class="b piccolo fantasma" style="cursor:pointer" onclick="Mansionario.corrente='${v.id}';vaiA('mansionariofaq')" title="FAQ della sezione">❓ ${v.faq || 0}/50</a><select`); };
})();
