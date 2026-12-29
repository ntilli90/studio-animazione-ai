"""Controlla un episodio prima di spendere crediti.

Uso: python -m controlli progetti/<serie>/episodi/epNN/episodio.json [--senso | --mostra-domanda]
Esce con 0 se è tutto a posto, 1 se trova problemi, 2 se Claude non ha risposto.
"""
import argparse
import sys

from . import parole, regole, senso
from .modello import leggi, trova_regole


def main():
    if hasattr(sys.stdout, "reconfigure"):   # su Windows l'uscita non è sempre UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m controlli")
    p.add_argument("episodio")
    p.add_argument("--senso", action="store_true", help="aggiunge la rilettura di Claude tramite API (a pagamento)")
    p.add_argument("--mostra-domanda", action="store_true",
                   help="stampa la domanda del livello senso, da dare a Claude senza usare l'API")
    args = p.parse_args()
    ep, r = leggi(args.episodio), leggi(trova_regole(args.episodio))
    if args.mostra_domanda:
        print(senso.istruzioni(r), senso.testo(ep), sep="\n\n")
        return 0
    trovate = parole.controlla(ep, r) + regole.controlla(ep, r)
    errore = None
    if args.senso:
        from anthropic import AnthropicError
        from pydantic import ValidationError
        from .claude import RispostaNonUtilizzabile
        try:
            trovate += senso.controlla(ep, r)[0]
        except (AnthropicError, RispostaNonUtilizzabile, ValidationError) as e:
            errore = f"{type(e).__name__}: {e}"
    if "costi" in r:
        print(f"{ep['titolo']}: {regole.conta_crediti(ep, r)} crediti su {r.get('tetto_crediti', 'nessun tetto')}")
    for s in trovate:
        print(f"  ✗ {s.clip} [{s.livello}/{s.codice}] {s.messaggio}")
    if errore:
        print(f"  ! il livello senso NON è stato eseguito. {errore}", file=sys.stderr)
        return 2
    if not trovate:
        print("  ✓ nessun problema trovato")
    return 1 if trovate else 0


if __name__ == "__main__":
    sys.exit(main())
