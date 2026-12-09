/* v3.0.0 — Contatore d'uso (decisione di Vincenzo 10/10/2026, brainstorming v3 punto 7).
   Conta le pagine aperte e le funzioni dei pulsanti premuti per decidere, dopo una settimana di dati,
   cosa togliere o nascondere. Si salvano solo NOMI (es. «vista:agenda», «fn:Clienti.nonRisponde»),
   mai testi con dati dei clienti. Pagina «📈 Uso delle funzioni» con le più usate e le mai usate. */
const Uso = {
  coda: {},
  conta(k){
    if(!k) return;
    this.coda[k] = (this.coda[k] || 0) + 1;
    clearTimeout(this.t);
    this.t = setTimeout(() => this.invia(), 15000);
  },
  async invia(){
    const c = this.coda; this.coda = {};
    if(!Object.keys(c).length) return;
    try { await API.post('/uso', {conteggi: c}); }
    catch(e){ for(const k in c) this.coda[k] = (this.coda[k] || 0) + c[k]; }
  },
  inviaSubito(){
    const c = this.coda; this.coda = {};
    if(!Object.keys(c).length) return;
    try { navigator.sendBeacon('/api/uso', new Blob([JSON.stringify({conteggi: c})], {type: 'application/json'})); } catch(e){}
  },
  /* nome della funzione del pulsante: dall'onclick, dall'id o da un testo corto senza numeri */
  chiave(el){
    if(el.dataset && el.dataset.uso) return 'tasto:' + el.dataset.uso;
    const oc = el.getAttribute && el.getAttribute('onclick');
    if(oc){
      const v = oc.match(/vaiA\(\s*'([\w-]+)'/);
      if(v) return 'vista:' + v[1];
      const m = oc.replace(/^\s*event\.stopPropagation\(\);\s*/, '').match(/([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)+)\s*\(/);
      if(m) return 'fn:' + m[1];
      const f = oc.match(/^\s*([A-Za-z_$][\w$]*)\s*\(/);
      if(f) return 'fn:' + f[1];
    }
    if(el.id) return 'id:' + el.id;
    const t = (el.textContent || '').replace(/\s+/g, ' ').trim();
    if(t && t.length <= 24 && !/[\d@]/.test(t)) return 'txt:' + (typeof vistaCorrente !== 'undefined' ? vistaCorrente : '') + ':' + t;
    return '';
  },

  /* ---------------------------------------------------------------- pagina */
  async render(){
    let r;
    try { r = await API.get('/uso?giorni=' + (this.giorni || 7)); } catch(e){ r = {errore: 'Server non raggiungibile'}; }
    if(r.errore) return `<div class="scheda"><p>${U.esc(r.errore)}</p></div>`;
    const tot = r.ui.reduce((s, x) => s + x[1], 0);
    const riga = ([k, n]) => `<tr><td>${U.esc(k)}</td><td style="text-align:right"><b>${n}</b></td></tr>`;
    const giorni = Object.entries(r.giorni || {}).map(([g, n]) => `<span class="cl-origine" style="margin-right:10px">${U.esc(g.slice(5))}: <b>${n}</b></span>`).join('');
    const mai = (lista) => lista.length ? lista.map(x => `<code style="display:inline-block;margin:2px 4px 2px 0">${U.esc(x)}</code>`).join('') : '<p class="cl-origine">Nessuna.</p>';
    return `<div class="og-testa"><h1>📈 Uso delle funzioni</h1>
        <span>Ultimi <select onchange="Uso.giorni=+this.value;vaiA('uso')">${[7, 14, 30].map(g => `<option ${g === (this.giorni || 7) ? 'selected' : ''} value="${g}">${g} giorni</option>`).join('')}</select></span></div>
      <p class="cl-origine">Contatore acceso dal ${U.esc(r.inizio || '—')}. Si contano solo i nomi di pagine e funzioni, mai i dati dei clienti.
        Dopo una settimana si decide cosa togliere o nascondere (decisione del 10/10/2026).</p>
      <div class="scheda"><b>${tot}</b> clic e pagine registrati · ${giorni || 'ancora nessun giorno'}</div>
      <div class="og-col3">
        <section class="scheda og-col"><h3>Più usate (${r.ui.length})</h3>
          <table class="tab" style="width:100%">${r.ui.slice(0, 60).map(riga).join('') || '<tr><td class="cl-origine">Ancora niente.</td></tr>'}</table></section>
        <section class="scheda og-col"><h3>Pagine mai aperte (${r.viste_mai.length} su ${r.totale_viste})</h3>${mai(r.viste_mai)}
          <h3 style="margin-top:14px">Pulsanti mai premuti (${r.funzioni_mai.length} su ${r.totale_funzioni})</h3>${mai(r.funzioni_mai)}</section>
        <section class="scheda og-col"><h3>Funzioni del server (${r.api.length})</h3>
          <table class="tab" style="width:100%">${r.api.slice(0, 60).map(riga).join('') || '<tr><td class="cl-origine">Ancora niente.</td></tr>'}</table></section>
      </div>`;
  }
};

document.addEventListener('click', e => {
  const el = e.target.closest && e.target.closest('button, a, [onclick], [data-uso]');
  if(!el || el.hasAttribute('data-vista')) return;   // le pagine si contano in vaiA
  try { Uso.conta(Uso.chiave(el)); } catch(x){}
}, true);
window.addEventListener('pagehide', () => Uso.inviaSubito());
document.addEventListener('visibilitychange', () => { if(document.visibilityState === 'hidden') Uso.inviaSubito(); });
