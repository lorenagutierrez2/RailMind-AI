from src.agents import mcp_server


def create_mock_document(document_id, distance):
    return {
        "id": document_id,
        "title": "Documento de prueba",
        "organization": "Organización de prueba",
        "source_type": "normativa",
        "url": "https://example.com",
        "access_date": "2026-12-19",
        "content": "Contenido sintético para pruebas.",
        "cosine_distance": distance,
    }


def test_relevant_documents(monkeypatch):

    def mock_retrieval(query, limit=3):
        documents = [
            create_mock_document("TEST_01", 0.30),
            create_mock_document("TEST_02", 0.50),
            create_mock_document("TEST_03", 0.85),
        ][:limit]

        return {
            "query": query,
            "documents": documents,
            "total_results": len(documents),
        }

    monkeypatch.setattr(
        mcp_server,
        "retrieve_knowledge",
        mock_retrieval,
    )

    result = mcp_server.retrieve_relevant_knowledge(
        "Consulta ferroviaria de prueba",
        limit=3,
    )

    assert result["total_results"] == 2

    assert result["discarded_results"] == 1

    assert all(
        document["cosine_distance"] <= 0.65
        for document in result["documents"]
    )


def test_out_of_domain_query(monkeypatch):

    def mock_retrieval(query, limit=3):
        documents = [
            create_mock_document("TEST_01", 0.75),
            create_mock_document("TEST_02", 0.80),
            create_mock_document("TEST_03", 0.90),
        ][:limit]

        return {
            "query": query,
            "documents": documents,
            "total_results": len(documents),
        }

    monkeypatch.setattr(
        mcp_server,
        "retrieve_knowledge",
        mock_retrieval,
    )

    result = mcp_server.retrieve_relevant_knowledge(
        "¿Cuál es la composición química de Marte?",
        limit=3,
    )

    assert result["total_results"] == 0
    assert result["documents"] == []
    assert result["warning"]


def test_maximum_documents(monkeypatch):

    def mock_retrieval(query, limit=3):

        documents = [
            create_mock_document(
                f"TEST_{i:02d}", 0.30
            )
            for i in range(limit)
        ]

        return {
            "query": query,
            "documents": documents,
            "total_results": len(documents),
        }

    monkeypatch.setattr(
        mcp_server,
        "retrieve_knowledge",
        mock_retrieval,
    )

    result = mcp_server.retrieve_relevant_knowledge(
        "Consulta ferroviaria",
        limit=100,
    )

    assert result["total_results"] <= 3
    assert result["max_results"] == 3