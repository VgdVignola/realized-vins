/* v3.3.0 — 📥 Richieste dal sito illustrativo («Ricevere l'informativa»): restano in VinS, l'informativa la manda Vincenzo */
const RichiesteSito = {
  async render(){
    let r; try { r = await API.get('/vetrina/richieste'); } catch(e){ r = {richieste: []}; }
    const l = r.richieste || [];
    return `<div class="og-testa"><h1>📥 Richieste dal sito</h1><span><a href="/vetrina.html" target="_blank">Sito illustrativo</a> · <a href="/informativa.html" target="_blank">Sito informativo</a></span></div>
      <p class="cl-origine">Chi chiede l'informativa dal sito illustrativo finisce qui. Rispondi tu: niente parte da solo.</p>
      <div class="scheda">${l.length ? `<table class="tab" style="width:100%"><tr><th>Quando</th><th>Nome</th><th>Recapito</th><th>Profilo</th><th>Interesse</th><th>Messaggio</th></tr>${
        l.map(x => `<tr><td>${U.esc(x.quando)}</td><td><b>${U.esc(x.nome)}</b></td><td>${U.esc(x.recapito)}</td><td>${U.esc(x.profilo)}</td><td>${U.esc(x.interesse)}</td><td>${U.esc(x.messaggio)}</td></tr>`).join('')}</table>` : '<p class="cl-origine">Ancora nessuna richiesta.</p>'}</div>`;
  }
};
