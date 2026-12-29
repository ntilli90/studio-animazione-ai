"""Registro delle spese: una sola fonte per saldo, tetto per episodio e monitoraggio.

Il registro è una cartella di file .jsonl a cui si aggiungono righe, mai modificate. Ogni computer scrive
nel proprio file, così due sessioni sulla stessa cartella condivisa non si sovrascrivono. Lo stato si
ricava ogni volta rileggendo gli eventi. Usa solo la libreria standard, perché deve partire anche dentro l'hook.
"""
import contextlib
import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

QUI = Path(__file__).resolve().parent
CARTELLA_CONDIVISA = Path("/mnt/project-files")   # c'è solo nei thread cloud di un progetto Claude
VALIDITA = timedelta(hours=24)
TIPI = ("immagine", "clip", "canzone", "altro")
FASI = ("copione", "voci", "immagini", "clip", "montaggio", "revisione", "pubblicazione")
DOVE = ("copione", "voce", "immagine", "clip", "canzone", "montaggio", "servizio")
TROVATO_DA = ("controllo", "agente", "persona")
IMPEGNA = {"prenotata", "avviata", "spesa", "fallita"}    # contano nel tetto dell'episodio
ADDEBITATE = {"avviata", "spesa", "fallita"}              # si tolgono dal saldo


class Rifiuto(Exception):
    """Una richiesta che il registro non accetta. Il messaggio dice che cosa fare."""


def adesso():
    return datetime.now(timezone.utc)


def _basi():
    """Le cartelle in cui può trovarsi progetti/<serie>/: anche un livello sotto, se la sessione ha più repository."""
    viste = []
    for base in (os.environ.get("CLAUDE_PROJECT_DIR"), QUI.parent, Path.cwd()):
        if not base or not Path(base).is_dir():
            continue
        base = Path(base).resolve()
        figlie = sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith("."))
        viste += [p for p in (base, *figlie) if p not in viste]
    return viste


def cartella_registro():
    if os.environ.get("STUDIO_REGISTRO"):
        return Path(os.environ["STUDIO_REGISTRO"])
    if CARTELLA_CONDIVISA.is_dir():
        return CARTELLA_CONDIVISA / "studio" / "registro"
    radice = next((b for b in _basi() if (b / "progetti").is_dir()), Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()))
    return radice / "registro"


def regole(serie):
    for base in _basi():
        file = base / "progetti" / serie / "regole.json"
        if file.is_file():
            r = json.loads(file.read_text(encoding="utf-8"))
            if not r.get("tetto_crediti"):
                raise Rifiuto(f"In {file} manca tetto_crediti: senza un tetto non si spende.")
            return r
    raise Rifiuto(f"Non trovo progetti/{serie}/regole.json, dove sta il tetto della serie «{serie}».")


def episodio_normale(nome):
    """ep4, EP04 ed episodio 4 sono lo stesso episodio, altrimenti ognuno avrebbe un tetto suo."""
    nome = str(nome).strip().lower()
    m = re.fullmatch(r"(?:ep|episodio)?[ _-]*0*(\d+)", nome)
    if m:
        return f"ep{int(m[1]):02d}"
    if re.fullmatch(r"altro-[a-z0-9-]+", nome):
        return nome
    raise Rifiuto(f"Episodio «{nome}» non valido: scrivi ep04, oppure altro-<nome> per un lavoro fuori dagli episodi.")


def _scelta(valore, ammessi, campo):
    if valore not in ammessi:
        raise Rifiuto(f"{campo} deve essere uno di: {', '.join(ammessi)}.")
    return valore


def _positivo(valore, campo="crediti"):
    if isinstance(valore, bool) or not isinstance(valore, (int, float)) or not 0 < valore < 1e9:
        raise Rifiuto(f"{campo} deve essere un numero maggiore di zero.")
    return valore


def impronta(richiesta):
    """Riconosce la stessa richiesta tra preventivo e generazione: modello e parametri identici."""
    base = {"model": richiesta.get("model"), "parameters": richiesta.get("parameters")}
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


# --- lettura e scrittura -------------------------------------------------------------------------

