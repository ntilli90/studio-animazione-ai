"""Chiamata a Claude con risposta strutturata, usata dai livelli senso e immagini."""
import os
from typing import Literal

import anthropic
from pydantic import BaseModel

MODELLO = os.environ.get("MODELLO_CONTROLLI", "claude-opus-5-6")


class Problema(BaseModel):
    clip: str
    clip_collegata: str
    tipo: Literal["contraddizione", "numero", "persona", "ordine", "oggetto", "personaggio", "fisica"]
    spiegazione: str


class Esito(BaseModel):
    problemi: list[Problema]


class Verifica(BaseModel):
    clip: str
    affermazione: str
    risulta: str
    esito: Literal["vera", "falsa", "non verificabile"]


class EsitoConVerifiche(BaseModel):
    """Le verifiche vengono prima dei problemi: Claude controlla ogni frase e solo dopo decide che cosa segnalare."""
    verifiche: list[Verifica]
    problemi: list[Problema]


class RispostaNonUtilizzabile(RuntimeError):
    """La chiamata non ha prodotto un esito: è un errore dell'impianto, non un «nessun problema»."""


def chiedi(istruzioni, contenuto, client=None, formato=Esito):
    client = client or anthropic.Anthropic()
    try:
        risposta = client.messages.parse(
            model=MODELLO,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            output_config={"effort": "medium"},
            system=istruzioni,
            messages=[{"role": "user", "content": contenuto}],
            output_format=formato,
        )
    except TypeError as e:
        if "authentication" not in str(e):
            raise
        raise RispostaNonUtilizzabile("manca l'accesso all'API di Claude, vedi docs/installazione.md (passo 7)") from e
    # Nessun modello di riserva: un punteggio ottenuto da un altro modello non misurerebbe questo controllo.
    if risposta.stop_reason != "end_turn" or risposta.parsed_output is None:
        raise RispostaNonUtilizzabile(f"stop_reason: {risposta.stop_reason}")
    if not risposta.model.startswith(MODELLO):
        raise RispostaNonUtilizzabile(f"ha risposto {risposta.model} invece di {MODELLO}")
    consumo = {"input": risposta.usage.input_tokens, "output": risposta.usage.output_tokens}
    return risposta.parsed_output.problemi, consumo
