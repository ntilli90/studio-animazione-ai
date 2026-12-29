"""Pagina di monitoraggio: costo, tempo, errori e rifacimenti di ogni episodio, dal registro delle spese.

Uso: python crediti/cruscotto.py --serie <serie> [--titolo "Nome"] [--uscita cruscotto.html]
"""
import argparse
import sys
from collections import Counter
from datetime import timedelta
from html import escape
from pathlib import Path
from statistics import median

import registro

PAUSA = timedelta(minutes=30)   # oltre, si considera che il lavoro si sia fermato
NOMI = {"persona": "Una persona", "controllo": "Un controllo automatico", "agente": "Un agente, guardando il risultato"}
CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#101418);--ink:light-dark(#101418,#f1f3f5);--soft:light-dark(#59636e,#a3adb8);
--line:light-dark(#dfe3e7,#2c343c);--track:light-dark(#f1f3f5,#1b2229);--ok:light-dark(#257de0,#338ced);--redo:light-dark(#f47230,#e76624)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Manrope,system-ui,sans-serif;overflow-x:clip}
section,header{padding:clamp(24px,3.5vw,48px) max(5vw,16px)}section>*,header>*{max-width:1160px;margin-inline:auto}
section+section{border-top:1px solid var(--line)}
h1{font-size:clamp(30px,4.6vw,48px);line-height:1.08;letter-spacing:-.02em;margin-block:0 12px;text-wrap:balance}
h2{font-size:24px;line-height:1.2;margin-block:0 6px}p{margin-block:0 16px}.soft{color:var(--soft);font-size:15px}
.nums{background:#ffd84a;color:#101418;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:20px 32px;max-width:none}
.nums div{max-width:none;margin:0}.nums b{display:block;font-size:34px;line-height:1.1;font-variant-numeric:tabular-nums}.nums span{font-size:15px}
.key{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:15px;margin-bottom:20px}.key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:8px}
.key i.cap{width:2px;height:16px;border-radius:0;background:var(--ink);vertical-align:-3px}
.row{display:grid;grid-template-columns:150px 1fr;gap:6px 16px;align-items:center;margin-bottom:18px}
.bar{position:relative;height:28px;background:var(--track);border-radius:4px;display:flex;gap:2px}
.bar s{height:100%;display:block}.bar s:last-of-type{border-radius:0 4px 4px 0}.bar u{position:absolute;top:-5px;bottom:-5px;width:2px;background:var(--ink)}
.row small{grid-column:2;font-size:14px;color:var(--soft)}
.scroll{overflow-x:auto}.scroll+p{margin-top:16px}table{border-collapse:collapse;width:100%;font-size:15px}th{font-weight:600;color:var(--soft);font-size:14px}
th,td{padding:10px 12px 10px 0;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
@media(max-width:600px){.row{grid-template-columns:1fr}.row small{grid-column:1}}
"""


def num(n):
    return f"{n:,.0f}".replace(",", ".")


def durata(secondi):
    if secondi is None:
        return "non misurato"
    minuti = round(secondi / 60)
    if minuti < 1:
        return "meno di 1 min"
    return f"{minuti} min" if minuti < 60 else f"{minuti // 60} h {minuti % 60:02d} min"


def nome(episodio):
    return f"Episodio {int(episodio[2:])}" if episodio.startswith("ep") else episodio.removeprefix("altro-").replace("-", " ").capitalize()


def tempo(s, serie, ep, voci):
    """Fasi segnate, se ci sono; altrimenti la somma degli intervalli brevi tra una generazione e l'altra."""
    totale, aperte = timedelta(), {}
    for f in s.fasi:
        if (f["serie"], f["episodio"]) == (serie, ep):
            if f["momento"] == "inizio":
                aperte.setdefault(f["fase"], f["_t"])
            elif f["fase"] in aperte:
                totale += f["_t"] - aperte.pop(f["fase"])
    if totale:
        return totale.total_seconds(), "fasi"
    momenti = sorted(v.quando for v in voci if not v.solo_giorno)
    salti = [b - a for a, b in zip(momenti, momenti[1:]) if b - a < PAUSA]
    return (sum(salti, timedelta()).total_seconds(), "generazioni") if salti else (None, "")


def dati(serie, s=None):
    s = s or registro.stato()
    try:
        r = registro.regole(serie)
    except registro.Rifiuto:
        r = None
    righe = []
    chiavi = {v.episodio for v in s.voci.values() if v.serie == serie and v.stato in registro.ADDEBITATE}
    chiavi |= {e["episodio"] for e in s.errori if e["serie"] == serie}
    for ep in sorted(chiavi, key=lambda e: (not e.startswith("ep"), e)):
        voci = [v for v in s.di(serie, ep) if v.stato in registro.ADDEBITATE]
        persi = [v for v in voci if v.rifacimento or v.stato == "fallita"]
        attese = [v.secondi for v in voci if v.secondi]
        secondi, fonte = tempo(s, serie, ep, voci)
        righe.append({
            "episodio": ep, "costo": sum(v.costo for v in voci), "persi": sum(v.costo for v in persi), "voci": len(voci),
            "tetto": s.tetto(serie, ep, r) if r else None, "rifacimenti": sum(v.rifacimento for v in voci),
            "falliti": sum(v.stato == "fallita" for v in voci), "errori": sum((e["serie"], e["episodio"]) == (serie, ep) for e in s.errori),
            "secondi": secondi, "fonte": fonte, "attesa": median(attese) if attese else None})
    return righe, s


def titolo_pagina(righe):
    oltre = [x for x in righe if x["tetto"] and x["costo"] > x["tetto"]]
    if oltre:
        x = max(oltre, key=lambda x: x["costo"] - x["tetto"])
        return f"{nome(x['episodio'])}: {num(x['costo'] - x['tetto'])} crediti oltre il tetto"
    return "Nessun episodio ha superato il tetto" if righe else "Il registro è ancora vuoto"


def pagina(serie, titolo=""):
    righe, s = dati(serie)
    spese = [x for x in righe if x["costo"]]
    costo, persi = sum(x["costo"] for x in righe), sum(x["persi"] for x in righe)
    errori = [e for e in s.errori if e["serie"] == serie]
    chi = Counter(e["trovato_da"] for e in errori)
    scala = max([x["costo"] for x in spese] + [x["tetto"] or 0 for x in spese] + [1]) * 1.04
    numeri = [(num(s.saldo) if s.saldo is not None else "?", "crediti sul conto, stimati"),
              (num(costo), "crediti spesi finora"),
              (f"{100 * persi / costo:.0f}%" if costo else "0%", "della spesa in rifacimenti e tentativi falliti"),
              (f"{chi['controllo'] + chi['agente']} su {len(errori)}", "difetti trovati prima che li vedesse una persona")]
    barre = "".join(
        f"<div class=row><b>{escape(nome(x['episodio']))}</b><div class=bar>"
        f"<s style='width:{100 * (x['costo'] - x['persi']) / scala:.2f}%;background:var(--ok)' title='Al primo colpo: {num(x['costo'] - x['persi'])}'></s>"
        + (f"<s style='width:{100 * x['persi'] / scala:.2f}%;background:var(--redo)' title='Rifatto o fallito: {num(x['persi'])}'></s>" if x["persi"] else "")
        + (f"<u style='left:{100 * x['tetto'] / scala:.2f}%' title='Tetto: {num(x['tetto'])}'></u>" if x["tetto"] else "")
        + f"</div><small>{num(x['costo'])} crediti{f", di cui {num(x['persi'])} per rifare o ritentare" if x['persi'] else ''}</small></div>" for x in spese)
    tabella = "".join(
        f"<tr><td>{escape(nome(x['episodio']))}<td class=n>{num(x['costo'])}<td class=n>{num(x['tetto']) if x['tetto'] else '?'}"
        f"<td class=n>{x['voci']}<td class=n>{x['rifacimenti']}<td class=n>{x['falliti']}<td class=n>{x['errori']}"
        f"<td class=n>{durata(x['secondi'])}{'*' if x['fonte'] == 'generazioni' else ''}<td class=n>{durata(x['attesa'])}" for x in righe)
    difetti = "".join(
        f"<tr><td>{escape(nome(e['episodio']))}<td>{escape(e.get('clip', ''))}<td>{escape(e['descrizione'])}"
        f"<td>{escape(e['dove'])}<td>{escape(NOMI[e['trovato_da']])}" for e in reversed(errori))
    persi_voci = [v for v in s.voci.values() if v.serie == serie and v.stato in registro.ADDEBITATE and (v.rifacimento or v.stato == "fallita")]
    rifatti = "".join(
        f"<tr><td>{escape(nome(v.episodio))}<td>{escape(v.clip)}<td>{'Fallito' if v.stato == 'fallita' else 'Rifatto'}"
        f"<td>{escape(v.errore or v.nota or 'motivo non segnato')}<td class=n>{num(v.costo)}" for v in persi_voci)
    saldi = "".join(
        f"<tr><td>{e['_t']:%d/%m/%Y}<td class=n>{num(e['crediti'])}<td class=n>"
        f"{'rinnovo' if e.get('rinnovo') else 'primo saldo' if e.get('scostamento') is None else num(e['scostamento'])}"
        f"<td>{escape(e.get('nota', ''))}" for e in reversed(s.saldi))
    return f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8"><title>Cruscotto degli episodi</title>
<meta name="claude:search" content="Cruscotto di produzione di una serie animata: costo in crediti per episodio rispetto al tetto, tempi, tentativi falliti, rifacimenti e difetti con chi li ha trovati. Barre orizzontali e tabelle, in italiano. Monitoraggio, costi, dashboard.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700&display=swap">
<style>{CSS}</style></head><body>
<header><h1>{escape(titolo_pagina(righe))}</h1>
<p class=soft>{escape(titolo or serie)}, dati del registro al {registro.adesso():%d/%m/%Y %H:%M} UTC. Un credito conta anche se il tentativo è fallito, finché il saldo vero non dice il contrario.</p></header>
<header class=nums>{''.join(f'<div><b>{a}</b><span>{b}</span></div>' for a, b in numeri)}</header>
<section><h2>Quanto è costato ogni episodio</h2>
<div class=key><span><i style="background:var(--ok)"></i>Riuscito al primo colpo</span><span><i style="background:var(--redo)"></i>Rifatto o fallito</span><span><i class=cap></i>Tetto dell'episodio</span></div>
{barre or '<p>Nessuna spesa registrata.</p>'}</section>
<section><h2>Costo, tempo, errori e rifacimenti</h2><div class=scroll><table><thead><tr><th>Episodio<th class=n>Crediti<th class=n>Tetto<th class=n>Generazioni<th class=n>Rifacimenti<th class=n>Falliti<th class=n>Difetti<th class=n>Tempo<th class=n>Attesa tipica</thead><tbody>{tabella}</tbody></table></div>
<p class=soft>Il tempo viene dalle fasi segnate dagli agenti. Con l'asterisco è una stima parziale: somma solo gli intervalli sotto i 30 minuti tra una generazione e l'altra, quindi non comprende copione, voci e montaggio. L'attesa tipica è la mediana tra l'invio di una generazione e il momento in cui un agente la vede pronta.</p></section>
<section><h2>Che cosa è stato rifatto</h2><div class=scroll><table><thead><tr><th>Episodio<th>Clip<th>Esito<th>Perché<th class=n>Crediti</thead><tbody>{rifatti or '<tr><td colspan=5>Niente, finora.'}</tbody></table></div></section>
<section><h2>Chi ha trovato i difetti</h2><div class=scroll><table><thead><tr><th>Episodio<th>Clip<th>Difetto<th>Dove<th>Trovato da</thead><tbody>{difetti or '<tr><td colspan=5>Nessun difetto segnato.'}</tbody></table></div></section>
<section><h2>Saldi verificati su Leonardo</h2><p class=soft>Lo scostamento è la differenza tra il saldo vero e quello calcolato: sotto zero manca una spesa nel registro.</p><div class=scroll><table><thead><tr><th>Data<th class=n>Saldo vero<th class=n>Scostamento<th>Nota</thead><tbody>{saldi or '<tr><td colspan=4>Nessun saldo registrato.'}</tbody></table></div></section>
</body></html>
"""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Crea la pagina di monitoraggio degli episodi.")
    p.add_argument("--serie", required=True)
    p.add_argument("--titolo", default="", help="nome della serie da mostrare")
    p.add_argument("--uscita", default="cruscotto.html")
    a = p.parse_args()
    Path(a.uscita).write_text(pagina(a.serie, a.titolo), encoding="utf-8")
    print(f"Scritto {a.uscita}")


if __name__ == "__main__":
    main()
