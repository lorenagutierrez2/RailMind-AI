import sys
from pathlib import Path

from fastmcp import FastMCP


BASE_DIR = Path(__file__).resolve().parents[2]

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


from src.agents import railway_tools
from src.rag.knowledge_base import search_knowledge as retrieve_knowledge


MAX_RAG_RESULTS = 3
MAX_COSINE_DISTANCE = 0.65


mcp = FastMCP("Railway Control Center")


@mcp.tool
def get_network_status() -> dict:
    """Consulta el estado de la última captura de la red ferroviaria."""

    return railway_tools.get_network_status()


@mcp.tool
def get_delay_summary() -> dict:
    """Obtiene estadísticas de retrasos por tipo de servicio."""

    return railway_tools.get_delay_summary()


@mcp.tool
def get_anomalies(limit: int = 10) -> dict:
    """Consulta los retrasos anómalos detectados mediante IQR."""

    return railway_tools.get_anomalies(limit)


@mcp.tool
def get_incidents(limit: int = 10) -> dict:
    """Consulta las incidencias priorizadas por rutas afectadas."""

    return railway_tools.get_incidents(limit)


def retrieve_relevant_knowledge(
    query: str,
    limit: int = 3
) -> dict:
    """
    Recupera documentación y descarta fragmentos cuya
    distancia semántica supera el umbral establecido.
    """

    limit = max(
        1,
        min(limit, MAX_RAG_RESULTS)
    )

    result = retrieve_knowledge(query, limit)

    candidates = result["documents"]

    relevant_documents = [
        document
        for document in candidates
        if document["cosine_distance"] <= MAX_COSINE_DISTANCE
    ]

    response = {
        "query": query,
        "documents": relevant_documents,
        "total_results": len(relevant_documents),
        "discarded_results": (
            len(candidates) - len(relevant_documents)
        ),
        "cosine_distance_threshold": MAX_COSINE_DISTANCE,
        "max_results": MAX_RAG_RESULTS
    }

    if not relevant_documents:

        response["warning"] = (
            "No se ha encontrado documentación "
            "suficientemente relevante en la base "
            "de conocimiento. No deben formularse "
            "afirmaciones documentales sin evidencia."
        )

    return response


@mcp.tool
def search_knowledge(query: str, limit: int = 3) -> dict:
    """
    Consulta documentación ferroviaria, normativa,
    responsabilidades ante incidencias, derechos de los
    viajeros y limitaciones de datos.

    Devuelve un máximo de tres fragmentos que cumplen
    el umbral de relevancia semántica, con sus fuentes
    y referencias originales.
    """

    return retrieve_relevant_knowledge(query, limit)


if __name__ == "__main__":

    mcp.run()