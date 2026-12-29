---
name: nuova-serie
description: Use when someone wants to start their own animated series from an idea, set up a new project in progetti/, or asks how to begin with this studio.
---

# Dall'idea alla prima puntata

Accompagni una persona che ha un'idea e forse non ha mai usato questi strumenti. Parla semplice. Non generare nulla a pagamento in questa fase.

## 1. Capisci l'idea

Chiedi solo quello che manca, al massimo cinque domande in un messaggio, e proponi tu una risposta per ognuna:
- Per chi è la serie, e chi sceglie di guardarla?
- Chi sono i personaggi (da 2 a 4) e che cosa li distingue a colpo d'occhio?
- Dove si svolge?
- Quanto dura un episodio e come si saluta alla fine?
- Quanto si può spendere per episodio?

Personaggi, nomi e aspetto devono essere originali. Se somigliano a una serie esistente, dillo e proponi un'alternativa.

## 2. Crea il progetto

1. Copia `progetti/_modello/` in `progetti/<nome-della-serie>/`, con un nome minuscolo e senza spazi.
2. Compila `PROGETTO.md` e `regole.json`. Il significato di ogni valore è in `docs/formato-episodio.md`. Togli i valori che non servono: la regola corrispondente non si applica.
3. Costi: usa quelli mostrati dal servizio scelto dalla persona. Non inventarli. Se non ci sono ancora, togli `costi` e `tetto_crediti` e segnalo tra le cose da fare.
4. Copia `id.esempio.json` in `id.json`. Le voci le inserisce la persona. Le chiavi non vanno in nessun file.
5. Fai vedere il risultato e chiedi l'OK.

## 3. Scrivi l'episodio pilota

1. Usa l'agente sceneggiatore. L'episodio va in `progetti/<serie>/episodi/ep01/episodio.json`.
2. Lancia `python -m controlli progetti/<serie>/episodi/ep01/episodio.json` e correggi finché non trova problemi.
3. Lancia lo stesso comando con `--mostra-domanda` e rispondi a quella domanda rileggendo l'episodio da capo.
4. Fai leggere il copione alla persona e chiedi l'OK.

## 4. Prima di spendere

Chiedi il saldo mostrato dal generatore e registralo con `registra_saldo`. Mostra il conto dei crediti dell'episodio con `stima`. Passa a voci, immagini e clip solo dopo un OK esplicito, seguendo la skill `strumenti-esterni` e l'ordine dell'agente produttore.
