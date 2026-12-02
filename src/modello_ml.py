# Modello ML: prevede se lo stipendio è sopra la mediana
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

QUERY_ML = """
    SELECT d.stipendio, d.data_assunzione, r.nome AS reparto
    FROM dipendente d
    INNER JOIN dipartimento r ON d.id_dipartimento = r.id
"""


def addestra_modello(engine):
    # 1. Carico i dati dal database
    df = pd.read_sql(QUERY_ML, engine)
    if len(df) < 8:
        print("Servono almeno 8 dipendenti per addestrare il modello.")
        return

    # 2. Anzianità in anni
    df["data_assunzione"] = pd.to_datetime(df["data_assunzione"])
    df["anzianita"] = (pd.Timestamp.today() - df["data_assunzione"]).dt.days / 365.25

    # 3. Target: 1 se lo stipendio è sopra la mediana, 0 altrimenti
    mediana = df["stipendio"].median()
    df["sopra_mediana"] = (df["stipendio"] > mediana).astype(int)

    # 4. Variabili di input: anzianità + reparto trasformato in colonne 0/1
    X = pd.get_dummies(df[["anzianita", "reparto"]], columns=["reparto"], dtype=int)
    y = df["sopra_mediana"]

    # 5. Divisione train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42
    )

    # 6. Addestramento e valutazione
    modello = LogisticRegression(max_iter=1000)
    modello.fit(X_train, y_train)
    previsioni = modello.predict(X_test)

    print(f"\nMediana stipendi: {mediana:.2f} euro")
    print(f"Dipendenti usati: {len(df)} (test: {len(X_test)})")
    print(f"Accuracy: {accuracy_score(y_test, previsioni):.2f}")