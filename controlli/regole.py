"""Livello 2: regole scritte in codice.

Una frase nelle istruzioni di un agente può essere dimenticata, un comando che esce con errore no.
Il codice è generico: personaggi, saluto, limiti e costi stanno in progetti/<serie>/regole.json.
Se una serie non dichiara un valore, la regola che lo usa non si applica.
"""
import re

from .modello import Segnalazione
from .parole import parole


def _s(codice, clip, messaggio):
    return Segnalazione("regole", codice, clip, messaggio)


def saluto(ep, r):
    ultima = ep["clip"][-1]
    if parole(ultima["battuta"]) != parole(r["saluto_finale"]):
        yield _s("saluto", ultima["id"], f"Il saluto finale deve essere «{r['saluto_finale']}»")


def emozione(ep, r):
    for c in ep["clip"]:
        if c["chi"] != "Canzone" and not re.match(r"\s*\[[^\]]+\]", c["battuta"]):
            yield _s("emozione", c["id"], "Manca l'emozione tra parentesi quadre per la voce")


def durata(ep, r):
    for c in ep["clip"]:
        if c["tipo"] == "parlata" and c.get("durata_voce", 0) > r["durata_massima_battuta"]:
            yield _s("durata", c["id"], f"La voce dura {c['durata_voce']:.1f} s, il massimo per una clip parlata "
                                        f"è {r['durata_massima_battuta']} s")


def labiale(ep, r):
    for c in ep["clip"]:
        if c["tipo"] == "fuori_campo" and c["chi"] != r["narratore"]:
            yield _s("labiale", c["id"], f"{c['chi']} parla fuori campo, senza labiale")


def immagine_ferma(ep, r):
    for c in ep["clip"]:
        if c.get("video") == "ferma":
            yield _s("immagine_ferma", c["id"], "La clip usa un'immagine ferma")


def rumori(ep, r):
    for c in ep["clip"]:
        detti = set(parole(c["battuta"])) & set(r["rumori_vietati"])
        if c["chi"] == r["narratore"] and detti:
            yield _s("rumori", c["id"], f"Il narratore dice un rumore ({', '.join(sorted(detti))}): usa il suono vero")


def parole_vietate(ep, r):
    for c in ep["clip"]:
        trovate = set(parole(c["battuta"])) & set(r["parole_vietate"])
        if trovate:
            yield _s("parole_vietate", c["id"], f"Parola non ammessa: {', '.join(sorted(trovate))}")


def personaggi(ep, r):
    for c in ep["clip"]:
        mancano = [p for p in r["sempre_in_scena"] if p not in c["in_scena"]]
        if mancano:
            yield _s("personaggi", c["id"], f"Non sono in scena: {', '.join(mancano)}")


def continuita(ep, r):
    """Un oggetto cambia stato solo dove la scheda dichiara un evento."""
    precedente = {}
    for c in ep["clip"]:
        for oggetto, stato in c.get("oggetti", {}).items():
            prima = precedente.get(oggetto, stato)
            if stato != prima and oggetto not in c.get("eventi", {}):
                yield _s("continuita", c["id"], f"{oggetto}: da «{prima}» a «{stato}» senza un evento che lo spieghi")
            precedente[oggetto] = stato


def conta_crediti(ep, r):
    costi, cr = r["costi"], ep["crediti"]
    nuove = sum(c.get("video") == "nuova" for c in ep["clip"])
    return (nuove * costi["clip"] + cr["immagini"] * costi["immagine"] + cr["canzoni"] * costi["canzone"]
            + cr.get("rifacimenti", 0))


def crediti(ep, r):
    totale = conta_crediti(ep, r)
    if totale > r["tetto_crediti"]:
        yield _s("crediti", "episodio", f"Servono {totale} crediti, il tetto è {r['tetto_crediti']}")


# Regola e valori di regole.json che le servono.
REGOLE = [
    (saluto, ["saluto_finale"]), (emozione, []), (durata, ["durata_massima_battuta"]), (labiale, ["narratore"]),
    (immagine_ferma, []), (rumori, ["narratore", "rumori_vietati"]), (parole_vietate, ["parole_vietate"]),
    (personaggi, ["sempre_in_scena"]), (continuita, []), (crediti, ["costi", "tetto_crediti"]),
]


def controlla(episodio, regole):
    return [s for regola, valori in REGOLE if all(v in regole for v in valori) for s in regola(episodio, regole)]
