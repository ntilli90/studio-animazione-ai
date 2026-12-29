# Installazione passo per passo

Servono circa 20 minuti, più il tempo di creare gli account. I passi 1-3 non richiedono account e non costano nulla.

## 1. I programmi

| Programma | Windows | macOS | Linux (Debian, Ubuntu) |
|---|---|---|---|
| [Python](https://www.python.org/downloads/) 3.12 o più recente | `winget install Python.Python.3.13` | `brew install python` | `sudo apt install python3 python3-venv` |
| [Git](https://git-scm.com/downloads) | `winget install Git.Git` | `brew install git` | `sudo apt install git` |
| [FFmpeg](https://ffmpeg.org/download.html) | `winget install Gyan.FFmpeg` | `brew install ffmpeg-full` | `sudo apt install ffmpeg` |

Su Mac il pacchetto `ffmpeg` semplice può non saper scrivere testo sul video, per questo serve `ffmpeg-full`. Homebrew non lo aggiunge da solo al PATH: lancia `echo 'export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"' >> ~/.zshrc` e riapri il terminale. Se la versione di Python di Linux è più vecchia della 3.12, scaricala dal sito.

## 2. Il progetto

```bash
git clone https://github.com/ntilli90/studio-animazione-ai
cd studio-animazione-ai
python3 -m venv .venv            # Windows: python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python strumenti/verifica.py
```

L'ultimo comando dice che cosa manca. Se Windows blocca l'attivazione, lancia prima `Set-ExecutionPolicy -Scope Process RemoteSigned`.

## 3. La prova senza account

```bash
python -m controlli progetti/esempio/episodi/ep01/episodio.json
python strumenti/materiale_finto.py progetti/esempio/episodi/ep01/montaggio.json
python strumenti/monta_episodio.py progetti/esempio/episodi/ep01/montaggio.json --uscita prova.mp4
```

`prova.mp4` dura 79 secondi ed è fatto di schermate colorate e suoni: serve a verificare che il montaggio funzioni sul tuo computer.

## 4. Claude Code

Fa lavorare gli agenti. Serve un abbonamento Claude (Pro o superiore) oppure un account Claude Console.

| Sistema | Comando |
|---|---|
| macOS, Linux, WSL | `curl -fsSL https://claude.ai/install.sh \| bash` |
| Windows PowerShell | `irm https://claude.ai/install.ps1 \| iex` |

Poi, nella cartella del progetto, scrivi `claude` e accedi dal browser. [Guida ufficiale](https://code.claude.com/docs/en/quickstart).

## 5. Immagini e clip: Leonardo.Ai

Crea un account su [leonardo.ai](https://leonardo.ai), poi collegalo dalla cartella del progetto:

```bash
claude mcp add --transport http leonardo-ai https://mcp.leonardo.ai/v2/mcp
claude mcp login leonardo-ai
claude mcp list
```

L'ultimo comando deve mostrare `leonardo-ai` connesso. Le generazioni consumano i tuoi crediti. [Guida ufficiale](https://docs.leonardo.ai/docs/connect-to-leonardoai-mcp).

Tieni la parola `leonardo` nel nome del collegamento: serve al [blocco delle spese](crediti.md), che va attivato prima di generare.

Puoi usare un altro generatore, purché produca file mp4: adatta la skill `strumenti-esterni`.

## 6. Voci: ElevenLabs

1. Crea un account su [elevenlabs.io](https://elevenlabs.io) e una [chiave API](https://elevenlabs.io/docs/overview/administration/workspaces/api-keys). Limitala a sintesi vocale e trascrizione, e metti un tetto di crediti.
2. Metti la chiave in una variabile d'ambiente, mai in un file del progetto. Vale per il terminale in cui la scrivi, quindi avvia `claude` da lì:

   ```bash
   export ELEVENLABS_API_KEY="la-tua-chiave"      # Windows: $env:ELEVENLABS_API_KEY="la-tua-chiave"
   ```

3. Copia `id.esempio.json` in `id.json` nella cartella della tua serie e inserisci il Voice ID di ogni personaggio.

La licenza commerciale di ElevenLabs parte dal piano Starter (verificato a dicembre 2026): controllala [sul sito](https://elevenlabs.io/pricing) prima di pubblicare.

## 7. API di Claude (facoltativa)

Serve per lanciare la rilettura della storia con un comando, per esempio in automatico. Si paga a consumo, separatamente dall'abbonamento. Senza, Claude Code fa la stessa rilettura con `--mostra-domanda`.

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python -m controlli progetti/esempio/episodi/ep01/episodio.json --senso
```

## 8. YouTube

Non serve collegare nulla: gli agenti preparano video, titolo e descrizione, tu carichi da [YouTube Studio](https://studio.youtube.com) come «Non in elenco» e pubblichi quando hai controllato. Se la serie è per bambini va [dichiarato](https://support.google.com/youtube/answer/9527654?hl=it).
