/* 📲 QR WhatsApp — v3.58.0 (21/10/2026); v2.45.0: presentazioni modificabili per codice QR (Realized PA predefinita). Riquadro in Comunicazioni: interruttore, testi della risposta automatica,
   menu 1 · 2 · 4 (schede servizi, finanziamenti, restauri in PDF), statistiche per materiale e scelte. */
const QRWa = {
  box(){ setTimeout(() => this.disegna(), 0); return '<section class="scheda" id="qr-box"><h2>📲 QR WhatsApp</h2><p class="cl-origine">Carico…</p></section>'; },
  async disegna(){
    const el = document.getElementById('qr-box'); if(!el) return;
    let d; try { d = await API.get('/qr-whatsapp'); } catch(e){ el.innerHTML = '<h2>📲 QR WhatsApp</h2><p>Server non raggiungibile.</p>'; return; }
    const et = ['1 · Presentazione di Realized S.r.l.', '2 · Presentazione di Vincenzo (poi parte la scheda contatto)', '3 · Menu delle schede'];
    el.innerHTML = `<h2>📲 QR WhatsApp <label class="interruttore" style="font-size:14px;margin-left:10px"><input type="checkbox" ${d.attivo ? 'checked' : ''} onchange="QRWa.attiva(this.checked)"> risposta automatica ${d.attivo ? 'accesa' : 'spenta'}</label></h2>
      <p class="cl-origine">Chi inquadra il QR scrive «${U.esc(d.frase)} (codice)». VinS risponde con la presentazione del codice (3 messaggi e la scheda contatto). Nella presentazione dell'edilizia, scrivendo <b>scheda 1</b>, <b>scheda 2</b> o <b>scheda 4</b> riceve
        ${Object.entries(d.schede).map(([k, n]) => '<b>' + U.esc(n) + '</b>').join(', ')} in PDF; con <b>SÌ</b> va in agenda la richiamata urgente. Il 377 riceve sempre tutto, come prova.</p>
      <div class="griglia g3">
        <div class="box"><b>${d.contatti}</b> contatti dal QR<br><small>${Object.entries(d.perSupporto).map(([k, n]) => U.esc(k) + ' ' + n).join(' · ') || '—'}</small></div>
        <div class="box"><b>Schede chieste</b><br><small>${Object.entries(d.schede).map(([k, n]) => 'scheda ' + k + ': ' + (d.scelte[k] || 0)).join(' · ')}</small></div>
        <div class="box"><b>${d.si}</b> SÌ al sopralluogo</div></div>
      <div id="qr-pres"></div>`;
    el.insertAdjacentHTML('beforeend', `<h3 style="margin-top:14px">🖨 QR da stampare</h3>
      <p class="cl-origine">Ogni QR apre WhatsApp verso <b>+${U.esc(d.numeroQR || '')}</b> con la frase già scritta e il codice del supporto.
        Numero: <input id="qr-num" value="${U.esc(d.numeroQR || '')}" style="width:150px"> <button class="b piccolo" onclick="QRWa.salvaNumero()">Salva</button></p>
      <p style="font-size:13px;line-height:1.9">${Object.entries(d.supporti || {}).map(([k, n]) =>
        `<a class="b piccolo" target="_blank" rel="noopener" href="/api/qr-whatsapp/qr.svg?codice=${encodeURIComponent(k)}" title="${U.esc((d.linkQR || {})[k] || '')}">${U.esc(k)} · ${U.esc(n)}</a>`).join(' ')}</p>`);
    this.pres = JSON.parse(JSON.stringify(d.presentazioni || [])); this.supporti = d.supporti || {}; this.telProfilo = d.telefonoProfilo;
    this.disegnaPres();
  },
  /* v2.45.0 — presentazioni: si creano, si modificano e si scelgono per codice QR */
  disegnaPres(){
    const el = document.getElementById('qr-pres'); if(!el) return;
    const et = ['1 · Presentazione', '2 · Chi sono (poi parte la scheda contatto)', '3 · Cosa fare adesso'];
    const campi = [['nome','Nome e titolo'],['ruolo','Ruolo'],['org','Società'],['telefono','Telefono (vuoto = numero dei QR)'],['email','Mail'],['url','Sito']];
    el.innerHTML = `<h3 style="margin-top:14px">✏️ Presentazioni (risposta automatica al QR)</h3>
      <p class="cl-origine">A chi inquadra un QR parte la presentazione del suo codice; se il codice non è in nessuna, la <b>predefinita</b>.
        Dopo il messaggio 2 parte la scheda contatto (vCard) con i dati qui sotto.</p>
      ${this.pres.map((p, i) => `<details class="box" ${p.predefinita ? 'open' : ''} style="margin-bottom:8px"><summary><b>${U.esc(p.nome || 'Senza nome')}</b>
          ${p.predefinita ? ' · <span class="verde">predefinita</span>' : ''}${(p.codici || []).length ? ' · codici ' + p.codici.map(U.esc).join(', ') : ''}</summary>
        <div class="campo"><label>Nome della presentazione</label><input style="width:100%" value="${U.esc(p.nome || '')}" onchange="QRWa.pres[${i}].nome=this.value"></div>
        <label class="interruttore"><input type="radio" name="qr-pred" ${p.predefinita ? 'checked' : ''} onchange="QRWa.pres.forEach((x,j)=>x.predefinita=j===${i})"> predefinita</label>
        <div class="campo"><label>Codici QR che la usano</label>${Object.entries(this.supporti).map(([k, n]) =>
          `<label style="margin-right:10px;font-size:13px"><input type="checkbox" ${(p.codici || []).includes(k) ? 'checked' : ''}
            onchange="QRWa.codice(${i},'${U.esc(k)}',this.checked)"> ${U.esc(k)} · ${U.esc(n)}</label>`).join('')}</div>
        ${[0, 1, 2].map(t => `<div class="campo"><label>${et[t]}</label><textarea rows="${t === 0 ? 8 : 6}" style="width:100%"
          onchange="QRWa.pres[${i}].testi[${t}]=this.value">${U.esc((p.testi || [])[t] || '')}</textarea></div>`).join('')}
        <div class="campo"><label><b>📇 Scheda contatto (vCard)</b></label>${campi.map(([k, n]) => `<div style="display:flex;gap:8px;align-items:center;margin:3px 0">
          <span style="width:230px;font-size:12.5px">${n}</span><input style="flex:1" value="${U.esc((p.vcard || {})[k] || '')}"
          onchange="(QRWa.pres[${i}].vcard=QRWa.pres[${i}].vcard||{})['${k}']=this.value"></div>`).join('')}
</div>
        <div class="azioni"><button class="b" onclick="QRWa.duplica(${i})">⧉ Duplica</button>
          ${p.predefinita ? '' : `<button class="b" onclick="QRWa.togli(${i})">🗑 Togli</button>`}</div>
      </details>`).join('')}
      <div class="azioni"><button class="b primario" onclick="QRWa.salvaPres()">💾 Salva le presentazioni</button>
        <button class="b" onclick="QRWa.nuova()">+ Nuova presentazione</button>
        <button class="b" onclick="QRWa.basePres()">↩ Presentazioni di base</button></div>
      <small class="cl-origine">Nel messaggio 3 dell'edilizia lascia «scheda 1», «scheda 2», «scheda 4»: VinS riconosce solo queste parole esatte. Mai cifre di risparmio nei testi.</small>`;
  },
  codice(i, k, si){ this.pres.forEach((p, j) => { p.codici = (p.codici || []).filter(c => c !== k); if(si && j === i) p.codici.push(k); }); this.disegnaPres(); },
  duplica(i){ const c = JSON.parse(JSON.stringify(this.pres[i])); c.id = 'p' + Date.now().toString(36); c.nome += ' (copia)'; c.predefinita = false; c.codici = []; this.pres.push(c); this.disegnaPres(); },
  nuova(){ this.pres.push({id:'p' + Date.now().toString(36), nome:'Nuova presentazione', predefinita:false, codici:[], testi:['', '', ''], vcard:Object.assign({}, (this.pres.find(p => p.predefinita) || {}).vcard || {})}); this.disegnaPres(); },
  togli(i){ if(!confirm('Togliere «' + this.pres[i].nome + '»?')) return; this.pres.splice(i, 1); this.disegnaPres(); },
  async salvaPres(){ const r = await API.post('/qr-whatsapp', {presentazioni:this.pres}); if(r.errore) return avviso(r.errore, 'err'); avviso('Presentazioni salvate', 'ok'); this.disegna(); },
  async basePres(){ if(!confirm('Torno alle presentazioni di base (Realized PA + edilizia)? Le modifiche fatte si perdono.')) return; await API.post('/qr-whatsapp', {presentazioniBase:true}); this.disegna(); },
  async salvaNumero(){ const r = await API.post('/qr-whatsapp', {numeroQR:(document.getElementById('qr-num') || {}).value || ''}); if(r.errore) return avviso(r.errore, 'err'); avviso('Numero dei QR salvato', 'ok'); this.disegna(); },
  async attiva(si){ await API.post('/qr-whatsapp', {attivo:si}); avviso('Risposta automatica ' + (si ? 'accesa' : 'spenta'), 'ok'); this.disegna(); },
  async salva(){ const t = [...document.querySelectorAll('.qr-t')].map(x => x.value); await API.post('/qr-whatsapp', {testi:t}); avviso('Testi salvati', 'ok'); this.disegna(); },
  async base(){ if(!confirm('Torno ai testi di base?')) return; await API.post('/qr-whatsapp', {testiBase:true}); this.disegna(); }
};
