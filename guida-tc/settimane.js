/* v3.63.0 — 📊 Settimane (in Numeri): i sottoprodotti settimana per settimana (venerdì → giovedì),
   fatto / previsto / obiettivo; con un clic sulla casella l'elenco con contatto e referente.
   I 10 sottoprodotti del mansionario (v3.64.0). Dati: /api/settimane (settimane.py). */
const Settimane = {
  d: null, aperta: null, scelta: null,

  async render(){
    this.d = await API.get('/settimane');
    const d = this.d;
    if(d.errore) return `<p class="cl-origine">${U.esc(d.errore)}</p>`;
    const ss = d.settimane.filter(w => w.dal >= '2026-09-04');
    const gg = s => s.slice(8, 10) + '/' + s.slice(5, 7);
    // v3.63.1: per ogni settimana passata Fatto | su gestionale | Previsto; per le future solo Previsto
    const euro = k => k === 'valoreChiusure';
    const f = (k, x) => euro(k) ? (x ? Math.round(x).toLocaleString('it-IT') + ' €' : '0') : x;
    const colore = (w, k) => {
      const c = w.conti[k], ob = w.obiettivi[k];
      if(ob == null) return '';
      return c.fatto >= ob ? 'st-ok' : c.fatto + c.previsto >= ob ? 'st-forse' : 'st-no';
    };
    const clic = (w, k) => `onclick="Settimane.apri('${w.dal}','${k}')" style="cursor:pointer"`;
    const celle = (w, k) => {
      const c = w.conti[k], ob = w.obiettivi[k], col = colore(w, k), sel = this.aperta === w.dal + k ? 'st-sel' : '';
      const obb = ob != null ? `<br><small class="cl-origine">/ ${f(k, ob)}</small>` : '';
      const prev = `<td class="st-c st-prev ${w.futura ? col : ''} ${sel}" ${clic(w, k)} title="previsto">${c.previsto ? '<b>' + f(k, c.previsto) + '</b>' : '<span class="cl-origine">0</span>'}${w.futura ? obb : ''}</td>`;
      if(w.futura) return prev;
      const alb = euro(k) || k === 'chiusure' ? '<span class="cl-origine">—</span>'
        : `<span class="${c.caricato < c.fatto ? 'st-manca' : ''}" title="${c.fatto - c.caricato} da caricare">${c.caricato}</span>`;
      return `<td class="st-c ${col} ${sel}" ${clic(w, k)} title="fatto"><b>${f(k, c.fatto)}</b>${obb}</td><td class="st-c st-alb">${alb}</td>${prev}`;
    };
    const testa = ss.map(w => `<th colspan="${w.futura ? 1 : 3}" class="st-sett ${w.corrente ? 'st-ora' : ''}">${w.corrente ? 'questa · ' : w.futura && ss[ss.indexOf(w) - 1] && ss[ss.indexOf(w) - 1].corrente ? 'prossima · ' : ''}${gg(w.dal)}–${gg(w.al)}${w.piano ? ` <small>(piano sett. ${w.piano})</small>` : ''}</th>`).join('');
    const sotto = ss.map(w => w.futura ? '<th class="st-sub">Previsto</th>' : '<th class="st-sub">Fatto</th><th class="st-sub">su gestionale</th><th class="st-sub">Previsto</th>').join('');
    const righe = d.sp.map(k => `<tr><th>${d.nomi[k]}</th>${ss.map(w => celle(w, k)).join('')}</tr>`).join('');
    const df = Object.entries(d.daFissare).filter(([, v]) => v.length);
    return `<p class="occhiello">Settimane dal <b>venerdì al giovedì</b>, come il piano di battaglia. Per ogni settimana: <b>Fatto</b> (sotto, l'obiettivo) · <b>su gestionale</b> (in rosso se manca da caricare) · <b>Previsto</b> (in agenda, non ancora fatto).
        🟢 raggiunto · 🟡 ci si arriva con il previsto · 🔴 sotto anche con il previsto. Clic su una casella per i nomi.</p>
      <div class="box" style="overflow-x:auto"><table class="tabdati st-tab"><thead><tr><th rowspan="2"></th>${testa}</tr><tr>${sotto}</tr></thead><tbody>${righe}</tbody></table></div>
      <div id="st-dett">${this.aperta ? this.dettaglio() : ''}</div>
      <div class="box" id="st-nomi">${this.nomi()}</div>
      ${df.length ? `<div class="box"><h3>🗓 Da fissare <small class="cl-origine">potenziale: non ha ancora una data</small></h3>
        ${df.map(([k, v]) => `<h4>${d.nomi[k]} (${v.length})</h4>${this.tabella(v)}`).join('')}</div>` : ''}
      <div class="box"><h3>✍️ Delibere, venduto e incassato su gestionale <small class="cl-origine">${U.esc(d.albertFonte || 'Tabella Clienti')} · cumulativi, solo i clienti che ho sentito dal 07/09</small></h3>
        ${d.albert.length ? `<table class="tabdati"><thead><tr><th>Contatto</th><th>Referente</th><th>Responsabile gestionale</th><th>Preventivato</th><th>Deliberato</th><th>Fatturato</th><th>Incassato</th></tr></thead><tbody>
          ${d.albert.map(a => `<tr><td>${this.link(a)}</td><td><small>${U.esc(a.referente)}</small></td><td><small>${U.esc((a.responsabile || '').split('@')[0])}</small></td>
            ${['preventivato', 'deliberato', 'fatturato', 'incassato'].map(x => `<td style="text-align:right">${Math.round(a[x]).toLocaleString('it-IT')} €</td>`).join('')}</tr>`).join('')}
        </tbody></table>` : '<p class="cl-origine">Nessun dato.</p>'}</div>`;
  },

  /* v3.63.2: dettaglio nome per nome di incontri, richieste, sopralluoghi e preventivi della settimana scelta */
  nomi(){
    const d = this.d, ss = d.settimane.filter(w => w.dal >= '2026-09-04');
    const cor = ss.find(w => w.corrente) || ss[ss.length - 1];
    const sel = this.scelta || cor.dal;
    const w = ss.find(x => x.dal === sel) || cor;
    const gg = s => s.slice(8, 10) + '/' + s.slice(5, 7);
    const opz = ss.map(x => `<option value="${x.dal}" ${x.dal === w.dal ? 'selected' : ''}>${x.corrente ? 'questa · ' : ''}${gg(x.dal)}–${gg(x.al)}</option>`).join('');
    const blocco = k => {
      const v = w.fatti[k].concat(w.previsti[k].map(x => Object.assign({}, x, {stato: 'previsto · ' + (x.stato || '')})));
      const ob = w.obiettivi[k];
      return `<h4>${d.nomi[k]} · fatti ${w.fatti[k].length} · previsti ${w.previsti[k].length}${ob != null ? ' · obiettivo ' + ob : ''}</h4>
        ${v.length ? this.tabella(v) : '<p class="cl-origine">Nessuno.</p>'}`;
    };
    return `<h3>📋 Nome per nome <select onchange="Settimane.scelta=this.value;document.getElementById('st-nomi').innerHTML=Settimane.nomi()">${opz}</select></h3>
      ${['appNuovi', 'incNuovi', 'incClienti', 'richieste', 'sopralluoghi', 'preventivi'].map(blocco).join('')}`;
  },

  link(x){
    return x.clienteId ? `<a href="#" onclick="Albert.apri('clienti','${U.esc(x.clienteId)}');return false">${U.esc(x.contatto || '—')}</a>` : U.esc(x.contatto || '—');
  },

  tabella(v){
    return `<table class="tabdati"><thead><tr><th>Data</th><th>Contatto</th><th>Referente</th><th>Luogo</th><th>Stato</th><th>Nota</th></tr></thead><tbody>
      ${v.slice().sort((a, b) => (a.data + a.ora).localeCompare(b.data + b.ora)).map(x => `<tr>
        <td style="white-space:nowrap">${x.data ? U.esc(x.data.slice(8, 10) + '/' + x.data.slice(5, 7)) : '—'} ${U.esc(x.ora || '')}</td>
        <td>${this.link(x)}${x.ruolo ? `<br><small class="cl-origine">${U.esc(x.ruolo)}</small>` : ''}</td>
        <td><small>${U.esc(x.referente || '—')}</small></td><td><small>${U.esc(x.luogo || '')}</small></td>
        <td><small>${U.esc(x.stato || '')}</small></td><td><small>${U.esc(x.testo || '')}</small></td></tr>`).join('')}
    </tbody></table>`;
  },

  dettaglio(){
    const [dal, k] = [this.aperta.slice(0, 10), this.aperta.slice(10)];
    const w = this.d.settimane.find(x => x.dal === dal);
    if(!w) return '';
    const tit = `${this.d.nomi[k]} · settimana ${dal.slice(8, 10)}/${dal.slice(5, 7)}–${w.al.slice(8, 10)}/${w.al.slice(5, 7)}`;
    if(k === 'telefonate'){   // (le telefonate su nuovi / su clienti ora hanno i nomi)
      const giorni = Object.entries(w.telPerGiorno).sort();
      return `<div class="box"><h3>${tit}</h3><p>${giorni.length ? giorni.map(([g, n]) => `<b>${U.data(g)}</b>: ${n}`).join(' · ') : 'Nessuna telefonata registrata.'}
        ${w.telPreviste ? `<br>In agenda: <b>${w.telPreviste}</b> chiamate da fare.` : ''}</p></div>`;
    }
    return `<div class="box"><h3>${tit} <button class="b piccolo fantasma" onclick="Settimane.apri()">✕</button></h3>
      ${w.fatti[k].length ? `<h4>Fatti (${w.fatti[k].length})</h4>${this.tabella(w.fatti[k])}` : ''}
      ${w.previsti[k].length ? `<h4>Previsti (${w.previsti[k].length})</h4>${this.tabella(w.previsti[k])}` : ''}</div>`;
  },

  apri(dal, k){
    this.aperta = dal ? (this.aperta === dal + k ? null : dal + k) : null;
    document.querySelectorAll('.st-c').forEach(td => td.classList.remove('st-sel'));
    const el = document.getElementById('st-dett');
    if(el){ el.innerHTML = this.aperta ? this.dettaglio() : ''; if(this.aperta) el.scrollIntoView({behavior:'smooth', block:'start'}); }
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = '.st-tab th,.st-tab td{text-align:center;padding:6px 8px;white-space:nowrap}.st-tab tbody th{text-align:left}.st-ok{background:#dcfce7}.st-forse{background:#fef9c3}.st-no{background:#fee2e2}.st-ora{background:#1e3a8a;color:#fff}.st-sel{outline:3px solid #1e3a8a}.st-sett{border-left:3px solid #1e3a8a}.st-sub{font-size:11px;font-weight:600}.st-alb{background:#f1f5f9}.st-prev{background:#eff6ff;border-right:3px solid #1e3a8a}.st-manca{color:#dc2626;font-weight:700}';
  document.head.appendChild(st);
})();
