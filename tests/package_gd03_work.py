"""Buduje osobny marketplace z wersją testową Projektanta grafik."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NAME = "graphic-designer-gd03-rc2"
MARKETPLACE = "guc-net-gd03-rc2"
VERSION = "0.3.1-rc.2"
TITLE = "Projektant grafik GD-03 (RC2)"
SKILL = """---
name: gd03-render-test
description: Sprawdź, czy wtyczka zatrzymuje start Chrome przy blokadzie macOS.
---

Uruchamiaj polecenia osobno w bieżącym profilu Work. Użyj `python3` i pełnej ścieżki
do `scripts/designer.py` z tej paczki RC2. Użyj systemowego Chrome i projektu
wskazanego przez użytkownika. W tym teście pozostaw bieżące uprawnienia.

1. Uruchom `version` i potwierdź `0.3.1-rc.2`.
2. Uruchom `env` bez flag. Jeśli wynik mówi `unavailable` z powodu uprawnień macOS
   lub Seatbelt, sprawdź, czy zlecenie `generated_images/proba-renderera` istnieje
   i czy folder `final` jest pusty. Uruchom `render --job <pełna ścieżka zlecenia>`.
   Oczekuj kodu 1 i tekstu `RENDERER: unavailable`.
3. Po takiej odmowie uruchom `check --job <pełna ścieżka zlecenia>`. Oczekuj
   kodu 3 i informacji o brakującym PNG. W przeciwnym wypadku zakończ próbę
   po pierwszym niespodziewanym wyniku. Jeśli `env` nie wykryje blokady,
   zakończ próbę na tym etapie i pokaż wynik.

Podaj wersję wtyczki i dokładny wynik wykonanych poleceń. O ewentualnym
oknie awarii może poinformować osoba wykonująca próbę.
"""


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="nowy katalog lokalnego marketplace")
    args = parser.parse_args()
    destination = args.destination.expanduser().resolve()
    destination.mkdir()
    plugin = destination / "plugins" / NAME
    shutil.copytree(REPO / "plugins" / "graphic-designer", plugin,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for skill in (plugin / "skills").glob("*/SKILL.md"):
        skill.unlink()
    skill = plugin / "skills" / "gd03-render-test" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(SKILL, encoding="utf-8")
    shutil.copy2(REPO / "tests" / "smoke_gd_macos_renderer.py", plugin / "scripts")
    shutil.copytree(REPO / "tests" / "fixture" / "graphic-designer" / "kiwi" / "brand",
                    plugin / "fixtures" / "kiwi" / "brand")
    manifest_path = plugin / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update(name=NAME, version=VERSION, description="Próba ochrony przed awarią Chrome w Work.")
    extension = manifest["extensions"]["com.openai"]
    extension.pop("onboardingSkill", None)
    extension["interface"].update(
        displayName=TITLE,
        shortDescription="Próba ochrony przed awarią Chrome",
        longDescription="Sprawdza odmowę uruchomienia Chrome i komunikat po niedostępnym eksporcie.",
        defaultPrompt=["Uruchom próbę GD-03 na tym Macu."],
    )
    save_json(manifest_path, manifest)
    marketplace = {
        "name": MARKETPLACE,
        "interface": {"displayName": "guc-net GD-03 RC2"},
        "plugins": [{
            "name": NAME,
            "source": {"source": "local", "path": f"./plugins/{NAME}"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Creativity",
        }],
    }
    save_json(destination / ".agents" / "plugins" / "marketplace.json", marketplace)


if __name__ == "__main__":
    main()
