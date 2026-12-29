# Studio di animazione con agenti

Questo repository è uno studio: chi lo apre vuole creare una propria serie animata. Rispondi nella lingua della persona.

- Se qualcuno porta un'idea o chiede da dove si comincia, usa la skill `nuova-serie`.
- Ogni serie vive in `progetti/<serie>/`. `progetti/esempio/` serve da modello: non modificarlo per una serie nuova.
- Prima di spendere crediti l'episodio deve passare `python -m controlli <episodio.json>`.
- Le generazioni Leonardo passano da `get_generation_cost`, `prenota` e `generate`: vedi `docs/crediti.md`. Se vengono bloccate non cercare un'altra strada, chiedi.
- Mai spendere oltre il tetto, pubblicare o cancellare qualcosa online senza un OK esplicito.
- Le chiavi stanno nelle variabili d'ambiente. Non chiederle in chat e non scriverle nei file.
- Un errore nuovo diventa un caso di prova in `progetti/<serie>/valutazioni/casi/`.
