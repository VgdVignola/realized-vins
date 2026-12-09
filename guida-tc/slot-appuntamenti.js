/* v3.24.0 (15/10/2026, richiesta di Vincenzo) — 📅 Slot per appuntamento, durante la telefonata.
   Legge l'agenda di VinS (/api/agenda) e i sopralluoghi già fissati, guarda le prossime 2 settimane lavorative (lun–ven)
   e mostra, giorno per giorno, gli impegni presi e gli slot liberi dentro le fasce «Blocco incontri» e «Blocco sopralluoghi».
   Propone 3 date (giorni diversi) con in evidenza la PRIMA DATA DISPONIBILE. Un clic su uno slot compila «Ricontattare il»
   / «Per» dell'appunto e copia la frase da dire o scrivere al cliente. Non scrive niente in agenda da solo. */
const SlotApp = {
  DURATA: 60,          // minuti di incontro
  MARGINE: 30,         // spostamento tra un incontro e l'altro
  GIORNI: 10,          // giorni lavorativi guardati
  ymd(d){ return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); },
  min(hhmm){ const [h, m] = (hhmm || '0:0').split(':').map(Number); return h * 60 + (m || 0); },
  hhmm(m){ return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); },
  cade(v, d){
    if(v.attiva === false) return false;
    const s = this.ymd(d);
    if(v.tipo === 'una') return v.data === s;
    if((v.dal && s < v.dal) || (v.al && s > v.al)) return false;
    if(v.tipo === 'settimanale') return (v.giorni || []).includes(d.getDay());
    if(v.tipo === 'mensile') return v.giorno === 'ultimo' ? new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1).getDate() === 1 : d.getDate() === Number(v.giorno);
    return false;
  },
  async calcola(){
    const [ag, sp] = await Promise.all([API.get('/agenda'), API.get('/sopralluoghi').catch(() => null)]);
    const voci = ag.voci || [], dis = ag.disattivate || {};
    const spl = (sp && (sp.sopralluoghi || sp)) || [];
    const giorni = [], d = new Date(); d.setHours(0, 0, 0, 0);
    while(giorni.length < this.GIORNI){ d.setDate(d.getDate() + 1); if(d.getDay() >= 1 && d.getDay() <= 5) giorni.push(new Date(d)); }
    return giorni.map(g => {
      const s = this.ymd(g);
      const oggi = voci.filter(v => this.cade(v, g) && !dis[v.id + '|' + s] && v.ora);
      const finestre = oggi.filter(v => v.natura === 'fascia' && /incontri|sopralluog/i.test(v.t || ''))
        .map(v => ({da:this.min(v.ora), a:this.min(v.ora) + (Number(v.durata) || 60), t:v.t}));
      // impegni presi: tutto ciò che non è una fascia (riunioni, corsi, appuntamenti) + sopralluoghi fissati
      const presi = oggi.filter(v => v.natura !== 'fascia' && (Number(v.durata) || 0) >= 30)
        .map(v => ({da:this.min(v.ora), a:this.min(v.ora) + (Number(v.durata) || 60), t:v.t}));
      (Array.isArray(spl) ? spl : []).filter(x => x.data === s && x.ora).forEach(x => presi.push({da:this.min(x.ora), a:this.min(x.ora) + 90, t:'Sopralluogo ' + (x.id || '') + (x.cliente ? ' · ' + (x.cliente.nome || x.cliente) : '')}));
      const liberi = [];
      finestre.forEach(f => {
        for(let m = f.da; m + this.DURATA <= f.a; m += this.DURATA + this.MARGINE){
          const occ = presi.some(p => m < p.a && m + this.DURATA > p.da);
          if(!occ && !liberi.some(l => Math.abs(l.m - m) < this.DURATA)) liberi.push({m, fascia:f.t});
        }
      });
      liberi.sort((a, b) => a.m - b.m);
      return {g, s, presi:presi.sort((a, b) => a.da - b.da), liberi};
    });
  },
  async mostra(boxId){
    const box = document.getElementById(boxId || 'lv-slot'); if(!box) return;
    box.innerHTML = '<p class="cl-origine">Leggo l\'agenda…</p>';
    let gg; try { gg = await this.calcola(); } catch(e){ box.innerHTML = '<p class="of-err">Agenda non leggibile: ' + U.esc(e.message || e) + '</p>'; return; }
    const fmt = g => g.toLocaleDateString('it-IT', {weekday:'short', day:'2-digit', month:'2-digit'});
    const prop = [];
    gg.forEach(x => { if(prop.length < 3 && x.liberi.length) prop.push({x, l:x.liberi[0]}); });
    this._gg = gg;
    const bott = (x, l, cls) => `<button type="button" class="b piccolo ${cls || ''}" onclick="SlotApp.scegli('${x.s}', ${l.m})" title="${U.esc(l.fascia)}">${this.hhmm(l.m)}</button>`;
    box.innerHTML = `<div class="box" style="border:2px solid #002D72;border-radius:12px;padding:10px 12px;margin:8px 0;background:#fffef2">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <b>📅 Slot per l'appuntamento · prossimi ${this.GIORNI} giorni lavorativi</b>
        <button type="button" class="b piccolo fantasma" onclick="document.getElementById('${box.id}').innerHTML=''">Chiudi</button></div>
      ${prop.length ? `<p style="margin:6px 0">⭐ <b>Prima data disponibile: ${fmt(prop[0].x.g)} alle ${this.hhmm(prop[0].l.m)}</b></p>
        <p style="margin:4px 0">Proposte: ${prop.map((p, i) => `<button type="button" class="b piccolo ${i ? '' : 'primario'}" onclick="SlotApp.scegli('${p.x.s}', ${p.l.m})">${fmt(p.x.g)} · ${this.hhmm(p.l.m)}</button>`).join(' ')}
          <button type="button" class="b piccolo giallo" onclick="SlotApp.copiaProposte()">📋 Copia le 3 proposte</button></p>`
        : '<p class="of-err">Nessuno slot libero nelle fasce «Blocco incontri / sopralluoghi» dei prossimi giorni.</p>'}
      <table class="tabdati" style="font-size:12px;margin-top:6px"><thead><tr><th>Giorno</th><th>Liberi (clic per scegliere)</th><th>Già presi in agenda</th></tr></thead><tbody>
      ${gg.map(x => `<tr><td style="white-space:nowrap"><b>${fmt(x.g)}</b></td>
        <td>${x.liberi.length ? x.liberi.map(l => bott(x, l)).join(' ') : '<span class="cl-origine">—</span>'}</td>
        <td>${x.presi.length ? x.presi.map(p => `<div><small>${this.hhmm(p.da)}–${this.hhmm(p.a)} ${U.esc((p.t || '').slice(0, 60))}</small></div>`).join('') : '<span class="cl-origine">libero</span>'}</td></tr>`).join('')}
      </tbody></table>
      <small class="cl-origine">Slot da ${this.DURATA} min + ${this.MARGINE} min di spostamento, solo dentro le fasce «Blocco incontri» e «Blocco sopralluoghi» dell'agenda; esclusi riunioni, corsi e sopralluoghi già fissati. Prima di confermare guarda anche Google Calendar.</small></div>`;
    this._prop = prop;
  },
  frase(s, m){
    const g = new Date(s + 'T12:00:00');
    return g.toLocaleDateString('it-IT', {weekday:'long', day:'numeric', month:'long'}) + ' alle ' + this.hhmm(m);
  },
  scegli(s, m){
    const g = id => document.getElementById(id);
    if(g('lv-data')) g('lv-data').value = s;
    if(g('lv-azione')) g('lv-azione').value = 'APPUNTAMENTO ' + this.frase(s, m) + ' (da confermare in agenda)';
    const t = 'Le propongo ' + this.frase(s, m) + ': le va bene?';
    try { navigator.clipboard.writeText(t); } catch(e){}
    avviso('📅 ' + this.frase(s, m) + ' · compilato «Ricontattare il / Per» e copiata la frase', 'ok');
  },
  copiaProposte(){
    const p = this._prop || []; if(!p.length) return;
    const t = 'Le propongo uno di questi momenti: ' + p.map((x, i) => String.fromCharCode(65 + i) + ') ' + this.frase(x.x.s, x.l.m)).join(' · ') + '. Mi risponda pure con la lettera.';
    try { navigator.clipboard.writeText(t); } catch(e){}
    const wa = document.getElementById('lv-wa'); if(wa && !wa.value.trim()) wa.value = t;
    avviso('📋 Proposte copiate (anche nella bozza WhatsApp se era vuota)', 'ok');
  },
};
