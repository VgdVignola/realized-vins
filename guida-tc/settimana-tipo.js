/* Settimana tipo — v1.108.0. Il calendario fisso dell'ufficio: mostra e modifica le attività
   ricorrenti settimanali dell'Agenda (dati/agenda.json, le stesse sincronizzate con Google Calendar),
   non un archivio a parte. Sotto: gli obiettivi della settimana (gestionale) e gli eventi particolari
   delle prossime due settimane. Istruzioni: Hermes/Realized S.r.l./Tools/agenda/
   2026-09-27_vins_istruzioni-piano-settimanale-agenda.md */
const SettimanaTipo = {
  GIORNI: [[1, 'Lunedì'], [2, 'Martedì'], [3, 'Mercoledì'], [4, 'Giovedì'], [5, 'Venerdì'], [6, 'Sabato']],
  DALLE: 8, ALLE: 20, PX: 44,
  AREE: {Commerciale:'#1d6fb8', Incassi:'#c0392b', Cantiere:'#2e7d4f', Report:'#7c3aed',
         Amministrazione:'#5b6680', Contratto:'#b45309', Formazione:'#0e7490', Personale:'#9d174d'},
  // obiettivi della settimana dal resoconto gestionale (EDAC - gestionale 4): si aggiornano nel file di istruzioni
  OBIETTIVI: {settimana:'W40 · 28/09–02/10/2026', tel:13, app:6, inc:6, rich:3, sopr:3, prev:3, venduto:3937},

  async carica(){ /* i dati sono quelli dell'Agenda, già caricati */ },

  min(h){ const [a, b] = (h || '0:0').split(':').map(Number); return a * 60 + b; },
  hhmm(m){ return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); },
  it(ymd){ return ymd.split('-').reverse().join('/'); },

  // ricorrenti settimanali valide oggi o in futuro (le serie chiuse non si vedono)
  voci(){
    const oggi = Agenda.ymd(new Date());
    return (Agenda.dati.voci || []).filter(v => v.tipo === 'settimanale' && v.attiva !== false && (!v.al || v.al >= oggi));
  },

  corpo(){
    const oggiG = new Date().getDay(), ora = new Date(), nowMin = ora.getHours() * 60 + ora.getMinutes();
    const h = (this.ALLE - this.DALLE) * this.PX, righe = [];
    for(let o = this.DALLE; o <= this.ALLE; o++) righe.push(o);
    const voci = this.voci(), perArea = {};
    voci.forEach(v => perArea[v.area] = (perArea[v.area] || 0) + (v.durata || 0) * (v.giorni || []).length);
    const tot = Object.values(perArea).reduce((a, b) => a + b, 0);
    const col = g => {
      const el = voci.filter(v => (v.giorni || []).includes(g)).sort((a, b) => a.ora.localeCompare(b.ora));
      // blocchi sovrapposti affiancati
      const fine = [], pos = {};
      el.forEach(v => { const i = this.min(v.ora); let c = 0; while(fine[c] > i) c++; fine[c] = i + (v.durata || 30); pos[v.id] = c; });
      const nc = Math.max(1, fine.length);
      return `<div class="st-col ${g === oggiG ? 'oggi' : ''}" style="height:${h}px" onclick="SettimanaTipo.clicVuoto(event, ${g})">
        ${righe.map(o => `<div class="st-riga" style="top:${(o - this.DALLE) * this.PX}px"></div>`).join('')}
        ${g === oggiG && nowMin >= this.DALLE * 60 && nowMin <= this.ALLE * 60 ? `<div class="st-ora" style="top:${(nowMin - this.DALLE * 60) / 60 * this.PX}px"></div>` : ''}
        ${el.map(v => {
          const top = (this.min(v.ora) - this.DALLE * 60) / 60 * this.PX, alt = Math.max(18, (v.durata || 30) / 60 * this.PX - 2);
          const fino = v.al && v.al !== AG_FINE ? ' · fino al ' + this.it(v.al) : '';
          const fine = this.hhmm(this.min(v.ora) + (v.durata || 0));
          return `<div class="st-blocco q${v.q}" style="top:${top}px;height:${alt}px;left:calc(${pos[v.id] * 100 / nc}% + 2px);width:calc(${100 / nc}% - 4px);--c:${this.AREE[v.area] || '#5b6680'}"
              title="${U.esc(v.t + ' · ' + v.ora + '–' + fine + fino + (v.nota ? '\n' + v.nota : ''))}"
              onclick="event.stopPropagation();Agenda.editor('${v.id}')">
            <b>${U.esc(v.t)}</b><small>${v.ora}–${fine}${fino}</small></div>`;
        }).join('')}</div>`;
    };
    return `<div class="st-testa">
        <p class="tenue" style="margin:0">Le attività che si ripetono <b>ogni settimana</b>: sono le ricorrenze dell’Agenda
          (le stesse della Matrice e di Google Calendar). Clic su uno spazio vuoto per aggiungerne una, clic su un blocco per
          cambiarla o chiuderla. Regole e parametri: <code>Tools/agenda/2026-09-27_vins_istruzioni-piano-settimanale-agenda.md</code>.</p>
        <div class="azioni"><button class="b" onclick="window.print()">Stampa</button></div>
      </div>
      ${this.obiettivi()}
      <div class="st-leg">${Object.entries(perArea).sort((a, b) => b[1] - a[1]).map(([a, m]) =>
          `<span><i style="background:${this.AREE[a] || '#5b6680'}"></i>${a} · ${Math.round(m / 6) / 10} h</span>`).join('')}
        <span class="st-tot">Totale fisso: ${Math.round(tot / 6) / 10} h a settimana</span></div>
      <div class="st-cal">
        <div class="st-ore" style="height:${h}px">${righe.map(o => `<span style="top:${(o - this.DALLE) * this.PX}px">${String(o).padStart(2, '0')}:00</span>`).join('')}</div>
        ${this.GIORNI.map(([g, n]) => `<div class="st-giorno"><div class="st-nome ${g === oggiG ? 'oggi' : ''}">${n}</div>${col(g)}</div>`).join('')}
      </div>
      ${this.eventi()}`;
  },

  obiettivi(){
    const o = this.OBIETTIVI;
    const c = [['Telefonate', o.tel], ['Appuntamenti', o.app], ['Incontri', o.inc], ['Richieste', o.rich],
               ['Sopralluoghi', o.sopr], ['Preventivi', o.prev], ['Venduto', o.venduto.toLocaleString('it-IT') + ' €']];
    return `<div class="st-obiettivi"><div class="st-ob-tit">Obiettivi della settimana <small>${U.esc(o.settimana)} · da gestionale (obiettivo contratto)</small></div>
      <div class="st-ob-celle">${c.map(([n, v]) => `<div><b>${v}</b><span>${n}</span></div>`).join('')}</div>
      <div class="st-ob-nota">Piano di battaglia: <b>giovedì entro le 17:00</b>, xlsx compilato e caricato su gestionale · discussione <b>lunedì 9–11</b> ·
        verifica di metà settimana <b>mercoledì 16:30–18:00</b> in ufficio (RC Barbiero NA1).</div></div>`;
  },

  // eventi particolari: impegni «una volta» delle prossime 2 settimane; gli urgenti (Q1/Q3) evidenziati
  eventi(){
    const oggi = new Date(), a = Agenda.ymd(oggi), b = Agenda.ymd(Agenda.piu(oggi, 14));
    const el = (Agenda.dati.voci || []).filter(v => v.tipo === 'una' && v.data >= a && v.data <= b)
      .sort((x, y) => (x.data + (x.ora || '')).localeCompare(y.data + (y.ora || '')));
    return `<div class="st-eventi"><div class="st-ob-tit">Eventi particolari · prossime 2 settimane
        <button class="b piccolo" style="margin-left:10px" onclick="Agenda.editor()">+ Evento</button></div>
      ${el.length ? el.map(v => `<div class="st-ev ${v.q === 1 || v.q === 3 ? 'attenzione' : ''}" onclick="Agenda.editor('${v.id}')">
          <span>${v.q === 1 || v.q === 3 ? '⚠ ' : ''}${this.it(v.data)} ${v.ora || ''}</span>
          <b>${U.esc(v.t)}</b><small>${U.esc(v.nota || '')}</small></div>`).join('')
        : '<p class="tenue">Nessun evento particolare. Riunioni straordinarie, ferie, formazione, scadenze: inseriscile con «+ Evento».</p>'}</div>`;
  },

  // clic su uno spazio vuoto: nuovo impegno già impostato come ricorrenza settimanale di quel giorno e ora
  clicVuoto(ev, g){
    const m = Math.floor(ev.offsetY / this.PX * 2) * 30 + this.DALLE * 60;
    Agenda.editor(null, null, null, this.hhmm(m));
    const t = document.getElementById('ag-tipo'); if(!t) return;
    t.value = 'settimanale'; Agenda.campiTipo();
    document.querySelectorAll('[data-ag-g]').forEach(c => c.checked = +c.dataset.agG === g);
  }
};
