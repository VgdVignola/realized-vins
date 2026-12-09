/* Ricorrenze — compleanni, onomastici e altre date dei clienti, per ricordarsene e
   fare gli auguri. Vive dentro l'Agenda (scheda, calendario, matrice, settimana).
   Gli auguri non partono mai da soli: li mandi tu con un tasto. */

const RIC_TIPI = {compleanno:['🎂','Compleanno'], onomastico:['🎉','Onomastico'], ricorrenza:['⭐','Ricorrenza']};

const Ricorrenze = {
  s:null, cerca:'', bozzaAltre:[], evento:null, candidati:[],

  async carica(){
    if(!STATO.online) return this.s;
    try { const s = await API.get('/ricorrenze'); if(s && s.persone) this.s = s; } catch(e){}
    return this.s;
  },
  dopo(){ if(vistaCorrente === 'agenda') Agenda.ridisegna(); },
  gm(mmgg, anno){ return mmgg ? mmgg.slice(3, 5) + '/' + mmgg.slice(0, 2) + (anno ? '/' + anno : '') : ''; },
  nomeDi(p){ return (p.nome + ' ' + (p.cognome || '')).trim(); },

  /* ------------------------------------------ eventi (come sul server) */
  cade(mmgg, d){
    if(!mmgg) return false;
    const m = String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    if(mmgg === m) return true;
    const bisestile = new Date(d.getFullYear(), 1, 29).getMonth() === 1;
    return mmgg === '02-29' && !bisestile && m === '02-28';
  },
  eventi(d){
    if(!this.s) return [];
    const anno = d.getFullYear();
    const fatti = new Set(this.s.inviati.filter(x => x.anno === anno).map(x => x.chiave));
    const out = [];
    this.s.persone.forEach(p => {
      const add = (tipo, i, extra) => {
        const chiave = p.id + '|' + tipo + '|' + i;
        out.push(Object.assign({chiave, personaId:p.id, tipo, nome:this.nomeDi(p), persona:p, d,
                                fatto:fatti.has(chiave), santo:'', titolo:'', anni:null}, extra));
      };
      if(this.cade(p.compleanno, d)) add('compleanno', 0, {anni: p.compleannoAnno ? anno - p.compleannoAnno : null});
      if(this.cade(p.onomasticoData, d)) add('onomastico', 0, {santo: p.onomasticoSanto || ''});
      (p.altre || []).forEach((r, i) => {
        if(this.cade(r.data, d)) add('ricorrenza', i, {titolo: r.titolo, anni: r.anno ? anno - r.anno : null});
      });
    });
    return out;
  },
  testo(e){
    return (e.tipo === 'ricorrenza' ? e.titolo : RIC_TIPI[e.tipo][1]) + ' di ' + e.nome +
      (e.santo ? ' (' + e.santo + ')' : '') + (e.anni ? ' · ' + e.anni + (e.anni === 1 ? ' anno' : ' anni') : '');
  },

  riga(e, conData){
    const oggi = Agenda.ymd(e.d) === Agenda.ymd(new Date());
    return `<div class="ag-voce ag-ric ${e.fatto ? 'fatta' : ''}">
      <span class="ag-pag-ico">${RIC_TIPI[e.tipo][0]}</span>
      <div class="corpo" onclick="Ricorrenze.modalePersona('${e.personaId}')">${U.esc(this.testo(e))}
        <small>${conData ? Agenda.breve(e.d) + ' · ' : ''}${U.esc(e.persona.note || '')}
          ${e.persona.telefono ? ' 📱' : ''}${e.persona.email ? ' ✉️' : ''}
          ${e.fatto ? '<span class="tag attivo">auguri fatti</span>' : ''}
          <span class="tag neutro">ricorrenze</span></small></div>
      ${oggi && !e.fatto ? `<button class="b piccolo primario" onclick="Ricorrenze.modaleAuguri('${e.chiave}')">Auguri</button>` : ''}
    </div>`;
  },

  /* ------------------------------------------------ scheda nell'Agenda */
  corpo(){
    if(!this.s) return '<div class="vuoto-msg">La sezione Ricorrenze non risponde: riavvia server.py.</div>';
    const oggi = new Date(), ev = this.eventi(oggi), prossimi = [];
    for(let i = 1; i <= 30; i++) prossimi.push(...this.eventi(Agenda.piu(oggi, i)));
    return `
      <p style="color:var(--tenue);font-size:14px;margin-top:0">Compleanni, onomastici e date importanti dei
        tuoi clienti: li trovi qui, nel calendario e nella matrice di ogni giorno. L’onomastico si calcola dal
        nome (puoi scegliere un altro santo); gli auguri li mandi tu con un tasto, mai in automatico.</p>
      <div class="azioni" style="margin-top:0">
        <button class="b giallo" onclick="Ricorrenze.modalePersona()">+ Persona</button>
        <button class="b" onclick="Ricorrenze.importa()">Importa da clienti, contratti e WhatsApp</button>
        <button class="b" onclick="Ricorrenze.modaleModelli()">Testi degli auguri</button>
      </div>
      <h2>Oggi</h2>
      ${ev.map(e => this.riga(e, false)).join('') || '<div class="vuoto-msg">Nessuna ricorrenza oggi.</div>'}
      <h2>Prossimi 30 giorni</h2>
      ${prossimi.map(e => this.riga(e, true)).join('') || '<div class="vuoto-msg">Nessuna ricorrenza nei prossimi 30 giorni.</div>'}
      <h2>Persone (${this.s.persone.length})</h2>
      <input type="search" placeholder="Cerca per nome o nota…" value="${U.esc(this.cerca)}"
        oninput="Ricorrenze.cerca=this.value;Ricorrenze.ridisegnaElenco()" style="max-width:320px;margin-bottom:8px">
      <div id="ric-elenco">${this.elenco()}</div>`;
  },

  elenco(){
    const q = this.cerca.toLowerCase();
    const persone = this.s.persone
      .filter(p => !q || (this.nomeDi(p) + ' ' + (p.note || '')).toLowerCase().includes(q))
      .sort((a, b) => (a.cognome || a.nome).localeCompare(b.cognome || b.nome));
    if(!persone.length) return '<div class="vuoto-msg">Nessuna persona. Aggiungila o importala dai contatti.</div>';
    return `<div class="tab-scroll"><table class="tabdati"><thead><tr>
      <th>Persona</th><th>Compleanno</th><th>Onomastico</th><th>Altre date</th><th>Contatti</th></tr></thead><tbody>
      ${persone.map(p => `<tr class="cliccabile" onclick="Ricorrenze.modalePersona('${p.id}')">
        <td><b>${U.esc(this.nomeDi(p))}</b>${p.note ? '<br><small>' + U.esc(p.note) + '</small>' : ''}</td>
        <td>${p.compleanno ? this.gm(p.compleanno, p.compleannoAnno) : '<small class="pag-motivo">da chiedere</small>'}</td>
        <td>${p.onomasticoData ? this.gm(p.onomasticoData) + '<br><small>' + U.esc(p.onomasticoSanto || '') +
          (p.onomasticoAuto ? ' · dal nome' : ' · scelto') + '</small>' : '<small>—</small>'}</td>
        <td><small>${(p.altre || []).map(r => U.esc(r.titolo) + ' ' + this.gm(r.data)).join('<br>') || '—'}</small></td>
        <td><small>${U.esc(p.telefono || '')}${p.telefono && p.email ? '<br>' : ''}${U.esc(p.email || '')}</small></td>
      </tr>`).join('')}</tbody></table></div>`;
  },
  ridisegnaElenco(){ const el = document.getElementById('ric-elenco'); if(el) el.innerHTML = this.elenco(); },

  /* ----------------------------------------------------- modale persona */
  modalePersona(id){
    const p = id ? this.s.persone.find(x => x.id === id) : {nome:'', cognome:''};
    if(!p) return;
    this.bozzaAltre = (p.altre || []).map(r => ({titolo: r.titolo, data: this.gm(r.data, r.anno)}));
    modale(`<h3>${id ? U.esc(this.nomeDi(p)) : 'Nuova persona'}</h3>
      <div class="griglia g2">
        <div class="campo"><label>Nome</label><input type="text" id="rp-nome" value="${U.esc(p.nome)}"
          oninput="Ricorrenze.anteprimaOnomastico(this.value)"></div>
        <div class="campo"><label>Cognome</label><input type="text" id="rp-cognome" value="${U.esc(p.cognome || '')}"></div>
        <div class="campo"><label>Telefono WhatsApp</label><input type="text" id="rp-telefono" value="${U.esc(p.telefono || '')}"></div>
        <div class="campo"><label>Email</label><input type="text" id="rp-email" value="${U.esc(p.email || '')}"></div>
        <div class="campo"><label>Compleanno</label><input type="text" id="rp-compleanno" placeholder="GG/MM o GG/MM/AAAA"
          value="${this.gm(p.compleanno, p.compleannoAnno)}"></div>
        <div class="campo"><label>Onomastico</label><input type="text" id="rp-onomastico" placeholder="automatico dal nome"
          value="${p.onomasticoAuto === false ? this.gm(p.onomastico) : ''}"></div>
      </div>
      <p class="cap-nota" id="rp-ono">${this.notaOnomastico(p.onomasticoProposto, p.alternative)}</p>
      <h3 style="margin:14px 0 6px;font-size:15px">Altre date da ricordare</h3>
      <div id="rp-altre">${this.righeAltre()}</div>
      <button class="b piccolo" onclick="Ricorrenze.aggiungiAltra()">+ Data</button>
      <div class="campo" style="margin-top:12px"><label>Note (chi è, come l’hai conosciuto)</label>
        <input type="text" id="rp-note" value="${U.esc(p.note || '')}" placeholder="es. amministratore di Via Toledo 195"></div>
      <div class="azioni"><button class="b primario" onclick="Ricorrenze.salvaPersona('${id || ''}')">Salva</button>
        ${id ? `<button class="b fantasma" onclick="Ricorrenze.elimina('${id}')">Elimina</button>` : ''}</div>`);
  },

  notaOnomastico(prop, alt){
    if(!prop) return 'Nessun onomastico trovato per questo nome: se lo conosci, scrivilo nel campo Onomastico.';
    const scelte = [prop].concat(alt || []);
    return 'Dal nome: <b>' + this.gm(prop.data) + '</b> · ' + U.esc(prop.santo) +
      (scelte.length > 1 ? ' — altre date: ' + scelte.slice(1).map(a =>
        `<a href="#" class="ric-alt" onclick="document.getElementById('rp-onomastico').value='${this.gm(a.data)}';return false">${this.gm(a.data)} ${U.esc(a.santo)}</a>`).join(' · ') : '') +
      '. Lascia vuoto il campo per usare la data dal nome.';
  },

  anteprimaOnomastico(nome){
    clearTimeout(this._tOno);
    this._tOno = setTimeout(async () => {
      const r = await API.post('/ricorrenze/onomastico', {nome});
      const el = document.getElementById('rp-ono');
      if(el) el.innerHTML = this.notaOnomastico(r.onomastico, r.onomastico && r.onomastico.alternative);
    }, 300);
  },

  righeAltre(){
    if(!this.bozzaAltre.length) return '<p class="cap-nota">Nessuna. Per esempio: anniversario di matrimonio, fine lavori, festa del paese.</p>';
    return this.bozzaAltre.map((r, i) => `<div class="ric-altra">
      <input type="text" value="${U.esc(r.titolo)}" placeholder="Titolo (es. anniversario di matrimonio)" onchange="Ricorrenze.bozzaAltre[${i}].titolo=this.value">
      <input type="text" value="${U.esc(r.data)}" placeholder="GG/MM o GG/MM/AAAA" onchange="Ricorrenze.bozzaAltre[${i}].data=this.value">
      <button class="b fantasma piccolo" onclick="Ricorrenze.bozzaAltre.splice(${i},1);Ricorrenze.ridisegnaAltre()">×</button></div>`).join('');
  },
  ridisegnaAltre(){ document.getElementById('rp-altre').innerHTML = this.righeAltre(); },
  aggiungiAltra(){ this.bozzaAltre.push({titolo:'', data:''}); this.ridisegnaAltre(); },

  async salvaPersona(id){
    const v = k => document.getElementById('rp-' + k).value.trim();
    const voce = {nome:v('nome'), cognome:v('cognome'), telefono:v('telefono'), email:v('email'),
                  compleanno:v('compleanno'), onomastico:v('onomastico'), note:v('note'), altre:this.bozzaAltre};
    if(id) voce.id = id;
    const r = await API.post('/ricorrenze/persona', {voce});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Salvato', 'ok');
    await this.carica(); this.dopo();
  },

  async elimina(id){
    if(!confirm('Eliminare questa persona dalle ricorrenze?')) return;
    const r = await API.post('/ricorrenze/persona/elimina', {id});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); await this.carica(); this.dopo();
  },

  /* ------------------------------------------------------------- import */
  async importa(){
    const r = await API.post('/ricorrenze/candidati', {});
    if(r.errore) return avviso(r.errore, 'err');
    this.candidati = r.candidati;
    if(!this.candidati.length) return avviso('Nessuna persona nuova da importare (condomini e studi vengono esclusi)', 'ok');
    modale(`<h3>Importa persone</h3>
      <p class="cap-nota">Dai clienti, dai contratti dei pagamenti e dalle conversazioni. Condomini, studi e
        società sono esclusi; chi è già in elenco non compare. Il compleanno lo aggiungi dopo.</p>
      <div class="tab-scroll" style="max-height:50vh"><table class="tabdati"><thead><tr>
        <th><input type="checkbox" checked onchange="document.querySelectorAll('[data-cand]').forEach(c=>c.checked=this.checked)"></th>
        <th>Nome</th><th>Onomastico</th><th>Contatti</th><th>Da</th></tr></thead><tbody>
        ${this.candidati.map((c, i) => `<tr><td><input type="checkbox" data-cand="${i}" checked></td>
          <td>${U.esc(c.nome + ' ' + c.cognome)}</td>
          <td><small>${c.onomastico ? this.gm(c.onomastico.data) + ' · ' + U.esc(c.onomastico.santo) : '—'}</small></td>
          <td><small>${U.esc(c.telefono || '')} ${U.esc(c.email || '')}</small></td><td><small>${c.fonte}</small></td></tr>`).join('')}
      </tbody></table></div>
      <div class="azioni"><button class="b primario" onclick="Ricorrenze.confermaImport()">Aggiungi i selezionati</button></div>`);
  },
  async confermaImport(){
    const voci = [...document.querySelectorAll('[data-cand]:checked')].map(c => this.candidati[Number(c.dataset.cand)]);
    if(!voci.length) return avviso('Nessuna persona selezionata', 'err');
    const r = await API.post('/ricorrenze/importa', {voci});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso(r.aggiunte + ' persone aggiunte' + (r.scartate.length ? ', ' + r.scartate.length + ' scartate' : ''), r.scartate.length ? 'err' : 'ok');
    await this.carica(); this.dopo();
  },

  /* ------------------------------------------------------------- auguri */
  componi(modello, e){
    const val = {nome:e.persona.nome, cognome:e.persona.cognome || '', santo:e.santo || '', titolo:e.titolo || '', anni:e.anni || ''};
    return (modello || '').replace(/\{(\w+)\}/g, (m, k) => k in val ? val[k] : m);
  },

  modaleAuguri(chiave){
    const e = this.eventi(new Date()).find(x => x.chiave === chiave);
    if(!e) return;
    this.evento = e;
    const p = e.persona, cifre = (p.telefono || '').replace(/\D/g, '');
    const wa = cifre ? (cifre.length === 10 && cifre[0] === '3' ? '39' + cifre : cifre) : '';
    modale(`<h3>${RIC_TIPI[e.tipo][0]} Auguri a ${U.esc(e.nome)}</h3>
      <p class="cap-nota">${U.esc(this.testo(e))} · 📱 ${U.esc(p.telefono || '—')} · ✉️ ${U.esc(p.email || '—')}</p>
      <div class="campo"><label>Oggetto della mail</label><input type="text" id="ra-oggetto" value="${U.esc(this.componi(this.s.modelli.oggetto, e))}"></div>
      <div class="campo"><label>Messaggio (lo puoi modificare)</label>
        <textarea id="ra-testo" style="width:100%;min-height:120px;font-size:14px;padding:10px;border-radius:8px">${U.esc(this.componi(this.s.modelli[e.tipo], e))}</textarea></div>
      <div class="azioni">
        <button class="b primario" ${this.s.waAttivo && cifre ? '' : 'disabled title="Ponte WhatsApp spento o telefono mancante"'}
          onclick="Ricorrenze.inviaAuguri('whatsapp','invia')">Invia WhatsApp</button>
        <button class="b primario" ${p.email ? '' : 'disabled'} onclick="Ricorrenze.inviaAuguri('email','invia')">Invia mail</button>
        <button class="b giallo" ${this.s.waAttivo && cifre && p.email ? '' : 'disabled title="Servono WhatsApp acceso, telefono e mail"'} onclick="Ricorrenze.inviaEntrambi()">💬 + ✉️ Invia WhatsApp e mail</button>
        <button class="b" ${p.email ? '' : 'disabled'} onclick="Ricorrenze.inviaAuguri('email','bozza')">Bozza in Gmail</button>
        ${wa ? `<a class="b" target="_blank" rel="noopener" href="#" onclick="this.href='https://wa.me/${wa}?text='+encodeURIComponent(document.getElementById('ra-testo').value)">Apri in WhatsApp</a>` : ''}
        <button class="b fantasma" onclick="Ricorrenze.inviaAuguri('telefono','segna')">Segna come fatti (telefonata, di persona…)</button>
      </div>`);
  },

  /* v3.55.0 — auguri su entrambi i canali (WhatsApp dal 348 e mail), con un solo clic */
  async inviaEntrambi(){
    const e = this.evento;
    if(!confirm('Mandare adesso gli auguri a ' + e.nome + ' via WhatsApp e via mail?')) return;
    const base = {personaId:e.personaId, tipo:e.tipo, chiave:e.chiave, modo:'invia',
      testo:document.getElementById('ra-testo').value, oggetto:document.getElementById('ra-oggetto').value};
    const esiti = [];
    for(const canale of ['whatsapp', 'email']){
      const r = await API.post('/ricorrenze/auguri', Object.assign({canale}, base));
      esiti.push(canale + ': ' + (r.errore ? '⚠ ' + r.errore : r.esito));
    }
    chiudiModale(); avviso('Auguri · ' + esiti.join(' · '), esiti.some(x => x.includes('⚠')) ? 'err' : 'ok');
    await this.carica(); this.dopo();
  },

  async inviaAuguri(canale, modo){
    const e = this.evento;
    if(modo === 'invia' && !confirm('Mandare adesso gli auguri a ' + e.nome + ' via ' + canale + '?')) return;
    const r = await API.post('/ricorrenze/auguri', {personaId:e.personaId, tipo:e.tipo, chiave:e.chiave, canale, modo,
      testo:document.getElementById('ra-testo').value, oggetto:document.getElementById('ra-oggetto').value});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Auguri: ' + r.esito, 'ok');
    await this.carica(); this.dopo();
  },

  /* ------------------------------------------------------------ modelli */
  modaleModelli(){
    const m = this.s.modelli, seg = this.s.segnaposto.map(x => '{' + x + '}').join(' ');
    const area = (k, t) => `<div class="campo"><label>${t}</label>
      <textarea id="rm-${k}" style="width:100%;min-height:70px;font-size:13.5px;padding:8px 10px;border-radius:8px">${U.esc(m[k])}</textarea></div>`;
    modale(`<h3>Testi degli auguri</h3>
      <p class="cap-nota">Segnaposto: <code>${seg}</code>. {santo} diventa per esempio «San Gennaro» o «l’Immacolata».
        Lascia vuoto un testo per tornare a quello di base.</p>
      ${area('compleanno', '🎂 Compleanno')}${area('onomastico', '🎉 Onomastico')}${area('ricorrenza', '⭐ Altre ricorrenze')}
      <div class="campo"><label>Oggetto della mail</label><input type="text" id="rm-oggetto" value="${U.esc(m.oggetto)}"></div>
      <div class="azioni"><button class="b primario" onclick="Ricorrenze.salvaModelli()">Salva</button></div>`);
  },
  async salvaModelli(){
    const modelli = {};
    ['compleanno','onomastico','ricorrenza','oggetto'].forEach(k => modelli[k] = document.getElementById('rm-' + k).value);
    const r = await API.post('/ricorrenze/modelli', {modelli});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Testi salvati', 'ok'); await this.carica();
  }
};
