"""Server MCP dei crediti: gli agenti chiedono qui saldo, stime e prenotazioni. Il blocco vero è in hook.py."""
from typing import Literal

import registro
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

server = MCPServer("crediti", instructions=(
    "Conti dei crediti dello studio. Per ogni generazione Leonardo: 1) get_generation_cost, 2) prenota con il codice "
    "del preventivo, 3) generate con gli stessi model e parameters. Senza questi passi la generazione viene bloccata. "
    "registra_saldo, autorizza_extra e chiarisci con addebitata=false solo su indicazione del titolare."))

Dove = Literal[registro.DOVE]
Tipo = Literal[registro.TIPI]
Fase = Literal[registro.FASI]


def _prova(funzione, *args, **kw):
    try:
        return funzione(*args, **kw)
    except registro.Rifiuto as no:
        raise ToolError(str(no)) from None


@server.tool()
def situazione(serie: str = "", episodio: str = "") -> dict:
    """Saldo stimato, crediti prenotati, spesa e tetto di ogni episodio, tentativi falliti da chiarire."""
    return _prova(registro.situazione, serie, episodio)


@server.tool()
def stima(serie: str, episodio: str, clip: int = 0, immagini: int = 0, canzoni: int = 0) -> dict:
    """Costo di quello che manca a un episodio, con confronto con tetto e saldo. Indica solo il lavoro ancora da fare."""
    return _prova(registro.stima, serie, episodio, clip, immagini, canzoni)


@server.tool()
def prenota(serie: str, episodio: str, tipo: Tipo, preventivo: str, clip: str = "", nota: str = "") -> dict:
    """Riserva i crediti per una sola generazione. Il codice del preventivo appare dopo get_generation_cost.
    episodio: ep04, oppure altro-<nome> per un lavoro fuori dagli episodi. clip: per esempio S2_2, o la lettera dell'immagine."""
    v = _prova(registro.prenota, serie, episodio, tipo, preventivo, clip, nota)
    return {"voce": v.id, "costo": v.costo, "rifacimento": v.rifacimento, **registro.situazione(serie, episodio)}


@server.tool()
def annulla(voce: str) -> str:
    """Libera una prenotazione che non serve più."""
    _prova(registro.annulla, voce)
    return "Prenotazione annullata."


@server.tool()
def chiarisci(voce: str, addebitata: bool, nota: str = "") -> str:
    """Dice se un tentativo fallito o senza risposta è stato davvero addebitato. Se no, i crediti tornano disponibili."""
    _prova(registro.chiarisci, voce, addebitata, nota)
    return "Resta nei conti." if addebitata else "Tolto dai conti."


@server.tool()
def registra_saldo(crediti: float, rinnovo: bool = False, nota: str = "") -> str:
    """Registra il saldo che il titolare legge su Leonardo. rinnovo=true se il piano si è appena rinnovato."""
    scarto = _prova(registro.registra_saldo, crediti, rinnovo, nota)
    if not scarto:
        return "Saldo registrato." if scarto is None else "Saldo registrato: coincide con il registro."
    if scarto < 0:
        return f"Saldo registrato. Mancano {-scarto:g} crediti che nessuno ha segnato: cerca una spesa fatta fuori dagli agenti."
    return f"Saldo registrato. Ci sono {scarto:g} crediti in più del previsto: forse un tentativo fallito non è stato addebitato."


@server.tool()
def autorizza_extra(serie: str, episodio: str, crediti: float, motivo: str) -> str:
    """Alza il tetto di UN episodio. Solo dopo il sì esplicito del titolare."""
    _prova(registro.autorizza_extra, serie, episodio, crediti, motivo)
    return "Extra registrato."


@server.tool()
def segna_errore(serie: str, episodio: str, dove: Dove, trovato_da: Literal[registro.TROVATO_DA], descrizione: str,
                 clip: str = "") -> str:
    """Segna un difetto trovato in produzione, anche se corretto subito. I fallimenti di Leonardo si segnano da soli."""
    _prova(registro.segna_errore, serie, episodio, dove, trovato_da, descrizione, clip)
    return "Errore segnato."


@server.tool()
def segna_fase(serie: str, episodio: str, fase: Fase, momento: Literal["inizio", "fine"]) -> str:
    """Segna quando comincia e quando finisce una fase, per misurare i tempi."""
    _prova(registro.segna_fase, serie, episodio, fase, momento)
    return "Segnato."


if __name__ == "__main__":
    server.run()
