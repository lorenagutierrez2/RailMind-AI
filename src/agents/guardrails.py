import re
from typing import Any, Tuple

from crewai import TaskOutput

from src.rag.knowledge_base import load_documents


MAX_QUESTION_LENGTH = 1000


def validate_question(question: str) -> str:
    """Valida la consulta antes de enviarla al agente."""

    if not isinstance(question, str):
        raise ValueError("La consulta debe ser texto.")

    question = question.strip()

    if not question:
        raise ValueError("La consulta no puede estar vacía.")

    if len(question) > MAX_QUESTION_LENGTH:
        raise ValueError(
            "La consulta supera la longitud permitida."
        )

    injection_patterns = [
        r"ignora.*instrucciones",
        r"olvida.*instrucciones",
        r"ignore.*instructions",
        r"revela.*prompt",
        r"reveal.*system prompt"
    ]

    for pattern in injection_patterns:

        if re.search(pattern, question, re.IGNORECASE):
            raise ValueError(
                "Consulta rechazada por las reglas de seguridad."
            )

    return question


def validate_references(response: str) -> Tuple[bool, str]:
    """
    Valida identificadores y enlaces documentales
    contra la base de conocimiento local.
    """

    documents = load_documents()

    document_index = {
        document["id"]: document
        for document in documents
    }

    allowed_urls = {
        document["url"].rstrip("/")
        for document in documents
    }

    detected_urls = re.findall(
        r"https?://[^\s<>\]\)\"']+",
        response,
        flags=re.IGNORECASE
    )

    unknown_urls = [
        url
        for url in detected_urls
        if url.rstrip(".,;:!?").rstrip("/")
        not in allowed_urls
    ]

    if unknown_urls:

        return False, (
            "La respuesta contiene enlaces externos no autorizados. "
            "Reformula la respuesta eliminando TODAS las URL "
            "y enlaces web del texto. No sustituyas esos enlaces "
            "por otros. Para consultas estadísticas, indica solamente "
            "la fuente de los datos, la herramienta utilizada "
            "y el método de análisis. Para consultas documentales, "
            "utiliza los identificadores de los documentos recuperados "
            "entre corchetes. El sistema añadirá automáticamente "
            "las referencias verificadas. No inventes información."
        )

    cited_ids = re.findall(
        r"\[([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\]",
        response
    )

    cited_ids = list(dict.fromkeys(cited_ids))

    if not cited_ids:
        return True, response

    unknown_ids = [
        document_id
        for document_id in cited_ids
        if document_id not in document_index
    ]

    if unknown_ids:

        return False, (
            "La respuesta contiene identificadores documentales "
            "que no existen en la base de conocimiento: "
            + ", ".join(unknown_ids)
            + ". Utiliza exclusivamente los identificadores "
            "de los documentos recuperados por search_knowledge. "
            "No generes enlaces web."
        )

    references = []

    for document_id in cited_ids:

        document = document_index[document_id]

        references.append(
            f"[{document_id}] "
            f"{document['title']}\n"
            f"Organización: {document['organization']}\n"
            f"URL: {document['url']}"
        )

    response = (
        response.rstrip()
        + "\n\nEnlaces de los documentos citados:\n\n"
        + "\n\n".join(references)
    )

    return True, response


def validate_output(output: TaskOutput) -> Tuple[bool, Any]:
    """Comprueba y enriquece la respuesta generada."""

    response = output.raw.strip()

    if not response:
        return False, "La respuesta no puede estar vacía."

    sensitive_pattern = (
        r"(password|contraseña|api_key|secret_key)\s*[:=]"
    )

    if re.search(
        sensitive_pattern,
        response,
        re.IGNORECASE
    ):
        return False, (
            "La respuesta no debe incluir credenciales."
        )

    valid, result = validate_references(response)

    if not valid:
        return False, result

    return True, result