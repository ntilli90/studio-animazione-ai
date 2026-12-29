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
