import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "processed"


DELAY_COLORS = {
    "Sin retraso": "#168A74",
    "Retraso leve": "#EAB308",
    "Retraso moderado": "#F97316",
    "Retraso elevado": "#DC2626",
    "Sin dato": "#94A3B8"
}


SERVICE_LABELS = {
    "commuter": "Cercanías",
    "long_distance": "Larga distancia"
}


@st.cache_data(ttl=60)
def load_dashboard_data():
    """Carga los datos ferroviarios procesados."""

    trains = pd.read_parquet(
        DATA_DIR / "anomalies.parquet"
    )

    incidents = pd.read_parquet(
        DATA_DIR / "incidents.parquet"
    )

    with open(
        DATA_DIR / "network_status.json",
        encoding="utf-8"
    ) as file:

        network_status = json.load(file)

    return trains, incidents, network_status


def classify_delays(trains):
    """Clasifica los retrasos para su representación visual."""

    trains = trains.copy()

    delay = pd.to_numeric(
        trains["delay_minutes"],
        errors="coerce"
    )

    trains["delay_level"] = "Sin dato"

    trains.loc[
        delay.le(0).fillna(False),
        "delay_level"
    ] = "Sin retraso"

    trains.loc[
        delay.gt(0).fillna(False)
        & delay.le(15).fillna(False),
        "delay_level"
    ] = "Retraso leve"

    trains.loc[
        delay.gt(15).fillna(False)
        & delay.le(30).fillna(False),
        "delay_level"
    ] = "Retraso moderado"

    trains.loc[
        delay.gt(30).fillna(False),
        "delay_level"
    ] = "Retraso elevado"

    trains["service_label"] = (
        trains["service_type"]
        .map(SERVICE_LABELS)
        .fillna(trains["service_type"])
        .fillna("Desconocido")
    )

    return trains


def format_timestamp(value):
    """Presenta una fecha en horario peninsular español."""

    timestamp = pd.to_datetime(
        value,
        utc=True,
        errors="coerce"
    )

    if pd.isna(timestamp):
        return "Fecha no disponible"

    return timestamp.tz_convert(
        "Europe/Madrid"
    ).strftime("%d/%m/%Y · %H:%M:%S")


