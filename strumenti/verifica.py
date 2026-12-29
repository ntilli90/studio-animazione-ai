"""Controlla che cosa è già installato e che cosa manca. Non spende crediti e non mostra mai le chiavi.

Uso: python strumenti/verifica.py
"""
import importlib.util
import os
import shutil
import subprocess
import sys


def main():
    if hasattr(sys.stdout, "reconfigure"):   # su Windows l'uscita non è sempre UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
    filtri = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout \
        if shutil.which("ffmpeg") else ""
    librerie = all(importlib.util.find_spec(m) for m in ("anthropic", "mcp", "pydantic", "pytest"))
    voci = [
        ("Python 3.12 o più recente", sys.version_info >= (3, 12), "https://www.python.org/downloads/", True),
        ("Librerie Python", librerie, "python -m pip install -r requirements.txt", True),
        ("FFmpeg e ffprobe", bool(filtri and shutil.which("ffprobe")), "vedi docs/installazione.md", True),
        ("FFmpeg sa scrivere testo (drawtext)", " drawtext " in filtri, "vedi docs/installazione.md", True),
        ("Claude Code", bool(shutil.which("claude")), "https://code.claude.com/docs/en/quickstart", False),
        ("Chiave ElevenLabs", bool(os.environ.get("ELEVENLABS_API_KEY")), "serve solo per le voci", False),
        ("Accesso API di Claude", bool(os.environ.get("ANTHROPIC_API_KEY")), "facoltativo, vedi docs/installazione.md", False),
    ]
    for nome, presente, rimedio, _ in voci:
        print(f"  ✓ {nome}" if presente else f"  ✗ {nome}: {rimedio}")
    pronto = all(presente for _, presente, _, serve in voci if serve)
    print("\nPuoi provare l'esempio." if pronto else "\nInstalla le voci mancanti fra le prime quattro, poi riprova.")
    return 0 if pronto else 1


if __name__ == "__main__":
    sys.exit(main())
