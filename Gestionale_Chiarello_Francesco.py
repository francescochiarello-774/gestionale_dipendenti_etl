# Gestionale aziendale per la gestione dei dipendenti
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sqlalchemy as sa
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
import psycopg2
from psycopg2 import Error

# I parametri (database, percorsi, nomi dei file) stanno in un unico posto:
# il file ETL_settings.csv, accanto a questo file.
BASE_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = BASE_DIR / "ETL_settings.csv"

engine = None        # usato da pandas (read_sql, to_sql)
connessione = None   # usata dalle query del menu (psycopg2)
cursore = None
OUTPUT_DIR = None    # cartella di CSV pulito e grafici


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


def connetti_db():
    """Crea engine e connessione leggendo i parametri da ETL_settings.csv."""
    global engine, connessione, cursore, OUTPUT_DIR
    try:
        parametri = read_input_settings(SETTINGS_FILE)
        db_connection_url = parametri[0]
        db_name = parametri[1]
        db_user = parametri[2]
        db_password = str(parametri[3])
        OUTPUT_DIR = BASE_DIR / parametri[5]

        engine = crea_engine(db_connection_url, db_name, db_user, db_password)

        parti = urlparse(db_connection_url)
        connessione = psycopg2.connect(
            host=parti.hostname,
            database=db_name,
            user=db_user,
            password=db_password,
            port=parti.port
        )
        cursore = connessione.cursor()
        print("Connessione stabilita")
        return True
    except (Exception, Error) as errore:
        print("Errore durante la connessione:", errore)
        return False


# LETTURA DEI DIPENDENTI (una sola query di base, riusata ovunque)

SELECT_DIPENDENTI = """
    SELECT d.nome, d.cognome, r.nome, r.sede, d.stipendio
    FROM dipendente d
    INNER JOIN dipartimento r ON d.id_dipartimento = r.id
"""


# Ogni dipendente è un dizionario, tutti dentro una lista.
def _leggi_dipendenti_da_db(where="", parametri=()):
    dipendenti = []
    try:
        cursore.execute(
            SELECT_DIPENDENTI + where + "\nORDER BY r.nome, d.cognome, d.nome",
            parametri
        )
        for riga in cursore.fetchall():
            dipendenti.append({
                "nome": riga[0],
                "cognome": riga[1],
                "reparto": riga[2],
                "sede": riga[3],
                "stipendio": float(riga[4]),
            })
    except Error as errore:
        connessione.rollback()
        print("Errore database:", errore)
    return dipendenti


# Tutti i dipendenti, oppure solo quelli di un reparto
def leggi_dipendenti(reparto=None):
    if reparto is None:
        return _leggi_dipendenti_da_db()
    return _leggi_dipendenti_da_db("WHERE r.nome = %s", (reparto,))


# Ricerca per reparto o sede
def cerca_dipendenti(valore):
    return _leggi_dipendenti_da_db("WHERE r.nome = %s OR r.sede = %s", (valore, valore))


def stampa_dipendenti(dipendenti):
    if len(dipendenti) == 0:
        print("Nessun dipendente da mostrare.")
        return
    print(f"\n{'Nome':<12} {'Cognome':<12} {'Reparto':<16} {'Sede':<10} {'Stipendio':>10}")
    print("-" * 64)
    for d in dipendenti:
        print(f"{d['nome']:<12} {d['cognome']:<12} {d['reparto']:<16} "
              f"{d['sede']:<10} {d['stipendio']:>10.2f}")


def ricerca_reparto_o_sede():
    valore = input("Inserisci il nome di un reparto o una sede: ")
    risultati = cerca_dipendenti(valore)

    if len(risultati) == 0:
        print("Nessun dipendente trovato.")
        return
    stampa_dipendenti(risultati)


# media stipendio per reparto
def mostra_media_reparto(reparto):
    dipendenti = leggi_dipendenti(reparto)
    if len(dipendenti) == 0:
        print(f"Nessun dipendente nel reparto '{reparto}'.")
        return

    stipendi = [d["stipendio"] for d in dipendenti]   # list comprehension
    media = sum(stipendi) / len(stipendi)

    stampa_dipendenti(dipendenti)
    print("-" * 64)
    print(f"Reparto: {reparto}")
    print(f"Numero dipendenti: {len(dipendenti)}")
    print(f"Stipendio medio:   {media:.2f} euro")


