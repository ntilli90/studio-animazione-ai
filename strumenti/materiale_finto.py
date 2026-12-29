"""Crea clip e audio segnaposto per provare il montaggio senza account e senza crediti.

Uso: python strumenti/materiale_finto.py progetti/esempio/episodi/ep01/montaggio.json
Le clip sono schermate colorate con il loro nome, le voci sono toni. I file già presenti non vengono toccati.
"""
import json
import subprocess
import sys
from pathlib import Path

COLORI = ["0x7FB77E", "0xE8A87C", "0x85A7D6", "0xC38D9E", "0xE2C044", "0x6FB7B7"]


def ffmpeg(uscita, *argomenti):
    if uscita.exists():
        return
    uscita.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["ffmpeg", "-nostdin", "-v", "error", *argomenti, str(uscita)])
    print("creato", uscita)


def tono(frequenza, secondi):
    return ["-f", "lavfi", "-i", f"sine=frequency={frequenza}:duration={secondi}"]


def main():
    montaggio = Path(sys.argv[1])
    spec, ep = json.loads(montaggio.read_text(encoding="utf-8")), montaggio.parent
    clip, audio = [], []
    for s in spec["sequenza"]:
        clip += s["clip"] if isinstance(s["clip"], list) else [s["clip"]]
        if s["tipo"] == "narratore":
            audio.append((s["voce"], 4))
        if s["tipo"] == "canzone":
            audio.append((s["file"], max(b for _, b in s["parti"])))
    durata = spec.get("durata_clip", 6)
    for i, nome in enumerate(dict.fromkeys(clip)):
        ffmpeg(ep / "clip" / f"{nome}.mp4", "-f", "lavfi", "-i",
               f"color={COLORI[i % len(COLORI)]}:size=1344x768:rate=24:duration={durata}", *tono(300 + 40 * i, durata),
               "-vf", f"drawtext=text='{nome}':fontsize=160:fontcolor=white:x=(w-tw)/2+80*sin(t):y=(h-th)/2",
               "-pix_fmt", "yuv420p", "-shortest")
    for nome, secondi in audio:
        ffmpeg(ep / nome, *tono(220, secondi))


if __name__ == "__main__":
    main()
