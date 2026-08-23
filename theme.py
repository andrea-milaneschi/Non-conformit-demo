# -*- coding: utf-8 -*-
"""
Design system condiviso dalle demo di controllo di gestione.

Un solo posto per colori, tipografia, componenti e stile dei grafici: le tre app
importano questo modulo invece di ripetere il CSS. Cambiare una regola qui la
cambia ovunque.

Uso tipico, in cima all'app:

    import theme
    theme.setup(titolo='Dashboard Direzionale', icona='📊')

Poi al posto di st.metric:

    theme.kpi_row([
        theme.KPI('Fatturato mese', '€990.247', delta='+13,9%', nota='vs media 12 mesi'),
        theme.KPI('Saturazione', '90,1%', stato='ok'),
    ])
"""

from dataclasses import dataclass
from typing import Optional, Sequence

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
INK = '#0F2233'      # testo principale e titoli
NAVY = '#1B3A57'     # superfici scure (hero, riquadri di sintesi)
NAVY_DEEP = '#12293E'
EMBER = '#E2571F'    # accento: una sola tinta forte, usata con parsimonia
EMBER_SOFT = '#FBEDE7'
SLATE = '#5A6B7B'    # testo secondario
MIST = '#F4F7FA'     # neutro con dominante blu, non grigio puro
LINE = '#DDE4EC'     # bordi
WHITE = '#FFFFFF'

# Colori semantici: separati dall'accento, servono a dire uno stato
GOOD = '#1E7A4C'
GOOD_BG = '#E8F5EE'
WARN = '#B0740A'
WARN_BG = '#FDF4E3'
BAD = '#C0392B'
BAD_BG = '#FCEDEB'

# Sequenza per le serie nei grafici: parte dal navy, l'accento evidenzia
SERIE = [NAVY, EMBER, '#4E7FA8', '#E9A23B', '#7A5C9E', '#3F9C7C']

FONT_UI = "'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"
FONT_DISPLAY = "'Archivo', 'IBM Plex Sans', system-ui, sans-serif"

_STATI = {
    'ok': (GOOD, GOOD_BG),
    'warn': (WARN, WARN_BG),
    'bad': (BAD, BAD_BG),
    'info': (NAVY, '#E9F0F6'),
    'neutro': (SLATE, MIST),
}


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
def _css() -> str:
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@600;700;800&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stApp, [data-testid="stAppViewContainer"] {{
    font-family: {FONT_UI};
    color: {INK};
}}
.block-container {{padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1400px;}}

h1, h2, h3, h4 {{font-family: {FONT_DISPLAY}; color: {INK}; letter-spacing: -0.015em;}}
h1 {{font-weight: 800; font-size: 2.05rem; line-height: 1.15; text-wrap: balance;}}
h2 {{font-weight: 700; font-size: 1.35rem; margin-top: 0.4rem;}}
h3 {{font-weight: 700; font-size: 1.08rem;}}

