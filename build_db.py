# -*- coding: utf-8 -*-
"""
Costruisce il database qualita' della demo (qualita.db) da schema.sql.

Genera 24 mesi di non conformita' con una distribuzione volutamente sbilanciata
fra i tipi di difetto: senza sbilanciamento il Pareto sarebbe piatto e non
direbbe nulla. Genera anche le due sorgenti di produzione da quadrare, con due
scarti iniettati oltre la tolleranza.

Seed fisso: il database e' sempre lo stesso.

    python build_db.py
"""

import os
import sqlite3

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(QUI, 'qualita.db')
SCHEMA = os.path.join(QUI, 'schema.sql')

CLIENTI = [('CL-01', 'Cliente Alfa'), ('CL-02', 'Cliente Beta'), ('CL-03', 'Cliente Gamma'),
           ('CL-04', 'Cliente Delta'), ('CL-05', 'Cliente Epsilon'), ('CL-06', 'Cliente Zeta')]

# peso e costo medio: la distribuzione e' sbilanciata di proposito, e' cio' che
# rende leggibile il Pareto
DIFETTI = [
    ('DF-01', 'Difetto dimensionale', 0.24, 520),
    ('DF-02', 'Difetto estetico', 0.22, 300),
    ('DF-03', 'Componente errato o mancante', 0.18, 610),
    ('DF-04', 'Errore di assemblaggio', 0.15, 560),
    ('DF-05', 'Imballo danneggiato', 0.11, 180),
    ('DF-06', 'Etichetta / documenti errati', 0.10, 120),
]
ORIGINI = [('OR-01', 'Processo interno', 0.45), ('OR-02', 'Materiale da fornitore', 0.28),
           ('OR-03', 'Specifica cliente non chiara', 0.15), ('OR-04', 'Trasporto / logistica', 0.12)]
STATI = ['Aperta', 'Analisi causa', 'Azione in corso', 'Chiusa']


def periodi(n=24, anno=2024, mese=1):
    out = []
    for _ in range(n):
        out.append(f'{anno:04d}-{mese:02d}-01')
        mese += 1
        if mese > 12:
            mese, anno = 1, anno + 1
    return out


def costruisci():
    if os.path.exists(DB):
        os.remove(DB)

    con = sqlite3.connect(DB)
    con.execute('PRAGMA foreign_keys = ON')
    with open(SCHEMA, encoding='utf-8') as f:
        con.executescript(f.read())

    rng = np.random.default_rng(11)

    con.executemany('INSERT INTO clienti (codice, ragione_sociale) VALUES (?, ?)', CLIENTI)
    con.executemany('INSERT INTO tipi_difetto (codice, descrizione) VALUES (?, ?)',
                    [(c, d) for c, d, _p, _co in DIFETTI])
    con.executemany('INSERT INTO origini (codice, descrizione) VALUES (?, ?)',
                    [(c, d) for c, d, _p in ORIGINI])

    pesi_dif = [p for _c, _d, p, _co in DIFETTI]
    pesi_ori = [p for _c, _d, p in ORIGINI]
    tutti = periodi()
    ultimo = tutti[-1]

    righe = []
    numero = 1200
    for per in tutti:
        for _ in range(max(2, int(rng.normal(7, 2)))):
            numero += 1
            i = int(rng.choice(len(DIFETTI), p=pesi_dif))
            costo_medio = DIFETTI[i][3]
            costo = max(40.0, rng.normal(costo_medio, costo_medio * 0.35))
            # le NC piu' vecchie sono quasi tutte chiuse, le recenti no
            mesi_fa = tutti.index(ultimo) - tutti.index(per)
            if mesi_fa > 2:
                stato, giorni = 'Chiusa', max(1.0, rng.normal(12, 6))
            else:
                stato = STATI[int(rng.choice(4, p=[0.10, 0.25, 0.30, 0.35]))]
                giorni = max(1.0, rng.normal(12, 6)) if stato == 'Chiusa' else None
            righe.append((
                f'NC-{numero}',
                f'{per[:8]}{int(rng.integers(1, 28)):02d}',
                per,
                int(rng.integers(1, len(CLIENTI) + 1)),
                i + 1,
                int(rng.choice(len(ORIGINI), p=pesi_ori)) + 1,
                int(max(5, rng.normal(180, 120))),
                costo, stato, giorni))

    con.executemany(
        'INSERT INTO non_conformita (numero, data_apertura, periodo, cliente_id, difetto_id, '
        'origine_id, pezzi, costo, stato, giorni_chiusura) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        righe)

    for per in tutti:
        con.execute('INSERT INTO fatturato_mensile (periodo, fatturato) VALUES (?, ?)',
                    (per, 900_000 * rng.normal(1, 0.08)))

    # --- le due sorgenti da quadrare ---------------------------------------
    rng2 = np.random.default_rng(3)
    for k, per in enumerate(tutti[-12:]):
        reparto = 3000 * rng2.normal(1, 0.06)
        gestionale = reparto * rng2.normal(1, 0.008)
        if k == 4:
            gestionale = reparto * 0.93     # scarto iniettato: -7%
        if k == 9:
            gestionale = reparto * 1.05     # scarto iniettato: +5%
        con.execute('INSERT INTO produzione_reparto (periodo, pezzi) VALUES (?, ?)', (per, reparto))
        con.execute('INSERT INTO produzione_gestionale (periodo, pezzi) VALUES (?, ?)',
                    (per, gestionale))

    con.commit()
    conteggi = {t: con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]
                for t in ('clienti', 'tipi_difetto', 'origini', 'non_conformita',
                          'fatturato_mensile', 'produzione_reparto', 'produzione_gestionale')}
    con.close()
    return conteggi


if __name__ == '__main__':
    c = costruisci()
    print(f'Database creato: {DB}')
    for tabella, n in c.items():
        print(f'  {tabella:<24} {n:>6} righe')
