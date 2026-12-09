/* v3.3.0 — sito informativo: per profilo simulazioni (finanziamenti 2026), calendario, FAQ, consigli, guide in PDF/Word */
let D = {}, guide = [];
const euro = n => n.toLocaleString('it-IT', {style:'currency', currency:'EUR', maximumFractionDigits:2});
const num = s => parseFloat(String(s || '').replace(/[^\d,]/g, '').replace(',', '.')) || 0;
const sezione = (id, t, sub, html) => `<section id="${id}"><h2>${t}</h2>${sub ? `<p class="sub">${sub}</p>` : ''}${html}</section>`;

const FAQ = {
  condominio: [
    ['Serve l\'unanimità per il finanziamento?', 'No: si delibera con le maggioranze previste per i lavori. Chi non vuole il finanziamento può pagare la sua quota subito; la pratica si fa per l\'importo restante.'],
    ['Cosa costa il tasso zero?', 'Non ci sono interessi (TAN 0%). Restano le spese: istruttoria {istr} compresa nell\'importo, bollo {bollo} sulla prima rata, incasso {inc} per rata. Il TAEG è nella simulazione e nel SECCI.'],
    ['Si può estinguere prima?', 'Sì, chiedendo alla banca il conteggio: con il tasso zero non si risparmiano interessi, restano solo le spese di incasso.'],
    ['E se cambia l\'amministratore?', 'L\'uscente comunica alla banca i contatti del nuovo, che deposita documenti, verbale di nomina e firma sul conto.'],
    ['Cosa succede se l\'assemblea salta?', 'Serve la seconda convocazione: per questo, per restare nel 2026, conviene convocare entro fine novembre.']],
  privato: [
    ['Quanto posso finanziare?', 'Da {pmin} a {pmax}, da {prmin} a {prmax} rate mensili, con acconto del {pacc}.'],
    ['Quando pago la prima rata?', 'La prima rata arriva {prima}.'],
    ['Posso avere anche la detrazione?', 'Sì, se i requisiti ci sono: il pagamento va fatto con bonifico «parlante». Il commercialista conferma il suo caso.'],
    ['Il tecnico riceve soldi?', 'No: i pagamenti avvengono solo con addebito o bonifico bancario.']]
};
const CONSIGLI = {
  condominio: [['Prima dell\'assemblea', 'Fate girare foto e verbale del sopralluogo: i condòmini decidono meglio se vedono il problema.'], ['In assemblea', 'Mettete a verbale anche il finanziamento con la frase richiesta dalla banca: si evita una seconda assemblea.'], ['Dopo le piogge', 'Fate battere frontalini e cornicioni: i distacchi aumentano nei giorni successivi.'], ['Programmate', 'Un piano di manutenzione nel tempo costa meno delle urgenze.']],
  privato: [['Prima dei lavori', 'Liberate balconi e terrazzi dagli oggetti: si lavora prima e meglio.'], ['Durante', 'Le finestre si possono aprire: chiedete agli operatori quando passano davanti alla vostra.'], ['Dopo', 'Conservate fatture e bonifici per la detrazione.'], ['Ogni autunno', 'Pulizia di gronde e pluviali: è la prima difesa dalle infiltrazioni.']],
  altro: [['Sopralluogo', 'Con foto, verbale e, se serve, rilievo fotografico in quota.'], ['Documentazione', 'Report e archivio fotografico per pratiche, perizie e progettisti.'], ['Accessi', 'Su fune non servono ponteggi davanti agli ingressi: l\'attività resta aperta.'], ['Edifici vincolati', 'Si lavora sul progetto e con le autorizzazioni del caso.']]
};
const t = s => s.replace('{istr}', D.costi.istruttoria).replace('{bollo}', D.costi.bollo).replace('{inc}', D.costi.incasso)
  .replace('{pmin}', D.privato.min).replace('{pmax}', D.privato.max).replace('{prmin}', D.privato.rate_min).replace('{prmax}', D.privato.rate_max)
  .replace('{pacc}', D.privato.acconto).replace('{prima}', D.privato.prima_rata);

