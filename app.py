import json
from pathlib import Path

import streamlit as st


st.set_page_config(
    page_title="RailMind AI",
    page_icon="🚆",
    layout="wide",
    initial_sidebar_state="expanded",
)


from src.ui.dashboard import render_dashboard
from src.ui.assistant import render_assistant
from src.ui.monitoring import render_monitoring


def render_source_attribution():

    st.sidebar.divider()

    st.sidebar.caption(
        "**Fuentes de datos:** Renfe Operadora y Adif, "
        "a través de Renfe Data, RadarDeTrenes y Trenalia."
    )

    status_path = (
        Path(__file__).resolve().parent
        / "data"
        / "processed"
        / "network_status.json"
    )

    try:
        with status_path.open(encoding="utf-8") as file:
            network_status = json.load(file)

        attribution = network_status.get("attribution")

        if attribution:
            st.sidebar.caption(attribution)

    except (OSError, ValueError):
        pass


st.sidebar.title("RailMind AI")

st.sidebar.caption(
    "Centro inteligente de análisis ferroviario"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "Navegación",
    [
        "Estado de la red",
        "Asistente IA",
        "Monitorización",
    ],
)

st.sidebar.divider()

if page == "Estado de la red":
    render_dashboard()

elif page == "Asistente IA":
    render_assistant()

elif page == "Monitorización":
    render_monitoring()

render_source_attribution()

st.sidebar.caption(
    "Prototipo académico · UCJC · 2026"
)