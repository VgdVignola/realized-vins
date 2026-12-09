/* 💶 Compenso e incassi — v3.5 fase 6 (18/10/2026). Regole dal contratto (AGENTS.md § 5):
   variabile = 9% della MLC se MLC ≤ 55% del valore, 11% se > 55%; matura a commessa completata e pagata.
   Acconti mensili 3% dell'incassato netto del mese (escluso l'ultimo incasso della pratica), pagati il 20 del mese dopo.
   Multiservizi sotto 20 k€: 5% del deliberato al primo SAL + 5% a produzione e incasso al 100%.
   Bonus regolarità: 2% dell'incassato del mese se insieme ≥80% volume incassato, ≥75% fatture gestite, ≥90% scadute 4 sett. rinegoziate.
   Stime indicative: i numeri veri sono su gestionale e Delta. */
const Compenso = {
  s:{valore:10000, mlc:55, multi:false, incassato:0, vol:0, fat:0, rin:0},
  euro(n){ return U.euro ? U.euro(n) : (Math.round(n * 100) / 100).toLocaleString('it-IT') + ' €'; },
  calcolo(v, mlcPerc, multi){
    if(multi && v < 20000) return {tipo:'Multiservizi < 20 k€', perc:'5% + 5%', primo:v * .05, saldo:v * .05, tot:v * .10};
    const mlc = v * mlcPerc / 100, p = mlcPerc > 55 ? .11 : .09;
    return {tipo:'Variabile su MLC', perc:(p * 100) + '% della MLC', mlc, tot:mlc * p};
  },
  async render(){
    const s = this.s; let off = [], kpi = {};
    try { off = (await API.get('/offerte')).elenco || []; } catch(e){}
    try { kpi = (await API.get('/pagamenti')).kpi || {}; } catch(e){}
    if(!s.incassato && kpi.incassatoMese) s.incassato = kpi.incassatoMese;
    const c = this.calcolo(+s.valore || 0, +s.mlc || 0, s.multi);
    const bonusOk = s.vol >= 80 && s.fat >= 75 && s.rin >= 90;
    const pratiche = off.filter(o => +o.totale > 0).map(o => ({o, c:this.calcolo(+o.totale, 55, +o.totale < 20000)}));
    const campo = (k, t, suf) => `<div class="campo"><label>${t}</label><input type="number" value="${s[k]}" onchange="Compenso.s.${k}=+this.value;vaiA('compenso')">${suf ? ' <small>' + suf + '</small>' : ''}</div>`;
    return `<h1>💶 Compenso e incassi</h1>
      <p class="occhiello">Stime dal contratto di consulenza: i valori veri di commesse, MLC e incassi sono su gestionale e Delta.</p>
      <section class="scheda"><h2 style="margin-top:0">🧮 Simulatore per una commessa</h2>
        <div class="griglia g3">${campo('valore', 'Valore della commessa (€)')}${campo('mlc', 'Marginalità lorda MLC (%)', 'minimo 55% sul preventivo')}
          <div class="campo"><label><input type="checkbox" ${s.multi ? 'checked' : ''} onchange="Compenso.s.multi=this.checked;vaiA('compenso')"> Multiservizi (sotto 20 k€)</label></div></div>
        <div class="box ${s.mlc < 55 && !s.multi ? 'giallo' : 'verde'}"><b>${c.tipo} · ${c.perc}</b><br>
          ${c.mlc !== undefined ? 'MLC ' + this.euro(c.mlc) + ' → provvigione <b>' + this.euro(c.tot) + '</b>' : 'al primo SAL <b>' + this.euro(c.primo) + '</b> + a saldo <b>' + this.euro(c.saldo) + '</b> = ' + this.euro(c.tot)}
          ${s.mlc < 55 && !s.multi ? '<br>⚠ Sotto il 55% di marginalità il preventivo non rispetta il mansionario.' : ''}</div></section>
      <section class="scheda"><h2 style="margin-top:0">📄 Preventivi emessi · provvigione stimata se deliberati</h2>
        ${pratiche.length ? `<table class="tab"><tr><th>Data</th><th>Cliente</th><th>Totale</th><th>Stima</th></tr>${pratiche.map(x => `<tr><td>${U.data(x.o.data)}</td><td>${U.esc(x.o.cliente)}</td><td>${this.euro(+x.o.totale)}</td><td>${this.euro(x.c.tot)} <small>(${x.c.tipo === 'Variabile su MLC' ? '9% su MLC 55%' : 'multiservizi'})</small></td></tr>`).join('')}
          <tr><th colspan="3">Totale potenziale</th><th>${this.euro(pratiche.reduce((t, x) => t + x.c.tot, 0))}</th></tr></table>` : '<div class="vuoto-msg">Nessun preventivo emesso con totale.</div>'}
        <p class="cl-origine">Ipotesi: MLC al 55% (9%); sotto 20 k€ calcolato come multiservizi. Matura a commessa completata e pagata.</p></section>
      <section class="scheda"><h2 style="margin-top:0">€ Acconti e bonus regolarità del mese</h2>
        <div class="griglia g4">${campo('incassato', 'Incassato netto del mese (€)')}${campo('vol', 'Volume incassato (%)', 'obiettivo ≥ 80')}${campo('fat', 'Fatture gestite (%)', '≥ 75')}${campo('rin', 'Scadute 4 sett. rinegoziate (%)', '≥ 90')}</div>
        <p>Acconto del mese (3%): <b>${this.euro(s.incassato * .03)}</b> · pagato il 20 del mese successivo, non è un minimo garantito.</p>
        <div class="box ${bonusOk ? 'verde' : 'giallo'}">Bonus regolarità (2%): <b>${bonusOk ? this.euro(s.incassato * .02) : 'non maturato'}</b>
          ${bonusOk ? '' : '<br><small>Servono insieme: volume ≥ 80% · fatture ≥ 75% · rinegoziate ≥ 90%.</small>'}</div>
        <p class="cl-origine">Dati dalla pagina Pagamenti: incassato del mese ${this.euro(kpi.incassatoMese || 0)} · scaduto ${this.euro(kpi.scaduto || 0)} · fatture scadute ${kpi.fattureScadute || 0}. Le condizioni complete del bonus sono a pag. 12 del contratto (non convertita).</p></section>`;
  },
};
