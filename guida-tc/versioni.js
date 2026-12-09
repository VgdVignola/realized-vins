/* Storico versioni — clic sul badge della versione in alto: legge il changelog di VgdV_Log
   (archivio_versioni.xlsx) e mostra, dalla più recente, cosa è cambiato, quando e in quali file.
   Filtri per tipo di intervento e ricerca libera; confronto tra due versioni. */

const Versioni = {
  el:[], tipo:'', cerca:'', da:'', a:'',
  COLORI:{Aggiunto:'#2e7d4f', Corretto:'#b45309', Modificato:'#1d4ed8', Ristrutturato:'#7c3aed', Rimosso:'#b91c1c'},

  async apri(){
    modale('<h2>Storico versioni</h2><p class="cl-origine">Leggo l’archivio VgdV_Log…</p>');
    let r;
    try { r = await API.get('/versioni'); } catch(e){ r = {errore:'Server non raggiungibile'}; }
    if(r.errore) return modale('<h2>Storico versioni</h2><div class="vuoto-msg">' + U.esc(r.errore) + '</div>');
    this.el = r.versioni; this.tipo = ''; this.cerca = '';
    this.a = (this.el[0] || {}).versione || ''; this.da = (this.el[Math.min(5, this.el.length - 1)] || {}).versione || '';
    this.disegna();
  },

  num(v){ return v.replace(/^v/, '').split('.').map(Number); },
  cmp(x, y){ const a = this.num(x), b = this.num(y); for(let i = 0; i < 3; i++){ if(a[i] !== b[i]) return a[i] - b[i]; } return 0; },
  dataIt(d){ const [y, m, g] = d.split('-'); return g + '/' + m + '/' + y; },

  filtrate(){
    const q = this.cerca.toLowerCase();
    return this.el.filter(v => (!this.tipo || v.tipo === this.tipo) &&
      (!q || (v.versione + ' ' + v.dettaglio + ' ' + v.prompt + ' ' + v.file.join(' ')).toLowerCase().includes(q)));
  },

  punti(t){ return t.split(/\s*\|\s*/).filter(Boolean); },

  /* v3.0.0 — da ogni versione si va alla pagina e alla sua guida (dal campo Riferimento o dalle prime parole) */
  PAGINE:[[/companybrain|\bbrain\b|grafo/i, 'brain'], [/costi e resa|\bcosti\b/i, 'costi'], [/\bcicli\b|cicli operativi/i, 'cicli'],
    [/voce di vgdv|telegram|\bvoce\b/i, 'voce'], [/rubrica/i, 'rubrica'], [/funnel|macchina|prenot/i, 'funnel'], [/piano t\.?c|pianotc/i, 'pianotc'],
    [/dotx/i, 'dotx'], [/contatore d.uso|uso delle funzioni/i, 'uso'], [/albert/i, 'albert'], [/sopralluog|m-com-2|verbale/i, 'sopralluoghi'],
    [/offert|preventiv|m-com-4|listin/i, 'preventivi'], [/chiudi la nota|note vocali|nota vocale/i, 'vocali'], [/fidelizzaz/i, 'fidelizzazione'],
    [/clienti|scheda cliente|liste di lavoro|appunto veloce|semaforo|livell/i, 'clienti'], [/agenda|calendario|appuntament/i, 'agenda'],
    [/bozze|messaggi/i, 'messaggi'], [/comunicazioni|whatsapp|toni dei messaggi/i, 'comunicazioni'], [/pagament|fattur|sollecit/i, 'pagamenti'],
    [/meteo/i, 'oggi'], [/guide|tutorial|aiuto/i, 'oggi']],
  pagina(v){
    if(typeof VISTE === 'undefined') return '';
    // prima il campo Riferimento, poi l'inizio del dettaglio (il soggetto), poi il resto
    for(const t of [v.riferimento || '', (v.dettaglio || '').slice(0, 60), (v.dettaglio || '').slice(0, 160)]){
      if(!t) continue;
      for(const [re, k] of this.PAGINE){ if(re.test(t) && VISTE[k]) return k; }
    }
    return '';
  },

  voce(v){
    const c = this.COLORI[v.tipo] || '#555', k = this.pagina(v);
    return `<div class="vr-voce" style="border-left-color:${c}">
      <div class="vr-testa"><b>${U.esc(v.versione)}</b>
        <span class="tag" style="background:${c}1a;color:${c}">${U.esc(v.tipo)}</span>
        <small>${this.dataIt(v.data)} · ${U.esc(v.ora)} · ${U.esc(v.modello)}</small></div>
      <ul>${this.punti(v.dettaglio).map(p => '<li>' + U.esc(p) + '</li>').join('')}</ul>
      ${v.prompt ? `<div class="vr-prompt">«${U.esc(v.prompt)}»</div>` : ''}
      ${k ? `<div class="vr-vai"><button class="b piccolo" onclick="chiudiModale();vaiA('${k}')">Apri «${U.esc(VISTE[k].titolo)}»</button>
        <button class="b piccolo" onclick="chiudiModale();vaiA('${k}');setTimeout(() => Aiuto.apri(), 600)">❓ Guida</button></div>` : ''}
      ${v.file.length ? `<div class="vr-file">${v.file.map(f => '<code>' + U.esc(f) + '</code>').join(' ')}</div>` : ''}
    </div>`;
  },

  riepilogo(){
    const giorni = {}; this.el.forEach(v => { giorni[v.data] = (giorni[v.data] || 0) + 1; });
    const tipi = {}; this.el.forEach(v => { tipi[v.tipo] = (tipi[v.tipo] || 0) + 1; });
    const max = Math.max(...Object.values(giorni));
    const barre = Object.keys(giorni).sort().map(d => `<div class="vr-barra" title="${this.dataIt(d)}: ${giorni[d]} versioni">
      <i style="height:${Math.round(giorni[d] / max * 100)}%"></i><small>${d.slice(8)}/${d.slice(5, 7)}</small><b>${giorni[d]}</b></div>`).join('');
    const primo = this.el[this.el.length - 1] || {}, ultimo = this.el[0] || {};
    return `<div class="vr-riep">
      <div><b>${this.el.length}</b><small>versioni</small></div>
      <div><b>${Object.keys(giorni).length}</b><small>giorni di lavoro</small></div>
      <div><b>${this.dataIt(primo.data || '----')}</b><small>prima (${U.esc(primo.versione || '')})</small></div>
      <div><b>${this.dataIt(ultimo.data || '----')} ${U.esc((ultimo.ora || '').slice(0, 5))}</b><small>ultima (${U.esc(ultimo.versione || '')})</small></div>
    </div>
    <div class="vr-grafico">${barre}</div>
    <div class="vr-tipi">${Object.entries(tipi).map(([t, n]) => `<button class="b piccolo ${this.tipo === t ? 'primario' : ''}"
      onclick="Versioni.tipo = Versioni.tipo === '${U.esc(t)}' ? '' : '${U.esc(t)}'; Versioni.disegna()">${U.esc(t)} ${n}</button>`).join('')}</div>`;
  },

  confronto(){
    const opz = sel => this.el.map(v => `<option ${v.versione === sel ? 'selected' : ''}>${U.esc(v.versione)}</option>`).join('');
    let [da, a] = [this.da, this.a]; if(this.cmp(da, a) > 0) [da, a] = [a, da];
    const tra = this.el.filter(v => this.cmp(v.versione, da) > 0 && this.cmp(v.versione, a) <= 0);
    const file = {}; tra.forEach(v => v.file.forEach(f => { file[f] = (file[f] || 0) + 1; }));
    return `<details class="vr-conf"><summary>Confronta due versioni</summary>
      <p>Da <select onchange="Versioni.da = this.value; Versioni.disegna(true)">${opz(this.da)}</select>
         a <select onchange="Versioni.a = this.value; Versioni.disegna(true)">${opz(this.a)}</select></p>
      <p class="cl-origine">${tra.length} versioni in mezzo${tra.length ? ', dal ' + this.dataIt(tra[tra.length - 1].data) + ' al ' + this.dataIt(tra[0].data) : ''}.
        File toccati: ${Object.entries(file).sort((x, y) => y[1] - x[1]).map(([f, n]) => '<code>' + U.esc(f) + '</code>×' + n).join(' ') || 'nessuno'}</p>
      ${tra.map(v => `<div class="vr-riga"><b>${U.esc(v.versione)}</b> <small>${this.dataIt(v.data)} ${U.esc(v.ora.slice(0, 5))} · ${U.esc(v.tipo)}</small>
        — ${U.esc(this.punti(v.dettaglio)[0].slice(0, 160))}${v.dettaglio.length > 160 ? '…' : ''}</div>`).join('')}
    </details>`;
  },

  disegna(confAperto){
    const f = this.filtrate();
    modale(`<h2>Storico versioni <small class="cl-origine">tracciato con VgdV_Log</small></h2>
      ${this.riepilogo()}
      <input id="vr-cerca" placeholder="Cerca in versioni, modifiche, richieste e file…" value="${U.esc(this.cerca)}"
        oninput="Versioni.cerca = this.value; Versioni.lista()">
      ${this.confronto()}
      <div id="vr-lista"></div>`);
    if(confAperto) document.querySelector('.vr-conf').open = true;
    this.lista();
  },

  lista(){
    const f = this.filtrate(), el = document.getElementById('vr-lista');
    if(!el) return;
    let giorno = '';
    el.innerHTML = f.length ? f.map(v => {
      const sep = v.data !== giorno ? `<h3 class="vr-giorno">${this.dataIt(v.data)}</h3>` : '';
      giorno = v.data; return sep + this.voce(v);
    }).join('') : '<div class="vuoto-msg">Nessuna versione corrisponde.</div>';
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .vr-riep{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin:8px 0}
  .vr-riep div{background:var(--carta,#fff);border:1px solid #0001;border-radius:10px;padding:8px 10px}
  .vr-riep b{display:block;font-size:16px}.vr-riep small{color:var(--tenue)}
  .vr-grafico{display:flex;gap:4px;align-items:flex-end;height:90px;margin:10px 0;overflow-x:auto}
  .vr-barra{flex:1;min-width:30px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;position:relative}
  .vr-barra i{width:70%;background:#1d4ed8aa;border-radius:4px 4px 0 0;min-height:3px}
  .vr-barra small{font-size:10px;color:var(--tenue)}.vr-barra b{position:absolute;top:0;font-size:10px}
  .vr-tipi{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
  #vr-cerca{width:100%;box-sizing:border-box;margin:4px 0 8px}
  .vr-conf{margin:6px 0 10px}.vr-conf summary{cursor:pointer;font-weight:600}
  .vr-riga{font-size:13px;padding:3px 0;border-bottom:1px dashed #0001}
  .vr-giorno{margin:14px 0 6px;font-size:14px;color:var(--tenue)}
  .vr-voce{border-left:4px solid;padding:6px 10px;margin:6px 0;background:var(--carta,#fff);border-radius:0 8px 8px 0}
  .vr-testa{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.vr-testa small{color:var(--tenue)}
  .vr-voce ul{margin:6px 0;padding-left:18px;font-size:13px}
  .vr-prompt{font-size:12px;font-style:italic;color:var(--tenue);margin:4px 0}
  .vr-vai{display:flex;gap:6px;margin:4px 0}
  .vr-file code{font-size:11px;background:#0000000d;padding:1px 5px;border-radius:4px}`;
  document.head.appendChild(st);
})();
