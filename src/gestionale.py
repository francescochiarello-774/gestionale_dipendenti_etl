# Gestionale aziendale per la gestione dei dipendenti
from pathlib import Path
from urllib.parse import urlparse

import psycopg2
from psycopg2 import Error

from modello_ml import addestra_modello

from ai_query import menu_ai

from etl_pipeline import read_input_settings, crea_engine, create_ETL_pipeline, crea_grafici

# I parametri (database, percorsi, nomi dei file) stanno in un unico posto:
# il file ETL_settings.csv, nella cartella principale del progetto (sopra src/).
BASE_DIR = Path(__file__).resolve().parent.parent
SETTINGS_FILE = BASE_DIR / "settings" / "ETL_settings.csv"

engine = None        # usato da pandas (read_sql, to_sql)
connessione = None   # usata dalle query del menu (psycopg2)
cursore = None
OUTPUT_DIR = None    # cartella di CSV pulito e grafici


# =====================================================================
# IMPOSTAZIONI E CONNESSIONE
# =====================================================================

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
        print("9 - Modello ML: stipendio sopra/sotto la mediana")
        print("10 - Chiedi qualcosa al database con l'AI")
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
        elif scelta == "9":
            addestra_modello(engine)
        elif scelta == "10":
            menu_ai(connessione)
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
