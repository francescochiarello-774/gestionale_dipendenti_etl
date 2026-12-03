# Funzione AI del gestionale: trasforma una domanda in italiano in una query SQL
# e la esegue sul database usando la connessione gia' aperta da gestionale.py
import pandas as pd
from openai import OpenAI
from psycopg2 import Error

from config_ai import API_KEY, MODEL

client = OpenAI(api_key=API_KEY)


# =====================================================================
# DESCRIZIONE DEL DATABASE (serve a ChatGPT per scrivere query corrette)
# =====================================================================

SCHEMA = """
Tabella dipartimento: id, nome, sede
Tabella dipendente: id, nome, cognome, email, data_assunzione, stipendio, id_dipartimento (chiave esterna verso dipartimento.id)
Il "reparto" di un dipendente e' dipartimento.nome, la sede e' dipartimento.sede.
Per mostrare reparto o sede serve un JOIN tra dipendente e dipartimento.
Uno stipendio uguale a 0 significa dato mancante: escludilo da medie e minimi.
La data_assunzione 1900-01-01 significa data mancante.
"""

ISTRUZIONI = f"""Sei un assistente che traduce richieste in italiano in query SQL per PostgreSQL.
Usa SOLO queste tabelle:
{SCHEMA}
Rispondi SOLO con la query SQL, senza spiegazioni e senza backtick.
Genera solo query SELECT."""


# =====================================================================
# DA DOMANDA A QUERY
# =====================================================================

def domanda_a_sql(domanda):
    """Manda la richiesta a ChatGPT e restituisce la query SQL generata."""
    risposta = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": ISTRUZIONI},
            {"role": "user", "content": domanda},
        ],
    )
    sql = risposta.choices[0].message.content.strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql


def sql_sicura(sql):
    """Accetta solo una singola query SELECT."""
    sql = sql.strip().rstrip(";")
    if ";" in sql:
        return False
    parole = sql.lower().split()
    if len(parole) == 0 or parole[0] != "select":
        return False
    vietate = ["insert", "update", "delete", "drop", "truncate", "alter", "create"]
    for parola in parole:
        if parola in vietate:
            return False
    return True


# =====================================================================
# ESECUZIONE SUL DATABASE
# =====================================================================

def chiedi_al_database(domanda, connessione):
    """Genera la query, la controlla, la esegue e stampa il risultato.
    Usa la connessione psycopg2 del gestionale (passata come parametro)."""
    cursore = connessione.cursor()
    try:
        sql = domanda_a_sql(domanda)
        print("Query generata:", sql)

        if not sql_sicura(sql):
            print("Query non consentita: sono permesse solo SELECT.")
            return

        # Transazione in sola lettura: il database rifiuta qualsiasi modifica.
        # SET TRANSACTION deve essere il primo comando della transazione,
        # per questo prima si chiude con rollback() quella eventualmente aperta.
        connessione.rollback()
        cursore.execute("SET TRANSACTION READ ONLY")

        cursore.execute(sql)
        righe = cursore.fetchall()
        colonne = [c[0] for c in cursore.description]

        if len(righe) == 0:
            print("Nessun risultato.")
        else:
            tabella = pd.DataFrame(righe, columns=colonne)
            print()
            print(tabella.to_string(index=False))
    except (Exception, Error) as errore:
        print("Errore:", errore)
    finally:
        # chiude la transazione di sola lettura: la connessione resta pulita
        # per le altre opzioni del menu
        connessione.rollback()
        cursore.close()


def menu_ai(connessione):
    """Opzione del menu del gestionale."""
    domanda = input("Cosa vuoi sapere? ")
    chiedi_al_database(domanda, connessione)
