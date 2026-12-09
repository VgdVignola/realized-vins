/* Pagamenti — contratto, piano rate, fatture, pagamenti e solleciti.
   Copia di lavoro del TC: le fatture le emette l'amministrazione, il registro
   ufficiale resta Albert. I solleciti partono da soli solo se lo decidi tu. */

const PAG_STATI = {
  pagata:['pagata','ok'], parziale:['pagata in parte','giallo'], scaduta:['scaduta','rosso'],
  in_scadenza:['in scadenza','giallo'], fatturata:['da pagare','neutro'], contestata:['contestata','viola'],
  da_fatturare:['da fatturare','giallo'], futura:['futura','neutro'], saldato:['saldato','ok'], aperta:['aperto','neutro']
};

const Pagamenti = {
  s:null, vista:'panoramica', scelto:null, movimenti:null, bozzaRate:[], sollecito:null, bozzaImp:null,

  async render(){
    this.s = await API.get('/pagamenti');
    const s = this.s, k = s.kpi;
    const tab = (v, t) => `<button class="b ${this.vista===v?'primario':''}" onclick="Pagamenti.vaiA('${v}')">${t}</button>`;
    return `
      <h1>Pagamenti</h1>
      <p class="occhiello">Contratto, piano delle rate, fatture e incassi di ogni lavoro, con i
        solleciti già scritti.</p>
      <div class="kpi">
        ${this.k(U.euro(k.incassatoMese), 'Incassato nel mese')}
        ${this.k(U.euro(k.daIncassare), 'Da incassare')}
        ${this.k(U.euro(k.scaduto), k.fattureScadute + ' fatture scadute', k.scaduto > 0 ? 'rosso' : '')}
        ${this.k(s.solleciti.filter(x => !x.blocco).length, 'Solleciti da fare')}
      </div>
      <div class="azioni">
        ${tab('panoramica','Panoramica')}${tab('calendario','📅 Calendario')}${tab('contratti','Contratti')}
        ${tab('incassi','Incassi da abbinare')}${tab('impostazioni','Impostazioni solleciti')}${tab('guida','📘 Guida')}
        <button class="b giallo" onclick="Pagamenti.modaleContratto()">+ Contratto</button>
        <label class="b giallo" title="Leggi una fattura (PDF/DOCX) e preparala come bozza da controllare">📄 Fattura da documento
          <input type="file" accept=".pdf,.docx,.txt" hidden onchange="Pagamenti.fatturaDaDocumento(this)"></label>
      </div>
      <div id="pag-corpo">${this.corpo()}</div>`;
  },

  k(v, l, cls){ return `<div class="k ${cls||''}"><div class="v">${v}</div><div class="l">${l}</div></div>`; },
  vaiA(v){ this.vista = v; if(v !== 'contratti') this.scelto = null; vaiA('pagamenti'); },
  // aperto dall'Agenda: dopo un'azione si resta nell'Agenda, che ricalcola le sue voci
  ricarica(){ if(vistaCorrente === 'agenda') return Agenda.ridisegna(); vaiA('pagamenti'); },
  badge(st){ const [t, c] = PAG_STATI[st] || [st, 'neutro']; return `<span class="pag-badge ${c}">${t}</span>`; },
  contratto(id){ return this.s.contratti.find(c => c.id === id); },
  fattura(id){ return this.s.fatture.find(f => f.id === id); },
  dataIt(d){ return d ? U.data(d) : '—'; },

  corpo(){
    if(this.vista === 'contratti') return this.scelto ? this.scheda(this.scelto) : this.corpoContratti();
    if(this.vista === 'incassi') return this.corpoIncassi();
    if(this.vista === 'impostazioni') return this.corpoImpostazioni();
    if(this.vista === 'calendario') return this.corpoCalendario();
    if(this.vista === 'guida') return this.corpoGuida();
    return this.corpoPanoramica();
  },

  /* ---------------------------------------------------------- panoramica */
  corpoPanoramica(){
    const s = this.s, k = s.kpi;
    if(!s.contratti.length) return `<div class="vuoto-msg">Nessun contratto ancora.
      Parti da «+ Contratto»: puoi leggerlo dal PDF.</div>`;
    const aut = s.impostazioni.automatico;
    const massimoAging = Math.max(1, ...Object.values(k.aging));
    return `
      <div class="box ${aut ? 'giallo' : 'blu'}" style="margin-top:0">
        <div class="tit">Invii automatici ${aut ? 'ACCESI' : 'spenti'}</div>
        <p style="margin:0">${aut ? 'I livelli messi in «automatico» partono da soli, in orario d’ufficio e mai in ferie.' :
          'Tutti i solleciti restano da preparare e inviare a mano.'}
          <a href="#" onclick="Pagamenti.vaiA('impostazioni');return false">Cambia</a></p>
      </div>

      <h2>Solleciti da fare</h2>
      ${s.solleciti.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Cliente</th><th>Fattura</th><th>Da incassare</th><th>Ritardo</th><th>Sollecito</th><th></th></tr></thead><tbody>
        ${s.solleciti.map(x => `<tr class="${x.blocco ? 'pag-fermo' : ''}">
          <td><a href="#" onclick="Pagamenti.apri('${x.contrattoId}');return false">${U.esc(x.cliente)}</a></td>
          <td>n. ${U.esc(x.numero)}</td><td>${U.euro(x.residuo)}</td>
          <td>${x.giorniRitardo ? x.giorniRitardo + ' gg' : 'non scaduta'}</td>
          <td>${x.n}° · ${U.esc(x.livello)}<br><small>${x.canale} · ${x.modo === 'automatico' ? '🤖 automatico' : '✍️ bozza'}</small>
            ${x.blocco ? `<br><small class="pag-motivo">fermo: ${U.esc(x.blocco)}</small>` : ''}</td>
          <td><button class="b piccolo ${x.blocco ? '' : 'primario'}" onclick="Pagamenti.modaleSollecito('${x.fatturaId}')">Prepara</button></td>
        </tr>`).join('')}</tbody></table></div>` : '<div class="vuoto-msg">Nessun sollecito da fare oggi.</div>'}

      <h2>Da seguire</h2>
      ${s.daSeguire.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Cliente</th><th>Fattura</th><th>Scadenza</th><th>Da incassare</th><th>Stato</th><th></th></tr></thead><tbody>
        ${s.daSeguire.map(f => `<tr>
          <td><a href="#" onclick="Pagamenti.apri('${f.contrattoId}');return false">${U.esc(f.cliente)}</a>
            <br><small>${U.esc(f.cantiere || '')}</small></td>
          <td>n. ${U.esc(f.numero)}</td><td>${this.dataIt(f.scadenza)}${f.promessa ? '<br><small>promessa ' + this.dataIt(f.promessa) + '</small>' : ''}</td>
          <td>${U.euro(f.residuo)}</td>
          <td>${this.badge(f.stato)}${f.giorniRitardo ? ' <small>' + f.giorniRitardo + ' gg</small>' : ''}</td>
          <td style="white-space:nowrap"><button class="b piccolo" onclick="Pagamenti.modalePagamento('${f.contrattoId}','${f.id}')">Pagamento</button>
            <button class="b piccolo" onclick="Pagamenti.modalePromessa('${f.id}')">Promessa</button></td>
        </tr>`).join('')}</tbody></table></div>` : '<div class="vuoto-msg">Niente in scadenza o scaduto.</div>'}

      <h2>Andamento</h2>
      <div class="griglia g2">
        <div class="scheda">
          <h3 class="pag-h3">Scaduto per anzianità</h3>
          ${Object.entries(k.aging).map(([fascia, v]) => `
            <div class="pag-aging"><span>${fascia} gg</span>
              <i style="width:${Math.round(100 * v / massimoAging)}%"></i><b>${U.euro(v)}</b></div>`).join('')}
        </div>
        <div class="scheda">
          <h3 class="pag-h3">Tempi e previsione</h3>
          <p>Tempo medio di incasso: <b>${k.dso == null ? '—' : k.dso + ' giorni'}</b><br>
            Fatture pagate entro la scadenza: <b>${k.puntualita == null ? '—' : k.puntualita + '%'}</b><br>
            Incassato nell’anno: <b>${U.euro(k.incassatoAnno)}</b></p>
          <p>Previsione di incasso: 30 gg <b>${U.euro(k.previsione['30'])}</b> · 60 gg
            <b>${U.euro(k.previsione['60'])}</b> · 90 gg <b>${U.euro(k.previsione['90'])}</b></p>
        </div>
      </div>

      ${s.controlli.length ? `<div class="box rosso"><div class="tit">Controlli di coerenza</div>
        <ul style="margin:0">${s.controlli.map(c => `<li><a href="#" onclick="Pagamenti.apri('${c.contrattoId}');return false">${U.esc(c.testo)}</a></li>`).join('')}</ul></div>` : ''}`;
  },

  /* ----------------------------------------------------------- contratti */
  corpoContratti(){
    const s = this.s;
    if(!s.contratti.length) return '<div class="vuoto-msg">Nessun contratto ancora.</div>';
    return `<div class="tab-scroll"><table class="tabdati"><thead><tr>
      <th>Cliente</th><th>Cantiere</th><th>Modalità</th><th>Totale</th><th>Incassato</th><th>Residuo</th><th>Stato</th></tr></thead><tbody>
      ${s.contratti.map(c => `<tr class="cliccabile" onclick="Pagamenti.apri('${c.id}')">
        <td><b>${U.esc(c.cliente)}</b>${c.destinatario ? '<br><small>' + U.esc(c.destinatario) + '</small>' : ''}</td>
        <td><small>${U.esc(c.cantiere || '')}</small></td><td>${s.etichette.modalita[c.modalita] || c.modalita}</td>
        <td>${U.euro(c.totale)}</td><td>${U.euro(c.incassato)}</td><td>${U.euro(c.residuo)}</td>
        <td>${this.badge(c.sintesi)}</td></tr>`).join('')}
    </tbody></table></div>`;
  },

  apri(id){ this.scelto = id; this.vista = 'contratti'; vaiA('pagamenti'); },

  scheda(id){
    const s = this.s, c = this.contratto(id);
    if(!c){ this.scelto = null; return this.corpoContratti(); }
    const E = s.etichette, fatture = s.fatture.filter(f => f.contrattoId === id);
    const pag = s.pagamenti.filter(p => p.contrattoId === id).sort((a, b) => a.data < b.data ? 1 : -1);
    const sol = s.storico.filter(x => x.contrattoId === id).slice().reverse();
    const fin = c.finanziamento || {};
    return `
      <div class="azioni" style="margin-top:0">
        <button class="b" onclick="Pagamenti.scelto=null;Pagamenti.ricarica()">← Tutti i contratti</button>
        <button class="b" onclick="Pagamenti.modaleContratto('${id}')">Modifica</button>
        <button class="b primario" onclick="Pagamenti.modaleFattura('${id}')">+ Fattura</button>
        <button class="b primario" onclick="Pagamenti.modalePagamento('${id}')">+ Pagamento</button>
        <button class="b fantasma" onclick="Pagamenti.elimina('contratto','${id}')">Elimina</button>
      </div>
      <div class="scheda">
        <h2 style="margin-top:0">${U.esc(c.cliente)} ${this.badge(c.sintesi)}</h2>
        <div class="griglia g2" style="font-size:14px">
          <div>${c.cantiere ? '📍 ' + U.esc(c.cantiere) + '<br>' : ''}
            ✉️ Solleciti a: <b>${U.esc(c.destinatario || c.cliente)}</b><br>
            ${c.telefono ? '📱 ' + U.esc(c.telefono) : '<span class="pag-motivo">manca il telefono</span>'} ·
            ${c.email ? U.esc(c.email) : '<span class="pag-motivo">manca l’email</span>'}</div>
          <div>Totale <b>${U.euro(c.totale)}</b> (imponibile ${U.euro(c.imponibile)} + IVA ${c.iva}%)<br>
            Fatturato ${U.euro(c.fatturato)} · Incassato <b>${U.euro(c.incassato)}</b> · Residuo <b>${U.euro(c.residuo)}</b><br>
            ${E.modalita[c.modalita] || c.modalita} · firmato ${this.dataIt(c.dataFirma)}${c.mcom5 ? ' · M-COM-5 ✓' : ''}
            ${c.credito ? `<br><span class="pag-motivo">${U.euro(c.credito)} pagati senza fattura da chiudere</span>` : ''}</div>
        </div>
        ${c.modalita === 'finanziamento' ? `<div class="box blu" style="margin-bottom:0">
          <div class="tit">Finanziamento ${U.esc(fin.finanziaria || '')}</div>
          <p style="margin:0">Stato: <b>${E.finanziamento[fin.stato] || 'da impostare'}</b>
            ${fin.documenti ? '<br>Documenti mancanti: ' + U.esc(fin.documenti) : ''}</p></div>` : ''}
      </div>

      <h2>Piano delle rate</h2>
      ${c.rate.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Rata</th><th>Quando</th><th>Importo</th><th>Stato</th><th></th></tr></thead><tbody>
        ${c.rate.map(r => `<tr><td>${U.esc(r.descrizione || '')}</td>
          <td>${E.eventi[r.evento] || r.evento}${r.dataEvento ? '<br><small>avvenuto ' + this.dataIt(r.dataEvento) + '</small>' : ''}
            ${r.dataPrevista ? '<br><small>previsto ' + this.dataIt(r.dataPrevista) + '</small>' : ''}</td>
          <td>${U.euro(r.importoCalcolato)}${r.percentuale ? ' <small>(' + r.percentuale + '%)</small>' : ''}</td>
          <td>${this.badge(r.stato)}</td>
          <td style="white-space:nowrap">
            ${r.stato === 'futura' && ['inizio','sal','fine'].includes(r.evento) ?
              `<button class="b piccolo" onclick="Pagamenti.eventoAvvenuto('${id}','${r.id}')">Segna avvenuto</button>` : ''}
            ${r.stato !== 'fatturata' ? `<button class="b piccolo ${r.stato === 'da_fatturare' ? 'primario' : ''}"
              onclick="Pagamenti.modaleFattura('${id}',null,'${r.id}')">Registra fattura</button>` : ''}</td></tr>`).join('')}
      </tbody></table></div>` : '<p class="cap-nota">Nessuna rata: aggiungile da «Modifica».</p>'}

      <h2>Fatture</h2>
      ${fatture.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>N.</th><th>Data</th><th>Importo</th><th>Scadenza</th><th>Pagato</th><th>Stato</th><th></th></tr></thead><tbody>
        ${fatture.map(f => `<tr>
          <td><b>${U.esc(f.numero)}</b></td><td>${this.dataIt(f.data)}</td><td>${U.euro(f.importo)}</td>
          <td>${this.dataIt(f.scadenza)}${f.promessa ? '<br><small>promessa ' + this.dataIt(f.promessa) + '</small>' : ''}</td>
          <td>${U.euro(f.pagato)}${f.saldataIl ? '<br><small>il ' + this.dataIt(f.saldataIl) + '</small>' : ''}</td>
          <td>${this.badge(f.stato)}${f.giorniRitardo ? ' <small>' + f.giorniRitardo + ' gg</small>' : ''}</td>
          <td class="pag-azioni">
            ${f.stato !== 'pagata' ? `
              <button class="b piccolo" onclick="Pagamenti.modalePagamento('${id}','${f.id}')">Pagamento</button>
              <button class="b piccolo" onclick="Pagamenti.modaleSollecito('${f.id}')">Sollecita</button>
              <button class="b piccolo" onclick="Pagamenti.modalePromessa('${f.id}')">Promessa</button>
              <button class="b piccolo" onclick="Pagamenti.contesta('${f.id}', ${!f.contestata})">${f.contestata ? 'Riapri' : 'Contesta'}</button>` : ''}
            <button class="b piccolo fantasma" onclick="Pagamenti.modaleFattura('${id}','${f.id}')">Modifica</button>
            <button class="b piccolo fantasma" onclick="Pagamenti.elimina('fattura','${f.id}')">×</button></td></tr>`).join('')}
      </tbody></table></div>` : '<p class="cap-nota">Nessuna fattura registrata.</p>'}

      <h2>Pagamenti ricevuti</h2>
      ${pag.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Data</th><th>Importo</th><th>Modalità</th><th>Riferimento</th><th>Fattura</th><th></th></tr></thead><tbody>
        ${pag.map(p => `<tr><td>${this.dataIt(p.data)}</td><td>${U.euro(p.importo)}</td>
          <td>${E.modalita[p.modalita] || p.modalita}${p.fonte && p.fonte !== 'manuale' ? ' <small>(' + p.fonte + ')</small>' : ''}</td>
          <td><small>${U.esc(p.riferimento || '')}</small></td>
          <td>${p.fatturaId && this.fattura(p.fatturaId) ? 'n. ' + U.esc(this.fattura(p.fatturaId).numero) : '<small>dalla più vecchia</small>'}</td>
          <td><button class="b piccolo fantasma" onclick="Pagamenti.elimina('pagamento','${p.id}')">×</button></td></tr>`).join('')}
      </tbody></table></div>` : '<p class="cap-nota">Nessun pagamento registrato.</p>'}

      <h2>Solleciti fatti</h2>
      ${sol.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Quando</th><th>Fattura</th><th>Sollecito</th><th>Esito</th></tr></thead><tbody>
        ${sol.map(x => `<tr><td>${U.esc(x.quando.replace('T', ' ').slice(0, 16))}</td>
          <td>${this.fattura(x.fatturaId) ? 'n. ' + U.esc(this.fattura(x.fatturaId).numero) : '—'}</td>
          <td>${x.n}° ${U.esc(x.livello || '')}<br><small>${x.modo === 'automatico' ? '🤖 automatico' : x.modo}</small></td>
          <td><small>${U.esc((x.esiti || []).join(' · '))}${(x.avvisi || []).length ? '<br><span class="pag-motivo">' + U.esc(x.avvisi.join(' · ')) + '</span>' : ''}</small></td>
        </tr>`).join('')}</tbody></table></div>` : '<p class="cap-nota">Nessun sollecito ancora.</p>'}`;
  },

  async eventoAvvenuto(cid, rid){
    const c = this.contratto(cid);
    const data = prompt('Data in cui è avvenuto (AAAA-MM-GG):', U.oggi());
    if(!data) return;
    const voce = this.voceContratto(c);
    voce.rate = voce.rate.map(r => r.id === rid ? Object.assign(r, {dataEvento: data}) : r);
    const r = await API.post('/pagamenti/contratto', {voce});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Rata scattata: ora puoi registrare la fattura', 'ok');
    this.ricarica();
  },

  voceContratto(c){
    const campi = ['id','cliente','destinatario','telefono','email','cantiere','praticaId','imponibile','iva',
                   'dataFirma','modalita','mcom5','finanziamento','note','file','numeroContratto','soggetto',
                   'terminiGiorni','terminiDecorrenza'];
    const v = {};
    campi.forEach(k => { if(c[k] !== undefined) v[k] = c[k]; });
    v.rate = (c.rate || []).map(r => ({id:r.id, descrizione:r.descrizione, percentuale:r.percentuale, importo:r.importo,
      evento:r.evento, dataEvento:r.dataEvento || '', dataPrevista:r.dataPrevista || ''}));
    return v;
  },

  async elimina(tipo, id){
    const cosa = {contratto:'il contratto', fattura:'la fattura', pagamento:'il pagamento'}[tipo];
    if(!confirm('Eliminare ' + cosa + '?')) return;
    const r = await API.post('/pagamenti/' + tipo + '/elimina', {id});
    if(r.errore) return avviso(r.errore, 'err');
    if(tipo === 'contratto') this.scelto = null;
    avviso('Eliminato', 'ok');
    this.ricarica();
  },

  /* ------------------------------------------------------ modale contratto */
  modaleContratto(id){
    const s = this.s, E = s.etichette;
    const c = id ? this.contratto(id) : {modalita:'bonifico', iva:10, rate:[]};
    const fin = c.finanziamento || {};
    this.bozzaRate = (c.rate || []).map(r => Object.assign({}, r));
    this.contrattoFile = c.file || '';
    const nomi = [...new Set([...(STATO.clienti || []).map(x => x.nome), ...s.pratiche.map(p => p.cliente)])].filter(Boolean);
    const opz = (obj, sel) => Object.entries(obj).map(([k, v]) => `<option value="${k}" ${k === sel ? 'selected' : ''}>${U.esc(v)}</option>`).join('');
    modale(`<h3>${id ? 'Modifica il contratto' : 'Nuovo contratto'}</h3>
      <div class="pag-pdf"><label>📄 Leggi dal PDF del contratto
        <input type="file" accept=".pdf,.docx,.txt" onchange="Pagamenti.leggiDocumento('contratto', this)"></label>
        <span class="cap-nota">Gemini compila i campi, tu controlli prima di salvare.</span></div>
      <datalist id="pc-nomi">${nomi.map(n => `<option value="${U.esc(n)}">`).join('')}</datalist>
      ${s.pratiche.length ? `<div class="campo"><label>Pratica dell’archivio (facoltativo)</label>
        <select id="pc-pratica" onchange="Pagamenti.daPratica(this.value)"><option value="">—</option>
        ${s.pratiche.map(p => `<option value="${p.id}" ${p.id === c.praticaId ? 'selected' : ''}>${U.esc(p.cliente)} · ${U.esc(p.palazzo || p.cantiere)}</option>`).join('')}
        </select></div>` : ''}
      <div class="griglia g2">
        <div class="campo"><label>Cliente</label><input id="pc-cliente" list="pc-nomi" value="${U.esc(c.cliente || '')}"></div>
        <div class="campo"><label>A chi scrivere i solleciti</label>
          <input id="pc-destinatario" value="${U.esc(c.destinatario || '')}" placeholder="es. Dott. Rossi (amministratore)"></div>
        <div class="campo"><label>Telefono WhatsApp</label><input id="pc-telefono" value="${U.esc(c.telefono || '')}"></div>
        <div class="campo"><label>Email</label><input id="pc-email" value="${U.esc(c.email || '')}"></div>
      </div>
      <div class="campo"><label>Cantiere</label><input id="pc-cantiere" value="${U.esc(c.cantiere || '')}"></div>
      <div class="griglia g2">
        <div class="campo"><label>Imponibile (€)</label><input id="pc-imponibile" type="number" step="0.01" value="${c.imponibile || ''}"></div>
        <div class="campo"><label>IVA (%)</label><input id="pc-iva" type="number" step="1" value="${c.iva ?? 10}"></div>
        <div class="campo"><label>Data di firma</label><input id="pc-firma" type="date" value="${c.dataFirma || ''}"></div>
        <div class="campo"><label>Inizio lavori previsto</label><input id="pc-inizio" type="date" value="${c.inizioLavori || ''}"
          title="Serve per il controllo dell'acconto 7 giorni prima (mansionario, regola 1)"></div>
        <div class="campo"><label>Modalità di pagamento</label><select id="pc-modalita">${opz(E.modalita, c.modalita)}</select></div>
        <div class="campo"><label>Numero contratto / conferma d’ordine</label><input id="pc-numeroContratto" value="${U.esc(c.numeroContratto || '')}"></div>
        <div class="campo"><label>Chi paga</label><select id="pc-soggetto">${[['amministratore','Amministratore di condominio'],['privato','Privato'],['azienda','Azienda']]
          .map(([k, t]) => `<option value="${k}" ${(c.soggetto || 'amministratore') === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
        <div class="campo"><label>Termini di pagamento (giorni)</label><input id="pc-terminiGiorni" type="number" min="0" max="180"
          value="${c.terminiGiorni ?? ''}" placeholder="${this.s.impostazioni.giorniScadenza}"></div>
        <div class="campo"><label>Decorrenza dei termini</label><select id="pc-terminiDecorrenza">
          <option value="data_fattura" ${c.terminiDecorrenza !== 'fine_mese' ? 'selected' : ''}>dalla data della fattura</option>
          <option value="fine_mese" ${c.terminiDecorrenza === 'fine_mese' ? 'selected' : ''}>fine mese</option></select></div>
      </div>
      <label class="interruttore"><input type="checkbox" id="pc-mcom5" ${c.mcom5 ? 'checked' : ''}><span>Contratto M-COM-5 firmato</span></label>
      <h3 style="margin:16px 0 6px;font-size:15px">Piano delle rate</h3>
      <div class="azioni" style="margin:0 0 6px">
        <button class="b piccolo giallo" onclick="Pagamenti.condizioniMansionario('A')" title="Tabella delle condizioni standard del mansionario, per l'importo inserito">📘 Mansionario: condizione A</button>
        <button class="b piccolo giallo" onclick="Pagamenti.condizioniMansionario('B')">condizione B</button>
        <button class="b piccolo" onclick="Pagamenti.pianoTipo([30,40,30])">30 / 40 / 30</button>
        <button class="b piccolo" onclick="Pagamenti.pianoTipo([50,50])">50 / 50</button>
        <button class="b piccolo" onclick="Pagamenti.pianoTipo([100])">100% alla firma</button>
        <button class="b piccolo" onclick="Pagamenti.aggiungiRata()">+ Rata</button></div>
      <div id="pc-rate">${this.righeRate()}</div>
      <h3 style="margin:16px 0 6px;font-size:15px">Finanziamento (se la modalità è finanziamento)</h3>
      <div class="griglia g2">
        <div class="campo"><label>Finanziaria</label><input id="pc-finanziaria" value="${U.esc(fin.finanziaria || '')}"></div>
        <div class="campo"><label>Stato</label><select id="pc-finstato"><option value="">—</option>${opz(E.finanziamento, fin.stato)}</select></div>
      </div>
      <div class="campo"><label>Documenti mancanti (li chiede il sollecito)</label>
        <input id="pc-documenti" value="${U.esc(fin.documenti || '')}" placeholder="es. busta paga, documento d’identità"></div>
      <div class="campo"><label>Note</label><input id="pc-note" value="${U.esc(c.note || '')}"></div>
      <div class="azioni"><button class="b primario" onclick="Pagamenti.salvaContratto('${id || ''}')">Salva il contratto</button></div>`);
  },

  righeRate(){
    const E = this.s.etichette;
    if(!this.bozzaRate.length) return '<p class="cap-nota">Nessuna rata. Scegli un piano o aggiungi le rate.</p>';
    return this.bozzaRate.map((r, i) => `
      <div class="pag-rata">
        <input value="${U.esc(r.descrizione || '')}" placeholder="Descrizione" onchange="Pagamenti.rataCampo(${i},'descrizione',this.value)">
        <input type="number" step="0.1" value="${r.percentuale || ''}" placeholder="%" title="Percentuale" onchange="Pagamenti.rataCampo(${i},'percentuale',Number(this.value))">
        <input type="number" step="0.01" value="${r.importo || ''}" placeholder="o importo €" title="Importo fisso (vince sulla %)" onchange="Pagamenti.rataCampo(${i},'importo',Number(this.value))">
        <select onchange="Pagamenti.rataCampo(${i},'evento',this.value)">
          ${Object.entries(E.eventi).map(([k, v]) => `<option value="${k}" ${k === r.evento ? 'selected' : ''}>${v}</option>`).join('')}</select>
        <input type="date" value="${r.dataPrevista || ''}" title="Data prevista" onchange="Pagamenti.rataCampo(${i},'dataPrevista',this.value)">
        <button class="b fantasma piccolo" onclick="Pagamenti.togliRata(${i})">×</button>
      </div>`).join('');
  },
  ridisegnaRate(){ document.getElementById('pc-rate').innerHTML = this.righeRate(); },
  rataCampo(i, campo, v){ this.bozzaRate[i][campo] = v; },
  aggiungiRata(){ this.bozzaRate.push({descrizione:'', percentuale:0, evento:'sal'}); this.ridisegnaRate(); },
  togliRata(i){ this.bozzaRate.splice(i, 1); this.ridisegnaRate(); },
  pianoTipo(perc){
    const nomi = {1:['Unica soluzione'], 2:['Acconto alla firma','Saldo a fine lavori'], 3:['Acconto alla firma','SAL','Saldo a fine lavori']}[perc.length];
    const eventi = {1:['firma'], 2:['firma','fine'], 3:['firma','sal','fine']}[perc.length];
    this.bozzaRate = perc.map((p, i) => ({descrizione: nomi[i], percentuale: p, evento: eventi[i]}));
    this.ridisegnaRate();
  },
  daPratica(id){
    const p = this.s.pratiche.find(x => x.id === id);
    if(!p) return;
    const imposta = (el, v) => { const e = document.getElementById(el); if(e && !e.value && v) e.value = v; };
    imposta('pc-cliente', p.cliente); imposta('pc-cantiere', p.palazzo ? p.palazzo + ' — ' + p.cantiere : p.cantiere);
    imposta('pc-imponibile', p.importo);
  },

  async salvaContratto(id){
    const v = k => (document.getElementById(k) || {}).value || '';
    const voce = {cliente: v('pc-cliente').trim(), destinatario: v('pc-destinatario').trim(), telefono: v('pc-telefono').trim(),
      email: v('pc-email').trim(), cantiere: v('pc-cantiere').trim(), praticaId: v('pc-pratica'),
      imponibile: Number(v('pc-imponibile')), iva: Number(v('pc-iva')), dataFirma: v('pc-firma'),
      modalita: v('pc-modalita'), mcom5: document.getElementById('pc-mcom5').checked, note: v('pc-note'),
      numeroContratto: v('pc-numeroContratto').trim(), soggetto: v('pc-soggetto'),
      terminiGiorni: v('pc-terminiGiorni') === '' ? '' : Number(v('pc-terminiGiorni')), terminiDecorrenza: v('pc-terminiDecorrenza'),
      file: this.contrattoFile || '',
      finanziamento: {finanziaria: v('pc-finanziaria').trim(), stato: v('pc-finstato'), documenti: v('pc-documenti').trim(),
        aggiornato: (() => { const f0 = (id && (this.contratto(id) || {}).finanziamento) || {};
          return f0.stato === v('pc-finstato') && f0.aggiornato ? f0.aggiornato : U.oggi(); })()},
      inizioLavori: v('pc-inizio'), rate: this.bozzaRate};
    if(id) voce.id = id;
    const r = await API.post('/pagamenti/contratto', {voce});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso('Contratto salvato', 'ok');
    if(this.fatturaSospesa){ const p = this.fatturaSospesa; this.fatturaSospesa = null; this.s = await API.get('/pagamenti');
      return this.apriFatturaProposta(r.voce.id, p); }
    this.apri(r.voce.id);
  },

  /* --------------------------------------------------- lettura documenti */
  leggiFile(input, comeTesto){
    return new Promise((ok, ko) => {
      const f = input.files && input.files[0];
      if(!f) return ko(new Error('Nessun file'));
      const r = new FileReader();
      r.onload = () => ok({nome: f.name, dati: r.result});
      r.onerror = () => ko(r.error);
      comeTesto ? r.readAsText(f) : r.readAsDataURL(f);
    });
  },

  async leggiDocumento(tipo, input){
    let file;
    try { file = await this.leggiFile(input); } catch(e){ return; }
    avviso('Leggo il documento…');
    const r = await API.post('/pagamenti/leggi-documento', {tipo, nome: file.nome, base64: file.dati});
    if(r.errore) return avviso(r.errore, 'err');
    const p = r.proposta || {};
    const metti = (id, val) => { const e = document.getElementById(id); if(e && val !== null && val !== undefined && val !== '') e.value = val; };
    if(tipo === 'contratto'){
      this.contrattoFile = r.file;
      ['cliente','destinatario','telefono','email','cantiere','imponibile','iva'].forEach(k => metti('pc-' + k, p[k]));
      metti('pc-firma', p.dataFirma);
      metti('pc-numeroContratto', p.numeroContratto); metti('pc-terminiGiorni', p.terminiGiorni);
      if(['amministratore','privato','azienda'].includes(p.soggetto)) metti('pc-soggetto', p.soggetto);
      if(['data_fattura','fine_mese'].includes(p.terminiDecorrenza)) metti('pc-terminiDecorrenza', p.terminiDecorrenza);
      if(p.modalita && this.s.etichette.modalita[p.modalita]) metti('pc-modalita', p.modalita);
      if(Array.isArray(p.rate) && p.rate.length){
        this.bozzaRate = p.rate.map(x => ({descrizione: x.descrizione || '', percentuale: Number(x.percentuale) || 0,
          importo: Number(x.importo) || 0, evento: this.s.etichette.eventi[x.evento] ? x.evento : 'sal'}));
        this.ridisegnaRate();
      }
    } else {
      this.fatturaFile = r.file;
      ['numero','data','importo','scadenza'].forEach(k => metti('pf-' + k, p[k]));
      metti('pf-rif', p.riferimentoContratto); metti('pf-tg', p.terminiGiorni);
      if(['data_fattura','fine_mese'].includes(p.terminiDecorrenza)) metti('pf-td', p.terminiDecorrenza);
      if(p.scadenzaCalcolata) avviso('Scadenza calcolata dai termini scritti in fattura', 'ok');
    }
    avviso('Campi compilati dal documento: controllali prima di salvare', 'ok');
  },

  /* ------------------------------------------------------- modale fattura */
  modaleFattura(cid, fid, rataId){
    const c = this.contratto(cid), f = fid ? this.fattura(fid) : null;
    const rata = (c.rate || []).find(r => r.id === (f ? f.rataId : rataId));
    const oggi = U.oggi();
    this.fatturaFile = f ? (f.file || '') : '';
    modale(`<h3>${f ? 'Modifica la fattura' : 'Registra una fattura'} — ${U.esc(c.cliente)}</h3>
      <div class="pag-pdf"><label>📄 Leggi dal PDF della fattura
        <input type="file" accept=".pdf,.docx,.txt" onchange="Pagamenti.leggiDocumento('fattura', this)"></label></div>
      <div class="griglia g2">
        <div class="campo"><label>Numero</label><input id="pf-numero" value="${U.esc(f ? f.numero : '')}"></div>
        <div class="campo"><label>Rata del piano</label><select id="pf-rata"><option value="">— nessuna —</option>
          ${(c.rate || []).map(r => `<option value="${r.id}" ${rata && rata.id === r.id ? 'selected' : ''}>${U.esc(r.descrizione || r.evento)} · ${U.euro(r.importoCalcolato)}</option>`).join('')}</select></div>
        <div class="campo"><label>Data</label><input id="pf-data" type="date" value="${f ? f.data : oggi}" onchange="Pagamenti.scadenzaAuto()"></div>
        <div class="campo"><label>Scadenza</label><input id="pf-scadenza" type="date" value="${f ? f.scadenza : this.piuGiorni(oggi, this.s.impostazioni.giorniScadenza)}"></div>
        <div class="campo"><label>Importo totale (IVA inclusa)</label>
          <input id="pf-importo" type="number" step="0.01" value="${f ? f.importo : (rata ? rata.importoCalcolato : '')}"></div>
        <div class="campo"><label>Riferimento al contratto (come in fattura)</label>
          <input id="pf-rif" value="${U.esc(f ? (f.riferimentoContratto || '') : (c.numeroContratto ? 'contratto n. ' + c.numeroContratto : ''))}"></div>
        <div class="campo"><label>Termini: giorni · decorrenza</label><div class="pf-termini">
          <input id="pf-tg" type="number" min="0" max="180" onchange="Pagamenti.scadenzaAuto()"
            value="${f && f.terminiGiorni !== undefined && f.terminiGiorni !== '' ? f.terminiGiorni : (c.terminiGiorni !== undefined && c.terminiGiorni !== '' ? c.terminiGiorni : this.s.impostazioni.giorniScadenza)}">
          <select id="pf-td" onchange="Pagamenti.scadenzaAuto()">
            <option value="data_fattura" ${((f && f.terminiDecorrenza) || c.terminiDecorrenza) !== 'fine_mese' ? 'selected' : ''}>data fattura</option>
            <option value="fine_mese" ${((f && f.terminiDecorrenza) || c.terminiDecorrenza) === 'fine_mese' ? 'selected' : ''}>fine mese</option></select></div></div>
      </div>
      <p class="cl-origine">La scadenza si calcola dai termini: il primo messaggio al cliente riporta fattura, contratto, termini, modalità e scadenza.</p>
      <div class="azioni"><button class="b primario" onclick="Pagamenti.salvaFattura('${cid}','${fid || ''}')">Salva la fattura</button></div>`);
    if(!f) this.scadenzaAuto();
  },
  piuGiorni(data, n){ const d = new Date(data + 'T12:00:00'); d.setDate(d.getDate() + Number(n || 0)); return d.toISOString().slice(0, 10); },
  scadenzaAuto(){
    const d = document.getElementById('pf-data').value;
    const tg = document.getElementById('pf-tg'), td = document.getElementById('pf-td');
    const giorni = tg && tg.value !== '' ? Number(tg.value) : this.s.impostazioni.giorniScadenza;
    if(!d) return;
    let s = this.piuGiorni(d, giorni);
    if(td && td.value === 'fine_mese'){ const x = new Date(s + 'T12:00:00'); s = new Date(x.getFullYear(), x.getMonth() + 1, 0, 12).toISOString().slice(0, 10); }
    document.getElementById('pf-scadenza').value = s;
  },
  async salvaFattura(cid, fid){
    const v = k => document.getElementById(k).value;
    const voce = {contrattoId: cid, numero: v('pf-numero').trim(), rataId: v('pf-rata'), data: v('pf-data'),
                  scadenza: v('pf-scadenza'), importo: Number(v('pf-importo')), file: this.fatturaFile || '',
                  riferimentoContratto: v('pf-rif').trim(), terminiGiorni: v('pf-tg') === '' ? '' : Number(v('pf-tg')),
                  terminiDecorrenza: v('pf-td')};
    if(fid) voce.id = fid;
    const r = await API.post('/pagamenti/fattura', {voce});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Fattura salvata', 'ok'); this.apri(cid);
  },

  /* ----------------------------------------------------- modale pagamento */
  modalePagamento(cid, fid, pre){
    pre = pre || {};
    const c = this.contratto(cid), E = this.s.etichette;
    const aperte = this.s.fatture.filter(f => f.contrattoId === cid && f.stato !== 'pagata');
    const f = fid ? this.fattura(fid) : null;
    this.pagamentoPre = pre;
    modale(`<h3>Registra un pagamento — ${U.esc(c.cliente)}</h3>
      ${pre.descrizione ? `<p class="cap-nota">Dal movimento: ${U.esc(pre.descrizione)}</p>` : ''}
      <div class="griglia g2">
        <div class="campo"><label>Data</label><input id="pp-data" type="date" value="${pre.data || U.oggi()}"></div>
        <div class="campo"><label>Importo (€)</label><input id="pp-importo" type="number" step="0.01" value="${pre.importo || (f ? f.residuo : '')}"></div>
        <div class="campo"><label>Modalità</label><select id="pp-modalita">
          ${Object.entries(E.modalita).map(([k, v]) => `<option value="${k}" ${k === (pre.modalita || c.modalita) ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
        <div class="campo"><label>Fattura</label><select id="pp-fattura"><option value="">dalla più vecchia aperta</option>
          ${aperte.map(x => `<option value="${x.id}" ${x.id === fid ? 'selected' : ''}>n. ${U.esc(x.numero)} · ${U.euro(x.residuo)}</option>`).join('')}</select></div>
      </div>
      <div class="campo"><label>Riferimento (CRO/TRN, n. assegno…)</label><input id="pp-rif" value="${U.esc(pre.riferimento || '')}"></div>
      <div class="azioni"><button class="b primario" onclick="Pagamenti.salvaPagamento('${cid}')">Registra</button></div>`);
  },
  async salvaPagamento(cid){
    const v = k => document.getElementById(k).value;
    const pre = this.pagamentoPre || {};
    const voce = {contrattoId: cid, data: v('pp-data'), importo: Number(v('pp-importo')), modalita: v('pp-modalita'),
                  fatturaId: v('pp-fattura') || null, riferimento: v('pp-rif').trim(), fonte: pre.fonte || 'manuale'};
    if(pre.chiave) voce.chiave = pre.chiave;
    const r = await API.post('/pagamenti/pagamento', {voce});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Pagamento registrato', 'ok');
    if(pre.chiave && this.movimenti) this.movimenti = this.movimenti.filter(m => m.chiave !== pre.chiave);
    pre.chiave || vistaCorrente === 'agenda' ? this.ricarica() : this.apri(cid);
  },

  /* ------------------------------------------------ promessa, contestazione */
  modalePromessa(fid){
    const f = this.fattura(fid);
    modale(`<h3>Promessa di pagamento — fattura n. ${U.esc(f.numero)}</h3>
      <p class="cap-nota">Fino a quella data i solleciti si fermano, poi ripartono da soli.</p>
      <div class="campo"><label>Il cliente ha promesso di pagare entro</label><input id="pr-data" type="date" value="${f.promessa || ''}"></div>
      <div class="campo"><label>Nota</label><input id="pr-nota" value="${U.esc(f.notaPromessa || '')}" placeholder="es. al telefono, dopo l’assemblea"></div>
      <div class="azioni"><button class="b primario" onclick="Pagamenti.salvaPromessa('${fid}')">Salva</button>
        ${f.promessa ? `<button class="b" onclick="document.getElementById('pr-data').value='';Pagamenti.salvaPromessa('${fid}')">Togli la promessa</button>` : ''}</div>`);
  },
  async salvaPromessa(fid){
    const r = await API.post('/pagamenti/fattura/segna', {id: fid, promessa: document.getElementById('pr-data').value,
                                                         nota: document.getElementById('pr-nota').value});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Salvato', 'ok'); this.ricarica();
  },
  async contesta(fid, si){
    const nota = si ? prompt('Perché la contesta? (i solleciti si fermano)') : '';
    if(si && nota === null) return;
    const r = await API.post('/pagamenti/fattura/segna', {id: fid, contestata: si, nota});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(si ? 'Fattura contestata: solleciti fermi' : 'Fattura riaperta', 'ok'); this.ricarica();
  },

  /* ------------------------------------------------------ modale sollecito */
  async modaleSollecito(fid){
    let x = this.s.solleciti.find(s => s.fatturaId === fid);
    if(!x){
      x = await API.post('/pagamenti/sollecito/anteprima', {fatturaId: fid});
      if(x.errore) return avviso(x.errore, 'err');
    }
    this.sollecito = x;
    const cifre = (x.telefono || '').replace(/\D/g, '');
    const wa = cifre ? (cifre.length === 10 && cifre[0] === '3' ? '39' + cifre : cifre) : '';
    modale(`<h3>${x.n}° sollecito · ${U.esc(x.livello)} — ${U.esc(x.cliente)}</h3>
      <p class="cap-nota">Fattura n. ${U.esc(x.numero)} · ${U.euro(x.residuo)} ·
        ${x.giorniRitardo ? x.giorniRitardo + ' giorni di ritardo' : 'non ancora scaduta'} · 📱 ${U.esc(x.telefono || '—')} · ✉️ ${U.esc(x.email || '—')}</p>
      ${x.blocco ? `<div class="box rosso" style="margin:8px 0"><div class="tit">Di solito qui si aspetta</div><p style="margin:0">${U.esc(x.blocco)}</p></div>` : ''}
      <div class="campo"><label>Oggetto della mail</label><input id="ps-oggetto" value="${U.esc(x.oggetto)}"></div>
      <div class="campo"><label>Testo (lo puoi modificare)</label>
        <textarea id="ps-testo" style="width:100%;min-height:140px;font-size:14px;padding:10px;border-radius:8px">${U.esc(x.testo)}</textarea></div>
      <div class="azioni">
        <button class="b primario" ${this.s.waAttivo && cifre ? '' : 'disabled title="Ponte WhatsApp spento o telefono mancante"'}
          onclick="Pagamenti.inviaSollecito('whatsapp','invia')">Invia WhatsApp</button>
        <button class="b primario" ${x.email ? '' : 'disabled'} onclick="Pagamenti.inviaSollecito('email','invia')">Invia mail</button>
        <button class="b" ${x.email ? '' : 'disabled'} onclick="Pagamenti.inviaSollecito('email','bozza')">Bozza in Gmail</button>
        ${wa ? `<a class="b" target="_blank" rel="noopener" href="#" onclick="this.href='https://wa.me/${wa}?text='+encodeURIComponent(document.getElementById('ps-testo').value)">Apri in WhatsApp</a>` : ''}
        <button class="b fantasma" onclick="Pagamenti.inviaSollecito('${x.canale}','segna')">Segna come fatto a mano</button>
      </div>`);
  },
  async inviaSollecito(canale, modo){
    const x = this.sollecito;
    const testo = document.getElementById('ps-testo').value, oggetto = document.getElementById('ps-oggetto').value;
    if(modo === 'invia' && !confirm('Inviare adesso il sollecito via ' + canale + ' a ' + x.cliente + '?')) return;
    const r = await API.post('/pagamenti/sollecito', {fatturaId: x.fatturaId, canale, modo, testo, oggetto, livello: x.livello});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso(r.esiti.join(' · ') + (r.avvisi.length ? ' — ' + r.avvisi.join(' · ') : ''), r.avvisi.length ? 'err' : 'ok');
    this.ricarica();
  },

  /* -------------------------------------------------------------- incassi */
  corpoIncassi(){
    return `
      <p style="color:var(--tenue);font-size:14px;margin-top:0">Gli accrediti arrivano dalle mail di
        bonifico o dall’estratto conto (CSV esportato dall’home banking). Il sistema propone la fattura
        giusta, tu registri: niente entra da solo.</p>
      <div class="azioni" style="margin-top:0">
        <button class="b giallo" id="pag-gmail" onclick="Pagamenti.cercaGmail()">Cerca bonifici in Gmail (45 giorni)</button>
        <label class="b">Importa estratto conto CSV
          <input type="file" accept=".csv,.txt" style="display:none" onchange="Pagamenti.importaCsv(this)"></label>
      </div>
      <div id="pag-movimenti">${this.movimenti ? this.corpoMovimenti() : ''}</div>`;
  },
  async cercaGmail(){
    const b = document.getElementById('pag-gmail');
    b.disabled = true; b.innerHTML = '<span class="filo"></span> Leggo Gmail…';
    const r = await API.post('/pagamenti/bonifici/gmail', {});
    b.disabled = false; b.textContent = 'Cerca bonifici in Gmail (45 giorni)';
    if(r.errore) return avviso(r.errore, 'err');
    this.movimenti = r.movimenti;
    document.getElementById('pag-movimenti').innerHTML = this.corpoMovimenti();
    avviso(r.letti + ' mail lette, ' + r.movimenti.length + ' accrediti trovati', 'ok');
  },
  async importaCsv(input){
    let file;
    try { file = await this.leggiFile(input, true); } catch(e){ return; }
    const r = await API.post('/pagamenti/bonifici/csv', {testo: file.dati});
    if(r.errore) return avviso(r.errore, 'err');
    this.movimenti = r.movimenti;
    document.getElementById('pag-movimenti').innerHTML = this.corpoMovimenti();
    avviso(r.letti + ' accrediti nel file', 'ok');
  },
  corpoMovimenti(){
    if(!this.movimenti.length) return '<div class="vuoto-msg">Nessun accredito da abbinare.</div>';
    return `<div class="tab-scroll"><table class="tabdati"><thead><tr>
      <th>Data</th><th>Importo</th><th>Descrizione</th><th>Fattura proposta</th><th></th></tr></thead><tbody>
      ${this.movimenti.map((m, i) => `<tr>
        <td>${this.dataIt(m.data)}</td><td><b>${U.euro(m.importo)}</b></td>
        <td><small>${U.esc(m.descrizione)}</small>${m.giaRegistrato ? '<br><span class="pag-badge giallo">forse già registrato</span>' : ''}</td>
        <td>${m.candidati.length ? `<select id="mv-${i}">${m.candidati.map(c =>
            `<option value="${c.fatturaId}">${U.esc(c.cliente)} · n. ${U.esc(c.numero)} · ${U.euro(c.residuo)} (${c.motivi.join(', ')})</option>`).join('')}</select>`
          : '<small class="pag-motivo">nessuna fattura somigliante</small>'}</td>
        <td style="white-space:nowrap">${m.candidati.length ? `<button class="b piccolo primario" onclick="Pagamenti.registraMovimento(${i})">Registra</button>` : ''}
          <button class="b piccolo fantasma" onclick="Pagamenti.ignora(${i})">Ignora</button></td></tr>`).join('')}
    </tbody></table></div>`;
  },
  registraMovimento(i){
    const m = this.movimenti[i], fid = document.getElementById('mv-' + i).value;
    const f = this.fattura(fid);
    this.modalePagamento(f.contrattoId, fid, {data: m.data, importo: m.importo, riferimento: m.descrizione.slice(0, 120),
      descrizione: m.descrizione, fonte: m.fonte, chiave: m.chiave, modalita: 'bonifico'});
  },
  async ignora(i){
    const m = this.movimenti[i];
    await API.post('/pagamenti/bonifici/ignora', {chiave: m.chiave});
    this.movimenti.splice(i, 1);
    document.getElementById('pag-movimenti').innerHTML = this.corpoMovimenti();
  },

  /* --------------------------------------------------------- impostazioni */
  corpoImpostazioni(errori){
    const imp = this.bozzaImp || JSON.parse(JSON.stringify(this.s.impostazioni));
    this.bozzaImp = imp;
    const seg = this.s.etichette.segnaposto.map(x => '{' + x + '}').join(' ');
    return `
      ${errori && errori.length ? `<div class="box rosso"><div class="tit">Da correggere</div><ul style="margin:0">
        ${errori.map(e => '<li>' + U.esc(e) + '</li>').join('')}</ul></div>` : ''}
      <div class="box ${imp.automatico ? 'giallo' : 'blu'}" style="margin-top:0">
        <label class="interruttore"><input type="checkbox" ${imp.automatico ? 'checked' : ''}
          onchange="Pagamenti.impCampo('automatico', this.checked, this)"><span><b>Invii automatici</b> — interruttore generale</span></label>
        <p class="cap-nota" style="margin:6px 0 0">Acceso: i livelli in «automatico» partono da soli (ogni 15 minuti si controlla),
          solo in orario d’ufficio e mai in ferie (impostazioni in Comunicazioni), al massimo un messaggio per contratto
          ogni ${imp.pausaOre} ore. Spento: tutto resta da inviare a mano.</p>
      </div>
      <div class="griglia g2">
        <div class="scheda">
          <h3 class="pag-h3">Coordinate nei testi</h3>
          <div class="campo"><label>IBAN</label><input class="mono" value="${U.esc(imp.iban)}" onchange="Pagamenti.impCampo('iban', this.value)"></div>
          <div class="campo"><label>Intestatario</label><input value="${U.esc(imp.intestatario)}" onchange="Pagamenti.impCampo('intestatario', this.value)"></div>
          <p class="cap-nota">L’IBAN nei solleciti viene solo da qui: copialo dai documenti ufficiali dell’azienda.</p>
        </div>
        <div class="scheda">
          <h3 class="pag-h3">Ritmo</h3>
          <div class="griglia g2">
            <div class="campo"><label>Scadenza fatture (gg)</label><input type="number" value="${imp.giorniScadenza}" onchange="Pagamenti.impCampo('giorniScadenza', Number(this.value))"></div>
            <div class="campo"><label>Pausa fra due solleciti (ore)</label><input type="number" value="${imp.pausaOre}" onchange="Pagamenti.impCampo('pausaOre', Number(this.value))"></div>
            <div class="campo"><label>Dopo l’ultimo livello, ripeti ogni (gg)</label><input type="number" value="${imp.ripeti.ogniGiorni}" onchange="Pagamenti.impRipeti('ogniGiorni', Number(this.value))"></div>
            <div class="campo"><label>Massimo solleciti per fattura</label><input type="number" value="${imp.ripeti.massimo}" onchange="Pagamenti.impRipeti('massimo', Number(this.value))"></div>
            <div class="campo"><label>Stop dopo un pagamento (gg)</label><input type="number" value="${imp.bloccoPagamentoGiorni}" onchange="Pagamenti.impCampo('bloccoPagamentoGiorni', Number(this.value))"></div>
            <div class="campo"><label>Soglia contanti (€)</label><input type="number" value="${imp.sogliaContanti}" onchange="Pagamenti.impCampo('sogliaContanti', Number(this.value))"></div>
          </div>
        </div>
      </div>
      <h2>La scala dei solleciti</h2>
      <div class="box blu"><b>Scala del mansionario</b>: promemoria cortesi prima della scadenza, poi «le sarà sfuggito» con la nuova data,
        la proposta di rinegoziazione (unica soluzione entro 30 giorni dalla scadenza originale), le tre mail «Rilevazione insolvenza»
        e il preavviso di messa in mora a 7 giorni. Più passa il tempo, più il tono è pressante. Puoi cambiare giorni, canali e testi.
        <div class="azioni" style="margin-top:6px"><button class="b giallo" onclick="Pagamenti.usaScalaMansionario()">📘 Usa la scala del mansionario</button></div>
        <small>Gli avvisi interni a 25, 30 e 60 giorni (ufficio crediti, compenso) compaiono da soli in Agenda e nel calendario dei pagamenti.</small></div>
      <p class="cap-nota">Giorni rispetto alla scadenza (negativo = prima). Segnaposto: <code>${seg}</code></p>
      ${imp.livelli.map((l, i) => `<div class="scheda pag-livello">
        <div class="pag-livello-testa">
          <input value="${U.esc(l.nome)}" onchange="Pagamenti.livCampo(${i},'nome',this.value)" style="font-weight:600">
          <select title="Tono: da cortese a messa in mora" onchange="Pagamenti.livCampo(${i},'tono',this.value)">
            <option value="">tono —</option>${Object.entries(this.s.toni || {}).map(([k, t]) => `<option value="${k}" ${l.tono === k ? 'selected' : ''}>${t}</option>`).join('')}</select>
          <label>giorni <input type="number" value="${l.giorni}" style="width:70px" onchange="Pagamenti.livCampo(${i},'giorni',Number(this.value))"></label>
          <select onchange="Pagamenti.livCampo(${i},'canale',this.value)">
            ${['whatsapp','email','entrambi'].map(c => `<option ${c === l.canale ? 'selected' : ''}>${c}</option>`).join('')}</select>
          <select onchange="Pagamenti.livCampo(${i},'modo',this.value)">
            <option value="bozza" ${l.modo === 'bozza' ? 'selected' : ''}>✍️ solo bozza</option>
            <option value="automatico" ${l.modo === 'automatico' ? 'selected' : ''}>🤖 invio automatico</option></select>
          <button class="b fantasma piccolo" onclick="Pagamenti.togliLivello(${i})">×</button>
        </div>
        <input value="${U.esc(l.oggetto || '')}" placeholder="Oggetto della mail" onchange="Pagamenti.livCampo(${i},'oggetto',this.value)" style="width:100%;margin:6px 0">
        <textarea onchange="Pagamenti.livCampo(${i},'testo',this.value)">${U.esc(l.testo)}</textarea>
      </div>`).join('')}
      <button class="b piccolo" onclick="Pagamenti.aggiungiLivello()">+ Livello</button>
      <h2>Ricevuta: ringraziamento per il pagamento</h2>
      <p class="cap-nota">Parte per ogni pagamento registrato (acconti compresi). <code>{recap}</code> aggiunge il riepilogo:
        cosa resta della fattura, la prossima scadenza e quanto resta sul lavoro. Altri segnaposto: <code>{nome} {importo} {data} {rif}</code></p>
      <textarea class="pag-testo-fin" onchange="Pagamenti.impCampo('testoRicevuta', this.value)">${U.esc(imp.testoRicevuta || '')}</textarea>
      <h2>Testo per i finanziamenti con documenti mancanti</h2>
      <textarea class="pag-testo-fin" onchange="Pagamenti.impCampo('testoFinanziamento', this.value)">${U.esc(imp.testoFinanziamento)}</textarea>
      <div class="azioni">
        <button class="b primario" onclick="Pagamenti.salvaImpostazioni()">Salva le impostazioni</button>
        <button class="b" onclick="Pagamenti.bozzaImp=null;Pagamenti.ricarica()">Annulla le modifiche</button>
      </div>`;
  },
  impCampo(k, v, el){
    if(k === 'automatico' && v && !confirm('Accendere gli invii automatici? Partiranno da soli i livelli messi in «invio automatico».')){
      if(el) el.checked = false;
      return;
    }
    this.bozzaImp[k] = v;
  },
  impRipeti(k, v){ this.bozzaImp.ripeti[k] = v; },
  livCampo(i, k, v){ this.bozzaImp.livelli[i][k] = v; },
  ridisegnaImp(errori){ document.getElementById('pag-corpo').innerHTML = this.corpoImpostazioni(errori); },
  aggiungiLivello(){
    const ultimo = this.bozzaImp.livelli[this.bozzaImp.livelli.length - 1] || {};
    this.bozzaImp.livelli.push(Object.assign({}, ultimo, {id: 'l' + Date.now().toString(36), nome: 'Nuovo livello',
      giorni: (Number(ultimo.giorni) || 0) + 7, modo: 'bozza'}));
    this.ridisegnaImp();
  },
  usaScalaMansionario(){
    if(!confirm('Sostituire la scala attuale con quella del mansionario (8 livelli)? Le modifiche diventano definitive solo con «Salva».')) return;
    this.bozzaImp.livelli = JSON.parse(JSON.stringify(this.s.livelliMansionario));
    if(!/\{recap\}/.test(this.bozzaImp.testoRicevuta || ''))
      this.bozzaImp.testoRicevuta = 'Buongiorno {nome}, ho ricevuto il pagamento di {importo} del {data}{rif}. Grazie per la puntualità e la precisione!\n{recap}\nResto a disposizione per qualsiasi cosa.';
    this.ridisegnaImp(); avviso('Scala del mansionario caricata: controlla e salva', 'ok');
  },
  togliLivello(i){ if(confirm('Togliere questo livello?')){ this.bozzaImp.livelli.splice(i, 1); this.ridisegnaImp(); } },
  async salvaImpostazioni(){
    const r = await API.post('/pagamenti/impostazioni', {impostazioni: this.bozzaImp});
    if(r.errore){ this.ridisegnaImp(r.errori); return avviso('Impostazioni non salvate', 'err'); }
    this.bozzaImp = null;
    avviso('Impostazioni salvate', 'ok');
    this.ricarica();
  },

  /* ---------------------------------------------- v1.136.0 — condizioni del mansionario */
  condizioniMansionario(quale){
    const imp = Number((document.getElementById('pc-imponibile') || {}).value || 0);
    if(!imp) return avviso('Inserisci prima l’imponibile: le condizioni dipendono dall’importo', 'err');
    const fascia = (this.s.condizioniMansionario || []).find(f => imp >= f.da && (f.a === null || imp <= f.a));
    const piano = fascia && fascia[quale];
    if(!piano || !piano.length) return avviso('Per questo importo il mansionario non prevede la condizione ' + quale, 'err');
    this.bozzaRate = piano.map(([descrizione, percentuale, evento]) => ({descrizione, percentuale, evento}));
    this.ridisegnaRate();
    avviso('Condizione ' + quale + ' del mansionario (da verificare con l’RA). Nella conferma d’ordine scrivila così, senza diciture generiche', 'ok');
  },

  /* ---------------------------------------------- v1.136.0 — fattura da documento (bozza) */
  async fatturaDaDocumento(input){
    let file;
    try { file = await this.leggiFile(input); } catch(e){ return; }
    avviso('Leggo la fattura…');
    const r = await API.post('/pagamenti/leggi-documento', {tipo:'fattura', nome:file.nome, base64:file.dati});
    input.value = '';
    if(r.errore) return avviso(r.errore, 'err');
    const p = Object.assign({}, r.proposta || {}, {file:r.file});
    const norm = t => String(t || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    const parole = norm(p.cliente + ' ' + p.cantiere).split(' ').filter(w => w.length > 3);
    const punteggio = c => parole.filter(w => norm(c.cliente + ' ' + c.cantiere + ' ' + c.numeroContratto).includes(w)).length;
    const cand = this.s.contratti.map(c => [punteggio(c), c]).filter(([n]) => n > 0).sort((a, b) => b[0] - a[0]);
    this.propostaFattura = p;
    modale(`<h3>📄 Bozza fattura dal documento</h3>
      <div class="box blu">n. <b>${U.esc(p.numero || '?')}</b> del ${U.data(p.data || '')} · <b>${U.euro(p.importo || 0)}</b>
        · scadenza ${p.scadenza ? U.data(p.scadenza) : '—'}<br>${U.esc(p.cliente || '')} · ${U.esc(p.cantiere || '')}
        ${p.riferimentoContratto ? '<br>' + U.esc(p.riferimentoContratto) : ''}</div>
      <p>A quale lavoro appartiene?</p>
      <div class="campo"><select id="pd-contratto" size="6" style="width:100%">
        ${(cand.length ? cand.map(x => x[1]) : this.s.contratti).map((c, i) => `<option value="${c.id}" ${i === 0 && cand.length ? 'selected' : ''}>${U.esc(c.cliente)} · ${U.esc(c.cantiere || '')} ${c.numeroContratto ? '· n. ' + U.esc(c.numeroContratto) : ''}</option>`).join('')}
      </select></div>
      <div class="azioni">
        <button class="b primario" onclick="const v=document.getElementById('pd-contratto').value; if(!v) return avviso('Scegli un lavoro o creane uno','err'); Pagamenti.apriFatturaProposta(v, Pagamenti.propostaFattura)">Continua con questo lavoro</button>
        <button class="b giallo" onclick="Pagamenti.contrattoDaFattura()">+ Nuovo lavoro da questa fattura</button></div>
      <p class="cl-origine">Niente viene salvato finché non confermi nella finestra della fattura.</p>`);
  },
  contrattoDaFattura(){
    const p = this.propostaFattura;
    this.fatturaSospesa = p;
    this.modaleContratto();
    const metti = (id, v) => { const e = document.getElementById(id); if(e && v) e.value = v; };
    metti('pc-cliente', p.cliente); metti('pc-cantiere', p.cantiere); metti('pc-imponibile', p.imponibile);
    metti('pc-iva', p.iva); metti('pc-terminiGiorni', p.terminiGiorni);
    avviso('Completa il lavoro e salvalo: poi si apre la fattura già compilata', 'ok');
  },
  apriFatturaProposta(cid, p){
    this.modaleFattura(cid);
    const metti = (id, v) => { const e = document.getElementById(id); if(e && v !== null && v !== undefined && v !== '') e.value = v; };
    ['numero','data','importo','scadenza'].forEach(k => metti('pf-' + k, p[k]));
    metti('pf-rif', p.riferimentoContratto); metti('pf-tg', p.terminiGiorni);
    if(['data_fattura','fine_mese'].includes(p.terminiDecorrenza)) metti('pf-td', p.terminiDecorrenza);
    this.fatturaFile = p.file || '';
    if(!p.scadenza) this.scadenzaAuto();
    avviso('Bozza compilata dal documento: controlla e salva', 'ok');
  },

  /* ---------------------------------------------- v1.136.0 — calendario dei pagamenti */
  calMese:null, calFiltro:'',
  CAL_TIPI:{acconto:['🟦','Acconto'], sal:['🟪','SAL'], saldo:['🟩','Saldo / fine lavori'], fattura:['⬜','Fattura'],
    prevista:['🟢','Rata prevista'], rinegoziazione:['🟧','Rinegoziazione'], comunicazione:['✉️','Comunicazione'],
    controllo:['🔎','Controllo acconto'], interno:['⏳','Ufficio crediti fra 5 gg'], ufficio_crediti:['⚫','Ufficio crediti'],
    compenso:['⛔','Compenso a rischio'], pagata:['✅','Pagata'], finanziamento:['💳','Finanziamento']},
  corpoCalendario(){
    const g = this.calMese || new Date(); this.calMese = new Date(g.getFullYear(), g.getMonth(), 1);
    setTimeout(() => this.disegnaCalendario(), 0);
    return '<div id="pag-cal"><p class="cl-origine">Carico il calendario…</p></div>';
  },
  async disegnaCalendario(){
    const m = this.calMese, ini = Agenda.lunedi(m), ultimo = new Date(m.getFullYear(), m.getMonth() + 1, 0);
    const celle = []; for(let d = ini; d <= ultimo || celle.length % 7; d = Agenda.piu(d, 1)) celle.push(d);
    const r = await API.get('/pagamenti/calendario?dal=' + Agenda.ymd(celle[0]) + '&al=' + Agenda.ymd(celle[celle.length - 1]));
    const ev = (r.eventi || []).filter(e => !this.calFiltro || e.tipo === this.calFiltro);
    const per = {}; ev.forEach(e => (per[e.data] = per[e.data] || []).push(e));
    const oggi = U.oggi(), T = this.CAL_TIPI;
    const el = document.getElementById('pag-cal'); if(!el) return;
    el.innerHTML = `<div class="ag-barra">
        <button class="b piccolo" onclick="Pagamenti.calMese=new Date(Pagamenti.calMese.getFullYear(),Pagamenti.calMese.getMonth()-1,1);Pagamenti.disegnaCalendario()">◀</button>
        <strong>${AG_MESI_LUNGHI[m.getMonth()]} ${m.getFullYear()}</strong>
        <button class="b piccolo" onclick="Pagamenti.calMese=new Date(Pagamenti.calMese.getFullYear(),Pagamenti.calMese.getMonth()+1,1);Pagamenti.disegnaCalendario()">▶</button>
        <button class="b piccolo fantasma" onclick="Pagamenti.calMese=null;Pagamenti.corpoCalendario();Pagamenti.disegnaCalendario()">Oggi</button>
        <select onchange="Pagamenti.calFiltro=this.value;Pagamenti.disegnaCalendario()"><option value="">Tutti i tipi</option>
          ${Object.entries(T).map(([k, [i, n]]) => `<option value="${k}" ${this.calFiltro === k ? 'selected' : ''}>${i} ${n}</option>`).join('')}</select></div>
      <div class="pag-cal-leg">${Object.entries(T).map(([k, [i, n]]) => `<span>${i} ${n}</span>`).join('')}</div>
      <div class="ag-mese">${['Lun','Mar','Mer','Gio','Ven','Sab','Dom'].map(n => `<div class="ag-mese-t">${n}</div>`).join('')}
        ${celle.map(d => { const k = Agenda.ymd(d), x = per[k] || [];
          return `<div class="ag-mese-g ${d.getMonth() !== m.getMonth() ? 'fuori' : ''} ${k === oggi ? 'oggi' : ''}" style="cursor:default">
            <b>${d.getDate()}</b>${x.map(e => `<div class="pag-cal-ev t-${e.tipo} ${e.tono ? 'tono-' + e.tono : ''}" title="${U.esc(e.testo)}"
              ${e.contrattoId ? `onclick="Pagamenti.apri('${e.contrattoId}')"` : ''}>${(T[e.tipo] || ['•'])[0]} ${U.esc(e.testo)}</div>`).join('')}</div>`; }).join('')}
      </div>
      <p class="cl-origine">Clic su una voce per aprire il lavoro. Le comunicazioni seguono la scala dei solleciti (Impostazioni); gli avvisi a 25, 30 e 60 giorni
        vengono dal mansionario (ufficio crediti e compenso). Il registro ufficiale resta gestionale / Delta.</p>`;
  },

  /* ---------------------------------------------- v1.136.0 — guida (dal mansionario) */
  corpoGuida(){
    const C = this.s.condizioniMansionario || [];
    const piano = p => p && p.length ? p.map(([d, perc]) => perc + '% ' + d.toLowerCase()).join(' + ') : 'non prevista';
    return `<div class="pag-guida">
      <p class="cap-nota">Dal Mansionario del Consulente Commerciale (parte 2 pp. 25–26, parte 3 pp. 10–21, parte 4 pp. 16–23).
        Dove il mansionario e il contratto di consulenza non coincidono, vale il contratto. Ogni deroga va concordata prima con l’RA.</p>
      <details open><summary>1 · Le 5 regole delle condizioni di pagamento</summary><ol>
        <li><b>Niente lavori senza acconto</b>: verificare il pagamento almeno <b>7 giorni prima</b> dell’inizio.</li>
        <li>Nella conferma d’ordine le modalità <b>come da tabella</b>: mai «da concordare» o «da definire».</li>
        <li><b>Fattura d’acconto il giorno dell’inserimento in programmazione</b>, comunicando al cliente la data dell’intervento e l’invio della fattura; scadenza la più vicina all’inizio del cantiere.</li>
        <li>Vietato iniziare con l’acconto non saldato (programmazione normale, 4 settimane). In emergenza decidono RA e DT; l’inizio in deroga si comunica solo con l’ok dell’RA.</li>
        <li><b>SAL non saldato = lavori interrotti</b> fino al saldo della rata.</li></ol>
        <p>Vietate le delibere: non firmate · con condizioni standard cancellate a mano (se non concordate) · con condizioni in bianco · diverse dal preventivo · sopra 20 k€ senza contratto d’appalto M-COM-5.</p></details>
      <details open><summary>2 · Tabella delle condizioni standard (minime)</summary>
        <table class="tabdati"><thead><tr><th>Importo deliberato</th><th>Condizione A</th><th>Condizione B</th></tr></thead><tbody>
        ${C.map(f => `<tr><td>${f.a === null ? 'oltre ' + U.euro(f.da - 1) : U.euro(f.da) + ' – ' + U.euro(f.a)}</td><td>${U.esc(piano(f.A))}</td><td>${U.esc(piano(f.B))}</td></tr>`).join('')}
        </tbody></table>
        <p class="cap-nota">⚠️ Trascritta da un’immagine del mansionario: da verificare con l’RA. Nel contratto, «📘 Mansionario: condizione A/B» compila le rate.
          Commesse oltre 4 settimane (in pratica &gt; 20 k€): SAL intermedio obbligatorio con la data di pagamento.</p></details>
      <details><summary>3 · Modalità di pagamento</summary><ul>
        <li><b>Bonifico</b>: da preferire. Sempre il <b>numero di fattura in causale</b>, per registrarlo subito.</li>
        <li><b>Assegno</b>: compilato in ogni parte, una sola penna, senza correzioni; vale la data di versamento; niente postdatati. Sconsigliato anche perché il compenso matura solo al versamento.</li>
        <li><b>Contanti</b>: assolutamente da evitare.</li>
        <li><b>RI.BA</b>: possibile, ma va comunicata all’amministrazione in fatturazione.</li>
        <li>Metodi diversi dallo standard: l’Area Manager informa il Credit Manager prima dell’avvio del cantiere.</li>
        <li>Consiglio: far pagare <b>entro l’ultima settimana del mese</b> (il bonifico del 30 si registra il mese dopo).</li></ul></details>
      <details><summary>4 · Finanziamenti e bonus fiscali</summary>
        <p>Il mansionario cita solo la casella «detrazione fiscale sì/no» nella conferma d’ordine e non spiega i finanziamenti. <b>[DA COMPLETARE con RA / RC]</b>:
          finanziarie convenzionate, documenti richiesti, tempi di erogazione, chi segue la pratica.</p>
        <p>In VinS: modalità «Finanziamento» nel lavoro, con finanziaria, stato (richiesta inviata → documenti mancanti → approvata → erogata / rifiutata)
          e documenti mancanti, che il messaggio dedicato chiede al cliente.</p></details>
      <details><summary>5 · Il percorso della commessa</summary>
        <p>Delibera firmata → gestionale (delibera, M-COM-4, EDXMCOM6) → l’RA emette la fattura d’acconto → il TC verifica il pagamento entro la scadenza e comunque prima dell’inizio →
          cantiere (il TC segue il cliente) → EDXMCOM8 fine lavori firmato → fattura secondo le modalità → <b>riscossione: tocca al TC</b> → telefonata «è andato tutto bene?».</p></details>
      <details><summary>6 · Fattura scaduta: cosa fare</summary>
        <p><b>«La vendita si conclude con l’incasso.»</b> Il debitore è il condominio: mai scontro con l’amministratore, lo chiami per aiutarlo.</p>
        <ol><li><b>Telefonata</b> appena scade: si dà per scontata la dimenticanza («le sarà sfuggito…»), obiettivo una nuova data certa; si offre il promemoria prima delle prossime scadenze.</li>
          <li><b>Incontro</b> con fattura, delibera, fine lavori e modulo di rinegoziazione. Esiti: pagamento (e si chiedono nuovi sopralluoghi), rinegoziazione o piano di rientro, pratica di garanzia.</li>
          <li><b>Mail</b> «RILEVAZIONE INSOLVENZA … PRIMO / SECONDO INVIO», infine «ULTIMO INVIO E PREAVVISO DI MESSA IN MORA» (7 giorni).</li></ol>
        <p>Entro 30 giorni dalla scadenza: <b>incasso</b> · <b>rinegoziazione</b> (unica soluzione, max 30 gg dalla scadenza originale) · <b>piano di rientro</b> (con Direzione Commerciale e Credit Manager) · <b>sospensione per reclamo</b>.</p></details>
      <details><summary>7 · Rinegoziazione e piano di rientro</summary><ul>
        <li>Documento con dati del cliente, cantiere, numero di fattura e nuova scadenza: mandato subito, firmato e rimandato <b>in giornata</b>.</li>
        <li>Valgono anche: mail del cliente con la nuova data, o <b>screenshot WhatsApp del messaggio del cliente</b>.</li>
        <li>Si carica su gestionale → Crediti → Calendario fatture (pulsante calendario).</li>
        <li>Un accordo non rispettato anche in parte <b>decade</b>: si chiede subito l’intero importo.</li></ul></details>
      <details><summary>8 · Passaggio all’ufficio crediti e al legale</summary><ul>
        <li>Recupero interno quando: nessun incasso né rinegoziazione <b>entro 30 giorni</b> dalla scadenza · rinegoziazione non rispettata · cambio di responsabile.</li>
        <li>Morosità conclamata (&gt; 90 giorni o &gt; 20 k€): decidere con RA e DC se continuare a servire il cliente.</li>
        <li>Garanzia: solo dopo aver accertato il nesso fra danno e lavori; i termini restano congelati.</li>
        <li>Studio legale: spese a carico del debitore; ogni transazione la approva il legale.</li></ul></details>
      <details><summary>9 · Effetti sul compenso</summary><ul>
        <li>Il compenso matura quando il cliente paga (bonifico: ricezione; assegno: versamento).</li>
        <li>Oltre 60 giorni senza incasso o rinegoziazione: recupero interno → <b>compenso al 30%</b>; studio legale → <b>compenso annullato</b> [mansionario; il contratto prevale].</li>
        <li>Analisi credito (Delta): acconti e regolari nelle 4 settimane; <b>le scadute a 4 settimane sempre nella prima settimana</b> (incasso, assegno o rinegoziazione scritta).</li>
        <li>Consiglio: estratto conto settimanale agli amministratori con molte fatture.</li></ul></details>
    </div>`;
  },
};