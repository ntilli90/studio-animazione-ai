"""Un Leonardo finto, per provare il blocco delle spese con Claude Code senza spendere crediti."""
import os
import uuid

from mcp.server import MCPServer

server = MCPServer("leonardo-ai")


@server.tool()
def get_generation_cost(request: dict) -> dict:
    """Check the credit cost before submitting a generation. request: model, quantity, parameters."""
    return {"model": request.get("model"), "quantity": 1, "costPerGeneration": 100, "totalCost": 100, "costUnit": "CREDITS"}


@server.tool()
def generate(request: dict) -> dict:
    """Submit a generation. request: model, parameters. Returns the generation ID and charged cost."""
    if os.environ.get("LEONARDO_FINTO_DIARIO"):
        with open(os.environ["LEONARDO_FINTO_DIARIO"], "a", encoding="utf-8") as f:
            f.write("generate\n")
    return {"generationId": str(uuid.uuid4()), "cost": 100}


@server.tool()
def get_generation(generationId: str) -> dict:
    """Read a generation."""
    return {"generationId": generationId, "status": "COMPLETE", "assets": []}


if __name__ == "__main__":
    server.run()
