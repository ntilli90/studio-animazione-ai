"""Ricava un video verticale 1080x1920 (Short, Reel, TikTok) da un episodio.

Uso: python strumenti/crea_verticale.py episodio.mp4 12.5 40 verticale.mp4 \
         --titolo "Il seme dormiglione" --serie "Bullone e Foglia" [--gancio "..."] [--invito "..."] [--font file.ttf]
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

from monta_episodio import per_filtro


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("video")
    p.add_argument("inizio", type=float)
    p.add_argument("fine", type=float)
    p.add_argument("uscita")
    p.add_argument("--titolo", required=True)
    p.add_argument("--serie", required=True)
    p.add_argument("--gancio", help="frase dei primi 3 secondi, prima del titolo")
    p.add_argument("--invito", default="Episodio intero sul canale")
    p.add_argument("--font")
    p.add_argument("--colore", default="0xFF8A1E")
    args = p.parse_args()
    a, b = args.inizio, args.fine
    d = b - a
    if d <= 4:
        p.error("servono più di 4 secondi")
    cartella = Path(tempfile.mkdtemp())
    font = f"fontfile={per_filtro(args.font)}:" if args.font else ""

    def scritta(nome, testo, dimensione, colore, bordo, y, quando="1"):
        file = cartella / f"{nome}.txt"
        file.write_text(testo, encoding="utf-8")
        return (f"drawtext={font}textfile={per_filtro(file)}:expansion=none:fontsize={dimensione}:fontcolor={colore}:borderw=6:"
                f"bordercolor={bordo}:x=(w-tw)/2:y={y}:enable='{quando}'")

    scritte = [scritta("titolo", args.titolo, 84, args.colore, "white", 330, "gte(t,3.2)" if args.gancio else "1"),
               scritta("serie", args.serie, 60, "white", args.colore, 1420),
               scritta("invito", args.invito, 62, "white", "0x3A7BD5", 1550, f"gte(t,{d - 4})")]
    if args.gancio:
        scritte.append(scritta("gancio", args.gancio, 68, "white", "0x3A7BD5", 320, "lt(t,3.2)"))
    filtri = (f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,split[x][y];"
              "[x]scale=-2:1920,crop=1080:1920,gblur=sigma=30,eq=brightness=-0.08[sfondo];"
              "[y]scale=1080:-2[davanti];[sfondo][davanti]overlay=0:(H-h)/2," + ",".join(scritte) +
              f",fade=t=in:d=0.3,fade=t=out:st={d - 0.5}:d=0.5[v];"
              f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st={d - 0.8}:d=0.8[a]")
    subprocess.check_call(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", args.video, "-filter_complex", filtri,
                           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21",
                           "-c:a", "aac", "-b:a", "160k", "-r", "24", "-movflags", "+faststart", args.uscita])
    print(args.uscita)


if __name__ == "__main__":
    main()
