from statistics import mean

from src.rag.knowledge_base import search_knowledge


EVALUATION_CASES = [
    {
        "query": (
            "¿Quién elabora el plan de contingencias "
            "y qué responsabilidades tienen las empresas ferroviarias?"
        ),
        "expected_ids": {
            "BOE_37_01",
            "BOE_37_02"
        }
    },
    {
        "query": (
            "¿Qué derechos de información y asistencia "
            "tienen los viajeros ante retrasos y cancelaciones?"
        ),
        "expected_ids": {
            "UE_20_01"
        }
    },
    {
        "query": (
            "¿Son exactas las posiciones de los trenes "
            "proporcionadas por RadarDeTrenes?"
        ),
        "expected_ids": {
            "RADAR_01"
        }
    },
    {
        "query": (
            "¿Qué condiciones de atribución y reutilización "
            "establece la API de RadarDeTrenes?"
        ),
        "expected_ids": {
            "RADAR_02"
        }
    },
    {
        "query": (
            "¿Cómo distingue Trenalia entre posiciones GPS "
            "y posiciones estimadas?"
        ),
        "expected_ids": {
            "TRENALIA_01"
        }
    }
]


def calculate_metrics(retrieved_ids, expected_ids, k):

    retrieved_at_k = retrieved_ids[:k]

    relevant = (
        set(retrieved_at_k) & expected_ids
    )

    precision = len(relevant) / k

    recall = (
        len(relevant) / len(expected_ids)
    )

    hit = int(bool(relevant))

    return precision, recall, hit


def evaluate_retrieval():
    """Evalúa la calidad de recuperación documental."""

    metrics = {
        3: [],
        5: []
    }

    for case_number, case in enumerate(
        EVALUATION_CASES,
        start=1
    ):

        result = search_knowledge(
            case["query"],
            limit=5
        )

        documents = result["documents"]

        retrieved_ids = [
            document["id"]
            for document in documents
        ]

        print("\n" + "=" * 70)
        print(f"CASO {case_number}")
        print(case["query"])

        print(
            "\nDocumentos esperados:",
            sorted(case["expected_ids"])
        )

        print("\nDocumentos recuperados:")

        for position, document in enumerate(
            documents,
            start=1
        ):

            print(
                f"{position}. {document['id']} | "
                f"Distancia coseno: "
                f"{document['cosine_distance']}"
            )

        for k in (3, 5):

            precision, recall, hit = calculate_metrics(
                retrieved_ids,
                case["expected_ids"],
                k
            )

            metrics[k].append(
                {
                    "precision": precision,
                    "recall": recall,
                    "hit": hit
                }
            )

            print(f"\nPrecision@{k}: {precision:.4f}")
            print(f"Recall@{k}: {recall:.4f}")
            print(f"Hit@{k}: {hit}")

    print("\n" + "=" * 70)
    print("RESULTADOS GLOBALES DEL RAG")
    print("=" * 70)

    print(
        f"Consultas evaluadas: {len(EVALUATION_CASES)}"
    )

    for k in (3, 5):

        avg_precision = mean(
            item["precision"]
            for item in metrics[k]
        )

        avg_recall = mean(
            item["recall"]
            for item in metrics[k]
        )

        hit_rate = mean(
            item["hit"]
            for item in metrics[k]
        )

        print(f"\nK = {k}")
        print(f"Mean Precision@{k}: {avg_precision:.4f}")
        print(f"Mean Recall@{k}: {avg_recall:.4f}")
        print(f"Hit Rate@{k}: {hit_rate:.4f}")


def evaluate_out_of_domain():
    """Examina la recuperación ante consultas no cubiertas."""

    query = "¿Cuál es la composición química de Marte?"

    result = search_knowledge(query, limit=3)

    print("\n" + "=" * 70)
    print("CONSULTA FUERA DEL DOMINIO")
    print("=" * 70)

    print(query)

    for document in result["documents"]:

        print(
            f"{document['id']} | "
            f"Distancia coseno: "
            f"{document['cosine_distance']}"
        )

    print(
        "\nEsta consulta no tiene una respuesta relevante "
        "en la base documental ferroviaria. "
        "Se examinan las distancias para estudiar "
        "la necesidad de un umbral de recuperación."
    )


if __name__ == "__main__":

    evaluate_retrieval()

    evaluate_out_of_domain()