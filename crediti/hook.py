"""Hook di Claude Code: ferma una generazione Leonardo che non è prevista, prenotata o coperta.

Prima (PreToolUse)   nega se mancano preventivo o prenotazione, o se si superano tetto o saldo.
Dopo  (PostToolUse)  registra preventivo, costo addebitato, tempi e fallimenti.
Se questo programma non parte o si interrompe, "onFailure": "block" ferma comunque la generazione.
"""
import argparse
import json
import shlex
import sys
from pathlib import Path

import comandi
import registro

COMANDI = Path(__file__).resolve().parent / "comandi.py"


def richiesta_di(ingresso):
    r = ingresso.get("request", {})
    if isinstance(r, str):
        r = json.loads(r)
    return r


def leggi_risposta(risposta):
    """La risposta MCP arriva come testo, blocchi di contenuto o dizionario: cerca il JSON che c'è dentro."""
    if isinstance(risposta, str):
        try:
            return leggi_risposta(json.loads(risposta))
        except ValueError:
            return {}
    if isinstance(risposta, list):
        for blocco in risposta:
            trovato = leggi_risposta(blocco.get("text", "") if isinstance(blocco, dict) else blocco)
            if trovato:
                return trovato
        return {}
    if isinstance(risposta, dict):
        for chiave in ("structuredContent", "content", "result"):
            if risposta.get(chiave):
                return leggi_risposta(risposta[chiave])
        return risposta
    return {}


def cerca_costo(dati):
    """Il costo addebitato, qualunque sia il nome del campo (cost, creditCost, cost.amount...)."""
    if not isinstance(dati, dict):
        return None
    for chiave, valore in dati.items():
        if "cost" in chiave.lower() or chiave.lower() in ("amount", "credits"):
            if isinstance(valore, (int, float)) and not isinstance(valore, bool):
                return valore
            if isinstance(valore, str):
                try:
                    return float(valore)
                except ValueError:
                    continue
        if isinstance(valore, dict) and (trovato := cerca_costo(valore)) is not None:
            return trovato
    return None


def decisione(tipo, motivo):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": tipo,
                                   "permissionDecisionReason": motivo}}


def domanda(nome, dati):
    """Che cosa sta per cambiare, con le cifre, per chi deve dire sì o no."""
    crediti = dati.get("crediti")
    crediti = f"{crediti:g}" if isinstance(crediti, float) else crediti
    if nome == "registra_saldo":
        testo = f"Registra {crediti} crediti come saldo vero di Leonardo" + \
                (", dopo il rinnovo del piano." if dati.get("rinnovo") else ".")
    elif nome == "autorizza_extra":
        testo = (f"Alza di {crediti} crediti il tetto di {dati.get('serie')} {dati.get('episodio')}. "
                 f"Motivo: {dati.get('motivo')}.")
    else:
        testo = f"Toglie dai conti la voce {dati.get('voce')}, come non addebitata."
    return decisione("ask", testo + " Conferma solo se l'hai deciso tu.")


def prima_del_terminale(comando):
    """comandi.py lanciato dal terminale: le operazioni da confermare passano solo se scritte da sole e per esteso."""
    if "comandi.py" not in comando or not any(n in comando for n in ("registra_saldo", "autorizza_extra", "chiarisci")):
        return None
    da_solo = decisione("deny", "BLOCCATO: lancia questo comando da solo, su una riga, senza cd, variabili, pipe o altri "
                                f"comandi: python {COMANDI} <operazione> --campo valore")
    try:
        parti = shlex.split(comando)
    except ValueError:
        return da_solo
    if parti and Path(parti[0]).name in ("python", "python3"):
        parti = parti[1:]
    if any(c in comando for c in ";&|<>$`\n") or not parti or Path(parti[0]).name != "comandi.py":
        return da_solo
    try:
        dati = vars(comandi.lettore(errori_in_uscita=False).parse_args(parti[1:]))
    except (argparse.ArgumentError, SystemExit):
        return None      # comando sbagliato o --help: comandi.py spiega l'errore e non scrive nulla
    nome = dati.pop("operazione")
    if not comandi.va_confermata(nome, dati):
        return None
    registro.prepara_conferma(parti[1:])
    return domanda(nome, dati)


def prima(strumento, dati):
    if strumento == "Bash":
        return prima_del_terminale(dati["tool_input"].get("command", ""))
    if strumento == "agent_send_message":
        return decisione("deny", "BLOCCATO: l'agente di Leonardo spende senza dire prima quanto. Usa generate, "
                                 "dopo get_generation_cost e prenota.")
    if comandi.va_confermata(strumento, dati["tool_input"]):
        return domanda(strumento, dati["tool_input"])
    if strumento == "generate":
        try:
            voce, conferma = registro.avvia(richiesta_di(dati["tool_input"]), dati.get("tool_use_id", ""))
        except registro.Rifiuto as no:
            return decisione("deny", str(no))
        if conferma:
            return decisione("ask", f"Questa generazione costa {voce.costo:g} crediti, oltre la soglia di conferma.")
    return None      # nessuna obiezione: vale il normale flusso dei permessi


def dopo(strumento, dati):
    ingresso, risposta = dati["tool_input"], leggi_risposta(dati.get("tool_response"))
    fallito = dati["hook_event_name"] == "PostToolUseFailure"
    if strumento == "get_generation_cost" and not fallito and "costPerGeneration" in risposta:
        p = registro.registra_preventivo(richiesta_di(ingresso), risposta["costPerGeneration"])
        return (f"Preventivo {p['impronta']}: {p['costo']:g} crediti. Per generare, usa prenota con questo codice, poi "
                "generate con gli stessi model e parameters. Se fra gli strumenti non c'è prenota, dal terminale: "
                f"python {COMANDI} prenota --serie <serie> --episodio <epNN> --tipo <tipo> --clip <clip> "
                f"--preventivo {p['impronta']}")
    if strumento == "generate":
        generazione = risposta.get("generationId") or risposta.get("id") or ""
        errore = ""
        if fallito or not generazione:
            errore = str(dati.get("error") or dati.get("tool_response") or "nessuna risposta")
        fatto = registro.concludi(richiesta_di(ingresso), dati.get("tool_use_id", ""), cerca_costo(risposta), generazione, errore)
        if fatto and errore:
            return ("Tentativo fallito, contato come addebitato finché il saldo vero non dice il contrario. Prima di "
                    "riprovare serve una nuova prenotazione.")
        if fatto:
            return f"Registrati {fatto['costo']:g} crediti. Saldo stimato: {registro.stato().saldo:g}." \
                if registro.stato().saldo is not None else f"Registrati {fatto['costo']:g} crediti."
    if strumento == "get_generation" and risposta.get("status") in ("COMPLETE", "FAILED"):
        perche = risposta.get("failureReason") or ""
        registro.registra_esito(ingresso.get("generationId", ""), risposta["status"] == "COMPLETE",
                                perche if isinstance(perche, str) else json.dumps(perche, ensure_ascii=False))
    return None


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    dati = json.load(sys.stdin)
    strumento = dati["tool_name"].rsplit("__", 1)[-1]
    if dati["hook_event_name"] == "PreToolUse":
        uscita = prima(strumento, dati)
    else:
        testo = dopo(strumento, dati)
        uscita = testo and {"hookSpecificOutput": {"hookEventName": dati["hook_event_name"], "additionalContext": testo}}
    if uscita:
        print(json.dumps(uscita, ensure_ascii=False))


if __name__ == "__main__":
    main()
