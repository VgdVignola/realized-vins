/* Salute di VinS — v2 fase 1. Un semaforo per ogni servizio (server, Gemini, https, mail, Google,
   WhatsApp, script gestionale, disco, copie sparse), «Ripara» e le REGOLE di lavoro modificabili. */
const Salute = {
  async render(){
    let r;
    try { r = await API.get('/salute'); } catch(e){ return '<h1>Salute di VinS</h1><div class="vuoto-msg">Server non raggiungibile.</div>'; }
    const col = {verde:'#16a34a', giallo:'#d97706', rosso:'#dc2626'};
    return `<h1>Salute di VinS</h1>
      <p class="occhiello">Se qualcosa è giallo o rosso, a destra c’è cosa fare.</p>
      <div class="scheda"><table class="tab"><tbody>${r.voci.map(x => `<tr>
        <td style="width:28px"><span style="display:inline-block;width:14px;height:14px;border-radius:50%;background:${col[x.stato]}"></span></td>
        <td><b>${U.esc(x.nome)}</b><br><small class="cl-origine">${U.esc(x.dettaglio)}</small></td>
        <td><small>${x.stato === 'verde' ? '' : U.esc(x.rimedio || '')}</small></td></tr>`).join('')}</tbody></table>
        <div class="azioni"><button class="b primario" onclick="Salute.ripara()">🧰 Ripara (riordina le copie)</button>
          <button class="b" onclick="riavviaServer(this)">⟳ Riavvia server</button>
          <button class="b" onclick="vaiA('salute')">↻ Ricontrolla</button></div></div>
      <h2>Avviso se il server si ferma</h2>
      <div class="scheda"><p>Ogni 5 minuti VinS dice «sono vivo» a un servizio fuori dal PC. Se il segnale manca, il servizio ti scrive. Non riceve dati di clienti o Comuni.</p>
        <div class="campo"><label for="sal-battito">Indirizzo dato dal servizio</label><input id="sal-battito" type="url" autocomplete="off" placeholder="https://hc-ping.com/…"></div>
        <div class="azioni"><button class="b primario" onclick="Salute.battito()">Salva e prova</button><button class="b" onclick="Salute.battito(true)">Spegni</button></div></div>
      <h2>Regole di lavoro</h2>
      <p class="occhiello">Valgono per tutta la dashboard: orari, riunioni fisse, valori di gestionale (nota massima, motivo, ramo, categoria), sconto del mese, manutenzione. File: <code>REGOLE.json</code>.</p>
      <div class="scheda"><textarea id="sal-regole" rows="18" class="mono" style="width:100%">${U.esc(JSON.stringify(r.regole || {}, null, 2))}</textarea>
        <div class="azioni"><button class="b primario" onclick="Salute.salvaRegole()">Salva le regole</button></div></div>`;
  },
  async battito(spegni){
    const u = spegni ? '' : document.getElementById('sal-battito').value.trim();
    if(!spegni && !u) return avviso('Incolla prima l’indirizzo', 'err');
    if(spegni && !confirm('Spegnere l’avviso? Se il PC si ferma non lo saprai.')) return;
    const r = await API.post('/battito', {indirizzo: u});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(spegni ? 'Avviso spento' : r.esito === 'ok' ? 'Segnale arrivato: avviso attivo' : 'Indirizzo salvato, ma il segnale è ' + r.esito, spegni || r.esito === 'ok' ? 'ok' : 'err');
    vaiA('salute');
  },
  async ripara(){
    const r = await API.post('/salute/ripara', {});
    avviso(r.errore || ('Copie riordinate: ' + r.spostati + ' spostate in _backup, ' + r.cancellati + ' vecchie eliminate'), r.errore ? 'err' : 'ok');
    vaiA('salute');
  },
  async salvaRegole(){
    let x;
    try { x = JSON.parse(document.getElementById('sal-regole').value); }
    catch(e){ return avviso('Il testo non è JSON valido: ' + e.message, 'err'); }
    const r = await API.post('/regole', {regole: x});
    if(r.errore) return avviso(r.errore, 'err');
    window.REGOLE_VINS = x;
    avviso('Regole salvate', 'ok');
  }
};
// le regole anche nel browser (calendario, avvisi)
(async () => { try { window.REGOLE_VINS = await API.get('/regole'); } catch(e){ window.REGOLE_VINS = {}; } })();
