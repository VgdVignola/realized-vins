/* v2.54.0 (23/12/2026) — «Altri progetti»: voce principale della barra con i collegamenti ai server degli altri progetti di Vincenzo.
   Gli indirizzi stanno SOLO sul server (dati/realized-progetti.json), mai nel codice: il repository è pubblico.
   Indirizzo: http(s)://… oppure solo la porta (es. 9901), che si apre sullo stesso PC che ospita VinS. */
const Progetti = {
  elenco: [], letto: false,
  indirizzo(t){
    t = String(t || '').trim();
    const p = t.match(/^:?(\d{2,5})$/);
    if(p) return +p[1] > 0 && +p[1] < 65536 ? 'http://' + location.hostname + ':' + p[1] + '/' : '';
    try { const u = new URL(/^[a-z][a-z0-9+.-]*:\/\//i.test(t) ? t : 'http://' + t);
      return /^https?:$/.test(u.protocol) && u.hostname && !u.username && !u.password ? u.href : ''; } catch(e){ return ''; }
  },
  async carica(){
    const d = await API.get('/realized/dati?f=progetti');
    if(!d || d.errore) throw new Error((d && d.errore) || 'dati non letti');
    this.elenco = Array.isArray(d.elenco) ? d.elenco : []; this.letto = true;
  },
  menu(){
    document.querySelectorAll('#menu a.voce-progetto').forEach(a => a.remove());
    let dopo = document.querySelector('#menu a.cap.area[data-vista="progetti"]'); if(!dopo) return;
    this.elenco.forEach(x => {
      const u = this.indirizzo(x.indirizzo); if(!u) return;
      const a = document.createElement('a'); a.className = 'cap sotto voce-progetto'; a.dataset.area = 'progetti';
      a.href = u; a.target = '_blank'; a.rel = 'noopener'; a.title = u;
      a.innerHTML = '<span class="num">🔗</span><span>' + U.esc(x.nome) + '</span>'; dopo.after(a); dopo = a;
    });
  },
  async avvia(){ try { await this.carica(); this.menu(); } catch(e){} },
  async render(){
    let err = ''; try { await this.carica(); this.menu(); } catch(e){ err = e.message; }
    if(err) return `<h1>🔗 Altri progetti</h1><p class="cl-avv">Non riesco a leggere i collegamenti: ${U.esc(err)}. Ricarica la pagina.</p>`;
    return `<h1>🔗 Altri progetti</h1>
      <p class="occhiello">I server degli altri tuoi progetti. Si aprono in una scheda nuova.</p>
      <div class="en-griglia">${this.elenco.map((x, i) => { const u = this.indirizzo(x.indirizzo); return `<div class="en-card">
        <a href="${U.esc(u)}" target="_blank" rel="noopener"><b>${U.esc(x.nome)}</b></a><small>${U.esc(u)}</small>
        <div class="azioni" style="margin-top:8px"><button class="b piccolo" onclick="Progetti.modifica(${i})">✏️ Modifica</button><button class="b piccolo fantasma" onclick="Progetti.togli(${i})">Togli</button></div></div>`; }).join('')
        || '<p class="cl-origine">Ancora nessun collegamento: aggiungi il primo qui sotto.</p>'}</div>
      <section class="scheda" style="margin-top:16px"><h3 id="pg-t">Aggiungi un progetto</h3>
        <input type="hidden" id="pg-i" value="">
        <div class="griglia g3"><div class="campo"><label>Nome</label><input id="pg-n" maxlength="40"></div>
          <div class="campo"><label>Indirizzo o porta</label><input id="pg-u" placeholder="es. 9901 oppure http://nome-pc:9901"></div></div>
        <button class="b primario" onclick="Progetti.salva()">Salva</button></section>`;
  },
  modifica(i){
    const x = this.elenco[i]; if(!x) return;
    document.getElementById('pg-i').value = i; document.getElementById('pg-n').value = x.nome; document.getElementById('pg-u').value = x.indirizzo;
    document.getElementById('pg-t').textContent = 'Modifica ' + x.nome; document.getElementById('pg-n').focus();
  },
  async scrivi(nuovo, testo){
    const r = await API.post('/realized/dati', {f:'progetti', dati:{elenco:nuovo}}).catch(() => ({errore:'server non raggiungibile'}));
    if(!r || r.errore) return avviso('Non salvato: ' + ((r && r.errore) || 'errore'), 'err');
    avviso(testo, 'ok'); await vaiA('progetti', true);
  },
  async salva(){
    const nome = document.getElementById('pg-n').value.trim(), ind = document.getElementById('pg-u').value.trim(), i = document.getElementById('pg-i').value;
    if(!nome) return avviso('Scrivi il nome del progetto', 'err');
    if(!this.indirizzo(ind)) return avviso('Indirizzo non valido: scrivi la porta (es. 9901) o un indirizzo http, senza password', 'err');
    const n = this.elenco.slice(); if(i === '') n.push({nome, indirizzo:ind}); else n[+i] = {nome, indirizzo:ind};
    await this.scrivi(n, 'Collegamento salvato');
  },
  async togli(i){
    const x = this.elenco[i]; if(!x || !confirm('Togliere il collegamento a ' + x.nome + '? Il suo server non viene toccato.')) return;
    await this.scrivi(this.elenco.filter((_, k) => k !== i), 'Collegamento tolto');
  }
};
setTimeout(() => Progetti.avvia(), 800);
