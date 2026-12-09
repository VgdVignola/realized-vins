/* Recap della settimana — sezione del menu. Le sezioni, il loro ordine e i testi guida
   vengono dal modello recap/recap-settimana.md (versionato, con registro); qui si scorre
   di settimana in settimana, si scrivono le note, si copia e si salva il file MD con i
   riferimenti alla versione del modello e della dashboard. */

const RecapSett = {
  sett:'', d:null,

  async render(){
    let r;
    try { r = await API.get('/recap-settimana' + (this.sett ? '?settimana=' + encodeURIComponent(this.sett) : '')); }
    catch(e){ return '<h1>Recap della settimana</h1><div class="vuoto-msg">Server non raggiungibile.</div>'; }
    if(r.errore) return '<h1>Recap della settimana</h1><div class="vuoto-msg">' + U.esc(r.errore) + '</div>';
    this.d = r; this.sett = r.settimana;
    const m = r.modello;
    return `<h1>Recap della settimana</h1>
      <p class="occhiello">${U.esc(r.settimana)} · da ${U.data(r.da)} a ${U.data(r.a)}${r.corrente ? ' · settimana in corso' : ''}</p>
      <div class="rc-barra">
        <button class="b" onclick="RecapSett.sposta(-7)">← Settimana prima</button>
        <button class="b" onclick="RecapSett.sposta(7)" ${r.corrente ? 'disabled' : ''}>Settimana dopo →</button>
        ${r.corrente ? '' : '<button class="b fantasma" onclick="RecapSett.sett=\'\';vaiA(\'recap\')">Questa settimana</button>'}
        <span class="rc-spazio"></span>
        <button class="b" onclick="RecapSett.copia()">📋 Copia</button>
        <button class="b primario" onclick="RecapSett.salva(this)">💾 Salva il recap (MD)</button>
      </div>
      <p class="cl-origine">Modello «${U.esc(m.titolo)}» v${U.esc(m.versione)} · aggiornato ${U.esc(m.aggiornata)} · file <code>recap/recap-settimana.md</code>
        <a href="#" onclick="RecapSett.registro();return false">registro versioni</a></p>
      ${m.avvisi.length ? '<div class="box giallo"><div class="tit">Da sistemare nel modello</div><ul>' + m.avvisi.map(a => '<li>' + U.esc(a) + '</li>').join('') + '</ul></div>' : ''}
      ${r.sezioni.map(s => `<section class="rc-sez rc-${U.esc(s.fonte)}">
        <h2>${U.esc(s.titolo)}</h2>
        ${s.guida ? '<p class="cl-origine">' + U.esc(s.guida) + '</p>' : ''}
        ${s.fonte === 'note' ? `<textarea id="rc-note" rows="4" placeholder="Scrivi qui: si salva da solo" onchange="RecapSett.note(this.value)">${U.esc(r.note)}</textarea>`
          : s.righe.length ? '<ul>' + s.righe.map(x => '<li>' + this.md(x) + '</li>').join('') + '</ul>' : '<p class="rc-vuoto">Niente in questa settimana.</p>'}
      </section>`).join('')}
      ${r.log.length ? `<h2>Recap salvati di questa settimana</h2><ul class="rc-log">${r.log.map(x =>
        `<li><code>${U.esc(x.file)}</code> · ${U.esc(x.generato.replace('T', ' '))} · modello v${U.esc(x.modello)} · dashboard v${U.esc(x.dashboard)}</li>`).join('')}</ul>` : ''}`;
  },

  md(t){ return U.esc(t).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>'); },

  settimanaDi(d){
    const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    const g = t.getUTCDay() || 7; t.setUTCDate(t.getUTCDate() + 4 - g);
    const inizio = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
    return t.getUTCFullYear() + '-W' + String(Math.ceil(((t - inizio) / 86400000 + 1) / 7)).padStart(2, '0');
  },

  sposta(giorni){
    const d = new Date(this.d.da + 'T12:00:00'); d.setDate(d.getDate() + giorni);
    this.sett = this.settimanaDi(d); vaiA('recap');
  },

  async note(testo){
    const r = await API.post('/recap-settimana/note', {settimana:this.sett, testo});
    avviso(r.errore || 'Note salvate', r.errore ? 'err' : 'ok');
  },

  testo(){
    const r = this.d;
    return `Recap settimana ${r.settimana} (${U.data(r.da)} – ${U.data(r.a)})\n` + r.sezioni.map(s => '\n' + s.titolo.toUpperCase() + '\n' +
      ((s.fonte === 'note' ? (document.getElementById('rc-note') || {}).value || '' : '').split('\n').filter(Boolean).concat(s.fonte === 'note' ? [] : s.righe)
        .map(x => '- ' + x.replace(/\*\*/g, '')).join('\n') || '- niente')).join('\n');
  },

  async copia(){ try { await navigator.clipboard.writeText(this.testo()); avviso('Recap copiato', 'ok'); } catch(e){ avviso('Copia non riuscita', 'err'); } },

  async salva(b){
    const n = document.getElementById('rc-note');
    if(n) await API.post('/recap-settimana/note', {settimana:this.sett, testo:n.value});
    b.disabled = true; b.textContent = 'Salvo…';
    const r = await API.post('/recap-settimana/salva', {settimana:this.sett});
    if(r.errore){ b.disabled = false; b.textContent = '💾 Salva il recap (MD)'; return avviso(r.errore, 'err'); }
    avviso('Salvato in ' + r.voce.file + ' (modello v' + r.voce.modello + ', dashboard v' + r.voce.dashboard + ')', 'ok');
    vaiA('recap');
  },

  registro(){
    const m = this.d.modello;
    modale(`<h3>${U.esc(m.titolo)} · registro versioni</h3>
      <p class="cl-origine">Creato ${U.esc(m.creata)} · aggiornato ${U.esc(m.aggiornata)} · per cambiarlo modifica <code>guida-tc/recap/recap-settimana.md</code> e aggiungi una riga qui.</p>
      <table class="tabdati"><thead><tr><th>Versione</th><th>Data</th><th>Tipo</th><th>Modifica</th></tr></thead>
      <tbody>${m.registro.slice().reverse().map(x => `<tr><td>${U.esc(x.versione)}</td><td>${U.esc(x.data)}</td><td>${U.esc(x.tipo)}</td><td>${U.esc(x.modifica)}</td></tr>`).join('')}</tbody></table>`);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .rc-barra{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
  .rc-spazio{flex:1}
  .rc-sez{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:12px 16px;margin:12px 0}
  .rc-sez h2{margin:0 0 4px;font-size:18px}
  .rc-sez ul{margin:6px 0 0;padding-left:18px}.rc-sez li{margin:3px 0}
  .rc-sez textarea{width:100%;box-sizing:border-box}
  .rc-vuoto{color:var(--tenue);font-style:italic;margin:4px 0}
  .rc-sottoprodotti{border-left:4px solid var(--giallo)}.rc-vendite{border-left:4px solid var(--ok)}
  .rc-non-fatte{border-left:4px solid #f59e0b}
  .rc-log{font-size:13px}`;
  document.head.appendChild(st);
})();
