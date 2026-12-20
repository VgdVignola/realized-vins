/* v1.118.0 — Da telefonare (v1.118.1, prima «Da chiamare subito»): lista a parte, sopra clienti e possibili clienti.
   Il pulsante ⚡ (elenchi, schede, popup della mappa) mette o toglie il soggetto;
   la voce di menu mostra la lista in ordine, con telefono, nota e «✓ Chiamato». */

const Urgenti = {
  voci: [],
  chiave(tipo, id){ return tipo + ':' + id; },
  ids(tipo){ return this.voci.filter(v => v.tipo === tipo).map(v => v.id); },
  ha(tipo, id){ return this.voci.some(v => v.tipo === tipo && v.id === id); },
  async carica(){
    try { this.voci = (await API.get('/urgenti')).urgenti || []; } catch(e){ this.voci = []; }
    this.badge();
  },
  badge(){
    const a = document.querySelector('a.cap[data-vista="urgenti"] .num');
    if(!a) return;
    let b = a.parentElement.querySelector('.urg-conta');
    if(!b){ b = document.createElement('span'); b.className = 'urg-conta'; a.parentElement.appendChild(b); }
    b.textContent = this.voci.length || '';
    b.style.display = this.voci.length ? '' : 'none';
  },
  /* numero di telefono cliccabile: verde se il soggetto è «Da telefonare» (v1.118.2) */
  telefono(tipo, id, num){
    return `<a class="${this.ha(tipo, id) ? 'tel-da-chiamare' : ''}" data-urg-tel="${this.chiave(tipo, id)}" href="tel:${U.esc(num)}">${U.esc(num)}</a>`;
  },
  /* pulsante da mettere accanto al nome di un cliente o possibile cliente */
  bottone(tipo, id, grande){
    const si = this.ha(tipo, id);
    return `<button class="urg-btn ${si ? 'si' : ''} ${grande ? 'b piccolo' : ''}" data-urg="${this.chiave(tipo, id)}"
      title="${si ? 'È tra i «Da telefonare»: clicca per toglierlo' : 'Metti tra i «Da telefonare»'}"
      onclick="event.stopPropagation();Urgenti.toggle('${tipo}','${id}')">📞${grande ? (si ? ' Da telefonare ✕' : ' Da telefonare') : ''}</button>`;
  },
  async invia(dati){
    const r = await API.post('/urgenti', dati).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ avviso(r.errore, 'err'); return false; }
    this.voci = r.urgenti || [];
    this.badge();
    return true;
  },
  async toggle(tipo, id){
    const si = this.ha(tipo, id);
    if(!await this.invia({azione: si ? 'togli' : 'aggiungi', tipo, id})) return;
    document.querySelectorAll(`[data-urg="${this.chiave(tipo, id)}"]`).forEach(b => {
      const grande = b.classList.contains('b');
      b.outerHTML = this.bottone(tipo, id, grande);
    });
    document.querySelectorAll(`[data-urg-tel="${this.chiave(tipo, id)}"]`).forEach(a => a.classList.toggle('tel-da-chiamare', !si));
    if(tipo === 'cliente' && vistaCorrente === 'clienti' && Clienti.mappa) Clienti.ridisegnaMarker();
    avviso(si ? 'Tolto da «Da telefonare»' : '📞 Aggiunto a «Da telefonare»', 'ok');
    if(vistaCorrente === 'urgenti' || (vistaCorrente === 'clienti' && Clienti.soloTelefonare) || (vistaCorrente === 'prospetti' && Prospetti.lista === '__tel')) vaiA(vistaCorrente, true);
  },
  /* dai possibili clienti selezionati (azioni di gruppo) */
  async aggiungiGruppo(tipo, ids){
    if(!ids.length) return;
    if(!await this.invia({azione:'aggiungi', tipo, ids})) return;
    avviso('📞 ' + ids.length + ' in «Da telefonare»', 'ok');
  },
  async nota(tipo, id){
    const v = this.voci.find(x => x.tipo === tipo && x.id === id); if(!v) return;
    const n = prompt('Perché va chiamato subito? (facoltativo)', v.nota || '');
    if(n === null) return;
    if(await this.invia({azione:'nota', tipoVoce:tipo, id, nota:n})) vaiA('urgenti', true);
  },
  async sposta(i, dir){
    const o = this.voci.map(v => ({tipo:v.tipo, id:v.id})), j = i + dir;
    if(j < 0 || j >= o.length) return;
    [o[i], o[j]] = [o[j], o[i]];
    if(await this.invia({azione:'ordina', ordine:o})) vaiA('urgenti', true);
  },
  async chiamato(tipo, id, nome){
    if(!confirm('Hai chiamato ' + nome + '? Lo tolgo da «Da telefonare».\n\nRicorda di registrare la telefonata (esito su Possibili clienti, oppure su gestionale).')) return;
    if(await this.invia({azione:'togli', tipo, id})) vaiA('urgenti', true);
  },
  async apri(tipo, id){
    if(tipo === 'cliente') return Clienti.apri(id);
    if(typeof Prospetti === 'undefined') return;
    if(!Prospetti.d) await Prospetti.carica();
    Prospetti.apri(id);
  },

  /* note della scheda + ultime voci del diario (v1.119.3): le usa anche il popup della mappa */
  htmlNote(note, diario){
    const d = (diario || []).filter(n => n.testo || (n.azioni || []).length);
    return (note && note.trim() ? `<div class="cl-note-pop">📝 ${U.esc(note.trim())}</div>` : '')
      + d.map(n => `<div class="cl-note-pop dia"><small><b>${n.data ? U.data(n.data) : ''}</b>${n.tipo ? ' · ' + U.esc(n.tipo) : ''}</small>
          ${n.testo ? '<br>' + U.esc(n.testo) : ''}${(n.azioni || []).map(a => '<br>☐ ' + U.esc(a)).join('')}</div>`).join('');
  },
  /* trascina e rilascia le righe (v1.123.2): va sopra (metà alta) o sotto (metà bassa) della riga su cui la lasci */
  attivaTrascina(){
    const t = document.querySelector('.urg-tab tbody'); if(!t) return;
    let da = null;
    const pulisci = () => t.querySelectorAll('.urg-sopra,.urg-sotto').forEach(r => r.classList.remove('urg-sopra', 'urg-sotto'));
    t.querySelectorAll('tr[draggable]').forEach(r => {
      r.addEventListener('dragstart', e => { da = +r.dataset.i; r.classList.add('urg-presa'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', String(da)); });
      r.addEventListener('dragend', () => { r.classList.remove('urg-presa'); pulisci(); da = null; });
      r.addEventListener('dragover', e => { if(da === null || +r.dataset.i === da) return; e.preventDefault();
        const b = r.getBoundingClientRect(); pulisci(); r.classList.add(e.clientY > b.top + b.height / 2 ? 'urg-sotto' : 'urg-sopra'); });
      r.addEventListener('drop', e => { if(da === null || +r.dataset.i === da) return; e.preventDefault();
        const b = r.getBoundingClientRect(), dopo = e.clientY > b.top + b.height / 2;
        const o = this.voci.map(v => ({tipo:v.tipo, id:v.id})), [x] = o.splice(da, 1);
        let j = +r.dataset.i; if(da < j) j--; o.splice(j + (dopo ? 1 : 0), 0, x);
        pulisci(); this.riordina(o); });
    });
  },
  async riordina(o){ if(await this.invia({azione:'ordina', ordine:o})) vaiA('urgenti', true); },
  aPosizione(i){
    const n = parseInt(prompt('Sposta dalla posizione ' + (i + 1) + ' alla posizione (1–' + this.voci.length + '):', i + 1), 10);
    if(!n || n === i + 1 || n < 1 || n > this.voci.length) return;
    const o = this.voci.map(v => ({tipo:v.tipo, id:v.id})), [x] = o.splice(i, 1); o.splice(n - 1, 0, x); this.riordina(o);
  },
  fuoriOrario(){
    const d = new Date(), h = d.getHours() + d.getMinutes() / 60;
    return d.getDay() === 1 ? 'Lunedì: niente telefonate agli amministratori (mansionario)'
      : (h < 9 || h > 12.5) ? 'Fuori fascia 9:00–12:30 per gli amministratori' : '';
  },
  async render(){
    await this.carica();
    setTimeout(() => this.attivaTrascina(), 0);
    const v = this.voci;
    const riga = (x, i) => `<tr class="${x.esiste ? '' : 'urg-perso'}" draggable="true" data-i="${i}" title="Trascina per spostare">
      <td class="urg-pos"><span class="urg-maniglia">⠿</span> <a href="#" onclick="Urgenti.aPosizione(${i});return false" title="Sposta in un’altra posizione">${i + 1}</a></td>
      <td><a href="#" onclick="Urgenti.apri('${x.tipo}','${x.id}');return false"><b>${U.esc(x.nome)}</b></a>
        <br>${x.tipo === 'cliente' ? Clienti.livello(STATO.clienti.find(c => c.id === x.id)) + ' ' : ''}<small class="tag">${x.tipo === 'cliente' ? 'Cliente' : 'Possibile cliente'}</small>
        ${x.zona ? ` <small style="color:var(--tenue)">${U.esc(x.zona)}</small>` : ''}
        ${x.esiste ? '' : ' <small class="cl-avv">non più in archivio</small>'}</td>
      <td>${x.telefono ? `<a class="pr-tel" href="tel:${U.esc(x.telefono)}">📞 ${U.esc(x.telefono)}</a>` : '<span class="cl-avv">senza telefono</span>'}
        ${x.email ? `<br><small><a href="mailto:${U.esc(x.email)}">${U.esc(x.email)}</a></small>` : ''}</td>
      <td class="urg-ind">${x.indirizzo ? `<a href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(x.indirizzo)}" target="_blank" rel="noopener" title="Apri in Maps">📍 ${U.esc(x.indirizzo)}</a>` : '<small style="color:var(--tenue)">—</small>'}</td>
      <td class="urg-note">${this.htmlNote(x.note, x.diario) || '<small style="color:var(--tenue)">—</small>'}</td>
      <td><a href="#" onclick="Urgenti.nota('${x.tipo}','${x.id}');return false" title="Scrivi o cambia la nota">${x.nota ? U.esc(x.nota) : '<small style="color:var(--tenue)">+ nota</small>'}</a>
        <br><small style="color:var(--tenue);white-space:nowrap">dal ${x.data ? U.data(x.data.slice(0, 10)) + ' ' + U.esc(x.data.slice(11)) : ''}</small></td>
      <td class="urg-az"><button class="b piccolo fantasma" title="Più su" onclick="Urgenti.sposta(${i},-1)" ${i ? '' : 'disabled'}>↑</button>
        <button class="b piccolo fantasma" title="Più giù" onclick="Urgenti.sposta(${i},1)" ${i < v.length - 1 ? '' : 'disabled'}>↓</button>
        <button class="b piccolo primario" title="Registra l’esito della telefonata: nota, richiami in agenda, attività per gestionale" onclick="Raccolta.esito('${x.tipo}','${x.id}')">✓ Esito</button>
        <button class="b piccolo fantasma" title="Togli senza chiamare" onclick="Urgenti.toggle('${x.tipo}','${x.id}')">✕</button></td></tr>`;
    return `<p class="cl-origine">Chi va sentito il prima possibile, clienti e possibili clienti insieme, nell'ordine in cui chiamarli.
        Si aggiunge col pulsante <b>📞</b> negli elenchi, nelle schede e nel popup della mappa. Per cambiare l’ordine trascina una riga (⠿), usa ↑ ↓ o tocca il numero.
        Le telefonate agli amministratori: 9:00–12:30, non il lunedì.</p>
      <div class="azioni"><button class="b giallo" onclick="Raccolta.apri()" title="Legge le note delle telefonate e propone esiti e attività da mettere in agenda">🧾 Raccogli le note → attività</button>
        ${this.fuoriOrario() ? `<span class="nv-stato s-impegni">${this.fuoriOrario()}</span>` : ''}</div>
      ${v.length ? `<div class="tab-scroll"><table class="tabdati urg-tab"><thead><tr><th>#</th><th>Chi</th><th>Telefono</th><th>Indirizzo</th><th>Note</th><th>Perché</th><th></th></tr></thead>
        <tbody>${v.map(riga).join('')}</tbody></table></div>`
        : `<div class="vuoto-msg">Nessuno da chiamare subito. Premi 📞 accanto a un cliente o a un possibile cliente per metterlo qui.</div>`}`;
  }
};

Urgenti.carica();