def render_metrics(trains, incidents):
    """Muestra indicadores principales de la red."""

    delays = trains["delay_minutes"].dropna()

    delayed = int((delays > 0).sum())

    anomalies = int(
        trains["is_anomaly"].fillna(False).sum()
    )

    mean_delay = (
        f"{delays.mean():.1f} min"
        if not delays.empty
        else "N/D"
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Registros de trenes", len(trains))

    col2.metric("Trenes con retraso", delayed)

    col3.metric("Desfase medio", mean_delay)

    col4.metric("Anomalías IQR", anomalies)

    col5.metric(
        "Avisos únicos Renfe",
        incidents["incident_id"].nunique()
    )


def render_map(trains):
    """Representa posiciones y retrasos ferroviarios."""

    st.subheader("Mapa de la red ferroviaria")

    mapped = trains[
        trains["valid_coordinates"].fillna(False)
    ].copy()

    if mapped.empty:

        st.info(
            "No hay posiciones para los filtros seleccionados."
        )

        return

    for column in [
        "train_id",
        "origin",
        "destination",
        "product",
        "position_source",
        "anomaly_status"
    ]:

        mapped[column] = (
            mapped[column]
            .astype("string")
            .fillna("No disponible")
        )

    figure = px.scatter_map(
        mapped,
        lat="latitude",
        lon="longitude",
        color="delay_level",
        color_discrete_map=DELAY_COLORS,
        hover_name="train_id",
        hover_data={
            "origin": True,
            "destination": True,
            "product": True,
            "delay_minutes": True,
            "position_source": True,
            "anomaly_status": True,
            "latitude": False,
            "longitude": False,
            "delay_level": False
        },
        labels={
            "delay_level": "Estado",
            "origin": "Origen",
            "destination": "Destino",
            "product": "Servicio",
            "delay_minutes": "Retraso (min)",
            "position_source": "Fuente de posición",
            "anomaly_status": "Evaluación IQR"
        },
        center={"lat": 40.2, "lon": -3.7},
        zoom=5,
        map_style="carto-positron",
        height=550,
        opacity=0.85
    )

    figure.update_traces(
        marker={"size": 10}
    )

    figure.update_layout(
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        legend_title_text="Estado ferroviario"
    )

    st.plotly_chart(
        figure,
        width="stretch"
    )

    st.caption(
        "Fuente: RadarDeTrenes, Renfe y Adif. "
        "Posiciones almacenadas, que pueden ser aproximadas."
    )


def render_delay_charts(trains):
    """Genera visualizaciones del retraso ferroviario."""

    st.subheader("Análisis de puntualidad")

    valid = trains.dropna(
        subset=["delay_minutes"]
    )

    if valid.empty:

        st.info(
            "No hay datos de retraso para los filtros seleccionados."
        )

        return

    col1, col2 = st.columns(2)

    with col1:

        figure = px.histogram(
            valid,
            x="delay_minutes",
            nbins=25,
            color_discrete_sequence=["#168A74"],
            labels={
                "delay_minutes": "Retraso (min)"
            },
            title="Distribución de retrasos"
        )

        figure.update_yaxes(
            title="Número de registros"
        )

        st.plotly_chart(
            figure,
            width="stretch"
        )

    with col2:

        delay_summary = (
            valid.groupby("service_label")["delay_minutes"]
            .median()
            .reset_index()
        )

        figure = px.bar(
            delay_summary,
            x="service_label",
            y="delay_minutes",
            color_discrete_sequence=["#315B83"],
            labels={
                "service_label": "Tipo de servicio",
                "delay_minutes": "Mediana (min)"
            },
            title="Retraso mediano por servicio"
        )

        st.plotly_chart(
            figure,
            width="stretch"
        )


def render_anomalies(trains):
    """Presenta los retrasos estadísticamente anómalos."""

    anomalies = trains[
        trains["is_anomaly"].fillna(False)
    ].sort_values(
        "excess_delay",
        ascending=False
    )

    st.subheader("Alertas por retrasos anómalos")

    if anomalies.empty:

        st.info(
            "No se han detectado anomalías en la selección."
        )

        return

    st.warning(
        f"Se han identificado {len(anomalies)} retrasos "
        "estadísticamente anómalos mediante IQR."
    )

    st.dataframe(
        anomalies[
            [
                "train_id",
                "product",
                "origin",
                "destination",
                "delay_minutes",
                "iqr_threshold",
                "excess_delay"
            ]
        ].rename(
            columns={
                "train_id": "Tren",
                "product": "Servicio",
                "origin": "Origen",
                "destination": "Destino",
                "delay_minutes": "Retraso (min)",
                "iqr_threshold": "Umbral IQR",
                "excess_delay": "Exceso (min)"
            }
        ),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Una anomalía estadística no implica necesariamente "
        "un incidente de seguridad ferroviaria."
    )


def render_incidents(incidents):
    """Presenta las incidencias priorizadas por alcance."""

    st.subheader("Avisos e incidencias registrados")

    prioritized = incidents.sort_values(
        ["route_count", "station_count"],
        ascending=False
    )

    st.metric(
        "Registros que afectan a varias rutas",
        int((prioritized["route_count"] > 1).sum())
    )

    st.dataframe(
        prioritized[
            [
                "incident_id",
                "description",
                "route_count",
                "station_count",
                "source"
            ]
        ].rename(
            columns={
                "incident_id": "Identificador",
                "description": "Descripción",
                "route_count": "Rutas afectadas",
                "station_count": "Estaciones afectadas",
                "source": "Fuente"
            }
        ),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Fuente: Renfe Data. La vigencia actual debe verificarse. "
        "Las rutas afectadas no equivalen al número de "
        "trenes afectados."
    )


def render_dashboard():
    """Construye el panel principal de RailMind AI."""

    st.title("Estado de la red ferroviaria")

    st.info(
        "Modo histórico: visualización de la última "
        "captura almacenada. No corresponde a información "
        "operativa en tiempo real."
    )

    try:

        trains, incidents, network_status = (
            load_dashboard_data()
        )

    except Exception as error:

        st.error(
            f"No se han podido cargar los datos: {error}"
        )

        return

    trains = classify_delays(trains)

    st.caption(
        "Última observación de RadarDeTrenes: "
        + format_timestamp(trains["timestamp"].max())
    )

    st.sidebar.subheader("Filtros de la flota")

    selected_services = st.sidebar.multiselect(
        "Tipo de servicio",
        options=sorted(
            trains["service_label"].unique()
        ),
        default=sorted(
            trains["service_label"].unique()
        )
    )

    selected_levels = st.sidebar.multiselect(
        "Nivel de retraso",
        options=list(DELAY_COLORS.keys()),
        default=list(DELAY_COLORS.keys())
    )

    filtered = trains[
        trains["service_label"].isin(selected_services)
        & trains["delay_level"].isin(selected_levels)
    ]

    st.caption(
        "Los indicadores de trenes responden a los filtros. "
        "Los avisos de Renfe se muestran para toda la captura."
    )

    render_metrics(filtered, incidents)

    st.divider()

    render_map(filtered)

    render_delay_charts(filtered)

    tab1, tab2, tab3 = st.tabs(
        [
            "Anomalías",
            "Incidencias",
            "Datos de flota"
        ]
    )

    with tab1:

        render_anomalies(filtered)

    with tab2:

        render_incidents(incidents)

    with tab3:

        st.dataframe(
            filtered[
                [
                    "train_id",
                    "product",
                    "origin",
                    "destination",
                    "delay_minutes",
                    "position_source",
                    "anomaly_status"
                ]
            ],
            hide_index=True,
            width="stretch"
        )

    with st.expander("Resumen complementario de Trenalia"):

        status = network_status.get("trains", {})

        st.caption(
            "Captura: "
            + format_timestamp(
                network_status.get("generatedAt")
            )
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Trenes en el mapa",
            status.get("onMap", "N/D")
        )

        col2.metric(
            "Trenes con retraso",
            status.get("delayed", "N/D")
        )

        col3.metric(
            "Incidencias",
            network_status.get("incidents", "N/D")
        )

        st.caption(
            "Fuente: Trenalia. Estos indicadores tienen "
            "su propia cobertura y no se suman a los "
            "registros de RadarDeTrenes."
        )