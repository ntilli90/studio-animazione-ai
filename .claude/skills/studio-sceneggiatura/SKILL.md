---
name: studio-sceneggiatura
description: Use when writing or revising the series bible, episode plots, scripts, songs or continuity sheets for any series in progetti/.
---

# Sceneggiatura

Prima leggi `PROGETTO.md`, `regole.json` e gli ultimi due episodi della serie, per tenere lo stesso tono. Le regole della serie vincono su queste.

## 1. Bibbia della serie

- Da 2 a 4 protagonisti. Ognuno ha un tratto che si riconosce anche in piccolo sullo schermo (un colore, un oggetto, una forma) e che non cambia mai.
- Ognuno ha un difetto che crea la storia e una qualità che la risolve.
- Scrivi i rapporti (amici, parenti, colleghi) e le parole che quindi non si devono mai usare: vanno in `parole_vietate`.
- Un solo luogo principale. Personaggi, nomi e battute originali, mai presi da serie esistenti.

## 2. Struttura dell'episodio

Le clip si numerano per scena:

- **S1** sigla
- **S2** apertura: luogo, momento e desiderio del giorno
- **S3** problema: un errore, una lite o una paura, con l'emozione chiamata per nome
- **S4** tentativi e soluzione, trovata dai protagonisti
- **S5** canzone, montata sopra clip già fatte
- **S6** lezione in una frase, poi un gesto finale
- **S7** saluto, sempre uguale

In ogni episodio metti un momento tenero e uno che fa sorridere anche gli adulti.

## 3. Le battute

- Al massimo 6 secondi, circa 12-14 parole. Vale il limite di `durata_massima_battuta`.
- Prima di ogni battuta l'emozione per la voce: `[dolce]`, `[ride, imbarazzato]`, `[piccola, delusa]`.
- Per i più piccoli: frasi corte, ripetizioni, parole ritmate, un solo tema preso dalla vita vera, conflitti chiusi con gentilezza.
- Il narratore non dice i rumori: si sentono quelli veri.

## 4. Quello che si vede

- Chi parla sta davanti e grande, per il movimento delle labbra. Niente battute di spalle o fuori campo, salvo il narratore.
- Pochi oggetti, ognuno con uno stato scritto clip per clip. Se cambia, scrivi l'evento che lo fa cambiare.
- Oggetti possibili nella realtà: scrivi come stanno appesi, appoggiati o tenuti.
- Un solo ambiente e un solo momento della giornata. Se cambia la luce, indica da quale clip.

## 5. La canzone

Ritornello di 4 versi corti, con rime facili. Numeri e nomi corrispondono ai personaggi in scena e a quello che succede.

## 6. Scrivere tenendo conto dei crediti

- Le battute del narratore vanno sopra clip già fatte: non costano clip nuove.
- Un gesto può essere raccontato dal narratore invece di diventare una clip.
- Più battute nella stessa scena usano la stessa immagine.
- Lascia un margine sotto il tetto per almeno una clip da rifare.

## 7. Errori già successi, da non ripetere

- Un personaggio spiegava i turni e si contava due volte. Chi parla di ordine o numeri deve dire esattamente quello che si vedrà.
- Il ritornello nominava un numero di amici diverso da quelli in scena.
- Un personaggio diceva di voler arrivare in un posto dove era già dalla prima scena.
- Una battuta era più lunga della clip che doveva contenerla.
- Una clip usata nella storia non era stata contata nel piano crediti.

## 8. Prima di consegnare

1. Scrivi `episodio.json` nel formato di `docs/formato-episodio.md`.
2. Lancia `python -m controlli` e correggi finché non trova problemi.
3. Rileggi la storia battuta per battuta con la domanda di `--mostra-domanda`. Se puoi, falla fare a chi non l'ha scritta.
