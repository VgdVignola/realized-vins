# Rubrica Google per VinS (v2.46.0)

VinS crea i contatti «R Nome Cognome» (gruppo **Realized**) nei Contatti Google dell'account
**vgdvignola**. Il telefono li riceve da solo. Si fa **una volta sola**, in circa 10 minuti, dal PC del server.

## 1. Chiavi di Google (Google Cloud)
1. Apri https://console.cloud.google.com con l'account vgdvignola → in alto «Seleziona progetto» → **Nuovo progetto** (nome: `VinS`).
2. Menu ☰ → **API e servizi → Libreria** → cerca **People API** → **Abilita**.
3. **API e servizi → Schermata consenso OAuth** (o «Google Auth Platform»): tipo **Esterno**, nome app `VinS`,
   mail di assistenza e di contatto = la tua. In **Pubblico / Utenti di test** aggiungi vgdvignola@gmail.com.
   Poi premi **Pubblica app** (stato «In produzione»): se resta «Test», Google scollega VinS ogni 7 giorni.
   Google dirà che l'app non è verificata: per uso tuo va bene così.
4. **API e servizi → Credenziali → Crea credenziali → ID client OAuth** → tipo **Applicazione web**, nome `VinS`.
   In «URI di reindirizzamento autorizzati» metti esattamente:
   `http://localhost:9903/api/google-contatti/ritorno`
5. Copia **ID client** e **Segreto client**.

## 2. In VinS
1. Apri VinS **dal browser del PC del server** (http://localhost:9903) → Comunicazioni → 📲 QR WhatsApp → **📇 Rubrica Google**.
2. Incolla ID client e Segreto → **Salva chiavi** (finiscono solo in `dati/config.json`).
3. **Collega** → scegli vgdvignola → «Avanzate → Vai a VinS (non sicuro)» → consenti l'accesso ai contatti.
   Si apre la pagina «✅ Rubrica Google collegata».
   - Se l'hai fatto dal telefono, la pagina finale non si apre (localhost): copia il suo indirizzo e incollalo nel campo «Usa».
4. **Verifica** (sola lettura) e, se vuoi, **Crea contatto di prova** (poi cancellalo dal telefono).
5. Accendi l'interruttore **Rubrica Google**.

Per togliere l'accesso: «Scollega» in VinS, e da https://myaccount.google.com/permissions togli «VinS».
