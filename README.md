# Gestione Non Conformità & Qualità dei Dati — Demo

Demo pubblica di due strumenti di gestione qualità per una **PMI manifatturiera simulata**: il registro delle non conformità (reclami, difetti, resi) e i controlli di coerenza dei dati. Dati generati, zero dati aziendali.

> Il mestiere è lo stesso in ogni processo dove un errore in uscita costa caro — qualità, back-office, amministrazione: **intercettarlo prima che arrivi al cliente**. L'errore intercettato costa molto meno di quello che esce.

## 📋 Cosa contiene

| Tab | Contenuto |
|-----|-----------|
| **Registro segnalazioni** | 24 mesi di reclami/difetti/resi: filtri per stato/cliente/tipo, KPI (aperte, pezzi coinvolti, costo) |
| **Pareto & Trend** | La regola 80/20 applicata ai problemi: il Pareto decide dove concentrare le azioni. Trend mensile, ripartizione per origine |
| **Costo della non qualità** | Costo mensile e incidenza sul fatturato con soglia di attenzione; costo per cliente. Un errore è un costo doppio: rilavorazione + capacità usata per rifare il lavoro |
| **Coerenza dei dati** | Controlli automatici tra due fonti (reparto vs gestionale) con soglia regolabile — 2 scarti da scovare. Stesso principio di qualsiasi quadratura tra sistemi |
| **Metodo** | Come si gestisce una segnalazione (contenimento → causa → azione → verifica) e perché è lo stesso mestiere delle operations |

## 🧠 Principi

- **Si cerca la causa, non il colpevole** — il punto non è "zero errori", è **zero errori ripetuti**
- **Una segnalazione non si chiude finché l'azione correttiva non è verificata**
- **Origine ≠ colpa** — "materiale da fornitore" apre una rivalsa, "specifica non chiara" apre una revisione degli accordi
- **Nessun numero viene pubblicato se una quadratura non torna** — un report sbagliato è peggio di un report in ritardo

## Il database

I dati stanno in un **database SQLite** (`qualita.db`), con le tabelle di lookup separate dal registro.

```
clienti ──────┐
tipi_difetto ─┼──< non_conformita   (160 righe, 24 mesi)
origini ──────┘
                  fatturato_mensile      (24)
                  produzione_reparto     (12)  ─┐ le due sorgenti
                  produzione_gestionale  (12)  ─┘ da quadrare
```

**Perché le tabelle di lookup contano.** Se il tipo di difetto fosse un campo di testo libero, "Difetto estetico" e "difetto estetico " sarebbero due categorie diverse e il Pareto non direbbe nulla. Una chiave esterna rende impossibile scrivere una categoria che non esiste: la qualità della statistica comincia dallo schema.

**Un trigger tiene coerente lo stato.** Una non conformità chiusa deve avere i giorni di chiusura; una aperta non può averli. La regola sta nel database, quindi vale anche per chi scrive senza passare dall'app.

Le viste fanno il lavoro:

- `v_pareto_difetti` — Pareto con la **percentuale cumulata calcolata in SQL** (`SUM(SUM(costo)) OVER`): la regola 80/20 esce dalla query. Nel dataset tre difetti su sei fanno il 79% del costo
- `v_costo_mensile` — costo e incidenza sul fatturato, con `LEFT JOIN` dal fatturato così un mese senza non conformità resta a zero invece di sparire dalla serie
- `v_quadratura` — le due sorgenti di produzione a confronto: due tabelle distinte, non due colonne dello stesso foglio

| File | Cosa contiene |
|---|---|
| `schema.sql` | Tabelle, vincoli, trigger, indici, viste |
| `build_db.py` | Genera il registro con seed fisso e inietta gli scarti |
| `db.py` | Le query; i filtri del registro li applica il database |
| `app.py` | Solo presentazione |

```bash
python build_db.py
```

## 🚀 Avvio

```bash
git clone https://github.com/andrea-milaneschi/Non-conformit-demo.git
cd Non-conformit-demo
pip install -r requirements.txt
streamlit run app.py
```

Nessun file esterno richiesto (dati deterministici, seed fisso).

## Roadmap

Questa demo mostra il metodo. Sul registro reale:

- **In corso** — Collegamento tra costo della non qualita e marginalita di commessa, per vedere quanto un difetto ricorrente erode il margine di una linea.
- **Prossimo** — Azioni correttive con responsabile e scadenza tracciate nello stesso sistema, con promemoria automatici.
- **Esploro** — Estensione dei controlli di coerenza a tutte le fonti dati aziendali, non solo produzione.

## 👤 Autore

**Andrea Milaneschi** — Analista dati & Controllo di gestione. Responsabile Laboratorio Controllo Qualità e R&S. Master in Controllo di Gestione (24ORE Business School, in corso).

- 📧 andreamilaneschi95@gmail.com
- 🔗 [GitHub](https://github.com/andrea-milaneschi)
- 📄 [CV completo](https://github.com/andrea-milaneschi/digital-resume/blob/main/CV_Milaneschi_Andrea.pdf)
