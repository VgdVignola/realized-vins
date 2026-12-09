/* 📲 QR WhatsApp — v3.58.0 (21/10/2026). Riquadro in Comunicazioni: interruttore, testi della risposta automatica,
   menu 1 · 2 · 4 (schede servizi, finanziamenti, restauri in PDF), statistiche per materiale e scelte. */
const QRWa = {
  box(){ setTimeout(() => this.disegna(), 0); return '<section class="scheda" id="qr-box"><h2>📲 QR WhatsApp</h2><p class="cl-origine">Carico…</p></section>'; },
  async disegna(){
    const el = document.getElementById('qr-box'); if(!el) return;
    let d; try { d = await API.get('/qr-whatsapp'); } catch(e){ el.innerHTML = '<h2>📲 QR WhatsApp</h2><p>Server non raggiungibile.</p>'; return; }
    const et = ['1 · Presentazione di Realized S.r.l.', '2 · Presentazione di Vincenzo (poi parte la scheda contatto)', '3 · Menu delle schede'];
    el.innerHTML = `<h2>📲 QR WhatsApp <label class="interruttore" style="font-size:14px;margin-left:10px"><input type="checkbox" ${d.attivo ? 'checked' : ''} onchange="QRWa.attiva(this.checked)"> risposta automatica ${d.attivo ? 'accesa' : 'spenta'}</label></h2>
      <p class="cl-origine">Chi inquadra il QR scrive «${U.esc(d.frase)} (codice)». VinS risponde con i 3 messaggi e la scheda contatto; scrivendo <b>scheda 1</b>, <b>scheda 2</b> o <b>scheda 4</b> riceve
        ${Object.entries(d.schede).map(([k, n]) => '<b>' + U.esc(n) + '</b>').join(', ')} in PDF; con <b>SÌ</b> va in agenda la richiamata urgente. Il 377 riceve sempre tutto, come prova.</p>
      <div class="griglia g3">
        <div class="box"><b>${d.contatti}</b> contatti dal QR<br><small>${Object.entries(d.perSupporto).map(([k, n]) => U.esc(k) + ' ' + n).join(' · ') || '—'}</small></div>
        <div class="box"><b>Schede chieste</b><br><small>${Object.entries(d.schede).map(([k, n]) => 'scheda ' + k + ': ' + (d.scelte[k] || 0)).join(' · ')}</small></div>
        <div class="box"><b>${d.si}</b> SÌ al sopralluogo</div></div>
      <details><summary><b>✏️ Testi della risposta automatica</b></summary>
        ${d.testi.map((t, i) => `<div class="campo"><label>${et[i]}</label><textarea class="qr-t" rows="${i === 2 ? 9 : 6}" style="width:100%">${U.esc(t)}</textarea></div>`).join('')}
        <div class="azioni"><button class="b primario" onclick="QRWa.salva()">💾 Salva i testi</button><button class="b" onclick="QRWa.base()">↩ Testi di base</button></div>
        <small class="cl-origine">Nel menu lascia «scheda 1», «scheda 2», «scheda 4»: VinS riconosce solo queste parole esatte.</small></details>`;
  },
  async attiva(si){ await API.post('/qr-whatsapp', {attivo:si}); avviso('Risposta automatica ' + (si ? 'accesa' : 'spenta'), 'ok'); this.disegna(); },
  async salva(){ const t = [...document.querySelectorAll('.qr-t')].map(x => x.value); await API.post('/qr-whatsapp', {testi:t}); avviso('Testi salvati', 'ok'); this.disegna(); },
  async base(){ if(!confirm('Torno ai testi di base?')) return; await API.post('/qr-whatsapp', {testiBase:true}); this.disegna(); }
};
