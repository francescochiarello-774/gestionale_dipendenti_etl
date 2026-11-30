-- =====================================================================
-- GESTIONALE DIPENDENTI - VIEW analitiche
--
-- Da eseguire dopo 01_tabelle_e_dati.sql. Si può rilanciare quando vuoi:
-- ogni VIEW viene prima eliminata e poi ricreata, i dati non si toccano.
--
--   psql -U postgres -d nome_database -f sql/02_view.sql
-- =====================================================================


-- =====================================================================
-- VIEW ANALITICHE
-- =====================================================================

-- view1: fotografia per reparto (numero dipendenti, stipendio medio, anzianità media)
DROP VIEW IF EXISTS view1;
CREATE VIEW view1 AS
SELECT d.nome AS reparto,
       COUNT(*) AS num_dipendenti,
       ROUND(AVG(e.stipendio), 2) AS stipendio_medio,
       ROUND(AVG(CURRENT_DATE - e.data_assunzione) / 365.0, 1) AS anzianita_media
FROM dipendente e
JOIN dipartimento d ON e.id_dipartimento = d.id
WHERE e.stipendio > 0
  AND e.data_assunzione > '1900-01-01'
GROUP BY d.nome;

-- view2: trend delle assunzioni per anno
DROP VIEW IF EXISTS view2;
CREATE VIEW view2 AS
SELECT EXTRACT(YEAR FROM data_assunzione) AS anno,
       COUNT(*) AS assunzioni
FROM dipendente
WHERE data_assunzione > '1900-01-01'
GROUP BY anno
ORDER BY anno;

-- view3: dipendenti con reparto e fascia di stipendio (usata per i grafici)
DROP VIEW IF EXISTS view3;
CREATE VIEW view3 AS
SELECT e.nome, e.cognome,
       COALESCE(d.nome, 'Senza reparto') AS reparto,
       e.stipendio,
       CASE
         WHEN e.stipendio = 0 THEN 'non valido'
         WHEN e.stipendio < 2200 THEN 'bassa'
         WHEN e.stipendio < 2800 THEN 'media'
         ELSE 'alta'
       END AS fascia
FROM dipendente e
LEFT JOIN dipartimento d ON e.id_dipartimento = d.id;

-- view4: stipendio medio per reparto (usata per il grafico delle medie)
DROP VIEW IF EXISTS view4;
CREATE VIEW view4 AS
SELECT r.nome AS reparto,
       ROUND(AVG(d.stipendio)::numeric, 2) AS media_stipendi
FROM dipendente d
INNER JOIN dipartimento r ON d.id_dipartimento = r.id
WHERE d.stipendio > 0
GROUP BY r.nome;