/* --- riquadro di sintesi: la prima cosa che si legge --- */
.ds-summary {{
    background: linear-gradient(135deg, {NAVY} 0%, {NAVY_DEEP} 100%);
    color: {WHITE}; border-radius: 18px; padding: 20px 24px; margin: 6px 0 20px 0;
    box-shadow: 0 10px 26px rgba(15,34,51,0.16);
}}
.ds-summary .t {{
    font-family: {FONT_DISPLAY}; font-weight: 700; font-size: 1.16rem;
    margin-bottom: 5px; letter-spacing: -0.01em;
}}
.ds-summary .b {{font-size: 1.0rem; line-height: 1.55; color: #D6E1EB;}}
.ds-summary b {{color: {WHITE};}}

/* --- KPI: il pezzo che sostituisce st.metric --- */
.ds-kpi {{
    background: {WHITE}; border: 1px solid {LINE}; border-radius: 13px;
    padding: 13px 15px 12px; height: 100%;
    box-shadow: 0 1px 3px rgba(15,34,51,0.04);
    border-left: 3px solid {LINE};
    display: flex; flex-direction: column; gap: 3px;
}}
.ds-kpi.s-ok {{border-left-color: {GOOD};}}
.ds-kpi.s-warn {{border-left-color: {WARN};}}
.ds-kpi.s-bad {{border-left-color: {BAD};}}
.ds-kpi.s-info {{border-left-color: {EMBER};}}
.ds-kpi .l {{
    font-size: 0.74rem; font-weight: 600; color: {SLATE};
    text-transform: uppercase; letter-spacing: 0.055em; line-height: 1.3;
}}
/* Il valore non va mai a capo (spezzare "€990.247" a meta' cifra e' illeggibile):
   rimpicciolisce invece, con tre gradini scelti dalla lunghezza del numero. */
.ds-kpi .v {{
    font-family: {FONT_DISPLAY}; font-weight: 700; color: {INK};
    line-height: 1.14; letter-spacing: -0.02em; white-space: nowrap;
    font-variant-numeric: tabular-nums; font-feature-settings: 'tnum' 1;
}}
/* I minimi bassi servono solo alle finestre strette (sotto ~700px), dove le
   colonne Streamlit non si sono ancora impilate: meglio piccolo che tagliato. */
.ds-kpi .v.corto {{font-size: clamp(1.02rem, 1.35vw + 0.5rem, 1.72rem);}}
.ds-kpi .v.medio {{font-size: clamp(0.86rem, 1.05vw + 0.42rem, 1.42rem);}}
.ds-kpi .v.lungo {{font-size: clamp(0.72rem, 0.8vw + 0.36rem, 1.18rem);}}
.ds-kpi .d {{font-size: 0.78rem; font-weight: 600; line-height: 1.35; margin-top: auto; padding-top: 3px;}}
.ds-kpi .d .n {{font-weight: 500; color: {SLATE};}}

/* Una riga di KPI e' una griglia in un unico blocco, non colonne Streamlit:
   le celle si allungano da sole alla stessa altezza (niente bordo inferiore
   frastagliato) e sotto una certa larghezza si impilano invece di comprimersi. */
.ds-kpi-grid {{
    display: grid; gap: 12px; margin: 2px 0 6px 0;
    grid-template-columns: repeat(var(--n, 4), minmax(0, 1fr));
    grid-auto-rows: 1fr;   /* stessa altezza anche quando la griglia va a capo */
}}
@media (max-width: 1100px) {{
    .ds-kpi-grid {{grid-template-columns: repeat(min(var(--n, 4), 3), minmax(0, 1fr));}}
}}
@media (max-width: 820px) {{
    .ds-kpi-grid {{grid-template-columns: repeat(2, minmax(0, 1fr));}}
}}
@media (max-width: 520px) {{
    .ds-kpi-grid {{grid-template-columns: 1fr;}}
}}

/* --- st.metric ridisegnato come le card KPI ---
   Le app hanno molte chiamate st.metric gia' scritte: invece di riscriverle
   tutte, ereditano da qui l'aspetto delle card. Il valore non viene mai
   troncato con i puntini come fa lo stile di serie. */
[data-testid="stMetric"] {{
    background: {WHITE}; border: 1px solid {LINE}; border-left: 3px solid {LINE};
    border-radius: 13px; padding: 13px 15px 12px;
    box-shadow: 0 1px 3px rgba(15,34,51,0.04);
}}
[data-testid="stMetricLabel"] {{
    font-size: 0.74rem !important; font-weight: 600; color: {SLATE};
    text-transform: uppercase; letter-spacing: 0.055em;
}}
[data-testid="stMetricLabel"] p {{
    font-size: 0.74rem !important; font-weight: 600 !important; color: {SLATE} !important;
    text-transform: uppercase; letter-spacing: 0.055em;
}}
[data-testid="stMetricValue"] {{
    font-family: {FONT_DISPLAY}; font-weight: 700; color: {INK};
    font-size: clamp(0.95rem, 1.05vw + 0.4rem, 1.42rem) !important;
    line-height: 1.15; letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums; font-feature-settings: 'tnum' 1;
    overflow: visible !important; text-overflow: clip !important;
}}
[data-testid="stMetricValue"] > div {{
    overflow: visible !important; text-overflow: clip !important; white-space: nowrap;
}}
[data-testid="stMetricDelta"] {{
    font-size: 0.78rem !important; font-weight: 600;
    overflow: visible !important; white-space: normal !important;
}}
[data-testid="stMetricDelta"] div {{overflow: visible !important; white-space: normal !important;}}

/* --- pillole di stato --- */
.ds-pill {{
    display: inline-block; padding: 3px 9px; border-radius: 999px;
    font-size: 0.7rem; font-weight: 700; letter-spacing: 0.045em;
    text-transform: uppercase; white-space: nowrap;
}}

/* --- intestazione di sezione --- */
.ds-sec {{margin: 26px 0 12px 0;}}
.ds-sec .t {{
    font-family: {FONT_DISPLAY}; font-weight: 700; font-size: 1.24rem;
    color: {INK}; letter-spacing: -0.015em;
}}
.ds-sec .t::after {{
    content: ''; display: block; width: 42px; height: 3px;
    background: {EMBER}; border-radius: 2px; margin-top: 7px;
}}
.ds-sec .s {{color: {SLATE}; font-size: 0.92rem; margin-top: 9px; line-height: 1.5; max-width: 78ch;}}

.ds-note {{color: {SLATE}; font-size: 0.88rem; line-height: 1.55; max-width: 82ch;}}

/* --- grafici e tabelle: incorniciati, non appoggiati sul bianco --- */
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{
    border: 1px solid {LINE}; border-radius: 13px; padding: 6px;
    background: {WHITE}; box-shadow: 0 1px 3px rgba(15,34,51,0.04);
}}
[data-testid="stPlotlyChart"] > div {{border-radius: 9px; overflow: hidden;}}

/* --- tab con peso visivo --- */
.stTabs [data-baseweb="tab-list"] {{gap: 3px; border-bottom: 1px solid {LINE};}}
.stTabs [data-baseweb="tab"] {{
    font-weight: 600; font-size: 0.93rem; color: {SLATE};
    padding: 9px 15px; border-radius: 9px 9px 0 0;
}}
.stTabs [aria-selected="true"] {{color: {INK}; background: {MIST};}}
.stTabs [data-baseweb="tab-highlight"] {{background: {EMBER}; height: 3px;}}

/* --- sidebar con identità --- */
[data-testid="stSidebar"] {{background: {MIST}; border-right: 1px solid {LINE};}}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2 {{font-size: 1.05rem;}}
[data-testid="stSidebar"] label {{font-weight: 600; color: {INK}; font-size: 0.86rem;}}

/* --- focus visibile per chi naviga da tastiera --- */
a:focus-visible, button:focus-visible, [role="tab"]:focus-visible {{
    outline: 3px solid {EMBER}; outline-offset: 2px; border-radius: 4px;
}}

@media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{animation-duration: 0.01ms !important; transition-duration: 0.01ms !important;}}
}}
</style>
"""


# ---------------------------------------------------------------------------
# Template Plotly
# ---------------------------------------------------------------------------
def _registra_template() -> None:
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family="IBM Plex Sans, system-ui, sans-serif", size=13, color=INK),
        title=dict(font=dict(family="Archivo, IBM Plex Sans, sans-serif", size=15.5, color=INK),
                   x=0, xanchor='left', pad=dict(l=6, t=6)),
        colorway=SERIE,
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        margin=dict(l=8, r=12, t=48, b=8),
        hoverlabel=dict(bgcolor=INK, font=dict(color=WHITE, family="IBM Plex Sans, sans-serif", size=12),
                        bordercolor=INK),
        xaxis=dict(showgrid=False, zeroline=False, linecolor=LINE, ticks='outside',
                   tickcolor=LINE, ticklen=4, tickfont=dict(size=11.5, color=SLATE),
                   title=dict(font=dict(size=12, color=SLATE))),
        yaxis=dict(showgrid=True, gridcolor='#EDF1F6', gridwidth=1, zeroline=False,
                   linecolor='rgba(0,0,0,0)', tickfont=dict(size=11.5, color=SLATE),
                   title=dict(font=dict(size=12, color=SLATE))),
        legend=dict(orientation='h', yanchor='bottom', y=1.0, xanchor='right', x=1,
                    font=dict(size=11.5, color=SLATE), bgcolor='rgba(0,0,0,0)'),
        separators=',.',   # formato italiano: virgola decimale, punto migliaia
    )
    pio.templates['controllo'] = t
    pio.templates.default = 'controllo'


# ---------------------------------------------------------------------------
# API pubblica
# ---------------------------------------------------------------------------
def setup(titolo: str, icona: str = '📊', layout: str = 'wide') -> None:
    """Configura pagina, inietta il CSS e attiva il template dei grafici."""
    st.set_page_config(page_title=titolo, page_icon=icona, layout=layout)
    _registra_template()
    st.markdown(_css(), unsafe_allow_html=True)


@dataclass
class KPI:
    label: str
    valore: str
    delta: Optional[str] = None       # es. '+13,9%'
    nota: Optional[str] = None        # es. 'vs media 12 mesi'
    stato: Optional[str] = None       # 'ok' | 'warn' | 'bad' | 'info'
    verso: Optional[str] = None       # 'su' | 'giu' — colora il delta


def _misura(valore: str) -> str:
    """Gradino di dimensione in base a quanto e' lungo il valore da mostrare."""
    n = len(valore)
    if n <= 7:
        return 'corto'
    if n <= 10:
        return 'medio'
    return 'lungo'


