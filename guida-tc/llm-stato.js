/* Indicatore 🧠 in alto a destra: quali motori LLM sono configurati, con che modello,
   quale è il predefinito e quale sta usando VgdV; passandoci sopra si vedono tutti i
   dettagli e le operazioni che usano un LLM, cliccando si va in Impostazioni.
   Legge /api/capacita (le chiavi restano sul server, qui arrivano solo nomi e modelli). */

const StatoLLM = {
  dati:null,

  monta(){
    const aiuto = document.getElementById('aiuto-bt');
    if(!aiuto || document.getElementById('llm-stato')) return;
    const b = document.createElement('button');
    b.className = 'bt llm-stato'; b.id = 'llm-stato';
    b.innerHTML = '<span class="pallino"></span>🧠 <span id="llm-nome">LLM…</span>';
    b.onclick = () => this.apriScheda();      // v3.89.12: scheda dei motori che leggono le foto (da lì si arriva anche alle Impostazioni)
    const pop = document.createElement('div');
    pop.className = 'llm-pop'; pop.id = 'llm-pop';
    const box = document.createElement('div'); box.className = 'llm-box';
    box.append(b, pop);
    aiuto.parentNode.insertBefore(box, aiuto);
    this.aggiorna();
    setInterval(() => this.aggiorna(), 120000);
    window.addEventListener('focus', () => this.aggiorna());
  },

  async aggiorna(){
    try { this.dati = await API.get('/capacita'); } catch(e){ this.dati = null; }
    this.disegna();
  },

  /* v3.89.12 — 🧠 scheda dei motori: solo quelli che elaborano le FOTO (Gemini 3.5 e Nemotron con visione) */
  async apriScheda(){
    let r; try { r = await API.get('/motori-immagini'); } catch(e){ r = {errore:'Server non raggiungibile'}; }
    document.getElementById('llm-scheda')?.remove();
    const v = document.createElement('div'); v.id = 'llm-scheda';
    v.style.cssText = 'position:fixed;inset:0;background:rgba(15,23,42,.55);z-index:9999;display:flex;align-items:center;justify-content:center';
    v.onclick = e => { if(e.target === v) v.remove(); };
    const E = U.esc, sc = r.scelto || '';
    const riga = (val, nome, nota, ok) => `<label style="display:flex;gap:10px;align-items:flex-start;padding:10px;border:1px solid ${sc === val ? '#1e2f6b' : '#cbd5e1'};background:${sc === val ? '#eef2ff' : '#fff'};border-radius:8px;margin:6px 0;cursor:pointer">
      <input type="radio" name="motore-img" ${sc === val ? 'checked' : ''} onchange="StatoLLM.scegliMotore('${E(val)}')">
      <span><b>${E(nome)}</b>${ok === false ? ' <small style="color:#b91c1c">· chiave non configurata</small>' : ''}<br><small>${E(nota)}</small></span></label>`;
    v.innerHTML = `<div style="background:#fff;border-radius:12px;max-width:620px;width:92%;max-height:86vh;overflow:auto;padding:18px 20px;box-shadow:0 10px 40px rgba(0,0,0,.3)">
      <div style="display:flex;justify-content:space-between;align-items:center"><h2 style="margin:0">🧠 Motore che legge le foto</h2><button class="b piccolo" onclick="document.getElementById('llm-scheda').remove()">✕</button></div>
      <p class="sotto">Qui compaiono solo i motori che <b>elaborano le fotografie</b>: Gemini 3.5 e i Nemotron con visione. Vale per VinSore: foto dei sopralluoghi e lettura dei moduli M-COM.</p>
      ${r.errore ? `<div class="vuoto-msg">${E(r.errore)}</div>` : riga('', 'Automatico', 'I due Nemotron di visione in parallelo, così scegli tu la risposta migliore; Gemini come riserva', true) +
        r.modelli.map(m => riga(m.id, m.nome + ' · ' + (m.provider === 'gemini' ? 'Google' : 'NVIDIA'), m.nota, m.chiave)).join('')}
      <p style="margin-top:12px"><button class="b piccolo" onclick="document.getElementById('llm-scheda').remove();vaiA('impostazioni')">⚙️ Chiavi e altri motori (Impostazioni)</button></p></div>`;
    document.body.appendChild(v);
  },
  async scegliMotore(id){
    const r = await API.post('/motori-immagini/scegli', {id:id || null}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    avviso(id ? 'Motore per le foto: ' + (r.modelli.find(m => m.id === id) || {}).nome : 'Motore per le foto: automatico', 'ok');
    this.apriScheda();
    try { if(typeof Guidato !== 'undefined' && Guidato.s) Guidato.ridisegna(); } catch(e){}
  },

  // il motore che VgdV ha selezionato nella sua tendina, se diverso dal predefinito
  inUsoVgdv(){
    try { return typeof Assistente !== 'undefined' && Assistente.motoreScelto ? Assistente.motoreScelto() : null; } catch(e){ return null; }
  },

  disegna(){
    const b = document.getElementById('llm-stato'), nome = document.getElementById('llm-nome'), pop = document.getElementById('llm-pop');
    if(!b) return;
    const motori = (this.dati && this.dati.motori) || [];
    const pred = motori.find(m => m.predefinito) || motori[0];
    b.classList.toggle('spento', !motori.length);
    if(!this.dati){ nome.textContent = 'LLM non raggiungibili'; pop.innerHTML = '<p>Server non raggiungibile.</p>'; return; }
    if(!pred){ nome.textContent = 'Nessun LLM'; pop.innerHTML = '<p>Nessun motore configurato: clicca per inserire una chiave in Impostazioni.</p>'; return; }
    const modello = m => ((m.modelli || []).find(x => x.id === m.modello) || {}).nome || m.modello;
    nome.textContent = pred.nome.replace(/^Google /, '') + ' · ' + modello(pred) + (motori.length > 1 ? ' +' + (motori.length - 1) : '');
    const vg = this.inUsoVgdv();
    pop.innerHTML = `<div class="llm-tit">Motori LLM configurati</div>
      ${motori.map(m => `<div class="llm-riga ${m.predefinito ? 'pred' : ''}">
        <b>${m.predefinito ? '★ ' : ''}${U.esc(m.nome)}</b><span>${U.esc(modello(m))}</span>
        <small>${m.predefinito ? 'predefinito · ' : ''}${vg && vg.id === m.id ? 'in uso su VgdV · ' : ''}${m.ricercaWeb ? 'ricerca web: ' + U.esc(m.comeRicerca || 'sì') : 'senza ricerca web'} · ${(m.modelli || []).length} modelli ammessi</small></div>`).join('')}
      <div class="llm-tit">Dove si usano</div>
      <ul>${(this.dati.operazioni || []).map(o => `<li><b>${U.esc(o.dove)}</b>: ${U.esc(o.cosa.split(' — ')[0])}${/solo Gemini/.test(o.cosa) ? ' <em>(solo Gemini)</em>' : ''}</li>`).join('')}</ul>
      <div class="llm-piede">Clic per cambiare motori, modelli e chiavi in Impostazioni</div>`;
  }
};

document.addEventListener('DOMContentLoaded', () => StatoLLM.monta());
if(document.readyState !== 'loading') setTimeout(() => StatoLLM.monta(), 0);

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .llm-box{position:relative;display:inline-flex}
  .bt.llm-stato{font-size:12.5px;font-weight:700;display:flex;align-items:center;gap:6px;white-space:nowrap;max-width:280px;overflow:hidden;text-overflow:ellipsis}
  .bt.llm-stato .pallino{width:8px;height:8px;border-radius:50%;background:var(--ok);display:inline-block;flex-shrink:0}
  .bt.llm-stato.spento .pallino{background:var(--err)}
  #llm-nome{overflow:hidden;text-overflow:ellipsis}
  .llm-pop{display:none;position:absolute;top:calc(100% + 6px);right:0;z-index:160;width:360px;max-width:calc(100vw - 24px);
    background:#fff;border:1px solid var(--bordo);border-radius:12px;box-shadow:0 12px 40px rgba(7,28,69,.25);padding:12px 14px;font-size:13px;text-align:left}
  .llm-box:hover .llm-pop,.llm-box:focus-within .llm-pop{display:block}
  .llm-tit{font-size:11px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:var(--tenue);margin:6px 0 4px}
  .llm-riga{display:grid;grid-template-columns:auto 1fr;gap:0 8px;padding:6px 0;border-bottom:1px solid var(--bordo)}
  .llm-riga span{text-align:right;color:var(--blu);font-weight:600}.llm-riga small{grid-column:1/-1;color:var(--tenue)}
  .llm-riga.pred b{color:var(--blu)}
  .llm-pop ul{margin:0;padding-left:16px}.llm-pop li{margin:3px 0}
  .llm-piede{margin-top:8px;font-size:12px;color:var(--blu);font-weight:600}
  @media(max-width:900px){#llm-nome{display:none}.llm-pop{display:none!important}}`;
  document.head.appendChild(st);
})();
