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

import db
import theme

theme.setup('Gestione Qualità & Dati — Demo', icona='🔍')

st.markdown(f'''
<style>
.small-note {{color: {theme.SLATE}; font-size: 0.88rem; line-height: 1.55; max-width: 82ch;}}
</style>
''', unsafe_allow_html=True)

BLU = theme.NAVY
ARANCIO = theme.EMBER
ROSSO = theme.BAD
VERDE = theme.GOOD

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
# ---------------------------------------------------------------
# Dati dal database (schema.sql, db.py): lookup e registro
# ---------------------------------------------------------------
DIFETTI = db.tipi_difetto()
CLIENTI = db.clienti()
FASI = db.stati()



# ---------------------------------------------------------------
# Header
# ---------------------------------------------------------------
st.title('Gestione Non Conformità & Qualità dei Dati — Demo')
st.caption('Demo (dati generati su azienda simulata) di due strumenti: il registro delle non conformità con '
           'Pareto delle cause e costo della non qualità, e i controlli di coerenza dei dati.')

sint = db.sintesi()
aperte = sint['aperte']
tempo_medio = sint['giorni_medi']
costo_12m = sint['costo_12m']
fatt_12m = sint['fatturato_12m']
incidenza = sint['incidenza_12m']

st.markdown(
    f'<div class="ds-summary"><div class="t">Stato del sistema qualità</div>'
    f'<div class="b">{aperte} segnalazioni aperte · tempo medio di chiusura {tempo_medio:.0f} giorni · '
    f'costo della non qualità negli ultimi 12 mesi {eur(costo_12m)} ({pct(incidenza)} del fatturato). '
    f'Poche cause spiegano la maggior parte del costo: è lì che conviene intervenire.</div></div>',
    unsafe_allow_html=True)

tabs = st.tabs(['Registro segnalazioni', 'Pareto & Trend', 'Costo della non qualità', 'Coerenza dei dati', 'Metodo'])

# ---------------------------------------------------------------
# TAB 1 — Registro
# ---------------------------------------------------------------
with tabs[0]:
    theme.section('Registro delle segnalazioni')
    st.caption('Ogni reclamo, difetto o reso diventa una riga tracciata: chi, cosa, quanto è costato, a che punto è.')
    f1, f2, f3 = st.columns(3)
    with f1:
        stato_f = st.multiselect('Stato', FASI, default=FASI)
    with f2:
        cliente_f = st.multiselect('Cliente', CLIENTI, default=CLIENTI)
    with f3:
        difetto_f = st.multiselect('Tipo di problema', DIFETTI, default=DIFETTI)

    r = db.registro(stato_f, cliente_f, difetto_f)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric('Segnalazioni nel filtro', num(len(r)))
    k2.metric('Aperte', num(len(r[r['stato'] != 'Chiusa'])))
    k3.metric('Pezzi coinvolti', num(r['pezzi'].sum()))
    k4.metric('Costo totale', eur(r['costo'].sum()))

    mostra = r[['ID', 'data', 'cliente', 'difetto', 'origine', 'pezzi', 'costo', 'stato']].copy()
    mostra['data'] = pd.to_datetime(mostra['data']).dt.strftime('%d/%m/%Y')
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
    theme.section('Pareto delle cause')
    st.caption('La regola 80/20 applicata ai problemi: poche cause generano la maggior parte del costo. '
               'Il Pareto decide dove concentrare le azioni correttive.')

    # La percentuale cumulata la calcola la vista v_pareto_difetti con una
    # window function: la regola 80/20 esce dalla query, non da pandas.
    par = db.pareto().rename(columns={'pct_cumulata': 'cum_pct'})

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
        trend = db.trend_mensile().rename(columns={'casi': 'n'})
        trend['mese'] = pd.to_datetime(trend['periodo'])
        fig = px.line(trend, x='mese', y='n', markers=True, title='Segnalazioni aperte per mese')
        fig.update_traces(line_color=BLU, line_width=3)
        fig.update_layout(height=380, hovermode='x unified')
        st.plotly_chart(fig, width='stretch')
    with g2:
        orig = db.per_origine()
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
    theme.section('Costo della non qualità')
    st.caption('È un costo doppio: il costo vivo della rilavorazione o del reso, più la capacità produttiva usata '
               'per rifare il lavoro invece di produrne di nuovo.')

    # v_costo_mensile unisce costo e fatturato con LEFT JOIN dal fatturato:
    # un mese senza non conformita' resta a zero invece di sparire dalla serie.
    mensile = db.costo_mensile()
    mensile['mese'] = pd.to_datetime(mensile['periodo'])

    k1, k2, k3 = st.columns(3)
    k1.metric('Costo ultimi 12 mesi', eur(costo_12m))
    k2.metric('Incidenza su fatturato', pct(incidenza))
    k3.metric('Costo medio per segnalazione', eur(sint['costo_totale'] / sint['totali']))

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

    per_cliente = db.costo_per_cliente()
    fig = px.bar(per_cliente, x='costo', y='cliente', orientation='h', title='Costo per cliente')
    fig.update_traces(marker_color=BLU)
    fig.update_layout(height=380)
    st.plotly_chart(fig, width='stretch')

