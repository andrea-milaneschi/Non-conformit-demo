"""
Gestione Non Conformità & Qualità dei Dati — Demo
-------------------------------------------------
Demo pubblica di due strumenti di gestione qualità per una PMI manifatturiera:
1. Il registro delle non conformità (reclami, difetti, resi): apertura,
   causa, azione correttiva, Pareto delle cause, costo della non qualità.
2. I controlli di coerenza dei dati: verifiche automatiche tra due fonti
   prima che i numeri finiscano in un report.

Il mestiere è lo stesso in ogni processo dove un errore in uscita costa caro:
intercettarlo prima che arrivi al cliente.

Tutti i dati sono generati e completamente inventati, su un'azienda simulata.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title='Gestione Qualità & Dati — Demo', page_icon='🔍', layout='wide')

st.markdown('''
<style>
.block-container {padding-top: 1.4rem;}
.summary-box {background: linear-gradient(135deg, #102A43 0%, #243B53 100%); color: white; border-radius: 22px; padding: 22px 26px; margin-bottom: 18px; box-shadow: 0 8px 22px rgba(16,42,67,0.18);}
.summary-title {font-size: 1.3rem; font-weight: 800; margin-bottom: 6px;}
.summary-text {font-size: 1.02rem; color: #D9E2EC;}
.small-note {color: #607080; font-size: 0.92rem;}
</style>
''', unsafe_allow_html=True)

BLU = '#345995'
ARANCIO = '#F46036'
ROSSO = '#D7263D'
VERDE = '#2E7D32'

def eur(v):
    if pd.isna(v):
        return '€0'
    return '€' + format(float(v), ',.0f').replace(',', '.')

def num(v):
    if pd.isna(v):
        return '0'
    return format(float(v), ',.0f').replace(',', '.')

def pct(v):
    if pd.isna(v):
        return '0,0%'
    return format(float(v) * 100, ',.1f').replace(',', 'X').replace('.', ',').replace('X', '.') + '%'

def badge(text, kind='ok'):
    colors = {'ok': ('#E8F5E9', '#1B5E20'), 'warn': ('#FFF8E1', '#F57F17'), 'bad': ('#FFEBEE', '#B71C1C'), 'info': ('#E3F2FD', '#0D47A1')}
    bg, fg = colors.get(kind, ('#ECEFF1', '#37474F'))
    return f'<span style="background:{bg};color:{fg};padding:4px 8px;border-radius:999px;font-weight:700;font-size:12px;">{text}</span>'

# ---------------------------------------------------------------
# Dati generati — azienda manifatturiera simulata
# ---------------------------------------------------------------
DIFETTI = {
    'Difetto dimensionale':        {'p': 0.24, 'costo_medio': 520},
    'Difetto estetico':            {'p': 0.22, 'costo_medio': 300},
    'Componente errato o mancante': {'p': 0.18, 'costo_medio': 610},
    'Errore di assemblaggio':      {'p': 0.15, 'costo_medio': 560},
    'Imballo danneggiato':         {'p': 0.11, 'costo_medio': 180},
    'Etichetta / documenti errati': {'p': 0.10, 'costo_medio': 120},
}
ORIGINI = ['Processo interno', 'Materiale da fornitore', 'Specifica cliente non chiara', 'Trasporto / logistica']
CLIENTI = ['Cliente Alfa', 'Cliente Beta', 'Cliente Gamma', 'Cliente Delta', 'Cliente Epsilon', 'Cliente Zeta']
FASI = ['Aperta', 'Analisi causa', 'Azione in corso', 'Chiusa']

@st.cache_data(show_spinner=False)
def genera():
    rng = np.random.default_rng(11)
    mesi = pd.date_range('2024-01-01', periods=24, freq='MS')
    rows = []
    rec_id = 100
    for m in mesi:
        n = max(2, int(rng.normal(7, 2)))
        for _ in range(n):
            rec_id += 1
            difetto = rng.choice(list(DIFETTI.keys()), p=[d['p'] for d in DIFETTI.values()])
            costo = max(40, rng.normal(DIFETTI[difetto]['costo_medio'], DIFETTI[difetto]['costo_medio'] * 0.35))
            eta = (pd.Timestamp('2025-12-31') - m).days
            if eta > 60:
                stato = 'Chiusa'
            else:
                stato = rng.choice(FASI, p=[0.10, 0.25, 0.30, 0.35])
            giorni = max(1, rng.normal(12, 6)) if stato == 'Chiusa' else np.nan
            rows.append({
                'ID': f'{1000 + rec_id}',
                'data': m + pd.Timedelta(days=int(rng.integers(0, 27))),
                'mese': m,
                'cliente': rng.choice(CLIENTI),
                'difetto': difetto,
                'origine': rng.choice(ORIGINI, p=[0.45, 0.28, 0.15, 0.12]),
                'pezzi': int(max(5, rng.normal(180, 120))),
                'costo': costo,
                'stato': stato,
                'giorni_chiusura': giorni,
            })
    df = pd.DataFrame(rows)
    fatt = pd.DataFrame({'mese': mesi, 'fatturato': 900_000 * rng.normal(1, 0.08, len(mesi))})
    return df, fatt

reg, fatt = genera()

# ---------------------------------------------------------------
# Header
# ---------------------------------------------------------------
st.title('Gestione Non Conformità & Qualità dei Dati — Demo')
st.caption('Demo (dati generati su azienda simulata) di due strumenti: il registro delle non conformità con '
           'Pareto delle cause e costo della non qualità, e i controlli di coerenza dei dati.')

aperte = len(reg[reg['stato'] != 'Chiusa'])
tempo_medio = reg['giorni_chiusura'].mean()
costo_12m = reg[reg['mese'] >= reg['mese'].max() - pd.DateOffset(months=11)]['costo'].sum()
fatt_12m = fatt[fatt['mese'] >= fatt['mese'].max() - pd.DateOffset(months=11)]['fatturato'].sum()
incidenza = costo_12m / fatt_12m

st.markdown(
    f'<div class="summary-box"><div class="summary-title">Stato del sistema qualità</div>'
    f'<div class="summary-text">{aperte} segnalazioni aperte · tempo medio di chiusura {tempo_medio:.0f} giorni · '
    f'costo della non qualità negli ultimi 12 mesi {eur(costo_12m)} ({pct(incidenza)} del fatturato). '
    f'Poche cause spiegano la maggior parte del costo: è lì che conviene intervenire.</div></div>',
    unsafe_allow_html=True)

tabs = st.tabs(['Registro segnalazioni', 'Pareto & Trend', 'Costo della non qualità', 'Coerenza dei dati', 'Metodo'])

# ---------------------------------------------------------------
# TAB 1 — Registro
# ---------------------------------------------------------------
with tabs[0]:
    st.subheader('Registro delle segnalazioni')
    st.caption('Ogni reclamo, difetto o reso diventa una riga tracciata: chi, cosa, quanto è costato, a che punto è.')
    f1, f2, f3 = st.columns(3)
    with f1:
        stato_f = st.multiselect('Stato', FASI, default=FASI)
    with f2:
        cliente_f = st.multiselect('Cliente', CLIENTI, default=CLIENTI)
    with f3:
        difetto_f = st.multiselect('Tipo di problema', list(DIFETTI.keys()), default=list(DIFETTI.keys()))

    r = reg[reg['stato'].isin(stato_f) & reg['cliente'].isin(cliente_f) & reg['difetto'].isin(difetto_f)] \
        .sort_values('data', ascending=False)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric('Segnalazioni nel filtro', num(len(r)))
    k2.metric('Aperte', num(len(r[r['stato'] != 'Chiusa'])))
    k3.metric('Pezzi coinvolti', num(r['pezzi'].sum()))
    k4.metric('Costo totale', eur(r['costo'].sum()))

    mostra = r[['ID', 'data', 'cliente', 'difetto', 'origine', 'pezzi', 'costo', 'stato']].copy()
    mostra['data'] = mostra['data'].dt.strftime('%d/%m/%Y')
    mostra['costo'] = mostra['costo'].map(eur)
    mostra = mostra.rename(columns={'difetto': 'tipo di problema'})
    st.dataframe(mostra, width='stretch', hide_index=True, height=420)
    st.markdown('<p class="small-note">Nel registro reale ogni riga ha anche: foto, lotto, azione immediata di '
                'contenimento, analisi della causa, azione correttiva con responsabile e scadenza, verifica finale. '
                'Una segnalazione non si chiude finché l\'azione correttiva non è verificata.</p>',
                unsafe_allow_html=True)

# ---------------------------------------------------------------
# TAB 2 — Pareto & trend
# ---------------------------------------------------------------
with tabs[1]:
    st.subheader('Pareto delle cause')
    st.caption('La regola 80/20 applicata ai problemi: poche cause generano la maggior parte del costo. '
               'Il Pareto decide dove concentrare le azioni correttive.')

    par = reg.groupby('difetto', as_index=False)['costo'].sum().sort_values('costo', ascending=False)
    par['cum_pct'] = par['costo'].cumsum() / par['costo'].sum()

    fig = go.Figure()
    fig.add_trace(go.Bar(x=par['difetto'], y=par['costo'], name='Costo', marker_color=BLU))
    fig.add_trace(go.Scatter(x=par['difetto'], y=par['cum_pct'], name='% cumulata', yaxis='y2',
                             line=dict(color=ARANCIO, width=3), mode='lines+markers'))
    fig.add_hline(y=0.8, yref='y2', line_dash='dash', line_color=ROSSO, annotation_text='80%')
    fig.update_layout(height=440, title='Pareto: costo per tipo di problema',
                      yaxis=dict(title='€'), yaxis2=dict(title='% cumulata', overlaying='y', side='right',
                                                          tickformat='.0%', range=[0, 1.05]),
                      hovermode='x unified')
    st.plotly_chart(fig, width='stretch')

    g1, g2 = st.columns(2)
    with g1:
        trend = reg.groupby('mese').size().reset_index(name='n')
        fig = px.line(trend, x='mese', y='n', markers=True, title='Segnalazioni aperte per mese')
        fig.update_traces(line_color=BLU, line_width=3)
        fig.update_layout(height=380, hovermode='x unified')
        st.plotly_chart(fig, width='stretch')
    with g2:
        orig = reg.groupby('origine', as_index=False)['costo'].sum()
        fig = px.pie(orig, names='origine', values='costo', hole=0.45, title='Costo per origine')
        fig.update_layout(height=380)
        st.plotly_chart(fig, width='stretch')

    st.markdown('<p class="small-note">Origine non vuol dire colpa: "materiale da fornitore" apre una richiesta di '
                'rivalsa, "specifica cliente non chiara" apre una revisione degli accordi. Il registro serve anche a '
                'ripartire i costi con criterio, non solo a contarli.</p>', unsafe_allow_html=True)

# ---------------------------------------------------------------
# TAB 3 — Costo della non qualità
# ---------------------------------------------------------------
with tabs[2]:
    st.subheader('Costo della non qualità')
    st.caption('È un costo doppio: il costo vivo della rilavorazione o del reso, più la capacità produttiva usata '
               'per rifare il lavoro invece di produrne di nuovo.')

    mensile = reg.groupby('mese', as_index=False)['costo'].sum().merge(fatt, on='mese')
    mensile['incidenza'] = mensile['costo'] / mensile['fatturato']

    k1, k2, k3 = st.columns(3)
    k1.metric('Costo ultimi 12 mesi', eur(costo_12m))
    k2.metric('Incidenza su fatturato', pct(incidenza))
    k3.metric('Costo medio per segnalazione', eur(reg['costo'].mean()))

    fig = go.Figure()
    fig.add_trace(go.Bar(x=mensile['mese'], y=mensile['costo'], name='Costo', marker_color=ARANCIO))
    fig.add_trace(go.Scatter(x=mensile['mese'], y=mensile['incidenza'], name='Incidenza su fatturato',
                             yaxis='y2', line=dict(color=BLU, width=3), mode='lines+markers'))
    fig.add_hline(y=0.02, yref='y2', line_dash='dash', line_color=ROSSO, annotation_text='Soglia 2%')
    fig.update_layout(height=440, title='Costo della non qualità mensile e incidenza',
                      yaxis=dict(title='€'), yaxis2=dict(title='% fatturato', overlaying='y', side='right',
                                                          tickformat='.1%'),
                      hovermode='x unified')
    st.plotly_chart(fig, width='stretch')

    per_cliente = reg.groupby('cliente', as_index=False)['costo'].sum().sort_values('costo')
    fig = px.bar(per_cliente, x='costo', y='cliente', orientation='h', title='Costo per cliente')
    fig.update_traces(marker_color=BLU)
    fig.update_layout(height=380)
    st.plotly_chart(fig, width='stretch')

# ---------------------------------------------------------------
# TAB 4 — Coerenza dei dati
# ---------------------------------------------------------------
with tabs[3]:
    st.subheader('Controlli di coerenza dei dati')
    st.caption('Prima che un numero entri in un report, deve passare i controlli. Qui: due fonti che dovrebbero '
               'dire la stessa cosa (quantità dichiarata dal reparto vs quantità a gestionale), confrontate riga per '
               'riga. Lo stesso principio vale per qualsiasi quadratura tra sistemi.')

    rng = np.random.default_rng(3)
    mesi_q = pd.date_range('2025-01-01', periods=12, freq='MS')
    fonte_a = pd.Series(3000 * rng.normal(1, 0.06, 12), index=mesi_q)
    fonte_b = fonte_a * rng.normal(1, 0.008, 12)
    fonte_b.iloc[4] *= 0.93     # scarto iniettato: -7%
    fonte_b.iloc[9] *= 1.05     # scarto iniettato: +5%

    soglia = st.slider('Soglia di tolleranza (%)', 0.5, 5.0, 2.0, step=0.5) / 100

    quad = pd.DataFrame({'mese': mesi_q, 'Reparto (fonte A)': fonte_a.values, 'Gestionale (fonte B)': fonte_b.values})
    quad['scarto'] = quad['Gestionale (fonte B)'] / quad['Reparto (fonte A)'] - 1
    quad['esito'] = np.where(quad['scarto'].abs() <= soglia, 'OK', 'DA VERIFICARE')

    n_ko = (quad['esito'] == 'DA VERIFICARE').sum()
    k1, k2, k3 = st.columns(3)
    k1.metric('Righe controllate', '12')
    k2.metric('Coerenti', str(12 - n_ko))
    k3.metric('Da verificare', str(n_ko))
    st.markdown(badge(f'{n_ko} scarti oltre la soglia del {pct(soglia)} — intercettati prima del report',
                      'bad' if n_ko else 'ok'), unsafe_allow_html=True)

    fig = go.Figure()
    colori = np.where(quad['esito'] == 'OK', VERDE, ROSSO)
    fig.add_trace(go.Bar(x=quad['mese'], y=quad['scarto'], marker_color=colori, name='Scarto A vs B'))
    fig.add_hline(y=soglia, line_dash='dash', line_color='#607080')
    fig.add_hline(y=-soglia, line_dash='dash', line_color='#607080', annotation_text='Tolleranza')
    fig.update_layout(height=400, title='Scarto tra le due fonti, mese per mese', yaxis_tickformat='.1%',
                      hovermode='x unified')
    st.plotly_chart(fig, width='stretch')

    mostra_q = quad.copy()
    mostra_q['mese'] = mostra_q['mese'].dt.strftime('%m/%Y')
    for c in ['Reparto (fonte A)', 'Gestionale (fonte B)']:
        mostra_q[c] = mostra_q[c].map(num)
    mostra_q['scarto'] = quad['scarto'].map(pct)
    st.dataframe(mostra_q, width='stretch', hide_index=True)
    st.markdown('<p class="small-note">Controlli come questo girano a ogni aggiornamento dei dati: nessun numero '
                'viene pubblicato se una quadratura non torna. Un report sbagliato è peggio di un report in ritardo.</p>',
                unsafe_allow_html=True)

# ---------------------------------------------------------------
# TAB 5 — Metodo
# ---------------------------------------------------------------
with tabs[4]:
    st.subheader('Il metodo dietro gli strumenti')
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('''
#### Come si gestisce una segnalazione

1. **Contenimento** — prima si ferma il danno: lotto messo da parte, cliente avvisato se serve
2. **Analisi della causa** — si cerca la causa reale, non il colpevole
3. **Azione correttiva** — con un responsabile e una scadenza; agisce sulla causa, non sul sintomo
4. **Verifica** — si chiude solo se il problema non si ripresenta
5. **Registro e Pareto** — ogni caso alimenta la statistica che decide le priorità

Il punto non è "zero errori" — è **zero errori ripetuti**.
''')
    with c2:
        st.markdown('''
#### Perché è lo stesso mestiere delle operations

Un processo amministrativo, di back-office o operativo condivide con la gestione qualità:

- **Poca tolleranza all'errore in uscita** — l'errore che arriva al cliente costa molto più di quello intercettato
- **Regole che cambiano** e vanno presidiate (normative, contratti, capitolati)
- **Verifiche esterne** — audit dei clienti, controlli periodici
- **Tracciabilità** — ogni decisione deve essere ricostruibile a posteriori
- **Quadrature** — due fonti che devono dire la stessa cosa, sempre

Cambia il contesto, non il metodo.
''')

st.divider()
st.markdown('**Demo con dati generati su azienda simulata** — struttura di strumenti reali. · '
            'Andrea Milaneschi · andreamilaneschi95@gmail.com · '
            '[GitHub](https://github.com/andrea-milaneschi)')
