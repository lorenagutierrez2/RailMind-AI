import pandas as pd
import plotly.express as px
import streamlit as st

from src.monitoring.metrics import read_requests
from src.monitoring.data_monitor import get_data_quality_metrics


STATUS_COLORS = {
    "success": "#168A74",
    "error": "#D64545",
    "rejected": "#E9A23B",
}

STATUS_LABELS = {
    "success": "Exitosa",
    "error": "Error",
    "rejected": "Rechazada",
}


def format_number(value, decimals=2, suffix=""):
    if pd.isna(value):
        return "N/D"

    return f"{value:,.{decimals}f}{suffix}"


def render_system_monitoring():

    st.subheader("Rendimiento del sistema")

    records = read_requests()

    if not records:
        st.info("Todavía no existen peticiones registradas.")
        return

    df = pd.DataFrame(records)

    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"],
        utc=True,
        errors="coerce",
    )

    df["timestamp_local"] = (
        df["timestamp_utc"].dt.tz_convert("Europe/Madrid")
    )

    numeric_columns = [
        "latency_ms",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "successful_llm_requests",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df["latency_s"] = df["latency_ms"] / 1000

    df["status_label"] = df["status"].map(
        STATUS_LABELS
    ).fillna(df["status"])

    total_requests = len(df)
    successful_requests = (df["status"] == "success").sum()
    failed_requests = (df["status"] == "error").sum()
    rejected_requests = (df["status"] == "rejected").sum()

    success_rate = (
        successful_requests / total_requests * 100
    )

    processed = df[df["status"] != "rejected"]

    mean_latency = processed["latency_s"].mean()
    p95_latency = processed["latency_s"].quantile(0.95)

    total_tokens = df["total_tokens"].sum(min_count=1)

    llm_requests = df["successful_llm_requests"].sum(
        min_count=1
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Peticiones totales", total_requests)
    col2.metric("Peticiones exitosas", successful_requests)
    col3.metric("Errores", failed_requests)
    col4.metric("Rechazadas", rejected_requests)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Tasa de éxito",
        format_number(success_rate, 1, "%"),
    )

    col2.metric(
        "Latencia media",
        format_number(mean_latency, 2, " s"),
    )

    col3.metric(
        "Latencia P95",
        format_number(p95_latency, 2, " s"),
    )

    col4.metric(
        "Tokens registrados",
        format_number(total_tokens, 0),
    )

    if total_requests < 20:
        st.info(
            "La muestra de peticiones todavía es reducida. "
            "Las métricas de rendimiento son preliminares."
        )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Evolución de la latencia")

        if not processed.empty:

            fig = px.scatter(
                processed.sort_values("timestamp_local"),
                x="timestamp_local",
                y="latency_s",
                color="status",
                color_discrete_map=STATUS_COLORS,
                labels={
                    "timestamp_local": "Fecha y hora",
                    "latency_s": "Latencia (segundos)",
                    "status": "Estado",
                },
            )

            st.plotly_chart(fig)

        else:
            st.info("No existen peticiones procesadas.")

    with col2:

        st.subheader("Estado de las peticiones")

        status_counts = (
            df["status"]
            .value_counts()
            .rename_axis("status")
            .reset_index(name="requests")
        )

        fig = px.pie(
            status_counts,
            names="status",
            values="requests",
            hole=0.55,
            color="status",
            color_discrete_map=STATUS_COLORS,
        )

        st.plotly_chart(fig)

    st.divider()

    st.subheader("Uso del modelo de lenguaje")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Tokens de entrada",
        format_number(
            df["prompt_tokens"].sum(min_count=1), 0
        ),
    )

    col2.metric(
        "Tokens de salida",
        format_number(
            df["completion_tokens"].sum(min_count=1), 0
        ),
    )

    col3.metric(
        "Llamadas exitosas al LLM",
        format_number(llm_requests, 0),
    )

    st.caption(
        "Los tokens corresponden al consumo registrado "
        "por CrewAI y pueden ser estimaciones. "
        "No incluyen necesariamente el consumo de embeddings."
    )

    token_data = df.dropna(
        subset=["prompt_tokens", "completion_tokens"],
        how="all",
    )

    if not token_data.empty:

        fig = px.bar(
            token_data,
            x="id",
            y=["prompt_tokens", "completion_tokens"],
            barmode="stack",
            labels={
                "id": "Identificador de petición",
                "value": "Tokens",
                "variable": "Tipo de token",
            },
            color_discrete_sequence=[
                "#168A74",
                "#2E5879",
            ],
        )

        st.plotly_chart(fig)

    st.subheader("Historial de peticiones")

    st.dataframe(
        df[
            [
                "id",
                "timestamp_local",
                "model",
                "status_label",
                "latency_s",
                "prompt_tokens",
                "completion_tokens",
                "total_tokens",
                "successful_llm_requests",
                "error_type",
            ]
        ].sort_values("id", ascending=False),
        hide_index=True,
    )


