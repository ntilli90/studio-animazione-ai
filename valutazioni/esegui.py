"""Misura quanti errori trova ogni livello di controllo e quanti falsi allarmi dà.

Uso:
    python valutazioni/esegui.py                            parole e regole, gratis
    python valutazioni/esegui.py --progetto <serie>         usa i casi di un'altra serie
    python valutazioni/esegui.py --claude --ripetizioni 3   aggiunge senso e immagini (serve l'accesso all'API)
    python valutazioni/esegui.py --risposte FILE            valuta risposte già raccolte, senza nuove chiamate

I casi stanno in progetti/<serie>/valutazioni/. Scrive lì risultati/ultimo.json e ultimo.md. Esce con 1 se parole o regole
mancano un errore che devono trovare, o segnalano qualcosa che non c'è.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))

from controlli import immagini, parole, regole, senso  # noqa: E402
from controlli.modello import Segnalazione, applica, leggi  # noqa: E402

PREZZO = {"input": 4 / 1e6, "output": 20 / 1e6}   # dollari per token, claude-opus-5-6


def carica_casi(serie):
    for file in sorted((serie / "valutazioni" / "casi").glob("*.json")):
        caso = leggi(file)
        yield caso, applica(leggi(serie / "episodi" / caso["partenza"] / "episodio.json"), caso["modifiche"])


def carica_casi_immagini(serie):
    file = serie / "valutazioni" / "casi_immagini.json"
    return leggi(file) if file.is_file() else []


def corrisponde(segnalazione, atteso):
    return (segnalazione.livello == atteso["livello"] and segnalazione.clip in atteso["clip"]
            and segnalazione.codice == atteso.get("codice", segnalazione.codice)
            and segnalazione.clip_collegata in atteso.get("collegata", [segnalazione.clip_collegata]))


def valuta(caso, trovate, livello):
    """attesi e trovati contano gli errori che spettano a questo livello. extra: segnalazioni non attese."""
    attesi = [a for a in caso["attesi"] if a["livello"] == livello]
    return {
        "caso": caso["id"], "origine": caso["origine"], "livello": livello,
        "attesi": len(attesi), "trovati": sum(any(corrisponde(s, a) for s in trovate) for a in attesi),
        "extra": [s.dizionario() for s in trovate if not any(corrisponde(s, a) for a in attesi)],
        "segnalazioni": [s.dizionario() for s in trovate],
    }


def prova_claude(righe, errori, base, chiamata, controllo):
    """Un errore dell'API resta separato: non vale né «trovato» né «mancato»."""
    from anthropic import AnthropicError
    from controlli.claude import RispostaNonUtilizzabile
    from pydantic import ValidationError
    try:
        trovate, consumo = chiamata()
    except (AnthropicError, RispostaNonUtilizzabile, ValidationError) as e:
        errori.append({**base, "errore": f"{type(e).__name__}: {e}"})
        return
    righe.append({**controllo(trovate), **base, "consumo": consumo})


def da_risposte(risposte, casi, casi_immagini, righe):
    """Applica gli stessi criteri a risposte raccolte fuori dall'API, per esempio con agenti Claude Code."""
    testi = {c["id"]: c for c, _ in casi}
    foto = {c["id"]: c for c in casi_immagini}
    for nome, problemi in risposte["risposte"].items():
        livello = "immagini" if nome in foto else "senso"
        trovate = [Segnalazione(livello, p["tipo"], p["clip"], p["spiegazione"], p["clip_collegata"]) for p in problemi]
        righe.append(valuta_immagine(foto[nome], trovate) if nome in foto else valuta(testi[nome], trovate, "senso"))


def valuta_immagine(caso, trovate):
    ha_errore = bool(caso["problema"])
    giuste = [s for s in trovate if s.codice in caso["problema"]]
    return {"caso": caso["id"], "origine": caso["origine"], "livello": "immagini",
            "attesi": int(ha_errore), "trovati": int(ha_errore and bool(giuste)),
            "extra": [s.dizionario() for s in trovate if s not in giuste],
            "segnalazioni": [s.dizionario() for s in trovate]}


def riassunto(righe, casi):
    ha_errori = {c["id"]: bool(c["attesi"]) for c, _ in casi}
    out = {}
    for livello in ("parole", "regole", "senso", "immagini"):
        r = [x for x in righe if x["livello"] == livello]
        if not r:
            continue
        puliti = [x for x in r if x["origine"] == "controllo"]
        out[livello] = {"errori_da_trovare": sum(x["attesi"] for x in r), "trovati": sum(x["trovati"] for x in r),
                        "episodi_puliti": len(puliti), "falsi_allarmi": sum(bool(x["extra"]) for x in puliti)}
    out["copertura"] = {
        "casi_con_errore": sum(ha_errori.values()),
        "solo_parole": len({x["caso"] for x in righe if x["livello"] == "parole" and x["segnalazioni"] and ha_errori.get(x["caso"])}),
        "parole_e_regole": len({x["caso"] for x in righe if x["livello"] in ("parole", "regole") and x["segnalazioni"] and ha_errori.get(x["caso"])}),
    }
    return out


