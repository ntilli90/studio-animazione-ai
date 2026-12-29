---
name: strumenti-esterni
description: Use when generating images or clips with Leonardo.Ai, recording or checking voices with ElevenLabs, editing with FFmpeg or preparing a YouTube upload for a series in progetti/.
---

# Usare i servizi esterni

Ogni persona usa i propri account. Il server `crediti` tiene i conti e un hook blocca le generazioni Leonardo oltre il tetto o il saldo ([come funziona](../../../docs/crediti.md)). Se un servizio non è collegato, indica `docs/installazione.md` e continua con quello che si può fare senza.

## Immagini e clip (Leonardo.Ai via MCP)

- Elenca i modelli disponibili, leggi lo schema del modello scelto e chiedi il costo prima di generare. Modelli e prezzi cambiano: scrivi quelli scelti in `PROGETTO.md`.
- Per primi i riferimenti dei personaggi, poi l'ambiente dell'episodio. Passali in ogni generazione successiva.
- Ogni prompt riporta la riga della scheda: chi è in scena, dove, stato di ogni oggetto, luce. Scrivi come gli oggetti stanno appesi o appoggiati.
- Clip parlate: usa un modello che accetta l'audio della battuta, così le labbra seguono la voce. Se una battuta è troppo corta per il modello, aggiungi silenzio in fondo.
- Salva le clip in `episodi/epNN/clip/<clip>.mp4`, per esempio `S2_2.mp4`.
- Ogni generazione segue tre passi: `get_generation_cost`, `prenota` con il codice «Preventivo ...» che compare accanto al costo, `generate` con gli stessi modello e parametri. Se il codice non compare, il blocco non è attivo: non generare e avvisa.
- Se gli strumenti del server `crediti` non ci sono, come nei thread cloud, usa gli stessi nomi dal terminale: `python crediti/comandi.py prenota --serie ... --episodio ... --tipo clip --clip S2_2 --preventivo ...`. `--help` elenca le operazioni.
- Dopo l'invio usa `get_generation` finché è pronta: così si registrano attesa e fallimenti.

Un altro generatore va bene se produce file mp4: cambia solo questa parte.

## Voci (ElevenLabs)

- `python strumenti/voce.py registra <episodio.json>` crea le voci mancanti, le trascrive e aggiorna `episodio.json`. Per una sola battuta aggiungi `--clip S2_2`. Consuma crediti.
- Per rifare una battuta cancella prima il suo file in `audio/`.
- `python strumenti/voce.py ascolta <file>` dà i secondi della prima e dell'ultima parola, da copiare in `parlato` di `montaggio.json`. Usalo sulla clip finita, non sulla voce da sola.
- Dopo le voci rilancia `python -m controlli`: ora controlla anche durata e parole.
- I personaggi senza voce in `id.json` vengono saltati. Per un saluto di gruppo registra le voci una per una e uniscile con FFmpeg.

## Canzone

Generala con il servizio scelto, salvala in `audio/`, trascrivila e confrontala con il testo del copione.

## Montaggio

- `python strumenti/monta_episodio.py <montaggio.json> --uscita episodio.mp4`. Il formato è in `docs/formato-episodio.md`.
- `python strumenti/crea_verticale.py` ricava gli Short da un episodio finito.
- Nei cicli con ffmpeg usa sempre `-nostdin`.

## Pubblicazione

- Il video si carica NON IN ELENCO e si pubblica solo dopo l'OK esplicito del titolare.
- Senza uno strumento collegato a YouTube, prepara titolo, descrizione, capitoli e miniatura: il titolare carica da YouTube Studio.
- Ricorda al titolare di dichiarare se il video è destinato ai bambini e di leggere le regole della piattaforma sui contenuti creati con l'AI.