# INSERIMENTI E MODIFICHE


def inserisci_dipendenti(nuovi):
    try:
        for dipendente in nuovi:
            cursore.execute("""
                INSERT INTO dipendente
                    (nome, cognome, email, data_assunzione, stipendio, id_dipartimento)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, dipendente)
        connessione.commit()
        print(f"Inseriti {len(nuovi)} dipendenti.")
    except Error as errore:
        connessione.rollback()
        print("Errore, nessun dipendente inserito:", errore)


# Due dipendenti di esempio per provare l'inserimento multiplo
NUOVI_DI_ESEMPIO = [
    ("Simone", "Atzori", "simone.atzori@azienda.it", "2020-05-04", 2300, 2),
    ("Marta", "Pisano", "marta.pisano@azienda.it", "2025-09-01", 2100, 1),
]


# inserimento nuovo dipendente
def inserisci_da_tastiera():
    nome = input("Nome: ")
    cognome = input("Cognome: ")
    email = input("Email: ")
    data = input("Data di assunzione (AAAA-MM-GG): ")
    try:
        stipendio = float(input("Stipendio: "))
        id_dip = int(input("Id del dipartimento: "))
    except ValueError:
        print("Stipendio e id devono essere numeri.")
        return
    inserisci_dipendenti([(nome, cognome, email, data, stipendio, id_dip)])


# Aumento stipendio del 5%
def aumenta_stipendi_2020(moltiplicatore):
    try:
        cursore.execute("""
            UPDATE dipendente
            SET stipendio = stipendio * %s
            WHERE data_assunzione BETWEEN %s AND %s
        """, (moltiplicatore, "2020-01-01", "2020-12-31"))
        modificati = cursore.rowcount
        connessione.commit()
        print(f"Stipendi aggiornati per {modificati} dipendenti assunti nel 2020.")
    except Error as errore:
        connessione.rollback()
        print("Errore, nessuna modifica effettuata:", errore)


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


# =====================================================================
# MENU PRINCIPALE
# =====================================================================

def menu():
    scelta = ""
    while scelta != "0":
        print("\n=== GESTIONALE DIPENDENTI ===")
        print("1 - Elenca tutti i dipendenti")
        print("2 - Cerca per reparto o sede")
        print("3 - Media stipendi di un reparto")
        print("4 - Inserisci un dipendente")
        print("5 - Inserisci 2 dipendenti di esempio")
        print("6 - Aumenta del 5% gli stipendi degli assunti nel 2020")
        print("7 - Pipeline ETL: pulisci il CSV, caricalo nel DB e crea i grafici")
        print("8 - Crea solo i grafici (senza ricaricare i dati)")
        print("0 - Esci")
        scelta = input("Scelta: ")

        if scelta == "1":
            stampa_dipendenti(leggi_dipendenti())
        elif scelta == "2":
            ricerca_reparto_o_sede()
        elif scelta == "3":
            reparto = input("Nome del reparto: ")
            mostra_media_reparto(reparto)
        elif scelta == "4":
            inserisci_da_tastiera()
        elif scelta == "5":
            inserisci_dipendenti(NUOVI_DI_ESEMPIO)
        elif scelta == "6":
            aumenta_stipendi_2020(1.05)
        elif scelta == "7":
            create_ETL_pipeline(SETTINGS_FILE)
        elif scelta == "8":
            crea_grafici(engine, OUTPUT_DIR)
        elif scelta == "0":
            print("Arrivederci!")
        else:
            print("Scelta non valida.")


# Esecuzione del programma, solo se la connessione è riuscita
if __name__ == "__main__":
    if connetti_db():
        try:
            menu()
        except (Exception, Error) as errore:
            print("Errore durante l'esecuzione:", errore)
        finally:
            cursore.close()
            connessione.close()
            engine.dispose()
            print("\nConnessione al db chiusa")