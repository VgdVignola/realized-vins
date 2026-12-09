# Guida alla Libreria Dati dei Comuni & Sistema di Estrazione Automatica
**Aggiornamento:** Novembre 2026 (`01/2023 → 11/2026`) · **Copertura:** 7.835 / 7.892 Comuni italiani (`99,28%`)

---

## 1. Estrazione Automatica vs Dati Estratti (Distinzione Operativa)
Per gestire al meglio la piattaforma, è importante distinguere tra **i motori che raccolgono i dati** e **i dati effettivamente archiviati**:

- **Attività di Estrazione Automatica (i Motori)**:
  - Sono gli script Python che interrogano le fonti online e locali, filtrano per parole chiave energetiche/amministrative e classificano gli atti:
    - `estrazione_regioni.py`: orchestratore delle 20 regioni italiane con velocità dinamica (`1x–100x`) e Pausa/Riprendi.
    - `estrai_atti_energia.py`: motore di classificazione (regex su `energia elettrica`, `POD/PDR`, `Consip/MEPA`, `salvaguardia`, `debiti fuori bilancio`, `contenzioso`, `bollette`, + 85 fornitori nazionali).
    - Adattatori dedicati: `albo_halley.py`, `albo_smartpa.py`, `albo_jcitygov.py`, `albo_openweb.py`, `albo_veneres.py`, `albo_tinnvision.py`, `albo_wordpress.py`, `albo_hypersic.py`, `albo_generico.py`, `albo_trasparenza.py` (crawler di 1° livello), `albo_fvg.py`, `albo_trentino.py`.
    - `fvg_opendata.py`: estrattore dal dataset ufficiale Open Data FVG (`vny3-2fkg` su Socrata).
    - `popola_da_sqlite.py`: estrattore offline dai flussi nazionali SIOPE+ (`archivio-energia/energia.sqlite`).
    - `aggiornamento_mensile.py`: orchestratore ciclico mensile (pianificato il 1° di ogni mese alle 03:00).

- **Dati Estratti (la Libreria)**:
  - **Anagrafica**: `dati/rubrica-comuni.json` e `dati/albo-piattaforme.json` (7.892 Comuni).
  - **Fascicoli per singolo Comune su iCloud**: `Realized/comuni/<Regione>/<Provincia>/<Comune>/02_Energia/albo-pretorio/*_atti-energia.json` e `.md` (archiviati su iCloud e rimossi dal disco locale per non occupare spazio sul Mac).
  - **Libreria Unificata**: `libreria_comuni.py` (`/libreria-comuni` su VinS `9903`) che legge on-demand Anagrafica + Atti iCloud + Spesa SIOPE+ e permette ricerca, vista esplosa ed export JSON.

---

## 2. Fonti Utilizzate e Perché
1. **Albi Pretori Online (6 piattaforme native + WordPress/HyperSIC/Generico)**: intercettano in tempo reale determine, delibere, gare, affidamenti diretti, proroghe e contenziosi.
2. **Amministrazione Trasparente (Crawler 1° livello)**: recupera lo storico pluriennale (2023–2026) quando l'Albo Pretorio espone solo gli ultimi 15 giorni.
3. **Open Data Regionali (es. Socrata FVG `vny3-2fkg`)**: copre in blocco le regioni con portali centralizzati SPA/Angular.
4. **Archivi Nazionali SIOPE+ (`energia.sqlite`)**: garantisce copertura nazionale su spesa energetica mensile, fornitori e salvaguardia anche per i Comuni con portali chiusi o bilingui.

---

## 3. Monitoraggio Continuo e Gestione
- **Monitor Regia (`/monitor-estrazione`)**: controlla l'avanzamento per singola regione, i Comuni a `0` atti, i `Non Pubblicati`, il `Totale Atti Estratti`, la modalità (`Solo parole chiave` vs `Tutti i documenti`) e le parole chiave attive.
- **Libreria Comuni (`/libreria-comuni`)**: consente di cercare qualsiasi Comune, esplodere i suoi atti e la spesa SIOPE+, ed esportare i dati.

---

## 4. Brainstorming: Come Migliorare Ancora
1. **Alert Automatici Commerciali**: notifica immediata (su VinS o Telegram) quando un Comune pubblica un atto con segnale caldo (`salvaguardia`, `debito fuori bilancio`, `proroga tecnica`, `scadenza contratto`).
2. **Worker Playwright Opzionale**: per coprire anche gli ultimi 57 Comuni con portali esclusivamente JavaScript/SPA.
3. **Esportazione Diretta CRM / Campagne**: aggiungere in `/libreria-comuni` il filtro per segnale/fornitore con export CSV diretto pronto per le chiamate commerciali.
