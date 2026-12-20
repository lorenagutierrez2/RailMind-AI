import asyncio
from pathlib import Path

from fastmcp import Client


SERVER_PATH = Path(__file__).parent / "mcp_server.py"


async def main():

    async with Client(str(SERVER_PATH)) as client:

        print("\n--- Herramientas disponibles ---")

        tools = await client.list_tools()

        for tool in tools:
            print(tool.name)

        print("\n--- Estado de la red ---")

        result = await client.call_tool(
            "get_network_status", {}
        )

        print(result)

        print("\n--- Consulta de anomalías ---")

        result = await client.call_tool(
            "get_anomalies",
            {"limit": 3}
        )

        print(result)

        print("\n--- Consulta documental RAG ---")

        result = await client.call_tool(
            "search_knowledge",
            {
                "query": (
                    "¿Qué responsabilidades existen ante "
                    "una perturbación del tráfico ferroviario?"
                ),
                "limit": 3
            }
        )

        print(result)


if __name__ == "__main__":
    asyncio.run(main())