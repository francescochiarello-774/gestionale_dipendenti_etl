# Gestionale Dipendenti — Giorno 10

Project work in Python per la gestione dei dipendenti, l'importazione e la pulizia di dati da più fonti e l'analisi dei dati tramite PostgreSQL.

## Avvio (Visual Studio Code)

Da PowerShell, nella cartella principale del progetto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Configurazione

- **Database:** copiare `.env.example` in `.env` e inserire i parametri PostgreSQL (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`). Il file `.env` non va condiviso né caricato su Git.
- **ETL:** `config/configuratore.csv` contiene i percorsi relativi dei file utilizzati per importazione ed esportazione.
- **Nuovo database:** eseguire `sql/creazione_tabelle.sql` e popolare la tabella dei dipartimenti prima dell'importazione.
- **VIEW SQL:** eseguire `sql/views_analitiche.sql` in DBeaver se le tre viste analitiche non sono già presenti.

## Struttura del progetto

- `main.py`: menu principale e sequenza ETL.
- `src/`: configurazione, connessione al database, gestione dipendenti, validazione, ETL, analisi e visualizzazione.
- `config/`: configurazione dei percorsi.
- `sql/`: script per la creazione delle tabelle e delle VIEW.
- `data/`: dataset dimostrativi.
- `output/`: grafici, dati elaborati e report.

## Funzionalità principali

1. **Gestione dipendenti:** inserimento con validazione dei dati e ricerca tramite cognome.
2. **ETL multifonte:** importazione da CSV, Excel e JSON; pulizia, normalizzazione, controllo dei duplicati e dei valori mancanti; associazione dei dipartimenti al database. Esportazione dei dati elaborati, degli scarti e del report ETL. Il caricamento in modalità append richiede conferma e prevede controlli sull'esito dell'operazione.
3. **Analisi e grafici:** analisi statistiche con Pandas e NumPy e generazione di cinque grafici PNG a partire dai dati presenti in PostgreSQL.

