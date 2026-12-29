"""Il blocco delle spese, provato chiamando l'hook e il server come fa Claude Code. Nessun credito vero."""
import asyncio
import json
import os
import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE / "crediti"))

import hook  # noqa: E402
import registro  # noqa: E402

CLIP = {"model": "video-x", "parameters": {"prompt": "saluto", "duration": 6}}


@pytest.fixture(autouse=True)
def studio(tmp_path, monkeypatch):
    serie = tmp_path / "progetti" / "prova"
    serie.mkdir(parents=True)
    (serie / "regole.json").write_text(json.dumps(
        {"tetto_crediti": 400, "soglia_conferma": 300, "costi": {"clip": 100, "immagine": 20, "canzone": 50}}), encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.setenv("STUDIO_REGISTRO", str(tmp_path / "registro"))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    return tmp_path


def lancia(evento, strumento, ingresso, risposta=None, chiamata="t1", server="leonardo-ai", **altro):
    dati = {"hook_event_name": evento, "tool_name": f"mcp__{server}__{strumento}", "tool_input": ingresso,
            "tool_use_id": chiamata, **altro}
    if risposta is not None:
        dati["tool_response"] = [{"type": "text", "text": json.dumps(risposta)}]
    esito = subprocess.run([sys.executable, str(RADICE / "crediti" / "hook.py")], input=json.dumps(dati),
                           capture_output=True, text=True, encoding="utf-8")
    assert esito.returncode == 0, esito.stderr
    return json.loads(esito.stdout)["hookSpecificOutput"] if esito.stdout else None


def preventivo(richiesta=CLIP, costo=100):
    uscita = lancia("PostToolUse", "get_generation_cost", {"request": {**richiesta, "quantity": 1}},
                    {"costPerGeneration": costo, "totalCost": costo})
    return re.search(r"Preventivo (\w+)", uscita["additionalContext"])[1]


def genera(richiesta=CLIP, chiamata="t1"):
    return lancia("PreToolUse", "generate", {"request": richiesta}, chiamata=chiamata)


def nega(uscita, *parole):
    assert uscita["permissionDecision"] == "deny"
    assert all(p in uscita["permissionDecisionReason"] for p in parole), uscita["permissionDecisionReason"]


def test_percorso_completo():
    registro.registra_saldo(1000)
    nega(genera(), "get_generation_cost")
    codice = preventivo()
    nega(genera(), "prenota", codice)
    voce = registro.prenota("prova", "ep1", "clip", codice, "S2_1")
    assert genera() is None                      # passa
    assert genera() is None                      # stesso hook installato due volte: stessa chiamata
    nega(genera(chiamata="t2"), "prenotazione")  # una prenotazione vale una volta sola
    lancia("PostToolUse", "generate", {"request": CLIP}, {"generationId": "g1", "cost": {"amount": 110}})
    lancia("PostToolUse", "generate", {"request": CLIP}, {"generationId": "g1", "cost": {"amount": 110}})
    s = registro.stato()
    assert (s.voci[voce.id].stato, s.voci[voce.id].costo, s.saldo) == ("spesa", 110, 890)
    lancia("PostToolUse", "get_generation", {"generationId": "g1"}, {"status": "COMPLETE"})
    assert registro.stato().voci[voce.id].secondi > 0


def test_oltre_il_tetto_e_oltre_il_saldo():
    registro.registra_saldo(1000)
    codice = preventivo()
    for n in range(4):
        registro.prenota("prova", "ep01", "clip", codice, f"S{n}")
    with pytest.raises(registro.Rifiuto, match="tetto è 400"):
        registro.prenota("prova", "Episodio 1", "clip", codice, "S9")
    registro.autorizza_extra("prova", "ep1", 100, "clip in più")
    registro.prenota("prova", "ep1", "clip", codice, "S9")
    registro.registra_saldo(550)
    with pytest.raises(registro.Rifiuto, match="ne restano 50"):
        registro.prenota("prova", "ep2", "clip", codice, "S1")


def test_il_tetto_si_ricontrolla_al_momento_di_generare(studio):
    registro.registra_saldo(1000)
    registro.prenota("prova", "ep1", "clip", preventivo(), "S1")
    registro.registra_saldo(50)
    nega(genera(), "ne restano 50")


def test_senza_saldo_o_senza_tetto_non_si_spende(studio):
    codice = preventivo()
    with pytest.raises(registro.Rifiuto, match="saldo"):
        registro.prenota("prova", "ep1", "clip", codice)
    with pytest.raises(registro.Rifiuto, match="regole.json"):
        registro.prenota("altra", "ep1", "clip", codice)


def test_richiesta_diversa_dal_preventivo():
    registro.registra_saldo(1000)
    registro.prenota("prova", "ep1", "clip", preventivo(), "S1")
    nega(genera({**CLIP, "parameters": {**CLIP["parameters"], "duration": 15}}), "costo sconosciuto")


def test_quattro_immagini_costano_quattro_volte():
    richiesta = {"model": "img", "parameters": {"prompt": "x", "quantity": 4}}
    codice = preventivo(richiesta, 20)
    assert registro.stato().preventivi[codice]["costo"] == 80


def test_generazioni_in_parallelo_non_superano_insieme_il_tetto():
    registro.registra_saldo(1000)
    codice = preventivo()

    def prova(n):
        try:
            return registro.prenota("prova", "ep1", "clip", codice, f"S{n}")
        except registro.Rifiuto:
            return None
    with ThreadPoolExecutor(8) as gruppo:
        assert sum(v is not None for v in gruppo.map(prova, range(8))) == 4


def test_un_tentativo_fallito_resta_nei_conti():
    registro.registra_saldo(1000)
    voce = registro.prenota("prova", "ep1", "clip", preventivo(), "S1")
    genera()
    lancia("PostToolUseFailure", "generate", {"request": CLIP}, error="500 server error")
    assert registro.stato().voci[voce.id].stato == "fallita" and registro.stato().saldo == 900
    registro.chiarisci(voce.id, addebitata=False)
    assert registro.stato().saldo == 1000 and registro.stato().impegnati("prova", "ep01") == 0


def test_fallita_dopo_essere_stata_accettata():
    registro.registra_saldo(1000)
    voce = registro.prenota("prova", "ep1", "clip", preventivo(), "S1")
    genera()
    lancia("PostToolUse", "generate", {"request": CLIP}, {"generationId": "g1"})
    lancia("PostToolUse", "get_generation", {"generationId": "g1"},
           {"status": "FAILED", "failureReason": {"clientSummary": "errore del modello"}})
    v = registro.stato().voci[voce.id]
    assert v.stato == "fallita" and "errore del modello" in v.errore and v.costo == 100


def test_generazione_sfuggita_al_blocco_viene_registrata():
    registro.registra_saldo(1000)
    preventivo()
    lancia("PostToolUse", "generate", {"request": CLIP}, {"generationId": "g9"})
    assert registro.stato().saldo == 900


def test_scostamento_del_saldo_e_rinnovo():
    assert registro.registra_saldo(500) is None
    assert registro.registra_saldo(320) == -180
    assert registro.registra_saldo(25000, rinnovo=True) is None


def test_rifacimento_riconosciuto():
    registro.registra_saldo(1000)
    registro.prenota("prova", "ep1", "clip", preventivo(), "S1")
    genera()
    lancia("PostToolUse", "generate", {"request": CLIP}, {"generationId": "g1"})
    assert registro.prenota("prova", "ep1", "clip", preventivo(), "S1").rifacimento


def test_cosa_deve_confermare_la_persona():
    for strumento, dati in (("registra_saldo", {"crediti": 1}), ("autorizza_extra", {}), ("chiarisci", {"addebitata": False})):
        for server in ("crediti", "plugin_crediti_crediti"):
            assert lancia("PreToolUse", strumento, dati, server=server)["permissionDecision"] == "ask"
    assert lancia("PreToolUse", "chiarisci", {"addebitata": True}, server="crediti") is None
    nega(lancia("PreToolUse", "agent_send_message", {}), "generate")
    registro.registra_saldo(1000)
    registro.prenota("prova", "ep1", "clip", preventivo(costo=350), "S1")
    assert genera()["permissionDecision"] == "ask"


def terminale(comando, chiedi=True):
    """Come Claude Code: prima l'hook, poi il comando."""
    dati = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": comando}}
    hook_ = subprocess.run([sys.executable, str(RADICE / "crediti" / "hook.py")], input=json.dumps(dati),
                           capture_output=True, text=True, encoding="utf-8") if chiedi else None
    assert not chiedi or hook_.returncode == 0, hook_.stderr
    esito = subprocess.run([sys.executable, *shlex.split(comando)[1:]], capture_output=True, text=True, encoding="utf-8")
    return (json.loads(hook_.stdout)["hookSpecificOutput"] if chiedi and hook_.stdout else None), esito


def test_dal_terminale_dove_il_server_non_parte():
    c = f"python {(RADICE / 'crediti' / 'comandi.py').as_posix()}"
    registro.registra_saldo(1000)
    chiesto, esito = terminale(f"{c} prenota --serie prova --episodio ep1 --tipo clip --clip S1 --preventivo {preventivo()}")
    assert chiesto is None and json.loads(esito.stdout)["costo"] == 100
    assert genera() is None
    _, esito = terminale(f"{c} prenota --serie prova --episodio ep1 --tipo clip --preventivo boh")
    assert esito.returncode == 1 and "get_generation_cost" in esito.stderr


def test_dal_terminale_le_conferme_restano():
    c = f"python {(RADICE / 'crediti' / 'comandi.py').as_posix()}"
    extra = f'{c} autorizza_extra --serie prova --episodio ep1 --crediti 28 --motivo "l\'ultima clip"'
    _, esito = terminale(extra, chiedi=False)                       # senza hook non parte
    assert esito.returncode == 1 and not registro.stato().extra
    chiesto, esito = terminale(extra)
    assert chiesto["permissionDecision"] == "ask" and "28" in chiesto["permissionDecisionReason"]
    assert esito.returncode == 0 and len(registro.stato().extra) == 1
    assert terminale(extra, chiedi=False)[1].returncode == 1        # una conferma vale una volta sola
    assert terminale(f"{c} registra_saldo --crediti 0")[0]["permissionDecision"] == "ask"
    assert terminale(f"{c} chiarisci --voce V1 --addebitata no")[0]["permissionDecision"] == "ask"
    assert terminale(f"{c} chiarisci --voce V1 --addebitata si")[0] is None


@pytest.mark.parametrize("comando", ["cd x && {}", "{} ; ls", "{} > /dev/null", "X=1 {}", "env {}", "{} --nota $X", "{}\nls"])
def test_conferma_nascosta_in_un_altro_comando(comando):
    comando = comando.format("python crediti/comandi.py registra_saldo --crediti 9000")
    dati = {"tool_input": {"command": comando}}
    assert hook.prima("Bash", dati)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_gli_altri_comandi_non_sono_toccati():
    for comando in ("ls -la", "git commit -m 'autorizza_extra'", "python crediti/comandi.py situazione && ls"):
        assert hook.prima("Bash", {"tool_input": {"command": comando}}) is None


def test_un_registro_rovinato_ferma_tutto(studio):
    registro.registra_saldo(1000)
    file = next((studio / "registro").glob("*.jsonl"))
    file.write_text(file.read_text() + "{rotto\n")
    dati = {"hook_event_name": "PreToolUse", "tool_name": "mcp__leonardo-ai__generate", "tool_input": {"request": CLIP}}
    assert subprocess.run([sys.executable, str(RADICE / "crediti" / "hook.py")], input=json.dumps(dati),
                          capture_output=True, text=True).returncode != 0


@pytest.mark.parametrize("file", [".claude/settings.json", "crediti/hooks/hooks.json"])
def test_configurazione_dell_hook(file):
    hooks = json.loads((RADICE / file).read_text(encoding="utf-8"))["hooks"]
    prima = hooks["PreToolUse"][0]
    assert all(h["onFailure"] == "block" for h in prima["hooks"])
    for nome in ("mcp__Leonardo_MCP__generate", "mcp__leonardo-ai__generate", "mcp__leonardo-ai__agent_send_message",
                 "mcp__crediti__autorizza_extra", "mcp__plugin_crediti_crediti__registra_saldo"):
        assert re.search(prima["matcher"], nome), nome
    assert not re.search(prima["matcher"], "mcp__leonardo-ai__get_generation_cost")
    assert re.search(hooks["PostToolUse"][0]["matcher"], "mcp__Leonardo_MCP__get_generation_cost")


@pytest.mark.parametrize("risposta,costo", [
    ({"cost": 180}, 180), ({"creditCost": "43"}, 43.0), ({"generation": {"cost": {"amount": 190}}}, 190), ({"id": "x"}, None)])
def test_costo_nella_risposta(risposta, costo):
    assert hook.cerca_costo(risposta) == costo


def test_server_mcp(studio):
    from mcp import Client, StdioServerParameters, stdio_client

    async def prova():
        parametri = StdioServerParameters(command=sys.executable, args=[str(RADICE / "crediti" / "server.py")], env=dict(os.environ))
        async with Client(stdio_client(parametri)) as c:
            nomi = {t.name for t in (await c.list_tools()).tools}
            await c.call_tool("registra_saldo", {"crediti": 1000})
            stima = await c.call_tool("stima", {"serie": "prova", "episodio": "ep1", "clip": 5})
            no = await c.call_tool("prenota", {"serie": "prova", "episodio": "ep1", "tipo": "clip", "preventivo": "boh"})
            return nomi, stima, no
    nomi, stima, no = asyncio.run(prova())
    assert {"situazione", "stima", "prenota", "registra_saldo", "autorizza_extra"} <= nomi
    assert json.loads(stima.content[0].text)["oltre_il_tetto"] == 100
    assert no.is_error and "get_generation_cost" in no.content[0].text


def test_cruscotto():
    import cruscotto
    assert "ancora vuoto" in cruscotto.pagina("prova")
    registro.registra_saldo(1000)
    for n, stato in enumerate(("spesa", "spesa", "fallita")):
        registro.scrivi("spesa_diretta", voce=f"V{n}", serie="prova", episodio="ep01", tipo="clip", costo=150, stato=stato,
                        rifacimento=n == 1, errore="<b>rotto</b>" if stato == "fallita" else "")
    registro.segna_errore("prova", "ep1", "copione", "controllo", "conto sbagliato", "S1")
    riga = cruscotto.dati("prova")[0][0]
    assert (riga["costo"], riga["persi"], riga["rifacimenti"], riga["falliti"], riga["errori"]) == (450, 300, 1, 1, 1)
    pagina = cruscotto.pagina("prova", "Serie <x>")
    assert "Episodio 1: 50 crediti oltre il tetto" in pagina and "1 su 1" in pagina
    assert "<b>rotto" not in pagina and "Serie &lt;x&gt;" in pagina
