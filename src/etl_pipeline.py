from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sqlalchemy as sa
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError


# =====================================================================
# IMPOSTAZIONI E CONNESSIONE
# =====================================================================

def read_input_settings(file_name):
    df_settings = pd.read_csv(file_name)
    for index, row in df_settings.iterrows():
        DB_CONNECTION_URL = df_settings.loc[index, "DB_CONNECTION_URL"]
        DB_NAME = df_settings.loc[index, "DB_NAME"]
        DB_USER = df_settings.loc[index, "DB_USER"]
        DB_PASSWORD = df_settings.loc[index, "DB_PASSWORD"]
        INPUT_FILE_PATH = df_settings.loc[index, "INPUT_FILE_PATH"]
        OUTPUT_FILE_PATH = df_settings.loc[index, "OUTPUT_FILE_PATH"]
        INPUT_FILE_NAME = df_settings.loc[index, "INPUT_FILE_NAME"]
        OUTPUT_FILE_NAME = df_settings.loc[index, "OUTPUT_FILE_NAME"]
        print("********STAMPA LOG**************")
        print(str(DB_CONNECTION_URL))
        print(DB_NAME)
        print(DB_USER)
        print("********")          # la password non si stampa
        print(INPUT_FILE_PATH)
        print(OUTPUT_FILE_PATH)
        print(INPUT_FILE_NAME)
        print(OUTPUT_FILE_NAME)

    return DB_CONNECTION_URL, DB_NAME, DB_USER, DB_PASSWORD, INPUT_FILE_PATH, OUTPUT_FILE_PATH, INPUT_FILE_NAME, OUTPUT_FILE_NAME


def crea_engine(db_connection_url, db_name, db_user, db_password):
    # "postgresql://localhost:5432" non basta: servono driver, utente,
    # password e nome del database. URL.create gestisce anche i caratteri
    # speciali nella password (es. @).
    parti = urlparse(db_connection_url)
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=db_user,
        password=str(db_password),
        host=parti.hostname,
        port=parti.port,
        database=db_name,
    )
    return sa.create_engine(url)


# =====================================================================
# ETL: PULIZIA, CARICAMENTO NEL DB E GRAFICI
# =====================================================================

def pulisci_dati(df):
    df.columns = df.columns.str.strip().str.lower()

    # Duplicati e righe inutilizzabili
    df = df.drop_duplicates(keep="first")
    df = df.dropna(subset=["cognome"])

    # Testo
    df["nome"] = df["nome"].str.strip().str.title().fillna("Nome non disponibile")
    df["cognome"] = df["cognome"].str.strip().str.title().fillna("Cognome non disponibile")
    df["email"] = df["email"].str.strip().str.lower().fillna("Email non disponibile")

    # Date
    df["data_assunzione"] = df["data_assunzione"].str.replace("/", "-", regex=False)
    df["data_assunzione"] = pd.to_datetime(df['data_assunzione'], format='%Y-%m-%d', errors='coerce').fillna('1900-01-01')

    # Stipendio (gestisce "1.800,50", "N/D", "abc", vuoti)
    df["stipendio"] = df["stipendio"].astype(str).str.replace("€", "", regex=False).str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    df["stipendio"] = pd.to_numeric(df["stipendio"], errors='coerce').fillna(0)

    # Id dipartimento (da 3.0 a 3, i vuoti restano vuoti)
    df["id_dipartimento"] = df["id_dipartimento"].fillna(pd.NA).astype("Int64")

    return df


def carica_nel_db(df, db_engine):
    try:
        with db_engine.begin() as connection:
            df.to_sql("dipendente", con=connection, if_exists="append", index=False)
        print(f"Caricate {len(df)} righe nella tabella dipendente.")
        return True
    except SQLAlchemyError as e:
        print("Errore durante l'inserimento dei dati nel database:", e)
        return False


def salva_grafico(cartella_output, nome_file):
    plt.tight_layout()
    plt.show()
    plt.savefig(cartella_output / nome_file, dpi=150)
    plt.close()


