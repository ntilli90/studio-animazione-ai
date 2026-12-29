---
name: studio-immagini-regia
description: Use when writing continuity sheets, designing characters and sets, or generating and checking images and clips for any series in progetti/.
---

# Immagini e regia

Si lavora dopo il copione approvato e dopo le voci. Per i comandi del generatore usa la skill `strumenti-esterni`.

## 1. Scheda di continuità

Scrivi `continuita.md` nella cartella dell'episodio prima di qualsiasi immagine. Una riga per clip:

| Clip | Immagine | Tipo | In scena | Stato di ogni oggetto | Audio |
|---|---|---|---|---|---|

Aggiungi in testa ambiente, luce e tratti fissi. In fondo il piano crediti, con **tutte** le clip nuove. Gli stati devono coincidere con quelli di `episodio.json`.

## 2. Riferimenti

1. Una volta per serie: un'immagine di riferimento per ogni personaggio e una di gruppo, approvate dal titolare.
2. Per ogni episodio: prima l'immagine dell'ambiente, poi le altre usando ambiente e personaggi come riferimento.
3. Annota gli identificativi in `id.json`, mai in un file che finisce su Git.

## 3. Prompt

- Riporta la riga della scheda: chi, dove, stato degli oggetti, luce.
- Ripeti ogni volta i tratti fissi. Il generatore non ricorda le immagini precedenti.
- Scrivi le quantità in modo esplicito («tre torri, una alta e due basse») e poi contale nel risultato.
- Per gli oggetti appesi scrivi dove sono legati («due corde legate allo stesso ramo»).

## 4. Regia

- Un'inquadratura e un ambiente per scena. Camera ferma o lentissima.
- Per dare continuità usa l'ultimo fotogramma di una clip come primo della successiva.
- Chi parla davanti, gli altri reagiscono con un movimento delicato.
- Il narratore va sopra clip in movimento rallentate, mai sopra immagini ferme.

## 5. Controllo di ogni clip

Estrai tre fotogrammi, all'inizio, a metà e alla fine:

```bash
ffmpeg -nostdin -i clip/S2_2.mp4 -vf "fps=1/2.5" controllo_%d.jpg
```

Per ognuno: personaggi tutti presenti, tratti fissi giusti, numero e stato degli oggetti, niente che cambia da solo, niente sospeso nel vuoto.

Se qualcosa non va, scegli il rimedio meno costoso:
1. L'errore è solo all'inizio o alla fine: taglia.
2. È solo su un bordo: ritaglia, se restano tutti in scena.
3. È al centro: rigenera, scrivendo nel prompt lo stato corretto.

## 6. Errori già successi, da non ripetere

- Un oggetto spento si riaccendeva a metà clip.
- Una costruzione aveva una parte in meno rispetto al copione.
- Una corda finiva nel vuoto.
- Una clip nuova mancava dal piano crediti.