# ---------------------------------------------------------------
# TAB 4 — Coerenza dei dati
# ---------------------------------------------------------------
with tabs[3]:
    theme.section('Controlli di coerenza dei dati')
    st.caption('Prima che un numero entri in un report, deve passare i controlli. Qui: due fonti che dovrebbero '
               'dire la stessa cosa (quantità dichiarata dal reparto vs quantità a gestionale), confrontate riga per '
               'riga. Lo stesso principio vale per qualsiasi quadratura tra sistemi.')

    soglia = st.slider('Soglia di tolleranza (%)', 0.5, 5.0, 2.0, step=0.5) / 100

    # Le due sorgenti sono due tabelle distinte (produzione_reparto e
    # produzione_gestionale): il confronto e' un JOIN nella vista v_quadratura.
    quad = db.quadratura().drop(columns=['scarto']).rename(columns={
        'pezzi_reparto': 'Reparto (fonte A)',
        'pezzi_gestionale': 'Gestionale (fonte B)',
        'scarto_pct': 'scarto'})
    quad['mese'] = pd.to_datetime(quad['periodo'])
    quad['ko'] = quad['scarto'].abs() > soglia
    quad['esito'] = np.where(quad['ko'], '⚠ Verifica', '✓ OK')

    n_ko = int(quad['ko'].sum())
    k1, k2, k3 = st.columns(3)
    k1.metric('Righe controllate', '12')
    k2.metric('Coerenti', str(12 - n_ko))
    k3.metric('Da verificare', str(n_ko))
    st.markdown(badge(f'{n_ko} scarti oltre la soglia del {pct(soglia)} — intercettati prima del report',
                      'bad' if n_ko else 'ok'), unsafe_allow_html=True)

    # Grafico di controllo: banda di tolleranza ombreggiata + lollipop degli scarti
    y_max = max(0.08, quad['scarto'].abs().max() * 1.25)
    fig = go.Figure()
    fig.add_hrect(y0=-soglia, y1=soglia, fillcolor='rgba(46,125,50,0.10)', line_width=0, layer='below',
                  annotation_text='Zona di tolleranza', annotation_position='top left',
                  annotation_font_size=11, annotation_font_color='#2E7D32')
    fig.add_hline(y=0, line_color='#90A4AE', line_width=1)
    # stelo lollipop
    for _, rr in quad.iterrows():
        fig.add_shape(type='line', x0=rr['mese'], x1=rr['mese'], y0=0, y1=rr['scarto'],
                      line=dict(color=ROSSO if rr['ko'] else VERDE, width=2), layer='below')
    fig.add_trace(go.Scatter(
        x=quad['mese'], y=quad['scarto'], mode='markers',
        marker=dict(size=np.where(quad['ko'], 18, 11),
                    color=np.where(quad['ko'], ROSSO, VERDE),
                    line=dict(color='white', width=1.5)),
        text=[pct(s) for s in quad['scarto']],
        hovertemplate='%{x|%m/%Y}<br>scarto %{text}<extra></extra>', name='Scarto A vs B'))
    for _, rr in quad[quad['ko']].iterrows():
        fig.add_annotation(x=rr['mese'], y=rr['scarto'], text=f'<b>{pct(rr["scarto"])}</b>',
                           yshift=22 if rr['scarto'] > 0 else -22, showarrow=False,
                           font=dict(color=ROSSO, size=12))
    fig.update_layout(height=420, title='Scarto tra le due fonti, mese per mese',
                      yaxis=dict(title='Scarto %', tickformat='.0%', range=[-y_max, y_max], zeroline=False),
                      xaxis=dict(title=None), showlegend=False, plot_bgcolor='white')
    st.plotly_chart(fig, width='stretch')

    mostra_q = quad[['mese', 'Reparto (fonte A)', 'Gestionale (fonte B)', 'scarto', 'esito']].copy()
    mostra_q['mese'] = mostra_q['mese'].dt.strftime('%m/%Y')
    for c in ['Reparto (fonte A)', 'Gestionale (fonte B)']:
        mostra_q[c] = mostra_q[c].map(num)
    mostra_q['scarto'] = quad['scarto'].map(pct)

    def colora_esito(v):
        if 'Verifica' in str(v):
            return 'background-color: #FFEBEE; color: #B71C1C; font-weight: 700;'
        return 'background-color: #E8F5E9; color: #1B5E20; font-weight: 700;'

    styler = (mostra_q.style
              .map(colora_esito, subset=['esito'])
              .set_properties(subset=['scarto', 'esito'], **{'text-align': 'center'}))
    st.dataframe(styler, width='stretch', hide_index=True, height=460,
                 column_config={
                     'mese': st.column_config.TextColumn('Mese', width='small'),
                     'esito': st.column_config.TextColumn('Esito', width='small'),
                     'scarto': st.column_config.TextColumn('Scarto', width='small'),
                 })
    st.markdown('<p class="small-note">Controlli come questo girano a ogni aggiornamento dei dati: nessun numero '
                'viene pubblicato se una quadratura non torna. Un report sbagliato è peggio di un report in ritardo.</p>',
                unsafe_allow_html=True)

# ---------------------------------------------------------------
# TAB 5 — Metodo
# ---------------------------------------------------------------
with tabs[4]:
    theme.section('Il metodo dietro gli strumenti')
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
