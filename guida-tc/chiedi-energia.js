/* VinS Realized · «Chiedi» al second brain energia PA (luce, gas, illuminazione pubblica): risposte motivate con fonti + indice delle schede */
const ChiediEnergia = {
  motore: 'gemini', storia: [],
  esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); },
  md(t){   // markdown minimo: titoli, grassetto, elenchi, link, tabelle semplici
    let h = this.esc(t);
    h = h.replace(/^### (.+)$/gm, '<h4>$1</h4>').replace(/^## (.+)$/gm, '<h3>$1</h3>').replace(/^# (.+)$/gm, '<h2>$1</h2>')
         .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank">$1</a>')
         .replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank">$2</a>')
         .replace(/\[\[([^\]]+)\]\]/g, '<i>↪ $1</i>').replace(/^\s*[-*] (.+)$/gm, '<li>$1</li>').replace(/^\s*\d+\. (.+)$/gm, '<li>$1</li>');
    return h.replace(/\n{2,}/g, '<br><br>').replace(/\n/g, '<br>');
  },
  render(){
    setTimeout(() => this.carica(), 30);
    const esempi = ['Un Comune è obbligato ad aderire a Consip per l’energia elettrica?', 'Che IVA paga un Comune sulla bolletta della luce?',
      'Chi firma l’affidamento di un servizio di analisi delle bollette?', 'Cosa cambia se il Comune è commissariato?', 'Come chiedo le bollette a un Comune?',
      'Le bollette arretrate di un Comune si prescrivono in 2 anni?'];
    return `<h1>⚡ Chiedi · energia nella PA</h1>
      <p class="nota">Base di conoscenza su energia elettrica, gas e illuminazione pubblica nei Comuni: schede verificate, procedure e testi delle fonti ufficiali.
      Le risposte usano <b>solo</b> questi materiali e indicano l’affidabilità.</p>
      <div class="azioni" style="flex-wrap:wrap;gap:8px">
        <textarea id="ce-dom" rows="3" style="flex:1;min-width:320px" placeholder="Scrivi la domanda… (Ctrl+Invio per inviare)"
          onkeydown="if(event.key==='Enter'&&(event.ctrlKey||event.metaKey))ChiediEnergia.chiedi()"></textarea>
        <div style="display:flex;flex-direction:column;gap:6px">
          <label>Motore <select onchange="ChiediEnergia.motore=this.value"><option value="gemini">Gemini</option><option value="nemotron">Nemotron (NVIDIA)</option></select></label>
          <button class="b" onclick="ChiediEnergia.chiedi()">Chiedi</button>
        </div>
      </div>
      <div style="margin:6px 0">${esempi.map(e => `<button class="b piccolo fantasma" onclick="document.getElementById('ce-dom').value=this.textContent;ChiediEnergia.chiedi()">${e}</button>`).join(' ')}</div>
      <div id="ce-risp"></div>
      <h2 style="margin-top:22px">Schede del second brain</h2><div id="ce-ind" class="nota">Carico…</div>`;
  },
  async carica(){
    const d = await API.get('/realized/energia/indice'); const el = document.getElementById('ce-ind'); if(!el) return;
    if(!d || d.errore){ el.textContent = 'Indice non disponibile'; return; }
    const nomi = {'10_Normativa':'Norme', '20_Concetti':'Concetti', '30_Domande':'Domande e risposte', '40_Procedure':'Procedure', '50_Modelli':'Modelli (bozze)', '60_Realized_Formazione':'Formazione Realized (interno)'};
    el.innerHTML = `<p>${d.fonti} testi di fonti ufficiali · cartella <code>${this.esc(d.percorso)}</code></p>` + Object.entries(d.cartelle).map(([c, L]) =>
      `<details ${c === '40_Procedure' ? 'open' : ''}><summary><b>${nomi[c] || c}</b> (${L.length})</summary><ul>${L.map(x =>
        `<li><a href="#" onclick="ChiediEnergia.apri('${encodeURIComponent(x.file)}');return false">${this.esc(x.titolo)}</a> <small>${this.esc(x.area)} · ${this.esc(x.stato)}</small></li>`).join('')}</ul></details>`).join('');
  },
  async apri(f){
    const d = await API.get('/realized/energia/scheda?file=' + f);
    modale(`<div style="max-width:820px">${d.errore ? this.esc(d.errore) : this.md(d.testo.replace(/^---[\s\S]*?---\n/, ''))}</div><p><button class="b" onclick="chiudiModale()">Chiudi</button></p>`);
  },
  async chiedi(){
    const dom = (document.getElementById('ce-dom') || {}).value || ''; if(!dom.trim()) return;
    const el = document.getElementById('ce-risp'); el.innerHTML = '<p class="nota">Cerco nelle schede e nelle fonti, poi chiedo a ' + (this.motore === 'gemini' ? 'Gemini' : 'Nemotron') + '…</p>';
    const r = await API.post('/realized/energia/chiedi', {domanda: dom, motore: this.motore}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore && !r.risposta){ el.innerHTML = `<p class="errore">${this.esc(r.errore)}</p>`; return; }
    el.innerHTML = `<div class="scheda" style="padding:14px;border:1px solid var(--bordo);border-radius:10px">
      <p><b>${this.esc(dom)}</b> <small>· ${this.esc(r.motore)} ${this.esc(r.modello || '')}</small></p>${this.md(r.risposta)}
      <details><summary>Materiali usati (${r.schede.length} schede, ${r.fonti.length} brani di fonti)</summary><ul>
      ${r.schede.map(s => `<li><a href="#" onclick="ChiediEnergia.apri('${encodeURIComponent(s.file)}');return false">📄 ${this.esc(s.titolo)}</a></li>`).join('')}
      ${r.fonti.map(f => `<li>⚖ ${f.url ? `<a href="${this.esc(f.url)}" target="_blank">${this.esc(f.titolo)}</a>` : this.esc(f.titolo)}</li>`).join('')}</ul></details></div>`;
  },
};
