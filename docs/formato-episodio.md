# I file di una serie

```
progetti/<serie>/
  PROGETTO.md            scheda della serie, la leggono gli agenti
  regole.json            limiti e valori, li applica il codice
  id.json                voci e riferimenti tuoi, escluso da Git
  episodi/ep01/
    episodio.json        copione e scheda di continuità
    montaggio.json       ordine e tagli del video
    clip/  audio/        file generati, esclusi da Git
  valutazioni/casi/      errori di prova con la risposta attesa
```

## regole.json

Se un valore manca, la regola che lo usa non si applica.

| Valore | Regola |
|---|---|
| `saluto_finale` | L'ultima battuta deve essere questa, parola per parola |
| `durata_massima_battuta` | Una voce più lunga della clip viene fermata |
| `narratore` | Solo lui può parlare fuori campo |
| `rumori_vietati` | Il narratore non dice i rumori: si usano suoni veri |
| `parole_vietate` | Parole che non devono comparire in nessuna battuta |
| `sempre_in_scena` | Personaggi presenti in ogni clip |
| `costi`, `tetto_crediti` | Il conto dell'episodio non può superare il tetto. Lo stesso tetto blocca le [generazioni](crediti.md) |
| `soglia_conferma` | Una generazione che costa di più chiede conferma a una persona |
| `pubblico`, `tratti_fissi` | Li legge Claude nei controlli di senso e immagini |

Sono sempre attive tre regole: ogni battuta ha l'emozione tra parentesi quadre, nessuna clip è un'immagine ferma, un oggetto cambia stato solo se un evento lo spiega.

## episodio.json

`titolo`, `ambiente`, `crediti` (`immagini`, `canzoni`, `rifacimenti`) e l'elenco `clip`. Ogni clip ha:

| Campo | Significato |
|---|---|
| `id` | Scena e numero, per esempio `S2_3` |
| `tipo` | `parlata`, `narratore`, `canzone` o `fuori_campo` |
| `chi` | Chi parla. Per la canzone sempre `Canzone` |
| `battuta` | Testo con l'emozione: `[triste] E se non spunta più?` |
| `video` | `nuova` (si paga), `riuso` o `ferma` |
| `in_scena`, `azione` | Chi si vede e che cosa succede |
| `oggetti` | Stato di ogni oggetto in quella clip |
| `eventi` | Perché un oggetto ha cambiato stato |
| `durata_voce`, `trascrizione` | Li scrive `strumenti/voce.py` |

## montaggio.json

`titolo`, `durata_clip` in secondi, `parlato` (secondi della prima e dell'ultima parola di ogni clip) e `sequenza`, con tre tipi di passaggio:

- `parlata`: `clip`. Il taglio lo decide `parlato`.
- `narratore`: `clip` da rallentare, `rallenta`, file `voce`, `attacco` in secondi e, se vuoi, `titolo`.
- `canzone`: `file`, `parti` da tenere e `clip` che scorrono sotto.

Facoltativi: `sigla`, `sottofondo` e `font` (percorsi dalla cartella della serie), `formato`, `colore_titolo`, `ritagli`, `voci_sostituite`.
