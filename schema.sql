-- ---------------------------------------------------------------------------
-- Schema del registro non conformita' e controlli dati (demo, dati simulati)
--
-- Le tabelle di lookup (difetti, origini, clienti) non sono pedanteria: sono
-- il motivo per cui il Pareto ha senso. Se il tipo di difetto fosse un campo
-- di testo libero, "Difetto estetico" e "difetto estetico " sarebbero due
-- categorie diverse e la statistica non direbbe nulla. Una chiave esterna
-- rende impossibile scrivere una categoria che non esiste.
-- ---------------------------------------------------------------------------

PRAGMA foreign_keys = ON;

-- --- Anagrafiche e lookup ---------------------------------------------------

CREATE TABLE clienti (
    id              INTEGER PRIMARY KEY,
    codice          TEXT    NOT NULL UNIQUE,
    ragione_sociale TEXT    NOT NULL
);

CREATE TABLE tipi_difetto (
    id          INTEGER PRIMARY KEY,
    codice      TEXT    NOT NULL UNIQUE,
    descrizione TEXT    NOT NULL
);

CREATE TABLE origini (
    id          INTEGER PRIMARY KEY,
    codice      TEXT    NOT NULL UNIQUE,
    descrizione TEXT    NOT NULL
);

-- --- Registro ---------------------------------------------------------------

CREATE TABLE non_conformita (
    id              INTEGER PRIMARY KEY,
    numero          TEXT    NOT NULL UNIQUE,
    data_apertura   TEXT    NOT NULL,
    periodo         TEXT    NOT NULL,          -- 'YYYY-MM-01', per le aggregazioni
    cliente_id      INTEGER NOT NULL REFERENCES clienti(id),
    difetto_id      INTEGER NOT NULL REFERENCES tipi_difetto(id),
    origine_id      INTEGER NOT NULL REFERENCES origini(id),
    pezzi           INTEGER NOT NULL CHECK (pezzi > 0),
    costo           REAL    NOT NULL CHECK (costo >= 0),
    stato           TEXT    NOT NULL CHECK (stato IN
                        ('Aperta', 'Analisi causa', 'Azione in corso', 'Chiusa')),
    giorni_chiusura REAL    CHECK (giorni_chiusura IS NULL OR giorni_chiusura >= 0)
);

-- Una NC chiusa deve avere i giorni di chiusura, una aperta non puo' averli.
CREATE TRIGGER trg_nc_coerenza_chiusura
BEFORE INSERT ON non_conformita
FOR EACH ROW
WHEN (NEW.stato = 'Chiusa' AND NEW.giorni_chiusura IS NULL)
  OR (NEW.stato <> 'Chiusa' AND NEW.giorni_chiusura IS NOT NULL)
BEGIN
    SELECT RAISE(ABORT, 'stato e giorni_chiusura incoerenti');
END;

CREATE TABLE fatturato_mensile (
    id        INTEGER PRIMARY KEY,
    periodo   TEXT    NOT NULL UNIQUE,
    fatturato REAL    NOT NULL CHECK (fatturato > 0)
);

-- --- Le due sorgenti da quadrare -------------------------------------------
-- Stessa grandezza dichiarata da due sistemi diversi: il conteggio del reparto
-- e quello registrato a gestionale. Tabelle separate, non due colonne.

CREATE TABLE produzione_reparto (
    id       INTEGER PRIMARY KEY,
    periodo  TEXT    NOT NULL UNIQUE,
    pezzi    REAL    NOT NULL CHECK (pezzi >= 0)
);

CREATE TABLE produzione_gestionale (
    id       INTEGER PRIMARY KEY,
    periodo  TEXT    NOT NULL UNIQUE,
    pezzi    REAL    NOT NULL CHECK (pezzi >= 0)
);

CREATE INDEX idx_nc_periodo ON non_conformita (periodo);
CREATE INDEX idx_nc_cliente ON non_conformita (cliente_id);
CREATE INDEX idx_nc_difetto ON non_conformita (difetto_id);

-- --- Viste ------------------------------------------------------------------

CREATE VIEW v_registro AS
SELECT  n.numero, n.data_apertura, n.periodo,
        c.ragione_sociale AS cliente,
        t.descrizione     AS difetto,
        o.descrizione     AS origine,
        n.pezzi, n.costo, n.stato, n.giorni_chiusura
FROM    non_conformita n
JOIN    clienti c      ON c.id = n.cliente_id
JOIN    tipi_difetto t ON t.id = n.difetto_id
JOIN    origini o      ON o.id = n.origine_id;

-- Pareto con la percentuale cumulata calcolata in SQL: la somma progressiva e'
-- una window function sull'ordinamento per costo decrescente, il totale e' una
-- finestra sull'intera partizione. La regola 80/20 esce dalla query.
CREATE VIEW v_pareto_difetti AS
SELECT  difetto,
        SUM(costo)                        AS costo,
        COUNT(*)                          AS casi,
        SUM(SUM(costo)) OVER w_cum        AS costo_cumulato,
        SUM(SUM(costo)) OVER w_cum
            / SUM(SUM(costo)) OVER ()     AS pct_cumulata
FROM    v_registro
GROUP BY difetto
WINDOW  w_cum AS (ORDER BY SUM(costo) DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW);

-- Costo della non qualita' per mese e incidenza sul fatturato dello stesso
-- periodo: LEFT JOIN dal fatturato, cosi' un mese senza NC resta a zero
-- invece di sparire dalla serie.
CREATE VIEW v_costo_mensile AS
SELECT  f.periodo,
        COALESCE(SUM(n.costo), 0) AS costo,
        COUNT(n.id)               AS casi,
        f.fatturato,
        COALESCE(SUM(n.costo), 0) / f.fatturato AS incidenza
FROM    fatturato_mensile f
LEFT JOIN non_conformita n ON n.periodo = f.periodo
GROUP BY f.periodo, f.fatturato;

-- Quadratura fra le due sorgenti di produzione.
CREATE VIEW v_quadratura AS
SELECT  r.periodo,
        r.pezzi AS pezzi_reparto,
        g.pezzi AS pezzi_gestionale,
        g.pezzi - r.pezzi AS scarto,
        CASE WHEN r.pezzi > 0 THEN g.pezzi / r.pezzi - 1 END AS scarto_pct
FROM    produzione_reparto r
JOIN    produzione_gestionale g ON g.periodo = r.periodo;
