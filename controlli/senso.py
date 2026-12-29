"""Livello 3: la storia ha senso? Claude la rilegge e cerca contraddizioni."""
from .modello import Segnalazione

ISTRUZIONI = """Sei il revisore di una serie animata. Il pubblico: {pubblico}. Ricevi un episodio già scritto: \
per ogni clip chi parla, la battuta, chi è in scena e lo stato degli oggetti. Le parole sono già state \
confrontate con la registrazione, quindi non cercare refusi.

Rileggi la storia dall'inizio alla fine e confronta ogni frase, canzone compresa, con quello che si vede e si \
sente prima e dopo. Segnala solo ciò che uno spettatore attento noterebbe come falso: ordine dei turni, quantità, \
chi ha fatto che cosa, a chi ci si rivolge, stato e posizione degli oggetti.

Non segnalare gusti, stile, grammatica, scelte educative, esagerazioni scherzose chiaramente volute o \
informazioni semplicemente non dette. Se la storia è coerente, restituisci un elenco vuoto.

Per ogni problema indica in "clip" la clip con la frase da correggere e in "clip_collegata" quella che la \
contraddice (la stessa, se la contraddizione è interna)."""


def istruzioni(regole):
    return ISTRUZIONI.replace("{pubblico}", (regole or {}).get("pubblico", "tutti"))


def testo(episodio):
    righe = [f"Titolo: {episodio['titolo']}", f"Ambiente: {episodio['ambiente']}", ""]
    for c in episodio["clip"]:
        oggetti = "; ".join(f"{o}: {s}" for o, s in c.get("oggetti", {}).items())
        righe.append(f"{c['id']} | {c['chi']}: {c['battuta']} | in scena: {', '.join(c['in_scena'])} | "
                     f"azione: {c.get('azione', '-')} | {oggetti}")
    return "\n".join(righe)


def controlla(episodio, regole=None, client=None):
    from .claude import chiedi
    problemi, consumo = chiedi(istruzioni(regole), testo(episodio), client)
    trovate = [Segnalazione("senso", p.tipo, p.clip, p.spiegazione, p.clip_collegata) for p in problemi]
    return trovate, consumo
