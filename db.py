# -*- coding: utf-8 -*-
"""
Accesso ai dati del registro non conformita'.

Il Pareto, il costo mensile con incidenza e la quadratura fra le due sorgenti
sono viste SQL: sono aggregazioni che il database fa meglio, e scritte una
volta valgono per chiunque interroghi i dati, non solo per questa interfaccia.
"""

import os
import sqlite3

import pandas as pd
import streamlit as st

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qualita.db')


def _connessione():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.execute('PRAGMA foreign_keys = ON')
    return con


@st.cache_data(show_spinner=False)
def q(sql: str, parametri: tuple = ()) -> pd.DataFrame:
    con = _connessione()
    try:
        return pd.read_sql_query(sql, con, params=parametri)
    finally:
        con.close()


def _in(n: int) -> str:
    return ', '.join('?' * n)


# --- lookup ----------------------------------------------------------------
def clienti() -> list:
    return q('SELECT ragione_sociale FROM clienti ORDER BY ragione_sociale')['ragione_sociale'].tolist()


def tipi_difetto() -> list:
    return q('SELECT descrizione FROM tipi_difetto ORDER BY descrizione')['descrizione'].tolist()


def stati() -> list:
    return ['Aperta', 'Analisi causa', 'Azione in corso', 'Chiusa']


# --- registro ---------------------------------------------------------------
def registro(stati_sel=None, clienti_sel=None, difetti_sel=None) -> pd.DataFrame:
    """Registro filtrato. I filtri li applica il database: su un registro vero
    non si caricano tutte le righe per poi scartarle in memoria."""
    dove, par = [], []
    if stati_sel:
        dove.append(f'stato IN ({_in(len(stati_sel))})'); par += list(stati_sel)
    if clienti_sel:
        dove.append(f'cliente IN ({_in(len(clienti_sel))})'); par += list(clienti_sel)
    if difetti_sel:
        dove.append(f'difetto IN ({_in(len(difetti_sel))})'); par += list(difetti_sel)
    filtro = ('WHERE ' + ' AND '.join(dove)) if dove else ''
    return q(f'''
        SELECT numero        AS ID,
               data_apertura AS data,
               periodo, cliente, difetto, origine, pezzi, costo, stato, giorni_chiusura
        FROM   v_registro {filtro}
        ORDER BY data_apertura DESC
    ''', tuple(par))


def sintesi() -> dict:
    r = q('''
        SELECT COUNT(*)                                            AS totali,
               SUM(CASE WHEN stato <> 'Chiusa' THEN 1 ELSE 0 END)  AS aperte,
               AVG(giorni_chiusura)                                AS giorni_medi,
               SUM(costo)                                          AS costo_totale
        FROM   non_conformita
    ''').iloc[0]
    ultimi = q('''
        SELECT SUM(costo) AS costo, SUM(fatturato) AS fatturato
        FROM   (SELECT costo, fatturato FROM v_costo_mensile
                ORDER BY periodo DESC LIMIT 12)
    ''').iloc[0]
    return {
        'totali': int(r['totali']), 'aperte': int(r['aperte']),
        'giorni_medi': r['giorni_medi'], 'costo_totale': r['costo_totale'],
        'costo_12m': ultimi['costo'], 'fatturato_12m': ultimi['fatturato'],
        'incidenza_12m': (ultimi['costo'] / ultimi['fatturato']) if ultimi['fatturato'] else None,
    }


# --- analisi ----------------------------------------------------------------
def pareto() -> pd.DataFrame:
    """Pareto dei difetti con la percentuale cumulata calcolata in SQL."""
    return q('SELECT * FROM v_pareto_difetti ORDER BY costo DESC')


def trend_mensile() -> pd.DataFrame:
    return q('SELECT periodo, casi FROM v_costo_mensile ORDER BY periodo')


def per_origine() -> pd.DataFrame:
    return q('''
        SELECT origine, SUM(costo) AS costo, COUNT(*) AS casi
        FROM   v_registro GROUP BY origine ORDER BY costo DESC
    ''')


def costo_mensile() -> pd.DataFrame:
    return q('SELECT * FROM v_costo_mensile ORDER BY periodo')


def costo_per_cliente() -> pd.DataFrame:
    return q('''
        SELECT cliente, SUM(costo) AS costo, COUNT(*) AS casi
        FROM   v_registro GROUP BY cliente ORDER BY costo
    ''')


def quadratura() -> pd.DataFrame:
    """Le due sorgenti di produzione a confronto: tabelle distinte, non colonne."""
    return q('SELECT * FROM v_quadratura ORDER BY periodo')
