# Gestionale Dipendenti 

Project work in Python per la gestione dei dipendenti, l'importazione e la pulizia di dati da più fonti, l'analisi dei dati tramite PostgreSQL e l'interrogazione del database in linguaggio naturale con l'API di OpenAI.

## Avvio (Visual Studio Code)

Da PowerShell, nella cartella principale del progetto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Il file `requirements.txt` deve includere anche la libreria `openai`, usata dall'assistente AI.

## Configurazione

- **Database:** copiare `.env.example` in `.env` e inserire i parametri PostgreSQL (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`). Il file `.env` non va condiviso né caricato su Git.
- **ETL:** `config/configuratore.csv` contiene i percorsi relativi dei file utilizzati per importazione ed esportazione.
- **Assistente AI:** copiare `src/config_ai_esempio.py` in `src/config_ai.py` e inserire la propria API key di OpenAI (`API_KEY`) e il modello da usare (`MODEL`, ad esempio `gpt-4o-mini`). Il file `src/config_ai.py` contiene la chiave segreta: non va condiviso né caricato su Git, quindi deve essere elencato nel `.gitignore`.
- **Nuovo database:** eseguire `sql/creazione_tabelle.sql` e popolare la tabella dei dipartimenti prima dell'importazione.
- **VIEW SQL:** eseguire `sql/views_analitiche.sql` in DBeaver se le tre viste analitiche non sono già presenti.

## Struttura del progetto

- `main.py`: menu principale e sequenza ETL.
- `src/`: configurazione, connessione al database, gestione dipendenti, validazione, ETL, analisi, visualizzazione e assistente AI (`ai_query.py`, con la configurazione in `config_ai.py`).
- `config/`: configurazione dei percorsi.
- `sql/`: script per la creazione delle tabelle e delle VIEW.
- `data/`: dataset dimostrativi.
- `output/`: grafici, dati elaborati e report.

## Funzionalità principali

1. **Gestione dipendenti:** inserimento con validazione dei dati e ricerca tramite cognome.
2. **ETL multifonte:** importazione da CSV, Excel e JSON; pulizia, normalizzazione, controllo dei duplicati e dei valori mancanti; associazione dei dipartimenti al database. Esportazione dei dati elaborati, degli scarti e del report ETL. Il caricamento in modalità append richiede conferma e prevede controlli sull'esito dell'operazione.
3. **Analisi e grafici:** analisi statistiche con Pandas e NumPy e generazione di cinque grafici PNG a partire dai dati presenti in PostgreSQL.
4. **Assistente AI (da testo a SQL):** dal menu principale l'utente scrive una richiesta in italiano (ad esempio "mostrami tutti i dipendenti") e l'API di OpenAI la trasforma in una query SQL, che viene eseguita su PostgreSQL con la connessione già aperta dal gestionale. Vengono mostrati sia la query generata sia il risultato in forma di tabella.
   - **Sicurezza:** la query generata viene eseguita solo se è una singola istruzione `SELECT`; l'esecuzione avviene in una transazione di sola lettura, quindi il database non può essere modificato dall'AI.
   - **Schema del database:** la descrizione di tabelle e colonne passata al modello si trova nella costante `SCHEMA` di `src/ai_query.py` e va aggiornata se la struttura del database cambia.