def tabella(ris):
    c = ris["riassunto"]["copertura"]
    n = c["casi_con_errore"]
    righe = [f"# Risultati del {ris['data']}", "",
             f"Su {n} copioni con almeno un errore, il solo confronto delle parole ne segnala **{c['solo_parole']}**. "
             f"Con le regole in codice diventano **{c['parole_e_regole']}**. Gli altri {n - c['parole_e_regole']} "
             "contengono errori di senso, che spettano a Claude (riga «senso»).", "",
             "| Livello | Errori che deve trovare | Trovati | Casi corretti | Falsi allarmi |", "|---|---|---|---|---|"]
    for livello in ("parole", "regole", "senso", "immagini"):
        r = ris["riassunto"].get(livello)
        righe.append(f"| {livello} | " + (f"{r['errori_da_trovare']} | {r['trovati']} | {r['episodi_puliti']} | "
                                          f"{r['falsi_allarmi']} |" if r else "non ancora misurato | - | - | - |"))
    if ris["raccolta"]:
        righe += ["", ris["raccolta"]]
    if ris["ripetizioni"]:
        righe += ["", f"Per senso e immagini i numeri sommano {ris['ripetizioni']} ripetizioni di ogni caso. "
                      f"Modello: {ris['modello']}. Costo: {ris['costo_dollari']:.2f} $. "
                      f"Chiamate non riuscite, escluse dai conteggi: {len(ris['errori'])}."]
    righe += ["", "## Caso per caso", "", "| Caso | Origine | Livello | Esito |", "|---|---|---|---|"]
    for x in ris["righe"]:
        if not x["attesi"] and not x["extra"] and x["origine"] != "controllo":
            continue
        if x["attesi"] > 1:
            esito = f"trovati {x['trovati']} su {x['attesi']}"
        else:
            esito = ("trovato" if x["trovati"] else "**mancato**") if x["attesi"] else "nessun problema"
        if x["extra"]:
            altro = f"{len(x['extra'])} segnalazione non attesa" if len(x["extra"]) == 1 else f"{len(x['extra'])} segnalazioni non attese"
            esito = f"{esito}, {altro}" if x["attesi"] else altro
        righe.append(f"| {x['caso']} | {x['origine']} | {x['livello']} | {esito} |")
    return "\n".join(righe) + "\n"


def main():
    if hasattr(sys.stdout, "reconfigure"):   # su Windows l'uscita non è sempre UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--progetto", default="esempio")
    p.add_argument("--claude", action="store_true")
    p.add_argument("--risposte", type=Path)
    p.add_argument("--ripetizioni", type=int, default=1)
    p.add_argument("--uscita", type=Path)
    args = p.parse_args()
    serie = RADICE / "progetti" / args.progetto
    r, casi, righe, errori = leggi(serie / "regole.json"), list(carica_casi(serie)), [], []
    casi_immagini = carica_casi_immagini(serie)
    if not casi:
        p.error(f"nessun caso in {serie / 'valutazioni' / 'casi'}")
    uscita = args.uscita or serie / "valutazioni" / "risultati"
    for caso, ep in casi:
        for livello, controllo in (("parole", parole), ("regole", regole)):
            righe.append(valuta(caso, controllo.controlla(ep, r), livello))
    bloccanti = [x for x in righe if x["trovati"] < x["attesi"] or x["extra"]]
    if args.claude:
        for giro in range(args.ripetizioni):
            for caso, ep in casi:
                if caso["attesi"] and not any(a["livello"] == "senso" for a in caso["attesi"]):
                    continue
                prova_claude(righe, errori, {"caso": caso["id"], "livello": "senso", "giro": giro},
                             lambda: senso.controlla(ep, r), lambda t: valuta(caso, t, "senso"))
            for caso in casi_immagini:
                file = [serie / "valutazioni" / "immagini" / f for f in caso["file"]]
                prova_claude(righe, errori, {"caso": caso["id"], "livello": "immagini", "giro": giro},
                             lambda: immagini.controlla(caso["clip"], caso["scheda"], file, r.get("tratti_fissi", {})),
                             lambda t: valuta_immagine(caso, t))
    raccolta = None
    if args.risposte:
        risposte = leggi(args.risposte)
        raccolta = risposte["raccolta"]
        da_risposte(risposte, casi, casi_immagini, righe)
    from controlli.claude import MODELLO
    costo = sum(x["consumo"][k] * PREZZO[k] for x in righe if "consumo" in x for k in PREZZO)
    ris = {"data": date.today().isoformat(), "modello": MODELLO if args.claude else None, "raccolta": raccolta,
           "ripetizioni": args.ripetizioni if args.claude else 0, "costo_dollari": round(costo, 4),
           "riassunto": riassunto(righe, casi), "righe": righe, "errori": errori}
    uscita.mkdir(parents=True, exist_ok=True)
    (uscita / "ultimo.json").write_text(json.dumps(ris, ensure_ascii=False, indent=1), encoding="utf-8")
    (uscita / "ultimo.md").write_text(tabella(ris), encoding="utf-8")
    print(tabella(ris))
    for e in errori:
        print("CHIAMATA NON RIUSCITA", e["livello"], e["caso"], e["errore"], file=sys.stderr)
    sys.exit(1 if bloccanti or errori else 0)


if __name__ == "__main__":
    main()
