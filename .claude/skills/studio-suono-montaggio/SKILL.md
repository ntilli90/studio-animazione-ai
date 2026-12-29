---
name: studio-suono-montaggio
description: Use when recording voices, songs and sounds, editing, checking quality or preparing the delivery of an episode for any series in progetti/.
---

# Suono, montaggio e controllo qualità

Le voci si registrano prima di animare: la durata decide se la battuta entra nella clip. Per i comandi usa la skill `strumenti-esterni`.

## 1. Voci

- Una voce diversa e riconoscibile per personaggio, scelta con il titolare ascoltando la stessa battuta.
- L'emozione arriva dalle parentesi quadre del copione.
- Dopo la registrazione rilancia `python -m controlli`: segnala parole saltate e battute troppo lunghe.
- Saluto di gruppo: una voce a volume pieno, le altre a circa metà volume e leggermente sfasate, così si capisce ancora ogni parola.

## 2. Musica e rumori

- Canzone tra 20 e 40 secondi, testo verificato con la trascrizione.
- Rumori veri. Un sottofondo continuo, che si abbassa quando qualcuno parla: lo fa già `monta_episodio.py`.

## 3. Montaggio

- Clip parlate con il loro audio originale, così le labbra restano a tempo.
- I tempi in `parlato` vengono dalla trascrizione della clip finita. Lo script lascia un po' d'aria prima e dopo.
- Tagli netti. Nessun fermo immagine. La musica non si interrompe.
- `--solo-comando` mostra la scaletta senza montare: usalo per controllare i tempi.

## 4. Controllo qualità

```bash
ffmpeg -nostdin -i episodio.mp4 -vf freezedetect=n=-60dB:d=1 -an -f null -      # fermi immagine
ffmpeg -nostdin -i episodio.mp4 -af loudnorm=print_format=summary -f null -     # volume, circa -16 LUFS
ffmpeg -nostdin -i episodio.mp4 -vf "fps=1/3.5,scale=320:-1,tile=6x5" -frames:v 1 foglio.jpg
python strumenti/voce.py ascolta episodio.mp4
```

Confronta il foglio di fotogrammi con la scheda di continuità e la trascrizione completa con il copione. Le clip giuste una per una possono dire, insieme, una cosa falsa.

## 5. Consegna

- Anteprima con lezione, crediti spesi e rimasti, e la frase «Rispondi OK per pubblicare, KO per non pubblicare, oppure dimmi cosa cambiare».
- Il video si carica non in elenco. Si pubblica o si programma solo dopo l'OK.
- Mai cancellare qualcosa online senza chiedere.
