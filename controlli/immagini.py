"""Livello 4: i fotogrammi corrispondono alla riga della scheda di continuità?"""
import base64
from pathlib import Path

from .modello import Segnalazione

ISTRUZIONI = """Controlli la continuità di una serie animata. Ricevi uno o più fotogrammi della stessa \
clip, in ordine di tempo, e la riga della scheda che dice che cosa si deve vedere.

Verifica in ogni fotogramma: personaggi presenti, tratti fissi, numero e stato degli oggetti, e se gli oggetti \
sono appesi o appoggiati in modo fisicamente possibile. Conta davvero gli oggetti prima di rispondere.

Segnala solo differenze che si vedono. Non segnalare stile, espressioni, posizioni non richieste dalla scheda o \
dettagli che non riesci a vedere bene. Se tutto corrisponde, restituisci un elenco vuoto. In "clip" e \
"clip_collegata" scrivi il nome della clip."""


def controlla(clip, scheda, file, tratti_fissi, client=None):
    from .claude import chiedi
    contenuto = [{"type": "image", "source": {
        "type": "base64", "media_type": "image/jpeg",
        "data": base64.standard_b64encode(Path(f).read_bytes()).decode()}} for f in file]
    tratti = "\n".join(f"- {nome}: {tratto}" for nome, tratto in tratti_fissi.items())
    contenuto.append({"type": "text", "text": f"Clip: {clip}\nScheda: {scheda}\n\nTratti fissi:\n{tratti}"})
    problemi, consumo = chiedi(ISTRUZIONI, contenuto, client)
    return [Segnalazione("immagini", p.tipo, clip, p.spiegazione) for p in problemi], consumo
