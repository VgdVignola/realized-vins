/* v1.161.0 — 🎙 Voce di VgdV: chiavi, cervello (NVIDIA gratuito + riserve), ascolto (Whisper su Groq),
   voce (edge-tts / Gemini), cosa leggere e cosa mettere nel recap, bot Telegram, e «Parla con VgdV» in ufficio.
   VgdV legge e prepara: non invia mai niente ai clienti. */

const Voce = {
  d:null, p:null, reg:null, pezzi:[], audio:null,

  async render(){
    this.d = await API.get('/voce-vgdv'); this.p = this.d.profilo;
    const p = this.p, d = this.d, ch = d.chiavi;
    const ok = b => b ? '<span class="ci-stato ok">✓ inserita</span>' : '<span class="ci-stato">manca</span>';
    const sel = (val, opz, on) => `<select onchange="${on}">${opz.map(o => `<option value="${U.esc(o[0])}" ${o[0] === val ? 'selected' : ''}>${U.esc(o[1])}</option>`).join('')}</select>`;
    const modelli = d.modelli.map(m => [m.provider + '|' + m.id, m.nome + ' — ' + m.provider + (m.nota ? ' · ' + m.nota : '')]);
    const sez = {impegni:'Impegni di oggi e domani', obiettivi:'Obiettivi del periodo', arretrati:'Arretrati', comunicazioni:'Messaggi di ieri e oggi',
                 bozze:'Bozze e promemoria da approvare', ricorrenze:'Compleanni e onomastici', consiglio:'Andamento e consiglio'};
    const t = p.telegram;
    return `<h1>🎙 Voce di VgdV</h1>
      <p class="occhiello">VgdV ti parla e ti ascolta: su Telegram (anche in auto, a schermo spento) e qui in ufficio.
        Legge agenda, mail e WhatsApp e prepara le bozze: <b>non invia mai niente ai clienti</b>.</p>

      <div class="scheda vc-parla"><h3>🗣 Parla con VgdV</h3>
        <div class="azioni"><button class="b giallo" id="vc-mic" onmousedown="Voce.registra()" onmouseup="Voce.ferma()" ontouchstart="Voce.registra();event.preventDefault()" ontouchend="Voce.ferma()">🎙 Tieni premuto e parla</button>
          <button class="b" onclick="Voce.recap('buongiorno')">☀️ Buongiorno</button><button class="b" onclick="Voce.recap('meta')">⏱ Metà giornata</button>
          <button class="b" onclick="Voce.recap('chiusura')">🌙 Chiusura</button><button class="b fantasma" onclick="Voce.zitto()">⏹ Basta</button></div>
        <div class="azioni"><input id="vc-testo" placeholder="…oppure scrivi: «leggimi le mail», «come miglioro la giornata?»" style="flex:1" onkeydown="if(event.key==='Enter')Voce.chiedi(this.value)">
          <button class="b" onclick="Voce.chiedi(document.getElementById('vc-testo').value)">Invia</button></div>
        <div id="vc-risposta" class="cl-origine"></div></div>

      <div class="griglia g2">
      <div class="scheda"><h3>🔑 Chiavi</h3>
        <p class="cl-origine">Guida passo passo: <code>Tools/vins/GUIDA-VOCE-VGDV.md</code>. Gemini e NVIDIA si inseriscono in Impostazioni.</p>
        <table class="tabdati"><tbody>
          <tr><td>Gemini</td><td>${ok(ch.gemini)}</td><td><a href="#" onclick="vaiA('impostazioni');return false">Impostazioni</a></td></tr>
          <tr><td>NVIDIA</td><td>${ok(ch.nvidia)}</td><td><a href="#" onclick="vaiA('impostazioni');return false">Impostazioni</a></td></tr>
          <tr><td>Groq (Whisper)</td><td>${ok(ch.groq)}</td><td><input id="vc-k-groq" placeholder="${U.esc(d.chiaviMascherate.groq || 'gsk_…')}"></td></tr>
          <tr><td>Telegram (bot)</td><td>${ok(ch.telegram)}</td><td><input id="vc-k-telegram" placeholder="${U.esc(d.chiaviMascherate.telegram || '123456:ABC…')}"></td></tr>
        </tbody></table></div>

      <div class="scheda"><h3>🧠 Cervello</h3>
        <div class="campo"><label>Modello principale</label>${sel(p.cervello.provider + '|' + p.cervello.modello, modelli, "Voce.modello(this.value)")}</div>
        <p class="cl-origine">Riserve, in ordine, se il principale non risponde: ${p.cervello.riserve.map(r => U.esc(r.provider + (r.modello ? ' ' + r.modello : ''))).join(' → ')}</p>
        <div class="campo"><label>Tono</label>${sel(p.risposte.tono, d.toni.map(x => [x, x]), "Voce.p.risposte.tono=this.value")}</div>
        <div class="campo"><label>Risposte parlate al massimo (secondi): <b id="vc-sec">${p.risposte.maxSecondi}</b></label>
          <input type="range" min="15" max="120" step="5" value="${p.risposte.maxSecondi}" oninput="Voce.p.risposte.maxSecondi=+this.value;document.getElementById('vc-sec').textContent=this.value"></div></div>

      <div class="scheda"><h3>🔊 Voce</h3>
        <div class="campo"><label>Motore</label>${sel(p.voce.motore, [['edge', 'edge-tts (gratis, senza chiave)'], ['gemini', 'Gemini TTS (più naturale, usa la quota)']], "Voce.p.voce.motore=this.value")}</div>
        <div class="campo"><label>Voce edge-tts</label>${sel(p.voce.edge, d.vociEdge.map(v => [v.id, v.nome]), "Voce.p.voce.edge=this.value")}</div>
        <div class="campo"><label>Voce Gemini</label>${sel(p.voce.gemini, d.vociGemini.map(v => [v, v]), "Voce.p.voce.gemini=this.value")}</div>
        <div class="campo"><label>Velocità: <b id="vc-vel">${Voce.vel(p.voce.velocita).toFixed(1).replace('.', ',')}×</b></label>
          <input type="range" min="0.5" max="3.5" step="0.1" value="${Voce.vel(p.voce.velocita)}" oninput="Voce.p.voce.velocita=+this.value;document.getElementById('vc-vel').textContent=(+this.value).toFixed(1).replace('.',',')+'×'"></div>
        <div class="campo"><label>Tono della voce: <b id="vc-ton">${p.voce.tono} Hz</b></label>
          <input type="range" min="-20" max="20" step="2" value="${p.voce.tono}" oninput="Voce.p.voce.tono=+this.value;document.getElementById('vc-ton').textContent=this.value+' Hz'"></div>
        <div class="campo"><label>Stile (solo Gemini)</label><input value="${U.esc(p.voce.stile)}" oninput="Voce.p.voce.stile=this.value"></div>
        <button class="b" onclick="Voce.salva(true).then(()=>Voce.prova())">▶ Salva e prova la voce</button></div>

      <div class="scheda"><h3>👂 Ascolto</h3>
        <div class="campo"><label>Motore</label>${sel(p.ascolto.motore, [['groq', 'Whisper large-v3 su Groq (consigliato)'], ['gemini', 'Gemini (usa la quota)']], "Voce.p.ascolto.motore=this.value")}</div>
        <h4>Cosa può leggere</h4>
        <label><input type="checkbox" ${p.letture.mail ? 'checked' : ''} onchange="Voce.p.letture.mail=this.checked"> Tutte le mail sincronizzate in VinS</label><br>
        <label><input type="checkbox" ${p.letture.whatsapp ? 'checked' : ''} onchange="Voce.p.letture.whatsapp=this.checked"> Tutti i messaggi WhatsApp</label><br>
        <label><input type="checkbox" ${p.letture.soloDaRispondere ? 'checked' : ''} onchange="Voce.p.letture.soloDaRispondere=this.checked"> Solo le conversazioni in attesa di risposta</label>
        <div class="campo"><label>Ultimi giorni</label><input type="number" min="1" max="30" value="${p.letture.giorni}" oninput="Voce.p.letture.giorni=+this.value"></div>
        <div class="campo"><label>Messaggi letti al massimo</label><input type="number" min="3" max="50" value="${p.letture.maxMessaggi}" oninput="Voce.p.letture.maxMessaggi=+this.value"></div></div>

      <div class="scheda"><h3>☀️ Cosa c'è nel recap</h3>
        ${Object.entries(sez).map(([k, n]) => `<label><input type="checkbox" ${p.recap.sezioni[k] ? 'checked' : ''} onchange="Voce.p.recap.sezioni['${k}']=this.checked"> ${n}</label><br>`).join('')}
        <div class="campo"><label>Durata del recap: <b id="vc-dur">${p.recap.durataMinuti}</b> min</label>
          <input type="range" min="1" max="5" step="0.5" value="${p.recap.durataMinuti}" oninput="Voce.p.recap.durataMinuti=+this.value;document.getElementById('vc-dur').textContent=this.value"></div></div>

      <div class="scheda"><h3>✈️ Bot Telegram</h3>
        <label><input type="checkbox" ${t.attivo ? 'checked' : ''} onchange="Voce.p.telegram.attivo=this.checked"> Bot acceso</label>
        <p>${d.telegram.collegato ? '✅ Collegato al tuo account' : `Non collegato: apri il tuo bot su Telegram e scrivigli il codice <b style="font-size:20px">${U.esc(d.telegram.codice)}</b>`}
          ${d.telegram.inAscolto ? ' · 🟢 in ascolto' : ' · ⚪ spento'}${d.telegram.errore ? ' · ⚠️ ' + U.esc(d.telegram.errore) : ''}</p>
        <label><input type="checkbox" ${t.risposteVocali ? 'checked' : ''} onchange="Voce.p.telegram.risposteVocali=this.checked"> Risponde anche con un vocale</label><br>
        <label><input type="checkbox" ${p.risposte.testoInsieme ? 'checked' : ''} onchange="Voce.p.risposte.testoInsieme=this.checked"> Manda anche il testo</label><br>
        <label><input type="checkbox" ${t.momentiAttivi ? 'checked' : ''} onchange="Voce.p.telegram.momentiAttivi=this.checked"> Mi scrive da sola nei tre momenti</label>
        <div class="griglia g3">${[['buongiorno', '☀️'], ['meta', '⏱'], ['chiusura', '🌙']].map(([k, i]) => `<div class="campo"><label>${i} ${k}</label><input type="time" value="${U.esc(t.momenti[k] || '')}" oninput="Voce.p.telegram.momenti['${k}']=this.value"></div>`).join('')}</div>
        <div>${['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom'].map((g, i) => `<label style="margin-right:8px"><input type="checkbox" ${t.giorni.includes(i + 1) ? 'checked' : ''} onchange="Voce.giorno(${i + 1},this.checked)"> ${g}</label>`).join('')}</div>
        <button class="b" onclick="Voce.salva(true).then(()=>API.post('/voce-vgdv/telegram-prova',{momento:'buongiorno'})).then(r=>avviso(r.errore||'Recap inviato su Telegram',r.errore?'err':'ok'))">📨 Mandami il buongiorno su Telegram</button></div>
      </div>
      <div class="azioni"><button class="b primario" onclick="Voce.salva()">💾 Salva le impostazioni</button></div>`;
  },

  vel(v){ v = +v || 1; return v > 4 ? 1 + v / 100 : v; },
  modello(v){ const [pr, ...m] = v.split('|'); this.p.cervello.provider = pr; this.p.cervello.modello = m.join('|'); },
  giorno(n, on){ const g = this.p.telegram.giorni; if(on && !g.includes(n)) g.push(n); if(!on) this.p.telegram.giorni = g.filter(x => x !== n); },
  async salva(zitto){
    const chiavi = {groq:(document.getElementById('vc-k-groq') || {}).value || '', telegram:(document.getElementById('vc-k-telegram') || {}).value || ''};
    const r = await API.post('/voce-vgdv', {profilo:this.p, chiavi});
    if(r.errore) return avviso(r.errore, 'err');
    if(!zitto){ avviso('Impostazioni della voce salvate', 'ok'); vaiA('voce'); }
  },
  suona(r){
    this.zitto();
    if(r && r.audio){ this.audio = new Audio('data:' + (r.mime || 'audio/mpeg') + ';base64,' + r.audio); this.audio.play(); }
  },
  zitto(){ if(this.audio){ this.audio.pause(); this.audio = null; } },
  async prova(){ const r = await API.post('/voce-vgdv/prova', {}); if(r.errore) return avviso(r.errore, 'err'); this.suona(r); },
  mostra(r, cosa){
    const el = document.getElementById('vc-risposta'); if(!el) return;
    el.innerHTML = r.errore ? '⚠️ ' + U.esc(r.errore) : (r.sentito ? '🎙 «' + U.esc(r.sentito) + '»<br>' : '') + U.esc(r.testo).replace(/\n/g, '<br>') + '<br><small>' + U.esc(r.modello || '') + '</small>'
      + (r.proposta ? `<div class="azioni"><button class="b primario" onclick="Voce.conferma('${r.proposta.id}',true)">✅ Conferma</button><button class="b fantasma" onclick="Voce.conferma('${r.proposta.id}',false)">❌ Annulla</button></div>` : '');
    if(!r.errore) this.suona(r);
  },
  async conferma(id, si){
    const r = await API.post('/voce-vgdv/conferma', {id, si});
    document.getElementById('vc-risposta').textContent = r.errore ? '⚠️ ' + r.errore : (r.testo || '❌ Annullato.');
  },
  async chiedi(testo){
    if(!(testo || '').trim()) return;
    document.getElementById('vc-risposta').textContent = '…sto pensando';
    this.mostra(await API.post('/voce-vgdv/chiedi', {testo}));
  },
  async recap(m){ document.getElementById('vc-risposta').textContent = '…preparo il recap'; this.mostra(await API.post('/voce-vgdv/recap', {momento:m})); },
  async registra(){
    if(this.reg) return;
    try {
      const s = await navigator.mediaDevices.getUserMedia({audio:true});
      this.pezzi = []; this.reg = new MediaRecorder(s);
      this.reg.ondataavailable = e => this.pezzi.push(e.data);
      this.reg.onstop = async () => {
        s.getTracks().forEach(x => x.stop());
        const blob = new Blob(this.pezzi, {type:this.reg.mimeType || 'audio/webm'}); const mime = blob.type; this.reg = null;
        const b64 = await new Promise(ok => { const f = new FileReader(); f.onload = () => ok(f.result.split(',')[1]); f.readAsDataURL(blob); });
        document.getElementById('vc-risposta').textContent = '…ascolto e penso';
        this.mostra(await API.post('/voce-vgdv/chiedi', {audio:b64, mime}));
      };
      this.reg.start(); this.zitto();
      document.getElementById('vc-mic').textContent = '🔴 Ti ascolto… rilascia per inviare';
    } catch(e){ avviso('Microfono non disponibile: ' + e.message, 'err'); }
  },
  ferma(){ if(this.reg && this.reg.state === 'recording'){ this.reg.stop(); document.getElementById('vc-mic').textContent = '🎙 Tieni premuto e parla'; } },
};
