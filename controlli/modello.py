"""Dati condivisi dai controlli: episodio, regole del progetto, segnalazioni."""
import copy
import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Segnalazione:
    livello: str      # parole, regole, senso, immagini
    codice: str       # es. saluto, durata, crediti, contraddizione
    clip: str         # es. S4_3, oppure "episodio"
    messaggio: str
    clip_collegata: str = ""   # la clip che contraddice, solo per il livello senso

    def dizionario(self):
        return asdict(self)


def leggi(percorso):
    return json.loads(Path(percorso).read_text(encoding="utf-8"))


def trova_regole(episodio):
    """Il regole.json della serie: il primo che si incontra risalendo dalla cartella dell'episodio."""
    for cartella in Path(episodio).resolve().parents:
        if (cartella / "regole.json").is_file():
            return cartella / "regole.json"
    raise FileNotFoundError(f"Nessun regole.json sopra {episodio}: l'episodio va in progetti/<serie>/episodi/epNN/")


def applica(episodio, modifiche):
    """Restituisce una copia dell'episodio con le modifiche di un caso di prova."""
    ep = copy.deepcopy(episodio)
    for m in modifiche:
        if "episodio" in m:
            ep.update(m["episodio"])
            continue
        posizioni = {c["id"]: i for i, c in enumerate(ep["clip"])}
        if "dopo" in m:
            ep["clip"].insert(posizioni[m["dopo"]] + 1, m["nuova"])
            continue
        clip = ep["clip"][posizioni[m["clip"]]]
        cambi = m["imposta"]
        clip.update(cambi)
        # Se cambia la battuta, la voce registrata dice la battuta nuova: anche la trascrizione cambia.
        if "battuta" in cambi and "trascrizione" not in cambi:
            clip.pop("trascrizione", None)
    return ep
