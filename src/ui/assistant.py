import streamlit as st


def render_assistant():
    """Interfaz conversacional del agente ferroviario."""

    st.title("Asistente ferroviario inteligente")

    st.caption(
        "CrewAI · Ollama · Llama 3.1 · MCP · RAG"
    )

    st.info(
        "El asistente analiza datos almacenados y documentación "
        "ferroviaria. No emite órdenes de circulación ni "
        "sustituye a los operadores autorizados."
    )

    if "railway_messages" not in st.session_state:

        st.session_state.railway_messages = []

    if st.sidebar.button("Limpiar conversación"):

        st.session_state.railway_messages = []
        st.rerun()

    if not st.session_state.railway_messages:

        st.subheader("¿Qué deseas consultar?")

        st.markdown(
            """
            - ¿Qué trenes presentan retrasos anómalos?
            - ¿Qué incidencias afectan a varias rutas?
            - ¿Cuál es el retraso medio por tipo de servicio?
            - ¿Qué responsabilidades existen ante una perturbación?
            """
        )

    for message in st.session_state.railway_messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    question = st.chat_input(
        "Introduce una consulta sobre la red ferroviaria..."
    )

    if question:

        st.session_state.railway_messages.append(
            {
                "role": "user",
                "content": question
            }
        )

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Analizando la consulta y recuperando información..."
            ):

                try:

                    from src.agents.railway_agent import run_analyst

                    answer = run_analyst(question)

                except ValueError as error:

                    answer = str(error)

                except Exception:

                    answer = (
                        "No se ha podido completar la consulta. "
                        "Comprueba que Ollama está ejecutándose "
                        "y que los modelos están disponibles."
                    )

            st.markdown(answer)

        st.session_state.railway_messages.append(
            {
                "role": "assistant",
                "content": answer
            }
        )