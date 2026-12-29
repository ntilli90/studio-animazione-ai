"""Server MCP dei crediti: gli agenti chiedono qui saldo, stime e prenotazioni. Il blocco vero è in hook.py."""
import functools

import comandi
import registro
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

server = MCPServer("crediti", instructions=(
    "Conti dei crediti dello studio. Per ogni generazione Leonardo: 1) get_generation_cost, 2) prenota con il codice "
    "del preventivo, 3) generate con gli stessi model e parameters. Senza questi passi la generazione viene bloccata. "
    "registra_saldo, autorizza_extra e chiarisci con addebitata=false solo su indicazione del titolare."))


def _strumento(funzione):
    @functools.wraps(funzione)
    def con_errori_leggibili(*args, **kw):
        try:
            return funzione(*args, **kw)
        except registro.Rifiuto as no:
            raise ToolError(str(no)) from None
    return con_errori_leggibili


for operazione in comandi.OPERAZIONI.values():
    server.tool()(_strumento(operazione))


if __name__ == "__main__":
    server.run()
