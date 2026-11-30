-- =====================================================================
-- GESTIONALE DIPENDENTI - tabelle e dati iniziali
--
-- Da eseguire UNA SOLA VOLTA su un database VUOTO (per primo):
--
--   psql -U postgres -d nome_database -f sql/01_tabelle_e_dati.sql
-- =====================================================================


-- =====================================================================
-- TABELLE
-- =====================================================================

CREATE TABLE dipartimento (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL UNIQUE,
    sede VARCHAR(100),
    budget NUMERIC(12,2)
);

CREATE TABLE dipendente (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(50),
    cognome VARCHAR(50),
    email VARCHAR(100) NOT NULL UNIQUE,
    data_assunzione DATE,
    stipendio NUMERIC(10,2),
    id_dipartimento INT REFERENCES dipartimento(id) ON DELETE CASCADE
);


-- =====================================================================
-- DATI INIZIALI
-- =====================================================================

INSERT INTO dipartimento (nome, sede, budget) VALUES
    ('Vendite', 'Milano', 500000),
    ('IT', 'Cagliari', 800000),
    ('Risorse Umane', 'Roma', 300000),
    ('Marketing', 'Torino', 400000),
    ('Logistica', 'Napoli', 350000),
    ('Amministrazione', 'Bologna', NULL);   -- reparto senza dipendenti e senza budget

INSERT INTO dipendente (nome, cognome, email, data_assunzione, stipendio, id_dipartimento) VALUES
    ('Mario', 'Rossi', 'mario.rossi@azienda.it', '2019-03-15', 2400, 1),
    ('Luca', 'Rossi', 'luca.rossi@azienda.it', '2020-06-01', 2600, 2),
    ('Anna', 'Rossi', 'anna.rossi@azienda.it', '2021-09-20', 2300, 3),
    ('Giulia', 'Bianchi', 'giulia.bianchi@azienda.it', '2018-01-10', 2900, 2),
    ('Paolo', 'Verdi', 'paolo.verdi@azienda.it', '2022-02-28', 2100, 4),
    ('Francesca', 'Carta', 'francesca.carta@azienda.it', '2022-07-11', 2500, 3),
    ('Davide', 'Basile', 'davide.basile@azienda.it', '2021-03-08', 2700, 3),
    ('Chiara', 'Marras', 'chiara.marras@azienda.it', '2023-09-18', 2200, 1),
    ('Stefano', 'Pinna', 'stefano.pinna@azienda.it', '2020-12-01', 3000, 2),
    ('Laura', 'Serra', 'laura.serra@azienda.it', '2024-02-12', 2050, 4),
    ('Andrea', 'Melis', 'andrea.melis@azienda.it', '2019-10-25', 2800, 1),
    ('Valentina', 'Cocco', 'valentina.cocco@azienda.it', '2018-05-30', 3200, 3),
    ('Giorgio', 'Lai', 'giorgio.lai@azienda.it', NULL, 1900, 4);   -- data di assunzione mancante
