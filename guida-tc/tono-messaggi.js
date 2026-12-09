/* Tono dei messaggi — v1.139.0 (02/10/2026).
   Sopra ogni testo di messaggio (promemoria WhatsApp, bozze WA/SMS/mail, solleciti) compare una
   barretta con 4 registri: 🎩 Formale tecnico · 🤝 Cordiale, con consuetudine · 👋 Tu, per nome ·
   🍻 Amico stretto. Un clic riscrive il testo con l'LLM cambiando solo il registro (fatti, date,
   importi e firma restano) e ricorda la scelta per quel destinatario: la volta dopo il registro
   giusto è già evidenziato. Il testo si può sempre correggere a mano; niente parte da solo. */
const TonoMessaggi = {
  SELETTORE: 'textarea.pw-testo, textarea.bz-testo, textarea#ps-testo',
  ICONE: {formale:'🎩', consuetudine:'🤝', tu:'👋', amico:'🍻'},
  toni: null, scelti: {},

  norm(s){ return (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim(); },

  // il destinatario: il primo nome in grassetto della scheda del messaggio
  nomeDi(ta){
    const card = ta.closest('.pw-riga, .bz-bozza, .bz-carta, .scheda, .modale, section, div[class*="bz"]') || ta.parentNode;
    const b = card && card.querySelector('b, strong, h2');
    return b ? b.textContent.trim().replace(/\s*·.*$/, '') : '';
  },

  async carica(){
    try { const r = await API.get('/toni-messaggi'); this.toni = r.toni; this.scelti = r.scelti || {}; } catch(e){}
  },

  monta(ta){
    if(ta.dataset.tono) return;
    ta.dataset.tono = '1';
    const nome = this.nomeDi(ta), scelto = this.scelti[this.norm(nome)] || '';
    const bar = document.createElement('div');
    bar.className = 'tono-barra';
    bar.innerHTML = '<span class="tono-et">Tono:</span>' + Object.entries(this.toni || {}).map(([k, n]) =>
      `<button type="button" class="tono-b ${k === scelto ? 'si' : ''}" data-k="${k}" title="Riscrivi in registro: ${U.esc(n)}">${this.ICONE[k] || ''} ${U.esc(n)}</button>`).join('');
    bar.querySelectorAll('.tono-b').forEach(b => b.onclick = () => this.riscrivi(ta, b.dataset.k, nome, bar));
    ta.parentNode.insertBefore(bar, ta);
  },

  async riscrivi(ta, tono, nome, bar){
    const prima = ta.value;
    bar.classList.add('lavoro');
    bar.querySelectorAll('.tono-b').forEach(b => b.classList.toggle('si', b.dataset.k === tono));
    try {
      const r = await API.post('/toni-messaggi', {testo: prima, tono, nome});
      if(r.errore) return avviso(r.errore, 'err');
      if(r.testo){
        ta.value = r.testo;
        ta.dispatchEvent(new Event('input', {bubbles:true}));
        ta.dispatchEvent(new Event('change', {bubbles:true}));     // salva come una modifica a mano
      }
      if(nome) this.scelti[this.norm(nome)] = tono;
      avviso('Testo riscritto: ' + (this.toni[tono] || tono) + (nome ? ' · ricordato per ' + nome : ''), 'ok');
    } catch(e){ avviso('Server non raggiungibile', 'err'); }
    finally { bar.classList.remove('lavoro'); }
  },

  async avvia(){
    await this.carica();
    if(!this.toni) return;
    const giro = () => document.querySelectorAll(this.SELETTORE).forEach(ta => this.monta(ta));
    new MutationObserver(giro).observe(document.body, {childList:true, subtree:true});
    giro();
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .tono-barra{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0}
  .tono-et{font-size:12px;color:var(--tenue);font-weight:600}
  .tono-b{border:1px solid var(--bordo);background:#fff;border-radius:999px;padding:3px 10px;font-size:12.5px;cursor:pointer}
  .tono-b:hover{border-color:var(--blu)}
  .tono-b.si{background:var(--blu,#1e3a8a);color:#fff;border-color:var(--blu,#1e3a8a)}
  .tono-barra.lavoro{opacity:.55;pointer-events:none}
  .tono-barra.lavoro::after{content:'riscrivo…';font-size:12px;color:var(--tenue)}`;
  document.head.appendChild(st);
  setTimeout(() => TonoMessaggi.avvia(), 1500);
})();
