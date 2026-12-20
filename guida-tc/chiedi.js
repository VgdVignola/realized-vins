/* 💬 Chiedi — v2.50.0 (20/12/2026, revisione VinS passo 5: un solo posto per le domande).
   Prima c'erano tre ingressi separati: «Chiedi · energia PA», «Normativa › Interpreta e cita» e l'assistente VgdV.
   Ora una pagina sola: si sceglie dove cercare la risposta e sotto compare lo strumento di sempre (stessi motori, stesse fonti). */
const Chiedi = {
  fonte: 'energia',
  FONTI: {
    energia: ['⚡', 'Energia nei Comuni', 'Schede verificate su luce, gas e illuminazione pubblica: obblighi, IVA, bollette, procedure.'],
    norme:   ['⚖', 'Norme e sentenze', 'Leggi, delibere ARERA, sentenze e pareri, con le citazioni controllate e il dossier per lo studio legale.'],
    vins:    ['🧭', 'Come si usa VinS', 'Dove si trova una funzione, cosa fa una pagina: risponde l’assistente VgdV nel pannello a destra.']
  },
  scegli(k){
    if(k === 'vins'){ if(typeof Assistente !== 'undefined') Assistente.commuta(true); return; }
    this.fonte = k; vaiA('chiedi', true);
  },
  render(){
    const tab = Object.entries(this.FONTI).map(([k, [i, t, d]]) =>
      `<button class="b ${this.fonte === k ? 'primario' : ''}" title="${d}" onclick="Chiedi.scegli('${k}')">${i} ${t}</button>`).join(' ');
    const corpo = this.fonte === 'norme' ? Normativa.renderChiedi() : ChiediEnergia.render();
    return `<div class="chiedi-fonti"><b>Dove cerco la risposta:</b> ${tab}
        <div class="nota" style="margin-top:6px">${this.FONTI[this.fonte][2]}</div></div>` + corpo;
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `.chiedi-fonti{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:10px 12px;margin-bottom:14px;color:#1d1d1f}
  .chiedi-fonti .b{margin:4px 4px 0 0}`;
  document.head.appendChild(st);
})();
