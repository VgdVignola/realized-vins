/* Libreria dei modelli — testi pronti da usare.
   I contenuti sono ripresi dal mansionario: dove il manuale detta le parole
   esatte (mail di sollecito, invio preventivo, telefonate) il testo è quello,
   con i segnaposto al posto dei nomi dell'esempio.

   Segnaposto disponibili:
     {{cliente}} {{studio}} {{condominio}} {{citta}} {{importo}} {{lavorazione}}
     {{fattura}} {{scadenza}} {{data}} {{protocollo}}
     {{io.nome}} {{io.ruolo}} {{io.telefono}} {{io.email}} {{io.sede}}
*/

const MODELLI = [

/* ============================== MAIL ============================== */
{
  id:'mail-invio-preventivo', gruppo:'mail', capitolo:6,
  nome:'Invio del preventivo via mail',
  quando:'Solo se non è proprio possibile consegnarlo a mano. Il mansionario è netto: la mail fa perdere l’occasione di gestire le obiezioni a caldo e di prendere altre richieste.',
  oggetto:'Preventivo {{condominio}}',
  corpo:`Gentile {{cliente}},

come da accordi, inoltro in allegato il preventivo di {{condominio}}.

Resto a sua completa disposizione per qualsiasi dubbio o chiarimento in merito e le confermo la mia disponibilità a presidiare l’assemblea di condominio qualora fosse necessario.

Attendo suoi aggiornamenti. Grazie.
Buon lavoro.

{{io.nome}}
{{io.ruolo}} — Realized
{{io.telefono}}`,
  dopo:'Dopo l’invio telefona sempre, per essere certo che l’abbia ricevuto e per commentarlo insieme. Mantieni sempre il controllo.'
},
{
  id:'mail-sollecito-1', gruppo:'mail', capitolo:8,
  nome:'Sollecito insoluto — primo invio',
  quando:'Quando non riesci a telefonargli né a incontrarlo. L’oggetto dev’essere chiaro e identificabile.',
  oggetto:'RILEVAZIONE INSOLVENZA {{condominio}}, PRIMO INVIO',
  corpo:`Gentile Cliente,

ricevo segnalazione dalla contabilità del mancato pagamento della fattura relativa al {{condominio}}.

La prego di volermi contattare a stretto giro per definire la posizione.

{{io.nome}}
{{io.ruolo}} — Realized`,
  dopo:'Se ottieni una nuova data, inseriscila subito come rinegoziazione nella sezione Credito del gestionale.'
},
{
  id:'mail-sollecito-3', gruppo:'mail', capitolo:8,
  nome:'Sollecito insoluto — invii successivi',
  quando:'Dal secondo invio in poi cambia anche il testo, non solo l’oggetto.',
  oggetto:'RILEVAZIONE INSOLVENZA {{condominio}}, TERZO INVIO',
  corpo:`Gentile Cliente,

faccio seguito alle mie precedenti per segnalare che risulta ancora insoluta la fattura già segnalata.

Si invita a voler provvedere entro 2 giorni dalla ricezione della presente.

{{io.nome}}
{{io.ruolo}} — Realized`
},
{
  id:'mail-sollecito-mora', gruppo:'mail', capitolo:8,
  nome:'Ultimo sollecito e preavviso di messa in mora',
  quando:'Solo ed esclusivamente quando si arriva all’ultimo sollecito. Prima di mandarla, parlane con il tuo RA.',
  oggetto:'RILEVAZIONE INSOLVENZA {{condominio}}, ULTIMO INVIO E PREAVVISO DI MESSA IN MORA',
  corpo:`Gentile Cliente,

con riferimento a quanto in oggetto, devo mio malgrado rilevare l’assenza di riscontro alle comunicazioni precedenti.

La invito a voler provvedere ENTRO E NON OLTRE 7 GIORNI DALLA RICEZIONE DELLA PRESENTE, indicando gli estremi del pagamento.

Devo anticipare che, inutilmente decorso il termine sopra indicato, non potremo escludere azioni dirette di recupero da parte dei ns. Uffici Legali.

Qualora avesse già provveduto, La invito a ritenere nulla la presente comunicazione.

{{io.nome}}
{{io.ruolo}} — Realized`,
  dopo:'Oltre i 30 giorni dalla scadenza senza incasso, rinegoziazione, piano di rientro o reclamo, la pratica può passare al Credit Manager: il compenso scende al 30%, e si annulla se va allo studio legale.'
},
{
  id:'mail-consegna-ra', gruppo:'mail', capitolo:7,
  nome:'Consegna della pratica al Responsabile Area',
  quando:'Appena ottenuta la firma, per far partire la programmazione e la fattura di acconto.',
  oggetto:'Pratica {{protocollo}} — {{condominio}}',
  corpo:`Ciao,

ti trasmetto la pratica firmata per la messa in programmazione.

Cliente: {{cliente}}
Cantiere: {{condominio}}
Intervento: {{lavorazione}}
Importo deliberato: {{importo}}

Richieste del cliente sulla data di esecuzione:
—

In allegato:
- Delibera firmata
- M-COM-4 Offerta economica
- EDXMCOM6 Documento di inizio lavori

Grazie.
{{io.nome}}`,
  dopo:'Poi verifica tu che la fattura di acconto venga pagata entro la scadenza, e comunque sempre prima dell’inizio dei lavori.'
},
{
  id:'mail-sconto-assemblea', gruppo:'mail', capitolo:7,
  nome:'Sconto per delibera entro fine mese',
  quando:'Quando l’assemblea è vicina a fine mese e l’offerta ha margine. Anticipa sempre per telefono. Da non trasformare in abitudine: perde credibilità.',
  oggetto:'Offerta prot. {{protocollo}} — {{condominio}}',
  corpo:`Gentile {{cliente}},

come anticipato telefonicamente, l’Azienda ha attivato a livello nazionale una campagna di sconto per le conferme d’ordine entro fine mese.

Le trasmetto quindi l’offerta aggiornata per {{condominio}}, con lo sconto già applicato e indicato in modo esplicito, così che possa riportarlo in assemblea.

Resto a disposizione per chiarimenti anche telefonici durante l’assemblea, qualora non potessi essere presente.

Cordiali saluti,
{{io.nome}}
{{io.telefono}}`
},
{
  id:'mail-rinegoziazione', gruppo:'mail', capitolo:8,
  nome:'Invio del documento di rinegoziazione',
  quando:'Subito dopo l’accordo telefonico sulla nuova data. Chiedi di firmarlo e rigirarlo in giornata.',
  oggetto:'Nuova data di pagamento — {{condominio}}',
  corpo:`Gentile {{cliente}},

come concordato poco fa al telefono, le allego il documento che formalizza la nuova data di pagamento per la fattura {{fattura}} relativa a {{condominio}}.

Nuova scadenza concordata: {{scadenza}}

La prego di restituirmelo firmato in giornata, così da poterlo trasmettere all’amministrazione.

La ringrazio della disponibilità.
{{io.nome}}
{{io.telefono}}`,
  dopo:'In alternativa valgono anche una sua mail che dichiara la nuova data, o lo screenshot del suo messaggio WhatsApp — non del tuo. Il documento va poi caricato su Albert.'
},

/* ========================== TELEFONATE ============================ */
{
  id:'tel-presentazione-diretta', gruppo:'telefonate', capitolo:4,
  nome:'Telefonata su nuovo — presentazione diretta',
  quando:'Dalle 9:00 alle 12:30, lunedì escluso. Presentati in massimo 10 secondi.',
  corpo:`TC: «Buongiorno, sono {{io.nome}} di Realized, parlo con l’Amministratore?»

Amm.: «Sì, buongiorno, mi dica.»

TC: «Avrei il piacere di fissare con lei un appuntamento, per conoscerla. La settimana prossima, martedì alle 10:00, sarei nella sua zona: potrebbe andare bene per lei?»

▸ Se dice sì → il gioco è fatto.

▸ Se dice «sono impegnato, mi mandi una mail»:
TC: «La capisco benissimo, sicuramente è indaffarato. Ma un caffè la rimetterebbe in corsa e le darebbe la giusta carica. Almeno ci conosciamo per il tempo di un caffè. Facciamo allora martedì?»

▸ Frasi d’impatto da usare nella presentazione:
«Siamo un’impresa edile su corda, 85 sedi in Italia, costi abbattuti, 0 ponteggi, tempi rapidi e occupazione del suolo pubblico ridotta alla sola area d’intervento.»`,
  dopo:'Ottenuto l’appuntamento, fatti dare 2-5 nominativi di altri colleghi amministratori. È la cosa più semplice e normale: non esiste che un amministratore non collabori con altri.'
},
{
  id:'tel-referral', gruppo:'telefonate', capitolo:4,
  nome:'Telefonata su nuovo — tramite referral',
  quando:'Il metodo che porta il rapporto telefonata/appuntamento vicino al 100%. Richiede preparazione.',
  corpo:`Nei primi 30 secondi «dimentica» chi sei e cosa fai. Non presentarti come venditore.

TC: «Buongiorno, sono {{io.nome}}. Vorrei parlare con l’Amm. Rossi Mario, ho avuto il suo nominativo dal collega Luca Bianchi, me lo può passare?»

Quando te lo passano: presentati (nome, cognome, azienda) e parla 10 secondi di Luca Bianchi — che lo hai incontrato, che trovando l’argomento molto interessante ti ha consigliato di parlare anche con lui delle vostre soluzioni alternative al ricambio nuovo.

Poi non dire altro e chiedi l’appuntamento.`,
  dopo:'Risultato atteso: 8 telefonate su 10 diventano un appuntamento, e 8 appuntamenti portano almeno 16 nuovi contatti.'
},
{
  id:'tel-segreteria', gruppo:'telefonate', capitolo:4,
  nome:'Quando risponde la segreteria',
  quando:'Nei studi affermati sono loro a ricevere per prime fatture, lamentele e richieste di intervento. Vanno fatte amiche.',
  corpo:`▸ Coinvolgila: una piccola spiegazione la rende partecipe e può cambiare la risposta abituale.

▸ Non chiedere l’appuntamento a lei: fatti passare l’amministratore, e da lì procedi.

▸ Se non te lo passa, fatti dire quando trovarlo, segnalo sul foglio e riprova la volta successiva.

▸ Se proprio non riesci: tanto di sorriso e saluto di cortesia. Ne hai tanti da chiamare, non perdere tempo.

▸ Se hai davanti una segretaria capace, trattala come se fosse l’amministratore e prova a farti dare l’appuntamento da lei. Spesso le più capaci sono figlie, parenti o partner: sono influenti.`,
  dopo:'Deve diventare un automatismo: telefono, risposta negativa, metto giù e ho già un altro numero da comporre. La cosa importante è essere costanti.'
},
{
  id:'tel-sollecito', gruppo:'telefonate', capitolo:8,
  nome:'Sollecito telefonico di una fattura',
  quando:'Appena si verifica l’irregolarità. Più tempestiva è l’azione, più azioni vincenti puoi mettere in campo.',
  corpo:`Prima qualche parola piacevole e personale, per distendere gli animi. Poi:

TC: «Mentre mi occupavo della chiusura delle mie pratiche, mi sono accorto che per il cantiere di {{condominio}} risulta una fattura non ancora pagata. Sono sicuro che, preso com’è lei da tante riunioni, assemblee e appuntamenti vari, le sarà sfuggito di mente… vero?»

…e si sta in silenzio.

Se si scusa:
TC: «Sono cose che capitano a chi è impegnato così tanto nel proprio mestiere! Non si preoccupi, sono qui giusto per aiutarla. Vogliamo scegliere insieme una nuova data di pagamento? Facciamo tra una settimana? Per le prossime volte, per supportarla al meglio, la chiamerò o le manderò un messaggio qualche giorno prima della scadenza della fattura, va bene?»

Se invece è un problema di budget:
TC: «La capisco bene! Posso solo immaginare lo sforzo che c’è dietro la sua attività nel recuperare i fondi per ottemperare ai lavori, spesso inevitabili e urgenti. Infatti non voglio assolutamente farle un sollecito, perché so che persona è lei! Facciamo così: visto l’ottimo rapporto che abbiamo, domani la vengo a trovare e studiamo insieme una soluzione, in modo da mantenere le condizioni economiche vantaggiose che le abbiamo riservato…»`,
  dopo:'Mai perdere la calma, e mai andare in scontro: il debitore non è l’amministratore, è il condominio. Il tuo compito è aiutarlo a gestire l’insolvenza del suo condominio.'
},

/* ======================= SCRIPT DI VENDITA ======================== */
{
  id:'vend-approccio', gruppo:'vendita', capitolo:5,
  nome:'Domande di approccio',
  quando:'Primo incontro. Ragiona come se non avessi nulla da vendere: non trattarlo da cliente, trattalo da amico.',
  corpo:`Sempre domande APERTE. Per approfondire: «in che senso?» oppure «mi faccia capire meglio».

- Sono molto curioso, è da molto tempo che fa questo lavoro? Le piace?
- Quale idea aveva quando ha iniziato? Era il suo sogno?
- Mi parli delle sue caratteristiche personali che l’hanno aiutata nella vita e nel lavoro.
- Come mai proprio questa azienda / settore? E perché proprio qui?
- Quali sono le persone che l’aiutano?
- Come riesce a conciliare lavoro e vita familiare?
- Cosa fa nel tempo libero? Quali sono le sue passioni, cosa la fa stare bene?
- Che consiglio darebbe a una persona che inizia il suo lavoro?
- Quali emozioni prova ripensando alla sua avventura di professionista?
- Secondo lei, come potrebbe aiutarla un fornitore edile?

Se è chiuso, distaccato o critico — non andare mai in scontro:
- «Lasciamo perdere ciò che potrò presentarle…»
- «La vedo non sereno, cosa la preoccupa?»
- «Se non è il momento opportuno possiamo ritrovarci un altro momento.»`,
  dopo:'Il risultato dell’approccio è un cliente che ha comprato il venditore, si fida di lui ed è disposto a parlargli dei suoi problemi. Se fai bene l’approccio, l’80% dei clienti comprerà.'
},
{
  id:'vend-indagine', gruppo:'vendita', capitolo:5,
  nome:'Indagine e peso emotivo',
  quando:'Quando è nata la sintonia. Non chiedergli mai il suo problema: lo devi scoprire.',
  corpo:`Fai emergere il peso emotivo che si porta dietro:

- Quanto le pesa / le costa questa cosa?
- Quanto la fa star male?
- Quante energie ci deve dedicare / ci investe?
- «La capisco bene, è un vero peccato non averla ancora risolta.»
- Quali sono le conseguenze spiacevoli o costose?

Usa il mirroring: copia le sue espressioni, il tono, la postura, e riutilizza le sue stesse parole.

CHIUDI L’INDAGINE CON IL RIASSUNTO — qui invece domande CHIUSE, che prevedano sempre il suo «sì»:
- «Quindi, se ho capito bene, lei mi diceva che vorrebbe risolvere questa cosa, vero?»
- «Desidera che noi le garantiamo che… vero?»
- «È importante per lei ottenere che… vero?»`
},
{
  id:'vend-stimolazione', gruppo:'vendita', capitolo:5,
  nome:'Domande di stimolazione',
  quando:'Dopo l’indagine. È la rincorsa prima del salto: più è forte, più la chiusura è facile.',
  corpo:`- Se lei risolvesse la cosa avrebbe questo vantaggio, sarebbe davvero bello vero? È un vero peccato che non abbia ancora risolto!
- Certo che se la cosa si risolvesse sarebbe una bella vittoria, vero? Peccato dover ancora rimandare…
- Si immagina come si sentirebbe? Questo, quello e quello sistemati: come si sentirebbe?
- E se invece continuasse come ora? Sarebbe un peccato dover accettare ancora quella situazione, vero?
- Come ha pensato di risolvere la problematica?
- Ha pensato a quanto le è costato? E se avesse fatto…?
- Molti suoi colleghi sono ancora così… però qualcuno intraprendente sta risolvendo in questo modo.
- Ha mai pensato che qualcuno la volesse aiutare, e non solo chiederle i budget?
- Cavolo, bisogna fare qualcosa, è d’accordo? Mica possiamo abbandonare, le pare?
- Pensi che bello sarà… (descrivi la scena ideale con forte emozione). Ma se l’immagina?
- Quanto valore acquisterebbe grazie al risultato ottenuto?`,
  dopo:'Dopo una buona stimolazione aspettati: «Lei ha soluzioni in merito?». In quel momento il cliente ti ha chiesto aiuto — e comincia la presentazione soluzione.'
},
{
  id:'vend-obiezioni', gruppo:'vendita', capitolo:7,
  nome:'Risposte alle obiezioni ricorrenti',
  quando:'Ricorda: se il cliente ti fa un’obiezione, è interessato alla tua offerta.',
  corpo:`▸ «IL PREZZO È TROPPO ALTO»
«Capisco perfettamente la sua sensazione, ma pensi che il suo problema sarà risolto in maniera definitiva, perché abbiamo individuato il suo problema e utilizziamo operai ultra specializzati e materiali eccellenti che garantiscono durabilità nel tempo. Il nostro interesse è renderla soddisfatto prima, durante e dopo i lavori, in modo che possa parlare bene di noi ad altri. Inoltre siamo una S.p.A., che esiste oggi ed esisterà anche domani: siamo a completa disposizione nella remota eventualità di problemi, per i quali interverremmo a titolo gratuito.»

▸ «RESTIAMO CON IL NOSTRO ATTUALE OPERATORE»
«Capisco, posso chiederle che cosa l’ha fatta propendere per questo operatore? Per noi i feedback sono importanti e ci permettono di migliorare costantemente.»

▸ «NON ABBIAMO BUDGET»
«Va bene, non ci aspettiamo che acquisti nulla in questo momento. Potrebbe esserci budget in futuro? Possiamo programmare una chiamata tra 15 giorni e ne riparliamo?»

▸ «CI DEVO PENSARE»
È un’obiezione falsa: significa «non sento che hai capito la mia vera esigenza». Una volta che te ne vai, NON farà l’ordine. Torna in indagine, fai domande aggiuntive e riparti dalla piramide rovesciata.

▸ «DEVO PORTARLO IN ASSEMBLEA»
Offri subito di accompagnarlo: saremo noi a rispondere ai quesiti dei condomini, tecnici e non, sollevandolo da un compito che altrimenti spetterebbe a lui.

▸ «DIPENDE DA QUANDO POTETE FARMI IL LAVORO, HO URGENZA»
«Proprio perché ho capito subito la sua esigenza di fare i lavori il prima possibile, mi sono già confrontato con il mio responsabile, il quale mi ha riservato una squadra a sua completa disposizione in questa settimana; ma per bloccarla ho necessità di inoltrare tutta la documentazione firmata entro oggi.»
(Parlane sempre prima con il tuo RA e documentati sulla programmazione cantieri.)`
},
{
  id:'vend-assemblea', gruppo:'vendita', capitolo:7,
  nome:'Risposte in assemblea di condominio',
  quando:'Partecipando direttamente hai il 90% di probabilità di portare a casa il lavoro.',
  corpo:`Quando qualcuno dice «io sono scettico sui lavori fatti con le funi»:

Non interrompere mai. Sorridi di gusto e dai segni evidenti e sinceri di approvazione. Poi:
«Sarebbe innaturale il contrario… io al posto suo avrei le stesse perplessità.»

Ora hai l’attenzione di tutta la sala. Le risposte a disposizione:

- «Come tutte le novità è normale essere perplessi: tutti noi pensavamo di non avere bisogno del cellulare e oggi non ne possiamo fare a meno.»
- «Siamo una S.p.A. e i nostri operai sono ultra specializzati, continuamente formati, in grado di fare lavori eccezionali — come potete vedere dalle brochure e leggere dalle recensioni sul sito.»
- «Lavoriamo solo con le funi da 25 anni e usiamo materiali performanti, per garantire la miglior cura del cliente con lavori che durano nel tempo.»
- «Ormai siete moltissimi a sceglierci, perché evitate i ponteggi che impegnano tutta la facciata e facilitano le intrusioni di malviventi in casa. Noi impegneremo solo la zona d’intervento, permettendovi di aprire le finestre.»

DA PORTARE SEMPRE: più copie dell’offerta stampate a colori, schede tecniche dei materiali, brochure, portfolio dei lavori con foto, e dove possibile un notebook per proiettare.`
},

/* ====================== DOCUMENTI OPERATIVI ======================= */
{
  id:'doc-rinegoziazione', gruppo:'documenti', capitolo:8,
  nome:'Documento di rinegoziazione',
  quando:'Da preparare subito dopo l’accordo telefonico e far firmare in giornata.',
  corpo:`DOCUMENTO DI RINEGOZIAZIONE

Cliente: {{cliente}}
Studio: {{studio}}
Cantiere: {{condominio}}
Fattura n.: {{fattura}}
Importo: {{importo}}

Scadenza originaria: ______________
NUOVA DATA DI PAGAMENTO CONCORDATA: {{scadenza}}

Il sottoscritto conferma di aver concordato con Realized la nuova data di pagamento sopra indicata per la fattura in oggetto.

Si dà atto che il mancato rispetto anche di uno solo degli elementi del presente accordo — pagamento inferiore a quanto concordato oppure mancato rispetto della data — comporta il decadimento dell’intero accordo e la richiesta di pagamento immediato dell’intero importo.

Luogo e data ____________________

Il Cliente ____________________     {{io.nome}} ____________________`,
  dopo:'Il documento ottenuto va caricato su gestionale: Crediti → Calendario fatture → seleziona la fattura → pulsante calendario → nuova data e allegato. Senza inserimento a sistema la rinegoziazione non è certificabile.'
},
{
  id:'doc-checklist-sopralluogo', gruppo:'documenti', capitolo:6,
  nome:'Checklist del sopralluogo',
  quando:'Da avere sotto mano in cantiere. Ricalca le crocette obbligatorie del M-COM-2.',
  corpo:`DA PORTARE
[ ] Macchina fotografica
[ ] Rollina metrica o metro laser
[ ] Copia del Verbale di sopralluogo M-COM-2

DA RILEVARE
[ ] Misure e ancoraggi
[ ] Tipo di tetto: falda / piano
[ ] Accesso al tetto: condominiale / privato — chiavi o contatti per l’accesso
[ ] Tipo di lavorazione da effettuare
[ ] Eventuali difficoltà operative
[ ] Possibilità di ponteggi o piattaforma aerea
[ ] Presenza di ascensore / accesso mezzi meccanici
[ ] Necessità di richiesta occupazione suolo pubblico
[ ] Approvvigionamento acqua e luce
[ ] Aree di cantiere e zone da transennare
[ ] Interferenze con altre imprese
[ ] Sub-appalto previsto

DA FARE MENTRE SEI LÌ
[ ] Chiedere all’amministratore se vuole venire al sopralluogo
[ ] Se non può: farsi dare il nominativo di un condomino o consigliere, non il portiere
[ ] Proporre la presenza in assemblea, anche solo 5 minuti
[ ] Chiedere se vuole copia dell’offerta prima dell’assemblea
[ ] Fotografie complete delle zone d’intervento`,
  dopo:'Il M-COM-2 va compilato in ogni sua parte e caricato su gestionale: è quello che crea la pratica ed è tra i documenti da consegnare al RA in fase di programmazione.'
},
{
  id:'doc-promemoria-fatturazione', gruppo:'documenti', capitolo:6,
  nome:'Promemoria di fatturazione e incasso',
  quando:'La fattura la emette il Responsabile Area, non tu. A te tocca che sia corretta e che venga pagata.',
  corpo:`LE CINQUE REGOLE (capitolo 6)

1. Non iniziare i lavori senza aver ricevuto l’acconto. Verifica il pagamento almeno 7 giorni prima dell’inizio.
2. Inserisci in conferma d’ordine le modalità concordate come da tabella. Mai diciture generiche («da concordare», «da definire»), mai lasciarle in bianco.
3. Invia la fattura di acconto il giorno in cui il cantiere entra in programmazione, comunicando al cliente data dell’intervento e invio della fattura. Come scadenza indica la data più prossima all’inizio del cantiere.
4. Vietato iniziare un cantiere con fattura d’acconto non saldata in condizioni di normale operatività. In emergenza decidono RA e DT — e serve comunque l’approvazione del RA.
5. Durante i lavori, SAL non saldati: la procedura prevede l’interruzione delle lavorazioni fino al saldo.

MODALITÀ DI PAGAMENTO
- Bonifico: da preferire. Accertati che il cliente indichi in causale il NUMERO DI FATTURA.
- Assegno: un solo tipo di penna, senza cancellature, importo e beneficiario leggibili. Vale la data di versamento in banca. Sconsigliati i postdatati.
- RI.BA: va comunicata all’amministrazione in sede di fatturazione.
- Contanti: assolutamente da evitare.

DELIBERE VIETATE
- Non firmate
- Con condizioni di pagamento depennate e riscritte a mano, se non concordate
- Firmate ma con condizioni di pagamento in bianco
- Diverse dal preventivo nell’oggetto o nel numero di protocollo
- Con contratto d’appalto previsto ma non caricato a sistema`,
  dopo:'Il compenso matura sull’incasso, non sulla firma: bonifico alla data di ricezione, assegno alla data di versamento. Indirizza i clienti a pagare entro l’ultima settimana del mese.'
},

/* ========================== PROCEDURE ============================= */
{
  id:'proc-dalla-richiesta', gruppo:'procedure', capitolo:6,
  nome:'Come si lavora: dalla richiesta alla delibera',
  quando:'Il percorso completo, con i tempi che il mansionario impone.',
  corpo:`1. RICHIESTA — contatta il cliente entro 12 ORE dal ricevimento.
2. SOPRALLUOGO — entro 3 GIORNI dalla richiesta. Porta M-COM-2, macchina fotografica e metro. Chiedi all’amministratore di accompagnarti, o fatti dare un condomino di peso.
3. PREVENTIVO — entro 7 GIORNI dal sopralluogo. Su gestionale, fase per fase. Marginalità sopra il 55%.
4. CONSEGNA — a mano, sempre che sia possibile. Riprendi l’approccio prima di parlare di prezzo. Se proprio non puoi, anticipa via mail e telefona subito dopo.
5. CHIUSURA — concorda il metodo di pagamento in modo chiaro, con una stretta di mano. Non aspettare che sia lui a chiederti la conferma d’ordine.
6. DOCUMENTI — sotto 20K conferma d’ordine dentro il M-COM-4; sopra 20K contratto d’appalto M-COM-5, siglato pagina per pagina.
7. CONSEGNA AL RA — carica delibera su gestionale e manda la mail con delibera firmata, M-COM-4 e EDXMCOM6.
8. PROGRAMMAZIONE — contatta il cliente entro 7 GIORNI dalla delibera.
9. CANTIERE — segui la pratica. Se ti chiede un sopralluogo durante i lavori, vai: è un’occasione per lavorazioni extra.
10. FINE LAVORI — EDXMCOM8 firmato dal cliente, poi la fattura.
11. INCASSO — torna a te. Gli accordi li hai presi tu in chiusura.
12. DOPO — chiamalo e chiedi se è andato tutto bene. Non si smette mai di prendersi cura del cliente.`
},
{
  id:'proc-reclamo', gruppo:'procedure', capitolo:8,
  nome:'Come si apre e si chiude una pratica di reclamo',
  quando:'Quando il cliente contesta un intervento. Prima cosa da dirgli: nessun problema a verificare.',
  corpo:`1. Il cliente chiama te per il reclamo.
2. Gli invii il modello M-COM-10 e devi riceverlo compilato e CONTROFIRMATO — senza, la pratica non si apre.
3. Il cliente lo invia a assistenzaclienti@realized-service.com. Se lo ricevi tu, lo inoltri a quell’indirizzo.
4. La direzione commerciale protocolla.
5. Smistamento a RESP. AREA e RESP. CUSTOMER CARE. Entro 7 GIORNI il RA verifica con sopralluogo e classifica: rifiutato / garanzia tecnica / da cantiere / altro-commerciale.
6. Il RA elabora relazione tecnica e fotografica, inoltrata entro 7 GIORNI al cliente, in copia ad assistenzaclienti e al RESP. CUSTOMER CARE.
7. Se c’è responsabilità aziendale: M-COM-14 firmato al cliente, intervento programmato, dettagli comunicati.
8. A intervento eseguito: M-COM-15, comunicazione fine lavori e chiusura pratica.
9. Se il reclamo è nullo: M-COM-13 firmato al cliente, in copia agli stessi indirizzi.

I termini di pagamento restano CONGELATI fino a risoluzione — ma solo dopo che hai accertato l’effettivo collegamento fra il danno lamentato e le opere svolte.`
},
{
  id:'proc-settimana', gruppo:'procedure', capitolo:10,
  nome:'Come si organizza la settimana',
  quando:'L’agenda tipo. Lo schema è indicativo, i ritmi no.',
  corpo:`Media giornaliera: 2 incontri, 2 sopralluoghi, 2 preventivi.
Incontri di mattina, sopralluoghi a tarda mattinata e primo pomeriggio, preventivi in ufficio nel pomeriggio con i recall su preventivi emessi e incassato.

LUNEDÌ — obiettivi già definiti venerdì, si parte. Pomeriggio: i preventivi più complessi.
MARTEDÌ — presto: telefonate su clienti, obiettivo 5 appuntamenti. Poi 2 incontri e 2 sopralluoghi. Pomeriggio: 2 preventivi semplici, telefonate e recall.
MERCOLEDÌ — 2 incontri e 2 sopralluoghi. Tarda mattinata: autoanalisi e resoconto al RC/RA. Pomeriggio: 2 preventivi complessi.
GIOVEDÌ — come martedì, obiettivo 5 appuntamenti.
VENERDÌ — 2 incontri e 2 sopralluoghi. Primo pomeriggio: analisi statistiche e piano della settimana successiva, poi riunione commerciale. Infine 2 preventivi.
SABATO — se vuoi fare la differenza e devi recuperare sui preventivi, qualche ora per chiudere le ultime offerte.

Ogni fine giornata: qualche minuto per inserire i dati su Albert.
Ogni venerdì entro le 12:00: piano di battaglia al RC o RA.`,
  dopo:'Sii tu a proporre giorno e ora al cliente, in base alla tua pianificazione: è sinonimo di professionalità.'
}
];

const GRUPPI_MODELLI = {
  mail:       {nome:'Mail pronte',            icona:'✉',
               nota:'Dove il mansionario detta le parole esatte, il testo è quello. Compila i segnaposto e invia.'},
  telefonate: {nome:'Telefonate',             icona:'☎',
               nota:'Gli script del capitolo 4 e del capitolo 8, da tenere aperti mentre chiami.'},
  vendita:    {nome:'Script di vendita',      icona:'◈',
               nota:'Domande e risposte per le fasi della piramide rovesciata e per l’assemblea.'},
  documenti:  {nome:'Documenti operativi',    icona:'▤',
               nota:'Moduli e promemoria da compilare o da avere sotto mano in cantiere.'},
  procedure:  {nome:'Come si lavora',         icona:'⇉',
               nota:'Le procedure passo passo, con i tempi che il mansionario impone.'}
};