def _mio_file():
    """Un nome per computer, conservato fuori dal registro condiviso."""
    nota = Path.home() / ".studio-crediti-id"
    if not nota.is_file():
        with contextlib.suppress(FileExistsError), open(nota, "x", encoding="utf-8") as f:
            f.write(uuid.uuid4().hex[:8])
    return cartella_registro() / f"{nota.read_text(encoding='utf-8').strip()}.jsonl"


@contextlib.contextmanager
def blocco(attesa=20):
    """Un solo processo alla volta decide e scrive: due generazioni in parallelo non superano insieme il tetto."""
    nome = hashlib.sha256(str(cartella_registro()).encode()).hexdigest()[:12]
    file = Path.home() / f".studio-crediti-{nome}.lock"   # non in TMPDIR: hook e terminale possono averne due diversi
    fine = time.monotonic() + attesa
    while True:
        try:
            os.close(os.open(file, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            with contextlib.suppress(OSError):
                if time.time() - file.stat().st_mtime > 60:   # lasciato da un processo interrotto
                    file.unlink()
                    continue
            if time.monotonic() > fine:
                raise TimeoutError(f"Il registro è occupato: {file}") from None
            time.sleep(0.05)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            file.unlink()


def _file_conferma(argomenti):
    segno = hashlib.sha256(json.dumps([str(cartella_registro()), *argomenti]).encode()).hexdigest()[:16]
    return Path.home() / f".studio-crediti-ok-{segno}"


def prepara_conferma(argomenti):
    """L'hook la lascia quando chiede la conferma: vale una volta, solo per lo stesso identico comando."""
    _file_conferma(argomenti).touch()


def usa_conferma(argomenti):
    file = _file_conferma(argomenti)
    try:
        recente = time.time() - file.stat().st_mtime < VALIDITA.total_seconds()
        file.unlink()
    except FileNotFoundError:
        return False
    return recente


def scrivi(evento, **dati):
    riga = {"quando": adesso().isoformat(), "evento": evento, **{k: v for k, v in dati.items() if v not in (None, "")}}
    file = _mio_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file, "a", encoding="utf-8") as f:
        f.write(json.dumps(riga, ensure_ascii=False) + "\n")
    return riga


def eventi():
    """Tutti gli eventi in ordine di tempo. Una riga illeggibile ferma tutto: ignorarla vorrebbe dire perdere una spesa."""
    righe = []
    for file in sorted(cartella_registro().glob("*.jsonl")):
        for n, riga in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            if riga.strip():
                try:
                    e = json.loads(riga)
                    e["_t"] = datetime.fromisoformat(e["quando"])
                except (ValueError, KeyError) as errore:
                    raise ValueError(f"Riga {n} di {file} illeggibile: {errore}") from None
                righe.append(e)
    return sorted(righe, key=lambda e: e["_t"])


# --- stato ---------------------------------------------------------------------------------------

@dataclass
class Voce:
    id: str
    serie: str
    episodio: str
    tipo: str
    costo: float
    stato: str
    quando: datetime
    clip: str = ""
    modello: str = ""
    impronta: str = ""
    rifacimento: bool = False
    nota: str = ""
    chiamata: str = ""
    generazione: str = ""
    errore: str = ""
    secondi: float | None = None
    solo_giorno: bool = False


@dataclass
class Stato:
    voci: dict = field(default_factory=dict)
    preventivi: dict = field(default_factory=dict)
    extra: list = field(default_factory=list)
    fasi: list = field(default_factory=list)
    errori: list = field(default_factory=list)
    saldi: list = field(default_factory=list)

    @property
    def saldo(self):
        """Ultimo saldo vero meno quello che è stato avviato dopo. None se nessuno l'ha mai registrato."""
        if not self.saldi:
            return None
        ultimo = self.saldi[-1]
        return ultimo["crediti"] - sum(v.costo for v in self.voci.values()
                                       if v.stato in ADDEBITATE and v.quando > ultimo["_t"])

    @property
    def prenotati(self):
        return sum(v.costo for v in self.voci.values() if v.stato == "prenotata")

    def di(self, serie, episodio):
        return [v for v in self.voci.values() if (v.serie, v.episodio) == (serie, episodio)]

    def impegnati(self, serie, episodio):
        return sum(v.costo for v in self.di(serie, episodio) if v.stato in IMPEGNA)

    def tetto(self, serie, episodio, r):
        return r["tetto_crediti"] + sum(e["crediti"] for e in self.extra if (e["serie"], e["episodio"]) == (serie, episodio))


def stato(fino_a=None):
    s, per_generazione, ora = Stato(), {}, fino_a or adesso()
    for e in eventi():
        t, tipo = e["_t"], e["evento"]
        voce = s.voci.get(e.get("voce")) or per_generazione.get(e.get("generazione"))
        if tipo == "saldo":
            s.saldi.append(e)
        elif tipo == "preventivo":
            s.preventivi[e["impronta"]] = e
        elif tipo in ("prenotazione", "spesa_diretta"):
            nuovo = "prenotata" if tipo == "prenotazione" else e.get("stato", "spesa")
            campi = {k: e[k] for k in ("clip", "modello", "impronta", "rifacimento", "nota", "chiamata", "generazione",
                                       "errore", "secondi", "solo_giorno") if k in e}
            v = Voce(e["voce"], e["serie"], e["episodio"], e["tipo"], e["costo"], nuovo, t, **campi)
            s.voci[v.id] = v
            if v.generazione:
                per_generazione[v.generazione] = v
        elif tipo == "extra":
            s.extra.append(e)
        elif tipo == "fase":
            s.fasi.append(e)
        elif tipo == "errore":
            s.errori.append(e)
        elif voce is None:
            continue
        elif tipo == "avvio":
            voce.stato, voce.quando, voce.chiamata = "avviata", t, e.get("chiamata", "")
        elif tipo == "spesa":
            voce.stato, voce.costo, voce.generazione = "spesa", e["costo"], e.get("generazione", "")
            per_generazione[voce.generazione] = voce
        elif tipo == "fallita":
            voce.stato, voce.errore = "fallita", e.get("errore", "")
        elif tipo == "esito":
            voce.secondi = (t - voce.quando).total_seconds()
            if e["esito"] == "fallita":
                voce.stato, voce.errore = "fallita", e.get("errore", "")
        elif tipo == "chiarita":
            voce.stato, voce.nota = ("fallita" if e["addebitata"] else "rimborsata"), e.get("nota", "")
        elif tipo == "annullata":
            voce.stato = "annullata"
    for v in s.voci.values():
        if v.stato == "prenotata" and ora - v.quando > VALIDITA:
            v.stato = "scaduta"
    return s


def _controlla(s, serie, episodio, costo, gia_dentro=0):
    """Alza Rifiuto se la spesa supera il tetto o il saldo. gia_dentro: quanto di questo costo è già nei conti."""
    r = regole(serie)
    tetto, totale = s.tetto(serie, episodio, r), s.impegnati(serie, episodio) - gia_dentro + costo
    if totale > tetto:
        raise Rifiuto(f"BLOCCATO: {episodio} arriverebbe a {totale:g} crediti, il tetto è {tetto:g} "
                      f"({totale - tetto:g} in più). Taglia o riusa qualcosa, oppure chiedi al titolare se vuole "
                      f"autorizzare un extra e usa autorizza_extra solo dopo il suo sì.")
    if s.saldo is None:
        raise Rifiuto("BLOCCATO: nessun saldo registrato. Chiedi al titolare il saldo mostrato da Leonardo e usa registra_saldo.")
    liberi = s.saldo - s.prenotati + gia_dentro
    if costo > liberi:
        raise Rifiuto(f"BLOCCATO: servono {costo:g} crediti, ne restano {liberi:g} (saldo {s.saldo:g}, già prenotati "
                      f"{s.prenotati - gia_dentro:g}). Se il piano si è rinnovato, chiedi al titolare il saldo e usa registra_saldo.")
    return r


# --- operazioni ----------------------------------------------------------------------------------

def registra_preventivo(richiesta, costo):
    """Costo di UNA richiesta. Il preventivo di Leonardo non conta parameters.quantity, quindi si moltiplica qui."""
    quante = (richiesta.get("parameters") or {}).get("quantity") or 1
    with blocco():
        return scrivi("preventivo", impronta=impronta(richiesta), modello=richiesta.get("model"),
                      costo=_positivo(costo, "costo") * _positivo(quante, "quantity"))


def prenota(serie, episodio, tipo, preventivo, clip="", nota=""):
    episodio = episodio_normale(episodio)
    _scelta(tipo, TIPI, "tipo")
    with blocco():
        s = stato()
        p = s.preventivi.get(preventivo)
        if p is None or adesso() - p["_t"] > VALIDITA:
            raise Rifiuto("Preventivo assente o più vecchio di 24 ore: richiama get_generation_cost con gli stessi "
                          "model e parameters della generazione.")
        _controlla(s, serie, episodio, p["costo"])
        rifacimento = bool(clip) and any(v.clip == clip and v.tipo == tipo and v.stato in ("spesa", "avviata")
                                         for v in s.di(serie, episodio))
        voce = "V" + uuid.uuid4().hex[:8]
        scrivi("prenotazione", voce=voce, serie=serie, episodio=episodio, tipo=tipo, clip=clip, costo=p["costo"],
               modello=p.get("modello"), impronta=preventivo, rifacimento=rifacimento, nota=nota)
        return stato().voci[voce]


def avvia(richiesta, chiamata):
    """Chiamata dall'hook un attimo prima della generazione. Torna (voce, serve_conferma) o alza Rifiuto."""
    segno = impronta(richiesta)
    with blocco():
        s = stato()
        for v in s.voci.values():
            if chiamata and v.chiamata == chiamata:   # lo stesso hook installato due volte
                return v, v.costo > regole(v.serie).get("soglia_conferma", float("inf"))
        libere = [v for v in s.voci.values() if v.stato == "prenotata" and v.impronta == segno]
        if not libere:
            if segno in s.preventivi:
                raise Rifiuto(f"BLOCCATO: manca la prenotazione. Usa prenota con preventivo {segno}, serie, episodio, "
                              "tipo e clip, poi ripeti la generazione identica.")
            raise Rifiuto("BLOCCATO: costo sconosciuto. Chiama prima get_generation_cost con gli stessi model e "
                          "parameters, poi prenota, poi ripeti la generazione identica.")
        v = min(libere, key=lambda v: v.quando)
        r = _controlla(s, v.serie, v.episodio, v.costo, gia_dentro=v.costo)
        scrivi("avvio", voce=v.id, chiamata=chiamata)
        return v, v.costo > r.get("soglia_conferma", float("inf"))


def _di_chiamata(s, chiamata):
    return next((v for v in s.voci.values() if chiamata and v.chiamata == chiamata), None)


def concludi(richiesta, chiamata, costo=None, generazione="", errore=""):
    """Dopo la generazione. Un tentativo fallito resta nei conti finché il saldo vero non dice il contrario."""
    with blocco():
        s = stato()
        v = _di_chiamata(s, chiamata)
        if v is None:     # generata senza passare dal blocco: non si perde comunque
            p = s.preventivi.get(impronta(richiesta), {})
            return scrivi("spesa_diretta", voce="V" + uuid.uuid4().hex[:8], serie="non-assegnata",
                          episodio="altro-da-assegnare", tipo="altro", costo=costo or p.get("costo", 0), chiamata=chiamata,
                          modello=richiesta.get("model"), generazione=generazione, errore=errore,
                          stato="fallita" if errore else "spesa", nota="generata senza prenotazione")
        if v.stato != "avviata":
            return None
        if errore:
            return scrivi("fallita", voce=v.id, errore=errore[:300])
        return scrivi("spesa", voce=v.id, costo=v.costo if costo is None else costo, generazione=generazione)


def registra_esito(generazione, completa, errore=""):
    with blocco():
        v = next((v for v in stato().voci.values() if v.generazione == generazione), None)
        if v and v.stato == "spesa" and v.secondi is None:
            return scrivi("esito", generazione=generazione, esito="completa" if completa else "fallita", errore=errore[:300])


def annulla(voce):
    with blocco():
        v = _trova(voce)
        if v.stato != "prenotata":
            raise Rifiuto(f"{voce} è {v.stato}: si annullano solo le prenotazioni non ancora usate.")
        scrivi("annullata", voce=voce)


def _trova(voce):
    v = stato().voci.get(voce)
    if v is None:
        raise Rifiuto(f"Voce {voce} sconosciuta. Usa situazione per vedere quelle aperte.")
    return v


def chiarisci(voce, addebitata, nota=""):
    with blocco():
        v = _trova(voce)
        if v.stato not in ("avviata", "fallita"):
            raise Rifiuto(f"{voce} è {v.stato}: si chiariscono solo i tentativi falliti o rimasti senza risposta.")
        scrivi("chiarita", voce=voce, addebitata=bool(addebitata), nota=nota)


def registra_saldo(crediti, rinnovo=False, nota=""):
    """Saldo letto dal titolare su Leonardo. Torna lo scostamento: negativo se manca qualcosa dal registro."""
    if isinstance(crediti, bool) or not isinstance(crediti, (int, float)) or crediti < 0:
        raise Rifiuto("Il saldo deve essere un numero, zero compreso.")
    with blocco():
        prima = stato().saldo
        scarto = None if rinnovo or prima is None else crediti - prima
        scrivi("saldo", crediti=crediti, rinnovo=bool(rinnovo), scostamento=scarto, nota=nota)
        return scarto


def autorizza_extra(serie, episodio, crediti, motivo):
    episodio = episodio_normale(episodio)
    regole(serie)
    if not motivo:
        raise Rifiuto("Scrivi perché serve l'extra.")
    with blocco():
        scrivi("extra", serie=serie, episodio=episodio, crediti=_positivo(crediti), motivo=motivo)


def segna_errore(serie, episodio, dove, trovato_da, descrizione, clip=""):
    with blocco():
        scrivi("errore", serie=serie, episodio=episodio_normale(episodio), dove=_scelta(dove, DOVE, "dove"),
               trovato_da=_scelta(trovato_da, TROVATO_DA, "trovato_da"), descrizione=descrizione, clip=clip)


def segna_fase(serie, episodio, fase, momento):
    with blocco():
        scrivi("fase", serie=serie, episodio=episodio_normale(episodio), fase=_scelta(fase, FASI, "fase"),
               momento=_scelta(momento, ("inizio", "fine"), "momento"))


def stima(serie, episodio, clip=0, immagini=0, canzoni=0):
    """Quanto costa quello che manca, ai prezzi di regole.json, e se ci sta. Non prenota nulla."""
    episodio, r, s = episodio_normale(episodio), regole(serie), stato()
    if "costi" not in r:
        raise Rifiuto(f"In regole.json di «{serie}» mancano i costi.")
    if min(clip, immagini, canzoni) < 0:
        raise Rifiuto("Le quantità non possono essere negative.")
    c = r["costi"]
    costo = clip * c.get("clip", 0) + immagini * c.get("immagine", 0) + canzoni * c.get("canzone", 0)
    fatto, tetto = s.impegnati(serie, episodio), s.tetto(serie, episodio, r)
    liberi = None if s.saldo is None else s.saldo - s.prenotati
    return {"episodio": episodio, "gia_impegnati": fatto, "ancora_da_spendere": costo, "totale": fatto + costo,
            "tetto": tetto, "oltre_il_tetto": max(0, fatto + costo - tetto), "saldo_libero": liberi,
            "mancano_al_saldo": None if liberi is None else max(0, costo - liberi)}


def situazione(serie="", episodio=""):
    s = stato()
    episodio = episodio_normale(episodio) if episodio else ""
    gruppi = sorted({(v.serie, v.episodio) for v in s.voci.values() if v.stato in IMPEGNA})
    elenco = []
    for ser, ep in gruppi:
        if (serie and ser != serie) or (episodio and ep != episodio):
            continue
        try:
            tetto = s.tetto(ser, ep, regole(ser))
        except Rifiuto:
            tetto = None
        elenco.append({"serie": ser, "episodio": ep, "impegnati": s.impegnati(ser, ep), "tetto": tetto})
    aperte = [{"voce": v.id, "stato": v.stato, "serie": v.serie, "episodio": v.episodio, "clip": v.clip, "costo": v.costo,
               "errore": v.errore} for v in s.voci.values() if v.stato in ("prenotata", "avviata", "fallita")]
    return {"saldo_stimato": s.saldo, "prenotati": s.prenotati,
            "ultimo_saldo_vero": s.saldi[-1]["quando"][:10] if s.saldi else None,
            "episodi": elenco, "voci_aperte_o_fallite": aperte}
