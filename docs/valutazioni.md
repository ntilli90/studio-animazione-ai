# Misurare i controlli

`python valutazioni/esegui.py` prova i controlli su episodi con errori noti e scrive i risultati in `progetti/<serie>/valutazioni/risultati/`. Per un'altra serie aggiungi `--progetto <serie>`.

## Aggiungere un caso

Quando un errore ti sfugge, crea `progetti/<serie>/valutazioni/casi/NN_nome.json`:

```json
{
  "id": "nome-sbagliato",
  "origine": "vero",
  "partenza": "ep01",
  "modifiche": [{"clip": "S3_2", "imposta": {"battuta": "[calma] Piano, Foglia! Un goccio basta."}}],
  "attesi": [{"livello": "senso", "clip": ["S3_2"]}],
  "nota": "L'annaffiatoio lo tiene Bullone."
}
```

- `partenza` è un episodio corretto, `modifiche` introduce l'errore.
- `origine` è `vero`, `costruito` oppure `controllo` per un episodio giusto, che ha `attesi` vuoto.
- Per parole e regole aggiungi `codice`, per esempio `durata`.
- Claude non vede mai la nota né la risposta attesa.

Aggiungi anche un caso giusto che gli somiglia, per scoprire se il controllo segnala troppo.

## Immagini

Metti i fotogrammi in `valutazioni/immagini/` e i casi in `valutazioni/casi_immagini.json`, un elenco di `id`, `origine`, `clip`, `scheda` (che cosa si deve vedere), `file` e `problema` (tipi di errore accettati, vuoto se l'immagine è giusta).

## Con Claude

`python valutazioni/esegui.py --claude --ripetizioni 3` misura anche senso e immagini. Serve l'accesso all'API, a pagamento. Ripeti più volte: la risposta può cambiare.

## Migliorare un controllo senza ingannarsi

Se provi una modifica sugli stessi casi che hai usato per scriverla, il risultato sembra migliore di quello che è. Per il controllo di senso conviene procedere così:

1. **Casi noti.** Migliora le istruzioni in `controlli/senso.py` guardando gli errori che ti sono sfuggiti.
2. **Casi tenuti da parte.** Falli scrivere a un'altra persona o a un agente separato, con anche copioni giusti che sembrano sbagliati.
3. **Blocca.** Salva con un commit istruzioni e casi prima di vedere qualsiasi risposta.
4. **Misura più volte** la versione vecchia e quella nuova sugli stessi copioni, e controlla che il motivo della segnalazione sia quello giusto.
5. **Scrivi anche ciò che non migliora.** Se la versione vecchia trova già tutto, i casi sono troppo facili e non dimostrano nulla.

Senza accesso all'API puoi far leggere i copioni ad agenti Claude Code che vedono solo istruzioni e testo, salvare le risposte in un file e valutarle con `--risposte FILE`:

```json
{
  "raccolta": "Come e quando sono state raccolte",
  "risposte": {
    "nome-sbagliato": [
      {"clip": "S3_2", "clip_collegata": "S3_1", "tipo": "persona", "spiegazione": "L'annaffiatoio lo tiene Bullone."}
    ]
  }
}
```

Un file contiene una passata: per ripetere la prova usa un file per ogni passata.
