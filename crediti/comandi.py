"""Le operazioni sui crediti, usate dal server MCP e, dove il server non parte, dalla riga di comando.

Uso: python crediti/comandi.py situazione --serie esempio
     python crediti/comandi.py prenota --serie esempio --episodio ep01 --tipo clip --preventivo 1a2b3c4d5e --clip S2_2

Nei thread cloud di un progetto Claude un plugin può portare gli hook ma non un server MCP locale: lì si usa questo.
Usa solo la libreria standard. Le operazioni che cambiano i conti partono da qui solo se l'hook ha chiesto conferma.
"""
import argparse
import inspect
import json
import sys
from typing import Literal, get_args

import registro

Dove = Literal[registro.DOVE]
Tipo = Literal[registro.TIPI]
Fase = Literal[registro.FASI]


def situazione(serie: str = "", episodio: str = "") -> dict:
    """Saldo stimato, crediti prenotati, spesa e tetto di ogni episodio, tentativi falliti da chiarire."""
    return registro.situazione(serie, episodio)


def stima(serie: str, episodio: str, clip: int = 0, immagini: int = 0, canzoni: int = 0) -> dict:
    """Costo di quello che manca a un episodio, con confronto con tetto e saldo. Indica solo il lavoro ancora da fare."""
    return registro.stima(serie, episodio, clip, immagini, canzoni)


def prenota(serie: str, episodio: str, tipo: Tipo, preventivo: str, clip: str = "", nota: str = "") -> dict:
    """Riserva i crediti per una sola generazione. Il codice del preventivo appare dopo get_generation_cost.
    episodio: ep04, oppure altro-<nome> per un lavoro fuori dagli episodi. clip: per esempio S2_2, o la lettera dell'immagine."""
    v = registro.prenota(serie, episodio, tipo, preventivo, clip, nota)
    return {"voce": v.id, "costo": v.costo, "rifacimento": v.rifacimento, **registro.situazione(serie, episodio)}


def annulla(voce: str) -> str:
    """Libera una prenotazione che non serve più."""
    registro.annulla(voce)
    return "Prenotazione annullata."


def chiarisci(voce: str, addebitata: bool, nota: str = "") -> str:
    """Dice se un tentativo fallito o senza risposta è stato davvero addebitato. Se no, i crediti tornano disponibili."""
    registro.chiarisci(voce, addebitata, nota)
    return "Resta nei conti." if addebitata else "Tolto dai conti."


def registra_saldo(crediti: float, rinnovo: bool = False, nota: str = "") -> str:
    """Registra il saldo che il titolare legge su Leonardo. rinnovo=true se il piano si è appena rinnovato."""
    scarto = registro.registra_saldo(crediti, rinnovo, nota)
    if not scarto:
        return "Saldo registrato." if scarto is None else "Saldo registrato: coincide con il registro."
    if scarto < 0:
        return f"Saldo registrato. Mancano {-scarto:g} crediti che nessuno ha segnato: cerca una spesa fatta fuori dagli agenti."
    return f"Saldo registrato. Ci sono {scarto:g} crediti in più del previsto: forse un tentativo fallito non è stato addebitato."


def autorizza_extra(serie: str, episodio: str, crediti: float, motivo: str) -> str:
    """Alza il tetto di UN episodio. Solo dopo il sì esplicito del titolare."""
    registro.autorizza_extra(serie, episodio, crediti, motivo)
    return "Extra registrato."


def segna_errore(serie: str, episodio: str, dove: Dove, trovato_da: Literal[registro.TROVATO_DA], descrizione: str,
                 clip: str = "") -> str:
    """Segna un difetto trovato in produzione, anche se corretto subito. I fallimenti di Leonardo si segnano da soli."""
    registro.segna_errore(serie, episodio, dove, trovato_da, descrizione, clip)
    return "Errore segnato."


def segna_fase(serie: str, episodio: str, fase: Fase, momento: Literal["inizio", "fine"]) -> str:
    """Segna quando comincia e quando finisce una fase, per misurare i tempi."""
    registro.segna_fase(serie, episodio, fase, momento)
    return "Segnato."


OPERAZIONI = {f.__name__: f for f in (situazione, stima, prenota, annulla, chiarisci, registra_saldo, autorizza_extra,
                                      segna_errore, segna_fase)}


def va_confermata(nome, dati):
    """Le operazioni che possono far spendere di più: le decide una persona."""
    return nome in ("registra_saldo", "autorizza_extra") or (nome == "chiarisci" and not dati.get("addebitata"))


def _si_no(testo):
    if testo.lower() in ("si", "sì", "true"):
        return True
    if testo.lower() in ("no", "false"):
        return False
    raise argparse.ArgumentTypeError("scrivi si oppure no")


def lettore(errori_in_uscita=True):
    p = argparse.ArgumentParser(prog="comandi.py", description="Conti dei crediti dello studio.", allow_abbrev=False,
                                exit_on_error=errori_in_uscita)
    sotto = p.add_subparsers(dest="operazione", required=True)
    for nome, funzione in OPERAZIONI.items():
        s = sotto.add_parser(nome, help=inspect.getdoc(funzione).splitlines()[0], allow_abbrev=False)
        for campo, par in inspect.signature(funzione).parameters.items():
            scelte = get_args(par.annotation) or None
            tipo = str if scelte else _si_no if par.annotation is bool else par.annotation
            obbligo = par.default is inspect.Parameter.empty
            s.add_argument(f"--{campo}", type=tipo, choices=scelte, required=obbligo, default=None if obbligo else par.default)
    return p


def main(argomenti):
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8")
    dati = vars(lettore().parse_args(argomenti))
    nome = dati.pop("operazione")
    try:
        if va_confermata(nome, dati) and not registro.usa_conferma(argomenti):
            raise registro.Rifiuto(f"{nome} richiede la conferma di una persona, che chiede l'hook. Lancia il comando da "
                                   "solo e con i valori scritti per esteso. Se succede ancora, l'hook non è attivo: avvisa.")
        esito = OPERAZIONI[nome](**dati)
    except registro.Rifiuto as no:
        print(no, file=sys.stderr)
        return 1
    print(esito if isinstance(esito, str) else json.dumps(esito, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