def render_data_monitoring():

    st.subheader("Calidad del dato ferroviario")

    metrics = get_data_quality_metrics()

    st.info(
        "Las métricas corresponden a las últimas "
        "capturas almacenadas localmente, no a una "
        "monitorización ferroviaria en tiempo real."
    )

    sources = pd.DataFrame(metrics["train_sources"])

    st.subheader("Calidad por fuente de datos")

    st.dataframe(
        sources[
            [
                "source",
                "total_records",
                "unique_train_ids",
                "repeated_train_ids",
                "missing_delay_records",
                "missing_delay_pct",
                "valid_coordinates_pct",
            ]
        ].rename(
            columns={
                "source": "Fuente",
                "total_records": "Registros",
                "unique_train_ids": "Trenes únicos",
                "repeated_train_ids": "IDs repetidos",
                "missing_delay_records": "Retrasos ausentes",
                "missing_delay_pct": "% retrasos ausentes",
                "valid_coordinates_pct": "% coordenadas válidas",
            }
        ),
        hide_index=True,
    )

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Retrasos sin información")

        fig = px.bar(
            sources,
            x="source",
            y="missing_delay_pct",
            labels={
                "source": "Fuente",
                "missing_delay_pct": "Datos ausentes (%)",
            },
            color_discrete_sequence=["#E9A23B"],
        )

        fig.update_yaxes(range=[0, 100])

        st.plotly_chart(fig)

    with col2:

        st.subheader("Validez de coordenadas")

        fig = px.bar(
            sources,
            x="source",
            y="valid_coordinates_pct",
            labels={
                "source": "Fuente",
                "valid_coordinates_pct": "Coordenadas válidas (%)",
            },
            color_discrete_sequence=["#168A74"],
        )

        fig.update_yaxes(range=[0, 100])

        st.plotly_chart(fig)

    st.divider()

    st.subheader("Actualización de las fuentes")

    freshness_records = []

    for source in metrics["train_sources"]:
        freshness_records.append(source)

    freshness_records.append(metrics["incidents"])
    freshness_records.append(
        {
            **metrics["network_status"],
            "source": "Trenalia - Estado de red",
        }
    )

    freshness = pd.DataFrame(freshness_records)

    st.dataframe(
        freshness[
            [
                "source",
                "latest_timestamp_utc",
                "age_hours",
                "timestamp_valid",
            ]
        ].rename(
            columns={
                "source": "Fuente",
                "latest_timestamp_utc": "Última captura (UTC)",
                "age_hours": "Antigüedad (horas)",
                "timestamp_valid": "Fecha válida",
            }
        ),
        hide_index=True,
    )

    st.caption(
        "La antigüedad de las capturas no implica "
        "que las APIs de origen estén inactivas."
    )

    st.divider()

    st.subheader("Monitorización de anomalías")

    anomalies = metrics["anomalies"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Registros evaluados",
        anomalies["evaluated_records"],
    )

    col2.metric(
        "Cobertura del análisis",
        format_number(anomalies["coverage_pct"], 1, "%"),
    )

    col3.metric(
        "Anomalías detectadas",
        anomalies["detected_anomalies"],
    )

    col4.metric(
        "Tasa de anomalías",
        format_number(
            anomalies["anomaly_rate_pct"], 2, "%"
        ),
    )

    st.caption(
        "Método de detección: rango intercuartílico (IQR). "
        "Una anomalía estadística no implica necesariamente "
        "una incidencia de seguridad."
    )

    st.divider()

    st.subheader("Calidad de las incidencias")

    incidents = metrics["incidents"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Incidencias únicas",
        incidents["unique_incidents"],
    )

    col2.metric(
        "IDs repetidos",
        incidents["repeated_incident_ids"],
    )

    col3.metric(
        "Registros sin descripción",
        incidents["missing_descriptions"],
    )

    col4.metric(
        "Registros con varias rutas",
        incidents["multiple_route_records"],
    )


def render_monitoring():

    st.title("Monitorización de RailMind AI")

    st.caption(
        "Observabilidad del sistema, consumo del modelo "
        "y calidad de los datos ferroviarios."
    )

    st.sidebar.button("Actualizar métricas")

    tab1, tab2 = st.tabs(
        [
            "Rendimiento del sistema",
            "Calidad del dato",
        ]
    )

    with tab1:
        render_system_monitoring()

    with tab2:
        render_data_monitoring()