def crea_grafici(db_engine, cartella_output):
    cartella_output.mkdir(parents=True, exist_ok=True)

    # Grafici 1, 2 e 3: dalla VIEW view3
    try:
        dip = pd.read_sql("SELECT * FROM view3", db_engine)
        dip["stipendio"] = dip["stipendio"].astype(float)
        dip_valide = dip[dip["stipendio"] > 0]

        # 1. boxplot: distribuzione degli stipendi per reparto
        plt.figure()
        sns.boxplot(data=dip_valide, x="reparto", y="stipendio")
        plt.title("Distribuzione stipendi per reparto")
        salva_grafico(cartella_output, "boxplot_stipendi_reparto.png")

        # 2. heatmap: correlazioni tra colonne numeriche
        plt.figure()
        sns.heatmap(dip_valide.corr(numeric_only=True), annot=True, cmap="Blues")
        plt.title("Correlazioni tra colonne numeriche")
        salva_grafico(cartella_output, "heatmap_correlazioni.png")

        # 3. numero di dipendenti per reparto
        conteggio = dip["reparto"].value_counts().sort_index()
        plt.figure(figsize=(8, 4.5))
        plt.bar(conteggio.index, conteggio.values)
        plt.title("Numero di dipendenti per reparto")
        plt.xlabel("Reparto")
        plt.ylabel("Dipendenti")
        salva_grafico(cartella_output, "dipendenti_per_reparto.png")

        print(f"Grafici da view3 salvati in {cartella_output}")
    except SQLAlchemyError as e:
        print("Errore durante la creazione dei grafici da view3:", e)

    # Grafico 4: dalla VIEW view4
    try:
        medie = pd.read_sql("SELECT * FROM view4", db_engine)
        medie["media_stipendi"] = medie["media_stipendi"].astype(float)

        plt.figure(figsize=(8, 4.5))
        plt.bar(medie["reparto"], medie["media_stipendi"])
        plt.title("Stipendi medi per reparto")
        plt.xlabel("Reparto")
        plt.ylabel("Stipendio medio")
        salva_grafico(cartella_output, "stipendi_medi_reparto_barchart.png")

        print(f"Grafico delle medie da view4 salvato in {cartella_output}")
    except SQLAlchemyError as e:
        print("Errore durante la creazione del grafico da view4:", e)


def create_ETL_pipeline(settings_file_name):
    # STEP 1. Lettura dei parametri di input da file "settings di sistema"
    input_parameters = read_input_settings(settings_file_name)

    # STEP 2. Estrazione dei parametri di input dalla tupla
    DB_CONNECTION_URL = input_parameters[0]
    DB_NAME = input_parameters[1]
    DB_USER = input_parameters[2]
    DB_PASSWORD = input_parameters[3]
    INPUT_FILE_PATH = input_parameters[4]
    OUTPUT_FILE_PATH = input_parameters[5]
    INPUT_FILE_NAME = input_parameters[6]
    OUTPUT_FILE_NAME = input_parameters[7]

    # STEP 3. Percorsi dei file (relativi alla cartella del file di impostazioni)
    base_dir = Path(settings_file_name).resolve().parent
    input_csv = base_dir / INPUT_FILE_PATH / INPUT_FILE_NAME
    output_dir = base_dir / OUTPUT_FILE_PATH
    output_dir.mkdir(parents=True, exist_ok=True)
    output_csv = output_dir / OUTPUT_FILE_NAME

    # STEP 4. Creazione dell'engine per il database
    DB_ENGINE = crea_engine(DB_CONNECTION_URL, DB_NAME, DB_USER, DB_PASSWORD)

    # STEP 5. EXTRACT: lettura del CSV sporco
    try:
        df = pd.read_csv(input_csv)
    except FileNotFoundError:
        print(f"File non trovato: {input_csv}")
        return

    # STEP 6. TRANSFORM: pulizia dei dati
    df = pulisci_dati(df)
    print(df.dtypes)

    # STEP 7. Salvataggio del CSV pulito
    df.to_csv(output_csv, index=False)
    print(f"CSV pulito salvato in {output_csv}")

    # STEP 8. LOAD: caricamento nel database
    if not carica_nel_db(df, DB_ENGINE):
        return

    # STEP 9. Le VIEW leggono i dati nuovi da sole: si generano i grafici
    crea_grafici(DB_ENGINE, output_dir)

    DB_ENGINE.dispose()