def _kpi_html(k: KPI) -> str:
    classe = f' s-{k.stato}' if k.stato in _STATI else ''
    riga = ''
    if k.delta or k.nota:
        colore = SLATE
        freccia = ''
        if k.verso == 'su':
            colore, freccia = GOOD, '↑ '
        elif k.verso == 'giu':
            colore, freccia = BAD, '↓ '
        pezzi = []
        if k.delta:
            pezzi.append(f'<span style="color:{colore};">{freccia}{k.delta}</span>')
        if k.nota:
            pezzi.append(f'<span class="n">{k.nota}</span>')
        riga = '<div class="d">' + ' '.join(pezzi) + '</div>'
    return (f'<div class="ds-kpi{classe}"><div class="l">{k.label}</div>'
            f'<div class="v {_misura(k.valore)}">{k.valore}</div>{riga}</div>')


def kpi_row(kpis: Sequence[KPI]) -> None:
    """Riga di KPI in card. Sostituisce st.metric: i valori lunghi rimpiccioliscono
    invece di essere troncati, e le card restano tutte della stessa altezza."""
    if not kpis:
        return
    celle = ''.join(_kpi_html(k) for k in kpis)
    st.markdown(f'<div class="ds-kpi-grid" style="--n:{len(kpis)};">{celle}</div>',
                unsafe_allow_html=True)


