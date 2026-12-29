# Architettura

```mermaid
flowchart TD
    T[Titolare] -->|idea, poi OK o KO| P[Produttore]
    P --> S[Sceneggiatore] --> E[(episodio.json)]
    E --> Q{Parole, regole, senso}
    Q -->|problemi| S
    Q -->|a posto| V[Suono: voci]
    V --> R[Regia: immagini e clip]
    V -.->|API| EL[ElevenLabs]
    R -.->|MCP| L[Generatore di immagini]
    R --> F{Fotogrammi}
    F -->|problemi| R
    F -->|a posto| M[Montaggio con FFmpeg]
    M --> O{OK del titolare}
    O -->|sì| Y[Pubblicazione]
    O --> K[Marketing: video verticali]
```

## Tre strati

| Strato | Dove | Cambia per ogni serie? |
|---|---|---|
| Metodo | `.claude/agents/` (ruoli), `.claude/skills/` (come si lavora in ogni reparto) | No |
| Contenuto | `progetti/<serie>/` | Sì |
| Controllo e montaggio | `controlli/`, `crediti/`, `strumenti/` | No |

## Decisioni

**Metodo separato dal contenuto.** Gli agenti non nominano mai una serie. Per cambiarla si cambia la scheda.

**Regole nel codice, non solo nelle istruzioni.** Una frase in un prompt può essere dimenticata, un comando che esce con errore no. Prezzo: l'episodio va scritto in un formato che il codice sa leggere.

**Il tetto di spesa è un blocco, non un consiglio.** Un [hook](crediti.md) ferma la generazione prima che parta e, se si rompe, la ferma comunque. Prezzo: tre passi invece di uno per ogni generazione.

**I tentativi falliti contano come spesi.** Finché il saldo vero non dice il contrario. Prezzo: a volte i conti sono più severi della realtà.

**Prima i controlli gratuiti.** Rileggere un copione costa molto meno che rifare una clip.

**Claude solo dove serve giudizio.** Contare i crediti spetta al codice. Capire che un personaggio ha detto una cosa falsa richiede di leggere la storia.

**Un errore tecnico non è un «tutto a posto».** Se la chiamata a Claude fallisce, il comando esce con un codice diverso e il caso resta fuori dai punteggi.

**Lo stato sta nei file.** Gli agenti non ricordano le sessioni passate. Prezzo: un file non aggiornato inganna tutti.

**Spendere e pubblicare richiedono una persona.** Prezzo: senza risposta, il lavoro aspetta.

**Chiavi fuori dal repository.** Stanno nelle variabili d'ambiente. `id.json` è escluso da Git.

## Limiti

- Il blocco delle spese vale per le generazioni Leonardo chieste a Claude Code. Non legge il saldo dal servizio e non vede quelle fatte a mano sul sito.
- La continuità si controlla sugli stati dichiarati. Se la scheda è sbagliata, solo la rilettura o una persona può accorgersene.
- Le regole trovano errori già conosciuti.
