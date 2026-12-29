import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

RADICE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "strumenti"), str(RADICE / "valutazioni")]

import esegui  # noqa: E402
import monta_episodio  # noqa: E402
import voce  # noqa: E402
from controlli import claude, immagini, regole, senso  # noqa: E402
from controlli.modello import leggi, trova_regole  # noqa: E402

SERIE = RADICE / "progetti" / "esempio"
EPISODIO = SERIE / "episodi" / "ep01" / "episodio.json"
REGOLE = leggi(SERIE / "regole.json")
CASI = list(esegui.carica_casi(SERIE))


class FintoClaude:
    def __init__(self, problemi=(), stop="end_turn", modello=claude.MODELLO):
        self.messages = self
        self.risposta = SimpleNamespace(
            stop_reason=stop, model=modello, usage=SimpleNamespace(input_tokens=10, output_tokens=5),
            parsed_output=claude.Esito(problemi=list(problemi)))

    def parse(self, **richiesta):
        self.richiesta = richiesta
        return self.risposta


@pytest.mark.parametrize("caso,episodio", CASI, ids=[c["id"] for c, _ in CASI])
def test_casi_ben_formati(caso, episodio):
    clip = {c["id"] for c in episodio["clip"]} | {"episodio"}
    assert all(set(a["clip"]) <= clip for a in caso["attesi"])
    assert bool(caso["attesi"]) == (caso["origine"] != "controllo")


def test_il_caso_non_suggerisce_la_risposta():
    for caso, ep in CASI:
        domanda = senso.istruzioni(REGOLE) + senso.testo(ep)
        assert caso["nota"] not in domanda and caso["id"] not in domanda


def test_conto_crediti():
    assert regole.conta_crediti(leggi(EPISODIO), REGOLE) == 1280


def test_una_regola_senza_valore_non_si_applica():
    ep = leggi(EPISODIO)
    ep["clip"][-1]["battuta"] = "[insieme] Ciao!"
    assert [s.codice for s in regole.controlla(ep, REGOLE)] == ["saluto"]
    assert regole.controlla(ep, {}) == []


def test_ogni_episodio_trova_le_regole_della_sua_serie(tmp_path):
    assert trova_regole(EPISODIO) == SERIE / "regole.json"
    with pytest.raises(FileNotFoundError):
        trova_regole(tmp_path / "episodio.json")


def test_il_senso_verifica_prima_di_segnalare():
    finto = FintoClaude()
    senso.controlla(CASI[0][1], REGOLE, client=finto)
    assert list(finto.richiesta["output_format"].model_fields) == ["verifiche", "problemi"]


def test_senso_usa_la_risposta_e_il_pubblico():
    caso, ep = next(c for c in CASI if c[0]["id"] == "nome-sbagliato")
    finto = FintoClaude([claude.Problema(clip="S3_2", clip_collegata="S3_1", tipo="persona", spiegazione="x")])
    trovate, _ = senso.controlla(ep, REGOLE, client=finto)
    assert esegui.valuta(caso, trovate, "senso")["trovati"] == 1
    assert REGOLE["pubblico"] in finto.richiesta["system"] and "{pubblico}" not in finto.richiesta["system"]


@pytest.mark.parametrize("finto", [FintoClaude(stop="refusal"), FintoClaude(stop="max_tokens"), FintoClaude(modello="altro")])
def test_una_chiamata_fallita_non_vale_come_nessun_problema(finto):
    with pytest.raises(claude.RispostaNonUtilizzabile):
        senso.controlla(CASI[0][1], REGOLE, client=finto)


def test_immagini_inviate(tmp_path):
    foto = tmp_path / "a.jpg"
    foto.write_bytes(b"x")
    finto = FintoClaude()
    immagini.controlla("S2_2", "Bullone guarda il vaso", [foto], REGOLE["tratti_fissi"], client=finto)
    assert [b["type"] for b in finto.richiesta["messages"][0]["content"]] == ["image", "text"]


def test_montaggio(monkeypatch):
    monkeypatch.setattr(monta_episodio, "durata", lambda f: 10.0)
    spec = json.loads((EPISODIO.parent / "montaggio.json").read_text(encoding="utf-8"))
    m = monta_episodio.Montaggio(spec, EPISODIO.parent, SERIE)
    comando = m.comando("uscita.mp4")
    assert m.t == pytest.approx(78.8, abs=0.05) and comando.count("-i") == m.n
    con_sigla = monta_episodio.Montaggio({**spec, "sigla": "sigla.mp4", "sottofondo": "letto.wav"}, EPISODIO.parent, SERIE)
    con_sigla.comando("uscita.mp4")
    assert con_sigla.t == pytest.approx(88.8, abs=0.05)


def test_registra_scrive_durata_e_trascrizione(monkeypatch, tmp_path):
    ep = tmp_path / "episodi" / "ep01" / "episodio.json"
    ep.parent.mkdir(parents=True)
    ep.write_text(EPISODIO.read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "id.json").write_text('{"voci": {"Bullone": "abc"}}', encoding="utf-8")
    monkeypatch.setattr(voce, "parla", lambda testo, v: b"mp3")
    monkeypatch.setattr(voce, "ascolta", lambda f, lingua: ("[sospira] E se non spunta più?", [0.4, 1.6]))
    monkeypatch.setattr(voce, "durata", lambda f: 2.1)
    voce.registra(ep, "S3_3", "it")
    clip = {c["id"]: c for c in leggi(ep)["clip"]}
    assert clip["S3_3"]["durata_voce"] == 2.1 and "trascrizione" not in clip["S2_2"]
    assert (ep.parent / "audio" / "S3_3_Bullone.mp3").exists()


def test_la_riga_di_comando_ferma_un_episodio_sbagliato(tmp_path):
    ep = leggi(EPISODIO)
    ep["clip"][1]["durata_voce"] = 9
    (tmp_path / "regole.json").write_text(json.dumps(REGOLE), encoding="utf-8")
    (tmp_path / "ep").mkdir()
    file = tmp_path / "ep" / "episodio.json"
    file.write_text(json.dumps(ep), encoding="utf-8")
    for percorso, codice in ((EPISODIO, 0), (file, 1)):
        esito = subprocess.run([sys.executable, "-m", "controlli", str(percorso)], cwd=RADICE, capture_output=True)
        assert esito.returncode == codice