def summary(titolo: str, testo: str) -> None:
    """Riquadro navy in cima: traduce i numeri in una frase."""
    st.markdown(f'<div class="ds-summary"><div class="t">{titolo}</div>'
                f'<div class="b">{testo}</div></div>', unsafe_allow_html=True)


def section(titolo: str, sottotitolo: str = '') -> None:
    """Intestazione di sezione con filetto arancione."""
    sub = f'<div class="s">{sottotitolo}</div>' if sottotitolo else ''
    st.markdown(f'<div class="ds-sec"><div class="t">{titolo}</div>{sub}</div>',
                unsafe_allow_html=True)


def note(testo: str) -> None:
    """Nota di lettura sotto un grafico."""
    st.markdown(f'<p class="ds-note">{testo}</p>', unsafe_allow_html=True)


def pill(testo: str, stato: str = 'neutro') -> str:
    """Pillola di stato. Restituisce HTML da comporre in un markdown."""
    fg, bg = _STATI.get(stato, _STATI['neutro'])
    return f'<span class="ds-pill" style="background:{bg};color:{fg};">{testo}</span>'


def fig(figura: go.Figure, altezza: int = 380, **kwargs) -> None:
    """Mostra un grafico con altezza e margini coerenti."""
    figura.update_layout(height=altezza, **kwargs)
    st.plotly_chart(figura, width='stretch')
