"""Registra e controlla le voci con ElevenLabs. Serve la variabile d'ambiente ELEVENLABS_API_KEY.

Uso:
    python strumenti/voce.py registra progetti/<serie>/episodi/epNN/episodio.json [--clip S2_2]
    python strumenti/voce.py ascolta file.mp3

registra: crea audio/<clip>_<chi>.mp3 per ogni battuta che non ha ancora un file, la riascolta e scrive
in episodio.json durata e trascrizione, che servono a `python -m controlli`. Consuma crediti ElevenLabs.
Le voci stanno in progetti/<serie>/id.json: {"voci": {"Bullone": "<voice_id>"}}.
ascolta: stampa la trascrizione e i secondi della prima e dell'ultima parola, da copiare in "parlato".
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

API = "https://api.elevenlabs.io/v1"
MODELLO_VOCE = os.environ.get("MODELLO_VOCE", "eleven_v4")
MODELLO_ASCOLTO = os.environ.get("MODELLO_ASCOLTO", "scribe_v3")


def chiama(percorso, corpo, tipo):
    chiave = os.environ.get("ELEVENLABS_API_KEY")
    if not chiave:
        sys.exit("Manca ELEVENLABS_API_KEY: vedi docs/installazione.md")
    richiesta = urllib.request.Request(API + percorso, corpo, {"xi-api-key": chiave, "Content-Type": tipo})
    try:
        with urllib.request.urlopen(richiesta, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs ha risposto {e.code}: {e.read().decode(errors='replace')[:400]}")


def parla(testo, voce):
    corpo = json.dumps({"text": testo, "model_id": MODELLO_VOCE}).encode()
    return chiama(f"/text-to-speech/{voce}?output_format=mp3_44100_128", corpo, "application/json")


def ascolta(file, lingua):
    confine = uuid.uuid4().hex
    campi = "".join(f'--{confine}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'
                    for n, v in (("model_id", MODELLO_ASCOLTO), ("language_code", lingua)))
    corpo = (campi + f'--{confine}\r\nContent-Disposition: form-data; name="file"; filename="voce.mp3"\r\n'
             "Content-Type: audio/mpeg\r\n\r\n").encode() + Path(file).read_bytes() + f"\r\n--{confine}--\r\n".encode()
    r = json.loads(chiama("/speech-to-text", corpo, f"multipart/form-data; boundary={confine}"))
    parole = [p for p in r.get("words", []) if p.get("type", "word") == "word"]
    return r["text"], ([parole[0]["start"], parole[-1]["end"]] if parole else None)


def durata(file):
    return round(float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(file)])), 2)


def scrivi(ep, percorso):
    """Una clip per riga, così le differenze si leggono bene."""
    testa = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in ep.items() if k != "clip"]
    clip = ",\n    ".join(json.dumps(c, ensure_ascii=False) for c in ep["clip"])
    percorso.write_text("{\n" + ",\n".join(testa) + ',\n  "clip": [\n    ' + clip + "\n  ]\n}\n", encoding="utf-8")


def registra(percorso, solo, lingua):
    ep = json.loads(percorso.read_text(encoding="utf-8"))
    file_id = percorso.resolve().parent.parent.parent / "id.json"
    if not file_id.is_file():
        sys.exit(f"Manca {file_id}: copia id.esempio.json in id.json e inserisci le voci")
    voci = json.loads(file_id.read_text(encoding="utf-8")).get("voci", {})
    cartella = percorso.parent / "audio"
    cartella.mkdir(exist_ok=True)
    for c in ep["clip"]:
        if c["chi"] == "Canzone" or (solo and c["id"] != solo):
            continue
        if not voci.get(c["chi"]):
            print(f"{c['id']}: nessuna voce per {c['chi']} in id.json, saltata")
            continue
        file = cartella / f"{c['id']}_{re.sub(r'\W+', '-', c['chi'])}.mp3"
        if file.exists():
            print(f"{c['id']}: {file.name} esiste già, saltata")
            continue
        file.write_bytes(parla(c["battuta"], voci[c["chi"]]))
        c["durata_voce"] = durata(file)
        c["trascrizione"], _ = ascolta(file, lingua)
        scrivi(ep, percorso)   # subito: se la prossima chiamata fallisce, questa resta
        print(f"{c['id']}: {c['durata_voce']} s, «{c['trascrizione']}»")


def main():
    if hasattr(sys.stdout, "reconfigure"):   # su Windows l'uscita non è sempre UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("azione", choices=["registra", "ascolta"])
    p.add_argument("file", type=Path)
    p.add_argument("--clip", help="registra solo questa clip")
    p.add_argument("--lingua", default="it")
    args = p.parse_args()
    if args.azione == "registra":
        registra(args.file, args.clip, args.lingua)
    else:
        testo, tempi = ascolta(args.file, args.lingua)
        print(testo, tempi)


if __name__ == "__main__":
    main()
