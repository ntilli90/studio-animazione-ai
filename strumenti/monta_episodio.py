"""Monta un episodio con FFmpeg partendo da un file di montaggio JSON.

Uso:
    python strumenti/monta_episodio.py progetti/<serie>/episodi/epNN/montaggio.json --uscita episodio.mp4
    ... --solo-comando     stampa i segmenti e gli argomenti di FFmpeg senza montare

Le clip stanno in clip/ accanto al file di montaggio. "sigla", "sottofondo" e "font" sono
facoltativi e i loro percorsi partono dalla cartella della serie.

Le clip parlate usano il loro audio originale, così il labiale resta a tempo.
Il narratore va sopra clip in movimento rallentate, mai sopra immagini ferme.
I tempi della prima e dell'ultima parola ("parlato") arrivano dalla trascrizione.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

STEREO = "aresample=44100,aformat=channel_layouts=stereo"
VOCE = "loudnorm=I=-16:TP=-1.5,aresample=44100"
MUSICA = "loudnorm=I=-17:TP=-1.5"


def durata(file):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(file)]))


def per_filtro(percorso):
    """Percorso scritto come lo vogliono i filtri di FFmpeg, anche su Windows (C:\\...)."""
    return "'" + str(percorso).replace("\\", "/").replace(":", r"\:") + "'"


def finestra(parlato, durata_clip, inizio=None):
    """Taglio di una clip parlata: un po' d'aria prima e dopo le parole, minimo 2,4 secondi."""
    prima, ultima = parlato
    a = max(0, prima - 0.35) if inizio is None else inizio
    b = min(durata_clip, ultima + 0.55)
    if b - a < 2.4:
        b = min(durata_clip, a + 2.4)
    return a, b


class Montaggio:
    def __init__(self, spec, episodio, serie):
        self.spec, self.ep, self.serie = spec, Path(episodio), Path(serie)
        self.durata_clip = spec.get("durata_clip", 6)
        w, h = spec.get("formato", [1344, 768])
        self.formato = f"scale={w}:{h},fps=24,setsar=1,format=yuv420p"
        self.inizio_storia = 0.0
        self.ingressi, self.filtri = [], []
        self.video, self.voci, self.musica = [], [], []
        self.n = 0          # indice del prossimo ingresso FFmpeg
        self.t = 0.0        # posizione sulla linea del tempo
        self.segmenti = []

    def ingresso(self, file, *opzioni):
        self.ingressi += [*opzioni, "-i", str(file)]
        self.n += 1
        return self.n - 1

    def clip(self, nome):
        return self.ingresso(self.ep / "clip" / f"{nome}.mp4")

    def ritaglio(self, nome):
        r = self.spec.get("ritagli", {}).get(nome)
        return f"crop={r}," if r else ""

    def segna(self, nome, lunghezza):
        self.segmenti.append((nome, round(self.t, 2), round(self.t + lunghezza, 2)))
        self.t += lunghezza

    def sigla(self):
        file = self.serie / self.spec["sigla"]
        lunghezza = durata(file)
        i = self.ingresso(file)
        self.filtri += [f"[{i}:v]{self.formato}[v{i}]",
                        f"[{i}:a]{STEREO},{MUSICA},aresample=44100,"
                        f"afade=t=out:st={max(0, lunghezza - 2.8):.2f}:d=2.8[ma0]"]
        self.video.append(f"[v{i}]")
        self.musica.append("[ma0]")
        self.t = lunghezza
        self.inizio_storia = self.t

    def parlata(self, s):
        nome = s["clip"]
        a, b = finestra(self.spec["parlato"][nome], self.durata_clip, s.get("inizio"))
        i = self.clip(nome)
        self.filtri.append(f"[{i}:v]trim={a}:{b},setpts=PTS-STARTPTS,{self.ritaglio(nome)}{self.formato}[v{i}]")
        self.video.append(f"[v{i}]")
        nuova = self.spec.get("voci_sostituite", {}).get(nome)
        if nuova:   # battuta corretta dopo l'animazione, senza rigenerare la clip
            i = self.ingresso(self.ep / nuova["file"])
            ritardo = int((self.t + nuova["attacco"] - a) * 1000)
            self.filtri.append(f"[{i}:a]atempo={nuova['velocita']},{STEREO},{VOCE},adelay={ritardo}:all=1[vo{i}]")
        else:
            self.filtri.append(
                f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.08,"
                f"afade=t=out:st={b - a - 0.12:.3f}:d=0.12,{STEREO},{VOCE},adelay={int(self.t * 1000)}:all=1[vo{i}]")
        self.voci.append(f"[vo{i}]")
        self.segna(nome, b - a)

    def narratore(self, s):
        a, b = s.get("da", 0), s.get("a", self.durata_clip)
        i = self.clip(s["clip"])
        self.filtri.append(f"[{i}:v]trim={a}:{b},setpts=(PTS-STARTPTS)*{s['rallenta']},{self.formato}"
                           f"{self.titolo(s.get('titolo'))}[v{i}]")
        self.video.append(f"[v{i}]")
        i = self.ingresso(self.ep / s["voce"])
        self.filtri.append(f"[{i}:a]{STEREO},{VOCE},adelay={int((self.t + s['attacco']) * 1000)}:all=1[vo{i}]")
        self.voci.append(f"[vo{i}]")
        self.segna(f"narratore su {s['clip']}", (b - a) * s["rallenta"])

    def titolo(self, testo):
        if not testo:
            return ""
        file = Path(tempfile.mkdtemp()) / "titolo.txt"   # da file, così apostrofi e due punti non creano problemi
        file.write_text(testo, encoding="utf-8")
        font = f"fontfile={per_filtro(self.serie / self.spec['font'])}:" if "font" in self.spec else ""
        colore = self.spec.get("colore_titolo", "0xFF8A1E")
        return (f",drawtext={font}textfile={per_filtro(file)}:expansion=none:fontsize=96:fontcolor={colore}:borderw=7:"
                "bordercolor=white:x=(w-tw)/2:y=60:alpha='if(lt(t,0.3),0,if(lt(t,0.9),(t-0.3)/0.6,"
                "if(lt(t,4.2),1,max(0,(4.8-t)/0.6))))'")

    def canzone(self, s):
        parti = s["parti"]
        for k, (a, b) in enumerate(parti):
            i = self.ingresso(self.ep / s["file"])
            self.filtri.append(f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,{STEREO}[sp{k}]")
        unita = "[sp0]"
        for k in range(1, len(parti)):
            self.filtri.append(f"{unita}[sp{k}]acrossfade=d=0.6[sx{k}]")
            unita = f"[sx{k}]"
        lunghezza = sum(b - a for a, b in parti) - 0.6 * (len(parti) - 1)
        self.filtri.append(
            f"{unita}afade=t=in:d=0.6,afade=t=out:st={lunghezza - 2.2:.2f}:d=2.2,{MUSICA},"
            f"aresample=44100,adelay={int(self.t * 1000)}:all=1[masong]")
        self.musica.append("[masong]")
        fattore = lunghezza / (self.durata_clip * len(s["clip"]))
        for nome in s["clip"]:
            i = self.clip(nome)
            self.filtri.append(f"[{i}:v]setpts=(PTS-STARTPTS)*{fattore:.4f},{self.ritaglio(nome)}{self.formato}[v{i}]")
            self.video.append(f"[v{i}]")
        self.pausa_sottofondo = (self.t, self.t + lunghezza)
        self.segna("canzone", lunghezza)

    def chiudi(self):
        t, inizio = self.t, self.inizio_storia
        self.filtri.append("".join(self.voci) + f"amix=inputs={len(self.voci)}:normalize=0[vx]")
        suoni = ["[base]", *self.musica, "[vx]"]
        if "sottofondo" in self.spec:   # si abbassa da solo quando qualcuno parla e tace durante la canzone
            muto = getattr(self, "pausa_sottofondo", (-9, -9))
            attacco = max(0, inizio - 1.5)
            i = self.ingresso(self.serie / self.spec["sottofondo"], "-stream_loop", "-1")
            self.filtri[-1] = self.filtri[-1].replace("[vx]", ",asplit[vx][vx2]")
            self.filtri += [
                f"[{i}:a]{STEREO},atrim=0:{t - attacco},afade=t=in:d=2.5,adelay={int(attacco * 1000)}:all=1,"
                f"volume='if(between(t,{muto[0] - 1},{muto[1] + 1}),0,0.06)':eval=frame[bedraw]",
                "[bedraw][vx2]sidechaincompress=threshold=0.02:ratio=6:attack=50:release=600[bed]"]
            suoni.append("[bed]")
        self.filtri += [
            # Il silenzio lungo quanto l'episodio tiene il tempo: amix parte dall'orologio del primo ingresso.
            f"anullsrc=r=44100:cl=stereo,atrim=0:{t:.3f}[base]",
            "".join(suoni) + f"amix=inputs={len(suoni)}:normalize=0:duration=first,"
            f"afade=t=out:st={t - 1.5:.2f}:d=1.5[a]",
            "".join(self.video) + f"concat=n={len(self.video)}:v=1:a=0,fade=t=out:st={t - 1.2:.2f}:d=1.2[v]"]

    def comando(self, uscita):
        if "sigla" in self.spec:
            self.sigla()
        for s in self.spec["sequenza"]:
            getattr(self, s["tipo"])(s)
        self.chiudi()
        return ["ffmpeg", "-nostdin", "-v", "error", "-y", *self.ingressi, "-filter_complex", ";".join(self.filtri),
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast",
                "-c:a", "aac", "-b:a", "160k", "-r", "24", "-movflags", "+faststart", str(uscita)]


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("montaggio")
    p.add_argument("--uscita", default="episodio.mp4")
    p.add_argument("--solo-comando", action="store_true")
    args = p.parse_args()
    spec = json.loads(Path(args.montaggio).read_text(encoding="utf-8"))
    episodio = Path(args.montaggio).resolve().parent
    m = Montaggio(spec, episodio, episodio.parent.parent)
    comando = m.comando(args.uscita)
    for nome, a, b in m.segmenti:
        print(f"{a:7.2f} {b:7.2f}  {nome}")
    if args.solo_comando:
        print(json.dumps(comando, ensure_ascii=False))
        return
    subprocess.check_call(comando)
    print(args.uscita, f"{durata(args.uscita):.1f} s")


if __name__ == "__main__":
    main()
