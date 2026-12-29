"""Hook di Claude Code: ferma una generazione Leonardo che non è prevista, prenotata o coperta.

Prima (PreToolUse)   nega se mancano preventivo o prenotazione, o se si superano tetto o saldo.
Dopo  (PostToolUse)  registra preventivo, costo addebitato, tempi e fallimenti.
Se questo programma non parte o si interrompe, "onFailure": "block" ferma comunque la generazione.
"""
import json
import sys

import registro

DA_CONFERMARE = {
    "registra_saldo": "Cambia il saldo su cui si basa il blocco delle spese.",
    "autorizza_extra": "Alza il tetto di spesa di un episodio.",
    "chiarisci": "Può togliere una spesa dai conti.",
}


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


def prima(strumento, dati):
    if strumento == "agent_send_message":
        return decisione("deny", "BLOCCATO: l'agente di Leonardo spende senza dire prima quanto. Usa generate, "
                                 "dopo get_generation_cost e prenota.")
    if strumento in DA_CONFERMARE:
        if strumento == "chiarisci" and dati["tool_input"].get("addebitata"):
            return None
        return decisione("ask", DA_CONFERMARE[strumento] + " Conferma solo se l'hai deciso tu.")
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
                "generate con gli stessi model e parameters.")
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
