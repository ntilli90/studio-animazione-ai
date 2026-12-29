# Studio di animazione AI

Porta la tua idea di cartone animato: cinque agenti Claude ti aiutano a passare da copione a voci, immagini, montaggio e video verticali. Prima di spendere crediti, i controlli cercano gli errori nella storia.

È la versione generica di un sistema usato per produrre una serie vera, che resta privata. Qui trovi il metodo, gli strumenti e una serie d'esempio inventata, **Bullone e Foglia**. Usi i tuoi account e i tuoi crediti.

📊 [Guida illustrata in PowerPoint](docs/guida-installazione.pptx) · 🔧 [Installazione passo per passo](docs/installazione.md)

## Provalo in cinque minuti, senza account

Servono Python 3.12 o più recente, Git e FFmpeg.

```bash
git clone https://github.com/ntilli90/studio-animazione-ai
cd studio-animazione-ai
python3 -m venv .venv && source .venv/bin/activate     # Windows: vedi docs/installazione.md
python -m pip install -r requirements.txt
python strumenti/verifica.py

python -m controlli progetti/esempio/episodi/ep01/episodio.json
python strumenti/materiale_finto.py progetti/esempio/episodi/ep01/montaggio.json
python strumenti/monta_episodio.py progetti/esempio/episodi/ep01/montaggio.json --uscita prova.mp4
```

Il video di prova è fatto di schermate colorate: mostra che il montaggio funziona, non un cartone finito.

## Crea la tua serie

Dopo aver [installato Claude Code](docs/installazione.md#4-claude-code), apri la cartella, scrivi `claude` e racconta l'idea:

> Voglio creare una serie su due pesci che gestiscono una libreria in fondo al mare. Da dove comincio?

Claude ti fa qualche domanda, prepara la scheda della serie e scrive l'episodio pilota. Ti chiede l'OK prima di ogni spesa.

| Per fare questo | Ti serve |
|---|---|
| Provare controlli e montaggio | Nulla |
| Scheda, copioni e rilettura | Un piano Claude con Claude Code |
| Voci | Un account ElevenLabs |
| Immagini e clip | Un account Leonardo.Ai o un altro generatore |

## I quattro controlli

| Livello | Domanda | Come |
|---|---|---|
| Parole | La voce dice quello che è scritto? | Trascrizione contro copione |
| Regole | Rispetta saluto, durata, continuità e budget? | Codice, valori in `regole.json` |
| Senso | La storia è vera dall'inizio alla fine? | Claude rilegge l'episodio |
| Immagini | Si vede quello che dice la scheda? | Claude guarda i fotogrammi |

I primi due sono gratuiti. Il terzo nasce da un errore vero: in un episodio un personaggio sbagliava a contare i turni. La voce ripeteva bene il copione, quindi il controllo delle parole era passato.

## Il blocco delle spese

Gli agenti chiedono saldo e stime a un server MCP. Un hook di Claude Code ferma ogni generazione Leonardo senza preventivo, oltre il tetto dell'episodio o oltre il saldo. Dallo stesso registro nasce un cruscotto con costo, tempo, errori e rifacimenti.

Va attivato, e nei thread cloud di un progetto Claude serve un passo in più: [come funziona e che cosa non copre](docs/crediti.md).

## Quanto funziona

Sull'esempio, 11 copioni con un errore costruito e 2 corretti: parole e regole trovano tutti gli 8 errori che spettano a loro, senza falsi allarmi. Gli altri 3 sono errori di senso e **su questa serie non sono ancora stati misurati**.

Sulla serie privata, dove il sistema è nato, il controllo di senso legge i copioni in due passaggi: prima verifica ogni frase che afferma un fatto, poi segnala solo quelle false.

| Copioni della serie privata | Errori trovati | Falsi allarmi sui copioni corretti |
|---|---|---|
| Già noti, usati per migliorare il controllo | 15 su 16 (versione precedente: 9 su 16) | 0 su 3 (prima 1 su 2) |
| Tenuti da parte: 35 copioni, letti da 1 a 3 volte | 62 su 62 (versione precedente: 34 su 34) | 3 su 29 (prima 0 su 15) |

**Il miglioramento si vede solo sugli errori già noti.** Quelli tenuti da parte, costruiti apposta, erano troppo facili: li trovava tutti anche la versione precedente, con qualche falso allarme in meno. Il livello immagini ha trovato 4 errori su 4, senza falsi allarmi su 4 casi corretti, in una sola prova.

Le letture le hanno fatte agenti Claude Code che non conoscevano le risposte, con istruzioni quasi uguali a queste. La chiamata diretta all'API non è ancora stata provata. Aiuta, ma l'ultima parola resta a una persona.

[Come misurare i controlli sulla tua serie](docs/valutazioni.md)

## Cosa c'è dentro

| Cartella | Contenuto |
|---|---|
| `.claude/agents/` | Produttore, sceneggiatore, regia, suono e montaggio, marketing |
| `.claude/skills/` | `nuova-serie` per partire, quattro skill di reparto (sceneggiatura, immagini e regia, suono e montaggio, marketing) e `strumenti-esterni` per i servizi |
| `progetti/` | Il modello vuoto e la serie d'esempio |
| `controlli/`, `valutazioni/` | I quattro controlli e il modo di misurarli |
| `crediti/` | Server MCP dei crediti, hook che blocca le spese, cruscotto |
| `strumenti/` | Voci, montaggio, video verticali, verifica dell'installazione |

[Architettura e decisioni](docs/architettura.md) · [Formato dei file](docs/formato-episodio.md)

## Cosa sapere prima di usarlo

- Le istruzioni sono in italiano. Puoi scrivere copioni in un'altra lingua, ma i controlli mostrano messaggi in italiano.
- Il sistema ha prodotto una sola serie. Su una seconda è progettato per funzionare, non ancora provato.
- Modelli e prezzi dei servizi cambiano: controllali prima di generare.
- Personaggi e storie devono essere tuoi. Verifica anche le condizioni d'uso dei servizi e le regole della piattaforma su cui pubblichi.

## Licenza

[MIT](LICENSE): puoi usarlo e modificarlo, anche per lavoro, lasciando la nota di copyright. Non comprende i servizi esterni.

Ideato da Francesco Passacantilli. Claude ha scritto testi e codice su sua richiesta.
