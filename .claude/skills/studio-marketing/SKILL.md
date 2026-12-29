---
name: studio-marketing
description: Use when preparing vertical videos, captions, thumbnails, titles, a release calendar, ads advice or channel statistics for any series in progetti/.
---

# Marketing

Leggi in `PROGETTO.md` chi **sceglie** di guardare la serie: per i bambini sono i genitori. Titoli e didascalie parlano a loro.

## 1. Calendario

- Giorni e ora fissi per gli episodi. I video verticali escono negli altri giorni e solo da episodi già pubblici.
- Due video verticali per episodio sono un buon inizio.
- Con almeno quattro episodi pubblici puoi proporre una raccolta con sigla iniziale e capitoli.

## 2. Video verticali

```bash
python strumenti/crea_verticale.py episodio.mp4 12.5 40 verticale.mp4 \
  --titolo "Il seme dormiglione" --serie "Bullone e Foglia" --gancio "Tuo figlio odia aspettare?"
```

- Nei primi 3 secondi una frase per chi sceglie, su un problema che riconosce.
- Il pezzo deve avere senso da solo e chiudersi prima della soluzione o su una battuta.
- Accanto al video salva un `testo.txt` con didascalia, invito al canale e 4-6 hashtag.
- Dove manca la pubblicazione automatica, pubblica il titolare. Non ripubblicare quello che ha già pubblicato.

## 3. Miniature e titoli

- 1280x720, un personaggio grande con un'emozione chiara, poche parole leggibili sul telefono.
- Nel titolo le parole che il pubblico cerca davvero, poi il titolo dell'episodio.
- La miniatura mostra qualcosa che nell'episodio c'è.

## 4. Pubblicità

- Il titolare gestisce campagne e budget, tu consigli.
- Un annuncio per l'episodio intero e uno separato per il video verticale: insieme, uno dei due può assorbire quasi tutta la spesa.
- Confronta tasso di visualizzazione e costo per risultato, non le sole visualizzazioni.
- Le piattaforme contano in modi e tempi diversi: spiegalo quando i numeri non coincidono.

## 5. Numeri

Ogni mese guarda dove cala la visione degli episodi e quali video portano iscritti. Passa le indicazioni alla sceneggiatura: se il calo è nell'apertura, il problema deve arrivare prima.
