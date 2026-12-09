/* VinS Realized · ⚖ Normativa (v1.70.0): indice di tutte le fonti (leggi, delibere, sentenze, pareri, prassi, interpretazioni, schede),
   ricerca a brani con riferimento preciso e motore di interpretazione con citazioni controllate e dossier per lo studio legale. */
const Normativa = {
  cat: null, filtroCat: '', filtroTesto: '', motore: 'nemotron', ultimo: null,
  esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); },
  md(t){
    let h = this.esc(t);
    h = h.replace(/^### (.+)$/gm, '<h4>$1</h4>').replace(/^## (.+)$/gm, '<h3 style="margin:14px 0 6px">$1</h3>').replace(/^# (.+)$/gm, '<h2>$1</h2>')
         .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/«([^»]+)»/g, '<span style="background:#fff6d6;color:#222">«$1»</span>')
         .replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank">$2</a>')
         .replace(/\[(\d{1,2})\]/g, '<a href="#nv-b$1" style="font-weight:600">[$1]</a>')
         .replace(/^\s*[-*] (.+)$/gm, '<li>$1</li>').replace(/^\s*\d+\. (.+)$/gm, '<li>$1</li>');
    return h.replace(/\n{2,}/g, '<br>').replace(/\n/g, '<br>');
  },
  testata(attiva){
    const t = [['normativa', '📚 Fonti'], ['normativacerca', '🔎 Cerca nei testi'], ['normativachiedi', '💬 Interpreta e cita']];
    return `<h1>⚖ Normativa</h1>
      <p class="nota">Tutte le fonti del progetto in un posto solo: leggi, delibere ARERA, sentenze, pareri e interpelli, prassi Consip/ANAC/MIT, interpretazioni e schede del second brain.
      La ricerca e le interpretazioni usano <b>solo</b> i testi caricati; ogni citazione è controllata sul testo. Documento di lavoro, non parere legale.</p>
      <div class="azioni" style="gap:6px;flex-wrap:wrap">${t.map(([v, n]) => `<button class="b${v === attiva ? '' : ' fantasma'}" onclick="vaiA('${v}')">${n}</button>`).join('')}
      <a class="b fantasma" href="/api/normativa/file?f=companybrain/03_Formazione/2026-12-04_FORMAZIONE-procedure-affidamento-utenze-casi-importi.md" target="_blank">🎓 Documento di formazione</a>
      <a class="b fantasma" href="/api/normativa/file?f=companybrain/03_Formazione/fonti-normative/elenco-fonti-normative.csv" target="_blank">CSV fonti</a>
      <a class="b fantasma" href="/api/normativa/file?f=companybrain/03_Formazione/fonti-normative/elenco-interpretazioni.csv" target="_blank">CSV interpretazioni</a></div>`;
  },
  apri(f){ return f ? `/api/normativa/file?f=${encodeURIComponent(f)}` : ''; },

  /* ---------- Fonti */
  render(){ setTimeout(() => this.carica(), 20); return this.testata('normativa') + '<div id="nv-cat">Carico l’indice…</div>'; },
  async carica(){
    if(!this.cat){ try { this.cat = await (await fetch('/api/normativa/catalogo')).json(); } catch(e){ document.getElementById('nv-cat').textContent = 'Errore: ' + e; return; } }
    this.disegna();
  },
  disegna(){
    const c = this.cat, el = document.getElementById('nv-cat'); if(!el) return;
    const q = this.filtroTesto.toLowerCase();
    const righe = c.fonti.filter(x => (!this.filtroCat || x.categoria === this.filtroCat) &&
      (!q || [x.titolo, x.ente, x.argomento, x.numero, x.id].join(' ').toLowerCase().includes(q)));
    const chip = (k, n) => `<button class="b piccolo${this.filtroCat === k ? '' : ' fantasma'}" onclick="Normativa.filtroCat='${k}';Normativa.disegna()">${k || 'tutte'} (${n})</button>`;
    el.innerHTML = `<div style="margin:8px 0;display:flex;gap:6px;flex-wrap:wrap;align-items:center">${chip('', c.totale)}${c.categorie.filter(k => c.conteggi[k]).map(k => chip(k, c.conteggi[k])).join('')}
        <input id="nv-filtro" placeholder="Filtra per titolo, ente, numero…" value="${this.esc(this.filtroTesto)}" style="min-width:260px"
          oninput="Normativa.filtroTesto=this.value;clearTimeout(Normativa._t);Normativa._t=setTimeout(()=>{Normativa.disegna();document.getElementById('nv-filtro').focus()},250)"></div>
      <p class="nota">${righe.length} fonti mostrate. Basi collegate: ${Object.values(c.basi).map(b => '<code>' + this.esc(b) + '</code>').join(' · ')}</p>
      <div style="overflow:auto;max-height:calc(100vh - 330px)"><table class="tab" style="width:100%;font-size:13px">
      <thead><tr><th>ID</th><th>Categoria</th><th>Titolo</th><th>Ente</th><th>Anno / n.</th><th>Argomento</th><th>Apri</th><th>Note</th></tr></thead><tbody>
      ${righe.slice(0, 600).map(x => `<tr><td>${this.esc(x.id)}</td><td>${this.esc(x.categoria)}</td><td>${this.esc(x.titolo)}</td><td>${this.esc(x.ente)}</td>
        <td>${this.esc([x.anno, x.numero].filter(Boolean).join(' · '))}</td><td>${this.esc(x.argomento)}</td>
        <td style="white-space:nowrap">${x.url ? `<a href="${this.esc(x.url)}" target="_blank">web ↗</a>` : ''} ${x.file ? `<a href="${this.apri(x.file)}" target="_blank">file</a>` : ''}</td>
        <td style="font-size:12px">${this.esc(x.da_verificare || '')}${x.collegata ? ' · commenta ' + this.esc(x.collegata) : ''}</td></tr>`).join('')}
      </tbody></table></div>`;
  },

  /* ---------- Cerca */
  renderCerca(){
    return this.testata('normativacerca') + `<div class="azioni" style="gap:8px;flex-wrap:wrap">
      <input id="nv-q" style="flex:1;min-width:320px" placeholder="Es.: procedura negoziata cinque operatori · convenzioni Consip 2 per cento · stand still sotto soglia"
        onkeydown="if(event.key==='Enter')Normativa.cerca()">
      <select id="nv-qc"><option value="">tutte le categorie</option>${['legge','delibera','sentenza','parere/interpello','prassi/guida','interpretazione','scheda','formazione'].map(k => `<option>${k}</option>`).join('')}</select>
      <button class="b" onclick="Normativa.cerca()">Cerca</button></div><div id="nv-ris"></div>`;
  },
  async cerca(){
    const q = document.getElementById('nv-q').value.trim(), c = document.getElementById('nv-qc').value, el = document.getElementById('nv-ris');
    if(!q) return; el.innerHTML = 'Cerco…';
    const r = await (await fetch(`/api/normativa/cerca?q=${encodeURIComponent(q)}&cat=${encodeURIComponent(c)}&n=25`)).json();
    const evid = t => { let h = this.esc(t); (r.parole || []).forEach(w => { if(w.length > 2) h = h.replace(new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi'), '<mark>$1</mark>'); }); return h; };
    el.innerHTML = r.risultati.length ? r.risultati.map((x, i) => `<div class="card" style="margin:8px 0;padding:10px;background:#fff;color:#222;border-radius:8px">
        <div style="font-weight:600">${i + 1}. ${this.esc(x.riferimento)} <span style="font-weight:400;font-size:12px;color:#555">· ${this.esc(x.categoria)}</span></div>
        ${x.avviso ? `<div style="font-size:12px;color:#8a5a00">⚠ ${this.esc(x.avviso)}</div>` : ''}
        <div style="font-size:13px;margin:6px 0">…${evid(x.estratto)}…</div>
        <div style="font-size:12px">${x.url ? `<a href="${this.esc(x.url)}" target="_blank">fonte web ↗</a> · ` : ''}<a href="${this.apri(x.file)}" target="_blank">testo locale</a>
          · <button class="b piccolo fantasma" onclick="navigator.clipboard.writeText(${this.esc(JSON.stringify(x.riferimento + ' — «' + x.estratto.trim() + '»' + (x.url ? ' — ' + x.url : '')))})">copia riferimento</button></div></div>`).join('')
      : '<p>Nessun brano trovato.</p>';
  },

  /* ---------- Interpreta */
  renderChiedi(){
    const es = ['Un Comune può comprare energia elettrica fuori dalla convenzione Consip? A quali condizioni?', 'Come funziona la procedura negoziata tra 140.000 euro e la soglia europea?',
      'Il termine dilatorio per la stipula si applica sotto soglia?', 'Chi può affidare un servizio sopra 140.000 euro se il Comune non è qualificato?', 'Cosa prevede la disciplina della salvaguardia per chi resta senza fornitore?'];
    return this.testata('normativachiedi') + `<div class="azioni" style="gap:8px;flex-wrap:wrap">
      <textarea id="nv-d" rows="3" style="flex:1;min-width:320px" placeholder="Domanda giuridica… (Ctrl+Invio)" onkeydown="if(event.key==='Enter'&&(event.ctrlKey||event.metaKey))Normativa.chiedi()"></textarea>
      <div style="display:flex;flex-direction:column;gap:6px">
        <label>Motore <select onchange="Normativa.motore=this.value"><option value="nemotron">Nemotron (NVIDIA)</option><option value="gemini">Gemini</option></select></label>
        <select id="nv-dc"><option value="">tutte le fonti</option><option>legge</option><option>delibera</option><option>sentenza</option><option>parere/interpello</option><option>prassi/guida</option></select>
        <button class="b" onclick="Normativa.chiedi()">Interpreta</button></div></div>
      <div style="margin:6px 0">${es.map(e => `<button class="b piccolo fantasma" onclick="document.getElementById('nv-d').value=${this.esc(JSON.stringify(e))}">${this.esc(e)}</button>`).join(' ')}</div>
      <div id="nv-out"></div>`;
  },
  async chiedi(){
    const d = document.getElementById('nv-d').value.trim(), el = document.getElementById('nv-out'); if(!d) return;
    el.innerHTML = '⏳ Cerco i brani e preparo l’interpretazione (fino a 2 minuti)…';
    let r; try { r = await (await fetch('/api/normativa/chiedi', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({domanda: d, motore: this.motore, categoria: document.getElementById('nv-dc').value})})).json(); } catch(e){ el.textContent = 'Errore: ' + e; return; }
    this.ultimo = r;
    if(r.errore && !r.risposta){ el.innerHTML = `<p style="color:#b00">${this.esc(r.errore)}</p>`; return; }
    const c = r.controllo || {}, ko = c.citazioni_non_trovate || 0;
    el.innerHTML = `<div style="margin:8px 0;padding:8px 10px;border-radius:8px;background:${ko || (c.numeri_non_nei_materiali || []).length ? '#fff1e0' : '#e9f7ec'};color:#222;font-size:13px">
        <b>Controllo automatico</b>: citazioni ${(c.citazioni || []).length} · non trovate nei testi <b>${ko}</b>
        · numeri non presenti nelle fonti: <b>${this.esc((c.numeri_non_nei_materiali || []).join(', ') || 'nessuno')}</b>
        ${(c.rimandi_inesistenti || []).length ? ' · rimandi a brani inesistenti: ' + c.rimandi_inesistenti.join(', ') : ''}
        · motore ${this.esc(r.motore)} · ${r.secondi}s
        <button class="b piccolo" style="margin-left:8px" onclick="Normativa.scaricaDossier()">⬇ Dossier per lo studio legale (.md)</button></div>
      ${(c.citazioni || []).filter(x => !x.trovata).map(x => `<div style="font-size:12px;color:#a33">⚠ citazione non trovata nei testi: «${this.esc(x.citazione)}»</div>`).join('')}
      <div style="background:#fff;color:#222;padding:12px;border-radius:8px">${this.md(r.risposta)}</div>
      <h3 style="margin-top:14px">Brani usati</h3>
      ${(r.brani || []).map(b => `<details id="nv-b${b.n}" style="margin:4px 0;background:#fff;color:#222;padding:6px 10px;border-radius:6px"><summary><b>[${b.n}]</b> ${this.esc(b.riferimento)} · ${this.esc(b.categoria)}</summary>
        ${b.avviso ? `<div style="font-size:12px;color:#8a5a00">⚠ ${this.esc(b.avviso)}</div>` : ''}<pre style="white-space:pre-wrap;font-size:12px">${this.esc(b.testo)}</pre>
        ${b.url ? `<a href="${this.esc(b.url)}" target="_blank">fonte web ↗</a> · ` : ''}<a href="${this.apri(b.file)}" target="_blank">testo locale</a></details>`).join('')}`;
  },
  scaricaDossier(){
    if(!this.ultimo || !this.ultimo.dossier) return;
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([this.ultimo.dossier], {type: 'text/markdown'}));
    a.download = 'dossier-normativo_' + new Date().toISOString().slice(0, 10) + '.md'; a.click();
  }
};