function simCondominio(){
  return `<div class="sim"><label>Importo dei lavori (€)<input id="s-imp" type="number" value="30000" step="500"></label>
    <label>Numero di rate<select id="s-n">${[19, 24, 36, 48, 60].map(n => `<option ${n === 36 ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
    <label>Millesimi del condòmino<input id="s-mil" type="number" value="50" step="1"></label>
    <label>Tipo<select id="s-tipo"><option value="condominio">Lavori (10–200 k€)</option><option value="urgenza">Urgenza (10–15 k€)</option></select></label>
    <div class="ris" id="s-ris"></div></div>`;
}
function calcola(){
  const imp = +document.getElementById('s-imp').value || 0, n = +document.getElementById('s-n').value, mil = +document.getElementById('s-mil').value || 0;
  const c = D[document.getElementById('s-tipo').value], istr = num(D.costi.istruttoria), inc = num(D.costi.incasso);
  const rataCond = (imp + istr) / n + inc, quota = imp * mil / 1000, rataQuota = rataCond * mil / 1000;
  const avv = [];
  if(imp < num(c.min) || imp > num(c.max)) avv.push(`L'importo deve stare fra ${c.min} e ${c.max}.`);
  if(quota > num(c.max_condomino)) avv.push(`La quota del condòmino supera il massimo di ${c.max_condomino}.`);
  if(rataQuota > num(c.rata_max)) avv.push(`La rata del condòmino supera il massimo di ${c.rata_max}.`);
  document.getElementById('s-ris').innerHTML = `<div>Rata del condòmino (${mil} millesimi)</div><div class="v">${euro(rataQuota)} al mese</div>
    <div>Rata totale del condominio: <b>${euro(rataCond)}</b> · quota lavori del condòmino: <b>${euro(quota)}</b> · TAN 0%</div>
    ${avv.map(a => `<div class="avv">⚠ ${a}</div>`).join('')}<p class="nota">Stima con istruttoria ${D.costi.istruttoria} e incasso ${D.costi.incasso} per rata; il bollo ${D.costi.bollo} si aggiunge alla prima rata. Finanziamento di ${D.banca.nome}, soggetto ad approvazione.</p>`;
}
function calendario(){
  return `<div class="cal"><div><b>Entro fine novembre 2026</b><br>Convocare l'assemblea (almeno 5 giorni prima della riunione), con il preventivo e la proposta di finanziamento.</div>
  <div><b>Se la prima convocazione va deserta</b><br>Seconda convocazione nei giorni seguenti: il margine serve a questo.</div>
  <div><b>Subito dopo la delibera</b><br>Conferma d'ordine o contratto, pratica di finanziamento, acconto.</div>
  <div><b>Entro il 31 dicembre 2026</b><br>Bonifico del condominio: è la data che conta per la detrazione 2026 sulle parti comuni.</div>
  <div><b>Dal 2027</b><br>Aliquote oggi previste più basse, nulla di confermato.</div></div>`;
}
function guideHtml(filtro){
  const l = guide.filter(m => filtro.test(m.nome));
  return `<div class="doc">${l.flatMap(m => m.file.filter(f => /informativa/.test(f)).map(f => `<a href="/api/vetrina/file?p=${encodeURIComponent(f)}" target="_blank">📄 ${esc(m.titolo)} · ${f.split('.').pop().toUpperCase()}</a>`)).join('') || 'Nessuna guida.'}</div>`;
}
function aggiornaProfilo(p){
  if(!D.costi) return;
  const cond = p === 'amministratore' || p === 'condomino', priv = p === 'privato';
  const faq = cond ? FAQ.condominio : priv ? FAQ.privato : [];
  const cons = cond ? CONSIGLI.condominio : priv ? CONSIGLI.privato : CONSIGLI.altro;
  let h = '';
  if(cond) h += sezione('sim', p === 'amministratore' ? 'Simulazione per l\'assemblea' : 'Quanto pago io', 'Finanziamento al condominio a tasso zero, condizioni 2026: rata divisa per millesimi.', simCondominio())
            + sezione('tempi', 'I tempi per restare nelle detrazioni 2026', '', calendario());
  if(priv) h += sezione('sim', 'Pagare a rate i lavori di casa', '', `<div class="sim"><div class="ris"><div>Importi da</div><div class="v">${esc(D.privato.min)} a ${esc(D.privato.max)}</div>
    <div>da ${esc(D.privato.rate_min)} a ${esc(D.privato.rate_max)} rate mensili · acconto ${esc(D.privato.acconto)} · prima rata ${esc(D.privato.prima_rata)}</div>
    <p class="nota">Il tasso e la rata esatta li calcola ${esc(D.banca.nome)} nella simulazione personalizzata, che le preparo io.</p></div></div>`);
  if(faq.length) h += sezione('faq', 'Domande frequenti', '', faq.map(([q, a]) => `<details><summary>${esc(q)}</summary><p>${esc(t(a))}</p></details>`).join(''));
  h += sezione('consigli', 'Consigli', '', `<div class="cons">${cons.map(([a, b]) => `<div><b>${esc(a)}</b><br>${esc(b)}</div>`).join('')}</div>`);
  h += sezione('perche', 'Perché non rimandare', '', `<div class="perche">${Sito.STIMOLI.filter(s => !p || s.per.includes(p)).map(s => `<article class="${s.urg ? 'urg' : ''}"><h3>${esc(s.t)}</h3><p>${esc(s.p)}</p><button class="btn" onclick="Sito.approfondisci('${s.id}')">Approfondisci</button></article>`).join('')}</div>`);
  h += sezione('guide', 'Le guide complete', 'Da leggere con calma o da girare ai condòmini.', guideHtml(cond ? /condomini|urgenza|servizi/ : priv ? /privati|servizi/ : /servizi/));
  h += `<p class="nota">${esc(D.note_legali || '')}</p>`;
  document.getElementById('corpo').innerHTML = h;
  if(cond){ ['s-imp', 's-n', 's-mil', 's-tipo'].forEach(i => document.getElementById(i).oninput = calcola); calcola(); }
}
function apriRichiesta(){ location.href = '/vetrina.html#richiesta'; }
(async () => {
  try { D = await (await fetch('/api/vetrina/dati')).json(); guide = (await (await fetch('/api/vetrina')).json()).argomenti || []; } catch(e){}
  aggiornaProfilo(Sito.profilo); Sito.chiedi(); Sito.rotazione();
})();
