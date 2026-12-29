"""Livello 3: la storia ha senso? Claude la rilegge e cerca contraddizioni."""
from .modello import Segnalazione

ISTRUZIONI = """Sei il revisore di una serie animata. Il pubblico: {pubblico}. Ricevi un episodio già scritto: \
per ogni clip chi parla, la battuta, chi è in scena, l'azione e lo stato degli oggetti. Le parole sono già state \
confrontate con la registrazione, quindi non cercare refusi.

Lavora in due passaggi.

PASSAGGIO 1, le verifiche. Percorri le clip in ordine, canzone compresa. Per ogni frase che afferma un fatto \
(chi, quanti, in che ordine, dove, quando, di chi, che cosa è successo o succederà) scrivi una verifica: \
l'affermazione con i nomi al posto di «io», «tu», «lui»; che cosa risulta dalle altre clip e dall'azione della \
stessa clip; l'esito. In particolare:
- Turni ed elenchi: scrivi la sequenza completa, nome per nome, e conta quante volte compare ognuno. Confrontala \
con chi partecipa e con le regole dette dai personaggi.
- Numeri: elenca gli elementi uno per uno e contali.
- Chi arriva, chiede di vedere o scopre qualcosa: controlla dove era e che cosa vedeva già nelle clip precedenti.
- Grazie, scuse, regali, prestiti, accuse: controlla chi ha fatto che cosa a chi, e di chi è l'oggetto.
- Oggetti, luogo, tempo, corpo dei personaggi: controlla lo stato prima, durante e dopo.

PASSAGGIO 2, i problemi. Riporta solo le verifiche con esito «falsa», cioè le frasi che uno spettatore attento \
noterebbe come false. Un tono scherzoso non basta a scusare una frase falsa: se nessuno la corregge e chi guarda \
imparerebbe una cosa sbagliata, è un problema.

Non sono problemi: gusti, stile, grammatica, scelte educative, modi di dire ed esagerazioni evidenti, informazioni \
non dette, scelte dei personaggi non spiegate ma possibili, cose che possono essere accadute tra una clip e l'altra. \
Prima di segnalare chiediti se esiste una lettura semplice in cui la frase è vera: se c'è, l'esito è «vera». \
Se la storia è coerente, l'elenco dei problemi è vuoto.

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
    from .claude import EsitoConVerifiche, chiedi
    problemi, consumo = chiedi(istruzioni(regole), testo(episodio), client, EsitoConVerifiche)
    trovate = [Segnalazione("senso", p.tipo, p.clip, p.spiegazione, p.clip_collegata) for p in problemi]
    return trovate, consumo
