"""Livello 1: la voce registrata dice le stesse parole del copione?

Non può accorgersi di un copione sbagliato:
se il copione dice una cosa falsa e la voce la ripete bene, per questo controllo è tutto giusto.
"""
import re
from difflib import SequenceMatcher

from .modello import Segnalazione


def parole(testo):
    senza_note = re.sub(r"\[.*?\]", " ", testo or "")
    return re.findall(r"\w+", senza_note.lower())


def controlla(episodio, regole=None):
    trovate = []
    for clip in episodio["clip"]:
        if "trascrizione" not in clip:
            continue
        attese, dette = parole(clip["battuta"]), parole(clip["trascrizione"])
        if attese == dette:
            continue
        diverse = [f"«{' '.join(attese[a:b])}» → «{' '.join(dette[c:d])}»"
                   for tipo, a, b, c, d in SequenceMatcher(None, attese, dette, autojunk=False).get_opcodes()
                   if tipo != "equal"]
        trovate.append(Segnalazione("parole", "trascrizione", clip["id"], "La voce non segue il copione: " + ", ".join(diverse)))
    return trovate
