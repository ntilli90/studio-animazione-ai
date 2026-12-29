# Crediti: blocco delle spese e monitoraggio

La cartella `crediti/` contiene quattro pezzi che leggono e scrivono lo stesso registro:

| Pezzo | Che cosa fa |
|---|---|
| `server.py`, server MCP | Dà agli agenti saldo, stime e prenotazioni |
| `comandi.py`, riga di comando | Le stesse operazioni, dove il server MCP non parte |
| `hook.py`, hook di Claude Code | Ferma una generazione Leonardo non coperta e registra quelle riuscite o fallite |
| `cruscotto.py` | Crea la pagina con costo, tempo, errori e rifacimenti |

## Come passa una generazione

```mermaid
flowchart LR
    A[get_generation_cost] -->|codice del preventivo| B[prenota]
    B -->|dentro tetto e saldo| C[generate]
    B -->|oltre| X[Rifiutata]
    C --> H{Hook}
    H -->|richiesta identica, prenotata, coperta| L[Leonardo]
    H -->|altrimenti| X
    L --> R[(Registro)]
    R --> D[Cruscotto]
```

- Il costo viene dal preventivo di Leonardo, non da una stima dell'agente. Se la richiesta chiede più immagini insieme, il costo si moltiplica.
- Ogni prenotazione vale per una sola generazione, con gli stessi modello e parametri, per 24 ore.
- Tetto e saldo si ricontrollano un attimo prima di generare.
- Un tentativo fallito resta nei conti. Se il saldo vero mostra che non è stato addebitato, si toglie con `chiarisci`.
- L'agente di Leonardo (`agent_send_message`) è sempre bloccato, perché non dice prima quanto spende.
- Registrare il saldo, alzare il tetto e togliere una spesa dai conti richiedono la conferma di una persona.

## Attivarlo

Servono `python` nel PATH con le librerie di `requirements.txt`, Claude Code 2.1.295 o più recente e un nome per il collegamento a Leonardo che contenga `leonardo`.

**Sul tuo computer.** Attiva l'ambiente Python, avvia `claude` dalla cartella del progetto, accetta la richiesta di fiducia e approva il server `crediti`. Senza la fiducia Claude Code ignora l'hook.

**Nei thread cloud di un progetto Claude.** Lì hook e server MCP dei repository [non vengono caricati](https://code.claude.com/docs/en/claude-projects#what-threads-pick-up-from-your-repositories). Comprimi il contenuto della cartella `crediti/` in uno zip e caricalo in [Plugin](https://claude.ai/customize/plugins), con **Add**, poi **Upload plugin**. Vale per i thread aperti dopo.

In quei thread gli hook del plugin partono, ma [gli strumenti MCP arrivano solo dai connettori](https://code.claude.com/docs/en/claude-projects#get-skills-plugins-connectors-and-tools-into-threads), quindi il server `crediti` non c'è. Gli agenti usano le stesse operazioni dal terminale:

```bash
python crediti/comandi.py stima --serie <serie> --episodio ep01 --clip 11
python crediti/comandi.py prenota --serie <serie> --episodio ep01 --tipo clip --clip S2_2 --preventivo <codice>
```

`registra_saldo`, `autorizza_extra` e `chiarisci --addebitata no` chiedono conferma anche da lì. Vanno lanciate da sole, con i valori scritti per esteso: senza l'hook il comando si rifiuta.

**Verifica, senza spendere.** Chiedi a Claude di chiamare `get_generation_cost`. Se accanto al costo compare un codice «Preventivo ...», l'hook è attivo. Se non compare, il blocco non c'è: non generare.

## Prima volta

1. In `progetti/<serie>/regole.json` imposta `tetto_crediti`, `costi` e, se vuoi, `soglia_conferma`: sopra quella cifra ogni generazione chiede conferma.
2. Leggi il saldo su Leonardo e dillo a Claude, che lo registra. Senza un saldo non si genera nulla.
3. Ripeti ogni tanto, e a ogni rinnovo: lo scostamento mostra le spese che nessuno ha segnato.

## Il registro

È una cartella di file `.jsonl` a cui si aggiungono righe. Ogni computer scrive nel proprio file. Sta in `registro/`, esclusa da Git, oppure nella cartella condivisa se lavori in un progetto Claude. Per spostarla usa la variabile d'ambiente `STUDIO_REGISTRO`.

## Il cruscotto

```bash
python crediti/cruscotto.py --serie <serie> --titolo "Nome della serie" --uscita cruscotto.html
```

Costi, tentativi falliti e attese si registrano da soli. Tempi delle fasi e difetti li segnano gli agenti con `segna_fase` e `segna_errore`: se se ne dimenticano, mancano.

## Che cosa non fa

- Non legge il saldo da Leonardo: dai suoi strumenti MCP non si vede.
- Protegge dagli errori, non da chi vuole aggirarlo: un agente che può modificare i file può cambiare anche tetto e registro.
- Non vede le generazioni fatte a mano sul sito e non copre altri servizi, come ElevenLabs.
- È stato provato con Claude Code vero e un Leonardo finto (`tests/leonardo_finto.py`). La prima generazione a pagamento va seguita da vicino.
